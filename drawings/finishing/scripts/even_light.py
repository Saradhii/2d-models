"""Gently even out left/right light: only the broad brightness and tint change, fur detail stays."""
import sys, numpy as np, cv2
from PIL import Image
p, k = sys.argv[1], float(sys.argv[2])
im = np.asarray(Image.open(p).convert("RGBA")).copy(); a = im[..., 3].astype(np.float32) / 255
lab = cv2.cvtColor(im[..., :3].astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
head = slice(198, 575); cx = 600
x = np.arange(1200, dtype=np.float32); t = np.clip((x - cx) / 170, -1, 1)[None, :]           # -1 left .. +1 right
y = np.arange(1200, dtype=np.float32)[:, None]; fade = 1 - np.clip((y - 560) / 260, 0, 1) * .5   # strongest on the head
shade = lab[..., 0] / 100; mid = (np.clip(4 * shade * (1 - shade), 0, 1) * .5 + .5) * np.clip((shade - .06) / .14, 0, 1)               # protect black and white
lab[..., 0] = np.clip(lab[..., 0] + k * t * fade * mid, 0, 100)
lab[..., 2] += k * .18 * t * fade * mid                                                        # right side was a little blue
rgb = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB).clip(0, 1)
im[..., :3] = (rgb * 255 + .5).astype(np.uint8); Image.fromarray(im).save(p)
