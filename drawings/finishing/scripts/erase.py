"""erase.py NAME-VIEW "x,y x,y x,y ..." ["..."] : makes everything inside the polygons (canvas pixels) see-through, with a smooth edge"""
import sys, numpy as np, cv2
from PIL import Image
from polys import poly
n, v = sys.argv[1].rsplit("-", 1); p = f"/home/ubuntu/projects/2d-models-lab/new/{n}/{v}.png"; im = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32).copy()
for g in sys.argv[2:]:
    m = poly(sys.argv[1], g)
    b = im[..., 3].copy(); im[..., 3] *= 1 - m; print("erased", int(((b - im[..., 3]) > 60).sum()), "points")
Image.fromarray(im.round().clip(0, 255).astype(np.uint8)).save(p)
