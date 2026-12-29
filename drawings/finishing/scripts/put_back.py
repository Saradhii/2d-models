"""put_back.py NAME-VIEW "x,y x,y x,y ..." ["..."] : inside each polygon (canvas pixels, 1200) the drawing is put back and made solid, with a smooth edge.
Option  keep=DARK|LIGHT|ANY (default ANY): only points that differ from the backdrop by more than 8 are put back for ANY."""
import sys, json, numpy as np, cv2
from PIL import Image
from polys import poly
L = "/home/ubuntu/projects/2d-models-lab/"; q = sys.argv[1]; n, v = q.rsplit("-", 1); t = json.load(open(L + f"work/{q}.place.json")); p = L + f"new/{n}/{v}.png"
s = cv2.imread(L + t["src"] if not t["src"].startswith("/") else t["src"])[..., ::-1].astype(np.float32); s = cv2.warpAffine(s, np.array([[t["k"], 0, t["x"]], [0, t["k"], t["y"]]], float), (1200, 1200), flags=cv2.INTER_LANCZOS4).clip(0, 255)
im = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32)
for g in sys.argv[2:]:
    m = poly(sys.argv[1], g)
    a = im[..., 3] / 255; w = np.maximum(a, m); need = (m * (1 - a) / np.maximum(w, 1e-4))[..., None]      # solid parts keep their colour
    im[..., :3] = im[..., :3] * (1 - need) + s * need; im[..., 3] = w * 255; print("put back", int((m > a + .02).sum()), "points")
Image.fromarray(im.round().clip(0, 255).astype(np.uint8)).save(p)
