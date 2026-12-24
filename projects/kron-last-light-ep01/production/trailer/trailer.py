"""KRON: The Last Light - teaser trailer, built from the supplied character art.

  python trailer.py --cache SPRITES --fonts FONTS --out picture.mp4        render the picture
  python trailer.py --cache SPRITES --fonts FONTS --still 5.2 31 --out DIR  save test frames

Cuts follow the music: 70 bpm, one bar = 82.29 frames.
"""
import argparse
import subprocess
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np
import engine as E
from engine import C, W, H, XX, YY, Ink, ease, out, seg, warp, comp, text, noise

FPS = 24
BAR = 60 / 70 * 4
BONE, ASH = C('#e9e4d6'), C('#b9b6ae')
POWERS = [('#ff3b1f', 'red'), ('#2f6bff', 'blue'), ('#ffffff', 'white'), ('#22e07a', 'green'), ('#ffc02e', 'gold')]


def rnd(t, s=0):
    return np.random.default_rng(int(t * FPS + .5) * 7 + s)


def shk(t, a, rate=1.):
    return (a * np.sin(t * 61 * rate), a * .8 * np.cos(t * 47 * rate + 1)) if a > .3 else (0, 0)


def world(cv, t, mx=1240, my=430, mr=430, dx=0., k=1.):
    cv += E.vgrad((0, '#0a0c12'), (.55, '#23262e'), (.8, '#3c3d42'), (1, '#1b1b1e'))
    E.stars(cv, 3, 420, dx * .1, 0, .8, t)
    E.moon(cv, mx, my, mr, k)
    fog = E.scroll(noise(31, 4, 5), t * 26 + dx, 0) * np.clip((YY - 420) / 420, 0, 1)
    cv += (fog * .2)[..., None] * ASH


# ---------- act one ----------

def s_world(t, T):
    p = t / T
    cv = np.zeros((H, W, 3), np.float32)
    world(cv, t, 960, 500 - 40 * p, 330 + 34 * p)
    E.ridge(cv, 11, 800 - 12 * p, 300, C('#2a2a2e'), 60 * p, ASH, .24)
    E.ridge(cv, 12, 915 - 26 * p, 240, C('#141417'), 150 * p, ASH, .1)
    E.ash(cv, t, 220)
    return E.finish(cv, fade=ease(t / 1.3))


def s_kron(t, T):
    p = t / T
    cv = np.zeros((H, W, 3), np.float32)
    world(cv, t, 1010, 500, 470 + 26 * p, 40 * p)
    E.ridge(cv, 14, 905, 120, C('#1c1c20'), 90 * p, ASH, .2)
    s = warp('kron', 1000 - 26 * p, 168 - 18 * p, 1500 + 70 * p, .5, 0, 0, t, 2.6)
    # kept as a dark figure: his face design is still open
    dark = (.09 + .1 * np.clip((YY - 420) / 700, 0, 1))[..., None]
    veins = .16 + .3 * np.exp(-(((t % 1.714) - .25) / .16) ** 2) + .22 * np.exp(-(((t % 1.714) - .62) / .16) ** 2)
    a, col = s[..., 3:], s[..., :3]
    mx, mn = col.max(-1), col.min(-1)
    em = (np.clip((mx - .62) / .3, 0, 1) * np.clip((mx - mn - .3) / .3, 0, 1) * np.clip((YY - 455) / 50, 0, 1))[..., None]
    comp(cv, s, (.9, .92, 1), C('#dfe2ea'), (11, 7), .95, 0, dark=dark)
    al = s[..., 3]
    red = np.clip((col[..., 2] - col[..., 1] * 2.2) * 3, 0, 1) * al
    sh = cv2.warpAffine(cv2.GaussianBlur(al, (0, 0), 14), np.float32([[1, 0, 24], [0, 1, 12]]), (W, H))
    cv += (np.clip(al - sh, 0, 1) * red)[..., None] * C('#ff4a30') * .5 + col * red[..., None] * .16
    cv += col * em * veins * 1.7 + E.blur(col * em, 24) * veins * 2.2
    E.ash(cv, t + 9, 260, 5, 130, size=1.2)
    E.ash(cv, t, 24, 15, 260, k=.35, size=5)
    text(cv, 'He will show mercy.', 560, 62, E.CORM, 600, .03, k=ease((t - .6) / .7) * ease((T - .15 - t) / .4), x=300, shade=.85)
    return E.finish(cv)


def deck(cv, t, dx=0.):
    cv += E.vgrad((0, '#0a0b0f'), (.7, '#14161c'), (1, '#07080a'))
    win = np.zeros((H, W, 3), np.float32) + E.vgrad((0, '#262d3b'), (.75, '#4a5262'), (1, '#262b36'))
    E.stars(win, 8, 700, dx, 0, 1.2, t)
    win += (noise(41, 3, 5)[..., None] ** 3) * C('#8290ab') * .4
    m = np.zeros((H, W), np.float32)
    for i in range(-1, 7):
        x = i * 330 + dx * .5
        cv2.fillPoly(m, [np.int32([(x, 800), (x + 34, 90), (x + 216, 90), (x + 250, 800)])], 1.)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]
    cv *= 1 - m
    cv += win * m
    floor = YY[:, 0] > 800
    n = int(floor.sum())
    cv[floor] = cv[800 - n:800][::-1] * np.linspace(.55, .12, n)[:, None, None]
    cv += (np.exp(-((YY - 800) / 5) ** 2) * .16)[..., None] * C('#aab4c8')


