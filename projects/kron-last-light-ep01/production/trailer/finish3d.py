"""Grade the rendered frames like film: glow, tone, lens falloff, grain, letterbox, captions, title.

  python finish3d.py FRAMES_DIR OUT_DIR|out.mp4 FONTS [frame numbers for stills]
"""
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np
import OpenEXR
import engine as E

FPS, BAR = 24, 60 / 70 * 4
SRC, FONTS = Path(sys.argv[1]), Path(sys.argv[3])
START = [round(b * BAR * FPS) for b in (0, 1, 2, 2.7, 3.5, 3.625, 3.75, 3.875, 4, 5.1, 5.75, 6.5)]
CAP = [(0, .5, 2.0, 'The light is mine now.'), (1, 1.2, 1.01, 'I\u2019m not leaving them.'), (9, .75, 1.15, 'Found you.')]
yy, xx = np.mgrid[0:804, 0:1920].astype(np.float32)
r2 = ((xx - 960) / 960) ** 2 + ((yy - 402) / 402 * .55) ** 2


def film(x):                                             # ACES curve (Narkowicz fit)
    return np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1)


def read(p):
    with OpenEXR.File(str(p)) as f:
        c = f.channels()
        a = next(c[k].pixels for k in ('RGB', 'RGBA') if k in c)
    return a[..., 2::-1].astype(np.float32)


def frame(n):
    cv2.setNumThreads(1)
    E.FONTS = FONTS
    s = max(i for i in range(11) if n >= START[i])
    t = (n - START[s]) / FPS
    if s < 10:
        c = np.maximum(read(SRC / f'{n:05d}.exr'), 0)
        c = cv2.resize(c, (1920, 804), interpolation=cv2.INTER_LANCZOS4).clip(0, 60)
        c += .35 * np.clip(c - cv2.GaussianBlur(c, (0, 0), 1.3), -.05, .05)
        hi = np.minimum(np.maximum(c - .8, 0), 8)
        small = cv2.resize(hi, (480, 201), interpolation=cv2.INTER_AREA)
        g = sum(w * cv2.GaussianBlur(small, (0, 0), q) for q, w in ((2, .16), (7, .12), (22, .10)))
        streak = cv2.GaussianBlur(small, (0, 0), sigmaX=60, sigmaY=.8) * np.float32([.20, .12, .07])
        c = np.maximum(c, 0) + cv2.resize(g + streak, (1920, 804), interpolation=cv2.INTER_LINEAR)
        c = c * 1.15 * (1 - .32 * r2)[..., None]
        pk = c.max(-1, keepdims=True)                    # hot colours fade to white, they do not turn yellow-green
        c = .55 * film(c) + .45 * (lambda q: c / np.maximum(pk, 1e-6) * q * (1 - q ** 6 * .6) + q ** 7 * .6)(film(pk))
        l = c.mean(-1, keepdims=True)                    # cool shadows, warm lights
        c = c + (1 - l) ** 3 * np.float32([.016, .006, -.004]) + l ** 2 * np.float32([-.015, .0, .012])
        c = np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, .0031308) ** (1 / 2.4) - .055)
        flash = {3: .4, 4: .35, 5: .35, 6: .35, 7: .35, 8: .5}.get(s, 0) * np.exp(-t * 9)
        c = c + flash * (np.float32([.75, .9, 1]) - c)
        if s == 0:
            c *= E.ease(t / .9)
        if s == 9:
            c *= 1 - E.ease((n - START[10] + 5) / 5)
    else:
        c = np.zeros((804, 1920, 3), np.float32)
    f = np.zeros((1080, 1920, 3), np.float32)
    f[138:942] = np.clip(c, 0, 1)
    for a, at, d, tx in CAP:
        if s == a:
            E.text(f, tx, 888, 44, E.CORM, 600, .02, E.C('#f1ede4'), E.ease((t - at + .06) / .12) * E.ease((at + d + .3 - t) / .2), bloom=.15, shade=.7)
    if s == 10:
        k, o = E.ease(t / .25), E.ease((START[11] - n) / 14)
        E.embers(f, t + 3, E.C('#ffb060'), 70, 5, 180, .7 * k * o)
        E.text(f, 'KRON', 575, 220, E.CINZEL, 700, .12 + .02 * t, E.C('#fff3df'), k * o, gcol=E.C('#ff8a30'), bloom=1.2)
        E.text(f, 'THE LAST LIGHT', 680, 58, E.CINZEL, 500, .34, E.C('#e9dcc6'), E.ease((t - .25) / .4) * o, bloom=.4)
    g = np.random.default_rng(n).normal(0, 1, (540, 960)).astype(np.float32)
    g = cv2.resize(g, (1920, 1080), interpolation=cv2.INTER_LINEAR)[..., None] * .012
    f[138:942] += g[138:942] * (1 - f[138:942] * .6)
    f = (np.clip(f, 0, 1) * 255 + np.random.default_rng(n + 9).random((1080, 1920, 1))).astype(np.uint8) if s < 10 else (np.clip(f, 0, 1) * 255).astype(np.uint8)
    return f


if __name__ == '__main__':
    out = Path(sys.argv[2])
    if sys.argv[4:]:
        out.mkdir(exist_ok=True, parents=True)
        for n in map(int, sys.argv[4:]):
            cv2.imwrite(str(out / f'{n:05d}.png'), frame(n))
    else:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080', '-r', '24', '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', str(out)], stdin=subprocess.PIPE)
        with Pool(4) as p:
            for f in p.imap(frame, range(START[11]), chunksize=4):
                enc.stdin.write(f.tobytes())
        enc.communicate()
        print(START[11], 'frames', START[11] / FPS, 's')
