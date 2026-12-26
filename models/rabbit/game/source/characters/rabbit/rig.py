"""Step 5: bones, and how much every point follows them."""
import numpy as np
from lib import *; from measure import *; import parts as ps
from head import EYES

W = lambda x, y, f: FR.lift(x, y, f); MX2 = 2.
ml = lambda p: np.array([2 * MX2 - p[0], p[1], p[2]])
_o, _i = ps.resample(ps.EAR_O, 41), ps.resample(ps.EAR_I, 41); _m = (_o + _i) / 2; _t = np.linspace(0, 1, 41); _f = np.interp(_t, [q[0] for q in ps.EAR_FC], [q[1] for q in ps.EAR_FC])
EARLINE = W(_m[:, 0], _m[:, 1], _f)
ear_at = lambda t: np.array([np.interp(t, _t, EARLINE[:, k]) for k in range(3)])
SH, EL, WR, TP = W(452, 700, 10), W(405, 792, 14), W(384, 872, 46), W(374, 930, 56)
COATB = {'coatFR': (-92, 172, 258), 'coatSR': (-170, 20, 258), 'coatB': (2, -140, 262), 'coatSL': (174, 20, 258), 'coatFL': (96, 172, 258)}

J = [('root', None, (2, 0, 0)), ('hips', 'root', (2, 0, 172)), ('spine', 'hips', (2, 10, 262)), ('chest', 'spine', (2, 10, 362)), ('neck', 'chest', (2, 15, 462)), ('head', 'neck', (2, 20, 520)),
     ('eyeR', 'head', EYES['R']['c']), ('eyeL', 'head', EYES['L']['c']), ('tuft', 'head', W(602, 286, 38)),
     ('earR1', 'head', ear_at(.02)), ('earR2', 'earR1', ear_at(.30)), ('earR3', 'earR2', ear_at(.55)), ('earR4', 'earR3', ear_at(.78)),
     ('armR', 'chest', SH), ('foreR', 'armR', EL), ('handR', 'foreR', WR), ('legR', 'hips', (-78, -8, 122)), ('footR', 'root', (-82, -22, 46)), ('toeR', 'footR', (-126, 84, 26)),
     ('tail', 'hips', (2, -168, 178)), ('hood', 'chest', (2, -58, 446)), ('cordR', 'hood', W(456.6, 658.5, 100)), ('cordL', 'hood', W(743.6, 658.5, 100))]
J += [(k, 'hips', v) for k, v in COATB.items()]
for n, p, q in [j for j in J if j[0].startswith(('earR', 'armR', 'foreR', 'handR', 'legR', 'footR', 'toeR'))]: J.append((n.replace('R', 'L'), p.replace('R', 'L'), ml(np.array(q, float))))
NAMES = [j[0] for j in J]
_done, _ord = set(), []
while len(_ord) < len(J):                                         # parents first
    for j in J:
        if j[0] not in _done and (j[1] is None or j[1] in _done): _ord.append(j); _done.add(j[0])
J = _ord; NAMES = [j[0] for j in J]; IX = {n: i for i, n in enumerate(NAMES)}; POS = np.array([np.asarray(j[2], float) for j in J]); PARENT = [IX[j[1]] if j[1] else -1 for j in J]


def chain(V, pts, soft):
    """weights along a chain of joints: point k rules from pts[k] on"""
    P = np.asarray(pts, float); s = np.full(len(V), -1e9); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; best = np.full(len(V), 1e18); u = np.zeros(len(V))
    for k in range(len(P) - 1):
        d = P[k + 1] - P[k]; l = np.linalg.norm(d); t = (V - P[k]) @ d / l; tc = np.clip(t, None if k == 0 else 0, None if k == len(P) - 2 else l); q = np.linalg.norm(V - P[k] - np.clip(t, 0, l)[:, None] * d / l, axis=1); m = q < best; best[m] = q[m]; u[m] = L[k] + (t if k == 0 else np.clip(t, 0, None) if k == len(P) - 2 else tc)[m]
    w = np.zeros((len(V), len(P) - 1)); up = [np.ones(len(V))] + [sstep(L[k] - soft, L[k] + soft, u) for k in range(1, len(P) - 1)] + [np.zeros(len(V))]
    for k in range(len(P) - 1): w[:, k] = up[k] - up[k + 1]
    return w, u


def relax(w, T, n, it):
    A = adjacency(T, n).astype(float); d = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    for _ in range(it): w = .5 * w + .5 * (A @ w) / d[:, None]
    return w


def torso(z):
    a, b, c, d = sstep(205, 285, z), sstep(300, 385, z), sstep(440, 480, z), 0; return {'hips': 1 - a, 'spine': a - b, 'chest': b}


