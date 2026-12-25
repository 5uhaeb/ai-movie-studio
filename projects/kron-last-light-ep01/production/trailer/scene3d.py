"""The 20 second film scene, rendered in Blender Cycles from the rigged 3D models.

  KRON_WORK=folder python scene3d.py FRAMES_DIR [first last step] [--size PERCENT] [--samples N]

folder holds rig/*.npz, rig/*.png (from rig3d.py), sprites suit|cache|clean/*.png, voices/*.wav and plate_moon.png. Needs bpy.
Frames are linear EXR; finish3d.py grades them.
"""
import argparse
import math
import os
import random
from functools import lru_cache
import bpy
import cv2
import numpy as np
import soundfile as sf
from mathutils import Vector

S = os.environ['KRON_WORK'].rstrip('/') + '/'
FPS, BAR = 24, 60 / 70 * 4
bones = ['root', 'spine', 'chest', 'head', 'uarmR', 'farmR', 'handR', 'uarmL', 'farmL', 'handL', 'thighR', 'shinR', 'thighL', 'shinL']
B = {n: i for i, n in enumerate(bones)}
ease = lambda x: float(np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)))
spring = lambda q, f=2.1, d=5.: 0. if q <= 0 else 1 - math.exp(-d * q) * math.cos(q * f * 6.283)
pulse = lambda t, *at: float(max(np.clip(1.25 - abs(t - a) / .075, 0, 1) for a in at))


