"""rims.py FILE ... : looks for double outlines: long thin lines that run along the body with a see-through gap in between. Prints boxes (pixels of the picture); whiskers, hair and grass are found too, so look at the place (scripts/zoom_big.py) before trimming (big_fix.py NAME-VIEW trim x0,y0,x1,y1)."""
import sys, numpy as np, cv2
for p in sys.argv[1:]:
    a = cv2.imread(p, -1)[..., 3]; k = max(1, a.shape[0] / 3000); K = lambda s: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(s) | 1, int(s) | 1))
    on = (a > 200).astype(np.uint8); body = cv2.morphologyEx(on, cv2.MORPH_OPEN, K(13 * k)); far = cv2.dilate(body, K(5 * k)); near = cv2.dilate(body, K(33 * k)); thin = (on & (1 - far) & near).astype(np.uint8); thin = cv2.morphologyEx(thin, cv2.MORPH_CLOSE, K(5))
    N, lab, st, _ = cv2.connectedComponentsWithStats(thin, connectivity=8); r = []
    for i in range(1, N):
        x, y, w, h, n = st[i]; L = float(np.hypot(w, h))
        if L < 55 * k or n > L * 9 * k: continue
        ys, xs = np.where(lab[y:y + h, x:x + w] == i); gap = cv2.distanceTransform(1 - body[max(0, y - 40):y + h + 40, max(0, x - 40):x + w + 40], cv2.DIST_L2, 5); d = gap[ys + min(y, 40), xs + min(x, 40)]
        if d.std() < 3.2 * k: r.append((int(L), int(x), int(y), int(x + w), int(y + h)))
    print(p.split("/")[-1], sorted(r, reverse=True)[:8])
