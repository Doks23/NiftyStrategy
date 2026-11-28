const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const errs=[];const ctx=await b.newContext({viewport:{width:1440,height:1000},colorScheme:'dark',acceptDownloads:true});const p=await ctx.newPage();
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{select('GABRIEL');document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(300);
const bb=await (await p.$('#chart')).boundingBox();
await p.click('#ms-toggle');await p.mouse.click(bb.x+bb.width*.45,bb.y+bb.height*.42);await p.mouse.click(bb.x+bb.width*.8,bb.y+bb.height*.12);
const before=await p.evaluate(()=>({range:chart.timeScale().getVisibleLogicalRange(),bg:css('--sheet')}));
const [dl]=await Promise.all([p.waitForEvent('download',{timeout:20000}),p.click('#pr-btn')]);
const path=process.argv[3];await dl.saveAs(path);
await p.waitForTimeout(400);
const after=await p.evaluate(()=>({range:chart.timeScale().getVisibleLogicalRange(),bg:css('--sheet'),theme:document.documentElement.getAttribute('data-theme'),msg:document.getElementById('pr-msg').textContent,box:!document.getElementById('ms-box').hidden}));
// also dump the composed page image for a visual check
const png=await p.evaluate(async()=>{const img=await chartImage();return composePage(img).toDataURL('image/png')});
fs.writeFileSync(process.argv[4],Buffer.from(png.split(',')[1],'base64'));
console.log(JSON.stringify({errs,file:dl.suggestedFilename(),size:fs.statSync(path).size,before,after}));await b.close()})();
