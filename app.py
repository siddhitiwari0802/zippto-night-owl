"""Zippto Night Owl | same Streamlit app on Community Cloud and in the browser."""
import base64

import json
from datetime import date, timedelta
import streamlit as st
import pandas as pd
from metrics import DATA, CITY, NAMES, metrics, breakdown, fmt, load_cells, ask

st.set_page_config(page_title='Night Owl · Zippto',page_icon='🌙',layout='wide')
REPO = 'https://github.com/siddhitiwari0802/zippto-night-owl'
REPORT = 'https://siddhitiwari0802.github.io/zippto-night-owl/Night-Owl.pdf'
INK, TEAL, RED, GOLD = '#142e3a', '#087b70', '#be493a', '#ffca61'
st.markdown("""<style>
.block-container{max-width:1240px;padding:3.6rem 2rem 2rem}
[data-testid=stAppViewContainer]{background:#f6f8f7}
[data-testid=stHeader]{background:transparent;height:2.9rem}
[data-testid=stVerticalBlock]{gap:.8rem}
[data-testid=stRadio] [role=radiogroup]{gap:.45rem}
[data-testid=stRadio] [role=radiogroup]>label{margin:0;padding:.35rem .75rem;border-radius:7px;border:1px solid #d6e2df;background:white;color:#223e47}
[data-testid=stRadio] [role=radiogroup]>label:has(input:checked){background:#123442;color:white;border-color:#123442}
[data-testid=stRadio] [role=radiogroup]>label>div:first-child{display:none}
[data-testid=stRadio] [role=radiogroup]>label p{font-size:.9rem;font-weight:600;color:inherit}
[data-testid=stRadio] [role=radiogroup]>label:focus-within{outline:2px solid #0e897b}
.mast{display:flex;align-items:center;justify-content:space-between;gap:12px;background:#102e3c;
padding:21px 26px;color:white;border-radius:15px;flex-wrap:wrap}
.brand{font-size:12px;font-weight:700;letter-spacing:2px;color:#abdfd5}
.title{font-size:30px;line-height:1.23;font-weight:750;letter-spacing:-1px}
.mast a{color:#fff!important;font-size:14px;text-decoration:none;margin-left:18px}
.moon{width:42px;height:42px;border-radius:100%;background:#ffcd68;display:inline-block;position:relative}
.moon:after{content:'';position:absolute;width:37px;height:37px;top:-3px;right:-4px;border-radius:50%;background:#102e3c}
.kpis{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px}
.kpi,.panel{background:white;color:#142e3a;border:1px solid #dce6e4;border-radius:13px;padding:16px;min-width:0}
.kpi small,.panel small,.kicker{font-size:12px;font-weight:650;color:#546974}
.kpi b{font-size:clamp(16px,1.55vw,23px);letter-spacing:-.65px;display:block;margin:4px 0;font-variant-numeric:tabular-nums}
.kpi em{font-size:11.5px;color:#5a7079;font-style:normal}
.insight{color:#163e46;padding:13px 16px;background:#e1efec;border-left:4px solid #0d796b;border-radius:0 9px 9px 0;font-size:15px}
.pair{display:grid;grid-template-columns:1.25fr 1fr;gap:14px}
.head{font-size:17px;font-weight:700;line-height:1.4}.panel img{width:100%;display:block;margin:10px 0 0}
.rows{margin-top:15px}.rowline{display:grid;grid-template-columns:95px 1fr 82px;gap:9px;align-items:center;font-size:13px;padding:8px 0}
.rowline strong{text-align:right}.track{height:11px;border-radius:3px;position:relative;background:#f0f4f3}
.rowline span{white-space:nowrap}.bar{position:absolute;border-radius:3px;top:0;bottom:0}
@media(max-width:1000px){.kpis{grid-template-columns:repeat(3,minmax(0,1fr))}.kpi b{font-size:20px}.pair{grid-template-columns:1fr}}
@media(max-width:620px){.block-container{padding:3.7rem 1rem 2rem}.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.kpi{padding:12px}.mast{padding:16px}.mast a{margin:0 14px 0 0}.kpi b{font-size:18px}.rowline{grid-template-columns:80px 1fr 78px;font-size:12px}}

[data-testid=stRadioGroup]{display:flex;flex-wrap:wrap;gap:7px!important;margin:10px 0 4px}
[data-testid=stRadioOption]{display:block!important;margin:0!important;border-radius:8px;padding:8px 13px;background:white;border:1px solid #d7e3df;color:#183845;cursor:pointer}
[data-testid=stRadioOption][data-selected=true]{background:#133844;color:white;border-color:#133844}
[data-testid=stRadioOption] p{font-size:.91rem;font-weight:600;color:inherit}
[data-testid=stRadioOption]>div>div:first-child:not([data-testid=stMarkdownContainer]){display:none}
[data-testid=stRadioOption]:focus-within{outline:2px solid #0e897b}
.kpis{margin:6px 0 12px}.pair{margin:12px 0}.panel img{height:auto}
.kpi{display:flex;flex-direction:column;justify-content:center}.kpi b{font-size:clamp(17px,1.5vw,22px)}
</style>""",unsafe_allow_html=True)


