"""eye_domes.py IN OUT "cx,cy,rx,ry,ex,ey,erx,ery,side" ... : soft skin dome (frog, chameleon) with a thick lid ring round the coming eyeball ex,ey,erx,ery; side -1 = left on the picture, 1 = right. Skin colour comes from the picture. Paint eyeball.py and eyes.py afterwards."""
import sys, numpy as np, cv2
src, dst, *E = sys.argv[1:]; im = cv2.imread(src).astype(np.float32); S = 4; rng = np.random.default_rng(3)
for e in E:
    cx, cy, rx, ry, ex, ey, erx, ery, side = map(float, e.split(",")); x0, y0, w, h = int(cx - rx - 14), int(cy - ry - 14), int(2 * rx + 28), int(2 * ry + 34)
    Y, X = (np.mgrid[0:h * S, 0:w * S] + .5) / S; X += x0; Y += y0; u, v = (X - cx) / rx, (Y - cy) / ry; r = np.hypot(u, v)
    z = np.sqrt(np.clip(1 - r ** 2, 0, 1)); lam = np.clip(-.28 * u - .62 * v + .73 * z, 0, 1)                      # light from above, a little from the left
    dark, mid, lite = (np.array(c, np.float32) for c in [(44, 88, 58), (58, 160, 100), (108, 206, 152)])         # BGR greens of the frog's head
    t = lam[..., None]; col = np.where(t < .55, dark + (mid - dark) * (t / .55), mid + (lite - mid) * ((t - .55) / .45))
    q = np.hypot((X - ex) / erx, (Y - ey) / ery); d = (q - 1) * min(erx, ery)                                       # distance to the eyeball edge
    ring = np.exp(-((d - 4.2) / 2.6) ** 2)[..., None]; crease = np.exp(-((d - 9.0) / 1.7) ** 2)[..., None]; near = np.exp(-np.clip(d, 0, None) / 1.8)[..., None]
    up = np.clip((ey - Y) / ery * .5 + .6, .2, 1)[..., None]
    col = col * (1 - .26 * crease) * (1 - .35 * near); col = col + ring * up * np.array([38, 44, 40])
    n = cv2.GaussianBlur(rng.normal(size=col.shape[:2]).astype(np.float32), (0, 0), 3.2 * S / 4); col = col * (1 + .05 * n / n.std())[..., None]
    a = np.clip((1 - r) * min(rx, ry) / 1.2 + .5, 0, 1)
    inner = np.clip((-side * u * .55 + v * .85 - .18) / .5, 0, 1); a = a * (1 - inner * np.clip((r - .74) / .26, 0, 1) ** .8)  # melt into the head below and inside
    f = lambda p: cv2.resize(p.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA); A = f(a)[..., None]; P = f(col)
    R = im[y0:y0 + h, x0:x0 + w]; im[y0:y0 + h, x0:x0 + w] = R * (1 - A) + P * A
cv2.imwrite(dst, im.clip(0, 255).astype(np.uint8))
