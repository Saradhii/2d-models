// Makes try-it.html: one file with everything inside.   npm install && npm run build
import { build } from 'esbuild'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const H = path.dirname(fileURLToPath(import.meta.url)), r = await build({ entryPoints: [H + '/main.js'], bundle: true, minify: true, format: 'iife', write: false, legalComments: 'none' });
const js = r.outputFiles[0].text.replace(/<\/script/g, '<\\/script'), glb = fs.readFileSync(H + '/../dog.glb').toString('base64');
const pics = Object.fromEntries(['front', 'side', 'back'].map(v => [v, 'data:image/webp;base64,' + fs.readFileSync(`${H}/drawings/${v}.webp`).toString('base64')]));
fs.writeFileSync(H + '/../try-it.html', fs.readFileSync(H + '/page.html', 'utf8').replace('<!--SCRIPT-->', () => `<script type="text/plain" id="glb">${glb}</script><script>window.DRAWINGS=${JSON.stringify(pics)}</script><script>${js}</script>`)); console.log('try-it.html', (fs.statSync(H + '/../try-it.html').size / 1e6).toFixed(1), 'MB');