def rot(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def mix(p, q, k):
    return {n: np.array(p.get(n, (0, 0, 0)), float) * (1 - k) + np.array(q.get(n, (0, 0, 0)), float) * k for n in set(p) | set(q)}


@lru_cache(None)
def voice(n):
    a, sr = sf.read(S + f'voices/{n}.wav')
    a = a[:-int(.6 * sr)]
    hop = sr // FPS
    a = np.pad(a, (0, hop * 2))
    e, w = [], []
    for i in range(len(a) // hop - 1):
        s = a[i * hop:(i + 1) * hop + hop // 3]
        sp, fr = np.abs(np.fft.rfft(s * np.hanning(len(s)))), np.fft.rfftfreq(len(s), 1 / sr)
        e.append(np.sqrt((sp[(fr > 120) & (fr < 1400)] ** 2).sum()))
        w.append((sp[(fr > 1500) & (fr < 4000)].sum() + 1e-6) / (sp[(fr > 200) & (fr < 1500)].sum() + 1e-6))
    e = np.clip(np.array(e) / (np.percentile(e, 92) + 1e-9), 0, 1.1) ** .75
    e = np.convolve(np.pad(np.where(e < .16, 0, e), 1), (.18, .64, .18), 'valid')
    return e, np.clip(w, 0, 1.2)


def lips(n, t, at):
    e, w = voice(n)
    i = int(round((t - at) * FPS))
    return (float(e[i]) * .62, .78 + .3 * float(min(w[i], 1))) if 0 <= i < len(e) else (0., 1.)


# ---------- materials ----------
FOG = dict(k=.05, col=(.02, .02, .03))
LOOK = {                                                 # metal, roughness, glow: (saturation from, value from, strength)
    'jake_a': (.9, .30, (.80, .80, 1.6)), 'adrian_a': (.9, .28, (.5, .86, 2.2)), 'jiho_a': (.25, .26, (.6, .62, 1.6)), 'marcus_a': (.85, .30, (.55, .85, 2.2)),
    'rudrani_a': (.75, .38, (.6, .72, 1.4)), 'krolak5': (.9, .32, (.38, .6, 5)), 'kdarr': (0, .7, None), 'skull': (0, .62, None)}


def fogged(nt, shader):
    N, L = nt.nodes, nt.links
    cam = N.new('ShaderNodeCameraData')
    m = N.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; m.inputs[1].default_value = -FOG['k']; L.new(cam.outputs['View Distance'], m.inputs[0])
    e = N.new('ShaderNodeMath'); e.operation = 'EXPONENT'; L.new(m.outputs[0], e.inputs[0])
    f = N.new('ShaderNodeEmission'); f.inputs[0].default_value = (*FOG['col'], 1)
    x = N.new('ShaderNodeMixShader'); L.new(e.outputs[0], x.inputs[0]); L.new(f.outputs[0], x.inputs[1]); L.new(shader, x.inputs[2])
    out = next((n for n in N if n.type == 'OUTPUT_MATERIAL'), None) or N.new('ShaderNodeOutputMaterial')
    L.new(x.outputs[0], out.inputs['Surface'])


def ramp(nt, src, a, c, lo=0., hi=1.):
    r = nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'
    for i, q in enumerate((a, c, lo, hi)):
        r.inputs[i + 1].default_value = q
    nt.links.new(src, r.inputs[0])
    return r.outputs[0]


def math_(nt, op, a, b):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for i, q in enumerate((a, b)):
        if isinstance(q, (int, float)):
            n.inputs[i].default_value = q
        else:
            nt.links.new(q, n.inputs[i])
    return n.outputs[0]


def plain(name, col, rough, metal=0., bump=0., scale=6.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = scale; no.inputs['Detail'].default_value = 8
    nt.links.new(ramp(nt, no.outputs[0], .35, .65, rough * .45, min(rough * 1.4, 1)), p.inputs['Roughness'])
    if bump:
        b = nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump; b.inputs['Distance'].default_value = .05
        nt.links.new(no.outputs[0], b.inputs['Height']); nt.links.new(b.outputs[0], p.inputs['Normal'])
    fogged(nt, p.outputs[0])
    return m


class Actor:
    def __init__(self, name, folder, height=1.9, x=0., y=0., yaw=0.):
        self.name, self.h, self.x, self.y, self.yaw = name, height, x, y, yaw
        z = self.z = dict(np.load(S + f'rig/{name}.npz'))
        me = self.me = bpy.data.meshes.new(name)
        me.from_pydata(z['v'].tolist(), [], z['f'][:, ::-1].tolist())
        li = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', li)
        for k, uv in (('atlas', z['uv']), ('face', self.box(folder))):
            me.uv_layers.new(name=k).data.foreach_set('uv', uv[li].astype('f4').ravel())
        for k, a in (('facemask', z['fm']), ('headmask', z['w'][:, 3])):
            me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a.astype('f4'))
        me.shade_smooth()
        self.ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(self.ob)
        # weld the seams of the texture atlas for clean shading
        _, self.key = np.unique(np.round(z['v'], 5), axis=0, return_inverse=True); self.key = self.key.ravel()
        me.materials.append(self.material())
        hand = z['w'][:, 6] > .9
        self.tip = np.flatnonzero(hand)[np.argsort(np.linalg.norm(z['v'][hand] - z['joints'][6], axis=1))[-12:]]
        self.grip = np.flatnonzero(hand)[np.argsort(np.linalg.norm(z['v'][hand] - z['joints'][6], axis=1))[int(hand.sum() * .45)]]

    def box(self, folder):
        z = self.z
        self.art = None
        if not len(z['face']):
            return z['sp']
        e, asp = z['face'], z['asp']
        im = cv2.imread(S + f'{folder}/{self.name}.png', -1)
        H, W = im.shape[:2]
        cx, hw = (e[0] + e[4]) / 2, abs(e[4] - e[0])
        self.b = (cx - hw * 1.5, e[1] - (e[11] - e[1]) * .9, cx + hw * 1.5, e[11] + (e[11] - e[1]) * .35)
        N = 768
        g = np.linspace(0, 1, N, dtype='f4')
        self.fx, self.fy = np.meshgrid(self.b[0] + (self.b[2] - self.b[0]) * g, self.b[1] + (self.b[3] - self.b[1]) * g)
        self.src = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2RGB).astype('f4') / 255
        s = lambda q: np.median(self.src[int((q[1] + q[3] * 1.9) * H) - 4:int((q[1] + q[3] * 1.9) * H) + 5, int(q[0] * W) - 8:int(q[0] * W) + 9].reshape(-1, 3), 0)
        self.skin = s(e[0:4]), s(e[4:8])
        self.art = bpy.data.images.new(self.name + '_face', N, N, alpha=False)
        return (z['sp'] - self.b[:2]) / (self.b[2] - self.b[0], self.b[3] - self.b[1]) * (1, -1) + (0, 1)

    def face(self, open_=0., wide=1., blink=0.):
        if self.art is None:
            return
        e = self.z['face']; H, W = self.src.shape[:2]
        X, Y = self.fx, self.fy.copy()
        mx, my, mw, chin = e[8], e[9], e[10] * wide, e[11]
        L, dx = chin - my, (X - mx) / mw
        dy = Y - my
        g = open_ * L * .62 * np.sqrt(np.clip(1 - dx * dx, 0, 1))
        inside = (dy > 0) & (dy < g) & (g > L * .012)
        below = (dy >= g) & (dy < L * 1.02) & (np.abs(dx) < 1.6)
        Y = np.where(below, my + (dy - g) / np.maximum(L - g, 1e-5) * L, Y).astype('f4')
        o = cv2.remap(self.src, (X * W).astype('f4'), (Y * H).astype('f4'), cv2.INTER_CUBIC)
        v = np.clip(dy / np.maximum(g, 1e-5), 0, 1)[..., None]
        m = np.array([.10, .03, .04]) * (1 - v) + np.array([.34, .10, .11]) * v
        m = np.where((v < .3) & (np.abs(dx) < .8)[..., None] & (g > L * .12)[..., None], (.86, .84, .80), m)
        k = np.clip(np.minimum(dy, g - dy) / (L * .035), 0, 1)[..., None]
        o = np.where(inside[..., None], np.array([.10, .05, .05]) * (1 - k) + m * k, o)
        if blink > .01:
            for q, sk in ((e[0:4], self.skin[0]), (e[4:8], self.skin[1])):
                qx, qy = (X - q[0]) / (q[2] * 1.12), (self.fy - q[1]) / (q[3] * 1.25)
                a = np.sqrt(np.clip(1 - qx * qx, 0, 1)); l = -a + blink * a * 1.8
                k = np.clip((qy - l + .34) / .14, 0, 1)[..., None]
                o = np.where(((np.abs(qx) < 1) & (qy > -a) & (qy < l))[..., None], sk * (.93 * (1 - k) + .16 * k), o)
        o = np.clip(o, 0, 1)[::-1]
        buf = np.ones((*o.shape[:2], 4), 'f4'); buf[..., :3] = o
        self.art.pixels.foreach_set(buf.ravel()); self.art.update()

    def material(self):
        metal, rough, glow = LOOK[self.name]
        m = bpy.data.materials.new(self.name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; p = N['Principled BSDF']
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(S + f'rig/{self.name}.png')
        u = N.new('ShaderNodeUVMap'); u.uv_map = 'atlas'; L.new(u.outputs[0], t.inputs[0]); col = t.outputs[0]
        hd = N.new('ShaderNodeAttribute'); hd.attribute_name = 'headmask'
        body = math_(nt, 'SUBTRACT', 1., ramp(nt, hd.outputs['Fac'], .3, .6))
        if self.name == 'krolak5':
            body = 1.
        hs = N.new('ShaderNodeSeparateColor'); hs.mode = 'HSV'; L.new(col, hs.inputs[0])
        if self.art:
            f = N.new('ShaderNodeTexImage'); f.image = self.art; f.extension = 'EXTEND'
            u = N.new('ShaderNodeUVMap'); u.uv_map = 'face'; L.new(u.outputs[0], f.inputs[0])
            k = N.new('ShaderNodeAttribute'); k.attribute_name = 'facemask'
            x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(k.outputs['Fac'], x.inputs[0]); L.new(col, x.inputs[6]); L.new(f.outputs[0], x.inputs[7]); col = x.outputs[2]
        L.new(col, p.inputs['Base Color'])
        no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 24; no.inputs['Detail'].default_value = 6
        tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['UV'], no.inputs[0])
        worn = ramp(nt, no.outputs[0], .3, .7, rough * .7, rough * 1.5)
        L.new(math_(nt, 'ADD', math_(nt, 'MULTIPLY', worn, body), math_(nt, 'MULTIPLY', .62, math_(nt, 'SUBTRACT', 1., body))), p.inputs['Roughness'])
        if metal:
            L.new(math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', ramp(nt, hs.outputs[2], .1, .3, .35, 1.), body), metal), p.inputs['Metallic'])
        L.new(math_(nt, 'ADD', math_(nt, 'MULTIPLY', body, .3), .08), p.inputs['Specular IOR Level'])
        b = N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .004
        L.new(math_(nt, 'MULTIPLY', body, .4), b.inputs['Strength']); L.new(hs.outputs[2], b.inputs['Height']); L.new(b.outputs[0], p.inputs['Normal'])
        p.inputs['Emission Strength'].default_value = 0
        if glow:
            g = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', ramp(nt, hs.outputs[1], glow[0], glow[0] + .15), ramp(nt, hs.outputs[2], glow[1], min(glow[1] + .15, 1))), body)
            self.power = N.new('ShaderNodeValue'); self.power.outputs[0].default_value = glow[2]
            L.new(math_(nt, 'MULTIPLY', g, self.power.outputs[0]), p.inputs['Emission Strength']); tint = N.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1; L.new(t.outputs[0], tint.inputs[6])
            tint.inputs[7].default_value = {'jake_a': (1, .42, .25, 1), 'marcus_a': (1, .72, .4, 1)}.get(self.name, (1, 1, 1, 1)); L.new(tint.outputs[2], p.inputs['Emission Color'])
        fogged(nt, p.outputs[0])
        return m

    def pose(self, pose, t=0., sway=1., wind=0., yaw=None, dy=0.):
        z = self.z
        P = {B[k]: np.array(v, float) for k, v in pose.items()}
        for k in ('spine', 'chest', 'head'):
            if B[k] in P:
                P[B[k]] = P[B[k]] * (-1, 1, 1)
        br = math.sin(t * 1.9) * .5 + .5
        for b, r in (('chest', (-.018 * br, 0, 0)), ('head', (.014 * br, 0, 0)), ('uarmR', (0, 0, .012 * br)), ('uarmL', (0, 0, -.012 * br))):
            P[B[b]] = P.get(B[b], np.zeros(3)) + r
        J, par = z['joints'], z['parent']
        A = np.zeros((14, 3, 4))
        for i in range(14):
            R = rot(*P.get(i, (0, 0, 0)))
            M = np.c_[R, J[i] - R @ J[i]]
            if par[i] >= 0:
                q = A[par[i]]
                M = np.c_[q[:, :3] @ M[:, :3], q[:, :3] @ M[:, 3] + q[:, 3]]
            A[i] = M
        X = (z['w'] @ A.reshape(14, 12)).reshape(-1, 3, 4)
        v = np.einsum('nij,nj->ni', X[..., :3], z['v']) + X[..., 3]
        l, uy = z['loose'], z['v'][:, 1]
        ph = t * 3.2 - uy * 10 + z['v'][:, 0] * 3
        v[:, 0] += l * (sway * .013 * np.sin(ph) + wind * (.6 + .4 * np.sin(ph * .7)) * np.clip(uy - .4, 0, 1) * .3)
        v[:, 2] += l * sway * .016 * np.cos(ph * .8 + 1)
        a = self.yaw if yaw is None else yaw
        q = v - (J[0][0], 1., J[0][2])
        c, s = math.cos(a), math.sin(a)
        q = np.c_[q[:, 0] * c + q[:, 2] * s, q[:, 1] + dy, -q[:, 0] * s + q[:, 2] * c] * self.h
        self.w = np.c_[q[:, 0] + self.x, -q[:, 2] + self.y, -q[:, 1]].astype('f4')
        self.me.vertices.foreach_set('co', self.w.ravel()); self.me.update()
        f = z['f'][:, ::-1]
        fn = np.cross(self.w[f[:, 1]] - self.w[f[:, 0]], self.w[f[:, 2]] - self.w[f[:, 0]])
        n = np.stack([np.bincount(self.key[f].ravel(), np.repeat(fn[:, i], 3), self.key.max() + 1) for i in range(3)], 1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        self.me.normals_split_custom_set_from_vertices(n[self.key].tolist())

    def at(self, sel):
        return self.w[sel].mean(0) if np.ndim(sel) else self.w[sel]

    def eyes(self):
        return self.w[self.z['fm'] > .5].mean(0) if (self.z['fm'] > .5).any() else self.w[self.z['w'][:, 3] > .9].mean(0)


# ---------- set pieces ----------
def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def aim(ob, loc, to, roll=0.):
    ob.location = loc
    q = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y')
    ob.rotation_euler = q.to_euler()
    if roll:
        ob.rotation_euler.rotate_axis('Z', roll)


def light(loc, to, size, power, col):
    l = bpy.data.lights.new('l', 'AREA'); l.size, l.energy, l.color = size, power, col
    o = link(bpy.data.objects.new('l', l)); aim(o, loc, to); o.visible_camera = False
    return l


def glowing(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(build(nt), out.inputs['Surface'])
    return m


def card(loc, size, mat, face_cam=True):
    me = bpy.data.meshes.new('card'); w, h = size
    me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [], [(0, 1, 2, 3)])
    me.uv_layers.new().data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); me.materials.append(mat)
    o = link(bpy.data.objects.new('card', me)); o.location = loc
    o.visible_shadow = False
    return o


FLOW = []


def wisps(name, hot, cold, strength, scale=(2.2, 1.1), rise=1.2, dense=.5, fire=True):
    """Moving noise on a card: flames when it glows, smoke when it does not."""
    def build(nt):
        N, L = nt.nodes, nt.links
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (*scale, 1); L.new(tc.outputs['UV'], mp.inputs[0])
        oi = N.new('ShaderNodeObjectInfo'); ad = N.new('ShaderNodeVectorMath'); ad.operation = 'ADD'; L.new(mp.outputs[0], ad.inputs[0])
        cb = N.new('ShaderNodeCombineXYZ'); L.new(math_(nt, 'MULTIPLY', oi.outputs['Random'], 40.), cb.inputs[0]); L.new(cb.outputs[0], ad.inputs[1])
        no = N.new('ShaderNodeTexNoise'); no.noise_dimensions = '4D'; no.inputs['Scale'].default_value = 1.6; no.inputs['Detail'].default_value = 7; no.inputs['Distortion'].default_value = .9 if fire else .4
        L.new(ad.outputs[0], no.inputs['Vector']); FLOW.append((mp, no, rise))
        sx = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], sx.inputs[0])
        side = math_(nt, 'MULTIPLY', ramp(nt, sx.outputs[0], 0, .3), ramp(nt, sx.outputs[0], 1, .7))
        up = math_(nt, 'MULTIPLY', ramp(nt, sx.outputs[1], 1, .15), ramp(nt, sx.outputs[1], 0, .12) if not fire else 1.)
        heat = math_(nt, 'ADD', no.outputs[0], math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', math_(nt, 'MULTIPLY', side, up), 1.), .45))
        a = ramp(nt, heat, dense - .12, dense + .12)
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(ramp(nt, heat, dense - .05, dense + .2), x.inputs[0]); x.inputs[6].default_value, x.inputs[7].default_value = (*cold, 1), (*hot, 1)
        e = N.new('ShaderNodeEmission'); L.new(x.outputs[2], e.inputs[0]); e.inputs[1].default_value = strength
        tr = N.new('ShaderNodeBsdfTransparent')
        if fire:
            L.new(math_(nt, 'MULTIPLY', a, strength), e.inputs[1])
            s = N.new('ShaderNodeAddShader'); L.new(e.outputs[0], s.inputs[0]); L.new(tr.outputs[0], s.inputs[1])
        else:
            s = N.new('ShaderNodeMixShader'); L.new(math_(nt, 'MULTIPLY', a, .8), s.inputs[0]); L.new(tr.outputs[0], s.inputs[1]); L.new(e.outputs[0], s.inputs[2])
        return s.outputs[0]
    return glowing(name, build)


def flow(t):
    for mp, no, rise in FLOW:
        mp.inputs['Location'].default_value = (0, -t * rise, 0); no.inputs['W'].default_value = t * .6


def embers(n, area, col, power, seed=0, size=(.0015, .004)):
    r = random.Random(seed)
    def build(nt):
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = power
        return e.outputs[0]
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1, location=(0, -90, 0)); o0 = bpy.context.object; o0.data.materials.append(glowing('ember', build))
    out = []
    for _ in range(n):
        o = link(o0.copy()); k = r.uniform(*size); o.scale = (k, k, k * r.uniform(1, 2.5))
        out.append((o, [r.uniform(*q) for q in area], r.uniform(.15, .7), r.random() * 6.3, area[2]))
    return out


def drift(es, t, gust=(.25, 0)):
    for o, (x, y, z), v, ph, (z0, z1) in es:
        o.location = (x + gust[0] * t + .12 * math.sin(t * 1.7 + ph), y + gust[1] * t + .08 * math.cos(t * 1.3 + ph), z0 + (z - z0 + v * t) % (z1 - z0))
        o.rotation_euler = (ph + t, ph * 2 + t * 2, 0)


def column(r, x, y):
    """A fluted stone column with a broken top."""
    n, m, R, H = 48, 60, r.uniform(.42, .62), r.uniform(2.6, 8)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ph, k = r.random() * 6, r.uniform(.3, .9)
    top = H + k * np.cos(a + ph) + .22 * np.cos(3 * a + ph * 2) + .10 * np.cos(7 * a + ph * 3)
    v = []
    for j in range(m + 1):
        z = np.minimum(j / m * (H + 1.2), top)
        base = 1 + .35 * np.clip(1 - np.abs(z - .1) / .35, 0, 1)
        q = R * base * (1 - .06 * np.abs(np.cos(a * 8))) * (1 - .012 * z)
        v += np.c_[np.cos(a) * q, np.sin(a) * q, z].tolist()
    v.append([0, 0, float(top.min()) - .1])
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m) for i in range(n)] + [(m * n + i, m * n + (i + 1) % n, (m + 1) * n) for i in range(n)]
    me = bpy.data.meshes.new('column'); me.from_pydata(v, [], f); me.validate()
    o = link(bpy.data.objects.new('column', me)); o.location = (x, y, -.15); o.rotation_euler = (r.uniform(-.09, .09), r.uniform(-.09, .09), 0)
    bpy.context.view_layer.objects.active = o


