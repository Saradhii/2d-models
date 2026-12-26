"""Step 7: one file with everything: rabbit.glb"""
import numpy as np, pickle, io, sys, json, time
from lib import *; from measure import *; from bake import *; from glb import Glb
import cv2, os, head as hd, skin as sk, rig, clips, paint, face as fc, colour
from head import EYES, on_ball

SC = .001; OUT = 'out/rabbit/'                                    # 1 drawing pixel = 1 mm, so he is about 90 cm tall
to3 = lambda a: np.asarray(a)[..., [0, 2, 1]]

LOOKS = {                                                         # faces, mixed from the shapes
    'neutral': {}, 'happy': dict(smile=.75, cheer=.35, browUp=.25, jawOpen=.10), 'excited': dict(smile=1, cheer=.42, browUp=.62, jawOpen=.55, wide=.15), 'joy': dict(smile=1, joy=1, browUp=.55, jawOpen=.62), 'laugh': dict(smile=1, joy=1, browUp=.7, jawOpen=.95, noseUp=.3),
    'sad': dict(frown=.9, browSad=1, mouthClose=.75, blink=.18, pupilBig=.5), 'surprised': dict(wide=1, browUp=1, jawOpen=.62, pucker=.45, pupilSmall=.35), 'scared': dict(wide=1, browSad=.8, browUp=.4, jawOpen=.25, frown=.5, pupilSmall=.8),
    'angry': dict(browDown=1, cheer=.42, blink=.12, frown=.45, mouthClose=.8, noseUp=.55, cheekPuff=.25), 'shy': dict(smile=.55, browSad=.55, blink=.28, cheer=.2, mouthClose=.6), 'curious': dict(wide=.35, browUp_R=.9, browUp_L=.25, pucker=.15, pupilBig=.35),
    'asleep': dict(blink=1, browUp=.12, mouthClose=.35, smile=.15), 'sleepy': dict(blink=.52, browSad=.3, jawOpen=.06), 'love': dict(smile=.9, cheer=.3, browSad=.4, pupilBig=1, jawOpen=.12), 'proud': dict(smile=.8, blink=1, browUp=.6), 'wink': dict(smile=.95, blink_R=1, cheer_R=.5, browUp_L=.4, jawOpen=.18)}
MOUTHS = {'A': dict(jawOpen=.78, smile=.1), 'E': dict(jawOpen=.34, smile=.55), 'I': dict(jawOpen=.2, smile=.75), 'O': dict(jawOpen=.6, pucker=.62), 'U': dict(jawOpen=.26, pucker=1), 'M': dict(mouthClose=1), 'F': dict(mouthClose=.45, jawOpen=.12, lipUp=.3), 'L': dict(jawOpen=.36, smile=.2), 'S': dict(jawOpen=.1, smile=.4)}


