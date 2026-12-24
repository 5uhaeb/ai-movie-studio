"""Cel-shaded 3D renderer for the rigged characters (OpenGL, works on a CPU through Mesa)."""
from functools import lru_cache
from pathlib import Path
import cv2
import moderngl
import numpy as np

W, H = 1920, 1080
MODELS = SPRITES = Path('.')
B = {n: i for i, n in enumerate(['root', 'spine', 'chest', 'head', 'uarmR', 'farmR', 'handR', 'uarmL', 'farmL', 'handL', 'thighR', 'shinR', 'thighL', 'shinL'])}

VS = '''#version 330
in vec3 p; in vec3 n; in vec2 uv; in float side;
out vec3 N; out vec2 T; out float S;
void main(){ gl_Position = vec4(p, 1.0); N = n; T = uv; S = side; }'''
FS = '''#version 330
in vec3 N; in vec2 T; in float S; out vec4 o;
uniform sampler2D tex; uniform vec3 L; uniform float amb, band, open_, wide, blink, hasface, chin, rimk; uniform vec4 eR, eL; uniform vec3 mo; uniform vec3 skinR, skinL, rimc; uniform float asp;
vec4 lid(vec4 c, vec2 t, vec4 e, vec3 skin){
  vec2 q = (t - e.xy) / (e.zw * vec2(1.12, 1.25)); float a = 1.0 - q.x*q.x; if (a <= 0.0) return c;
  float top = -sqrt(a), bot = sqrt(a) * .8; if (q.y < top || q.y > bot) return c;
  float l = mix(top, bot, blink);
  if (q.y < l) { float k = smoothstep(l - .34, l - .2, q.y); return vec4(mix(skin * .93, skin * .16, k), 1.0) ; }
  return c; }
void main(){
  vec2 t = T; vec4 c; bool inside = false;
  if (hasface > .5 && open_ > .01 && S > .5) {
    float w = mo.z * wide; float dx = (t.x - mo.x) / w; float dy = t.y - mo.y; float Lh = chin - mo.y;
    float g = open_ * Lh * .62 * sqrt(max(1.0 - dx*dx, 0.0));
    float side_ = smoothstep(2.2, 1.0, abs(dx));
    if (dy > 0.0 && dy < Lh * 1.02 && side_ > 0.0) {
      if (dy < g && g > Lh * .012) { inside = true; float v = dy / max(g, 1e-5);
        vec3 m = mix(vec3(.10,.03,.04), vec3(.34,.10,.11), smoothstep(.55,.95,v));
        if (v < .3 && abs(dx) < .8 && g > Lh * .12) m = vec3(.86,.84,.80);
        float e = min(dy, g - dy) / (Lh * .035); m = mix(vec3(.10,.05,.05), m, clamp(e, 0.0, 1.0)); c = vec4(m, 1.0); }
      else t.y = mo.y + (dy - g) / max(Lh - g, 1e-5) * Lh; } }
  if (!inside) { c = texture(tex, t); if (c.a > .02) c.rgb /= c.a; }
  if (hasface > .5 && blink > .01 && S > .5) { c = lid(c, T, eR, skinR); c = lid(c, T, eL, skinL); }
  if (c.a < .35) discard;
  vec3 n = normalize(N); float d = dot(n, normalize(L));
  float s = mix(amb, 1.0, smoothstep(-.09, .09, d - band)) + .1 * smoothstep(.0, .05, d - .82);
  vec3 col = c.rgb;
  float mx = max(max(col.r,col.g),col.b), mn = min(min(col.r,col.g),col.b);
  float em = clamp((mx-.62)/.3,0.,1.) * clamp((mx-mn-.3)/.3,0.,1.);
  col *= mix(s, 1.0, em * .8);
  float r = smoothstep(.62, .8, 1.0 - abs(n.z)) * smoothstep(-.1, .5, d);
  col += rimc * r * rimk;
  if (S < .5) col *= .42;
  o = vec4(col, 1.0) * smoothstep(.35, .62, c.a); }'''


