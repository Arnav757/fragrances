"""Shared tools for I'M FINE, the film cut: clips, cut-outs, colour, type, light."""
import json, sys
from functools import lru_cache
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); from fine_cues import *
cv2.setNumThreads(1)
W, H = 1080, 1920
WD = Path(sys.argv[1]).resolve(); PH = WD.parent / "ranbir_mix/img"; FD = Path.home() / ".local/share/fonts"
F = {"sans": "fine/inter-tight-normal", "any": "ved/anybody", "anyi": "ved/anybody-i", "arch": "ved/archivo", "fell": "ved/fell", "felli": "ved/fell-i", "ink": "fine/pinyon-script-normal",
     "brush": "fine/yellowtail-normal", "fat": "fine/shrikhand-normal", "neon": "ved/monoton", "chalk": "ved/caveat", "rozha": "ved/rozha", "cond": "fine/league-gothic-normal", "serif": "fine/instrument-serif-italic"}
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (4, 2, 0)], np.float32) / 255                       # BGR
WHITE, ACID, RED, BLUE, AMBER, GREEN, PINK, CREAM, INK = map(rgb, ("f6f2ea", "e9f01a", "ff2a14", "2453ff", "ff9a1f", "2fd86a", "ff5a9d", "fff0d6", "070707"))
LUMA = np.array([.114, .587, .299], np.float32)
clamp = lambda x, a=0.0, b=1.0: min(max(x, a), b)
ease = lambda x: (lambda y: y * y * (3 - 2 * y))(clamp(x))
out = lambda x, n=4: 1 - (1 - clamp(x)) ** n
inn = lambda x, n=3: clamp(x) ** n
def spring(x, f=2.2, d=5.0): return 0.0 if x <= 0 else 1 - np.exp(-d * x) * np.cos(2 * np.pi * f * x)       # overshoots, settles on 1
lerp = lambda a, b, k: a + (b - a) * k


# ------------------------------------------------ clips: 24 fps film frames, i can be a half (slow motion)
@lru_cache(maxsize=36)
def _img(n, tag, i): return cv2.imread(str(WD / f"clips/{n}/{tag}{i:04d}.jpg"))
@lru_cache(maxsize=36)
def _alp(n, i): return cv2.imread(str(WD / f"clips/{n}/a{i:04d}.png"), 0)
@lru_cache(maxsize=32)
def _span(n): k = sorted(int(p.stem[1:]) for p in (WD / f"clips/{n}").glob("u*.jpg")); return k[0], k[-1]
def clip(n, i):
    lo, hi = _span(n); i = clamp(i, lo, hi); j = int(np.floor(i * 2 + .5) / 2)
    if (np.floor(i * 2 + .5) / 2) % 1 and (WD / f"clips/{n}/h{j:04d}.jpg").exists(): return _img(n, "h", j)
    return _img(n, "u", int(clamp(round(i), lo, hi)))
def alpha(n, i): lo, hi = _span(n); return _alp(n, int(clamp(round(i), lo, hi)))
@lru_cache(maxsize=16)
def marks(n): return {int(k): v for k, v in json.loads((WD / f"clips/{n}/lm.json").read_text()).items()}
def mark(n, i, key):
    L = marks(n); ks = [k for k in range(int(i) - 4, int(i) + 5) if k in L]                                     # smoothed over 9 frames
    return np.mean([L[k][key] for k in ks], 0) if ks else np.array(L[min(L, key=lambda k: abs(k - i))][key])


def cam(im, cx, cy, s, w=W, h=H, ox=None, oy=None, rot=0.0, flip=False, border=cv2.BORDER_CONSTANT):
    """Put source point (cx, cy) at output point (ox, oy), s output pixels per source pixel."""
    ox = w / 2 if ox is None else ox; oy = h / 2 if oy is None else oy; M = cv2.getRotationMatrix2D((0, 0), rot, s)
    if flip: M[:, 0] *= -1
    M[:, 2] = np.array([ox, oy]) - M[:, :2] @ np.array([cx, cy])
    q = cv2.INTER_AREA if s < .55 else cv2.INTER_CUBIC if s > 1.05 else cv2.INTER_LINEAR
    if s < .55: k = max(1, int(1 / s / 1.3)); im = cv2.blur(im, (k, k)) if k > 1 else im; q = cv2.INTER_LINEAR
    return cv2.warpAffine(im, M, (int(w), int(h)), flags=q, borderMode=border)
def F32(im): return im.astype(np.float32) / 255
def A32(a): return a.astype(np.float32)[..., None] / 255


# ------------------------------------------------ colour
def curve(g, c=1.25, b=0.0): return np.clip((g - .5) * c + .5 + b, 0, 1)
def lum(x): return x @ LUMA
def bw(x, c=1.2, gain=.7): return np.repeat(curve(lum(x), c)[..., None] * gain, 3, 2)
def tint(x, col, c=1.3, b=.06, g=1.0):
    y = curve(lum(x) ** g, c, b)[..., None]; lo = np.clip(y / .62, 0, 1); hi = np.clip((y - .62) / .5, 0, 1)
    return col * lo * (1 - hi) + (col * .35 + .65) * hi
def duo(x, dark, light, c=1.3, b=.06, g=1.0): y = curve(lum(x) ** g, c, b)[..., None]; return dark * (1 - y) + light * y
def soft(x, k=.66): return np.where(x > k, k + (1 - k) * np.tanh((x - k) / (1 - k)), x)                      # highlights roll off instead of burning out
ROOMWB, SHEDWB = np.array([1.12, 1.0, .95], np.float32), np.array([1.03, 1.0, .99], np.float32)             # the green bathroom, the storyteller's shed
def film(x, gain=1.2, g=1.0, c=1.12, sat=.9, wb=ROOMWB, p=.36):
    x = np.clip(x * wb, 0, None) ** g * gain; l = lum(x)[..., None]; k = sat / (1 + 1.5 * np.maximum(x.max(2, keepdims=True) - x.min(2, keepdims=True) - .26, 0))   # strong colours are held back, so lips and skin stay human
    return np.clip(soft((l + (x - l) * k - p) * c + p), 0, 1).astype(np.float32)
