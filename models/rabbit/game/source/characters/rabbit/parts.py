"""All shapes of the rabbit except the head skin. Each part is closed or folded in at its openings, so nothing tears when it moves."""
import numpy as np
from lib import *
from measure import *
from head import pull_front

W = lambda px, py, F: FR.lift(px, py, F)
MX = 602.                                                        # his middle line on the front drawing
flip = lambda V, T: (V * [-1, 1, 1] + [2 * (MX - 600), 0, 0], T[:, ::-1])


def resample(P, n):
    """a smooth line of n points through P"""
    return smooth_loop(np.asarray(P, float), n, closed=False)


def between(O, I, fc, hd, n=40, m=28, power=2., cap0=True, cap1=True):
    """Loft between two lines of the front drawing: O and I are matching edges, fc and hd = middle and half depth along the way.
    Returns rings [n, m, 3]"""
    O, I = resample(O, n), resample(I, n); t = np.linspace(0, 1, n)
    f = lambda c: np.interp(t, np.linspace(0, 1, len(c)) if np.ndim(c[0]) == 0 else [q[0] for q in c], c if np.ndim(c[0]) == 0 else [q[1] for q in c])
    fc, hd = f(fc), f(hd); fc, hd = (gaussian_filter(np.pad(a, 6, mode='edge'), 1.6)[6:-6] for a in (fc, hd))
    a = np.linspace(0, 2 * np.pi, m, endpoint=False); ca, sa = np.cos(a), np.sin(a); e = 2 / power
    ca, sa = np.sign(ca) * np.abs(ca) ** e, np.sign(sa) * np.abs(sa) ** e
    c, h = (O + I) / 2, (O - I) / 2
    P = c[:, None] + h[:, None] * ca[None, :, None]; F = fc[:, None] + hd[:, None] * sa[None]
    return W(P[..., 0], P[..., 1], F)


def close_ends(R, start=True, end=True):
    n, m = R.shape[:2]; V, T = grid_mesh(R, cu=True); V = [V]; k = n * m; T = [T]
    for use, r in ((start, 0), (end, n - 1)):
        if use:
            V.append(R[r].mean(0)[None]); i = np.arange(m); T.append(np.stack([np.full(m, k), r * m + i, r * m + (i + 1) % m], -1)); k += 1
    V, T = np.concatenate(V), np.concatenate(T)
    c = np.repeat(R.mean(1), m, 0); c = np.concatenate([c, np.repeat(R.mean((0, 1))[None], len(V) - len(c), 0)])
    return V, orient(V, T, c)


# ---------------------------------------------------------------- ears: a soft leaf, pink on the side that touches the head
EAR_O = [(474, 319), (450, 330), (425, 350), (405, 370), (385, 393), (365, 418), (350, 445), (335, 475), (322, 505), (313, 535), (307, 565), (303, 600), (301, 635), (303, 662), (309, 681), (322, 691)]
EAR_I = [(484, 330), (474, 352), (472, 380), (468, 406), (462, 432), (454, 460), (446, 490), (439, 520), (432, 550), (426, 577), (418, 605), (407, 635), (392, 660), (375, 677), (355, 687), (335, 692.5)]
EAR_FC = [(0, 6), (.05, 2), (.15, -10), (.31, 2), (.45, 11), (.56, 18), (.65, 25), (.75, 31), (.85, 36), (.93, 38), (1, 38)]
EAR_HD = [(0, 14), (.05, 40), (.15, 62), (.31, 76), (.45, 84), (.56, 84), (.65, 79), (.75, 70), (.85, 55), (.93, 36), (1, 8)]


def ear():
    R = between(EAR_O, EAR_I, EAR_FC, EAR_HD, n=44, m=30, power=2.0)
    V, T = close_ends(R); return smooth_mesh(V, T, 2), T


