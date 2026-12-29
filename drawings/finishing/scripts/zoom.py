"""zoom.py FRONT.png OUT.png X Y SIZE [K] : enlarge one square on light, dark, orange and blue"""
import sys, cv2, numpy as np
im = cv2.imread(sys.argv[1], -1); x, y, s = map(int, sys.argv[3:6]); k = float(sys.argv[6]) if len(sys.argv) > 6 else 900 / s
c = im[y:y + s, x:x + s].astype(np.float32); a = c[..., 3:] / 255
cv2.imwrite(sys.argv[2], cv2.resize(np.hstack([(c[..., :3] * a + np.float32(b) * (1 - a)).astype(np.uint8) for b in ((230, 228, 228), (33, 40, 32), (40, 130, 250), (200, 90, 30))]), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC))
