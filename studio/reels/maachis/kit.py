"""Shared tools for TU BATA: type, one flame, and the light it throws on real film frames."""
import sys
from functools import lru_cache
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "fine_film"), str(Path(__file__).resolve().parent)]
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import base as F
from base import W, H, WD, clip, alpha, mark, cam, F32, A32, lum, ease, out, inn, clamp, spring, lerp, jolt
import cues as C
FD = Path.home() / ".local/share/fonts/maachis"; SIM = WD.parent / "maachis/sim"
hexc = lambda h: np.array([int(h.lstrip('#')[i:i + 2], 16) for i in (4, 2, 0)], np.float32) / 255              # BGR
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
sm = lambda x: (lambda y: y * y * (3 - 2 * y))(np.clip(x, 0, 1))
black = lambda: np.zeros((H, W, 3), np.float32)

# ---------------------------------------------------------------- noise that only depends on time and place
@lru_cache(maxsize=8)
def _lat(seed, n=256): return np.random.default_rng(seed).uniform(-1, 1, n).astype(np.float32)
def wob(t, f=1.0, seed=0, o=2):
    """Smooth 1D noise, about -1..1; t may be an array."""
    t = np.asarray(t, np.float32) * f; v = 0.0; a = 1.0
    for k in range(o): x = t * 2 ** k + 31.7 * k + seed * 7.3; i = np.floor(x).astype(np.int64); u = x - i; u = u * u * (3 - 2 * u); L = _lat(seed + k); v = v + a * (L[i % 256] * (1 - u) + L[(i + 1) % 256] * u); a *= .5
    return v
@lru_cache(maxsize=24)
def fbm(w, h, cell, seed=0, o=5, gain=.52):
    """Cloud noise, 0..1, the biggest blobs being `cell` pixels wide."""
    r = np.random.default_rng(seed); v = np.zeros((h, w), np.float32); a = 1.0; s = 0.0
    for k in range(o):
        c = max(2.0, cell / 2 ** k); g = r.normal(0, 1, (int(h / c) + 4, int(w / c) + 4)).astype(np.float32); M = np.float32([[c, 0, -c * r.uniform(.5, 1.5)], [0, c, -c * r.uniform(.5, 1.5)]]); v += a * cv2.warpAffine(g, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); s += a * a; a *= gain
    v /= np.sqrt(s); return np.clip(.5 + v * .28, 0, 1)

# ---------------------------------------------------------------- type
FACES = dict(cap="rakkas.ttf", it="tiro-i.ttf", ro="tiro.ttf")
@lru_cache(maxsize=400)
def word(text, h, face="cap", sq=1.0, track=0.0):
    """Tight mask of a word whose capitals are h pixels tall; rows are kept so that baselines stay comparable."""
    f = lambda s: ImageFont.truetype(str(FD / FACES[face]), s); b = f(400).getbbox("H"); z = f(max(8, round(400 * h / (b[3] - b[1])))); asc, desc = z.getmetrics(); pad = round(.3 * h) + 20; x = float(pad); pos = []
    if track:
        for c in text: pos.append((x, c)); x += z.getlength(c) + track * h
    else: pos = [(x, text)]; x += z.getlength(text)
    im = Image.new("L", (int(x + pad), asc + desc + 40)); d = ImageDraw.Draw(im)
    for px, c in pos: d.text((px, 20), c, 255, z)
    m = np.asarray(im); xs = np.where(m.max(0) > 8)[0]; m = m[:, xs[0]:xs[-1] + 1]; base = 20 + asc; low = any(c in "gjpqyQJ" for c in text); top = base - round(h * (1.42 if face != "cap" or text != text.upper() else 1.06)); m = m[max(0, top):base + round(h * (.42 if low else .06))]
    if sq != 1: m = cv2.resize(m, (max(1, round(m.shape[1] * sq)), m.shape[0]), interpolation=cv2.INTER_AREA)
    return m