# ---------------------------------------------------------------- hood and collar
H = lambda *a: np.array(a, float)
#        rim            outside, widest     outside, lowest     inside, middle      inside, at the neck
HOOD = [(W(538, 728, 203), W(537, 731, 205), W(535, 735, 204), W(540, 729, 198), W(542, 731, 194)),
        (W(531, 703, 196), W(529, 707, 201), W(524, 709, 197), W(535, 706, 189), W(539, 710, 184)),
        (W(521, 685, 187), W(516, 688, 194), W(508, 688, 189), W(527, 688, 178), W(532, 693, 172)),
        (W(504, 667, 174), W(497, 671, 184), W(488, 674, 178), W(514, 669, 162), W(522, 670, 152)),
        (W(484, 652, 157), W(476, 657, 169), W(470, 667, 163), W(500, 655, 140), W(513, 652, 127)),
        (W(462, 640, 136), W(453, 648, 150), W(452, 667, 142), W(484, 643, 114), W(505, 635, 96)),
        (W(445, 627, 110), W(431, 642, 122), W(436, 675, 110), W(468, 636, 84), W(498, 620, 62)),
        (W(438, 614, 76), W(415, 660, 82), W(424, 684, 70), W(458, 632, 56), W(490, 616, 34)),
        (H(-163, 30, 516), H(-187, 24, 467), H(-172, 20, 442), H(-148, 22, 488), H(-116, 0, 452)),
        (H(-162, -30, 520), H(-186, -42, 468), H(-166, -40, 430), H(-146, -36, 488), H(-112, -34, 448)),
        (H(-149, -88, 528), H(-172, -108, 470), H(-138, -96, 402), H(-134, -92, 486), H(-98, -60, 444)),
        (H(-122, -140, 541), H(-140, -170, 472), H(-100, -138, 376), H(-108, -138, 482), H(-72, -80, 440)),
        (H(-70, -182, 551), H(-79, -214, 471), H(-52, -160, 357), H(-66, -174, 480), H(-38, -92, 438)),
        (H(2, -198, 556), H(2, -229, 470), H(2, -168, 350), H(2, -186, 478), H(2, -96, 437))]


def hood(n=96, on=None):
    half = np.array([[q for q in s] for s in HOOD]); R = np.concatenate([half, (half[:-1] * [-1, 1, 1] + [4, 0, 0])[::-1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R[:, 1], axis=0), axis=1))]; from scipy.interpolate import PchipInterpolator as Pc
    u = np.linspace(0, d[-1], n); R = np.stack([Pc(d, R[:, j])(u) for j in range(5)], 1)
    rim, mid, low, inm, inn = (R[:, j] for j in range(5))
    c = np.array([2., -10, 470.]); inward = c - rim; inward[:, 2] *= .15; inward /= np.linalg.norm(inward, axis=1, keepdims=True)
    if on is not None:                                             # the lower edge rests on the coat
        q = on[0].query(low)[1]; cv, cn = on[1][q], on[2][q]; h = ((low - cv) * cn).sum(1); k = sstep(75, 125, low[:, 1]); mv = -cn * ((h - 2.2) * k)[:, None]; low = low + mv; mid = mid + mv * .7; rim = rim + mv * .35
    size = np.minimum(np.linalg.norm(mid - rim, axis=1), 30) / 30; th = (2.5 + 4. * size)[:, None]
    under = low + (inn - low) * .16 * np.minimum(1, np.linalg.norm(inn - low, axis=1) / 40)[:, None] + [0, 0, 7] * size[:, None]; under2 = low + (inn - low) * .4 + [0, 0, 15] * size[:, None]
    out_ = (mid - c) * [1, 1, 0]; out_ /= np.linalg.norm(out_, axis=1, keepdims=True); rear = sstep(30, -130, mid[:, 1])[:, None]                       # behind, the hood hangs full and round
    low = low + (out_ * 6 - [0, 0, 27]) * rear; under = under + (out_ * 4 - [0, 0, 20]) * rear                                             # the rounding below lifts it again
    under2 = under2 * (1 - rear) + (low + (inn - low) * .88 + [0, 0, 10]) * rear                                                             # and lies against his back
    keys = [under2, under - out_ * 6 * rear, low, .72 * low + .28 * mid + out_ * 19 * rear, .30 * low + .70 * mid + (mid - c) * [.05, .05, 0] * size[:, None] + out_ * 13 * rear, mid + out_ * 2 * rear, .5 * mid + .5 * rim + (mid - c) * [.035, .035, 0] * size[:, None], rim + inward * th * .15, rim + inward * th * .5 + [0, 0, 1.] * th * .45, rim + inward * th, .5 * (rim + inward * th) + .5 * inm, inm, .5 * inm + .5 * inn - [0, 0, 4] * size[:, None], inn]
    K = np.stack(keys, 1); out = []
    for r in K:
        out.append(resample(r, 34))
    P = np.stack(out)
    for _ in range(16): P[:, 1:13] += .5 * rear[:, None] * (.5 * (P[:, :12] + P[:, 2:14]) - P[:, 1:13])                                       # a round fold behind
    V, T = grid_mesh(P); T = T if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * (V[T].mean(1) - c)).sum() * 1 > 0 else T[:, ::-1]
    k6, k8 = (np.linalg.norm(P - q[:, None], axis=2).argmin(1)[:, None] for q in (rim, rim + inward * th)); u = np.arange(34)[None]; inner = np.where(u <= k6, .5 * u / k6, np.where(u <= k8, .5 + .08 * (u - k6) / np.maximum(k8 - k6, 1), .62 + .38 * (u - k8) / (33 - k8))).ravel()
    inner = np.where(V[:, 1] > 178, np.minimum(inner, .6), inner)                                          # the points of the collar are yellow on both sides
    return smooth_mesh(V, T, 1), T, inner