def weights(P, X, F):
    """part -> [points, bones]"""
    O = {}; new = lambda n: np.zeros((n, len(J)))
    for k, (V, T) in P.items():
        if k == 'head': V, T = F['V'], F['T']
        w = new(len(V)); z = V[:, 2]; put = lambda d, m=1.: [w.__setitem__((slice(None), IX[b]), w[:, IX[b]] + v * m) for b, v in d.items()]
        if k == 'head': w[:, IX['head']] = 1
        elif k in ('earR', 'earL'):
            q = k[-1]; U = V if q == 'R' else V * [-1, 1, 1] + [2 * MX2, 0, 0]; c, u = chain(U, [ear_at(t) for t in (.02, .30, .55, .78, 1.)], 34); h = 1 - sstep(-14, 22, u); w[:, IX['head']] = h
            for i in range(4): w[:, IX[f'ear{q}{i + 1}']] = c[:, i] * (1 - h)
        elif k == 'tuft': t = sstep(445 + 0, 480, z) * 0 + sstep(FR.lift(600, 282, 0)[2], FR.lift(600, 256, 0)[2], z); put({'head': 1 - t, 'tuft': t})
        elif k in ('sweater', 'neck'):
            t = torso(z); nk = sstep(452, 520, z) if k == 'neck' else 0 * z; put(t, 1 - nk); w[:, IX['neck']] += nk
        elif k == 'coat':
            put(torso(z)); h = .92 * sstep(262, 150, z) ** 1.0; a = np.arctan2(V[:, 0] - 2, V[:, 1] - 10); A = {n: np.arctan2(p[0] - 2, p[1] - 10) for n, p in COATB.items()}; g = {n: np.exp(-(np.angle(np.exp(1j * (a - q))) / .62) ** 2) for n, q in A.items()}
            g['coatFR'] *= (V[:, 0] < 2); g['coatFL'] *= (V[:, 0] > 2); s = sum(g.values()) + 1e-9; w *= (1 - h)[:, None]
            for n in g: w[:, IX[n]] += h * g[n] / s
            for q, c in (('R', SH), ('L', ml(SH))): m = .5 * np.exp(-(np.linalg.norm((V - c) * [1, .8, 1], axis=1) / 46) ** 2); w *= (1 - m)[:, None]; w[:, IX['arm' + q]] += m
        elif k in ('slR', 'slL', 'handR', 'handL'):
            q = k[-1]; U = V if q == 'R' else V * [-1, 1, 1] + [2 * MX2, 0, 0]; c, u = chain(U, [SH, EL, WR, TP], 30)
            if k[:2] == 'sl': c[:, 1] += c[:, 2]; c[:, 2] = 0
            h = .6 * (1 - sstep(-20, 24, u)) if k[:2] == 'sl' else 0 * u; w[:, IX['chest']] = h
            for i, b in enumerate(('arm', 'fore', 'hand')): w[:, IX[b + q]] = c[:, i] * (1 - h)
        elif k == 'body':
            put(torso(z))
            for s, q in ((-1, 'R'), (1, 'L')):
                x = s * (V[:, 0] - 2); l = sstep(6, 22 + 30 * sstep(45, 110, z), x) * sstep(158, 92, z); w *= (1 - l)[:, None]; ft = sstep(74, 40, z) ; ft = np.maximum(ft, sstep(40, 78, V[:, 1]) * sstep(96, 74, z)); to = sstep(72, 112, V[:, 1]) * ft
                w[:, IX['leg' + q]] += l * (1 - ft); w[:, IX['foot' + q]] += l * (ft - to); w[:, IX['toe' + q]] += l * to
            w = relax(w, T, len(V), 6)
            fo = np.zeros_like(w); ks = [IX[b + q] for b in ('foot', 'toe') for q in 'RL']; fo[:, ks] = w[:, ks]; su = fo.sum(1, keepdims=True); m = (sstep(52, 32, z) * (su[:, 0] > .25))[:, None]; w = w * (1 - m) + fo / np.maximum(su, 1e-6) * m          # the feet stand firmly, whatever the hips do
        elif k == 'tail': w[:, IX['tail']] = 1
        elif k == 'hood': h = sstep(-20, -120, V[:, 1]) * .85; put({'chest': 1 - h, 'hood': h})
        elif k[:6] == 'button': pass
        elif k[:4] == 'cord': t = np.clip((V[:, 2].max() - z) / 26., 0, 1); put({'chest': 1 - t, 'cord' + k[-1]: t})
        elif k[:6] == 'toggle': w[:, IX['cord' + k[-1]]] = 1
        O[k] = w
    q = cKDTree(P['coat'][0])                                      # buttons sit on the coat
    for k in P:
        if k[:6] == 'button': O[k][:] = O['coat'][q.query(P[k][0].mean(0))[1]]
    return {k: w / np.maximum(w.sum(1, keepdims=True), 1e-9) for k, w in O.items()}


def top4(w):
    i = np.argsort(-w, axis=1)[:, :4]; v = np.take_along_axis(w, i, 1); v[v < .004] = 0; v /= v.sum(1, keepdims=True); i[v == 0] = 0; return i.astype(np.uint8), v.astype(np.float32)


if __name__ == '__main__':
    import skin as sk; P, X, F = sk.shapes(); O = weights(P, X, F); print(NAMES)
    for k, w in O.items(): print(k, {NAMES[i]: round(float(w[:, i].mean()), 2) for i in np.argsort(-w.mean(0))[:7] if w[:, i].mean() > .01})
