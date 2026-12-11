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
// PP columns: the table cell agrees with ppTrade on that stock's latest PP
const pp=await p.evaluate(()=>{const tr=document.querySelector('.liverow'),c=tr.querySelectorAll('td'),s=tr.dataset.s,P=ppLive(C[s]);
 return {hdr:[...document.querySelectorAll('#live-table th')].slice(-2).map(x=>x.textContent),cell:c[c.length-1].textContent,want:P.lp?(!P.lp.t?'OPEN':P.lp.t.sl?'SL HIT':P.lp.t.win?'GREEN':'RED'):'—',
  rec:c[c.length-2].textContent,g:P.g,meta:document.getElementById('live-meta').textContent}});
await p.click('.liverow');await p.waitForTimeout(500);
const st=await p.evaluate(()=>({tab:location.hash,grp:GROUP,cur,list:document.querySelectorAll('.pitem').length,ret:document.getElementById('c-ret').textContent,
  tl:document.getElementById('timeline').innerText.split('\n')[0],checks:document.querySelectorAll('#r-checks li').length,read:document.getElementById('r-read').textContent.slice(0,40),
  thesis:document.getElementById('thesis').textContent.slice(0,40)}));
await p.evaluate(()=>document.querySelector('.ws').scrollIntoView());await p.waitForTimeout(200);
await p.screenshot({path:process.argv[4],clip:{x:0,y:0,width:1440,height:900}});
console.log(JSON.stringify({errs,rows,first,st,thesisBefore,pp}));await b.close()})();
