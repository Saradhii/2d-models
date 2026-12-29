"""even_head.py FRONT.png STRENGTH(0-1) [SIGMA] : bring the broad light of the head's two halves closer. Compares each area with its mirror area; fur detail stays."""
import sys, numpy as np, cv2
p, k = sys.argv[1], float(sys.argv[2]); sg = float(sys.argv[3]) if len(sys.argv) > 3 else 28
im = cv2.imread(p, -1); a = im[..., 3].astype(np.float32) / 255; lab = cv2.cvtColor(im[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
ys = np.where((a > .5).any(1))[0]; t, h = ys.min(), ys.max() - ys.min(); x = np.where((a[t:t + int(h * .4)] > .5).any(0))[0]; c = 600.
M = np.float32([[-1, 0, 2 * c], [0, 1, 0]]); flip = lambda q: cv2.warpAffine(q, M, q.shape[::-1])
w = a * flip(a); B = lambda q: cv2.GaussianBlur(q, (0, 0), sg); n = B(w) + 1e-3
fade = np.clip((t + h * .44 - np.arange(im.shape[0])) / (h * .08), 0, 1)[:, None]; L0 = lab[..., 0].copy()
prot = np.clip((L0 / 100 - .08) / .16, 0, 1) * np.clip((103 - L0) / 12, 0, 1)
for ch, s in ((0, 1), (1, .8), (2, .8)):
    q = lab[..., ch]; d = (B(q * w) - B(flip(q) * w)) / n * np.clip(n * 3, 0, 1); lab[..., ch] = q - k * .5 * s * d * fade * prot
im[..., :3] = (cv2.cvtColor(lab, cv2.COLOR_LAB2BGR).clip(0, 1) * 255 + .5).astype(np.uint8); cv2.imwrite(p, im)
