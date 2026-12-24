"""Turn each cut-out character into a rigged, textured 3D mesh.

  python models3d.py SPRITES DEPTHS OUT [names]

Shape comes from a depth map of the drawing (Depth Anything V2 Small, Apache 2.0) plus rounding from the outline.
Units: figure height = 1, x right, y down, z towards the viewer.
"""
import sys
from pathlib import Path
import cv2
import numpy as np

BONES = ['root', 'spine', 'chest', 'head', 'uarmR', 'farmR', 'handR', 'uarmL', 'farmL', 'handL', 'thighR', 'shinR', 'thighL', 'shinL']
PARENT = [-1, 0, 1, 2, 2, 4, 5, 2, 7, 8, 0, 10, 0, 12]

# joints as fractions of the cut-out: neck, hip, then shoulder/elbow/wrist for each arm, hip/knee/ankle for each leg.
# "R" is the character's right, on the left of the picture. prop = weapon parts held by a hand, cloth = loose skirts.
CIV = dict(neck=(.49, .17), hip=(.47, .5), R=[(.2, .24), (.13, .39), (.1, .52)], L=[(.8, .24), (.88, .39), (.86, .52)],
           lR=[(.32, .57), (.33, .73), (.32, .91)], lL=[(.68, .57), (.76, .73), (.84, .93)])
KRO = dict(neck=(.46, .16), hip=(.47, .46), R=[(.33, .2), (.31, .36), (.28, .52)], L=[(.64, .2), (.7, .36), (.69, .52)],
           lR=[(.4, .55), (.38, .7), (.33, .9)], lL=[(.57, .55), (.63, .7), (.67, .94)],
           pR=[(.3, .37, .07, .83), (.22, .6, .28, .64)], pL=[(.85, .25, .82, .72), (.75, .35, .76, .6), (.95, .3, .9, .55)])