def s_rygor(t, T):
    p = t / T
    cv = np.zeros((H, W, 3), np.float32)
    deck(cv, t, -70 * p)
    pull = out((t - 1.714) / .25) * np.exp(-max(t - 1.714, 0) * 2.2)
    s = warp('rygor', 1230 - 60 * p, 172 - 22 * p, 1780 + 150 * p, .46, 0, -.012 * pull, t, .7)
    key = np.clip(1.1 - (XX - 700) / 1500, .3, 1)
    comp(cv, s, (.7, .66, .62), C('#b9c8e4'), (-12, -7), 1.1, .9, key=key)
    ink = Ink()                                         # sparks as the chain pulls taut
    if t > 1.714:
        r = np.random.default_rng(5)
        q = t - 1.714
        for a, v, l in r.random((46, 3)):
            if q < .25 + .5 * l:
                th, sp = a * 6.283, 300 + 1100 * v
                x, y = 1560 + np.cos(th) * sp * q, 850 + np.sin(th) * sp * q + 900 * q * q
                ink.line([(x, y), (x - np.cos(th) * 26, y - np.sin(th) * 26 - 20 * q)], C('#ffcf8a'), 2, 1 - q / (.25 + .5 * l))
    ink.add(cv, 1.4, 12)
    E.ash(cv, t, 70, 22, 18, C('#8d97ab'), .35)
    text(cv, 'He always does.', 560, 66, E.CORM, 600, .03, x=470, k=ease((t - .2) / .5) * ease((T - .15 - t) / .4), shade=.6)
    return E.finish(cv, shk(t, 9 * pull))


def s_jioraa(t, T):
    p = t / T
    cv = np.zeros((H, W, 3), np.float32) + E.vgrad((0, '#06080d'), (.6, '#141a26'), (1, '#0a0d14'))
    ink = Ink()
    for i in range(1, 15):                              # rings of silver light under dark glass
        a = .5 + .5 * np.sin(t * 3 - i * .7)
        cv2.ellipse(ink.a, (960, 935), (int(i * 92 + 20), int(i * 21 + 6)), 0, 0, 360, tuple(float(v) for v in C('#aebfd8') * 255 * (.16 + .55 * a) * (1 - i / 17)), 2, cv2.LINE_AA)
    for i in range(18):
        a = i / 18 * 6.283 + .1
        ink.line([(960 + np.cos(a) * 110, 935 + np.sin(a) * 26), (960 + np.cos(a) * 1500, 935 + np.sin(a) * 345)], C('#8fa3c2'), 2, .3)
    ink.add(cv, 1.6, 22)
    E.glow(cv, 960, 470, 560, C('#51627f'), .5)
    for i in range(7):                                  # tall panes
        x = 140 + i * 274
        cv += (np.exp(-((XX - x) / 3) ** 2) * .14 * np.clip(1 - YY / 900, 0, 1))[..., None] * C('#c3d2ea')
    s = warp('jioraa', 960, 176 - 34 * p, 2100 + 240 * p, .5, 0, 0, t, 1.7)
    key = np.clip(1.05 - np.abs(XX - 900) / 900, .35, 1) * np.clip(1.25 - (YY - 200) / 1000, .4, 1)
    comp(cv, s, (.92, .84, .8), C('#dce8ff'), (-9, -6), .7, 0, key=key)
    z = (2100 + 240 * p) / 4215
    fx, fy = 960, 176 - 34 * p                          # tear: falls, then freezes halfway down the cheek
    q = ease((t - .9) / .75)
    ex, ey = fx + 106 * z, fy + (484 + 78 * q) * z
    if t > .75:
        k = ease((t - .75) / .2)
        ink = Ink()
        ink.line([(fx + 106 * z, fy + 484 * z), (ex, ey)], C('#e8f2ff'), 2, .5 * k)
        ink.dot(ex, ey, 5.5, C('#ffffff'), k)
        f = seg(t, 1.714, 1.9)
        if f:
            gl = np.exp(-(t - 1.714) * 2)
            for a in range(6):
                th = a * np.pi / 3 + .3
                ink.line([(ex, ey), (ex + np.cos(th) * 34 * f, ey + np.sin(th) * 34 * f)], C('#dcecff'), 2, .35 + .65 * gl)
        ink.add(cv, 1.6, 12)
    E.ash(cv, t, 80, 32, 10, C('#cfdcf2'), .5)
    return E.finish(cv, fade=ease((T - t) / .22))


