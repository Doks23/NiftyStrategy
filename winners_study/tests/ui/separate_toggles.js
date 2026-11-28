const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.removeItem('winners-ind')}catch(e){};select('GABRIEL');document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(300);
const v=()=>p.evaluate(()=>({e10:S.e10.options().visible,e20:S.e20.options().visible,ie10:S.ie10.options().visible,ie20:S.ie20.options().visible,rg:S.rg.options().visible}));
const a=await v();
await p.click('[data-ind="e10"]');const b1=await v();          // stock EMA 10 off, index untouched
await p.click('[data-ind="ie20"]');const c=await v();          // index EMA 20 off, stock untouched
await p.screenshot({path:process.argv[3]});
await p.reload();await p.waitForTimeout(1500);const d=await v();  // remembered
await p.evaluate(()=>{document.querySelector('[data-ind="e10"]').click();document.querySelector('[data-ind="ie20"]').click()});
console.log(JSON.stringify({errs,a,b1,c,d}));await b.close()})();
