"""Step 4: lay the three drawings onto the shape and save one picture (without the painted light) for all parts."""
import numpy as np, cv2, pickle, sys, time
from lib import *; from measure import *; from bake import *; import skin as sk, paint
from skin import *

TEX = 3072; t0 = time.time(); say = lambda *a: print(f'[{time.time() - t0:5.0f}s]', *a, flush=True)


HOOD_IN = [(436, 612), (450, 602), (480, 606), (497, 612), (501, 630), (512, 652), (522, 672), (526, 684), (515, 671), (500, 658), (480, 646), (455, 635), (440, 624)]


def fur_detail(pic, at=(345, 560, 470, 570)):
    """clean fur from the back of the head, as light and dark around its own average, to cover places no drawing shows"""
    c = pic[at[0]:at[1], at[2]:at[3]]; s = lambda a: np.stack([gaussian_filter(a[..., j], 10, mode='reflect') for j in range(3)], -1); return np.log(np.clip(c / s(c), .35, 2.2))


def hairy(det, Q, N, ahead=False):
    """fur for hidden places: small patches from random places of the clean fur, softly mixed, so nothing repeats"""
    n = np.abs(N); a = np.where((n[:, 0] > n[:, 1])[:, None], Q[:, [1, 2]], Q[:, [0, 2]]); top = n[:, 2] > np.maximum(n[:, 0], n[:, 1]) * 1.2; a = np.where(top[:, None], Q[:, [0, 1]], a); x, y = a[:, 0], np.where(top & ahead, a[:, 1], -a[:, 1]); H, W_ = det.shape[:2]; R_ = min(H, W_) * .36; out, w2 = np.zeros((len(Q), 3)), np.zeros(len(Q))
    gx, gy = np.floor(x / R_), np.floor(y / R_); rnd = lambda i, j, s: np.mod(np.sin(i * 127.1 + j * 311.7 + s) * 43758.5453, 1)
    for di in (0, 1):
        for dj in (0, 1):
            i, j = gx + di, gy + dj; lx, ly = x - i * R_, y - j * R_; w = np.cos(np.pi / 2 * np.clip(lx / R_, -1, 1)) ** 2 * np.cos(np.pi / 2 * np.clip(ly / R_, -1, 1)) ** 2; px, py = R_ + rnd(i, j, 1.) * (W_ - 1 - 2 * R_) + lx, R_ + rnd(i, j, 7.) * (H - 1 - 2 * R_) + ly
            out += w[:, None] * np.stack([sample(det[..., k], px, py) for k in range(3)], -1); w2 += w * w
    return np.exp(out / np.sqrt(np.maximum(w2, .05))[:, None])


def mirrored(k): return k[:-1] + 'R' if k[-1] == 'L' and k[:-1] in ('ear', 'sl', 'hand') else k


