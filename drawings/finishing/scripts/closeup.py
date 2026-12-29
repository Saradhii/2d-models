"""closeup.py PICTURE.png OUT.png : the whole figure large, on dark green and on light grey. If work/NAME-VIEW.place.json exists: red ticks = pixels of the drawing (for eyes_turned.py), green ticks = canvas pixels (for put_back.py, spot.py)"""
import sys, os, json, numpy as np
from PIL import Image, ImageDraw
im = Image.open(sys.argv[1]).convert("RGBA"); a = np.asarray(im)[..., 3] > 20; y = np.where(a.any(1))[0]; x = np.where(a.any(0))[0]; x0, x1, y0, y1 = max(0, x.min() - 8), x.max() + 8, max(0, y.min() - 8), y.max() + 8
k = min(1900 / (y1 - y0), 985 / (x1 - x0)); t = []; p = os.path.abspath(sys.argv[1]).split("/"); pj = f"/home/ubuntu/projects/2d-models-lab/work/{p[-2]}-{p[-1][:-4]}.place.json"; w, h = round((x1 - x0) * k), round((y1 - y0) * k)
for c in ((30, 40, 35), (229, 229, 232)):
    b = Image.new("RGBA", im.size, c + (255,)); b.alpha_composite(im); t.append(b.crop((x0, y0, x1, y1)).convert("RGB").resize((w, h), Image.LANCZOS))
if os.path.exists(pj):
    j = json.load(open(pj))
    for z, f, o, c in ((t[0], j["k"], (j["x"], j["y"]), (255, 90, 90)), (t[1], 1, (0, 0), (0, 140, 0))):
        d = ImageDraw.Draw(z)
        for n in range(0, 1200, 50):
            X = (n * f + o[0] - x0) * k; Y = (n * f + o[1] - y0) * k
            if 0 < X < w: d.line((X, 0, X, 8), fill=c); d.text((X + 2, 0), str(n), fill=c)
            if 0 < Y < h: d.line((0, Y, 8, Y), fill=c); d.text((10, Y - 5), str(n), fill=c)
s = Image.new("RGB", (w * 2 + 10, h)); s.paste(t[0], (0, 0)); s.paste(t[1], (w + 10, 0)); s.save(sys.argv[2]); print(s.size, "scale %.2f, corner %d %d" % (k, x0, y0))
