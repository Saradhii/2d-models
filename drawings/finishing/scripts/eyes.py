"""eyes.py IN OUT "cx,cy,rx,ry,pr,r,g,b[,px,py]" ... : family eyes. Clean iris ring, solid black pupil, one round white dot (upper left)."""
import sys, numpy as np, cv2
src, dst, *eyes = sys.argv[1:]; im = cv2.imread(src)[..., ::-1].astype(np.float32) / 255; S = 8
for e in eyes:
    v = [float(t) for t in e.split(",")]; cx, cy, rx, ry, pr, *col = v[:8]; px, py = v[8:10] if len(v) > 8 else (cx, cy)
    x0, y0 = int(cx - rx - 6), int(cy - ry - 6); w, h = int(2 * rx + 12), int(2 * ry + 12)
    Y, X = (np.mgrid[0:h * S, 0:w * S] + .5) / S; X += x0; Y += y0
    r = np.hypot((X - cx) / rx, (Y - cy) / ry); a = np.arctan2(Y - py, X - px); rp = np.hypot(X - px, Y - py)
    c = np.array(col) / 255; t = np.clip((Y - cy) / ry * .5 + .5, 0, 1)
    fib = 1 + .06 * np.sin(a * 46 + 3 * np.sin(a * 7)) + .04 * np.sin(a * 83)                      # fine iris strands
    lay = (c * (.45 + .75 * t)[..., None] * fib[..., None]) * (1 - .6 * np.clip((r - .84) / .16, 0, 1) ** 1.5)[..., None]
    k = np.clip((pr - rp) / .9 + .5, 0, 1)[..., None]; lay = lay * (1 - k) + np.array([.012, .010, .010]) * k
    hr = .27 * pr; hx, hy = px - .55 * pr, py - .58 * pr; k = np.clip((hr - np.hypot(X - hx, Y - hy)) / .8 + .5, 0, 1)[..., None]; lay = lay * (1 - k) + .985 * k
    m = np.clip((1 - r) * min(rx, ry) / 1.0 + .5, 0, 1)[..., None]
    f = lambda q: cv2.resize(q.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
    A = f(m)[..., None]; P = f(lay * m); R = im[y0:y0 + h, x0:x0 + w]; im[y0:y0 + h, x0:x0 + w] = R * (1 - A) + P
cv2.imwrite(dst, (im.clip(0, 1) * 255 + .5).astype(np.uint8)[..., ::-1])
