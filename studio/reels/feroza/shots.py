"""The 3D shots of the turquoise reel.

    ~/.venvs/blender/bin/python reels/feroza/shots.py <shot> <w> <h> <samples> <frames> [folder]

frames: 0-35, 0-46:2 or 3,9,12. Finished frames are kept, so a stopped run goes on.
Shots: six (six stones crack), hero (the stone with his face in it, moving away),
veins, burst (alpha), ring (alpha, _f in front of him and _b behind), end."""
import math, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import bpy, numpy as np
from mathutils import Matrix, Vector, Euler
import bracelet as K

W = 'work/feroza/'
shot, w, h, spp, spec = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
out = sys.argv[6] if len(sys.argv) > 6 else f'{W}r3d/{shot}'
os.makedirs(out, exist_ok=True)


def frames(sp):
    r = []
    for p in sp.split(','):
        if '-' in p:
            a, b = p.split('-')
            st = 1
            if ':' in b:
                b, st = b.split(':')
            r += list(range(int(a), int(b) + 1, int(st)))
        else:
            r.append(int(p))
    return r


def ss(a, b, x):
    x = min(1, max(0, (x - a) / (b - a))) if b != a else float(x >= a)
    return x * x * (3 - 2 * x)


def lerp(a, b, u):
    return tuple(p + (q - p) * u for p, q in zip(a, b))


s = K.reset()
K.quality(s, w, h, spp, alpha=shot in ('burst', 'ring', 'strip', 'letters'), bounces=3)
K.world((0, 0, 0), 0)
web = np.load(W + 'tex/web.npz')
tex = K.float_image('web', web['tex'])
turq = K.turquoise(tex)
sil = K.silver()
grow = turq.node_tree.nodes['grow'].outputs[0]
silverware, light = [], {}


def metal(R=(4.1, 3.1), ring=True):
    silverware.append(K.bezel(sil))
    if ring:
        silverware.extend(K.chain(sil, R))


def lights(key=float(os.environ.get('KEYP', 1)), fill=1.0):
    """One long soft window from the left, a thin cold one from the right, and big soft
    cards that only the silver sees."""
    light['key'] = K.area((-3.4, 2.7, 4.2), (0, 0, 0), 1, 250 * key, (1, .97, .93), shape=(.9, 4.4))
    light['key'].visible_glossy = shot not in ('hero', 'veins', 'end', 'burst')   # keep it off his face
    light['cold'] = K.area((5.6, -.6, 2.3), (0, 0, 0), 1, 120 * key, (.75, .90, 1), shape=(.35, 4.2))
    light['top'] = K.area((0, 4.6, 1.3), (0, 0, 0), 1, 110 * key, (1, 1, 1), shape=(5.5, .4))
    if silverware:
        for i, (loc, sh, pw) in enumerate([((0, -6, 5), (7, 2.2), 420), ((-7, 0, 2), (2.0, 7), 300), ((7, 1, 3), (2.4, 6), 260), ((0, 0, 9), (3, 3), 160)]):
            l = K.area(loc, (0, 0, 0), 1, pw * fill, (1, .985, .96), shape=sh)
            K.only(l, silverware, 'metal')


def dim(k):
    """Less light on the stone, so his face stands out in it."""
    for n in ('key', 'cold', 'top'):
        light[n].data.energy = base.setdefault(n, light[n].data.energy) * k


base = {}


def face(power=15, centre=(0, 1.75, 4.6), size=5.6):
    im = bpy.data.images.load(os.path.abspath(W + 'tex/card.png'))
    power *= float(os.environ.get('FACEP', .5))
    size *= float(os.environ.get('FACES', 1.3))
    # the stone is longer than it is tall, so it squeezes what it mirrors: the picture is made taller
    c = K.card(im, centre, size * .80 * float(os.environ.get('FACEW', .85)), size * float(os.environ.get('FACEH', 1.5)), power)
    return c


def look(cam, loc, at, roll=0, focus=None, lens=None, fstop=None):
    K.aim(cam, loc, at, math.radians(roll))
    f = Vector(focus if focus is not None else at)
    cam.data.dof.focus_distance = (Vector(loc) - f).length
    if lens:
        cam.data.lens = lens
    if fstop:
        cam.data.dof.aperture_fstop = fstop


notes = {}


def note(i, cam):
    """Where the stone sits in the picture (0-1, from the top left): centre, right end, top end."""
    from bpy_extras.object_utils import world_to_camera_view as wv
    bpy.context.view_layer.update()
    q = [wv(s, cam, Vector(v)) for v in ((0, 0, .1), (K.A, 0, 0), (0, K.B, 0), (-K.A, 0, 0), (0, -K.B, 0))]
    notes[i] = [(round(v.x, 5), round(1 - v.y, 5)) for v in q]


