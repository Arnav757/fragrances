"""Cover for SHUTTLE: the flower of films, one line."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import scenes as S
from kit import *
f = wall(ROSE, .5, .5, .20, .9); r = (np.arctan2(yy() - 960, xx() - 540) / (2 * np.pi) * 16 + .4) % 1
f = f * (1 - .16 * ss(.48, .52, r) * (1 - ss(.96, 1.0, r)))[..., None]; f = cock(f, 'bloom', int(sys.argv[2]) if len(sys.argv) > 2 else 60, shadow=.4)
m = ellipse(540, 960, 206, 206, 0, (W, H), 1.2); rim = ellipse(540, 960, 218, 218, 0, (W, H), 1.2); im = pic('3_053')
f = over(f, np.broadcast_to(CREAM, f.shape), rim); f = over(f, warp(im, pose(.50 * im.shape[1], .42 * im.shape[0], 540, 960, 540 / im.shape[0]), border=cv2.BORDER_REPLICATE), m)
f = stamp(f, paint('SHE LET IT', 170, CHALK, 2), 540, 262, shadow=.6); f = stamp(f, paint('DROP.', 250, CHALK, 2), 540, 1610, shadow=.6)
cv2.imwrite(sys.argv[1], np.uint8(develop(f, 5, grain=.012) * 255 + .5))
