"""Animation tools: smooth curves, planted feet, and soft parts (ears, coat, tail) that follow late.

Directions here are those of the finished model: x = his left, y = up, z = forwards. Lengths are drawing pixels."""
import numpy as np, numba as nb
from scipy.interpolate import PchipInterpolator, CubicSpline

FPS = 30


def qmul(a, b):
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def qinv(q): return q * [-1, -1, -1, 1]


def qrot(q, v):
    u, w = q[..., :3], q[..., 3:]; t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)


def qaxis(axis, deg):
    a = np.radians(np.asarray(deg, float)) / 2; e = np.eye(3)['xyz'.index(axis)] if isinstance(axis, str) else np.asarray(axis, float); return np.concatenate([np.sin(a)[..., None] * e, np.cos(a)[..., None]], -1)


def qbetween(a, b):
    a, b = a / np.linalg.norm(a, axis=-1, keepdims=True), b / np.linalg.norm(b, axis=-1, keepdims=True); q = np.concatenate([np.cross(a, b), 1 + (a * b).sum(-1, keepdims=True)], -1); return q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9)


def curve(keys, t, dur, loop):
    """eased curve through (time, value): it rests at every turning point, like hand-made animation"""
    if np.isscalar(keys): return np.full(len(t), float(keys))
    k = sorted((float(a), float(b)) for a, b in keys); x, y = np.array([q[0] for q in k]), np.array([q[1] for q in k])
    if len(k) == 1: return np.full(len(t), y[0])
    if loop:
        if x[-1] - x[0] > dur - 1e-6: x, y = x[:-1], y[:-1]
        x, y = np.concatenate([x - dur, x, x + dur]), np.concatenate([y, y, y]); return PchipInterpolator(x, y)(t)
    lo, hi = min(0, x[0]) - 1, max(dur, x[-1]) + 1; return PchipInterpolator(np.r_[lo, x, hi], np.r_[y[0], y, y[-1]])(t)


def wave(amp, dur, phase=0., cycles=1, base=0.):
    """a sine as keys"""
    n = 16 * cycles; return [(dur * i / n, base + amp * np.sin(2 * np.pi * (cycles * i / n - phase))) for i in range(n + 1)]


@nb.njit(cache=True)
def _qm(a, b): return np.array([a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]])


@nb.njit(cache=True)
def _cr(a, b): return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])


@nb.njit(cache=True)
def _qr(q, v):
    t = 2 * _cr(q[:3], v)
    return v + q[3] * t + _cr(q[:3], t)


@nb.njit(cache=True)
def _follow(Q, L, S, parent, on, tip, par, wall, loop, sub):
    n, m = Q.shape[0], Q.shape[1]; dt = 1. / FPS / sub; base = Q.copy(); X, U = np.zeros((m, 3)), np.zeros((m, 3)); started = False; W, G, H = np.zeros((m, 4)), np.zeros((m, 3)), np.zeros((m, 3)); neg = np.array([-1., -1., -1., 1.])
    for cyc in range(5 if loop else 1):
        last = cyc == (4 if loop else 0)
        for f in range(n if last else n - 1):
            g = (f - 1) % (n - 1) if loop else max(f - 1, 0)
            for s in range(1, sub + 1):
                a = s / sub
                for i in range(m):
                    p = parent[i]; sg = 1. if (base[g, i] * base[f, i]).sum() >= 0 else -1.; q = base[g, i] * (1 - a) + base[f, i] * a * sg; q = q / np.sqrt((q * q).sum()); l = L[g, i] * (1 - a) + L[f, i] * a; sc = S[g, i] * (1 - a) + S[f, i] * a
                    if p < 0:
                        W[i] = q; G[i] = l; H[i] = sc; continue
                    G[i] = G[p] + _qr(W[p], l * H[p]); H[i] = H[p] * sc
                    if not on[i]:
                        W[i] = _qm(W[p], q); continue
                    v = tip[i]; ln = np.sqrt((v * v).sum()); d = _qr(_qm(W[p], q), v); fw = _qr(W[p], np.array([0., 0., 1.])); yw = np.arctan2(fw[0], fw[2]); dn = np.array([np.cos(yw) * v[0] + np.sin(yw) * v[2], v[1], np.cos(yw) * v[2] - np.sin(yw) * v[0]])
                    d = d * (1 - par[i, 2]) + dn * par[i, 2]; d = d * ln / np.sqrt((d * d).sum()); goal = G[i] + d
                    if not started: X[i] = goal
                    u = (U[i] + (goal - X[i]) * par[i, 0] * dt) * np.exp(-par[i, 1] * dt); x = X[i] + u * dt; e = x - G[i]; e = e / np.sqrt((e * e).sum()); loc = _qr(W[p] * neg, e); r = v / ln; dev = loc - r * (loc * r).sum(); mg = np.sqrt((dev * dev).sum()); lim = par[i, 3]
                    if (loc * r).sum() < 0:
                        dev = dev / max(mg, 1e-9); mg = 1.
                    if mg > 1e-9: dev = dev * (lim * np.tanh(mg / lim) / mg)
                    h = (dev * wall[i, :3]).sum()
                    if h > wall[i, 3]: dev = dev - wall[i, :3] * (h - wall[i, 3])
                    loc = r * np.sqrt(max(1 - (dev * dev).sum(), .02)) + dev; X[i] = G[i] + _qr(W[p], loc) * ln; U[i] = u; c = _cr(r, loc); qq = np.array([c[0], c[1], c[2], 1 + (r * loc).sum()]); qq = qq / np.sqrt((qq * qq).sum()); W[i] = _qm(W[p], qq)
                    if s == sub and last: Q[f, i] = qq
                started = True
    if loop:
        for i in range(m):
            if on[i]: Q[n - 1, i] = Q[0, i]


