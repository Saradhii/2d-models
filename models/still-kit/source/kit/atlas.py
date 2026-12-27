"""Cuts the surface into flat pieces that face front, back, left, right, up or down, and packs them into one square picture.
The drawings are seen from these directions too, so their pixels arrive straight and sharp."""
import numpy as np, numba as nb
from solid import *

DIRS = np.array([[0, 1, 0], [0, -1, 0], [-1, 0, 0], [1, 0, 0], [0, 0, 1], [0, 0, -1.]])
RT = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [1, 0, 0], [1, 0, 0.]]); UP = np.array([[0, 0, 1], [0, 0, 1], [0, 0, 1], [0, 0, 1], [0, -1, 0], [0, 1, 0.]])


def neighbours(T, n):
    E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); f = np.tile(np.arange(len(T)), 3); k = E[:, 0].astype(np.int64) * n + E[:, 1]; o = np.argsort(k, kind='stable'); k, f = k[o], f[o]; s = k[1:] == k[:-1]; a, b = f[:-1][s], f[1:][s]; return sparse.coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), (len(T), len(T))).tocsr()


def pieces(V, T, bias=(1.25, 1.2, 1., 1., .8, .7), rounds=14):
    """one number per triangle: which piece, and its direction"""
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; A = neighbours(T, len(V)); m = n.copy()
    for _ in range(8): m = m + A @ m; m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-12
    c = n @ DIRS.T; sc = (m @ DIRS.T) * bias; sc[c < .12] -= 3; lab = sc.argmax(1)
    for _ in range(rounds):                                       # neighbours agree
        v = np.stack([A @ (lab == d) for d in range(6)], 1) * .45 + sc; v[c < .08] -= 5; lab = v.argmax(1)
    for _ in range(6):                                            # tiny pieces join a neighbour
        I, J = A.nonzero(); s = lab[I] == lab[J]; comp = sparse.csgraph.connected_components(sparse.coo_matrix((np.ones(s.sum()), (I[s], J[s])), A.shape))[1]; cnt = np.bincount(comp); small = cnt[comp] < 60
        if not small.any(): break
        v = np.stack([A @ ((lab == d) & ~small) for d in range(6)], 1); v[c < .04] = -1; new = v.argmax(1); ok = small & (v.max(1) > 0)
        if not ok.any(): break
        lab[ok] = new[ok]
    # a piece may not lie over itself
    for _ in range(4):
        I, J = A.nonzero(); s = lab[I] == lab[J]; comp = sparse.csgraph.connected_components(sparse.coo_matrix((np.ones(s.sum()), (I[s], J[s])), A.shape))[1]; bad = np.zeros(len(T), bool)
        for d in range(6):
            t = np.nonzero(lab == d)[0]
            if not len(t): continue
            p = np.stack([V @ RT[d], -(V @ UP[d]), V @ DIRS[d]], -1); lo = p[:, :2].min(0); p[:, :2] = (p[:, :2] - lo) / 2 + 2; W, H = (p[:, :2].max(0) + 4).astype(int); order = np.bincount(comp[t]); 
            i, z, _ = raster(p, T[t], H, W); cen = p[T[t]].mean(1); front = z[cen[:, 1].astype(int), cen[:, 0].astype(int)]; hid = cen[:, 2] < front - 6; top = i[cen[:, 1].astype(int), cen[:, 0].astype(int)]; same = comp[t[np.maximum(top, 0)]] == comp[t]; bad[t[hid & same & (top >= 0)]] = True
        if not bad.any(): break
        v = c.copy(); v[np.arange(len(T)), lab] = -9; alt = v.argmax(1); k = bad & (v.max(1) > .05); extra = A @ k > 0; k = k | (extra & bad); lab = np.where(k, alt, lab)
        if not k.any(): break
    return comp, lab


@nb.njit(cache=True)
def _place(G, m, W):
    H, h, w = G.shape[0], m.shape[0], m.shape[1]
    for y in range(H - h + 1):
        for x in range(W - w + 1):
            ok = True
            for j in range(h):
                for i in range(w):
                    if m[j, i] and G[y + j, x + i]: ok = False; break
                if not ok: break
            if ok: return y, x
    return -1, -1


def pack(charts, size, cell=8, pad=3, lo=.8, hi=3.):
    """charts: [(points 2D, triangles, density)]. Returns the scale and an offset for each"""
    from scipy.ndimage import binary_dilation
    def attempt(s):
        G = np.zeros((size // cell, size // cell), bool); out = [None] * len(charts); area = [np.prod(np.ptp(c[0], axis=0)) * c[2] ** 2 for c in charts]
        for i in np.argsort(area)[::-1]:
            p, t, d = charts[i]; q = (p - p.min(0)) * s * d + pad; w, h = np.ceil((q.max(0) + pad) / cell).astype(int) + 1
            if h > G.shape[0] or w > G.shape[1]: return None
            k = 2; r = raster(np.c_[q / cell * k, np.zeros(len(q))], t, h * k, w * k)[0] >= 0; r[np.clip((q[:, 1] / cell * k).astype(int), 0, h * k - 1), np.clip((q[:, 0] / cell * k).astype(int), 0, w * k - 1)] = True; m = r.reshape(h, k, w, k).any((1, 3)); g = binary_dilation(m, np.ones((3, 3), bool)) if pad * 2 > cell else m; y, x = _place(G, g, G.shape[1])
            if y < 0: return None
            G[y:y + h, x:x + w] |= m; out[i] = np.array([x * cell + pad, y * cell + pad], float) - p.min(0) * s * d
        return out
    best = None
    for _ in range(9):
        s = (lo + hi) / 2; r = attempt(s)
        if r is None: hi = s
        else: lo, best = s, (s, r)
    return best


def atlas(M, density, size=3072):
    """M: name -> (V, T). Returns points copied per piece: old index, mesh number, uv in pixels, triangles, scale"""
    ch, info = [], []
    for g, (k, (V, T)) in enumerate(M.items()):
        if k == 'locks':                                          # strands are thinner than a dot of the picture: every lock gets its own little patch, root to tip
            import locks as lk; j = np.repeat(np.arange(lk.HAIRS), 7); side = np.tile([-.5, .5, -.5, .5, -.5, .5, 0], lk.HAIRS); lay = np.stack([j * 2. + side * 2., lk.PLACE * 7.], -1); t = T[:lk.HAIRS * 5] - T[:lk.HAIRS * 5].min()
            for i in range(len(V) // lk.VP): ch.append((lay, t, 1.)); info.append((g, np.arange(lk.VP) + i * lk.VP))
            continue
        comp, lab = pieces(V, T)
        for c in np.unique(comp):
            t = T[comp == c]; d = lab[comp == c][0]; u, inv = np.unique(t, return_inverse=True); ch.append((np.stack([V[u] @ RT[d], -(V[u] @ UP[d])], -1), inv.reshape(-1, 3), density.get(k, 1.))); info.append((g, u))
    s, off = pack(ch, size); UV, OL, PT, TT, n = [], [], [], [], 0
    for (p, t, d), o, (g, u) in zip(ch, off, info): UV.append(p * s * d + o); OL.append(u); PT.append(np.full(len(u), g)); TT.append(t + n); n += len(u)
    return dict(UV=np.concatenate(UV), old=np.concatenate(OL), group=np.concatenate(PT), T=np.concatenate(TT), scale=s, pieces=len(ch), size=size)
