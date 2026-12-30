"""TU KISI RAIL SI, the cover: the two of them in the windows of one coach, the title on the destination board.   python studio/reels/rail_cover.py work/masaan out.png"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "rail"))
from coach import *
from scene_coach import shot, side2
DST = Path(sys.argv[2]).resolve(); HIM, HER = (float(v) for v in (sys.argv[3:5] or (115, 63))); YB = 1500; S = Side(520, 448, 600, 380, YB, r=26)
def panes(k):
    if k == 0: return shot("laugh", HIM, 197, 146, 2.16, 448, 600, gain=4.4, shade=.6, cut=.0024)
    if k == 1: return shot("sheup", HER, 356, 140, 1.92, 448, 600, gain=3.0, shade=.6)
    return dark_inside(448, 600, 700 + k, .4)
o = S.draw(20, panes, [(120, 60, 420, .20), (980, 60, 420, .20), (540, 1500, 800, .13)], amb=.012, haze=1.2, glare=.0); b, m = board((("तू किसी रेल सी", 122, .53, 0), ("TU KISI RAIL SI", 75, .87, 1)), 900, 270, 0); x, y = 90, 1090
sh = np.zeros((YB, W), np.float32); sh[y:y + 270, x:x + 900] = m; s = np.roll(cv2.GaussianBlur(sh, (0, 0), 12), 12, 0); o *= (1 - .8 * s * (1 - sh))[..., None]; yy, xx = np.mgrid[0:270, 0:900].astype(np.float32); L = .115 * (.75 + .45 * np.exp(-((xx - 450) / 420) ** 2)) * (1.12 - .35 * yy / 270); o[y:y + 270, x:x + 900] = o[y:y + 270, x:x + 900] * (1 - m[..., None]) + b * (L * m)[..., None] * np.float32([.86, .97, 1.0])
o[-110:] *= np.linspace(1, 0, 110)[:, None, None] ** .8; f = np.vstack([o, river(o, YB, 3.2, amp=.8, seed=3)]); f = glow(f, 24, .10, .06); cv2.imwrite(str(DST), (develop(f, 5, ex=1.35, g=.6) * 255 + .5).astype(np.uint8)); print(DST.name)
