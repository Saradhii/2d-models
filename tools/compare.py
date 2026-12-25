#!/usr/bin/env python3
"""Check a picture of a 3D model against the approved drawing.

    pip install pillow numpy
    python tools/compare.py sloth front my_render.png

The render needs a transparent background. It is scaled to the drawing's height and
placed on the same ground line. Writes <render>_check.png and prints pass/fail.
"""
import argparse, json, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw

REF = pathlib.Path(__file__).resolve().parent.parent / "reference" / "characters"
# limits: outline overlap (1 = perfect), colour difference (0 = same, about 2 = just visible)
LIMITS = {"outline": 0.95, "colour": 6.0, "face": 5.0}


def box(alpha):
    y, x = np.where(alpha > 127)
    if len(x) == 0:
        sys.exit("The render is empty: no solid pixels found.")
    return x.min(), y.min(), x.max() + 1, y.max() + 1


def lab(rgb):
    c = rgb.astype(float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    t = xyz / np.array([0.9505, 1.0, 1.089])
    f = np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def soften(im, r):
    """Blur colour inside the outline only, so single hairs do not count as errors."""
    a = np.asarray(im).astype(float)
    w = a[..., 3] / 255

    def blur(m):
        n = 2 * r + 1
        for ax in (0, 1):
            pad = [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)]
            c = np.cumsum(np.pad(m, pad), ax)
            m = (np.take(c, range(n, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - n), ax)) / n
        return m

    d = np.maximum(blur(w), 1e-3)
    return np.stack([blur(a[..., i] * w) / d for i in range(3)], -1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("character", choices=sorted(d.name for d in REF.iterdir() if d.is_dir()))
    p.add_argument("view", choices=["front", "side", "back"])
    p.add_argument("render")
    p.add_argument("--as-is", action="store_true", help="render already uses the 1200x1200 reference layout")
    p.add_argument("--out")
    a = p.parse_args()

    ref = Image.open(REF / a.character / f"{a.view}.png").convert("RGBA")
    meas = json.loads((REF / a.character / "measurements.json").read_text())
    ren = Image.open(a.render)
    if "A" not in ren.getbands() and "transparency" not in ren.info:
        sys.exit("The render needs a transparent background.")
    ren = ren.convert("RGBA")
    if a.as_is:
        if ren.size != ref.size:
            sys.exit(f"--as-is needs a {ref.size[0]}x{ref.size[1]} picture, this one is {ren.size[0]}x{ren.size[1]}.")
    else:
        rb, b = box(np.asarray(ref)[..., 3]), box(np.asarray(ren)[..., 3])
        s = (rb[3] - rb[1]) / (b[3] - b[1])
        cut = ren.crop(tuple(int(v) for v in b))
        cut = cut.resize((max(1, round(cut.width * s)), rb[3] - rb[1]), Image.LANCZOS)
        ren = Image.new("RGBA", ref.size, (0, 0, 0, 0))
        ren.paste(cut, (round((rb[0] + rb[2]) / 2 - cut.width / 2), int(rb[1])))

    A, B = np.asarray(ref)[..., 3] > 127, np.asarray(ren)[..., 3] > 127
    both = A & B
    iou = both.sum() / (A | B).sum()
    d = np.linalg.norm(lab(soften(ref, 5)) - lab(soften(ren, 5)), axis=-1)
    colour = d[both].mean() if both.any() else 999.0
    res = {"outline": iou, "colour": colour}

    parts = {}
    if a.view == "front":  # eyes, nose and mouth are each scored alone; the worst one counts
        feats = meas["front_features"]
        xy = lambda v: [v["box"][:2], v["box"][2:]] if "box" in v else [v["point"]]
        f = np.linalg.norm(lab(soften(ref, 2)) - lab(soften(ren, 2)), axis=-1)
        for part in ("eye_left", "eye_right", "nose", "mouth"):
            pts = [q for n, v in feats.items() if n.startswith(part) for q in xy(v)]
            x, y = zip(*pts)
            q = (min(x) - 8, min(y) - 8, max(x) + 8, max(y) + 8)
            parts[part.replace("_", " ")] = (q, f[q[1]:q[3], q[0]:q[2]].mean())
        worst = max(parts, key=lambda k: parts[k][1])
        res["face"] = parts[worst][1]

    ok = True
    for k, v in res.items():
        good = v >= LIMITS[k] if k == "outline" else v <= LIMITS[k]
        ok &= good
        name = {"outline": "outline overlap ", "colour": "colour difference", "face": "worst face part  "}[k]
        print(f"{'PASS' if good else 'FAIL'}  {name} {v:6.3f}   (limit {'at least' if k == 'outline' else 'at most'} {LIMITS[k]})"
              + (f"  <- {worst}" if k == "face" else ""))
    print("RESULT:", "matches the drawing" if ok else "does not match yet")

    bg = Image.new("RGBA", ref.size, "#DCDCDE")
    r1, r2 = Image.alpha_composite(bg, ref).convert("RGB"), Image.alpha_composite(bg, ren).convert("RGB")
    h = np.full((*A.shape, 3), 235, np.uint8)
    t = np.clip(d / 30, 0, 1)[..., None]
    h[both] = ((1 - t) * np.array([245, 245, 245]) + t * np.array([215, 40, 30]))[both].astype(np.uint8)
    h[A & ~B], h[B & ~A] = (40, 90, 220), (240, 160, 20)
    heat = Image.fromarray(h)
    for q, v in parts.values():
        ImageDraw.Draw(heat).rectangle(q, outline="#C00" if v > LIMITS["face"] else "#080", width=3)
    W, H = ref.size
    sheet = Image.new("RGB", (W * 4, H + 40), "white")
    g = ImageDraw.Draw(sheet)
    for i, (im, txt) in enumerate([(r1, "DRAWING"), (r2, "MODEL"), (Image.blend(r1, r2, 0.5), "BOTH TOGETHER"),
                                   (heat, "red = wrong colour, blue = missing, orange = too big")]):
        sheet.paste(im, (i * W, 40))
        g.text((i * W + 20, 8), txt, fill="black", font_size=22)
    out = pathlib.Path(a.out) if a.out else pathlib.Path(a.render).with_name(pathlib.Path(a.render).stem + "_check.png")
    sheet.save(out)
    print("picture:", out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
