"""key_area.py NAME-VIEW "x,y x,y ..." ["..."] : for feathers, crests and other lacy parts that are darker or more colourful than the backdrop. Inside the polygons (pixels of the DRAWING) the see-through part is
worked out again from the drawing itself: what looks like the backdrop becomes see-through, also between the feathers, and the backdrop is taken out of the colours."""
import sys, json, numpy as np, cv2
from PIL import Image
L = "/home/ubuntu/projects/2d-models-lab/"; q = sys.argv[1]; n, v = q.rsplit("-", 1); t = json.load(open(L + f"work/{q}.place.json")); p = L + f"new/{n}/{v}.png"
s = cv2.imread(t["src"] if t["src"].startswith("/") else L + t["src"])[..., ::-1].astype(np.float32); H, W = s.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
im = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32).copy(); M = np.array([[t["k"], 0, t["x"]], [0, t["k"], t["y"]]], float); cur = cv2.warpAffine(im[..., 3] / 255, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
far = cv2.dilate((cur > .02).astype(np.uint8), np.ones((25, 25))) == 0; far[int(H * .9):] = 0; G = np.stack([xx / W, yy / H, (xx / W) ** 2, (yy / H) ** 2, xx * yy / W / H, np.ones_like(xx)], -1).astype(np.float32); k = far.copy()
for _ in range(3): f = np.linalg.lstsq(G[k][::7], s[k][::7], rcond=None)[0]; bg = G @ f; k = far & (np.abs(s - bg).max(-1) < 8)
P = np.zeros((H * 4, W * 4), np.uint8)
for g in sys.argv[2:]: cv2.fillPoly(P, [(np.array([[float(z) for z in w.split(",")] for w in g.split()]) * 4).round().astype(np.int32)], 255)
P = cv2.resize(cv2.GaussianBlur(P, (0, 0), 8), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
Z = 3; up = lambda z: cv2.resize(z, (W * Z, H * Z), interpolation=cv2.INTER_CUBIC); s = cv2.GaussianBlur(up(s), (0, 0), .8); bg = up(bg); P = up(P)                     # worked out three times as fine, so that hairs stay smooth
e = s - bg; sat = (s.max(-1) - s.min(-1)) - (bg.max(-1) - bg.min(-1)); d = np.maximum((-e).max(-1).clip(0), sat * 1.2); K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)); m = cv2.GaussianBlur(cv2.dilate(d, K), (0, 0), 4.5)
a = np.clip((d - 11) / np.maximum(.66 * m - 11, 12), 0, 1).astype(np.float32); N, lab, st, _ = cv2.connectedComponentsWithStats((a > .12).astype(np.uint8), connectivity=8); a[np.isin(lab, np.where(st[:, 4] < 130)[0])] = 0        # no single specks
c = np.clip((s - (1 - a)[..., None] * bg) / np.maximum(a, .15)[..., None], 0, 255); wt = (d / 50).clip(0, 4) ** 4 + 1e-6; core = cv2.GaussianBlur(s * wt[..., None], (0, 0), 3.2) / cv2.GaussianBlur(wt, (0, 0), 3.2)[..., None]; thin = 1 - cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))); k = np.clip((thin - .25) / .5, 0, 1); k = cv2.GaussianBlur(k, (0, 0), 1); c = c * (1 - k)[..., None] + core * k[..., None]      # hairs and edges take the full colour of their middle
pale = (np.clip((c.mean(-1) - bg.mean(-1) + 22) / 14, 0, 1) * np.clip((38 - (c.max(-1) - c.min(-1))) / 14, 0, 1) * (k > .1)); a = a * (1 - cv2.GaussianBlur(pale.astype(np.float32), (0, 0), 1))                     # pale scraps of backdrop between the hairs
def w(z): return cv2.warpAffine(cv2.GaussianBlur(z, (0, 0), .95 * Z / t["k"] / 2), np.array([[t["k"] / Z, 0, t["x"] + .5 * (t["k"] / Z - t["k"])], [0, t["k"] / Z, t["y"] + .5 * (t["k"] / Z - t["k"])]], float), (1200, 1200), flags=cv2.INTER_LINEAR)
A = w(a).clip(0, 1); C = (w(c * a[..., None]) / np.maximum(A, 1e-3)[..., None]).clip(0, 255); Q = w(P).clip(0, 1); o = im[..., 3] / 255; A = np.clip(A * 1.15, 0, 1); r = A * Q + o * (1 - Q)
im[..., :3] = np.where((r > 1e-3)[..., None], (C * (A * Q)[..., None] + im[..., :3] * (o * (1 - Q))[..., None]) / np.maximum(r, 1e-3)[..., None], im[..., :3]); im[..., 3] = r * 255; Image.fromarray(im.round().clip(0, 255).astype(np.uint8)).save(p); print("backdrop", bg[H // 2, 20].round(), "area", int((Q > .5).sum()))