# ---------------------------------------------------------------- coat, sleeves, sweater
CZ = [476, 455, 440, 410, 369, 328, 288, 247, 206, 165, 128, 117]
C_AL = [122, 128, 136, 146, 150, 159, 171, 183, 192, 199, 204, 202]
C_AR = [126, 132, 140, 150, 156, 165, 176, 187, 195, 202, 207, 205]
C_FE = [158, 170, 178, 190, 200, 208, 213, 218, 222, 225, 228, 227]      # the front edges
C_FB = [-58, -66, -75, -88, -104, -122, -139, -152, -164, -173, -178, -177]
C_XL = [-100, -86, -74, -60.5, -60.0, -62, -64.5, -67, -69.5, -71.5, -73, -74]
C_XR = [104, 90, 78, 66, 66, 68, 71, 74, 76, 77, 78, 78.5]


def ring(z, a, fe, fb, x_edge, n, power=2.35, full=False):
    """one level of the coat, from the front edge round to the middle of the back"""
    fm = (fe + fb) / 2 - 8; b1 = (fe - fm) / (1 - min(abs(x_edge) / a, .97) ** power) ** (1 / power)
    x_edge = min(abs(x_edge), .9 * a); t0 = 0 if full else np.arcsin((abs(x_edge) / a) ** (power / 2)); t = np.linspace(0, np.pi, 400)
    s, c = np.sin(t), np.cos(t); x = a * np.abs(s) ** (2 / power); f = fm + np.where(c > 0, b1, fm - fb) * np.sign(c) * np.abs(c) ** (2 / power)
    k = t >= t0; x, f = np.r_[a * np.sin(t0) ** (2 / power), x[k]], np.r_[fm + b1 * np.cos(t0) ** (2 / power), f[k]]
    l = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(f)))]; u = np.linspace(0, l[-1], n)
    return np.stack([np.interp(u, l, x), np.interp(u, l, f), np.full(n, float(z))], -1)


