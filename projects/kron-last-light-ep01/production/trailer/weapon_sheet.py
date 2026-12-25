"""Size chart and motion test of the hero weapons.

  KRON_WORK=folder python weapon_sheet.py chart OUT.png
  KRON_WORK=folder python weapon_sheet.py motion OUT.mp4
"""
import os
import subprocess
import sys
from multiprocessing import get_context
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(1)                                    # the workers are forked; OpenCV threads would hang them
S = Path(os.environ['KRON_WORK'])
FONT = str(S / 'fonts/BarlowCondensed-Medium.ttf')
ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def rgba(p):
    i = cv2.imread(str(p), -1).astype(np.float32) / 255
    i[..., :3] *= i[..., 3:]
    return i


def put(cv, i, x, y):                                    # premultiplied picture, foot centre at x, y
    h, w = i.shape[:2]; x, y = int(x - w / 2), int(y - h)
    a, b, c, d = max(0, -y), max(0, -x), min(h, cv.shape[0] - y), min(w, cv.shape[1] - x)
    p = i[a:c, b:d]; q = cv[y + a:y + c, x + b:x + d]; q[:] = q * (1 - p[..., 3:]) + p[..., :3]


def fit(i, h):
    y, x = np.where(i[..., 3] > .02); i = i[y.min():y.max() + 1, x.min():x.max() + 1]
    return cv2.resize(i, (round(i.shape[1] * h / i.shape[0]), round(h)), interpolation=cv2.INTER_AREA)


PAINTED = dict(sword='sword_d', twinblade='twin_e', trident='trident_f', javelin='javelin_d', hammer='hammer_d')
GLOW = dict(sword=(.10, .30, 1), twinblade=(.45, .95, .25), trident=(1, .75, .2), javelin=(1, 1, 1), hammer=(.1, .65, 1))    # element colours, BGR


