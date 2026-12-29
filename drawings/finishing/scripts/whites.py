"""whites.py IN OUT "cx,cy,rx,ry" ... : paint clean eye whites with a soft lid shadow over each eyeball (a plain patch: put the iris on with eyes.py, then clip with clip_eyes.py)"""
import sys, numpy as np, cv2
im = cv2.imread(sys.argv[1]).astype(np.float32)
for e in sys.argv[3:]:
    cx, cy, rx, ry = map(float, e.split(",")); x0, x1, y0, y1 = int(cx - rx - 6), int(cx + rx + 6), int(cy - ry - 6), int(cy + ry + 6)
    Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32); lid = cy - ry + ((X - cx) / rx) ** 2 * ry * .7
    s = 1 - .26 * np.exp(-np.clip(Y - lid, 0, None) / 5) - .10 * np.clip((Y - cy - ry * .4) / (ry * .6), 0, 1) - .06 * np.clip(np.abs(X - cx) / rx - .6, 0, 1) / .4
    im[y0:y1, x0:x1] = np.array([238, 242, 245], np.float32) * s[..., None]
cv2.imwrite(sys.argv[2], im.clip(0, 255).astype(np.uint8))
