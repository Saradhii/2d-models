"""detint.py IN.png OUT.png "poly in drawing px" sampleX,sampleY[,r] [strength] ... : takes a coloured reflection out of fur: inside the polygon (soft edge) the colour (not the brightness) becomes that of the sample place"""
import sys, numpy as np, cv2
im = cv2.imread(sys.argv[1], -1); lab = cv2.cvtColor(im[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB); A = sys.argv[3:]
while A:
    P = np.array([[float(z) for z in w.split(",")] for w in A.pop(0).split()]); s = [int(float(z)) for z in A.pop(0).split(",")]; r = s[2] if len(s) > 2 else 12; k = float(A.pop(0)) if A and A[0].replace(".", "", 1).isdigit() else 1.
    m = np.zeros(im.shape[:2], np.uint8); cv2.fillPoly(m, [P.round().astype(np.int32)], 255); m = cv2.GaussianBlur(m, (0, 0), 7).astype(np.float32) / 255 * k; q = lab[s[1] - r:s[1] + r, s[0] - r:s[0] + r].reshape(-1, 3).mean(0); low = cv2.GaussianBlur(lab, (0, 0), 6)
    for c in (1, 2): lab[..., c] += (q[c] * np.clip(low[..., 0] / q[0], .6, 1.4) - low[..., c]) * m
out = im.copy(); out[..., :3] = (cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255).round().clip(0, 255); cv2.imwrite(sys.argv[2], out)
