"""Shared tools for ANDAR KYA HAI?: type, colour ramps, the film window, the pearl."""
import sys
from functools import lru_cache
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "fine_film"), str(Path(__file__).resolve().parent)]
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import base as F
from base import W, H, clip, alpha, mark, cam, F32, A32, lum, ease, out, inn, clamp, spring, lerp, jolt
import cues as C
FD = Path.home() / ".local/share/fonts/andar"
hexc = lambda h: np.array([int(h.lstrip('#')[i:i + 2], 16) for i in (4, 2, 0)], np.float32) / 255
WHITE, GOLD, CREAM, PEARL, BLOOD = map(hexc, ("f7f4ee", "ffc83d", "ffe7c2", "dfe9f2", "e0231a"))
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
sm = lambda x: (lambda y: y * y * (3 - 2 * y))(np.clip(x, 0, 1))
black = lambda: np.zeros((H, W, 3), np.float32)

# ---------------------------------------------------------------- type
@lru_cache(maxsize=400)
def word(text, h, face="caps", sq=1.0, track=0.0, wt=600):
    """Tight mask of a word whose capitals (or x-height + ascender) are h pixels tall."""
    fn, ax = dict(caps=("sixcaps.ttf", None), it=("cormorant-i.ttf", [wt]))[face]
    def f(s):
        x = ImageFont.truetype(str(FD / fn), s)
        if ax: x.set_variation_by_axes(ax)
        return x
    b = f(400).getbbox("H"); z = f(max(8, round(400 * h / (b[3] - b[1])))); asc, desc = z.getmetrics(); x = 20.0; pos = []
    for c in text: pos.append((x, c)); x += z.getlength(c) + track * h
    if not track: pos = [(20.0, text)]; x = 20 + z.getlength(text)
    im = Image.new("L", (int(x + 60), asc + desc + 40)); d = ImageDraw.Draw(im)
    for px, c in pos: d.text((px, 20), c, 255, z)
    m = np.asarray(im); xs = np.where(m.max(0) > 8)[0]; m = m[:, xs[0]:xs[-1] + 1]; base = 20 + asc                    # rows kept: the baseline stays comparable between words
    over = max(2, round(.014 * h)); top = base - round(h) - round(.35 * h) if face != "caps" else base - round(h) - over; bot = base + (round(.42 * h) if face != "caps" else round(.2 * h) if "Q" in text else over); m = m[max(0, top):bot]
    if sq != 1: m = cv2.resize(m, (max(1, round(m.shape[1] * sq)), m.shape[0]), interpolation=cv2.INTER_AREA)
    return m
def fit(text, w, face="caps", h0=300, **k):
    """Word set so that it is exactly w pixels wide."""
    r = word(text, h0, face, **k); return word(text, round(h0 * w / r.shape[1]), face, **k)
def stamp(o, m, x, y, col, a=1.0, s=1.0, rot=0.0, blur=0.0, sx=1.0, glow=0.0, anchor=(0, 0), mul=None, r=26):
    """Lay a mask on the canvas, (x, y) being its anchor point (0..1 of its size). mul: canvas-sized mask that hides parts."""
    if a <= .003: return o
    h, w = m.shape[:2]; M = cv2.getRotationMatrix2D((0, 0), rot, s); M[:, 0] *= sx; M[:, 2] = np.array([x, y]) - M[:, :2] @ np.array([w * anchor[0], h * anchor[1]])
    c = np.array([[0, 0], [w, 0], [0, h], [w, h]]) @ M[:, :2].T + M[:, 2]; p = 4 + 3 * blur + (3 * r if glow else 0); x0, y0 = np.floor(c.min(0) - p).astype(int); x1, y1 = np.ceil(c.max(0) + p).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0: return o
    M[:, 2] -= (x0, y0); q = m if s * min(1, sx) > .5 else cv2.blur(m, (int(1 / s) | 1,) * 2); k = cv2.warpAffine(q, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR if s != 1 or rot else cv2.INTER_LINEAR).astype(np.float32) / 255
    if blur > .3: k = cv2.GaussianBlur(k, (0, 0), blur)
    if mul is not None: k = k * mul[y0:y1, x0:x1]
    R = o[y0:y1, x0:x1]
    if glow: R += cv2.GaussianBlur(k, (0, 0), r)[..., None] * col * glow * a
    k = (k * a)[..., None]; R *= 1 - k; R += k * col; return o

# ---------------------------------------------------------------- colour
def ramp(l, *stops):
    """Luminance -> colour through evenly spaced hex stops (dark to light); a stop may be (position, hex)."""
    n = len(stops); p = [s[0] if isinstance(s, tuple) else i / (n - 1) for i, s in enumerate(stops)]; c = np.array([hexc(s[1] if isinstance(s, tuple) else s) for s in stops]); t = np.linspace(0, 1, 1024); T = np.stack([np.interp(t, p, c[:, j]) for j in range(3)], 1).astype(np.float32)
    return T[(np.clip(l, 0, 1) * 1023).astype(np.int32)]
def tone(l, gain=1.0, g=1.0, c=1.0, p=.4): return np.clip((np.clip(l * gain, 0, None) ** g - p) * c + p, 0, 1)
def clean(x, k=.2, s=3.2):
    """Smooth the deepest shadows, so lifting them shows no blocks."""
    l = cv2.GaussianBlur(lum(x), (0, 0), 3); m = np.clip(1 - l / k, 0, 1)[..., None]; return x * (1 - m) + cv2.GaussianBlur(x, (0, 0), s) * m
def vig(h, w, k=.35, cx=.5, cy=.5, ax=1.0, ay=1.0): y, x = np.mgrid[0:h, 0:w].astype(np.float32); return (1 - k * np.clip((((x / w - cx) * 2 / ax) ** 2 + ((y / h - cy) * 2 / ay) ** 2) / 2, 0, 1.2) ** 1.2)[..., None]
def window(o, pic, y0, y1, a=1.0):
    """The film picture on black, edges softened by a pixel or two."""
    h = round(y1) - round(y0); y0 = round(y0)
    if h < 4: return o
    m = np.ones((h, W, 1), np.float32) * a; m[:2] *= [[[.35]], [[.8]]]; m[-2:] *= [[[.8]], [[.35]]]; t, b = max(0, y0), min(H, y0 + h); o[t:b] = o[t:b] * (1 - m[t - y0:b - y0]) + pic[t - y0:b - y0] * m[t - y0:b - y0]; return o
def shot(n, i, cx, cy, s, h, ox=None, oy=None, w=W, **k):
    """A film frame and its cut-out, placed: source point (cx, cy) lands on (ox, oy) of a w x h window."""
    im = cam(clip(n, i), cx, cy, s, w, h, ox, oy, **k); a = cam(alpha(n, i), cx, cy, s, w, h, ox, oy, **k); return clean(F32(im)), a.astype(np.float32)[..., None] / 255
def follow(n, i, keys=("eyeL", "eyeR", "mouth"), w=6):
    """Where the face is, smoothed over a third of a second, so the camera can hold on to him."""
    return np.mean([np.mean([mark(n, i + d, k) for k in keys], 0) for d in range(-w, w + 1, 2)], 0)
def finish(o, i, bloom=.34, grain=.8, th=.6, s=30, col=(.70, .85, 1.35), fade=1.0): return np.clip(F.grain(np.clip(F.bloom(o, bloom, th, s, col), 0, None), i, grain) * fade, 0, 1)
