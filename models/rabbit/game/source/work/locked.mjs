// node work/locked.mjs  -> look/locked_*.png : does the page work in a sealed frame without fetch, storage or network?
import fs from 'fs';import {open} from '../pipeline/shot.mjs';
const csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data:; connect-src 'none'; worker-src 'none'";
const s=fs.readFileSync('out/rabbit/try-it.html','utf8');fs.writeFileSync('work/locked_page.html',s.replace(/<head>/i,`<head><meta http-equiv="Content-Security-Policy" content="${csp}">`));if(!/<head>/i.test(s))fs.writeFileSync('work/locked_page.html',`<meta http-equiv="Content-Security-Policy" content="${csp}">`+s);
fs.writeFileSync('work/locked.html','<!doctype html><body style="margin:0"><iframe sandbox="allow-scripts" src="locked_page.html" style="border:0;width:100vw;height:100vh"></iframe>');
const {page,close}=await open('demo/blank.html',{width:412,height:880,dpr:1});await page.setViewport({width:412,height:880,deviceScaleFactor:1,isMobile:true,hasTouch:true});
page.on('console',m=>['error','warn'].includes(m.type())&&console.log(m.type(),m.text().slice(0,300)));page.on('pageerror',e=>console.log('PAGE ERROR',String(e).slice(0,300)));
await page.goto(page.url().replace('demo/blank.html','work/locked.html'),{waitUntil:'load',timeout:120000});
const f=page.frames().find(f=>f.url().includes('locked_page'));await f.waitForFunction('window.ready',{timeout:90000}).catch(e=>console.log('NOT READY',e.message));
await new Promise(r=>setTimeout(r,3000));console.log('origin',await f.evaluate(()=>self.origin),'fetch blocked:',await f.evaluate(async()=>{try{await fetch('data:text/plain,x');return false}catch{return true}}));
await page.screenshot({path:'look/locked_1.png'});await f.evaluate(()=>[...document.querySelectorAll('button')].find(b=>b.textContent==='Dance').click());await new Promise(r=>setTimeout(r,3000));await page.screenshot({path:'look/locked_2.png'});
await f.evaluate(()=>[...document.querySelectorAll('button')].find(b=>b.textContent==='Compare').click());await new Promise(r=>setTimeout(r,2500));await page.screenshot({path:'look/locked_3.png'});await close();
