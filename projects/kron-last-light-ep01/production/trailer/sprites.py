"""Cut the reference characters out of their plain backgrounds and upscale them.

Reads bible/ref_*.webp, writes RGBA PNGs to a cache folder. Nothing is generated:
every character pixel comes from the supplied art.
"""
from pathlib import Path
import sys
import cv2
import numpy as np

BIBLE = Path(__file__).resolve().parents[2] / 'bible'
# name: (file, crop as x0,x1 fractions, pocket tolerance, smallest pocket in source px)
SRC = {
    'kron': ('ref_kron_full_body', 0, 1, 7, 60), 'jioraa': ('ref_jioraa_full_body', 0, 1, 1.7, 400),
    'kdarr': ('ref_kdarr_v3_long_hair', 0, 1, 9, 25), 'skull': ('ref_kdarr_v4_skull', 0, 1, 7, 40),
    'rygor': ('ref_rygor_full_body', 0, 1, 6, 40),
    **{f'krolak{i}': (f'ref_krolak_mask_{i}', 0, 1, 6, 40) for i in range(1, 6)},
    'jake_c': ('ref_jake_forms', .12, .42, 5, 60), 'jake_a': ('ref_jake_forms', .44, .88, 6, 25),
    'adrian_c': ('ref_adrian_forms', .15, .42, 5, 60), 'adrian_a': ('ref_adrian_forms', .5, .85, 6, 25),
    'jiho_c': ('ref_jiho_forms', .12, .4, 3.5, 60), 'jiho_a': ('ref_jiho_forms', .41, .94, 4, 40),
    'marcus_c': ('ref_marcus_forms', .2, .45, 5, 60), 'marcus_a': ('ref_marcus_forms', .5, .83, 7, 25),
    'rudrani_c': ('ref_rudrani_forms', .12, .36, 5, 60), 'rudrani_a': ('ref_rudrani_forms', .49, 1, 6, 25),
}

# areas (x0, y0, x1, y1 fractions) whose pale skin or bone must not be read as background
KEEP = {'kdarr': [(.42, .08, .58, .24), (.57, .5, .68, .63)], 'skull': [(.42, .08, .58, .34), (.58, .44, .68, .64)],
        'jioraa': [(.38, .06, .62, .3)]}
# pale glow baked into the background: chroma below which it is removed
HALO = {'rudrani_a': 34, 'marcus_a': 17, 'jake_a': 24, 'jiho_a': 9, 'krolak4': 14}


