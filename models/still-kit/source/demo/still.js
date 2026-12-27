import * as THREE from 'three';
import { Still } from '../runtime/still.js';
import { unpack } from './pack.mjs';

// sealed pages forbid fetch, even for what is already in the page: hand it over directly
const kept = new Map(), make = URL.createObjectURL.bind(URL), ask = window.fetch.bind(window);
URL.createObjectURL = (b) => { const u = make(b); kept.set(u, b); return u; };
window.fetch = (q, o) => { const b = kept.get(q.url ?? String(q)); return b ? Promise.resolve(new Response(b)) : ask(q, o); };

const $ = (i) => document.getElementById(i), data = (i) => $(i).textContent.trim(), bytes = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const unzip = (s) => new Response(new Blob([bytes(s)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
const canvas = $('c'), renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true }); renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(20, 1, .1, 40), stand = new THREE.PerspectiveCamera(); let who = null, name = '', mode = 'look', view = 'front', cut = .5, spin = false, busy = 0;

const soft = (() => { const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'), g = x.createRadialGradient(128, 128, 0, 128, 128, 128); for (const [a, b] of [[0, 'rgba(70,50,30,.42)'], [.45, 'rgba(70,50,30,.24)'], [1, 'rgba(70,50,30,0)']]) g.addColorStop(a, b); x.fillStyle = g; x.fillRect(0, 0, 256, 256); return new THREE.CanvasTexture(c); })();
const blob = new THREE.Mesh(new THREE.CircleGeometry(.42, 48), new THREE.MeshBasicMaterial({ map: soft, transparent: true, depthWrite: false })); blob.rotation.x = -Math.PI / 2; blob.position.y = -.002; scene.add(blob);

const eye = { yaw: .45, pitch: .06, far: 3.7, y: .47, toYaw: null }, fingers = new Map(); let pinch = null;
canvas.addEventListener('pointerdown', (e) => { fingers.set(e.pointerId, [e.clientX, e.clientY]); canvas.setPointerCapture(e.pointerId); eye.toYaw = null; if (spin) turn(false); });
canvas.addEventListener('pointermove', (e) => {
  const h = fingers.get(e.pointerId); if (!h || mode !== 'look') return; const dx = e.clientX - h[0], dy = e.clientY - h[1]; h[0] = e.clientX; h[1] = e.clientY;
  if (fingers.size === 2) { const [a, b] = [...fingers.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]), y = (a[1] + b[1]) / 2; if (pinch) { eye.far = THREE.MathUtils.clamp(eye.far * pinch.d / d, .9, 6); eye.y = THREE.MathUtils.clamp(eye.y + (y - pinch.y) / innerHeight * eye.far * .36, .05, .95); } pinch = { d, y }; }
  else { eye.yaw -= dx * .008; eye.pitch = THREE.MathUtils.clamp(eye.pitch + dy * .005, -.25, 1.2); mark(); }
});
const up = (e) => { fingers.delete(e.pointerId); pinch = null; }; canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
canvas.addEventListener('wheel', (e) => { if (mode === 'look') eye.far = THREE.MathUtils.clamp(eye.far * Math.exp(e.deltaY * .001), .9, 6); e.preventDefault(); }, { passive: false });
addEventListener('keydown', (e) => { if (mode !== 'look' || e.target.closest?.('button')) return; const d = { ArrowLeft: .15, ArrowRight: -.15 }[e.key]; if (d) { eye.toYaw = null; eye.yaw += d; mark(); } });

const chip = (box, text, on) => { const b = document.createElement('button'); b.textContent = text; b.onclick = on; $(box).append(b); return b; };
const yaws = { front: 0, side: -Math.PI / 2, back: Math.PI }, chips = {}; for (const v of ['front', 'side', 'back']) chips[v] = chip('views', v[0].toUpperCase() + v.slice(1), () => { view = v; turn(false); if (mode === 'look') { const t = yaws[v]; eye.toYaw = eye.yaw + Math.atan2(Math.sin(t - eye.yaw), Math.cos(t - eye.yaw)); eye.toPitch = who?.info.drawings[v].tilt ?? 0; } show(); });
const turner = chip('views', 'Turn', () => turn(!spin)); function turn(on) { spin = on; turner.classList.toggle('on', on); if (on) { eye.toYaw = null; mark(); } }
function mark(v = null) { for (const [k, b] of Object.entries(chips)) b.classList.toggle('on', k === v); }
function show() {
  const same = mode === 'same'; for (const i of ['drawing', 'knife', 'ld', 'rd']) $(i).style.display = same ? 'block' : 'none'; turner.style.display = same ? 'none' : ''; if (same) $('drawing').src = 'data:image/webp;base64,' + data(`${name}-${view}`);
  mark(same || eye.toYaw !== null ? view : null); $('note').textContent = same ? 'Slide the line. Left is your drawing, right is the 3D model.' : 'Drag to turn. Pinch to come closer.';
}
for (const b of $('tabs').children) b.onclick = () => { mode = b.dataset.p; turn(false); for (const q of $('tabs').children) q.setAttribute('aria-selected', q === b); if (mode === 'look') { eye.yaw = yaws[view]; eye.pitch = who?.info.drawings[view].tilt ?? 0; eye.toYaw = null; } show(); };
const move = (x) => { cut = THREE.MathUtils.clamp(x, .02, .98); $('knife').setAttribute('aria-valuenow', Math.round(cut * 100)); };
$('knife').addEventListener('pointerdown', (e) => { $('knife').setPointerCapture(e.pointerId); $('knife').onpointermove = (m) => move((m.clientX - box[0]) / box[2]); }); for (const t of ['pointerup', 'pointercancel']) $('knife').addEventListener(t, () => { $('knife').onpointermove = null; }); $('knife').addEventListener('keydown', (e) => { const d = { ArrowLeft: -.03, ArrowRight: .03 }[e.key]; if (d) move(cut + d); });

const cast = CAST, tabs = {}; for (const c of cast) tabs[c] = chip('who', c[0].toUpperCase() + c.slice(1), () => pick(c)); if (cast.length < 2) $('who').style.display = 'none';
async function pick(c) {
  if (c === name) return; const mine = ++busy; $('load').style.opacity = 1; for (const [k, b] of Object.entries(tabs)) b.classList.toggle('on', k === c); await new Promise((r) => setTimeout(r, 30));
  const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js'), next = await Still.load(await new GLTFLoader().parseAsync(unpack(new Uint8Array(await unzip(data(`${c}-model`)))).buffer, '')); if (mine !== busy) return;
  if (who) { scene.remove(who.object); who.object.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.uniforms.uPicture.value.dispose(); o.material.dispose(); } }); for (const t of Object.values(who.sheets)) t.dispose(); } for (const u of kept.keys()) { URL.revokeObjectURL(u); kept.delete(u); }
  who = next; name = c; scene.add(who.object); show(); $('load').style.opacity = 0; window.who = who; window.ready = c;
}

