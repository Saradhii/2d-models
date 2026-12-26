/* Brings one of our characters to life in three.js.

   const rabbit = await Character.load('rabbit.glb');
   scene.add(rabbit.object);
   rabbit.play('walk');  rabbit.feel('joy');  rabbit.lookAt(camera);  rabbit.say('Hello there!');
   // every picture:
   rabbit.update(seconds, camera);
*/
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;
const smooth = (t) => t * t * (3 - 2 * t);
/** moves `now` towards `goal`; the same speed on fast and slow screens */
const ease = (now, goal, speed, dt) => now + (goal - now) * (1 - Math.exp(-speed * dt));

/* ------------------------------------------------------------------ paint
   The drawings have light painted in (from the viewer's upper left). The picture on the model holds the colours without
   that light; here it is put back for the direction every spot faces right now. Standing straight, he is the drawing. */
const LIGHT = /* glsl */`
uniform vec3 uFur[9]; uniform vec3 uCloth[9]; uniform vec2 uRange; uniform float uPaint; uniform vec3 uTint; uniform vec3 uGlow;
vec3 painted(vec3 n, float cloth) {
  float b[9]; b[0] = 1.; b[1] = n.x; b[2] = n.y; b[3] = n.z; b[4] = n.x * n.y; b[5] = n.y * n.z; b[6] = 3. * n.z * n.z - 1.; b[7] = n.x * n.z; b[8] = n.x * n.x - n.y * n.y;
  vec3 s = vec3(0.); for (int i = 0; i < 9; i++) s += b[i] * mix(uFur[i], uCloth[i], cloth);
  return clamp(exp(s), uRange.x, uRange.y) * uPaint;
}`;

const VERT = /* glsl */`
#include <common>
#include <uv_pars_vertex>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
#include <fog_pars_vertex>
#include <logdepthbuf_pars_vertex>
varying vec2 vPic; varying vec3 vN; varying vec3 vToEye; uniform mat3 uLightTurn;
#ifdef FUR
uniform float uLayer; uniform float uLength; uniform vec3 uWind;
#endif
#ifdef HAIRY
attribute vec4 _fur; varying float vHair;
#endif
void main() {
  vPic = uv;
  #include <beginnormal_vertex>
  #include <morphinstance_vertex>
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <begin_vertex>
  #include <morphtarget_vertex>
  #ifdef FUR
    vec3 way = _fur.xyz / .7; float len = _fur.w * .04 * uLength;
    transformed += (normal * uLayer + (way * .75) * uLayer * uLayer) * len;
  #endif
  #ifdef HAIRY
    vHair = _fur.w * 40.;
  #endif
  #include <skinning_vertex>
  #include <project_vertex>
  vN = normalMatrix * objectNormal; vToEye = -mvPosition.xyz;
  #include <logdepthbuf_vertex>
  #include <fog_vertex>
}`;

const FRAG = /* glsl */`
#include <common>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
uniform sampler2D uPicture; uniform float uCloth01; uniform mat3 uLightTurn; varying vec2 vPic; varying vec3 vN; varying vec3 vToEye;
${LIGHT}
#ifdef HAIRY
varying float vHair; uniform vec3 uPuff;
#endif
#ifdef FUR
uniform float uLayer; uniform float uCells;
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
#endif
void main() {
  #include <logdepthbuf_fragment>
  vec3 n = normalize(vN); float a = 1.; vec3 c = texture2D(uPicture, vPic).rgb;
  #ifdef FUR
    float facing = abs(dot(n, normalize(vToEye))), edge = 1. - smoothstep(.22, .62, facing); if (edge < .02) discard;
    edge *= smoothstep(.6, 3., vHair); vec2 g = vPic * uCells, id = floor(g), f = fract(g) - .5; float px = length(fwidth(g)), r = hash(id), tall = .45 + .55 * r;
    float thick = .62 * (1. - uLayer / tall), hair = smoothstep(thick + .18 + px * .5, thick - .18 - px * .5, length(f + (vec2(hash(id + 7.), hash(id + 13.)) - .5) * .4)) * step(uLayer, tall);
    a = mix(hair, pow(1. - uLayer, 1.6) * .75, smoothstep(.45, 1.1, px)) * edge; c *= .94 + .26 * uLayer * uLayer + .10 * (r - .5); if (a < .02) discard;
  #endif
  #ifndef EYES
    c *= painted(uLightTurn * n, uCloth01);
    #ifdef HAIRY
      c *= mix(vec3(1.), mix(uPuff, vec3(1.), pow(1. - clamp(dot(n, normalize(vToEye)), 0., 1.), 1.1)), smoothstep(12., 12.8, vHair));      // the tail: dark between the hairs, pale at their tips
    #endif
  #endif
  gl_FragColor = vec4(c * uTint + uGlow, a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <fog_fragment>
}`;

