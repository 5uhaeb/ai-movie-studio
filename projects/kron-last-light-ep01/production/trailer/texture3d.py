"""Paint the character art onto a generated 3D shape and save a textured GLB.

  python texture3d.py MESH.ply SPRITE.png OUT.glb [faces] [texture size] [neck head_left head_right [align]]

The art covers everything the drawing shows. Surfaces it does not show (back, undersides) take the colour of the nearest painted surface.
"""
import sys
import time
import cv2
import moderngl
import numpy as np
import pymeshlab
import trimesh
import xatlas
from PIL import Image
from scipy.optimize import minimize
from scipy.spatial import cKDTree


T0 = time.time()


def say(*a):
    print(f'{time.time() - T0:.0f}s', *a, flush=True)


def load_art(path, neck=0., head=(0, 1), h=2400):
    im = cv2.imread(path, -1)
    im = cv2.resize(im, None, fx=h / im.shape[0], fy=h / im.shape[0], interpolation=cv2.INTER_AREA)
    y, x = np.where(im[..., 3] > 12)
    im = im[y.min():y.max() + 1, x.min():x.max() + 1]
    ok = cv2.erode((im[..., 3] > 235).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    crown = im[:int(neck * len(im) * .6) + 1, int(head[0] * im.shape[1]):int(head[1] * im.shape[1])]
    if neck and np.median(crown[crown[..., 3] > 200][:, :3]) < 110:   # dark hair: drop pale background left between locks of hair
        q = im[..., :3].astype(int)
        pale = (q.min(-1) > 140) & (np.ptp(q, -1) < 30) & (np.arange(len(im)) < neck * len(im))[:, None] & (im[..., 3] > 0)
        rim = cv2.distanceTransform((im[..., 3] > 128).astype(np.uint8), cv2.DIST_L2, 5) < h * .012
        lab = cv2.connectedComponents(pale.astype(np.uint8))[1]
        hit = np.unique(lab[rim & pale])
        ok &= cv2.dilate(np.isin(lab, hit[hit > 0]).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0
    _, lab = cv2.distanceTransformWithLabels((~ok).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    src = np.zeros(lab.max() + 1, np.int64)
    src[lab[ok]] = np.flatnonzero(ok)
    return im[..., :3].reshape(-1, 3)[src[lab]], im[..., 3] > 128


def simplify(m, faces):
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(m.vertices, m.faces))
    ms.meshing_merge_close_vertices()
    ms.meshing_remove_connected_component_by_face_number(mincomponentsize=300)
    if ms.current_mesh().face_number() > faces:
        ms.meshing_decimation_quadric_edge_collapse(targetfacenum=faces, preservenormal=True)
    ms.meshing_remove_connected_component_by_face_number(mincomponentsize=faces // 40)
    q = ms.current_mesh()
    return trimesh.Trimesh(q.vertex_matrix(), q.face_matrix(), process=False)


def raster(gl, xy, z, tri, attr, size):
    """Interpolate per-corner attributes over an image; nearest surface (largest z) wins."""
    n = attr.shape[1]
    p = gl.program(vertex_shader='#version 330\nin vec3 p; in vec3 a; out vec3 A; void main(){gl_Position=vec4(p,1); A=a;}',
                   fragment_shader='#version 330\nin vec3 A; out vec4 o; void main(){o=vec4(A,1);}')
    zn = np.zeros(len(xy)) if z is None else -(z - z.min()) / np.ptp(z) * 1.8 + .9
    vb = np.c_[xy, zn, np.pad(attr, ((0, 0), (0, 3 - n)))][tri.reshape(-1)].astype('f4')
    fb = gl.framebuffer([gl.renderbuffer(size, 4, dtype='f4')], gl.depth_renderbuffer(size))
    gl.enable(moderngl.DEPTH_TEST)
    fb.use()
    fb.clear(0, 0, 0, 0)
    gl.vertex_array(p, [(gl.buffer(vb.tobytes()), '3f 3f', 'p', 'a')]).render()
    return np.frombuffer(fb.read(components=4, dtype='f4'), 'f4').reshape(size[1], size[0], 4)


def fit(gl, m, mask):
    """Find the view (scale, shift, small turn, perspective) whose outline best matches the drawing."""
    h = 260
    k = h / mask.shape[0]
    pad = 30
    t = np.pad(cv2.resize(mask.astype(np.float32), None, fx=k, fy=k, interpolation=cv2.INTER_AREA), pad)
    H, W = t.shape
    v0 = np.array(m.vertices)
    c = (v0.min(0) + v0.max(0)) / 2
    ys = np.ptp(v0[:, 1])
    tri = np.array(m.faces, np.int64)

    def view(q):
        a, b = q[4], q[5]
        R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]) @ np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
        r = (v0 - c) @ R.T / ys
        s = 1 / (1 - r[:, 2] * q[6])
        return np.c_[r[:, 0] * s * q[0] + q[2], -r[:, 1] * s * q[1] + q[3]], r

    def sil(q):
        xy = view(q)[0] * h * 2 / (W, H)
        buf.write(np.c_[xy, np.zeros(len(xy))].astype('f4').tobytes())
        fb.use()
        fb.clear(0, 0, 0, 0)
        va.render()
        return np.frombuffer(fb.read(components=1), np.uint8).reshape(H, W) > 127

    def cost(q):
        o = sil(q).astype(np.float32)
        d = np.abs(cv2.GaussianBlur(o, (0, 0), 1.2) - cv2.GaussianBlur(t, (0, 0), 1.2)).sum() / t.sum()
        return d + .4 * (q[4] ** 2 + q[5] ** 2)
    small = simplify(m, 6000)
    full = (v0, tri)
    v0, tri = np.array(small.vertices), np.array(small.faces, np.int64)
    prog = gl.program(vertex_shader='#version 330\nin vec3 p; void main(){gl_Position=vec4(p,1);}', fragment_shader='#version 330\nout vec4 o; void main(){o=vec4(1);}')
    buf, fb = gl.buffer(reserve=len(v0) * 12), gl.simple_framebuffer((W, H))
    va = gl.vertex_array(prog, [(buf, '3f', 'p')], gl.buffer(tri.astype('u4').tobytes()))
    gl.disable(moderngl.DEPTH_TEST)
    best = None
    for y in (-.12, .0, .12):
        x0 = np.array([1, 1, 0, 0, y, 0, .15])
        sim = np.r_[[x0], x0 + np.diag([.04, .04, .03, .03, .08, .06, .15])]
        r = minimize(cost, x0, method='Nelder-Mead', options=dict(maxiter=170, initial_simplex=sim))
        best = r if best is None or r.fun < best.fun else best
    o = sil(best.x) > 0
    iou = (o & (t > .5)).sum() / (o | (t > .5)).sum()
    v0, tri = full
    xy, r = view(best.x)
    return (xy + (mask.shape[1] / mask.shape[0] / 2, .5)) * mask.shape[0], r, iou, best.x


def texture(mesh, sprite, out, faces=40000, size=4096, neck=0., head=(0, 1), align=False):
    art, mask = load_art(sprite, neck, head)
    hi = trimesh.load(mesh, process=False)
    m = simplify(hi, faces)
    gl = moderngl.create_standalone_context(backend='egl')
    xy, r, iou, q = fit(gl, m, mask)
    say('fit', round(iou, 3))
    H, W = mask.shape
    vm, idx, uv = xatlas.parametrize(np.array(m.vertices, 'f4'), np.array(m.faces, 'u4'))
    idx = idx.astype(np.int64)
    say('unwrap', len(vm))
    P, V, N = xy[vm], r[vm], np.array(m.vertex_normals)[vm]
    # what the drawing can see: depth from the front
    zmap = raster(gl, np.c_[P[:, 0] / W * 2 - 1, P[:, 1] / H * 2 - 1], V[:, 2], idx, V[:, 2:3], (W, H))
    tx = lambda a: raster(gl, uv * 2 - 1, None, idx, a, (size, size))
    a, b, c = tx(np.c_[P, V[:, 2]]), tx(V), tx(N)
    on = a[..., 3] > 0
    x, y, z = [a[..., i][on] for i in range(3)]
    x0, y0 = np.clip(x, 0, W - 1).astype(int), np.clip(y, 0, H - 1).astype(int)
    if align:                                            # the shape's head sits a little off the drawn one: match their outlines
        xa, xb = int(head[0] * W), int(head[1] * W)
        yb = int(neck * H * .86)
        solid = zmap[..., 3] > 0

        def box(s):
            s = cv2.morphologyEx(s[:yb, xa:xb].astype(np.uint8), cv2.MORPH_OPEN, np.ones((41, 41), np.uint8))
            lab, st = cv2.connectedComponentsWithStats(s)[1:3]
            j = 1 + np.argmax(st[1:, 4])
            yy, xx = np.where(lab == j)
            return np.percentile(xx, 1) + xa, np.percentile(xx, 99) + xa, yy.min()
        (sx0, sx1, sy), (dx0, dx1, dy) = box(solid), box(mask)
        say('head', [int(v) for v in (sx0, sx1, sy, dx0, dx1, dy)])
        k = np.clip((neck * H * 1.12 - y) / (neck * H * .2), 0, 1) * ((x > xa - 60) & (x < xb + 60))
        x = x + k * (dx0 + (x - sx0) * (dx1 - dx0) / (sx1 - sx0) - x)
        y = y + k * ((dy - sy) * np.clip((neck * H - y) / (neck * H - sy), 0, 1.2))
    xi, yi = np.clip(x, 0, W - 1).astype(int), np.clip(y, 0, H - 1).astype(int)
    pos, nrm = b[..., :3][on], c[..., :3][on]
    nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
    zm = zmap[..., 0]
    seen = (zm[y0, x0] - z < .012) & (nrm[:, 2] > .18) & mask[yi, xi]
    samp = art[yi, xi]
    # ink lines drawn round each shape belong to the drawing, not to the surface turning away behind them
    zf = zmap[..., 0].astype('f4')
    ker = np.ones((17, 17), np.uint8)
    border = (cv2.dilate(zf, ker) - cv2.erode(zf, ker) > .05) | (cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5) < 13)
    lum = art.max(-1).astype('f4')
    around = cv2.resize(cv2.medianBlur(cv2.resize(art.max(-1), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), 21), (W, H))
    ink = border & (lum < around * .72)
    keep_face = np.zeros_like(ink)
    if neck:
        keep_face[:int(neck * H), int(head[0] * W):int(head[1] * W)] = True
    ink = cv2.dilate((ink & ~keep_face).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    seen &= ~ink[yi, xi]
    col = np.zeros((len(x), 3), np.float32)
    col[seen] = samp[seen]
    # seen from behind: armour and cloth repeat the front pattern, the head is hair all over
    bmap = raster(gl, np.c_[P[:, 0] / W * 2 - 1, P[:, 1] / H * 2 - 1], -V[:, 2], idx, V[:, 2:3], (W, H))[..., 0]
    back = ~seen & (z - bmap[y0, x0] < .012) & (nrm[:, 2] < -.18) & mask[yi, xi] & ~ink[yi, xi]
    hy, hx = y / H, x / W
    skull = back & (hy < neck) & (hx > head[0]) & (hx < head[1])
    col[back] = samp[back] * .82
    if skull.any():
        hm = mask[:int(neck * H), int(head[0] * W):int(head[1] * W)]
        first = np.flatnonzero(hm.any(1))[0]
        cut = slice(first, first + max(int((neck * H - first) * .4), 1))
        top = art[:int(neck * H), int(head[0] * W):int(head[1] * W)][cut][hm[cut]]
        tone = np.median(top, 0)
        strand = cv2.GaussianBlur(np.random.default_rng(1).normal(0, 1, (H, W)).astype('f4'), (0, 0), sigmaX=2, sigmaY=26)
        col[skull] = tone * (1 + .22 * strand[yi, xi][skull] / strand.std() * .6)[:, None]
    seen = seen | back
    samp = np.where(back[:, None], col, samp)
    # unseen surface: average of the closest painted points, preferring ones that face the same way
    deep = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 5) > 14
    good = seen & deep[yi, xi] & ~border[yi, xi]                           # not the ink outline
    s = np.random.default_rng(0).choice(np.flatnonzero(good), min(good.sum(), 300000), replace=False)
    key = lambda i: np.c_[pos[i], nrm[i, :2] * .03]
    ty, tx_ = np.where(on)
    few = ~seen & (ty % 4 == 0) & (tx_ % 4 == 0)          # one point in sixteen, then spread
    d, j = cKDTree(key(s)).query(key(few), k=20, workers=4)
    w = 1 / (d + .01) ** 2
    rough = (samp[s][j] * w[..., None]).sum(1) / w.sum(1)[:, None]
    say('hidden surface', int(few.sum()))
    lo, wt = np.zeros((size // 4, size // 4, 3), np.float32), np.zeros((size // 4, size // 4), np.float32)
    lo[ty[few] // 4, tx_[few] // 4], wt[ty[few] // 4, tx_[few] // 4] = rough, 1
    _, lab = cv2.distanceTransformWithLabels((wt == 0).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    src = np.zeros(lab.max() + 1, np.int64)
    src[lab[wt > 0]] = np.flatnonzero(wt)
    big = cv2.resize(lo.reshape(-1, 3)[src[lab]], (size, size), interpolation=cv2.INTER_LINEAR)[on]
    col[~seen] = big[~seen]
    img = np.zeros((size, size, 3), np.uint8)
    img[on] = np.clip(col, 0, 255)
    _, lab = cv2.distanceTransformWithLabels((~on).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    src = np.zeros(lab.max() + 1, np.int64)
    src[lab[on]] = np.flatnonzero(on)
    img = img.reshape(-1, 3)[src[lab]]
    tex = Image.fromarray(img[::-1, :, ::-1])            # GLB pictures start at the top
    mat = trimesh.visual.material.PBRMaterial(baseColorTexture=tex, metallicFactor=0., roughnessFactor=.9)
    o = trimesh.Trimesh(np.array(m.vertices)[vm], idx, vertex_normals=N, visual=trimesh.visual.TextureVisuals(uv=uv, material=mat), process=False)
    o.export(out)
    print(f'{out}: {len(idx)} faces, outline match {iou:.2f}, painted from the art {seen.mean():.0%}, view {np.round(q, 2)}')


if __name__ == '__main__':
    a = sys.argv
    texture(*a[1:4], *map(int, a[4:6]), *([float(a[6]), (float(a[7]), float(a[8])), len(a) > 9] if len(a) > 8 else []))
