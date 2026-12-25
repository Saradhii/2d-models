#!/usr/bin/env python3
"""Check the drawings of a character before anyone builds it in 3D.

    pip install pillow numpy
    python tools/check_drawings.py path/to/character_folder

Looks for front.png, side.png, back.png and three_quarter.png in the folder and checks
the things that went wrong in the first pack: background left in, cut-off parts, views
with different heights, too small, light painted from one side.
"""
import pathlib, sys
import numpy as np
from PIL import Image

NEEDED = ["front", "side", "back", "three_quarter"]
MIN_HEIGHT = 2000      # pixels, top of the character to the feet
HEIGHT_DIFF = 0.02     # views may differ this much in height
FEET_DIFF = 0.01       # feet line may move this much, as part of the picture height
LIGHT_DIFF = 7.0       # brightness of the left against the right half of the head, front view


def lab(rgb):
    c = rgb.astype(float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    t = xyz / np.array([0.9505, 1.0, 1.089])
    f = np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def main(folder):
    folder = pathlib.Path(folder)
    bad, info = [], {}

    def say(ok, text):
        print(("ok    " if ok else "FIX   ") + text)
        if not ok:
            bad.append(text)

    for v in NEEDED:
        p = folder / f"{v}.png"
        if not p.exists():
            say(False, f"{v}.png is missing")
            continue
        im = Image.open(p).convert("RGBA")
        a = np.asarray(im)
        solid = a[..., 3] > 127
        if solid.mean() > 0.95 or not solid.any():
            say(False, f"{v}: the background must be transparent")
            continue
        y, x = np.where(solid)
        x0, y0, x1, y1 = x.min(), y.min(), x.max() + 1, y.max() + 1
        H, W = solid.shape
        say(x0 > 0 and y0 > 0 and x1 < W and y1 < H, f"{v}: whole character inside the picture")
        say(y1 - y0 >= MIN_HEIGHT, f"{v}: {y1 - y0} pixels tall (at least {MIN_HEIGHT})")
        L = lab(a[y0:y1, x0:x1, :3])
        info[v] = dict(h=y1 - y0, feet=y1 / H, lab=L, s=solid[y0:y1, x0:x1])

    if "front" in info:
        f = info["front"]
        for v, i in info.items():
            if v == "front":
                continue
            d = abs(i["h"] - f["h"]) / f["h"]
            say(d <= HEIGHT_DIFF, f"{v}: same height as front (differs {d:.1%}, limit {HEIGHT_DIFF:.0%})")
            say(abs(i["feet"] - f["feet"]) <= FEET_DIFF, f"{v}: feet on the same line as front")
        n = int(f["h"] * 0.4)  # the head only: tails and bags may differ from left to right
        L, m = f["lab"][:n, :, 0], f["s"][:n]
        x = np.where(m)[1]
        x0, x1 = x.min(), x.max() + 1
        k = (x1 - x0) // 2
        L, m = L[:, x0:x1], m[:, x0:x1]
        both = m[:, :k] & m[:, ::-1][:, :k]  # each point against its mirror point
        d = abs(float(np.median(L[:, :k][both] - L[:, ::-1][:, :k][both])))
        say(d <= LIGHT_DIFF, f"front: left and right side of the head equally bright (differs {d:.1f}, limit {LIGHT_DIFF:g})")

    print("\nReady for a person to look at." if not bad else f"\n{len(bad)} thing(s) to fix.")
    print("This only finds mechanical mistakes. A person must still check that the face is cute,")
    print("and that every view shows the same character with the same clothes and colours.")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
