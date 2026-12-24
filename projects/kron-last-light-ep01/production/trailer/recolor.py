"""Recolour the elemental suits to the director's palette. Faces, hair and skin are left alone.

  python recolor.py SPRITES OUT

Jake red/gold, Adrian blue/gold, Ji-ho white/green, Marcus yellow/black, Rudrani brown/green.
"""
import sys
from pathlib import Path
import cv2
import numpy as np

# head box kept as drawn: x0, x1, bottom (fractions of the cut-out)
HEAD = {'jake_a': (.56, .8, .16), 'adrian_a': (.48, .76, .185), 'jiho_a': (.48, .68, .155), 'marcus_a': (.5, .73, .175), 'rudrani_a': (.38, .6, .17)}


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def recolor(name, im):
    a, bgr = im[..., 3:], im[..., :3].astype(np.float32) / 255
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = [hsv[..., i].copy() for i in range(3)]
    H, W = h.shape
    X, Y = np.meshgrid(np.linspace(0, 1, W, dtype=np.float32), np.linspace(0, 1, H, dtype=np.float32))
    nh, ns, nv = h.copy(), s.copy(), v.copy()
    mix = lambda old, new, k: old * (1 - k) + new * k

    def paint(hue, sat, val, k):
        """Blend towards a flat hue in RGB, so soft masks never pass through other hues."""
        nonlocal out
        col = cv2.cvtColor(np.dstack([np.full_like(h, hue), np.clip(sat, 0, 1), np.clip(val, 0, 1)]).astype(np.float32), cv2.COLOR_HSV2BGR)
        out = out * (1 - k[..., None]) + col * k[..., None]
    out = bgr.copy()
    soft = lambda m, r: cv2.GaussianBlur(m.astype(np.float32), (0, 0), r)
    warm = step(h, 8, 16) * (1 - step(h, 58, 68)) * step(s, .18, .32)
    cool = step(h, 150, 172) * (1 - step(h, 285, 300)) * step(s, .1, .2)
    edge = v - cv2.GaussianBlur(v, (0, 0), H * .009)      # raised trim is lighter than its surroundings
    if name == 'jake_a':
        trim = np.clip(step(edge, .07, .15) * step(v, .5, .66) + step(v, .86, .95), 0, 1)
        sword = soft((X < .47) & (Y > .42) & (Y > 1.15 - 1.55 * X), 6)
        plate = warm * (1 - soft(trim, 1.2)) * (1 - sword)
        paint(4., s * 1.12 + .12, v * .92, plate * step(v, .16, .3))
        paint(43., s * 1.05, v * 1.1, warm * soft(trim, 1.2) * (1 - sword))
    elif name == 'adrian_a':
        silver = (1 - step(s, .2, .32)) * step(v, .34, .46)
        silver = np.maximum(silver, warm * .0)
        paint(218., s * 1.12, v * 1.02, cool * (1 - step(v, .86, .97) * .6))
        paint(43., .62 + .1 * (1 - v), v * 1.12, soft(silver, 1.) * (Y > .1))
    elif name == 'jiho_a':
        green = step(h, 95, 120) * (1 - step(h, 185, 200)) * step(s, .1, .2)
        paint(140., s * 1.5 + .05, v * .95, green)
        paint(140., v * 0 + .03, v * 1.05, (1 - step(s, .1, .2)) * step(v, .45, .6))
    elif name == 'marcus_a':
        glow = cool * step(v, .62, .8) * step(s, .3, .45)
        pale = cool * step(v, .8, .92)
        g = soft(np.maximum(glow, pale), 1.)
        paint(230., s * .22, v * .62, cool * (1 - g))
        paint(50., np.clip(1.15 - v * .35, .55, 1), v * 1.08, g)
        paint(47., s * 1.25 + .1, v * 1.16, warm * step(v, .3, .45))
    elif name == 'rudrani_a':
        box = lambda x0, x1, y0, y1: (X > x0) & (X < x1) & (Y > y0) & (Y < y1)
        cloth = soft(box(.425, .55, .478, .665) | box(.27, .365, .56, .87) | box(.64, .76, .56, .87), 5) * (s > .15)
        glow = soft(warm * step(v, .8, .93), 1.5)
        paint(26., s * .86, v * .8, warm * (1 - glow))
        paint(128., np.clip(s * .95, .35, .85), v * 1.0, cloth * warm * step(v, .1, .2) * (1 - step(edge, .06, .12)))
        paint(128., v * 0 + .6, v * .8, cool * step(v, .15, .25))
        paint(112., np.clip(1.2 - v * .55, .5, .9), v * .82, glow)
    x0, x1, yb = HEAD[name]
    keep = (X > x0) & (X < x1) & (Y < yb)
    # neck skin just under the chin; Rudrani's bare hands
    skin = step(h, 6, 12) * (1 - step(h, 30, 36)) * step(v, .42, .55) * (1 - step(s, .62, .72))
    keep = keep | ((X > x0 + .05) & (X < x1 - .05) & (Y < yb + .025) & (skin > .5))
    if name == 'rudrani_a':
        keep = keep | (box(.4, .47, .1, .32) & (v < .32))
    k = soft(keep, 3)[..., None]
    out = out * (1 - k) + bgr * k
    return np.dstack([(np.clip(out, 0, 1) * 255).round().astype(np.uint8), a])


if __name__ == '__main__':
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    dst.mkdir(parents=True, exist_ok=True)
    for n in HEAD:
        cv2.imwrite(str(dst / f'{n}.png'), recolor(n, cv2.imread(str(src / f'{n}.png'), -1)))