def bloom(im, k=.35, th=.62, s=18, col=(.55, .8, 1.5)):
    sm = cv2.resize(np.maximum(im - th, 0), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    return im + cv2.resize(cv2.GaussianBlur(sm, (0, 0), s / 4), im.shape[1::-1]) * np.array(col, np.float32) * k * 3
def nudge(ch, dx, dy):
    """Shift one channel; the edge pixels stretch instead of wrapping round."""
    h, w = ch.shape; return ch[np.clip(np.arange(h) + dy, 0, h - 1)][:, np.clip(np.arange(w) + dx, 0, w - 1)] if dx or dy else ch
def split(im, d, dy=0):
    d, dy = int(round(d)), int(round(dy)); return np.dstack([nudge(im[..., 0], d, dy), im[..., 1], nudge(im[..., 2], -d, -dy)]) if d or dy else im
def zoomblur(im, k, cx=None, cy=None, n=5):
    """32 samples from 5 warps: each pass blends the picture with a larger copy of itself."""
    h, w = im.shape[:2]; cx = w / 2 if cx is None else cx; cy = h / 2 if cy is None else cy; q = .5 if k > .10 else 1.0
    s = cv2.resize(im, None, fx=q, fy=q, interpolation=cv2.INTER_AREA) if q < 1 else im
    for j in range(1, n + 1): s = .5 * (s + cv2.warpAffine(s, cv2.getRotationMatrix2D((cx * q, cy * q), 0, 1 + k / 2 ** j), s.shape[1::-1], flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT))
    return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR) if q < 1 else s
def feather(h, w, top=0, bottom=0, left=0, right=0):
    m = np.ones((h, w), np.float32); f = lambda n: (lambda x: x * x * (3 - 2 * x))(np.linspace(0, 1, n, dtype=np.float32))
    if top: m[:top] *= f(top)[:, None]
    if bottom: m[-bottom:] *= f(bottom)[::-1, None]
    if left: m[:, :left] *= f(left)[None]
    if right: m[:, -right:] *= f(right)[None, ::-1]
    return m[..., None]
def shake(t, a=1.0): return a * (5 * np.sin(t * 2.1) + 3 * np.sin(t * 5.3 + 1)), a * (4 * np.sin(t * 1.7 + 2) + 3 * np.sin(t * 6.1)), a * .2 * np.sin(t * 1.3 + .5)
def jolt(u, a=30, f=11, d=9): return 0.0 if u < 0 else a * np.exp(-d * u) * np.sin(2 * np.pi * f * u)


# ------------------------------------------------ type
@lru_cache(maxsize=256)
def font(name, size, wd=None, wt=None):
    f = ImageFont.truetype(str(FD / f"{F[name]}.ttf"), int(size))
    if wd is not None: f.set_variation_by_axes([wt, wd] if name == "arch" else [wd, wt])
    return f
@lru_cache(maxsize=220)
def mask(text, fnt, size, x, y, anchor="mm", track=0, w=W, h=H, wd=None, wt=None, stroke=0):
    f = font(fnt, size, wd, wt); im = Image.new("L", (w, h)); d = ImageDraw.Draw(im)
    if track:
        tw = sum(f.getlength(c) + track for c in text) - track; cx = x - tw / 2 if anchor[0] == "m" else x - tw if anchor[0] == "r" else x
        for c in text: d.text((cx, y), c, 255, f, "l" + anchor[1], stroke_width=stroke); cx += f.getlength(c) + track
    else: d.text((x, y), text, 255, f, anchor, stroke_width=stroke)
    return np.asarray(im)
def warpm(m, sx=1.0, sy=1.0, cx=W / 2, cy=H / 2, dx=0.0, dy=0.0, rot=0.0):
    a = np.deg2rad(rot); M = np.float32([[sx * np.cos(a), -sy * np.sin(a), 0], [sx * np.sin(a), sy * np.cos(a), 0]]); M[:, 2] = np.array([cx + dx, cy + dy]) - M[:, :2] @ np.array([cx, cy])
    return cv2.warpAffine(m, M, m.shape[1::-1], flags=cv2.INTER_LINEAR)
def put(c, m, col, a=1.0, glow=0.0, r=16):
    if a <= .003: return c
    k = m.astype(np.float32)[..., None] / 255 if m.ndim == 2 else m
    if glow: c += cv2.GaussianBlur(cv2.resize(k, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), r / 4).repeat(4, 0).repeat(4, 1)[:c.shape[0], :c.shape[1], None] * col * glow
    c *= 1 - k * a; c += k * a * col; return c
def over(c, im, a): c *= 1 - a; c += im * a; return c


GR = None
def grain(c, i, amt=1.0):
    global GR
    if GR is None:
        r = np.random.default_rng(3); GR = [cv2.GaussianBlur(r.normal(0, 1, (H + 64, W + 64)).astype(np.float32), (0, 0), .8) for _ in range(3)]
    r = np.random.default_rng(i); g = GR[i % 3]; oy, ox = r.integers(0, 64, 2); l = np.clip(c @ LUMA, 0, 1)
    return c + (g[oy:oy + H, ox:ox + W] * (.010 + .105 * l * (1 - .55 * l)) * amt)[..., None]
