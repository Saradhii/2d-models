"""kit.sh <character> coat : lays the three drawings onto the shape. Saves work/<character>/coat.pkl"""
from scipy.ndimage import binary_closing
import numpy as np, cv2, pickle, os, sys, time, importlib
from solid import *; from bake import labels, extended, Light, view_dir; import bake; from atlas import atlas; import eyes as ey
import spec as S
NAME = os.environ['CHARACTER']; REF = f'repo/reference/characters/{NAME}/'; TEX = getattr(S, 'TEX', 3072); t0 = time.time(); say = lambda *a: print(f'[{time.time() - t0:4.0f}s]', *a, flush=True)
MIR = np.array([-1., 1, 1]); VIEWS = ('front', 'side', 'side2', 'back')


def sh(n):
    """how light can depend on the direction (right, up, towards), plus the bright rim of the drawings, plus the shade in corners (n[3] = log of how open the place is)"""
    m = np.concatenate([n[..., :2], np.clip(n[..., 2:3], .15, 1)], -1); return np.concatenate([bake.sh(m), (1 - m[..., 2:]) ** 3, np.maximum(n[..., 3:4], -1.3), n[..., 4:5], n[..., 4:5] ** 2 - .33, n[..., 5:6], n[..., 5:6] ** 2 - .33], -1)


_vd = view_dir
RIGHT = dict(front=(1., 0), back=(-1., 0), side=(0, 1.), side2=(0, -1.))
def view_dir(v, N, Q):
    """what the light knows about a spot: its direction as the viewer sees it, how open it is, how high and how far to the right it is"""
    a, b = RIGHT[v] if isinstance(v, str) else (np.cos(np.radians(v)), -np.sin(np.radians(v))); d = _vd(v, N[..., :3]) if isinstance(v, str) else N[..., [0, 2, 1]]; return np.concatenate([d, N[..., 3:4], (Q[..., 2:3] - 450) / 450, (Q[..., :1] * a + Q[..., 1:2] * b) / 300], -1)


def openness(M, n=72, size=420):
    """log of the share of the sky every point sees"""
    V, T, o = stack(M); N = np.concatenate([normals(*M[k]) for k in M]); i = np.arange(n) + .5; z = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; D = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], -1); acc, tot = np.zeros(len(V)), np.zeros(len(V)); c = (V.min(0) + V.max(0)) / 2; r = np.linalg.norm(V - c, axis=1).max() * 1.02; P = V + N * 5
    for d in D:
        u = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u); k = size / 2 / r; f = lambda q: np.stack([size / 2 + (q - c) @ u * k, size / 2 + (q - c) @ w * k, (q - c) @ d], -1); zb = raster(f(V), T, size, size)[1]; p = f(P); cs = np.clip(N @ d, 0, 1); x, y = np.clip(p[:, 0].astype(int), 0, size - 1), np.clip(p[:, 1].astype(int), 0, size - 1); acc += cs * (p[:, 2] > zb[y, x] - 6); tot += cs
    g = np.clip(acc / np.maximum(tot, 1e-6), .06, 1); out = {}
    for j, k in enumerate(M):
        q = g[o[j]:o[j + 1]]; A = adjacency(M[k][1], len(q)); dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
        for _ in range(4): q = .5 * q + .5 * (A @ q) / dg
        out[k] = np.log(q)
    return out


def soft_normals(M, it=10):
    """directions for the light: small bumps do not count"""
    out = {}
    for k, (V, T) in M.items():
        n = normals(V, T); A = adjacency(T, len(V)); d = np.maximum(np.asarray(A.sum(1)), 1); m = n.copy()
        for _ in range(it): m = .5 * m + .5 * (A @ m) / d; m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
        s = sstep(.55, .9, (m * n).sum(1))[:, None]; m = m * s + n * (1 - s); m = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9); m[~(np.abs(m).sum(1) > .5)] = (0, 0, 1.); out[k] = m
    return out


def ids(M, cam, balls=None):
    V, T, o = stack(M); i, z, b = raster(cam.project(V), T); tm = np.concatenate([np.full(len(M[k][1]), j + 1) for j, k in enumerate(M)]); r = np.zeros_like(i); r[i >= 0] = tm[i[i >= 0]]; return r, z


def flow(ours, drawn, marks=(), reach=62, rounds=5):
    """how the borders between parts in our picture move to the same borders in the drawing: one smooth shift field"""
    from scipy.interpolate import RBFInterpolator
    def edges(L):
        out = {}
        for ax in (0, 1):
            a, b = (L[:-1], L[1:]) if ax == 0 else (L[:, :-1], L[:, 1:]); y, x = np.nonzero(a != b); p, q = a[y, x], b[y, x]
            for u, v, X, Y in zip(np.minimum(p, q), np.maximum(p, q), x + (1. if ax else .5), y + (.5 if ax else 1.)): out.setdefault((u, v), []).append((X, Y))
        return {k: np.array(v) for k, v in out.items() if len(v) > 25}
    A, B = edges(ours), edges(drawn); src = []; tree = {}
    for k in A:
        if k in B: P = A[k]; _, i = np.unique(np.floor(P / 14).astype(int) @ [1, 1000], return_index=True); src.append((k, P[i])); tree[k] = cKDTree(B[k])
    mk = np.array(marks, float).reshape(-1, 2, 2); f = lambda P: np.zeros_like(P)
    for r in range(rounds):
        X, D, W = [], [], []
        for k, P in src: q = P + f(P); d, i = tree[k].query(q); ok = d < reach / (1 + .5 * r); X.append(P[ok]); D.append(tree[k].data[i][ok] - P[ok]); W.append(np.full(ok.sum(), 60. / (1 + r)))
        if len(mk): X.append(mk[:, 0]); D.append(mk[:, 1] - mk[:, 0]); W.append(np.full(len(mk), .5))
        X, D, W = np.concatenate(X), np.concatenate(D), np.concatenate(W); _, i = np.unique(np.round(X), axis=0, return_index=True); f = RBFInterpolator(X[i], D[i], kernel='linear', smoothing=W[i], degree=0)
    g = np.stack(np.meshgrid(np.arange(0, SIZE + 12, 12.), np.arange(0, SIZE + 12, 12.)), -1); F = f(g.reshape(-1, 2)).reshape(g.shape); return lambda x, y: (x + map_coordinates(F[..., 0], [y / 12, x / 12], order=1, mode='nearest'), y + map_coordinates(F[..., 1], [y / 12, x / 12], order=1, mode='nearest'))


