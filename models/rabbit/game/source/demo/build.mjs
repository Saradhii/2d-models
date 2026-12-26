// node demo/build.mjs rabbit "Rabbit"  -> out/rabbit/try-it.html, one file that works without internet
import * as esbuild from 'esbuild';import fs from 'fs';import path from 'path';
const [name,title]=process.argv.slice(2),root=path.resolve(new URL('..',import.meta.url).pathname),dir=`${root}/out/${name}`;
const files={name:'files',setup(b){b.onResolve({filter:/^(model\.glb|(front|side|back)\.webp)$/},a=>({path:`${dir}/${a.path==='model.glb'?name+'.glb':'drawings/'+a.path}`}));b.onResolve({filter:/^three\/addons\//},a=>({path:`${root}/node_modules/three/examples/jsm/${a.path.slice(13)}`}))}};
const r=await esbuild.build({entryPoints:[`${root}/demo/main.js`],bundle:true,format:'esm',minify:true,write:false,target:'es2022',loader:{'.glb':'dataurl','.webp':'dataurl'},plugins:[files],nodePaths:[`${root}/node_modules`]});
const js=r.outputFiles[0].text.replaceAll('</script','<\\/script');fs.writeFileSync(`${dir}/try-it.html`,fs.readFileSync(`${root}/demo/page.html`,'utf8').replaceAll('__TITLE__',()=>title).replace('__SCRIPT__',()=>js));
console.log('try-it.html',(fs.statSync(`${dir}/try-it.html`).size/1e6).toFixed(1)+' MB');
