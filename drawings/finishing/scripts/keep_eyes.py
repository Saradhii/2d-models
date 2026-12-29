"""keep_eyes.py BEFORE.png AFTER.png "outline" ... : after light evening, put the evenly painted eyeballs back. Outlines are in drawing pixels; cutout.py saves how the drawing was scaled and moved."""
import sys, cv2, numpy as np
b = cv2.imread(sys.argv[1], -1); a = cv2.imread(sys.argv[2], -1); import json; t = json.load(open(sys.argv[1] + ".json")); k = t["k"]; o = np.array([t["x"], t["y"]]); g = b[..., 3]
M = np.zeros(g.shape, np.float32); S = 8
for e in sys.argv[3:]:
    p = np.array([[float(v) for v in t.split(",")] for t in e.split()]) * k + o; h = np.zeros((g.shape[0] * 4, g.shape[1] * 4), np.uint8); cv2.fillPoly(h, [(p * 4).round().astype(np.int32)], 255); M = np.maximum(M, cv2.resize(h, g.shape[::-1], interpolation=cv2.INTER_AREA) / 255.)
M = cv2.GaussianBlur(M, (0, 0), .8)[..., None]; a[..., :3] = (a[..., :3] * (1 - M) + b[..., :3] * M + .5).astype(np.uint8); cv2.imwrite(sys.argv[2], a)