RIG = {
    'kron': dict(neck=(.5, .2), hip=(.5, .47), R=[(.2, .25), (.1, .4), (.1, .55)], L=[(.8, .25), (.9, .4), (.9, .55)],
                 lR=[(.32, .55), (.28, .71), (.25, .92)], lL=[(.68, .55), (.72, .71), (.76, .92)],
                 pR=[(.08, .54, .12, .63), (.15, .54, .16, .61)], pL=[(.92, .54, .88, .63), (.85, .54, .84, .61)]),
    'jioraa': dict(neck=(.5, .185), hip=(.5, .5), R=[(.27, .23), (.17, .38), (.15, .53)], L=[(.73, .23), (.84, .38), (.86, .53)],
                   lR=[(.4, .6), (.38, .77), (.36, .96)], lL=[(.6, .6), (.62, .77), (.64, .96)]),
    'kdarr': dict(neck=(.47, .2), hip=(.48, .45), R=[(.33, .26), (.27, .38), (.14, .34)], L=[(.64, .26), (.67, .42), (.64, .55)],
                  lR=[(.42, .55), (.4, .75), (.36, .95)], lL=[(.55, .55), (.58, .75), (.62, .96)], pR=[(.1, .02, .19, .97)],
                  cloth=[(.3, .6, .12, .8), (.72, .4, .92, .8)]),
    'skull': dict(neck=(.5, .19), hip=(.5, .45), R=[(.36, .25), (.25, .37), (.14, .37)], L=[(.65, .25), (.73, .43), (.7, .55)],
                  lR=[(.42, .55), (.4, .75), (.36, .95)], lL=[(.58, .55), (.6, .75), (.65, .96)], pR=[(.11, .02, .18, .97)],
                  cloth=[(.3, .6, .1, .8), (.8, .6, .95, .8)]),
    'rygor': dict(neck=(.42, .18), hip=(.41, .47), R=[(.2, .22), (.12, .39), (.07, .53)], L=[(.7, .22), (.77, .41), (.76, .54)],
                  lR=[(.28, .55), (.23, .71), (.2, .92)], lL=[(.55, .57), (.64, .72), (.7, .94)],
                  pL=[(.95, .46, .44, .7), (.52, .64, .72, .72), (.6, .66, .55, .8), (.9, .5, .92, .6)]),
    **{f'krolak{i}': KRO for i in range(1, 6)},
    'jake_a': dict(neck=(.675, .17), hip=(.65, .45), R=[(.54, .22), (.51, .34), (.43, .5)], L=[(.82, .22), (.88, .37), (.88, .51)],
                   lR=[(.58, .52), (.56, .7), (.55, .92)], lL=[(.75, .52), (.79, .7), (.85, .93)],
                   pR=[(.52, .44, .01, .91), (.35, .5, .46, .59)], cloth=[(.5, .6, .46, .8), (.9, .6, .95, .8), (.65, .5, .65, .72)]),
    'adrian_a': dict(neck=(.62, .2), hip=(.57, .46), R=[(.46, .24), (.41, .36), (.2, .41)], L=[(.8, .24), (.89, .38), (.86, .53)],
                     lR=[(.5, .54), (.5, .71), (.47, .92)], lL=[(.7, .54), (.76, .71), (.82, .94)],
                     pR=[(.11, .02, .33, .95), (.02, .1, .25, .17)], cloth=[(.42, .55, .38, .8), (.85, .55, .95, .82), (.58, .5, .58, .66)]),
    'jiho_a': dict(neck=(.575, .16), hip=(.56, .46), R=[(.48, .21), (.46, .35), (.41, .5)], L=[(.67, .21), (.73, .36), (.72, .51)],
                   lR=[(.52, .52), (.5, .69), (.5, .91)], lL=[(.64, .52), (.67, .69), (.71, .93)],
                   pR=[(.46, .46, .33, .58), (.33, .58, .02, .8), (.78, .17, .98, .07)], cloth=[(.46, .55, .42, .75), (.7, .55, .77, .76)]),
    'rudrani_a': dict(neck=(.5, .175), hip=(.48, .46), R=[(.36, .24), (.34, .37), (.3, .53)], L=[(.63, .24), (.68, .37), (.7, .53)],
                      lR=[(.42, .55), (.42, .71), (.42, .92)], lL=[(.58, .55), (.6, .71), (.65, .94)],
                      pR=[(.34, .48, .17, .71), (.05, .68, .22, .8), (.12, .65, .18, .82)], pL=[(.64, .46, .82, .72), (.95, .68, .78, .8), (.88, .65, .84, .82)],
                      cloth=[(.35, .6, .31, .8), (.66, .6, .73, .8), (.48, .5, .48, .65)]),
    'marcus_a': dict(neck=(.6, .185), hip=(.55, .45), R=[(.42, .23), (.39, .36), (.15, .4)], L=[(.8, .23), (.9, .37), (.86, .52)],
                     lR=[(.47, .54), (.46, .7), (.42, .91)], lL=[(.7, .54), (.77, .71), (.85, .93)],
                     pR=[(.05, .02, .27, .94), (.03, .2, .16, .2)], cloth=[(.4, .55, .34, .72), (.85, .55, .95, .73), (.55, .5, .55, .65)]),
    **{f'{n}_c': CIV for n in ('jake', 'adrian', 'jiho', 'marcus', 'rudrani')},
}

