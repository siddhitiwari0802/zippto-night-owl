"""Render the case report. Text and page layout are specific to the v1.1 study."""
from pathlib import Path
import json
import pandas as pd
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'data'
ANS = json.loads((DATA/'answers.json').read_text())
assert ANS[0]['result'][0]['orders']==316981
base = Path('C:/Windows/Fonts')
if base.exists():
    faces = ['segoeui.ttf','segoeuib.ttf','consola.ttf']
else:
    base = Path('/usr/share/fonts/truetype/dejavu')
    faces = ['DejaVuSans.ttf','DejaVuSans-Bold.ttf','DejaVuSansMono.ttf']
for name,file in zip(['R','B','M'],faces):
    pm.registerFont(TTFont(name,str(base/file)))
W,H = 612,842
L,R = 42,570
C = canvas.Canvas(str(ROOT/'Night-Owl.pdf'),pagesize=(W,H),pageCompression=1)
C.setTitle('Zippto Night Owl | Delivery economics and the fee experiment')
C.setAuthor('Siddhi Tiwari')
ink='#112F3D'
light='#ECF3F0'
muted='#48636E'
white='#FFFFFF'
teal='#087368'
gold='#FFCA60'
red='#B73E30'
line='#DCE6E4'
fog='#F5F8F7'
repo='https://github.com/siddhitiwari0802/zippto-night-owl'
live='https://siddhitiwari0802.github.io/zippto-night-owl/'
def box(x,y,w,h,c,r=0):
    C.setFillColor(HexColor(c))
    C.roundRect(x,H-y-h,w,h,r,fill=1,stroke=0)
def txt(x,y,s,size=10,f='R',c=ink,right=False):
    s=str(s)
    C.setFont(f,size)
    C.setFillColor(HexColor(c))
    if right: C.drawRightString(x,H-y,s)
    else: C.drawString(x,H-y,s)
    a=pm.stringWidth(s,f,size)
    assert 0<=(x-a if right else x) and (x if right else x+a)<=W,(s,a,x)
def rule(y,x=L,end=R,c=line):
    box(x,y,end-x,.8,c)
def para(y,s,x=L,w=528,sz=10.8,gap=15.8,c=ink,f='R'):
    words=s.split()
    lines=[]
    cur=''
    for word in words:
        if pm.stringWidth((cur+' '+word).strip(),f,sz)>w:
            lines.append(cur)
            cur=''
        cur=(cur+' '+word).strip()
    for item in lines+[cur]:
        txt(x,y,item,sz,f,c)
        y+=gap
    return y
def link(x,y,label,url,color=teal):
    txt(x,y,label,9,'B',color)
    C.linkURL(url,(x,H-y-3,x+pm.stringWidth(label,'B',9),H-y+11),relative=0,thickness=0)
def head(page,tag,title,sub):
    global page_num
    page_num=page
    box(0,0,W,5,teal)
    txt(L,37,'ZIPPTO   /   NIGHT OWL',10,'B',teal)
    txt(R,37,tag.upper(),9,'B',muted,True)
    rule(50)
    size = min(24,526/pm.stringWidth(title,'B',1))
    txt(L,87,title,size,'B')
    para(110,sub,sz=10.5,c=muted)
def foot():
    rule(798)
    txt(L,817,'Siddhi Tiwari    /    Zippto v1.1    /    INR and IST',8.6,'R',muted)
    link(357,817,'Dashboard',live)
    link(421,817,'Source & SQL',repo)
    txt(R,817,f'{page_num:02}   /   08',8.8,'B',ink,True)
    C.showPage()
def sub(y,s):
    txt(L,y,s,14,'B')
def call(y,h,title,body):
    box(L,y,528,h,light,7)
    box(L,y,3,h,teal)
    txt(L+14,y+21,title,11,'B',teal)
    stop=para(y+38,body,x=L+14,w=498,sz=10.3,gap=14.3)
    if stop-12>y+h: print('Callout overflow',page_num,title,stop-12-y-h)