# ------------------------------------------------------------------ broken stone
def shatter(ps, amount, push=1.0, hit=(-.1, .1), spin=1.0, lift=1.0, seed=2):
    """amount 0 = whole, small = cracked and shifted, 1+ = flying."""
    rng = np.random.default_rng(seed)
    for ob, c in ps:
        d = np.array([c[0] - hit[0], c[1] - hit[1]])
        l = np.hypot(*d) + .12
        d = d / l
        v = np.array([d[0] * rng.uniform(.8, 1.5), d[1] * rng.uniform(.8, 1.5), rng.uniform(1.2, 3.4) * lift / (1 + l * .55)])
        ax = rng.normal(size=3); ax /= np.linalg.norm(ax)
        w_ = rng.uniform(.8, 2.6) * spin
        ob.location = Vector(c + v * amount * push)
        ob.rotation_euler = Matrix.Rotation(w_ * amount, 3, Vector(ax)).to_euler()


def tilt(ps, a, seed=2):
    """Cracked but still in place: every piece leans a little its own way."""
    rng = np.random.default_rng(seed)
    for ob, c in ps:
        ax = rng.normal(size=3); ax[2] *= .4; ax /= np.linalg.norm(ax)
        ob.rotation_euler = Matrix.Rotation(math.radians(rng.uniform(1.0, 3.2)) * a, 3, Vector(ax)).to_euler()
        ob.location = Vector(c) + Vector((c[0] * .018 * a, c[1] * .018 * a, rng.uniform(-.012, .035) * a))


def dust(cs, amount, hit=(-.1, .1), seed=8, size=(.012, .05), speed=1.0):
    rng = np.random.default_rng(seed)
    for o in cs:
        a = rng.uniform(0, 2 * np.pi)
        r0 = math.sqrt(rng.uniform(0, 1))
        p = np.array([K.A * r0 * math.cos(a) * .9, K.B * r0 * math.sin(a) * .9, .2])
        v = np.array([p[0] - hit[0], p[1] - hit[1], 0]) * rng.uniform(.5, 2.0) + np.array([*rng.normal(0, .35, 2), rng.uniform(.6, 4.2)])
        sz = rng.uniform(*size) * (1 if rng.random() < .85 else 1.9)
        k = rng.normal(size=3); k /= np.linalg.norm(k)
        o.hide_render = amount <= 0
        o.matrix_world = Matrix.Translation(Vector(p + v * amount * speed)) @ Matrix.Rotation(rng.uniform(2, 9) * amount, 4, Vector(k)) @ Matrix.Diagonal((sz, sz * rng.uniform(.5, 1), sz * rng.uniform(.4, .9), 1))


# ------------------------------------------------------------------ shots
if shot == 'six':
    raw = K.turquoise(tex, 'raw', inner=True)
    ps = K.pieces(web, turq, raw)
    cs = K.chips(raw, 46)
    metal()
    lights()
    cam = K.camera(60, 5.6)
    ramp = [n for n in turq.node_tree.nodes if n.type == 'VALTORGB'][0].color_ramp.elements
    base = [tuple(e.color) for e in ramp]
    tone = [(1, 1, 1), (2.4, .78, .55), (.6, 1.12, 1.45), (3.4, .62, .42), (1.0, .92, 1.25), (1.6, 1.05, .82)]
    views = [((0, -3.0, 5.6), (0, 0, 0), 0, 52), ((-2.4, -1.5, 3.4), (-.25, .05, .1), -14, 60), ((1.9, -2.6, 2.6), (.2, .1, .1), 12, 62),
             ((.2, 1.8, 5.2), (0, 0, 0), 24, 56), ((-1.0, -3.4, 2.2), (-.1, .1, .1), 5, 60), ((.7, -1.2, 4.0), (.1, .05, .1), -30, 66)]
    N = 5

    def frame(i):
        k, f = divmod(i, N)
        k = min(k, 5)
        loc, at, roll, lens = views[k]
        look(cam, loc, at, roll, (0, 0, .2), lens, 7)
        for e, b in zip(ramp, base):
            e.color = tuple(min(1, c * t) for c, t in zip(b, tone[k])) + (1,)
        a = [0, .55, 1.0, 1.25, 1.4][f]
        grow.default_value = [0, .5, 1, 1.2, 1.2][f]
        tilt(ps, a, 2 + k)
        if k in (2, 5) and f >= 2:
            shatter(ps, [0, 0, .06, .16, .25][f], seed=2 + k)
        dust(cs, [0, .04, .13, .21, .28][f], seed=8 + k)
        q = K.A * (k % 2 * 2 - 1)
        K.aim(light['key'], (-3.4 + 1.6 * (k % 3), 2.7 - 1.2 * (k % 2), 4.2), (0, 0, 0))

