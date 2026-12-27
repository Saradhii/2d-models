"""Real locks of hair. Every tuft that sticks out in a drawing becomes one lock with the same tip; smaller ones lie on the fur everywhere,
so the outline is never bald, whatever side you look from."""
import numpy as np
from solid import *
VDIR = {'front': np.array([0, 1., 0]), 'back': np.array([0, -1., 0]), 'side': np.array([-1., 0, 0]), 'side2': np.array([1., 0, 0])}
un = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


HAIRS = 5; VP = HAIRS * 7                                          # every lock is a small bundle of ribbons that split at the tip
PLACE = np.tile([0, 0, .42, .42, .76, .76, 1.], HAIRS); SHADE = (np.array([.95, .95, .99, .99, 1.02, 1.02, 1.03]) * np.array([.98, 1.01, 1., 1.01, .98])[:, None]).ravel()


def leaves(A, B, C, w, up, seed=3):
    """many locks at once: root A, middle B, tip C, width w, the side that faces out"""
    rng = np.random.default_rng(seed); m = len(A); t = np.array([0., .42, .76, 1.]); d = un(C - A); s = un(np.cross(d, up)); n = un(np.cross(s, d)); ln = np.linalg.norm(C - A, axis=1); V = []; w_ = w[:, None]; l_ = ln[:, None]
    for j, o in enumerate(np.linspace(-1, 1, HAIRS)):
        r = lambda k: rng.normal(0, k, m)[:, None]; mid_ = j == HAIRS // 2; a = A + s * w_ * .40 * o; b = B + s * w_ * (.44 * o + r(.03)) + n * w_ * (.16 * (1 - o * o) + r(.03)); c = C + s * w_ * (.26 * o + (0 if mid_ else r(.07))) - d * l_ * ((0. if mid_ else .05 + .16 * abs(o)) + (0 if mid_ else np.abs(r(.09)))) + n * w_ * (0 if mid_ else r(.08))
        P = [(1 - q) ** 2 * a + 2 * q * (1 - q) * (2 * b - (a + c) / 2) + q * q * c for q in t]; roll = np.radians(32) * o + rng.normal(0, .22, m); side = s * np.cos(roll)[:, None] - n * np.sin(roll)[:, None]
        for q, k in ((0, .15), (1, .135), (2, .085)): V += [P[q] - side * w_ * k, P[q] + side * w_ * k]
        V.append(P[3])
    V = np.stack(V, 1); F = np.array([(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4), (4, 5, 6)]); F = (F[None] + 7 * np.arange(HAIRS)[:, None, None]).reshape(-1, 3); return V.reshape(-1, 3), (F[None] + VP * np.arange(m)[:, None, None]).reshape(-1, 3)


def outline_locks(c, C, M, furry, views=('front', 'side', 'back'), low=2.2, deep=9., wide=(5., 26.)):
    """tufts of the drawings that stick out of our outline. furry(v, px, py) -> is there fur at this place of the drawing?"""
    import cv2
    V, T, o = stack(M); out = []
    for v in views:
        cam = C[v]; p = cam.project(V); i, z, b = raster(p, T); ours = i >= 0; A = alpha(c, v) > .45; ext = A & ~ours; cs, _ = cv2.findContours(ours.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); nl = normals(V, T); tot = 0
        for q in cs:
            q = q[:, 0].astype(float); n = len(q)
            if n < 120: continue
            tree = cKDTree(q); yy, xx = np.nonzero(ext); d, k = tree.query(np.c_[xx, yy], distance_upper_bound=60); ok = np.isfinite(d); d, k, xx, yy = d[ok], k[ok], xx[ok], yy[ok]
            if not len(d): continue
            h = np.zeros(n); np.maximum.at(h, k, d); hs = gaussian_filter(np.maximum(h, np.maximum(np.roll(h, 1), np.roll(h, -1))), 1.6, mode='wrap'); pk = np.nonzero((hs >= np.roll(hs, 1)) & (hs > np.roll(hs, -1)) & (hs > low))[0]
            for s in pk:
                l = r = s
                while hs[(l - 1) % n] <= hs[l % n] and hs[l % n] > .6 and s - l < 26: l -= 1
                while hs[(r + 1) % n] <= hs[r % n] and hs[r % n] > .6 and r - s < 26: r += 1
                m = ((k - l) % n) <= (r - l); m &= True
                if not m.any(): continue
                e = np.argmax(d * m); tip = np.array([xx[e], yy[e]], float) + .5; a, b_ = q[l % n], q[r % n]; w = np.clip(np.linalg.norm(a - b_), *wide); mid = (a + b_) / 2
                if not furry(v, *tip) or not furry(v, *(mid + (mid - tip) * .1)): continue
                inn = un(mid - tip); root = mid + inn * (deep + w * .4); x, y = np.clip(root, 1, SIZE - 2).astype(int); zz = z[y, x]
                if zz < -1e6: root = mid + inn * 3; x, y = np.clip(root, 1, SIZE - 2).astype(int); zz = z[y, x]
                edge = mid + inn * 2.; ex, ey_ = np.clip(edge, 1, SIZE - 2).astype(int); ze = z[ey_, ex]
                if zz < -1e6 or ze < -1e6: continue
                ze = min(ze, zz); R, E, Tp = cam.lift(*root, min(zz, ze + 8) - 3), cam.lift(*edge, ze - 1), cam.lift(*tip, ze - 2); t = T[i[y, x]]; nn = un(nl[t].mean(0))
                if np.isnan(R + E + Tp).any() or np.linalg.norm(Tp - R) > 140: continue
                out.append((R, E, Tp, w / cam.s * .9, un(nn * .5 + VDIR[v]), v)); tot += 1
        print('   tufts from', v, tot)
    return out


def surface_locks(M, hair, n=700, seed=5, avoid=None):
    """hair(k, P, N) -> length (0 = none), way it grows"""
    rng = np.random.default_rng(seed); O = []
    parts = [k for k in M if hair(k, M[k][0][:1], np.array([[0, 0, 1.]])) is not None]; W = []
    for k in parts:
        V, T = M[k]; N = normals(V, T); c = V[T].mean(1); m = un(N[T].mean(1)); L, D = hair(k, c, m); a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2; W.append((k, c, m, L, D, a * (L > 4) / np.maximum(L, 6) ** 1.6))
    tot = sum(w[-1].sum() for w in W)
    for k, c, m, L, D, a in W:
        cnt = int(round(n * a.sum() / tot * 6)); 
        if cnt < 8: continue
        i = rng.choice(len(a), cnt, p=a / a.sum()); keep = []; tree = []; 
        for j in i:                                               # evenly spread
            if all(np.linalg.norm(c[j] - c[q]) > .52 * L[j] for q in keep[-400:] if abs(c[j][2] - c[q][2]) < L[j]): keep.append(j)
        for j in keep[:int(n * a.sum() / tot * 1.6) + 4]:
            l = L[j] * rng.uniform(.8, 1.25); nn = m[j]; d = D[j] + rng.normal(0, .16, 3); d = un(d - nn * (d @ nn)); w = l * rng.uniform(.36, .52); O.append((c[j] - nn * w * .25 - d * l * .2, c[j] + d * l * .35 + nn * w * .16, c[j] + d * l * .85 + nn * l * rng.uniform(.04, .16), w, nn, None))
    print('   locks on the fur', len(O)); return O


def build(O):
    A, B, C, w, up = (np.array([o[j] for o in O]) for j in range(5)); V, T = leaves(A, B, C, w, up); N = np.repeat(up, VP, 0); return V, T, N
