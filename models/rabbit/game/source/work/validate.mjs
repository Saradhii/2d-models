import v from 'gltf-validator';import fs from 'fs';
const r=await v.validateBytes(new Uint8Array(fs.readFileSync(process.argv[2]||'out/rabbit/rabbit.glb')),{maxIssues:200});
console.log(JSON.stringify({...r.issues,messages:undefined}),JSON.stringify(r.info,(k,x)=>k==='resources'?undefined:x));const by={};for(const m of r.issues.messages){(by[m.severity+' '+m.code]??=[]).push(m.pointer+' '+m.message)}for(const k in by)console.log(k,by[k].length,by[k][0]);
