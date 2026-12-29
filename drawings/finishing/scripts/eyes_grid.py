import sys
from PIL import Image, ImageDraw
src, out, *b = sys.argv[1:]; x0, y0, x1, y1 = map(int, b); k = 10
im = Image.open(src).convert("RGB").crop((x0, y0, x1, y1)).resize(((x1 - x0) * k, (y1 - y0) * k), Image.LANCZOS); d = ImageDraw.Draw(im)
for x in range(x0 - x0 % 10 + 10, x1, 10): d.line(((x - x0) * k, 0, (x - x0) * k, im.height), fill=(0, 255, 0) if x % 50 == 0 else (0, 110, 0)); d.text(((x - x0) * k + 2, 2), str(x), fill=(255, 0, 0))
for y in range(y0 - y0 % 10 + 10, y1, 10): d.line((0, (y - y0) * k, im.width, (y - y0) * k), fill=(0, 255, 0) if y % 50 == 0 else (0, 110, 0)); d.text((2, (y - y0) * k + 2), str(y), fill=(255, 0, 0))
im.save(out)
