"""glasses.py IN OUT MASK_WIDTH "cx,cy,rx,ry" ... : closed thin gold rims with a soft shadow on the face"""
import sys, numpy as np, cv2
src, dst, T, *L = sys.argv[1:]; T = float(T); im = cv2.imread(src)[..., ::-1].astype(np.float32) / 255; H, W = im.shape[:2]; S = 6
for l in L:
    cx, cy, rx, ry = map(float, l.split(",")); x0, y0 = int(cx - rx - 14), int(cy - ry - 14); w, h = int(2 * rx + 28), int(2 * ry + 30)
    Y, X = (np.mgrid[0:h * S, 0:w * S] + .5) / S; X += x0; Y += y0; f = lambda q: cv2.resize(q.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
    dist = lambda ox, oy: (np.hypot((X - cx - ox) / rx, (Y - cy - oy) / ry) - 1) * (rx + ry) / 2
    r = dist(0, 0); a = np.arctan2(Y - cy, X - cx); u = np.clip(r / (T / 2), -1, 1)
    lit = np.cos((u - .35 * np.sin(a) * -1) * 1.45).clip(0, 1) ** 1.6                                     # round wire, lit from above
    glow = .5 + .5 * np.clip(np.cos(a + 2.2), 0, 1) ** 3 + .35 * np.clip(np.cos(a - .7), 0, 1) ** 8       # brighter upper left, small glint lower right
    c = np.array([.45, .34, .20]) * (1 - lit[..., None]) + np.array([.92, .81, .62]) * lit[..., None]; c = c * (.72 + .36 * glow)[..., None] + .16 * (lit * glow ** 2)[..., None]
    m = np.clip((T / 2 - np.abs(r)) * S / 2 + .5, 0, 1); sh = np.exp(-(dist(1.2, 3.2) / 2.6) ** 2) * .26
    R = im[y0:y0 + h, x0:x0 + w]; R = R * (1 - f(sh)[..., None]); A = f(m)[..., None]; im[y0:y0 + h, x0:x0 + w] = R * (1 - A) + f(c.clip(0, 1) * m[..., None])
cv2.imwrite(dst, (im.clip(0, 1) * 255 + .5).astype(np.uint8)[..., ::-1])
