const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];const ctx=await b.newContext({viewport:{width:1440,height:1000},acceptDownloads:true});const p=await ctx.newPage();
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.removeItem('winners-ind')}catch(e){};select('GABRIEL');document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(300);
const st=()=>p.evaluate(()=>({panes:chart.panes().length,vol:S.vol.options().visible,ix:S.ix.options().visible,rg:S.rg.options().visible,rgMk:S.rgMk?S.rgMk.markers().length:null,ixMk:S.ixMk.markers().length,range:JSON.stringify(chart.timeScale().getVisibleLogicalRange())}));
const a=await st();
await p.click('[data-ind="vol"]');await p.waitForTimeout(300);const b1=await st();
await p.click('[data-ind="ixp"]');await p.waitForTimeout(300);const c=await st();
await p.screenshot({path:process.argv[3]});
await p.click('[data-ind="vol"]');await p.waitForTimeout(300);const d=await st();   // volume back, index still hidden
await p.screenshot({path:process.argv[4]});
await p.reload();await p.waitForTimeout(1600);await p.evaluate(()=>select('GABRIEL'));const e=await st();   // remembered
await p.click('#rp-toggle');await p.click('[data-jump="bo"]');await p.waitForTimeout(150);const rp=await p.evaluate(()=>{const t=C[cur][rp.i][0];return S.rg.data().at(-1).time===t&&(S.rgMk?S.rgMk.markers().every(m=>m.time<=t):true)});await p.click('#rp-toggle');
const [dl]=await Promise.all([p.waitForEvent('download',{timeout:20000}),p.click('#pr-btn')]);await dl.saveAs(process.argv[5]);
await p.click('[data-ind="ixp"]');await p.waitForTimeout(300);const f=await st();
console.log(JSON.stringify({errs,a,b1,c,d,e,rp,f},null,0));await b.close()})();
