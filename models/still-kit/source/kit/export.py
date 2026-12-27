"""kit.sh <character> export : the painted model as one .glb file -> out/<character>/<character>.glb, and the plain-colour picture"""
import io, json, os, pickle, sys, numpy as np, cv2
import coat, locks as lk; from coat import *; from glb import *
for n in ('Bulb', 'Coat'): setattr(sys.modules['__main__'], n, getattr(coat, n))
SC = .001; AO0 = -1.3
to3 = lambda a: np.asarray(a)[..., [0, 2, 1]]


def near_order(V):
    q = ((V - V.min(0)) / max(np.ptp(V, axis=0).max(), 1e-9) * 1023).astype(np.int64); m = np.zeros(len(V), np.int64)
    for b in range(10):
        for j in range(3): m |= ((q[:, j] >> b) & 1) << (3 * b + j)
    return m


class Small(Glb):
    def raw(self, a, comp, kind, norm=True, lohi=None):
        a = np.ascontiguousarray(a); st = a.shape[1] * a.dtype.itemsize; v = self.view(a.tobytes(), 34962); self.j['bufferViews'][v]['byteStride'] = st; n = {'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[kind]
        d = dict(bufferView=v, componentType=comp, normalized=norm, count=len(a), type=kind)
        if lohi: d['min'], d['max'] = a[:, :n].min(0).tolist(), a[:, :n].max(0).tolist()
        self.j['accessors'].append(d); return len(self.j['accessors']) - 1

    def part(self, name, T, V, N, uv, extra, moves, mat, draw):
        """small numbers: places as 16 bit, directions and shape changes as 8 bit"""
        o = np.argsort(near_order(V), kind='stable'); back = np.empty_like(o); back[o] = np.arange(len(o)); V, N, uv, extra = V[o], N[o], uv[o], extra[o]; moves = {k: a[o] for k, a in moves.items()}; draw = {k: a[o] for k, a in draw.items()}; T = back[T]; T = np.take_along_axis(T, (np.arange(3)[None] + T.argmin(1)[:, None]) % 3, 1); T = T[np.lexsort((T[:, 1], T[:, 0]))]          # neighbours in space are neighbours in the file: it packs better
        c = (V.min(0) + V.max(0)) / 2; R = float(np.abs(V - c).max()) + 1e-6; pad = lambda a, t: np.c_[a, np.zeros(len(a), a.dtype)].astype(t); q = lambda a, m, t: np.clip(np.round(a * m), -m, m).astype(t); mv = max(float(max(np.abs(a).max() for a in moves.values())), 1e-5)
        at = dict(POSITION=self.raw(pad(q((V - c) / R, 32767, 'i2'), 'i2'), 5122, 'VEC3', lohi=True), NORMAL=self.normals(N), TEXCOORD_0=self.raw(np.clip(np.round(uv * 65535), 0, 65535).astype('u2'), U16, 'VEC2'), _OPEN=self.raw(np.clip(np.round(extra * 255), 0, 255).astype('u1'), U8, 'VEC4'))
        for k, a in moves.items(): at['_' + k.upper()] = self.raw(pad(q(a / mv, 127, 'i1'), 'i1'), I8, 'VEC3')
        at['_SEEN'] = self.raw(np.stack([np.where(draw[v][:, 2] > 0, 1 + np.round(np.clip(draw[v][:, 3], 0, 1) * 254), 0) for v in VIEWS], -1).astype('u1'), U8, 'VEC4')          # per drawing: 0 = hidden there, 1-255 = how far it may turn
        self.j['meshes'].append(dict(name=name, primitives=[dict(attributes=at, indices=self.acc(T.reshape(-1).astype('u4' if len(V) > 65535 else 'u2'), 34963), material=mat)], extras=dict(move=mv / R))); return self.node(name, c, mesh=len(self.j['meshes']) - 1, scale=[R] * 3)


def picture_bytes(im, kind, q):
    b = io.BytesIO(); Image.fromarray(im).save(b, 'JPEG', quality=q, subsampling=0, optimize=True) if kind == 'jpeg' else Image.fromarray(im).save(b, 'WEBP', quality=q, method=6); return b.getvalue()


def write(c, path, kind='jpeg', q=90, size=None):
    A = c.A; paint = float(np.percentile(c.im, 99.97)); im = (srgb(np.clip(c.im / paint, 0, 1)) * 255 + .5).astype(np.uint8); TS = A['size']
    if size and size != TS: im = cv2.resize(im, (size, size), interpolation=cv2.INTER_AREA)
    cams_ = {v: dict(far=k.D * SC, scale=k.s, x=k.cx, y=k.cy, tilt=k.tilt, turn=k.turn, mid=k.ZC * SC, axes=[np.round(to3(a), 7).tolist() for a in k.frame()]) for v, k in c.C.items() if v != 'side2'}
    light = {k: {v: np.round(c.light[v, k if k != 'locks' else c.furs[0]].c, 4).tolist() for v in ('front', 'side', 'back') if (v, k if k != 'locks' else c.furs[0]) in c.light} for k in c.names if k != 'locks'}; light.update({'locks_' + f: light[f] for f in c.furs})
    g = Small(extras=dict(character=NAME, paint=paint, lightRange=[Bulb.lo, Bulb.hi], openMin=AO0, middle=S.MX * SC, light=light, drawings=cams_)); kids = []; ti = g.image(picture_bytes(im, kind, q), 'image/' + kind, NAME + '_paint'); g.j['asset']['extras']['sheets'] = {v: g.image(picture_bytes((c.sheet[v] * 255 + .5).astype(np.uint8), kind, 92 if kind == 'jpeg' else 90), 'image/' + kind, NAME + '_' + v) for v in ('front', 'side', 'back')}; tw = np.concatenate([c.eye_im['R'], c.eye_im['L']], 1); y, x = np.mgrid[:tw.shape[0], :tw.shape[1]]; tw = tw.copy(); tw[(x < 24) & (y < 24)] = .93 if not hasattr(S, 'GLINT') else S.GLINT
    te = g.image(picture_bytes((np.clip(tw, 0, 1) * 255 + .5).astype(np.uint8), kind, 94), 'image/' + kind, NAME + '_eyes'); m1, m2, m3 = g.material('paint', ti), g.material('eyes', te), g.material('hair', ti); g.j['materials'][m3]['doubleSided'] = True; count = {}
    if kind == 'webp':
        g.j['extensionsUsed'].append('EXT_texture_webp'); g.j['extensionsRequired'].append('EXT_texture_webp')
        for t in g.j['textures']: t['extensions'] = dict(EXT_texture_webp=dict(source=t.pop('source')))
    jobs = [(j, k, k, A['group'] == j) for j, k in enumerate(c.names) if k != 'locks']; j = c.names.index('locks'); lo = np.zeros(len(A['group']), int) - 1; q = A['group'] == j; lo[q] = c.lock_of[A['old'][q]]; jobs += [(j, 'locks', f, lo == i) for i, f in enumerate(c.furs) if (lo == i).any()]
    for j, k, base, sel in jobs:
        m = np.nonzero(sel)[0]; ix = np.full(len(A['group']), -1); ix[m] = np.arange(len(m)); T = A['T']; T = ix[T[sel[T[:, 0]]]]; o = A['old'][m]; N = c.N[k][o]; ex = np.zeros((len(m), 4)); ex[:, 0] = 1 - np.maximum(N[:, 3], AO0) / AO0; ex[:, 1] = float(k == 'locks')
        if k == 'locks': ex[:, 2] = lk.PLACE[o % lk.VP]
        nm = k if k != 'locks' else 'locks_' + base; kids.append(g.part(nm, T[:, ::-1], to3(c.M[k][0][o]) * SC, to3(N[:, :3]), A['UV'][m] / TS, ex, {v: to3(c.move[k][v][o]) * SC for v in ('side', 'side2', 'back')}, m1 if k != 'locks' else m3, {v: c.draw[k][v][o] for v in VIEWS})); count[nm] = len(T)
    EV, ET, EU, EM, n = [], [], [], {v: [] for v in ('side', 'side2', 'back')}, 0
    for h, (q_, e) in enumerate(c.EY.items()):
        b = ey.eyeball(c.C['front'], e); L = [(b['V'], b['T'], np.stack([((b['th'] * np.cos(b['a']) / ey.ETA + 1) / 2 + h) / 2, (1 - b['th'] * np.sin(b['a']) / ey.ETA) / 2], -1))]
        for x_, y_, rx, ry, tn in e['glints']: v_, t_ = ey.glint(c.C['front'], e, x_, y_, rx, ry, tn); L.append((v_, t_, np.full((len(v_), 2), [10 / 1024, 10 / 512])))
        for v_, t_, u_ in L:
            EV.append(v_); ET.append(t_ + n); EU.append(u_); n += len(v_)
            for w in EM: EM[w].append(np.repeat(c.move_eye[q_][w], len(v_), 0))
    EV, ET, EU = np.concatenate(EV), np.concatenate(ET), np.concatenate(EU); kids.append(g.part('eyes', ET[:, ::-1], to3(EV) * SC, to3(normals(EV, ET)), EU, np.zeros((len(EV), 4)), {k: to3(np.concatenate(v)) * SC for k, v in EM.items()}, m2, {v: np.concatenate([c.draw_eye[q_][v] for q_ in c.EY]) for v in VIEWS})); count['eyes'] = len(ET)
    root = g.node(NAME[0].upper() + NAME[1:]); g.j['nodes'][root]['children'] = kids; g.j['scenes'][0]['nodes'] = [root]; g.save(path); print(path, round(os.path.getsize(path) / 1e6, 2), 'MB', sum(count.values()), 'triangles')


if __name__ == '__main__':
    c = pickle.load(open(f'work/{NAME}/coat.pkl', 'rb')); S.PARTS['locks'] = 'fur'; os.makedirs(f'out/{NAME}', exist_ok=True); write(c, f'out/{NAME}/{NAME}.glb'); write(c, f'work/{NAME}/page.glb', 'webp', 70)