def rich(s):
    st.markdown(s,unsafe_allow_html=True)


def csv(name):
    return pd.read_csv(DATA/(name+'.csv'))


@st.cache_resource
def cells():
    return load_cells()


def note(text):
    rich(f'<div class="insight">{text}</div>')


def cards(items):
    blocks = [f'<div class="kpi"><small>{name}</small><b style="color:{color}">{value}</b>'
              f'<em>{description}</em></div>' for name,value,description,color in items]
    rich('<div class="kpis">'+''.join(blocks)+'</div>')


def trend(weeks,values,metric,color=TEAL):
    # Draw labeled points and grid as a responsive SVG with no third-party JS.
    lo,hi = min(values),max(values)
    span = hi-lo or 1
    low = lo-.20*span
    high = hi+.22*span
    def y(v):
        return 16+148*(high-v)/(high-low)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 202" font-family="Arial,sans-serif">']
    for i in range(4):
        v = low+(high-low)*i/3
        label = f'{v:,.0f}' if abs(v)>100 else f'{v:.1f}'
        svg.append(f'<path d="M58 {y(v)}H498" stroke="#e6edeb"/><text x="51" y="{y(v)+4}" text-anchor="end" font-size="11" fill="#55707b">{label}</text>')
    if low<0<high:
        svg.append(f'<path d="M58 {y(0)}H498" stroke="#81949a" stroke-dasharray="4 4"/>')
    points = [(83+i*397/max(1,len(weeks)-1) if len(weeks)>1 else 275,y(v)) for i,v in enumerate(values)]
    line = ' '.join(f'{x},{z}' for x,z in points)
    svg.append(f'<polyline points="{line}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round"/>')
    for i,((x,z),w,v) in enumerate(zip(points,weeks,values)):
        svg.append(f'<circle cx="{x}" cy="{z}" r="4.4" stroke="white" stroke-width="1.6" fill="{color}"/>')
        if len(weeks)<=8 or i%2==1:
            svg.append(f'<text x="{x}" y="190" font-size="12" fill="#506973" text-anchor="middle">W{w}</text>')
        if i in [0,len(weeks)-1] and len(weeks)<13:
            label_y = z-14 if z<128 else z+17
            svg.append(f'<text x="{x}" y="{label_y}" font-size="12" font-weight="700" fill="{color}" stroke="white" stroke-width="3" paint-order="stroke" text-anchor="middle">{fmt(metric,v)}</text>')
    data = base64.b64encode((''.join(svg)+'</svg>').encode()).decode()
    return f'<img alt="Weekly {metric}" src="data:image/svg+xml;base64,{data}">'