@lru_cache(None)
def gl():
    c = moderngl.create_standalone_context(backend='egl')
    pr = c.program(vertex_shader=VS, fragment_shader=FS)
    ms = c.framebuffer([c.renderbuffer((W, H), 4, samples=4)], c.depth_renderbuffer((W, H), samples=4))
    fb = c.framebuffer([c.renderbuffer((W, H), 4)])
    c.enable(moderngl.DEPTH_TEST | moderngl.BLEND)
    c.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA
    return c, pr, ms, fb


@lru_cache(None)
def model(name):
    c, pr, *_ = gl()
    z = dict(np.load(MODELS / f'{name}.npz'))
    im = cv2.imread(str(SPRITES / f'{name}.png'), -1)
    if im.shape[0] > 3000:
        im = cv2.resize(im, None, fx=3000 / im.shape[0], fy=3000 / im.shape[0], interpolation=cv2.INTER_AREA)
    if name in HAIR:                                     # pale background left in gaps between locks of hair
        y1 = int(HAIR[name] * im.shape[0])
        q = im[:y1].astype(np.int32)
        pale = (q[..., :3].min(-1) > 150) & (q[..., :3].max(-1) - q[..., :3].min(-1) < 26)
        rim = cv2.distanceTransform((im[..., 3] > 128).astype(np.uint8), cv2.DIST_L2, 5)[:y1] < im.shape[0] * .011
        n, lab, st, _ = cv2.connectedComponentsWithStats((pale & (q[..., 3] > 0)).astype(np.uint8))
        hit = np.unique(lab[rim & pale])
        gap = np.isin(lab, hit[hit > 0]).astype(np.uint8)
        im[:y1, :, 3] = np.where(cv2.dilate(gap, np.ones((7, 7), np.uint8)) > 0, 0, im[:y1, :, 3])
    # colour the outermost pixels from just inside the outline, so no pale fringe wraps round the sides
    ink = cv2.distanceTransform((im[..., 3] > 230).astype(np.uint8), cv2.DIST_L2, 5) >= 5.5
    _, lab = cv2.distanceTransformWithLabels((~ink).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    src = np.zeros(lab.max() + 1, np.int64)
    src[lab[ink]] = np.flatnonzero(ink)
    im = np.dstack([im[..., :3].reshape(-1, 3)[src[lab]].reshape(im.shape[0], im.shape[1], 3), im[..., 3]])
    a = im[..., 3:].astype(np.float32) / 255
    pm = np.dstack([im[..., 2::-1] * a, im[..., 3]]).astype(np.uint8)
    t = c.texture((im.shape[1], im.shape[0]), 4, np.ascontiguousarray(pm).tobytes(), alignment=1)
    t.build_mipmaps()
    t.filter, t.anisotropy = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR), 8
    n = len(z['v'])
    vb = c.buffer(reserve=n * 9 * 4)
    vao = c.vertex_array(pr, [(vb, '3f 3f 2f 1f', 'p', 'n', 'uv', 'side')], c.buffer(z['tri'].tobytes()))
    z.update(tex=t, vb=vb, vao=vao, buf=np.zeros((n, 9), np.float32))
    z['buf'][:, 6:8], z['buf'][:, 8] = z['uv'], z['side']
    f = z['face']
    if len(f):
        def skin(e):                                     # cheek colour just below the eye
            x, y = int(e[0] * im.shape[1]), int((e[1] + e[3] * 1.9) * im.shape[0])
            return (np.median(im[y - 4:y + 5, x - 8:x + 9, 2::-1].reshape(-1, 3), 0) / 255).tolist()
        z['skin'] = skin(f[0:4]), skin(f[4:8])
    return z


HAIR = {'jake_c': .16, 'jake_a': .13, 'adrian_c': .1, 'adrian_a': .12, 'jiho_c': .13, 'jiho_a': .12, 'marcus_c': .13, 'marcus_a': .14, 'rudrani_c': .2, 'rudrani_a': .17,
        'kdarr': .34, 'rygor': .25, 'kron': .28, **{f'krolak{i}': .12 for i in range(1, 6)}}
LAST = {}


def locate(u, v):
    """Screen position of a point on the last drawn character, given as fractions of its cut-out."""
    d = np.abs(LAST['uv'] - (u, v)).sum(1) + (1 - LAST['side']) * 9
    x, y = LAST['xy'][np.argmin(d)]
    return (x + 1) / 2 * W, (y + 1) / 2 * H