elif shot == 'hero':
    K.stone(turq)
    metal()
    lights()
    c = face(27, (.1, 1.0, 5.0), 7.6)
    glow = c.data.materials[0].node_tree.nodes['glow'].inputs[1]
    cam = K.camera(60, 5.6)

    def frame(i):
        u = i / 40
        e = u ** 2.6
        d = 3.45 * (20.0 / 3.45) ** e                       # moving away, faster and faster
        th = math.radians(29 * (1 - ss(0, .9, u)) + 7)
        ps_ = math.radians(-14 * (1 - ss(0, .9, u)))
        at = lerp((-.02, .10, .12), (0, 0, 0), ss(0, .8, u))
        loc = (at[0] + d * math.sin(ps_) * math.sin(th + .35) , at[1] - d * math.sin(th), at[2] + d * math.cos(th))
        look(cam, loc, at, -7 * (1 - u) + 2 * u, (0, 0, .25), 62, 4.5 + 9 * u)
        K.aim(light['key'], (-4.8 + 3.0 * ss(0, .8, u), 2.7, 4.2), (0, 0, 0))
        dim(.30 + .70 * ss(.5, 1, u))
        note(i, cam)

elif shot in ('veins', 'end'):
    K.stone(turq)
    metal()
    lights()
    c = face(21 if shot == 'veins' else 25, (.1, 1.0, 5.0), 7.6)
    cam = K.camera(60, 5.0)

    def frame(i):
        if shot == 'veins':
            u = i / 90
            grow.default_value = max(0, 1.02 * ss(-.12, 1.0, u) - .02) if i > 3 else 0
            loc = lerp((.95, -2.35, 3.05), (.35, -1.35, 2.75), ss(0, 1, u))
            look(cam, loc, lerp((.12, .02, .1), (0, .08, .12), u), 8 - 14 * u, (0, 0, .28), 58 + 6 * u, 5)
            K.aim(light['key'], (-3.4 + 2.4 * u, 2.7, 4.2), (0, 0, 0))
            dim(.42)
        else:
            u = i / 100
            e = ss(0, 1, u)
            loc = lerp((2.7, -3.9, 2.9), (0, -3.0, 5.6), e)
            look(cam, loc, lerp((.7, -.1, -.2), (0, 0, 0), e), 7 * (1 - e), lerp((.9, -.4, 0), (0, 0, .2), e), 60 - 8 * e, 4 + 3 * e)
            K.aim(light['key'], (-.6 - 2.8 * e, 2.7, 4.2), (0, 0, 0))
            c.data.materials[0].node_tree.nodes['glow'].inputs[1].default_value = 12.5 * (1 - ss(.80, .97, u))
            dim(.34 + .66 * ss(.62, .97, u))
        note(i, cam)

elif shot == 'burst':
    raw = K.turquoise(tex, 'raw', inner=True)
    ps = K.pieces(web, turq, raw)
    cs = K.chips(raw, 210)
    metal((9.0, 9.0))
    for o in silverware:                                        # only the near side of the chain: he stands behind it
        if o.matrix_world.translation.z < -3:
            o.hide_render = True
    lights()
    face(20, (.1, 1.0, 5.0), 7.6)
    cam = K.camera(60, 4.0)
    grow.default_value = 1.3
    sweep = K.area((-6, 0, 7), (0, 0, 0), 1, 500, (1, 1, 1), shape=(.7, 9))
    K.only(sweep, silverware, 'metal2')
    rng = np.random.default_rng(21)
    go = []
    for ob, c in ps:
        a = math.atan2(c[1], c[0]) + rng.normal(0, .2)
        r = np.hypot(c[0] / K.A, c[1] / K.B)
        go.append((np.array([math.cos(a) * (.5 + 1.2 * r), math.sin(a) * (.5 + 1.0 * r), rng.uniform(2.6, 4.6) * (1.25 - .45 * r)]),
                   rng.normal(size=3), rng.uniform(.5, 1.5)))

    def frame(i):
        t = i / 30
        # a jump, then time nearly stops, then everything rushes past the lens
        f = .155 * (1 - math.exp(-t * 24)) + .17 * t + 5.5 * max(0, t - .70) ** 2.2
        if i == 0:
            tilt(ps, 1.2)
        else:
            for (ob, c), (v, ax, w_) in zip(ps, go):
                ob.location = Vector(c + v * f)
                ob.rotation_euler = Matrix.Rotation(w_ * (f * 1.5 + .05), 3, Vector(ax)).to_euler()
        g = .16 * (1 - math.exp(-t * 24)) + .13 * t + 1.1 * max(0, t - .70) ** 1.7 * (t < 9)
        dust(cs, g, size=(.010, .050), speed=1.0)
        e = ss(0, .95, t)
        d = 3.08 + (7.8 - 3.08) * e
        th = math.radians(26.5 * (1 - e))
        loc = (.35 * (1 - e), -d * math.sin(th) , d * math.cos(th))
        look(cam, loc, (0, .05 * (1 - e), .1 * (1 - e)), -6 + 96 * ss(.02, 1.02, t), (0, 0, 1.0 * (1 - ss(.7, 1.1, t))), 64, 4)
        x = -7 + 10 * ss(1.0, 2.8, t)
        K.aim(sweep, (x, -4, 7), (0, 0, 0))
        note(i, cam)