def bars(table,key,metric):
    values = table[metric]
    low,high = min(0,min(values)),max(0,max(values))
    span = high-low or 1
    items = []
    for name,v in zip(table[key],values):
        left = (min(v,0)-low)*100/span
        width = abs(v)*100/span
        color = RED if v<0 else TEAL
        items.append(f'<div class="rowline"><span>{name}</span><div class="track">'
            f'<div class="bar" style="background:{color};left:{left}%;width:{width}%"></div>'
            f'</div><strong style="color:{color}">{fmt(metric,v)}</strong></div>')
    return '<div class="rows">'+''.join(items)+'</div>'


def panel(title,caption,chart):
    return f'<div class="panel"><div class="head">{title}</div><small>{caption}</small>{chart}</div>'


def pair(left,right):
    rich('<div class="pair">'+left+right+'</div>')


def week_label(w):
    first = date(2026,8,3)+timedelta(weeks=int(w)-1)
    return f'W{w} · {first:%d %b} – {first+timedelta(days=6):%d %b}'


def explore(economics=False):
    a,b,c,d = st.columns([1,1,1.35,1.05])
    city = a.selectbox('City',['All cities']+CITY)
    band = b.selectbox('Hour band',['Night','Day','Day + night'])
    period = c.selectbox('Week · 2026',['Since launch · W9–16','All 16 weeks','Before launch · W1–8']+
                         [week_label(w) for w in range(1,17)])
    group = d.selectbox('Experiment group',['Both groups','Control','Free delivery'])
    df = cells()
    if city in CITY:
        df = df[df.city==city]
    if band!='Day + night':
        df = df[df.band==band]
    if period.startswith('Since'):
        df = df[df.week>=9]
    elif period.startswith('Before'):
        df = df[df.week<9]
    elif period.startswith('W'):
        df = df[df.week==int(period.split(' ')[0][1:])]
    if group!='Both groups':
        df = df[df.arm==group.lower().replace(' ','_')]
    if df.empty:
        st.info('There were no night deliveries before W9. Choose Day or a week from launch onward.')
        return
    with st.expander('Drill down to a store or an hour'):
        s,h = st.columns(2)
        shop = s.selectbox('Store',['All stores']+sorted(df.store_id.unique()))
        if shop!='All stores':
            df = df[df.store_id==shop]
        hour = h.selectbox('Order hour · IST',['All hours']+[f'{x:02}:00' for x in sorted(df.hr.unique())])
        if hour!='All hours':
            df = df[df.hr==int(hour[:2])]
    m = metrics(df)
    notes = [f"{m['Buyers']:,} buyers",'Before refunds','Gross per order','After store cost','2+ orders / buyers','Within promise']
    values = [fmt(k,m[k]) for k in NAMES[:6]]
    if m['GMV']>=1e6:
        values[1] = f"₹{m['GMV']/1e6:.2f}M"
    cards([(k,v,n,RED if m[k]<0 else TEAL if k=='CM / order' else INK)
           for k,v,n in zip(NAMES,values,notes)])
    n = m['Orders']
    note(f"<b>{fmt('Total CM',m['Total CM'])} contribution</b> on {fmt('Net GMV',m['Net GMV'])} net GMV. "
         f"Refunds consumed {m['Refund rate']:.2f}% of GMV. "
         f"Store cost averaged ₹{df.fixed.sum()/n:.2f} per delivery.")
    if economics:
        parts = [('Gross basket','gmv'),('Discount','discount'),('Fee','fee'),('Net revenue','revenue'),
                 ('Rider','rider'),('Packaging','pack'),('Night store','fixed'),('Contribution','cm')]
        st.subheader('How a basket becomes contribution')
        st.caption('Revenue = 22% × (gross basket − discount) + fee. Contribution = revenue − rider − packaging − night store.')
        st.dataframe(pd.DataFrame([{'Item':k,'₹ per order':round(df[col].sum()/n,2),'₹ total':round(df[col].sum(),2)} for k,col in parts]),
                     hide_index=True,width='stretch')
        st.write(f"After also reversing 22% of refunds, contribution would be **{fmt('CM / order',(df.cm.sum()-.22*df.refund.sum())/n)}** per order.")
        st.caption('The store charge uses the entire store-night before any filtering. With one arm selected, it is a cost allocation. The experiment also compares variable contribution.')
    else:
        byweek = breakdown(df,'week')
        dim = 'city' if df.city.nunique()>1 else 'store_id' if df.store_id.nunique()>1 else 'hr'
        byplace = breakdown(df,dim).sort_values('CM / order',ascending=False)
        label = {'city':'city','store_id':'store','hr':'hour'}[dim]
        if dim=='hr':
            byplace['hr'] = byplace.hr.map(lambda x:f'{x:02}:00')
        left = panel('Weekly deliveries','Orders placed in IST · launch in W9',
                     trend(byweek.week.tolist(),byweek.Orders.tolist(),'Orders')) if len(byweek)>1 else panel(
                     'Orders by hour','Busiest hours in the selected week',bars(breakdown(df,'hr').sort_values('Orders',ascending=False).head(5),'hr','Orders'))
        pair(left,panel('Margin by '+label,'INR per delivered order · highest first',bars(byplace.head(7),dim,'CM / order')))
    cols = {'City':'city','Store':'store_id','Week':'week','Hour':'hr','Hour band':'band','Experiment group':'arm'}
    col1,col2 = st.columns([2,1])
    col1.markdown('### Explore the numbers')
    dim = col2.selectbox('Break down by',list(cols),index=1 if city in CITY else 0,label_visibility='collapsed')
    detail = breakdown(df,cols[dim]).rename(columns={cols[dim]:dim})
    if dim=='Week':
        detail[dim] = detail[dim].map(week_label)
    ordered = [dim]+NAMES
    display = detail[ordered].round(2).rename(columns={x:x+' %' for x in ['Repeat','On time','Refund rate']})
    st.dataframe(display,width='stretch',hide_index=True)
    st.caption('Amount columns use INR. Repeat counts buyers with at least two deliveries within each slice. Night runs from midnight to 03:59 IST. Pre-launch group labels reflect later assignment.')
    st.caption('Use the table toolbar to search, expand or download the breakdown.')


