"""vfill.py IN.png OUT.png x0,y0,x1,y1 [...] : takes a small flaw out of a smooth surface of a large picture: inside each box every column goes smoothly from the rows above to the rows below, soft at the sides, with the surface's own fine grain"""
import sys, numpy as np, cv2
im = cv2.imread(sys.argv[1], -1).astype(np.float32); rng = np.random.default_rng(3)
for b in sys.argv[3:]:
    x0, y0, x1, y1 = map(int, b.split(",")); h = y1 - y0; t = cv2.GaussianBlur(im[y0 - 14:y0, x0:x1, :3].mean(0, keepdims=True), (0, 0), 2); u = cv2.GaussianBlur(im[y1:y1 + 14, x0:x1, :3].mean(0, keepdims=True), (0, 0), 2)
    s = (np.arange(h) + .5)[:, None, None] / h; s = s * s * (3 - 2 * s); f = t * (1 - s) + u * s; src = im[y1:y1 + h, x0:x1, :3]; g = src - cv2.GaussianBlur(src, (0, 0), 3); f = f + np.clip(g, -3, 3)
    m = np.minimum(np.arange(x1 - x0), np.arange(x1 - x0)[::-1]); m = np.clip(m / 10, 0, 1)[None, :, None]; im[y0:y1, x0:x1, :3] = im[y0:y1, x0:x1, :3] * (1 - m) + f * m
cv2.imwrite(sys.argv[2], im.round().clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
