"""Shared tools for 7TH STONE: drawing, engraved silver type, jewel words, light."""
import functools, json, math, os
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
STUDIO = str(Path(__file__).resolve().parents[2]) + '/'
D = '/home/user/fragrances/studio/work/feroza/'
FONTS = os.path.expanduser('~/.local/share/fonts/')
MARC = FONTS + 'feroza/Marcellus-Regular.ttf'
TURQ = np.array([.71, .73, .05], np.float32)             # BGR of the stone

# the beat: the song starts at 0:07 together with the reel, the chant lands on the drop
DROP = 16.36
BAR = 3.008
HALF = BAR / 8
T = dict(hero=1.0, wrist=2.3667, copy=3.75, bad=7.0, veins=10.9, burst=13.75, drop=DROP, strip=DROP + BAR, shades=DROP + 2 * BAR,
         crowd=DROP + 3 * BAR, ring=28.41, end=31.58, dur=34.95)
VO = [('l1', 0, 9, .20), ('l2', 0, 9, 3.95), ('l3', 0, 9, 7.15), ('l4', 0, 1.0, 11.0), ('l4', 1.06, 9, 12.86), ('l5', 0, 9, 15.10)]


def ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def out(a, b, x, p=3):
    """Fast at first, then settling."""
    return 1 - (1 - np.clip((x - a) / (b - a), 0, 1)) ** p


def inn(a, b, x, p=3):
    return np.clip((x - a) / (b - a), 0, 1) ** p


def back(a, b, x, k=1.7):
    u = np.clip((x - a) / (b - a), 0, 1) - 1
    return 1 + (k + 1) * u ** 3 + k * u ** 2


