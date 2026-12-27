// node work/page.mjs out/review.html fox : pictures of the page on a phone, and the exact pictures for the checker
import fs from 'fs';import {open} from '../pipeline/shot.mjs';
const [file,...cast]=process.argv.slice(2);const {page,close}=await open(file,{width:412,height:880,dpr:1});
for(const c of cast){await page.evaluate(c=>[...document.querySelectorAll('#who button')].find(b=>b.textContent.toLowerCase()===c)?.click(),c);await page.waitForFunction(c=>window.ready===c,{timeout:120000},c);
 for(const v of ['front','side','back']){const u=await page.evaluate(v=>window.exact(v),v);fs.writeFileSync(`look/${c}_real_${v}.png`,Buffer.from(u.split(',')[1],'base64'))}
 await new Promise(r=>setTimeout(r,1500));await page.screenshot({path:`look/page_${c}.png`});await page.evaluate(()=>[...document.querySelectorAll('#tabs button')][1].click());await new Promise(r=>setTimeout(r,1500));await page.screenshot({path:`look/page_${c}_same.png`});await page.evaluate(()=>[...document.querySelectorAll('#tabs button')][0].click())}
await close();
