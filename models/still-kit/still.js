/* Shows one of our characters standing still. Seen straight from the front, the side or the back it is the drawing.

   const fox = await Still.load('fox.glb');  scene.add(fox.object);
   // every picture:
   fox.update(camera);
*/
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const smooth = (t) => { t = Math.min(1, Math.max(0, t)); return t * t * (3 - 2 * t); }, N = 15;

/** where the viewer stands around the character -> how much of the front, side and back drawing counts. Degrees; minus = its right side */
export function share(yaw) {
  yaw = ((yaw + 180) % 360 + 360) % 360 - 180; const a = Math.abs(yaw) / 90, right = yaw < 0;
  const side = a <= 1 ? smooth(a) : 1 - smooth(a - 1), back = a <= 1 ? 0 : smooth(a - 1); return { front: 1 - side - back, side, back, right };
}

/* The drawings have light painted in. The picture on the model holds the colours without it; the shader puts the light of the
   nearest drawings back for the direction every spot faces. The drawings also place a collar or a cuff a little differently:
   three small shape changes, blended the same way, bring everything to where that drawing has it. */
const VERT = /* glsl */`
#include <common>
#include <fog_pars_vertex>
#include <logdepthbuf_pars_vertex>
attribute vec4 _seen; uniform vec4 uSee; uniform vec3 uAxes[3]; uniform vec4 uStand; uniform vec3 uMid; varying vec4 vDraw; attribute vec4 _open; attribute vec3 _side; attribute vec3 _side2; attribute vec3 _back; uniform vec3 uShape; uniform float uMove; varying vec2 vPic; varying vec3 vN; varying float vOpen; varying vec2 vSpot; uniform vec3 uRight; uniform vec4 uPlace;
void main() {
  // where this spot lies in the nearest drawing: seen from where the artist stood, in the shape of that drawing
  vec3 q = uPlace.xyz + (position + (_side * uSee.y + _side2 * uSee.z + _back * uSee.w) * uMove) * uPlace.w; if (uSee.z > .5) q.x = 2. * uMid.x - q.x; q.y -= uMid.y; q = vec3(dot(q, uAxes[0]), dot(q, uAxes[1]), dot(q, uAxes[2]));
  float k = uStand.y * uStand.x / (uStand.x - q.z) * 1000., seen = dot(_seen, uSee) * 255.; vDraw = vec4((uStand.z + k * q.x) / 1200., (uStand.w - k * q.y) / 1200., step(.5, seen), max(seen - 1., 0.) / 254.); vPic = uv; vOpen = _open.x; vec3 p0 = uPlace.xyz + position * uPlace.w; vSpot = vec2((p0.y - .45) / .45, dot(p0, uRight) / .3); vec3 transformed = position + (_side * uShape.x + _side2 * uShape.y + _back * uShape.z) * uMove; vN = normalMatrix * normal; vec4 mvPosition = modelViewMatrix * vec4(transformed, 1.); gl_Position = projectionMatrix * mvPosition;
  #include <logdepthbuf_vertex>
  #include <fog_vertex>
}`;
const FRAG = /* glsl */`
#include <common>
#include <fog_pars_fragment>
#include <logdepthbuf_pars_fragment>
uniform sampler2D uDrawn; uniform float uOff; varying vec4 vDraw; uniform sampler2D uPicture; uniform vec3 uLight[${N}]; uniform vec2 uRange; uniform float uPaint; uniform float uOpenMin; uniform vec3 uTint; varying vec2 vPic; varying vec3 vN; varying float vOpen; varying vec2 vSpot;
void main() {
  #include <logdepthbuf_fragment>
  vec3 c = texture2D(uPicture, vPic).rgb;
  #ifndef EYES
    vec3 n = normalize(vN); float z = clamp(n.z, .15, 1.), e = 1. - z;
    vec3 s = uLight[0] + uLight[1] * n.x + uLight[2] * n.y + uLight[3] * z + uLight[4] * n.x * n.y + uLight[5] * n.y * z + uLight[6] * (3. * z * z - 1.) + uLight[7] * n.x * z + uLight[8] * (n.x * n.x - n.y * n.y) + uLight[9] * e * e * e + uLight[10] * (1. - vOpen) * uOpenMin
      + uLight[11] * vSpot.x + uLight[12] * (vSpot.x * vSpot.x - .33) + uLight[13] * vSpot.y + uLight[14] * (vSpot.y * vSpot.y - .33);
    c *= clamp(exp(s), uRange.x, uRange.y) * uPaint;
  #endif
  // close to a drawn direction: the drawing's own pixels
  float r = 5. + 39. * vDraw.w; c = mix(c, texture2D(uDrawn, vDraw.xy).rgb, clamp(vDraw.z, 0., 1.) * (1. - smoothstep(r * .25, r, max(uOff - .6, 0.))));
  gl_FragColor = vec4(c * uTint, 1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #include <fog_fragment>
}`;