def chart(out):
    W, H, M = 3840, 2160, 640                            # pixels per metre
    cv = np.full((H, W, 3), 0, np.float32); G = 1880
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); cv[:] = np.float32([.36, .29, .26]) * (1.45 - np.hypot((xx - W / 2) / W, (yy - 1000) / H)[..., None] * 1.25)
    for k in range(6):
        y = int(G - k * .5 * M); cv[y - 1:y + 2, 90:W - 60] += .07
    P = [('jake_c', 1.75, 'JAKE', 'Sword, 1.35 m', 'Longer than the twin blade. Gold and dark red', 'handle, lava inside, silver blade.', [('sword', 330, 1)]),
         ('adrian_c', 1.78, 'ADRIAN', 'Trident, 2.30 m', 'Thick and heavy.', 'Half a metre taller than he is.', [('trident', 350, 0)]),
         ('jiho_c', 1.73, 'JI-HO', 'Twin blade, 1.24 m', 'Medium size. The ring and blades spin', 'like a fan round a still grip.', [('twinblade', 310, 0)]),
         ('rudrani_c', 1.65, 'RUDRANI', 'Two hammers, 1.20 m each', 'Matching pair with heavy heads', 'and long handles.', [('hammer', 335, 0), ('hammer', -335, 0)]),
         ('marcus_c', 1.80, 'MARCUS', 'Javelin, 2.40 m', 'Long and slim, with a narrow', 'head of white light.', [('javelin', 300, 0)])]
    X = [390, 1060, 1740, 2720, 3440]
    for x, (who, tall, *_, arms) in zip(X, P):
        yy, xx = np.mgrid[G - 40:G + 60, x - 300:x + 300]; sh = np.exp(-(((xx - x) / 170) ** 2 + ((yy - G) / 16) ** 2))[..., None] * .35; cv[G - 40:G + 60, x - 300:x + 300] *= 1 - sh
        c = fit(rgba(S / f'cache/{who}.png'), tall * M); e = cv2.GaussianBlur(cv2.erode(c[..., 3], np.ones((5, 5), np.uint8)), (0, 0), .9)[..., None]
        put(cv, c / np.maximum(c[..., 3:], .01) * e * (c[..., 3:] > .01), x, G + 8)     # trims the pale cut-out edge
        for n, dx, down in arms:
            i = rgba(S / f'fx/u/{PAINTED[n]}_cut.png'); L = dict(sword=1.35, trident=2.30, twinblade=1.24, hammer=1.20, javelin=2.40)[n]
            w = fit(i, L * M); g = np.pad(w[..., 3], 160); g = cv2.GaussianBlur(g, (0, 0), 46)[..., None] * np.float32(GLOW[n]) * .55
            a, b = G + 160 - g.shape[0], x + dx - g.shape[1] // 2; e = b + g.shape[1]; cv[a:G + 160, b:min(e, W)] += g[:, :min(e, W) - b]
            put(cv, w, x + dx, G)
    im = Image.fromarray((np.clip(cv[..., ::-1], 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); f = lambda s: ImageFont.truetype(FONT, s)
    d.text((90, 50), 'HERO WEAPONS, TO SCALE', font=f(92), fill=(245, 243, 238))
    for k in range(6):
        d.text((24, G - k * .5 * M - 22), f'{k * .5:.1f} m', font=f(34), fill=(165, 170, 182))
    for x, (_, _, who, size, a, b, arms) in zip(X, P):
        cx = x + (170 if len(arms) == 1 else 0)
        for k, (t, s, c) in enumerate(((who, 62, (245, 243, 238)), (size, 48, (255, 196, 92)), (a, 36, (205, 208, 216)), (b, 36, (205, 208, 216)))):
            d.text((cx, G + 40 + (0, 70, 130, 172)[k]), t, font=f(s), fill=c, anchor='ma')
    im.save(out)


yy, xx = np.mgrid[0:1080, 0:1920].astype(np.float32)


def noise(seed, n=512):
    r = np.random.default_rng(seed); o = np.zeros((n, n), np.float32)
    for k, a in ((4, 1.), (8, .5), (16, .27), (32, .14)):
        s = n // k; q = np.pad(r.random((k, k)).astype(np.float32), 3, 'wrap')      # padded on every side so the tile has no seam
        o += a * cv2.resize(q, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)[3 * s:3 * s + n, 3 * s:3 * s + n]
    return (o - o.min()) / np.ptp(o)


N1, N2 = noise(1), noise(2)
samp = lambda n, x, y: cv2.remap(n, np.mod(x, 512).astype(np.float32), np.mod(y, 512).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def spin(t, turns, still):
    cv = np.empty((1080, 1920, 3), np.float32); r = np.hypot(xx - 960, yy - 540)
    cv[:] = np.float32([.20, .15, .08]) * (1.25 - r[..., None] / 1500)
    ang = lambda q: 360 * (np.clip(q - .6, 0, 9) ** 2 * .9 if q < 2.3 else 1.7 ** 2 * .9 + (q - 2.3) * 3.06)
    v = ang(t + 1 / 24) - ang(t); k = ease((v - 6) / 34)
    a = np.arctan2(yy - 540, xx - 960)                   # green wind thrown off by the blades
    ph = a + np.radians(ang(t)) * -.5 + r * .0085; n = samp(N1, ph * 81.4 + 40, r * .55 - t * 260)
    w = ((np.sin(ph * 3) * .5 + .5) * .55 + n * .6 - .72) * np.clip((r - 190) / 160, 0, 1) * np.clip((960 - r) / 300, 0, 1)
    for lo, c in ((.0, (.42, .62, .16)), (.10, (.62, .92, .42)), (.20, (.88, 1, .82))):
        q = (np.clip((w - lo) / .012, 0, 1) * k * .55)[..., None]; cv = cv * (1 - q) + np.float32(c) * q
    acc = 0; m = max(1, int(v / .8))
    for i in range(m):
        M = cv2.getRotationMatrix2D((540, 540), ang(t + i / m / 24), .92); acc = acc + cv2.warpAffine(turns, M, (1080, 1080), flags=cv2.INTER_LINEAR)
    acc = np.pad(acc / m, ((0, 0), (420, 420), (0, 0))) * (1 + .9 * k); f = np.clip(acc[..., 3:], 0, 1)
    cv = cv * (1 - f) + np.minimum(acc[..., :3], 1)
    M = np.float32([[.92, 0, 960 - 540 * .92], [0, .92, 540 - 540 * .92]]); s = cv2.warpAffine(still, M, (1920, 1080), flags=cv2.INTER_LINEAR)
    return cv * (1 - s[..., 3:]) + s[..., :3]


def smoke(t, sw, soft, hot):
    cv = np.empty((1080, 1920, 3), np.float32); cv[:] = np.float32([.17, .10, .08]) * (1.2 - np.hypot(xx - 960, yy - 540)[..., None] / 1500)
    cv += soft[..., None] * np.float32([.02, .07, .22]) * (.8 + .2 * np.sin(t * 5))
    f = 1 - ease((t - 2.2) / 1.8)                        # thick when the sword arrives, gone after four seconds

    def puff(sd, up, lo):
        x = xx + 60 * (samp(N2, xx * .28 + sd * 90, yy * .28 + t * 45) - .5); n = samp(N1, x * .42 + sd * 170, yy * .34 + t * up) * .6 + samp(N2, x * .95, yy * .75 + t * up * 1.7) * .4
        lift = sum(np.pad(soft[k:], ((0, k), (0, 0))) * (1 - k / 520) for k in (0, 60, 130, 210, 300)) * .52
        return np.clip(lift, 0, 1) * 1.25 + n - lo - (1 - f) * 1.2
    b = puff(1, 95, .80)
    for lo, c, o in ((0, (.42, .37, .37), .34), (.14, (.60, .55, .55), .34), (.30, (.78, .74, .74), .34), (.5, (.90, .87, .87), .3)):
        q = (np.clip((b - lo) / .11, 0, 1) * o)[..., None]; cv = cv * (1 - q) + np.float32(c) * q
    cv = cv * (1 - sw[..., 3:]) + sw[..., :3]
    g = np.exp(-((xx + yy * .6 - (t * 900 - 700)) / 34) ** 2)[..., None] * sw[..., 3:] * (sw[..., :3].min(-1, keepdims=True) > .35); cv += g * .8
    cv += hot * (.9 + .5 * np.sin(t * 6))
    a = puff(2, 130, 1.36)
    for lo, c, o in ((0, (.66, .62, .62), .22), (.14, (.88, .86, .86), .22)):
        q = (np.clip((a - lo) / .09, 0, 1) * o)[..., None]; cv = cv * (1 - q) + np.float32(c) * q
    return cv


def motion(out):
    w = rgba(S / 'fx/u/twin_e_cut.png'); h = 990; w = cv2.resize(w, (round(w.shape[1] * h / w.shape[0]), h), interpolation=cv2.INTER_AREA)
    y, x = np.mgrid[:h, :w.shape[1]]; full = w[..., 3] > .5; mid = full[h // 2]; cx = (np.where(mid)[0].min() + np.where(mid)[0].max()) / 2      # the ring's centre
    grip = (np.abs(x - cx) < 30) & (np.hypot(x - cx, y - h / 2) < 101); pad = lambda q: cv2.warpAffine(q, np.float32([[1, 0, 540 - cx], [0, 1, 540 - h / 2]]), (1080, 1080), flags=cv2.INTER_LINEAR)
    turns, still = pad(w * ~grip[..., None]), pad(w * grip[..., None])
    i = rgba(S / 'fx/u/sword_d_cut.png')[::-1, ::-1]; i = np.pad(cv2.resize(i, (round(i.shape[1] * 1080 / i.shape[0]), 1080), interpolation=cv2.INTER_AREA), ((60, 60), (60, 60), (0, 0)))
    M = cv2.getRotationMatrix2D((i.shape[1] / 2, i.shape[0] / 2), -66, 1.16); M[:, 2] += (960 - i.shape[1] / 2, 560 - i.shape[0] / 2); sw = cv2.warpAffine(i, M, (1920, 1080), flags=cv2.INTER_CUBIC).clip(0, 1)
    soft = cv2.GaussianBlur(sw[..., 3], (0, 0), 34); soft /= soft.max()
    red = sw[..., :3] * ((sw[..., 2] > .75) & (sw[..., 0] < .30) & (sw[..., 1] < .66) & (sw[..., 2] - sw[..., 1] > .28))[..., None]; hot = sum(cv2.GaussianBlur(red, (0, 0), s) * k for s, k in ((6, .7), (22, 1.1)))
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080', '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    global frame

    def frame(n):
        cv2.setNumThreads(1); t = n / 24; c = smoke(t, sw, soft, hot) if t < 4.5 else spin(t - 4.5, turns, still); c = c * ease(min(t, abs(t - 4.5) + .02, 9 - t) / .25)
        return (np.clip(c, 0, 1) * 255 + np.random.default_rng(n).random((1080, 1920, 1))).clip(0, 255).astype(np.uint8).tobytes()
    with get_context('fork').Pool(4) as p:
        for b in p.imap(frame, range(24 * 9), chunksize=3):
            e.stdin.write(b)
    e.communicate()


if __name__ == '__main__':
    dict(chart=chart, motion=motion)[sys.argv[1]](sys.argv[2])