def table(y,labels,rows,positions,step=24,size=9.7,colors=None):
    box(L,y,528,step,ink,4)
    for i,(x,name) in enumerate(zip(positions,labels)):
        txt(x,y+step*.67,name,min(size,9.2),'B',white,i>0)
    y+=step
    for j,row in enumerate(rows):
        if j%2==0: box(L,y,528,step,fog)
        end=L
        for i,(x,val) in enumerate(zip(positions,row)):
            color=colors.get((j,i),ink) if colors else ink
            font='B' if i==0 or color!=ink else 'R'
            width=pm.stringWidth(str(val),font,size)
            if i and x-width<end+4: print('Close columns',page_num,val,round(x-width-end,1))
            txt(x,y+step*.66,val,size,font,color,i>0)
            end=x if i else x+width
        y+=step
    rule(y)
    return y
def df(name): return pd.read_csv(DATA/(name+'.csv'))

# 01 / Standalone one-page memo
page_num=1
box(0,0,W,210,ink)
box(0,0,W,5,gold)
txt(L,38,'ZIPPTO    /    NIGHT OWL',10.5,'B',gold)
txt(R,38,'CFO MEMO     /     28 SEP TO 22 NOV 2026',9,'B',white,True)
txt(L,84,'End the blanket fee waiver.',28,'B',white)
txt(L,120,'Keep a smaller paid night pilot.',27,'B',white)
para(154,'Retain paid service in Bengaluru and Mumbai for four weeks. Consolidate low-volume coverage in Gurugram and Hyderabad where the nightly cost can actually be removed. Hold expansion until the pilot covers its store costs.',w=513,sz=11.5,gap=16.2,c=white)
for x,value,label,color in [(L,'−₹6.32 lakh','Night contribution',red),(228,'−₹21.52','Per night delivery',red),(408,'+₹97.17','Per day delivery',teal)]:
    txt(x,249,value,21,'B',color)
    txt(x,267,label,10,'R',muted)
rule(286)
sub(313,'Three findings behind the decision')
points=[
('Store costs absorb the gross profit.', 'Each of 29,343 night deliveries left ₹48.71 after riders and packaging. Keeping 16 stores open for 56 nights cost ₹20.61 lakh, or ₹70.23 per delivery. At this mix, each store needs 47.2 orders per night to break even. It averaged 32.7.'),
('Two cities account for most of the loss.', 'Gurugram and Hyderabad lost ₹5.29 lakh together, 84% of the night shortfall. Their stores averaged just 23 orders per night. Bengaluru lost ₹1.77 per order and Mumbai lost ₹9.41. Both are closer to covering the cost of opening.'),
('The extra orders did not pay for free delivery.', 'Waiving ₹25 lifted night orders per assigned user by 14.85%, but cut variable contribution by ₹12.48 per user. The lift fell from 36.6% in the first week to roughly zero in the eighth. There was no clear gain in daytime orders.')]
for j,(title,text) in enumerate(points):
    y=345+j*90
    box(L,y-14,24,24,light,6)
    txt(L+6,y+2,f'0{j+1}',10,'B',teal)
    txt(80,y,title,11.6,'B')
    para(y+18,text,80,486,10.5,14.3)
rule(601)
sub(630,'What could change the call?')
para(651,'Closures save money only if staffing and store costs can be avoided. Longer routes could hurt service or shift orders to competitors. The experiment tested a fee waiver, so it cannot tell us how customers would respond to a closure or how long any habit would last.',sz=10.7)
call(703,77,'Four-week decision rule','Track total contribution by store-night, including empty nights. Expand only if each retained city covers its store costs over four weeks without lowering on-time delivery or increasing the refunded share of GMV versus its baseline.')
foot()

# 02 / Cleaning and coverage
head(2,'Data quality','From 340,249 records to 316,981 deliveries',
     'The raw file mixes purchases, cancellations and credits. Each record first gets a local time and a canonical city. The same event can then be recognized across systems.')
table(148,['Stage','Removed or set aside','Rows left'],[
    ['Raw order file','—','340,249'],['Collapse duplicate event IDs','3,702','336,547'],
    ['Exclude test events','900','335,647'],['Exclude cancellations','8,661','326,986'],
    ['Link refund credits separately','10,005','316,981'],['Limit to launch and later','143,255','173,726']],
    [53,419,558],25,10.0,{(4,2):teal,(5,2):teal})
