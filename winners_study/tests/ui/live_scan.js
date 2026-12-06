const {chromium}=require('playwright');
// Live-scan section renders, a row opens the candidate in the "Live scan" group with live
// header/timeline/checklist, and the 2025 summaries stay on the winners.
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
const has=await p.evaluate(()=>!!LIVE);
if(!has){console.log(JSON.stringify({errs,skipped:true}));await b.close();return}
await p.click('[data-tab="live"]');await p.waitForTimeout(200);await p.evaluate(()=>document.getElementById('live-sec').scrollIntoView());await p.waitForTimeout(200);
await p.screenshot({path:process.argv[3],clip:{x:0,y:0,width:1440,height:900}});
const thesisBefore=await p.$eval('#thesis',e=>e.textContent.slice(0,40));
const rows=await p.$$eval('.liverow',r=>r.length);
const first=await p.$eval('.liverow',r=>r.dataset.s);
await p.click('.liverow');await p.waitForTimeout(500);
const st=await p.evaluate(()=>({tab:location.hash,grp:GROUP,cur,list:document.querySelectorAll('.pitem').length,ret:document.getElementById('c-ret').textContent,
  tl:document.getElementById('timeline').innerText.split('\n')[0],checks:document.querySelectorAll('#r-checks li').length,read:document.getElementById('r-read').textContent.slice(0,40),
  thesis:document.getElementById('thesis').textContent.slice(0,40)}));
await p.evaluate(()=>document.querySelector('.ws').scrollIntoView());await p.waitForTimeout(200);
await p.screenshot({path:process.argv[4],clip:{x:0,y:0,width:1440,height:900}});
console.log(JSON.stringify({errs,rows,first,st,thesisBefore}));await b.close()})();
