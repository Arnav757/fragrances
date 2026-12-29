"""Tools for the shuttlecock reel: the feroza kit (reels/feroza/base.py) with this reel's folder, fonts, colours and times."""
import sys
from pathlib import Path
sys.path.insert(1, str(Path(__file__).resolve().parents[1] / 'feroza'))
import base as B
from base import *
B.D = D = '/home/user/fragrances/studio/work/deepika/'
F_ = os.path.expanduser('~/.local/share/fonts/shuttle/')
BIG, ROZHA = F_ + 'BigShouldersDisplay.ttf', F_ + 'RozhaOne.ttf'
hexa = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (4, 2, 0)], np.float32)
COURT, DEEP, CHALK, INK = hexa('0f5a3c'), hexa('06261b'), hexa('f4f1e6'), hexa('0a0d0c')
ROSE, SAFF, ROYAL, TEAL, RED, CREAM = hexa('d3125f'), hexa('f08a12'), hexa('1c2f9e'), hexa('0c8f92'), hexa('c8141f'), hexa('f7e7c8')
# song from 0:58; the voice sits on the instrumental and the singer comes in on the drop
T = dict(five=2.33, boxes=3.75, father=7.15, national=10.05, fall=11.95, money=13.95, girl=17.05, bloom=20.21, lucky=23.95, world=28.40, near=32.23, dur=35.6)
VO = [('l1', .35), ('l2', 7.25), ('l3', 14.0)]


def yy():
    return np.arange(H, dtype=np.float32)[:, None]


def xx():
    return np.arange(W, dtype=np.float32)[None]


def wall(col, cx=.5, cy=.42, lift=.12, fall=.75):
    d = np.sqrt(((xx() - W * cx) / W) ** 2 + ((yy() - H * cy) / H) ** 2)
    return (col * (1 + lift - fall * d[..., None] ** 1.5)).astype(np.float32).clip(0, 1.1)


@functools.lru_cache(12)
def pic(n):
    import glob
    p = D + f'sel/img/{n}.png'
    return cv2.imread(p if os.path.exists(p) else glob.glob(D + f'src/{n}.*')[0]).astype(np.float32) / 255


CLEAN = {'4_079': [(690, 1060, 1660)], '7_145': [(455, 370, 640)]}             # stray background at the left edge: right end, top, bottom


