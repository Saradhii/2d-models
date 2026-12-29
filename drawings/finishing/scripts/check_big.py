"""check_big.py NAME-VIEW ... : compare enlarged pictures with the small ones and make a sheet work/big/sheet.png (face at full size)"""
import sys, numpy as np
from PIL import Image
L = "/home/ubuntu/projects/2d-models-lab/"; T = []
for q in sys.argv[1:]:
    n, v = q.rsplit("-", 1); b = Image.open(f"{L}cloud_in/big/{q}.png"); s = Image.open(f"{L}new/{n}/{v}.png").convert("RGBA"); assert b.size == (3000, 3000) and b.mode == "RGBA", (b.size, b.mode)
    d = np.asarray(b.convert("RGBa").resize((1200, 1200), Image.LANCZOS)).astype(int); p = np.asarray(s.convert("RGBa")).astype(int); e = np.abs(d - p); B = np.asarray(b)[..., 3] > 127; y, x = np.where(B); A = p[..., 3] > 127
    print(f"{q:24s} height {y.max()+1-y.min()}  feet {y.max()+1}  mean change {e[A].mean():.2f}  worst 0.1% {np.percentile(e[A].max(-1), 99.9):.0f}  outline {(np.asarray(b.resize((1200,1200)))[...,3]>127).__xor__(A).sum()} px")
    g = Image.new("RGBA", b.size, (229, 229, 232, 255)); g.alpha_composite(b); t = y.min(); h = int((y.max() - t) * .46); X = int(np.median(np.where(B[t:t + h].any(0))[0])); T.append(g.convert("RGB").crop((X - h // 2, t - 20, X + h // 2, t - 20 + h)).resize((640, 640), Image.LANCZOS))
k = 3 if len(T) > 4 else 2; o = Image.new("RGB", (640 * k, 640 * -(-len(T) // k)), "white")
for i, t in enumerate(T): o.paste(t, (640 * (i % k), 640 * (i // k)))
o.save(f"{L}work/big/sheet.png")