def fur_patch(pic, box):
    c = pic[box[1]:box[3], box[0]:box[2]]; s = np.stack([gaussian_filter(c[..., j], 10, mode='reflect') for j in range(3)], -1); return np.log(np.clip(c / s, .35, 2.2))


def hairy(det, Q, N):
    """hair for hidden places: random patches of drawn hair, softly mixed"""
    n = np.abs(N); a = np.where((n[:, 0] > n[:, 1])[:, None], Q[:, [1, 2]], Q[:, [0, 2]]); top = n[:, 2] > np.maximum(n[:, 0], n[:, 1]) * 1.2; a = np.where(top[:, None], Q[:, [0, 1]], a); x, y = a[:, 0], -a[:, 1]; H, W_ = det.shape[:2]; R_ = min(H, W_) * .36; out, w2 = np.zeros((len(Q), 3)), np.zeros(len(Q)); gx, gy = np.floor(x / R_), np.floor(y / R_); rnd = lambda i, j, s: np.mod(np.sin(i * 127.1 + j * 311.7 + s) * 43758.5453, 1)
    for di in (0, 1):
        for dj in (0, 1):
            i, j = gx + di, gy + dj; lx, ly = x - i * R_, y - j * R_; w = np.cos(np.pi / 2 * np.clip(lx / R_, -1, 1)) ** 2 * np.cos(np.pi / 2 * np.clip(ly / R_, -1, 1)) ** 2; px, py = R_ + rnd(i, j, 1.) * (W_ - 1 - 2 * R_) + lx, R_ + rnd(i, j, 7.) * (H - 1 - 2 * R_) + ly; out += w[:, None] * np.stack([sample(det[..., k], px, py) for k in range(3)], -1); w2 += w * w
    return np.exp(out / np.sqrt(np.maximum(w2, .05))[:, None])


class Bulb(Light):
    """light of one drawing on one part"""
    lo, hi = .16, 1.9
    def fit(self, n, ratio, w=None, ridge=2e-2, near=None, pull=0.):
        A = sh(n); y = np.log(np.clip(ratio, .08, 6)); w0 = np.ones(len(A)) if w is None else w; R = np.diag([0, .3, .3, .3, 1, 1, 1, 1, 1., 1., .1, .6, .6, .6, .6]) * ridge * w0.sum(); P = np.eye(15) * pull * w0.sum(); w = w0
        for _ in range(6): c = np.linalg.solve((A * w[:, None]).T @ A + R + P, (A * w[:, None]).T @ y + (P @ near if near is not None else 0)); r = np.linalg.norm(y - A @ c, axis=1); w = w0 / (1 + (r / .25) ** 2)
        self.c = c; return self
    def __call__(self, n): return np.clip(np.exp(sh(n) @ self.c), self.lo, self.hi)


