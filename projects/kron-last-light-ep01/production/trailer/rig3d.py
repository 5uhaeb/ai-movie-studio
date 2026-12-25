"""Give a painted model a skeleton: joints, smooth weights, loose cloth and a sharp face area.

  python rig3d.py MODEL.glb SPRITE.png OUT.npz

Space: x right, y down, z towards the viewer, figure height 1. Joint places come from RIG and FACE in models3d.py.
"""
import sys
from pathlib import Path
import cv2
import moderngl
import numpy as np
import trimesh
from scipy.sparse import coo_matrix, diags
from models3d import RIG, PARENT, face
from texture3d import fit


def build(glb, sprite, out):
    name = Path(glb).stem
    m = trimesh.load(glb, force='mesh', process=False)
    im = cv2.imread(sprite, -1)
    H0, W0 = im.shape[:2]
    y, x = np.where(im[..., 3] > 12)
    x0, y0, cw, ch = x.min(), y.min(), np.ptp(x) + 1, np.ptp(y) + 1
    mask = im[y0:y0 + ch, x0:x0 + cw, 3] > 128
    gl = moderngl.create_standalone_context(backend='egl')
    xy, r, iou, _ = fit(gl, trimesh.Trimesh(m.vertices, m.faces, process=False), mask)
    P = (xy + (x0, y0)) / (W0, H0)                        # place of every vertex in the drawing, 0..1
    asp = W0 / H0
    v = np.array(m.vertices)
    c, h = (v.min(0) + v.max(0)) / 2, np.ptp(v[:, 1])
    v = (v - c) / h * (1, -1, 1)
    v[:, 1] += .5
    n = np.array(m.vertex_normals) * (1, -1, 1)
    p2 = P * (asp, 1)

    def at(q):                                           # 3D point in the middle of the body part drawn at q
        d = np.hypot(*(p2 - np.float64(q) * (asp, 1)).T)
        k = d < max(np.partition(d, 12)[12] * 1.05, .012)
        lo, hi = np.percentile(v[k, 2], (4, 96))
        near = v[k][v[k, 2] > hi - .09]                  # the front layer there, not cloth hanging behind
        return np.r_[np.median(v[k, :2], 0), (near[:, 2].min() + hi) / 2]
    g = RIG[name]
    F = face(name)
    mid = lambda a, b, t: tuple(np.array(a) + (np.array(b) - np.array(a)) * t)
    neck, hip = g['neck'], g['hip']
    waist, chest = mid(hip, neck, .3), mid(hip, neck, .62)
    pts = [hip, waist, chest, neck, *g['R'], *g['L'], g['lR'][0], g['lR'][1], g['lL'][0], g['lL'][1]]
    J = np.array([at(q) for q in pts])
    top = (F['mouth'][0] if F else neck[0], .07 if name in ('kdarr', 'skull') else .03)
    ext = lambda w, e, k=.35: tuple(np.array(w) + (np.array(w) - np.array(e)) * k)
    S = {0: [(hip, waist), (g['lR'][0], g['lL'][0])] + [(q[:2], q[2:]) for q in g.get('cloth', [])], 1: [(waist, chest)],
         2: [(chest, mid(chest, neck, .8)), (g['R'][0], mid(g['R'][0], chest, .8)), (g['L'][0], mid(g['L'][0], chest, .8))], 3: [((neck[0], neck[1] - .02), top)],
         4: [g['R'][:2]], 5: [g['R'][1:]], 6: [(g['R'][2], ext(g['R'][2], g['R'][1]))] + [(q[:2], q[2:]) for q in g.get('pR', [])],
         7: [g['L'][:2]], 8: [g['L'][1:]], 9: [(g['L'][2], ext(g['L'][2], g['L'][1]))] + [(q[:2], q[2:]) for q in g.get('pL', [])],
         10: [g['lR'][:2]], 11: [(g['lR'][1], (g['lR'][2][0], g['lR'][2][1] + .04))], 12: [g['lL'][:2]], 13: [(g['lL'][1], (g['lL'][2][0], g['lL'][2][1] + .04))]}
    rad = [.03, .05, .05, .06, .025, .022, .016, .025, .022, .016, .03, .025, .03, .025]
    if name == 'rudrani_a':
        rad[6] = rad[9] = .045
    if name == 'krolak5':
        rad[5], rad[6] = .035, .06
    W = np.zeros((len(v), 14))
    near = np.full(len(v), 9.)
    for b, segs in S.items():
        best = np.full(len(v), 9.)
        for a, e in segs:
            a, e = at(a), at(e)
            d = e - a
            u = np.clip((v - a) @ d / max(d @ d, 1e-9), 0, 1)
            best = np.minimum(best, np.linalg.norm(v - a - u[:, None] * d, axis=1))
        near = np.minimum(near, best)
        W[:, b] = 1 / (np.maximum(best - rad[b], 0) + .006) ** 4
    W /= W.sum(1, keepdims=True)
    # smooth over the surface; corners that sit in the same place share one weight
    _, key = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    key = key.ravel()
    k = key.max() + 1
    cnt = np.bincount(key)
    Wk = np.stack([np.bincount(key, W[:, b]) / cnt for b in range(14)], 1)
    f = key[np.array(m.faces)]
    # the generator fuses arms and weapons to cloth and legs: cut the model there so they can move apart
    side = np.zeros(14, int); side[[5, 6]] = 1; side[[8, 9]] = 2; side[[0, 1, 10, 11, 12, 13]] = 4
    s = side[Wk.argmax(1)][f]
    keep = ~(((s == 1).any(1) & ((s == 4) | (s == 2)).any(1)) | ((s == 2).any(1) & (s == 4).any(1)))
    f, faces = f[keep], np.array(m.faces, 'i4')[keep]
    e = np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]
    A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (k, k)).tocsr()
    A = diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(9):
        Wk = .5 * Wk + .5 * (A @ Wk)
    W = Wk[key] / np.maximum(Wk[key].sum(1, keepdims=True), 1e-12)
    W[W < .02] = 0
    W /= W.sum(1, keepdims=True)
    loose = np.clip((near - .04) / .08, 0, 1)
    loose = np.maximum(loose, W[:, 0] * np.clip((v[:, 1] - J[0, 1] - .06) / .3, 0, 1)) * np.clip(1 - 1.5 * W[:, 6] - 1.5 * W[:, 9], 0, 1)
    fm = np.zeros(len(v))
    if F:
        cx = (F['eyeR'][0] + F['eyeL'][0]) / 2
        hw = abs(F['eyeL'][0] - F['eyeR'][0]) * asp
        ey = (F['eyeR'][1] + F['eyeL'][1]) / 2
        d = np.hypot((P[:, 0] - cx) * asp / (hw * 1.12), (P[:, 1] - (ey + (F['chin'] - ey) * .42)) / ((F['chin'] - ey) * .98))
        fm = np.clip((1.12 - d) / .2, 0, 1) * np.clip((n[:, 2] - .1) / .2, 0, 1) * (W[:, 3] > .4) * (v[:, 2] > J[3, 2] - .02)
    vis = m.visual
    cv2.imwrite(str(Path(out).with_suffix('.png')), np.asarray(vis.material.baseColorTexture.convert('RGB'))[..., ::-1])
    np.savez_compressed(out, v=v.astype('f4'), n=n.astype('f4'), f=faces, uv=np.array(vis.uv, 'f4'), sp=P.astype('f4'), w=W.astype('f4'), loose=loose.astype('f4'), joints=J, parent=np.array(PARENT),
                        fm=fm.astype('f4'), asp=asp, face=np.array([*F['eyeR'], *F['eyeL'], *F['mouth'], F['chin']]) if F else np.zeros(0))
    print(name, 'cut', int((~keep).sum()), 'fit', round(iou, 2), 'joints', np.round(J[[0, 3, 6, 9]], 2).tolist(), 'face points', int((fm > .5).sum()), flush=True)


if __name__ == '__main__':
    build(*sys.argv[1:4])
