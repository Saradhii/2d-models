"""Writes one .glb file: meshes with bones and shapes, animations, pictures. Checked with three.js."""
import json, struct, numpy as np

F32, U8, I8, U16, U32 = 5126, 5121, 5120, 5123, 5125
KIND = {np.dtype('f4'): F32, np.dtype('u1'): U8, np.dtype('i1'): I8, np.dtype('u2'): U16, np.dtype('u4'): U32}


class Glb:
    def __init__(self, extras=None, generator='2d-models pipeline'):
        self.b = bytearray(); self.j = dict(asset=dict(version='2.0', generator=generator, extras=extras or {}), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], skins=[], accessors=[], bufferViews=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)], animations=[], extensionsUsed=['KHR_materials_unlit', 'KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'])

    def view(self, data, target=None):
        while len(self.b) % 4: self.b += b'\0'
        v = dict(buffer=0, byteOffset=len(self.b), byteLength=len(data)); self.b += data
        if target: v['target'] = target
        self.j['bufferViews'].append(v); return len(self.j['bufferViews']) - 1

    def normals(self, n):
        """three small numbers and an empty one, so every normal starts at a multiple of four"""
        n = np.where(np.linalg.norm(n, axis=1, keepdims=True) > 1e-6, n, [0, 0, 1.]); n = n / np.linalg.norm(n, axis=1, keepdims=True); a = np.c_[np.clip(np.round(n * 127), -127, 127).astype('i1'), np.zeros(len(n), 'i1')]; v = self.view(a.tobytes(), 34962); self.j['bufferViews'][v]['byteStride'] = 4
        self.j['accessors'].append(dict(bufferView=v, componentType=I8, normalized=True, count=len(a), type='VEC3')); return len(self.j['accessors']) - 1

    def acc(self, a, target=None, norm=False, minmax=False):
        a = np.ascontiguousarray(a); n = 1 if a.ndim == 1 else a.shape[1]; t = {1: 'SCALAR', 3: 'VEC3', 4: 'VEC4', 2: 'VEC2', 16: 'MAT4'}[n]; d = dict(bufferView=self.view(a.tobytes(), target), componentType=KIND[a.dtype], count=len(a), type=t)
        if target and a.ndim > 1: assert a.shape[1] * a.dtype.itemsize % 4 == 0
        if norm: d['normalized'] = True
        if minmax: d['min'], d['max'] = np.atleast_1d(a.min(0)).tolist(), np.atleast_1d(a.max(0)).tolist()
        self.j['accessors'].append(d); return len(self.j['accessors']) - 1

    def sparse(self, a, eps):
        i = np.nonzero(np.abs(a).max(1) > eps)[0]; i = i if len(i) else np.array([0]); v = a[i].astype('f4')
        d = dict(componentType=F32, count=len(a), type='VEC3', min=np.minimum(v.min(0), 0).tolist(), max=np.maximum(v.max(0), 0).tolist(), sparse=dict(count=len(i), indices=dict(bufferView=self.view(i.astype('u4').tobytes()), componentType=U32), values=dict(bufferView=self.view(v.tobytes())))); self.j['accessors'].append(d); return len(self.j['accessors']) - 1

    def image(self, data, mime, name): self.j['images'].append(dict(bufferView=self.view(data), mimeType=mime, name=name)); self.j['textures'].append(dict(sampler=0, source=len(self.j['images']) - 1)); return len(self.j['textures']) - 1

    def material(self, name, tex, double=False):
        self.j['materials'].append(dict(name=name, pbrMetallicRoughness=dict(baseColorTexture=dict(index=tex), metallicFactor=0, roughnessFactor=1), extensions=dict(KHR_materials_unlit={}), **(dict(doubleSided=True) if double else {}))); return len(self.j['materials']) - 1

    def node(self, name, t=(0, 0, 0), **k): self.j['nodes'].append(dict(name=name, translation=[float(q) for q in t], **k)); return len(self.j['nodes']) - 1

    def bones(self, names, parent, pos):
        """identity turns at rest, so a turn in an animation is simply a turn around the picture's own directions"""
        ix = [self.node(n, pos[i] - (pos[parent[i]] if parent[i] >= 0 else 0)) for i, n in enumerate(names)]
        for i, p in enumerate(parent):
            if p >= 0: self.j['nodes'][ix[p]].setdefault('children', []).append(ix[i])
        m = np.tile(np.eye(4, dtype='f4'), (len(names), 1, 1)); m[:, 3, :3] = -pos; self.j['skins'].append(dict(joints=ix, skeleton=ix[0], inverseBindMatrices=self.acc(m.reshape(-1, 16)))); self.bone = dict(zip(names, ix)); return ix

    def mesh(self, name, T, V, N, uv, col, ji, jw, mat, fur=None, shapes=None, eps=1e-5):
        w = np.round(jw * 255).astype(int); w[np.arange(len(w)), w.argmax(1)] += 255 - w.sum(1)
        at = dict(POSITION=self.acc(V.astype('f4'), 34962, minmax=True), NORMAL=self.normals(N), TEXCOORD_0=self.acc(np.clip(np.round(uv * 65535), 0, 65535).astype('u2'), 34962, True), JOINTS_0=self.acc(ji.astype('u1'), 34962), WEIGHTS_0=self.acc(w.astype('u1'), 34962, True))
        if col is not None: at['COLOR_0'] = self.acc(np.c_[np.clip(np.round(col * 255), 0, 255).astype('u1'), np.full(len(col), 255, 'u1')], 34962, True)
        if fur is not None: at['_FUR'] = self.acc(np.clip(np.round(fur * 127), -127, 127).astype('i1'), 34962, True)
        p = dict(attributes=at, indices=self.acc(T.reshape(-1).astype('u4' if len(V) > 65535 else 'u2'), 34963), material=mat); m = dict(name=name, primitives=[p])
        if shapes: p['targets'] = [dict(POSITION=self.sparse(s, eps)) for s in shapes.values()]; m['weights'] = [0.] * len(shapes); m['extras'] = dict(targetNames=list(shapes))
        self.j['meshes'].append(m); return len(self.j['meshes']) - 1

    def animation(self, name, times, tracks, extras=None):
        """tracks: [(bone, 'rotation' | 'translation' | 'scale', values)]; steady tracks are left out"""
        a = dict(name=name, channels=[], samplers=[]); ti = self.acc(np.asarray(times, 'f4'), minmax=True)
        for bone, path, v in tracks: a['channels'].append(dict(sampler=len(a['samplers']), target=dict(node=self.bone[bone], path=path))); a['samplers'].append(dict(input=ti, output=self.acc(np.asarray(v, 'f4')), interpolation='LINEAR'))
        if extras: a['extras'] = extras
        self.j['animations'].append(a)

    def save(self, path):
        while len(self.b) % 4: self.b += b'\0'
        j = {k: v for k, v in self.j.items() if v != []}; j['buffers'] = [dict(byteLength=len(self.b))]; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
        with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(s) + len(self.b)) + struct.pack('<II', len(s), 0x4E4F534A) + s + struct.pack('<II', len(self.b), 0x004E4942) + bytes(self.b))
