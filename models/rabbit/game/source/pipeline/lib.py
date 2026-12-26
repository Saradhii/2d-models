"""Shared tools for building a character from its drawings.

World units are drawing pixels: X = right in the front picture, F = towards the front viewer, Z = up from the ground.
Points are arrays [..., (X, F, Z)].
"""
import numpy as np, numba as nb
from scipy import sparse
from scipy.sparse.linalg import spsolve, factorized
from scipy.spatial import cKDTree, Delaunay
from scipy.ndimage import distance_transform_edt as edt, map_coordinates, gaussian_filter
from PIL import Image, ImageDraw

SIZE = 1200


# ---------------------------------------------------------------- cameras
class Cam:
    """A viewer standing at distance D, level with height ZC. s = scale, (cx, cy) = where the middle lands."""
    def __init__(self, view, D, s, cx, cy, ZC=449.):
        self.view, self.D, self.s, self.cx, self.cy, self.ZC = view, D, s, cx, cy, ZC

    def axes(self, P):
        P = np.asarray(P, float)
        X, F, Z = P[..., 0], P[..., 1], P[..., 2]
        return {'front': (X, F), 'back': (-X, -F), 'side': (F, -X), 'side2': (-F, X)}[self.view] + (Z,)

    def project(self, P):
        u, d, Z = self.axes(P)
        k = self.s * self.D / (self.D - d)
        return np.stack([self.cx + k * u, self.cy - k * (Z - self.ZC), d], -1)

    def eye(self):
        a = {'front': (0, 1), 'back': (0, -1), 'side': (-1, 0), 'side2': (1, 0)}[self.view]
        return np.array([a[0] * self.D, a[1] * self.D, self.ZC], float)

    def lift(self, px, py, depth):
        """pixel + depth towards the viewer -> world point"""
        px, py, d = np.broadcast_arrays(np.asarray(px, float), np.asarray(py, float), np.asarray(depth, float))
        k = self.s * self.D / (self.D - d)
        u, Z = (px - self.cx) / k, self.ZC + (self.cy - py) / k
        X, F = {'front': (u, d), 'back': (-u, -d), 'side': (-d, u), 'side2': (d, -u)}[self.view]
        return np.stack([X, F, Z], -1)


# ---------------------------------------------------------------- curves and pictures
def smooth_loop(q, n=400, closed=True):
    """Catmull-Rom curve through the points, n even steps"""
    q = np.asarray(q, float)
    idx = (lambda i: i % len(q)) if closed else (lambda i: min(max(i, 0), len(q) - 1))
    o = []
    for i in range(len(q) if closed else len(q) - 1):
        a, b, c, d = (q[idx(i + j)] for j in (-1, 0, 1, 2))
        for t in np.arange(16) / 16:
            o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    o.append(q[0] if closed else q[-1])
    o = np.array(o)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]
    u = np.linspace(0, l[-1], n, endpoint=not closed)
    return np.stack([np.interp(u, l, o[:, k]) for k in range(q.shape[1])], -1)


def fill(poly, ss=4, size=SIZE):
    m = Image.new('L', (size * ss, size * ss))
    ImageDraw.Draw(m).polygon([(float(a) * ss, float(b) * ss) for a, b in poly], fill=255)
    return np.asarray(m.resize((size, size), Image.BOX)).astype(np.float32) / 255


def sdf_image(poly, ss=2, size=SIZE):
    """signed distance in pixels, positive inside"""
    m = Image.new('L', (size * ss, size * ss))
    ImageDraw.Draw(m).polygon([(float(a) * ss, float(b) * ss) for a, b in poly], fill=255)
    m = np.asarray(m) > 0
    return ((edt(m) - edt(~m))[::ss, ::ss] / ss).astype(np.float32)


def sample(im, x, y, order=1):
    c = [np.asarray(y) - .5, np.asarray(x) - .5]
    if im.ndim == 2:
        return map_coordinates(im, c, order=order, mode='nearest')
    return np.stack([map_coordinates(im[..., i], c, order=order, mode='nearest') for i in range(im.shape[2])], -1)


def sstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- meshes
def normals(V, T):
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    n = np.zeros_like(V)
    for i in range(3):
        np.add.at(n, T[:, i], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def welded_normals(V, T, tol=2):
    _, inv = np.unique(np.round(V, tol), axis=0, return_inverse=True)
    inv = inv.ravel()
    W = np.zeros((inv.max() + 1, 3)); W[inv] = V
    return normals(W, inv[T])[inv]


def adjacency(T, n):
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr()
    A.data[:] = 1
    return A


def laplacian(T, n):
    A = adjacency(T, n)
    d = np.asarray(A.sum(1)).ravel()
    return sparse.eye(n) - sparse.diags(1 / np.maximum(d, 1)) @ A


def cotan(V, T):
    """smoothness measure that does not depend on how the triangles are laid out: returns C (symmetric) and the area of every point"""
    n = len(V); I, J, W = [], [], []; ar = np.zeros(n)
    fa = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2
    for a in range(3):
        o, i, j = T[:, a], T[:, (a + 1) % 3], T[:, (a + 2) % 3]; u, v = V[i] - V[o], V[j] - V[o]
        c = np.clip((u * v).sum(1) / np.maximum(np.linalg.norm(np.cross(u, v), axis=1), 1e-12), -6, 6) / 2
        I += [i, j]; J += [j, i]; W += [c, c]; np.add.at(ar, o, fa / 3)
    A = sparse.coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), (n, n)).tocsr()
    return sparse.diags(np.asarray(A.sum(1)).ravel()) - A, np.maximum(ar, 1e-12)


def smooth_mesh(V, T, it=2, lam=.5, mu=-.52, keep=None):
    A = adjacency(T, len(V)); d = np.maximum(np.asarray(A.sum(1)), 1)
    for _ in range(it):
        for l in (lam, mu):
            dv = l * (A @ V / d - V)
            if keep is not None:
                dv = dv * (1 - keep[:, None])
            V = V + dv
    return V


def grid_mesh(P, cu=False, cv=False):
    """P[a, b, 3] -> triangles. cu: closed along b, cv: closed along a"""
    a, b = P.shape[:2]
    i, j = np.meshgrid(np.arange(a if cv else a - 1), np.arange(b if cu else b - 1), indexing='ij')
    I = np.arange(a * b).reshape(a, b)
    i2, j2 = (i + 1) % a, (j + 1) % b
    A, B, C, E = I[i, j], I[i, j2], I[i2, j2], I[i2, j]
    return P.reshape(-1, 3).copy(), np.concatenate([np.stack([A, B, C], -1).reshape(-1, 3), np.stack([A, C, E], -1).reshape(-1, 3)])


def orient(V, T, inside):
    """turn every triangle outwards, away from the point (or per-vertex points) `inside`"""
    c = np.asarray(inside, float)
    c = c[T].mean(1) if c.ndim == 2 else c
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    f = (n * (V[T].mean(1) - c)).sum(1) < 0
    T = T.copy(); T[f] = T[f][:, ::-1]
    return T


def orient_all(V, T, inside):
    """same, but one decision for the whole mesh"""
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return T[:, ::-1] if (n * (V[T].mean(1) - np.asarray(inside, float))).sum() < 0 else T


def merge(*ms):
    V, T, o = [], [], 0
    for v, t in ms:
        V.append(v); T.append(t + o); o += len(v)
    return np.concatenate(V), np.concatenate(T)


def icosphere(n):
    t = (1 + 5 ** .5) / 2
    V = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float)
    T = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
    V /= np.linalg.norm(V, axis=1, keepdims=True)
    for _ in range(n):
        V, T = subdivide(V, T)
        V /= np.linalg.norm(V, axis=1, keepdims=True)
    return V, T


def subdivide(V, T):
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.ravel() + len(V)
    a, b, c = np.split(inv, 3)
    V = np.concatenate([V, V[u].mean(1)])
    return V, np.concatenate([np.stack(x, -1) for x in ((T[:, 0], a, c), (T[:, 1], b, a), (T[:, 2], c, b), (a, b, c))])