def ruins(seed, tint=(.03, .027, .026), wet=.3, keep=1.8, pillars=9):
    tx = bpy.data.textures.new('n', 'CLOUDS'); tx.noise_scale, tx.noise_depth = .5, 5
    fine = bpy.data.textures.new('f', 'CLOUDS'); fine.noise_scale, fine.noise_depth = .12, 4
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=260, y_subdivisions=260, size=34, location=(0, 11, 0)); g = bpy.context.object
    d = g.modifiers.new('d', 'DISPLACE'); d.texture, d.strength, d.mid_level = tx, .13, .55
    g.data.materials.append(plain('ground', [c * .8 for c in tint], wet, bump=.5, scale=9)); bpy.ops.object.shade_smooth()
    r, rock = random.Random(seed), plain('rock', tint, .7, bump=.8, scale=5)
    for i in range(pillars + 40):
        x, y = r.uniform(-10, 10), r.uniform(1.5, 18)
        if abs(x) < keep and y < 12:
            continue
        if i < pillars:
            column(r, x, y + 3)
        else:
            q = r.uniform(.12, .5)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=q, location=(x, y, q * .25), rotation=[r.random() * 6 for _ in range(3)])
            k = bpy.context.object.modifiers.new('d', 'DISPLACE'); k.texture, k.strength = tx, .4 * q * 2
        o = bpy.context.object; k = o.modifiers.new('e', 'DISPLACE'); k.texture, k.strength = fine, .05; o.data.materials.append(rock)


