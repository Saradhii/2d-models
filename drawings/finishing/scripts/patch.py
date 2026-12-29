"""patch.py NAME-VIEW R,G,B "x,y x,y ..." [SHADE "x0,y0 x1,y1"] : fills a polygon (canvas pixels) with a cloth or skin colour and fine grain, soft edge, solid. SHADE: up to so much darker from point 0 to point 1 (for example .15)"""
import sys, numpy as np, cv2
from PIL import Image
from polys import poly
n, v = sys.argv[1].rsplit("-", 1); p = f"/home/ubuntu/projects/2d-models-lab/new/{n}/{v}.png"; im = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32).copy(); col = np.array([float(z) for z in sys.argv[2].split(",")]); pts = lambda g: np.array([[float(z) for z in w.split(",")] for w in g.split()])
m = poly(sys.argv[1], sys.argv[3])
g = cv2.GaussianBlur(np.random.default_rng(1).normal(0, 1, (1200, 1200)).astype(np.float32), (0, 0), .8) * 3; c = np.repeat(col[None, None], 1200, 0).repeat(1200, 1) + g[..., None]
if len(sys.argv) > 4:
    s = float(sys.argv[4]); (ax, ay), (bx, by) = pts(sys.argv[5]); Y, X = np.mgrid[0:1200, 0:1200]; t = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1); c *= (1 - s * t)[..., None]
a = im[..., 3] / 255; w = m + a * (1 - m); im[..., :3] = (c * m[..., None] + im[..., :3] * (a * (1 - m))[..., None]) / np.maximum(w, 1e-4)[..., None]; im[..., 3] = w * 255; Image.fromarray(im.round().clip(0, 255).astype(np.uint8)).save(p); print("patched", int((m > .5).sum()), "points")
