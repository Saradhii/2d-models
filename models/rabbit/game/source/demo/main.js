import * as THREE from 'three';
import { Character } from '../runtime/character.js';
import glb from 'model.glb'; import front from 'front.webp'; import side from 'side.webp'; import back from 'back.webp';

// pages with strict rules (an artifact, for example) forbid fetch, even for what is already in the page: hand it over directly
const kept = new Map(), make = URL.createObjectURL.bind(URL), ask = window.fetch.bind(window);
URL.createObjectURL = (b) => { const u = make(b); kept.set(u, b); return u; };
window.fetch = (q, o) => { const b = kept.get(q.url ?? String(q)); return b ? Promise.resolve(new Response(b)) : ask(q, o); };

const $ = (i) => document.getElementById(i), bytes = (d) => Uint8Array.from(atob(d.split(',')[1]), (c) => c.charCodeAt(0)), canvas = $('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true }); renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(24, 1, .1, 60), who = await Character.load(URL.createObjectURL(new Blob([bytes(glb)])), { fur: matchMedia('(pointer:coarse)').matches ? 'low' : 'high' }); scene.add(who.object); window.who = who;

// the ground: a soft round meadow, and his shadow
const soft = (stops, s = 256) => { const c = document.createElement('canvas'); c.width = c.height = s; const x = c.getContext('2d'), g = x.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2); for (const [a, b] of stops) g.addColorStop(a, b); x.fillStyle = g; x.fillRect(0, 0, s, s); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; };
const flat = (r, m, y) => { const o = new THREE.Mesh(new THREE.CircleGeometry(r, 64), m); o.rotation.x = -Math.PI / 2; o.position.y = y; scene.add(o); return o; };
const meadow = flat(5, new THREE.MeshBasicMaterial({ map: soft([[0, '#b9d68c'], [.45, '#a9cc80'], [.8, 'rgba(176,208,140,.75)'], [1, 'rgba(200,220,170,0)']]), transparent: true, depthWrite: false }), -.004), ground = flat(5, new THREE.ShadowMaterial({ color: 0x3c4a1e, opacity: .17, depthWrite: false }), -.002), blob = flat(.36, new THREE.MeshBasicMaterial({ map: soft([[0, 'rgba(50,60,25,.55)'], [.5, 'rgba(50,60,25,.28)'], [1, 'rgba(50,60,25,0)']]), transparent: true, depthWrite: false }), -.001); ground.receiveShadow = true;
const sun = new THREE.DirectionalLight(0xffffff, 1); sun.position.set(-1.6, 3.4, 2.2); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 9; Object.assign(sun.shadow.camera, { left: -1, right: 1, top: 1.2, bottom: -.6, near: .5, far: 8 }); scene.add(sun, sun.target);

// camera: drag around him, pinch or wheel to come closer
const eye = { yaw: .35, pitch: .10, far: 3.4, at: new THREE.Vector3(0, .47, 0) }, hands = new Map(); let moved = 0, pinch = 0, mode = 'move', facing = false, view = 'front', goal = null, dusk = false, cut = .5; const views = { front: [front, 4500, .978, 681.6, 0], side: [side, 2335, 1, 662.5, -90], back: [back, 4500, .978, 693, 180] };
canvas.addEventListener('pointerdown', (e) => { hands.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener('pointermove', (e) => { const h = hands.get(e.pointerId); if (!h || mode === 'same') return; const dx = e.clientX - h[0], dy = e.clientY - h[1]; h[0] = e.clientX; h[1] = e.clientY; moved += Math.abs(dx) + Math.abs(dy);
  if (hands.size === 2) { const [a, b] = [...hands.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) eye.far = THREE.MathUtils.clamp(eye.far * pinch / d, 1.1, 6); pinch = d; } else { eye.yaw -= dx * .008; eye.pitch = THREE.MathUtils.clamp(eye.pitch + dy * .005, -.05, 1.1); } });
const up = (e) => { if (hands.has(e.pointerId) && hands.size === 1 && moved < 8 && mode !== 'same' && e.type === 'pointerup') tap(e); hands.delete(e.pointerId); pinch = 0; }; canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
canvas.addEventListener('wheel', (e) => { eye.far = THREE.MathUtils.clamp(eye.far * Math.exp(e.deltaY * .001), 1.1, 6); e.preventDefault(); }, { passive: false });
const ray = new THREE.Raycaster(), floor = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), head = new THREE.Vector3();
function tap(e) {
  ray.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2), camera); $('hint').style.opacity = 0; head.set(0, .6, 0).add(who.object.position);
  if (ray.ray.distanceToPoint(head) < .27) { who.play(['wave', 'cheer', 'nod', 'jump'][Math.floor(Math.random() * 4)]); mark(null); goal = null; return; }                         // tapping him: he answers
  const p = ray.ray.intersectPlane(floor, new THREE.Vector3()); if (p && p.length() < 4.2) { goal = p; facing = false; }
}