def backdrop(y, w, power, z, x=0.):
    def build(nt):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(S + 'plate_moon.png', check_existing=True)
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(t.outputs[0], e.inputs[0]); e.inputs[1].default_value = power
        return e.outputs[0]
    card((x, y, z - w * .28), (w, w * 1080 / 1920), glowing('moon', build))


class Trail:
    """Fire left hanging in the air behind a blade."""
    def __init__(self, col, power):
        self.hist, self.me = [], bpy.data.meshes.new('trail')
        def build(nt):
            N, L = nt.nodes, nt.links
            u = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); L.new(u.outputs['UV'], s.inputs[0])
            n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 5; n.inputs['Detail'].default_value = 6; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 3, 1); L.new(u.outputs['UV'], mp.inputs[0]); L.new(mp.outputs[0], n.inputs[0])
            a = math_(nt, 'MULTIPLY', ramp(nt, math_(nt, 'ADD', n.outputs[0], math_(nt, 'MULTIPLY', s.outputs[0], .5)), .5, .85), ramp(nt, s.outputs[1], .1, .9, .1, 1))
            e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); L.new(math_(nt, 'MULTIPLY', a, power), e.inputs[1])
            t = N.new('ShaderNodeBsdfTransparent'); x = N.new('ShaderNodeAddShader'); L.new(e.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1])
            return x.outputs[0]
        self.me.materials.append(glowing('trail', build)); self.ob = link(bpy.data.objects.new('trail', self.me)); self.ob.visible_shadow = False

    def set(self, pts):
        self.me.clear_geometry()
        n = len(pts)
        if n < 2:
            return
        v = [tuple(map(float, q)) for a in pts for q in a]
        self.me.from_pydata(v, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n - 1)])
        uv = [c for i in range(n - 1) for c in (i / (n - 1), 0, (i + 1) / (n - 1), 0, (i + 1) / (n - 1), 1, i / (n - 1), 1)]
        (self.me.uv_layers.get('u') or self.me.uv_layers.new(name='u')).data.foreach_set('uv', uv)