def experiment():
    st.subheader('More night orders, lower contribution')
    st.caption('Full experiment · 28 Sep – 22 Nov · 20,902 control and 21,098 free-delivery assignments, including non-buyers.')
    note('The waiver lifted night orders per user by <b>14.85%</b> (95% CI 9.99% to 19.72%). Variable contribution fell <b>₹12.48 per assigned user</b>.')
    w = csv('weeks')
    pair(panel('Weekly lift (%)','Free delivery vs control · orders per assigned user',trend(w.week.tolist(),w.lift.tolist(),'Lift')),
         panel('The effect faded','Additional weekly orders per 1,000 assigned users',
               '<p style="font-size:28px;font-weight:700;margin:20px 0 6px">25.2 → 3.0</p>First two vs last two weeks. The drop was 22.2 per 1,000 (95% CI 16.5 to 27.9). The last two weeks alone remain compatible with zero lift.'))
    table = csv('experiment')
    table.loc[table.metric=='Relative lift (%)',['control','free']] = float('nan')
    table['95% CI'] = [f'{r.lo:+.4f} to {r.hi:+.4f}' for r in table.itertuples()]
    table['p'] = table.p.map(lambda p:'<0.001' if p<.001 else f'{p:.3f}')
    display = table[['metric','control','free','diff','95% CI','p']].round(4).rename(
        columns={'metric':'Outcome','control':'Control','free':'Free delivery','diff':'Change','p':'p-value'})
    st.dataframe(display,hide_index=True,width='stretch')
    st.caption('Conversion means at least one night order. Differences are free minus control. Conversion and repeat differences use percentage points. Relative lift uses percent. Two-sided user-level tests, unadjusted for multiplicity. Ratio intervals use the delta method.')
    with st.expander('Randomization checks and interpretation'):
        st.write('The 50/50 split check returned p = 0.339. The city mix test returned p = 0.492. Free-delivery users had accounts 2.95 days newer (p = 0.009). Adjusting for tenure, city, prior orders and GMV gives +0.0968 orders per user, close to +0.0966 unadjusted.')
        st.dataframe(csv('balance').round(4),hide_index=True,width='stretch')
        st.write('Store costs are shared and depend on volume. Variable contribution is the cleaner test of a fee change at the same footprint. Ratios among buyers can change with the mix of buyers.')


