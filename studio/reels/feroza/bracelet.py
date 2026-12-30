"""The turquoise bracelet, built in Blender (runs with ~/.venvs/blender/bin/python).

A domed oval turquoise in a plain silver bezel on a flat-cut curb chain, modelled from
photos of the real one. build() makes the scene; the shot files move the camera, the
veins and the pieces. Units: the stone is 2.7 wide and 1.84 high."""
import math, random
import bpy, numpy as np
from mathutils import Matrix, Vector

A, B = 1.35, .92            # stone half width, half height
DOME = .34                  # how far the dome rises above the bezel edge


def dome(x, y):
    r2 = np.clip((np.asarray(x) / A) ** 2 + (np.asarray(y) / B) ** 2, 0, 1)
    return DOME * (1 - r2 ** 1.25)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.world = bpy.data.worlds.new('w')
    return s


def quality(s, w, h, spp, denoise=True, alpha=False, bounces=6):
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.cycles.samples = spp
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .03
    s.cycles.use_denoising = denoise
    if denoise:
        s.cycles.denoiser = 'OPENIMAGEDENOISE'
        s.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    s.cycles.max_bounces = bounces
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = bounces
    s.cycles.transmission_bounces = 2
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_indirect = 6
    s.render.film_transparent = alpha
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA' if alpha else 'RGB'
    s.render.image_settings.color_depth = '16' if alpha else '8'
    s.render.use_persistent_data = True
    s.cycles.use_light_tree = False
    s.cycles.use_guiding = False
    s.cycles.min_light_bounces = 0
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - High Contrast'