def reset(fog_k, fog, sky):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    FLOW.clear(); FOG.update(k=fog_k, col=fog)
    sc = bpy.context.scene
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*sky, 1)
    c = bpy.data.cameras.new('c'); c.dof.use_dof = True; c.dof.aperture_blades = 7
    sc.camera = link(bpy.data.objects.new('c', c)); c.clip_end = 200
    sc.render.engine = 'CYCLES'; k = sc.cycles
    k.samples, k.use_adaptive_sampling, k.adaptive_threshold = ARGS.samples, True, .05
    k.use_denoising = True; k.denoising_prefilter = 'FAST'
    k.max_bounces, k.diffuse_bounces, k.glossy_bounces, k.transmission_bounces, k.transparent_max_bounces = 3, 1, 2, 0, 10
    k.sample_clamp_indirect, k.caustics_reflective, k.caustics_refractive, k.use_light_tree = 3, False, False, True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 804, ARGS.size
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'; sc.render.image_settings.exr_codec = 'DWAA'
    sc.render.use_persistent_data = True
    return sc.camera


def shoot(cam, loc, to, lens, f, focus, roll=0., shake=0., t=0.):
    n = lambda k: math.sin(t * 2.1 * k + k) * .6 + math.sin(t * 5.3 * k + 2 * k) * .4
    d = np.array([n(1.), n(1.3), n(.8)]) * (.004 + shake)
    aim(cam, np.array(loc) + d, np.array(to) + d * .3, roll)
    c = cam.data; c.lens, c.dof.aperture_fstop = lens, f
    c.dof.focus_distance = float(np.linalg.norm(np.array(focus) - np.array(loc)))


# ---------- the shots: each builds its set and returns a function of time ----------
def kdarr(T):
    cam = reset(.028, (.045, .05, .065), (.02, .024, .034))
    ruins(3, keep=2.2); backdrop(34, 40, 1.5, 8.2, -1.5)
    a = Actor('kdarr', 'cache', 2.25)
    light((-3, -2.6, 3.4), (0, 0, 1.8), 1.4, 210, (.80, .88, 1)); light((1.8, 2.4, 3.2), (0, 0, 1.6), 1, 420, (.75, .84, 1)); light((-2.2, 2.4, 2.4), (0, 0, 1.4), .8, 230, (.6, .7, 1)); light((2.5, -3, 1), (0, 0, 1.5), 2.5, 30, (.6, .5, .9))
    sm = wisps('smoke', (.05, .055, .07), (.012, .012, .018), 1., rise=.25, dense=.38, fire=False, scale=(2.6, 1))
    for x, y, w, h in ((-1.6, .9, 5, 1.6), (1.5, 1.4, 5, 1.9), (0, 4, 10, 2.4), (.5, -.7, 4.5, .75)):
        card((x, y, -.12), (w, h), sm)
    es = embers(70, ((-3, 3), (-1.5, 6), (0, 4)), (.75, .8, .95), 1.2, 1)

    def f(t):
        p, k = t / T, ease((t - .2) / .3) * ease((2.9 - t) / .4)
        r = spring(t - .1, 1., 3.)
        a.pose(dict(uarmR=(.1, 0, .06 + .12 * r), farmR=(0, 0, .1 * r), head=(.14 - .17 * r + .03 * k * math.sin(t * 8), .16 - .2 * ease(p * 1.6), .04 * k * math.sin(t * 3)), chest=(.05 - .08 * r, 0, 0), uarmL=(.45 * r, 0, -.24 * r), farmL=(.5 * r, 0, -.1 * r)), t, 2.4, .5, yaw=-.24 + .22 * ease(p))
        m, w = lips('kdarr1', t, .5); a.face(m, w, pulse(t, 2.95))
        drift(es, t); flow(t); e = a.eyes()
        shoot(cam, (.75 - .5 * p, -4.3 + 1.0 * ease(p), .95 + .3 * p), (-.12 + .05 * p, 0, 1.55 + .12 * p), 45, 2., e, .02 * (1 - p), 0, t)
    return f