def cut(V, T, d, attrs=(), keep_positive=True, snap=.25):
    """Cut the mesh along d = 0 (d per vertex) and keep one side. New points are made exactly on the line.
    attrs: per-vertex arrays that get interpolated too. Returns V, T, attrs, is_new_boundary"""
    d = np.asarray(d, float) * (1 if keep_positive else -1)
    d = d.copy()
    # points very close to the line are placed on it, so no needle-thin triangles appear
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    a, b = d[e[:, 0]], d[e[:, 1]]
    k = a * b < 0
    t = np.full(len(V), 9.); to = np.zeros(len(V), int)
    for p, q in ((0, 1), (1, 0)):
        r = np.abs(d[e[k, p]]) / np.abs(d[e[k, p]] - d[e[k, q]])
        o = np.argsort(-r); i = e[k, p][o]; t[i] = r[o]; to[i] = e[k, q][o]
    V = V.copy(); attrs = [np.array(x, float) for x in attrs]
    s = np.where(t < snap)[0]; w = t[s][:, None]
    nv = V[s] * (1 - w) + V[to[s]] * w; na = [x[s] * (1 - w.reshape((-1,) + (1,) * (x.ndim - 1))) + x[to[s]] * w.reshape((-1,) + (1,) * (x.ndim - 1)) for x in attrs]
    V[s] = nv
    for x, y in zip(attrs, na):
        x[s] = y
    d[s] = 0
    pos = d[T]
    keep = (pos >= 0).all(1) & (pos > 0).any(1)
    mix = (pos > 0).any(1) & (pos < 0).any(1)
    out = [T[keep]]; newV = [V]; newA = [[x] for x in attrs]; cache = {}; n = len(V)

    def mid(i, j):
        nonlocal n
        key = (min(i, j), max(i, j))
        if key not in cache:
            w = d[i] / (d[i] - d[j]); newV.append((V[i] * (1 - w) + V[j] * w)[None])
            for L, x in zip(newA, attrs):
                L.append((x[i] * (1 - w) + x[j] * w)[None])
            cache[key] = n; n += 1
        return cache[key]
    for tr in T[mix]:
        poly = []
        for i in range(3):
            p, q = tr[i], tr[(i + 1) % 3]
            if d[p] >= 0:
                poly.append(p)
            if d[p] * d[q] < 0:
                poly.append(mid(p, q))
        for i in range(1, len(poly) - 1):
            out.append(np.array([[poly[0], poly[i], poly[i + 1]]]))
    V = np.concatenate(newV); attrs = [np.concatenate(L) for L in newA]; T = np.concatenate(out)
    on = np.r_[d == 0, np.ones(len(V) - len(d), bool)]
    used = np.zeros(len(V), bool); used[T] = True
    re = np.cumsum(used) - 1
    return V[used], re[T], [x[used] for x in attrs], on[used]


def boundary_loops(T):
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    S = set(map(tuple, e)); nx = {a: b for a, b in S if (b, a) not in S}
    L = []
    while nx:
        s = next(iter(nx)); l = [s]; c = nx.pop(s)
        while c != s and c in nx:
            l.append(c); c = nx.pop(c)
        L.append(np.array(l))
    return L


def fit_sphere_surface(dirs, T, con_dir, con_r, w, stiff=1., tension=.0):
    """Star-shaped surface: a smooth radius for every direction that passes close to the wanted points."""
    n = len(dirs); C_, ar = cotan(dirs, T); L = C_
    tree = cKDTree(dirs); d, i = tree.query(con_dir, k=3)
    q = 1 / (d + 1e-4) ** 2; q /= q.sum(1, keepdims=True)
    C = sparse.coo_matrix((q.ravel(), (np.repeat(np.arange(len(con_dir)), 3), i.ravel())), (len(con_dir), n)).tocsr()
    W = sparse.diags(np.asarray(w, float))
    A = stiff * (L.T @ sparse.diags(1 / ar) @ L) + tension * L + C.T @ W @ C
    return spsolve(A.tocsc(), C.T @ W @ con_r)


def marching(f, lo, hi, h):
    from skimage.measure import marching_cubes
    ax = [np.arange(l, u + h, h) for l, u in zip(lo, hi)]
    G = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    v = f(G.reshape(-1, 3)).reshape(G.shape[:3])
    V, T, _, _ = marching_cubes(v, 0, spacing=(h,) * 3)
    V = V + np.array(lo); T = T.astype(int)
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return V, (T[:, ::-1] if (n * (V[T].mean(1) - V.mean(0))).sum() < 0 else T)


