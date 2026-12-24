"""KRON teaser trailer v2: the characters as rigged 3D models, acting and speaking.

  python trailer3d.py --cache SPRITES --models MODELS --voices VOICES --fonts FONTS --out picture.mp4

Same options as trailer.py. Backdrops and effects come from trailer.py and engine.py.
"""
import sys
from functools import lru_cache
from pathlib import Path
import cv2
import numpy as np
import soundfile as sf
import engine as E
import render3d as R
import trailer as T
from engine import C, W, H, XX, YY, Ink, ease, out, comp, text, noise
from trailer import BAR, FPS, BONE, ASH, HERO, POWERS, deck, world, shk, earth, field, element

b = BAR / 4
MODELS = VOICES = Path('.')
# voice line: (first bar of its shot, seconds into the shot, caption)
VO = {
    'vaelen': (0, .45, 'He will show mercy.  He always does.'), 'rygor': (1, 1.35, 'Then it is done.'),
    'kron1': (5, .30, 'Go.'), 'kron2': (5, 1.15, 'Let one thing here live.'),
    'kdarr1': (6, .42, 'The light is mine now.'), 'kron3': (7, .40, 'No.'), 'kron4': (7, 1.30, 'Theirs.'),
    'jake': (8, .38, 'I\u2019m not leaving them.'), 'adrian': (9, .16, 'I won\u2019t take it.  I\u2019ll ask.'), 'jiho': (10, .42, 'I\u2019ve got you!'),
    'rudrani': (11, .36, 'Stay in the car!'), 'marcus': (12, .16, 'All right.  I see you.'), 'kdarr2': (14, 1.95, 'Found you.'),
}