def jake_close(T):
    cam = reset(.05, (.10, .030, .012), (.05, .018, .012))
    ruins(4, keep=1.7)
    a = Actor('jake_a', 'suit', 1.9)
    key = light((-1.7, -2.3, 2.7), (0, 0, 1.6), 1.1, 105, (1, .80, .62)); rim = light((1.8, 1.7, 2.5), (0, 0, 1.5), .8, 260, (1, .36, .10)); light((-1.8, 1.8, 2.4), (0, 0, 1.6), .7, 130, (.35, .55, 1)); light((1.4, -2.4, 1.1), (0, 0, 1.6), 1.6, 16, (1, .5, .3))
    fl = wisps('fire', (1, .56, .12), (1, .17, .012), 5, rise=1.5, dense=.50)
    r = random.Random(1)
    for i in range(9):
        card((r.uniform(-5, 5), r.uniform(3.2, 9), -.2), (r.uniform(2, 3.6), r.uniform(1.6, 3.6)), fl)
    es = embers(130, ((-2, 2), (-1.4, 5), (.4, 3)), (1, .34, .06), 22, 2)

    def f(t):
        p, tn = t / T, ease((t - .15) / .65)
        k = ease((t - 1.15) / .15) * ease((2.4 - t) / .2)
        a.pose(dict(head=(.08 - .1 * tn + .025 * k * math.sin(t * 10), -.4 + .42 * tn, .03 * math.sin(t * 1.3)), chest=(.02, -.14 + .16 * tn, 0), uarmL=(.05, 0, -.03)), t, 1.4, .3, yaw=-.12 + .1 * p)
        m, w = lips('jake', t, 1.2); a.face(m, w, pulse(t, .32, 2.75))
        fk = 1 + .16 * math.sin(t * 17) + .12 * math.sin(t * 29.3); rim.energy = 260 * fk; key.energy = 105 * (1 + .05 * math.sin(t * 13))
        drift(es, t); flow(t); e = a.eyes()
        shoot(cam, (-.5 + .34 * p, -2.95 + .45 * ease(p), 1.56), (e[0] * .5 + .24 - .08 * p, 0, 1.70), 62, 2.2, e, 0, 0, t)
    return f


def krolak(T):
    cam = reset(.045, (.030, .022, .062), (.018, .014, .035))
    ruins(8, keep=2.2); backdrop(34, 40, .7, 8.6, 3)
    a = Actor('krolak5', 'cache', 2.1)
    light((-2.6, -2.6, 3), (0, 0, 1.5), 1.2, 200, (.72, .80, 1)); light((2.2, 2, 2.8), (0, 0, 1.4), .8, 420, (.62, .35, 1)); light((-2, 2.2, 2.4), (0, 0, 1.4), .8, 260, (.4, .55, 1))
    gun = bpy.data.lights.new('g', 'POINT'); gun.color, gun.shadow_soft_size = (.50, .18, 1), .15; go = link(bpy.data.objects.new('g', gun))

    def orb(nt):
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (.50, .20, 1, 1); e.inputs[1].default_value = 30
        return e.outputs[0]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1); ob = bpy.context.object; ob.data.materials.append(glowing('orb', orb)); ob.visible_shadow = False
    sm = wisps('smoke', (.10, .07, .19), (.016, .012, .035), 1., rise=.3, dense=.38, fire=False, scale=(2.6, 1))
    for x, y, w, h in ((-1.6, 1.2, 5, 1.5), (1.5, 1.8, 5, 1.9), (0, 5, 11, 2.6)):
        card((x, y, -.12), (w, h), sm)
    es = embers(110, ((-2.5, 2.5), (-2.5, 5), (0, 3.2)), (.55, .22, 1), 16, 5)

    def f(t):
        p = t / T
        up, hot = spring(t - .35, 1.1, 5.), ease((t - .9) / (T - .95))
        a.pose(dict(uarmR=(.42 * up, 0, .16 * up), farmR=(.46 * up, 0, .06 * up), chest=(.03, -.16 * up, 0), head=(.10 - .12 * up, .14 * up, 0), uarmL=(.12, 0, -.08 * up), thighL=(.06 * up, 0, -.04 * up), spine=(-.02, 0, 0)), t, .4, 0, yaw=-.16)
        a.power.outputs[0].default_value = 3.5 + 6 * hot
        q = a.at(a.tip) + (0, -.05, 0)
        go.location = q; gun.energy = 4 + 260 * hot ** 2 * (1 + .1 * math.sin(t * 40)); ob.location = q; ob.scale = [.01 + .075 * hot ** 1.5] * 3
        drift(es, t); flow(t)
        shoot(cam, (-.75 + .35 * p, -4.3 + .5 * ease(p), .95), (-.18, 0, 1.30), 40, 2.4, a.eyes(), -.03, .012 * hot, t)
    return f


