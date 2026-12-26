// node work/moves.mjs out.png yaw "walk:0,.1,.2,.3" "idle:0::happy" ...   one row per movement
import {open} from '../pipeline/shot.mjs';import fs from 'fs';import {execFileSync} from 'child_process';
const [out,yaw,...rows]=process.argv.slice(2),S=+(process.env.S||340),fur=process.env.FUR||'low';
const {page,close}=await open(`work/test.html?w=${S}&h=${S}`);await page.waitForFunction('window.ready');await page.evaluate(async(u,f)=>{await load(u,{fur:f})},process.env.GLB||'/out/rabbit/rabbit.glb',fur);
const view=(process.env.VIEW||'4,4.6,.5,0,17').split(',').map(Number);
await page.evaluate(()=>{window.sheet=document.createElement('canvas')});
const plan=rows.map(r=>{const [n,t,m,y]=r.split(':');return {n,t:t.split(',').map(Number),m:m||null,y:y?+y:+yaw}});const cols=Math.max(...plan.map(p=>p.t.length));
await page.evaluate((w,h)=>{sheet.width=w;sheet.height=h},cols*S,plan.length*S);
for(const [i,p] of plan.entries())for(const [j,t] of p.t.entries())await page.evaluate((p,t,i,j,S,v)=>{at(p.n,t,p.m);look(p.y,v[0],v[1],v[2],v[3],v[4]);render(0xdcdcdc);sheet.getContext('2d').drawImage(document.querySelector('canvas'),j*S,i*S)},p,t,i,j,S,view);
const d=await page.evaluate(()=>sheet.toDataURL('image/png'));fs.writeFileSync(out,Buffer.from(d.split(',')[1],'base64'));await close();