@lru_cache(None)
def voice(n):
    """Mouth opening and width for every film frame, measured from the recording."""
    a, sr = sf.read(VOICES / f'{n}.wav')
    a = a[:, 0] if a.ndim > 1 else a
    a = a[:-int(.6 * sr)]
    hop = sr // FPS
    k = len(a) // hop + 1
    a = np.pad(a, (0, (k + 1) * hop - len(a)))
    e, w = [], []
    for i in range(k):
        s = a[i * hop:(i + 1) * hop + hop // 3]
        sp = np.abs(np.fft.rfft(s * np.hanning(len(s))))
        fr = np.fft.rfftfreq(len(s), 1 / sr)
        e.append(np.sqrt((sp[(fr > 120) & (fr < 1400)] ** 2).sum()))
        w.append((sp[(fr > 1500) & (fr < 4000)].sum() + 1e-6) / (sp[(fr > 200) & (fr < 1500)].sum() + 1e-6))
    e = np.array(e) / (np.percentile(e, 92) + 1e-9)
    e = np.clip(e, 0, 1.1) ** .75
    e = np.where(e < .16, 0, e)
    e = np.convolve(np.pad(e, 1, 'edge'), (.18, .64, .18), 'valid')
    return e, np.clip(np.array(w), 0, 1.2)


def lips(n, t):
    e, w = voice(n)
    i = int(round((t - VO[n][1]) * FPS))
    if i < 0 or i >= len(e):
        return dict(mouth=0., wide=1.)
    return dict(mouth=float(e[i]) * .62, wide=.78 + .3 * float(min(w[i], 1)))


def talk(n, t):
    """0..1 while the line is being spoken, for head movement."""
    e, _ = voice(n)
    s = t - VO[n][1]
    return ease(s / .12) * ease((len(e) / FPS - s) / .2)


def caption(cv, names, t, y=898, col=C('#f1ede4')):
    live = [n for n in names if t >= VO[n][1] - .06]     # only the newest line shows
    for n in live[-1:]:
        e, _ = voice(n)
        s = t - VO[n][1]
        text(cv, VO[n][2], y, 44, E.CORM, 600, .02, col, ease((s + .06) / .12) * ease((len(e) / FPS + .3 - s) / .2), bloom=.15, shade=.7)


def blinks(t, *at):
    return float(max([0.] + [np.clip(1.25 - abs(t - a) / .075, 0, 1) for a in at]))


def spring(q, f=2.1, d=5.):
    """0 to 1 with a little overshoot, for weight."""
    return 0. if q <= 0 else 1 - np.exp(-d * q) * np.cos(q * f * 6.283)


def mix2(p, q, k):
    keys = set(p) | set(q)
    return {n: tuple(np.array(p.get(n, (0, 0, 0)), float) * (1 - k) + np.array(q.get(n, (0, 0, 0)), float) * k) for n in keys}


def add(p, **k):
    r = dict(p)
    for n, v in k.items():
        r[n] = tuple(np.array(r.get(n, (0, 0, 0)), float) + v)
    return r


# ---------- act one ----------

def s_world(t, T_):
    p = t / T_
    cv = np.zeros((H, W, 3), np.float32)
    world(cv, t, 960, 500 - 40 * p, 330 + 34 * p)
    E.ridge(cv, 11, 800 - 12 * p, 300, C('#2a2a2e'), 60 * p, ASH, .24)
    E.ridge(cv, 12, 915 - 26 * p, 240, C('#141417'), 150 * p, ASH, .1)
    E.ash(cv, t, 220)
    caption(cv, ['vaelen'], t)
    return E.finish(cv, fade=ease(t / 1.1))


def s_rygor(t, T_):
    p = t / T_
    cv = np.zeros((H, W, 3), np.float32)
    deck(cv, t, -170 * p)
    turn = ease((t - .35) / .8)                          # he hears it, turns, and answers
    k = talk('rygor', t)
    lift = spring(t - 2.45, 1.6, 6)
    pose = dict(head=(.05 - .05 * turn + .03 * k * np.sin(t * 9), -.42 + .42 * turn, .03 * k), chest=(0, -.16 + .2 * turn, 0),
                uarmL=(.16 * lift, 0, -.16 * lift), farmL=(.2 * lift, 0, -.1 * lift), uarmR=(0, 0, .05 + .07 * lift), spine=(.03 - .05 * lift, 0, 0))
    s = R.draw('rygor', 960 - 26 * p, 196 - 26 * p, 1650 + 300 * ease(p), .42, 0, .42 - .5 * ease(p * 1.1), .02, pose, t, .8,
               blink=blinks(t, .5, 2.75), light=(-.75, -.45, .6), amb=.55, **lips('rygor', t))
    comp(cv, s, (.8, .76, .72), C('#b9c8e4'), (-9, -6), .7, .9, key=np.clip(1.15 - (YY - 300) / 1400, .5, 1))
    if t > 2.45:                                         # chain pulls taut
        ink, r, q = Ink(), np.random.default_rng(5), t - 2.45
        x0, y0 = R.locate(.8, .46)
        for a, v, l in r.random((40, 3)):
            if q < .2 + .5 * l:
                th, sp = a * 6.283, 300 + 1000 * v
                x, y = x0 + np.cos(th) * sp * q, y0 + np.sin(th) * sp * q + 900 * q * q
                ink.line([(x, y), (x - np.cos(th) * 24, y - np.sin(th) * 24 - 20 * q)], C('#ffcf8a'), 2, 1 - q / (.2 + .5 * l))
        ink.add(cv, 1.4, 12)
    E.ash(cv, t, 70, 22, 18, C('#8d97ab'), .35)
    caption(cv, ['rygor'], t)
    return E.finish(cv, shk(t, 8 * np.exp(-max(t - 2.45, 0) * 5) * (t > 2.45)))


def s_krolak(t, T_):
    p = t / T_
    cv = np.zeros((H, W, 3), np.float32)
    deck(cv, t, 40 + 130 * p)
    d = np.hypot(XX - 960 - 60 * (p - .5), YY - 470)
    cv *= 1 - (.85 * np.clip((430 - d) / 3, 0, 1))[..., None]
    cv += (np.exp(-((d - 430) / 6) ** 2) * .5 + np.exp(-((d - 392) / 3) ** 2) * .3)[..., None] * C('#8c97ad')
    cuts = [0, b, b * 2, b * 2.5, b * 3]
    i = max(j for j in range(5) if t >= cuts[j] - 1e-6)
    since = t - cuts[i]
    hit = np.exp(-since * 9) if i else 0
    push = .5 * p + .5 * ease((t - b * 3) / .5)
    ht = 1950 + 420 * push
    n = f'krolak{i + 1}'
    k = E.mips(n)[0].shape[0] / E.mips('krolak1')[0].shape[0]
    snap = spring(t - b * 3, 1.8, 6)
    jolt = .05 * hit * (i > 1)
    pose = dict(head=(.1 * ease((t - .5) / .4) - .16 * snap + jolt, -.2 * ease(p * 2) + .22 * snap, jolt), chest=(-.04 * snap, 0, 0),
                uarmR=(.35 * snap, 0, .1 * snap), farmR=(.5 * snap, 0, 0), uarmL=(.12 * snap, 0, -.06 * snap))
    s = R.draw(n, 960, 1010 + ht * (.63 + .05 * push), ht * k, .455, 1, .5 - .62 * ease(p * 1.05), 0, pose, t, .3, light=(-.7, -.5, .6), amb=.6)
    comp(cv, s, (.9, .8, .82), C('#a9b9da'), (-9, -6), .6, 1.05 + 1.2 * hit)
    V = C('#8a3ffc')
    E.glow(cv, 960, 560, 700, V, .1 + .34 * hit)
    if i in (1, 2, 3):
        ink, r = Ink(), T.rnd(t // .125 * .125, 3)
        x0, y0 = R.locate(.445, .235)
        x1, y1 = R.locate(.45, .12)
        for _ in range(3):
            E.bolt(ink, r, (x0 + r.normal(0, 20), y0), (x1 + r.normal(0, 60), y1 + r.normal(0, 40)), C('#c79bff'), 3, .13, 5, .5 + .4 * hit)
        ink.add(cv, 1.5, 14)
    E.embers(cv, t, C('#a56bff'), 60, 9, 150, .7)
    return E.finish(cv, shk(t, 12 * hit), .3 * hit if i == 4 else 0, C('#c9a4ff'))


def s_jioraa(t, T_):
    p = t / T_
    cv = np.zeros((H, W, 3), np.float32) + E.vgrad((0, '#06080d'), (.6, '#141a26'), (1, '#0a0d14'))
    ink = Ink()
    for i in range(1, 15):
        a = .5 + .5 * np.sin(t * 3 - i * .7)
        cv2.ellipse(ink.a, (960, 935), (int(i * 92 + 20), int(i * 21 + 6)), 0, 0, 360, tuple(float(v) for v in C('#aebfd8') * 255 * (.16 + .55 * a) * (1 - i / 17)), 2, cv2.LINE_AA)
    for i in range(18):
        a = i / 18 * 6.283 + .1 + .12 * p
        ink.line([(960 + np.cos(a) * 110, 935 + np.sin(a) * 26), (960 + np.cos(a) * 1500, 935 + np.sin(a) * 345)], C('#8fa3c2'), 2, .3)
    ink.add(cv, 1.6, 22)
    E.glow(cv, 960, 470, 560, C('#51627f'), .5)
    up = ease((t - .25) / 1.1)                           # head bowed, then she looks up
    pose = dict(head=(.07 - .07 * up, .1 - .14 * up, -.06 + .03 * up), chest=(.05 - .05 * up, 0, 0))
    s = R.draw('jioraa', 960, 215 - 40 * p, 1950 + 420 * p, .5, 0, -.13 + .19 * ease(p), 0, pose, t, 1.6,
               blink=max(blinks(t, 2.75), .55 * (1 - ease((t - .3) / .6))), light=(-.4, -.7, .7), amb=.8)
    comp(cv, s, (.94, .87, .83), C('#dce8ff'), (-8, -6), .5, 0, key=np.clip(1.25 - (YY - 200) / 1000, .45, 1))
    q = ease((t - 1.05) / .7)
    if t > .95:
        k = ease((t - .95) / .2)
        ex, ey = R.locate(.577, .1148 + .0185 * q)
        sx, sy = R.locate(.577, .1148)
        ink = Ink()
        ink.line([(sx, sy), (ex, ey)], C('#e8f2ff'), 2, .5 * k)
        ink.dot(ex, ey, 5.5, C('#ffffff'), k)
        f = T.seg(t, 1.75, 1.93)
        if f:
            gl = np.exp(-(t - 1.75) * 2)
            for a in range(6):
                th = a * np.pi / 3 + .3
                ink.line([(ex, ey), (ex + np.cos(th) * 32 * f, ey + np.sin(th) * 32 * f)], C('#dcecff'), 2, .35 + .65 * gl)
        ink.add(cv, 1.6, 12)
    E.ash(cv, t, 80, 32, 10, C('#cfdcf2'), .5)
    return E.finish(cv, fade=ease((T_ - t) / .22))


def walk(t, k=1., rate=1.17):
    """Walk cycle towards the camera, one step per beat."""
    a = t * rate * 3.1416
    s, c = np.sin(a), np.cos(a)
    bob = -abs(np.cos(a)) * .008 * k
    return dict(thighR=(.42 * s * k, 0, 0), shinR=(-.55 * max(0, c) * k, 0, 0), thighL=(-.42 * s * k, 0, 0), shinL=(-.55 * max(0, -c) * k, 0, 0),
                uarmR=(-.24 * s * k, 0, .07), farmR=(.18 * k, 0, 0), uarmL=(.24 * s * k, 0, -.07), farmL=(.18 * k, 0, 0),
                spine=(0, .06 * s * k, .02 * s * k), chest=(.03, -.1 * s * k, -.025 * s * k), head=(-.02, .05 * s * k, .01 * s * k)), bob


def kron(cv, s, t, show=0.):
    """KRON stays in deep shadow with a red rim: his face design is still open."""
    dark = (.10 + .12 * np.clip((YY - 420) / 700, 0, 1) + show)[..., None]
    a, col = s[..., 3:], s[..., :3]
    mx, mn = col.max(-1), col.min(-1)
    em = np.clip((mx - .62) / .3, 0, 1) * np.clip((mx - mn - .3) / .3, 0, 1)
    v = .16 + .3 * np.exp(-(((t % 1.714) - .25) / .16) ** 2) + .22 * np.exp(-(((t % 1.714) - .62) / .16) ** 2)
    comp(cv, s, (.9, .92, 1), C('#dfe2ea'), (11, 7), .9, 0, dark=dark)
    al = s[..., 3]
    red = np.clip((col[..., 2] - col[..., 1] * 2.2) * 3, 0, 1) * al
    sh = cv2.warpAffine(cv2.GaussianBlur(al, (0, 0), 14), np.float32([[1, 0, 24], [0, 1, 12]]), (W, H))
    cv += (np.clip(al - sh, 0, 1) * red)[..., None] * C('#ff4a30') * .5 + col * red[..., None] * .16
    return (col * em[..., None]), v


def s_kron_walk(t, T_):
    p = t / T_
    cv = np.zeros((H, W, 3), np.float32)
    world(cv, t, 960, 470, 400 + 20 * p, 30 * p)
    E.ridge(cv, 14, 850, 110, C('#1c1c20'), 60 * p, ASH, .2)
    pose, bob = walk(t + .2)
    ht = 640 + 330 * p ** 1.25
    s = R.draw('kron', 960, 930 + 130 * p + bob * ht, ht, .5, 1, .10 * np.sin(t * .9), 0, pose, t, 2.4, light=(.5, -.5, .6))
    em, v = kron(cv, s, t)
    cv += em * v * 1.7 + E.blur(em, 24) * v * 2.2
    g = np.exp(-((XX - 960) / 330) ** 2 - ((YY - 905 - 90 * p) / 26) ** 2)
    cv += (g * .12)[..., None] * ASH                     # ash kicked up by each step
    fog = E.scroll(noise(33, 4, 5), t * 90, 0) * np.clip((YY - 820) / 160, 0, 1)
    cv *= 1 - (fog * .7)[..., None]
    cv += (fog * .3)[..., None] * ASH
    E.ash(cv, t + 9, 260, 5, 150, size=1.2)
    return E.finish(cv, (0, 3 * abs(np.sin((t + .2) * 1.17 * 3.1416))))


def s_kron_speak(t, T_):
    p = t / T_
    cv = np.zeros((H, W, 3), np.float32)
    world(cv, t, 1080 - 60 * p, 480, 560 + 20 * p, 40 * p)
    k = max(talk('kron1', t), talk('kron2', t))
    away = ease((t - 2.95) / .45)
    pose = dict(head=(.05 + .03 * k * np.sin(t * 7), .1 - .5 * away, .02), chest=(0, .06 - .22 * away, 0))
    m = lips('kron1', t) if t < 1.05 else lips('kron2', t)
    s = R.draw('kron', 930 - 30 * p, 205 - 20 * p, 2500 + 160 * p, .5, 0, .34 - .22 * ease(p), 0, pose, t, 2.4, blink=blinks(t, 1.0, 2.95), light=(.6, -.4, .6), **m)
    em, v = kron(cv, s, t, .10)
    cv += (em * v * 1.5 + E.blur(em, 24) * v * 1.8) * np.clip((YY - 640) / 60, 0, 1)[..., None]
    E.ash(cv, t + 9, 260, 5, 130, size=1.2)
    E.ash(cv, t, 24, 15, 260, k=.35, size=5)
    caption(cv, ['kron1', 'kron2'], t)
    return E.finish(cv)


def s_kdarr(t, T_):
    p = t / T_
    cv = np.zeros((H, W, 3), np.float32)
    world(cv, t, 960, 455, 520 + 40 * p, -90 * p)
    E.ridge(cv, 17, 930, 130, C('#161619'), 130 * p, ASH, .15)
    big = t >= b * 3
    skull = big or b * 1.5 <= t < b * 1.5 + .17
    k = talk('kdarr1', t)
    rise = spring(t - .05, 1.1, 3.4)
    pose = dict(uarmR=(.1, 0, .14 + .1 * rise), farmR=(0, 0, .08 * rise), head=(.12 - .16 * rise + .03 * k * np.sin(t * 8), .12 * np.sin(t * 1.1), .05 * k * np.sin(t * 3)), chest=(.05 - .08 * rise, 0, 0), uarmL=(.25 * k, 0, -.16 * k), farmL=(.35 * k, 0, 0))
    hit = np.exp(-t * 5) + (np.exp(-(t - b * 3) * 6) if big else 0)
    if big:
        q = (t - b * 3) / b
        s = R.draw('skull', 960, 372, 3000 + 300 * q, .4965, .125, .3 - .34 * ease(q * 1.4), 0, dict(head=(.1 - .16 * ease(q * 2), 0, 0)), t, 1.6, mouth=.5 * ease((q - .1) * 3), light=(.5, -.6, .6), amb=.6)
    else:
        n, ax, ay = ('skull', .5, .118) if skull else ('kdarr', .465, .125)
        m = lips('kdarr1', t)
        s = R.draw(n, 960, 440, 1950 + 330 * p, ax, ay, -.36 + .52 * ease(p * 1.2), 0, pose, t, 2.2, blink=blinks(t, .3), light=(.6, -.5, .6), amb=.6, **m)
    w = E.scroll(noise(61, 5, 5), t * 120, -t * 160)
    m = np.clip((w - .42) * 3.4, 0, 1) * np.exp(-((XX - 960) / (560 + 200 * p)) ** 2) * np.clip((YY - 180) / 500, 0, 1)
    cv *= 1 - (m * .92)[..., None]
    comp(cv, s, (.76, .72, .74), C('#e4e6ee'), (8, 6), .75, 0, key=np.clip(1.15 - (YY - 420) / 800, .35, 1))
    ov = np.clip((E.scroll(noise(62, 4, 5), -t * 90, -t * 210) - .5) * 3, 0, 1) * np.clip((YY - 640) / 340, 0, 1)
    cv *= 1 - (ov * .85)[..., None]
    E.ash(cv, t, 200, 25, 200, size=1.3)
    caption(cv, ['kdarr1'], t)
    return E.finish(cv, shk(t, 13 * min(hit, 1)), .7 * np.exp(-t * 9), BONE)


def s_lights(t, T_):
    old = T.text
    T.text = lambda *a, **k: None                        # the lines are spoken now
    fin, T.E.finish = E.finish, lambda cv, *a, **k: (caption(cv, ['kron3', 'kron4'], t), fin(cv, *a, **k))[1]
    try:
        return T.s_lights(t, T_)
    finally:
        T.text, T.E.finish = old, fin


# ---------- act two ----------

CUT = b * 2
# everyday acting: yaw path, head path, gesture
CIVS = {
    'jake': dict(yaw=(-.36, .1), look=(-.34, .06), g=dict(uarmR=(.25, 0, .1), farmR=(.55, 0, 0), chest=(0, .06, 0))),
    'adrian': dict(yaw=(.36, -.06), look=(.24, 0), g=dict(uarmR=(.5, 0, .14), farmR=(.75, 0, .1), head=(.05, 0, .05))),
    'jiho': dict(yaw=(-.18, .14), look=(.2, -.04), g=dict(uarmL=(.6, 0, -.3), farmL=(.5, 0, -.1), chest=(.06, -.1, .04))),
    'rudrani': dict(yaw=(.32, -.12), look=(-.3, .08), g=dict(uarmR=(.35, 0, .22), farmR=(.5, 0, .1), uarmL=(.35, 0, -.22), farmL=(.5, 0, -.1), chest=(.08, 0, 0))),
    'marcus': dict(yaw=(-.3, .1), look=(-.2, .05), g=dict(uarmR=(.1, 0, .04), head=(.07, 0, .04), chest=(.04, 0, 0))),
}
# armoured acting: wind-up, strike, camera yaw
ARM = {
    'jake': (dict(uarmR=(-.2, 0, -.1), chest=(.06, .3, 0), head=(.1, -.2, 0)), dict(uarmR=(.25, 0, .62), farmR=(.1, 0, .45), handR=(0, 0, .2), chest=(-.03, -.12, .03), uarmL=(0, 0, -.12), head=(0, .1, 0), thighL=(0, 0, -.05)), (-.55, .06)),
    'adrian': (dict(uarmR=(.2, 0, .5), farmR=(0, 0, .3), chest=(-.06, -.2, 0)), dict(uarmR=(.1, 0, .06), chest=(.02, .06, 0), uarmL=(.2, 0, -.3), farmL=(.3, 0, -.2)), (.5, -.06)),
    'jiho': (dict(uarmR=(-.3, 0, -.05), chest=(.05, .5, .04), head=(0, -.4, 0)), dict(uarmR=(.3, 0, .5), farmR=(.1, 0, .3), chest=(0, -.1, -.03), uarmL=(.3, 0, -.35), farmL=(.4, 0, 0), thighR=(0, 0, .06), thighL=(0, 0, -.06)), (-.4, .05)),
    'rudrani': (dict(uarmR=(.4, 0, .85), farmR=(0, 0, .3), uarmL=(.4, 0, -.85), farmL=(0, 0, -.3), chest=(-.1, 0, 0), head=(-.1, 0, 0)), dict(uarmR=(.2, 0, .42), farmR=(.1, 0, .3), handR=(0, 0, .15), uarmL=(.12, 0, -.1), chest=(.05, 0, 0), head=(-.02, 0, 0)), (.34, -.05)),
    'marcus': (dict(uarmR=(-.1, 0, -.1), chest=(.05, .4, 0), head=(.1, -.3, 0)), dict(uarmR=(.35, 0, .16), farmR=(.1, 0, .12), chest=(-.02, -.12, 0), uarmL=(0, 0, -.14), farmL=(.35, 0, 0)), (-.5, .08)),
}


def hero(name):
    h, civ = HERO[name], CIVS[name]

    def f(t, T_):
        c = C(h['c'])
        cv = np.zeros((H, W, 3), np.float32)
        if t < CUT:
            p = t / CUT
            h['room'](cv, t)
            cv = E.blur(cv, 5, 2)
            pulse = np.exp(-((t - .14) / .12) ** 2)
            tn, k = ease((t - .12) / .4), talk(name, t)
            g = ease((t - VO[name][1] - .1) / .4)
            pose = {n: tuple(np.array(v) * g) for n, v in civ['g'].items()}
            pose = add(pose, head=(.03 * k * np.sin(t * 10), civ['look'][0] * (1 - tn) + civ['look'][1] * tn, .03 * k * np.sin(t * 6)))
            y0, y1 = civ['yaw']
            s = R.draw(f'{name}_c', 960, 236 - 30 * p, 1700 + 220 * p, .49, 0, y0 + (y1 - y0) * ease(p), 0, pose, t, .6, blink=blinks(t, .16, 1.5), light=(-.5, -.6, .7), amb=.82, **lips(name, t))
            comp(cv, s, h['amb'], C(h['rim']), (-8, -6), .45, 0, key=np.clip(1.12 - (YY - 300) / 1500, .5, 1))
            if name == 'jake':
                E.embers(cv, t, C('#ffa040'), 70, 3, 300, .9)
            if name == 'adrian':
                E.rain(cv, t, 80, C('#a9ccff'), .6, 420, 1500, 2300, 110, 9)
            cv *= 1 - .6 * pulse
            if t > CUT - .3:
                q = ease((t - CUT + .3) / .3)
                E.glow(cv, 960, 1000 - 380 * q, 260 + 900 * q, c, 1.5 * q)
            caption(cv, [name], t)
            return E.finish(cv, shk(t, 7 * ease((t - CUT + .25) / .25)))
        q = t - CUT
        p = q / (T_ - CUT)
        field(cv, t, *h['f'])
        E.speedlines(cv, t, 960, 520, c, .5 * np.exp(-q * 1.2) + .12, .2)
        element(cv, name, t, False)
        ht, ax, _ = h['a']
        wind, strike, (y0, y1) = ARM[name]
        k = spring(q - .12, 1.5, 6.5)
        pose = mix2(wind, strike, k)
        ht = ht * .9 * (1.06 - .06 * out(q / .5) + .05 * p)
        s = R.draw(f'{name}_a', 850, 270 - 14 * p, ht, ax, 0 if name in ('jake', 'jiho', 'rudrani') else .035, y0 + (y1 - y0) * spring(q - .04, 1., 5.5) + .1 * p, 0,
                   pose, t, 2.2, blink=blinks(q, .1), light=(-.6, -.5, .65), amb=.68)
        comp(cv, s, (.9, .94, .98), np.minimum(c * 1.1 + .1, 1), (-10, -5), .8, 1.0 + .3 * np.sin(t * 7) ** 2, key=np.clip(1.2 - (YY - 300) / 1700, .6, 1))
        element(cv, name, t, True)
        a = ease((q - .15) / .3)
        first, last = h['title'].split(' ', 1)
        x = 1310 + 40 * (1 - out((q - .15) / .5))
        text(cv, first, 742, 46, E.CINZEL, 600, .3, k=a, gcol=c, x=x + 4, align='l', shade=.8)
        text(cv, last, 846, 104, E.CINZEL, 800, .06 + .03 * p, k=a, gcol=c, x=x, align='l', bloom=1.1, shade=.8)
        land = np.exp(-max(q - .3, 0) * 8) * (q > .3)
        return E.finish(cv, shk(t, 16 * np.exp(-q * 7) + 9 * land), .95 * np.exp(-q * 8), np.minimum(c * .5 + .55, 1), zoom=1 + .05 * np.exp(-q * 7))
    return f


def s_team(t, T_):
    p = t / T_
    cv = np.zeros((H, W, 3), np.float32) + E.vgrad((0, '#0b0d18'), (.62, '#3a3447'), (.8, '#7a5a4c'), (1, '#1a1412'))
    E.stars(cv, 15, 300, 60 * p, 0, .7, t)
    E.glow(cv, 960, 830, 1100, C('#ffb070'), .4)
    cv += (E.scroll(noise(52, 4, 6), t * 40, 0)[..., None] ** 2) * C('#53486a') * .4
    E.speedlines(cv, t, 960, 760, C('#fff0dc'), .16, .35)
    E.ridge(cv, 19, 905, 90, C('#17131a'), 70 * p, C('#c98a60'), .2)
    up = ease((t - b * 2.6) / .6)                        # together, they look up
    orbit = .22 - .44 * ease(p)
    order = [('adrian', 370, 640, .59, 0, .16), ('marcus', 1560, 640, .6, .12, -.2), ('jiho', 665, 655, .575, .24, .1), ('rudrani', 1260, 615, .497, .36, -.1), ('jake', 960, 740, .55, .5, 0)]
    for i, (n, x, ht, ax, d, yaw) in enumerate(order):
        d *= .9
        if t < d:
            continue
        q, c = out((t - d) / .4), C(HERO[n]['c'])
        k = spring(t - d, 1.4, 6)
        z = {'jake': .1, 'jiho': 0, 'rudrani': 0}.get(n, -.12)
        x = 960 + (x - 960) * (1 + .06 * p) + orbit * z * 900
        E.glow(cv, x, 640, 330, c, .5 * np.exp(-(t - d) * 2) + .16)
        w, st, _ = ARM[n]
        pose = {m: tuple(np.array(v) * (.45 + .25 * (1 - k))) for m, v in st.items() if m not in ('chest', 'head')}
        pose['head'] = (-.045 * up + .02 * np.sin(t * 1.3 + i), -yaw * .8 + .05 * np.sin(t * 1.1 + i * 2) * (1 - up), 0)
        pose['chest'] = (.05 * (1 - k) - .03 * up, 0, .015 * np.sin(t * 1.5 + i))
        s = R.draw(f'{n}_a', x, 965 + 14 * p, ht * (1 + .05 * p), ax, 1, yaw + orbit, 0, pose, t + d * 3, 2., blink=blinks(t, 1.0 + .23 * i, 2.5 + .1 * i), light=(-.3, -.6, .7), amb=.7)
        comp(cv, s, (.76, .76, .84), np.minimum(c * .6 + .4, 1), (0, -8), .5, 1.1, alpha=q)
    fog = E.scroll(noise(33, 4, 5), t * 70, 0) * np.clip((YY - 800) / 160, 0, 1)
    cv *= 1 - (fog * .5)[..., None]
    cv += (fog * .32)[..., None] * C('#a5785e')
    E.embers(cv, t, C('#ffc890'), 110, 17, 200, .8)
    return E.finish(cv, shk(t, 8 * np.exp(-t * 6)), .8 * np.exp(-t * 9))


def s_tear(t, T_):
    """trailer.s_tear with the 3D skull, which turns and speaks."""
    def fake(n, x, y, sc, ax, ay, r, tt, sw, *a):
        look = ease((t - 1.5) / .5)
        return R.draw('skull', x, y - 14, sc, .4965, .125, -.5 + .5 * look, 0, dict(head=(.12 - .12 * look, 0, .04 * np.sin(t * 5) * talk('kdarr2', t))), t, 1., light=(.4, -.7, .6), amb=.55, **lips('kdarr2', t))
    ow, ot = T.warp, T.text
    T.warp = fake
    T.text = lambda cv, *a, **k: caption(cv, ['kdarr2'], t)
    try:
        return T.s_tear(t, T_)
    finally:
        T.warp, T.text = ow, ot


T.SHOTS = [(0, s_world), (1, s_rygor), (2, s_krolak), (3, s_jioraa), (4, s_kron_walk), (5, s_kron_speak), (6, s_kdarr), (7, s_lights),
           (8, hero('jake')), (9, hero('adrian')), (10, hero('jiho')), (11, hero('rudrani')), (12, hero('marcus')),
           (13, s_team), (14, s_tear), (15, T.s_title)]
T.END = 17.1
T.TOTAL = round(T.END * BAR * FPS)


def opt(name):
    i = sys.argv.index(name)
    v = sys.argv[i + 1]
    del sys.argv[i:i + 2]
    return Path(v)


def setup():
    R.MODELS, R.SPRITES = MODELS, E.CACHE


if __name__ == '__main__':
    MODELS, VOICES = opt('--models'), opt('--voices')
    T.SETUP = setup
    T.main()
