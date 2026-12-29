"""merge_face.py NAME X Y SIZE  EX EY ERX ERY : blend the redrawn face back, inside a soft ellipse given in full-picture pixels"""
import sys, numpy as np, cv2
n = sys.argv[1]; X, Y, S, ex, ey, rx, ry = map(int, sys.argv[2:9])
b = cv2.imread(f"out/{n}.png"); f = cv2.resize(cv2.imread(f"out/{n}_face.png"), (S, S), interpolation=cv2.INTER_AREA).astype(np.float32); o = b[Y:Y+S, X:X+S].astype(np.float32)
m = np.zeros((S, S), np.float32); cv2.ellipse(m, (ex - X, ey - Y), (rx, ry), 0, 0, 360, 1, -1); m = cv2.GaussianBlur(m, (0, 0), 8)[..., None]
ring = (m[..., 0] > .05) & (m[..., 0] < .5); print("difference along the seam (small is good): %.1f" % np.abs(o - f)[ring].mean())
f += (o - f)[ring].mean(0); b[Y:Y+S, X:X+S] = (o * (1 - m) + f * m + .5).clip(0, 255).astype(np.uint8); cv2.imwrite(f"out/{n}_merged.png", b)
