const {chromium}=require('playwright');const fs=require('fs');(async()=>{
const [,,html,out,N,speed]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
await p.goto('file://'+html);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(600);
const u=await p.evaluate(()=>document.querySelector('.u').offsetWidth);
const n=Math.max(1,Math.round(speed*N/30/u));const L=n*u;console.log('unit',u.toFixed(1),'units',n,'speed',(L/(N/30)).toFixed(1));
fs.mkdirSync(out,{recursive:true});
for(let i=0;i<N;i++){const x=-(i/N)*L;await p.evaluate(x=>{document.getElementById('m').style.transform=`translateX(${x}px)`},x);
await p.screenshot({path:`${out}/${String(i).padStart(4,'0')}.png`,omitBackground:true});}
await b.close()})()