def rot(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


def skin(z, pose):
    """Forward kinematics, then linear blend skinning."""
    J, par = z['joints'], z['parent']
    A = np.zeros((len(J), 3, 4))
    for i in range(len(J)):
        R = rot(*pose.get(i, (0, 0, 0)))
        M = np.c_[R, J[i] - R @ J[i]]
        if par[i] >= 0:
            p = A[par[i]]
            M = np.c_[p[:, :3] @ M[:, :3], p[:, :3] @ M[:, 3] + p[:, 3]]
        A[i] = M
    T = (z['w'] @ A.reshape(len(J), 12).astype(np.float32)).reshape(-1, 3, 4)
    v = np.einsum('nij,nj->ni', T[..., :3], z['v']) + T[..., 3]
    n = np.einsum('nij,nj->ni', T[..., :3], z['n'])
    return v, n


def draw(name, x, y, scale, ax=.5, ay=0., yaw=0., pitch=0., pose=None, t=0., sway=1., mouth=0., wide=1., blink=0.,
         light=(-.45, -.6, .75), amb=.72, band=.12, rim=(1, 1, 1), rimk=0., cam=2.4, breath=1.):
    """Returns premultiplied BGRA, float. Sprite point (ax, ay) sits at screen (x, y); scale = figure height in pixels."""
    c, pr, ms, fb = gl()
    z = model(name)
    P = {B[k]: np.array(v, float) for k, v in (pose or {}).items()}
    for k in ('spine', 'chest', 'head'):                 # positive pitch bows forward, for arms and legs it swings forward
        if B[k] in P:
            P[B[k]] = P[B[k]] * (-1, 1, 1)
    br = np.sin(t * 1.9) * .5 + .5
    for b, r in (('chest', (-.018 * br * breath, 0, 0)), ('head', (.014 * br * breath, 0, 0)), ('uarmR', (0, 0, .012 * br * breath)), ('uarmL', (0, 0, -.012 * br * breath))):
        P[B[b]] = P.get(B[b], np.zeros(3)) + r
    v, n = skin(z, P)
    ch = z['w'][:, 2:3]
    v = v + z['n'] * ch * (.0035 * br * breath)
    if sway:                                             # hair and cloth drift, more the further they hang loose
        l, uy = z['loose'], z['uv'][:, 1]
        ph = t * 2.5 - uy * 10 + z['uv'][:, 0] * 3
        v[:, 0] += l * sway * .013 * np.sin(ph)
        v[:, 2] += l * sway * .016 * np.cos(ph * .8 + 1)
    piv = np.array([z['joints'][0][0], ay, z['joints'][0][2]], np.float32)
    R = rot(pitch, yaw, 0).astype(np.float32)
    q = (v - piv) @ R.T
    n = n @ R.T
    s = cam / np.maximum(cam - q[:, 2], .2)
    off = piv[0] - ax * float(z['asp'])
    b = z['buf']
    b[:, 0] = (x + (q[:, 0] + off) * scale * s) / W * 2 - 1
    b[:, 1] = (y + q[:, 1] * scale * s) / H * 2 - 1      # rows come out top first
    b[:, 2] = -q[:, 2] * .7
    b[:, 3:6] = n
    z['vb'].write(b.tobytes())
    LAST.update(uv=z['uv'], side=z['side'], xy=b[:, :2])
    f = z['face']
    U = dict(L=tuple(light), amb=amb, band=band, open_=float(mouth), wide=float(wide), blink=float(blink), hasface=float(len(f) > 0), rimk=rimk, rimc=tuple(float(k) for k in rim), asp=float(z['asp']))
    if len(f):
        U.update(eR=tuple(map(float, f[0:4])), eL=tuple(map(float, f[4:8])), mo=tuple(map(float, f[8:11])), chin=float(f[11]), skinR=tuple(z['skin'][0]), skinL=tuple(z['skin'][1]))
    for k, val in U.items():
        if k in pr:
            pr[k].value = val
    ms.use()
    ms.clear(0, 0, 0, 0, depth=1.)
    z['tex'].use(0)
    z['vao'].render()
    c.copy_framebuffer(fb, ms)
    a = np.frombuffer(fb.read(components=4, alignment=1), np.uint8).reshape(H, W, 4).astype(np.float32) / 255
    return a[..., [2, 1, 0, 3]]