@functools.lru_cache(12)
def cut(n, crop=None):
    """Cut-out, premultiplication-safe: colour, alpha. crop = x0, y0, x1, y1 as fractions."""
    a = cv2.imread(D + f'sel/img/{n}_cut.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    for x1, y0, y1 in CLEAN.get(n, []): a[y0:y1, :x1, 3] = 0
    if crop:
        h, w = a.shape[:2]; a = a[int(crop[1] * h):int(crop[3] * h), int(crop[0] * w):int(crop[2] * w)]
    m = np.clip((a[..., 3] - .22) / .72, 0, 1)
    k, lab, st, _ = cv2.connectedComponentsWithStats((m > .1).astype(np.uint8))
    if k > 2:                                                                     # crumbs the matting left behind
        m = m * np.isin(lab, [j for j in range(1, k) if st[j, 4] > .02 * st[1:, 4].max()])
    m[:2] *= .0 if m[:2].mean() < .02 else 1
    return a[..., :3], m


def put(f, n, x, y, s, rot=0, a=1.0, crop=None, anchor=(.5, .5), shadow=.45, soft=26, grade=None):
    c, m = cut(n, crop)
    if grade is not None: c = grade(c)
    return stamp(f, (c, m), x, y, s, a, rot, anchor, shadow=shadow, soft=soft)


def paint(txt, size, col, track=0, font=BIG, wght=900):
    m = mask(txt, size, track, font, (wght,) if font == BIG else None)
    return np.ones(m.shape + (3,), np.float32) * col, m


def tall(piece, k):
    """Stretch letters upwards."""
    return tuple(cv2.resize(p, None, fx=1, fy=k, interpolation=cv2.INTER_CUBIC) for p in piece)


def fit(txt, width, col, track=0, font=BIG, wght=900, k=1.0):
    p = paint(txt, 200, col, track, font, wght); s = int(200 * width / (p[1].shape[1] - 40))
    p = paint(txt, s, col, track, font, wght); return tall(p, k) if k != 1 else p


def card(im, w, h, cx=.5, cy=.4, z=1.0):
    """Part of a photo that fills w x h. cx, cy: what stays in the middle. z 1 = as much of the photo as fits."""
    ih, iw = im.shape[:2]; s = max(w / iw, h / ih) * z
    x = min(max(cx * iw * s, w / 2), iw * s - w / 2); y = min(max(cy * ih * s, h / 2), ih * s - h / 2)
    return warp(im, np.float64([[s, 0, w / 2 - x], [0, s, h / 2 - y]]), (int(w), int(h)), border=cv2.BORDER_REPLICATE)


def rect(f, im, x, y, s=1.0, rot=0.0, a=1.0, shadow=.5, soft=22, edge=0):
    if edge: im = cv2.copyMakeBorder(im, edge, edge, edge, edge, cv2.BORDER_CONSTANT, value=(.93, .97, .98))
    m = np.zeros(im.shape[:2], np.float32); m[2:-2, 2:-2] = 1
    return stamp(f, (im, m), x, y, s, a, rot, shadow=shadow, soft=soft)


def line(f, p, q, w, col=None, a=.9):
    m = np.zeros((H, W), np.uint8); cv2.line(m, tuple(int(v * 8) for v in p), tuple(int(v * 8) for v in q), 255, max(1, int(w)), cv2.LINE_AA, 3)
    return over(f, np.broadcast_to(CHALK if col is None else col, f.shape), m.astype(np.float32) / 255 * a)


def cock(f, name, i, a=1.0, shadow=.5, size=(W, H), dim=1.0):
    c, m = shot(name, i); m = m * a
    if shadow:
        sh = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 4, H // 4)), (0, 0), 9), (W, H)); sh = np.roll(np.roll(sh, 40, 0), 24, 1); f = f * (1 - shadow * sh)[..., None]
    return over(f, c * dim, m)


def mono(im, tint=None, k=1.1):
    g = np.clip((grey(im) - .5) * k + .5, 0, 1); return g if tint is None else np.clip(g * tint, 0, 1)


@functools.lru_cache(8)
def bird(i):
    """The shuttlecock from the side, trimmed, cork up."""
    a = cv2.imread(D + f'r3d/spin/f{i % 8:04d}.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; y, x = np.where(a[..., 3] > .02)
    a = a[max(0, y.min() - 4):y.max() + 5, max(0, x.min() - 4):x.max() + 5]; return a[..., :3], a[..., 3]


def fly(f, t, t0, p0, p1, dur=.30, s=.8, arc=0.0, n=26, soft=.55):
    """The shuttlecock crosses the frame, cork first, with real motion blur."""
    u = (t - t0) / dur
    if not -.1 < u < 1.1: return f
    c, m = bird(int(t * 60)); acc = np.zeros((H, W, 3), np.float32); al = np.zeros((H, W), np.float32)
    P = lambda q: (lerp(p0[0], p1[0], q), lerp(p0[1], p1[1], q) - arc * 4 * q * (1 - q))
    for j in range(n):
        q = u + (j / (n - 1) - .5) * soft / 30 / dur; x, y = P(q); x2, y2 = P(q + .01); rot = math.degrees(math.atan2(y2 - y, x2 - x)) + 90
        M = pose(c.shape[1] / 2, c.shape[0] * .35, x, y, s, rot); mm = warp(m, M); acc += warp(c, M) * mm[..., None]; al += mm
    return f * (1 - (al / n)[..., None]) + acc / n


@functools.lru_cache(1)
def plume():
    """One loose feather."""
    h, w = 300, 110; m = np.zeros((h, w), np.uint8); v = np.linspace(0, 1, 40); hw = np.interp(v, [0, .1, .5, .85, 1], [10, 30, 46, 36, 4]); y = 14 + v * 215
    P = np.r_[np.c_[w / 2 - hw, y], np.c_[w / 2 + hw, y][::-1]]; cv2.fillPoly(m, [np.int32(P * 8)], 255, cv2.LINE_AA, 3); cv2.line(m, (w // 2, 20), (w // 2, h - 8), 255, 3, cv2.LINE_AA)
    g = np.linspace(1.0, .86, w)[None, :, None] * np.ones((h, 1, 3), np.float32); x = np.abs(np.arange(w) - w / 2)[None, :, None]; yy_ = np.arange(h)[:, None, None]
    g = g * (.95 + .05 * np.sin((yy_ + x * .8) * .9)); g[:, w // 2 - 1:w // 2 + 2] *= .84; return g.astype(np.float32) * CHALK, m.astype(np.float32) / 255


def feathers(f, t, seed, n=9, a=.9, big=1.0, clear=None):
    """Loose feathers rocking down, each on its own path."""
    q = np.random.default_rng(seed)
    for _ in range(n):
        x, y, s, v, p, w = q.uniform(0, W), q.uniform(0, H + 400), q.uniform(.22, .75) * big, q.uniform(150, 330), q.uniform(0, 6.3), q.uniform(1.6, 2.6)
        yy_ = (y + v * (.5 + s) * t) % (H + 400) - 200; k = math.sin(w * t + p); f = stamp(f, plume(), x + 90 * k, yy_, s, a * (1 if clear is None else float(ss(clear[2], clear[2] + 120, math.hypot(x + 90 * k - clear[0], yy_ - clear[1])))), 55 * math.cos(w * t + p) + 100, shadow=.25, soft=8)
    return f


def echo(f, n, x, y, s, rot, anchor, cols, e, crop=None):
    """Flat coloured copies of her outline that spread out behind her when the cut lands."""
    c, m = cut(n, crop)
    for k in range(len(cols), 0, -1):
        f = stamp(f, (np.ones_like(c) * cols[k - 1], m), x + 30 * k * e, y, s * (1 + .055 * k * e), 1, rot, anchor, shadow=0, soft=2)
    return f
