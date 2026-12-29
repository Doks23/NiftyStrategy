const {chromium}=require('playwright');
// Industry 1M rank: bars, legend and key dates agree with the data, always from a session BEFORE the candle
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(2000);
const all=await p.evaluate(()=>{let n=0,bad=0,late=0,none=new Set();
 for(const s of Object.keys(C)){if(!irkAt(s,'2099-01-01')){none.add(s);continue}
  for(const x of C[s]){const q=irkAt(s,x[0]);if(!q)continue;n++;if(!(q.day<x[0]))late++;
   const k=IRK.days.findIndex(d=>d>=x[0]),j=(k<0?IRK.days.length:k)-1;if(q.r!==IRK.ind[IRK.of[s.replace(/ \(live\)$/,'')]].r[j])bad++}}
 return {n,bad,late,none:[...none]}});
const st=()=>p.evaluate(()=>({panes:chart.panes().length,bars:S.irk?S.irk.data().filter(d=>d.value!=null).length:0,leg:/1M rank/.test($('#legend').textContent)}));
const pick=await p.evaluate(()=>{const s=A.find(r=>C[r.stock]&&irkAt(r.stock,r.bo_date)&&irkAt(r.stock,r.bo_date).r&&r.tier!=='L').stock;select(s);const q=irkAt(s,A.find(r=>r.stock===s).bo_date);return {s,want:`#${q.r} of ${q.n}`}});
await p.waitForTimeout(500);const on=await st();
const bars=await p.evaluate(()=>{const rows=C[cur];return S.irk.data().filter(d=>d.value!=null).every(d=>{const q=irkAt(cur,d.time);return -d.value===q.r&&d.color===irkCol(q)})});
const tl=await p.evaluate(()=>[...document.querySelectorAll('#timeline .tl')][1].querySelector('.irk').textContent);
const chip1=await p.evaluate(()=>{const q=S.IR[C[cur].length-1];return !$('#c-irk').hidden&&$('#c-irk').textContent.includes(irkTxt(q))});
await p.click('[data-ind="irk"]');await p.waitForTimeout(300);const off=await st();const chip={ok:chip1,off:await p.evaluate(()=>$('#c-irk').hidden)};
await p.click('[data-ind="irk"]');await p.waitForTimeout(300);const back=await st();
await p.click('#vc-btn');await p.waitForTimeout(300);const vc=await p.evaluate(()=>({bars:S.irk.data().some(d=>d.value!=null),pane:S.irk.getPane().paneIndex()}));await p.click('#vc-btn');await p.waitForTimeout(300);
await p.click('#rp-toggle');await p.waitForTimeout(400);
const rp1=await p.evaluate(()=>{const i=rp.i;return {ok:S.irk.data().every(d=>d.time<=C[cur][i][0]),i}});
console.log(JSON.stringify({errs,all,pick,on,off,back,bars,tl,rp:rp1,vc,chip}));await b.close()})();
