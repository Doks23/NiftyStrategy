const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const errs=[];
async function run(scheme,w,h,out,replay){
 const p=await b.newPage({viewport:{width:w,height:h},colorScheme:scheme});
 p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
 await p.evaluate(()=>{document.querySelector('.pitem[data-s="GABRIEL"]').click();document.querySelector('.ws').scrollIntoView()});
 if(replay){await p.click('#rp-toggle');await p.click('[data-jump="bo"]');await p.keyboard.press('ArrowRight');}
 await p.waitForTimeout(400);
 const ov=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
 await p.screenshot({path:out});await p.close();return ov}
const o1=await run('light',1440,900,process.argv[3],false);
const o2=await run('dark',1440,900,process.argv[4],true);
const o3=await run('light',400,860,process.argv[5],true);
console.log(JSON.stringify({errs,overflow:[o1,o2,o3]}));await b.close()})();
