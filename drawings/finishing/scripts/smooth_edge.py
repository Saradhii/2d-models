"""smooth_edge.py IN OUT [CUT=.8] [SOFT=1.6] [CLOSE=5] : one clean outline for smooth skin, short fur or cloth (not for long fluffy fur).
CUT: how solid a pixel must be to count (higher drops see-through rims). SOFT: width of the soft edge in px. CLOSE: fills nibbles and pinholes up to this size.
Edge colours are carried out from just inside, so no backdrop grey is left. Real gaps (between arm and body) stay open."""
import sys, cv2, numpy as np
v = [float(t) for t in sys.argv[3:]]; cut, soft, cl = v + [.8, 1.6, 5][len(v):]
im = cv2.imread(sys.argv[1], -1).astype(np.float32); a = im[..., 3] / 255; c = im[..., :3]; H, W = a.shape; S = 4
G = lambda q, s: cv2.GaussianBlur(q.astype(np.float32), (0, 0), s); ss = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
n = int(cl) | 1; g = cv2.morphologyEx(np.pad(a, 20), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)))[20:-20, 20:-20] if cl > 1 else a
m = (cv2.resize(G(g, 1.2), (W * S, H * S), interpolation=cv2.INTER_CUBIC) > cut).astype(np.uint8)
k, l, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4); m = (l == 1 + st[1:, 4].argmax()).astype(np.uint8)
k, l, st, _ = cv2.connectedComponentsWithStats(1 - m, connectivity=4)
for i in range(1, k):
    if st[i, 4] < 40 * S * S: m[l == i] = 1                                                        # pinholes
    else: print("open area:", [round(float(q) / S) for q in st[i, :4]])
sd = (cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)) / S
A = cv2.resize(ss((sd - .3) / soft + .5), (W, H), interpolation=cv2.INTER_AREA); D = cv2.resize(sd, (W, H), interpolation=cv2.INTER_AREA)
core = ((D > 3) & (a > .97)).astype(np.float32); done = np.zeros((H, W), np.float32); acc = np.zeros_like(c)
for s in (1.2, 2.2, 4, 9): w = G(core, s); q = G(c * core[..., None], s) / (w[..., None] + 1e-6); k = np.clip(w / .04, 0, 1) * (1 - done); acc += q * k[..., None]; done += k
acc = np.where(done[..., None] > .5, acc / np.maximum(done, 1e-3)[..., None], c)
w = np.maximum(1 - ss((D - 1.6) / 1.8), np.clip((.97 - a) / .1, 0, 1))[..., None]; r = np.dstack([c * (1 - w) + acc * w, A * 255]); r[A <= 0] = 0
cv2.imwrite(sys.argv[2], r.clip(0, 255).round().astype(np.uint8))
