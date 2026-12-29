"""clone.py NAME-VIEW DX,DY "x,y x,y ..." : fills the polygon (canvas pixels) with the picture found DX,DY further on (fur, cloth), soft edge, solid"""
import sys, numpy as np, cv2
from PIL import Image
n, v = sys.argv[1].rsplit("-", 1); p = f"/home/ubuntu/projects/2d-models-lab/new/{n}/{v}.png"; im = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32).copy(); dx, dy = map(int, sys.argv[2].split(","))
from polys import poly
m = poly(sys.argv[1], sys.argv[3]); c = np.roll(im, (-dy, -dx), (0, 1)); a = im[..., 3] / 255; w = m + a * (1 - m); im[..., :3] = (c[..., :3] * m[..., None] + im[..., :3] * (a * (1 - m))[..., None]) / np.maximum(w, 1e-4)[..., None]; im[..., 3] = w * 255; Image.fromarray(im.round().clip(0, 255).astype(np.uint8)).save(p); print("cloned", int((m > .5).sum()), "points")
