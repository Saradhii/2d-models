"""fur_edge.py IN OUT [REACH=5] [LOW=.12] [HUE=0] [BOX=x0,y0,x1,y1 ...] : for long fluffy fur. Keeps every hair, but gives the see-through tips and the pale rim (backdrop grey) the colour of the fur just inside.
REACH: how deep (px) a pale rim is looked for. LOW: see-through haze below this is dropped. HUE: Lab hue angle in degrees that parts two fur colours (lion: 58, red mane | yellow fur), so each takes colour only from its own kind; REACH then counts for the first kind, the second gets 3.
BOX: only inside these boxes (sequins, zips and other shiny things elsewhere stay as they are)."""
import sys, cv2, numpy as np
box = [t for t in sys.argv[3:] if "," in t]; v = [float(t) for t in sys.argv[3:] if "," not in t]; reach, low, hue = v + [5, .12, 0][len(v):]
im = cv2.imread(sys.argv[1], -1).astype(np.float32); a = im[..., 3] / 255; c = im[..., :3]; G = lambda q, s: cv2.GaussianBlur(q, (0, 0), s); lab = cv2.cvtColor(c / 255, cv2.COLOR_BGR2LAB)
ang = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])); chroma = np.hypot(lab[..., 1], lab[..., 2]); D = cv2.distanceTransform((a > .9).astype(np.uint8), cv2.DIST_L2, 5)
def carry(sel, reach):
    core = ((D > reach) & (a > .97) & sel).astype(np.float32); done = np.zeros_like(a); acc = np.zeros_like(c)
    for s in (1.5, 3, 6, 12, 24): w = G(core, s); q = G(c * core[..., None], s) / (w[..., None] + 1e-6); k = np.clip(w / .05, 0, 1) * (1 - done); acc += q * k[..., None]; done += k
    return np.where(done[..., None] > .5, acc / np.maximum(done, 1e-3)[..., None], c), done
if hue: (r0, d0), (r1, d1) = carry((ang < hue) & (chroma > 25), reach), carry((ang >= hue) & (chroma > 15), 3); red = G(((ang < hue - 6) & (chroma > 5)).astype(np.float32), 1.2)[..., None]; red = np.clip((red - .3) / .3, 0, 1); acc = r0 * red + r1 * (1 - red); reach = 3 + (reach - 3) * red[..., 0]
else: acc = carry(np.ones_like(a, bool), reach)[0]
sat = lambda q: q.max(-1) - q.min(-1); pale = np.clip((sat(acc) - sat(c) - 8) / 25, 0, 1) * (sat(acc) > 30) * np.clip((reach + 1 - D) / 2, 0, 1)      # greyer than the fur inside
w = np.maximum(np.clip((.95 - a) / .25, 0, 1), pale); w = np.maximum(w, G(w, .7)) * (a > 0); B = np.zeros_like(a) if box else np.ones_like(a)
for t in box: x0, y0, x1, y1 = map(int, t.split(",")); B[y0:y1, x0:x1] = 1
B = G(B, 3); w = w * B; L = lambda q: q.mean(-1, keepdims=True); detail = np.clip(L(c) / np.maximum(L(G(c, 2.5)), 1), .8, 1.1)                       # keeps the hair strands visible
r = c * (1 - w[..., None]) + acc * detail * w[..., None]; a = a * (1 - B) + np.clip((a - low) / (1 - low), 0, 1) * B; o = np.dstack([r, a * 255]); o[a <= 0] = 0
cv2.imwrite(sys.argv[2], o.clip(0, 255).round().astype(np.uint8)); print("tips recoloured:", int((w > .3).sum()))