/* ------------------------------------------------------------------ soft parts: ears, tail, coat, cords */
class Soft {
  constructor(bones, info, root) {
    this.root = root; this.list = []; const v = (a) => new THREE.Vector3(...a);
    root.traverse((b) => { const o = info[b.name]; if (b.isBone && o) this.list.push({ b, tip: v(o.tip), dir: v(o.tip).normalize(), len: v(o.tip).length(), k: o.k, c: o.c, hang: o.hang, limit: Math.sin(o.limit * Math.PI / 180), wall: o.wall ? v(o.wall[0]) : null, max: o.wall ? o.wall[1] : 0, x: null, u: new THREE.Vector3(), aim: b.quaternion.clone() }); });
    this.names = new Set(this.list.map((o) => o.b.name)); this.push = new THREE.Vector3(); this.left = 0;
  }
  reset() { for (const o of this.list) { o.x = null; o.u.set(0, 0, 0); } }
  update(dt) {
    const S = Soft, h = 1 / 120, scale = this.root.getWorldScale(S.s).y; this.left = Math.min(this.left + dt, .1); const steps = Math.floor(this.left / h); this.left -= steps * h; const blend = steps;
    for (const o of this.list) {
      const p = o.b.parent; p.updateWorldMatrix(false, false); p.matrixWorld.decompose(S.pp, S.pq, S.ps); S.at.copy(o.b.position).applyMatrix4(p.matrixWorld); const len = o.len * scale;
      S.d.copy(o.dir).applyQuaternion(o.aim).applyQuaternion(S.pq); S.f.set(0, 0, 1).applyQuaternion(S.pq); const yaw = Math.atan2(S.f.x, S.f.z); S.down.copy(o.dir).applyAxisAngle(S.up, yaw); S.d.lerp(S.down, o.hang).normalize(); S.goal.copy(S.at).addScaledVector(S.d, len);
      if (!o.x || o.x.distanceToSquared(S.goal) > len * len * 25) { o.x = (o.x || new THREE.Vector3()).copy(S.goal); o.u.set(0, 0, 0); }
      S.pi.copy(S.pq).invert(); if (!blend) { this.turn(o, S.at, len); continue; }
      for (let i = 0; i < steps; i++) { o.u.addScaledVector(S.t.subVectors(S.goal, o.x), o.k * h).addScaledVector(this.push, h).multiplyScalar(Math.exp(-o.c * h)); o.x.addScaledVector(o.u, h); }
      this.turn(o, S.at, len);
    }
  }
  turn(o, at, len) {
    const S = Soft, l = S.t.subVectors(o.x, at).normalize().applyQuaternion(S.pi), along = l.dot(o.dir), e = l.addScaledVector(o.dir, -along); let m = e.length();
    if (along < 0) { e.divideScalar(m || 1); m = 1; }
    if (m > 1e-6) e.multiplyScalar(o.limit * Math.tanh(m / o.limit) / m);
    if (o.wall) { const w = e.dot(o.wall); if (w > o.max) e.addScaledVector(o.wall, o.max - w); }
    S.l.copy(o.dir).multiplyScalar(Math.sqrt(Math.max(1 - e.lengthSq(), .02))).add(e); o.b.quaternion.setFromUnitVectors(o.dir, S.n.copy(S.l).normalize()); o.x.copy(S.l).applyQuaternion(S.pq).multiplyScalar(len).add(at); o.b.updateMatrix(); o.b.updateWorldMatrix(false, false);
  }
}
for (const k of ['s', 'pp', 'ps', 'at', 'd', 'f', 'down', 'goal', 't', 'l', 'n']) Soft[k] = new THREE.Vector3();
Soft.pq = new THREE.Quaternion(); Soft.pi = new THREE.Quaternion(); Soft.up = new THREE.Vector3(0, 1, 0);

