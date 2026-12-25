// Try-out page for the dog: three.js loads dog.glb, plays his movements, lets you walk him around and lay the drawing over him.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { dressDog } from './dog-look.js';

const Q = new URLSearchParams(location.search), test = Q.get('view');
const canvas = document.getElementById('c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: !!test });
renderer.setPixelRatio(test ? 1 : Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = !test;
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(30, 1, 0.05, 60);

function b64(s) { const b = atob(s), a = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) a[i] = b.charCodeAt(i); return a.buffer; }
const el = document.getElementById('glb');
const data = el ? Promise.resolve(b64(el.textContent.trim())) : fetch('../dog.glb').then(r => r.arrayBuffer());

self.createImageBitmap = undefined;                                                    // load the pictures the plain way: strict pages block the other one
data.then(buf => new GLTFLoader().parseAsync(buf, '')).then(async gltf => {
  const dog = gltf.scene, look = await dressDog(gltf), clips = Object.fromEntries(gltf.animations.map(a => [a.name, a])); scene.add(dog, look.lights);
  const mixer = new THREE.AnimationMixer(dog), act = {};
  for (const n in clips) { act[n] = mixer.clipAction(clips[n]); if (['Jump', 'Wave', 'Happy', 'Sleepy', 'Blink'].includes(n)) act[n].setLoop(THREE.LoopOnce); }
  if (test) return still(dog, mixer, act, look);
  play(dog, mixer, act, look);
}).catch(e => { document.getElementById('msg').textContent = 'Could not start: ' + e.message; console.error(e); });

// The camera the drawings were made with
const VIEWS = { front: [0, 2.6, 0], side: [-90, 2.655, -30], back: [180, 2.6, 2] };
function drawingCamera(cam, view, size) {
  const [deg, dist, shift] = VIEWS[view], a = deg * Math.PI / 180; cam.fov = 2 * Math.atan(600 / 2600) * 180 / Math.PI; cam.aspect = 1; cam.setViewOffset(size, size, shift * size / 1200, 0, size, size);
  cam.position.set(Math.sin(a) * dist, .518, Math.cos(a) * dist); cam.lookAt(0, .518, 0); cam.updateProjectionMatrix();
}
// Still picture from exactly the same camera as the drawings (used by tools/compare.py)
function still(dog, mixer, act, look) {
  const S = +(Q.get('size') || 1200); renderer.setSize(S, S, false); renderer.setClearColor(0, 0);
  const pose = Q.get('clip') || (VIEWS[test] ? 'Drawing' + test[0].toUpperCase() + test.slice(1) : 'Idle'), c = act[pose]; c.play(); mixer.setTime(+(Q.get('t') || 0) * c.getClip().duration * .9999);
  if (VIEWS[test] && !Q.get('dist')) drawingCamera(cam, test, S);
  else { const a = (VIEWS[test] ? VIEWS[test][0] : +test) * Math.PI / 180, d = +(Q.get('dist') || 2.6), h = +(Q.get('h') || .518); cam.fov = 26; cam.aspect = 1; cam.position.set(Math.sin(a) * d, h, Math.cos(a) * d); cam.lookAt(0, +(Q.get('ty') || .5), 0); cam.updateProjectionMatrix(); }
  if (Q.get('nohair')) dog.getObjectByName('DogHair').visible = false;
  cam.updateMatrixWorld(); look.update(cam); renderer.render(scene, cam); renderer.render(scene, cam);
  const i = renderer.info.render; window.done = { calls: i.calls, triangles: i.triangles };
}

function play(dog, mixer, act, dress) {
  const info = dress.info, key = dress.sun;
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
  const once = n => { if (one || cmp) return; one = act[n]; one.clampWhenFinished = true; one.reset().setEffectiveWeight(1).fadeIn(.15).play(); base.fadeOut(.15); };
  mixer.addEventListener('finished', e => { if (e.action === act.Blink) return; if (e.action === one) { one.fadeOut(.25); base.reset().fadeIn(.25).play(); one = null; } });
  to('Idle', 0);
  addEventListener('keydown', e => { keys[e.code] = 1; if (e.code === 'Space') { once('Jump'); e.preventDefault(); } if (e.code.startsWith('Arrow')) e.preventDefault(); }); addEventListener('keyup', e => keys[e.code] = 0); addEventListener('blur', () => { for (const k in keys) keys[k] = 0; });
  const btn = [...document.querySelectorAll('[data-clip]')];
  btn.forEach(b => b.onclick = () => { const n = b.dataset.clip; if (['Jump', 'Wave', 'Happy', 'Sleepy'].includes(n)) return once(n); forced = forced === n || n === 'Idle' ? null : n; btn.forEach(x => x.setAttribute('aria-pressed', x.dataset.clip === forced)); });
  const vb = document.getElementById('view'), setView = g => { game = g; vb.textContent = g ? 'Look around him' : 'Back to game view'; if (!g) { orbit.target.copy(dog.position).setY(.5); const f = face; cam.position.set(dog.position.x + Math.sin(f + .5) * 2.3, .75, dog.position.z + Math.cos(f + .5) * 2.3); } }; vb.onclick = () => setView(!game);
  const pad = document.getElementById('pad'), knob = pad.firstElementChild, mv = e => { const r = pad.getBoundingClientRect(); let x = (e.clientX - r.left) / r.width * 2 - 1, y = (e.clientY - r.top) / r.height * 2 - 1; const l = Math.hypot(x, y); if (l > 1) { x /= l; y /= l; } stick.x = x; stick.y = y; knob.style.transform = `translate(${x * 34}px,${y * 34}px)`; }, off = () => { stick.x = stick.y = 0; knob.style.transform = ''; };
  pad.addEventListener('pointerdown', e => { pad.setPointerCapture(e.pointerId); mv(e); }); pad.addEventListener('pointermove', e => { if (e.buttons) mv(e); }); pad.addEventListener('pointerup', off); pad.addEventListener('pointercancel', off);
  const size = () => { const w = innerWidth, h = innerHeight; renderer.setSize(w, h, false); cam.aspect = w / h; cam.fov = w < h ? 50 : 38; cam.updateProjectionMatrix(); }; addEventListener('resize', size); size();
  // Compare: the drawing on the left of the line, the 3D dog on the right, from exactly the same camera
  const $ = id => document.getElementById(id), props = [ground, cap, stem, tuft], meadow = scene.background, fog = scene.fog; let cmp = null, at = .5;
  const layCompare = () => { const w = innerWidth, h = innerHeight, s = Math.min(w * 1.45, h * .98), [deg, dist, shift] = VIEWS[cmp], a = deg * Math.PI / 180, img = $('draw').firstElementChild; cam.fov = 2 * Math.atan(600 / 2600 * h / s) * 180 / Math.PI; cam.aspect = w / h; cam.setViewOffset(w, h, shift * s / 1200, h * .03, w, h); cam.position.set(Math.sin(a) * dist, .518, Math.cos(a) * dist); cam.lookAt(0, .518, 0); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); img.style.cssText = `width:${s}px;height:${s}px;left:${(w - s) / 2}px;top:${(h - s) / 2 - h * .03}px`; slideTo(at); };
  const slideTo = v => { at = Math.min(1, Math.max(0, v)); $('draw').style.clipPath = `inset(0 ${(1 - at) * 100}% 0 0)`; $('line').style.left = at * 100 + '%'; $('slide').value = at * 100; };
  const compare = v => { cmp = v; $('cmp').hidden = !v; ui.hidden = !!v; props.forEach(o => o.visible = !v); scene.background = v ? new THREE.Color(0xe6e1ea) : meadow; scene.fog = v ? null : fog; dress.sun.castShadow = !v; mixer.stopAllAction(); one = base = null; orbit.enabled = !v;
    if (v) { dog.position.set(0, 0, 0); dog.rotation.y = 0; act['Drawing' + v[0].toUpperCase() + v.slice(1)].reset().play(); mixer.update(0); $('draw').firstElementChild.src = DRAWINGS[v]; document.querySelectorAll('[data-view]').forEach(b => b.setAttribute('aria-pressed', b.dataset.view === v)); layCompare(); }
    else { cam.clearViewOffset(); face = camYaw = vel = 0; to('Idle', 0); size(); setView(true); cam.position.set(0, 1.15, -2.7); } };
  $('open').onclick = () => compare('back'); $('close').onclick = () => compare(null); document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => compare(b.dataset.view)); $('slide').oninput = e => slideTo(e.target.value / 100);
  $('cmp').addEventListener('pointerdown', e => { if (e.target.closest('button')) return; $('cmp').setPointerCapture(e.pointerId); slideTo(e.clientX / innerWidth); }); $('cmp').addEventListener('pointermove', e => { if (e.buttons && $('cmp').hasPointerCapture(e.pointerId)) slideTo(e.clientX / innerWidth); });
  addEventListener('resize', () => { if (cmp) layCompare(); });
  let last = performance.now(); const look = new THREE.Vector3(0, .62, 0), want = new THREE.Vector3(), fps = document.getElementById('fps'); let n = 0, t0 = performance.now(), camYaw = 0; cam.position.set(0, 1.15, -2.7);
  renderer.setAnimationLoop(() => {
    if (cmp) { last = performance.now(); dress.update(cam); renderer.render(scene, cam); window.state = { compare: cmp, at }; return; }
    const now = performance.now(), dt = Math.min((now - last) / 1000, .05); last = now; let x = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0) + stick.x, y = (keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0) - stick.y; let mag = Math.min(1, Math.hypot(x, y)); if (mag < .15) mag = 0;
    const run = keys.ShiftLeft || keys.ShiftRight || Math.hypot(stick.x, stick.y) > .8, sp = mag ? (run ? info.runSpeed : info.walkSpeed) : 0; if (mag && forced) { forced = null; btn.forEach(b => b.setAttribute('aria-pressed', false)); }
    vel += (sp - vel) * Math.min(1, dt * 9);
    if (mag) { const view = Math.atan2(dog.position.x - cam.position.x, dog.position.z - cam.position.z), aim = view + Math.atan2(-x, y); let d = (aim - face + Math.PI * 3) % (Math.PI * 2) - Math.PI; face += d * Math.min(1, dt * 7); }
    dog.rotation.y = face; dog.position.x += Math.sin(face) * vel * dt; dog.position.z += Math.cos(face) * vel * dt; const rr = Math.hypot(dog.position.x, dog.position.z); if (rr > 9) dog.position.multiplyScalar(9 / rr);
    if (!one) to(mag ? (run ? 'Run' : 'Walk') : forced || 'Idle');
    if ((blinkIn -= dt) < 0) { if (one !== act.Sleepy) act.Blink.reset().play(); blinkIn = 1.8 + Math.random() * 3.4; }
    mixer.update(dt);
    if (game) { let d = (face - camYaw + Math.PI * 3) % (Math.PI * 2) - Math.PI; if (vel > .05 && Math.abs(d) < 2.4) camYaw += d * Math.min(1, dt * 1.1); const D = innerWidth < innerHeight ? 3. : 2.7; want.set(dog.position.x - Math.sin(camYaw) * D, 1.2, dog.position.z - Math.cos(camYaw) * D); cam.position.lerp(want, Math.min(1, dt * 5)); look.lerp(want.copy(dog.position).setY(.58), Math.min(1, dt * 9)); cam.lookAt(look); } else { orbit.target.lerp(want.copy(dog.position).setY(.5), Math.min(1, dt * 9)); orbit.update(); }
    dress.update(cam); renderer.render(scene, cam);
    if (++n % 30 === 0) { const t = performance.now(); fps.textContent = Math.round(30000 / (t - t0)) + ' pictures per second'; t0 = t; }
    window.state = { x: dog.position.x, z: dog.position.z, face, clip: (one || base).getClip().name, game, info: { calls: renderer.info.render.calls, tris: renderer.info.render.triangles } };
  });
}
