"""cutout.py IN.png OUT.png : remove the plain backdrop, keep fine fur edges, place on the repo's canvas."""
import sys, numpy as np, cv2, onnxruntime as ort
from PIL import Image
from scipy import ndimage as ni
from pymatting import estimate_alpha_cf, estimate_foreground_ml
src, dst = sys.argv[1:3]
im = Image.open(src).convert("RGB"); W, H = im.size
S = 1024
x = (np.asarray(im.resize((S, S), Image.LANCZOS), np.float32) / 255 - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
o = ort.SessionOptions(); o.intra_op_num_threads = 2
s = ort.InferenceSession("matte/birefnet_lite.onnx", o, providers=["CPUExecutionProvider"])
m = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[-1].squeeze()
if m.min() < 0 or m.max() > 1: m = 1 / (1 + np.exp(-m))
m = cv2.resize(m.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC).clip(0, 1)
lab, n = ni.label(m > .5); big = 1 + np.argmax(ni.sum(m > .5, lab, range(1, n + 1))); body = lab == big
I = np.asarray(im, np.float64) / 255
d = ni.distance_transform_edt(body); e = ni.distance_transform_edt(~body)
feet = np.where(body.any(1))[0].max()
tri = np.full((H, W), .5); tri[d > 7] = 1; tri[e > 15] = 0
low = np.arange(H)[:, None] > feet - 90          # soles: narrow band so the floor shadow stays out
tri[low & (e > 3)] = 0; tri[low & (d > 3)] = 1
# the backdrop is smooth: fit it, then mark enclosed gaps (arm/body, between legs) as backdrop too
gy, gx = np.mgrid[0:H, 0:W]; u, v = gx / W - .5, gy / H - .5
P = np.stack([u ** i * v ** j for i in range(5) for j in range(5 - i)], -1); k = (e > 25); q = np.zeros((H, W), bool); q[::4, ::4] = 1
B = P @ np.linalg.lstsq(P[k & q], I[k & q], rcond=None)[0]
D = np.abs(I - B).max(-1); sat = I.max(-1) - I.min(-1)
gap = (m < .3) & (sat < .06) & (D < .12) & ~low
gap = ni.binary_opening(gap, iterations=1); tri[gap & (tri == .5) & (e > 1.5)] = 0
a = estimate_alpha_cf(I, tri)
a = np.where(low, np.minimum(a, np.clip(m * 1.05, 0, 1)), a)
# where cloth or fur has nearly the backdrop's colour, colour cannot decide: follow the shape model's smooth edge there
w = np.clip((.13 - D) / .05, 0, 1) * np.clip((.09 - sat) / .04, 0, 1); w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 2) * (tri == .5)
ms = cv2.GaussianBlur(m, (0, 0), .8); ms = np.clip((ms - .3) / .4, 0, 1); a = a * (1 - w) + ms * w
a = np.clip((a - .04) / .92, 0, 1)
F = estimate_foreground_ml(I, a)
rgba = (np.dstack([F, a]).clip(0, 1) * 255 + .5).astype(np.uint8)
ys, xs = np.where(a > .5); y1 = ys.max() + 1; cx = (xs.min() + xs.max() + 1) / 2
C = 1200; out = Image.new("RGBA", (C, C)); art = Image.fromarray(rgba)
yt = ys.min(); hh = y1 - yt; ref = np.where((a[yt:yt + int(hh * .2)] > .5).any(0))[0]; cx = (ref.min() + ref.max()) / 2    # top of the head in the middle, tails do not count
cx = float(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] else cx                                                      # or a given middle, for a tail as high as the head
k = float(sys.argv[3]) * 10.52 / (y1 - ys.min()) if len(sys.argv) > 3 else 1      # family height, in % of the fox
if k != 1:
    pm = np.asarray(art, np.float32) / 255; pm[..., :3] *= pm[..., 3:]; pm = cv2.resize(pm, None, fx=k, fy=k, interpolation=cv2.INTER_LANCZOS4 if k > 1 else cv2.INTER_AREA).clip(0, 1)
    pm[..., :3] /= np.maximum(pm[..., 3:], 1e-4); art = Image.fromarray((pm.clip(0, 1) * 255 + .5).astype(np.uint8)); y1 = np.where((pm[..., 3] > .5).any(1))[0].max() + 1; cx *= k
print("scaled by %.2f" % k)
out.paste(art, (round(C / 2 - cx), 1140 - y1)); out.save(dst)
import json; open(dst + '.json', 'w').write(json.dumps(dict(k=k, x=round(C / 2 - cx), y=int(1140 - y1))))      # drawing pixel * k + (x, y) = canvas pixel
A = np.asarray(out)[..., 3] > 127; yy, xx = np.where(A)
h = yy.max() + 1 - yy.min(); print("size on canvas: height %d px, width %d px, feet y=%d, margins L%d R%d T%d" % (h, xx.max() + 1 - xx.min(), yy.max() + 1, xx.min(), C - xx.max() - 1, yy.min()))
print("height vs fox (1052): %.0f%%" % (h / 10.52))