/* ------------------------------------------------------------------ reading a text aloud with the mouth */
const LETTERS = { a: 'A', e: 'E', i: 'I', o: 'O', u: 'U', y: 'I', w: 'U', m: 'M', b: 'M', p: 'M', f: 'F', v: 'F', l: 'L', n: 'L', d: 'L', t: 'S', s: 'S', z: 'S', c: 'S', g: 'E', k: 'E', h: 'A', r: 'O', j: 'S', q: 'U', x: 'S' };
function mouthPlan(text, speed) {
  const plan = []; let t = .04; const s = text.toLowerCase();
  for (let i = 0; i < s.length; i++) {
    const c = s[i], m = LETTERS[c]; if (c === s[i - 1]) continue;
    if (m) { const vowel = 'aeiouy'.includes(c), d = (vowel ? .105 : .062) / speed; plan.push([t, d, m, vowel ? 1 : .8]); t += d; } else if (/[.!?]/.test(c)) t += .32 / speed; else if (/[,;:]/.test(c)) t += .18 / speed; else if (c === ' ') t += .045 / speed;
  }
  return { plan, end: t + .12 };
}

/* ------------------------------------------------------------------ */
export class Character {
  static async load(url, options) {
    const g = url.scene ? url : await new GLTFLoader().loadAsync(url), hair = {}; for (const [n, i] of Object.entries(g.asset.extras.hairIndex)) hair[n] = await g.parser.getDependency('accessor', i); return new Character(g, hair, options);
  }

