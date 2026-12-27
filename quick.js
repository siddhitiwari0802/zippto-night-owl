// Lightweight first view while the full in-browser Streamlit runtime downloads.
// All values come from the same filter cells as metrics.py.
const el = id => document.getElementById(id);
const app = el('full');
let active = false;
function openApp() {
  el('quick').hidden = true;
  app.style.visibility = 'visible';
  app.removeAttribute('inert');
  document.title = 'Night Owl · Zippto';
}
window.addEventListener('message', e => {
  if (e.origin !== location.origin || e.source !== app.contentWindow || e.data !== 'night-owl-ready') return;
  if (!active) openApp();
  el('status').textContent = 'Streamlit is ready. Open the full dashboard for the experiment, forecast, SQL and chat.';
  el('open').hidden = false;
  el('open').onclick = openApp;
});
const controls = ['city','band','week','arm','store','hour','by'];
const number = x => x.toLocaleString('en-US',{maximumFractionDigits:0});
const money = x => (x<0?'−':'')+'₹'+Math.abs(x).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
const pct = x => x.toFixed(2)+'%';
let cells = [];
function summarize(rows){
  let n=0,gmv=0,cm=0,onTime=0,refund=0,users=0,repeats=0;
  const seen=new Uint16Array(42000);
  for (const r of rows) {
    n+=r.orders; gmv+=r.gmv; cm+=r.cm; onTime+=r.onTime; refund+=r.refund;
    for (const key of r.keys) {
      if (++seen[key]===1) users++;
      if (seen[key]===2) repeats++;
    }
  }
  return {n,gmv,cm,users,refund,aov:gmv/n,margin:cm/n,repeat:100*repeats/users,ontime:100*onTime/n};
}
function addOptions(id,values) {
  const node=el(id),old=node.value;
  node.options.length=1;
  for (const value of values) node.add(new Option(value,value));
  if (values.includes(old)) node.value=old;
}
function show(){
  const [city,band,week,arm,store,hour,by]=controls.map(k=>el(k).value);
  const base=cells.filter(r=>(!city || r.city===city) && (!band || r.band===band)
    && (!arm || r.arm===arm) && (week==='launch'?r.week>=9:!week || r.week===+week));
  addOptions('store',[...new Set(base.map(r=>r.store))].sort());
  const atStore=base.filter(r=>!el('store').value || r.store===el('store').value);
  addOptions('hour',[...new Set(atStore.map(r=>r.hour))].sort());
  const rows=atStore.filter(r=>!el('hour').value || r.hour===el('hour').value);
  el('summary').hidden=!rows.length;
  el('empty').hidden=!!rows.length;
  if (!rows.length) return;
  const a=summarize(rows);
  const labels=[['Orders',number(a.n),number(a.users)+' buyers'],['GMV',a.gmv>=1e6?'₹'+(a.gmv/1e6).toFixed(2)+'M':money(a.gmv),'Before refunds'],
    ['AOV',money(a.aov),'Gross per order'],['CM / order',money(a.margin),'After store cost'],['Repeat',pct(a.repeat),'2+ orders / buyers'],['On time',pct(a.ontime),'Within promise']];
  el('numbers').innerHTML=labels.map(([k,v,d])=>'<section><span>'+k+'</span><b class="'+(v.startsWith('−')?'loss':'')+'">'+v+'</b><small>'+d+'</small></section>').join('');
  el('insight').textContent=money(a.cm)+' contribution on '+money(a.gmv-a.refund)+' net GMV. Refunds consumed '+pct(100*a.refund/a.gmv)+' of GMV.';
  const keys=[...new Set(rows.map(r=>r[by]))].sort((a,b)=>String(a).localeCompare(String(b),'en',{numeric:true}));
  const table=keys.map(key=>[key,summarize(rows.filter(r=>r[by]===key))]);
  const max=Math.max(...table.map(([,s])=>s.n));
  el('detail').innerHTML=table.map(([key,s])=>'<tr><th>'+(by==='week'?'W':'')+key+'</th><td><div class="order" style="--p:'+s.n/max*100+'%">'+number(s.n)+'</div></td><td>'+money(s.gmv)+'</td><td>'+money(s.aov)+'</td><td class="'+(s.cm<0?'loss':'gain')+'">'+money(s.margin)+'</td><td>'+pct(s.repeat)+'</td><td>'+pct(s.ontime)+'</td></tr>').join('');
  el('download').onclick=()=>{
    const csv=['Group,Orders,GMV,AOV,CM per order,Repeat %,On time %',...table.map(([k,s])=>[k,s.n,...[s.gmv,s.aov,s.margin,s.repeat,s.ontime].map(n=>n.toFixed(2))].join(','))].join('\n');
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
    link.download='zippto-breakdown.csv';
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  };
}
async function init(){
  const r=await fetch('data/cells.csv.gz');
  if (!r.ok) throw Error('Missing data');
  const buffer=await r.arrayBuffer();
  const plain=new Uint8Array(buffer)[0]===31?await new Response(new Blob([buffer]).stream().pipeThrough(new DecompressionStream('gzip'))).text():new TextDecoder().decode(buffer);
  // build.py generates a fixed unquoted schema with comma-free fields.
  cells=plain.trim().split(/\r?\n/).slice(1).map(line=>{
    const c=line.split(',');
    if(c.length!==18) throw Error('Unexpected cell schema');
    const bytes=Uint8Array.from(atob(c[17]),c=>c.charCodeAt(0));
    return {city:c[0],store:c[1],week:+c[2],hour:c[3].padStart(2,'0')+':00',band:c[4],arm:c[5],
      orders:+c[6],gmv:+c[7],refund:+c[9],cm:+c[15],onTime:+c[16],keys:new Uint16Array(bytes.buffer)};
  });
  for(let w=1;w<=16;w++)el('week').add(new Option('Week '+w,w));
  for(const k of controls)el(k).onchange=show;
  el('filters').disabled=false;
  el('waiting').hidden=true;
  show();
}
el('quick').addEventListener('pointerdown',()=>active=true);
el('quick').addEventListener('keydown',()=>active=true);
init().catch(()=>el('waiting').textContent='Waiting for the full Streamlit app. The PDF and SQL answers are available above.');
app.src='./streamlit.html';
