const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const errs=[];const ctx=await b.newContext({viewport:{width:1440,height:1000},acceptDownloads:true});const p=await ctx.newPage();
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.removeItem('winners-ind')}catch(e){};select('GABRIEL');document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(300);
const st=()=>p.evaluate(()=>({panes:chart.panes().length,vc:IND.vc,pressed:document.getElementById('vc-btn').getAttribute('aria-pressed'),volVis:S.vol.options().visible,ixVis:S.ix.options().visible,range:chart.timeScale().getVisibleLogicalRange()}));
const s0=await st();
await p.click('#vc-btn');await p.waitForTimeout(400);const s1=await st();
await p.screenshot({path:process.argv[3]});
// zoom into the breakout area for a closer look
await p.evaluate(()=>{const k=idxOf(C[cur],'2025-03-21');chart.timeScale().setVisibleLogicalRange({from:k-45,to:k+30})});await p.waitForTimeout(300);
await p.screenshot({path:process.argv[4]});
await p.reload();await p.waitForTimeout(1600);await p.evaluate(()=>{select('GABRIEL')});const s2=await st();   // remembered
await p.click('#rp-toggle');await p.click('[data-jump="bo"]');await p.waitForTimeout(200);const rp=await p.evaluate(()=>({i:rp.i,last:S.lastI}));await p.click('#rp-toggle');
const [dl]=await Promise.all([p.waitForEvent('download',{timeout:20000}),p.click('#pr-btn')]);await dl.saveAs(process.argv[5]);
await p.click('#vc-btn');await p.waitForTimeout(300);const s3=await st();
console.log(JSON.stringify({errs,s0,s1,s2,rp,s3}));await b.close()})();
