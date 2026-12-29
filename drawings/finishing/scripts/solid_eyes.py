"""solid_eyes.py SOURCE.png CUT.png EYES.json : the eyes can never be see-through. Puts the drawing back inside each eyeball outline; then lists every hole that is left."""
import sys, json, os, numpy as np, cv2
from PIL import Image
from scipy import ndimage as nd
src, cut, ej = sys.argv[1:4]; t = json.load(open(cut + ".json")); k, dx, dy = t["k"], t["x"], t["y"]
im = np.asarray(Image.open(cut)).astype(np.float32).copy(); H, W = im.shape[:2]
if os.path.exists(ej):
    s = cv2.imread(src)[..., ::-1].astype(np.float32); s = cv2.warpAffine(s, np.array([[k, 0, dx], [0, k, dy]], float), (W, H), flags=cv2.INTER_LANCZOS4)
    for e in json.load(open(ej)):
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [(np.array(e["ball"]) * k + [dx, dy]).round().astype(np.int32)], 255); m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))); w = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), .7)
        thin = (w > .02) & (im[..., 3] < 254); n = int(thin.sum())
        c = np.clip(s, 0, 255); mix = np.where(thin, 1., 0.)[..., None]; im[..., :3] = im[..., :3] * (1 - mix) + c * mix; im[..., 3] = np.maximum(im[..., 3], w * 255); print("eye made solid, points changed:", n)
    Image.fromarray(im.round().clip(0, 255).astype(np.uint8)).save(cut)
a = im[..., 3]; lab, n = nd.label(a < 200); out = lab[0, 0]
for i, sl in enumerate(nd.find_objects(lab), 1):
    if i != out and (lab[sl] == i).sum() > 12: print(f"hole x {sl[1].start}-{sl[1].stop} y {sl[0].start}-{sl[0].stop}: {(lab[sl]==i).sum()} points (right only between arm, tail and body)")
