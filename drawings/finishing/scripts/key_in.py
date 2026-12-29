"""key_in.py NAME-VIEW x0,y0,x1,y1[,lo,hi] ... : puts back small thin things (flowers, stems, whiskers, laces) that the cut-out lost: inside each box (pixels of the DRAWING) everything that differs
from the plain backdrop becomes visible again, with the backdrop taken out of the colours. lo, hi: difference from the backdrop where it starts and where it is solid (default 9,24). Solid parts keep their colour."""
import sys, json, numpy as np, cv2
from PIL import Image
L = "/home/ubuntu/projects/2d-models-lab/"; q = sys.argv[1]; n, v = q.rsplit("-", 1); t = json.load(open(L + f"work/{q}.place.json")); p = L + f"new/{n}/{v}.png"
s = cv2.imread(t["src"] if t["src"].startswith("/") else L + t["src"])[..., ::-1].astype(np.float32); H, W = s.shape[:2]; A = np.zeros((H, W), np.float32); C = s.copy()
im = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32).copy(); M = np.array([[t["k"], 0, t["x"]], [0, t["k"], t["y"]]], float)
cur = cv2.warpAffine(im[..., 3] / 255, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)                       # current outline in the drawing
for b in sys.argv[2:]:
    b = [float(z) for z in b.split(",")]; x0, y0, x1, y1 = map(int, b[:4]); lo, hi = b[4:6] if len(b) > 4 else (9, 24); X0, Y0, X1, Y1 = max(x0 - 40, 0), max(y0 - 40, 0), min(x1 + 40, W), min(y1 + 40, H); r = s[Y0:Y1, X0:X1]; yy, xx = np.mgrid[Y0:Y1, X0:X1]
    ok = cv2.dilate((cur[Y0:Y1, X0:X1] > .02).astype(np.uint8), np.ones((9, 9))) == 0; med = np.median(r[ok], 0); G = np.stack([xx, yy, np.ones_like(xx)], -1).astype(np.float32)
    for lim in (14, 8, 5): k = ok & (np.abs(r - med if lim == 14 else r - bg).max(-1) < lim); f = np.linalg.lstsq(G[k], r[k], rcond=None)[0]; bg = G @ f
    e = r - bg; K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    dd = (-e).max(-1).clip(0); aD = np.clip((dd - .12 * cv2.dilate(dd, K)) / (.68 * cv2.dilate(dd, K) + 1e-3), 0, 1) * np.clip((cv2.dilate(dd, K) - lo) / (hi - lo), 0, 1) * (dd > lo * .6)          # darker or coloured things: visible as far as they reach their own contrast
    db = e.min(-1).clip(0); core = cv2.morphologyEx((db > lo).astype(np.uint8), cv2.MORPH_OPEN, np.ones((4, 4), np.uint8)); core = cv2.dilate(core, np.ones((5, 5), np.uint8)); aB = np.clip((db - lo * .4) / (.6 * cv2.dilate(db, K) + 1e-3), 0, 1) * core * (cv2.dilate(db, K) > lo)      # white things, but not the thin light rim around dark ones
    S = ((np.abs(e).max(-1) > hi * .7) & ((db == 0) | (core > 0))).astype(np.uint8); inner = cv2.erode(cv2.morphologyEx(S, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), np.ones((3, 3), np.uint8)); inner = cv2.GaussianBlur(inner.astype(np.float32), (0, 0), .6)       # the inside of petals is solid
    a = np.maximum(np.maximum(aD, aB), np.clip(inner * 1.3, 0, 1)).astype(np.float32); N, lab, st, _ = cv2.connectedComponentsWithStats((a < .6).astype(np.uint8), connectivity=4)
    for i in range(1, N):
        if st[i, 4] < 60: a[lab == i] = 1                                                                                     # small holes inside petals
    N, lab, st, _ = cv2.connectedComponentsWithStats((a > .15).astype(np.uint8), connectivity=8)
    for i in range(1, N):
        if st[i, 4] < 12: a[lab == i] = 0                                                                                     # single specks
    c = np.clip((r - (1 - a)[..., None] * bg) / np.maximum(a, .2)[..., None], 0, 255); ink = (a > .85).astype(np.float32); g = cv2.GaussianBlur(ink, (0, 0), 1.5); q_ = cv2.GaussianBlur(c * ink[..., None], (0, 0), 1.5) / np.maximum(g, 1e-3)[..., None]; k = np.clip((.85 - a) / .4, 0, 1) * (g > .02); c = c * (1 - k)[..., None] + q_ * k[..., None]      # edges take the colour of the solid part next to them
    y, x = slice(y0 - Y0, y1 - Y0), slice(x0 - X0, x1 - X0); A[y0:y1, x0:x1] = np.maximum(A[y0:y1, x0:x1], a[y, x]); C[y0:y1, x0:x1] = c[y, x]; print(b[:4], "backdrop", med.round(), "visible points", int((a[y, x] > .5).sum()))
P = cv2.warpAffine(C * A[..., None], M, (1200, 1200), flags=cv2.INTER_AREA if t["k"] < 1 else cv2.INTER_CUBIC); m = cv2.warpAffine(A, M, (1200, 1200), flags=cv2.INTER_LINEAR).clip(0, 1); c = P / np.maximum(m, 1e-3)[..., None]
near = cv2.GaussianBlur((im[..., 3] > 250).astype(np.float32), (0, 0), 1.2); a = im[..., 3] / 255; w = np.maximum(a, m); keep = np.clip((near - .9) / .1, 0, 1) * (a > .98); mix = np.where(m > .02, 1 - keep, 0)[..., None] * np.minimum(m / np.maximum(w, 1e-4), 1)[..., None]
im[..., :3] = im[..., :3] * (1 - mix) + c * mix; im[..., 3] = w * 255; Image.fromarray(im.round().clip(0, 255).astype(np.uint8)).save(p)