def fur_map(k, kind, V, N, P, X):
    """how long the fur is and which way it is combed (from fur.png)"""
    n = len(V); L, D = np.zeros(n), np.zeros((n, 3))
    if k == 'head' and kind in ('face', 'back'):
        p = FR.project(V); x, y = p[:, 0], p[:, 1]; front = sstep(20, 110, V[:, 1]); L[:] = 8.; ch = np.exp(-(((np.abs(x - 602) - 140) / 60) ** 2) - ((y - 515) / 60) ** 2); L += 2.5 * ch
        for q in 'RL': e = -sample(sdf_image(EYES[q]['loop']), x, y); L *= 1 - front * (1 - sstep(3, 44, e))
        L *= 1 - front * (1 - sstep(46, 92, np.hypot((x - 602) / 1.25, y - 512))); u = np.stack([x - 602, np.zeros(n), -(y - 470)], -1); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-6; u[:, 2] -= .5 * sstep(470, 560, y); D = u * front[:, None] + np.stack([(x - 602) / 400, np.zeros(n), -np.ones(n)], -1) * (1 - front)[:, None]
    elif k in ('earR', 'earL'): L[:] = 8; D[:] = (rig.EARLINE[-1] - rig.EARLINE[12]) * ([1, 1, 1] if k == 'earR' else [-1, 1, 1])
    elif k in ('handR', 'handL'): D[:] = (.0, .2, -1); S, x_ = P['sl' + k[-1]][0], X['sl' + k[-1]]; c = S[np.abs(x_ - .5) < .1].mean(0); u = S[x_ < .1].mean(0) - c; u /= np.linalg.norm(u); L[:] = 6.5 * (1 - sstep(2, 16, (V - c) @ u))          # no hair inside the sleeve
    elif k == 'body': L[:] = 6 + 5 * sstep(50, 110, V[:, 2]); L *= sstep(1.5, 9, V[:, 2]) * (kind != 'in'); D[:] = (0, 0, -1); f = sstep(70, 40, V[:, 2]); D = D * (1 - f)[:, None] + np.stack([.35 * np.sign(V[:, 0] - 2), np.ones(n), -.4 * np.ones(n)], -1) * f[:, None]
    elif k == 'tail': L[:] = 13; D[:] = 0
    elif k == 'neck': L[:] = 8; D[:] = (0, 0, -1)
    D = D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-6); D = D - N * (D * N).sum(1, keepdims=True); return np.c_[to3(D) * .7, L / 40.]


