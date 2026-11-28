const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];
const ctx=await b.newContext({viewport:{width:1440,height:1000}});const p=await ctx.newPage();
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{document.querySelector('.pitem[data-s="GABRIEL"]').click();document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(300);
const leg1=await p.$eval('#legend',e=>e.textContent);
// independent EMA check on GABRIEL closes (SMA-seeded, like TradingView)
const emaChk=await p.evaluate(()=>{const c=C.GABRIEL.map(x=>x[4]);const k=2/11;let e=c.slice(0,10).reduce((a,b)=>a+b)/10;for(let i=10;i<c.length;i++)e=c[i]*k+e*(1-k);return [e.toFixed(2),S.E10[c.length-1].toFixed(2)]});
await p.click('[data-ind="e10"]');await p.waitForTimeout(150);
const st=await p.evaluate(()=>({vis:S.e10.options().visible,pressed:document.querySelector('[data-ind="e10"]').getAttribute('aria-pressed'),leg:document.getElementById('legend').textContent.includes('EMA10')}));
await p.screenshot({path:process.argv[3]});
await p.reload();await p.waitForTimeout(1500);
const persisted=await p.evaluate(()=>({ind:IND,vis:S.e10.options().visible}));
await p.evaluate(()=>{document.querySelector('[data-ind="e10"]').click()}); // restore
await p.click('#rp-toggle');await p.keyboard.press('ArrowRight');const rpok=await p.evaluate(()=>S.e10.data().length===rp.i+1-9);
console.log(JSON.stringify({errs,leg1:leg1.slice(0,170),emaChk,st,persisted,rpok}));await b.close()})();