# faces, measured on enlarged crops: crop (x0, x1, y0, y1), crop width at 430 px height, then eyes (x, y, half width, half height), mouth (x, y, half width), chin y
FACE = {
    'kron': ((.32, .68, .055, .18), 585, (207, 182, 24, 12), (377, 183, 24, 12), (293, 352, 55), 405),
    'jioraa': ((.36, .64, .07, .17), 394, (92, 152, 47, 34), (312, 152, 47, 34), (202, 325, 40), 425),
    'kdarr': ((.38, .54, .09, .2), 357, (125, 173, 29, 13), (253, 173, 29, 13), (191, 312, 50), 385),
    'rygor': ((.3, .5, .06, .18), 408, (108, 163, 30, 14), (262, 153, 30, 14), (195, 315, 68), 425),
    'jake_c': ((.34, .64, .05, .16), 397, (118, 180, 36, 19), (280, 180, 36, 19), (200, 333, 52), 420),
    'adrian_c': ((.33, .62, .05, .16), 359, (112, 167, 38, 19), (275, 164, 38, 19), (194, 317, 45), 405),
    'jiho_c': ((.35, .64, .05, .16), 376, (94, 175, 38, 18), (256, 173, 38, 18), (181, 329, 45), 415),
    'marcus_c': ((.35, .64, .04, .15), 399, (94, 185, 33, 17), (249, 183, 35, 17), (176, 333, 55), 415),
    'rudrani_c': ((.31, .7, .06, .17), 508, (135, 165, 64, 38), (378, 165, 64, 38), (255, 332, 72), 428),
    'jake_a': ((.6, .75, .05, .16), 422, (143, 178, 36, 19), (305, 178, 36, 19), (225, 328, 50), 418),
    'adrian_a': ((.52, .72, .08, .19), 405, (110, 182, 40, 19), (270, 181, 40, 19), (192, 326, 45), 410),
    'jiho_a': ((.52, .63, .05, .16), 416, (125, 177, 38, 18), (290, 175, 38, 18), (209, 327, 48), 415),
    'rudrani_a': ((.43, .57, .06, .17), 505, (133, 165, 62, 33), (383, 165, 62, 33), (258, 332, 72), 430),
    'skull': ((0, 1, 0, 1), 238.8, (111.2, 57.2, 4.7, 3.4), (126.2, 57.2, 4.7, 3.4), (118.6, 72.9, 5.9), 82.3),
    'marcus_a': ((.52, .7, .08, .18), 380, (81, 160, 41, 20), (234, 157, 43, 20), (159, 313, 58), 415),
}
GRID = 300                                              # cells per figure height


def face(name):
    if name not in FACE:
        return None
    (x0, x1, y0, y1), w, el, er, m, chin = FACE[name]
    fx, fy = (lambda p: x0 + (x1 - x0) * p / w), (lambda p: y0 + (y1 - y0) * p / 430)
    sx, sy = (x1 - x0) / w, (y1 - y0) / 430
    eye = lambda e: [fx(e[0]), fy(e[1]), e[2] * sx, e[3] * sy]
    return dict(eyeR=eye(el), eyeL=eye(er), mouth=[fx(m[0]), fy(m[1]), m[2] * sx], chin=fy(chin))


def segdist(p, s):
    a, b = np.float32(s[:2]), np.float32(s[2:])
    d = b - a
    u = np.clip(((p - a) @ d) / max(d @ d, 1e-9), 0, 1)
    return np.hypot(*(p - a - u[:, None] * d).T), u


