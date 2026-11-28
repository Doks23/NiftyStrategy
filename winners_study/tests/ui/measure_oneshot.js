const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{document.querySelector('.pitem[data-s="GABRIEL"]').click();document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(300);
const bb=await (await p.$('#chart')).boundingBox();const at=(fx,fy)=>p.mouse.click(bb.x+bb.width*fx,bb.y+bb.height*fy);
const s=()=>p.evaluate(()=>({on:MS.on,pressed:document.getElementById('ms-toggle').getAttribute('aria-pressed'),box:!document.getElementById('ms-box').hidden,lab:document.getElementById('ms-lab').hidden?'':document.getElementById('ms-lab').textContent}));
await p.click('#ms-toggle');await at(.45,.42);await at(.8,.12);await p.waitForTimeout(150);const done=await s();
await p.screenshot({path:process.argv[3]});
await at(.6,.3);await p.waitForTimeout(150);const cleared=await s();
await at(.5,.3);await at(.7,.2);const noMeasure=await s();          // not armed: clicks do nothing
await p.keyboard.press('m');await at(.3,.3);await at(.5,.15);const second=await s();
await p.keyboard.press('Escape');const esc=await s();
await p.click('#ms-toggle');await at(.3,.3);await p.keyboard.press('Escape');const cancel=await s();
console.log(JSON.stringify({errs,done,cleared,noMeasure,second,esc,cancel}));await b.close()})();