elif shot == 'strip':
    # the bracelet hanging down the picture with no stones in it: one setting, two links, again
    U = 2 * (K.A + K.LA) + K.PITCH
    one = K.bezel(sil)
    lk = K.link_mesh(sil)
    loops = []
    for sgn in (1, -1):
        t = np.linspace(-math.pi * .62, math.pi * .62, 40)
        P = np.stack([sgn * (K.A + .06 + .27 * np.cos(t)), .25 * np.sin(t), np.full(40, -.18)], 1)
        v = []
        for i in range(40):
            T = P[min(i + 1, 39)] - P[max(i - 1, 0)]
            T /= np.linalg.norm(T)
            N = np.cross(T, (0, 0, 1.)); Bn = np.cross(N, T)
            v += [P[i] + .115 * (math.cos(2 * math.pi * j / 20) * N + math.sin(2 * math.pi * j / 20) * Bn) for j in range(20)]
        loops.append(K.mesh('loop', v, K.grid_faces(40, 20, False, True), sil, 60))
    parts = [(one, 0, 0), (loops[0], 0, 0), (loops[1], 0, 0), (lk, K.A + K.LA, -.2), (lk, K.A + K.LA + K.PITCH, -.2)]
    obs = []
    for n in (-1, 0, 1):
        for o, x, z in parts:
            q = o.copy()
            bpy.context.scene.collection.objects.link(q)
            obs.append((q, x + n * U, z))
    for o in {one, lk, *loops}:
        o.hide_render = True
    silverware += [q for q, _, _ in obs]
    lights(1, 1)
    K.only(K.area((-2.5, 3.0, 7), (0, 0, 0), 1, 420, (1, 1, 1), shape=(1.0, 6)), silverware, 'metal2')
    K.only(K.area((3.4, -2.5, 6), (0, 0, 0), 1, 300, (.85, .95, 1), shape=(.8, 7)), silverware, 'metal2')
    cam = K.camera(64, None)

    def frame(i):
        for q, x, z in obs:
            q.location = (x + U * i / 6, 0, z)
        look(cam, (0, 0, 7.8), (0, 0, 0), 90)
        notes['unit'] = U / (7.8 * 36 / 64)
        note(i, cam)

