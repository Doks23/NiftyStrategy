const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.removeItem('winners-ind')}catch(e){}});await p.reload();await p.waitForTimeout(1800);
const py=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));const cmp={};
for(const s of Object.keys(py)){const js=await p.evaluate(s=>{const rows=C[s],g=barSignals(rows);return {mb:rows.filter((x,k)=>g.mb[k]).map(x=>x[0]),nr:rows.filter((x,k)=>g.nr[k]).map(x=>x[0])}},s);
 cmp[s]={mb:[js.mb.length,JSON.stringify(js.mb)===JSON.stringify(py[s].mb)],nr:[js.nr.length,JSON.stringify(js.nr)===JSON.stringify(py[s].nr)],mbDates:js.mb.slice(0,6)}}
await p.evaluate(()=>{select('GABRIEL');document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(400);
const colored=await p.evaluate(()=>S.cs.data().filter(d=>d.color).length);
await p.screenshot({path:process.argv[3]});
// hover a momentum-burst bar: legend names it
const leg=await p.evaluate(()=>{const k=S.SIG.mb.findIndex(Boolean);legend(k);return document.getElementById('legend').textContent.slice(0,140)});
// toggles
await p.click('[data-ind="mb"]');await p.click('[data-ind="nr"]');await p.waitForTimeout(150);const off=await p.evaluate(()=>S.cs.data().filter(d=>d.color).length);
await p.click('[data-ind="mb"]');await p.click('[data-ind="nr"]');
// replay: no coloured bar beyond the current bar
await p.click('#rp-toggle');await p.click('[data-jump="bo"]');await p.waitForTimeout(150);const rp=await p.evaluate(()=>({n:S.cs.data().length,i:rp.i}));
console.log(JSON.stringify({errs,cmp,colored,leg,off,rp},null,1));await b.close()})();
