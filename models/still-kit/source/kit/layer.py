"""kit.sh <character> layer : for every point, which pixel of each drawing it covers when seen from there -> work/<character>/coat.pkl gets .draw, .draw_eye, .sheet
Seen from a drawn direction the model shows the drawing's own pixels; turning away it fades to the paint. draw[part][view] = x, y (pixels), shown (0-1), hold (how far it may turn)"""
import pickle, sys
import coat; from coat import *
FACE_PARTS = ('nose', 'mouth', 'tongue')
NEAR, FAR = 5., 44.                                               # degrees after which it is gone: hold 0 and hold 1


def eye_mesh(c, q, e):
    b = ey.eyeball(c.C['front'], e); L = [(b['V'], b['T'])] + [ey.glint(c.C['front'], e, *g) for g in e['glints']]; n = np.cumsum([0] + [len(v) for v, _ in L]); return np.concatenate([v for v, _ in L]), np.concatenate([t + k for (_, t), k in zip(L, n)])


def fade(hold, off):
    r = NEAR + (FAR - NEAR) * hold; return 1 - sstep(r * .25, r, np.maximum(off - .6, 0))


def layer(c):
    c.ID["eyes_"] = len([k for k in c.names if k != "locks"]) + 1; c.draw = {k: {} for k in c.names}; c.draw_eye = {q: {} for q in c.EY}; c.sheet = {}; fid = [c.ID[k] for k in c.furs]; D = {v: picture(REF + v + '.png') for v in ('front', 'side', 'back')}; adj = {k: adjacency(c.M[k][1], len(c.M[k][0])) for k in c.names}
    for v, d in D.items(): c.sheet[v] = np.clip(srgb(extended(np.dstack([lin(d[..., :3]), d[..., 3]]), d[..., 3] > .5, shrink=1.0)[0]), 0, 1).astype(np.float32)
    for v in VIEWS:
        w = 'side' if v == 'side2' else v; cam = c.C[w]; place = lambda P: flat(cam, P * MIR + [2 * S.MX, 0, 0] if v == 'side2' else P); L = c.L[w]; X = []
        for k in c.names: P = c.M[k][0] + (c.move[k][v] if v != 'front' else 0); X.append((k, place(P), c.M[k][1], np.isin(L, fid) if k == 'locks' else L == c.ID[k]))
        for q, e in c.EY.items(): ev, et = eye_mesh(c, q, e); X.append(('eye' + q, place(ev + (c.move_eye[q][v] if v != 'front' else 0)), et, L == c.ID["eyes_"]))
        P = np.concatenate([x[1] for x in X]); off = np.cumsum([0] + [len(x[1]) for x in X]); T = np.concatenate([x[2] + o for x, o in zip(X, off)]); p2 = P.copy(); p2[:, :2] *= 3; i, z, _ = raster(p2, T, SIZE * 3, SIZE * 3); seen = np.zeros(len(P), bool); seen[T[np.unique(i[i >= 0])].ravel()] = True; n_seen = 0
        if 'locks' in c.names:                                    # the fur below a lock counts as seen: it shows as soon as one turns
            j = c.names.index('locks'); T2 = T[(T[:, 0] < off[j]) | (T[:, 0] >= off[j + 1])]; i, z, _ = raster(p2, T2, SIZE * 3, SIZE * 3); seen[T2[np.unique(i[i >= 0])].ravel()] = True
        zs = z.reshape(SIZE, 3, SIZE, 3).max((1, 3))
        for (k, p, t, own), o in zip(X, off):
            s = seen[o:o + len(p)]; x, y = np.clip(p[:, 0], 1, SIZE - 2), np.clip(p[:, 1], 1, SIZE - 2); xi, yi = x.astype(int), y.astype(int); n = normals(p * [1, -1, 1], t); n = n if k == 'locks' or n[p[:, 2].argmax(), 2] > 0 else -n; face = np.abs(n[:, 2]) if k == 'locks' else n[:, 2]; front = p[:, 2] > zs[yi, xi] - 7
            h = sstep(.12, .62, face) * (1 - sstep(1.5, 5.5, sample(edt(~own), x, y) if own.any() else np.full(len(p), 9.))) * front
            if v == 'side2': h = h * (.22 if k == 'head' or k.startswith('eye') or k in FACE_PARTS else .7)          # only its right side was drawn; the mirrored face never fits perfectly
            if k.startswith('eye'): h = h * .3; c.draw_eye[k[3:]][v] = np.stack([p[:, 0], p[:, 1], s * 1., h], -1).astype(np.float32); continue
            if k == 'locks':                                      # hair keeps the drawing as long as the fur it lies on
                h0 = np.array([c.draw[c.furs[a]][v][b, 3] for a, b in zip(*c.par)]).reshape(-1, 35); h = np.repeat(np.median(h0, 1), 35); s = np.repeat(s.reshape(-1, 35).any(1) | (np.median(h0, 1) > .2), 35)
            else:
                A = adj[k]; dg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
                for _ in range(4): h = np.minimum(h, (A @ h) / dg)
            c.draw[k][v] = np.stack([p[:, 0], p[:, 1], s * 1., h], -1).astype(np.float32); n_seen += (h[s] > .5).sum()
        say('layer', v, 'points seen', int(seen.sum()), 'that hold', int(n_seen))
    return c


if __name__ == '__main__':
    for n in ('Bulb', 'Coat'): setattr(sys.modules['__main__'], n, getattr(coat, n))
    c = pickle.load(open(f'work/{NAME}/coat.pkl', 'rb')); S.PARTS['locks'] = 'fur'; layer(c); check(c); pickle.dump(c, open(f'work/{NAME}/coat.pkl', 'wb')); say('saved')
