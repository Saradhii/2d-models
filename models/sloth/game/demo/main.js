// Try-out page for the sloth: three.js loads sloth.glb, plays its movements and lets you walk him around.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const Q = new URLSearchParams(location.search), test = Q.get('view');
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: !!test });
renderer.setPixelRatio(test ? 1 : Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = !test;
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(30, 1, 0.05, 60);

// Light: warm from the upper left, cool from the right, like the drawings. It follows the camera direction.
const rig = new THREE.Group(); scene.add(rig);
const hemi = new THREE.HemisphereLight(0xa9b8ca, 0xfbebff, 1.98); scene.add(hemi);
const sun = (c, i, x, y, z) => { const l = new THREE.DirectionalLight(c, i); l.position.set(x, y, z); rig.add(l, l.target); return l; };
const key = sun(0xfff3df, 4.4, -1.84, 2.12, 1.06);

function b64(s) { const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a.buffer; }
const el = document.getElementById('glb');
const data = el ? Promise.resolve(b64(el.textContent.trim())) : fetch('../sloth.glb').then(r => r.arrayBuffer());

self.createImageBitmap = undefined;                                                    // load the pictures the plain way: strict pages block the other one
data.then(buf => new GLTFLoader().parseAsync(buf, '')).then(gltf => {
  const sloth = gltf.scene; scene.add(sloth);
  const info = gltf.asset.extras || {}, clips = Object.fromEntries(gltf.animations.map(a => [a.name, a]));
  sloth.traverse(o => { if (o.isMesh) { o.frustumCulled = false; o.castShadow = o.receiveShadow = !test; if (o.material.alphaTest) { o.material.alphaToCoverage = true; } if (o.material.map) o.material.map.anisotropy = 8; } });
  const mixer = new THREE.AnimationMixer(sloth), act = {};
  for (const n in clips) { act[n] = mixer.clipAction(clips[n]); if (['Jump', 'Wave', 'Sleepy', 'Blink'].includes(n)) act[n].setLoop(THREE.LoopOnce); }
  if (test) return still(sloth, mixer, act);
  play(sloth, mixer, act, info);
}).catch(e => { document.getElementById('msg').textContent = 'Could not start: ' + e.message; console.error(e); });

// Still picture from exactly the same camera as the drawings (used by tools/compare.py)
function still(sloth, mixer, act) {
  const S = +(Q.get('size') || 1200); renderer.setSize(S, S, false); renderer.setClearColor(0, 0);
  cam.fov = 2 * Math.atan(600 / 2600) * 180 / Math.PI; cam.aspect = 1; cam.updateProjectionMatrix();
  const y = 0.509, a = ({ front: 0, side: -90, back: 180 }[test] ?? +test) * Math.PI / 180, off = { front: .004, side: .030, back: 0 }[test] ?? 0;
  if (Q.get('clip')) { const c = act[Q.get('clip')]; c.play(); mixer.setTime(+(Q.get('t') || 0) * c.getClip().duration * .9999); }
  if (Q.get('ld')) { const [a, e] = Q.get('ld').split(',').map(v => +v * Math.PI / 180); hemi.intensity = 0; key.intensity = 1; key.color.set(0xffffff); key.position.set(3 * Math.sin(a) * Math.cos(e), 3 * Math.sin(e), 3 * Math.cos(a) * Math.cos(e)); }
  if (Q.get('light')) { const k = +Q.get('light'), L = [hemi, hemi, key]; [hemi, key].forEach(l => { l.intensity = 0; }); L[k].intensity = 1; L[k].color.set(0xffffff); if (k < 2) { hemi.color.set(k ? 0 : 0xffffff); hemi.groundColor.set(k ? 0xffffff : 0); } }
  const d = +(Q.get('dist') || 2.6), h = +(Q.get('h') || y); rig.rotation.y = a;
  cam.position.set(Math.sin(a) * d + Math.cos(a) * off, h, Math.cos(a) * d - Math.sin(a) * off); cam.lookAt(Math.cos(a) * off, +(Q.get('ty') || (h === y ? y : .5)), -Math.sin(a) * off);
  renderer.render(scene, cam); renderer.render(scene, cam);
  const i = renderer.info.render; window.done = { calls: i.calls, triangles: i.triangles };
}

function play(sloth, mixer, act, info) {
  const ui = document.getElementById('ui'); ui.hidden = false;
  scene.background = new THREE.Color(0xcfe3d6); scene.fog = new THREE.Fog(0xcfe3d6, 7, 17);
  const ground = new THREE.Mesh(new THREE.CircleGeometry(20, 64).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x9cc58c, roughness: 1 })); ground.receiveShadow = true; scene.add(ground);
  const rnd = (s => () => (s = (s * 16807) % 2147483647) / 2147483647)(7);           // simple mushrooms and tufts so you can see him move
  const cap = new THREE.InstancedMesh(new THREE.SphereGeometry(.11, 20, 12, 0, 6.3, 0, 1.6), new THREE.MeshStandardMaterial({ color: 0xe08d7a, roughness: .8 }), 26), stem = new THREE.InstancedMesh(new THREE.CylinderGeometry(.035, .045, .14, 12), new THREE.MeshStandardMaterial({ color: 0xf6ead6, roughness: .9 }), 26), tuft = new THREE.InstancedMesh(new THREE.ConeGeometry(.035, .16, 5), new THREE.MeshStandardMaterial({ color: 0x7fb06f, roughness: 1 }), 420), m = new THREE.Matrix4();
  const spot = () => { const a = rnd() * 6.283, r = 1.3 + rnd() * 8; return [Math.cos(a) * r, Math.sin(a) * r]; };
  for (let i = 0; i < 26; i++) { const [x, z] = spot(), s = .7 + rnd() * 1.1; stem.setMatrixAt(i, m.makeScale(s, s, s).setPosition(x, .07 * s, z)); cap.setMatrixAt(i, m.makeScale(s, s * .8, s).setPosition(x, .12 * s, z)); }
  for (let i = 0; i < 420; i++) { const [x, z] = spot(), s = .5 + rnd(); tuft.setMatrixAt(i, m.makeScale(s, s, s).setPosition(x, .06 * s, z)); }
  cap.castShadow = stem.castShadow = tuft.castShadow = true; scene.add(cap, stem, tuft);
  key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 5; key.shadow.bias = -.0006; key.shadow.normalBias = .012; const sc = key.shadow.camera; sc.left = sc.bottom = -1.6; sc.right = sc.top = 1.6; sc.near = .1; sc.far = 9;

  const orbit = new OrbitControls(cam, canvas); orbit.enablePan = false; orbit.minDistance = 1.2; orbit.maxDistance = 6; orbit.maxPolarAngle = 1.5; orbit.enableDamping = true;
  cam.fov = 38; let game = true, base = null, one = null, face = 0, vel = 0, blinkIn = 1.5, forced = null; const keys = {}, stick = { x: 0, y: 0 };
  const to = (n, f = .22) => { if (base === act[n]) return; act[n].reset().fadeIn(f).play(); base?.fadeOut(f); base = act[n]; };
  const once = n => { if (one) return; one = act[n]; one.clampWhenFinished = true; one.reset().setEffectiveWeight(1).fadeIn(.15).play(); base.fadeOut(.15); };
  mixer.addEventListener('finished', e => { if (e.action === act.Blink) return; if (e.action === one) { one.fadeOut(.25); base.reset().fadeIn(.25).play(); one = null; } });
  to('Idle', 0);
  addEventListener('keydown', e => { keys[e.code] = 1; if (e.code === 'Space') { once('Jump'); e.preventDefault(); } if (e.code.startsWith('Arrow')) e.preventDefault(); }); addEventListener('keyup', e => keys[e.code] = 0); addEventListener('blur', () => { for (const k in keys) keys[k] = 0; });
  const btn = [...document.querySelectorAll('[data-clip]')];
  btn.forEach(b => b.onclick = () => { const n = b.dataset.clip; if (['Jump', 'Wave', 'Sleepy'].includes(n)) return once(n); forced = forced === n || n === 'Idle' ? null : n; btn.forEach(x => x.setAttribute('aria-pressed', x.dataset.clip === forced)); });
  const vb = document.getElementById('view'), setView = g => { game = g; vb.textContent = g ? 'Look around him' : 'Back to game view'; if (!g) { orbit.target.copy(sloth.position).setY(.5); const f = face; cam.position.set(sloth.position.x + Math.sin(f + .5) * 2.3, .75, sloth.position.z + Math.cos(f + .5) * 2.3); } }; vb.onclick = () => setView(!game);
  const pad = document.getElementById('pad'), knob = pad.firstElementChild, mv = e => { const r = pad.getBoundingClientRect(); let x = (e.clientX - r.left) / r.width * 2 - 1, y = (e.clientY - r.top) / r.height * 2 - 1; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } stick.x = x; stick.y = y; knob.style.transform = `translate(${x * 34}px,${y * 34}px)`; }, off = () => { stick.x = stick.y = 0; knob.style.transform = ''; };
  pad.addEventListener('pointerdown', e => { pad.setPointerCapture(e.pointerId); mv(e); }); pad.addEventListener('pointermove', e => { if (e.buttons) mv(e); }); pad.addEventListener('pointerup', off); pad.addEventListener('pointercancel', off);
  const size = () => { const w = innerWidth, h = innerHeight; renderer.setSize(w, h, false); cam.aspect = w / h; cam.fov = w < h ? 50 : 38; cam.updateProjectionMatrix(); }; addEventListener('resize', size); size();
  let last = performance.now(); const look = new THREE.Vector3(0, .62, 0), want = new THREE.Vector3(), fps = document.getElementById('fps'); let n = 0, t0 = performance.now(), camYaw = 0; cam.position.set(0, 1.15, -2.7);
  renderer.setAnimationLoop(() => {
    const now = performance.now(), dt = Math.min((now - last) / 1000, .05); last = now; let x = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0) + stick.x, y = (keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0) - stick.y; let mag = Math.min(1, Math.hypot(x, y)); if (mag < .15) mag = 0;
    const run = keys.ShiftLeft || keys.ShiftRight || Math.hypot(stick.x, stick.y) > .8, sp = mag ? (run ? info.runSpeed : info.walkSpeed) : 0; if (mag && forced) { forced = null; btn.forEach(b => b.setAttribute('aria-pressed', false)); }
    vel += (sp - vel) * Math.min(1, dt * 9);
    if (mag) { const view = Math.atan2(sloth.position.x - cam.position.x, sloth.position.z - cam.position.z), aim = view + Math.atan2(-x, y); let d = (aim - face + Math.PI * 3) % (Math.PI * 2) - Math.PI; face += d * Math.min(1, dt * 7); }
    sloth.rotation.y = face; sloth.position.x += Math.sin(face) * vel * dt; sloth.position.z += Math.cos(face) * vel * dt; const rr = Math.hypot(sloth.position.x, sloth.position.z); if (rr > 9) sloth.position.multiplyScalar(9 / rr);
    if (!one) to(mag ? (run ? 'Run' : 'Walk') : forced || 'Idle');
    if ((blinkIn -= dt) < 0) { if (one !== act.Sleepy) act.Blink.reset().play(); blinkIn = 1.8 + Math.random() * 3.4; }
    mixer.update(dt);
    if (game) { let d = (face - camYaw + Math.PI * 3) % (Math.PI * 2) - Math.PI; if (vel > .05 && Math.abs(d) < 2.4) camYaw += d * Math.min(1, dt * 1.1); const D = innerWidth < innerHeight ? 3. : 2.7; want.set(sloth.position.x - Math.sin(camYaw) * D, 1.2, sloth.position.z - Math.cos(camYaw) * D); cam.position.lerp(want, Math.min(1, dt * 5)); look.lerp(want.copy(sloth.position).setY(.58), Math.min(1, dt * 9)); cam.lookAt(look); } else { orbit.target.lerp(want.copy(sloth.position).setY(.5), Math.min(1, dt * 9)); orbit.update(); }
    rig.position.copy(sloth.position); rig.rotation.y = Math.atan2(cam.position.x - sloth.position.x, cam.position.z - sloth.position.z); renderer.render(scene, cam);
    if (++n % 30 === 0) { const t = performance.now(); fps.textContent = Math.round(30000 / (t - t0)) + ' pictures per second'; t0 = t; }
    window.state = { x: sloth.position.x, z: sloth.position.z, face, clip: (one || base).getClip().name, game, info: { calls: renderer.info.render.calls, tris: renderer.info.render.triangles } };
  });
}
