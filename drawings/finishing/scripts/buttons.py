import numpy as np, cv2
im = cv2.imread("work/merged.png"); H, W = im.shape[:2]
m = np.zeros((H, W), np.uint8)
cv2.ellipse(m, (608, 765), (9, 12), 0, 0, 360, 255, -1); cv2.ellipse(m, (286, 770), (9, 9), 0, 0, 360, 255, -1)
fill = cv2.inpaint(im, m, 5, cv2.INPAINT_TELEA).astype(np.float32)
for y in range(750, 781):                                   # right pocket: continue the dark denim beside the button, not the tail
    c = im[y, 594:598].astype(np.float32).mean(0); fill[y, 597:620] = np.where(m[y, 597:620, None] > 0, c, fill[y, 597:620])
fill[748:783, 594:621] = np.where(m[748:783, 594:621, None] > 0, cv2.GaussianBlur(fill, (0, 0), 1.5)[748:783, 594:621], fill[748:783, 594:621])
src = im[800:900, 480:580].astype(np.float32); grain = src - cv2.GaussianBlur(src, (0, 0), 3)      # real denim weave from the leg
g = np.zeros_like(fill); g[740:800, 590:630] = grain[10:70, 10:50]; g[740:800, 268:308] = grain[30:90, 40:80]
a = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), .8)[..., None]
out = (im * (1 - a) + (fill + .8 * g) * a).clip(0, 255).astype(np.uint8)
cv2.imwrite("out/D_front.png", out)
cv2.imwrite("work/waist2.png", cv2.resize(out[700:840, 250:650], None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC))
