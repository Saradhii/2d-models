"""Step 2: open the eyes and the mouth, add eyelids, eyeballs, teeth, tongue, and describe every expression.

An expression is a movement on the front drawing (dx, dy in pixels) plus a push forward. The skin then slides along the face,
so painted eyebrows, lashes and lips move with it."""
import numpy as np
from lib import *; from measure import *; import head as hd
from head import EYES, on_ball, wpt

LINE = 1.7                                                        # how far the lids stand off the eyeball
XC = 603.6                                                        # middle of the mouth


def contour_fn(loop):
    """top and bottom edge of an outline for every x"""
    l = np.asarray(loop); a, b = l[:, 0].argmin(), l[:, 0].argmax(); r = np.roll(l, -a, 0); k = (b - a) % len(l); p, q = r[:k + 1], np.concatenate([r[k:], r[:1]])[::-1]
    if p[:, 1].mean() > q[:, 1].mean(): p, q = q, p
    mk = lambda c: (lambda x, c=c[np.argsort(c[:, 0])]: np.interp(x, c[:, 0], c[:, 1]))
    return mk(p), mk(q), l[:, 0].min(), l[:, 0].max()


def open_face(V, T):
    p = FR.project(V); front = (V[:, 1] > 60) & (V[:, 2] > 560); f = np.zeros(len(T), bool)
    near = lambda x, y, r: front & (np.hypot(p[:, 0] - x, (p[:, 1] - y)) < r)
    m = near(505, 415, 62) | near(695, 415, 62) | near(XC, 540, 62); V, T = refine(V, T, m[T].all(1))
    p = FR.project(V); front = (V[:, 1] > 60) & (V[:, 2] > 560); m = front & (np.abs(p[:, 0] - XC) < 54) & (np.abs(p[:, 1] - 541) < 26); V, T = refine(V, T, m[T].all(1))
    info = {}
    for name, loop in [('eyeR', EYES['R']['loop']), ('eyeL', EYES['L']['loop']), ('mouth', smooth_loop(MOUTH, 260))]:
        p = FR.project(V); sd = sdf_image(loop, ss=4); d = np.where((V[:, 1] > 60) & (V[:, 2] > 560), -sample(sd, p[:, 0], p[:, 1]), 50.)
        V, T, _, _ = cut(V, T, d, snap=.33)
        L = [l for l in boundary_loops(T)]; c = loop.mean(0); L = min(L, key=lambda l: np.linalg.norm(FR.project(V[l])[:, :2].mean(0) - c))
        q = cKDTree(smooth_loop(loop, 3000)); tgt = q.data[q.query(FR.project(V[L])[:, :2])[1]]             # exactly on the drawn line
        if name != 'mouth': V[L] = on_ball(name[-1], tgt[:, 0], tgt[:, 1], LINE)
        else: V[L] = wpt(tgt[:, 0], tgt[:, 1], V[L][:, 1])
        info[name] = V[L].copy()
    out = {}
    for name, P0 in info.items():                                                                          # the points were renumbered by later cuts
        L = min(boundary_loops(T), key=lambda l: np.linalg.norm(V[l].mean(0) - P0.mean(0))); out[name] = L
    # relax the skin next to the openings so the lids are smooth
    b = np.zeros(len(V), bool); b[np.concatenate(list(out.values()))] = True; A = adjacency(T, len(V)); z = b.copy()
    for _ in range(4): z = z | (A @ z > 0)
    p = FR.project(V)
    for _ in range(6):
        s = smooth_mesh(V, T, 1, .5, 0.); k = z & ~b; V[k] = s[k]
        for q in 'RL':                                                                                     # but never inside the eyeball
            c = EYES[q]['c']; v = V - c; r = np.linalg.norm(v, axis=1); i = k & (r < hd.EYE_RAD + LINE); V[i] = c + v[i] / r[i, None] * (hd.EYE_RAD + LINE)
    return V, T, out