class Clip:
    def __init__(self, name, dur, loop=False, **extras): self.name, self.dur, self.loop, self.extras = name, dur, loop, extras; self.r, self.p, self.s, self.f, self.fr = {}, {}, {}, {}, {}

    def rot(self, bone, **ax):
        for a, k in ax.items(): self.r.setdefault(bone, {}).setdefault(a, []).append(k)
        return self

    def both(self, bone, delay=0., **ax):
        """the same on both sides, mirrored. Positive z lifts an arm outwards"""
        for q, s in (('L', 1), ('R', -1)):
            for a, k in ax.items(): sg = 1 if a == 'x' else s; self.rot(bone + q, **{a: k * sg if np.isscalar(k) else [(t + (delay if q == 'R' else 0), v * sg) for t, v in k]})
        return self

    def side(self, bone, q, **ax):
        s = 1 if q == 'L' else -1; return self.rot(bone + q, **{a: (lambda sg: k * sg if np.isscalar(k) else [(t, v * sg) for t, v in k])(1 if a == 'x' else s) for a, k in ax.items()})

    def pos(self, bone, **ax):
        for a, k in ax.items(): self.p.setdefault(bone, {}).setdefault(a, []).append(k)
        return self

    def squash(self, bone, k): self.s.setdefault(bone, []).append(k); return self

    def foot(self, q, turn=None, **ax):
        """where a foot is (0 = where it stands), and how far the toes point down"""
        for a, k in ax.items(): self.f.setdefault(q, {}).setdefault(a, []).append(k)
        if turn is not None: self.fr.setdefault(q, []).append(turn)
        return self