@functools.lru_cache(40)
def raw(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    assert im is not None, path
    return im


def img(name):
    return raw(name if name[0] == '/' else D + 'img/' + name + '.png')


@functools.lru_cache(8)
def shot(name, i, size=(W, H)):
    """One 3D frame, brought to full size: colour (0-1) and alpha."""
    a = cv2.imread(D + f'r3d/{name}/f{i:04d}.png', cv2.IMREAD_UNCHANGED)
    assert a is not None, (name, i)
    a = cv2.resize(a.astype(np.float32) / np.iinfo(a.dtype).max, size, interpolation=cv2.INTER_CUBIC)
    c = a[..., :3]
    c = np.clip(c + .35 * (c - cv2.GaussianBlur(c, (0, 0), 1.6)), 0, 1)
    return c, (np.clip(a[..., 3], 0, 1) if a.shape[2] == 4 else None)


@functools.lru_cache(16)
def notes(name):
    return {int(k): v for k, v in json.load(open(D + f'r3d/{name}/notes.json')).items()}


def warp(src, M, size=(W, H), border=None, flags=cv2.INTER_LINEAR):
    """Affine placement that stays clean when the picture shrinks."""
    s = math.sqrt(abs(M[0][0] * M[1][1] - M[0][1] * M[1][0]))
    M = np.array(M, np.float64)
    while s < .55 and min(src.shape[:2]) > 8:
        src = cv2.resize(src, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        M[:, :2] *= 2
        s *= 2
    if border is None:
        return cv2.warpAffine(src, M, size, flags=flags, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return cv2.warpAffine(src, M, size, flags=flags, borderMode=border)


def pose(ax, ay, x, y, s, rot=0.0):
    """Matrix that puts picture point (ax, ay) at screen point (x, y)."""
    a = math.radians(rot)
    c, n = s * math.cos(a), s * math.sin(a)
    return np.array([[c, -n, x - c * ax + n * ay], [n, c, y - n * ax - c * ay]], np.float64)


def over(dst, src, a):
    a = a[..., None] if a.ndim == 2 else a
    return dst * (1 - a) + src * a


def grey(im):
    """Silver: soft black and white with deep blacks."""
    g = im[..., 0] * .10 + im[..., 1] * .56 + im[..., 2] * .34
    g = np.clip((g - .03) / .95, 0, 1)
    g = .45 * g + .55 * g * g * (3 - 2 * g)
    return np.stack([g * 1.0, g * .985, g * .965], -1)


def blob(x, y, r, size=(W, H), p=2.0):
    yy, xx = np.ogrid[0:size[1], 0:size[0]]
    return np.exp(-(((xx - x) ** 2 + (yy - y) ** 2) / (r * r)) ** (p / 2)).astype(np.float32)


def ellipse(cx, cy, a, b, ang, size, soft=2.0):
    m = np.zeros((size[1], size[0]), np.uint8)
    cv2.ellipse(m, ((float(cx), float(cy)), (2 * float(a), 2 * float(b)), float(ang)), 255, -1, cv2.LINE_AA)
    m = m.astype(np.float32) / 255
    return cv2.GaussianBlur(m, (0, 0), soft) if soft else m


# ------------------------------------------------------------------ type
@functools.lru_cache(200)
def mask(txt, size, track=0, font=MARC, axes=None):
    f = ImageFont.truetype(font, size)
    if axes:
        f.set_variation_by_axes(list(axes))
    wd = sum(f.getlength(c) + track for c in txt) - track
    asc, desc = f.getmetrics()
    m = Image.new('L', (int(wd) + 40, asc + desc + 40), 0)
    d = ImageDraw.Draw(m)
    x = 20.0
    for i, c in enumerate(txt):
        d.text((x, 20 + asc), c, font=f, fill=255, anchor='ls')
        nx = f.getlength(txt[i:i + 2]) - f.getlength(txt[i + 1:i + 2]) if i + 1 < len(txt) else 0
        x += nx + track
    return np.asarray(m, np.float32) / 255


@functools.lru_cache(100)
def silver(txt, size, track=0, font=MARC, axes=None):
    """Letters cut in silver: bright above, darker below, a fine bevel. Returns colour, alpha."""
    m = mask(txt, size, track, font, axes)
    h, w = m.shape
    y = np.linspace(0, 1, h)[:, None]
    g = np.interp(y, [0, .30, .52, .60, .85, 1], [1, .99, .86, .74, .93, .95]).astype(np.float32) * np.ones((1, w), np.float32)
    k = max(1, size // 70)
    hi = np.clip(m - np.roll(np.roll(m, k, 0), k, 1), 0, 1)
    lo = np.clip(m - np.roll(np.roll(m, -k, 0), -k, 1), 0, 1)
    g = np.clip(g + .35 * hi - .42 * lo, 0, 1)
    return np.stack([g, g * .985, g * .965], -1), m


def stamp(dst, piece, x, y, s=1.0, a=1.0, rot=0.0, anchor=(.5, .5), wipe=None, shadow=.55, soft=16, glint=None):
    """Put a (colour, alpha) piece on the picture. wipe 0-1: light passes over it from the left."""
    c, m = piece
    h, w = m.shape[:2]
    if a <= 0 or s <= 0:
        return dst
    if wipe is not None:
        e = lerp(-.25, 1.0, wipe)
        u = np.linspace(0, 1, w)[None]
        m = m * np.clip((e + .25 - u) / .25, 0, 1).astype(np.float32)
        lit = np.exp(-((u - e - .10) / .07) ** 2).astype(np.float32) * (1 - wipe) ** .5
        c = np.clip(c + lit[..., None] * .9, 0, 1.6)
    if glint is not None:
        u = np.linspace(0, 1, w)[None] + np.linspace(-.12, .12, h)[:, None]
        c = c + (np.exp(-((u - glint) / .045) ** 2) * .85)[..., None].astype(np.float32)
    M = pose(anchor[0] * w, anchor[1] * h, x, y, s, rot)
    # only the part of the frame it touches
    q = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], np.float64) @ M.T
    pad = int(soft * 3 + 4)
    x0, y0 = max(0, int(q[:, 0].min()) - pad), max(0, int(q[:, 1].min()) - pad)
    x1, y1 = min(W, int(q[:, 0].max()) + pad), min(H, int(q[:, 1].max()) + pad)
    if x1 <= x0 or y1 <= y0:
        return dst
    M[:, 2] -= (x0, y0)
    mm = np.clip(warp(m, M, (x1 - x0, y1 - y0)), 0, 1) * a
    cc = warp(c, M, (x1 - x0, y1 - y0), border=cv2.BORDER_REPLICATE)
    r = dst[y0:y1, x0:x1]
    if shadow:
        sh = np.clip(cv2.GaussianBlur(mm, (0, 0), soft) * 1.7, 0, 1) * shadow
        r = r * (1 - sh)[..., None]
    dst[y0:y1, x0:x1] = over(r, cc, mm)
    return dst


@functools.lru_cache(30)
def jewel(word, light=2):
    """A word from the 3D render: turquoise set in silver. Trimmed; returns colour, alpha."""
    i = ['Hud Hud', 'Dabangg', 'Man', 'Balwan', 'Laage', 'Chattan', 'Rahe', 'Maidan', 'mein Aage', '61'].index(word)
    a = cv2.imread(D + f'r3d/letters/f{i * 6 + light:04d}.png', cv2.IMREAD_UNCHANGED)
    a = a.astype(np.float32) / np.iinfo(a.dtype).max
    q = a if light == 2 else cv2.imread(D + f'r3d/letters/f{i * 6 + 2:04d}.png', cv2.IMREAD_UNCHANGED)
    m = q[..., 3].astype(np.float32) / (1 if light == 2 else np.iinfo(q.dtype).max)     # one cut for all lights of a word, or it shivers
    ys, xs = np.where(m > .05)
    y0, y1, x0, x1 = max(0, ys.min() - 6), ys.max() + 7, max(0, xs.min() - 6), xs.max() + 7
    a = a[y0:y1, x0:x1]
    a = cv2.resize(a, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
    c, m = a[..., :3], np.clip(a[..., 3], 0, 1)
    c = np.clip(c + .5 * (c - cv2.GaussianBlur(c, (0, 0), 1.8)), 0, 1)
    return c, m


# ------------------------------------------------------------------ light and finish
def star(dst, x, y, r, a, col=(1, 1, 1), rot=0.0):
    """A glint: four thin rays and a soft heart."""
    if a <= 0:
        return dst
    R = int(r * 1.2)
    x0, y0, x1, y1 = max(0, int(x) - R), max(0, int(y) - R), min(W, int(x) + R), min(H, int(y) + R)
    if x1 <= x0 or y1 <= y0:
        return dst
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xx - x, yy - y
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    u, v = np.abs(dx * c + dy * s), np.abs(-dx * s + dy * c)
    f = np.exp(-u / (r * .30)) * np.exp(-(v / (r * .012 + 1.1)) ** 2) + np.exp(-v / (r * .22)) * np.exp(-(u / (r * .012 + 1.1)) ** 2)
    f += .8 * np.exp(-(dx * dx + dy * dy) / (r * .09) ** 2) + .18 * np.exp(-np.sqrt(dx * dx + dy * dy) / (r * .22))
    f *= np.clip(1 - np.sqrt(dx * dx + dy * dy) / R, 0, 1)
    dst[y0:y1, x0:x1] += (f * a)[..., None] * np.array(col, np.float32)
    return dst


def zoomblur(f, x, y, a, n=6):
    """Blur along the lines that meet in (x, y). Each pass doubles the exposures, so there are no steps."""
    if a <= .002:
        return f
    small = a > .12                                                               # a strong blur has no fine detail left to keep
    if small:
        f = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA); x, y = x / 2, y / 2
    h, w = f.shape[:2]
    for k in range(1, 7 if a > .05 else 6):
        s = 1 + a / 2 ** k
        f = .5 * (f + cv2.warpAffine(f, np.float64([[s, 0, x - s * x], [0, s, y - s * y]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
    return cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC) if small else f


def slide(im, dx, dy, n=9):
    """Motion blur along (dx, dy) pixels."""
    if abs(dx) + abs(dy) < 3:
        return im
    o = np.zeros_like(im)
    for i in range(n):
        u = i / (n - 1) - .5
        o += cv2.warpAffine(im, np.float64([[1, 0, dx * u], [0, 1, dy * u]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
    return o / n


@functools.lru_cache(1)
def _grain():
    r = np.random.default_rng(7)
    g = r.normal(0, 1, (H + 256, W + 256)).astype(np.float32)
    g = .62 * g + .38 * 2.2 * cv2.GaussianBlur(g, (0, 0), 1.1)
    return g


@functools.lru_cache(1)
def _vig():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * .78)) ** 2 + ((yy - H / 2) / (H * .74)) ** 2)
    return (1 - .30 * np.clip(d - .35, 0, 1) ** 1.6)[..., None]


def develop(f, i, grain=.020, bloom=.22, vig=1.0):
    f = np.clip(f, 0, 2.0)
    if bloom:
        q = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        q = np.clip(q - .62, 0, 1.2)
        q = cv2.GaussianBlur(q, (0, 0), 5) * .6 + cv2.GaussianBlur(q, (0, 0), 16) * .6
        f = f + cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR) * bloom * 1.6
    if vig:
        f = f * (1 - vig + vig * _vig())
    f = np.where(f > .82, .82 + .18 * np.tanh((f - .82) / .18 * .9), f)
    r = np.random.default_rng(i)
    ox, oy = r.integers(0, 256, 2)
    g = _grain()[oy:oy + H, ox:ox + W]
    l = f[..., 1]
    f = f + (g * grain * (.45 + 1.1 * np.sqrt(np.clip(l, 0, 1)) * (1.15 - .6 * np.clip(l, 0, 1))))[..., None]
    return np.clip(f, 0, 1)
