"""Solid shapes described by what the front and the side drawing show, joined softly, turned into triangles
and then slid onto the outlines of all three drawings together."""
import numpy as np, sys
from scipy.interpolate import PchipInterpolator as Pc
from scipy.ndimage import binary_opening, binary_fill_holes
from lib import *

disk = lambda r: (lambda y, x: x * x + y * y <= r * r + .5)(*np.mgrid[-r:r + 1, -r:r + 1])


POSES = {}                                                     # view -> how the body stands differently in that drawing: f(points) -> points


def swing(P, c, axis, deg, w):
    """turn the points around an axis through c, softly: w = how much (0..1)"""
    t = np.radians(deg) * w; i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]; Q = P - c; co, si = np.cos(t), np.sin(t); O = Q.copy(); O[..., i] = Q[..., i] * co - Q[..., j] * si; O[..., j] = Q[..., i] * si + Q[..., j] * co; return O + c


Cam0 = Cam
class Cam(Cam0):
    """tilt: seen a little from above; turn: a little from the side (radians)"""
    def __init__(self, view, D, s, cx, cy, tilt=0., turn=0., ZC=449.): super().__init__(view, D, s, cx, cy, ZC); self.tilt, self.turn = tilt, turn
    def frame(self):
        """right, up, towards the viewer"""
        A = np.array([Cam0.axes(self, np.eye(3)[j]) for j in range(3)], float); u, d, z = A[:, 0], A[:, 1], np.array([0, 0, 1.]); c, s_ = np.cos(self.turn), np.sin(self.turn); u, d = u * c + d * s_, d * c - u * s_; c, s_ = np.cos(self.tilt), np.sin(self.tilt); return np.stack([u, z * c - d * s_, d * c + z * s_])
    def pose(self, P): f = POSES.get(self.view); P = np.asarray(P, float); return P if f is None else f(P)
    def unpose(self, Q):
        """back to the body's own stance; nan where there is no such place"""
        if self.view not in POSES: return Q
        P = Q.copy()
        for _ in range(40): P = P - .7 * (self.pose(P) - Q)
        P[np.linalg.norm(self.pose(P) - Q, axis=-1) > 2] = np.nan; return P
    def see(self, P, N):
        """points and directions as they stand in this drawing"""
        if self.view not in POSES: return P, N
        q = self.pose(P); J = np.stack([(self.pose(P + e) - q) for e in np.eye(3) * .5], -1) / .5; n = (np.linalg.inv(J + 1e-6 * np.eye(3)).transpose(0, 2, 1) @ N[:, :3, None])[..., 0]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); return q, np.c_[n, N[:, 3:]]
    def facing(self, P, N): q, n = self.see(P, N); e = self.eye() - q; return (n[:, :3] * e).sum(1) / np.linalg.norm(e, axis=1)
    def project(self, P):
        q = (self.pose(P) - [0, 0, self.ZC]) @ self.frame().T; k = self.s * self.D / (self.D - q[..., 2]); return np.stack([self.cx + k * q[..., 0], self.cy - k * q[..., 1], q[..., 2]], -1)
    def eye(self): return self.frame()[2] * self.D + [0, 0, self.ZC]
    def lift(self, px, py, depth): px, py, d = np.broadcast_arrays(*(np.asarray(a, float) for a in (px, py, depth))); k = self.s * self.D / (self.D - d); return self.unpose(np.stack([(px - self.cx) / k, (self.cy - py) / k, d], -1) @ self.frame() + [0, 0, self.ZC])
    def at_x(self, px, py, x):
        px, py = np.broadcast_arrays(np.asarray(px, float), np.asarray(py, float)); o = self.eye(); k = self.s; d = np.stack([(px - self.cx) / k, (self.cy - py) / k, 0 * px], -1) @ self.frame() + [0, 0, self.ZC] - o; q = o + d * ((x - o[0]) / d[..., 0])[..., None]; u = self.unpose(q); return np.where(np.isnan(u), q, u)


def cams(front=(4500, .984, 600, 685), side=(1860, .96, 600, 672), back=(4500, .984, 600, 689)):
    c = {v: Cam(v, *q) for v, q in (('front', front), ('side', side), ('back', back))}; c['side2'] = c['side'].__class__('side2', *side[:4], *(side[4:5] or (0.,)), *(-a for a in side[5:6])); return c


