"""spot.py NAME-VIEW x0 y0 x1 y1 [raw] : a piece of new/NAME/VIEW.png with a grid in canvas pixels, on dark and light, and the drawing itself at the same place -> work/spot.png"""
import sys, json, numpy as np, cv2
from PIL import Image, ImageDraw
L = "/home/ubuntu/projects/2d-models-lab/"; q = sys.argv[1]; n, v = q.rsplit("-", 1); b = list(map(int, sys.argv[2:6])); im = Image.open(L + f"new/{n}/{v}.png").convert("RGBA"); k = min(660 / (b[2] - b[0]), 1000 / (b[3] - b[1])); size = (round((b[2] - b[0]) * k), round((b[3] - b[1]) * k)); o = []
for c in ((30, 40, 35), (229, 229, 232)): g = Image.new("RGBA", im.size, c + (255,)); g.alpha_composite(im); o.append(g.convert("RGB").crop(b).resize(size, Image.LANCZOS))
t = json.load(open(L + f"work/{q}.place.json")); s = cv2.imread(L + t["src"] if not t["src"].startswith("/") else t["src"])[..., ::-1]; s = cv2.warpAffine(s, np.array([[t["k"], 0, t["x"]], [0, t["k"], t["y"]]], float), (1200, 1200), flags=cv2.INTER_LANCZOS4); o.append(Image.fromarray(s).crop(b).resize(size, Image.LANCZOS))
S = Image.new("RGB", (size[0] * 3 + 20, size[1])); st = next(z for z in (2, 5, 10, 20, 50, 100, 200) if (b[2] - b[0]) / z <= 14)
for i, z in enumerate(o):
    d = ImageDraw.Draw(z)
    for x in range(b[0] - b[0] % st + st, b[2], st): d.line(((x - b[0]) * k, 0, (x - b[0]) * k, 12 if i != 2 else size[1]), fill=(0, 170, 0)); d.text(((x - b[0]) * k + 2, 12), str(x), fill=(255, 0, 0))
    for y in range(b[1] - b[1] % st + st, b[3], st): d.line((0, (y - b[1]) * k, 12 if i != 2 else size[0], (y - b[1]) * k), fill=(0, 170, 0)); d.text((14, (y - b[1]) * k - 5), str(y), fill=(255, 0, 0))
    S.paste(z, (i * (size[0] + 10), 0))
S.save(__import__("os").environ.get("SPOT_OUT", L + "work/spot.png")); print(S.size)
