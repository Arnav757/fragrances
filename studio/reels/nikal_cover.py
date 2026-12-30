"""BAAHAR NIKAL, the cover: the title scratched into the wall behind him, one lamp from the side.   python studio/reels/nikal_cover.py work/ved out.png [green|red|steel]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "nikal"))
from look import *
import scenes as S
DST = Path(sys.argv[2]).resolve(); tone = sys.argv[3] if len(sys.argv) > 3 else "green"
n, f, x0, y0, s, lamp, col, p = dict(red=("tears", 556, 560, 1200, .94, (150, 1010, 300), S.RED, 13.0), steel=("tears", 148, 560, 1200, .94, (1010, 900, 300), S.STEEL, 9.5), green=("listen", 6, 560, 1262, .92, (1000, 1010, 330), S.GREEN, 9.4))[tone]
im, a, z = man(n, f, x0, y0, s); Z = plane(z, x0, y0 + 90, 1300); x, y, h = lamp; o = lit(im, z, [(x, y, Z + h, col, p, 540)], amb=.006, flat=.40)
w = wall(0, "nikal", [(x + (70 if x > 540 else -70), 470, 330, 12.0, 520)], amp=0.0, seed=1, shade=a, oy=118, dark=.55, s=.94, dig=2.0, lime=.95)
w = w * (sm(YY / 200) * sink(1480, 1880)[..., 0]); o = w[..., None] * (1 - a[..., None]) + o * sink(1500, 1840) * a[..., None]
cv2.imwrite(str(DST), (film(o, 7, g=.55) * 255 + .5).astype("uint8")); print(DST.name, o.shape)
