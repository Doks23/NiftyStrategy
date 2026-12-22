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
// remove on the chart: click the line, then "✕ Remove"
const mid=async k=>{const q=await p.evaluate(k=>{const m=NOTES[cur].draws.find(z=>z.k===k),[x1,y1,x2,y2]=drXY(m);return [(x1+x2)/2,(y1+y2)/2]},k);await rect();return [r.x+q[0],r.y+q[1]]};
await p.mouse.click(...await mid('line'));await p.waitForTimeout(150);
const sel=await p.evaluate(()=>({k:DR.sel&&DR.sel.k,btn:!document.getElementById('dr-del').hidden}));
await p.click('#dr-sws [data-c="red"]');await p.waitForTimeout(150);
const lineCol=await p.evaluate(()=>({c:NOTES[cur].draws.find(m=>m.k==='line').c,def:DRDEF.line,bar:!document.getElementById('dr-bar').hidden,pressed:document.querySelector('#dr-sws [aria-pressed="true"]').dataset.c}));
await p.click('#dr-del');await p.waitForTimeout(200);
const afterBtn=await p.evaluate(()=>({ks:NOTES[cur].draws.map(m=>m.k),btn:!document.getElementById('dr-del').hidden,sel:DR.sel}));
const s0=await p.evaluate(()=>cur);await p.reload();await p.waitForTimeout(1800);
await p.evaluate(s=>{select(s);document.querySelector('.ws').scrollIntoView()},s0);await p.waitForTimeout(300);
const kept=await p.evaluate(s=>NOTES[s].draws.map(m=>m.k),s0);
// click inside the box, press Delete
await p.mouse.click(...await mid('box'));await p.waitForTimeout(150);const selBox=await p.evaluate(()=>DR.sel&&DR.sel.k);
await p.keyboard.press('Delete');await p.waitForTimeout(200);
const del=await p.evaluate(s=>NOTES[s].draws.map(m=>m.k),s0);
// a text note: click its text, it is selected, Delete removes it
await p.keyboard.press('t');await rect();await p.mouse.click(...at(0.45,0.35));await p.waitForTimeout(150);
await p.keyboard.type('remove');await p.keyboard.press('Shift+Enter');await p.keyboard.type('me');await p.keyboard.press('Enter');await p.waitForTimeout(300);
const tq=await p.evaluate(()=>{const m=NOTES[cur].marks[0];return [chart.timeScale().logicalToCoordinate(idxOf(C[cur],m.t))+15,S.cs.priceToCoordinate(m.p)+TXL]});await rect();
await p.mouse.click(r.x+tq[0],r.y+tq[1]);await p.waitForTimeout(150);
const txSel=await p.evaluate(()=>!!DR.sel&&DR.sel.txt==='remove\nme'&&!document.getElementById('dr-del').hidden);
await p.click('#dr-sws [data-c="green"]');await p.waitForTimeout(150);const txCol=await p.evaluate(()=>NOTES[cur].marks[0].c);
await p.keyboard.press('Delete');await p.waitForTimeout(200);
const txLeft=await p.evaluate(()=>NOTES[cur].marks.length);
console.log(JSON.stringify({lineCol,txCol,txSel,txLeft,errs,bxOn,lnOn,live,line,box,esc,sel,afterBtn,kept,selBox,del}));await b.close()})();
