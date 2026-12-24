"""Small 2D compositing engine for the trailer: camera, cut-out characters, painted backdrops, effects, text."""
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
CACHE = FONTS = Path('.')
cv2.setNumThreads(1)
F32 = np.float32
YY, XX = np.mgrid[:H, :W].astype(np.float32)


def C(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (5, 3, 1)], np.float32)


def ease(x):
    x = min(max(x, 0.), 1.)
    return x * x * (3 - 2 * x)


def out(x):
    return 1 - (1 - min(max(x, 0.), 1.)) ** 4


def seg(t, a, b):
    return min(max((t - a) / (b - a), 0.), 1.)


@lru_cache(None)
def noise(seed, cells=6, octs=5, w=W, h=H):
    r = np.random.default_rng(seed)
    n, a, tot = np.zeros((h, w), np.float32), 1., 0
    for o in range(octs):
        k = cells * 2 ** o
        g = r.random((max(2, k * h // w) + 1, k + 1)).astype(np.float32)
        g[:, -1], g[-1] = g[:, 0], g[0]                       # tileable
        n += a * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        tot, a = tot + a, a * .5
    n /= tot
    return (n - n.min()) / (n.max() - n.min())


def scroll(n, dx, dy):
    return np.roll(n, (int(dy) % n.shape[0], int(dx) % n.shape[1]), (0, 1))


def vgrad(*stops):
    y = np.linspace(0, 1, H)
    c = np.stack([np.interp(y, [s[0] for s in stops], [C(s[1])[i] for s in stops]) for i in range(3)], -1)
    return np.repeat(c[:, None].astype(np.float32), W, 1)


def glow(cv, x, y, r, col, k=1.):
    d = ((XX - x) ** 2 + (YY - y) ** 2) / (r * r)
    cv += (k * np.exp(-d * 2.2))[..., None] * col


def blur(a, s, q=4):
    a = F32(a)
    sm = cv2.resize(a, (a.shape[1] // q, a.shape[0] // q), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(sm, (0, 0), s / q), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)


class Ink:
    """Antialiased 8-bit drawing layer, added to the frame with an optional bloom."""
    def __init__(self):
        self.a = np.zeros((H, W, 3), np.uint8)

    def line(self, pts, col, w=2, k=1.):
        c = tuple(float(v) for v in np.clip(col * k, 0, 1) * 255)
        cv2.polylines(self.a, [np.round(np.asarray(pts, np.float32) * 8).astype(np.int32)], False, c, max(1, int(w)), cv2.LINE_AA, 3)

    def dot(self, x, y, r, col, k=1.):
        if -50 < x < W + 50 and -50 < y < H + 50:
            c = tuple(float(v) for v in np.clip(col * k, 0, 1) * 255)
            cv2.circle(self.a, (int(x * 8), int(y * 8)), max(1, int(r * 8)), c, -1, cv2.LINE_AA, 3)

    def add(self, cv, bloom=0., s=16):
        f = self.a.astype(np.float32) / 255
        cv += f
        if bloom:
            cv += blur(f, s) * bloom


# ---------- characters ----------

@lru_cache(None)
def mips(name):
    im = cv2.imread(str(CACHE / f'{name}.png'), -1).astype(np.float32) / 255
    im[..., :3] *= im[..., 3:]
    ms = [im]
    while ms[-1].shape[0] > 500:
        m = ms[-1]
        ms.append(cv2.resize(m, (m.shape[1] // 2, m.shape[0] // 2), interpolation=cv2.INTER_AREA))
    return ms


def warp(name, x, y, scale, ax=.5, ay=0., rot=0., t=0., sway=0., flip=False):
    """Draw with sprite point (ax, ay), as fractions, at screen (x, y). scale = full figure height in pixels."""
    ms = mips(name)
    m = next((q for q in reversed(ms) if q.shape[0] >= scale * .98), ms[0])
    h, w = m.shape[:2]
    k = h / scale
    k, c, s = float(k), float(np.cos(rot)), float(np.sin(rot))
    x, y = float(x), float(y)
    dx, dy = XX - x, YY - y
    u, v = (c * dx + s * dy) * k, (-s * dx + c * dy) * k
    if flip:
        u = -u
    u += ax * w
    v += ay * h
    if sway:
        fy, fx = v / h, u / w - .5
        # cloth and hair at the outer edges move most; feet and core stay planted
        amt = np.clip(np.abs(fx) * 2 - .22, 0, 1) * np.clip(1.05 - fy, .12, 1)
        u += h * .006 * sway * amt * np.sin(t * 2.6 - fy * 9 + fx * 2)
        v += h * .0022 * sway * np.sin(t * 2.1) * np.clip(1 - fy * 2, 0, 1)
    return cv2.remap(m, F32(u), F32(v), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


def comp(cv, s, amb=(1, 1, 1), rim=None, rdir=(-10, -8), rk=1., emit=1., alpha=1., key=None, dark=None):
    """Composite a warped sprite with scene light: ambient tint, rim light, and glow from its own bright colours."""
    a = s[..., 3:]
    col = s[..., :3]
    mx, mn = col.max(-1), col.min(-1)
    E = (np.clip((mx - .62) / .3, 0, 1) * np.clip((mx - mn - .3) / .3, 0, 1))[..., None]
    lit = col * np.asarray(amb, np.float32)
    if key is not None:
        lit = lit * key[..., None]
    if dark is not None:
        lit = lit * dark
    lit = lit * (1 - E * min(emit, 1)) + col * E * emit
    if rim is not None:
        M = np.float32([[1, 0, -rdir[0]], [0, 1, -rdir[1]]])
        al = s[..., 3]
        sh = cv2.warpAffine(cv2.GaussianBlur(al, (0, 0), 6), M, (W, H))
        r = np.clip(al - sh, 0, 1) * al
        lit = lit + (r * rk)[..., None] * rim
    cv *= 1 - a * alpha
    cv += lit * alpha
    if emit > .05:
        cv += blur(col * E, 26) * .8 * emit * alpha


# ---------- backdrops ----------

def stars(cv, seed=1, n=500, dx=0., dy=0., k=1., t=0.):
    r = np.random.default_rng(seed)
    ink = Ink()
    for x, y, z, p in r.random((n, 4)):
        d = .3 + z * z
        ink.dot((x * W * 1.1 + dx * d) % (W * 1.1), y * H + dy * d, .5 + 1.6 * z ** 6, C('#dfe6f2'), k * (.25 + .75 * z ** 3) * (.8 + .2 * np.sin(t * 3 + p * 40)))
    ink.add(cv, .5, 8)


@lru_cache(None)
def moon_tex(R=620):
    n = 2 * R + 80
    y, x = np.mgrid[:n, :n].astype(np.float32) - n / 2
    d = np.hypot(x, y)
    tex = .8 + .28 * (noise(5, 5, 6, n, n) - .5) + .2 * (noise(9, 14, 4, n, n) - .5)
    r = np.random.default_rng(3)
    for _ in range(46):
        a, q, s = r.random() * 6.283, np.sqrt(r.random()) * R * .93, 8 + 60 * r.random() ** 3
        e = np.hypot(x - np.cos(a) * q, y - np.sin(a) * q) / s
        tex -= .13 * np.clip(1.05 - e, 0, .12) * 8 * (e < 1.05)
        tex += .1 * np.exp(-((e - 1.08) / .07) ** 2)
    tex = np.floor(tex * 9) / 9 * .55 + tex * .45
    tex *= np.clip(1.12 - (x + y * .6 + R * .1) / R * .42, .25, 1.12)
    # jagged split, open like a wound
    ys = np.linspace(-R * 1.05, R * 1.05, 34)
    cx = -.05 * R + ys * .22 + r.normal(0, R * .035, 34)
    wd = R * .062 * (1 - (ys / R / 1.1) ** 2) + r.random(34) * R * .02
    c0 = np.interp(y[:, 0], ys, cx).astype(np.float32)[:, None]
    w0 = np.interp(y[:, 0], ys, wd).astype(np.float32)[:, None]
    e = np.abs(x - c0) - w0
    m = np.clip(e / 1.5, 0, 1) * np.clip((R - d) / 1.5, 0, 1)
    tex *= .72 + .28 * np.clip(e / 26, 0, 1)
    return (tex[..., None] * C('#e9e4d6')).astype(np.float32), m.astype(np.float32)


def moon(cv, x, y, r, k=1.):
    tex, m = moon_tex()
    n = tex.shape[0]
    s = 1240 / (2 * r)
    u, v = (XX - x) * s + n / 2, (YY - y) * s + n / 2
    tt = cv2.remap(tex, F32(u), F32(v), cv2.INTER_AREA if s > 1 else cv2.INTER_LINEAR)
    mm = cv2.remap(m, F32(u), F32(v), cv2.INTER_LINEAR)[..., None]
    d = np.hypot(XX - x, YY - y) / r
    cv += (.2 * k * np.exp(-np.clip(d - 1, 0, 9) * 3.2))[..., None] * C('#cfd3da')
    cv *= 1 - (d < 1)[..., None] * .96
    cv += tt * mm * k


@lru_cache(None)
def ridge_line(seed, rough):
    r = np.random.default_rng(seed)
    y = np.zeros(W * 2)
    for o in range(8):
        k = 5 * 2 ** o
        y += np.interp(np.arange(W * 2), np.linspace(0, W * 2, k), r.random(k) - .5) * rough * .56 ** o
    return y


def ridge(cv, seed, base, rough, col, dx=0., mist=None, mk=.4):
    y = ridge_line(seed, rough)[int(300 + dx):int(300 + dx) + W].astype(np.float32) + base
    m = np.clip(YY - y[None], 0, 1)[..., None]
    c = np.repeat(np.repeat(col[None, None], H, 0), W, 1) * (.75 + .5 * noise(seed + 50, 20, 4))[..., None]
    if mist is not None:
        c = c + (np.clip((YY - base) / 260, 0, 1) * mk * (.5 + .5 * noise(seed + 9, 5, 4)))[..., None] * mist
    edge = np.exp(-np.clip(YY - y[None], 0, 99) / 3)[..., None] * .16
    cv *= 1 - m
    cv += (c + edge) * m


def speedlines(cv, t, cx, cy, col, k=.5, inner=.25, n=900, seed=0):
    th = ((np.arctan2(YY - cy, XX - cx) / 6.2832 + .5) * n).astype(np.int32) % n
    r = np.random.default_rng(seed + int(t * 12))
    ln = np.clip(cv2.GaussianBlur((r.random((1, n)) ** 5).astype(np.float32), (3, 1), 0)[0] * 1.5 - .45, 0, 1)
    d = np.hypot((XX - cx) / W, (YY - cy) / H * .7)
    cv += (ln[th] * np.clip((d - inner) / .4, 0, 1) * k)[..., None] * col


# ---------- effects ----------

def ash(cv, t, n=170, seed=2, wind=70, col=C('#b9b6ae'), k=.7, size=1.):
    r = np.random.default_rng(seed)
    ink = Ink()
    for x, y, z, p in r.random((n, 4)):
        s = .3 + 1.6 * z ** 3
        X = (x * 2200 + wind * s * t * 1.6) % 2200 - 140
        Y = (y * 1200 + (22 + 26 * p) * s * t) % 1200 - 60 + 14 * np.sin(t * (1 + p) + p * 30)
        ink.dot(X, Y, 1.1 * s * size + .5, col, k * (.35 + .65 * z))
    ink.add(cv)


def embers(cv, t, col, n=120, seed=4, up=230, k=1., x0=0, x1=W, size=1.):
    r = np.random.default_rng(seed)
    ink = Ink()
    for x, y, z, p in r.random((n, 4)):
        life = (y + t * (.25 + .4 * z) * up / 230) % 1
        X = x0 + x * (x1 - x0) + 46 * np.sin(life * 7 + p * 20)
        ink.dot(X, H * 1.05 - life * H * 1.1, (1 + 3 * z ** 2) * (1 - life * .7) * size, col, k * (1 - life) * (.6 + .4 * np.sin(t * 14 + p * 50)))
    ink.add(cv, 1.3, 14)


def flames(cv, t, base=1.0, height=.6, k=1., pal=('#5c0f06', '#d8380c', '#ff9a24', '#ffe9a0'), seed=21):
    n = .6 * scroll(noise(seed, 7, 5), t * 30, -t * 620) + .4 * scroll(noise(seed + 1, 14, 4), -t * 60, -t * 980)
    v = n * 1.5 - .22 - (base - YY / H) / height
    for i, (c, th) in enumerate(zip(pal, (0, .16, .34, .52))):
        m = np.clip((v - th) * 26, 0, 1)[..., None] * k
        cv *= 1 - m * .95
        cv += C(c) * m
    cv += blur(np.clip(v, 0, 1)[..., None] * C(pal[1]), 60) * .8 * k


def rain(cv, t, n=260, col=C('#8fc4ff'), k=.5, x0=0, x1=W, sp=2300, ln=70, seed=6):
    r = np.random.default_rng(seed)
    ink = Ink()
    for x, y, z in r.random((n, 3)):
        s = .5 + z
        X, Y = x0 + x * (x1 - x0), (y * 1300 + sp * s * t) % 1300 - 110
        ink.line([(X, Y), (X - 3, Y + ln * s)], col, 1 + (z > .75), k * (.3 + .7 * z))
    ink.add(cv, .3, 8)


def bolt(ink, r, p, q, col, w=4, amp=.16, depth=6, k=1., fork=.35):
    pts = [np.array(p, float), np.array(q, float)]
    L = np.hypot(*(pts[1] - pts[0])) * amp
    for _ in range(depth):
        new = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            d = (b - a)[::-1] * (1, -1)
            new += [(a + b) / 2 + d / (np.hypot(*d) + 1e-6) * r.normal(0, L), b]
        pts, L = new, L * .52
    ink.line(pts, col, w, k)
    if w > 1 and fork:
        for i in range(8, len(pts) - 8, 9):
            if r.random() < fork:
                d = (pts[-1] - pts[0]) * (.12 + .2 * r.random())
                th = r.normal(0, .8)
                e = pts[i] + (d[0] * np.cos(th) - d[1] * np.sin(th), d[0] * np.sin(th) + d[1] * np.cos(th))
                bolt(ink, r, pts[i], e, col, w // 2, amp, depth - 2, k * .8, 0)


def rocks(cv, t, col, edge, n=26, seed=8, up=120, k=1.):
    r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, z, p, q = r.random(5)
        s = 8 + 46 * z ** 2.5
        X, Y = x * W, H * 1.15 - ((y + t * up / 900 * (.5 + z)) % 1) * H * 1.3
        a = np.sort(r.random(7)) * 6.283 + p * 6 + t * (q - .5) * 2
        rad = s * (.7 + .5 * r.random(7))
        P = np.stack([X + np.cos(a) * rad, Y + np.sin(a) * rad], -1)
        c8 = lambda c: tuple(float(v) for v in c)
        cv2.fillPoly(cv, [P.astype(np.int32)], c8(col * (.5 + .7 * z) * k))
        top = P[P[:, 1] < Y]
        if len(top) > 1:
            cv2.polylines(cv, [top.astype(np.int32)], False, c8(edge * k), 2)


# ---------- text and finishing ----------

@lru_cache(None)
def _font(f, size, wght):
    ft = ImageFont.truetype(str(FONTS / f), size)
    if wght:
        ft.set_variation_by_axes([wght])
    return ft


CINZEL, CORM, BARLOW = 'Cinzel[wght].ttf', 'CormorantGaramond-Italic[wght].ttf', 'BarlowCondensed-Medium.ttf'


def text(cv, s, y, size, f=CINZEL, wght=600, track=.1, col=C('#f3efe6'), k=1., x=W / 2, align='c', bloom=.5, gcol=None, shade=0.):
    if k <= .003:
        return
    ft = _font(f, size, wght)
    adv = [ft.getlength(s[:i + 1]) - ft.getlength(s[:i]) + track * size for i in range(len(s))]
    tw = sum(adv) - track * size
    X = x - tw / 2 if align == 'c' else x if align == 'l' else x - tw
    im = Image.new('L', (W * 2, 440), 0)          # 2x horizontally sampled for smooth tracking
    d = ImageDraw.Draw(im)
    big = _font(f, size, wght)
    xs = X
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for ch, a in zip(s, adv):
        d.text((xs, y), ch, 255, font=big, anchor='ls')
        xs += a
    m = np.asarray(im, np.float32) / 255
    if shade:
        cv *= 1 - np.clip(blur(m, 30) * 2.5, 0, 1)[..., None] * shade * k
    cv *= 1 - m[..., None] * k
    cv += m[..., None] * col * k
    if bloom:
        cv += blur(m, 18)[..., None] * (col if gcol is None else gcol) * bloom * k


@lru_cache(None)
def vig():
    return (1 - .42 * np.clip(np.hypot((XX / W - .5) * 1.15, (YY / H - .5) * 1.0) * 1.5 - .3, 0, 1) ** 1.6)[..., None]


BAR = 138                                          # 2.39:1 picture inside a 16:9 frame


def finish(cv, shake=(0, 0), flash=0., fcol=C('#ffffff'), fade=1., zoom=1.):
    if shake != (0, 0) or zoom != 1:
        z = max(zoom, 1 + 2 * max(abs(shake[0]) / W, abs(shake[1]) / H))
        cv = cv2.warpAffine(cv, np.float32([[z, 0, W / 2 * (1 - z) + shake[0]], [0, z, H / 2 * (1 - z) + shake[1]]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
    cv = F32(cv)
    hi = np.clip(cv - .82, 0, 1.2)
    cv = cv + blur(hi, 24) * .7
    cv = cv * vig()
    cv = np.where(cv > .75, .75 + .25 * np.tanh((cv - .75) / .25), cv)      # soft highlight shoulder
    if flash:
        cv = cv * (1 - flash) + fcol * flash
    cv = cv * fade
    cv[:BAR] = cv[H - BAR:] = 0
    r = np.random.default_rng(1).random((H, W, 1)).astype(np.float32)       # dither, stops banding
    return np.clip(cv * 255 + r, 0, 255).astype(np.uint8)