class Kit:
    def __init__(self, C): self.C = C; self.FR, self.SD = C['front'], C['side']

    def at(self, px, py, f): return self.FR.lift(px, py, f)                                      # front picture + depth
    def fz(self, sx, sy, x=0.):
        """side picture at a given x -> depth, height"""
        q = self.SD.at_x(sx, sy, np.asarray(x, float)); return q[..., 1], q[..., 2]

    def slab(self, front, side, p=2.2, top=0., bottom=0., f0=0., x0=0., grow=0., soft=9., pf=None):
        """front: rows (y, left, right) of the front picture; side: rows (y, back, front) of the side picture.
        top/bottom: over how many units the ends are rounded off. grow: thicker all round"""
        a = np.array(sorted(front, reverse=True), float); L, R = self.at(a[:, 1], a[:, 0], f0), self.at(a[:, 2], a[:, 0], f0); b = np.array(sorted(side, reverse=True), float); (fb, zb), (ff, zf) = self.fz(b[:, 1], b[:, 0], x0), self.fz(b[:, 2], b[:, 0], x0)
        z0, z1 = L[0, 2], L[-1, 2]; I = lambda z, v: (lambda q: Pc(z, v)(np.clip(q, z[0], z[-1])))
        xl, xr, Fb, Ff = I(L[:, 2], L[:, 0]), I(R[:, 2], R[:, 0]), I(zb, fb), I(zf, ff); zz = np.linspace(z0, z1, 500); t = np.ones(500)
        if top: t = np.minimum(t, np.sqrt(np.clip(1 - np.clip((zz - (z1 - top)) / top, 0, 1) ** 2, .0004, 1)))
        if bottom: t = np.minimum(t, np.sqrt(np.clip(1 - np.clip(((z0 + bottom) - zz) / bottom, 0, 1) ** 2, .0004, 1)))
        cx, hx, cf, hf = (xl(zz) + xr(zz)) / 2, (xr(zz) - xl(zz)) / 2 * t + grow, (Fb(zz) + Ff(zz)) / 2, (Ff(zz) - Fb(zz)) / 2 * t + grow; w_ = soft / ((z1 - z0) / 500); cx, hx, cf, hf = (gaussian_filter(a_, w_, mode='nearest') for a_ in (cx, hx, cf, hf))
        def d(P):
            z = np.clip(P[..., 2], z0, z1); g = lambda v: np.interp(z, zz, v); a, b = np.maximum(g(hx), .5), np.maximum(g(hf), .5); u, v = np.abs(P[..., 0] - g(cx)) / a, np.abs(P[..., 1] - g(cf)) / b
            pw = p if pf is None else p + (pf - p) * sstep(-.2, .5, (P[..., 1] - g(cf)) / b); r = (u ** pw + v ** pw) ** (1 / pw); q = np.sqrt((P[..., 0] - g(cx)) ** 2 + (P[..., 1] - g(cf)) ** 2); e = np.where(r > .3, q * (1 - 1 / np.maximum(r, .3)), -np.minimum(a, b) * (1 - r)); lowd, high = z0 - P[..., 2], P[..., 2] - z1; dz = np.maximum(np.maximum(lowd, high), 0)
            if not bottom: e = np.maximum(e, np.minimum(lowd, 0))
            if not top: e = np.maximum(e, np.minimum(high, 0))
            return np.where(dz > 0, np.hypot(np.maximum(e, 0), dz), e)
        lo = np.array([(cx - hx).min(), (cf - hf).min(), z0]); hi = np.array([(cx + hx).max(), (cf + hf).max(), z1]); return Solid(d, lo, hi)

    def tube(self, pts, flat=1., n=30):
        """pts: (x, f, z, radius) along the middle; flat: how much deeper than wide"""
        q = smooth_loop(np.array(pts, float), n, closed=False); q[:, 3] = np.maximum(q[:, 3], .3); s = np.array([1, 1 / flat, 1]); A = q[:, :3] * s
        def d(P):
            X = P * s; o = np.full(P.shape[:-1], 1e9)
            for a, b, ra, rb in zip(A[:-1], A[1:], q[:-1, 3], q[1:, 3]):
                ab = b - a; t = np.clip(((X - a) @ ab) / max(ab @ ab, 1e-9), 0, 1); o = np.minimum(o, np.linalg.norm(X - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t))
            return o
        r = q[:, 3:] * [1, flat, 1]; return Solid(d, (q[:, :3] - r).min(0), (q[:, :3] + r).max(0))

    def ball(self, c, r, turn=None):
        c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3); M = np.eye(3) if turn is None else turn; e = np.abs(M) @ r
        return Solid(lambda P: ell((P - c) @ M, (0, 0, 0), r), c - e, c + e)