def build(name, sprites, depths, out):
    im = cv2.imread(str(sprites / f'{name}.png'), -1)
    hpx, wpx = im.shape[:2]
    asp = wpx / hpx
    gh, gw = GRID, int(np.ceil(GRID * asp))
    al = cv2.resize(im[..., 3].astype(np.float32) / 255, (gw * 4, gh * 4), interpolation=cv2.INTER_AREA)
    d = cv2.resize(np.load(depths / f'{name}.npy'), (gw * 4, gh * 4), interpolation=cv2.INTER_AREA)
    m = al > .4
    # depth relative to the body: take out the floor-to-ceiling tilt the estimator adds
    rows = np.array([np.median(d[y][m[y]]) if m[y].any() else np.nan for y in range(gh * 4)])
    yy = np.arange(gh * 4) / (gh * 4)
    ok = ~np.isnan(rows)
    d = d - np.polyval(np.polyfit(yy[ok], rows[ok], 2), yy)[:, None].astype(np.float32)
    inner = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    # edge pixels average with the background, so copy depth outwards from inside the figure
    f, wgt = d * inner, inner.astype(np.float32)
    fill = cv2.GaussianBlur(f, (0, 0), 4) / np.maximum(cv2.GaussianBlur(wgt, (0, 0), 4), 1e-3)
    d = np.where(inner, d, fill)
    lo, hi = np.percentile(d[inner], (3, 97))
    d = np.clip((d - lo) / (hi - lo), -.15, 1.15) - .5
    d = cv2.bilateralFilter(d.astype(np.float32), 9, .12, 3)
    dt = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) / (gh * 4)
    R = .062
    q = np.minimum(dt, R)
    round_ = np.sqrt(np.maximum(R * R - (R - q) ** 2, 0)) * .92
    round_ = cv2.GaussianBlur(round_, (0, 0), 2)
    z = round_ + d * .17
    X, Y = np.meshgrid(np.linspace(0, asp, gw * 4, dtype=np.float32), yy.astype(np.float32))
    F = face(name)
    if F:                                                # nose, sockets, brow and chin that flat drawing shading hides
        def bump(cx, cy, sx, sy, k):
            return k * np.exp(-((X - cx * asp) / sx) ** 2 - ((Y - cy) / sy) ** 2)
        mx, my, mw = F['mouth']
        ey = (F['eyeR'][1] + F['eyeL'][1]) / 2
        L = my - ey
        z += bump(mx, my - L * .36, L * .13, L * .2, L * .3) + bump(mx, my - L * .62, L * .1, L * .3, L * .14)
        z += bump(mx, my + (F['chin'] - my) * .55, L * .3, L * .2, L * .1) + bump(mx, my, L * .38, L * .13, L * .07)
        for e in (F['eyeR'], F['eyeL']):
            z -= bump(e[0], e[1], L * .3, L * .16, L * .09)
            z += bump(e[0], e[1] - L * .32, L * .34, L * .1, L * .05)
    zb = z - 2 * round_ - .012
    pick = lambda a: cv2.resize(a.astype(np.float32), (gw + 1, gh + 1), interpolation=cv2.INTER_AREA)
    Z, ZB = pick(z), pick(zb)
    A = cv2.dilate(al, np.ones((9, 9)))
    keep = cv2.resize(A, (gw, gh), interpolation=cv2.INTER_AREA) > .02
    ids = -np.ones((gh + 1, gw + 1), int)
    used = np.zeros((gh + 1, gw + 1), bool)
    for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
        used[a:gh + a, b:gw + b] |= keep
    ids[used] = np.arange(used.sum())
    gy, gx = np.where(used)
    uv = np.stack([gx / gw, gy / gh], -1).astype(np.float32)
    front = np.stack([uv[:, 0] * asp, uv[:, 1], Z[used]], -1)
    back = np.stack([uv[:, 0] * asp, uv[:, 1], ZB[used]], -1)
    qy, qx = np.where(keep)
    a, b, c, e = ids[qy, qx], ids[qy, qx + 1], ids[qy + 1, qx], ids[qy + 1, qx + 1]
    tri = np.r_[np.c_[a, c, b], np.c_[b, c, e]]

    def normals(v, t):
        fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        n = np.zeros_like(v)
        for i in range(3):
            np.add.at(n, t[:, i], fn)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    nf = normals(front, tri)
    nf *= np.sign(np.median(nf[:, 2]))
    nb = -nf * (1, 1, 1)
    nv = len(front)
    v = np.r_[front, back].astype(np.float32)
    nrm = np.r_[nf, nb].astype(np.float32)
    tris = np.r_[tri[:, ::-1] + nv, tri].astype(np.uint32)

    # skeleton
    g = RIG[name]
    P = lambda p: np.float32([p[0] * asp, p[1]])
    mid = lambda p, q, k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
    neck, hip = g['neck'], g['hip']
    waist, chest = mid(hip, neck, .3), mid(hip, neck, .62)
    J = [hip, waist, chest, neck, *g['R'], *g['L'], g['lR'][0], g['lR'][1], g['lL'][0], g['lL'][1]]
    top = (F['mouth'][0] if F else neck[0], .02)
    if name in ('kdarr', 'skull'):
        top = (top[0], .07)
    ext = lambda w, e, k=.35: (w[0] + (w[0] - e[0]) * k, w[1] + (w[1] - e[1]) * k)
    toe = lambda p: (p[0], p[1] + .05)
    S = {0: [(*hip, *waist)] + g.get('cloth', []) + [(*g['lR'][0], *g['lL'][0])], 1: [(*waist, *chest)], 2: [(*chest, *mid(chest, neck, .8)), (*g['R'][0], *mid(g['R'][0], chest, .8)), (*g['L'][0], *mid(g['L'][0], chest, .8))],
         3: [(neck[0], neck[1] - .02, *top)], 4: [(*g['R'][0], *g['R'][1])], 5: [(*g['R'][1], *g['R'][2])], 6: [(*g['R'][2], *ext(g['R'][2], g['R'][1]))] + g.get('pR', []),
         7: [(*g['L'][0], *g['L'][1])], 8: [(*g['L'][1], *g['L'][2])], 9: [(*g['L'][2], *ext(g['L'][2], g['L'][1]))] + g.get('pL', []),
         10: [(*g['lR'][0], *g['lR'][1])], 11: [(*g['lR'][1], *toe(g['lR'][2]))], 12: [(*g['lL'][0], *g['lL'][1])], 13: [(*g['lL'][1], *toe(g['lL'][2]))]}
    rad = {0: .03, 1: .05, 2: .045, 3: .06, 4: .02, 5: .018, 6: .012, 7: .02, 8: .018, 9: .012, 10: .03, 11: .025, 12: .03, 13: .025}
    if name == 'rudrani_a':                              # hammer heads are bulky and must stay rigid
        rad[6] = rad[9] = .045
    zs = (Z + ZB) / 2
    zat = lambda x, y: float(zs[int(np.clip(y * gh, 0, gh)), int(np.clip(x * gw, 0, gw))])
    p2 = front[:, :2]
    W = np.zeros((nv, len(BONES)), np.float32)
    near = np.full(nv, 9., np.float32)
    for b_, segs in S.items():
        best = np.full(nv, 9., np.float32)
        for s in segs:
            dd, u = segdist(p2, (s[0] * asp, s[1], s[2] * asp, s[3]))
            z0 = np.array([zat(s[0] + (s[2] - s[0]) * k, s[1] + (s[3] - s[1]) * k) for k in (0, .25, .5, .75, 1)])
            zz = np.interp(u, (0, .25, .5, .75, 1), z0)
            dd = np.hypot(dd, 1.3 * np.maximum(np.abs((front[:, 2] + back[:, 2]) / 2 - zz) - .02, 0))
            best = np.minimum(best, dd)
        near = np.minimum(near, best)
        W[:, b_] = 1 / (np.maximum(best - rad[b_], 0) + .006) ** 4
    W /= W.sum(1, keepdims=True)
    # smooth weights over the surface so joints bend instead of folding
    grid = np.zeros((gh + 1, gw + 1, len(BONES)), np.float32)
    grid[used] = W
    msk = used.astype(np.float32)
    gb = cv2.GaussianBlur(grid.reshape(gh + 1, gw + 1, -1), (0, 0), 3.2)
    W = gb[used] / np.maximum(cv2.GaussianBlur(msk, (0, 0), 3.2)[used][:, None], 1e-3)
    W[W < .02] = 0
    W /= W.sum(1, keepdims=True)
    # loose hair and cloth: far from every bone
    loose = np.clip((near - .035) / .08, 0, 1)
    loose = np.maximum(loose, W[:, 0] * np.clip((uv[:, 1] - hip[1] - .06) / .3, 0, 1)) * (1 - W[:, 6] - W[:, 9]).clip(0, 1)
    joints = np.array([[p[0] * asp, p[1], zat(*p)] for p in J], np.float32)
    par = np.array(PARENT)
    np.savez_compressed(out / f'{name}.npz', v=v, n=nrm, uv=np.r_[uv, uv], tri=tris, w=np.r_[W, W], loose=np.r_[loose, loose],
                        side=np.r_[np.ones(nv), np.zeros(nv)].astype(np.float32), joints=joints, parent=par, asp=asp,
                        face=np.array([*F['eyeR'], *F['eyeL'], *F['mouth'], F['chin']], np.float32) if F else np.zeros(0, np.float32))
    return nv * 2, len(tris)


if __name__ == '__main__':
    sp, dp, out = map(Path, sys.argv[1:4])
    out.mkdir(exist_ok=True, parents=True)
    for n in sys.argv[4:] or RIG:
        print(n, build(n, sp, dp, out), flush=True)
