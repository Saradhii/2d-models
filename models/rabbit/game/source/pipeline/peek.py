"""Quick grey pictures of shapes from several sides, no browser needed"""
import numpy as np, sys
from lib import *


def peek(meshes, out, yaws=(0, 35, 90, 180), colors=None, size=620, centre=(0, 0, 449), span=960, pitch=0):
    V = np.concatenate([m[0] for m in meshes]); o = np.cumsum([0] + [len(m[0]) for m in meshes]); T = np.concatenate([m[1] + o[i] for i, m in enumerate(meshes)])
    col = np.concatenate([np.tile(np.array((colors or {}).get(i, (.78, .74, .7)))[None], (len(m[1]), 1)) for i, m in enumerate(meshes)])
    N = np.concatenate([normals(*m[:2]) for m in meshes]); row = []
    for a in yaws:
        t = np.radians(a); c, s = np.cos(t), np.sin(t); q, w = np.cos(np.radians(pitch)), np.sin(np.radians(pitch)); X = V - np.array(centre)
        f = lambda X: (lambda x, f, z: np.stack([x, q * f + w * z, q * z - w * f], -1))(c * X[:, 0] + s * -X[:, 1] * -1 * -1, c * X[:, 1] + s * X[:, 0], X[:, 2])
        X = f(X); n = f(N); k = size / span
        idx, z, b = raster(np.stack([size / 2 + X[:, 0] * k, size / 2 - X[:, 2] * k, X[:, 1]], -1), T, size, size); ok = idx >= 0
        nn = (n[T[idx[ok]]] * b[ok][..., None]).sum(1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        l = np.clip(nn @ np.array([-.45, .7, .55]), 0, 1) * .8 + .2 + .12 * np.clip(nn[:, 2], -1, 1)
        im = np.full((size, size, 3), .93); c3 = col[idx[ok]] * l[:, None]; c3[nn[:, 1] < -.05] = (.9, .2, .2); im[ok] = c3; row.append(im)
    save_png(out, np.concatenate(row, 1))
