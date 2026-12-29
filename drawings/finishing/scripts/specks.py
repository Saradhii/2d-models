"""specks.py FRONT.png : clear loose specks that are not joined to the character"""
import sys, cv2, numpy as np
p = sys.argv[1]; a = cv2.imread(p, -1); n, l, s, _ = cv2.connectedComponentsWithStats((a[..., 3] > 24).astype(np.uint8), connectivity=8)
k = 1 + s[1:, 4].argmax(); keep = cv2.dilate((l == k).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
print("loose specks cleared:", n - 2); a[~keep] = 0; cv2.imwrite(p, a)