class Coat:
    KEEP = ('M', 'move', 'move_eye', 'N', 'C', 'part', 'EY', 'names', 'furs', 'ID', 'light', 'A', 'im', 'eye_im', 'par', 'born', 'full', 'L', 'draw', 'draw_eye', 'sheet', 'lock_of')
    def __getstate__(self): return {k: ({q: a.astype(np.uint8) for q, a in v.items()} if k == 'L' else v) for k, v in self.__dict__.items() if k in self.KEEP}          # the drawings themselves are not saved again

    def __init__(self):
        d = pickle.load(open(f'work/{NAME}/shape.pkl', 'rb')); self.M, self.C, self.part, self.EY = d['M'], d['C'], d['part'], d['eyes']; M = self.M; self.names = list(M); self.ID = {k: i + 1 for i, k in enumerate(self.names)}; self.eye_id = len(M) + 1; self.N = soft_normals(M); ao = openness(M); self.N = {k: np.c_[self.N[k], ao[k]] for k in M}; self.furs = [k for k in M if S.PARTS[k] == 'fur']
        self.D = {v: picture(REF + v + '.png') for v in ('front', 'side', 'back')}; self.E = {v: picture(REF + f'even_light_{v}.png') for v in self.D}; self.LD = {v: lin(self.D[v][..., :3]) for v in self.D}; balls = {q: ey.eyeball(self.C['front'], e) for q, e in self.EY.items()}; X = dict(M); X.update({'eye' + q: (b['V'], b['T']) for q, b in balls.items()}); self.X = X
        self.our, self.zb, self.L, self.warp = {}, {}, {}, {}
        for v in ('front', 'side', 'side2', 'back'): i, z = ids(X, self.C[v]); i[i > len(M)] = self.eye_id; self.our[v], self.zb[v] = i, z
        kind = getattr(S, 'SAME', {})                              # parts that look the same and need no border between them
        for v in ('front', 'side', 'back'):
            o = self.our[v]; layers = [(i, o == i) for i in range(1, self.eye_id + 1) if (o == i).any()]; L = labels(self.D[v], layers, margin=getattr(S, 'MARGIN', {}).get(v, 4 if v == 'front' else 12))
            for k, poly in [q for q in getattr(S, 'OWN', {}).get(v, []) if q[1]]: m = fill(smooth_loop(poly, 400)) > .5; L[m & (self.D[v][..., 3] > .5)] = self.ID[k] if k != 'eyes' else self.eye_id
            for parts, is_ in getattr(S, 'KNOW', []) if v != 'front' else []:            # colours that belong to certain parts only
                g = binary_opening(is_(self.D[v][..., :3]), disk(2)); g = binary_closing(g, disk(3)); me = np.isin(L, [self.ID[k] for k in parts]); on = L > 0; a = g & on & ~me; b = me & ~g
                for bad, ok in ((a, me & g), (b, on & ~me & ~g)):
                    if bad.any() and ok.any(): i = edt(~ok, return_indices=True)[1]; near = edt(~ok) < 60; q = bad & near; L[q] = L[i[0], i[1]][q]
            bad = np.zeros(L.shape, bool)
            for k in {k for k, _ in getattr(S, 'OWN', {}).get(v, []) if k != 'eyes'}:          # traced by hand: nothing outside the line belongs to it
                m = np.zeros(L.shape, bool)
                for q, poly in S.OWN[v]: m |= (q == k) & (fill(smooth_loop(poly, 400)) > .5) if poly else False
                bad |= (L == self.ID[k]) & ~m
            if bad.any(): i = edt(~((L > 0) & ~bad), return_indices=True)[1]; L[bad] = L[i[0], i[1]][bad]
            if v == 'front':
                m = np.zeros(L.shape, bool)
                for e in self.EY.values(): m |= sdf_image(ey.contour(e['loop']), ss=4) > -.3
                L[L == self.eye_id] = self.ID['head']; L[m] = self.eye_id
            self.L[v] = L
        for v in ('side', 'back'): self.warp[v] = flow(np.where(self.our[v] == self.eye_id, self.ID['head'], self.our[v]), np.where(self.L[v] == self.eye_id, self.ID['head'], self.L[v]), self.marks(v))
        say('borders found')
        self.EX = {}
        for v in ('front', 'side', 'back'):
            for k in self.names:
                own = self.L[v] == self.ID[k]
                for poly in getattr(S, 'NOT', {}).get(v, {}).get(k, []): own = own & ~(fill(smooth_loop(poly, 300)) > .5)
                if v != 'front' and S.PARTS[k] == 'cloth': own = own & (edt(~np.isin(self.L[v], [self.ID[q] for q in self.furs])) > 6)
                pure = getattr(S, 'PURE', {}).get((v, k)); own = own & binary_opening(pure(self.D[v][..., :3]), disk(2)) if pure else own
                if own.sum() < 40: continue
                r = getattr(S, 'SHRINK', {}).get((v, k), {'fur': 2.0, 'cloth': 2.6, 'skin': 1.0}[S.PARTS[k]] * (1 if v == 'front' else 1.3)); self.EX[v, k] = extended(np.dstack([self.LD[v], self.D[v][..., 3]]), own, shrink=r); self.EX[v, k] = tuple(np.asarray(a, np.float32) for a in self.EX[v, k])
        self.fit_light(); self.move = {k: self.moves(self.M[k][0]) for k in self.names}; [self.move[k].update(side2=self.move[k]['side2'] * 0) for k in getattr(S, 'LONELY', ())]; self.attach(getattr(S, 'FOLLOW', {})); self.move_eye = {q: self.moves(np.array([e['c'] + [0, e['R'], 0]])) for q, e in self.EY.items()}; print('   shape changes, largest', {v: {k: int(np.linalg.norm(self.move[k][v], axis=1).max()) for k in self.names} for v in ('side', 'back')})
        if hasattr(S, 'hair'):
            import locks as lk; fid = [self.ID[k] for k in self.furs]; near = {v: edt(~np.isin(self.L[v], fid)) for v in ('front', 'side', 'back')}; O = lk.outline_locks(NAME, self.C, self.M, lambda v, x, y: near[v][int(np.clip(y, 0, 1199)), int(np.clip(x, 0, 1199))] < 4 and not (hasattr(S, 'NO_TUFTS') and S.NO_TUFTS(v, x, y)))
            FV = np.concatenate([self.M[k][0] for k in self.furs]); FP = np.concatenate([np.full(len(self.M[k][0]), j) for j, k in enumerate(self.furs)]); FI = np.concatenate([np.arange(len(self.M[k][0])) for k in self.furs]); tree = cKDTree(FV); grows = np.concatenate([(lambda h: h[0] if h is not None else np.zeros(len(self.M[k][0])))(S.hair(k, self.M[k][0], self.N[k][:, :3])) for k in self.furs])
            O = [o for o in O if grows[tree.query(o[1])[1]] > getattr(S, 'TUFT_MIN', 4)]; n_ = len(O); O = [o for o in O if min(tree.query(o[0])[0], tree.query(o[1])[0]) < 12]; print('   tufts kept', len(O), 'not on fur', n_ - len(O)); O += lk.surface_locks(self.M, S.hair, getattr(S, 'LOCKS', 600)); V, T, N = lk.build(O); near_ = tree.query(np.repeat(np.array([o[1] for o in O]), lk.VP, 0) * .5 + V * .5)[1]; self.par = (FP[near_], FI[near_]); self.born = np.repeat([VIEWS.index(o[5]) if o[5] else -1 for o in O], lk.VP); self.M = dict(self.M, locks=(V, T)); self.N['locks'] = np.array([self.N[self.furs[a]][b] for a, b in zip(FP[near_], FI[near_])]); self.N['locks'][:, :3] /= np.linalg.norm(self.N['locks'][:, :3], axis=1, keepdims=True); self.lock_of = np.repeat([np.bincount(q).argmax() for q in FP[near_].reshape(-1, lk.VP)], lk.VP); self.names = list(self.M); self.ID['locks'] = 99; own = FP[near_] == self.lock_of; cnt = np.maximum(own.reshape(-1, lk.VP).sum(1), 1)[:, None]; self.move['locks'] = {v: np.repeat((np.array([self.move[self.furs[a]][v][b] for a, b in zip(FP[near_], FI[near_])]) * own[:, None]).reshape(-1, lk.VP, 3).sum(1) / cnt, lk.VP, 0) for v in self.move[self.furs[0]]}          # hair moves with exactly the fur it grows from
            for v in ('front', 'side', 'back'): self.EX[v, 'locks'] = extended(np.dstack([self.LD[v], self.D[v][..., 3]]), np.isin(self.L[v], fid), shrink=1.2); self.EX[v, 'locks'] = tuple(np.asarray(a, np.float32) for a in self.EX[v, 'locks']); self.light[v, 'locks'] = self.light[v, self.furs[0]]
        say('part pictures')

    def attach(self, F):
        """small things move with what they sit on: {thing: (parts,)}. Every loose piece moves as one"""
        for k, on in F.items():
            on = (on,) if isinstance(on, str) else on; V, T = self.M[k]; tree = cKDTree(np.concatenate([self.M[q][0] for q in on])); near = tree.query(V, k=4)[1]; g = sparse.csgraph.connected_components(adjacency(T, len(V)))[1]; cnt = np.bincount(g)
            for v in self.move[k]: a = np.concatenate([self.move[q][v] for q in on])[near].mean(1); self.move[k][v] = np.stack([np.bincount(g, a[:, j]) / cnt for j in range(3)], -1)[g]

    def moves(self, P):
        """how the points shift so that the side and the back drawing are met exactly: {view: shift in space}"""
        def one(v, P): cam = self.C[v]; q = cam.pose(P); p = cam.project(P); x, y = self.warp[v](p[:, 0], p[:, 1]); k = cam.s * cam.D / (cam.D - p[:, 2]); R = cam.frame(); return q - P + ((x - p[:, 0]) / k)[:, None] * R[0] - ((y - p[:, 1]) / k)[:, None] * R[1]
        return dict(side=one('side', P), side2=one('side', P * MIR + [2 * S.MX, 0, 0]) * MIR, back=one('back', P))

    def look(self, v, k, Q, N, sm=None):
        if v == 'side2': Q, N, v2 = Q * MIR + [2 * S.MX, 0, 0], N * [*MIR, 1], 'side'
        else: v2 = v
        if (v2, k) not in self.EX: return None
        cam = self.C[v2]; p = cam.project(Q); x, y = p[:, 0], p[:, 1]
        if v2 in self.warp: x, y = self.warp[v2](x, y)
        im, e = self.EX[v2, k]; im = im if sm is None else sm[v2, k]; c = np.stack([sample(im[..., j], x, y) for j in range(3)], -1); ed = sample(e, x, y); return c, cam.facing(Q, N), ed, view_dir(v2, N, Q), p

    def marks(self, v):
        """places that show in the front drawing and in another one: [((front x, y), (other x, y))]"""
        z = self.zb['front']; out = []
        for (x, y), q in getattr(S, 'MARKS', {}).get(v, []):
            P = self.C['front'].lift(x, y, z[int(y), int(x)]); P = P * MIR + [2 * S.MX, 0, 0] if v == 'side' and P[0] > S.MX else P; a = self.C[v].project(P)[:2]; out.append((a, q)); print('   mark', v, (x, y), 'ours', a.round(), 'drawn', q)
        return out

    def fit_light(self):
        """first guess of the light in every drawing, from the evenly lit copies"""
        self.light = {}
        for v in ('front', 'side', 'back'):
            le = lin(self.E[v][..., :3])
            for kind in ('fur', 'cloth'):
                ns, rs = [], []
                for k in self.names:
                    if (S.PARTS[k] == 'cloth') != (kind == 'cloth') or (v, k) not in self.EX: continue
                    V, T = self.M[k]; i, z, b = raster(self.C[v].project(V), T); vis = (i >= 0) & (self.our[v] == self.ID[k]); yy, xx = np.nonzero(vis[::3, ::3]); yy, xx = yy * 3, xx * 3
                    if len(yy) < 50: continue
                    t = T[i[yy, xx]]; w = b[yy, xx]; N = (self.N[k][t] * w[..., None]).sum(1); N[:, :3] /= np.linalg.norm(N[:, :3], axis=1, keepdims=True); x, y = (xx + .5, yy + .5) if v == 'front' else self.warp[v](xx + .5, yy + .5); ok = sample(self.EX[v, k][1], x, y) < .5; xi, yi = np.clip(x[ok].astype(int), 0, 1199), np.clip(y[ok].astype(int), 0, 1199); a, c = self.LD[v][yi, xi], le[yi, xi]; g = (c.min(1) > .008) & (a.min(1) > .003); ns.append(view_dir(v, N[ok], (V[t] * w[..., None]).sum(1)[ok])[g]); rs.append((a / c)[g])
                L = Bulb().fit(np.concatenate(ns), np.concatenate(rs)); c_ = L.c; L.c = c_.mean(1, keepdims=True) + (c_ - c_.mean(1, keepdims=True)) * .6
                for k in self.names:
                    if (S.PARTS[k] == 'cloth') == (kind == 'cloth'): self.light[v, k] = L

    def agree(self, SM):
        """what the drawings together say about the plain colour of every point, and the light that explains every drawing best"""
        lg = lambda a: np.log(np.clip(a, .002, None)); self.off, self.hid = {}, {}; self.fac = {}; rounds = getattr(S, 'LIGHT_ROUNDS', 8)
        for r in range(rounds + 1):
            err = {}
            for k in self.names:
                if k == 'locks': continue
                V, T = self.M[k]; n0 = len(V); O = self.opinions(k, V, self.N[k], SM)
                if k not in self.fac: Ad = adjacency(T, n0).astype(float); self.fac[k] = (sparse.diags(np.asarray(Ad.sum(1)).ravel()) - Ad, np.asarray(Ad.sum(1)).ravel(), {})
                lap, dg, F = self.fac[k]; base, bw = np.zeros((n0, 3)), np.zeros(n0)
                for v in O:
                    c, cf, cs, weak = O[v]; ov = np.minimum(cf, bw)
                    if v == 'front' or ov.max() < .2 or r < rounds: d_ = np.zeros((n0, 3))
                    else:
                        obs = np.clip(lg(base) - lg(c), -.6, .6)
                        if v not in F: F[v] = factorized((lap + sparse.diags(ov * 3 + (.004 if r < rounds else .02) + (dg == 0))).tocsc()) if r < rounds else None
                        f_ = F[v] if r < rounds else factorized((lap + sparse.diags(ov * 3 + getattr(S, 'FADE', .012) + (dg == 0))).tocsc()); d_ = np.stack([f_(ov * 3 * obs[:, q]) for q in range(3)], -1)
                    self.off[k, v] = d_; 
                    if r < rounds: wn = cf * np.clip(cs, .05, 1) ** 2; tot = bw + wn; base = np.where(tot[:, None] > 1e-6, (base * bw[:, None] + c * wn[:, None]) / np.maximum(tot, 1e-6)[:, None], base); bw = tot; continue       # while the light is being found, all drawings count the same
                    c = np.exp(lg(c) + d_); wn = cf if v == 'front' else cf * (1 - bw); tot = bw + wn; base = np.where(tot[:, None] > 1e-6, (base * bw[:, None] + c * wn[:, None]) / np.maximum(tot, 1e-6)[:, None], base); bw = np.minimum(tot, 1)
                have = bw > (.4 if r == rounds else .12)
                if r == rounds:
                    if have.any(): f_ = factorized((lap + sparse.diags(have * 2. + 1e-5)).tocsc()); mean = lg(base[have]).mean(0); self.hid[k] = np.exp(np.stack([f_(have * 2. * lg(base)[:, q] + 1e-5 * mean[q]) for q in range(3)], -1))
                    else: self.hid[k] = np.full((n0, 3), .2)
                    self.full = getattr(self, 'full', {}); self.full[k] = np.where(have[:, None], base, self.hid[k])
                for v in ('front', 'side', 'back'):                # light = drawing / plain colour, wherever this drawing shows the part
                    if k == 'locks': continue
                    q = self.look(v, k, V, self.N[k], SM)
                    if q is None: continue
                    c, cs, ed, n, p = q; z = self.zown(v, k); vis = (p[:, 2] > z[np.clip(p[:, 1].astype(int), 0, 1199), np.clip(p[:, 0].astype(int), 0, 1199)] - 6) & (ed < 1) & (cs > .12) & have
                    if vis.sum() < 150: continue
                    ra = c[vis] / np.maximum(base[vis], .002); old = self.light[v, k]; e0 = np.abs(np.log(ra) - np.log(old(n[vis]))).mean(); L = Bulb().fit(n[vis], ra, w=cs[vis], ridge=2e-2 if r < rounds else 4e-3, near=old.c, pull=(.02 if vis.sum() > 1500 else .15) if r < rounds else .004); err.setdefault(v, []).append((e0, np.abs(np.log(ra) - np.log(L(n[vis]))).mean())); L.new = True; self.light['new', v, k] = L
            if r == rounds: self.last = {key[1:]: self.light.pop(key) for key in [q for q in self.light if q[0] == 'new']}          # only for showing; the painting still uses the light it was worked out with
            for key in [q for q in self.light if q[0] == 'new']: self.light[key[1:]] = self.light.pop(key)
            for v in ('front', 'side', 'back'):
                if (v, 'locks') in self.light: self.light[v, 'locks'] = self.light[v, self.furs[0]]
            if err: say('light round', r + 1, {v: tuple(np.mean(e, 0).round(3)) for v, e in err.items()})

    def follow(self):
        if 'locks' not in self.M: return
        q, i = self.par; pick = lambda d, n: np.stack([d[k][i_] if k in d else np.zeros(n) for k, i_ in zip([self.furs[j] for j in q], i)])
        self.hid['locks'] = pick(self.full, 3)
        for v in VIEWS: self.off['locks', v] = pick({k: self.off[k, v] for k in self.furs if (k, v) in self.off}, 3)

    def lite(self, k, v): return self.light['side' if v == 'side2' else v, k]

    def opinions(self, k, Q, N, sm=None, born=None):
        out = {}
        for v in VIEWS:
            if getattr(S, 'SKIP', {}).get(k) and v in S.SKIP[k]: continue
            r = self.look(v, k, Q, N, sm)
            if r is None: continue
            c, cs, ed, n, p = r; z = self.zown(v, k); xi, yi = np.clip(p[:, 0].astype(int), 1, 1198), np.clip(p[:, 1].astype(int), 1, 1198); zz = np.min([z[yi + a, xi + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0); zz = np.where(zz < -1e6, z[yi, xi], zz); zz = np.where(zz < -1e6, p[:, 2], zz); vis = p[:, 2] > zz - 6; lo, hi = getattr(S, 'SEEN', {}).get((v, k)) or getattr(S, 'SEEN', {}).get((v, S.PARTS.get(k, 'fur'))) or getattr(S, 'SEEN', {}).get(v) or {'front': (.40, .66) if S.PARTS.get(k) != 'skin' else (.22, .46), 'side': (.2, .5), 'side2': (.2, .5), 'back': (.2, .5)}[v]; far = (2.5, 9)
            if k == 'locks' and born is not None: lo = np.where(born == VIEWS.index(v), .15, .55); hi = np.where(born == VIEWS.index(v), .4, .85)
            col = c / self.lite(k, v)(n); near = 1 - sstep(*far, ed); vis = p[:, 2] > np.where(self.zb[v][yi, xi] < -1e6, -1e9, self.zb[v][yi, xi]) - 16 if k == 'locks' else vis; out[v] = (col, sstep(lo, hi, cs) * near * vis, cs, .02 * sstep(.03, .3, cs) * (1 - sstep(10, 40, ed)) * np.where(vis, 1., .15))
        return out

    def zown(self, v, k):
        c = self.__dict__.setdefault('_z', {})
        if (v, k) not in c:
            V, T = self.M[k]; w = 'side' if v == 'side2' else v; c[v, k] = raster(self.C[w].project(V * MIR + [2 * S.MX, 0, 0] if v == 'side2' else V), T)[1]
        return c[v, k]

    def paint(self):
        M, names = self.M, self.names; S.PARTS['locks'] = 'fur'; A = self.A = atlas(M, getattr(S, 'DENSITY', {}), TEX); say('picture:', A['pieces'], 'pieces,', round(A['scale'], 2), 'dots per drawing pixel'); UV, OL, PT, TT = A['UV'], A['old'], A['group'], A['T']; i, _, b = raster(np.c_[UV, np.zeros(len(UV))], TT, TEX, TEX); ok = i >= 0; t = TT[i[ok]]; w = b[ok][..., None].astype(np.float32); g = PT[t[:, 0]]; col = np.zeros((ok.sum(), 3), np.float32)
        SM = {key: np.stack([gaussian_filter(im[..., j], 5) for j in range(3)], -1).astype(np.float32) for key, (im, e) in self.EX.items()}; lg = lambda a: np.log(np.clip(a, .002, None)); det = {k: fur_patch(self.LD[v], box) for k, (v, box) in getattr(S, 'HAIR', {}).items()}
        self.agree(SM); PV = {}
        import locks as lk
        for j, k in enumerate(names):
            V, T = M[k]; N = self.N[k]; m = g == j; Q = (V[OL[t[m]]] * w[m]).sum(1); Nq = (N[OL[t[m]]] * w[m]).sum(1); Nq[:, :3] /= np.maximum(np.linalg.norm(Nq[:, :3], axis=1, keepdims=True), 1e-9); off = {v: self.off[k, v] for v in VIEWS if (k, v) in self.off}; hid = self.hid[k] if k != 'locks' else np.zeros((len(V), 3))
            O = self.opinions(k, Q, Nq) if k != 'locks' else {}; acc, aw = np.zeros((m.sum(), 3)), np.zeros(m.sum()); rest = []; faint = []; even = k in getattr(S, 'EVEN', [q for q in names if S.PARTS[q] == 'cloth' or (S.PARTS[q] == 'fur' and q != 'head')]); best = np.zeros(m.sum())
            for v in O:
                c, cf, cs, weak = O[v]; c = c * np.exp((off[v][OL[t[m]]] * w[m]).sum(1)); faint.append((c, weak))
                best = np.maximum(best, cs * cf)
                if v == 'front' and not even: acc += c * cf[:, None]; aw += cf
                else: rest.append((c, cf * np.clip(cs, 0, 1) ** (6 if even else 2), cf))
            if rest: s_ = sum(a for _, a, _ in rest); cc = sum(c * a[:, None] for c, a, _ in rest) / np.maximum(s_, 1e-9)[:, None]; a = np.clip(sum(q for *_, q in rest) * 1.5 if even else s_ * 2.5, 0, 1) * (1 - aw); acc += cc * a[:, None]; aw += a
            h_ = (hid[OL[t[m]]] * w[m]).sum(1)
            if k == 'locks': vi = np.arange(len(V)); on = [cKDTree(M[f][0]).query(V)[1] for f in self.furs]; pc = np.stack([PV[self.furs[a]][on[a][i_]] for a, i_ in zip(self.lock_of, vi)]); h_ = (pc[OL[t[m]]] * w[m]).sum(1)          # every strand copies the fur right below it
            elif S.PARTS[k] == 'fur' and det: hl = S.hair(k, Q, Nq[:, :3]) if hasattr(S, 'hair') else None; h_ = h_ * hairy(det.get(k, next(iter(det.values()))), Q, Nq[:, :3]) ** (.5 + .35 * sstep(1, 8, hl[0]))[..., None] if hl is not None else h_ * hairy(det.get(k, next(iter(det.values()))), Q, Nq[:, :3]) ** .6
            elif S.PARTS[k] == 'cloth' and k in det: h_ = h_ * hairy(det[k], Q, Nq[:, :3]) ** .8
            elif S.PARTS[k] == 'cloth' and faint: s_ = sum(a for _, a in faint); cc = sum(c * a[:, None] for c, a in faint) / np.maximum(s_, 1e-9)[:, None]; a = np.clip(s_ / .006, 0, 1)[:, None]; h_ = h_ * (1 - a) + cc * a
            if k == 'locks': h_ = h_ * (lk.SHADE[OL[t[m]] % lk.VP] * w[m][..., 0]).sum(1)[:, None]          # a lock is darker at its root and its edges
            out = acc + h_ * (1 - aw)[:, None]
            if k != 'locks': fl = (self.full[k][OL[t[m]]] * w[m]).sum(1) + 1e-4; g_ = (1 - sstep(.35, .7, best))[:, None]; q_ = out / fl; out = fl * (q_ * (1 - g_) + np.clip(q_, *((.72, 1.3) if S.PARTS[k] != 'fur' else (.5, 1.4))) * g_)
            if hasattr(S, 'touch'): out = S.touch(k, out, Q, Nq, aw)
            if k == 'head': rim = (self.part['head'][OL[t[m]]][..., None] * w[m]).sum(1); out = out * (1 - .72 * sstep(.1, .8, rim))
            PV[k] = self.full[k].copy() if k != 'locks' else None
            if k != 'locks': tt = OL[t[m]].ravel(); ww = np.asarray(w[m]).ravel(); o_ = np.argsort(ww); PV[k][tt[o_]] = np.repeat(out, 3, 0)[o_]          # the colour right at every point, with all its detail
            col[m] = out; say(k, 'seen in a drawing', f'{(aw > .5).mean():.2f}')
        self.light.update(self.last); self.light.update({(v, 'locks'): self.light[v, self.furs[0]] for v in ('front', 'side', 'back') if (v, 'locks') in self.light}); self.ok, self.col = ok, col; e, i = edt(~ok, return_indices=True); im = np.zeros((TEX, TEX, 3), np.float32); im[ok] = col; far = np.median(im[ok][::50], 0); near = im[i[0], i[1]]; q = sstep(8, 40, e)[..., None]; self.im = np.where(ok[..., None], im, near * (1 - q) + far * q); self.eye_im = {q: ey.picture_of(self.C['front'], e, self.D['front']) for q, e in self.EY.items()}
        return self


def flat(cam, V):
    """projection without the pose, which is part of the shape change already"""
    q = (V - [0, 0, cam.ZC]) @ cam.frame().T; k = cam.s * cam.D / (cam.D - q[:, 2]); return np.stack([cam.cx + k * q[:, 0], cam.cy - k * q[:, 1], q[:, 2]], -1)


def mixed(c, k, where):
    """light for a part when the viewer stands at an angle around it: the drawings' lights, blended"""
    if isinstance(where, str): return c.light[where, k]
    a = abs((where + 180) % 360 - 180) / 90; i = min(int(a), 1); t = sstep(0, 1, a - i); L = Bulb(); q = ('front', 'side', 'back'); L.c = c.light[q[i], k].c * (1 - t) + c.light[q[i + 1], k].c * t; return L


def blend(where):
    """how much of every shape change belongs to a direction (yaw in degrees; positive shows the character's left side)"""
    if isinstance(where, str): return {where: 1.} if where != 'front' else {}
    y = (where + 180) % 360 - 180; a = abs(y) / 90; s = 'side' if y < 0 else 'side2'; return {s: float(sstep(0, 1, a))} if a <= 1 else {s: float(1 - sstep(0, 1, a - 1)), 'back': float(sstep(0, 1, a - 1))}


# ---------------------------------------------------------------- a picture without a browser
def render(c, v, ss=2, yaw=None, crop=None, bg=None, locks=True):
    """the finished model seen like a drawing (v) or turned (yaw in degrees)"""
    cam = c.C['front' if yaw is not None else v]; t = np.radians(yaw or 0); R = np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]]); A = c.A; names = c.names; H = SIZE * ss; Vs, Ns, Us, Ts, Ks, n = [], [], [], [], [], 0
    bl = blend(v if yaw is None else yaw); near = v if yaw is None else ('front', 'side2', 'back', 'side')[int(round(yaw / 90)) % 4]; off = 0. if yaw is None else abs((yaw - {'front': 0, 'side2': 90, 'back': 180, 'side': -90}[near] + 180) % 360 - 180); has = hasattr(c, 'draw')
    for j, k in enumerate(names): m = A['group'] == j; Vs.append((c.M[k][0] + sum(w * c.move[k][q] for q, w in bl.items()))[A['old'][m]]); Ns.append(c.N[k][A['old'][m]])
    DR = [c.draw[k][near][A['old'][A['group'] == j]] for j, k in enumerate(names)] if has else None
    order = np.argsort(np.argsort(np.concatenate([np.nonzero(A['group'] == j)[0] for j in range(len(names))]))); V = np.concatenate(Vs)[order]; N = np.concatenate(Ns)[order]; T = A['T']; U = A['UV']; K = A['group'][T[:, 0]].copy()
    if 'locks' in names: q = K == names.index('locks'); K[q] = np.array([names.index(f) for f in c.furs])[c.lock_of[A['old'][T[q][:, 0]]]]          # hair has the light of the fur it grows from
    EV, ET, EU = [], [], []; n = len(V)
    for q, e in c.EY.items():
        b = ey.eyeball(c.C['front'], e); dv = sum((w * c.move_eye[q][s_][0] for s_, w in bl.items()), np.zeros(3)); EV.append(b['V'] + dv); ET.append(b['T'] + n); EU.append(np.stack([(b['th'] * np.cos(b['a']) / ey.ETA + 1) / 2 * ey.EN, (1 - b['th'] * np.sin(b['a']) / ey.ETA) / 2 * ey.EN], -1)); n += len(b['V']); K = np.r_[K, np.full(len(b['T']), -1 if q == 'R' else -2)]
        for x, y, rx, ry, tn in e['glints']: gv, gt = ey.glint(c.C['front'], e, x, y, rx, ry, tn); EV.append(gv + dv); ET.append(gt + n); EU.append(np.zeros((len(gv), 2))); n += len(gv); K = np.r_[K, np.full(len(gt), -3)]
    X = getattr(c, 'locks', None) if locks else None
    if X is not None: EV.append(X['V']); ET.append(X['T'] + n); EU.append(X['UV']); n += len(X['V']); K = np.r_[K, np.full(len(X['T']), -4)]
    if has: DR = np.concatenate([np.concatenate(DR)[order], *[c.draw_eye[q][near] for q in c.EY]])
    V = np.concatenate([V, *EV]); T = np.concatenate([T, *ET]); U = np.concatenate([U, *EU]); NN = np.zeros((len(V), 4)); NN[:len(N)] = N
    if X is not None: NN[-len(X['V']):] = X['N']
    p = Cam0.project(Cam0('front', cam.D, cam.s, cam.cx, cam.cy), V @ R.T) if yaw is not None else flat(cam, V); p[:, :2] *= ss; i, z, b = raster(p, T, H, H); ok = i >= 0; t_, w = T[i[ok]], b[ok][..., None]; u = (U[t_] * w).sum(1); n_ = (NN[t_] * w).sum(1); n_[:, :3] = n_[:, :3] @ R.T; n_[:, :3] /= np.maximum(np.linalg.norm(n_[:, :3], axis=1, keepdims=True), 1e-9); k = K[i[ok]]; out = np.zeros((len(u), 3)); q_ = (np.concatenate([c.M[k][0][A['old'][A['group'] == j]] for j, k in enumerate(names)])[order]); QQ = np.zeros((len(V), 3)); QQ[:len(q_)] = q_; vd = view_dir(yaw if yaw is not None else v, n_, (QQ[t_] * w).sum(1))
    m = (k >= 0) | (k == -4); tex = np.stack([sample(c.im[..., q], u[m, 0], u[m, 1]) for q in range(3)], -1); l = np.ones((m.sum(), 3)); km = k[m]
    for j, nm in enumerate(names):
        q = (km == j) | ((km == -4) & (nm == 'head'))
        if q.any(): l[q] = mixed(c, nm, v if yaw is None else yaw)(vd[m][q])
    out[m] = srgb(tex * l)
    for q, a in (('R', -1), ('L', -2)): m = k == a; out[m] = np.stack([sample(c.eye_im[q][..., j], u[m, 0], u[m, 1]) for j in range(3)], -1)
    out[k == -3] = (.93, .93, .94) if not hasattr(S, 'GLINT') else S.GLINT
    if has:                                                       # near a drawn direction: the drawing's own pixels
        import layer as ly; dr = (DR[t_] * w).sum(1); f = (np.clip(dr[:, 2], 0, 1) * ly.fade(dr[:, 3], off))[:, None]; pic = lin(np.stack([sample(c.sheet['side' if near == 'side2' else near][..., q], dr[:, 0] - .0, dr[:, 1] - .0) for q in range(3)], -1)); out = srgb(lin(np.clip(out, 0, 1)) * (1 - f) + pic * f)
    im = np.zeros((H, H, 4)); im[ok] = np.c_[np.clip(out, 0, 1), np.ones(len(out))]; im[..., :3] *= im[..., 3:]; im = im.reshape(SIZE, ss, SIZE, ss, 4).mean((1, 3)); a = im[..., 3:]; im[..., :3] /= np.maximum(a, 1e-6)
    if bg is not None: im = np.dstack([im[..., :3] * a + np.array(bg) * (1 - a), np.ones_like(a)])
    return im if crop is None else im[crop[1]:crop[3], crop[0]:crop[2]]


def check(c, tag=''):
    import subprocess
    for v in ('front', 'side', 'back'): save_png(f'look/{NAME}_{v}{tag}.png', render(c, v)); r = subprocess.run(['venv/bin/python', 'repo/tools/compare.py', NAME, v, f'look/{NAME}_{v}{tag}.png', '--as-is', '--out', f'look/{NAME}_check_{v}{tag}.png'], capture_output=True, text=True).stdout.split('\n'); print(v, ' | '.join(x.split('(')[0].strip() for x in r[:3] if 'PASS' in x or 'FAIL' in x))
    G = (.86, .86, .87); im = np.concatenate([render(c, 'front', yaw=y, crop=(190, 70, 1010, 1150), bg=G) for y in (0, 35, -40, 90, 150)], 1); save_png(f'look/{NAME}_turn{tag}.png', cv2.resize(im.astype(np.float32), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))


if __name__ == '__main__': c = Coat().paint(); say('painted'); check(c); c.warp = {}; c.fac = {}; pickle.dump(c, open(f'work/{NAME}/coat.pkl', 'wb')); say('saved')