def fit(text, w, face="cap", h0=300, **k): r = word(text, h0, face, **k); return word(text, round(h0 * w / r.shape[1]), face, **k)
def stamp(o, m, x, y, col, a=1.0, s=1.0, rot=0.0, blur=0.0, sx=1.0, glow=0.0, anchor=(0, 0), mul=None, r=26):
    """Lay a mask on the canvas, (x, y) being its anchor point (0..1 of its size). col may be a canvas-sized picture; mul: canvas-sized mask that hides parts."""
    if a <= .003: return o
    h, w = m.shape[:2]; M = cv2.getRotationMatrix2D((0, 0), rot, s); M[:, 0] *= sx; M[:, 2] = np.array([x, y]) - M[:, :2] @ np.array([w * anchor[0], h * anchor[1]])
    c = np.array([[0, 0], [w, 0], [0, h], [w, h]]) @ M[:, :2].T + M[:, 2]; p = 4 + 3 * blur + (3 * r if glow else 0); x0, y0 = np.floor(c.min(0) - p).astype(int); x1, y1 = np.ceil(c.max(0) + p).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0: return o
    M[:, 2] -= (x0, y0); q = m if s * min(1, sx) > .5 else cv2.blur(m, (int(1 / s) | 1,) * 2); k = cv2.warpAffine(q, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR).astype(np.float32) / 255
    if blur > .3: k = cv2.GaussianBlur(k, (0, 0), blur)
    if mul is not None: k = k * mul[y0:y1, x0:x1]
    R = o[y0:y1, x0:x1]; col = col[y0:y1, x0:x1] if getattr(col, "ndim", 1) == 3 else col
    if glow: R += cv2.GaussianBlur(k, (0, 0), r)[..., None] * col * glow * a
    k = (k * a)[..., None]; R *= 1 - k; R += k * col; return o
