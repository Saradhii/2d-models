from lib import *; import sys
f = lambda o: o[..., :3] * o[..., 3:] + .86 * (1 - o[..., 3:]); R = 'repo/reference/characters/rabbit/'
a = np.concatenate([f(picture(R + v + '.png'))[200:1150, 260:940] for v in ('front', 'side', 'back')], 1); b = np.concatenate([f(picture(f'look/w_{v}.png'))[200:1150, 260:940] for v in ('front', 'side', 'back')], 1); save_png('look/s1.png', np.concatenate([a, b], 0))
save_png('look/s2.png', np.concatenate([picture(f'look/w_yaw{y}.png')[120:1080, 240:960, :3] for y in (35, -35, -65, 145)], 1))
a, b = f(picture(R + 'front.png')), f(picture('look/w_front.png')); z = lambda im, x0, y0, x1, y1: np.asarray(Image.fromarray((np.clip(im[y0:y1, x0:x1], 0, 1) * 255).astype(np.uint8)).resize(((x1 - x0) * 2, (y1 - y0) * 2), 1)) / 255.
save_png('look/s3.png', np.concatenate([z(a, 400, 240, 800, 720), z(b, 400, 240, 800, 720)], 1))