  /** options: fur 'high' | 'low' | 'off'; shadow true | false */
  constructor(gltf, hair, { fur = 'high', shadow = true } = {}) {
    this.hair = hair;
    const info = this.info = gltf.asset.extras; this.object = gltf.scene; this.clips = {}; this.bones = {}; this.meshes = {};
    this.object.traverse((o) => { if (o.isBone) this.bones[o.name] = o; if (o.isMesh) this.meshes[o.name] = o; });
    this.start = Object.values(this.bones).map((bone) => ({ bone, p: bone.position.clone(), q: bone.quaternion.clone(), s: bone.scale.clone() }));
    this.#paint(fur, shadow);
    this.soft = new Soft(this.bones, info.soft, this.object); this.mixer = new THREE.AnimationMixer(this.object);
    for (const c of gltf.animations) {                              // soft parts are moved live, not from the file
      const live = c.clone(); live.tracks = live.tracks.filter((t) => !this.soft.names.has(t.name.split('.')[0])); this.clips[c.name] = this.mixer.clipAction(live); const loop = info.clips[c.name].loop; this.clips[c.name].setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce); this.clips[c.name].clampWhenFinished = !loop;
    }
    const m = this.meshes.face; this.shape = m.morphTargetDictionary; this.weights = m.morphTargetInfluences; this.eyeShape = this.meshes.eyes.morphTargetDictionary; this.eyeWeights = this.meshes.eyes.morphTargetInfluences;
    this.face = {}; this.mood = 'neutral'; this.moodAmount = 1; this.moodSpeed = 9; this.gaze = { x: 0, y: 0, gx: 0, gy: 0, target: null, next: 1, free: true, head: { x: 0, y: 0 } }; this.lids = { next: 2, t: -1, len: .22, twice: false }; this.talk = null; this.loud = null; this.time = 0; this.extra = {};
    this.mixer.addEventListener('finished', (e) => { if (this.now === e.action) { const done = this.done; this.done = null; this.play(this.rest || 'idle', { fade: .28 }); if (done) done(); } });
    this.play('idle', { fade: 0 }); this.object.updateWorldMatrix(true, true); this.mixer.update(0); this.soft.update(0);
  }

  #paint(level, shadow) {
    const i = this.info, V = (a) => a.map((c) => new THREE.Vector3(...c)), pic = {}; this.shells = [];
    for (const n of ['face', 'fur', 'clothes', 'eyes']) pic[n] = this.meshes[n].material.map;
    for (const t of new Set(Object.values(pic))) { t.anisotropy = 8; t.needsUpdate = true; }
    this.shared = { uFur: { value: V(i.light.fur) }, uCloth: { value: V(i.light.cloth) }, uRange: { value: new THREE.Vector2(...i.lightRange) }, uPaint: { value: i.paint }, uTint: { value: new THREE.Color(1, 1, 1) }, uGlow: { value: new THREE.Color(0, 0, 0) }, uLightTurn: { value: new THREE.Matrix3() }, uLength: { value: 1 }, uWind: { value: new THREE.Vector3() }, uCells: { value: 640 }, uPuff: { value: new THREE.Vector3(...i.puff) } };
    const make = (n, defines, more = {}, uniforms = {}) => { const m = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, defines, fog: true, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), ...this.shared, uPicture: { value: pic[n] }, uCloth01: { value: n === 'clothes' ? 1 : 0 }, ...uniforms }, ...more }); return m; };
    for (const n of ['face', 'fur', 'clothes', 'eyes']) { const m = this.meshes[n]; m.material = make(n, n === 'eyes' ? { EYES: 1 } : n === 'clothes' ? {} : { HAIRY: 1 }); m.castShadow = shadow; m.frustumCulled = false; m.geometry.deleteAttribute('color'); }
    this.setFur(level, make);
  }

  setFur(level, make = this.make) {
    this.make = make; for (const s of this.shells) s.removeFromParent(); this.shells = []; const layers = { high: 9, low: 5, off: 0 }[level] ?? level;
    for (const n of ['face', 'fur']) {
      const m = this.meshes[n], g = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(m.geometry.attributes)) g.setAttribute(k, a); g.morphAttributes = m.geometry.morphAttributes; g.morphTargetsRelative = true;
      g.setIndex(this.hair[n]); g.boundingSphere = m.geometry.boundingSphere;
      for (let l = 1; l <= layers; l++) {
        const s = new THREE.SkinnedMesh(g, make(n, { FUR: 1, HAIRY: 1 }, { transparent: true, depthWrite: false }, { uLayer: { value: l / layers * .97 } })); s.bind(m.skeleton, m.bindMatrix); s.name = `${n}-hair${l}`; s.frustumCulled = false; s.renderOrder = 1 + l; if (m.morphTargetInfluences) { s.morphTargetInfluences = m.morphTargetInfluences; s.morphTargetDictionary = m.morphTargetDictionary; } m.parent.add(s); this.shells.push(s);
      }
    }
  }

  /** start a movement. Movements that end go back to `rest` ('idle') by themselves; the promise tells when */
  play(name, { fade = .25, speed = 1, again = true } = {}) {
    const a = this.clips[name], c = this.info.clips[name]; if (!a) throw new Error(`No movement called "${name}". There are: ${Object.keys(this.clips).join(', ')}`);
    if (this.now === a && c.loop) { a.timeScale = speed; return Promise.resolve(); }
    const old = this.now; if (this.done) { this.done(); this.done = null; } a.enabled = true; a.timeScale = speed; if (again || !c.loop) a.reset(); a.setEffectiveWeight(1).play();
    if (old && old !== a && fade > 0) { if (c.speed && this.info.clips[old.getClip().name].speed) a.time = old.time / old.getClip().duration * a.getClip().duration; old.crossFadeTo(a, fade, false); } else if (old && old !== a) old.stop();
    this.now = a; this.nowName = name; if (c.loop) this.rest = name; this.clipFace = c.face || null; return c.loop ? Promise.resolve() : new Promise((r) => { this.done = r; });
  }
  /** how fast the ground must pass for this movement, in units per second */
  speedOf(name) { return (this.info.clips[name].speed || 0) * this.object.getWorldScale(new THREE.Vector3()).z; }
  /** a mood: neutral happy joy laugh sad surprised scared angry shy curious asleep sleepy love proud wink. null = follow the movement */
  feel(mood, amount = 1, speed = 9) { if (mood && !this.info.looks[mood]) throw new Error(`No mood called "${mood}". There are: ${Object.keys(this.info.looks).join(', ')}`); this.mood = mood; this.moodAmount = amount; this.moodSpeed = speed; return this; }
  /** look at a point, an object, or nothing (null = he looks around by himself) */
  lookAt(target) { this.gaze.target = target; return this; }
  blink() { this.lids.next = 0; return this; }
  /** move the mouth along with a text. Gives back how long it takes */
  say(text, speed = 1) { this.talk = { ...mouthPlan(text, speed), t: 0 }; return this.talk.end; }
  /** or along with a sound: pass a THREE.AudioAnalyser, or a function that gives 0..1; null stops */
  listen(source) { this.loud = !source ? null : typeof source === 'function' ? source : () => clamp(source.getAverageFrequency() / 90, 0, 1); return this; }
  /** colour of the world's light: tint(0xffd0a0) at sunset, tint(0x8090c0) at night */
  tint(color, glow = 0x000000) { this.shared.uTint.value.set(color); this.shared.uGlow.value.set(glow); return this; }

  /** stand exactly as on the drawing (true), or come back to life (false) */
  freeze(on = true) { this.frozen = on; if (on) this.soft.reset(); return this; }

  update(dt, camera) {
    if (this.frozen) { for (const b of this.start) { b.bone.position.copy(b.p); b.bone.quaternion.copy(b.q); b.bone.scale.copy(b.s); } this.weights.fill(0); this.eyeWeights.fill(0); this.object.updateMatrixWorld(true); return; }
    dt = Math.min(dt, .1); this.time += dt; this.mixer.update(dt); this.object.updateWorldMatrix(true, true); this.#look(dt); this.#face(dt); this.object.updateMatrixWorld(true); this.soft.update(dt);
  }

  #look(dt) {
    const g = this.gaze, head = this.bones.head, lim = this.info.eyes.turn, T = Character; let x = 0, y = 0, hx = 0, hy = 0; const asleep = this.look === 'asleep';
    if (g.target && !asleep) {
      const p = g.target.isVector3 ? T.v.copy(g.target) : g.target.getWorldPosition(T.v); head.updateWorldMatrix(true, false); const at = T.w.setFromMatrixPosition(this.bones.eyeR.matrixWorld).add(T.n.setFromMatrixPosition(this.bones.eyeL.matrixWorld)).multiplyScalar(.5); p.sub(at).applyQuaternion(this.bones.chest.getWorldQuaternion(T.q).invert());
      const yaw = Math.atan2(p.x, p.z) * 180 / Math.PI, pitch = -Math.atan2(p.y, Math.hypot(p.x, p.z)) * 180 / Math.PI, seen = Math.abs(yaw) < 110 ? 1 : 0; hx = clamp(yaw * .62, -48, 48) * seen; hy = clamp(pitch * .55, -24, 20) * seen; x = clamp(yaw * seen - g.head.x, -lim[0], lim[0]); y = clamp(pitch * seen - g.head.y, -lim[1], lim[1]);
    } else if (!asleep) {                                                         // small jumps of the eyes, as everybody does
      if ((g.next -= dt) < 0) { const far = Math.random() < .35; g.gx = far ? (Math.random() - .5) * 26 : (Math.random() - .5) * 5; g.gy = far ? (Math.random() - .5) * 12 : (Math.random() - .5) * 3; g.next = far ? .5 + Math.random() * 1.4 : .5 + Math.random() * 2.6; if (far && Math.random() < .5) this.lids.next = Math.min(this.lids.next, .02); }
      if (g.free) { x = g.gx; y = g.gy; }
    }
    g.x = ease(g.x, x, 26, dt); g.y = ease(g.y, y, 26, dt); g.head.x = ease(g.head.x, hx, 5.5, dt); g.head.y = ease(g.head.y, hy, 5.5, dt);
    const r = Math.PI / 180; T.q.setFromEuler(T.e.set(g.head.y * r, g.head.x * r, -g.head.x * .10 * r, 'YXZ')); head.quaternion.premultiply(T.q); T.q.setFromEuler(T.e.set(g.y * r, g.x * r, 0, 'YXZ')); this.bones.eyeR.quaternion.copy(T.q); this.bones.eyeL.quaternion.copy(T.q);
  }

  #face(dt) {
    const f = this.face, goal = {}, look = this.look = this.mood && this.mood !== 'neutral' ? this.mood : this.clipFace || this.mood || 'neutral', put = (o, k) => { for (const [n, v] of Object.entries(o)) { if (n in this.eyeShape || n in this.shape || n === 'blink' || n === 'joy') goal[n] = (goal[n] || 0) + v * k; else { goal[n + '_R'] = (goal[n + '_R'] || 0) + v * k; goal[n + '_L'] = (goal[n + '_L'] || 0) + v * k; } } };
    put(this.info.looks[look], this.moodAmount); put(this.extra, 1);
    // the mouth, while he talks
    let talking = 0; const m = {};
    if (this.talk) { const k = this.talk; k.t += dt; for (const [t, d, n, w] of k.plan) { const u = (k.t - t + .035) / (d + .07); if (u > 0 && u < 1) { const a = Math.sin(Math.PI * u) ** .8 * w; for (const [s, v] of Object.entries(this.info.mouths[n])) m[s] = Math.max(m[s] || 0, v * a); } } talking = 1; if (k.t > k.end) this.talk = null; }
    if (this.loud) { const l = this.loud(); m.jawOpen = Math.max(m.jawOpen || 0, l * .85); m.pucker = (m.pucker || 0) + l * .3 * (.5 + .5 * Math.sin(this.time * 9)); talking = Math.max(talking, Math.min(1, l * 6)); }
    if (talking) { for (const k of ['jawOpen', 'mouthClose', 'pucker']) goal[k] = (goal[k] || 0) * (1 - .8 * talking); goal.smile = (goal.smile || 0) * (1 - .35 * talking); for (const [s, v] of Object.entries(m)) goal[s] = (goal[s] || 0) + v; }
    for (const n of new Set([...Object.keys(f), ...Object.keys(goal)])) f[n] = ease(f[n] || 0, goal[n] || 0, talking && n in m ? 30 : this.moodSpeed * (n === 'blink' || n === 'joy' ? 1.6 : 1), dt);
    // blinking: shut quickly, open slowly
    const l = this.lids; if ((l.next -= dt) < 0 && l.t < 0) { l.t = 0; l.twice = Math.random() < .15; l.next = 1.6 + Math.random() * 3.6; } let b = 0; if (l.t >= 0) { l.t += dt; const u = l.t / l.len; b = u < .32 ? smooth(u / .32) : u < .45 ? 1 : u < 1 ? 1 - smooth((u - .45) / .55) : 0; if (u >= 1) { l.t = -1; if (l.twice) { l.twice = false; l.next = .04; } } }
    const W = this.weights, D = this.shape, set = (n, v) => { if (n in D) W[D[n]] = v; }; for (const n in D) W[D[n]] = 0; const down = clamp(this.gaze.y / 17, -1, 1);
    for (const q of ['_R', '_L']) {
      const joy = clamp((f.joy || 0) + (f['joy' + q] || 0), 0, 1), rest = clamp((f.blink || 0) + (f['blink' + q] || 0) + Math.max(down, 0) * .22, 0, 1), shut = clamp(Math.max(rest, b) * (1 - joy), 0, 1), open = 1 - Math.max(joy, shut), t4 = (v) => 4 * v * (1 - v);
      set('blink' + q, shut); set('blinkFix' + q, t4(shut)); set('joy' + q, joy); set('joyFix' + q, t4(joy)); set('wide' + q, clamp((f['wide' + q] || 0) + Math.max(-down, 0) * .5, 0, 1.2) * open); set('cheer' + q, clamp(f['cheer' + q] || 0, 0, 1) * open); set('browDown' + q, f['browDown' + q] || 0); set('browSad' + q, f['browSad' + q] || 0); set('browUp' + q, (f['browUp' + q] || 0) + Math.max(-down, 0) * .22 - b * .10);
    }
    const jaw = clamp(f.jawOpen || 0, 0, 1.1); for (const n of ['smile', 'frown', 'pucker', 'lipUp', 'noseUp', 'cheekPuff']) set(n, clamp(f[n] || 0, 0, 1.1)); set('jawOpen', jaw); set('mouthClose', clamp(f.mouthClose || 0, 0, 1) * clamp(1 - jaw * 1.6, 0, 1));
    const E = this.eyeWeights, G = this.eyeShape; E[G.pupilBig] = clamp(f.pupilBig || 0, 0, 1); E[G.pupilSmall] = clamp(f.pupilSmall || 0, 0, 1);
  }

  dispose() { this.mixer.stopAllAction(); this.object.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } }); for (const m of Object.values(this.meshes)) m.material.uniforms?.uPicture.value.dispose(); this.object.removeFromParent(); }
}
Character.v = new THREE.Vector3(); Character.w = new THREE.Vector3(); Character.n = new THREE.Vector3(); Character.q = new THREE.Quaternion(); Character.e = new THREE.Euler();
