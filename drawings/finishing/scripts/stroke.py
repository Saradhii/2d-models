"""stroke.py NAME-VIEW R,G,B WIDTH "x,y x,y ..." [R,G,B WIDTH "..."] ... : paints thin solid lines (stems, whiskers, laces) on the finished picture, canvas pixels"""
import sys, numpy as np, cv2
from PIL import Image
n, v = sys.argv[1].rsplit("-", 1); p = f"/home/ubuntu/projects/2d-models-lab/new/{n}/{v}.png"; im = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32).copy(); A = sys.argv[2:]
for col, w, g in zip(A[::3], A[1::3], A[2::3]):
    P = np.array([[float(z) for z in q.split(",")] for q in g.split()]) * 8 + 4; x0, y0 = np.floor(P.min(0) / 8).astype(int) - 8; x1, y1 = np.ceil(P.max(0) / 8).astype(int) + 8; m = np.zeros(((y1 - y0) * 8, (x1 - x0) * 8), np.uint8)
    cv2.polylines(m, [(P - [x0 * 8, y0 * 8]).round().astype(np.int32)], False, 255, max(1, round(float(w) * 8))); m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 3), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; r = im[y0:y1, x0:x1]; a = r[..., 3] / 255; u = m + a * (1 - m)
    c = np.array([float(z) for z in col.split(",")]) * (1 + np.random.default_rng(1).normal(0, .04, m.shape))[..., None]; r[..., :3] = (c * m[..., None] + r[..., :3] * (a * (1 - m))[..., None]) / np.maximum(u, 1e-4)[..., None]; r[..., 3] = u * 255
Image.fromarray(im.round().clip(0, 255).astype(np.uint8)).save(p)