def simplify(V, T, n):
    import fast_simplification as fs
    if len(T) <= n:
        return V, T
    a, b = fs.simplify(V.astype(np.float32), np.ascontiguousarray(T).astype(np.int32), target_count=int(n), agg=4)
    return a.astype(float), b.astype(int)


# distance functions, negative inside
def ell(p, c, r):
    q = (p - np.asarray(c, float)) / np.asarray(r, float)
    k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / np.asarray(r, float), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def cap(p, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a; t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def rot(axis, deg):
    a = np.radians(deg); x = np.asarray(axis, float); x = x / np.linalg.norm(x); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


# ---------------------------------------------------------------- drawing triangles into a picture
@nb.njit(cache=True)
def _raster(P, T, H, W, idx, zb, bc, base):
    for t in range(len(T)):
        a, b, c = P[T[t, 0]], P[T[t, 1]], P[T[t, 2]]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-12:
            continue
        x0 = max(int(np.floor(min(a[0], b[0], c[0]) - .5)), 0); x1 = min(int(np.ceil(max(a[0], b[0], c[0]) - .5)), W - 1)
        y0 = max(int(np.floor(min(a[1], b[1], c[1]) - .5)), 0); y1 = min(int(np.ceil(max(a[1], b[1], c[1]) - .5)), H - 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5, y + .5
                v = ((px - a[0]) * (c[1] - a[1]) - (py - a[1]) * (c[0] - a[0])) / d
                w = ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])) / d
                u = 1 - v - w
                if u < -1e-6 or v < -1e-6 or w < -1e-6:
                    continue
                z = u * a[2] + v * b[2] + w * c[2]
                if z > zb[y, x]:
                    zb[y, x] = z; idx[y, x] = t + base; bc[y, x, 0] = u; bc[y, x, 1] = v; bc[y, x, 2] = w


def raster(P, T, H=SIZE, W=SIZE, cull=None):
    """P: x, y, depth (bigger = nearer). Returns triangle index (-1 = empty), depth, weights"""
    idx = np.full((H, W), -1, np.int64); zb = np.full((H, W), -1e18); bc = np.zeros((H, W, 3))
    P = np.asarray(P, float); T = np.asarray(T, np.int64); base = np.arange(len(T))
    if cull is not None:
        T = T[cull]; base = base[cull]
    _raster(P, T, H, W, idx, zb, bc, 0)
    ok = idx >= 0
    idx[ok] = base[idx[ok]]
    return idx, zb, bc


def picture(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255


def lin(c):
    c = np.asarray(c, float)
    return np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, None)
    return np.where(c > .0031308, 1.055 * c ** (1 / 2.4) - .055, c * 12.92)


def save_png(path, a):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(path)


def refine(V, T, mask):
    """split the marked triangles into four, neighbours are split so that everything still fits"""
    n = len(V); E = np.sort(np.stack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1), -1); key = E[..., 0].astype(np.int64) * n + E[..., 1]
    S = set(key[mask].ravel().tolist())
    while True:                                                    # a triangle with two split edges gets all three
        c = np.isin(key, list(S)); two = c.sum(1) == 2
        if not two.any(): break
        S |= set(key[two].ravel().tolist())
    u = np.array(sorted(S)); mid = (V[u // n] + V[u % n]) / 2; idx = {k: n + i for i, k in enumerate(u)}; out = []
    cnt = c.sum(1); out.append(T[cnt == 0])
    for t, k, f in zip(T[cnt > 0], key[cnt > 0], c[cnt > 0]):
        if f.all():
            a, b, d = (idx[q] for q in k); out.append(np.array([[t[0], a, d], [t[1], b, a], [t[2], d, b], [a, b, d]]))
        else:
            j = int(np.argmax(f)); m = idx[k[j]]; p, q, r = t[j], t[(j + 1) % 3], t[(j + 2) % 3]; out.append(np.array([[p, m, r], [m, q, r]]))
    return np.concatenate([V, mid]), np.concatenate(out)