sub(354,'Corrections before counting')
sections=[
('102,224 UTC timestamps','Legacy POS rows end in Z. Adding 5 hours 30 minutes puts them on the same clock as app rows. Ignoring this changes the band for 17,710 raw rows and the launch side for 201. Night includes 00:00 and excludes 04:00.'),
('102,359 nonstandard city labels','The store ID resolves 13 spellings to four cities, including BLR, Bangalore, Bombay, Gurgaon and Hyd. Every delivered order agrees with the customer and rider cities. No unmatched store was dropped.'),
('3,702 extra records','Only 1,133 are exact copies. After normalizing city and time, every repeated event ID agrees on all retained fields. The extras comprise 3,477 deliveries, 102 cancellations and 123 refunds. Of 917 raw test rows, 900 remain after this step.'),
('10,005 negative credits','Strip only the final -R on refunded IDs. Each credit links to one real delivery with the same buyer and store. Credits post six hours later, crossing the day/night boundary 4,303 times and the launch boundary 33 times. Attribute them to the purchase.')]
for i,(title,body) in enumerate(sections):
    y=384+i*83
    txt(L,y,title,11.1,'B',teal)
    para(y+17,body,sz=10.4,gap=14.5)
call(706,71,'Reconciliation','The post-launch split is 29,343 night plus 144,383 day deliveries. Checks found zero unmatched credits, invalid delivery times, missing assignments or missing cost slots. Row-level diagnostics are in data/audit.csv and data/cities.csv.')
foot()

# 03 / Profit bridge and city density
head(3,'Unit economics','The store bill turns a gain into a loss',
     'The cost sheet defines net revenue as 22% of gross merchandise value (GMV) after discounts, plus the delivery fee. This bridge uses per-order averages before rounding.')
b=df('bands').set_index('band')
bridge=[('Gross order value','aov'),('Discount on goods','discount'),('Goods margin at 22%','goods'),
        ('Delivery fee','fee'),('Net revenue','revenue'),('Rider cost','rider'),('Packaging','pack'),
        ('Before store costs','variable'),('Night store cost','fixed'),('Contribution','cm')]
table(144,['INR per delivery','Night','Day'],[[k]+[f'{b.loc[z,v]:,.2f}' for z in ['Night','Day']] for k,v in bridge],
      [53,425,558],20.5,9.8,{(9,1):red,(9,2):teal,(4,1):teal,(4,2):teal})
para(393,'Each enabled store costs ₹2,300 per night. The calendar contains 16 × 56 = 896 store-nights, including zero with no deliveries. The model splits cost across that store’s orders each night and separately expenses any empty night. All ₹2,060,800 reconcile.',sz=10.4,gap=14.4)
sub(460,'Where does demand cover the store bill?')
cities = df('city_band').set_index(['city','band'])
rows=[]
for city in ['Bengaluru','Mumbai','Gurugram','Hyderabad']:
    n=cities.loc[(city,'Night'),:]
    d=cities.loc[(city,'Day'),:]
    rows.append([city,f'{n.orders:,.0f}',f'{n.orders/224:.1f}',f'{2300/n.variable:.1f}',f'{n.cm:.2f}',f'{d.cm:.2f}'])
table(476,['City','Nights¹','Actual²','Needed²','Night CM','Day CM'],rows,
      [52,225,304,383,476,558],23,9.6,{(i,4):red for i in range(4)})
para(611,'¹ Night deliveries.   ² Orders per store-night, actual vs break-even at observed variable contribution. CM is INR per order. City and hour detail is available in data/hourly.csv.',sz=9.4,gap=13,c=muted)
para(658,'Midnight to 02:00 accounts for 21,077 deliveries, or 71.8% of night demand. Shortening hours saves little if the same flat store charge still applies. Test a smaller footprint first.',sz=10.5,gap=15)
call(705,74,'How refunds affect the conclusion','Net GMV and refund rates use linked credits. The supplied margin formula uses gross GMV less discounts. Reversing 22% of refunded GMV as well lowers night contribution to −₹24.36 per order and day contribution to ₹94.88. The decision holds.')
foot()

# 04 / Experiment
head(4,'Randomized experiment','Free delivery bought a short-lived lift',
     'The 42,000 assignments include everyone who placed zero night orders. The control group paid ₹25 per night order. Every free-delivery order paid ₹0. Assignment began on 28 September.')
