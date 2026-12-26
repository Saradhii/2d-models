// node work/zoom.mjs out.png "yaw,pitch,dist,y,x,fov[:clip:t:mood]" ...
import {open} from '../pipeline/shot.mjs';import fs from 'fs';
const [out,...v]=process.argv.slice(2),S=+(process.env.S||640);const {page,close}=await open(`work/test.html?w=${S}&h=${S}`);await page.waitForFunction('window.ready');await page.evaluate(async(u,f)=>{await load(u,{fur:f});window.sheet=document.createElement('canvas')},process.env.GLB||'/out/rabbit/rabbit.glb',process.env.FUR||'high');
const C=+(process.env.COLS||3);await page.evaluate((w,h)=>{sheet.width=w;sheet.height=h},Math.min(C,v.length)*S,Math.ceil(v.length/C)*S);
for(const [i,q] of v.entries()){const [a,n,t,m]=q.split(':');await page.evaluate((a,n,t,m,i,S,C)=>{if(n)at(n,+t,m||null);else still();look(...a);render(0xdcdcdc);sheet.getContext('2d').drawImage(document.querySelector('canvas'),(i%C)*S,Math.floor(i/C)*S)},a.split(',').map(Number),n,t,m,i,S,C)}
const d=await page.evaluate(()=>sheet.toDataURL('image/png'));fs.writeFileSync(out,Buffer.from(d.split(',')[1],'base64'));await close();
