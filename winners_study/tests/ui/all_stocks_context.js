const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];
const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>document.querySelector('.pitem[data-s="GABRIEL"]').click());
await p.evaluate(()=>document.querySelector('.dayrow').click());await p.waitForTimeout(800);
await p.evaluate(()=>document.querySelector('.ws').scrollIntoView());await p.waitForTimeout(200);
await p.screenshot({path:process.argv[3]});
await p.evaluate(()=>document.querySelector('.info2').scrollIntoView());await p.waitForTimeout(200);
await p.screenshot({path:process.argv[4]});
const agg=await p.evaluate(()=>window.__rsAgg);
// all stocks render without error
const bad=await p.evaluate(()=>{const o=[];for(const r of A){try{select(r.stock);rsStory(r.stock)}catch(e){o.push(r.stock+':'+e.message)}}return o});
await p.click('#rp-toggle');await p.keyboard.press('ArrowRight');
const ro=await p.$eval('#readout',e=>e.textContent.slice(0,200));
console.log(JSON.stringify({errs,agg,bad,ro}));await b.close()})();