sub(153,'Are the two groups comparable?')
para(174,'The split was 20,902 control and 21,098 free (50/50 test p = 0.339). City mix and pre-period orders looked similar (p = 0.492 and 0.826). Free accounts were 2.95 days newer (p = 0.009), a small standardized difference of 0.026. Adjusting for tenure, city, prior orders and GMV gives +0.0968 orders per person (robust 95% CI 0.0672 to 0.1264).',sz=10.4,gap=14.5)
e=df('experiment')
measures=[(0,'Conversion (%)',2),(1,'Orders / assigned',4),(3,'2+ orders / assigned (%)',2),
          (4,'Orders / night buyer',3),(5,'AOV (₹)',2),(6,'CM / order (₹)',2),(7,'CM / assigned (₹)',2),(8,'Variable CM / assigned (₹)',2)]
rows=[]
for i,name,p in measures:
    r=e.iloc[i]
    rows.append([name,f'{r.control:.{p}f}',f'{r.free:.{p}f}',f'{r["diff"]:+.{p}f}',
                 f'{r.lo:+.{p}f} to {r.hi:+.{p}f}', '<0.001' if r.p<.001 else f'{r.p:.3f}'])
table(244,['Night metric','Control','Free','Change','95% interval','p'],rows,[50,260,318,379,502,560],22,9.05,
      {(1,3):teal,(6,3):red,(7,3):red})
para(460,'Free minus control. Rate changes are percentage points. The primary outcome rose 14.85% relative to control (95% CI 9.99% to 19.72%). Conversion means at least one night purchase. The buyer-only average is descriptive because the waiver can change who orders.',sz=9.6,gap=13.4,c=muted)
sub(519,'The gap narrowed over eight weeks')
weeks=df('weeks')
for j,row in weeks.iterrows():
    x=53+j*65
    y=619
    h=abs(row.lift)*1.92
    box(x,y-h if row.lift>0 else y,46,max(h,1),teal if j<=1 else '#659F96',2)
    txt(x+1,y-h-6,f'{row.lift:.1f}%' if j<7 else '−0.03%',9,'B',ink)
    txt(x+13,637,f'W{int(row.week)}',9,'R',muted)
rule(620)
para(660,'Weekly orders per assigned user rose by 0.0252 in W9–10 and 0.0030 in W15–16. The late-minus-early difference was −0.0222 (95% CI −0.0279 to −0.0165, p < 0.001), using each user’s change. The late effect alone is uncertain (p = 0.229). Novelty is one possible explanation.',sz=10.3,gap=14.3)
para(724,'Inference uses two-sided Welch tests on independent users and user-level delta-method errors for ratios. Intervals are unadjusted. Treat secondary tests as exploratory. Shared store expenses depend on both groups’ orders, so use variable CM for the fee decision. A full rollout could change congestion, order mix and costs.',sz=9.45,gap=13.3,c=muted)
foot()

# 05 / Outlook and AI
head(5,'Demand and validation','Repeat use is real. Daytime growth is uncertain.',
     'Of 8,968 night buyers, 7,687 ordered at night at least twice. This is repeat use within the launch window. It does not measure how many would continue after the fee returns.')
sub(152,'Do night buyers also place more day orders?')
table(169,['Day orders / user','Night buyers','Others','Difference','95% interval'],[
    ['Before launch','3.454','3.399','+0.055','−0.016 to +0.126'],
    ['After launch','3.439','3.437','+0.002','−0.069 to +0.073'],
    ['Change','−0.015','+0.038','−0.053','−0.114 to +0.008']],[53,253,331,413,558],24,9.5)
para(286,'The groups include all 42,000 assigned users, even those with no daytime orders. Buyers self-select into nights. As a separate randomized check, free delivery raised day orders by an estimated 0.033 per user (95% CI −0.026 to 0.091, p = 0.275). Neither comparison gives clear evidence of extra daytime demand.',sz=10.5,gap=14.8)
sub(368,'Four-week planning forecast')
para(387,'At the 22 November cutoff, the simplest model performed best. Repeating the last observed week implies 14,152 night orders over the next four weeks if the pilot continues unchanged.',sz=10.5,gap=15)
f=df('forecast')
table(418,['Week starting','Point forecast','Low scenario','High scenario'],
      [[pd.Timestamp(r.monday).strftime('%d %b %Y'),f'{r.orders:,}',f'{r.low:,}',f'{r.high:,}'] for r in f.itertuples()],
      [54,299,426,556],21,9.6)
