"""publish.py [NAME "what he/she is" "note"]  : copy finished pictures into the repo, rebuild the line-up and the gallery page.
publish.py --take NAME ...                  : only copy the pictures of these characters that are already described, then rebuild.
A picture is taken from cloud_in/big/NAME-VIEW.png (3000 x 3000) if it is there, else from new/NAME/VIEW.png."""
import sys, json, pathlib, shutil, numpy as np
from PIL import Image, ImageDraw, ImageFont
L = pathlib.Path("/home/ubuntu/projects/2d-models-lab"); R = L / "repo"; rev = R / "reference/gallery"; rev.mkdir(exist_ok=True)
VIEWS = ["front", "three_quarter", "side", "back"]; LABEL = {"front": "Front", "three_quarter": "Three-quarter", "side": "Side", "back": "Back"}
db = L / "new/done.json"; done = json.loads(db.read_text()) if db.exists() else {}
sheets = sys.argv[2:] if sys.argv[1:2] == ["--sheets"] else []         # first five: only the gallery sheet, the pictures are placed by publish_five.py
if sheets: names = []
elif sys.argv[1:2] == ["--take"]: names = sys.argv[2:]
elif len(sys.argv) >= 4: names = [sys.argv[1]]; done[names[0]] = dict(what=sys.argv[2], note=sys.argv[3]); db.write_text(json.dumps(done, indent=1))
else: names = []
grey = (229, 229, 232, 255); C = R / "reference/characters"
def load(n, v="front"):                                       # always on the 1200 canvas, for the overview pictures
    im = Image.open(C / n / f"{v}.png").convert("RGBA")
    return im if im.width == 1200 else im.convert("RGBa").resize((1200, 1200), Image.LANCZOS).convert("RGBA")
def cut(n, v="front"):
    im = load(n, v); a = np.asarray(im)[..., 3] > 127; y, x = np.where(a); return im, x.min(), x.max() + 1, y.min(), y.max() + 1
def views(n): return [v for v in VIEWS if (C / n / f"{v}.png").exists()]
def turnaround(n):
    c = [cut(n, v) for v in views(n)]; gap = 70; f = ImageFont.load_default(34); W = sum(q[2] - q[1] for q in c) + gap * (len(c) + 1); o = Image.new("RGBA", (W, 1250), grey); d = ImageDraw.Draw(o); x = gap
    for v, (im, a, b, t, u) in zip(views(n), c): w = b - a; o.alpha_composite(im.crop((a, 0, b, 1200)), (x, 0)); d.text((x + (w - d.textlength(LABEL[v], font=f)) / 2, 1180), LABEL[v], fill=(50, 50, 60), font=f); x += w + gap
    return o.convert("RGB")
for n in names:
    dst = C / n; dst.mkdir(exist_ok=True)
    for v in VIEWS:
        s = next((p for p in (L / f"cloud_in/big/{n}-{v}.png", L / f"new/{n}/{v}.png") if p.exists()), None)
        if s: shutil.copy(s, dst / f"{v}.png")
    im = load(n); b = Image.new("RGBA", im.size, grey); b.alpha_composite(im); b.convert("RGB").save(rev / f"{n}.jpg", quality=92)
    if len(views(n)) > 1: turnaround(n).save(rev / f"{n}-views.jpg", quality=90)
for n in sheets: turnaround(n).save(rev / f"{n}-views.jpg", quality=90)
def row(names, new):
    FH, top, gap = 1052, 130, 70; base = top + FH; c = [cut(n) for n in names]
    W = sum(q[2] - q[1] + 28 for q in c) + gap * (len(c) + 1) + 40; o = Image.new("RGBA", (W, base + 130), grey); d = ImageDraw.Draw(o); f = ImageFont.load_default(44); s = ImageFont.load_default(26)
    for p in range(0, 101, 10):
        y = base - FH * p // 100; big = p in (0, 100); d.line((90, y, W - 20, y), fill=(150, 150, 165) if big else (205, 205, 212), width=3 if big else 2); d.text((10, y - 15), f"{p}%", fill=(100, 100, 115), font=s)
    x = gap + 40
    for n, (im, a, b_, t, u) in zip(names, c):
        w = b_ - a + 28; o.alpha_composite(im.crop((a - 14, 0, b_ + 14, 1200)), (x, base - 1140)) if base >= 1140 else None
        l = n.replace("-", " ").capitalize() + (" (new)" if n in new else ""); d.text((x + (w - d.textlength(l, font=f)) / 2, base + 45), l, fill=(50, 50, 60), font=f); x += w + gap
    return o.convert("RGB")
old = ["rabbit", "dog", "fox", "bison", "sloth"]; new = list(done); everyone = old + new
rows = [row(everyone[i:i + 6], new) for i in range(0, len(everyone), 6)]; W = max(r.width for r in rows)
sheet = Image.new("RGB", (W, sum(r.height for r in rows)), grey[:3]); y = 0
for r in rows: sheet.paste(r, (0, y)); y += r.height
if sheet.width > 3200: sheet = sheet.resize((3200, sheet.height * 3200 // sheet.width), Image.LANCZOS)
sheet.save(rev / "everyone.jpg", quality=90)
size = {n: Image.open(C / n / "front.png").width for n in new}; full = [n for n in new if len(views(n)) == 4]; large = [n for n in new if size[n] == 3000]
nice = lambda q: ", ".join(n.replace("-", " ") for n in q)
state = (f"All four views (front, three-quarter, side, back) are ready for: {nice(full)}. The others have the front view so far." if len(full) < len(new) else "All of them have four views: front, three-quarter, side and back.") if full else "Only the front view is drawn so far."
md = ["# New characters", "", "New characters that join the first five. " + state,
      ("The pictures without background are 3000 x 3000 pixels." if len(large) == len(new) else f"Pictures at 3000 x 3000 pixels: {len(large)} of {len(new)} characters.") + " The rules are in [`new-character/README.md`](../new-character/README.md).", "", "![Everyone together](everyone.jpg)", ""]
for n, v in done.items():
    pic = f"{n}-views.jpg" if (rev / f"{n}-views.jpg").exists() else f"{n}.jpg"; files = ", ".join(f"[`{q}.png`](../characters/{n}/{q}.png)" for q in views(n))
    md += [f"## {n.replace('-', ' ').capitalize()}", "", v["what"], "", *([v["note"], ""] if v["note"] else []), f"![{n}]({pic})", "", f"Without background: {files}", ""]
five = [n for n in old if (rev / f"{n}-views.jpg").exists()]
if five:
    md += ["# The first five", "", "The original characters, now also with a three-quarter view. The 1200 x 1200 pictures are the reference for the measurements; `large/` has the same views at 3000 x 3000.", ""]
    for n in five: md += [f"## {n.capitalize()}", "", f"![{n}]({n}-views.jpg)", "", "Without background: " + ", ".join(f"[`{q}.png`](../characters/{n}/{q}.png)" for q in views(n)) + f", [`large/`](../characters/{n}/large)", ""]
(rev / "README.md").write_text("\n".join(md)); print(len(done), "characters in the gallery,", len(large), "at 3000 px, all four views:", full, "; heights in % of the fox:", {n: f"{(cut(n)[4]-cut(n)[3])/10.52:.0f}%" for n in (names or new)})