def jake_swing(T):
    cam = reset(.045, (.12, .036, .012), (.05, .018, .012))
    ruins(12, keep=2.2)
    a = Actor('jake_a', 'suit', 1.9)
    light((-2.6, -2.6, 3), (0, 0, 1.3), 1.2, 190, (1, .82, .66)); light((2.2, 2, 2.6), (0, 0, 1.3), .9, 420, (1, .36, .1)); light((-2.2, 2.2, 2.6), (0, 0, 1.4), .8, 220, (.35, .55, 1))
    sw = bpy.data.lights.new('g', 'POINT'); sw.color, sw.shadow_soft_size = (1, .42, .12), .25; so = link(bpy.data.objects.new('g', sw))
    fl = wisps('fire', (1, .56, .12), (1, .17, .012), 3.4, rise=1.6, dense=.55)
    r = random.Random(3); cards = [card((r.uniform(-6, 6), r.uniform(3, 9), -.2), (r.uniform(2, 3.8), r.uniform(1.8, 4)), fl) for _ in range(12)]
    es = embers(170, ((-3, 3), (-2.6, 6), (0, 3.4)), (1, .34, .06), 22, 7)
    tr = Trail((1, .30, .05), 26)
    HIT = .3 * BAR                                       # lands on the bar line
    wind = dict(uarmR=(-.45, 0, -.12), farmR=(.2, 0, -.1), chest=(.06, .42, .02), head=(.06, -.36, 0), uarmL=(.3, 0, -.2), farmL=(.5, 0, 0), thighR=(-.12, 0, 0), thighL=(.16, 0, 0), spine=(.04, .1, 0))
    end = dict(uarmR=(.85, 0, .75), farmR=(.35, 0, .42), handR=(0, 0, .2), chest=(-.02, -.34, .02), head=(.02, .28, 0), uarmL=(-.2, 0, -.28), farmL=(.2, 0, 0), thighR=(.10, 0, .03), thighL=(-.08, 0, -.05), spine=(-.02, -.08, 0))

    def body(t):
        w = ease(t / (HIT - .28)); k = spring(t - HIT + .16, 1.0, 7.)
        a.pose(mix(mix({}, wind, w), end, k) if t > HIT - .16 else mix({}, wind, w), t, 2.2, 1.1 * k, yaw=-.10)

    def f(t):
        p, pts = t / T, []
        if t > HIT - .16:
            for q in np.linspace(max(t - .20, HIT - .16), min(t, HIT + .35), 14):
                body(q); pts.append((a.at(a.grip).copy(), a.at(a.tip).copy()))
        body(t); tr.set(pts if t < HIT + .42 else []); a.face(0, 1, pulse(t, .4))
        after = math.exp(-max(t - HIT, 0) * 2.2) * (t > HIT)
        a.power.outputs[0].default_value = 1.8 + 5 * after; so.location = (a.at(a.tip) + a.at(a.grip)) / 2 + (0, -.15, 0); sw.energy = 25 + 420 * after
        for i, c in enumerate(cards):
            c.scale[2] = 1 + .8 * after * (1 + .3 * math.sin(i))
        drift(es, t + 1.2 * (1 - math.exp(-max(t - HIT, 0) * 3)), (.5, 0)); flow(t)
        d = ease((t - HIT + .3) / .8)
        shoot(cam, (.5 - .9 * d, -4.5 + .5 * p, .75 + .25 * d), (-.22, 0, 1.12 + .30 * d), 32 + 2 * p, 2.6, a.eyes(), .03 - .05 * d, .035 * after, t)
    return f


HERO = {                                                 # fog, fill, rim colours, the move, camera side
    'adrian_a': ((.012, .035, .075), (.75, .88, 1), (.25, .55, 1), dict(uarmR=(.35, 0, .12), farmR=(.2, 0, .05), head=(-.02, .10, 0)), 1),
    'jiho_a': ((.025, .06, .045), (.92, 1, .95), (.30, 1, .60), dict(uarmR=(.35, 0, .55), farmR=(.2, 0, .35), head=(0, -.08, 0)), -1),
    'marcus_a': ((.045, .038, .016), (1, .92, .78), (1, .78, .22), dict(uarmR=(.40, 0, .10), farmR=(.2, 0, .05), head=(0, .08, 0)), 1),
    'rudrani_a': ((.028, .045, .018), (1, .90, .76), (.45, 1, .30), dict(uarmR=(.2, 0, .5), uarmL=(.2, 0, -.5), head=(-.02, -.05, 0)), -1)}


def portrait(name):
    def make(T):
        fog, key, rim, move, sd = HERO[name]
        cam = reset(.05, fog, [c * .4 for c in fog])
        ruins(40 + len(name), keep=1.8)
        a = Actor(name, 'suit', 1.88)
        light((-1.9 * sd, -2.6, 2.7), (0, 0, 1.5), 1.2, 120, key); light((1.3 * sd, 3.2, 2.9), (0, 0, 1.4), .8, 420, rim); light((-1.1 * sd, 3.4, 2.7), (0, 0, 1.4), .7, 170, rim)
        es = embers(110, ((-2, 2), (-1.4, 5), (0, 3)), rim, 16, len(name))
        sm = wisps('smoke', [c * 4 for c in fog], [c * .6 for c in fog], 1., rise=.4, dense=.4, fire=False, scale=(2.6, 1))
        card((0, 3, 0), (9, 3), sm)

        def f(t):
            k = spring(t, 1.4, 6.)
            q = {n: np.array(v, float) * k for n, v in move.items()}
            q['chest'] = (.05 - .07 * k, .22 * sd * (1 - k), 0)
            a.pose(q, t + 1, 2., .8 * sd, yaw=-.12 * sd); a.face()
            a.power.outputs[0].default_value = LOOK[name][2][2] * (.6 + 1.4 * k)
            drift(es, t, (.8 * sd, 0)); flow(t); e = a.eyes()
            p = t / T
            shoot(cam, (.45 * sd - .22 * sd * p, -3.1 + .3 * p, 1.30), (-.06, 0, 1.46), 48, 2.4, e, .03 * sd, .01 * math.exp(-t * 6), t)
        return f
    make.__name__ = name
    return make


