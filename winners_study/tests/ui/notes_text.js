const {chromium}=require('playwright');
// PP entry/SL lines follow the hovered PP; notes save per stock; the T tool pins a note on the chart.
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.clear()}catch(e){}});await p.reload();await p.waitForTimeout(1800);
// the stock with the most PP VOL trades; focus = the latest trade at or before the cursor, until the next trade
const PK=await p.evaluate(()=>Object.keys(C).filter(s=>!/\(live\)/.test(s)).map(s=>[s,ppSignals(C[s],s).idx]).filter(x=>x[1].length>1&&x[1][1]-x[1][0]>1).sort((a,b)=>b[1].length-a[1].length)[0][0]);
await p.evaluate(s=>{select(s);document.querySelector('.ws').scrollIntoView()},PK);await p.waitForTimeout(400);
const focus=await p.evaluate(()=>{const k=S.PP.idx[0];legend(k);const a=S.ppFocus;legend(k+1);const b2=S.ppFocus;legend(k-1);return [a===k,b2===k,S.ppFocus]});
const line=await p.evaluate(()=>{const k=S.PP.idx[0];chart.timeScale().setVisibleLogicalRange({from:k-30,to:k+20});legend(k);return S.PP.tr[k].entry>0&&S.PP.tr[k].sl<S.PP.tr[k].entry});await p.waitForTimeout(300);
await p.screenshot({path:process.argv[3],clip:{x:0,y:0,width:1440,height:1000}});
// free-text notes
await p.fill('#nt-text','Watch the 560 support');await p.waitForTimeout(1200);
const saved=await p.evaluate(()=>JSON.parse(localStorage.getItem('winners-notes')||'{}').VENUSREM?.text);
// text tool: T, click the chart, type, Enter
await p.evaluate(()=>{document.activeElement.blur();document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(200);await p.keyboard.press('t');const box=await p.$eval('#chart',e=>{const r=e.getBoundingClientRect();return {x:r.left+r.width*0.6,y:r.top+r.height*0.3}});
await p.mouse.click(box.x,box.y);await p.waitForTimeout(150);
await p.keyboard.type('base breakout here');await p.keyboard.press('Enter');await p.waitForTimeout(300);
const mk=await p.evaluate(()=>({n:NOTES.VENUSREM.marks.length,li:document.querySelectorAll('#nt-marks li').length,txt:NOTES.VENUSREM.marks[0]?.txt,on:TX.on,pen:!!document.querySelector('.pitem[data-s="VENUSREM"] .ntt')}));
await p.screenshot({path:process.argv[4],clip:{x:0,y:0,width:1440,height:1000}});
await p.reload();await p.waitForTimeout(1800);
const kept=await p.evaluate(()=>{select('VENUSREM');return {text:document.getElementById('nt-text').value,marks:NOTES.VENUSREM.marks.length}});
await p.evaluate(()=>document.querySelector('#nt-marks button')?.click());await p.waitForTimeout(200);
const del=await p.evaluate(()=>NOTES.VENUSREM.marks.length);
console.log(JSON.stringify({errs,line,focus,saved,mk,kept,del}));await b.close()})();
