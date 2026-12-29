"""polygon mask on the canvas; a polygon that starts with d: is given in pixels of the drawing"""
import json, numpy as np, cv2
def pts(q, g):
    d = g.startswith("d:"); P = np.array([[float(z) for z in w.split(",")] for w in g.replace("d:", "").split()])
    if d: t = json.load(open(f"/home/ubuntu/projects/2d-models-lab/work/{q}.place.json")); P = P * t["k"] + [t["x"], t["y"]]
    return P
def poly(q, g, soft=2.6):
    m = np.zeros((4800, 4800), np.uint8); cv2.fillPoly(m, [(pts(q, g) * 4).round().astype(np.int32)], 255); return cv2.resize(cv2.GaussianBlur(m, (0, 0), soft), (1200, 1200), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
