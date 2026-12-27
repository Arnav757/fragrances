"""The look of TU KISI RAIL SI: a black river at night. Everything is mixed in linear light (so glows, bokeh and reflections add up the way real light does) and developed like film at the very end."""
import sys
from functools import lru_cache
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H = 1080, 1920
WD = Path([a for a in sys.argv[1:] if Path(a).is_dir()][0]).resolve(); FD = Path.home() / ".local/share/fonts/rail"
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
sm = lambda x: (lambda y: y * y * (3 - 2 * y))(np.clip(x, 0, 1))
lerp = lambda a, b, u: a + (b - a) * u
hexc = lambda h: (np.array([int(h.lstrip('#')[i:i + 2], 16) for i in (4, 2, 0)], np.float32) / 255) ** 2.2             # hex -> linear BGR
black = lambda h=H, w=W: np.zeros((h, w, 3), np.float32)
COLD, FIRE, RED = hexc("d6f3e6"), hexc("ff9a3c"), hexc("e8101c")                                                    # the train, the bonfire, her balloon
lin = lambda im: (im.astype(np.float32) / 255) ** 2.2
lum = lambda x: x[..., 0] * .072 + x[..., 1] * .715 + x[..., 2] * .213
def keys(t, *k):
    """Values that travel between (time, a, b, ...) stops with soft starts and landings."""
    if t <= k[0][0]: return np.array(k[0][1:], np.float32)
    for p, q in zip(k, k[1:]):
        if t < q[0]: u = float(sm((t - p[0]) / (q[0] - p[0]))); return np.array(p[1:], np.float32) * (1 - u) + np.array(q[1:], np.float32) * u
    return np.array(k[-1][1:], np.float32)
# ---------------------------------------------------------------- noise
@lru_cache(maxsize=16)
def _lat(seed, n=256): return np.random.default_rng(seed).uniform(-1, 1, n).astype(np.float32)
def wob(t, f=1.0, seed=0, o=2):
    t = np.asarray(t, np.float32) * f; v = 0.0; a = 1.0
    for k in range(o): x = t * 2 ** k + 31.7 * k + seed * 7.3; i = np.floor(x).astype(np.int64); u = x - i; u = u * u * (3 - 2 * u); L = _lat(seed + k); v = v + a * (L[i % 256] * (1 - u) + L[(i + 1) % 256] * u); a *= .5
    return v
def fbm(w, h, cell, seed=0, o=5, gain=.52):
    q = np.random.default_rng(seed + 1000); v = np.zeros((h, w), np.float32); a = 1.0; s = 0.0
    for k in range(o):
        c = max(2.0, cell / 2 ** k); gh, gw = int(h / c) + 5, int(w / c) + 5; G = cv2.resize(q.normal(0, 1, (gh, gw)).astype(np.float32), (round(gw * c), round(gh * c)), interpolation=cv2.INTER_CUBIC); y, x = int(q.uniform(1, 2.5) * c), int(q.uniform(1, 2.5) * c); v += a * G[y:y + h, x:x + w]; s += a * a; a *= gain
    v /= np.sqrt(s); return np.clip(.5 + v * .28, 0, 1)
# ---------------------------------------------------------------- film frames (display values in, linear light out)
CL = WD / "clips"
@lru_cache(maxsize=24)
def clip(n, i): im = cv2.imread(str(CL / f"{n}/u{int(i):04d}.jpg")); assert im is not None, (n, i); return im
@lru_cache(maxsize=24)
def alpha(n, i): return cv2.imread(str(CL / f"{n}/a{int(i):04d}.png"), 0)
@lru_cache(maxsize=12)
def _flow(n, i):
    a, b = (cv2.cvtColor(clip(n, k), cv2.COLOR_BGR2GRAY) for k in (i, i + 1)); q = max(1, round(a.shape[1] / 588)); a, b = (cv2.resize(x, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA) if q > 1 else x for x in (a, b)); a, b = (cv2.createCLAHE(3.0, (8, 8)).apply(x) for x in (a, b)); d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); f = [cv2.GaussianBlur(d.calc(p, r, None), (0, 0), 1.2) for p, r in ((a, b), (b, a))]; h, w = clip(n, i).shape[:2]; return [cv2.resize(x, (w, h)) * (w / a.shape[1]) for x in f]
