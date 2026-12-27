"""kit.sh <character> shape : solid shapes -> triangles -> onto the three outlines"""
import sys, os, pickle, time, importlib
from solid import *
NAME = os.environ['CHARACTER']


def on_front(V, T, px, py, cam):
    p = cam.project(V); i, z, b = raster(p, T); t = i[int(py), int(px)]; w = b[int(py), int(px)]; n = normals(V, T)[T[t]]; return (V[T[t]] * w[:, None]).sum(0), (n * w[:, None]).sum(0)


def disc(c, n, r, h, level=3):
    D, T = icosphere(level); V = np.sign(D) * np.abs(D) ** [.9, .9, .8] * [r, r, h]; n = n / np.linalg.norm(n); a = np.cross([0, 0, 1.], n); a /= np.linalg.norm(a); b = np.cross(n, a); V = c + V[:, :1] * a + V[:, 1:2] * b + V[:, 2:] * n; return V, orient_all(V, T, c)


def open_mouth(V, T, loop, cam, depth=62, near=None):
    """cuts the drawn opening and puts a dark bag behind it. Returns V, T, bag"""
    from eyes import contour
    l = contour(loop); p = cam.project(V); n = normals(V, T); c = (l.min(0) + l.max(0)) / 2; h = (l.max(0) - l.min(0)) / 2
    for r in (1.5, 1.2): p = cam.project(V); n = normals(V, T); V, T = refine(V, T, ((n[:, 1] > .02) & (V[:, 1] > 60) & (np.hypot((p[:, 0] - c[0]) / h[0], (p[:, 1] - c[1]) / h[1]) < r))[T].all(1))
    p = cam.project(V); n = normals(V, T); d = np.where((V[:, 1] > 60) & (n[:, 1] > -.1), -sample(sdf_image(l, ss=4), p[:, 0], p[:, 1]), 50.); V, T, _, _ = cut(V, T, d, snap=.33); L = min(boundary_loops(T), key=lambda b: np.linalg.norm(cam.project(V[b])[:, :2].mean(0) - l.mean(0)) - .01 * len(b))
    k = cKDTree(contour(loop, 3000)); t = k.data[k.query(cam.project(V[L])[:, :2])[1]]; f = V[L][:, 1]; f = gaussian_filter(f, 2, mode='wrap'); V[L] = cam.lift(t[:, 0], t[:, 1], f); E = V[L]; m = len(L); g = E.mean(0); R = [E]
    for s_, q in ((1.02, 5), (.98, 18), (.88, 36), (.62, 52), (.3, depth)): R.append(np.stack([g[0] + (E[:, 0] - g[0]) * s_, E[:, 1] * (1 - q / depth * .8) + g[1] * q / depth * .8 - q, g[2] + (E[:, 2] - g[2]) * s_], -1))
    B = np.concatenate(R + [R[-1].mean(0)[None]]); i = np.arange(m); j = (i + 1) % m; F = [np.concatenate([np.stack([r * m + i, r * m + j, r * m + m + i], -1), np.stack([r * m + j, r * m + m + j, r * m + m + i], -1)]) for r in range(len(R) - 1)]; e = (len(R) - 1) * m; F.append(np.stack([e + i, e + j, np.full(m, len(B) - 1)], -1)); F = np.concatenate(F); nn = np.cross(B[F[:, 1]] - B[F[:, 0]], B[F[:, 2]] - B[F[:, 0]]); mid = g - [0, depth * .4, 0]
    if (nn * (mid - B[F].mean(1))).sum() < 0: F = F[:, ::-1]
    return V, T, (B, F)


