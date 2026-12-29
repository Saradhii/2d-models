import numpy as np, cv2
b = cv2.imread("out/B_front.png"); f = cv2.resize(cv2.imread("out/C_face.png"), (432, 432), interpolation=cv2.INTER_AREA)
X, Y = 228, 140
old = b[Y:Y+432, X:X+432].astype(np.float32); new = f.astype(np.float32)
print("mean difference on untouched forehead:", np.abs(old - new)[60:110, 150:280].mean().round(2), " mouth:", np.abs(old - new)[290:335, 170:260].mean().round(2))
m = np.zeros((432, 432), np.float32)
cv2.ellipse(m, (216, 245), (125, 118), 0, 0, 360, 1, -1); m = cv2.GaussianBlur(m, (0, 0), 9)[..., None]
out = b.copy(); out[Y:Y+432, X:X+432] = (old * (1 - m) + new * m + .5).astype(np.uint8)
cv2.imwrite("work/merged.png", out)
cv2.imwrite("work/waist.png", cv2.resize(out[700:840, 250:650], None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC))