para(543,'Rolling one-week tests for W13–16 gave mean absolute errors of 55 orders for last week, 57 for a three-week mean, 118 for a linear trend and 150 for the expanding mean. The scenarios use ±110 orders, twice the winning error. Four tests cannot establish interval coverage or a seasonal pattern. Reforecast after any fee or footprint change.',sz=10.1,gap=14)
rule(608)
sub(635,'AI use and checks')
para(656,'Codex helped draft the SQL, write the Streamlit app and build the statistical checks. Its first direct ID join matched zero refunds. The source uses a trailing -R on credit IDs. Removing that suffix only for credits produced 10,005 matches, each with the same buyer and store as its original delivery.',sz=10.6,gap=14.5)
para(724,'A separate pandas implementation read the original ZIP, converted UTC using Asia/Kolkata, kept the last duplicate and calculated fixed costs from enabled stores and dates. It reproduced all 12 SQL answers and every city-by-band dashboard measure. The checks live in verify.py and test_app.py.',sz=10.3,gap=14.5)
foot()

# 06 to 08 / Every SQL query comes from the same executed JSON record as its answer.
def answer(a):
    i=a['id']
    rows=a['result']
    r=rows[0]
    if i==1: return [f"{r['orders']:,} delivered orders"]
    if i==2: return [f"{x['position']}.  {x['city']}     ₹{x['net_gmv_inr']:,.2f}" for x in rows]
    if i==3: return [f"{r['night_pct']:.4f}%   (29,343 of 173,726)"]
    if i in (4,5,6,9):
        col=list(r)[1]
        def val(x):
            v=x[col]
            return ('−' if v<0 else '')+f'₹{abs(v):,.2f}' if i in (4,6) else f'{v:.4f}%'
        return ['       /       '.join(x['band']+'  '+val(x) for x in rows)]
    if i==7: return [f"{r['city']}     −₹{abs(r['cm_per_order']):.2f} per delivery"]
    if i==8: return [f"{r['repeat_pct']:.4f}%   ({r['repeaters']:,} of {r['buyers']:,})"]
    if i==10: return [f"{r['duplicate_rows']:,} duplicate records"]
    if i==11: return [f"{r['utc_rows']:,} raw UTC records"]
    return [f"Free  {r['free_delivery']:.6f}     /     Control  {r['control']:.6f}     /     Lift  +{r['lift_pct']:.4f}%"]

for idx,(start,end,subtitle) in enumerate([
    (1,4,'Q1 uses all 16 weeks. Q2 to Q4 use delivered purchases placed from 28 September. Linked credits reduce net GMV. Gross order value remains the original basket.'),
    (5,8,'The ledger includes every launch delivery and any unallocated empty-night expense. The repeat denominator is customers with at least one delivered night order.'),
    (9,12,'Refunds are positive amounts in the cleaned view. Q10 and Q11 use the untouched file. The Q12 left join retains assigned users with zero orders.')]):
    head(6+idx,'Answer table   /   DuckDB SQL',f'Questions {start:02} to {end:02}',subtitle)
    items=ANS[start-1:end]
    total=sum(len(a['sql'].splitlines())*11.2+len(answer(a))*15.8+53 for a in items)
    extra=(604-total)/len(items)
    y=146
    for a in items:
        code=a['sql'].splitlines()
        result=answer(a)
        height=len(code)*11.2+len(result)*15.8+53+extra
        box(L,y,528,23,ink,4)
        txt(52,y+15,f"Q{a['id']:02}",9.5,'B',gold)
        txt(89,y+15,a['question'],10.2,'B',white)
        z=y+40
        for s in result:
            txt(54,z,s,11.3,'B',teal)
            z+=15.8
        box(L,z-9,528,11.2*len(code)+11,fog,4)
        fs=min(9.1,502/max(pm.stringWidth(s,'M',1) for s in code))
        for s in code:
            txt(54,z+4,s,fs,'M',ink)
            z+=11.2
        if z+4>y+height: print('Overlap',a['id'],z+4-y-height)
        y+=height
    rule(755)
    para(773,'Run build.py on the v1.1 ZIP. The exact statements are in sql/03_answers.sql. Cleaning and cost views are defined in sql/01_clean.sql and sql/02_economics.sql.',sz=9.4,gap=12,c=muted)
    foot()
C.save()
