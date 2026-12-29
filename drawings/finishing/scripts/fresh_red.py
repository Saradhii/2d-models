"""fresh_red.py FRONT Y_FROM "x0,x1,y0,y1" : plain metal over the zip smudge (box in canvas pixels) and a livelier tomato red for the clothes below Y_FROM"""
import sys, cv2, numpy as np
p, yf = sys.argv[1], float(sys.argv[2]); x0, x1, y0, y1 = map(int, sys.argv[3].split(",")); im = cv2.imread(p, -1); f = im[..., :3].astype(np.float32)
a = f[y0 - 2, x0 + 2:x1 - 2].mean(0); b = f[y1 + 1, x0 + 3:x1 - 3].mean(0); m = np.zeros(im.shape[:2], np.float32); m[y0:y1, x0:x1] = 1; m = cv2.GaussianBlur(m, (0, 0), .8)[..., None]
t = np.clip((np.arange(im.shape[0]) - y0) / (y1 - y0), 0, 1)[:, None, None]; f = (f * (1 - m) + (a * (1 - t) + b * t) * m).astype(np.float32)
hsv = cv2.cvtColor((f / 255).clip(0, 1), cv2.COLOR_BGR2HSV); h = (hsv[..., 0] + 180) % 360 - 180; Y = np.mgrid[0:im.shape[0], 0:im.shape[1]][0]
w = np.clip((13 - np.abs(h - 2)) / 4, 0, 1) * np.clip((hsv[..., 1] - .22) / .2, 0, 1) * np.clip((Y - yf) / 6, 0, 1); w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 1.0)[..., None]
hs = hsv.copy(); hs[..., 0] = (h * .6 + 5 * .4) % 360; hs[..., 1] = np.clip(hsv[..., 1] * 1.17, 0, .92); hs[..., 2] = np.clip(hsv[..., 2] ** .80, 0, 1)
f = f * (1 - w) + cv2.cvtColor(hs.astype(np.float32), cv2.COLOR_HSV2BGR) * 255 * w; im[..., :3] = f.clip(0, 255).astype(np.uint8); cv2.imwrite(p, im)