def coat(rows=34, n=44, thick=7.):
    from scipy.interpolate import PchipInterpolator as Pc
    z0 = np.array(CZ[::-1], float); zz = np.linspace(CZ[-1], CZ[0], rows); g = lambda q: Pc(z0, np.array(q[::-1], float))(zz)
    al, ar, fe, fb, xl, xr = (g(q) for q in (C_AL, C_AR, C_FE, C_FB, C_XL, C_XR)); out = []
    for i, z in enumerate(zz):
        L = ring(z, al[i], fe[i], fb[i], xl[i], n) * [-1, 1, 1]; R = ring(z, ar[i], fe[i], fb[i], xr[i], n); r = np.concatenate([L[:-1], R[::-1]])
        r[:, 2] += 12 * sstep(200, 120, z) * sstep(60, -170, r[:, 1])                                   # the hem is a little higher at the back
        out.append(r)
    P = np.stack(out); V, T = grid_mesh(P); T = orient(V, T, np.stack([V[:, 0] * .6, V[:, 1] * .6, V[:, 2]], -1)); N = normals(V, T).reshape(P.shape)
    Q = P - N * thick; m = P.shape[1]
    # outside, rounded hem and edges, inside: one closed strip in both directions
    lay = np.stack([P, Q]); loopz = np.concatenate([P[::-1], (P[:1] + Q[:1]) / 2 - [0, 0, 2.2], Q[:26]])                # from the top down the outside, under the hem, up the inside
    V, T1 = grid_mesh(loopz); r2 = loopz.shape[0]; T1 = orient(V, T1, V - np.concatenate([N[::-1], N[:1] * 0 + [0, 0, -1], -N[:26]]).reshape(-1, 3) * 5)
    side = np.concatenate([-np.arange(0, 1), np.arange(1, 1)]) if False else None; E = []
    for col, sgn in ((0, 1), (m - 1, -1)):                                                                # the front edges
        for i in range(25):
            a, b = (rows - 1 - i) * m + col, (rows - 2 - i) * m + col; c, d = (rows + 1 + i) * m + col, (rows + 2 + i) * m + col
            q = [[a, b, d], [a, d, c]] if sgn > 0 else [[a, d, b], [a, c, d]]; E += q
        a, h, c = (rows - 1) * m + col, rows * m + col, (rows + 1) * m + col; E += [[a, c, h]] if sgn > 0 else [[a, h, c]]
    E = np.array(E); mid = V[E].mean(1); n_ = np.cross(V[E[:, 1]] - V[E[:, 0]], V[E[:, 2]] - V[E[:, 0]]); wrong = n_[:, 0] * np.sign(mid[:, 0]) > 0; E[wrong] = E[wrong][:, ::-1]
    inner = np.repeat(np.r_[np.zeros(rows), .5, np.ones(26)], m)
    return V, np.concatenate([T1, E]), inner


SL_O = [(476, 664), (452, 666), (436, 676), (424, 692), (405, 716), (385, 750), (365, 785), (350, 811), (340, 829), (331, 845)]
SL_I = [(490, 716), (474, 724), (462, 732), (457, 745), (454, 762), (449, 783), (441, 812), (432, 842), (425, 866), (417, 889)]


