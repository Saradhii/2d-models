// a .glb with its number lists written as differences to the point before, first all low bytes, then all high bytes: same length, packs much smaller
const lists = (bytes) => { const d = new DataView(bytes.buffer, bytes.byteOffset), n = d.getUint32(12, true), j = JSON.parse(new TextDecoder().decode(bytes.subarray(20, 20 + n))), at = 28 + n, size = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4 }; return j.accessors.map((a) => { const v = j.bufferViews[a.bufferView], c = size[a.componentType]; return { from: at + (v.byteOffset ?? 0), length: v.byteLength, c, step: v.byteStride ? v.byteStride / c : 3 }; }); };
const kinds = { 1: Uint8Array, 2: Uint16Array, 4: Uint32Array };
export function pack(bytes) {
  const out = bytes.slice(); for (const { from, length, c, step } of lists(bytes)) { const a = new kinds[c](bytes.slice(from, from + length).buffer), m = a.length, r = m / step; let p = from; for (let s = 0; s < step; s++) { const e = new kinds[c](r); for (let i = 0; i < r; i++) e[i] = a[i * step + s] - (i ? a[(i - 1) * step + s] : 0); const b = new Uint8Array(e.buffer); for (let q = 0; q < c; q++) for (let i = 0; i < r; i++) out[p++] = b[i * c + q]; } } return out;
}
export function unpack(bytes) {
  const out = bytes.slice(); for (const { from, length, c, step } of lists(bytes)) { const a = new kinds[c](length / c), r = a.length / step; let p = from; for (let s = 0; s < step; s++) { const b = new Uint8Array(r * c); for (let q = 0; q < c; q++) for (let i = 0; i < r; i++) b[i * c + q] = bytes[p++]; const e = new kinds[c](b.buffer); let v = 0; for (let i = 0; i < r; i++) { v += e[i]; a[i * step + s] = v; } } out.set(new Uint8Array(a.buffer), from); } return out;
}