// buttons
const names = { idle: 'Stand', lookAround: 'Look around', walk: 'Walk', run: 'Run', hop: 'Hop', jump: 'Jump', wave: 'Wave', cheer: 'Cheer', dance: 'Dance', nod: 'Yes', shakeNo: 'No', talk: 'Chat', pickUp: 'Pick up', sit: 'Sit', shy: 'Shy', sad: 'Sad', sleep: 'Sleep' };
const moods = { null: 'By itself', neutral: 'Calm', happy: 'Happy', excited: 'Excited', joy: 'Joyful', laugh: 'Laughing', love: 'In love', proud: 'Proud', curious: 'Curious', surprised: 'Surprised', shy: 'Shy', sad: 'Sad', scared: 'Scared', angry: 'Grumpy', wink: 'Wink', sleepy: 'Sleepy' };
const chip = (box, text, on) => { const b = document.createElement('button'); b.textContent = text; b.onclick = on; $(box).append(b); return b; }, chips = {};
const mark = (n) => { for (const [k, b] of Object.entries(chips)) b.classList.toggle('on', k === n); };
for (const [k, t] of Object.entries(names)) if (who.clips[k]) chips[k] = chip('moves', t, () => { goal = null; facing = false; mark(k); who.play(k).then(() => { if (!who.info.clips[k].loop) mark(who.rest); }); });
const feel = {}; for (const [k, t] of Object.entries(moods)) feel[k] = chip('moods', t, () => { who.feel(k === 'null' ? null : k); for (const [q, b] of Object.entries(feel)) b.classList.toggle('on', q === k); }); feel.null.click(); mark('idle');
$('say').onsubmit = (e) => { e.preventDefault(); const t = $('words').value; if (!t) return; const s = who.say(t); if (who.nowName === 'idle' && s > 1.2) { who.play('talk'); mark('talk'); setTimeout(() => { if (who.nowName === 'talk') { who.play('idle'); mark('idle'); } }, s * 1000); } if (window.speechSynthesis) { const u = new SpeechSynthesisUtterance(t); u.pitch = 1.6; u.rate = 1.02; speechSynthesis.cancel(); speechSynthesis.speak(u); } };
const watch = chip('extra', 'Look at me', () => { const on = watch.classList.toggle('on'); who.lookAt(on ? camera : null); }); watch.click(); const night = chip('extra', 'Evening light', () => { dusk = night.classList.toggle('on'); $('dusk').style.opacity = dusk ? 1 : 0; }); chip('extra', 'Blink', () => who.blink());
const vb = {}; for (const k of Object.keys(views)) vb[k] = chip('views', k[0].toUpperCase() + k.slice(1), () => { view = k; $('drawing').src = views[k][0]; for (const [q, b] of Object.entries(vb)) b.classList.toggle('on', q === k); });
for (const b of $('tabs').children) b.onclick = () => { const was = mode; mode = b.dataset.p; for (const q of $('tabs').children) { q.setAttribute('aria-selected', q === b); $(q.dataset.p).classList.toggle('on', q === b); } const same = mode === 'same'; for (const i of ['drawing', 'knife', 'ld', 'rd']) $(i).style.display = same ? 'block' : 'none'; $('hint').style.opacity = 0; who.freeze(same); if (same) { goal = null; who.object.position.set(0, 0, 0); who.object.rotation.y = 0; vb[view].click(); } else if (was === 'same') { who.play('idle', { fade: 0 }); mark('idle'); } };
$('knife').addEventListener('pointerdown', (e) => { $('knife').setPointerCapture(e.pointerId); $('knife').onpointermove = (m) => { cut = THREE.MathUtils.clamp((m.clientX - box[0]) / box[2], .02, .98); }; }); $('knife').addEventListener('pointerup', () => { $('knife').onpointermove = null; }); $('knife').addEventListener('keydown', (e) => { const d = { ArrowLeft: -.03, ArrowRight: .03 }[e.key]; if (d) cut = THREE.MathUtils.clamp(cut + d, .02, .98); });