export class Still {
  static async load(url) {
    const gltf = url.scene ? url : await new GLTFLoader().loadAsync(url), sheets = {}; for (const [k, i] of Object.entries(gltf.asset.extras.sheets)) { const t = sheets[k] = await gltf.parser.getDependency('texture', i); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.needsUpdate = true; } return new Still(gltf, sheets);
  }
  constructor(gltf, sheets) {
    this.sheets = sheets; this.see = { value: new THREE.Vector4(1, 0, 0, 0) }; this.off = { value: 90 }; this.drawn = { value: sheets.front }; this.axes = { value: [0, 1, 2].map(() => new THREE.Vector3()) }; this.where = { value: new THREE.Vector4() }; this.mid = { value: new THREE.Vector3() }; this.dir = new THREE.Vector3();
    this.object = gltf.scene; const i = this.info = gltf.asset.extras, V = (a) => a.map((c) => new THREE.Vector3(...c)); this.parts = []; this.shape = { value: new THREE.Vector3() }; this.right = { value: new THREE.Vector3(1, 0, 0) }; this.tint = { value: new THREE.Color(1, 1, 1) };
    this.object.traverse((o) => {
      if (!o.isMesh) return; const eyes = o.name === 'eyes', l = i.light[o.name] || {}, map = o.material.map, light = Object.fromEntries(Object.entries(l).map(([k, a]) => [k, V(a)])); map.anisotropy = 8; map.needsUpdate = true; const now = Array.from({ length: N }, () => new THREE.Vector3());
      o.material = new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, fog: true, side: o.name.startsWith('locks') ? THREE.DoubleSide : THREE.FrontSide, defines: eyes ? { EYES: 1 } : {}, uniforms: { ...THREE.UniformsUtils.clone(THREE.UniformsLib.fog), uPicture: { value: map }, uDrawn: this.drawn, uSee: this.see, uAxes: this.axes, uStand: this.where, uMid: this.mid, uOff: this.off, uLight: { value: now }, uRange: { value: new THREE.Vector2(...i.lightRange) }, uPaint: { value: i.paint }, uOpenMin: { value: i.openMin }, uShape: this.shape, uRight: this.right, uPlace: { value: new THREE.Vector4(o.position.x, o.position.y, o.position.z, o.scale.x) }, uTint: this.tint, uMove: { value: o.geometry.userData.move ?? o.userData.move ?? gltf.parser.json.meshes.find((m) => m.name === o.name).extras.move } } });
      o.frustumCulled = false; this.parts.push({ now, light, any: light.front || light.side || light.back });
    });
    this.at = new THREE.Vector3(); this.from = [['front', 0], ['side', -Math.PI / 2], ['side', Math.PI / 2], ['back', Math.PI]].map(([k, a]) => { const t = i.drawings[k].tilt; return { k, mid: i.drawings[k].mid, dir: new THREE.Vector3(Math.sin(a) * Math.cos(t), Math.sin(t), Math.cos(a) * Math.cos(t)) }; });
  }
  /** view: fixed share, or worked out from where the camera is */
  update(camera, yaw = null) {
    this.object.updateWorldMatrix(true, false); this.object.worldToLocal(this.at.setFromMatrixPosition(camera.matrixWorld)); if (yaw === null) yaw = Math.atan2(this.at.x, this.at.z) * 180 / Math.PI;
    let best = -2, one = 0; this.from.forEach((f, j) => { const d = this.dir.copy(this.at).setY(this.at.y - f.mid).normalize().dot(f.dir); if (d > best) { best = d; one = j; } }); this.see.value.set(0, 0, 0, 0).setComponent(one, 1); this.off.value = Math.acos(Math.min(best, 1)) * 180 / Math.PI; const d = this.info.drawings[this.from[one].k]; this.drawn.value = this.sheets[this.from[one].k]; d.axes.forEach((a, j) => this.axes.value[j].set(...a)); this.where.value.set(d.far, d.scale, d.x, d.y); this.mid.value.set(this.info.middle, d.mid, 0);
    const w = share(yaw), t = yaw * Math.PI / 180; this.right.value.set(Math.cos(t), 0, -Math.sin(t)); this.shape.value.set(w.right ? w.side : 0, w.right ? 0 : w.side, w.back);
    for (const p of this.parts) if (p.any) for (let j = 0; j < N; j++) { const v = p.now[j].set(0, 0, 0); for (const k of ['front', 'side', 'back']) if (w[k]) v.addScaledVector((p.light[k] || p.any)[j], w[k]); }
    return w;
  }
  /** puts a camera where the artist stood for a drawing. size: how many screen dots the 1200-dot drawing covers, (x, y): its top left corner */
  stand(camera, view, W, H, size, x, y) {
    const d = this.info.drawings[view], k = size / 1200, a = { front: 0, side: -Math.PI / 2, back: Math.PI }[view], f = d.scale * d.far * 1000 * k, c = Math.cos(d.tilt), s = Math.sin(d.tilt); camera.position.set(Math.sin(a) * c * d.far, d.mid + s * d.far, Math.cos(a) * c * d.far); camera.up.set(0, 1, 0); camera.lookAt(0, d.mid, 0); camera.updateMatrixWorld();
    const n = Math.max(d.far - 1.5, .1), r = d.far + 1.5, ox = x + d.x * k, oy = y + d.y * k; camera.projectionMatrix.set(2 * f / W, 0, 1 - 2 * ox / W, 0, 0, 2 * f / H, 2 * oy / H - 1, 0, 0, 0, -(r + n) / (r - n), -2 * r * n / (r - n), 0, 0, -1, 0); camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert(); return { front: 0, side: -90, back: 180 }[view];
  }
}
