"""Where the burning words stand (shared by the scenes and by the fire simulations) and letters made of wax."""
import sys
from kit import *
import fire

@lru_cache(maxsize=4)
def kaayar():
    """KAA over YAR!, as two canvas masks."""
    a, b = word("KAA", 285), word("YAR!", 285); return lay(a, 540, 880, anchor=(.5, 0)), lay(b, 540, 1192, anchor=(.5, 0))
@lru_cache(maxsize=4)
def giant(text, y=268, h=None, w=1010):
    """A lyric word as wide as the screen; short words get taller letters."""
    m = word(text, h or 560); k = w / m.shape[1]; hh = h or 560; m = word(text, round(hh), sq=k); return lay(m, 540, y, anchor=(.5, 0))
def sim_kaayar():
    a, b = kaayar(); n = 48; hit = C.CUT["kaa"], C.CUT["yar"]; f = lambda k: k / 30 + C.CUT["kaayar"]
    A = (a > .5)[::2, ::2]; rowb = 1180 // 2
    def on(k, x): t = f(k); yy = np.arange(x.shape[0])[:, None]; u = np.where(yy < rowb, (t - hit[0]) / .10 - x * .9, (t - hit[1]) / .10 - x * .9); return np.clip(u, 0, 1)
    fire.burn(np.maximum(a, b), n, on, "kaayar", SIM, lift=5600, cool=(3.0, 2.5), swirl=5, sub=5, seed=4, kick=1500)
def sim_tu():
    m = giant("TU"); n = 78
    def on(k, x): return np.clip((k + 1) / 2.5, 0, 1) * np.ones_like(x) * (1.0 if k < 9 else .80)
    fire.burn(m, n, on, "tu", SIM, lift=5200, cool=(2.4, 1.8), swirl=5, sub=5, seed=9, kick=1700)
SIMS = dict(kaayar=sim_kaayar, tu=sim_tu)

# ---------------------------------------------------------------- wax
@lru_cache(maxsize=16)
def _drips(w, n, seed, lo, hi):
    r = np.random.default_rng(seed); return [(r.uniform(.04, .96) * w, r.uniform(5, 10), r.uniform(lo, hi), r.uniform(0, .5)) for _ in range(n)]
def melt(m, k, n=9, seed=0, lo=16, hi=90, pool=None):
    """Mask (0..1, tight) with wax running down from its lower edges; k: 0..1 how far. Returns a taller mask."""
    h, w = m.shape; H2 = h + hi + 12; b = np.zeros((H2, w), np.float32); b[:h] = m
    if k <= 0: return b
    on = b > .5; last = np.where(on, np.arange(H2)[:, None], -10 ** 6); last = np.maximum.accumulate(last, 0); dd = np.arange(H2)[:, None] - last; x = np.arange(w); L = np.zeros(w, np.float32)
    for cx, r, ln, d in _drips(w, n, seed, lo, hi): q = clamp((k - d) / (1 - d)); q = q * q * (3 - 2 * q); u = (x - cx) / r; g = np.where(np.abs(u) < 1, (ln * q + r) * np.sqrt(np.clip(1 - u * u, 0, 1)) - r * .2, 0); L = np.maximum(L, g)
    return cv2.GaussianBlur(np.maximum(b, np.clip(L[None] - dd + .5, 0, 1) * (L[None] > 1) * (last > -10 ** 5)).astype(np.float32), (0, 0), .8)
def wax(o, m, x, y, col, lamp, a=1.0, reach=230, base=.05, core="fff4dc", thick=5, seed=0):
    """Draw letters as solid things lit by the flame: flat faces that fall into the dark, a bright line along every edge that looks at it, and light soaking into them close by. m: tight 0..1 mask, (x, y): top left."""
    h, w = m.shape; x, y = int(round(x)), int(round(y)); x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if a <= .003 or x1 <= x0 or y1 <= y0: return o
    M = m[y0 - y:y1 - y, x0 - x:x1 - x]; d = cv2.distanceTransform((M > .5).astype(np.uint8), cv2.DIST_L2, 5); z = cv2.GaussianBlur(np.clip(d / thick, 0, 1), (0, 0), 1.2); gx, gy = cv2.Sobel(z, cv2.CV_32F, 1, 0) / 8 * thick, cv2.Sobel(z, cv2.CV_32F, 0, 1) / 8 * thick
    dx, dy = lamp[0] - XX[y0:y1, x0:x1], lamp[1] - YY[y0:y1, x0:x1]; r = np.hypot(dx, dy) + 1; f = lamp[2] / (1 + (r / reach) ** 2); edge = np.clip((-gx * dx - gy * dy) / r, -.6, 1); n = fbm(w, h, 70, 90 + seed)[y0 - y:y1 - y, x0 - x:x1 - x]; face = (.80 + .30 * (n - .5)) * f; sss = np.exp(-r / (reach * .55)) * lamp[2]
    e = (base + face * (1 + .30 * np.minimum(edge, 0)))[..., None] * col + (np.maximum(edge, 0) * f * 1.1)[..., None] * lerp(col, hexc(core), .6) + (sss * .55)[..., None] * lerp(col, hexc(core), .5) + (np.exp(-r / (reach * .20)) * lamp[2] * .8)[..., None] * hexc(core); k = (M * a)[..., None]; R = o[y0:y1, x0:x1]; R *= 1 - k; R += soft(e, .8) * k; return o