class Face:
    def __init__(self, V, T):
        V, T, L = open_face(V.copy(), T); self.loops = L; n0 = len(V)
        # depth of the face for every pixel, with the eyeballs filling their openings
        p = FR.project(V); idx, z, _ = raster(p, T); y, x = np.mgrid[:SIZE, :SIZE] + .5
        for q in 'RL':
            sd = sdf_image(EYES[q]['loop']); m = sd > -1.5; z[m] = on_ball(q, x[m], y[m], LINE)[:, 1]; m = (sd > -16) & ~m; z[m] = np.maximum(z[m], on_ball(q, x[m], y[m], LINE)[:, 1])
        m = sdf_image(smooth_loop(MOUTH, 260)) > -.8; ok = z > -1e6; ok &= ~m; i = edt(~ok, return_indices=True)[1]; z = z[i[0], i[1]]; zz = gaussian_filter(z, 2.0); w = gaussian_filter(m.astype(float), 2) > .02; z[w] = zz[w]; self.z = z
        P, F, parent, follow, part = [V], [T], [np.arange(n0)], [np.ones(n0)], [np.zeros(n0, int)]; n = n0
        def add(v, t, par, fol, k):
            nonlocal n
            P.append(v); F.append(np.asarray(t)); parent.append(np.broadcast_to(par, len(v)).copy()); follow.append(np.broadcast_to(np.asarray(fol, float), len(v)).copy()); part.append(np.full(len(v), k)); n += len(v)
        for q in 'RL':                                            # part 1: the edge of the lids, folded in behind the skin
            l = L['eye' + q]; c = EYES[q]['c']; e = V[l]; mid = e.mean(0); outw = e - mid; outw /= np.linalg.norm(outw, axis=1, keepdims=True); r = (e - c) / np.linalg.norm(e - c, axis=1, keepdims=True)
            a = c + (r + outw * .012) * (hd.EYE_RAD + .1); a = c + (a - c) / np.linalg.norm(a - c, axis=1, keepdims=True) * (hd.EYE_RAD + .25); b = c + (r + outw * .10); b = c + (b - c) / np.linalg.norm(b - c, axis=1, keepdims=True) * (hd.EYE_RAD - 2)
            m = len(l); i = np.arange(m); j = (i + 1) % m; t = np.concatenate([np.stack([l[j], l[i], n + i], -1), np.stack([l[j], n + i, n + j], -1), np.stack([n + j, n + i, n + m + i], -1), np.stack([n + j, n + m + i, n + m + j], -1)]); add(np.concatenate([a, b]), t, np.r_[l, l], 1., 1)
        l = L['mouth']; e = V[l]; m = len(l); c = e.mean(0); R = [];                                        # part 2: inside of the mouth
        for back, sx, sy, dz in ((3, 1., 1.02, 0), (10, 1.0, 1.25, -1), (24, 1.02, 2.0, -4), (44, .95, 2.6, -8), (62, .6, 1.8, -10)): R.append(c + (e - c) * [sx, 1., sy] + [0, -back, dz])
        v = np.concatenate(R + [(c + [0, -72, -12])[None]]); i = np.arange(m); j = (i + 1) % m; ap = n + len(R) * m; t = [np.stack([l[j], l[i], n + i], -1), np.stack([l[j], n + i, n + j], -1), np.stack([ap - m + j, ap - m + i, np.full(m, ap)], -1)]
        for k in range(len(R) - 1): a, b = n + k * m, n + (k + 1) * m; t += [np.stack([a + j, a + i, b + i], -1), np.stack([a + j, b + i, b + j], -1)]
        add(v, np.concatenate(t), np.r_[np.tile(l, len(R)), l[0]], np.r_[np.repeat([1., 1., 1., .9, .7], m), 0], 2)
        lip = lambda x: self.z[531, np.clip(np.asarray(x).astype(int), 0, SIZE - 1)]
        D, t = icosphere(4); u = np.sign(D) * np.abs(D) ** np.array([.55, 1, .62]); cx = XC - .4; X_ = cx + u[:, 0] * 24.6 * (1 - .05 * u[:, 2]); low = 545.3 - 3.2 * np.abs(u[:, 0]) ** 3.5 - .7 * np.exp(-(D[:, 0] / .05) ** 2); up = 519.
        v = wpt(X_, (low + up) / 2 - u[:, 2] * (low - up) / 2, float(self.z[546, int(cx)]) + 1.5 + D[:, 1] * 4.2 - .012 * (X_ - XC) ** 2 - .8 * np.exp(-((X_ - XC) / 1.2) ** 2) * (D[:, 1] > 0)); add(v, orient_all(v, t, v.mean(0)) + n, l[0], 0., 3)   # part 3: the two big front teeth
        D, t = icosphere(3); ty = 560.; tf = min(self.z[553, int(XC)], self.z[568, int(XC)] + 4) - 16; v = wpt(XC + D[:, 0] * 24, ty - D[:, 2] * 8 - 4 * np.maximum(-D[:, 1], 0) + 2.2 * np.exp(-(D[:, 0] / .22) ** 2) * (D[:, 2] > 0), tf - 22 + D[:, 1] * 22); add(v, orient_all(v, t, v.mean(0)) + n, l[0], 0., 4)   # part 4: tongue
        self.V, self.T = np.concatenate(P), np.concatenate(F); self.parent, self.follow, self.part, self.n0 = np.concatenate(parent), np.concatenate(follow), np.concatenate(part), n0
        self.p = FR.project(V); self.skin = V; self.mouth = contour_fn(smooth_loop(MOUTH, 400)); self.eye = {q: contour_fn(EYES[q]['loop']) for q in 'RL'}
        self.on = sstep(20, 90, V[:, 1]) * sstep(505, 540, V[:, 2])                                          # expressions fade out towards the back of the head

    def slide(self, dx, dy, df=0., thick=0., gap=0.):
        """move the skin on the drawing; it follows the shape of the face"""
        x, y = self.p[:, 0], self.p[:, 1]; dx, dy, df = (np.broadcast_to(np.asarray(q, float), x.shape) * self.on for q in (dx, dy, df)); s = lambda X, Y: sample(self.z, X, Y); mv = (np.abs(dx) + np.abs(dy) + np.abs(df)) > .02
        d = s(x + dx, y + dy) - s(x, y); lim = 1.25 * np.hypot(dx, dy); d = lim * np.tanh(d / np.maximum(lim, 1e-6))      # at the outline the face turns away: never jump in depth
        N = wpt(x + dx, y + dy, self.skin[:, 1] + np.where(mv, d, 0) + df + thick)
        for q in 'RL':                                            # the skin never sinks into an eyeball
            c = EYES[q]['c']; v = N - c; R = hd.EYE_RAD + LINE + gap; h = R * R - v[:, 0] ** 2 - v[:, 2] ** 2; k = mv & (h > 0) & (self.skin[:, 1] > c[1]); N[k, 1] = np.maximum(N[k, 1], c[1] + np.sqrt(h[k]))
        return np.where(mv[:, None], N - self.skin, 0)

    def spread(self, D, tongue=(0, 0, 0), teeth=(0, 0, 0), sink=0.):
        """skin movement -> movement of everything in the face"""
        o = D[self.parent] * self.follow[:, None]
        for q in 'RL':                                            # the inner edge of a lid keeps lying under the lid, on the eyeball
            c = EYES[q]['c']; k = np.nonzero((self.part == 1) & (np.linalg.norm(self.V - c, axis=1) < hd.EYE_RAD + 8))[0]; e0 = self.V[self.parent[k]] - c; e1 = e0 + D[self.parent[k]]; un = lambda a: a / np.linalg.norm(a, axis=1, keepdims=True); v = self.V[k] - c; r = np.linalg.norm(v, axis=1, keepdims=True); f = v / r - un(e0); h = len(k) // 2; f = np.concatenate([f[:h] * (1 - sink) + .6 * f[h:] * sink, f[h:]]); o[k] = c + un(un(e1) + f) * (r - 5 * sink) - self.V[k]          # shut: the edge folds in under the lid
        o[self.part == 3] = teeth; o[self.part == 4] = tongue; return o

    def lid(self, q, amount, low=.12, joy=False):
        """close one eye by `amount` (0..1). Returns the finished position, so half and full can both be exact"""
        u, l, x0, x1 = self.eye[q]; x, y = self.p[:, 0], self.p[:, 1]; xc = np.clip(x, x0 + 1.2, x1 - 1.2); yu, yl = u(xc), l(xc); mid = (x0 + x1) / 2; hw = (x1 - x0) / 2
        close = yl - low * (yl - yu)
        if joy: k = np.clip((xc - mid) / hw, -1, 1); flat = l(np.array([mid]))[0]; close = np.clip(flat - 12 - 21 * (1 - np.abs(k) ** 2.2), yu, yl)
        side = np.clip(np.abs(x - mid) / hw - 1, 0, None); fs = 1 - sstep(0, .60, side); lash = 15.
        t = np.clip(yu - y, 0, None); h = np.clip((t - lash) / 34., 0, 1); fu = (1 - h) ** 1.5; g = np.clip((y - yl) / (44. if joy else 26.), 0, 1); fl = (1 - g) ** 1.6; upper = y < (yu + yl) / 2
        pinch = .45 * np.minimum(t, lash) * sstep(.5, 1, amount)                                               # the drawn lashes become a neat dark line when the eye is shut
        dy = np.where(upper, (close + 2.4 - np.maximum(y, yu)) * fu * amount + pinch * fu, (close - .5 - np.minimum(y, yl)) * fl * amount) * fs; near = self.skin[:, 1] > 60; return self.slide(0, dy * near, thick=np.where(upper, .5 * (t < 40), 0) * fs * amount * near, gap=np.where(upper, 2.0, .1) * fs * amount)

    def shapes(self):
        """every expression by name"""
        x, y = self.p[:, 0], self.p[:, 1]; S = {}; g = lambda cx, cy, sx, sy: np.exp(-((x - cx) / sx) ** 2 - ((y - cy) / sy) ** 2); W_ = self.spread
        mu, ml, m0, m1 = self.mouth; xm = np.clip(x, m0 + .5, m1 - .5); um, lm = mu(xm), ml(xm); line = (um + lm) / 2; out = np.maximum(np.maximum(m0 - x, x - m1), 0)
        below = sstep(-1, 1, (y - line) / (.6 + .55 * out)); below = np.where((out <= 0), (y > line) * 1., below); a = np.clip((x - XC) / 40., -1.6, 1.6)
        for q in 'RL':
            full, half = self.lid(q, 1.), self.lid(q, .5); S['blink_' + q] = W_(full, sink=1.); S['blinkFix_' + q] = W_(half) - S['blink_' + q] / 2; full, half = self.lid(q, 1., joy=True), self.lid(q, .5, joy=True); S['joy_' + q] = W_(full, sink=1.); S['joyFix_' + q] = W_(half) - S['joy_' + q] / 2
            u, l, x0, x1 = self.eye[q]; xc = np.clip(x, x0, x1); yu, yl = u(xc), l(xc); mid = (x0 + x1) / 2; fs = 1 - sstep(.0, .6, np.clip(np.abs(x - mid) / ((x1 - x0) / 2) - 1, 0, None)); up = y < (yu + yl) / 2; arch = 1 - .35 * ((x - mid) / 36) ** 2
            S['wide_' + q] = W_(self.slide(0, np.where(up, -6.5 * arch * (1 - np.clip((yu - y) / 40, 0, 1)) ** 1.3, 2.2 * (1 - np.clip((y - yl) / 24, 0, 1)) ** 1.5) * fs))
            S['cheer_' + q] = W_(self.slide(0, np.where(up, 5.5 * (1 - np.clip((yu - y) / 40, 0, 1)) ** 1.4, -(yl - yu) * .36 * np.clip(1.1 - .45 * ((x - mid) / 38) ** 2, 0, 1) * (1 - np.clip((y - yl) / 44, 0, 1)) ** 1.5) * fs, 3. * g(mid, 470, 40, 18)))
            s = -1 if q == 'R' else 1; bx = 505 if q == 'R' else 696; inner = np.clip(.5 - s * (x - bx) / 70, 0, 1); b = np.exp(-np.abs((x - bx) / 54) ** 3 - np.abs((y - 322) / 34) ** 2.4) * sstep(3, 20, -sample(sdf_image(EYES[q]['loop']), x, y))
            S['browUp_' + q] = W_(self.slide(0, -15 * b, 1.5 * b)); S['browDown_' + q] = W_(self.slide(-s * 7 * b * inner, (32 * inner - 8 * (1 - inner)) * b, 2.5 * b * inner)); S['browSad_' + q] = W_(self.slide(-s * 4 * b * inner, (-15 * inner + 5 * (1 - inner)) * b, 1.5 * b * inner))
        free = np.min([sstep(4, 26, -sample(sdf_image(EYES[q]['loop']), x, y)) for q in 'RL'], 0)          # cheeks and brows leave the edges of the eyelids alone
        chin = np.exp(-np.abs((x - XC) / 92) ** 3); arc = np.clip(1 - np.abs(a) ** 2.0, 0, 1); k = sstep(0, 34, y - lm); drop = below * (arc * (1 - k) + .62 * chin * k) * (1 - .55 * sstep(40, 90, y - lm))
        corner = lambda dx, dy, r=26: (sum(s * dx * np.exp(-(((x - (XC + s * 40)) / r) ** 2 + ((y - 536.5) / r) ** 2)) for s in (-1, 1)), sum(dy * np.exp(-(((x - (XC + s * 40)) / r) ** 2 + ((y - 536.5) / r) ** 2)) for s in (-1, 1)))
        cx, cy = corner(-5, 7, 22); S['jawOpen'] = W_(self.slide(cx, cy + 33 * drop, -8 * drop), tongue=(0, -9, -20))
        cx, cy = corner(13, -11, 34); ch = (g(XC - 108, 492, 46, 34) + g(XC + 108, 492, 46, 34)) * free; S['smile'] = W_(self.slide(cx, cy - 9 * ch + 2.5 * below * arc * chin, 7 * ch))
        cx, cy = corner(-2, 11, 30); S['frown'] = W_(self.slide(cx, cy - 4.0 * arc * g(XC, 541, 40, 16), 2 * below * arc * chin), teeth=(0, -5, 4))
        cx, cy = corner(-19, 2, 30); S['pucker'] = W_(self.slide(cx, cy + (13 * below + (533.2 - um) * (1 - below) * np.clip(1 - (um - y) / 22, 0, 1)) * arc * g(XC, 540, 46, 30), 9 * g(XC, 540, 40, 26)), tongue=(0, 0, -5))
        d = (um - lm) * (y > line) * (out <= 0) * np.clip(1 - (y - lm) / 46, 0, 1) ** 1.4; S['mouthClose'] = W_(self.slide(0, d + .5 * (d < 0), -1.5 * (d < -.3)), tongue=(0, -6, 0), teeth=(0, -8, 3))
        S['lipUp'] = W_(self.slide(0, -6 * (1 - below) * g(XC, 528, 44, 17), 2 * g(XC, 520, 44, 18)))
        S['noseUp'] = W_(self.slide(0, -5.5 * g(XC, 488, 44, 24) - 2.5 * (g(XC - 44, 505, 30, 20) + g(XC + 44, 505, 30, 20)), 3 * g(XC, 488, 30, 20)))
        pf = (g(XC - 120, 520, 62, 46) + g(XC + 120, 520, 62, 46)) * free; S['cheekPuff'] = W_(self.slide(np.sign(x - XC) * 11 * pf, 0, 13 * pf))
        return S


