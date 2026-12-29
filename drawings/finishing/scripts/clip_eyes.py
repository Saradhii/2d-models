"""clip_eyes.py ORIGINAL PAINTED OUT "x,y x,y ..." ... : keep freshly painted eyes only inside the given eyeball outlines (smooth closed curves), so lids stay in front"""
import sys, numpy as np, cv2
o = cv2.imread(sys.argv[1]).astype(np.float32); p = cv2.imread(sys.argv[2]).astype(np.float32); S = 8; H, W = o.shape[:2]; A = np.zeros((H, W), np.float32)
for e in sys.argv[4:]:
    q = np.array([[float(v) for v in s.split(",")] for s in e.split()]); n = len(q); c = []
    for i in range(n):
        a, b, d, f = q[i - 1], q[i], q[(i + 1) % n], q[(i + 2) % n]
        for t in np.linspace(0, 1, 12, endpoint=False): c.append(.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - f) * t ** 2 + (3 * b - a - 3 * d + f) * t ** 3))
    c = np.array(c); x0, y0 = np.floor(c.min(0)).astype(int) - 4; x1, y1 = np.ceil(c.max(0)).astype(int) + 4; m = np.zeros(((y1 - y0) * S, (x1 - x0) * S), np.uint8)
    cv2.fillPoly(m, [((c - [x0, y0]) * S).round().astype(np.int32)], 255); m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) / 255.
    A[y0:y1, x0:x1] = np.maximum(A[y0:y1, x0:x1], cv2.GaussianBlur(m.astype(np.float32), (0, 0), .6))
cv2.imwrite(sys.argv[3], (o * (1 - A[..., None]) + p * A[..., None]).clip(0, 255).astype(np.uint8))
