const {chromium}=require('playwright');
// Drawings when notes live in the page database: every save comes back as a snapshot of NEW objects.
// The selection must survive that, so a second colour pick and Remove still act on the item.
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.addInitScript(()=>{const store={},subs={};
 const snap=c=>({metadata:{fromCache:false,hasPendingWrites:false},docs:Object.entries(store[c]||{}).map(([id,v])=>({id,data:()=>JSON.parse(v)}))});
 const fire=c=>setTimeout(()=>(subs[c]||[]).forEach(f=>f(snap(c))),20);
 const db={collection:c=>({doc:id=>({set:async v=>{(store[c]=store[c]||{})[id]=JSON.stringify(v);fire(c)},delete:async()=>{delete (store[c]||{})[id];fire(c)}}),
  onSnapshot:f=>{(subs[c]=subs[c]||[]).push(f);fire(c);return ()=>{}}})};
 window.__store=store;window.claude={use:async n=>n==='db'?db:null}});
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(2000);
await p.evaluate(()=>document.querySelector('.ws').scrollIntoView());await p.waitForTimeout(300);
const r=await p.$eval('#chart',e=>{const q=e.getBoundingClientRect();return {x:q.left,y:q.top,w:q.width,h:q.height}});const at=(a,c)=>[r.x+r.w*a,r.y+r.h*c];
const saved=()=>p.evaluate(()=>{const v=Object.values(window.__store.notes||{}).map(x=>JSON.parse(x))[0];return v?{d:(v.draws||[]).map(m=>m.c||'def'),t:(v.marks||[]).map(m=>m.c||'def')}:null});
await p.keyboard.press('l');await p.mouse.click(...at(0.3,0.45));await p.mouse.click(...at(0.5,0.3));await p.waitForTimeout(300);
const q=await p.evaluate(()=>{const [a,b2,c,d]=drXY(NOTES[cur].draws[0]);return [(a+c)/2,(b2+d)/2]});
await p.mouse.click(r.x+q[0],r.y+q[1]);await p.waitForTimeout(150);
await p.click('#dr-sws [data-c="red"]');await p.waitForTimeout(300);const c1=await saved();
await p.click('#dr-sws [data-c="green"]');await p.waitForTimeout(300);const c2=await saved();
await p.click('#dr-del');await p.waitForTimeout(300);const gone=await saved();
console.log(JSON.stringify({errs,c1,c2,gone}));await b.close()})();
