"""lids.py IN OUT DROP "cx,cy,rx,ry" ... : lower both upper lids by DROP px. Slides the real fur and lash line down over the eyeball, soft shadow below."""
import sys, numpy as np, cv2
src, dst, D, *eyes = sys.argv[1:]; D = float(D); im = cv2.imread(src).astype(np.float32); H, W = im.shape[:2]
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
for e in eyes:
    cx, cy, rx, ry = map(float, e.split(",")); B = 26                                   # B: how far above the rim the fur starts to move
    q = np.sqrt(np.clip(1 - ((X - cx) / rx) ** 2, 0, 1)); d = D * q ** 1.2; rim = cy - ry * q; new = rim + d
    t = np.clip((Y - (rim - B)) / (B + d), 0, 1); s = Y - d * t * t * (3 - 2 * t)
    lid = cv2.remap(im, X, s, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    sh = 1 - .38 * np.exp(-np.clip(Y - new, 0, None) / 5.0) * (q > 0) * np.clip(d / 6, 0, 1); ball = im * sh[..., None]
    a = np.clip(new - Y + .5, 0, 1)[..., None] ; inside = ((q > 0) & (Y > rim - B - 1) & (Y < cy + ry))[..., None]
    im = np.where(inside, lid * a + ball * (1 - a), im)
cv2.imwrite(dst, im.clip(0, 255).astype(np.uint8))