def lay(m, x, y, s=1.0, rot=0.0, anchor=(0, 0), sx=1.0):
    """The same placement, as a canvas-sized float mask."""
    h, w = m.shape[:2]; M = cv2.getRotationMatrix2D((0, 0), rot, s); M[:, 0] *= sx; M[:, 2] = np.array([x, y]) - M[:, :2] @ np.array([w * anchor[0], h * anchor[1]]); q = m if s * min(1, sx) > .5 else cv2.blur(m, (int(1 / s) | 1,) * 2); return cv2.warpAffine(q, M, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255

def say(o, s, h, x, y, col, face="it", a=1.0, on=1.0, align=0.0, glow=0.0, rise=14, **k):
    """A small line set on its baseline. on: seconds since it was spoken; align: 0 left, .5 centre, 1 right."""
    if on <= 0: return o
    q = ease(on / .16); m = word(s, h, face, **k); return stamp(o, m, x, y + rise * (1 - q), col, a * q, anchor=(align, h * (1.42 if face != "cap" or s != s.upper() else 1.06) / m.shape[0]), glow=glow, blur=5 * (1 - q))
# ---------------------------------------------------------------- the flame
# edge, body, core, base glow; and the colour it throws on people
FL = dict(amber=("ff5a0a", "ffb545", "fff1c9", "3a6bff", "ff9a4a"), red=("b80800", "ff3a18", "ffc79a", "6a1020", "ff2a16"), green=("0a7a2a", "6fe04a", "f0ffd0", "1f6bff", "7dff5a"), blue=("1230d8", "3f8dff", "e4f4ff", "7a3cff", "3f86ff"), gold=("ff8a1e", "ffd98a", "fffaf0", "4a78ff", "ffd9a0"), violet=("6a1ad8", "d06aff", "fff0ff", "2c4bff", "c070ff"))
def hue(name, name2=None, k=0.0):
    a = [hexc(c) for c in FL[name]]; return a if not name2 or k <= 0 else [lerp(p, hexc(q), k) for p, q in zip(a, FL[name2])]
def flame(t, h, w=None, lean=0.0, gust=0.0, cols="amber", seed=0, ss=2):
    """One flame as (picture, light): premultiplied BGR on a buffer whose bottom centre is the wick. h, w in pixels; lean: sideways push at the tip in pixels."""
    w = w or h * .30; cols = hue(cols) if isinstance(cols, str) else cols; edge, body, core, base, _ = cols; bw, bh = int(max(w * 3.4, abs(lean) * 2.4 + w * 3)), int(h * 1.38); y, x = np.mgrid[0:bh * ss, 0:bw * ss].astype(np.float32); x = (x + .5) / ss - bw / 2; y = bh - (y + .5) / ss - h * .06; v = y / h
    vc = np.clip(v, 0, 1.3); T = t - vc * .16                                                                     # what happens at the wick arrives at the tip later
    cx = (wob(T, 1.7, seed) * .10 + wob(T, 5.1, seed + 3) * .035 * (1 + 3 * gust)) * w * 2.2 * vc ** 1.5 + lean * vc ** 1.35 + wob(t * 7 - vc * 1.7, 1, seed + 5) * w * (.05 + .30 * gust) * vc
    tip = 1 + .07 * float(wob(t, 3.1, seed + 9)) + .05 * float(wob(t, 9.0, seed + 11)) * (1 + 2 * gust); u = np.clip(v / tip, 0, 1); prof = (u + .012) ** .46 * (1 - u) ** .82 * 1.98 * (1 - .10 * np.sin(u * 7 - t * 6) * u); hw = np.maximum(w * .5 * prof, .2); d = np.abs(x - cx) / hw; in_ = sm(v / .02) * (v < tip)
    soft = np.clip(9 / hw, .03, .9); env = np.clip((1.16 - d) / (soft + .34), 0, 1) * in_; env = env * env * (3 - 2 * env); bod = np.clip((1.0 - d) / (soft + .22), 0, 1) * in_; bod = bod * bod * (3 - 2 * bod)
    low = sm((v - .02) / .26); hot = np.exp(-(d / .62) ** 2) * sm((v - .12) / .22) * sm((tip - v) / .46)              # see-through round the wick, hottest a little higher
    blue = np.exp(-((d - .72) / .34) ** 2) * sm(v / .035) * (1 - sm((v - .10) / .24)); a = env * (.28 + .72 * low); pic = edge * (a * .85)[..., None]; pic = pic * (1 - (bod * low)[..., None]) + (body * 1.05) * (bod * low)[..., None]; pic = pic * (1 - (hot * .92)[..., None]) + core * 1.35 * (hot * .92)[..., None]; pic += base * (blue * env * .75)[..., None]
    pic = cv2.resize(pic, (bw, bh), interpolation=cv2.INTER_AREA); a = cv2.resize(np.clip(a * 1.1, 0, 1), (bw, bh), interpolation=cv2.INTER_AREA); return pic, a, (bw / 2, bh - h * .06)
def lum_of(t, seed=0, gust=0.0): return 1 + .10 * float(wob(t, 3.1, seed + 9)) + .07 * float(wob(t, 8.0, seed + 12)) * (1 + 2.5 * gust)          # how bright it burns right now
def add(o, im, x, y, a=1.0, al=None, anchor=(0, 0)):
    """Add a small picture of light onto the canvas; al: how much of what lies behind it is covered."""
    h, w = im.shape[:2]; x0, y0 = int(round(x - anchor[0])), int(round(y - anchor[1])); X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if X1 <= X0 or Y1 <= Y0: return o
    s = np.s_[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; R = o[Y0:Y1, X0:X1]
    if al is not None: R *= 1 - (al[s] * a * .85)[..., None]
    R += im[s] * a; return o
def halo(o, x, y, r, col, a=1.0):
    """The glow in the air round a flame."""
    x0, x1, y0, y1 = int(max(0, x - 4 * r)), int(min(W, x + 4 * r)), int(max(0, y - 4 * r)), int(min(H, y + 4 * r))
    if x1 <= x0 or y1 <= y0: return o
    d = np.hypot(XX[y0:y1, x0:x1] - x, YY[y0:y1, x0:x1] - y) / r; o[y0:y1, x0:x1] += (np.exp(-d * 1.9) * sm((4 - d) / 1.4) * a)[..., None] * col; return o

# ---------------------------------------------------------------- film frames, and light moving over them
@lru_cache(maxsize=24)
def _dep(n, i): f = WD / f"clips/{n}/d{i:04d}.png"; return cv2.imread(str(f), -1).astype(np.float32) / 65535 if f.exists() else None
@lru_cache(maxsize=32)
def _have(n): return np.array(sorted(int(p.stem[1:]) for p in (WD / f"clips/{n}").glob("d*.png")))
def dep(n, i):
    """Depth of a frame; maps are a few frames apart, the ones in between are blended."""
    D = _have(n)
    if not len(D): raise FileNotFoundError(f"no depth for {n}")
    k = int(np.clip(np.searchsorted(D, i, side="right") - 1, 0, len(D) - 1)); a, b = int(D[k]), int(D[min(k + 1, len(D) - 1)]); u = 0 if b == a else clamp((i - a) / (b - a)); return _dep(n, a) if u < .02 else _dep(n, b) if u > .98 else _dep(n, a) * (1 - u) + _dep(n, b) * u
def shot(n, i, cx, cy, s, ox, oy, w=W, h=H, rot=0.0, flip=False):
    """Film frame, cut-out and depth: source point (cx, cy) lands on (ox, oy)."""
    im = clip(n, i); z = dep(n, i); k = im.shape[1] / z.shape[1]; g = lambda q, cc=1.0: cam(q, cx / cc, cy / cc, s * cc, w, h, ox, oy, rot, flip); return clean(F32(g(im))), g(alpha(n, i)).astype(np.float32) / 255, g(z, k)
def cut(n, i, cx, cy, s, ox, oy, w=W, h=H, rot=0.0, flip=False):
    """The same without depth: frame and cut-out."""
    im = clip(n, i); g = lambda q: cam(q, cx, cy, s, w, h, ox, oy, rot, flip); return clean(F32(g(im))), g(alpha(n, i)).astype(np.float32) / 255
def clean(x, k=.2, s=3.2):
    """Smooth the deepest shadows, so lifting them shows no blocks."""
    l = cv2.GaussianBlur(lum(x), (0, 0), 3); m = np.clip(1 - l / k, 0, 1)[..., None]; return x * (1 - m) + cv2.GaussianBlur(x, (0, 0), s) * m
def _mm(z):
    """Slopes that ignore the jump where one thing ends and another begins (that jump is what draws ugly outlines)."""
    f = np.zeros_like(z); f[:, :-1] = z[:, 1:] - z[:, :-1]; g = np.zeros_like(z); g[:, 1:] = f[:, :-1]; x = np.where(np.abs(f) < np.abs(g), f, g); f = np.zeros_like(z); f[:-1] = z[1:] - z[:-1]; g = np.zeros_like(z); g[1:] = f[:-1]; return x, np.where(np.abs(f) < np.abs(g), f, g)
def light(im, z, lamps, amb=.02, flat=.55, relief=1300.0, bump=.16, sat=.8, cast=.6, shape=.72, rim=.35, q=.5, turn=1.0, pen=1.0, smooth=0.0):
    """Relight a film frame. lamps: (x, y, height above the depth plane in pixels, BGR colour, power, reach). Shapes come from the depth map, skin detail stays in the picture, shadows from marching through the depth."""
    h, w = im.shape[:2]; l = lum(im); lq = cv2.resize(l, None, fx=q, fy=q, interpolation=cv2.INTER_AREA); zr = cv2.resize(z, (lq.shape[1], lq.shape[0]), interpolation=cv2.INTER_AREA) * relief; zq = cv2.GaussianBlur(zr, (0, 0), 1.2); zs = cv2.GaussianBlur(zr, (0, 0), smooth) if smooth else zq      # smooth: rounder shapes, so that a step in the depth map does not turn into a crack
    ex = np.clip(cv2.GaussianBlur(lq, (0, 0), 30), .02, 1); g = np.clip(.20 / ex, .3, 5) ** flat                      # take part of the old lighting out
    hp = (cv2.GaussianBlur(lq, (0, 0), 1.0) - cv2.GaussianBlur(lq, (0, 0), 5)) * g * bump * 60; mx, my = _mm(zs); mx, my = cv2.GaussianBlur(mx, (0, 0), 1.6), cv2.GaussianBlur(my, (0, 0), 1.6); sx, sy = cv2.Sobel(zs, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(zs, cv2.CV_32F, 0, 1, ksize=3) / 8
    gx = (mx * (1 - rim) + np.tanh(sx / 3) * 3 * rim + cv2.Sobel(hp, cv2.CV_32F, 1, 0, ksize=3) / 8) * q * 2; gy = (my * (1 - rim) + np.tanh(sy / 3) * 3 * rim + cv2.Sobel(hp, cv2.CV_32F, 0, 1, ksize=3) / 8) * q * 2; nz = 1 / np.sqrt(1 + gx * gx + gy * gy); nx, ny = -gx * nz, -gy * nz
    yy, xx = np.mgrid[0:lq.shape[0], 0:lq.shape[1]].astype(np.float32); xx, yy = xx / q, yy / q; E = np.zeros((*lq.shape, 3), np.float32)
    for x, y, lz, col, p, reach in lamps:
        dx, dy, dz = x - xx, y - yy, lz - zq; r = np.sqrt(dx * dx + dy * dy + dz * dz) + 1; nl = np.clip(((nx * dx + ny * dy + nz * dz) / r + .22) / 1.22, 0, 1); nl = lerp(.62 * sm((nx * dx + ny * dy + nz * dz) / r * 1.5 + .9), nl * 1.25, shape) if turn > 0 else .62; e = nl / (1 + (r / reach) ** 2) * p
        if cast:                                                                                                      # shadows: does anything stand between here and the flame?
            oc = np.zeros_like(lq)
            for k in (.04, .08, .13, .19, .26, .34, .44, .56): zz = cv2.remap(zq, (xx + dx * k) * q, (yy + dy * k) * q, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); oc = np.maximum(oc, (zz - (zq + dz * k) - 14 * pen) / ((26 + 110 * k) * pen))
            e = e * (1 - cast * cv2.GaussianBlur(np.clip(oc, 0, 1), (0, 0), 4.5 * pen))
        E += e[..., None] * col
    G = cv2.resize(E, (w, h), interpolation=cv2.INTER_LINEAR); g = cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)[..., None]; c = im * g; m = lum(c)[..., None]; c = m + (c - m) * sat; return c * (G + amb)
def plane(z, x, y, relief, r=26): return float(np.median(z[int(y) - r:int(y) + r, int(x) - r:int(x) + r])) * relief                 # how near the thing at (x, y) is, on the lamp's scale
def edges(oy, s, hs, top=70, bottom=150, cy=0.0):
    """Fade of the film frame's own top and bottom edge: oy is where source row cy lands, hs the source height."""
    y0, y1 = oy - cy * s, oy + (hs - cy) * s; return (sm((YY[:, 0] - y0) / top) * sm((y1 - YY[:, 0]) / bottom))[:, None, None]
@lru_cache(maxsize=1)
def _gap(): import json; d = {int(k): v for k, v in json.loads((WD / "clips/faces/gap.json").read_text()).items()}; k = np.array(sorted(d)); v = np.array([d[j] for j in k], float); return k, np.stack([cv2.GaussianBlur(v[:, j:j + 1], (0, 0), 2.2)[:, 0] for j in range(4)], 1)
def gap(i):
    """Between the two noses in the shot `faces`: (x of his nose, y, x of the old man's nose, y)."""
    k, v = _gap(); return [float(np.interp(i, k, v[:, j])) for j in range(4)]
def soft(x, k=.62): return np.where(x > k, k + (1 - k) * np.tanh((x - k) / (1 - k)), x)                           # highlights roll off
def ramp(l, *stops):
    """Luminance -> colour through hex stops, dark to light; a stop may be (position, hex)."""
    n = len(stops); p = [s[0] if isinstance(s, tuple) else i / (n - 1) for i, s in enumerate(stops)]; c = np.array([hexc(s[1] if isinstance(s, tuple) else s) for s in stops]); t = np.linspace(0, 1, 1024); T = np.stack([np.interp(t, p, c[:, j]) for j in range(3)], 1).astype(np.float32); return T[(np.clip(l, 0, 1) * 1023).astype(np.int32)]
def rays(m, x, y, n=5, k=.9, q=.25):
    """Light pouring out of a mask, away from (x, y)."""
    s = cv2.resize(m, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
    for j in range(1, n + 1): s = .5 * (s + cv2.warpAffine(s, cv2.getRotationMatrix2D((x * q, y * q), 0, 1 + k / 2 ** (j - 1)), s.shape[1::-1], flags=cv2.INTER_LINEAR))
    return cv2.resize(s, m.shape[1::-1], interpolation=cv2.INTER_LINEAR)
def finish(o, i, bloom=.34, grain=.8, th=.6, s=30, col=(.62, .82, 1.4), fade=1.0): return np.clip(F.grain(np.clip(F.bloom(o, bloom, th, s, col), 0, None), i, grain) * fade, 0, 1)
