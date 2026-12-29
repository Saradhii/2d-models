"""lid_line.py IN OUT DROP THICK "cx,cy,rx,ry" ... : one soft dark line along lids lowered with lids.py, thicker in the middle, thin at the corners"""
import sys, numpy as np, cv2
src, dst, D, T, *E = sys.argv[1:]; D = float(D); T = float(T); im = cv2.imread(src).astype(np.float32); H, W = im.shape[:2]; S = 6
for e in E:
    cx, cy, rx, ry = map(float, e.split(",")); x0, y0, w, h = int(cx - rx - 8), int(cy - ry - 8), int(2 * rx + 16), int(2 * ry + 16); m = np.zeros((h * S, w * S), np.uint8)
    for u in np.linspace(-.985, .985, 700):
        q = np.sqrt(1 - u * u); y = cy - ry * q + D * q ** 1.2; r = T / 2 * (.35 + .65 * q ** .7); cv2.circle(m, (int((cx + u * rx - x0) * S), int((y - y0) * S)), max(1, int(r * S)), 255, -1)
    a = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; a = np.maximum(a, cv2.GaussianBlur(a, (0, 0), 1.6) * .6)[..., None]
    R = im[y0:y0 + h, x0:x0 + w]; im[y0:y0 + h, x0:x0 + w] = R * (1 - a) + np.array([22, 30, 44], np.float32) * a
cv2.imwrite(dst, im.clip(0, 255).astype(np.uint8))
