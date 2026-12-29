"""clean_white_edge.py FRONT.png : on light fur or cloth only, remove dark speckles along the cut edge. Edge colour comes from the solid fur beside it, edge softness is smoothed a little."""
import sys, cv2, numpy as np
p = sys.argv[1]; im = cv2.imread(p, -1).astype(np.float32); a = im[..., 3] / 255; c = im[..., :3]; B = lambda q, s: cv2.GaussianBlur(q, (0, 0), s)
solid = cv2.erode((a > .97).astype(np.uint8), np.ones((3, 3), np.uint8)); deep = cv2.distanceTransform((a > .5).astype(np.uint8), cv2.DIST_L2, 5)
w = solid.astype(np.float32) * (deep > 5) + 1e-5; low = B(c * w[..., None], 4) / B(w, 4)[..., None]; near = B(solid.astype(np.float32), 4) > .02
L = low.mean(-1); sat = low.max(-1) - low.min(-1); light = np.clip((L - 185) / 25, 0, 1) * np.clip((60 - sat) / 20, 0, 1) * near           # light, hardly coloured areas
band = np.clip((6.5 - deep) / 2.5, 0, 1) * (a > 0); d = np.clip((L - c.mean(-1) - 4) / 10, 0, 1); m = B(light, 1) * band
own = c.max(-1) - c.min(-1); keep = cv2.dilate((np.clip((own - sat - 22) / 18, 0, 1) * (a > .25)).astype(np.float32), np.ones((3, 3), np.uint8)); m = m * (1 - keep)      # coloured details (cords, stripes) stay
k = (m * np.maximum(d, (a < .9)))[..., None]; c = c * (1 - k) + low * k
a2 = B(cv2.medianBlur((a * 255).astype(np.uint8), 5).astype(np.float32) / 255, .7); a2 = np.where(deep > 6, a, a2); m2 = m * np.clip((7 - deep) / 2, 0, 1); a = a * (1 - m2) + a2 * m2
im[..., :3] = c; im[..., 3] = a * 255; cv2.imwrite(p, im.clip(0, 255).round().astype(np.uint8)); print("edge pixels cleaned:", int((k > .3).sum()))