def heroes(T):
    cam = reset(.035, (.115, .062, .045), (.055, .036, .045))
    ruins(21, (.035, .028, .025), keep=3.6)
    A = [Actor('jake_a', 'suit', 1.92, 0, 0, 0), Actor('rudrani_a', 'suit', 1.74, 1.12, .5, -.14), Actor('jiho_a', 'suit', 1.86, -1.35, .75, .14), Actor('marcus_a', 'suit', 1.92, 2.2, 1.15, -.20), Actor('adrian_a', 'suit', 1.86, -2.5, 1.2, .22)]
    light((-4, -4, 4.2), (0, 0, 1.2), 2.4, 300, (1, .86, .72)); light((3.4, 4.5, 3.2), (0, 0, 1.2), 1.6, 1100, (1, .50, .22)); light((-3.6, 4.2, 3.4), (0, .5, 1.3), 1.4, 520, (.45, .62, 1)); light((3, -4, 1.4), (0, 0, 1.2), 3, 60, (1, .7, .6))
    light((0, 15, 1.5), (0, 0, 1.5), 8, 1500, (1, .42, .16))

    def sun(nt):
        N, L = nt.nodes, nt.links; u = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); L.new(u.outputs['UV'], s.inputs[0])
        r = N.new('ShaderNodeValToRGB'); L.new(s.outputs[1], r.inputs[0]); e = r.color_ramp.elements
        e[0].position, e[0].color = 0, (1.5, .55, .20, 1); e[1].position, e[1].color = 1, (.02, .024, .07, 1)
        for q, c in ((.22, (.95, .30, .12, 1)), (.5, (.22, .08, .12, 1))):
            e.new(q).color = c
        x = N.new('ShaderNodeEmission'); L.new(r.outputs[0], x.inputs[0]); x.inputs[1].default_value = .9
        return x.outputs[0]
    card((0, 34, -1), (90, 26), glowing('sky', sun))
    sm = wisps('smoke', (.30, .16, .11), (.06, .035, .03), 1., rise=.25, dense=.42, fire=False, scale=(3.4, 1))
    for x, y, w, h in ((-2.5, 2.6, 7, 1.3), (2.6, 3, 7, 1.5), (0, 7, 14, 2.4)):
        card((x, y, -.12), (w, h), sm)
    es = embers(190, ((-4, 4), (-4, 7), (0, 3.4)), (1, .5, .16), 14, 9)
    P = {'jake_a': dict(uarmR=(.10, 0, -.04), farmR=(.1, 0, -.10), uarmL=(0, 0, -.08)), 'adrian_a': dict(uarmR=(.05, 0, .03), uarmL=(.1, 0, -.12), farmL=(.15, 0, -.08)), 'jiho_a': dict(uarmR=(.12, 0, .14), farmR=(.05, 0, .1), uarmL=(.12, 0, -.14)),
         'rudrani_a': dict(uarmR=(.1, 0, .10), uarmL=(.1, 0, -.10)), 'marcus_a': dict(uarmR=(.08, 0, .04), uarmL=(0, 0, -.10), farmL=(.2, 0, 0))}

    def f(t):
        p = t / T
        for i, a in enumerate(A):
            k = spring(t - .10 * i, 1.2, 5.)
            q = {n: np.array(v) * (.25 + .75 * k) for n, v in P[a.name].items()}
            q['head'] = (.12 - .15 * k, -a.yaw * .6 + .06 * math.sin(t * .9 + i * 2), 0); q['chest'] = (.05 - .06 * k, .02 * math.sin(t * .7 + i), 0)
            a.pose(q, t + i * .7, 2., .7); a.face(0, 1, pulse(t, .9 + .37 * i, 2.9 + .13 * i))
            a.power.outputs[0].default_value = LOOK[a.name][2][2] * (.5 + .9 * ease((t - .12 * i) / .5))
        drift(es, t, (.4, 0)); flow(t)
        shoot(cam, (-1.5 + 2.2 * ease(p), -6.2 + .9 * p, .55 + .12 * p), (-.12, .3, 1.14), 36, 4., A[0].eyes(), 0, .01 * math.exp(-t * 4), t)
    return f


def skull(T):
    cam = reset(.05, (.018, .02, .028), (.008, .009, .013))
    ruins(31, keep=1.8)
    a = Actor('skull', 'clean', 2.25)
    key = light((-1.2, -1.5, 3.5), (0, 0, 2), .7, 75, (.82, .9, 1)); light((1.4, 1.5, 2.9), (0, 0, 1.9), .7, 210, (.66, .78, 1)); light((-1.6, 1.4, 2.5), (0, 0, 1.9), .6, 90, (.5, .6, 1))
    sm = wisps('smoke', (.07, .075, .09), (.006, .006, .009), 1., rise=.35, dense=.36, fire=False, scale=(1.7, 1.2))
    for x, y, w, h, z in ((-1, .7, 3, 2.4, .6), (1, .8, 3, 2.6, .5), (0, 2.4, 6, 3.4, 0), (.8, -.45, 1.6, .8, 1.15)):
        card((x, y, z), (w, h), sm)
    es = embers(40, ((-1.4, 1.4), (-.8, 3), (.8, 3)), (.8, .85, 1), 1.2, 11)

    def f(t):
        p, k = t / T, ease((t - .1) / .55)
        a.pose(dict(head=(.20 - .24 * k, -.34 + .36 * k, .05 * math.sin(t * 4)), chest=(.03, 0, 0)), t, 1.8, .2, yaw=-.05)
        m, w = lips('kdarr2', t, .75); a.face(m * .8, w, 0)
        key.energy = 75 * (.25 + .75 * k); drift(es, t); flow(t); e = a.eyes()
        shoot(cam, (.32 - .2 * p, -2.25 + .5 * ease(p), 1.86), (e[0] * .8 + .02, 0, 1.93), 60, 2.4, e, .02, .004, t)
    return f


SHOTS = [(0, kdarr), (1, jake_close), (2, krolak), (2.7, jake_swing), (3.5, portrait('adrian_a')), (3.625, portrait('jiho_a')), (3.75, portrait('marcus_a')), (3.875, portrait('rudrani_a')), (4, heroes), (5.1, skull), (5.75, None)]
START = [round(b * BAR * FPS) for b, _ in SHOTS]

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('range', nargs='*', type=int); ap.add_argument('--size', type=int, default=75); ap.add_argument('--samples', type=int, default=20); ap.add_argument('--list')
    ARGS = ap.parse_args()
    os.makedirs(ARGS.out, exist_ok=True)
    fr = [int(q) for q in ARGS.list.split(',')] if ARGS.list else range(*(ARGS.range or (0, START[-1])))
    import time
    for i, (b, make) in enumerate(SHOTS[:-1]):
        todo = [n for n in fr if START[i] <= n < START[i + 1] and not os.path.exists(f'{ARGS.out}/{n:05d}.exr')]
        if not todo:
            continue
        go = make((START[i + 1] - START[i]) / FPS)
        for n in todo:
            t0 = time.time()
            go((n - START[i]) / FPS)
            sc = bpy.context.scene; sc.cycles.seed = n
            sc.render.filepath = f'{ARGS.out}/{n:05d}.exr'
            bpy.ops.render.render(write_still=True)
            print('frame', n, make.__name__, round(time.time() - t0, 1), 's', flush=True)
