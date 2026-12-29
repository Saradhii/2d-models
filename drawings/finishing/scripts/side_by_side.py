"""side_by_side.py NAME [FOLDER] : front (finished) | three-quarter | side | back as drawn, same height, plus the heads at large size -> work/NAME-views_raw.png"""
import sys, pathlib, numpy as np
from PIL import Image
L = pathlib.Path("/home/ubuntu/projects/2d-models-lab"); n = sys.argv[1]; src = L / (sys.argv[2] if len(sys.argv) > 2 else "cloud_in"); H = 900; t = []
def box(im):
    a = np.asarray(im.convert("RGB")).astype(int); d = np.abs(a - a[8, 8]).max(-1) > 26; d[:4] = 0; y = np.where(d.sum(1) > 3)[0]; x = np.where(d.sum(0) > 3)[0]; return x.min(), y.min(), x.max(), y.max()
f = Image.open(L / f"work/cloud_wt/drawings/recipe/refs/{n}-front.png").convert("RGB"); t.append(f)
for v in ("three_quarter", "side", "back"):
    p = src / f"{n}-{v}.png"; t.append(Image.open(p).convert("RGB") if p.exists() else Image.new("RGB", (672, 864), (60, 60, 60)))
o = []
for im in t:
    x0, y0, x1, y1 = box(im) if np.asarray(im).std() > 1 else (0, 0, *im.size); k = (H - 60) / (y1 - y0); z = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); cx = (x0 + x1) / 2 * k; w = max(640, round((x1 - x0) * k) + 40)
    c = Image.new("RGB", (w, H), im.getpixel((8, 8))); c.paste(z, (round(w / 2 - cx), round(30 - y0 * k))); o.append(c)
s = Image.new("RGB", (sum(c.width for c in o), H)); x = 0
for c in o: s.paste(c, (x, 0)); x += c.width
s.save(L / f"work/{n}-views_raw.png"); print(s.size)
