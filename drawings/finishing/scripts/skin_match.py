"""skin_match.py IN OUT FRONT  hue_lo,hue_hi(deg, may wrap) satmin,satmax  valmin x0,y0,x1,y1(sample in IN) X0,Y0,X1,Y1(sample in FRONT) [strength]: brings one skin colour of a view to the front's (mean of the samples), all other colours stay"""
import sys, numpy as np, cv2
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).astype(np.float32).copy(); f = np.asarray(Image.open(sys.argv[3]).convert("RGBA").resize((1200, 1200), Image.LANCZOS)).astype(np.float32)
h0, h1 = map(float, sys.argv[4].split(",")); s0, s1 = map(float, sys.argv[5].split(",")); v0 = float(sys.argv[6]); A = list(map(int, sys.argv[7].split(","))); B = list(map(int, sys.argv[8].split(","))); k = float(sys.argv[9]) if len(sys.argv) > 9 else 1
def mask(i):
    H = cv2.cvtColor(i[..., :3] / 255, cv2.COLOR_RGB2HSV); h, s, v = H[..., 0], H[..., 1], H[..., 2] * 255
    d = (h - h0) % 360; w = (h1 - h0) % 360; mh = np.clip((np.minimum(d, w - d) + 6) / 6, 0, 1) * (d <= w + 6); return mh * np.clip((s - s0) / .04, 0, 1) * np.clip((s1 - s) / .06, 0, 1) * np.clip((v - v0) / 25, 0, 1)
def lin(i, b, m): p = i[b[1]:b[3], b[0]:b[2]]; w = (m[b[1]:b[3], b[0]:b[2]] * (p[..., 3] > 250))[..., None]; return (p[..., :3] * w).sum((0, 1)) / w.sum()
ma, mf = mask(a), mask(f); p, q = lin(a, A, ma), lin(f, B, mf); print("view", p.round(), "front", q.round(), "share", ma[a[..., 3] > 250].mean().round(3))
g = (q / p); m = cv2.GaussianBlur(ma, (0, 0), 1.2)[..., None] * k; x = a[..., :3] / 255; e = np.log(np.clip(q / 255, .05, .98)) / np.log(np.clip(p / 255, .05, .98)); y = np.power(np.clip(x, 1e-4, 1), e); a[..., :3] = (x * (1 - m) + y * m) * 255      # curve per colour, so light places do not burn out
Image.fromarray(a.round().clip(0, 255).astype(np.uint8)).save(sys.argv[2])