let W = 0, H = 0, box = [0, 0, 1], last = 0; const at = new THREE.Vector3();
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min((now - last) / 1000, .1); last = now; if (innerWidth !== W || innerHeight !== H) { W = innerWidth; H = innerHeight; renderer.setSize(W, H, false); } if (!who) return; const free = H - $('panel').offsetHeight, top = 56;
  if (mode === 'same') {
    const m = Math.min(W * 1.5, (free - top) * 1.1), k = m / 1200, ox = W / 2 - 600 * k, oy = top + (free - top) / 2 - 617 * k; box = [Math.max(ox, 0), oy, Math.min(m, W)]; const x = box[0] + cut * box[2], yaw = who.stand(stand, view, W, H, m, ox, oy); who.update(stand, yaw); blob.visible = false;
    Object.assign($('drawing').style, { left: ox + 'px', top: oy + 'px', width: m + 'px', height: m + 'px', clipPath: `inset(0 ${ox + m - x}px 0 0)` }); Object.assign($('knife').style, { left: x + 'px', top: oy + 70 * k + 'px', height: 1090 * k + 'px' }); renderer.setScissorTest(true); renderer.setScissor(0, 0, W, H); renderer.clear(); renderer.setScissor(x, 0, W - x, H); renderer.render(scene, stand);
  } else {
    renderer.setScissorTest(false); blob.visible = true; if (spin) eye.yaw += dt * .6; if (eye.toYaw !== null) { const e = 1 - Math.exp(-6 * dt); eye.yaw += (eye.toYaw - eye.yaw) * e; eye.pitch += ((eye.toPitch ?? 0) - eye.pitch) * e; if (Math.abs(eye.toYaw - eye.yaw) < .001) { eye.yaw = eye.toYaw; eye.toYaw = null; } }
    const need = eye.far * Math.max(1, .82 * (free - top) / W); at.set(0, eye.y, 0); camera.fov = 20; camera.aspect = W / H; camera.position.set(Math.sin(eye.yaw) * Math.cos(eye.pitch), Math.sin(eye.pitch), Math.cos(eye.yaw) * Math.cos(eye.pitch)).multiplyScalar(need * H / (free - top) * .92).add(at); camera.lookAt(at); camera.setViewOffset(W, H, 0, H / 2 - (top + free) / 2, W, H); camera.updateProjectionMatrix(); camera.updateMatrixWorld(); who.update(camera); renderer.render(scene, camera);
  }
}
requestAnimationFrame(frame); pick(cast[0]);
// for the checks: a clean picture of 1200 x 1200 as the artist framed it
window.exact = (v, size = 1200) => { const yaw = who.stand(stand, v, size, size, size, 0, 0); who.update(stand, yaw); blob.visible = false; const t = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); t.setSize(size, size, false); t.render(scene, stand); const u = t.domElement.toDataURL('image/png'); t.dispose(); return u; };
