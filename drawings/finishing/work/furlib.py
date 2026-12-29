"""furlib.py : small helpers to paint fur into a drawing before the cut-out (used by work/*_fix.py)"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
def load(p): return np.asarray(Image.open(p).convert('RGB')).astype(float)
def save(b, p): Image.fromarray(np.clip(b, 0, 255).astype('uint8')).save(p)
def mask(shape, poly, blur, k=4):
    H, W = shape[:2]; m = Image.new('L', (W*k, H*k)); ImageDraw.Draw(m).polygon([(x*k, y*k) for x, y in poly], fill=255); return (np.asarray(m.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(blur))).astype(float)/255)[..., None]
def low(x, s): return np.asarray(Image.fromarray(np.clip(x, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(s))).astype(float)
_f = load('/home/ubuntu/projects/2d-models-lab/cloud_in/fawn-back.png')[225:425, 345:555]
def fur(shape, cx, cy, size, angle, strength=1.0, scale=1.0):
    """layer of brightness factors: fur strokes hanging down (angle 0), turned counter-clockwise by angle (90 = to the right, 180 = up), centred at cx, cy"""
    H, W = shape[:2]; f = _f.mean(2)/low(_f, 12).mean(2); f = np.pad(f, 120, mode='reflect'); g = Image.fromarray((np.clip(f, 0, 2)*127).astype('uint8'))
    if scale != 1: g = g.resize((round(g.width*scale), round(g.height*scale)), Image.LANCZOS)
    g = np.asarray(g.rotate(angle, Image.BICUBIC)).astype(float)/127; h, w = g.shape; g = g[h//2-size:h//2+size, w//2-size:w//2+size]; o = np.ones((H, W)); y0, x0 = cy-size, cx-size
    o[max(y0, 0):y0+2*size, max(x0, 0):x0+2*size] = g[max(-y0, 0):, max(-x0, 0):][:H-max(y0, 0), :W-max(x0, 0)]; return (1+(o-1)*strength)[..., None]
