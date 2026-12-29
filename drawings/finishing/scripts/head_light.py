"""head_light.py FRONT.png : signed light difference (left minus right) of the head only, mirrored around x=600; tails beside the head are left out"""
import sys, cv2, numpy as np
for p in sys.argv[1:]:
    a = cv2.imread(p, -1); m = a[..., 3] > 127; L = cv2.cvtColor(a[..., :3], cv2.COLOR_BGR2LAB)[..., 0] / 2.55
    y = np.where(m.any(1))[0]; t = y.min(); n = int((y.max() + 1 - t) * .4); m, L = m[t:t + n], L[t:t + n]
    l, r = m[:, 0:600][:, ::-1], m[:, 600:1200]; b = l & r; d = (L[:, 0:600][:, ::-1] - L[:, 600:1200])[b]
    print(p, "left-right median %.1f mean %.1f" % (np.median(d), d.mean()))