def cutout(img, tol, pocket, guards=(), halo=0):
    lab = cv2.cvtColor(img.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    h, w = lab.shape[:2]
    # background is smooth: fit a plane per channel to the frame border
    b = np.zeros((h, w), bool)
    b[:12] = b[-12:] = True
    b[:, :6] = b[:, -6:] = True
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    A = np.stack([np.ones_like(xx), xx / w, yy / h], -1)
    bg = np.empty_like(lab)
    for c in range(3):
        v = lab[..., c][b]
        keep = np.abs(v - np.median(v)) < 3
        coef = np.linalg.lstsq(A[b][keep], v[keep], rcond=None)[0]
        bg[..., c] = A @ coef
    dist = np.linalg.norm(lab - bg, axis=-1)
    near = (dist < tol).astype(np.uint8)
    near[int(h * .925):] |= (dist[int(h * .925):] < tol * 1.0 + 9).astype(np.uint8) * int(tol >= 9)   # floor shadow
    guard = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in guards:
        guard[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = True
    if guards and tol < 4:                      # pale hair: do not leak through hairline gaps
        core = cv2.erode(near, np.ones((3, 3), np.uint8))
        near = cv2.dilate(core, np.ones((3, 3), np.uint8)) & near
    if halo:
        chroma = np.hypot(lab[..., 1], lab[..., 2])
        near |= ((lab[..., 0] > bg[..., 0] - 6) & (chroma < halo)).astype(np.uint8)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(near, connectivity=4)
    border = set(np.unique(np.r_[lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))
    out = np.zeros((h, w), bool)
    for i in range(1, n):
        part = lbl == i if st[i, 4] >= pocket or i in border else None
        if i in border or (part is not None and not guard[part].any() and dist[part].mean() < tol * .8):
            out |= lbl == i
    # the largest solid shape is the figure; keep nearby loose parts such as wisps
    solid = (~out).astype(np.uint8)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(solid, connectivity=8)
    main = 1 + np.argmax(st[1:, 4])
    zone = cv2.dilate((lbl == main).astype(np.uint8), np.ones((41, 41)))
    for i in range(1, n):
        if i != main and (st[i, 4] < 14 or not zone[lbl == i].any()):
            solid[lbl == i] = 0
    # corner sparkle sits alone on the background, so drop pale isolated shapes there
    for i in range(1, n):
        x, y, ww, hh, a = st[i]
        if i != main and y > h * .8 and lab[..., 0][lbl == i].mean() > 80:
            solid[lbl == i] = 0
    return solid


def crisp(img, k):
    """Upscale flat cel art with Lanczos, then steepen edges with a few shock-filter steps."""
    big = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    big = cv2.bilateralFilter(np.clip(big, 0, 255), 7, 22, 3)
    for _ in range(7):
        g = cv2.cvtColor(cv2.GaussianBlur(big, (0, 0), 1.6), cv2.COLOR_BGR2GRAY)
        s = np.tanh(cv2.Laplacian(g, cv2.CV_32F, ksize=3) / 1.5)[..., None]
        dil, ero = cv2.dilate(big, np.ones((3, 3))), cv2.erode(big, np.ones((3, 3)))
        big += .32 * (np.maximum(-s, 0) * (dil - big) - np.maximum(s, 0) * (big - ero))
    return np.clip(big, 0, 255)


def make(name, cache):
    file, x0, x1, tol, pocket = SRC[name]
    img = cv2.imread(str(BIBLE / f'{file}.webp'))
    if img is None:
        raise SystemExit(f'missing reference: bible/{file}.webp')
    img = img[:, int(img.shape[1] * x0):int(img.shape[1] * x1)]
    m = cutout(img, tol, pocket, KEEP.get(name, ()), HALO.get(name, 0))
    k = 4
    big = crisp(img, k)
    a = cv2.GaussianBlur(cv2.resize(m.astype(np.float32), None, fx=k, fy=k, interpolation=cv2.INTER_LINEAR), (0, 0), 11 if name == 'jioraa' else 4.6)
    a = np.clip((a - .5) / (.1 if name == 'jioraa' else .16), 0, 1)
    n, lbl, st, _ = cv2.connectedComponentsWithStats((a > .02).astype(np.uint8))
    for i in range(1, n):                        # specks
        if st[i, 4] < 900:
            a[lbl == i] = 0
    ys, xs = np.where(a > .02)
    p = 12
    t, b_, l, r = max(ys.min() - p, 0), ys.max() + p, max(xs.min() - p, 0), xs.max() + p
    # bleed colour outwards so scaled edges never pick up background grey
    solid = (a > .9).astype(np.uint8)
    col = big.copy()
    blur = cv2.GaussianBlur(big * solid[..., None], (0, 0), 5)
    wt = cv2.GaussianBlur(solid.astype(np.float32), (0, 0), 5)[..., None]
    col = np.where(solid[..., None] > 0, big, blur / np.maximum(wt, 1e-3))
    out = np.dstack([np.clip(col, 0, 255), a * 255]).astype(np.uint8)[t:b_, l:r].copy()
    if name == 'skull':                          # director's note: empty black sockets, no glowing pupils
        yy, xx = np.mgrid[:68, :100].astype(np.float32)
        for ex, ey in ((1128, 580), (1280, 580)):
            q = out[ey - 34:ey + 34, ex - 50:ex + 50, :3]
            pupil = cv2.GaussianBlur((np.hypot((xx - 50) / 21, (yy - 34) / 17) < 1).astype(np.float32), (0, 0), 2)[..., None]
            socket = np.clip((84 - q.max(-1, keepdims=True).astype(np.float32)) / 20, 0, 1)
            q[:] = q * (1 - .72 * socket) * (1 - pupil) + 9 * pupil
    cv2.imwrite(str(cache / f'{name}.png'), out)
    return out.shape


if __name__ == '__main__':
    cache = Path(sys.argv[1])
    cache.mkdir(parents=True, exist_ok=True)
    for n in sys.argv[2:] or SRC:
        print(n, make(n, cache), flush=True)
