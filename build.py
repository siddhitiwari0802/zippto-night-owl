"""Build the published analysis from the competition ZIP. Run from any directory."""
import argparse
import hashlib
import json
import re
import tempfile
import zipfile
from pathlib import Path

import duckdb
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
SQL = ROOT / 'sql'
SHA = '51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e'


def load(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
        raise ValueError("Expected the original Zippto v1.1 ZIP. Check its SHA-256 in README.")
    db = duckdb.connect()
    db.execute("SET threads=4")
    with zipfile.ZipFile(path) as archive, tempfile.TemporaryDirectory() as td:
        tables = dict(raw_orders='orders.csv', assignment='experiment_assignment.csv',
                      customers='customers.csv', stores='stores.csv', riders='riders.csv',
                      hourly='cost_rider_by_hour.csv', costs='cost_sheet.json')
        for name, filename in tables.items():
            # Only extract the seven fixed filenames. CSV timestamps must stay as text until SQL.
            source = archive.extract(filename, td)
            extra = ""
            if name == "raw_orders":
                extra = ",types={'created_at':'VARCHAR','gmv':'DECIMAL(12,2)'," \
                        "'discount':'DECIMAL(12,2)','delivery_fee':'DECIMAL(12,2)'}"
            reader = 'read_json_auto' if name == 'costs' else 'read_csv'
            db.execute(f"CREATE TABLE {name} AS FROM {reader}(?{extra})", [source])
    for script in ['01_clean.sql', '02_economics.sql', '04_experiment.sql']:
        db.execute((SQL / script).read_text(encoding='utf8'))
    return db


def audit(db):
    def one(sql):
        return db.execute(sql).fetchall()[0][0]
    raw = one('SELECT count(*) FROM raw_orders')
    unique = one('SELECT count(*) FROM events')
    checks = {
        'Conflicting IDs after normalization': 'SELECT count(*)-count(distinct order_id) FROM events',
        'Source and timestamp disagree': """SELECT count(*) FROM raw_orders
            WHERE ends_with(created_at,'Z')<>(source_system='legacy_pos')""",
        'Duplicate or missing assignments': """SELECT 42000-count(distinct customer_id)
            +abs(count(*)-42000) FROM assignment""",
        'Invalid assignment': """SELECT count(*) FROM assignment a FULL JOIN customers c USING(customer_id)
            WHERE a.customer_id IS NULL OR c.customer_id IS NULL OR a.assigned_at<>'2026-09-28'
            OR experiment_group NOT IN ('free_delivery','control')""",
        'Invalid refund link': """SELECT count(*) FROM events r LEFT JOIN delivered d
            ON regexp_replace(r.order_id,'-R$','')=d.order_id WHERE r.status='REFUNDED'
            AND (d.order_id IS NULL OR r.customer_id<>d.customer_id OR r.store_id<>d.store_id
            OR r.gmv>=0 OR d.refund>d.gmv OR r.placed<>d.placed+INTERVAL 6 HOUR)""",
        'Invalid delivered facts': """SELECT count(*) FROM delivered d LEFT JOIN riders r USING(rider_id)
            LEFT JOIN customers c USING(customer_id) LEFT JOIN stores s USING(store_id)
            WHERE d.city IS NULL OR d.city IS DISTINCT FROM c.city OR d.city IS DISTINCT FROM r.city
            OR d.placed IS NULL OR arm IS NULL OR on_time IS NULL OR gmv<=0 OR discount>gmv
            OR c.signup_date>service_date OR (band='Night' AND (week<9 OR NOT night_enabled))""",
        'Night fee mismatch': """SELECT count(*) FROM launch WHERE band='Night'
            AND delivery_fee<>if(arm='control',25,0)""",
        'Unpriced orders': """SELECT abs((SELECT count(*) FROM delivered)-count(cm)) FROM economics""",
        'Missing grid slots': 'SELECT abs(16*56-count(*)) FROM store_nights',
        'Unreconciled fixed cost in paise': """SELECT round(100*abs(
            (SELECT sum(variable_cm) FROM economics WHERE week>=9)-
            (SELECT sum(cm) FROM ledger)-(SELECT sum(cost) FROM store_nights)))""",
    }
    issues = {k:one(q) for k,q in checks.items()}
    assert all(x==0 for x in issues.values()), issues
    details = {
        'Raw rows':raw, 'Unique event IDs':unique, 'Duplicate IDs removed':raw-unique,
        'Exact copies only':one('SELECT count(*)-count(distinct raw_orders) FROM raw_orders'),
        'UTC rows':one("SELECT countif(ends_with(created_at,'Z')) FROM raw_orders"),
        'Wrong band if UTC ignored':one("""SELECT count(*) FROM raw_orders r JOIN events e USING(order_id)
            WHERE (hour(r.created_at::timestamp)<4)<>(hour(e.placed)<4)"""),
        'Wrong launch side if UTC ignored':one("""SELECT count(*) FROM raw_orders r JOIN events e USING(order_id)
            WHERE (r.created_at::timestamp>='2026-09-28')<>(e.placed>='2026-09-28')"""),
        'Raw city corrections':one('SELECT countif(o.city<>s.city) FROM raw_orders o JOIN stores s USING(store_id)'),
        'Raw test rows':one('SELECT countif(is_test) FROM raw_orders'),
        'Unique test rows':one('SELECT countif(is_test) FROM events'),
        'Non-test cancellations':one("SELECT count(*) FROM events WHERE status='CANCELLED' AND NOT is_test"),
        'Refund events':one("SELECT count(*) FROM events WHERE status='REFUNDED'"),
        'Refunds crossing bands':one("""SELECT count(*) FROM events r JOIN delivered d
            ON regexp_replace(r.order_id,'-R$','')=d.order_id WHERE r.status='REFUNDED'
            AND (hour(r.placed)<4)<>(d.band='Night')"""),
        'Delivered orders':one('SELECT count(*) FROM delivered'),
        'Launch deliveries':one('SELECT count(*) FROM launch'),
        'Empty store nights':one('SELECT count(*) FROM store_nights WHERE orders=0'),
        **issues
    }
    pd.Series(details,name='rows').rename_axis('check').to_csv(DATA/'audit.csv')
    db.sql("""SELECT o.city AS raw_label,s.city AS canonical,count(*) AS rows_affected
        FROM raw_orders o JOIN stores s USING(store_id) GROUP BY 1,2 ORDER BY 2,1""").df().to_csv(DATA/'cities.csv',index=False)
    print(details)


def answers(db):
    entries = []
    sql = (SQL/'03_answers.sql').read_text(encoding='utf8')
    for number, title, query in re.findall(r'-- Q(\d+) \| ([^\n]+)\n(.*?;)',sql,re.S):
        cur = db.execute(query)
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols,row)) for row in cur.fetchall()]
        entries.append(dict(id=int(number),question=title,result=rows,sql=query))
    assert [a['id'] for a in entries] == list(range(1,13))
    (DATA/'answers.json').write_text(json.dumps(entries,indent=2,default=float),encoding='utf8')
    out = ['# Twelve answers and the SQL behind them','',
           'DuckDB · Zippto v1.1 · IST · INR. Run `build.py` to reproduce the table. '
           'Definitions are in `sql/01_clean.sql` and `sql/02_economics.sql`. '
           'Unless indicated, the window is 28 Sep to 22 Nov 2026.','',
           '| # | Question | Result | SQL |','|---|---|---|---|']
    for a in entries:
        result = '<br>'.join(', '.join(f'{key} = {val}' for key,val in row.items()) for row in a['result'])
        query = a['sql'].replace('\n','<br>').replace('|','&#124;')
        out.append(f"| {a['id']} | {a['question']} | {result} | <code>{query}</code> |")
        print(a['id'],result)
    (ROOT/'ANSWERS.md').write_text('\n'.join(out)+'\n',encoding='utf8')


