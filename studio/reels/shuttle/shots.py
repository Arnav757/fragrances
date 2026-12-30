"""3D shots for the Deepika reel. ~/.venvs/blender/bin/python shots.py <shot> <first> <last> [step] [--probe]
rush: out of the dark at the lens.  fall: let go, turning over once, cork first.  bloom: seen from above, the skirt opens and every feather is a film."""
import math, sys, glob
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from cock import *
D = '/home/user/fragrances/studio/work/deepika/'
LEN = dict(rush=58, fall=62, bloom=84, spin=8)


def ease(u):
    u = min(1, max(0, u)); return u * u * (3 - 2 * u)


def lights():
    light('key', (-4, -4, 6), 2.5, 700); light('rim', (4, 3, 4), 1.5, 900, (.75, 1, .88)); light('fill', (3, -5, 0), 4, 110)


def main():
    name, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); step = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].isdigit() else 1
    s = reset(); s.render.threads_mode = 'FIXED'; s.render.threads = 2
    quality(s, 720, 1280, 20, alpha=True, bounces=4)
    s.render.image_settings.color_depth = '8'
    if name == 'bloom':
        light('key', (-3, -3, 9), 4, 900, at=(0, 0, 0)); light('rim', (5, 4, 6), 2, 500, (1, .9, .8), at=(0, 0, 0))
        pics = sorted(glob.glob(D + 'feathers/*.png')); assert len(pics) >= 8, pics
        P = None
    else:
        lights(); P = build()
        if name == 'rush': light('front', (-1.5, -6, 3), 3, 260, at=(0, 0, 0))
    out = Path(D + f'r3d/{name}'); out.mkdir(parents=True, exist_ok=True)
    for i in range(a, b + 1, step):
        f = out / f'f{i:04d}.png'
        if f.exists():
            continue
        u = i / (LEN[name] - 1); t = i / 30
        if name == 'rush':
            # far away and small, then past the lens; cork leads
            if s.camera is None: C = camera(s, (0, -12, 0), (0, 0, 0), 60)
            y = 15 * (1 - ease(u * 1.02)) ** 1.3 - 9.9 * ease((u - .55) / .45) ** 2
            P.location = (.9 * math.sin(2.2 * u) * (1 - u), y, 1.6 * (1 - u) ** 2 - .1)
            for o in bpy.data.objects:
                if o.type == 'LIGHT':
                    if 'at' not in o: o['at'] = tuple(o.location)
                    o.location = Vector(o['at']) * .8 + P.location - Vector((0, 1.5, 0))
            P.rotation_euler = (Matrix.Rotation(math.radians(-78 - 10 * math.sin(3 * u)), 4, 'X') @ Matrix.Rotation(5.4 * t, 4, 'Z')).to_euler()
        elif name == 'spin':                                                     # side view, cork up: flies across the cuts
            if s.camera is None: C = camera(s, (0, -11.5, 0), (0, 0, 0), 90)
            P.rotation_euler = (Matrix.Rotation(math.radians(168), 4, 'X') @ Matrix.Rotation(math.radians(22.5 * i / 8), 4, 'Z') @ Matrix.Translation((0, 0, -1.05))).to_euler(); P.location = (0, 0, 1.05)
        elif name == 'fall':
            if s.camera is None: C = camera(s, (0, -11.5, 0), (0, 0, 0), 62)
            z = 3.7 - 8.6 * (u ** 1.5)
            tip = math.radians(180 * ease(u / .42) * 1.0 + 16 * math.sin(9 * u) * math.exp(-3.5 * u))
            P.location = (.35 * math.sin(4 * u), 0, z)
            P.rotation_euler = (Matrix.Rotation(math.radians(180) - tip, 4, 'X') @ Matrix.Rotation(.18 * math.sin(6 * u), 4, 'Y') @ Matrix.Rotation(3.2 * t, 4, 'Z') @ Matrix.Translation((0, 0, -1.0))).to_euler()
        else:
            for o in list(bpy.data.objects):
                if o.type != 'LIGHT': bpy.data.objects.remove(o, do_unlink=True)
            sp = 1.0 + .95 * ease(u / .55)
            P = build(pics, sp)
            P.rotation_euler = (0, 0, -1.2 * (1 - (1 - u) ** 3) - .10 * t)
            C = camera(s, (0, -.01, 8.0 + 6.5 * ease(u / .6)), (0, 0, 0), 60)
        s.render.filepath = str(f); bpy.ops.render.render(write_still=True)


main()
