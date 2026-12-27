"""Shared dashboard calculations and a small, local question parser."""
import base64
import re
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent/'data'
CITY = ['Bengaluru','Mumbai','Gurugram','Hyderabad']
NAMES = ['Orders','GMV','AOV','CM / order','Repeat','On time','Net GMV','Refund rate','Total CM','Buyers']
MONEY = ['GMV','AOV','CM / order','Net GMV','Total CM']
PERCENT = ['Repeat','On time','Refund rate','Lift']


def load_cells():
    df = pd.read_csv(DATA/'cells.csv.gz',keep_default_na=False)
    df['buyers'] = df.buyers.map(lambda x: np.frombuffer(base64.b64decode(x),dtype='<u2'))
    return df


def metrics(df):
    n = int(df.orders.sum())
    if not n:
        return {}
    frequency = np.bincount(np.concatenate(df.buyers.to_numpy()))
    unique = np.count_nonzero(frequency)
    gmv, cm = df.gmv.sum(), df.cm.sum()
    return dict(zip(NAMES, [n,gmv,gmv/n,cm/n,100*np.sum(frequency>=2)/unique,
        100*df.on_time.sum()/n,gmv-df.refund.sum(),100*df.refund.sum()/gmv,cm,unique]))


def breakdown(df,key):
    return pd.DataFrame([{key:k,**metrics(v)} for k,v in df.groupby(key,sort=True)])


def fmt(name,v):
    if name in MONEY:
        return ('−' if v<0 else '') + f'₹{abs(v):,.2f}'
    if name in PERCENT:
        return f'{v:,.2f}%'
    return f'{v:,.0f}'


def ask(df,question):
    """Match only supported dimensions and measures. No execution of user input."""
    q = question.lower().strip()
    if len(q)>300 or re.search(r'\b(predic\w*|forecast|why|median|next|caus\w*|lift|profitability by product|product|sku|rider|category|conversion|yesterday|today|tomorrow|last month)\b',q):
        return 'I can compare historical orders, GMV, AOV, margin, repeat, on-time delivery and refunds. For lift or forecasts, use Experiment or Outlook.'
    lookup = {'bangalore':'bengaluru','blr':'bengaluru','bombay':'mumbai','gurgaon':'gurugram','hyd':'hyderabad'}
    for alias,city in lookup.items():
        q = re.sub(r'\b'+alias+r'\b',city,q)
    choices = [('Net GMV',r'net gmv'),('AOV',r'\baov\b|average (order|basket)'),
               ('Total CM',r'total (cm|margin|profit|contribution)|loss'),('CM / order',r'margin|profit|\bcm\b|contribution'),
               ('On time',r'on[ -]?time|punctual'),('Refund rate',r'refund'),
               ('Repeat',r'repeat|reorder'),('GMV',r'gmv'),('Buyers',r'customers|buyers'),('Orders',r'order|volume')]
    measure = next((name for name,pat in choices if re.search(pat,q)),None)
    if not measure:
        return 'Try “Which city had the lowest night margin?” or “Show Mumbai AOV by week”.'
    cities = [c for c in CITY if c.lower() in q]
    night = bool(re.search(r'night|midnight',q))
    day = bool(re.search(r'\bday(time)?\b',q))
    free = 'free' in q
    control = 'control' in q
    weeks = [int(w) for w in re.findall(r'\b(?:week\s*|w)(\d+)',q)]
    if any(w<1 or w>16 for w in weeks):
        return 'Use study weeks 1 to 16. Launch was at the start of week 9.'
    if re.search(r'\b(?:week\s*|w)\d+\s*(?:to|-|through|and)\s*\d+',q):
        return 'Pick one week, or ask for a breakdown by week.'
    lo,hi = (1,16) if 'all 16' in q or 'all weeks' in q else (9,16)
    if 'pre-launch' in q or 'before launch' in q:
        lo,hi = 1,8
    scope = ['W'+', W'.join(map(str,weeks)) if weeks else f'W{lo}–{hi}']
    sub = df[df.week.isin(weeks)] if weeks else df[df.week.between(lo,hi)]
    if cities:
        sub = sub[sub.city.isin(cities)]
        scope.append(', '.join(cities))
    if night != day:
        band = 'Night' if night else 'Day'
        scope.append(band)
        sub = sub[sub.band==band]
    if free != control:
        sub = sub[sub.arm==('free_delivery' if free else 'control')]
        scope.append('Free delivery' if free else 'Control')
    if sub.empty:
        return 'No deliveries match those filters. Night service starts in week 9.'
    key = None
    if len(cities)>1 or re.search(r'cit(y|ies)|rank',q):
        key = 'city'
    elif 'by week' in q or 'weekly' in q or len(weeks)>1:
        key = 'week'
    elif (night and day) or 'by band' in q:
        key = 'band'
    elif (control and free) or 'by group' in q:
        key = 'arm'
    elif 'by hour' in q or 'hourly' in q:
        key = 'hr'
    elif 'store' in q:
        key = 'store_id'
    summary = ' · '.join(scope)+' · '+measure
    if key:
        table = breakdown(sub,key)
        if key not in ['week','hr']:
            table = table.sort_values(measure,ascending=bool(re.search('low|worst|least|negative',q)))
        lines = [f"{k}   {fmt(measure,v)}" for k,v in zip(table[key],table[measure])]
        return summary+'\n\n'+'  \n'.join(lines)
    return summary+'   **'+fmt(measure,metrics(sub)[measure])+'**'