def export(db):
    # Anonymous repeat counts require linking a buyer across filter cells.
    # Tokens are random per build. No mapping, original IDs, dates or order rows are saved.
    rng = np.random.default_rng()
    ids = db.sql("SELECT customer_id FROM users").df()
    ids['token'] = rng.permutation(len(ids)).astype('int32')
    db.register("tokens", ids)
    cells = db.sql("""SELECT city,store_id,week,hr,band,arm,count(*) AS orders,
        sum(gmv)::DOUBLE AS gmv, sum(discount)::DOUBLE AS discount, sum(refund)::DOUBLE AS refund,
        sum(delivery_fee)::DOUBLE AS fee, sum(revenue) AS revenue, sum(rider) AS rider,
        sum(pack) AS pack, sum(store_cost) AS fixed, sum(cm) AS cm,
        sum(on_time)::BIGINT AS on_time, list(token ORDER BY token) AS buyers
        FROM economics JOIN tokens USING(customer_id) GROUP BY 1,2,3,4,5,6
        ORDER BY 1,2,3,4,5,6""").df()
    # No empty store-night in v1.1. Refuse an incomplete dashboard if that ever changes.
    assert db.execute("FROM store_nights WHERE orders=0").fetchall() == []
    assert cells.orders.sum()==316981
    import base64
    cells['buyers'] = cells.buyers.map(lambda x: base64.b64encode(
        np.asarray(x,dtype='<u2').tobytes()).decode('ascii'))
    cells.to_csv(DATA/'cells.csv.gz', index=False, float_format='%.10f', compression='gzip')
    for name,keys in [('bands','band'),('city_band','city, band'),('hourly','city, band, hr'),
                      ('arms','arm, band'),('by_store','city,store_id,band')]:
        frame = db.sql(f"""SELECT {keys},count(*) AS orders, count(distinct customer_id) AS buyers,
            sum(gmv) AS gmv,sum(refund) AS refund,avg(gmv) AS aov,avg(discount) AS discount,
            avg(goods) AS goods,avg(delivery_fee) AS fee, avg(revenue) AS revenue,avg(rider) AS rider,
            avg(pack) AS pack, avg(variable_cm) AS variable,avg(store_cost) AS fixed,
            sum(cm) AS total_cm,avg(cm) AS cm,avg(cm-refund*gross_margin_on_goods) AS refund_adjusted,
            100*avg(on_time) AS on_time,100*sum(refund)/sum(gmv) AS refund_pct
            FROM economics CROSS JOIN costs WHERE week>=9 GROUP BY {keys} ORDER BY {keys}""").df()
        frame.to_csv(DATA/f'{name}.csv',index=False,float_format='%.8f')
    print(pd.read_csv(DATA/'bands.csv').T)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('archive',type=Path)
    args = parser.parse_args()
    DATA.mkdir(exist_ok=True)
    db = load(args.archive)
    audit(db)
    answers(db)
    export(db)
    from analysis import analyze
    analyze(db,DATA)
