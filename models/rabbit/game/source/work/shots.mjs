import {open} from '../pipeline/shot.mjs';import fs from 'fs';
const glb=process.argv[2]||'/out/rabbit/rabbit.glb',what=(process.argv[3]||'views').split(',');
const {page,close}=await open('work/test.html');await page.waitForFunction('window.ready',{timeout:60000});await page.evaluate(async u=>{await load(u,{})},glb);
const save=async(n)=>{const d=await page.evaluate(()=>document.querySelector('canvas').toDataURL('image/png'));fs.writeFileSync(n,Buffer.from(d.split(',')[1],'base64'))};
if(what.includes('views')){await page.evaluate(()=>still());for(const v of ['front','side','back']){console.log(v,await page.evaluate(v=>{drawCam(v);return render()},v));await save(`look/w_${v}.png`)}
 for(const y of [35,-35,-65,145]){await page.evaluate(y=>{look(y);render(0xdcdcdc)},y);await save(`look/w_yaw${y}.png`)}}
await close();
