const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{document.querySelector('.pitem[data-s="GABRIEL"]').click();document.querySelector('.ws').scrollIntoView();document.activeElement.blur()});await p.waitForTimeout(300);
const st=async()=>p.evaluate(()=>({FB,date:C[cur][FB]?.[0],range:chart.timeScale().getVisibleLogicalRange(),leg:document.getElementById('legend').textContent.slice(0,60),why:document.getElementById('why').textContent.slice(0,40)}));
await p.keyboard.press('ArrowLeft');await p.waitForTimeout(120);const s1=await st();
await p.keyboard.press('ArrowLeft');await p.waitForTimeout(120);const s2=await st();
await p.keyboard.press('ArrowRight');await p.waitForTimeout(120);const s3=await st();
await p.keyboard.press('Shift+ArrowLeft');await p.waitForTimeout(120);const s4=await st();
// hover then arrow: starts from hovered bar
const bb=await (await p.$('#chart')).boundingBox();await p.mouse.move(bb.x+bb.width*0.3,bb.y+bb.height*0.3);await p.waitForTimeout(150);
const hov=await p.evaluate(()=>FB);await p.keyboard.press('ArrowRight');await p.waitForTimeout(400);const s5=await st();
await p.screenshot({path:process.argv[3]});
// replay still steps bars, shift 10
await p.click('#rp-toggle');const r0=await p.evaluate(()=>rp.i);await p.evaluate(()=>document.activeElement.blur());await p.keyboard.press('ArrowRight');await p.keyboard.press('Shift+ArrowRight');const r1=await p.evaluate(()=>rp.i);
const d=(a,b)=>+(b.range.from-a.range.from).toFixed(3);
console.log(JSON.stringify({errs,s1:[s1.FB,s1.date,s1.leg.slice(19,40),s1.why],dFB:[s2.FB-s1.FB,s3.FB-s2.FB,s4.FB-s3.FB],dRange:[d(s1,s2),d(s2,s3),d(s3,s4)],hover:[hov,s5.FB],replay:[r0,r1]}));await b.close()})();
