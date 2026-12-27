"""Real eyeballs behind real openings. An opening is cut exactly along the drawn line; its edge folds in onto the ball."""
import numpy as np
from solid import *

GAP = 1.6
contour = lambda loop, n=220: smooth_loop(np.array(loop, float), n)


def on_ball(cam, e, px, py, lift=0.):
    c, r = e['c'], e['R'] + lift; o = cam.eye(); d = cam.lift(px, py, 0.) - o; d /= np.linalg.norm(d, axis=-1, keepdims=True); b = ((o - c) * d).sum(-1); h = b * b - (((o - c) ** 2).sum() - r * r); return o + (-b - np.sqrt(np.maximum(h, 0)))[..., None] * d


def open_eyes(V, T, EY, cam):
    """returns V, T, part (0 skin, 1 edge of the lids), loops"""
    p = cam.project(V); front = V[:, 1] > 40
    for r in (1.7, 1.25):
        m = np.zeros(len(V), bool); p = cam.project(V); n = normals(V, T); front = (V[:, 1] > 40) & (n[:, 1] > .05)
        for e in EY.values(): l = contour(e['loop']); c = (l.min(0) + l.max(0)) / 2; h = (l.max(0) - l.min(0)) / 2; m |= front & (np.hypot((p[:, 0] - c[0]) / h[0], (p[:, 1] - c[1]) / h[1]) < r)
        V, T = refine(V, T, m[T].all(1))
    P0 = {}
    for q, e in EY.items():
        l = contour(e['loop']); p = cam.project(V); n = normals(V, T); c = cam.lift(*l.mean(0), e['c'][1] + e['R']); near = np.linalg.norm(V - c, axis=1) < 95; sd = sdf_image(l, ss=4); d = np.where(near & (n[:, 1] > 0), -sample(sd, p[:, 0], p[:, 1]), 50.); V, T, _, _ = cut(V, T, d, snap=.33)
        L = min(boundary_loops(T), key=lambda b: np.linalg.norm(cam.project(V[b])[:, :2].mean(0) - l.mean(0))); k = cKDTree(contour(e['loop'], 3000)); t = k.data[k.query(cam.project(V[L])[:, :2])[1]]; V[L] = on_ball(cam, e, t[:, 0], t[:, 1], GAP); P0[q] = V[L].mean(0)
    loops = {q: min(boundary_loops(T), key=lambda b: np.linalg.norm(V[b].mean(0) - c)) for q, c in P0.items()}
    b = np.zeros(len(V), bool); b[np.concatenate(list(loops.values()))] = True; A = adjacency(T, len(V)); z = b.copy()
    for _ in range(5): z = z | (A @ z > 0)
    for _ in range(8):
        s = smooth_mesh(V, T, 1, .5, 0.); k = z & ~b; V[k] = s[k]
        for e in EY.values(): v = V - e['c']; r = np.linalg.norm(v, axis=1); i = k & (r < e['R'] + GAP); V[i] = e['c'] + v[i] / r[i, None] * (e['R'] + GAP)
    part = np.zeros(len(V), int); n = len(V); Vs, Ts, Ps = [V], [T], [part]
    for q, e in EY.items():
        l = loops[q]; c = e['c']; E = V[l]; w = E - E.mean(0); w /= np.linalg.norm(w, axis=1, keepdims=True); r = (E - c) / np.linalg.norm(E - c, axis=1, keepdims=True); un = lambda a: a / np.linalg.norm(a, axis=1, keepdims=True); a = c + un(r + w * .012) * (e['R'] + .25); d = c + un(r + w * .10) * (e['R'] - 2); m = len(l); i = np.arange(m); j = (i + 1) % m
        Ts.append(np.concatenate([np.stack([l[j], l[i], n + i], -1), np.stack([l[j], n + i, n + j], -1), np.stack([n + j, n + i, n + m + i], -1), np.stack([n + j, n + m + i, n + m + j], -1)])); Vs += [a, d]; Ps.append(np.ones(2 * m, int)); n += 2 * m
    return np.concatenate(Vs), np.concatenate(Ts), np.concatenate(Ps), loops


_sd = {}
def outside(cam, e, P):
    """how far outside the drawn opening a point lies, in drawing pixels"""
    k = tuple(map(tuple, e['loop']))
    if k not in _sd: _sd[k] = sdf_image(contour(e['loop']), ss=4)
    p = cam.project(P); return -sample(_sd[k], p[:, 0], p[:, 1])


