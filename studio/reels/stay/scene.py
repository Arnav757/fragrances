"""Shared tools for LISTEN AGAIN: film plates behind the glass, the finger that writes, light, grain."""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "fine_film"), str(Path(__file__).resolve().parent)]
import base as F
from glass import *
import cues as C
from cues import ws, we
from PIL import Image, ImageDraw, ImageFont
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (4, 2, 0)], np.float32) / 255
VIOLET, BLUE, MAUVE, MINT, NIGHT = map(rgb, ("a3a6dc", "8fb0dc", "c3a8d2", "a9c9bd", "6f78b4"))
RED = rgb("c81e1e")
clip, ease, out, inn, lerp = F.clip, F.ease, F.out, F.inn, F.lerp
LUM = F.LUMA
def grade(im, gain=1.35, g=.90, c=1.08, sat=.98, wb=F.SHEDWB, p=.36, calm=.24):
    """Film grade; compressed shadows are smoothed so lifting them does not show blocks."""
    x = F.F32(im); l = cv2.GaussianBlur(x @ LUM, (0, 0), 3); k = np.clip(1 - l / calm, 0, 1)[..., None]
    if k.max() > .02: x = x * (1 - k) + cv2.GaussianBlur(x, (0, 0), 4.5) * k
    return F.film(x, gain, g, c, sat, wb, p)
def stage(x, cx, cy, s, ox=W / 2, oy=800, seam=60, fall=1.0):
    """Film frame at its own shape; past its edges the room goes on, out of focus."""
    h, w = x.shape[:2]; M = np.float32([[s, 0, ox - cx * s], [0, s, oy - cy * s]]); y0, y1 = oy - cy * s, oy + (h - cy) * s
    a = cv2.warpAffine(x, M, (W, H), flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_LINEAR if s > .8 else cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT_101)
    x0 = int(np.ceil(ox - cx * s)) + 2                                                                 # left of the film frame the wall simply goes on (a mirrored edge would show half a second face)
    if 2 < x0 < W // 2: col = cv2.GaussianBlur(a[:, x0:x0 + 10].mean(1, keepdims=True).reshape(H, 1, 3), (1, 55), 0, sigmaY=9); u = sm((XX[:1, :x0 + 60] - x0) / 60); a[:, :x0 + 60] = a[:, :x0 + 60] * u[..., None] + col.reshape(H, 1, 3) * (1 - u[..., None])
    if y0 < -seam and y1 > H + seam: return np.clip(a, 0, 1)
    k = (sm((YY[:, :1] - y0) / seam) * sm((y1 - YY[:, :1]) / seam))[..., None]; far = 1 - (1 - fall) * np.clip(np.maximum(y0 - YY[:, :1], YY[:, :1] - y1) / 420, 0, 1)[..., None]; return np.clip(a * k + blurred(a, 46) * far * (1 - k), 0, 1)
@lru_cache(maxsize=64)
def face(name, size, axes=()):
    f = ImageFont.truetype(str(FD / f"{name}.ttf"), int(size))
    if axes: f.set_variation_by_axes(list(axes))
    return f
def words(line, size, x, y, track=-.022, name="familjen", axes=(640,), anchor="m"):
    """[(word, mask)] of one line, set as one piece so the words can clear one at a time."""
    f = face(name, size, axes); tr = track * size; X = 0; pos = []
    for w in line:
        n = 0
        for ch in w: n += f.getlength(ch) + tr
        pos.append((w, X)); X += n + f.getlength(" ") * .92
    X -= f.getlength(" ") * .92; off = x - X / 2 if anchor == "m" else x; o = []
    for w, px in pos:
        im = Image.new("L", (W, H)); d = ImageDraw.Draw(im); q = off + px
        for ch in w: d.text((q, y), ch, 255, f, "ls"); q += f.getlength(ch) + tr
        o.append((w, np.asarray(im)))
    return o
class Pen:
    """Where the fingertip is, for the hand behind the glass."""
    def __init__(s, *runs): s.p = np.concatenate([p for r in runs for p, _ in r]); s.t = np.concatenate([t for r in runs for _, t in r]); s.a, s.b = s.t[0], s.t[-1]
    def tip(s, t, lag=0.0): return np.array([np.interp(t - lag, s.t, s.p[:, i]) for i in (0, 1)])
    def soft(s, t, w=.35): return np.mean([s.tip(t + d) for d in np.linspace(-w, w * .3, 9)], 0)
    def on(s, t, i=.16, o=.30): return ease((t - s.a + i) / i) * (1 - ease((t - s.b) / o))
    def hand(s, t, lean=(150, 330), size=1.0, k=1.0):
        a = s.on(t)
        if a <= .01: return None
        p = s.tip(t); q = s.soft(t); lift = (1 - ease((t - s.a + .16) / .16)) * 90 + ease((t - s.b) / .30) * 120; return hand(p + [lift * .3, lift], q + np.array(lean) + [lift * .3, lift], a, size, k)
def weep(runs, seed, n=8, fall=(80, 330), r=(8.5, 13), wait=(.25, 1.1), v=150):
    """Water gathers at the lowest points of the strokes and lets go."""
    g = np.random.default_rng(seed); L = [(p[int(np.argmax(p[:, 1]))], t[int(np.argmax(p[:, 1]))]) for run_ in runs for p, t in run_ if length(p) > 40]; g.shuffle(L); o = []; used = []
    for p, t in L:
        if len(o) >= n: break
        if any(abs(p[0] - u) < 34 for u in used): continue
        used.append(p[0]); o.append(drip(p[0], p[1] + 9, t + g.uniform(*wait), g.uniform(*fall), g.uniform(*r), int(g.integers(1e6)), v))
    return o
def below(y, k=.42, soft=70): return np.repeat(1 - (1 - k) * sm((YY[:, :1] - y) / soft), W, 1)
def above(y, k=.42, soft=70): return np.repeat(1 - (1 - k) * sm((y - YY[:, :1]) / soft), W, 1)
def finish(o, i, vig=.30, bloom=.30, grain=.62, fade=1.0):
    o = F.bloom(o, bloom, .66, 26, (1.05, .85, .95)); o *= (1 - vig * np.clip(((XX - W / 2) / 760) ** 2 * .7 + ((YY - 900) / 1180) ** 2, 0, 1.4) ** 1.3)[..., None]
    return np.clip(F.grain(np.clip(o, 0, None), i, grain) * fade, 0, 1)