elif shot == 'letters':
    # words cut from the stone and set in silver
    WORDS = ['Hud Hud', 'Dabangg', 'Man', 'Balwan', 'Laage', 'Chattan', 'Rahe', 'Maidan', 'mein Aage', '61']
    font = bpy.data.fonts.load(os.path.expanduser('~/.local/share/fonts/feroza/' + os.environ.get('FONT', 'Shrikhand-Regular.ttf')))
    for n in turq.node_tree.nodes:
        if n.type == 'TEX_IMAGE':
            n.extension = 'REPEAT'
    grow.default_value = float(os.environ.get('VEIN', .45))
    made = []
    for word in WORDS:
        cu = bpy.data.curves.new(word, 'FONT')
        cu.body, cu.font, cu.size = word, font, 1
        cu.align_x, cu.align_y = 'CENTER', 'CENTER'
        cu.space_character = 1.04
        cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = .05, .022, 3, -.012
        o = bpy.data.objects.new(word, cu)
        s.collection.objects.link(o)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        s.collection.objects.unlink(o)
        me.materials.clear(); me.materials.append(turq)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        for l_ in list(me.uv_layers):
            me.uv_layers.remove(l_)
        lay = me.uv_layers.new(name='uv')
        idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx)
        uv = np.stack([co[:, 0] / 2.1 + .37 + .13 * len(made), co[:, 1] / 1.43 + .5], 1)
        lay.data.foreach_set('uv', uv[idx].astype(np.float32).ravel())
        body = bpy.data.objects.new(word + '_body', me)
        s.collection.objects.link(body)
        cu2 = bpy.data.curves.new(word + '_rim', 'FONT')
        cu2.body, cu2.font, cu2.size = word, font, 1
        cu2.align_x, cu2.align_y, cu2.space_character = 'CENTER', 'CENTER', 1.04
        cu2.fill_mode, cu2.bevel_depth, cu2.bevel_resolution, cu2.offset, cu2.extrude = 'NONE', .030, 5, .012, .045
        cu2.materials.append(sil)
        rim = bpy.data.objects.new(word + '_rim', cu2)
        s.collection.objects.link(rim)
        wd = co[:, 0].max() - co[:, 0].min() + .12
        ht = co[:, 1].max() - co[:, 1].min() + .12
        made.append((body, rim, wd, ht, (co[:, 1].max() + co[:, 1].min()) / 2))
        silverware.append(rim)
    lights(.8, 1)
    cam = K.camera(80, None)
    NF = 6

    def frame(i):
        k, f = divmod(i, NF)
        body, rim, wd, ht, my = made[k]
        for j, (b_, r_, *_x) in enumerate(made):
            b_.hide_render = r_.hide_render = j != k
        W_ = wd * 1.04
        H_ = ht * 1.10
        s.render.resolution_x = w
        s.render.resolution_y = int(w * H_ / W_ / 2) * 2
        d = H_ * 80 / 36
        look(cam, (0, my - d * .10, d), (0, my, 0), 0)
        x = -4.5 + 9 * (f + .5) / NF
        K.aim(light['key'], (x, 2.4, 3.6), (0, 0, 0))
        notes[WORDS[k]] = [k, NF, W_, H_]

elif shot == 'ring':
    K.stone(turq)
    metal((4.1, 4.1))
    for o in list(silverware):
        pass
    lights(1.0, 1.6)
    stone_ = bpy.data.objects['stone']
    group = [stone_] + silverware
    M0 = [o.matrix_world.copy() for o in group]
    cam = K.camera(60, None)
    # the ring lies flat round him: its axis is up
    lay = Matrix.Rotation(math.radians(-90), 4, 'X') @ Matrix.Translation((0, 0, 4.1))
    look(cam, (0, -17, 4.6), (0, 0, 0), 0, None, 50)
    for l in light.values():
        l.hide_render = True
    for o in list(bpy.context.scene.objects):
        if o.type == 'LIGHT':
            o.hide_render = True
    K.area((-9, -11, 5), (0, 0, 0), 1, 2600, (1, .98, .95), shape=(3, 9))
    K.area((9, -10, 4), (0, 0, 0), 1, 1500, (.8, .92, 1), shape=(1.6, 9))
    K.area((0, -8, 12), (0, 0, 0), 1, 1800, (1, 1, 1), shape=(12, 2))
    K.area((0, -14, -5), (0, 0, 0), 1, 700, (1, 1, 1), shape=(12, 2))
    K.area((0, 10, 5), (0, 0, 0), 1, 1600, (.8, .95, 1), shape=(12, 3))
    part = 'f'

    def frame(i):
        a = 2 * math.pi * (i / 90) - .9
        for o, m in zip(group, M0):
            o.matrix_world = Matrix.Rotation(-a, 4, 'Z') @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Translation((0, 0, 4.1)) @ m
            o.hide_render = (o.matrix_world.translation.y < 0) != (part == 'f')

for i in frames(spec):
    todo = [('', None)] if shot != 'ring' else [('_' + q, q) for q in os.environ.get('HALF', 'fb')]
    for suf, p in todo:
        fn = f'{out}/f{i:04d}{suf}.png'
        if os.path.exists(fn):
            continue
        part = p
        frame(i)
        s.render.filepath = os.path.abspath(fn[:-4] + '.part.png')
        t = time.time()
        bpy.ops.render.render(write_still=True)
        os.replace(fn[:-4] + '.part.png', fn)
        print(shot, i, suf, 'sec', round(time.time() - t, 1), flush=True)
if notes:
    import json
    fn = f'{out}/notes.json'
    old = json.load(open(fn)) if os.path.exists(fn) else {}
    json.dump({**old, **{str(k): v for k, v in notes.items()}}, open(fn, 'w'))