def slowmo(n, x):
    """Shot n at a fractional frame: the frame in between is moved into place, not cross-faded."""
    i = int(np.floor(x)); u = float(x - i)
    if u < .04: return clip(n, i)
    if u > .96: return clip(n, i + 1)
    A, B = clip(n, i), clip(n, i + 1); fa, fb = _flow(n, i); h, w = A.shape[:2]; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)); p = cv2.remap(A, X - fa[..., 0] * u, Y - fa[..., 1] * u, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); r = cv2.remap(B, X - fb[..., 0] * (1 - u), Y - fb[..., 1] * (1 - u), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); return np.clip(p * (1 - u) + r * u + .5, 0, 255).astype(np.uint8)
def place(im, cx, cy, s, ox, oy, w=W, h=H, border=cv2.BORDER_CONSTANT, ip=None):
    """Source point (cx, cy), scaled by s, lands on (ox, oy)."""
    M = np.float32([[s, 0, ox - cx * s], [0, s, oy - cy * s]]); return cv2.warpAffine(im, M, (w, h), flags=ip or (cv2.INTER_CUBIC if s > 1.02 else cv2.INTER_AREA if s < .8 else cv2.INTER_LINEAR), borderMode=border)
# ---------------------------------------------------------------- light that leaves the lens: soft glow, bokeh
def glow(o, r=22, a=.10, wide=.05, q=4):
    """What a lens adds round anything bright. o: linear picture; returns the picture with it added."""
    h, w = o.shape[:2]; s = cv2.resize(np.clip(o, 0, 14), (w // q, h // q), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(s, (0, 0), r / q) * a + cv2.GaussianBlur(s, (0, 0), r * 3.6 / q) * wide; return o + cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)
@lru_cache(maxsize=64)
def _disc(r10):
    r = r10 / 10; n = int(np.ceil(r)) + 1; y, x = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32); d = np.hypot(x, y); k = np.clip(r + .5 - d, 0, 1) * (1 + .55 * np.clip(d / max(r, 1), 0, 1) ** 6); return k / k.sum()
def defocus(o, r):
    """Out of focus, with a real aperture: points become discs with a slightly brighter rim."""
    return o if r < .6 else cv2.filter2D(o, -1, _disc(int(round(r * 10))), borderType=cv2.BORDER_CONSTANT)
# ---------------------------------------------------------------- the river
def _waves(seed=3, n=26):
    q = np.random.default_rng(seed); lam = np.geomspace(.16, 5.5, n) * q.uniform(.85, 1.18, n); k = 2 * np.pi / lam; th = q.normal(np.pi / 2, .62, n); return np.float32(np.stack([k * np.cos(th), k * np.sin(th), np.sqrt(9.8 * k) * .55, q.uniform(0, 6.283, n), .055 * lam ** .30 / np.sqrt(n)], 1))
WV = _waves()
def river(up, yw, t, h=None, amp=1.0, cam=1.7, f=1500.0, tint=(.86, .80, .70), rings=(), grain=1.0, seed=0, q=1, dark=None, lift=1.0):
    """Mirror of the picture above the waterline yw, broken by waves that follow perspective. up: linear picture whose row yw-1 touches the water. rings: (x, y, seconds since the drop fell, strength). Returns the water, rows yw..yw+h."""
    h = h or H - yw; w = up.shape[1]; hq, wq = h // q, w // q; y = (np.arange(hq, dtype=np.float32) * q + q * .5 + .8)[:, None]; x = (np.arange(wq, dtype=np.float32) * q + q * .5)[None]; Z = cam * f / y; X = (x - w / 2) * Z / f; sx = np.zeros((hq, wq), np.float32); sz = np.zeros((hq, wq), np.float32)
    px = Z / f; pz = Z * Z / (cam * f)                                                                                 # metres per pixel, sideways and away
    for kx, kz, om, ph, a in WV:
        fade = np.exp(-(kx * px * 1.1) ** 2 - (kz * pz * .8) ** 2)                                                    # waves finer than a pixel blur out instead of flickering
        if fade.max() < .01: continue
        c = np.cos(kx * X + kz * Z - om * t + ph) * a * fade; sx += c * kx * .10; sz += c * kz * .10
    r = np.random.default_rng(int(t * 30) * 7 + seed + 11); lost = np.clip(1 - np.exp(-pz * 2.2), 0, 1); acc = np.zeros((hq, wq, 3), np.float32); S = 5
    for (rx, ry, age, st) in rings:
        d = np.hypot(x - rx, (y + yw - ry) * 3.1); c = 175.0 * age + 6; e = np.exp(-((d - c) / (26 + 60 * age)) ** 2) * st * np.exp(-age * 1.1); g = np.sin((d - c) / (9 + 6 * age)) * e; sz += g * .5 * np.sign(y + yw - ry + .01); sx += g * .5 * (x - rx) / (d + 30)
    for k in range(S):
        u = (k + .5) / S - .5; jz = u * 2 + r.uniform(-.5, .5, (hq, wq)).astype(np.float32) * .55 * grain; dy = (sz * 1.0 + jz * (.010 + .030 * lost)) * 2 * f * amp * .5; dx = sx * f * amp * (.10 + .9 * y / f) * 2; my = yw - 1 - np.abs(y + dy * np.minimum(1, y / 60 + .12)); mx = np.abs(x + dx + jz * 1.5); mx = w - 1 - np.abs(w - 1 - mx)                      # past the edge of the picture the water mirrors what is there, not a hole
        acc += cv2.remap(up, np.broadcast_to(mx, (hq, wq)).astype(np.float32), np.broadcast_to(my, (hq, wq)).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    acc /= S; fr = (.95 - .42 * np.clip(y / 900, 0, 1)) * lift; acc *= fr[..., None] * np.float32(tint); acc = acc if q == 1 else cv2.resize(acc, (w, h), interpolation=cv2.INTER_LINEAR); return acc
# ---------------------------------------------------------------- the last step: developing
@lru_cache(maxsize=1)
def _grain():
    r = np.random.default_rng(5); o = []
    for k in range(4): n = cv2.GaussianBlur(r.normal(0, 1, (H + 120, W + 120)).astype(np.float32), (0, 0), .85); n += .55 * cv2.GaussianBlur(r.normal(0, 1, (H + 120, W + 120)).astype(np.float32), (0, 0), 1.9) * 2.0; o.append(n / n.std())
    return o
def aces(x): return np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1)
VIG = np.clip(1.10 - .50 * (((XX - W / 2) / (W * .80)) ** 2 + ((YY - H * .46) / (H * .64)) ** 2), 0, 1)[..., None]
def develop(o, i, ex=1.0, g=1.0, vig=1.0, toe=.004):
    """Linear light -> film: exposure, highlight roll-off, a little blue left in the blacks, grain that lives in the mid greys."""
    o = aces(np.clip(o * ex * (1 - vig + vig * VIG), 0, None)) ** (1 / 2.2); o = np.clip(o - toe, 0, None); r = np.random.default_rng(700 + i); n = _grain()[int(r.integers(4))]; y, x = r.integers(0, 120, 2); n = n[y:y + H, x:x + W]; l = lum(o); a = g * (.010 + .055 * np.sqrt(np.clip(l, 0, 1)) * (1 - .6 * l)); return np.clip(o + (n * a)[..., None], 0, 1)
# ---------------------------------------------------------------- type
@lru_cache(maxsize=64)
def font(name, px, wght=None):
    f = ImageFont.truetype(str(FD / name), px, layout_engine=ImageFont.Layout.RAQM)
    if wght: f.set_variation_by_axes([wght])
    return f
@lru_cache(maxsize=256)
def text(s, px, name="CourierPrime-Regular.ttf", wght=None, pad=24):
    """Mask of a line of text, its anchor being the left end of the baseline at (pad, asc + pad)."""
    f = font(name, px, wght); a, d = f.getmetrics(); im = Image.new("L", (int(f.getlength(s)) + 2 * pad, a + d + 2 * pad)); ImageDraw.Draw(im).text((pad, pad + a), s, 255, f, anchor="ls"); return np.asarray(im).astype(np.float32) / 255, (pad, pad + a), f.getlength(s)
def ink(o, m, x, y, col, a=1.0):
    """Lay a small mask on the canvas at a whole or half pixel, (x, y) its top left corner."""
    h, w = m.shape; x0, y0 = int(np.floor(x)), int(np.floor(y)); fx, fy = x - x0, y - y0
    if fx > .02 or fy > .02: m = cv2.warpAffine(m, np.float32([[1, 0, fx], [0, 1, fy]]), (w, h))
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, o.shape[1]), min(y0 + h, o.shape[0])
    if X1 <= X0 or Y1 <= Y0: return o
    k = (m[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * a)[..., None]; o[Y0:Y1, X0:X1] = o[Y0:Y1, X0:X1] * (1 - k) + k * col; return o