def sleeve():
    R = between(SL_O, SL_I, [(0, 16), (.2, 10), (.45, 8), (.7, 20), (1, 40)], [(0, 26), (.12, 44), (.3, 56), (.5, 62), (.75, 62), (1, 53)], n=30, m=34, power=2.15)
    F = R[..., 1]; R[-4:, :, 2] += (np.array([.25, .5, .75, 1.])[:, None] * (F[-4:] - 40) * .22)            # the cuff is higher at the front
    e = R[-1]; c = e.mean(0); back = R[-9].mean(0) - c; back /= np.linalg.norm(back)
    fold = [c + (e - c) * .965 - back * 2.0, c + (e - c) * .90 - back * .5, c + (e - c) * .87 + back * 14, c + (e - c) * .80 + back * 34, c + (e - c) * .45 + back * 44]
    n = len(R); R = np.concatenate([R, np.stack(fold)]); V, T = close_ends(R); m = R.shape[1]
    N = normals(V, T); q = (N[(n // 2) * m:(n // 2 + 1) * m] * (R[n // 2] - R[n // 2].mean(0))).sum(); T = T if q > 0 else T[:, ::-1]
    # inside the cuff the skin faces inwards: turn those triangles
    lab = np.r_[np.repeat(np.r_[np.zeros(n), .5, np.ones(4)], m), 0, 1]
    I = np.arange(len(R) * m).reshape(-1, m); g = np.concatenate([np.stack([I[:-1], np.roll(I, -1, 1)[:-1], np.roll(I, -1, 1)[1:]], -1).reshape(-1, 3), np.stack([I[:-1], np.roll(I, -1, 1)[1:], I[1:]], -1).reshape(-1, 3)])
    nn = np.cross(V[g[:, 1]] - V[g[:, 0]], V[g[:, 2]] - V[g[:, 0]]); mid = (n // 2) * m; k = (g >= mid).all(1) & (g < mid + 2 * m).all(1); g = g if (nn[k] * (V[g[k]].mean(1) - R[n // 2].mean(0))).sum() > 0 else g[:, ::-1]
    i = np.arange(m); t0 = np.stack([np.full(m, len(R) * m), i, (i + 1) % m], -1); t1 = np.stack([np.full(m, len(R) * m + 1), (len(R) - 1) * m + i, (len(R) - 1) * m + (i + 1) % m], -1)
    ax = R[1].mean(0) - R[0].mean(0); f0 = np.cross(V[t0[:, 1]] - V[t0[:, 0]], V[t0[:, 2]] - V[t0[:, 0]]).sum(0) @ ax; t0 = t0 if f0 < 0 else t0[:, ::-1]
    f1 = np.cross(V[t1[:, 1]] - V[t1[:, 0]], V[t1[:, 2]] - V[t1[:, 0]]).sum(0) @ back; t1 = t1 if f1 < 0 else t1[:, ::-1]
    return V, np.concatenate([g, t0, t1]), lab


def sweater(n=26):
    """a closed tube with a rolled collar and a hem"""
    from scipy.interpolate import PchipInterpolator as Pc
    #        height at the front, tilt, half width, front, back
    K = [(222, 0, 158, 188, -138), (212, 0, 164, 199, -142), (209, 0, 166, 203, -143), (216, 0, 168, 205, -143), (232, 0, 167, 205, -139), (270, 0, 160, 203, -128), (310, 0, 150, 200, -116), (350, 0, 141, 194, -100), (385, .04, 135, 186, -86), (412, .12, 129, 177, -76), (434, .24, 121, 167, -66), (446, .34, 114, 160, -60), (452, .38, 114, 161, -60), (463, .41, 112, 158, -58), (473, .42, 108, 152, -54), (478, .42, 103, 146, -50), (474, .42, 97, 139, -44), (462, .42, 95, 136, -42)]
    k = np.array(K, float); u0 = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(k[:, [0, 3]], axis=0), axis=1), 3))]; u = np.linspace(0, u0[-1], 40); g = np.stack([Pc(u0, k[:, j])(u) for j in range(5)], 1); out = []
    for z, tl, a, f, b in g:
        r = ring(z, a, f, b, 0., n, full=True); r = np.concatenate([r[:-1] * [-1, 1, 1], r[::-1][:-1]]); r[:, 0] += 2; r[:, 2] += (f - r[:, 1]) * tl; out.append(r)
    P = np.stack(out); V, T = grid_mesh(P, cu=True); m = P.shape[1]; k = m * 21; i = (T < k).all(1) & (T >= m * 9).all(1)
    nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); T = T if (nn[i] * (V[T[i]].mean(1) - [2, 20, 300]) * [1, 1, 0]).sum() > 0 else T[:, ::-1]
    return V, T


# ---------------------------------------------------------------- fur parts
def hand():
    c = W(374, 903, 52); w = lambda x, y, f: W(x, y, f)
    def f(p):
        d = smin(ell(p, c, (37, 47, 47)), cap(p, w(398, 800, 28), w(378, 885, 50), 30, 36), 16)
        for a, b, r0, r1 in ((w(388, 888, 82), w(403, 916, 88), 13, 11), (w(376, 918, 76), w(396, 944, 80), 13, 11), (w(366, 926, 60), w(386, 953, 62), 13, 11.5), (w(356, 926, 40), w(370, 953, 42), 13, 12)):
            d = smin(d, cap(p, a, b, r0, r1), 5)
        return d
    lo, hi = np.array([-300, -30, 130.]), np.array([-150, 130, 360.]); V, T = marching(f, lo, hi, 3.6); V, T = simplify(smooth_mesh(V, T, 4), T, 2600)
    return V, T