def outlook():
    st.subheader('Plan for 14,152 night deliveries over four weeks')
    st.caption('Forecast origin 22 November 2026 · unchanged footprint and pricing mix')
    f,g = st.columns(2)
    f.dataframe(csv('forecast'),hide_index=True,width='stretch')
    g.dataframe(csv('backtest').round(2),hide_index=True,width='stretch')
    st.write('A flat forecast using the last week had the smallest mean absolute error in four rolling one-week tests. The range uses ±2 times that error as a planning scenario. Only eight launch weeks were observed.')
    st.subheader('Do night buyers order more during the day?')
    note('Night buyers averaged <b>3.439</b> daytime orders after launch. Everyone else averaged <b>3.437</b>. The gap was 0.002 orders (95% CI −0.069 to 0.073).')
    st.dataframe(csv('daytime')[['period','no_night','night_buyer','diff','lo','hi','p']].round(4),hide_index=True,width='stretch')
    st.caption('Both periods span eight weeks. The comparison includes zero orders and groups people by later behavior. Assignment to free delivery also showed no clear increase in day orders (p = 0.275).')


def chat():
    st.subheader('Ask the data')
    st.caption('Local, rule-based answers from the cleaned data. Each question starts with all cities, both bands and both arms since launch. Specify a week, city, group or band to narrow it.')
    if 'history' not in st.session_state:
        st.session_state.history = []
    prompt = None
    choices = ['Worst night margin by city','Mumbai night orders by week','Compare day and night AOV']
    for col,q in zip(st.columns(3),choices):
        if col.button(q,width='stretch'):
            prompt = q
    typed = st.chat_input('Ask about orders, GMV, margin, repeat, refunds or on-time delivery')
    prompt = typed or prompt
    if prompt:
        st.session_state.history = (st.session_state.history+[(prompt,ask(cells(),prompt))])[-8:]
    for q,a in st.session_state.history:
        st.chat_message('user').text(q)
        st.chat_message('assistant').markdown(a)


def answers():
    st.subheader('Twelve answers with executable SQL')
    st.caption('Full study definitions · questions 1, 10 and 11 use all 16 weeks. Other answers cover the eight launch weeks.')
    for a in json.loads((DATA/'answers.json').read_text(encoding='utf8')):
        with st.expander(f"{a['id']:02}   {a['question']}",expanded=a['id']==1):
            st.table(pd.DataFrame(a['result']).map(lambda x:str(x)))
            st.code(a['sql'],language='sql')
    st.markdown('### Cleaning checks')
    st.dataframe(csv('audit'),width='stretch',hide_index=True)


rich(f'<div class="mast"><div style="display:flex;align-items:center;gap:18px"><span class="moon"></span>'
     '<div><div class="brand">ZIPPTO &nbsp; / &nbsp; OPERATIONS</div><div class="title">Night Owl</div></div></div>'
     f'<div><a href="{REPORT}" target="_blank">CFO memo & report ↗</a><a href="{REPO}" target="_blank">GitHub ↗</a></div></div>')
pages = {'Overview':explore,'Economics':lambda:explore(True),'Experiment':experiment,
         'Outlook':outlook,'Ask the data':chat,'SQL answers':answers}
page = st.radio('View',list(pages),horizontal=True,label_visibility='collapsed')
pages[page]()
