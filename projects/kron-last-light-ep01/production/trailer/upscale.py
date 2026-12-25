"""Enlarge images 4x with Real-ESRGAN anime 6B (BSD 3-Clause).  python up.py OUT_DIR in.png ..."""
import os, sys, cv2, numpy as np, torch
from torch import nn
import torch.nn.functional as F
from pathlib import Path
class D(nn.Module):
    def __init__(s):
        super().__init__(); [setattr(s, f'conv{i+1}', nn.Conv2d(64 + 32 * i, 32 if i < 4 else 64, 3, 1, 1)) for i in range(5)]
    def forward(s, x):
        f = [x]
        for i in range(4): f.append(F.leaky_relu(getattr(s, f'conv{i+1}')(torch.cat(f, 1)), .2))
        return s.conv5(torch.cat(f, 1)) * .2 + x
class R(nn.Module):
    def __init__(s): super().__init__(); s.rdb1, s.rdb2, s.rdb3 = D(), D(), D()
    def forward(s, x): return s.rdb3(s.rdb2(s.rdb1(x))) * .2 + x
class N(nn.Module):
    def __init__(s):
        super().__init__(); c = lambda a, b: nn.Conv2d(a, b, 3, 1, 1)
        s.conv_first = c(3, 64); s.body = nn.Sequential(*[R() for _ in range(6)]); s.conv_body, s.conv_up1, s.conv_up2, s.conv_hr, s.conv_last = c(64, 64), c(64, 64), c(64, 64), c(64, 64), c(64, 3)
    def forward(s, x):
        l = lambda q: F.leaky_relu(q, .2); f = s.conv_first(x); f = f + s.conv_body(s.body(f))
        for u in (s.conv_up1, s.conv_up2): f = l(u(F.interpolate(f, scale_factor=2)))
        return s.conv_last(l(s.conv_hr(f)))
n = N(); n.load_state_dict(torch.load(Path(os.environ['KRON_WORK']) / 'fx/esr.pth', weights_only=True)['params_ema']); n.eval()
for p in sys.argv[2:]:
    i = cv2.imread(p); h, w = i.shape[:2]; T, P = 256, 12; o = np.zeros((h * 4, w * 4, 3), np.uint8); q = np.pad(i, ((P, P), (P, P), (0, 0)), 'reflect')
    with torch.inference_mode():
        for y in range(0, h, T):
            for x in range(0, w, T):
                b, a = min(T, h - y), min(T, w - x); c = torch.from_numpy(q[y:y + b + 2 * P, x:x + a + 2 * P, ::-1].copy()).permute(2, 0, 1)[None].float() / 255
                r = n(c)[0].clamp(0, 1).permute(1, 2, 0).numpy()[..., ::-1]; o[y * 4:(y + b) * 4, x * 4:(x + a) * 4] = r[P * 4:(P + b) * 4, P * 4:(P + a) * 4] * 255 + .5
    cv2.imwrite(f'{sys.argv[1]}/{Path(p).name}', o); print(p, o.shape, flush=True)
