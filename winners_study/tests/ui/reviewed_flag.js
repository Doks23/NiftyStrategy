const {chromium}=require('playwright');
// "Mark reviewed" flags the stock, jumps to the next unreviewed one, counts progress,
// can hide reviewed stocks, survives a reload, and can be cleared.
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.removeItem('winners-reviewed')}catch(e){}});await p.reload();await p.waitForTimeout(1800);
const first=await p.evaluate(()=>{const s=order()[0];select(s);return s});
await p.click('#rv-btn');await p.waitForTimeout(200);
const a=await p.evaluate(()=>({cur,foot:document.getElementById('wl-rv').textContent,tick:!!document.querySelector('.pitem.rv'),btn:document.getElementById('rv-btn').textContent}));
await p.click('#rv-btn');await p.waitForTimeout(200);          // second stock reviewed too
await p.click('#wl-rv');await p.waitForTimeout(150);
const hid=await p.evaluate(f=>({firstListed:!!document.querySelector(`.pitem[data-s="${f}"]`),foot:document.getElementById('wl-rv').textContent}),first);
await p.screenshot({path:process.argv[3],clip:{x:0,y:0,width:900,height:420}});
await p.reload();await p.waitForTimeout(1600);
const kept=await p.evaluate(f=>{select(f);return {rev:!!REV[f],btn:document.getElementById('rv-btn').textContent}},first);
await p.click('#rv-btn');await p.waitForTimeout(150);
const cleared=await p.evaluate(f=>!REV[f],first);
await p.evaluate(()=>{try{localStorage.removeItem('winners-reviewed')}catch(e){}});
console.log(JSON.stringify({errs,first,a,hid,kept,cleared}));await b.close()})();
