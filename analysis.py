"""User-level inference and short-horizon planning. No customer data exported."""
import numpy as np
import pandas as pd
from scipy import stats


def contrast(y, treatment, denominator=None, relative=False):
    """Independent assigned users. Linearize each arm's ratio at its own mean."""
    y = np.asarray(y, float)
    d = np.ones(len(y)) if denominator is None else np.asarray(denominator, float)
    means, v, sizes = [], [], []
    for mask in [~treatment, treatment]:
        r = y[mask].sum()/d[mask].sum()
        infl = (y[mask]-r*d[mask])/d[mask].mean()
        means.append(r)
        sizes.append(len(infl))
        v.append(infl.var(ddof=1)/len(infl))
    c, f = means
    diff = f-c
    if relative:
        # Delta method for 100 * (free/control - 1).
        v = [(100*f/c**2)**2*v[0], (100/c)**2*v[1]]
        diff = 100*(f/c-1)
    se = np.sqrt(sum(v))
    df = sum(v)**2 / sum(a*a/(n-1) for a,n in zip(v,sizes))
    half = stats.t.ppf(.975,df)*se
    return dict(control=c,free=f,diff=diff,lo=diff-half,hi=diff+half,
                p=2*stats.t.sf(abs(diff/se),df))


def forecast(weekly, path):
    """Four forward-only one-step comparisons. The holdout is for model selection."""
    y = weekly.astype(float)
    models = {
        'Last week':lambda a,h: a[-1],
        'Trailing 3':lambda a,h: np.mean(a[-3:]),
        'Expanding mean':lambda a,h: np.mean(a),
        'Linear trend':lambda a,h: np.polyval(np.polyfit(np.arange(len(a)),a,1),len(a)+h-1)
    }
    candidates = []
    for label,predict in models.items():
        errors = np.array([predict(y[:i],1)-y[i] for i in range(4,8)])
        candidates.append(dict(model=label,mae=abs(errors).mean(),
                               wape=100*abs(errors).sum()/sum(y[4:])))
    scores = pd.DataFrame(candidates).sort_values('mae')
    best = scores.iloc[0].model
    scores.to_csv(path/'backtest.csv',index=False)
    # +/- 2 MAE is a sensitivity range, with no probability coverage claim.
    width = 2*scores.iloc[0].mae
    rows = []
    for h,date in enumerate(pd.date_range('2026-11-23',periods=4,freq='7D'),1):
        point = models[best](y,h)
        rows.append(dict(monday=str(date.date()), orders=round(point),
                         low=max(0,round(point-width)), high=round(point+width)))
    pd.DataFrame(rows).to_csv(path/'forecast.csv',index=False)


def analyze(db,path):
    u = db.sql("SELECT * FROM users ORDER BY customer_id").df()
    treat = u.arm.eq('free_delivery').to_numpy()
    counts = np.bincount(treat.astype(int))
    assert len(u)==42000 and u.customer_id.is_unique
    balance = []
    for field in ['pre','pre_gmv','tenure'] + sorted(u.city.unique()):
        x = u[field] if field in u else u.city.eq(field).astype(float)
        pooled = np.sqrt((x[treat].var()+x[~treat].var())/2)
        balance.append(dict(metric=field,smd=(x[treat].mean()-x[~treat].mean())/pooled,
                            **contrast(x,treat)))
    pd.DataFrame(balance).to_csv(path/'balance.csv',index=False)
    tests = dict(split_p=stats.chisquare(counts).pvalue,
                 city_p=stats.chi2_contingency(pd.crosstab(u.city,u.arm))[1],
                 control=counts[0],free=counts[1])
    pd.DataFrame([tests]).to_csv(path/'randomization.csv',index=False)

    # Sensitivity to small chance imbalances. OLS treatment contrast with HC1 SE.
    z = pd.get_dummies(u[['pre','pre_gmv','tenure','city']],drop_first=True,dtype=float)
    z = (z-z.mean())/z.std()
    X = np.column_stack((np.ones(len(u)), treat, z))
    beta = np.linalg.lstsq(X, u.nights, rcond=None)[0]
    resid = np.asarray(u.nights)-X@beta
    bread = np.linalg.inv(X.T@X)
    score = X*resid[:,None]
    var = bread@(score.T@score)@bread*len(u)/(len(u)-X.shape[1])
    half = 1.96*np.sqrt(var[1,1])
    pd.DataFrame([dict(adjusted=beta[1],lo=beta[1]-half,hi=beta[1]+half)]).to_csv(
        path/'adjusted.csv',index=False)
    results = []
    def metric(name,x,den=None,rel=False):
        results.append(dict(metric=name, **contrast(x,treat,den,rel)))
    metric('Night conversion (%)',100*(u.nights>0))
    metric('Night orders / assigned',u.nights)
    metric('Relative lift (%)',u.nights,rel=True)
    metric('Repeat buyers / assigned (%)',100*(u.nights>=2))
    metric('Orders / night buyer',u.nights,u.nights>0)
    metric('Night AOV (INR)',u.basket,u.nights)
    metric('Night CM / order (INR)',u.margin,u.nights)
    metric('Night CM / assigned (INR)',u.margin)
    metric('Night variable CM / assigned (INR)',u.variable)
    metric('Day orders / assigned',u.daytime)
    metric('All variable CM / assigned (INR)',u.all_variable)
    wide = db.sql('SELECT * FROM weekly_users').df().pivot(index='customer_id',columns='week',values='orders')
    assert np.array_equal(wide.index,u.customer_id)
    assert np.array_equal(wide.sum(axis=1),u.nights)
    weeks = []
    for w in range(9,17):
        x = wide[w].to_numpy()
        r = contrast(x,treat)
        weeks.append(dict(week=w,orders=x.sum(),**r,lift=100*(r['free']/r['control']-1)))
    pd.DataFrame(weeks).to_csv(path/'weeks.csv',index=False)
    early = wide[[9,10]].mean(axis=1)
    late = wide[[15,16]].mean(axis=1)
    metric('First two weeks / week',early)
    metric('Last two weeks / week',late)
    metric('Late minus early / week',late-early)
    pd.DataFrame(results).to_csv(path/'experiment.csv',index=False)

    # Observational comparison across all assigned users, including zero daytime orders.
    groups = u.nights.gt(0).to_numpy()
    out = []
    for field,x in [('Pre',u.pre),('Post',u.daytime),('Change',u.daytime-u.pre)]:
        row = contrast(x,groups)
        row['no_night'] = row.pop('control')
        row['night_buyer'] = row.pop('free')
        out.append(dict(period=field,**row))
    pd.DataFrame(out).to_csv(path/'daytime.csv',index=False)
    forecast(wide.sum(axis=0).to_numpy(),path)