def mesh(name, verts, faces, mat=None, smooth=35, uv=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    if uv is not None:
        lay = me.uv_layers.new(name='uv')
        idx = np.empty(len(me.loops), int)
        me.loops.foreach_get('vertex_index', idx)
        lay.data.foreach_set('uv', np.asarray(uv, np.float32)[idx].ravel())
    me.update()
    if smooth:
        me.shade_smooth()
        if smooth < 180:
            me.set_sharp_from_angle(angle=math.radians(smooth))
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def grid_faces(n, m, wrap_n=False, wrap_m=False):
    f = []
    for i in range(n if wrap_n else n - 1):
        for j in range(m if wrap_m else m - 1):
            a, b = i * m + j, i * m + (j + 1) % m
            c, d = ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j
            f.append((a, b, c, d))
    return f


# ---------------------------------------------------------------- materials
def silver(rough=.13, scratch=.35):
    m = bpy.data.materials.new('silver')
    nt = m.node_tree if m.node_tree else None
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (.93, .925, .91, 1)
    p.inputs['Metallic'].default_value = 1
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 7
    n.inputs['Detail'].default_value = 8
    n.inputs['Roughness'].default_value = .7
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1, 5, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeMapRange')
    r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = .3, .75
    r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = rough * .6, rough * 2.1
    nt.links.new(n.outputs[0], r.inputs['Value'])
    nt.links.new(r.outputs[0], p.inputs['Roughness'])
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = scratch * .12
    b.inputs['Distance'].default_value = .02
    nt.links.new(n.outputs[0], b.inputs['Height'])
    nt.links.new(b.outputs[0], p.inputs['Normal'])
    return m


def turquoise(tex, name='stone', inner=False):
    """tex: a float image, R = how deep the vein is, G = when it arrives (0-1),
    B = mottling. Node 'grow' is the clock of the veins."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links.new
    p = nt.nodes['Principled BSDF']
    uv = nt.nodes.new('ShaderNodeUVMap')
    uv.uv_map = 'uv'
    im = nt.nodes.new('ShaderNodeTexImage')
    im.image = tex
    im.interpolation = 'Cubic'
    im.extension = 'EXTEND'
    L(uv.outputs[0], im.inputs[0])
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    L(im.outputs[0], sep.inputs[0])
    grow = nt.nodes.new('ShaderNodeValue')
    grow.name = 'grow'
    grow.outputs[0].default_value = 0
    sub = nt.nodes.new('ShaderNodeMath')
    sub.operation = 'SUBTRACT'
    L(grow.outputs[0], sub.inputs[0]); L(sep.outputs[1], sub.inputs[1])
    ss = nt.nodes.new('ShaderNodeMapRange')
    ss.interpolation_type = 'SMOOTHSTEP'
    ss.inputs['From Min'].default_value, ss.inputs['From Max'].default_value = 0, .05
    L(sub.outputs[0], ss.inputs['Value'])
    mask = nt.nodes.new('ShaderNodeMath')
    mask.operation = 'MULTIPLY'
    L(ss.outputs[0], mask.inputs[0]); L(sep.outputs[0], mask.inputs[1])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .15, (.0, .150, .195, 1)
    e[1].position, e[1].color = .85, (.022, .47, .50, 1)
    k = e.new(.5); k.color = (.003, .30, .345, 1)
    L(sep.outputs[2], ramp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix')
    mx.data_type = 'RGBA'
    L(mask.outputs[0], mx.inputs['Factor'])
    L(ramp.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (.010, .0065, .004, 1)
    L(mx.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .33
    p.inputs['Subsurface Weight'].default_value = 0
    p.inputs['Subsurface Radius'].default_value = (.02, .08, .09)
    p.inputs['Subsurface Scale'].default_value = .5
    if inner:                                   # fresh break: chalky, lighter, no polish
        g = nt.nodes.new('ShaderNodeTexNoise')
        g.inputs['Scale'].default_value = 9
        g.inputs['Detail'].default_value = 9
        rr = nt.nodes.new('ShaderNodeValToRGB')
        q = rr.color_ramp.elements
        q[0].position, q[0].color = .3, (.03, .27, .30, 1)
        q[1].position, q[1].color = .75, (.16, .52, .53, 1)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        L(tc.outputs['Object'], g.inputs['Vector'])
        L(g.outputs[0], rr.inputs[0]); L(rr.outputs[0], p.inputs['Base Color'])
        p.inputs['Roughness'].default_value = .75
        b = nt.nodes.new('ShaderNodeBump')
        b.inputs['Strength'].default_value = .7
        b.inputs['Distance'].default_value = .05
        L(g.outputs[0], b.inputs['Height']); L(b.outputs[0], p.inputs['Normal'])
        return m
    p.inputs['Coat Weight'].default_value = 1
    p.inputs['Coat Roughness'].default_value = .025
    p.inputs['Coat IOR'].default_value = 1.62
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'MULTIPLY'
    inv.inputs[1].default_value = -1
    L(mask.outputs[0], inv.inputs[0])
    b = nt.nodes.new('ShaderNodeBump')
    b.name = 'veinbump'
    b.inputs['Strength'].default_value = .55
    b.inputs['Distance'].default_value = .03
    L(inv.outputs[0], b.inputs['Height'])
    L(b.outputs[0], p.inputs['Normal'])
    cb = nt.nodes.new('ShaderNodeBump')
    cb.inputs['Strength'].default_value = .22
    cb.inputs['Distance'].default_value = .02
    L(inv.outputs[0], cb.inputs['Height'])
    L(cb.outputs[0], p.inputs['Coat Normal'])
    return m


# ---------------------------------------------------------------- shapes
def stone(mat, n=220, m=90):
    v, uv = [], []
    for i in range(m):
        r = (i / (m - 1)) ** .8
        for j in range(n):
            t = 2 * math.pi * j / n
            x, y = A * r * math.cos(t), B * r * math.sin(t)
            v.append((x, y, float(dome(x, y))))
            uv.append((x / (2 * A) + .5, y / (2 * B) + .5))
    return mesh('stone', v, grid_faces(m, n, wrap_m=True), mat, 180, uv)


def bezel(mat, n=260):
    prof = [(-.05, -.02), (-.055, .035), (-.03, .062), (.015, .072), (.06, .05), (.088, .0), (.095, -.10),
            (.100, -.28), (.098, -.42), (.06, -.46), (-.1, -.46)]
    # a little hand-made: the edge is not perfectly even
    rng = np.random.default_rng(4)
    w = sum(rng.uniform(-.004, .004) * np.cos(k * np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(0, 6))
            for k in range(3, 19))
    pr = np.array(prof)
    t = np.linspace(0, 1, len(pr))
    tt = np.linspace(0, 1, 46)
    from scipy.interpolate import CubicSpline
    pr = np.stack([CubicSpline(t, pr[:, 0])(tt), CubicSpline(t, pr[:, 1])(tt)], 1)
    v = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        nx, ny = c / A, s / B
        l = math.hypot(nx, ny)
        nx, ny = nx / l, ny / l
        for o, z in pr:
            v.append((A * c + nx * (o + w[i] * .6), B * s + ny * (o + w[i] * .6), z + w[i] * 1.2 * (z > -.05)))
    return mesh('bezel', v, grid_faces(n, len(pr), wrap_n=True), mat, 60)


LA, LB, LR = .60, .50, .165               # link: half length, half width, wire
PITCH = 2 * LA - 2 * LR + .015


def link_mesh(mat, n=150, m=44, cut=.158):
    """One curb link: an oval ring twisted a quarter turn along its length, top and bottom filed flat."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    x = LA * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .86
    yy = LB * np.sin(t)
    ph = (math.pi / 4) * 1.08 * x / LA
    P = np.stack([x, yy * np.cos(ph), yy * np.sin(ph)], 1)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    up = np.array([0, 0, 1.])
    N = np.cross(T, up); N /= np.linalg.norm(N, axis=1, keepdims=True)
    Bn = np.cross(N, T)
    v = []
    for i in range(n):
        for j in range(m):
            a = 2 * math.pi * j / m
            q = P[i] + LR * (math.cos(a) * N[i] + math.sin(a) * Bn[i])
            q[2] = np.clip(q[2], -cut, cut)
            v.append(q)
    ob = mesh('link', v, grid_faces(n, m, True, True), mat, 28)
    return ob


def wrist(s, R=(4.1, 3.1)):
    """Centre line of the bracelet: an oval in the x-z plane with the stone on top. Returns
    a function: arc length from the stone -> matrix."""
    a = np.linspace(0, 2 * np.pi, 4001)
    P = np.stack([R[0] * np.sin(a), R[1] * np.cos(a) - R[1]], 1)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]

    def at(l):
        l = l % d[-1]
        t = np.interp(l, d, a)
        p = (R[0] * math.sin(t), 0, R[1] * math.cos(t) - R[1])
        tx, tz = R[0] * math.cos(t), -R[1] * math.sin(t)
        ang = math.atan2(-tz, tx)
        return Matrix.Translation(p) @ Matrix.Rotation(ang, 4, 'Y')
    at.total = d[-1]
    return at