FOOT_R = 21.
def body():
    s = [-1, 1]
    def f(p):
        d = ell(p, (2, 34, 246), (158, 164, 180)); d = smin(d, ell(p, (2, -42, 150), (152, 106, 86)), 40); 
        for q in s:
            x = lambda v: 2 + q * v
            d = smin(d, ell(p, (x(104), 8, 118), (67, 98, 64)), 24)
            leg = smin(cap(p, (x(82), -12, 90), (x(80), -22, 44), 52, 40), cap(p, (x(78), -26, 36), (x(136), 96, 32), 37, 33), 14)
            leg = smin(leg, ell(p, (x(142), 104, 36), (52, 58, 32)), 14)
            for (tx, ty, r) in ((194, 128, 20.5), (156, 148, 22.5), (113, 146, 22.5), (80, 122, 21)):        # toes
                leg = smin(leg, cap(p, (x(tx * .93), ty - 34, 34), (x(tx), ty, 21), 25, r), 6)
            d = smin(d, leg, 11)
        return d
    V, T = marching(f, (-232, -170, -8), (236, 225, 300), 5.); V = smooth_mesh(V, T, 5)
    V[:, 2] = np.where(V[:, 2] < 5, 5 - 5 * (1 - np.exp((V[:, 2] - 5) / 5)), V[:, 2]); V, T = simplify(V, T, 8000)
    V, T, _, _ = cut(V, T, 262 - V[:, 2]); return V, T


def tuck(V, T, cover, gap):
    """push what is worn underneath back under the layer above it"""
    C, N = cover; q = cKDTree(C); A = adjacency(T, len(V)).astype(float); dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    for _ in range(5):
        d, i = q.query(V, k=6); h = ((V[:, None] - C[i]) * N[i]).sum(-1); w = np.exp(-(d / 14.) ** 2) * (d < 42); s = w.sum(1); hh = np.where(s > 1e-6, (h * w).sum(1) / np.maximum(s, 1e-6), -99); n = (N[i] * w[..., None]).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); mv = -n * (np.clip(hh + gap, 0, 12) * (d[:, 0] < 40))[:, None]
        for _ in range(8): mv = .4 * mv + .6 * (A @ mv) / dg[:, None]
        V = V + mv
    return V


def neck():
    n = 40; out = []
    for z, r, f, tl in ((420, 92, 28, .42), (450, 95, 30, .42), (475, 97, 33, .40), (500, 100, 37, .32), (525, 103, 44, .2), (556, 104, 48, .1)):
        a = np.linspace(0, 2 * np.pi, n, endpoint=False); y = f + r * np.cos(a) * np.where(np.cos(a) > 0, 1.03, .88); out.append(np.stack([2 + r * np.sin(a) * 1.05, y, z + (130 - y) * tl], -1))
    P = np.stack([resample(np.array(out)[:, j], 14) for j in range(n)], 1); V, T = grid_mesh(P, cu=True); return V, orient(V, T, np.stack([0 * V[:, 0], 0 * V[:, 0] + 38, V[:, 2]], -1))


def tail():
    D, T = icosphere(3); c = np.array([2., -214., 178.]); r = 64 * (1 + .05 * D[:, 1]); return c + D * r[:, None], orient_all(c + D, T, c)


def disc(c, n, r, h):
    """a soft button"""
    D, T = icosphere(3); V = D * [r, r, h]; V[:, 2] = np.maximum(V[:, 2], -h * .4); n = np.asarray(n, float); n /= np.linalg.norm(n); a = np.cross([0, 0, 1.], n); a /= np.linalg.norm(a); b = np.cross(n, a)
    V = c + V[:, :1] * a + V[:, 1:2] * b + V[:, 2:] * n; return V, orient_all(V, T, c)


def tube(P, r, m=10, n=14):
    P = resample(P, n); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); u = np.cross(t, [0, 1., 0]); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(t, u); a = np.linspace(0, 2 * np.pi, m, endpoint=False)
    r = np.broadcast_to(r, (n,)); R = P[:, None] + (u[:, None] * np.cos(a)[None, :, None] + w[:, None] * np.sin(a)[None, :, None]) * r[:, None, None]; return close_ends(R)