def run(view_debug=False):
    P, X, F = sk.shapes(); D, L, ID = sk.part_labels(P, X, F); say('labels')
    E = {v: picture(REF + f'even_light_{v}.png') for v in D}; sp = paint.skin_picture(D['front']); Df = D['front'].copy(); a_ = sp[262:300, 562:636]; m_ = np.stack([gaussian_filter(sp[..., j], 9)[262:300, 562:636] for j in range(3)], -1); f_ = sstep(.92, .55, a_.mean(-1, keepdims=True) / m_.mean(-1, keepdims=True)); sp[262:300, 562:636] = a_ * (1 - f_) + m_ * .93 * f_          # the deep shadow under the tuft would look like a hole from above
    Df[..., :3] = sp; LD = {v: lin((Df if v == 'front' else D[v])[..., :3]) for v in D}
    mesh = {k: ((F['V'], F['T'][F['part'][F['T']].max(1) <= 1]) if k == 'head' else m) for k, m in P.items()}; NR = {k: normals(F['V'] if k == 'head' else P[k][0], F['T'] if k == 'head' else P[k][1]) for k in P}
    outer = {k: (T[~sk.lining(k, X, T)] if k == 'coat' else T[X[k][T].mean(1) < .5] if k in X else T) for k, (V, T) in mesh.items()}
    # ---- side and back: lay the drawn part over ours
    W = {}; amodal = lambda V, T, cam: raster(cam.project(V), T)[0] >= 0
    MARK = {'head': [(FR and None, None)]}
    for k, d in SIDE_OF.items():
        V, T = mesh[k][0], outer[k]
        if k == 'body': T = T[(V[T].mean(1)[:, 0] < 20)]
        ours = amodal(V, T, CAMS['side']); drawn = mask_of(SIDE[d]); y = np.arange(SIZE)[:, None]
        if k == 'body': ours = ours & (y > 1012); drawn = drawn & (y > 1012)
        if k == 'hand': ours = ours & (y > 862); drawn = drawn & (y > 862)
        marks = []
        if k == 'head':
            e = CAMS['side'].project(hd_eye('R')); marks = [(e[:2], (757, 408)), (CAMS['side'].project(FR.lift(600, 492, 285))[:2], (893, 484)), (CAMS['side'].project(FR.lift(565, 537, 235))[:2], (862, 532)), (CAMS['side'].project(FR.lift(505, 322, 170))[:2], (757, 320))]
        W['side', k] = warp(ours, drawn, marks, rounds=0 if k[:4] == 'hand' else 25)
    for k in ('earR', 'earL', 'head', 'hood', 'coat', 'slL', 'slR', 'handL', 'handR', 'tail', 'body'):
        V, T = mesh[k][0], outer[k]; ours = amodal(V, T, CAMS['back']); drawn = mask_of(BACK[k]); y = np.arange(SIZE)[:, None]
        if k == 'body': ours = ours & (y > 1012); drawn = drawn & (y > 1012)
        if k[:4] == 'hand': ours = ours & (y > 880); drawn = drawn & (y > 880)
        W['back', k] = warp(ours, drawn, rounds=0 if k[:4] == 'hand' else 25)
    say('warps')
    # ---- part pictures, continued beyond their edges
    EX = {}
    for k in P: own = L['front'] == ID[k]; EX['front', k] = extended(np.dstack([LD['front'], D['front'][..., 3]]), own, shrink=.6 if k in ('cordR', 'cordL', 'toggleR', 'toggleL', 'tuft') else 2.4 if k in ('body', 'sweater', 'neck') else 5. if k in ('head', 'earR', 'earL', 'handR', 'handL') else 8. if k[:2] == 'sl' else 1.0)
    noeye = sdf_image(smooth_loop([(700, 400), (712, 352), (745, 322), (785, 325), (805, 380), (815, 440), (770, 458), (720, 446)], 200)) < 0
    def clean(v, *ks):
        """cloth next to fur: leave out the rim where both are mixed"""
        q = cv2.cvtColor(D[v][..., :3].astype(np.float32), cv2.COLOR_RGB2LAB); return (edt(~np.isin(L[v], [ID[v][k] for k in ks])) > 9) | ((q[..., 2] > 38) & (q[..., 1] < 14))

    for k, d in SIDE_OF.items():
        own = (L['side'] == ID['side'][d]) | ((L['side'] == ID['side']['hood2']) if k == 'hood' else False); own = own & noeye if k == 'head' else own & clean('side', 'hand', 'tail') if k in ('coat', 'slR') else own; EX['side', k] = extended(np.dstack([LD['side'], D['side'][..., 3]]), own, shrink={'head': 13, 'earR': 9, 'handR': 7, 'body': 6, 'tail': 1.6}.get(k, 1.8))
    for k in ('earR', 'earL', 'head', 'hood', 'coat', 'slL', 'slR', 'handL', 'handR', 'tail', 'body'):
        own = L['back'] == ID['back'][k]; own = own & clean('back', 'handR', 'handL', 'tail') if k in ('coat', 'slR', 'slL') else own
        pic = bridge(LD['back'], 598, 15, 290, 585, 24) if k == 'head' else LD['back']          # the dark line down the middle is a drawing mistake
        EX['back', k] = extended(np.dstack([pic, D['back'][..., 3]]), own, shrink=6 if k in FUR and k != 'tail' else 1.8)
    lab = cv2.cvtColor(D['front'][..., :3].astype(np.float32), cv2.COLOR_RGB2LAB); yel = (lab[..., 2] > 34) & (lab[..., 0] > 46); own = L['front'] == ID['hood']; fr4 = np.dstack([LD['front'], D['front'][..., 3]])
    furry = edt(~np.isin(L['front'], [ID['earR'], ID['earL'], ID['head'], ID['neck']])) < 7; furry &= (lab[..., 1] > 8) & (lab[..., 2] < 40); navy = (edt(L['front'] != ID['sweater']) < 9) & (lab[..., 2] < 26); own = own & ~furry; pin = mask_of(HOOD_IN) | mask_of([(1204 - a, b_) for a, b_ in HOOD_IN]); EX['front', 'hood'] = extended(fr4, own & ~pin & ~navy & (lab[..., 2] > 4), shrink=1.6); EX['front', 'hood:in'] = extended(fr4, own & pin & ~yel & (lab[..., 2] > -3), shrink=1.5)
    mo = sdf_image(smooth_loop(MOUTH, 260)); EX['front', 'teeth'] = extended(np.dstack([lin(D['front'][..., :3]), D['front'][..., 3]]), (mo > .6) & (lab[..., 0] > 66), shrink=.8)
    say('part pictures')

    def look(v, k, Q, N, sm=None, inner=False):
        """what one drawing says about points of a part: colour, how sure, seen direction"""
        mir = v == 'side2'
        if mir: Q, N, v, k = Q * MIR + MOFF, N * MIR, 'side', mirrored(k)
        if (v, k) not in EX: return None
        cam = CAMS[v]; p = cam.project(Q); x, y = p[:, 0], p[:, 1]
        if (v, k) in W: x, y = W[v, k](x, y)
        key = (v, k + ':in') if inner and (v, k + ':in') in EX else (v, k); im, e = EX[key]; im = im if sm is None else sm[key]; c = np.stack([sample(im[..., j], x - .5, y - .5) for j in range(3)], -1); ed = sample(e, x - .5, y - .5)
        to = cam.eye() - Q; to /= np.linalg.norm(to, axis=1, keepdims=True); return c, (N * to).sum(1), ed, view_dir(v, N), p

    # ---- how the painted light works: drawn colour / evenly lit colour against the direction
    det = fur_detail(LD['back']); det2 = fur_detail(LD['front'], (300, 372, 562, 642)); LG = {}
    for name, ks in (('fur', FUR), ('cloth', CLOTH)):
        ns, rs = [], []
        for v in ('front', 'side', 'back'):
            ld, le = LD[v], lin(E[v][..., :3])
            for k in ks:
                if (v, k) not in EX: continue
                V, T = mesh[k]; T = outer[k]; i, z, b = raster(CAMS[v].project(V), T); own = (EX[v, k][1] == 0) & (i >= 0)
                yy, xx = np.nonzero(i[::3, ::3] >= 0); yy, xx = yy * 3, xx * 3; t = T[i[yy, xx]]; w = b[yy, xx]; Q = (V[t] * w[..., None]).sum(1); N = (NR[k][t] * w[..., None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True); p = CAMS[v].project(Q); x, y = p[:, 0], p[:, 1]
                if (v, k) in W: x, y = W[v, k](x, y)
                ok = sample(EX[v, k][1], x, y) < .5; xi, yi = np.clip(x[ok].astype(int), 0, 1199), np.clip(y[ok].astype(int), 0, 1199)
                bl = lambda a: a
                a, c = ld[yi, xi], le[yi, xi]; g = (c.min(1) > .01) & (a.min(1) > .004); ns.append(view_dir(v, N[ok])[g]); rs.append((a / c)[g])
        n, r = np.concatenate(ns), np.concatenate(rs); LG[name] = Light().fit(n, r); q = LG[name](n); say(name, 'light: spread before', np.log(r).std(0).round(3), 'after', (np.log(r) - np.log(q)).std(0).round(3), 'left / right / up / down / towards', [LG[name](np.array([d]))[0].round(2).tolist() for d in ((-1., 0, 0), (1., 0, 0), (0, 1., 0), (0, -1., 0), (0, 0, 1.))])
    c_ = LG['cloth'].c; LG['cloth'].c = c_.mean(1, keepdims=True) + (c_ - c_.mean(1, keepdims=True)) * .6                       # yellow stays yellow, also where another drawing helps out
    top = max(LG[k](icosphere(3)[0]).max() for k in LG); say('brightest', top)
    yy, xx = np.mgrid[:SIZE, :SIZE]; rr = np.hypot((xx - 597.5) / 66.5, (yy - 984) / 69.); dark, pale = (np.median(LD['back'][(rr > a) & (rr < b_)], 0) for a, b_ in ((0, .3), (.82, .93))); PUFF = dark / pale; say('tail: middle against edge', PUFF.round(2)); puff = lambda cs: PUFF + (1 - PUFF) * ((1 - np.clip(cs, 0, 1)) ** 1.1)[:, None]
    lite = lambda k: LG['cloth' if k in CLOTH or k[:3] in ('but', 'cor', 'tog') or k == 'sweater' else 'fur']

    # ---- unwrap (slow, so it is kept until the shape changes)
    G = sk.groups(P, X, F); src = lambda k: F['V'] if k == 'head' else P[k][0]; f = 'work/rabbit/uv.pkl'
    if os.path.exists(f) and os.path.getmtime(f) > max(os.path.getmtime('work/rabbit/shapes.pkl'), os.path.getmtime('characters/rabbit/skin.py')): VV, NN, UV, TT, PT, OL = pickle.load(open(f, 'rb'))
    else:
        at = xatlas.Atlas(); GV = []
        for k, _, T, s in G: u, inv = np.unique(T, return_inverse=True); GV.append(u); at.add_mesh((src(k)[u] * s).astype(np.float32), inv.reshape(-1, 3).astype(np.uint32), NR[k][u].astype(np.float32))
        c = xatlas.ChartOptions(); c.max_cost = 3.0; c.normal_deviation_weight = 1.0; c.max_iterations = 2; c.normal_seam_weight = 1.; best = None
        pk = xatlas.PackOptions(); pk.padding = 5; pk.resolution = TEX; pk.bilinear = True; lo, hi = 1.38, 1.62
        for _ in range(4):
            s = (lo + hi) / 2 if best else lo; pk.texels_per_unit = s; at.generate(c, pk); fits = at.atlas_count == 1; say('unwrap', round(s, 3), 'pages', at.atlas_count, 'pieces', at.chart_count, f'{at.utilization:.2f}')
            if fits: lo = best = s; keep = [at[g] for g in range(len(G))]; size = (at.width, at.height)
            elif not best: lo -= .08
            else: hi = s
        say('picture points per drawing point', round(best, 2), size); VV, NN, UV, TT, PT, OL = [], [], [], [], [], []; off = 0
        for g, (k, kind, T, s) in enumerate(G):
            vm, ix, uv = keep[g]; old = GV[g][vm]; VV.append(src(k)[old]); NN.append(NR[k][old]); UV.append(uv * size if uv.max() <= 1.001 else uv); TT.append(ix.astype(int) + off); PT.append(np.full(len(old), g)); OL.append(old); off += len(old)
        VV, NN, UV, TT, PT, OL = map(np.concatenate, (VV, NN, UV, TT, PT, OL)); pickle.dump((VV, NN, UV, TT, PT, OL), open(f, 'wb'))
    say('points', len(VV), 'triangles', len(TT))

    # ---- which place of the shape is under each picture point
    i, _, b = raster(np.c_[UV, np.zeros(len(UV))], TT, TEX, TEX); ok = i >= 0; t = TT[i[ok]]; w = b[ok][..., None]; Q = (VV[t] * w).sum(1); N = (NN[t] * w).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True); g = PT[t[:, 0]]; col = np.zeros((len(Q), 3)); say('picture points used', len(Q), f'{ok.mean():.2f}')
    depth = {}
    SM = {key: np.stack([gaussian_filter(im[..., j], 5) for j in range(3)], -1) for key, (im, e) in EX.items()}

    def opinions(k, Q, N, sm=None, inner=False):
        """all four views of these points with the painted light taken out"""
        out = {}; V, T = mesh[k]
        for v in ('front', 'side', 'side2', 'back'):
            r = look(v, k, Q, N, sm, inner)
            if inner and v != 'front': continue
            if r is None: continue
            c, cs, ed, n, p = r
            if v in ('side', 'side2') and mirrored(k) != k and v == 'side': continue
            if v == 'side2' and k in ('earR', 'slR', 'handR'): continue
            if (v, k) not in depth:
                V_ = V * MIR + MOFF if v == 'side2' else V; depth[v, k] = raster(CAMS['side' if v == 'side2' else v].project(V_), T)[1]
            z = depth[v, k]; xi, yi = np.clip(p[:, 0].astype(int), 1, 1198), np.clip(p[:, 1].astype(int), 1, 1198); zz = np.min([z[yi + a, xi + b_] for a in (-1, 0, 1) for b_ in (-1, 0, 1)], 0); zz = np.where(zz < -1e6, z[yi, xi], zz); zz = np.where(zz < -1e6, p[:, 2], zz); vis = p[:, 2] > zz - 5
            lo_, hi_ = (.35, .65) if k == 'head' and v in ('side', 'side2') else {'front': (.20, .48) if k == 'head' else (.60, .82) if k[:3] == 'han' else (.38, .62) if k[:3] == 'ear' else (.30, .55) if k in ('slL', 'slR', 'coat') else (.18, .38), 'side': (.18, .5), 'side2': (.18, .5), 'back': (.08, .25) if k == 'hood' else (.2, .5)}[v]; far = {'front': (3, 9), 'side': (2, 8), 'side2': (2, 8), 'back': (2, 8)}[v]
            if v == 'front' and k in ('tuft', 'cordR', 'cordL', 'toggleR', 'toggleL', 'button0', 'button1', 'button2'): lo_, hi_ = .0, .12
            cf = sstep(lo_, hi_, cs) * (1 - sstep(*far, ed)) * vis
            out[v] = (c / lite(k)(n) / (puff(cs) if k == 'tail' else 1.), cf, cs)
        return out

    WHY = np.zeros((len(Q), 3))
    for k in P:
        gs = [j for j, gg in enumerate(G) if gg[0] == k]; V = src(k); n0 = len(V); m = np.isin(g, gs)
        # smooth agreement between the drawings, worked out on the points of the shape
        T = np.concatenate([G[j][2] for j in gs]); lab_in = X[k] > (.605 if k == 'hood' else .52) if k in X else np.zeros(n0, bool); O = opinions(k, V, NR[k], SM)
        if lab_in.any(): O2 = opinions(k, V, NR[k], SM, True); O = {v: tuple(np.where(lab_in[:, None] if a.ndim > 1 else lab_in, O2[v][i] if v in O2 else (0 if i == 1 else a), a) for i, a in enumerate(O[v])) for v in O}
        A = adjacency(T, n0).astype(float); dg = np.asarray(A.sum(1)).ravel(); lap = sparse.diags(dg) - A; lg = lambda a: np.log(np.clip(a, .002, None)); off_ = {}
        base, bw = np.zeros((n0, 3)), np.zeros(n0)
        for v in ('front', 'side', 'side2', 'back'):
            if v not in O: continue
            c, cf, cs = O[v]; ov = np.minimum(cf, bw); lone = dg == 0
            if v == 'front' or ov.max() < .2: d_ = np.zeros((n0, 3))
            else:
                obs = np.clip(lg(base) - lg(c), -.35, .35); S_ = (lap + sparse.diags(ov * 3 + .06 + lone * 1.)).tocsc(); f_ = factorized(S_); d_ = np.stack([f_(ov * 3 * obs[:, j]) for j in range(3)], -1)
            off_[v] = d_; c = np.exp(lg(c) + d_); wn = cf * (1 - bw) if v != 'front' else cf; tot = bw + wn; base = np.where(tot[:, None] > 1e-6, (base * bw[:, None] + c * wn[:, None]) / np.maximum(tot, 1e-6)[:, None], base); bw = np.minimum(tot, 1)
        have = bw > .4; S_ = (lap + sparse.diags(have * 2. + 1e-5)).tocsc(); f_ = factorized(S_)
        if have.any(): mean = lg(base[have]).mean(0); hid = np.exp(np.stack([f_(have * 2. * lg(base)[:, j] + 1e-5 * mean[j]) for j in range(3)], -1))
        else: hid = np.full((n0, 3), .2)
        # final colours
        tt = t[m]; ww = w[m]; oldt = OL[tt]; inn = np.isin(g[m], [j for j in gs if G[j][1] == 'in']) & (k in X); O = opinions(k, Q[m], N[m])
        if inn.any(): O2 = opinions(k, Q[m], N[m], None, True); O = {v: tuple(np.where(inn[:, None] if a.ndim > 1 else inn, O2[v][i] if v in O2 else (0 if i == 1 else a), a) for i, a in enumerate(O[v])) for v in O}
        acc, aw = np.zeros((m.sum(), 3)), np.zeros(m.sum())
        side_w = {}; why = np.zeros((m.sum(), 3))
        for v in O:
            c, cf, cs = O[v]; c = c * np.exp((off_[v][oldt] * ww).sum(1)); side_w[v] = (c, cf if v == 'front' else cf * np.clip(cs, 0, 1) ** 2)
        for v in O: why[:, {'front': 0, 'side': 1, 'side2': 1, 'back': 2}[v]] += O[v][1]
        WHY[m] = why
        if 'front' in side_w: c, a = side_w.pop('front'); acc += c * a[:, None]; aw += a
        if side_w:
            s_ = sum(a for _, a in side_w.values()); cc = sum(c * a[:, None] for c, a in side_w.values()) / np.maximum(s_, 1e-6)[:, None]; a = np.clip(s_ * 2.5, 0, 1) * (1 - aw); acc += cc * a[:, None]; aw += a
        h_ = (hid[oldt] * ww).sum(1)
        if k in FUR and k != 'tuft':
            d_ = hairy(det, Q[m], N[m])
            if k == 'head': u_ = sstep(-70, 0, Q[m][:, 1])[:, None]; d_ = d_ * (1 - u_) + hairy(det2, Q[m], N[m], True) * u_
            h_ = h_ * d_ ** .85
        if k in ('slR', 'slL', 'coat') and inn.any(): edge_ = np.unique(P[k][1][(X[k][P[k][1]].min(1) < .55) & (X[k][P[k][1]].max(1) > .9)]); sh_ = ((sstep(.55, .72, (X[k][oldt][..., None] * ww).sum(1))[:, 0] if k != 'coat' else sstep(8, 18, cKDTree(V[edge_]).query(Q[m])[0])) * inn)[:, None]; h_ = h_ * (1 - sh_ + sh_ * (np.array([.42, .27, .12]) if k != 'coat' else np.array([.62, .50, .36]))); acc = acc * (1 - inn[:, None]); aw = aw * ~inn
        if k == 'head': rim = ((F['part'][oldt] * (F['part'][oldt] == 1))[..., None] * ww).sum(1); acc = acc * (1 - .72 * sstep(.1, .8, rim)); h_ = h_ * (1 - .72 * sstep(.1, .8, rim))
        if k == 'hood': seen_ = inn & (aw > .9); c0 = np.median(acc[seen_] / aw[seen_, None], 0); h_ = np.where(inn[:, None], c0, h_); acc = np.where(inn[:, None], np.minimum(acc, c0 * 1.25 * aw[:, None]), acc)          # one plain lining where no drawing shows it
        if k == 'sweater': top_ = have & (V[:, 2] > 425) & (V[:, 1] > 90) & (lg(base).mean(1) < np.median(lg(base)[have].mean(1))); c0 = np.median(base[top_], 0); u_ = (sstep(415, 432, Q[m][:, 2]) * sstep(130, 90, Q[m][:, 1]))[:, None]; h_ = h_ * (1 - u_) + c0 * u_          # the collar is blue all round
        out_ = acc + h_ * (1 - aw)[:, None]
        if k in ('coat', 'hood', 'slR', 'slL'): b_ = out_[:, 2] / np.maximum(out_[:, 0], 1e-4); y_ = (b_ < .55) & ~inn; out_[:, 1] = np.where(y_, np.minimum(out_[:, 1], out_[:, 0] * (.60 + .72 * b_)), out_[:, 1])          # yellow never turns green
        col[m] = out_; say(k, 'seen', f'{(aw > .5).mean():.2f}', 'change between drawings', {v: np.abs(d).max().round(2) for v, d in off_.items()})
    # ---- inside the mouth
    for kind, f in (('teeth', None), ('mouth', (.075, .0085, .0085)), ('tongue', (.62, .16, .15))):
        m = g == [j for j, gg in enumerate(G) if gg[1] == kind][0]; p = FR.project(Q[m])
        if f is None: im = EX['front', 'teeth'][0]; c = np.stack([sample(im[..., j], p[:, 0] - .5, p[:, 1] - .5) for j in range(3)], -1)
        else: dp = np.clip((Q[m][:, 1].max() - Q[m][:, 1]) / 60, 0, 1)[:, None]; c = np.array(f) * (1.15 - .75 * dp if kind == 'mouth' else 1.05 - .5 * dp)
        col[m] = c / np.clip(LG['fur'](view_dir('front', N[m])), .55, None)
    return dict(V=VV, N=NN, UV=UV, T=TT, group=PT, old=OL, G=[(a, b, d) for a, b, _, d in G], ok=ok, col=col, Q=Q, Nq=N, g=g, light={k: v.c for k, v in LG.items()}, puff=PUFF, F=F, P=P, X=X, why=WHY)


def hd_eye(q):
    from head import EYES; return EYES[q]['c']


if __name__ == '__main__':
    R = run(); pickle.dump(R, open('work/rabbit/colour.pkl', 'wb')); say('saved')