def eyeball(q, rings=22, m=40):
    """rings around the middle of the iris, so the pupil can grow and shrink. Also returns the angle from the middle and the direction, for painting"""
    c = EYES[q]['c']; ax = on_ball(q, *EYES[q]['px']) - c; ax /= np.linalg.norm(ax); rt = np.cross(ax, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, ax)
    ir = np.arcsin(IRIS_PX / hd.EYE_RAD); pu = np.arcsin(21. / hd.EYE_RAD); th = np.r_[np.linspace(0, pu, 5)[1:], np.linspace(pu, ir, 5)[1:], np.linspace(ir, np.radians(112), rings - 8)[1:]]
    a = np.linspace(0, 2 * np.pi, m, endpoint=False); d = lambda t, a: np.cos(t)[..., None] * ax + np.sin(t)[..., None] * (np.cos(a)[..., None] * rt + np.sin(a)[..., None] * up)
    G = c + hd.EYE_RAD * d(np.repeat(th[:, None], m, 1), np.repeat(a[None], len(th), 0)); V, T = grid_mesh(G, cu=True); n = len(V); V = np.concatenate([V, (c + ax * hd.EYE_RAD)[None]]); i = np.arange(m); T = np.concatenate([orient_all(V, T, c), orient_all(V, np.stack([np.full(m, n), i, (i + 1) % m], -1), c)])
    t_, a_ = np.r_[np.repeat(th, m), 0], np.r_[np.tile(a, len(th)), 0]
    big = np.interp(t_, [0, pu, ir, 3.], [0, pu * 1.20, ir * 1.02, 3.]); small = np.interp(t_, [0, pu, ir, 3.], [0, pu * .62, ir, 3.]); mk = lambda t: c + hd.EYE_RAD * d(t, a_) - V
    return dict(V=V, T=T, th=t_, a=a_, c=c, ax=ax, rt=rt, up=up, shapes={'pupilBig': mk(big), 'pupilSmall': mk(small)})


def glint(q, cx, cy, rx, ry, turn=0.):
    """a painted light spot. It belongs to the head, so it stays still when he looks around"""
    a = np.linspace(0, 2 * np.pi, 20, endpoint=False); t = np.radians(turn); x, y = rx * np.cos(a), ry * np.sin(a); X, Y = cx + x * np.cos(t) - y * np.sin(t), cy + x * np.sin(t) + y * np.cos(t); V = np.concatenate([on_ball(q, X, Y, .55), on_ball(q, np.array([cx]), np.array([cy]), .75)]); i = np.arange(20); T = np.stack([np.full(20, 20), i, (i + 1) % 20], -1); return V, orient_all(V, T, EYES[q]['c'])


GLINTS = [('R', 506.2, 408.3, 6.3, 5.9, -35), ('L', 671.4, 409., 2.4, 2.6, 0), ('L', 696.2, 408.2, 3.1, 2.3, 35)]