def chain(mat, R=(4.1, 3.1), z=-.2, seed=1, slack=.02):
    """The chain all the way round, starting beside the bezel."""
    base = link_mesh(mat)
    at = wrist(None, R)
    start = A + .10 + LA - .10
    room = at.total - 2 * start
    n = int(round(room / PITCH)) + 1
    step = room / (n - 1)
    rng = random.Random(seed)
    obs = []
    for i in range(n):
        o = base if i == 0 else base.copy()
        if i:
            bpy.context.scene.collection.objects.link(o)
        M = at(start + i * step) @ Matrix.Translation((0, 0, z))
        M = M @ Matrix.Rotation(rng.uniform(-1, 1) * slack * 2.2, 4, 'X') @ Matrix.Rotation(rng.uniform(-1, 1) * slack, 4, 'Z')
        o.matrix_world = M
        obs.append(o)
    # the two small loops soldered to the bezel
    for sgn in (1, -1):
        t = np.linspace(-math.pi * .62, math.pi * .62, 40)
        P = np.stack([sgn * (A + .02 + .27 * np.cos(t) + .02), .25 * np.sin(t), np.full(40, z + .02)], 1)
        v = []
        for i in range(40):
            T = P[min(i + 1, 39)] - P[max(i - 1, 0)]
            T /= np.linalg.norm(T)
            N = np.cross(T, (0, 0, 1.)); Bn = np.cross(N, T)
            for j in range(20):
                a = 2 * math.pi * j / 20
                v.append(P[i] + .115 * (math.cos(a) * N + math.sin(a) * Bn))
        obs.append(mesh('loop', v, grid_faces(40, 20, False, True), mat, 60))
    return obs


