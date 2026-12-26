"""The rabbit's head: one smooth skin through all measured points, with real openings for the eyes and the mouth."""
import numpy as np
from lib import *
from measure import *

C0 = np.array([1., 45., 700.])                                   # the head is star-shaped seen from here
wpt = lambda px, py, F: FR.lift(px, py, F)
EYES = {q: dict(c=np.array([wpt(*i, EYE_F + EYE_RAD)[0], EYE_F, wpt(*i, EYE_F + EYE_RAD)[2]]), px=np.array(i), loop=smooth_loop(l, 220)) for q, i, l in (('R', IRIS_L, EYE_L), ('L', IRIS_R, EYE_R))}
# names: R = the rabbit's own right side = left in the front picture


def on_ball(q, px, py, lift=0.):
    """the point of the eyeball (made `lift` thicker) that the front drawing shows at a pixel"""
    c, r = EYES[q]['c'], EYE_RAD + lift
    o = FR.eye(); d = wpt(px, py, 0.) - o; d /= np.linalg.norm(d, axis=-1, keepdims=True)
    b = ((o - c) * d).sum(-1); h = b * b - (((o - c) ** 2).sum() - r * r)
    return o + (-b - np.sqrt(np.maximum(h, 0)))[..., None] * d


def skin_points():
    P, W = [], []
    o = smooth_loop(HEAD, 160)                                    # widest line seen from the front
    f = np.interp(o[:, 1], [272, 330, 400, 480, 540, 600, 617], [38, 34, 34, 72, 86, 104, 112])
    P.append(wpt(o[:, 0], o[:, 1], f)); W += [6.] * len(o)
    p = np.array(PROFILE, float); P.append(np.stack([0 * p[:, 0] + 1.2, p[:, 0] - 600, 449 + 662.5 - side_y(p[:, 1])], -1)); W += [5.] * len(p)
    for dx in (-13, 13): P.append(np.stack([0 * p[:, 0] + 1.2 + dx, p[:, 0] - 600 - 3 * (p[:, 0] > 700), 449 + 662.5 - side_y(p[:, 1])], -1)); W += [.6] * len(p)
    d = np.array(DEPTH, float); P.append(wpt(d[:, 0], d[:, 1], d[:, 2])); W += [.3] * len(d)
    for q, e in EYES.items():                                     # the lids lie on the eyeball
        l = e['loop'][::3]; P.append(on_ball(q, l[:, 0], l[:, 1], 1.6)); W += [10.] * len(l)
    return np.concatenate(P), np.array(W)


def build(level=5):
    D, T = icosphere(level)
    ax = np.array([0, .97, -.24]); ax /= np.linalg.norm(ax)       # more points where the face is
    c = np.clip(D @ ax, -1, 1); th = np.arccos(c); t2 = np.pi * (th / np.pi) ** 1.42
    side = D - c[:, None] * ax; side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    D = np.cos(t2)[:, None] * ax + np.sin(t2)[:, None] * side
    P, W = skin_points(); v = P - C0; r = np.linalg.norm(v, axis=1)
    R = fit_sphere_surface(D, T, v / r[:, None], r, W, stiff=.04)
    V = C0 + D * R[:, None]
    T = orient_all(V, T, C0)
    return V, T


def pull_front(V, T, poly, cam=FR, rounds=6, reach=26., gain=.9, only=None, axis=(1, 0, 1)):
    """slide the outline of a shape onto the drawn outline"""
    sd = sdf_image(poly); gy, gx = np.gradient(gaussian_filter(sd, 1.2))
    for it in range(rounds):
        p = cam.project(V); n = normals(V, T); e = cam.eye() - V; e /= np.linalg.norm(e, axis=1, keepdims=True)
        im = np.asarray(raster(p, T)[0] >= 0); m = edt(im) - edt(~im)
        k = (np.abs((n * e).sum(1)) < .38) & (np.abs(sample(m.astype(np.float32), p[:, 0], p[:, 1])) < 5)
        if only is not None: k &= only(V)
        x, y = p[k, 0], p[k, 1]; g = np.clip(sample(sd, x, y), -30, 30); ax, ay = sample(gx, x, y), sample(gy, x, y); l = np.maximum(np.hypot(ax, ay), .3)
        u = np.stack([-ax / l * g, -ay / l * g], -1)
        if k.sum() < 4: break
        d, i = cKDTree(V[k]).query(V, k=min(16, k.sum())); w = np.exp(-(d / reach) ** 2); mv = (u[i] * w[..., None]).sum(1) / (w.sum(1, keepdims=True) + .25)
        a, _, _ = cam.axes(np.eye(3)); D3 = np.zeros_like(V)
        right = np.array([cam.axes(np.eye(3)[j])[0] for j in range(3)]); D3 += mv[:, :1] * right; D3[:, 2] -= mv[:, 1]
        V = V + D3 * gain
    im = raster(cam.project(V), T)[0] >= 0; tg = sd > 0
    return V, (im & tg).sum() / (im | tg).sum()


if __name__ == '__main__':
    V, T = build(); print(len(V), len(T), V.min(0).round(), V.max(0).round())
    V, iou = pull_front(V, T, smooth_loop(HEAD, 500)); print('outline match', round(iou, 4))
    np.savez('work/rabbit/head_test.npz', V=V, T=T)