def eyeball(cam, e, rings=22, m=40):
    c, R = e['c'], e['R']; ax = on_ball(cam, e, *map(np.asarray, e['iris'])) - c; ax /= np.linalg.norm(ax); rt = np.cross(ax, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, ax); ir, pu = np.arcsin(min(e['rad'] / R, .95)), np.arcsin(min(e['pupil'] / R, .9)); th = np.r_[np.linspace(0, pu, 5)[1:], np.linspace(pu, ir, 5)[1:], np.linspace(ir, np.radians(112), rings - 8)[1:]]
    a = np.linspace(0, 2 * np.pi, m, endpoint=False); d = lambda t, a: np.cos(t)[..., None] * ax + np.sin(t)[..., None] * (np.cos(a)[..., None] * rt + np.sin(a)[..., None] * up); V, T = grid_mesh(c + R * d(np.repeat(th[:, None], m, 1), np.repeat(a[None], len(th), 0)), cu=True); n = len(V); V = np.concatenate([V, (c + ax * R)[None]]); i = np.arange(m); T = np.concatenate([orient_all(V, T, c), orient_all(V, np.stack([np.full(m, n), i, (i + 1) % m], -1), c)])
    f = V - c; k = 1 - .36 * sstep(4, 13, outside(cam, e, V)) * (f[:, 1] > -.2 * R); V = c + f * k[:, None]          # away from the opening the ball lies deeper, so it never comes through the skin
    return dict(V=V, T=T, th=np.r_[np.repeat(th, m), 0], a=np.r_[np.tile(a, len(th)), 0], ax=ax, rt=rt, up=up)


def glint(cam, e, cx, cy, rx, ry, turn=0.):
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False); t = np.radians(turn); x, y = rx * np.cos(a), ry * np.sin(a); X, Y = cx + x * np.cos(t) - y * np.sin(t), cy + x * np.sin(t) + y * np.cos(t); V = np.concatenate([on_ball(cam, e, X, Y, .55), on_ball(cam, e, np.array([cx]), np.array([cy]), .75)]); i = np.arange(20); T = np.stack([np.full(20, 20), i, (i + 1) % 20], -1); return V, orient_all(V, T, e['c'])


ETA = np.radians(112); EN = 512


def picture_of(cam, e, d):
    """the whole ball unrolled around the iris; the light spots are taken out and what the lids hide is filled in"""
    b_ = eyeball(cam, e); c, ax, rt, up = e['c'], b_['ax'], b_['rt'], b_['up']; g = (np.arange(EN) + .5) / EN * 2 - 1; X, Y = np.meshgrid(g, -g); th = np.hypot(X, Y) * ETA; a = np.arctan2(Y, X); P = c + e['R'] * (np.cos(th)[..., None] * ax + np.sin(th)[..., None] * (np.cos(a)[..., None] * rt + np.sin(a)[..., None] * up)); p = cam.project(P); sd = sdf_image(contour(e['loop']), ss=4)
    ok = (sample(sd, p[..., 0], p[..., 1]) > e.get('trim', 2.4)) & ((P - c)[..., 1] > 0); col = sample(d[..., :3], p[..., 0], p[..., 1])
    for x, y, rx, ry, t in e['glints']: ok &= np.hypot(p[..., 0] - x, p[..., 1] - y) > max(rx, ry) + 2.
    W = ok.astype(float); k = (th / ETA * EN / 2).astype(int).ravel(); n = k.max() + 1; ring = np.stack([np.bincount(k, (W * col[..., j]).ravel(), n) for j in range(3)], -1); cnt = np.bincount(k, W.ravel(), n); good = np.nonzero(cnt > 12)[0]; ring = np.stack([np.interp(np.arange(n), good, ring[good, j] / cnt[good]) for j in range(3)], -1)
    s = e.get('white'); iris = np.arcsin(min(e['rad'] / e['R'], .95)) / ETA * EN / 2; out = np.arange(n) > iris + 5; wh = np.array(s) if s is not None else np.percentile(col[ok & (th > np.arcsin(min(e['rad'] / e['R'], .95)) * 1.15)], 70, axis=0); ring[out] = np.where((np.abs(ring[out] - wh).max(1) > .25)[:, None], wh, ring[out]); last = min(good[-1] - 4, n - 7); ring[last:] = wh
    ring = gaussian_filter(ring, (.7, 0)); base = ring[k].reshape(EN, EN, 3); acc, w = np.zeros_like(col), np.zeros((EN, EN))
    for s_ in (4, 12, 40): g_ = gaussian_filter(W, s_); f = np.stack([gaussian_filter(W * (col - base)[..., j], s_) for j in range(3)], -1) / np.maximum(g_, 1e-4)[..., None]; t = np.clip(g_ * 3, 0, 1) * (1 - w); acc += f * t[..., None]; w += t
    b = np.clip(edt(ok) / 3., 0, 1)[..., None]; return np.clip((base + acc * .9) * (1 - b) + col * b, 0, 1)
