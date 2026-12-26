"""Step 1: put all shapes together and slide their outlines onto the front drawing."""
import numpy as np, pickle, os
from lib import *; from measure import *; import parts as p, head as hd
from parts import pull_front


def profile(V, T):
    """the smooth head gets back the sharp things of the side drawing: tip of the nose, upper lip hanging over, chin"""
    p = np.array(PROFILE[:27], float); z, f = (449 + 662.5 - side_y(p[:, 1]))[::-1], (p[:, 0] - 600)[::-1]; k = p[::-1, 0] > 700; zz = np.arange(560, 800, 1.); goal = gaussian_filter(np.interp(zz, z[k], f[k]), 1.6)
    i, d, b = raster(FR.project(V), T); m = V[:, 1] > 60; pz = np.stack([np.full(len(zz), 1.2), np.zeros(len(zz)), zz], -1)
    for _ in range(3):
        n = m & (np.abs(V[:, 0] - 1.2) < 7); o = np.argsort(V[n][:, 2]); ours = gaussian_filter(np.interp(zz, V[n][o][:, 2], V[n][o][:, 1]), 1.2); dl = (goal - ours) * sstep(562, 590, zz) * sstep(798, 745, zz); w = np.interp(zz, [570, 600, 612, 640, 655, 700, 760], [52, 48, 46, 44, 30, 40, 60]); q = V[:, 2]; V = V.copy(); V[:, 1] += np.where(m, np.interp(q, zz, dl) * np.exp(-((V[:, 0] - 1.2) / np.interp(q, zz, w)) ** 2), 0)
    return V


def assemble(verbose=True):
    P, X = {}, {}; say = lambda n, v: verbose and print(f'  {n}: outline match {v:.3f}')
    V, T = hd.build(); V, q = pull_front(V, T, smooth_loop(HEAD, 500), reach=55, rounds=5); V = smooth_mesh(V, T, 8, keep=sstep(150, 215, V[:, 1])); V = profile(V, T); say('head', q); P['head'] = (V, T)
    e = p.ear(); f = p.flip(*e)
    for n, m, o in (('earR', e, p.EAR_R), ('earL', f, p.EAR_L)): V, q = pull_front(*m, smooth_loop(o, 400), reach=34, rounds=8); say(n, q); P[n] = (V, m[1])
    V, T, X['coat'] = p.coat(); P['coat'] = (V, T)
    k = X['coat'] == 0; V, T, X['hood'] = p.hood(on=(cKDTree(V[k]), V[k], normals(V, T)[k])); P['hood'] = (V, T)
    V, T, lab = p.sleeve(); m2 = p.flip(V, T)
    for n, m, o in (('slR', (V, T), p.SLEEVE_R), ('slL', m2, p.SLEEVE_L)): W, q = pull_front(*m, smooth_loop(o, 400), reach=34, rounds=5); say(n, q); P[n] = (W, m[1]); X[n] = lab
    P['sweater'] = p.sweater()
    h = p.hand(); g = p.flip(*h)
    for n, m, o in (('handR', h, p.HAND_R), ('handL', g, p.HAND_L)): V, q = pull_front(*m, smooth_loop(o, 400), reach=20, rounds=8, only=lambda V: V[:, 2] < 275); say(n, q); P[n] = (smooth_mesh(V, m[1], 7), m[1])
    V, T = p.body(); V, q = pull_front(V, T, smooth_loop(p.LOWER, 600), reach=22, rounds=9, only=lambda V: V[:, 2] < 118); V = smooth_mesh(V, T, 3); V[:, 2] = np.where(V[:, 2] < 6, 6 - 6 * (1 - np.exp((V[:, 2] - 6) / 6)), V[:, 2]); V[:, 2] -= V[:, 2].min(); P['body'] = (V, T)
    c, h = P['coat'], P['hood']; a, b = X['coat'] == 0, X['hood'] < .48; cover = np.concatenate([c[0][a], h[0][b]]), np.concatenate([normals(*c)[a], normals(*h)[b]]); front = lambda V: V[:, 1] > 60; f_ = front(cover[0]); cover = cover[0][f_], cover[1][f_]
    V, T = P['sweater']; W = p.tuck(V, T, cover, 8.); k = sstep(60, 95, V[:, 1])[:, None]; P['sweater'] = (V * (1 - k) + W * k, T)
    P['neck'] = p.neck(); P['tail'] = p.tail()
    for k in range(3): P[f'button{k}'] = p.button(P['coat'], k)
    for q in 'RL': P['cord' + q], P['toggle' + q] = p.cord(q, P['hood'], P['coat'], P['sl' + q])
    P['tuft'] = p.tuft(P['head'])
    return P, X


def cached(new=False):
    f = 'work/rabbit/parts.pkl'
    if new or not os.path.exists(f): pickle.dump(assemble(), open(f, 'wb'))
    return pickle.load(open(f, 'rb'))


if __name__ == '__main__':
    P, X = cached(True)
    for k, (V, T) in P.items(): print(f'{k:9s} {len(V):6d} {len(T):6d}', X[k].shape if k in X else '')
    print('triangles', sum(len(T) for _, T in P.values()))
