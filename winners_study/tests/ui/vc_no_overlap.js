const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.removeItem('winners-ind')}catch(e){};select('QPOWER');document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(300);
await p.click('#vc-btn');await p.waitForTimeout(400);
// overlap check: every pair of neighbouring bodies must not intersect
const ov=await p.evaluate(()=>{const rows=C[cur],ts=chart.timeScale(),vr=ts.getVisibleLogicalRange(),a=Math.ceil(vr.from),b=Math.min(rows.length-1,Math.floor(vr.to));
 const sp=ts.logicalToCoordinate(a+1)-ts.logicalToCoordinate(a);let bad=0,max=0;
 const w=k=>{const r=rows[k],rel=r[8]?r[5]/r[8]:1;return Math.max(1,sp*0.92*(0.15+0.85*Math.min(1,rel/2.5)))};
 for(let k=a;k<b;k++){const gap=sp-(w(k)+w(k+1))/2;if(gap<0)bad++;max=Math.max(max,w(k)/sp)}return {sp:+sp.toFixed(1),bad,maxShare:+max.toFixed(2)}});
await p.evaluate(()=>{const k=idxOf(C[cur],'2025-04-08');chart.timeScale().setVisibleLogicalRange({from:k-35,to:k+35})});await p.waitForTimeout(300);
await p.screenshot({path:process.argv[3],clip:{x:180,y:130,width:1250,height:740}});
console.log(JSON.stringify({errs,ov}));await b.close()})();
