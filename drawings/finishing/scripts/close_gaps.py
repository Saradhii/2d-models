"""close_gaps.py NAME-VIEW : automatic. Narrow see-through spots inside the outline (pale cloth, white spots, teeth, metal) get the drawing back,
but only where the drawing is clearly brighter than the grey backdrop, so notches between dark fur strands stay open (coloured gaps: put_back.py). The lowest 40 pixels (floor shadow) are left alone."""
import sys, json, numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd
L = "/home/ubuntu/projects/2d-models-lab/"; q = sys.argv[1]; n, v = q.rsplit("-", 1); t = json.load(open(L + f"work/{q}.place.json")); p = L + f"new/{n}/{v}.png"
s = cv2.imread(L + t["src"] if not t["src"].startswith("/") else t["src"])[..., ::-1].astype(np.float32); H, W = s.shape[:2]; M = np.array([[t["k"], 0, t["x"]], [0, t["k"], t["y"]]], float)
im = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32); a = im[..., 3] / 255
inv = cv2.invertAffineTransform(M); far = cv2.warpAffine((a > .02).astype(np.float32), inv, (W, H)) < .01; far = nd.binary_erosion(far, iterations=20, border_value=1)
gy, gx = np.mgrid[0:H, 0:W]; u, w = gx / W - .5, gy / H - .5; P = np.stack([u ** i * w ** j for i in range(5) for j in range(5 - i)], -1); k = far.copy(); k[1::3] = 0; k[2::3] = 0; k[:, 1::3] = 0; k[:, 2::3] = 0
B = (P @ np.linalg.lstsq(P[k], s[k], rcond=None)[0]).astype(np.float32); D = 1.7 * (cv2.GaussianBlur(s, (0, 0), .6) - B).min(-1) / (245 - B.mean(-1))      # brighter than the backdrop in all colours: cannot be a mix of dark fur and backdrop
S, D = (cv2.warpAffine(z, M, (1200, 1200), flags=cv2.INTER_LINEAR if z.ndim == 2 else cv2.INTER_LANCZOS4) for z in (s, D)); S = S.clip(0, 255)
z = 3; r = 6 * z; el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2); A = cv2.GaussianBlur(cv2.resize(a, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC), (0, 0), 1.6); c = cv2.morphologyEx((A > .25).astype(np.uint8), cv2.MORPH_CLOSE, el); inner = cv2.resize(cv2.distanceTransform(c, cv2.DIST_L2, 5) / z, (1200, 1200), interpolation=cv2.INTER_AREA)
g = np.clip((D - .12) / .8, 0, 1) * np.clip((inner - 1.2) / 1.6, 0, 1); g = cv2.GaussianBlur(g.astype(np.float32), (0, 0), .5); g[1100:] = 0; new = np.maximum(a, g); need = (np.clip(g - a, 0, 1) / np.maximum(new, 1e-4)); need = cv2.GaussianBlur(need, (0, 0), .4)[..., None] * (g > a)[..., None]
out = im.copy(); out[..., :3] = im[..., :3] * (1 - need) + S * need; out[..., 3] = new * 255; Image.fromarray(out.round().clip(0, 255).astype(np.uint8)).save(p)
ch = (new - a) > .15; lab, m = nd.label(nd.binary_dilation(ch, iterations=3)); big = sorted(((int((ch & (lab == i + 1)).sum()), f"x{o[1].start}-{o[1].stop} y{o[0].start}-{o[0].stop}") for i, o in enumerate(nd.find_objects(lab))), reverse=True)[:8]; print("gaps closed:", int(ch.sum()), "points", big)
