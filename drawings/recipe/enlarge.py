"""enlarge.py MODEL.pth IN.png OUT.png [BOX x0 y0 x1 y1]
Make a finished 1200 x 1200 cut-out 2.5 times larger (3000 x 3000) with Real-ESRGAN x4plus (Xintao Wang, BSD 3-Clause).
The model runs twice: over the colours (edge colours carried outwards, so no dark or grey rim) and over the outline.
The large colours are pulled back to the average of the small picture, so nothing changes colour."""
import sys, time, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image
from scipy import ndimage as nd
K = 2.5

class Dense(nn.Module):
    def __init__(s, n=64, g=32):
        super().__init__()
        for i in range(5): setattr(s, f"conv{i+1}", nn.Conv2d(n + i * g, g if i < 4 else n, 3, 1, 1))
    def forward(s, x):
        f = [x]
        for i in range(4): f.append(F.leaky_relu(getattr(s, f"conv{i+1}")(torch.cat(f, 1)), .2))
        return s.conv5(torch.cat(f, 1)) * .2 + x
class RRDB(nn.Module):
    def __init__(s): super().__init__(); s.rdb1, s.rdb2, s.rdb3 = Dense(), Dense(), Dense()
    def forward(s, x): return s.rdb3(s.rdb2(s.rdb1(x))) * .2 + x
class Net(nn.Module):
    def __init__(s):
        super().__init__(); c = lambda a, b: nn.Conv2d(a, b, 3, 1, 1)
        s.conv_first = c(3, 64); s.body = nn.Sequential(*[RRDB() for _ in range(23)]); s.conv_body = c(64, 64)
        s.conv_up1, s.conv_up2, s.conv_hr, s.conv_last = c(64, 64), c(64, 64), c(64, 64), c(64, 3)
    def forward(s, x):
        l = lambda t: F.leaky_relu(t, .2); up = lambda t: F.interpolate(t, scale_factor=2, mode="nearest")
        f = s.conv_first(x); f = f + s.conv_body(s.body(f))
        return s.conv_last(l(s.conv_hr(l(s.conv_up2(up(l(s.conv_up1(up(f)))))))))

def run(net, img, need, T=192, P=16):
    """img h,w,3 in 0..1; tiles where need is nowhere true are skipped (plain enlarging there)"""
    h, w = img.shape[:2]; out = np.repeat(np.repeat(img, 4, 0), 4, 1).astype(np.float32); pad = np.pad(img, ((P, P), (P, P), (0, 0)), "edge"); n = 0
    for y in range(0, h, T):
        for x in range(0, w, T):
            hh, ww = min(T, h - y), min(T, w - x)
            if not need[max(0, y - 4):y + hh + 4, max(0, x - 4):x + ww + 4].any(): continue
            t = torch.from_numpy(pad[y:y + hh + 2 * P, x:x + ww + 2 * P].astype(np.float32)).permute(2, 0, 1)[None].contiguous(memory_format=torch.channels_last)
            r = net(t)[0].permute(1, 2, 0).numpy(); out[y * 4:(y + hh) * 4, x * 4:(x + ww) * 4] = r[P * 4:(P + hh) * 4, P * 4:(P + ww) * 4]; n += 1
    return out.clip(0, 1), n

def size(a, wh):
    a = a if a.ndim == 3 else a[..., None]
    r = np.stack([np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize(wh, Image.LANCZOS)) for i in range(a.shape[2])], -1)
    return r[..., 0] if r.shape[2] == 1 else r

def main():
    t0 = time.time(); model, src, dst = sys.argv[1:4]
    sd = torch.load(model, map_location="cpu", weights_only=True); net = Net(); net.load_state_dict(sd.get("params_ema", sd)); net.eval().to(memory_format=torch.channels_last)
    im = np.asarray(Image.open(src).convert("RGBA")); H, W = im.shape[:2]; a = im[..., 3]
    y, x = np.where(a > 0); m = 12
    box = [max(0, x.min() - m), max(0, y.min() - m), min(W, x.max() + 1 + m), min(H, y.max() + 1 + m)]
    if len(sys.argv) > 4: box = list(map(int, sys.argv[4:8]))
    box = [int(b) // 4 * 4 for b in box[:2]] + [min(W, -(-int(b) // 4) * 4) for b in box[2:]]; x0, y0, x1, y1 = box
    i = nd.distance_transform_edt(a < 40, return_distances=False, return_indices=True); rgb = im[..., :3][i[0], i[1]]
    c = rgb[y0:y1, x0:x1] / 255.; al = a[y0:y1, x0:x1] / 255.; wh = (round((x1 - x0) * K), round((y1 - y0) * K))
    with torch.inference_mode():
        big, n1 = run(net, c, al > 0); edge = nd.maximum_filter(al, 5) - nd.minimum_filter(al, 5) > .02
        ba, n2 = run(net, np.repeat(al[..., None], 3, 2), edge)
    C = size(big, wh); A = np.clip((size(ba.mean(2), wh) - .02) / .96, 0, 1)
    # same average colour as the small picture, measured over about 8 small pixels
    s0 = size(c, wh); blur = lambda q: np.stack([nd.gaussian_filter(q[..., k], 8 * K) for k in range(3)], -1); C = np.clip(C + blur(s0 - C), 0, 1)
    out = np.zeros((round(H * K), round(W * K), 4), np.uint8); oy, ox = round(y0 * K), round(x0 * K)
    q = np.dstack([C, A]); q = (q * 255).round().astype(np.uint8); far = nd.distance_transform_edt(q[..., 3] == 0) > 8; q[far] = 0; out[oy:oy + wh[1], ox:ox + wh[0]] = q
    Image.fromarray(out).save(dst, optimize=True)
    back = size(np.dstack([C, A]), (x1 - x0, y1 - y0)); ok = al > .98
    print(f"ENLARGED {dst} tiles {n1}+{n2} in {time.time()-t0:.0f} s; colour change on average {abs(back[...,:3]-c)[ok].mean()*255:.2f} of 255, outline change {abs(back[...,3]-al).mean()*255:.2f} of 255")
main()
