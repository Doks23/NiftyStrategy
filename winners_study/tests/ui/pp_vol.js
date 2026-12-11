const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.removeItem('winners-ind')}catch(e){}});await p.reload();await p.waitForTimeout(1800);
const py=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));const cmp={};
for(const s of Object.keys(py)){const js=await p.evaluate(s=>{const rows=C[s],{idx}=ppSignals(rows),n=rows.length;return idx.map(k=>{const o=ppTrade(rows,k,n-1);return [rows[k][0],o?(o.win?'G':'R'):null]})},s);
 cmp[s]=[js.length,JSON.stringify(js)===JSON.stringify(py[s])]}
await p.evaluate(()=>{select('GABRIEL');document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(400);
const st=await p.evaluate(()=>({pp:S.markers.filter(m=>m.kind==='p').length,chip:document.getElementById('pp-chip').textContent,bo:(document.getElementById('pp-bo')||{}).textContent,
 study:document.querySelector('[data-st="ppbo"]').textContent}));
const leg=await p.evaluate(()=>{const k=S.PP.idx[0];legend(k);return document.getElementById('legend').textContent.match(/PP VOL[^%]*%[^)]*\)/)?.[0]});
await p.screenshot({path:process.argv[3]});
// replay: a PP fewer than 10 sessions before the cursor is pending (no look-ahead)
await p.click('#rp-toggle');const pend=await p.evaluate(()=>{const k=S.PP.idx[3];rp.i=k+3;render(k+3);legend(k);return S.PP.idx.slice(0,40).some(j=>{if(j+3>=C[cur].length)return false;rp.i=j+3;render(j+3);legend(j);return /pending/.test(document.getElementById('legend').textContent)})||/pending/.test(document.getElementById('legend').textContent)});
await p.click('#rp-toggle');
// toggle off hides legend text and persists
await p.click('[data-ind="pp"]');const off=await p.evaluate(()=>{legend(S.PP.idx[0]);return {leg:/PP VOL/.test(document.getElementById('legend').textContent),kept:JSON.parse(localStorage.getItem('winners-ind')).pp}});
await p.click('[data-ind="pp"]');
const ven=await p.evaluate(()=>{select('VENUSREM');const rows=C[cur],k=idxOf(rows,'2025-11-14');legend(k);return {pp:S.PP.pp[k],o:ppOut(k,rows.length-1),leg:document.getElementById('legend').textContent.match(/PP VOL[^)]*\)/)?.[0]}});
console.log(JSON.stringify({errs,cmp,st,leg,pend,off,ven},null,1));await b.close()})();
