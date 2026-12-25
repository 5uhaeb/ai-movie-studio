"""The five hero weapons as clean 3D models at real size, drawn in anime style (flat tones and ink lines).

  KRON_WORK=folder python weapons3d.py OUT_DIR views            front and side view of every weapon
  KRON_WORK=folder python weapons3d.py OUT_DIR spin twinblade   its turning part and its still grip as two pictures
  KRON_WORK=folder python weapons3d.py OUT_DIR glb              export the models

Units are metres, z up, front towards -y, foot of the weapon at z = 0. Needs bpy. The lion pommel is folder/kf/lion_low.ply.
"""
import math
import os
import sys
import bpy
import numpy as np

S = os.environ['KRON_WORK'].rstrip('/') + '/'
PX = 800                                                 # pixels per metre
LEN = {'sword': 1.35, 'twinblade': 1.24, 'hammer': 1.20, 'trident': 2.30, 'javelin': 2.40}
C = {k: tuple((int(v[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) for k, v in dict(
    steel='b9c3d2', steeld='76839a', gold='d99a2b', golddeep='a8691c', dark='4a0d10', wine='7a1518', stone='34343f', leather='5a2c1e', leatherd='37190f',
    jade='2f9c74', jaded='1c5a4b', teal='38d6d0', shaft='2c2538', white='f4fbff').items()}
sc = None


def reset():
    global sc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new('w')
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.cycles.transparent_max_bounces = 24
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.render.use_persistent_data = True
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; sc.camera = bpy.data.objects.new('c', c); sc.collection.objects.link(sc.camera)


def cel(name, col, col2=None, span=(0, 1), shine=0., glow=0., lava=None, rough=0.):
    """Three flat tones by light direction, a hard highlight, and optional blend, shine bands or molten cracks."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear()

    def math_(op, a, b=0.):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, q in enumerate((a, b)):
            if isinstance(q, (int, float)):
                n.inputs[i].default_value = q
            else:
                L.new(q, n.inputs[i])
        return n.outputs[0]

    def mixc(f, a, b, mode='MIX'):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
        for s, q in ((0, f), (6, a), (7, b)):
            if isinstance(q, (int, float)):
                n.inputs[s].default_value = q
            elif isinstance(q, tuple):
                n.inputs[s].default_value = (*q, 1)
            else:
                L.new(q, n.inputs[s])
        return n.outputs[2]

    def step(x, a, w=.01):
        r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value = a - w; r.inputs[2].default_value = a + w; L.new(x, r.inputs[0])
        return r.outputs[0]

    def dot(v):
        d = N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; L.new(g.outputs['Normal'], d.inputs[0]); q = np.array(v) / np.linalg.norm(v); d.inputs[1].default_value = q
        return d.outputs['Value']
    g = N.new('ShaderNodeNewGeometry'); tc = N.new('ShaderNodeTexCoord'); p = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], p.inputs[0])
    base = col
    if col2:
        r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value, r.inputs[2].default_value = span; L.new(math_('ABSOLUTE', p.outputs[0]) if name == 'guard' else p.outputs[2], r.inputs[0]); base = mixc(r.outputs[0], col, col2)
    d, h = dot((-.55, -.75, .5)), dot((-.30, -.93, .22))
    c = mixc(step(d, .28), mixc(1., base, (.34, .32, .46), 'MULTIPLY'), base)
    c = mixc(step(d, .80), c, mixc(.10 if rough else .42, base, (1, .80, .36) if name.startswith(('gold', 'guard', 'shaftgold')) else (.9, .95, 1)))
    if not rough:
        c = mixc(step(h, .985, .003), c, mixc(.75, base, (1, 1, 1)))
    if shine:                                            # slanted bands of light on polished steel
        w = math_('FRACT', math_('ADD', math_('MULTIPLY', p.outputs[2], 2.3), math_('MULTIPLY', p.outputs[0], 2.6)))
        for a, b in ((.18, .30), (.35, .38)):
            c = mixc(math_('MULTIPLY', math_('MULTIPLY', step(w, a, .004), math_('SUBTRACT', 1., step(w, b, .004))), shine), c, (1, 1, 1))
    if lava:                                             # (crack colour, scale, crack width)
        v = N.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = lava[1]
        no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = lava[1] * .8; L.new(tc.outputs['Object'], no.inputs[0])
        ad = N.new('ShaderNodeVectorMath'); ad.operation = 'MULTIPLY_ADD'; L.new(no.outputs['Color'], ad.inputs[0]); ad.inputs[1].default_value = (1.2 / lava[1],) * 3; L.new(tc.outputs['Object'], ad.inputs[2]); L.new(ad.outputs[0], v.inputs['Vector'])
        e = v.outputs['Distance']
        c = mixc(step(e, lava[2] * 2.2, lava[2] * .8), mixc(.5, lava[0], c), c); c = mixc(step(e, lava[2], lava[2] * .4), lava[0], c); c = mixc(step(e, lava[2] * .4, lava[2] * .2), lava[3] if len(lava) > 3 else tuple(.4 + .6 * q for q in lava[0]), c)
    if glow:
        c = mixc(glow, c, base)
    e = N.new('ShaderNodeEmission'); L.new(c, e.inputs[0]) if not isinstance(c, tuple) else None
    o = N.new('ShaderNodeOutputMaterial'); L.new(e.outputs[0], o.inputs[0])
    m.diffuse_color = (*col, 1)
    return m


def ink():
    if 'ink' in bpy.data.materials:
        return bpy.data.materials['ink']
    m = bpy.data.materials.new('ink'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear()
    g = N.new('ShaderNodeNewGeometry'); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (.008, .007, .014, 1); t = N.new('ShaderNodeBsdfTransparent'); x = N.new('ShaderNodeMixShader')
    L.new(g.outputs['Backfacing'], x.inputs[0]); L.new(e.outputs[0], x.inputs[1]); L.new(t.outputs[0], x.inputs[2]); o = N.new('ShaderNodeOutputMaterial'); L.new(x.outputs[0], o.inputs[0])
    return m


PARTS = []


def add(name, v, f, mat, line=.0022, smooth=35):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, q)) for q in v], [], f); me.validate()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    me.materials.append(mat); me.materials.append(ink())
    if line:
        k = o.modifiers.new('ink', 'SOLIDIFY'); k.thickness = line; k.offset = 1; k.use_flip_normals = True; k.use_rim = False; k.material_offset = 1
    PARTS.append(o)
    return o


def lathe(name, prof, mat, n=40, x=0., line=.0022):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); v = []
    for r, z in prof:
        v += np.c_[x + np.cos(a) * r, np.sin(a) * r, np.full(n, z)].tolist()
    m = len(prof)
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)] + [tuple(range(n)), tuple(range((m - 1) * n, m * n))]
    return add(name, v, f, mat, line)


def blade(name, spine, wl, wr, th, mat, edge=None, inner=.55, line=.0022):
    """A sharp blade along a line in the front plane: hollow-ground edges around a raised flat."""
    p = np.array(spine, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nx = np.c_[t[:, 1], -t[:, 0]]
    k = len(p); wl, wr, th = (np.broadcast_to(np.array(q, float), k) for q in (wl, wr, th))
    v = []
    for i in range(k):
        L, R = p[i] - nx[i] * wl[i], p[i] + nx[i] * wr[i]; a, b = p[i] - nx[i] * wl[i] * inner, p[i] + nx[i] * wr[i] * inner; h = th[i] / 2
        v += [(L[0], 0, L[1]), (a[0], -h, a[1]), (b[0], -h, b[1]), (R[0], 0, R[1]), (b[0], h, b[1]), (a[0], h, a[1])]
    f, g = [], []
    for i in range(k - 1):
        for j in range(6):
            q = (i * 6 + j, i * 6 + (j + 1) % 6, i * 6 + 6 + (j + 1) % 6, i * 6 + 6 + j)
            (g if j in (1, 4) and edge else f).append(q)
    o = add(name, v, f + g + [tuple(range(6)), tuple(range(k * 6 - 6, k * 6))], mat, line, 12)
    if edge:
        o.data.materials.clear(); [o.data.materials.append(q) for q in (edge, ink(), mat, ink())]
        z = np.array([abs(q.normal.y) > .985 for q in o.data.polygons]); o.data.polygons.foreach_set('material_index', (z * 2).astype('i4'))
    return o


def plate(name, pts, th, mat, bev=.006, line=.0022, y=0.):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = th / 2 - bev; cu.bevel_depth = bev; cu.bevel_resolution = 0; cu.offset = -bev
    s = cu.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = True
    for q, (x, z) in zip(s.points, pts):
        q.co = (x, z, 0, 1)
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); bpy.context.view_layer.update()
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); v = [(q.co.x, y - q.co.z, q.co.y) for q in me.vertices]; f = [tuple(q.vertices) for q in me.polygons]
    bpy.data.objects.remove(o)
    return add(name, v, f, mat, line, 25)


def gem(name, z, w, h, d, mat, x=0., y=0.):
    v = [(x - w, y, z), (x, y, z + h), (x + w, y, z), (x, y, z - h), (x, y - d, z), (x, y + d, z)]
    return add(name, v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)], mat, .0018, 5)


def gems(name, z, w, h, front, mat, rim=None, d=.016):
    """The same cut stone on the front and the back, in a raised setting."""
    for s in (-1, 1):
        if rim:
            plate(name + 'set', [(-w * 1.38, z), (0, z + h * 1.30), (w * 1.38, z), (0, z - h * 1.30)], .020, rim, .004, y=s * front)
        gem(name, z, w, h, d + .006, mat, y=s * (front + .006))


def bez(*p, n=16):
    """Smooth line through control points (Catmull-Rom)."""
    p = [np.array(q, float) for q in p]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; o = []
    for i in range(1, len(p) - 2):
        for u in np.linspace(0, 1, n, endpoint=i == len(p) - 3):
            a, b, c, d = p[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(o)


def ring(name, R, r, z, mat, flat=1., n=96, y=0.):
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(0, 2 * np.pi, 12, endpoint=False), indexing='ij')
    v = np.stack([(R + r * np.cos(b)) * np.cos(a), y + r * flat * np.sin(b), z + (R + r * np.cos(b)) * np.sin(a)], -1).reshape(-1, 3)
    return add(name, v, [(i * 12 + j, i * 12 + (j + 1) % 12, (i + 1) % n * 12 + (j + 1) % 12, (i + 1) % n * 12 + j) for i in range(n) for j in range(12)], mat)


def wrap(name, r, z0, z1, mat, turns, w=.0035, sgn=1, n=300):
    """A cord wound round a grip."""
    a = np.linspace(0, turns * 2 * np.pi, n) * sgn; z = np.linspace(z0, z1, n); v = []
    for i in range(n):
        o = np.array([math.cos(a[i]), math.sin(a[i]), 0])
        for q in range(5):
            b = q / 5 * 2 * math.pi; v.append(o * (r + w * .6 * math.cos(b)) + np.array([0, 0, z[i] + w * math.sin(b)]))
    return add(name, v, [(i * 5 + j, i * 5 + (j + 1) % 5, i * 5 + 5 + (j + 1) % 5, i * 5 + 5 + j) for i in range(n - 1) for j in range(5)], mat, .0012)


# ---------- the weapons ----------
def sword():
    """Jake: 1.35 m. Gold handle sinking into dark red, lava inside it, plain bright silver blade."""
    g, gd = cel('gold', C['gold']), cel('gold-wine', C['gold'], C['wine'], (.285, .150))
    import trimesh
    m = trimesh.load(S + 'kf/lion_low.ply', process=False); v = np.array(m.vertices); v = (v - (v.min(0) + v.max(0)) / 2) / np.ptp(v[:, 1]) * .105
    add('pommel', np.c_[-v[:, 0], -v[:, 2], .052 - v[:, 1]], np.array(m.faces).tolist(), g, .0016, 50)
    lathe('collar', [(.016, .092), (.027, .097), (.029, .104), (.027, .111), (.020, .116)], g)
    lathe('lava', [(.0165, .11), (.0185, .20), (.0165, .305)], cel('lava', (.05, .008, .008), lava=((.95, .05, .004), 30, .075, (1, .36, .03)), rough=1), line=0)
    for i in range(4):                                   # a cage of four gold bars that darken to red; the lava shows between them
        z = np.linspace(.11, .305, 40); th = math.pi / 4 + i * math.pi / 2 + (z - .11) * 5.2; r = .0205 + .002 * np.sin((z - .11) / .195 * np.pi)
        v, f = [], []
        for q in range(40):
            for b in range(6):
                u = b / 6 * 2 * math.pi; rr = r[q] + .0045 * math.cos(u); aa = th[q] + .0052 * math.sin(u) / r[q]; v.append((rr * math.cos(aa), rr * math.sin(aa), z[q]))
        add(f'bar{i}', v, [(q * 6 + b, q * 6 + (b + 1) % 6, q * 6 + 6 + (b + 1) % 6, q * 6 + 6 + b) for q in range(39) for b in range(6)], gd, .0014)
    lathe('collar2', [(.018, .300), (.029, .306), (.031, .314), (.024, .322)], g)
    half = [tuple(q) for q in bez((0, .312), (.050, .320), (.105, .312), (.150, .268), n=8)] + [tuple(q) for q in bez((.150, .268), (.176, .322), (.160, .372), (.112, .398), n=8)][1:] + \
           [tuple(q) for q in bez((.112, .398), (.126, .362), (.100, .352), (.060, .368), (.034, .400), (0, .432), n=8)][1:]
    out = [tuple(q) for q in half] + [(-x, z) for x, z in half[-2:0:-1]]
    plate('guard', out, .040, cel('guard', C['gold'], C['wine'], (.085, .170)), .007)
    gems('stone', .346, .023, .030, .021, cel('hot', (1, .13, .02), glow=.25), g)
    z = np.r_[np.linspace(.375, 1.20, 30), np.linspace(1.215, 1.35, 14)]
    w = np.where(z < 1.20, .036 - .007 * (z - .375) / .825, .029 * np.sqrt(np.clip((1.3502 - z) / .15, 0, 1)) ** 1.35)
    w = w + .010 * np.exp(-((z - .40) / .03) ** 2)
    blade('blade', np.c_[z * 0, z], w, w, np.interp(z, [.375, 1.2, 1.35], [.013, .009, .002]), cel('steeld', C['steeld'], shine=.55), cel('steel', C['steel'], shine=.9), .36)


def twinblade():
    """Ji-ho: 1.24 m. Two curved blades on a ring; the grip bar turns inside the ring so the blades spin like a fan."""
    st, gl = cel('steel2', C['steel'], shine=.7), cel('jade', C['jade'], shine=.35)
    ring('ring', .150, .0135, .62, cel('steelj', C['steeld']), 1.1); ring('band', .150, .0060, .62, cel('jglow', (.16, .95, .55), glow=.6), 1., y=-.0125); ring('inner', .128, .0055, .62, cel('steel2', C['steel']))
    a = np.linspace(-.118, .118, 9)
    o = lathe('grip', [(.0145 + .0025 * math.cos(q / .118 * 1.5), .62 + q) for q in a], cel('leather', C['leather'], rough=1)); wrap('cord', .0168, .53, .71, cel('leatherd', C['leatherd'], rough=1), 9, .0028)
    for s in (1, -1):
        lathe('hub', [(.013, .62 + s * .108), (.021, .62 + s * .116), (.021, .62 + s * .128), (.014, .62 + s * .136)], st)
        sp = bez((0, .145), (.012, .27), (.050, .40), (.120, .52), (.215, .60), n=14); u = np.linspace(0, 1, len(sp))
        wl = .030 + .020 * np.sin(np.clip(u * 1.25, 0, 1) * np.pi) ; wr = .024 + .012 * np.sin(np.clip(u * 1.6, 0, 1) * np.pi)
        tip = np.clip((1 - u) / .55, 0, 1) ** .8; wl, wr = wl * tip, wr * tip
        blade('blade', np.c_[sp[:, 0] * s, .62 + sp[:, 1] * s], wl, wr, .011 * (.25 + .75 * tip), gl, st, .60)
        for q in (1, -1):                                # claws that join blade and ring
            c = bez((q * .012, .155), (q * .050, .172), (q * .074, .222), n=8); k = np.linspace(1, .05, len(c))
            blade('claw', np.c_[c[:, 0] * s, .62 + c[:, 1] * s], .013 * k, .013 * k, .020 * k, st, None, .4)
        gem('jewel', .62 + s * .178, .014, .026, .017, cel('jhot', (.25, 1, .62), glow=.4))


def hammer():
    """Rudrani: 1.20 m, two of them. Heavy stone head bound in gold, long leather-wrapped handle."""
    g, st = cel('gold', C['gold']), cel('stone', C['stone'], lava=((1., .56, .08), 9, .020), rough=.6); lz = 1.055
    lathe('butt', [(.012, 0), (.030, .012), (.034, .034), (.026, .054), (.030, .062), (.022, .072)], g); lathe('shaft', [(.0205, .06), (.0195, .90)], cel('leather', C['leather'], rough=1))
    for s in (1, -1):
        wrap(f'cord{s}', .0212, .13, .83, cel('leatherd', C['leatherd'], rough=1), 11, .0032, s)
    for z in (.10, .86):
        lathe('band', [(.022, z - .018), (.029, z - .012), (.029, z + .012), (.022, z + .018)], g)
    lathe('neck', [(.023, .87), (.030, .90), (.046, .935), (.052, .95)], g)

    def prism(name, x0, x1, h, d, mat, cut, line=.0025):  # an eight sided block lying on its side
        def sec(x, k):
            H, D, c = h * k, d * k, cut * k
            return [(x, -D + c, lz - H), (x, D - c, lz - H), (x, D, lz - H + c), (x, D, lz + H - c), (x, D - c, lz + H), (x, -D + c, lz + H), (x, -D, lz + H - c), (x, -D, lz - H + c)]
        e = (x1 - x0) * .13
        xs = [(x0, .86), (x0 + e, 1), (x1 - e, 1), (x1, .86)]
        v = [q for x, k in xs for q in sec(x, k)]
        return add(name, v, [(i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j) for i in range(3) for j in range(8)] + [tuple(range(8)), tuple(range(24, 32))], mat, line, 8)
    prism('core', -.078, .078, .118, .112, g, .030)
    for s in (1, -1):
        prism('stone', *sorted((s * .072, s * .205)), .128, .122, st, .040); prism('rim', *sorted((s * .196, s * .236)), .138, .132, g, .042)
    gems('stone1', lz, .044, .060, .112, cel('sun', (1, .66, .14), glow=.35), cel('golddeep', C['golddeep']), .026); lathe('crown', [(.036, 1.170), (.040, 1.182), (.026, 1.196), (.012, 1.200)], g)


def trident():
    """Adrian: 2.30 m, half a metre taller than he is. Thick shaft and a broad heavy head."""
    g, d = cel('gold', C['gold']), cel('golddeep', C['golddeep']); t = cel('teal', C['teal'], glow=.35)
    lathe('foot', [(.004, 0), (.026, .070), (.034, .105), (.024, .135), (.032, .150), (.032, .170)], g); gem('footgem', .085, .012, .034, .034, t)
    lathe('shaft', [(.0265, .165), (.0275, 1.66)], cel('shaftgold', C['golddeep'], C['gold'], (.2, 1.6)))
    for z in (.42, 1.02, 1.36):
        lathe('band', [(.028, z - .028), (.036, z - .020), (.033, z), (.036, z + .020), (.028, z + .028)], g)
    wrap('cord', .0285, 1.08, 1.31, cel('navy', (.02, .05, .16), rough=1), 8, .006)
    lathe('neck', [(.029, 1.60), (.046, 1.625), (.052, 1.645), (.040, 1.665), (.050, 1.70), (.034, 1.73)], g)
    half = [tuple(q) for q in bez((0, 1.700), (.055, 1.712), (.105, 1.700), (.150, 1.652), n=8)] + [tuple(q) for q in bez((.150, 1.652), (.152, 1.722), (.110, 1.778), (.066, 1.812), (.040, 1.862), (0, 1.905), n=8)][1:]
    plate('base', half + [(-x, z) for x, z in half[-2:0:-1]], .074, g, .005); inn = [(x * .74, 1.785 + (z - 1.785) * .70) for x, z in half]
    plate('inset', inn + [(-x, z) for x, z in inn[-2:0:-1]], .086, d, .003)
    z = np.linspace(1.80, 2.30, 34); u = (z - 1.80) / .5
    w = np.where(u < .52, .030 + .006 * u, np.where(u < .60, .034 + .030 * (u - .52) / .08, .064 * np.clip((1.001 - u) / .40, 0, 1) ** .9)); blade('mid', np.c_[z * 0, z], w, w, .036 * np.clip((1.02 - u) * 3, .06, 1), g, None, .38)
    for s in (1, -1):
        c = bez((s * .035, 1.775), (s * .130, 1.800), (s * .205, 1.880), (s * .205, 1.985), (s * .180, 2.085), (s * .205, 2.205), n=10); u = np.linspace(0, 1, len(c))
        w = np.where(u < .62, .031 - .004 * u, np.where(u < .70, .0285 + .024 * (u - .62) / .08, .0525 * np.clip((1.001 - u) / .30, 0, 1) ** .9)); blade('side', c, w, w, .036 * np.clip((1.02 - u) * 3, .06, 1), g, None, .38)
    gems('gem', 1.790, .026, .048, .042, t, g, .020); gems('gem2', 1.965, .013, .032, .016, t, None, .008); gems('gem3', 1.645, .012, .020, .046, t, None, .008)


def javelin():
    """Marcus: 2.40 m, slim. A narrow head of white light held in gold."""
    g = cel('gold', C['gold']); lathe('foot', [(.001, 0), (.0115, .075), (.0150, .098), (.0105, .118)], g)
    lathe('shaft', [(.0105, .11), (.0118, 1.15), (.0105, 1.93)], cel('shaft', C['shaft']))
    for z in (.30, .98, 1.32):
        lathe('band', [(.0118, z - .012), (.0158, z - .008), (.0158, z + .008), (.0118, z + .012)], g)
    wrap('cord', .0122, 1.0, 1.30, cel('leatherd', C['leatherd'], rough=1), 20, .0035)
    lathe('neck', [(.0115, 1.90), (.018, 1.915), (.018, 1.930), (.012, 1.945), (.016, 1.965)], g)
    for s in (1, -1):
        c = bez((s * .006, 1.955), (s * .034, 1.968), (s * .046, 2.015), n=8); k = np.linspace(1, .05, len(c)); blade('claw', c, .010 * k, .010 * k, .018 * k, g, None, .4)
    z = np.linspace(1.955, 2.40, 40); u = (z - 1.955) / .445; w = np.interp(u, [0, .06, .22, .34, 1], [.012, .015, .037, .034, .0005]); blade('head', np.c_[z * 0, z], w, w, .016 * np.clip((1.02 - u) * 2.2, .05, 1), g, None, .45)
    k = (z > 2.0) & (z < 2.33); wi = np.interp(z[k], [2.0, 2.06, 2.10, 2.33], [.001, .021, .019, .001]); blade('light', np.c_[z[k] * 0, z[k]], wi, wi, .012 + wi * .62, cel('light', (.80, .97, 1), glow=.8), None, .6, .0012)


MAKE = dict(sword=sword, twinblade=twinblade, hammer=hammer, trident=trident, javelin=javelin)


def view(name, path, w, h, zc, side=False, tilt=0.):
    c = sc.camera; c.data.ortho_scale = max(w, h) / PX
    a = math.radians(90 if side else 18 if tilt else 0)
    c.location = (math.sin(a) * 5, -math.cos(a) * 5, zc); c.rotation_euler = (math.pi / 2, 0, a)
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = path; sc.render.image_settings.color_mode = 'RGBA'; bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    out, what = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    for n in (sys.argv[3].split(',') if sys.argv[3:] else MAKE):
        reset(); PARTS.clear(); MAKE[n]()
        if what == 'views':
            h = int((LEN[n] + .08) * PX)
            view(n, f'{out}/{n}_front.png', int(.62 * PX), h, LEN[n] / 2); view(n, f'{out}/{n}_side.png', int(.42 * PX), h, LEN[n] / 2, True)
        elif what == 'glb':
            for o in PARTS:
                o.modifiers.clear()
            bpy.ops.export_scene.gltf(filepath=f'{out}/{n}.glb')
        elif what == 'spin':                             # the part that stays in the hand, and the part that turns
            still = [o for o in PARTS if o.name.split('.')[0] in ('grip', 'cord', 'inner', 'hub')]
            for name, hide in (('turns', still), ('still', [o for o in PARTS if o not in still])):
                for o in PARTS:
                    o.hide_render = o in hide
                view(n, f'{out}/spin_{name}.png', 1080, 1080, .62)
        print(n, 'done', flush=True)
