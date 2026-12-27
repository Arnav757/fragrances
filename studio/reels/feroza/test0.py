import sys, time, os, math
sys.path.insert(0, 'reels/feroza')
import bpy, numpy as np
import bracelet as K
w, h, spp = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
W = 'work/feroza/'
s = K.reset()
K.quality(s, w, h, spp)
K.world((.02, .025, .03), .4)
z = np.load(W + 'tex/web.npz')
tex = K.float_image('web', z['tex'])
turq = K.turquoise(tex)
sil = K.silver()
st = K.stone(turq)
bz = K.bezel(sil)
ch = K.chain(sil)
turq.node_tree.nodes['grow'].outputs[0].default_value = float(sys.argv[4])
K.area((-3.2, 2.6, 4.2), (0, 0, 0), 1, 260, (1, .97, .93), shape=(1.0, 4.2))
K.area((3.6, -1.2, 3.0), (0, 0, 0), 1, 120, (.80, .92, 1), shape=(.5, 4.0))
K.area((0, 4.2, .9), (0, 0, 0), 1, 150, (1, 1, 1), shape=(5, .5))
im = bpy.data.images.load(os.path.abspath('work/salman_film/pin/p214.jpg'))
K.card(im, (.3, -.5, 5.2), (0, 0, 0), 2.9, 4.15, 16, flip=True)
cam = K.camera(100, 5.6)
K.aim(cam, (.0, -3.6, 8.2), (0, .0, -.05))
cam.data.dof.focus_distance = (cam.location - st.location).length - .3
for i, (loc, tgt, lens) in enumerate([((0, -3.4, 8.4), (0, 0, -.05), 60), ((-1.2, -2.0, 4.2), (-.1, .05, .1), 60)]):
    K.aim(cam, loc, tgt)
    cam.data.lens = lens
    cam.data.dof.focus_distance = cam.matrix_world.translation.length - .25
    s.render.filepath = os.path.abspath(f'{W}r3d/t{i}.png')
    t = time.time(); bpy.ops.render.render(write_still=True); print('sec', round(time.time() - t, 1), flush=True)
