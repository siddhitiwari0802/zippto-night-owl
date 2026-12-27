"""Independent pandas replication of Q1–Q12 from the original ZIP."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile
import numpy as np
import pandas as pd
from metrics import DATA, load_cells, metrics

with ZipFile(sys.argv[1]) as z:
    raw = pd.read_csv(z.open('orders.csv'))
    costs = json.load(z.open('cost_sheet.json'))
    hourly = pd.read_csv(z.open('cost_rider_by_hour.csv')).set_index('hour')
    stores = pd.read_csv(z.open('stores.csv')).set_index('store_id')
    assignment = pd.read_csv(z.open('experiment_assignment.csv')).set_index('customer_id')

utc = raw.created_at.str.endswith('Z')
# Independent conversion using timezone-aware dates instead of a SQL interval.
raw.loc[utc,'created_at'] = (pd.to_datetime(raw.loc[utc,'created_at'],utc=True)
    .dt.tz_convert('Asia/Kolkata').dt.strftime('%Y-%m-%d %H:%M:%S'))
raw['ts'] = pd.to_datetime(raw.created_at)
raw['city'] = raw.store_id.map(stores.city)
assert raw.groupby('order_id').ts.nunique().max()==1
one = raw.drop_duplicates('order_id',keep='last')
real = one[~one.is_test].copy()
refunds = real[real.status=='REFUNDED'].copy()
refunds['id'] = refunds.order_id.str.removesuffix('-R')
all_orders = real[real.status=='DELIVERED'].copy()
assert refunds.id.isin(all_orders.order_id).all()
all_orders['refund'] = -all_orders.order_id.map(refunds.groupby('id').gmv.sum()).fillna(0)
d = all_orders[all_orders.ts>='2026-09-28'].copy()
d['band'] = np.where(d.ts.dt.hour<4,'Night','Day')
d['net'] = d.gmv-d.refund
d['ontime'] = 100*(d.delivered_minutes<=d.promised_minutes)
d['vc'] = ((d.gmv-d.discount)*costs['gross_margin_on_goods']+d.delivery_fee
           -d.ts.dt.hour.map(hourly.rider_cost_per_order)-costs['packaging_cost_per_order'])
n = d[d.band=='Night']
nights = pd.date_range('2026-09-28','2026-11-22')
city_cost = (stores[stores.night_enabled].groupby('city').size()*len(nights)
             *costs['night_store_cost_per_store_per_night_inr'])
by_city = (n.groupby('city').vc.sum()-city_cost)/n.groupby('city').size()
rates = n.customer_id.value_counts().reindex(assignment.index,fill_value=0).groupby(assignment.experiment_group).mean()
repeat = n.customer_id.value_counts()
ans = {a['id']:a['result'] for a in json.loads((DATA/'answers.json').read_text())}
assert len(all_orders)==ans[1][0]['orders']
rank = d.groupby('city').net.sum().sort_values(ascending=False)
for i,(city,x) in enumerate(rank.items(),1):
    assert ans[2][i-1]==dict(position=i,city=city,net_gmv_inr=round(x,2))
assert round(100*len(n)/len(d),4)==ans[3][0]['night_pct']
for i,band in enumerate(['Night','Day']):
    s = d[d.band==band]
    assert round(s.gmv.mean(),2)==ans[4][i]['aov']
    assert round(s.ontime.mean(),4)==ans[5][i]['on_time_pct']
    margin = s.vc.sum()-(city_cost.sum() if band=='Night' else 0)
    assert round(margin/len(s),2)==ans[6][i]['cm_per_order']
    assert round(100*s.refund.sum()/s.gmv.sum(),4)==ans[9][i]['refund_pct']
assert ans[7][0]==dict(city=by_city.idxmin(),cm_per_order=round(by_city.min(),2))
assert ans[8][0]==dict(repeaters=(repeat>=2).sum(),buyers=len(repeat),repeat_pct=round((repeat>=2).mean()*100,4))
assert len(raw)-len(one)==ans[10][0]['duplicate_rows']
assert utc.sum()==ans[11][0]['utc_rows']
assert ans[12][0]==dict(control=round(rates.control,6),free_delivery=round(rates.free_delivery,6),
                        lift_pct=round(100*(rates.free_delivery/rates.control-1),4))
print('Independent raw ZIP validation passed for Q1 through Q12.')
cells = load_cells()
assert cells.orders.sum()==len(all_orders)
assert cells.buyers.map(len).eq(cells.orders).all()
for (city,band),frame in d.groupby(['city','band']):
    m = metrics(cells[(cells.week>=9)&(cells.city==city)&(cells.band==band)])
    cm = frame.vc.sum()-(city_cost[city] if band=='Night' else 0)
    np.testing.assert_allclose(list(m.values()),[len(frame),frame.gmv.sum(),frame.gmv.mean(),
        cm/len(frame),100*frame.customer_id.value_counts().ge(2).mean(),frame.ontime.mean(),
        frame.net.sum(),100*frame.refund.sum()/frame.gmv.sum(),cm,frame.customer_id.nunique()],rtol=1e-9)
print('All 10 dashboard measures match across 8 city and band combinations.')
