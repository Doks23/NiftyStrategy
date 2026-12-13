const {chromium}=require('playwright');const fs=require('fs');
// PP VOL on the page = the 1-minute trades from pipeline/ppvol.py, with outcomes equal to the independent
// Python reference (every chart, every trade); legend, chips, replay (no look-ahead) and the toggle.
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.removeItem('winners-ind')}catch(e){}});await p.reload();await p.waitForTimeout(1800);
const py=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));const unplaced=py.__unplaced__;delete py.__unplaced__;
const js=await p.evaluate(names=>{const o={};for(const s of names){const rows=C[s];if(!rows)continue;const {idx,tr}=ppSignals(rows,s),n=rows.length;
 o[s]=idx.map(k=>{const t=ppTrade(rows,k,n-1,tr[k]);return [rows[k][0],t?(t.win?'G':'R'):null,t?Math.round(t.r*100)/100:null,t?t.slHit:null]})}return o},Object.keys(py));
let bad=[],trades=0;for(const s of Object.keys(py)){trades+=py[s].length;const a=JSON.stringify(js[s]),b2=JSON.stringify(py[s]);
 if(a!==b2){const i=(js[s]||[]).findIndex((x,i)=>JSON.stringify(x)!==JSON.stringify(py[s][i]));bad.push([s,(js[s]||[])[i],py[s][i]])}}
// a study chart with several trades, a decided one and a replay-pending one
const study=await p.evaluate(()=>A.filter(r=>r.tier!=='L').map(r=>r.stock));
const pick=Object.keys(py).filter(s=>study.includes(s)).sort((x,y)=>py[y].length-py[x].length)[0];
await p.evaluate(s=>{select(s);document.querySelector('.ws').scrollIntoView()},pick);await p.waitForTimeout(400);
const st=await p.evaluate(()=>({pp:S.markers.filter(m=>m.kind==='p').length,n:S.PP.idx.length,chip:document.getElementById('pp-chip').textContent,
 study:document.querySelector('[data-st="ppbo"]').textContent}));
const leg=await p.evaluate(()=>{const k=S.PP.idx[0];legend(k);return document.getElementById('legend').textContent.match(/PP VOL · PP1 \d\d:\d\d · trigger \d\d:\d\d \(#\d+\) · fill \d\d:\d\d · entry [\d.]+ · SL [\d.]+ \(-[\d.]+%\) → [^·]*(GREEN|RED)\)?/)?.[0]||null});
await p.screenshot({path:process.argv[3]});
// replay: a trade with no close below entry in its first 3 sessions reads pending 3 sessions in (no look-ahead)
const pend=await p.evaluate(s=>{const rows=C[cur],k=S.PP.idx.find(k=>k+3<rows.length&&[0,1,2,3].every(j=>rows[k+j][4]>=S.PP.tr[k].entry));if(k==null)return 'none';
 const o=ppTrade(rows,k,k+3,S.PP.tr[k]);return o===null},pick);
await p.click('[data-ind="pp"]');const off=await p.evaluate(()=>{legend(S.PP.idx[0]);return {leg:/PP VOL/.test(document.getElementById('legend').textContent),kept:JSON.parse(localStorage.getItem('winners-ind')).pp}});
await p.click('[data-ind="pp"]');
const chipNums=st.chip.match(/PP VOL trades (\d+): (\d+) green · (\d+) red(?: · (\d+) open)?/);
const want=py[pick].reduce((a,x)=>(x[1]==='G'?a.g++:x[1]==='R'?a.r++:a.o++,a),{g:0,r:0,o:0});
const chipOk=!!chipNums&&+chipNums[1]===py[pick].length&&+chipNums[2]===want.g&&+chipNums[3]===want.r&&+(chipNums[4]||0)===want.o;
console.log(JSON.stringify({errs,charts:Object.keys(py).length,trades,bad:bad.slice(0,5),nbad:bad.length,unplaced,pick,st,chipOk,leg,pend,off},null,1));await b.close()})();