# ---------------------------------------------------------------- light and lens
def area(loc, target, size, power, color=(1, 1, 1), shape=None, spread=None):
    d = bpy.data.lights.new('area', 'AREA')
    d.energy, d.color = power, color
    if shape:
        d.shape, d.size, d.size_y = 'RECTANGLE', shape[0], shape[1]
    else:
        d.size = size
    if spread:
        d.spread = spread
    o = bpy.data.objects.new('area', d)
    bpy.context.scene.collection.objects.link(o)
    aim(o, loc, target)
    return o


def aim(o, loc, target, roll=0):
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    o.matrix_world = Matrix.Translation(loc) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')


def camera(lens=85, fstop=2.8):
    c = bpy.data.cameras.new('cam')
    c.lens = lens
    c.sensor_fit = 'VERTICAL'
    c.sensor_height = 36
    c.dof.use_dof = fstop is not None
    if fstop:
        c.dof.aperture_fstop = fstop
    c.clip_start = .01
    o = bpy.data.objects.new('cam', c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    return o


def world(color=(0, 0, 0), strength=0):
    w = bpy.context.scene.world
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength


def card(img, centre, w, h, power, look=(0, 0, 0)):
    """A picture that only shows up in reflections. Seen in the stone from above it reads
    the right way round: x to the right, y up."""
    m = bpy.data.materials.new('card')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    e = nt.nodes.new('ShaderNodeEmission')
    e.name = 'glow'
    e.inputs[1].default_value = power
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img
    t.extension = 'CLIP'
    nt.links.new(t.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], o.inputs[0])
    n = (Vector(centre) - Vector(look)).normalized()
    r = (Vector((1, 0, 0)) - n * n.x).normalized()
    u = n.cross(r)
    c = Vector(centre)
    ob = mesh('card', [c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2, c + r * w / 2 + u * h / 2, c - r * w / 2 + u * h / 2],
              [(0, 1, 2, 3)], m, 0, [(0, 0), (1, 0), (1, 1), (0, 1)])
    ob.visible_camera = False
    ob.visible_diffuse = False
    ob.visible_shadow = False
    ob.visible_transmission = False
    return ob


def only(light, objs, name):
    """This light shines on these things alone."""
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    for o in objs:
        if o.name not in c.objects:
            c.objects.link(o)
    light.light_linking.receiver_collection = c
    return light


