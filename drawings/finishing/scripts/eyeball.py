"""eyeball.py IN OUT "cx,cy,rx,ry" ... : clean round eyeballs with a soft dark rim and a little lid shadow on top (paint the iris afterwards with eyes.py)"""
import sys, numpy as np, cv2
src, dst, *E = sys.argv[1:]; im = cv2.imread(src).astype(np.float32); S = 8
for e in E:
    cx, cy, rx, ry = map(float, e.split(",")); x0, y0, w, h = int(cx - rx - 12), int(cy - ry - 12), int(2 * rx + 24), int(2 * ry + 24)
    Y, X = (np.mgrid[0:h * S, 0:w * S] + .5) / S; X += x0; Y += y0; r = np.hypot((X - cx) / rx, (Y - cy) / ry); d = (r - 1) * min(rx, ry); f = lambda q: cv2.resize(q.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)[..., None]
    t = .7 + 1.7 * np.clip((cy - Y) / ry, 0, 1)                                      # rim: thicker on the upper lid
    rim = np.clip((t - d) * .55 + .5, 0, 1) * .92; soft = np.exp(-np.clip(d, 0, None) / 5) * .42; white = np.clip(-d + .5, 0, 1)
    sh = 1 - .30 * np.exp(-np.clip(Y - (cy - ry * np.sqrt(np.clip(1 - ((X - cx) / rx) ** 2, 0, 1))), 0, None) / 5) - .10 * np.clip(r - .75, 0, .25) / .25
    R = im[y0:y0 + h, x0:x0 + w]; R = R * (1 - f(soft)); R = R * (1 - f(rim)) + np.array([20, 26, 36], np.float32) * f(rim); R = R * (1 - f(white)) + np.array([241, 243, 244], np.float32) * f(white * sh); im[y0:y0 + h, x0:x0 + w] = R
cv2.imwrite(dst, im.clip(0, 255).astype(np.uint8))
