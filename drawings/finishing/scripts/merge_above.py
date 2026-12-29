"""merge_above.py NAME X Y SIZE FEATHER "x,y x,y ..." : take the redrawn face (out/NAME_face.png) for everything above this line (left to right, full-picture pixels), keep the original below it -> out/NAME_merged.png"""
import sys, numpy as np, cv2
n = sys.argv[1]; X, Y, S = map(int, sys.argv[2:5]); fe = float(sys.argv[5]); q = np.array([[float(v) for v in t.split(",")] for t in sys.argv[6].split()])
b = cv2.imread(f"out/{n}.png").astype(np.float32); o = b[Y:Y+S, X:X+S].copy(); f = cv2.resize(cv2.imread(f"out/{n}_face.png"), (S, S), interpolation=cv2.INTER_AREA).astype(np.float32)
yy, xx = np.mgrid[0:S, 0:S]; m = (yy + Y < np.interp(xx + X, q[:, 0], q[:, 1])).astype(np.float32); m[:3] = 0; m[:, :3] = 0; m[:, -3:] = 0; m = cv2.GaussianBlur(m, (0, 0), fe)[..., None]
s = (m[..., 0] > .1) & (m[..., 0] < .9); print("difference along the seam: %.1f" % np.abs(o - f)[s].mean())
b[Y:Y+S, X:X+S] = o * (1 - m) + f * m; cv2.imwrite(f"out/{n}_merged.png", b.clip(0, 255).astype(np.uint8))
