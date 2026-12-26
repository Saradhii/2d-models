"""Turns the drawings into the skin of a model.

labels()      which part of the character owns which pixel of a drawing
warp()        lays a drawn part exactly over our shape of the same part
Light         how the painted light changes a colour with the direction a surface faces (seen from the viewer)
extended()    a part's own colours, continued beyond its edge so nothing of a neighbour gets on it
"""
import numpy as np, cv2, xatlas
from lib import *
from scipy.interpolate import RBFInterpolator


# ---------------------------------------------------------------- who owns a pixel
def mask_of(poly, ss=2):
    return fill(smooth_loop(poly, 600), ss=ss) > .5


def labels(d, layers, margin=4, bg_margin=2):
    """layers: [(id, mask)] from back to front. Edges snap to the nearest edge of the drawing. 0 = nothing"""
    al = d[..., 3] > .5; first = np.zeros(al.shape, np.int32)
    for i, m in layers: first[m] = i
    mk = np.zeros(al.shape, np.int32)
    for i in np.unique(first):
        if i: mk[(edt(first == i) > margin) & al] = i + 1
    for i, m in layers:                                                            # thin things keep at least their middle line
        k = (first == i)
        if k.any() and not (mk == i + 1).any(): e = edt(k); mk[(e > e.max() * .5) & al] = i + 1
    mk[(~al) & (edt(~al) > bg_margin)] = 1
    lab = cv2.cvtColor((d[..., :3] * d[..., 3:] + (1 - d[..., 3:])).astype(np.float32), cv2.COLOR_RGB2LAB); lab = cv2.bilateralFilter(lab, 7, 12, 4)
    im = np.clip(lab * [2.2, 1.6, 1.6] + [0, 128, 100], 0, 255).astype(np.uint8); m = mk.copy(); cv2.watershed(im, m); out = np.where(m > 1, m - 1, 0)
    e = m == -1; i = edt(e, return_indices=True)[1]; out[e] = out[i[0], i[1]][e]; out[~al] = 0; return out


# ---------------------------------------------------------------- drawing <-> shape
def outline(mask, n=260):
    c, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(c, key=len)[:, 0].astype(float) + .5
    c = gaussian_filter(c, (2.5, 0), mode='wrap'); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[c, c[:1]], axis=0), axis=1))]; u = np.linspace(0, l[-1], n, endpoint=False); q = np.r_[c, c[:1]]
    c = np.stack([np.interp(u, l, q[:, k]) for k in (0, 1)], -1); return c


def warp(ours, drawn, marks=(), smooth=8., rounds=25, box=True):
    """ours, drawn: masks. Returns f(px, py) -> place in the drawing. marks: [(our point, drawn point)]"""
    a, b = outline(ours), outline(drawn); A, B = a.copy(), b
    if box: lo, hi, l2, h2 = a.min(0), a.max(0), b.min(0), b.max(0); a = (a - lo) / (hi - lo) * (h2 - l2) + l2
    nrm = lambda c: (lambda t: np.stack([t[:, 1], -t[:, 0]], -1) / np.linalg.norm(t, axis=1, keepdims=True))(np.roll(c, -2, 0) - np.roll(c, 2, 0))
    nb_, k = nrm(b) * 30, cKDTree(np.c_[b, nrm(b) * 30]); cur = a.copy()
    for r in range(rounds):
        t = b[k.query(np.c_[cur, nrm(cur) * 30])[1]]; d = gaussian_filter(t - cur, (max(8 * (1 - r / rounds), 1.0), 0), mode='wrap'); cur = cur + d * .7
    src, dst = A[::3], cur[::3]
    if len(marks): m = np.asarray(marks, float); src, dst = np.r_[src, m[:, 0]], np.r_[dst, m[:, 1]]
    f = RBFInterpolator(src, dst - src, kernel='thin_plate_spline', smoothing=smooth); g = np.stack(np.meshgrid(np.arange(0, SIZE + 16, 16.), np.arange(0, SIZE + 16, 16.)), -1); D = f(g.reshape(-1, 2)).reshape(g.shape)
    return lambda x, y: (x + map_coordinates(D[..., 0], [y / 16, x / 16], order=1, mode='nearest'), y + map_coordinates(D[..., 1], [y / 16, x / 16], order=1, mode='nearest'))


# ---------------------------------------------------------------- painted light
def sh(n):
    x, y, z = n[..., 0], n[..., 1], n[..., 2]; return np.stack([np.ones_like(x), x, y, z, x * y, y * z, 3 * z * z - 1, x * z, x * x - y * y], -1)