class Rig:
    def __init__(self, names, parent, pos, soft, sole=None):
        """soft: {bone: dict(tip=vector, k=stiffness, c=damping, hang=0..1, limit=degrees, inward=(axis, max))}"""
        self.sole = sole or {}; self.names, self.parent, self.pos, self.soft = names, parent, np.asarray(pos, float), soft; self.ix = {n: i for i, n in enumerate(names)}; self.off = np.array([self.pos[i] - (self.pos[p] if p >= 0 else 0) for i, p in enumerate(parent)])

    def grounded(self, q, tgt, turn, cap=46.):
        """the sole never goes into the ground: when the toes point down the heel comes up, and the toes stay where they are"""
        if q not in self.sole: return tgt, turn
        P, w = self.sole[q]; foot, toe = self.ix['foot' + q], self.ix['toe' + q]; P = P - self.pos[foot]; o = self.off[toe]
        def need(a):
            r, b = np.radians(a)[:, None], np.radians(-np.clip(a, 0, None) * .55)[:, None]; y, z = P[None, :, 1], P[None, :, 2]; yt, zt = o[1] + (y - o[1]) * np.cos(b) - (z - o[2]) * np.sin(b), o[2] + (y - o[1]) * np.sin(b) + (z - o[2]) * np.cos(b); y, z = y + (yt - y) * w, z + (zt - z) * w
            return np.maximum(0, -(tgt[:, 1] + (y * np.cos(r) - z * np.sin(r)).min(1)))
        lo, hi = np.zeros(len(turn)), np.ones(len(turn)); full = need(turn) <= cap
        for _ in range(12): mid = (lo + hi) / 2; good = need(turn * mid) <= cap; lo, hi = np.where(good, mid, lo), np.where(good, hi, mid)
        turn = np.where(full, turn, turn * lo); tgt = tgt.copy(); tgt[:, 1] += need(turn); return tgt, turn

    def solve(self, c):
        """clip -> times, {bone: {rotation, translation, scale}}"""
        n = int(round(c.dur * FPS)) + 1; t = np.linspace(0, c.dur, n); m = len(self.names); Q = np.tile([0., 0, 0, 1], (n, m, 1)); L = np.tile(self.off, (n, 1, 1)); S = np.ones((n, m, 3)); cv = lambda ks: sum(curve(k, t, c.dur, c.loop) for k in ks)
        for b, ax in c.r.items(): e = {a: cv(ax[a]) if a in ax else np.zeros(n) for a in 'xyz'}; Q[:, self.ix[b]] = qmul(qmul(qaxis('y', e['y']), qaxis('x', e['x'])), qaxis('z', e['z']))
        for b, ax in c.p.items():
            for a, ks in ax.items(): L[:, self.ix[b], 'xyz'.index(a)] += cv(ks)
        for b, ks in c.s.items(): v = 1 + cv(ks); S[:, self.ix[b]] = np.stack([v ** -.5, v, v ** -.5], -1)
        # feet stay where they are told to, whatever the hips do
        for q in 'RL':
            leg, foot, hips = (self.ix[k] for k in ('leg' + q, 'foot' + q, 'hips')); W, G = self.world(Q, L, S); tgt = self.pos[foot] + np.stack([cv(c.f.get(q, {}).get(a, [0.])) for a in 'xyz'], -1); turn = cv(c.fr.get(q, [0.])) * np.ones(n); r0 = self.pos[foot] - self.pos[leg]; tgt, turn = self.grounded(q, tgt, turn)
            d = tgt - G[:, leg]; d = qrot(qinv(W[:, hips]), d) / S[:, hips]; ln = np.linalg.norm(d, axis=1); k = np.sqrt(np.maximum(ln ** 2 - r0[0] ** 2 - r0[2] ** 2, (.45 * r0[1]) ** 2)) / abs(r0[1]); r1 = r0 * np.stack([np.ones(n), k, np.ones(n)], -1); w_ = np.minimum(1, ln / np.linalg.norm(r1, axis=1)); Q[:, leg] = qbetween(r1, d); S[:, leg] = np.stack([w_, k * w_, w_], -1); Q[:, foot] = qaxis('x', turn); L[:, foot] = tgt - self.pos[0]
            Q[:, self.ix['toe' + q]] = qaxis('x', -np.clip(turn, 0, None) * .55)
        self.follow(Q, L, S, c); return t, Q, L, S

    def world(self, Q, L, S):
        W, G, H = np.zeros_like(Q), np.zeros_like(L), np.ones_like(S)
        for i, p in enumerate(self.parent):
            if p < 0: W[:, i], G[:, i], H[:, i] = Q[:, i], L[:, i], S[:, i]
            else: W[:, i] = qmul(W[:, p], Q[:, i]); G[:, i] = G[:, p] + qrot(W[:, p], L[:, i] * H[:, p]); H[:, i] = H[:, p] * S[:, i]
        return W, G

    def follow(self, Q, L, S, c, sub=6):
        """soft bones: every tip is a little weight on a spring"""
        m = len(self.names); on = np.zeros(m, bool); tip, par, wall = np.zeros((m, 3)), np.zeros((m, 4)), np.zeros((m, 4))
        for k, o in self.soft.items():
            i = self.ix[k]; on[i] = True; tip[i] = o['tip']; par[i] = o['k'], o['c'], o['hang'], np.sin(np.radians(o['limit'])); wall[i] = (*o['wall'][0], o['wall'][1]) if 'wall' in o else (0, 0, 0, 1)
        _follow(Q, L, S, np.array(self.parent), on, tip, par, wall, c.loop, sub)

    def tracks(self, c):
        t, Q, L, S = self.solve(c); out = []
        for i, n in enumerate(self.names):
            q = Q[:, i].copy(); flip = np.cumprod(np.r_[1, np.where((q[1:] * q[:-1]).sum(1) < 0, -1, 1)]); q *= flip[:, None]
            out.append((n, 'rotation', q))
            if np.abs(L[:, i] - self.off[i]).max() > 1e-3: out.append((n, 'translation', L[:, i]))
            if np.abs(S[:, i] - 1).max() > 1e-4: out.append((n, 'scale', S[:, i]))
        return t, out
