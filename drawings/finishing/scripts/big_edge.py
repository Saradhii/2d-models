"""big_edge.py NAME-VIEW|FILE [show] : half see-through seams along the outline of the 3000-pixel picture (an even band, 4 or more pixels wide, that looks grey on a dark page).
Same colour as the body next to it -> becomes solid; other colour (rest of the backdrop) -> stays, or goes away with the word `cut` (look at the result: it can leave notches).  Hair and whiskers are left alone (uneven).  Not for the peacock wheel.  Also takes dark or light dirt out of the outermost pixels.
show: also saves work/big/edge_map.png (green = made solid, red = taken away)."""
import sys, os, numpy as np, cv2
from PIL import Image
L = "/home/ubuntu/projects/2d-models-lab/"; p = sys.argv[1] if sys.argv[1].endswith(".png") else f"{L}cloud_in/big/{sys.argv[1]}.png"
im = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32).copy(); a = im[..., 3] / 255; G = lambda q, s: cv2.GaussianBlur(q, (0, 0), s); K = lambda q: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (q, q))
solid = (a > .97).astype(np.uint8); core = cv2.morphologyEx(solid, cv2.MORPH_OPEN, K(9))
band = ((a > .14) & (a < .93)).astype(np.uint8); wide = cv2.morphologyEx(band, cv2.MORPH_OPEN, K(5))                                      # half see-through and at least 5 pixels thick
f = wide.astype(np.float32); n = np.maximum(G(f, 2), 1e-3); m1 = G(a * f, 2) / n; sd = np.sqrt(np.maximum(G(a * a * f, 2) / n - m1 * m1, 0)); wide = (wide > 0) & (sd < .13)
wide &= cv2.dilate(core, K(29)) > 0; N, lab, st, _ = cv2.connectedComponentsWithStats(wide.astype(np.uint8), connectivity=8); wide = np.isin(lab, [i for i in range(1, N) if np.hypot(st[i, 2], st[i, 3]) >= 24])
inner = cv2.erode(core, K(5)).astype(np.float32); col = np.zeros_like(im[..., :3]); done = np.zeros(a.shape, np.float32)                       # colour of the body next to every place
for s in (2, 4, 8, 14): w = G(inner, s); v = G(im[..., :3] * inner[..., None], s) / np.maximum(w, 1e-4)[..., None]; k = np.clip(w / .04, 0, 1) * (1 - done); col += v * k[..., None]; done += k
col /= np.maximum(done, 1e-3)[..., None]; own = G(im[..., :3] * f[..., None], 3) / np.maximum(G(f, 3), 1e-3)[..., None]; diff = np.abs(own - col).max(-1); same = G((diff < 34).astype(np.float32) * f, 6) / np.maximum(G(f, 6), 1e-3) > .5
No, lo, so, _ = cv2.connectedComponentsWithStats((a < .05).astype(np.uint8), connectivity=8); ext = np.isin(lo, [i for i in range(1, No) if so[i, 4] > 1500]); deep = cv2.distanceTransform((~ext).astype(np.uint8), cv2.DIST_L2, 5) > 26; same = same | deep      # inside the body nothing is taken away
near = lambda q: np.clip(G(cv2.dilate((q & wide).astype(np.uint8), K(9)).astype(np.float32), 1.5), 0, 1); fill, cut = near(same), near(~same); cut *= (1 - fill) * ('cut' in sys.argv)
sm = G(a, 1.0); af = np.clip((sm - .22) / .26, 0, 1); ac = np.clip((sm - .74) / .2, 0, 1); b = np.where(solid > 0, a, a * (1 - fill) + np.maximum(a, af) * fill); b = np.where(solid > 0, b, b * (1 - cut) + np.minimum(a, ac) * cut)
# dirt in the outermost pixels: colour from the solid pixels right next to them
s0 = cv2.erode((b > .97).astype(np.uint8), K(3)).astype(np.float32); w = G(s0, 1.6); v = G(im[..., :3] * s0[..., None], 1.6) / np.maximum(w, 1e-4)[..., None]; out = (b > 0) & (b < .97) | (cv2.dilate((b < .5).astype(np.uint8), K(3)) > 0) & (b > 0); far = np.abs(im[..., :3] - v).max(-1)
k = np.clip(w / .06, 0, 1) * np.clip((far - 38) / 30, 0, 1) * out; im[..., :3] = im[..., :3] * (1 - k[..., None]) + v * k[..., None]
print("made solid", int((b - a > .25).sum()), "taken away", int((a - b > .25).sum()), "edge colours", int((k > .5).sum()))
im[..., 3] = np.clip(b, 0, 1) * 255; im[im[..., 3] < 1] = 0; Image.fromarray(im.round().clip(0, 255).astype(np.uint8)).save(p + ".tmp.png"); os.replace(p + ".tmp.png", p)
if "show" in sys.argv: z = np.dstack([im[..., :3] * .35 + 90] ).astype(np.uint8); z[b - a > .2] = (0, 255, 0); z[a - b > .2] = (255, 0, 0); z[(im[..., 3] < 1) & ~(a - b > .2)] = 255; Image.fromarray(z).save(L + "work/big/edge_map.png")
