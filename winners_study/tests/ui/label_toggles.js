const {chromium}=require('playwright');
// Labels / Results buttons hide the badge kinds independently, and the choice is remembered.
(async()=>{const b=await chromium.launch();const errs=[];const p=await b.newPage({viewport:{width:1440,height:1000}});
p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.argv[2]);await p.waitForTimeout(1800);
await p.evaluate(()=>{try{localStorage.removeItem('winners-ind')}catch(e){};select('KRISHANA');document.querySelector('.ws').scrollIntoView()});await p.waitForTimeout(300);
const clip={x:180,y:130,width:1250,height:560};
const px=async()=>{const s=await p.screenshot({clip});return s.length};
const on=await px();
await p.click('[data-ind="lbl"]');await p.waitForTimeout(200);const noLbl=await px();
await p.click('[data-ind="qlb"]');await p.waitForTimeout(200);const none=await px();
await p.screenshot({path:process.argv[3],clip});
const st=await p.evaluate(()=>({range:S.bh.data().length+S.bl.data().length,lbl:IND.lbl,qlb:IND.qlb,pressed:[document.querySelector('[data-ind="lbl"]').getAttribute('aria-pressed'),document.querySelector('[data-ind="qlb"]').getAttribute('aria-pressed')]}));
await p.reload();await p.waitForTimeout(1500);const kept=await p.evaluate(()=>({lbl:IND.lbl,qlb:IND.qlb}));
await p.evaluate(()=>{document.querySelector('[data-ind="lbl"]').click();document.querySelector('[data-ind="qlb"]').click()});
console.log(JSON.stringify({errs,changed:on!==noLbl&&noLbl!==none,st,kept}));await b.close()})();