def s_krolak(t, T):
    p = t / T
    cv = np.zeros((H, W, 3), np.float32)
    deck(cv, t, 40 * p)
    d = np.hypot(XX - 960, YY - 470)                    # the sealed circular door
    cv *= 1 - (.85 * np.clip((430 - d) / 3, 0, 1))[..., None]
    cv += (np.exp(-((d - 430) / 6) ** 2) * .5 + np.exp(-((d - 392) / 3) ** 2) * .3)[..., None] * C('#8c97ad')
    b = BAR / 4
    cuts = [0, b, b * 2, b * 2.5, b * 3]
    i = max(j for j in range(5) if t >= cuts[j] - 1e-6)
    since = t - cuts[i]
    hit = np.exp(-since * 9) if i else 0
    push = .5 * p + .5 * ease((t - b * 3) / .5)
    ht = 1950 + 430 * push
    # stages 4 and 5 stand taller because of the horns, so sizes and feet are matched
    h0 = E.mips('krolak1')[0].shape[0]
    n = f'krolak{i + 1}'
    k = E.mips(n)[0].shape[0] / h0
    s = warp(n, 960, 1010 + ht * (.63 + .05 * push), ht * k, .447, 1, 0, t, .3)
    comp(cv, s, (.9, .8, .82), C('#a9b9da'), (-10, -7), .9, 1.05 + 1.2 * hit)
    V = C('#8a3ffc')
    E.glow(cv, 960, 560, 700, V, .1 + .34 * hit)
    if i in (1, 2, 3):
        ink, r = Ink(), rnd(t // .084 * .084, 3)
        for _ in range(3 if i < 3 else 5):
            E.bolt(ink, r, (960 + r.normal(0, 30), 700), (960 + r.normal(0, 90), 330 + r.normal(0, 60)), C('#c79bff'), 3, .13, 5, .5 + .5 * hit)
        ink.add(cv, 1.6, 14)
    E.embers(cv, t, C('#a56bff'), 60, 9, 150, .7)
    return E.finish(cv, shk(t, 12 * hit), .35 * hit if i in (3, 4) else 0, C('#c9a4ff'))


def s_kdarr(t, T):
    p = t / T
    cv = np.zeros((H, W, 3), np.float32)
    world(cv, t, 960, 455, 520 + 40 * p, -50 * p)
    E.ridge(cv, 17, 930, 130, C('#161619'), 90 * p, ASH, .15)
    b = BAR / 4
    skull = b * 2 <= t < b * 2 + .21 or t >= b * 3
    big = t >= b * 3
    hit = np.exp(-t * 5) + (np.exp(-(t - b * 2) * 8) if t >= b * 2 else 0) + (np.exp(-(t - b * 3) * 6) if big else 0)
    if big:
        q = (t - b * 3) / b
        s = warp('skull', 960, 380, 3000 + 260 * q, .537, .118, 0, t, 1.5)
    elif skull:
        s = warp('skull', 960, 455, 1850 + 130 * p, .537, .118, 0, t, 2)
    else:
        s = warp('kdarr', 960, 455, 1850 + 130 * p, .53, .125, 0, t, 2)
    w = E.scroll(noise(61, 5, 5), t * 120, -t * 160)    # shadow pouring off him
    m = np.clip((w - .42) * 3.4, 0, 1) * np.exp(-((XX - 960) / (560 + 200 * p)) ** 2) * np.clip((YY - 180) / 500, 0, 1)
    cv *= 1 - (m * .92)[..., None]
    comp(cv, s, (.72, .68, .7), C('#e4e6ee'), (9, 6), 1.1, 0, key=np.clip(1.15 - (YY - 420) / 800, .35, 1))
    ov = np.clip((E.scroll(noise(62, 4, 5), -t * 90, -t * 210) - .5) * 3, 0, 1) * np.clip((YY - 640) / 340, 0, 1)
    cv *= 1 - (ov * .85)[..., None]
    E.ash(cv, t, 200, 25, 200, size=1.3)
    return E.finish(cv, shk(t, 13 * min(hit, 1)), .75 * np.exp(-t * 9) + (.4 * np.exp(-(t - b * 2) * 14) if t >= b * 2 else 0), BONE)


def earth(cv, cx, cy, r, t):
    d = np.hypot(XX - cx, YY - cy)
    m = np.clip((r - d) / 1.5, 0, 1)
    nz = np.clip(1 - (d / r) ** 2, 0, 1) ** .5
    u, v = (XX - cx) / r, (YY - cy) / r
    n = noise(71, 5, 6, 2048, 1024)
    lon = (np.arcsin(np.clip(u / np.sqrt(np.clip(1 - v * v, 1e-4, 1)), -1, 1)) / 6.2832 + .32 + t * .003) * 2048
    lat = (np.arcsin(np.clip(v, -1, 1)) / 3.1416 + .5) * 1024
    f = cv2.remap(n, lon.astype(np.float32), lat.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    cl = cv2.remap(noise(72, 9, 6, 2048, 1024), (lon + t * 6).astype(np.float32), lat.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    land = np.clip((f - .53) * 40, 0, 1)[..., None]
    col = C('#123a6b') * (1 - land) + C('#3b5a43') * land
    col = col + np.clip((cl - .56) * 7, 0, 1)[..., None] * C('#dfe9f5') * .7
    day = np.clip(-u * .8 - v * .75 + nz * .3 + .12, 0, 1)[..., None]
    city = (np.clip(noise(73, 150, 2) - .74, 0, 1) * 5)[..., None] * land * C('#ffcf8a') * (1 - np.clip(day * 4, 0, 1))
    cv *= 1 - m[..., None]
    cv += m[..., None] * (col * (day * 1.15 + .035) + city * .6)
    rim = np.exp(-np.abs(d - r) / 16) * .9 + np.exp(-np.clip(d - r, 0, 999) / 60) * .35 * (d > r)
    cv += (rim * np.clip(-(XX - cx) / r * .8 - (YY - cy) / r * .75 + .35, .05, 1))[..., None] * C('#78b4ff')


def s_lights(t, T):
    """Five lights leave the Graveyard World and cross space to Earth."""
    p = t / T
    cv = np.zeros((H, W, 3), np.float32) + E.vgrad((0, '#05070d'), (1, '#0a0f1c'))
    cv += (noise(44, 3, 6)[..., None] ** 3) * C('#3a4a78') * .5
    E.stars(cv, 14, 700, -160 * p, 0, 1.1, t)
    ex, ey, er = 1450 - 60 * p, 560, 150 + 210 * ease(p) ** 2
    earth(cv, ex, ey, er, t)
    ink = Ink()
    for i, (h, _) in enumerate(POWERS):
        q = ease((t - .12 * i) / (T - .55)) ** 1.15
        c = C(h) if i != 2 else C('#f4f7ff')
        def pos(z):
            sx, sy = -260, 760 - 40 * i
            bend = np.sin(z * 3.14) * (-430 + 185 * i)
            return sx + (ex - sx) * z, sy + (ey + (i - 2) * er * .16 - sy) * z + bend + 26 * np.sin(z * 9 + i * 2)
        n = 34
        pts = [pos(max(q - .2 * j / n, 0)) for j in range(n)]
        for j in range(n - 1):
            ink.line([pts[j], pts[j + 1]], c, 9 * (1 - j / n) + 1, (1 - j / n) ** 1.6)
        if q > .01:
            ink.dot(*pts[0], 9 - 4 * q, np.minimum(c + .45, 1))
        if q > .97:
            E.glow(cv, *pts[0], 90, c, .9)
    ink.add(cv, 2.2, 20)
    text(cv, 'The light is mine now.', 880, 60, E.CORM, 500, .03, C('#c3c7d2'), ease((t - .15) / .35) * ease((1.62 - t) / .25), x=960)
    text(cv, 'No.  Theirs.', 330, 74, E.CORM, 600, .04, k=ease((t - 1.72) / .2) * ease((T - t) / .2), x=620)
    return E.finish(cv, flash=ease((t - T + .3) / .3) * .95)


# ---------- act two: the five ----------

def room_ny(cv, t):
    cv += E.vgrad((0, '#141019'), (1, '#1d1418'))
    for i in range(4):
        x0, x1 = 80 + i * 460, 480 + i * 460
        w = ((XX > x0) & (XX < x1) & (YY > 180) & (YY < 720)).astype(np.float32)
        sky = np.zeros_like(cv) + E.vgrad((.1, '#10162a'), (.7, '#2c2f4c'))
        r = np.random.default_rng(40)
        for j in range(26):
            bx, bw, bh = r.random() * W, 50 + 80 * r.random(), 160 + 300 * r.random()
            b = (XX > bx) & (XX < bx + bw) & (YY > 760 - bh)
            lit = ((XX - bx) % 16 < 7) & ((YY - 760 + bh) % 22 < 10) & (noise(45 + j % 3, 90, 1) > .6)
            sky[b] = C('#0b0e19')
            sky[b & lit] = C('#ffd48a') * .75
        cv *= 1 - w[..., None]
        cv += sky * w[..., None]
    E.glow(cv, 200, 900, 1100, C('#ff5a1c'), .55)
    E.flames(cv, t, 1.06, .5, .9)


def room_vale(cv, t):
    cv += E.vgrad((0, '#0d1526'), (.75, '#1c2a45'), (.76, '#141b2b'), (1, '#0b101c'))
    for i in range(6):
        x = 90 + i * 350
        a = np.abs(XX - x - 110)
        cv += ((a < 105) & (YY > 170) & (YY < 780))[..., None] * C('#26395e') * .45 + ((np.abs(a - 105) < 2) & (YY > 170) & (YY < 780))[..., None] * C('#5d7bb0') * .5
    cv += (np.exp(-((XX - 960) / 420) ** 2) * .5)[..., None] * C('#2f6bff')
    E.rain(cv, t, 420, C('#8fbcff'), .75, 480, 1440)
    ink = Ink()
    for i in range(9):
        q = (t * 1.3 + i / 9) % 1
        cv2.ellipse(ink.a, (960 + (i * 137) % 700 - 350, 905 + (i * 53) % 60), (int(110 * q), int(24 * q)), 0, 0, 360, tuple(float(v) for v in C('#9cc4ff') * 255 * (1 - q)), 2, cv2.LINE_AA)
    ink.add(cv, .6)


def room_seoul(cv, t):
    cv += E.vgrad((0, '#a9b9bd'), (.72, '#d6dcd8'), (.73, '#a68d6c'), (1, '#6f5b44'))
    for i in range(5):
        x = 60 + i * 390
        cv += (((XX > x) & (XX < x + 320) & (YY > 160) & (YY < 640))[..., None] * C('#fffbe9') * .42)
        cv *= 1 - (((np.abs(XX - x - 160) < 4) | (np.abs(YY - 400) < 4)) & (XX > x) & (XX < x + 320) & (YY > 160) & (YY < 640))[..., None] * .35
        s = np.clip(1 - np.abs((XX - (x + 160 + (YY - 640) * .7)) / 170), 0, 1) * (YY > 790)
        cv += (s * .3)[..., None] * C('#fff0c8')
    for x in (330, 1610):
        cv[:, x - 7:x + 7] = C('#8d744f') * (.75 + .25 * np.sin(YY[:, x - 7:x + 7] / 5 + XX[:, x - 7:x + 7] / 3))[..., None]


def room_hyd(cv, t):
    cv += E.vgrad((0, '#f3dcae'), (.45, '#f7e6c2'), (.8, '#c9a470'), (1, '#8d6a45'))
    E.glow(cv, 960, 330, 620, C('#fff2c4'), .5)
    for side in (-1, 1):
        for i in range(4):
            x = 960 + side * (330 + i * 230)
            m = ((XX - x) * side > 0) & (YY > 330 - i * 75) & (YY < 830 + i * 60)
            cv[m] = (C(('#c98f5c', '#b9794a', '#d3a573', '#a96d45')[i]) * (.88 + .18 * noise(80 + i, 30, 4))[..., None])[m]
            d = m & (np.abs((XX - x) * side - 110) < 44) & (YY > 520 - i * 20) & (YY < 790 + i * 30)
            cv[d] = C('#4d5f6b') * .8
    n = E.scroll(noise(85, 5, 5), t * 60, 0) * np.clip((YY - 600) / 300, 0, 1)
    cv += (n * .35)[..., None] * C('#ffe3ae')


def room_ldn(cv, t):
    cv += E.vgrad((0, '#1a1d22'), (.78, '#2a2c31'), (.79, '#17181b'), (1, '#0f1012'))
    m = (XX > 560) & (XX < 1880) & (YY > 150) & (YY < 830)
    g = np.zeros_like(cv) + E.vgrad((.1, '#26303f'), (.8, '#3b4555'))
    r = np.random.default_rng(12)
    for x, y, s, q in r.random((40, 4)):
        E.glow(g, 560 + x * 1320, 480 + y * 330, 16 + 34 * s, C(('#ffcf8f', '#ffe9c9', '#c7d8f2')[int(q * 3)]), .4)
    E.rain(g, t, 320, C('#c9d6ea'), .5, 540, 1900, 1500, 46)
    cv[m] = g[m]
    for x in (560, 1220, 1880):
        cv += (np.exp(-((XX - x) / 9) ** 2) * ((YY > 150) & (YY < 830)))[..., None] * C('#0d0e10')
        cv[:, x - 12:min(x + 12, W)] *= .3
    E.glow(cv, 270, 210, 520, C('#ffca86'), .5)


def field(cv, t, a, b, c):
    """Elemental backdrop behind an armoured reveal."""
    cv += C(a) * .5
    E.glow(cv, 960, 560, 900, C(b), .8)
    E.glow(cv, 960, 560, 420, C(c), .35)
    n = noise(90, 5, 5)
    cv *= (.55 + .8 * E.scroll(n, t * 40, -t * 90))[..., None]


HERO = {
    # name: civilian room, light on him, armour scale/anchor, field colours, light colour
    'jake': dict(title='JAKE MORENO', room=room_ny, amb=(.62, .7, 1.0), rim='#ff8a3c', a=(1520, .55, -.012), f=('#2a0706', '#b3200c', '#ff7a1e'), c='#ff6a24'),
    'adrian': dict(title='ADRIAN VALE', room=room_vale, amb=(1.0, .82, .72), rim='#6fa4ff', a=(1400, .59, .03), f=('#04112e', '#1746c8', '#4c8dff'), c='#3f7dff'),
    'jiho': dict(title='HAN JI-HO', room=room_seoul, amb=(.98, .98, .98), rim='#ffffff', a=(1500, .575, .0), f=('#032217', '#0c8f50', '#3df09a'), c='#2ee88a'),
    'rudrani': dict(title='RUDRANI VARMA', room=room_hyd, amb=(.88, .95, 1.03), rim='#fff0c0', a=(1330, .497, -.01), f=('#241503', '#a8690c', '#ffc640'), c='#ffc02e'),
    'marcus': dict(title='MARCUS COLE', room=room_ldn, amb=(.82, .8, .86), rim='#ffdcae', a=(1400, .60, .025), f=('#10131c', '#76839e', '#f2f6ff'), c='#f4f8ff'),
}


def element(cv, name, t, front):
    c = C(HERO[name]['c'])
    if name == 'jake':
        if front:
            E.embers(cv, t, C('#ffb347'), 150, 4, 420, 1., size=1.5)
            E.flames(cv, t + 5, 1.08, .26, .92)
        else:
            E.flames(cv, t, 1.0, .85, .8)
    elif name == 'adrian':
        ink = Ink()
        for i in range(9 if front else 16):
            r = np.random.default_rng(i + 60 * front)
            a0, R, th = r.random() * 6.28, 420 + 420 * r.random(), 2 + 11 * r.random()
            a = np.linspace(0, 1.2 + r.random(), 40) + a0 + t * (2.2 + r.random())
            ys = 620 + (r.random() - .5) * 620
            pts = np.stack([960 + np.cos(a) * R, ys + np.sin(a) * R * .22], -1)
            sel = (np.sin(a) > 0) if front else (np.sin(a) <= 0)
            for q in range(39):
                if sel[q]:
                    ink.line(pts[q:q + 2], C('#5f9bff') if i % 3 else C('#d8e8ff'), th * np.sin(q / 39 * 3.14) + 1, .85)
        ink.add(cv, .9, 16)
        if front:
            r = np.random.default_rng(77)
            ink = Ink()
            for x, y, z in r.random((90, 3)):           # drops hang in the air
                X, Y, s = x * W, y * H + 8 * np.sin(t * 2 + x * 30), 2 + 7 * z ** 3
                ink.dot(X, Y, s, C('#7fb0ff'), .8)
                ink.dot(X - s * .3, Y - s * .3, s * .35, C('#ffffff'))
            ink.add(cv, .6, 10)
    elif name == 'jiho':
        ink = Ink()
        for i in range(12 if front else 26):
            r = np.random.default_rng(i + 90 * front)
            y, a0, R = r.random() * 1000 + 60, r.random() * 6.28, 0
            R = 300 + (1080 - y) * -.35 + 620 * r.random() + 160
            a = np.linspace(0, .9 + 1.3 * r.random(), 34) + a0 + t * (4 + 3 * r.random())
            sel = (np.sin(a) > .05) if front else (np.sin(a) <= .05)
            pts = np.stack([960 + np.cos(a) * R, y - np.linspace(0, 60, 34) + np.sin(a) * R * .16], -1)
            for q in range(33):
                if sel[q]:
                    ink.line(pts[q:q + 2], C('#8dffc4') if i % 4 == 0 else c, 1 + 5 * np.sin(q / 33 * 3.14) * r.random(), .7)
        ink.add(cv, 1., 14)
    elif name == 'rudrani':
        if front:
            E.rocks(cv, t, C('#4a3620'), C('#ffcf52'), 12, 18, 420)
            E.embers(cv, t, C('#ffd873'), 110, 14, 300, 1.)
        else:
            E.rocks(cv, t, C('#3a2a18'), C('#ffbf3a'), 34, 8, 300)
            ink, r = Ink(), np.random.default_rng(4)
            for i in range(11):                         # the ground splits with gold light
                th = np.pi * (i + .5) / 11
                E.bolt(ink, r, (960, 930), (960 + np.cos(th) * 1300, 930 - np.sin(th) * -170 + 20), C('#ffd560'), 6, .07, 5)
            ink.add(cv, 1.8, 22)
    else:
        hold = BAR / 8                                  # about two strikes a second, each fading: safe for photosensitive viewers
        ink, r = Ink(), rnd(t // hold * hold, 8 + front)
        fade = .12 + .88 * np.exp(-(t % hold) * 5)
        for i in range(2 if front else 6):              # white light only: his power colour
            x = r.random() * W if not front else (420 + 1080 * r.integers(0, 2) + r.normal(0, 70))
            E.bolt(ink, r, (x, 100), (x + r.normal(0, 260), 1000), C('#ffffff'), 5 if front else 4, .1, 7, .9 * fade)
        ink.add(cv, 1.7, 22)
        if front:
            E.embers(cv, t, C('#ffffff'), 70, 24, 260, .8)


def hero(name):
    h = HERO[name]

    def f(t, T):
        cut = BAR / 4 * 1.5
        c = C(h['c'])
        cv = np.zeros((H, W, 3), np.float32)
        if t < cut:
            p = t / cut
            h['room'](cv, t)
            cv = E.blur(cv, 5, 2)
            pulse = np.exp(-((t - .16) / .13) ** 2)     # the shared pulse: every light dips
            s = warp(f'{name}_c', 960, 250 - 24 * p, 1560 + 130 * p, .5, 0, 0, t, .5)
            comp(cv, s, h['amb'], C(h['rim']), (-9, -7), .7, 0, key=np.clip(1.12 - (YY - 300) / 1500, .5, 1))
            if name == 'jake':
                E.embers(cv, t, C('#ffa040'), 70, 3, 300, .9)
            if name == 'adrian':
                E.rain(cv, t, 80, C('#a9ccff'), .6, 420, 1500, 2300, 110, 9)
            cv *= 1 - .72 * pulse
            if t > cut - .35:                           # light climbs up him before the change
                q = ease((t - cut + .35) / .35)
                E.glow(cv, 960, 1000 - 380 * q, 260 + 900 * q, c, 1.5 * q)
            return E.finish(cv, shk(t, 7 * ease((t - cut + .3) / .3)))
        q = t - cut
        p = q / (T - cut)
        field(cv, t, *h['f'])
        E.speedlines(cv, t, 960, 520, c, .5 * np.exp(-q * 1.2) + .12, .2)
        element(cv, name, t, False)
        ht, ax, rot = h['a']
        z = ht * (1.1 - .1 * out(q / .5) + .035 * p)
        s = warp(f'{name}_a', 850, 262 - 14 * p, z, ax, 0 if name in ('jake', 'jiho', 'rudrani') else .035, 0, t, 1.8)
        warm = (.86, .9, .95)
        comp(cv, s, warm, np.minimum(c * 1.1 + .1, 1), (-13, -6), 1.1, 1.0 + .35 * np.sin(t * 7) ** 2, key=np.clip(1.2 - (YY - 300) / 1700, .6, 1))
        element(cv, name, t, True)
        a = ease((q - .15) / .35)
        first, last = h['title'].split(' ', 1)
        x = 1290 + 40 * (1 - out((q - .15) / .5))
        text(cv, first, 742, 46, E.CINZEL, 600, .3, k=a, gcol=c, x=x + 4, align='l', shade=.8)
        text(cv, last, 846, 104, E.CINZEL, 800, .06 + .03 * p, k=a, gcol=c, x=x, align='l', bloom=1.1, shade=.8)
        return E.finish(cv, shk(t, 16 * np.exp(-q * 7)), .95 * np.exp(-q * 8), np.minimum(c * .5 + .55, 1), zoom=1 + .05 * np.exp(-q * 7))
    return f


def s_team(t, T):
    p = t / T
    cv = np.zeros((H, W, 3), np.float32) + E.vgrad((0, '#0b0d18'), (.62, '#3a3447'), (.8, '#7a5a4c'), (1, '#1a1412'))
    E.stars(cv, 15, 300, 0, 0, .7, t)
    E.glow(cv, 960, 830, 1100, C('#ffb070'), .4)
    cv += (E.scroll(noise(52, 4, 6), t * 40, 0)[..., None] ** 2) * C('#53486a') * .4
    E.speedlines(cv, t, 960, 760, C('#fff0dc'), .16, .35)
    E.ridge(cv, 19, 905, 90, C('#17131a'), 40 * p, C('#c98a60'), .2)
    order = [('adrian', 370, 650, .59, 0), ('marcus', 1560, 650, .6, .12), ('jiho', 665, 665, .575, .24), ('rudrani', 1260, 625, .497, .36), ('jake', 960, 740, .55, .5)]
    for n, x, ht, ax, d in order:
        q = out((t - d * .9) / .4)
        if t < d * .9:
            continue
        c = C(HERO[n]['c'])
        x = 960 + (x - 960) * (1 + .06 * p)
        E.glow(cv, x, 640, 330, c, .5 * np.exp(-(t - d * .9) * 2) + .16)
        s = warp(f'{n}_a', x, 965 + 14 * p + (1 - q) * 60, ht * (1 + .05 * p), ax, 1, 0, t + d * 3, 1.6)
        comp(cv, s, (.72, .72, .8), np.minimum(c * .6 + .4, 1), (0, -9), .6, 1.1, alpha=q)
    fog = E.scroll(noise(33, 4, 5), t * 70, 0) * np.clip((YY - 800) / 160, 0, 1)
    cv *= 1 - (fog * .5)[..., None]
    cv += (fog * .32)[..., None] * C('#a5785e')
    E.embers(cv, t, C('#ffc890'), 110, 17, 200, .8)
    return E.finish(cv, shk(t, 8 * np.exp(-t * 6)), .8 * np.exp(-t * 9) + ease((t - T + .12) / .12) * .0)


def s_tear(t, T):
    p = t / T
    cv = np.zeros((H, W, 3), np.float32) + E.vgrad((0, '#04060c'), (1, '#0a1020'))
    cv += (noise(46, 3, 6)[..., None] ** 3) * C('#33406a') * .5
    E.stars(cv, 24, 700, 0, 0, 1.1, t)
    earth(cv, 960, 1500 - 30 * p, 830, t)
    ink = Ink()
    for i, (hx, _) in enumerate(POWERS):
        x, y = 560 + i * 200, 792 + abs(i - 2) ** 2 * 13 - 30 * p
        E.glow(cv, x, y, 60 + 12 * np.sin(t * 5 + i), C(hx), .9)
        ink.dot(x, y, 4, C('#ffffff'))
    ink.add(cv, 1.)
    q = ease((t - .15) / 1.5)                           # a black line opens above the planet
    r = np.random.default_rng(6)
    xs = np.linspace(-900 * q, 900 * q, 60)
    edge = (150 * q ** 2 * np.clip(1 - (xs / (900 * q + 1)) ** 2, 0, 1) ** .7)
    up = np.stack([960 + xs, 390 + r.normal(0, 13, 60) * q - edge], -1)
    dn = np.stack([960 + xs, 390 + r.normal(0, 13, 60) * q + edge * .85], -1)
    poly = np.r_[up, dn[::-1]]
    m = np.zeros((H, W), np.float32)
    cv2.fillPoly(m, [poly.astype(np.int32)], 1.)
    m = cv2.GaussianBlur(m, (0, 0), 1.5)
    cv *= 1 - (E.blur(m, 60) * .75)[..., None]
    cv *= 1 - m[..., None]
    if q > .02:
        ink = Ink()
        ink.line(up, C('#c9cfdd'), 2, .9)
        ink.line(dn, C('#c9cfdd'), 2, .5)
        ink.add(cv, .9, 14)
    b = BAR / 4
    if t > b * 1.6:                                     # the skull waits inside
        k = ease((t - b * 1.6) / .7)
        s = warp('skull', 960, 405, 2500, .537, .118, 0, t, 1)
        s = s * (m * np.clip((1 - np.hypot((XX - 960) / 175, (YY - 385) / 185)) * 5, 0, 1))[..., None]
        comp(cv, s, (.6, .56, .58), C('#dfe3ee'), (6, 6), .8, 0, alpha=k * .92)
    text(cv, 'Found you.', 870, 84, E.CORM, 600, .06, k=ease((t - b * 2.2) / .25), shade=.8)
    return E.finish(cv, shk(t, 5 * q), fade=1 if t < T - .1 else 0.)


def s_title(t, T):
    cv = np.zeros((H, W, 3), np.float32)
    q = t
    cv += (E.scroll(noise(47, 3, 6), t * 14, -t * 8)[..., None] ** 2.4) * C('#4a4038') * .55
    E.glow(cv, 960, 520, 800, C('#a86a3a'), .16 + .5 * np.exp(-q * 2.5))
    for i, (h, _) in enumerate(POWERS):                 # five lights resolve into the rule under the title
        a = ease((t - .5 - i * .06) / .5)
        c = C(h)
        x = 960 + (i - 2) * 152
        E.glow(cv, x, 640, 34, c, .8 * a)
        cv += (a * (np.abs(XX - x) < 74 * a) * np.exp(-((YY - 640) / 1.6) ** 2))[..., None] * c * .95
    E.embers(cv, t, C('#ffb46a'), 80, 19, 120, .7)
    z = 1 + .3 * np.exp(-q * 9) + .012 * t
    text(cv, 'KRON', 500 + 8 * z, int(250 * z), E.CINZEL, 800, .1, C('#f6efe0'), 1, gcol=C('#ff9d4a'), bloom=.75 + 1.2 * np.exp(-q * 3))
    text(cv, 'THE LAST LIGHT', 604, 68, E.CINZEL, 600, .36 + .02 * t, C('#eadfca'), ease((t - .43) / .5), gcol=C('#ff9d4a'))
    text(cv, 'EPISODE ONE', 742, 34, E.BARLOW, 0, .42, C('#cfc6b6'), ease((t - 1.75) / .5), bloom=.2)
    text(cv, 'The Graveyard World', 806, 52, E.CORM, 500, .04, C('#e6dfd0'), ease((t - 2.1) / .5), bloom=.3)
    return E.finish(cv, shk(t, 18 * np.exp(-q * 7)), np.exp(-q * 9), C('#fff1da'), fade=ease((T - .15 - t) / 1.3))


SHOTS = [(0, s_world), (1, s_kron), (2, s_rygor), (3, s_jioraa), (4, s_krolak), (5, s_kdarr), (6, s_lights),
         (7, hero('jake')), (8, hero('adrian')), (9, hero('jiho')), (10, hero('rudrani')), (11, hero('marcus')),
         (12, s_team), (13, s_tear), (14, s_title)]
END = 16.1
TOTAL = round(END * BAR * FPS)


def frame(n):
    t = n / FPS
    i = max(j for j, (b, _) in enumerate(SHOTS) if n >= round(b * BAR * FPS))
    b0 = round(SHOTS[i][0] * BAR * FPS) / FPS
    b1 = (round(SHOTS[i + 1][0] * BAR * FPS) if i + 1 < len(SHOTS) else TOTAL) / FPS
    return SHOTS[i][1](t - b0, b1 - b0)


def init(cache, fonts):
    E.CACHE, E.FONTS = Path(cache), Path(fonts)


def SETUP():
    pass


def part(a):
    cache, fonts, lo, hi, path = a
    init(cache, fonts)
    SETUP()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-threads', '1',
                          '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', path], stdin=subprocess.PIPE)
    for n in range(lo, hi):
        p.stdin.write(frame(n).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError(path)
    return path


def main():
    ap = argparse.ArgumentParser()
    for a in ('--cache', '--fonts', '--out'):
        ap.add_argument(a, required=True)
    ap.add_argument('--still', nargs='*', type=float)
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--bars', nargs='*', type=int, help='re-render only the shots starting at these bars and reuse the rest')
    o = ap.parse_args()
    if o.still:
        init(o.cache, o.fonts)
        SETUP()
        for s in o.still:
            cv2.imwrite(f'{o.out}/f_{s:06.2f}.png', frame(round(s * FPS)))
    else:
        tmp = Path(o.out).with_suffix('')
        tmp.mkdir(exist_ok=True)
        size = 41                                       # small parts keep the four workers evenly loaded
        jobs = [(o.cache, o.fonts, i, min(i + size, TOTAL), str(tmp / f'{i:05d}.mp4')) for i in range(0, TOTAL, size)]
        todo = jobs
        if o.bars:
            todo = [j for j in jobs if any(j[2] < round((b + 1) * BAR * FPS) and j[3] > round(b * BAR * FPS) for b in o.bars)]
        with Pool(o.jobs) as pool:
            pool.map(part, todo, chunksize=1)
        done = [j[4] for j in jobs]
        (tmp / 'list.txt').write_text(''.join(f"file '{d}'\n" for d in done))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(tmp / 'list.txt'), '-c', 'copy', o.out], check=True)
        print(TOTAL, 'frames', TOTAL / FPS, 's')


if __name__ == '__main__':
    main()