def on_front(V, T, px, py):
    """the point and direction of a surface that the front drawing shows at a pixel"""
    p = FR.project(V); i, z, b = raster(p, T); t = i[int(py), int(px)]; w = b[int(py), int(px)]; n = normals(V, T)[T[t]]; return (V[T[t]] * w[:, None]).sum(0), (n * w[:, None]).sum(0)


# ---------------------------------------------------------------- small things
BUTTONS = [(517.6, 735, 13.2), (512.6, 834.6, 13.2), (507.2, 927.6, 12.8)]
CORDS = {'R': ([(456.6, 658.5), (459.4, 668), (460.4, 680), (460, 691), (457.6, 699)], (456, 703.5, 12.2, 7.6)),
         'L': ([(743.6, 658.5), (743.6, 668), (745.4, 680), (747.4, 692), (747.6, 701)], (746.6, 706.5, 11.2, 7.8))}
#        the hair on top: root, bend, tip on the front drawing, depth of root and tip, width
LOCKS = [((566, 284), (562, 272), (560, 262), 18, 6, 9), ((575, 284), (570, 268), (574, 249), 36, 30, 11), ((584, 285), (580, 270), (584, 255), 14, 2, 11), ((590, 288), (589, 265), (594.5, 240.5), 40, 34, 9),
         ((598, 286), (597, 268), (612, 252), 22, 8, 12), ((600, 290), (604, 262), (629, 246.5), 50, 62, 12), ((606, 288), (614, 261), (642, 252), 34, 40, 13), ((612, 290), (622, 268), (646, 263.5), 56, 72, 12), ((618, 288), (630, 274), (640, 268), 24, 14, 10), ((594, 290), (584, 272), (572, 262), 58, 78, 10), ((604, 292), (606, 274), (618, 262), 66, 88, 11)]


def button(coat, k):
    x, y, r = BUTTONS[k]; p, n = on_front(*coat, x, y); return disc(p + n * 1.6, n, r, 6.)


def cord(q, *under):
    line, (tx, ty, rx, ry) = CORDS[q]; P = []
    for i, (x, y) in enumerate(line):
        fr = [on_front(*m, x, y)[0][1] for m in under if raster(FR.project(m[0]), m[1])[0][int(y), int(x)] >= 0]; P.append((x, y, max(fr)))
    P = np.array(P); f = np.maximum(P[:, 2].max() + 3, P[0, 2] + 4); P = np.array([W(x, y, d if i == 0 else f) for i, (x, y, d) in enumerate(P)]); V, T = tube(P, 4.4); D, t = icosphere(2); f = P[-1][1] + 1.5; v = W(tx + D[:, 0] * rx, ty - D[:, 2] * ry, f + D[:, 1] * 6.5)
    return (V, T), (v, orient_all(v, t, v.mean(0)))