let last = performance.now(), W = 0, H = 0, box = [0, 0, 1]; const tint = new THREE.Color(1, 1, 1), day = new THREE.Color(1, 1, 1), eve = new THREE.Color(1.0, .78, .70);
function frame(now) {
  const dt = Math.min((now - last) / 1000, .1); last = now; if (innerWidth !== W || innerHeight !== H) { W = innerWidth; H = innerHeight; renderer.setSize(W, H, false); } const free = H - $('panel').offsetHeight;
  if (mode === 'same') {
    const m = Math.min(W * 1.45, free * 1.16), k = m / 1200, ox = W / 2 - 600 * k, oy = free / 2 - 690 * k, [, D, s, cy, a] = views[view], t = a * Math.PI / 180; box = [Math.max(ox, 0), oy, Math.min(m, W)];
    camera.fov = 2 * Math.atan(H / 2 / (s * D * k)) * 180 / Math.PI; camera.aspect = W / H; camera.position.set(Math.sin(t) * D / 1000, .449, Math.cos(t) * D / 1000); camera.lookAt(0, .449, 0); camera.setViewOffset(W, H, W / 2 - (ox + 600 * k), H / 2 - (oy + cy * k), W, H); const x = box[0] + cut * box[2];
    Object.assign($('drawing').style, { left: ox + 'px', top: oy + 'px', width: m + 'px', height: m + 'px', clipPath: `inset(0 ${ox + m - x}px 0 0)` }); Object.assign($('knife').style, { left: x + 'px', top: Math.max(oy + 220 * k, 0) + 'px', height: 940 * k + 'px' }); renderer.setScissorTest(true); renderer.setScissor(0, 0, W, H); renderer.clear(); renderer.setScissor(x, 0, W - x, H);
  } else {
    renderer.setScissorTest(false); const p = who.object.position;
    if (goal) { const d = goal.clone().sub(p); d.y = 0; const far = d.length(), n = far > 1.1 || (who.nowName === 'run' && far > .35) ? 'run' : 'walk', turn = Math.atan2(d.x, d.z) - who.object.rotation.y, q = Math.atan2(Math.sin(turn), Math.cos(turn)); if (far < .03) { goal = null; facing = true; } else { if (who.nowName !== n) { who.play(n); mark(n); } who.object.rotation.y += q * (1 - Math.exp(-7 * dt)); const go = Math.min(who.speedOf(n) * dt * Math.max(Math.cos(q), 0), far); p.x += Math.sin(who.object.rotation.y) * go; p.z += Math.cos(who.object.rotation.y) * go; } }
    if (facing && !goal) { const turn = eye.yaw - who.object.rotation.y, q = Math.atan2(Math.sin(turn), Math.cos(turn)); if (Math.abs(q) < .45 || who.nowName !== 'walk' && who.nowName !== 'run') { facing = false; if (who.nowName === 'walk' || who.nowName === 'run') { who.play('idle'); mark('idle'); } } else { if (who.nowName !== 'walk') { who.play('walk'); mark('walk'); } who.object.rotation.y += Math.sign(q) * Math.min(Math.abs(q), 3.4 * dt); } }      // there: he turns round to you
    eye.at.lerp(head.set(p.x, .47, p.z), 1 - Math.exp(-4 * dt)); const need = eye.far * Math.max(1, .62 * H / W * free / H * 1.15); camera.fov = 24; camera.aspect = W / H; camera.position.set(Math.sin(eye.yaw) * Math.cos(eye.pitch), Math.sin(eye.pitch), Math.cos(eye.yaw) * Math.cos(eye.pitch)).multiplyScalar(need).add(eye.at); camera.lookAt(eye.at); camera.setViewOffset(W, H, 0, (H - free) / 2, W, H);
  }
  camera.updateProjectionMatrix(); camera.updateMatrixWorld(); who.update(dt, camera); tint.lerp(dusk ? eve : day, 1 - Math.exp(-2 * dt)); who.shared.uTint.value.copy(tint); meadow.material.color.copy(tint);
  const p = who.object.position; for (const o of [meadow, ground]) o.visible = mode !== 'same'; const h = who.bones.hips.getWorldPosition(head); blob.position.set(h.x, -.001, h.z); blob.material.opacity = THREE.MathUtils.clamp(1.25 - h.y * 1.6, .25, 1); blob.visible = mode !== 'same'; sun.target.position.copy(p); sun.position.set(p.x - 1.6, 3.4, p.z + 2.2); renderer.render(scene, camera); requestAnimationFrame(frame);
}
requestAnimationFrame((t) => { last = t; frame(t); $('load').style.opacity = 0; setTimeout(() => $('load').remove(), 600); setTimeout(() => { $('hint').style.opacity = 0; }, 7000); }); window.ready = true;
