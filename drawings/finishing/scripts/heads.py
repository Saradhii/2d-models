"""heads.py PICTURE x y w ... : square pieces of drawings next to each other, 800 high -> work/heads.png"""
import sys
from PIL import Image, ImageDraw
a = sys.argv[1:]; o = []
for i in range(0, len(a), 4):
    x, y, w = map(int, a[i + 1:i + 4]); im = Image.open(a[i]).convert("RGB").crop((x, y, x + w, y + w)).resize((800, 800), Image.LANCZOS); d = ImageDraw.Draw(im); st = 10 if w <= 160 else 20 if w < 320 else 50
    for q in range(x - x % st + st, x + w, st): d.line(((q - x) * 800 / w, 0, (q - x) * 800 / w, 10), fill=(255, 0, 0)); d.text(((q - x) * 800 / w + 2, 10), str(q), fill=(255, 0, 0))
    for q in range(y - y % st + st, y + w, st): d.line((0, (q - y) * 800 / w, 10, (q - y) * 800 / w), fill=(255, 0, 0)); d.text((12, (q - y) * 800 / w - 5), str(q), fill=(255, 0, 0))
    o.append(im)
s = Image.new("RGB", (810 * len(o), 800)); [s.paste(z, (810 * i, 0)) for i, z in enumerate(o)]; s.save(__import__("os").environ.get("HEADS_OUT", "/home/ubuntu/projects/2d-models-lab/work/heads.png")); print(s.size)
