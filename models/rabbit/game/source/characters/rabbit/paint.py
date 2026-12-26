"""Colours that are not simply copied: the skin without eyes and mouth, and complete eyeballs without the light spots."""
import numpy as np, cv2
from lib import *; from measure import *; import head as hd
from head import EYES, on_ball
import face as fc

ETA = np.radians(112); EN = 512                                    # eye picture: middle = middle of the iris, distance = angle


def skin_picture(d):
    """front drawing with eyes and mouth painted over by the skin next to them, so no eye white hangs on a moving lid"""
    m = np.zeros((SIZE, SIZE), bool)
    for l, w in ((EYES['R']['loop'], 1.4), (EYES['L']['loop'], 1.4), (smooth_loop(MOUTH, 260), .8)): m |= sdf_image(l) > -w
    c = d[..., :3]; s = 1
    out = cv2.inpaint((np.clip(c, 0, 1) * 255).round().astype(np.uint8), m.astype(np.uint8), 5, cv2.INPAINT_TELEA) / 255.
    return np.where(m[..., None], out, c)


def eye_picture(d, q):
    """the whole eyeball unrolled around the iris"""
    e = fc.eyeball(q); c, ax, rt, up = e['c'], e['ax'], e['rt'], e['up']; g = (np.arange(EN) + .5) / EN * 2 - 1; X, Y = np.meshgrid(g, -g); th = np.hypot(X, Y) * ETA; a = np.arctan2(Y, X)
    P = c + hd.EYE_RAD * (np.cos(th)[..., None] * ax + np.sin(th)[..., None] * (np.cos(a)[..., None] * rt + np.sin(a)[..., None] * up)); p = FR.project(P); sd = sdf_image(EYES[q]['loop'], ss=4)
    ok = (sample(sd, p[..., 0], p[..., 1]) > 3.0) & ((P - c)[..., 1] > 0); col = sample(d[..., :3], p[..., 0], p[..., 1])
    for q2, x, y, rx, ry, t in fc.GLINTS:
        if q2 == q: ok &= np.hypot(p[..., 0] - x, p[..., 1] - y) > max(rx, ry) + 2.2
    # what the drawing hides: same ring from the mirrored side, then the average of the ring
    W = ok.astype(float); mir = lambda im: im[:, ::-1]; colm, Wm = mir(col), mir(W); k = (th / ETA * EN / 2).astype(int).ravel(); n = k.max() + 1
    ring = np.stack([np.bincount(k, (W * col[..., j]).ravel(), n) for j in range(3)], -1); cnt = np.bincount(k, W.ravel(), n); good = np.nonzero(cnt > 12)[0]; ring = np.stack([np.interp(np.arange(n), good, ring[good, j] / cnt[good]) for j in range(3)], -1)
    last = good[-1] - 10; ring[last:] = ring[last - 6:last].mean(0)                                              # outside what is drawn: plain eye white
    ring = gaussian_filter(ring, (.6, 0)); base = ring[k].reshape(EN, EN, 3)
    soft = lambda w, s: gaussian_filter(w, s)
    # difference to the ring average, spread smoothly into the hidden places
    acc, w = np.zeros_like(col), np.zeros((EN, EN))
    for s_ in (4, 12, 40):
        g_ = soft(W, s_); f = np.stack([soft(W * (col - base)[..., j], s_) for j in range(3)], -1) / np.maximum(g_, 1e-4)[..., None]; t = np.clip(g_ * 3, 0, 1) * (1 - w); acc += f * t[..., None]; w += t
    fill = base + acc * .9; b = np.clip(edt(ok) / 3., 0, 1)[..., None]
    return np.clip(fill * (1 - b) + col * b, 0, 1)


def eye_look(im, t):
    """colour for (angle * cos, angle * sin)"""
    return sample(im, (t[:, 0] / ETA + 1) / 2 * EN, (1 - t[:, 1] / ETA) / 2 * EN)