def hair_layer(V, T, length, goal=.36):
    """a lighter set of triangles for the layers of hair: the same points, only fewer. Points at the edge of a piece of the picture stay, so the paint always fits"""
    T = T[(length[T] * 40 > 1.2).any(1)].copy(); n0 = len(T); P = V.tolist(); cr = lambda a, b, c: ((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    for _ in range(6):
        if len(T) <= goal * n0: break
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True); edge = np.zeros(len(V), bool); edge[u[c == 1]] = True; fan = {}
        for k, t in enumerate(T.tolist()):
            for v in t: fan.setdefault(v, []).append(k)
        L = T.tolist(); lock = set(); dead = np.zeros(len(T), bool)
        for v in sorted((v for v in fan if not edge[v]), key=lambda v: len(fan[v])):
            if v in lock: continue
            ring = {q for k in fan[v] for q in L[k]} - {v}
            if ring & lock: continue
            best = None
            for w in ring:
                worst, long = 1., 0.
                for k in fan[v]:
                    t = L[k]
                    if w in t: continue
                    a = cr(*(P[q] for q in t)); b = cr(*(P[w if q == v else q] for q in t)); la, lb = sum(x * x for x in a) ** .5, sum(x * x for x in b) ** .5; d = sum(x * y for x, y in zip(a, b)) / (la * lb + 1e-12); worst = min(worst, d if lb > 1e-7 else -1); long = max(long, sum((P[w][j] - P[t[0] if t[0] != v else t[1]][j]) ** 2 for j in range(3)))
                if worst > .86 and (best is None or worst - long * 1e-4 > best[0]): best = (worst - long * 1e-4, w)
            if best is None: continue
            for k in fan[v]:
                if best[1] in L[k]: dead[k] = True
                else: L[k] = [best[1] if q == v else q for q in L[k]]
            lock |= ring | {v}
        T = np.array(L)[~dead]
    print('hair layer', n0, '->', len(T)); return T


def eye_mesh(Df):
    """both eyeballs and the light spots, with one picture"""
    n = paint.EN; tex = np.concatenate([paint.eye_picture(Df, q) for q in 'RL'], 1); V, T, N, U, J, SH = [], [], [], [], [], {'pupilBig': [], 'pupilSmall': []}; o = 0
    for i, q in enumerate('RL'):
        e = fc.eyeball(q); t = np.stack([e['th'] * np.cos(e['a']), e['th'] * np.sin(e['a'])], -1); V.append(e['V']); T.append(e['T'] + o); N.append((e['V'] - e['c']) / hd.EYE_RAD); U.append(np.stack([((t[:, 0] / paint.ETA + 1) / 2 + i) / 2, (1 - t[:, 1] / paint.ETA) / 2], -1)); J += [rig.IX['eye' + q]] * len(e['V']); o += len(e['V'])
        for s in SH: SH[s].append(e['shapes'][s])
    for i, (q, x, y, rx, ry, tn) in enumerate(fc.GLINTS):
        v, t = fc.glint(q, x, y, rx, ry, tn); c = Df[int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2, :3].max((0, 1)); px, py = 6 + 14 * i, 6; tex[py - 6:py + 6, px - 6:px + 6] = c; V.append(v); T.append(t + o); N.append((v - EYES[q]['c']) / hd.EYE_RAD); U.append(np.tile([px / (2 * n), py / n], (len(v), 1))); J += [rig.IX['head']] * len(v); o += len(v)
        for s in SH: SH[s].append(np.zeros((len(v), 3)))
    return np.concatenate(V), np.concatenate(T), np.concatenate(N), np.concatenate(U), np.array(J), {k: np.concatenate(v) for k, v in SH.items()}, tex


def jpg(a, q): b = io.BytesIO(); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(b, 'JPEG', quality=q, subsampling=0, optimize=True); return b.getvalue()


def main(size=None, name='rabbit.glb'):
    os.makedirs(OUT, exist_ok=True); C = pickle.load(open('work/rabbit/colour.pkl', 'rb')); P, X, F, G = C['P'], C['X'], C['F'], C['G']; Wt = rig.weights(P, X, F); TEX = C['ok'].shape[0]
    ok = C['ok']; im = np.zeros((TEX, TEX, 3)); im[ok] = C['col']; q = np.percentile(C['col'].max(1), [50, 90, 99, 99.9]); K = float(np.clip(np.percentile(C['col'].max(1), 99.8), .85, 1.15)); print('brightest paint', q.round(2), 'scale', round(K, 3)); im = im / K
    e, i = edt(~ok, return_indices=True); near = im[i[0], i[1]]; far = np.median(im[ok][::50], 0); t = sstep(8, 40, e)[..., None]; im = np.where(ok[..., None], im, near * (1 - t) + far * t); tex = srgb(im)
    if size: tex = cv2.resize(tex.astype(np.float32), (size, size), interpolation=cv2.INTER_AREA)
    LG = {}; 
    for k, c in C['light'].items(): LG[k] = Light(); LG[k].c = c
    kind = lambda k: 'cloth' if (k in sk.CLOTH or k[:3] in ('but', 'cor', 'tog') or k == 'sweater') else 'fur'
    sole = {}
    for q in 'RL': w_, V_ = Wt['body'], P['body'][0]; f_, t_ = w_[:, rig.IX['foot' + q]], w_[:, rig.IX['toe' + q]]; k_ = (f_ + t_ > .7) & (V_[:, 2] < 30); sole[q] = (V_[k_][:, [0, 2, 1]], (t_ / np.maximum(f_ + t_, 1e-6))[k_])
    R, A = clips.build(sole); soft = {k: dict(o, tip=[v * SC for v in o['tip']]) for k, o in R.soft.items()}
    meta = dict(name='rabbit', height=.9, pixel=SC, light={k: c.round(5).tolist() for k, c in C['light'].items()}, lightRange=[.3, 1.2], paint=K, puff=[round(float(v), 4) for v in C['puff']], soft=soft, looks=LOOKS, mouths=MOUTHS, clips={c.name: dict(loop=c.loop, seconds=round(c.dur, 3), **({'face': c.extras['face']} if 'face' in c.extras else {}), **({'speed': round(c.extras['speed_px'] * SC, 4)} if 'speed_px' in c.extras else {})) for c, _, _ in A}, eyes=dict(turn=[24, 17]), camera=dict(front=dict(distance=4500, scale=.978, centre=[600, 681.6], height=449)))
    g = Glb(extras=meta); root = g.node('Rabbit'); g.j['scenes'][0]['nodes'] = [root]; ix = g.bones(rig.NAMES, rig.PARENT, clips.P3 * SC); ti = g.image(jpg(tex, 93), 'image/jpeg', 'rabbit_paint'); D = picture(sk.REF + 'front.png'); EV, ET, EN_, EU, EJ, ES, et = eye_mesh(D); te = g.image(jpg(et, 95), 'image/jpeg', 'rabbit_eyes'); m1, m2 = g.material('paint', ti), g.material('eyes', te); kids = [ix[0]]
    sets = [('face', [j for j, q in enumerate(G) if q[0] == 'head' and q[1] != 'back']), ('fur', [j for j, q in enumerate(G) if kind(q[0]) == 'fur' and not (q[0] == 'head' and q[1] != 'back')]), ('clothes', [j for j, q in enumerate(G) if kind(q[0]) == 'cloth'])]; count = {}; meta['hairIndex'] = {}
    for name_, gs in sets:
        keep = np.isin(C['group'], gs); new = np.cumsum(keep) - 1; V, N, U, old, gr = (C[k][keep] for k in ('V', 'N', 'UV', 'old', 'group')); T = new[C['T'][keep[C['T'][:, 0]]]]; w = np.zeros((len(V), len(rig.J))); fur = np.zeros((len(V), 4))
        for j in gs: m = gr == j; w[m] = Wt[G[j][0]][old[m]]; fur[m] = fur_map(G[j][0], G[j][1], V[m], N[m], P, X)
        for j in gs:
            if G[j][1] in ('mouth', 'teeth', 'tongue'): fur[gr == j] = 0
        ji, jw = rig.top4(w); sh = {k: to3(s[old]) * SC for k, s in F['S'].items()} if name_ == 'face' else None
        if sh: sh = {k: v for k, v in sh.items() if k != 'pupil'}
        mi = g.mesh(name_, T[:, ::-1], to3(V) * SC, to3(N), U / TEX, None, ji, jw, m1, fur=fur if name_ != 'clothes' else None, shapes=sh, eps=2e-5); kids.append(g.node(name_, mesh=mi, skin=0)); count[name_] = (len(V), len(T))
        if name_ != 'clothes': t = hair_layer(V, T, fur[:, 3]); meta['hairIndex'][name_] = g.acc(t[:, ::-1].reshape(-1).astype('u2')); count[name_ + ' hair'] = (0, len(t))
        # colours for programs that do not know the painted light
        c4 = np.c_[np.clip(np.round(LG[kind(G[gs[0]][0])](view_dir('front', N)) * K * 255), 0, 255).astype('u1'), np.full(len(V), 255, 'u1')]; g.j['meshes'][mi]['primitives'][0]['attributes']['COLOR_0'] = g.acc(c4, 34962, True)
    w = np.zeros((len(EV), len(rig.J))); w[np.arange(len(EV)), EJ] = 1; ji, jw = rig.top4(w); mi = g.mesh('eyes', ET[:, ::-1], to3(EV) * SC, to3(EN_), EU, None, ji, jw, m2, shapes={k: to3(v) * SC for k, v in ES.items()}); kids.append(g.node('eyes', mesh=mi, skin=0)); count['eyes'] = (len(EV), len(ET)); g.j['nodes'][root]['children'] = kids
    for c, t, tr in A: g.animation(c.name, t, [(b, p, v * SC if p == 'translation' else v) for b, p, v in tr])
    g.save(OUT + name); print(name, f'{os.path.getsize(OUT + name) / 1e6:.1f} MB', count, 'triangles', sum(c[1] for c in count.values()), 'picture', tex.shape)


if __name__ == '__main__': main()