class Solid:
    def __init__(self, d, lo, hi): self.d, self.lo, self.hi = d, np.asarray(lo, float), np.asarray(hi, float)
    def __call__(self, P): return self.d(P)
    def add(self, o, k=12.): return Solid(lambda P: smin(self.d(P), o.d(P), k), np.minimum(self.lo, o.lo), np.maximum(self.hi, o.hi))
    def cut(self, g, k=4.): return Solid(lambda P: -smin(-self.d(P), -g(P), k), self.lo, self.hi)                 # keeps where g < 0
    def minus(self, o, k=4.): return self.cut(lambda P: -o.d(P), k)
    def grow(self, w): return Solid(lambda P: self.d(P) - (w(P) if callable(w) else w), self.lo - 8, self.hi + 8)
    def flip(self, m=0.): return Solid(lambda P: self.d(P * [-1, 1, 1] + [2 * m, 0, 0]), [2 * m - self.hi[0], *self.lo[1:]], [2 * m - self.lo[0], *self.hi[1:]])
    def both(self, m=0., k=.5): return self.add(self.flip(m), k)

    def mesh(self, h=4.5, target=None, it=3):
        from skimage.measure import marching_cubes
        lo, hi = self.lo - 3 * h, self.hi + 3 * h; ax = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]; v = np.empty([len(a) for a in ax], np.float32); Y, Z = np.meshgrid(ax[1], ax[2], indexing='ij')
        for i in range(0, len(ax[0]), 12): xs = ax[0][i:i + 12]; P = np.stack([np.broadcast_to(xs[:, None, None], (len(xs), *Y.shape)), np.broadcast_to(Y, (len(xs), *Y.shape)), np.broadcast_to(Z, (len(xs), *Y.shape))], -1); v[i:i + 12] = self.d(P)
        g = np.sqrt(sum(q * q for q in np.gradient(v, h))); v = v / np.maximum(gaussian_filter(g, 1.), .25); V, T, _, _ = marching_cubes(v, 0, spacing=(h,) * 3); V = V + lo; T = T.astype(int)
        n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); T = T[:, ::-1] if (n * V[T].mean(1)).sum() < 0 else T
        lab = sparse.csgraph.connected_components(adjacency(T, len(V)))[1]; c = np.bincount(lab); keep = c[lab] > .02 * c.max(); T = T[keep[T].all(1)]; u, inv = np.unique(T, return_inverse=True); V, T = V[u], inv.reshape(-1, 3)
        V = smooth_mesh(V, T, it)
        if target and len(T) > target: V, T = simplify(V, T, target)
        return V, T


# ---------------------------------------------------------------- onto the outlines
def alpha(c, v): return np.asarray(Image.open(f'repo/reference/characters/{c}/{v}.png').convert('RGBA'))[..., 3].astype(np.float32) / 255


def stack(M, names=None):
    names = list(M) if names is None else names; o = np.cumsum([0] + [len(M[k][0]) for k in names]); return np.concatenate([M[k][0] for k in names]), np.concatenate([M[k][1] + o[i] for i, k in enumerate(names)]), o


def goals(c, soft=7, inset=0., hard=1, hard_inset=.5):
    """the drawn outlines without single hairs: signed distance, positive inside"""
    out = {}
    for v in ('front', 'side', 'back'): a = alpha(c, v) > .5; m = binary_opening(a, disk(soft)); s = edt(m) - edt(~m); out[v] = gaussian_filter(s, 1.5).astype(np.float32) - inset; m = binary_opening(a, disk(hard)); s = edt(m) - edt(~m); out[v, 'hard'] = gaussian_filter(s, 1.).astype(np.float32) - hard_inset
    return out


def pull(G, v, cam, p, hd):
    """where the outline is, for points of furry parts (hd False) and hard parts (hd True)"""
    r = []
    for key in (v, (v, 'hard')): sd = G[key]; gy, gx = np.gradient(gaussian_filter(sd, 1.2)); r.append(np.stack([sample(a, p[:, 0], p[:, 1]) for a in (sd, gx, gy)]))
    return r[1] * hd + r[0] * (1 - hd)


