"""A feather shuttlecock, modelled for the Deepika reel (runs with ~/.venvs/blender/bin/python).

Cork base with a green ribbon, sixteen goose feathers with a shaft and a slightly cupped vane, two rounds of thread.
Axis is +Z, cork at the bottom. Units: the skirt is 2 wide at the top.

    ~/.venvs/blender/bin/python cock.py test <out.png>"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'feroza'))
import bpy, numpy as np
from mathutils import Matrix, Vector
from bracelet import reset, quality, mesh

N = 16
R0, R1 = .40, 1.0            # skirt radius at the cork and at the tips
Z0, Z1 = .42, 2.55           # where the shafts leave the cork, where the feathers end


def mat(name, col, rough=.6, sheen=0.0, sub=0.0, image=None, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if sub:
        b.inputs['Subsurface Weight'].default_value = sub; b.inputs['Subsurface Radius'].default_value = (.1, .09, .08)
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(image); t.extension = 'EXTEND'
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if emit:
            m.node_tree.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    return m


def vane_width(v):
    """Half width of the vane along its length, 0 at the bottom to 1 at the rounded, clipped tip."""
    w = np.interp(v, [0, .08, .35, .75, .92, 1.0], [.02, .10, .185, .235, .215, .13])
    return w


def feather(k, vane, shaft, spread=1.0, spread_pics=False):
    """Shaft plus vane. The vane starts 38 % of the way up, like the real thing, and overlaps its neighbour."""
    a = 2 * math.pi * k / N
    nu, nv = 9, 40
    tilt = math.radians(17)                                                      # each feather is turned a little, which makes it spin
    verts, uv, faces = [], [], []
    for j in range(nv):
        v = j / (nv - 1); s = .38 + .62 * v
        r = R0 + (R1 * spread - R0) * s; z = Z0 + (Z1 - Z0) * s
        w = vane_width(v) * min(1.5, 1 + .55 * (spread - 1))
        for i in range(nu):
            u = i / (nu - 1) * 2 - 1
            barb = .006 * math.sin(46 * v + 5 * abs(u) + k)                        # barbs are never perfectly even
            x = u * w * math.cos(tilt) + barb
            y = u * w * math.sin(tilt) - .10 * w * u * u
            verts.append((r + y, x, z - .05 * abs(u) ** 1.5 * (.4 + v)))
            uv.append(((u + 1) / 2, v))
    for j in range(nv - 1):
        for i in range(nu - 1):
            p = j * nu + i; faces.append((p, p + 1, p + nu + 1, p + nu))
    o = mesh(f'vane{k}', np.array(verts), faces, vane, 80, np.array(uv))
    o.matrix_world = Matrix.Rotation(a, 4, 'Z')
    c = bpy.data.curves.new(f'shaft{k}', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .020; c.bevel_resolution = 3
    sp = c.splines.new('POLY'); sp.points.add(1)
    sp.points[0].co = (R0 * .92, 0, Z0 - .12, 1); e = .42 if spread_pics else 1.0; sp.points[1].co = (R0 + (R1 * spread - R0) * e, 0, Z0 + (Z1 - Z0) * e, 1); sp.points[1].radius = .8 if spread_pics else .35
    q = bpy.data.objects.new(f'shaft{k}', c); bpy.context.collection.objects.link(q); q.data.materials.append(shaft)
    q.matrix_world = Matrix.Rotation(a, 4, 'Z')
    return o, q


def ring(r, z, th, m):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=th, major_segments=128, minor_segments=10, location=(0, 0, z))
    o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o


def build(images=None, spread=1.0):
    """images: up to 16 picture files, one printed on each feather."""
    white = mat('feather', (.90, .89, .86), .55, sheen=.3, sub=.12)
    shaft = mat('shaft', (.86, .82, .70), .35)
    cork = mat('cork', (.88, .86, .82), .42, sub=.05)
    green = mat('ribbon', (.02, .23, .13), .35)
    thread = mat('thread', (.80, .78, .72), .7)
    P = bpy.data.objects.new('cock', None); bpy.context.collection.objects.link(P)
    O = []
    for k in range(N):
        v = mat(f'pic{k}', (1, 1, 1), .5, image=images[k % len(images)], emit=.35) if images else white
        O += feather(k, v, shaft, spread, bool(images))
    # cork: a half ball that runs into a short cylinder
    n, m = 64, 28; verts = []; faces = []
    prof = [(math.sin(t) * .46, -.02 - math.cos(t) * .46) for t in np.linspace(.001, math.pi / 2, 18)] + [(.46, z) for z in np.linspace(.04, .34, 6)] + [(.445, .37), (.40, .385), (.20, .385), (.001, .385)]
    for r, z in prof:
        verts += [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    for j in range(len(prof) - 1):
        for i in range(n):
            faces.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    O.append(mesh('cork', np.array(verts), faces, cork, 50))
    O.append(ring(.452, .22, .028, green)); O[-1].scale = (1, 1, 2.6)
    for s in (.17, .33):
        O.append(ring(R0 + (R1 * spread - R0) * s, Z0 + (Z1 - Z0) * s, .013, thread))
    for o in O:
        w = o.matrix_world.copy(); o.parent = P; o.matrix_world = w
    return P


def light(kind, loc, size, power, col=(1, 1, 1), at=(0, 0, 1.2)):
    d = bpy.data.lights.new(kind, 'AREA'); d.size = size; d.energy = power; d.color = col
    o = bpy.data.objects.new(kind, d); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o


def camera(s, loc, at, lens=70, roll=0.0):
    c = bpy.data.cameras.new('c'); c.lens = lens; o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = ((Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')).to_euler(); s.camera = o; return o


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[1] == 'test':
    s = reset(); quality(s, 540, 960, 48, alpha=True); P = build()
    P.rotation_euler = (math.radians(152), 0, .2); P.location = (0, 0, 1.2)
    light('key', (-4, -4, 6), 2.5, 700); light('rim', (4, 3, 4), 1.5, 900, (.8, 1, .9)); light('fill', (3, -5, 0), 4, 90)
    camera(s, (0, -9.5, 1.3), (0, 0, 0), 75)
    s.render.filepath = sys.argv[2]; bpy.ops.render.render(write_still=True)