def tuft(head):
    """the drawn locks, and thinner ones behind them so the tuft is also full from above"""
    V, T = head[:2]; up = normals(V, T)[:, 2] > .3; q = cKDTree(V[up][:, :2]); top = lambda x, f: V[up][q.query([x, f], 5)[1], 2].mean(); rng = np.random.default_rng(4); out = []
    def lock(a, b, c, w):
        t = np.linspace(0, 1, 9)[:, None]; P = (1 - t) ** 2 * a + 2 * t * (1 - t) * (2 * b - (a + c) / 2) + t ** 2 * c; d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); u = np.cross(d, [0, 1., 0]); u /= np.linalg.norm(u, axis=1, keepdims=True); n = np.cross(d, u); r = w / 2 * (1 - t ** 1.7) ** .9 + .15; g = np.linspace(0, 2 * np.pi, 8, endpoint=False)
        out.append(close_ends(P[:, None] + (u[:, None] * np.cos(g)[None, :, None] + n[:, None] * np.sin(g)[None, :, None] * .8) * r[:, None]))
    for (x0, y0), (x1, y1), (x2, y2), f0, f2, w in LOCKS:
        r0 = W(x0, y0, f0); fs = np.arange(f0, -40, -2.); hs = np.array([top(r0[0], f) for f in fs]) - r0[2]; f = fs[np.argmax(hs > 3) if (hs > 3).any() else np.argmax(hs)]; b_ = W(x0, y0, f); b_[2] = min(b_[2], top(b_[0], f) - 3); lock(b_, W(x1, y1, (f + f2) / 2 + 2), W(x2, y2, f2), w)      # every lock starts under the skin
    for (x0, y0), (x1, y1), (x2, y2), f0, f2, w in LOCKS:
        a, c = W(x0, y0, f0), W(x2, y2, f2)
        for j in range(4):
            x, f = a[0] + rng.uniform(-6, 6), a[1] - 4 - 9 * j + rng.uniform(-5, 5); z = top(x, f); a_ = np.array([x, f, z - 5]); tip = np.array([c[0] + rng.uniform(-4, 4), f + (c[1] - a[1]) * .8 - 3 - 3 * j, min(z + (c[2] - a[2]) * rng.uniform(.55, .85), c[2] - 4 - 1.5 * j)]); m = (a_ + tip) / 2 + [0, -1.5, 5]; lock(a_, m, tip, w * rng.uniform(.5, .72))
    return merge(*out)


# ---------------------------------------------------------------- outlines to slide onto (complete shapes on the front drawing)
HAND_R = [(352, 800), (345, 835), (342, 860), (337, 885), (336, 908), (341, 932), (351, 949), (369, 960), (386, 962.5), (396, 956), (403.5, 946), (402, 934), (408, 926), (413, 910), (414, 890), (418, 860), (424, 820), (420, 800)]
LOWER = [(436, 1010), (433, 1025), (438, 1042), (448, 1058), (458, 1066), (440, 1066), (420, 1071), (405, 1080), (396, 1091), (390.5, 1104), (388.5, 1118), (393, 1131), (408, 1137), (440, 1138.5), (480, 1138), (510, 1134), (535, 1127), (555, 1119.5), (559, 1112), (560, 1095), (565, 1079), (575, 1067), (590, 1061.5), (605, 1060.5), (622, 1062), (636, 1069), (644, 1082), (647, 1097), (650, 1112), (660, 1120), (685, 1127), (715, 1135), (745, 1139), (780, 1139), (810, 1137), (812.5, 1115), (809, 1096), (802, 1081), (788, 1071), (768, 1066), (748, 1067), (760, 1055), (768, 1041), (772, 1026), (770, 1010)]
SLEEVE_R = SL_O + SL_I[::-1]
EAR_R = EAR_O + EAR_I[::-1]
mirror = lambda q: [(2 * MX - a, b) for a, b in q][::-1]
# the picture's right side is not an exact mirror
EAR_L = [(728, 319), (752, 330), (777, 350), (797, 372), (817, 396), (836, 422), (851, 448), (866, 478), (879, 508), (889, 540), (896, 572), (901, 606), (902.5, 640), (900.5, 668), (893, 685), (880, 691.5), (866, 690), (846, 682), (826, 668), (808, 648), (795, 625), (785, 600), (779, 575), (770, 548), (764, 518), (756, 488), (748, 458), (740, 430), (735, 404), (732, 378), (730, 350), (720, 328)]
SLEEVE_L = [(730, 662), (752, 664), (768, 676), (781, 694), (798, 720), (815, 752), (835, 787), (856, 820), (867, 834), (875, 847), (862, 858), (840, 870), (815, 881), (792, 890), (785, 868), (775, 838), (766, 806), (758, 777), (752, 748), (748, 730), (735, 722), (715, 716)]
HAND_L = [(782, 800), (780, 820), (786, 860), (791, 888), (794, 912), (800, 925), (806, 929), (803, 942), (809, 955), (819, 961), (834, 964), (848, 959), (858, 946), (866, 925), (868, 900), (865, 872), (860, 850), (856, 820), (848, 800)]
