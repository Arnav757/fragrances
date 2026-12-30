"""Cover for 7TH STONE: the stone in pieces, him in the setting."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from base import *
import scenes2 as C


def cover(q=31, colour=False):
    c, m = shot('burst', q)
    f = np.zeros((H, W, 3), np.float32)
    cx, cy, ax, ay = 540, 960, .373 * W, .308 * H
    # nothing flies in front of his face on the cover
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > .12).astype(np.uint8))
    e = ellipse(cx, cy, ax * .97, ay * .97, 0, (W, H), 1)
    for k in range(1, n):
        if st[k, 4] < 16000:
            q_ = lab == k
            if e[q_].mean() > .6:
                m = np.where(cv2.dilate(q_.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0, 0, m)
    x, y = np.arange(W, dtype=np.float32)[None], np.arange(H, dtype=np.float32)[:, None]
    m = m * np.clip(np.minimum(x, W - 1 - x) / 30, 0, 1) * np.clip(np.minimum(y, H - 1 - y) / 30, 0, 1)
    far = np.sqrt(((x - cx) / ax) ** 2 + ((y - cy) / ay) ** 2)                      # the light pools around the setting and dies before the frame does
    far = np.clip((1.40 - far) / .30, 0, 1)
    c = c * (far * far * (3 - 2 * far))[..., None]
    z = .87
    M = pose(cx, cy, 540, 968, z)
    c, m = warp(c, M), warp(m, M)
    m = m * (1 - ellipse(421, 873, 15, 15, 0, (W, H), 1.2))                         # a speck at the corner of his eye
    X, Y = M @ np.array([cx, cy, 1.0])
    win = ellipse(X, Y, ax * z * 1.03, ay * z * 1.03, 0, (W, H), 2.5)
    p = warp(C.f1(colour), pose(C.F1['cx'], C.F1['cy'] - 14, X, Y, .715), border=cv2.BORDER_REPLICATE)
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt(((xx - X) / (ax * z)) ** 2 + ((yy - Y) / (ay * z)) ** 2).astype(np.float32)
    p = np.clip(p * 1.08, 0, 1) * (1 - .55 * np.clip((d - .70) / .32, 0, 1) ** 1.8)[..., None]
    f = p * win[..., None]
    f = f * (1 - m[..., None]) + c * m[..., None]
    for y0, r in ((372, 105), (1572, 130)):                                        # the metal steps back behind the words
        yy = np.arange(H, dtype=np.float32)[:, None, None]
        f = f * (1 - .62 * np.exp(-((yy - y0) / r) ** 4) * (1 - win * .0)[..., None])
    return f


if __name__ == '__main__':
    f = cover(int(sys.argv[2]) if len(sys.argv) > 2 else 31)
    f = stamp(f, silver('SIX CRACKED.', 118, 5), 540, 372, shadow=1.0, soft=30)
    f = stamp(f, silver('HE DIDN’T.', 172, 6), 540, 1572, shadow=1.0, soft=34)
    im = develop(f, 5, grain=.012)
    cv2.imwrite(sys.argv[1], np.uint8(im * 255 + .5))
