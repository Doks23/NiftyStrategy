const {chromium}=require('playwright');
// Line tool: two clicks, label = % move and bar count; Box tool: two clicks, light fill; both persist and delete.
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.clear()}catch(e){}});await p.reload();await p.waitForTimeout(1800);
await p.evaluate(()=>{document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(300);
let r;const rect=async()=>{r=await p.$eval('#chart',e=>{const b=e.getBoundingClientRect();return {x:b.left,y:b.top,w:b.width,h:b.height}})};await rect();
const at=(fx,fy)=>[r.x+r.w*fx,r.y+r.h*fy];
await p.keyboard.press('l');const lnOn=await p.evaluate(()=>DR.mode);
await p.mouse.click(...at(0.35,0.55));await p.mouse.move(...at(0.5,0.4));await p.waitForTimeout(100);
const live=await p.evaluate(()=>!!DR.live);
await p.mouse.click(...at(0.6,0.3));await p.waitForTimeout(300);
const line=await p.evaluate(()=>{const m=NOTES[cur].draws[0],rows=C[cur];return {k:m.k,lab:drLabel(m),want:`${fmtPct((m.p2/m.p1-1)*100)} · ${Math.abs(idxOf(rows,m.t2)-idxOf(rows,m.t1))} bars`,bars:Math.abs(idxOf(rows,m.t2)-idxOf(rows,m.t1)),off:DR.mode===null}});
await p.click('#bx-btn');await rect();const bxOn=await p.evaluate(()=>DR.mode);await p.mouse.click(...at(0.2,0.45));await p.mouse.click(...at(0.3,0.3));await p.waitForTimeout(300);
const box=await p.evaluate(()=>{const d=NOTES[cur].draws;return {n:d.length,k:d[1].k,li:document.querySelectorAll('#nt-marks li').length,pen:!!document.querySelector(`.pitem[data-s="${cur}"] .ntt`)}});
await p.screenshot({path:process.argv[3],clip:{x:0,y:0,width:1440,height:1000}});
// Esc cancels a half-drawn line and leaves nothing behind
await p.keyboard.press('l');await p.mouse.click(...at(0.4,0.5));await p.keyboard.press('Escape');const esc=await p.evaluate(()=>({mode:DR.mode,n:NOTES[cur].draws.length}));
const s0=await p.evaluate(()=>cur);await p.reload();await p.waitForTimeout(1800);
const kept=await p.evaluate(s=>{select(s);return NOTES[s].draws.map(m=>m.k)},s0);
await p.evaluate(()=>[...document.querySelectorAll('#nt-marks button')].find(x=>/Delete Line/.test(x.getAttribute('aria-label')))?.click());await p.waitForTimeout(200);
const del=await p.evaluate(s=>NOTES[s].draws.map(m=>m.k),s0);
console.log(JSON.stringify({errs,bxOn,lnOn,live,line,box,esc,kept,del}));await b.close()})();