def finish(S, M):
    """cameras, outlines, small things on top, eyes"""
    import eyes; t0 = time.time(); tune(M, S.C, NAME, views=getattr(S, 'TUNE', ('side', 'back')), pairs=getattr(S, 'PAIRS', None)); G = goals(NAME, soft=getattr(S, 'SOFT', 7), inset=getattr(S, 'INSET', 1.), hard=getattr(S, 'HARD_SOFT', 1)); hard_ = [k for k in M if k in getattr(S, 'HARD', [q for q in M if S.PARTS[q] != 'fur'])]; hard = (lambda k, V: np.ones(len(V)) if k in hard_ else (lambda h: np.zeros(len(V)) if h is None else 1 - sstep(1, 12, h[0]))(S.hair(k, V, None) if hasattr(S, 'hair') else None)); watch = {q: cKDTree(M['head'][0]).query(e['c'] + [0, e['R'] + 2, 0], k=60)[1] for q, e in S.EYES.items()}; H0 = M['head'][0].copy(); w = getattr(S, 'BACK_WEIGHT', .35); hold = getattr(S, 'HOLD', ('nose',))
    keep = S.K.at(*np.array(S.KEEP, float).T) if hasattr(S, 'KEEP') else None
    bend(M, S.C, G, weight=dict(back=w), hard=hard, skip=getattr(S, 'SKIP_OUTLINE', ()), only=getattr(S, 'ONLY', None), keep=keep); tune(M, S.C, NAME, views=getattr(S, 'TUNE', ('side', 'back')), pairs=getattr(S, 'PAIRS', None)); bend(M, S.C, G, (50, 40), weight=dict(back=w), hard=hard, skip=getattr(S, 'SKIP_OUTLINE', ()), only=getattr(S, 'ONLY', None), keep=keep); print(' bent', overlap(M, S.C, NAME), flush=True)
    for k in M:
        if k not in hold: M[k] = (smooth_mesh(*M[k], 6), M[k][1])
    bend(M, S.C, G, (30, 25), weight=dict(back=w), hard=hard, skip=getattr(S, 'SKIP_OUTLINE', ()), only=getattr(S, 'ONLY', None), keep=keep, cell=14.); show(M, S.C, NAME, f'look/{NAME}_bent.png', S.SHOW); print(' bent', overlap(M, S.C, NAME), flush=True); fit(M, S.C, G, [('side', .6), ('back', w * .5), ('front', .7)] * 2, reach=16, fixed=hold, hard=hard, skip=getattr(S, 'SKIP_OUTLINE', ()), only=getattr(S, 'ONLY', None))
    for q, e in S.EYES.items(): d = np.median(M['head'][0][watch[q]] - H0[watch[q]], 0); print('  eye', q, 'moved with the head', d.round(1)); e['c'] = e['c'] + [0, d[1], 0]
    if hasattr(S, 'details'): S.details(M)
    P = {}; V, T, part, loops = eyes.open_eyes(*M['head'], S.EYES, S.C['front']); M['head'] = (V, T); P['head'] = part
    print('after', overlap(M, S.C, NAME), {k: len(t) for k, (v, t) in M.items()}, f'{time.time() - t0:.0f}s'); E = dict(M)
    for q, e in S.EYES.items(): b = eyes.eyeball(S.C['front'], e); E['eye' + q] = (b['V'], b['T'])
    show(E, S.C, NAME, f'look/{NAME}_fit.png', dict(S.SHOW, eyeR=(1, 1, 1), eyeL=(1, 1, 1))); pickle.dump(dict(M=M, C=S.C, part=P, loops=loops, eyes=S.EYES), open(f'work/{NAME}/shape.pkl', 'wb'))


if __name__ == '__main__':
    import spec as S
    if 'fit' in sys.argv: M, C_ = pickle.load(open(f'work/{NAME}/raw.pkl', 'rb')); S.C.update(C_); [e.setdefault('c', (lambda c, e: np.array([c[0], e['f'], c[2]]))(S.K.at(*e.get('mid', e['iris']), e['f'] + e['R']), e)) for e in S.EYES.values()]; finish(S, M); sys.exit()
    t0 = time.time(); M = S.build(); print({k: len(t) for k, (v, t) in M.items()}, f'{time.time() - t0:.0f}s'); print('before', overlap(M, S.C, NAME)); show(M, S.C, NAME, f'look/{NAME}_raw.png', S.SHOW)
    pickle.dump((M, S.C), open(f'work/{NAME}/raw.pkl', 'wb'))
    finish(S, M)
