"""eyes_turned.py IN OUT EYES.json : family eyes for side and three-quarter views, painted only inside the visible eyeball.
EYES.json = list of eyes, all in drawing pixels:
 iris  [cx, cy, rx, ry, tilt]   tilt in degrees, positive = the top leans to the left
 pupil [cx, cy, rx, ry]         same tilt
 dot   [x, y, r]                one round white dot, upper left in the pupil
 colour [r, g, b]               the iris colour used for the front view
 ball  [[x, y], ...]            visible eyeball outline, clockwise, 12-20 points, lids and lashes stay outside
 white [r, g, b]                optional: repaint the white too (shaded under the upper lid)"""
import sys, json, numpy as np, cv2
im = cv2.imread(sys.argv[1])[..., ::-1].astype(np.float32) / 255; S = 8
def curve(q):
    n = len(q); c = []
    for i in range(n):
        a, b, d, f = q[i - 1], q[i], q[(i + 1) % n], q[(i + 2) % n]
        for t in np.linspace(0, 1, 12, endpoint=False): c.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - f) * t ** 2 + (3 * b - a - 3 * d + f) * t ** 3))
    return np.array(c)
for e in json.load(open(sys.argv[2 + 1])):
    q = curve(np.array(e["ball"], float)); x0, y0 = np.floor(q.min(0)).astype(int) - 4; x1, y1 = np.ceil(q.max(0)).astype(int) + 4; w, h = x1 - x0, y1 - y0
    Y, X = (np.mgrid[0:h * S, 0:w * S] + .5) / S; X += x0; Y += y0
    ball = np.zeros((h * S, w * S), np.uint8); cv2.fillPoly(ball, [((q - [x0, y0]) * S).round().astype(np.int32)], 255); ball = cv2.GaussianBlur(ball.astype(np.float32) / 255, (0, 0), .55 * S)
    cx, cy, rx, ry, tl = e["iris"]; px, py, qx, qy = e["pupil"]; s, c = np.sin(np.radians(tl)), np.cos(np.radians(tl))
    rot = lambda ox, oy: ((X - ox) * c - (Y - oy) * s, (X - ox) * s + (Y - oy) * c)
    u, v = rot(cx, cy); r = np.hypot(u / rx, v / ry); pu, pv = rot(px, py); rp = np.hypot(pu / qx, pv / qy); a = np.arctan2(pv / ry, pu / rx)
    fib = 1 + .06 * np.sin(a * 46 + 3 * np.sin(a * 7)) + .04 * np.sin(a * 83); fib = 1 + (fib - 1) * min(1, rx / 14)
    t = np.clip((Y - cy) / ry * .5 + .5, 0, 1); lay = (np.array(e["colour"]) / 255 * (.45 + .75 * t)[..., None] * fib[..., None]) * (1 - .6 * np.clip((r - .84) / .16, 0, 1) ** 1.5)[..., None]
    k = np.clip((1 - rp) * min(qx, qy) / .9 + .5, 0, 1)[..., None]; lay = lay * (1 - k) + np.array([.012, .010, .010]) * k
    hx, hy, hr = e["dot"]; k = np.clip((hr - np.hypot(X - hx, Y - hy)) / .8 + .5, 0, 1)[..., None]; lay = lay * (1 - k) + .985 * k
    m = (np.clip((1 - r) * min(rx, ry) + .5, 0, 1) * ball)[..., None]; f = lambda z: cv2.resize(z.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
    R = im[y0:y1, x0:x1]
    if e.get("white"):
        top = np.where(ball > .5, Y, 1e9).min(0); sh = 1 - .24 * np.exp(-np.clip(Y - top, 0, None) / 5) - .08 * np.clip((Y - cy) / ry, 0, 1); W = np.array(e["white"]) / 255 * sh[..., None]
        R = R * (1 - f(ball)[..., None]) + f(W * ball[..., None])
    im[y0:y1, x0:x1] = R * (1 - f(m)[..., None]) + f(lay * m)
cv2.imwrite(sys.argv[2], (im.clip(0, 1) * 255 + .5).astype(np.uint8)[..., ::-1])