def fit(M, C, G, plan, reach=30., only=None, fixed=(), say=True, hard=(), skip=()):
    """plan: [(view, gain), ...]. Moves the points that make the outline, and softly everything near them"""
    names = list(M); V, T, o = stack(M); free = np.ones(len(V), bool); hd = np.concatenate([np.full(len(M[k][0]), float(k in hard)) if not callable(hard) else hard(k, M[k][0]) for k in names]); who = np.concatenate([np.full(len(M[k][0]), i) for i, k in enumerate(names)])
    for k in fixed: i = names.index(k); free[o[i]:o[i + 1]] = False
    for v, gain in plan:
        cam = C[v]; p = cam.project(V); fc = cam.facing(V, normals(V, T)); im = raster(p, T)[0] >= 0; m = (edt(im) - edt(~im)).astype(np.float32)
        k = free & (np.abs(fc) < .42) & (np.abs(sample(m, p[:, 0], p[:, 1])) < 5)
        if only is not None: k &= only(v, V)
        k &= ~np.isin(who, [names.index(b) for a, b in skip if a == v])
        g, ax, ay = pull(G, v, cam, p[k], hd[k]); g = np.clip(g, -34, 34); l = np.maximum(np.hypot(ax, ay), .3); u = np.stack([-ax / l * g, -ay / l * g], -1) / cam.s
        d, i = cKDTree(V[k]).query(V, k=16); w = np.exp(-(d / reach) ** 2); mv = (u[i] * w[..., None]).sum(1) / (w.sum(1, keepdims=True) + .25); R_ = cam.frame(); D = mv[:, :1] * R_[0] - mv[:, 1:] * R_[1]; V = V + D * gain * free[:, None]
    for i, k in enumerate(names): M[k] = (V[o[i]:o[i + 1]], M[k][1])
    return M


def bend(M, C, G, rounds=(80, 60, 50, 40, 40), weight=None, only=None, keep=None, cell=20., far=40., hard=(), skip=()):
    """one soft bend of space for all parts together, so that the outlines of all drawings are met. Nothing gets dented.
    rounds: softness of every step; weight: how much a view counts; keep: points that should stay"""
    from scipy.interpolate import RBFInterpolator
    weight = dict(dict(front=1., side=1., back=.35), **(weight or {})); names = list(M); V, T, o = stack(M); hd = np.concatenate([np.full(len(M[k][0]), float(k in hard)) if not callable(hard) else hard(k, M[k][0]) for k in names]); who = np.concatenate([np.full(len(M[k][0]), i) for i, k in enumerate(names)])
    for r in rounds:
        A, U, S = [], [], []
        for v, w in weight.items():
            cam = C[v]; p = cam.project(V); im = raster(p, T)[0] >= 0; m = (edt(im) - edt(~im)).astype(np.float32); fc = cam.facing(V, normals(V, T))
            k = np.nonzero((np.abs(fc) < .4) & (np.abs(sample(m, p[:, 0], p[:, 1])) < 3))[0]
            if only is not None: k = k[only(v, V[k])]
            k = k[~np.isin(who[k], [names.index(b) for a, b in skip if a == v])]
            _, i = np.unique(np.floor(p[k, :2] / cell).astype(int) @ [1, 1000], return_index=True); k = k[i]; g, ax, ay = pull(G, v, cam, p[k], hd[k]); g = np.clip(g, -far, far); l = np.maximum(np.hypot(ax, ay), .3); u = np.stack([-ax / l * g, -ay / l * g], -1) / cam.s; R_ = cam.frame(); D = u[:, :1] * R_[0] - u[:, 1:] * R_[1]
            A.append(V[k]); U.append(D); S.append(np.full(len(k), r / w))
        if keep is not None: A.append(keep); U.append(np.zeros((len(keep), 3))); S.append(np.full(len(keep), float(r)))
        A, U, S = np.concatenate(A), np.concatenate(U), np.concatenate(S); _, i = np.unique(np.round(A, 1), axis=0, return_index=True); f = RBFInterpolator(A[i], U[i], kernel='linear', smoothing=S[i], degree=1); V = V + f(V)
    for i, k in enumerate(names): M[k] = (V[o[i]:o[i + 1]], M[k][1])
    return M


def overlap(M, C, c):
    V, T, _ = stack(M); r = {}
    for v in ('front', 'side', 'back'): a = alpha(c, v) > .5; b = raster(C[v].project(V), T)[0] >= 0; r[v] = round(float((a & b).sum() / (a | b).sum()), 4)
    return r