def pieces(web, polish, raw, depth=.40, seed=3):
    """The stone in pieces. Each piece keeps the polished top of the whole stone; its
    broken sides are rough. Returns [(object, centre)]; put together they look unbroken."""
    from scipy.spatial import Delaunay
    import cv2
    rng = np.random.default_rng(seed)
    res = []
    for k in range(int(web['n'])):
        P = web[f'p{k}']
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([P, P[:1]]), axis=0).T))]
        n = max(24, int(d[-1] / .022))
        t = np.linspace(0, d[-1], n, endpoint=False)
        C = np.vstack([P, P[:1]])
        P = np.stack([np.interp(t, d, C[:, 0]), np.interp(t, d, C[:, 1])], 1)
        if ((P - np.roll(P, 1, 0))[:, 0] * (P + np.roll(P, 1, 0))[:, 1]).sum() > 0:
            P = P[::-1]                                          # counter-clockwise
        r = np.sqrt((P[:, 0] / A) ** 2 + (P[:, 1] / B) ** 2)
        P = P / np.maximum(1, r / .999)[:, None]
        gx, gy = np.meshgrid(np.arange(-A, A, .05), np.arange(-B, B, .05))
        g = np.stack([gx.ravel(), gy.ravel()], 1) + rng.uniform(-.01, .01, (gx.size, 2))
        cn = np.float32(P)[:, None]
        g = np.array([q for q in g if cv2.pointPolygonTest(cn, (float(q[0]), float(q[1])), True) > .022]).reshape(-1, 2)
        Q = np.vstack([P, g])
        tri = Delaunay(Q).simplices
        m = Q[tri].mean(1)
        tri = tri[[cv2.pointPolygonTest(cn, (float(q[0]), float(q[1])), False) > 0 for q in m]]
        a, b, c = Q[tri[:, 0]], Q[tri[:, 1]], Q[tri[:, 2]]
        cr = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        tri = np.where(cr[:, None] < 0, tri[:, ::-1], tri)
        cen = P.mean(0)
        top = np.c_[Q, dome(Q[:, 0], Q[:, 1])]
        V, F, M = [top], [tuple(f) for f in tri], [0] * len(tri)
        rows, base = 6, len(Q)
        prev = np.arange(n)
        for j in range(1, rows + 1):
            f = j / rows
            jit = np.cumsum(rng.normal(0, .010, (n, 2)), 0); jit -= np.linspace(0, 1, n)[:, None] * jit[-1]
            R = P + (cen - P) * (.05 * f + .05 * np.sin(f * 7 + k)) + jit * .6 + rng.normal(0, .006, (n, 2))
            z = (dome(P[:, 0], P[:, 1]) * (1 - f)) - depth * f * (1 + .25 * np.sin(np.arange(n) * .13 + k)) + rng.normal(0, .008, n)
            V.append(np.c_[R, z])
            cur = base + (j - 1) * n + np.arange(n)
            for i in range(n):
                i2 = (i + 1) % n
                F.append((prev[i], cur[i], cur[i2], prev[i2])); M.append(1)
            prev = cur
        V.append(np.array([[*cen, -depth * 1.12]]))
        last = base + rows * n
        for i in range(n):
            F.append((prev[(i + 1) % n], prev[i], last)); M.append(1)
        V = np.vstack(V)
        ctr = np.array([*cen, -.05])
        ob = mesh(f'piece{k}', V - ctr, F, None, 40, np.c_[V[:, 0] / (2 * A) + .5, V[:, 1] / (2 * B) + .5])
        ob.data.materials.append(polish)
        ob.data.materials.append(raw)
        ob.data.polygons.foreach_set('material_index', np.array(M, np.int32))
        ob.location = ctr
        res.append((ob, ctr))
    return res


def chips(raw, n, seed=5):
    """Small broken bits."""
    import random as _r
    rng = np.random.default_rng(seed)
    kinds = []
    for k in range(7):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
        o = bpy.context.object
        v = np.array([x.co[:] for x in o.data.vertices])
        for _ in range(7):                                       # cut it with random planes
            d = rng.normal(size=3); d /= np.linalg.norm(d)
            h = rng.uniform(.25, .7)
            q = v @ d
            v = v - np.outer(np.clip(q - h, 0, None), d)
        for x, c in zip(o.data.vertices, v):
            x.co = c
        o.data.materials.append(raw)
        o.hide_render = True
        kinds.append(o.data)
    res = []
    for i in range(n):
        o = bpy.data.objects.new(f'chip{i}', kinds[i % 7])
        bpy.context.scene.collection.objects.link(o)
        res.append(o)
    return res


def float_image(name, arr):
    """arr: H x W x 3 float, first row = top."""
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True)
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = arr[::-1]
    im.pixels.foreach_set(px.ravel())
    im.update()
    return im