def view_dir(view, N):
    """normal as the viewer sees it: right, up, towards"""
    X, F, Z = N[..., 0], N[..., 1], N[..., 2]; u, d = {'front': (X, F), 'back': (-X, -F), 'side': (F, -X), 'side2': (-F, X)}[view]; return np.stack([u, Z, d], -1)


class Light:
    def __init__(self): self.c = None

    def fit(self, n, ratio, w=None, ridge=2e-2):
        """n: seen normals, ratio: drawn / evenly lit (linear light)"""
        A = sh(n); y = np.log(np.clip(ratio, .12, 6)); w = np.ones(len(A)) if w is None else w.copy(); R = np.diag([0, .3, .3, .3, 1, 1, 1, 1, 1.]) * ridge * len(A)
        for _ in range(6):
            c = np.linalg.solve((A * w[:, None]).T @ A + R, (A * w[:, None]).T @ y); r = np.linalg.norm(y - A @ c, axis=1); w = 1 / (1 + (r / .18) ** 2)
        self.c = c; return self

    def __call__(self, n): return np.clip(np.exp(sh(n) @ self.c), .30, 1.2)                      # the program that draws him uses the same limits


# ---------------------------------------------------------------- colours of one part, continued outside
def fill_smooth(c, ok):
    """push-pull: every empty pixel takes the smooth average of what is near"""
    P = [(c * ok[..., None], ok.astype(float))]
    while min(P[-1][1].shape) > 4:
        a, w = P[-1]; H, W = w.shape; a = np.pad(a, ((0, H % 2), (0, W % 2), (0, 0))); w = np.pad(w, ((0, H % 2), (0, W % 2))); s = lambda q: q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]; aw, ww = s(a), s(w); m = np.maximum(ww, 1e-9); k = np.minimum(ww, 1.); P.append((aw / m[..., None] * k[..., None], k))
    a, w = P[-1]; up = a / np.maximum(w, 1e-9)[..., None]
    for a, w in P[-2::-1]:
        H, W = w.shape; u = cv2.resize(up.astype(np.float32), (up.shape[1] * 2, up.shape[0] * 2), interpolation=cv2.INTER_LINEAR)[:H, :W].reshape(H, W, -1); up = a + u * (1 - w)[..., None]
    return up


def bridge(c, x0, half, y0, y1, step):
    """paint over a vertical line with the fur right next to it"""
    x = np.arange(c.shape[1])[None, :, None]; y = np.arange(c.shape[0])[:, None, None]; a = np.roll(c, step, 1); b = np.roll(c, -step, 1); t = sstep(x0 - half, x0 + half, x); m = (1 - sstep(half * .55, half, np.abs(x - x0))) * sstep(y0, y0 + 60, y) * (y < y1); return c * (1 - m) + (a * (1 - t) + b * t) * m


def extended(d, own, shrink=1.0, reach=3.5):
    """the drawing where the part owns it; next to the edge the nearest own colour, further away a smooth continuation"""
    ok = (edt(own) > shrink) & (d[..., 3] > .97)
    if ok.sum() < 30: ok = own & (d[..., 3] > .6)
    c = np.asarray(d[..., :3], float); e, i = edt(~ok, return_indices=True); near = c[i[0], i[1]]; near = np.stack([gaussian_filter(near[..., k], .8) for k in range(3)], -1); far = fill_smooth(c, ok); t = sstep(reach * .4, reach * 1.6, e)[..., None]
    out = near * (1 - t) + far * t; out[ok] = c[ok]; return out, e


# ---------------------------------------------------------------- unwrapping
def unwrap(parts, size=2048, pad=5, limit=2.6):
    """parts: [(V, T, density)]. One picture for all. Returns [(old point of each new point, triangles, uv in pixels)]"""
    at = xatlas.Atlas()
    for V, T, s in parts: at.add_mesh((V * s).astype(np.float32), T.astype(np.uint32), normals(V, T).astype(np.float32))
    c = xatlas.ChartOptions(); c.max_cost = limit; c.normal_deviation_weight = 1.2; c.roundness_weight = .01; c.straightness_weight = 3.; c.normal_seam_weight = 1.; c.max_iterations = 2
    lo, hi, best = .5, 2.6, None
    p = xatlas.PackOptions(); p.padding = pad; p.resolution = size; p.bilinear = True; p.blockAlign = False; p.create_image = False; p.bruteForce = False; p.texels_per_unit = 0
    at.generate(c, p); return at


def pages(at, n): return [at[i] for i in range(n)]