def tune(M, C, c, views=('side', 'back', 'front'), hold=(), pairs=None):
    """find size and place of every view by comparing outlines and pairs of places {view: [((front x, y), (x, y))]}"""
    from scipy.optimize import minimize
    V, T, _ = stack(M); fr = C['front']
    for v in views:
        cam = C[v]; a = alpha(c, v) > .5; q0 = np.array([cam.s, cam.cx, cam.cy, cam.D]); pr = np.array((pairs or {}).get(v, []), float).reshape(-1, 2, 2); n = 6 if len(pr) else 4
        mk = lambda q: Cam(v, np.clip(q0[3] * np.exp(q[3]), 1500, 12000), q0[0] * (1 + q[0] * .05), q0[1] + q[1] * 20, q0[2] + q[2] * 20, *((cam.tilt + q[4] * .1, 0.) if n > 4 else (cam.tilt, cam.turn)))
        def miss(k):
            lo, hi = np.full(len(pr), -450.), np.full(len(pr), 450.)
            for _ in range(24): m = (lo + hi) / 2; x = k.project(fr.lift(pr[:, 0, 0], pr[:, 0, 1], m))[:, 0]; up = x < pr[:, 1, 0]; lo, hi = np.where(up, m, lo), np.where(up, hi, m)
            return k.project(fr.lift(pr[:, 0, 0], pr[:, 0, 1], m))[:, 1] - pr[:, 1, 1]
        def f(q, say=False):
            k = mk(q); b = raster(k.project(V), T)[0] >= 0; o = 1 - (a & b).sum() / (a | b).sum(); return o if say else o + .002 * (q[3] ** 2 + q[0] ** 2) + (.0008 * np.minimum(np.abs(miss(k)), 40).mean() if len(pr) else 0)
        n = 5 if n > 4 else 4; r = minimize(f, np.zeros(n), method='Nelder-Mead', options=dict(maxiter=110, initial_simplex=np.vstack([np.zeros(n), np.diag([.5, .3, .3, .4, .6][:n])]))); q = r.x; C[v] = mk(q); print('camera', v, 'distance %.0f scale %.3f middle %.1f %.1f tilt %.1f' % (C[v].D, C[v].s, C[v].cx, C[v].cy, np.degrees(C[v].tilt)), 'overlap', round(1 - f(q, True), 4), 'pairs off by', miss(C[v]).round().astype(int).tolist() if len(pr) else '')
    s = C['side']; C['side2'] = Cam('side2', s.D, s.s, s.cx, s.cy, s.tilt, -s.turn); return C


def show(M, C, c, out, colors=None, crop=(200, 80, 1000, 1150)):
    """front, side, back: grey model with the drawn outline on top, and one view from an angle"""
    V, T, o = stack(M); N = np.concatenate([normals(*M[k]) for k in M]); pal = np.array([(colors or {}).get(k, (.75, .72, .7)) for k in M]); tm = np.concatenate([np.full(len(M[k][1]), i) for i, k in enumerate(M)]); row = []
    for v in ('front', 'side', 'back', 'turn', 'turn2'):
        if v[:4] == 'turn': t = np.radians(38 if v == 'turn' else -140); R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]]); W_, Nw, cam = V @ R.T, N @ R.T, C['front']
        else: W_, Nw, cam = V, N, C[v]
        i, z, b = raster(cam.project(W_), T); ok = i >= 0; n = (Nw[T[i[ok]]] * b[ok][..., None]).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); a = np.array([cam.axes(np.eye(3)[j])[:2] for j in range(3)]); u, d = n @ a[:, 0], n @ a[:, 1]; l = np.clip(-.45 * u + .6 * d + .5 * n[:, 2], 0, 1) * .75 + .25
        im = np.full((SIZE, SIZE, 3), .95); im[ok] = pal[tm[i[ok]]] * l[:, None]
        if v in ('front', 'side', 'back'): r = alpha(c, v) > .5; e = r ^ np.roll(r, 1, 0) | r ^ np.roll(r, 1, 1); im[e] = (.9, 0, .1)
        row.append(im[crop[1]:crop[3], crop[0]:crop[2]])
    im = np.concatenate(row, 1); Image.fromarray((im * 255).astype(np.uint8)).resize((im.shape[1] // 2, im.shape[0] // 2), Image.LANCZOS).save(out)
