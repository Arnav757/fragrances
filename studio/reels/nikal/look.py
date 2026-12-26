"""The look of BAAHAR NIKAL: his face nailed to one spot, a black-and-white world swaying behind it, and one lamp that moves over real film frames."""
import json, sys
from functools import lru_cache
from pathlib import Path
_w = [a for a in sys.argv[1:] if Path(a).is_dir()][0]; _keep = sys.argv; sys.argv = ["x", _w]; sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "maachis"), str(Path(__file__).resolve().parent)]
import kit as K
from kit import *
sys.argv = _keep
import beats as B
ND = WD.parent / "nikal"; TR = {}
for f in sorted((ND / "plates").glob("t_*.json")): TR.update(json.loads(f.read_text()))
ONE = np.ones(3, np.float32); HW, HH = W // 2, H // 2; hy, hx = np.mgrid[0:HH, 0:HW].astype(np.float32); hx = hx * 2 + .5; hy = hy * 2 + .5       # half-size canvas, in full-size pixels
def keys(t, *k):
    """Values that travel between (time, a, b, ...) stops with soft starts and landings."""
    if t <= k[0][0]: return np.array(k[0][1:], np.float32)
    for p, q in zip(k, k[1:]):
        if t < q[0]: u = float(sm((t - p[0]) / (q[0] - p[0]))); return np.array(p[1:], np.float32) * (1 - u) + np.array(q[1:], np.float32) * u
    return np.array(k[-1][1:], np.float32)
# ---------------------------------------------------------------- the lock
@lru_cache(maxsize=16)
def _eyes(n):
    k = np.array(sorted(map(int, TR[n]))); v = np.array([TR[n][str(j)] for j in k], float); s = cv2.GaussianBlur(v, (1, 0), sigmaX=.01, sigmaY=1.1) if len(k) > 3 else v
    gap = np.where(np.diff(k) > 1)[0]                                                                                     # never smooth over a hole in the tracking
    if len(gap): s = np.concatenate([cv2.GaussianBlur(v[a:b], (1, 0), sigmaX=.01, sigmaY=1.1) for a, b in zip(np.r_[0, gap + 1], np.r_[gap + 1, len(k)])])
    return k, s
def eyes(n, i): k, v = _eyes(n); return np.array([np.interp(i, k, v[:, j]) for j in range(v.shape[1])])
def head(n, i):
    """Middle of both eyes, their distance and tilt."""
    e = eyes(n, i); return (e[0] + e[2]) / 2, (e[1] + e[3]) / 2, np.hypot(e[2] - e[0], e[3] - e[1]), np.degrees(np.arctan2(e[3] - e[1], e[2] - e[0]))
PAD = 130
@lru_cache(maxsize=1)
def _rag(): return (fbm(2400, PAD, 26, 5, 3) - .5)
def crown(im, a, z, rx=318, ry=360):
    """The film cuts the top of his hair off. Carry the hair on upwards, narrowing like a head does, so that he can sit in the middle of a tall picture."""
    h, w = a.shape; r = np.where(a[2] > 128)[0]; P = np.zeros((PAD, w), np.uint8)
    if len(r) < 40: return [np.vstack([np.zeros((PAD, *q.shape[1:]), q.dtype) if k != 2 else np.repeat(q[:1], PAD, 0), q]) for k, q in enumerate((im, a, z))]
    x0, x1 = r.min(), r.max(); cx, half = (x0 + x1) / 2, (x1 - x0) / 2; t = min(half / rx, .985); c = ry * np.sqrt(1 - t * t); k = np.arange(PAD, 0, -1, dtype=np.float32)[:, None]; f = np.sqrt(np.clip(1 - ((c + k) / ry) ** 2, 1e-4, 1)) / np.sqrt(1 - (c / ry) ** 2); f = f * (1 + .10 * _rag()[:, :w] * (k / 30).clip(0, 1)); X = np.arange(w, dtype=np.float32)[None]
    mx = (cx + (X - cx) / f).astype(np.float32); my = np.repeat(np.minimum(k * .55, 60) + 2, w, 1).astype(np.float32); G = lambda q, ip=cv2.INTER_LINEAR: cv2.remap(q, mx, my, ip, borderMode=cv2.BORDER_REPLICATE); ta = G(a).astype(np.float32); ta *= (np.abs(mx - cx) < half * 1.12) * np.clip((ry - c - k) / 9 + .5, 0, 1)
    hi = cv2.GaussianBlur(G(im), (0, 0), 2.2).astype(np.float32); hi *= np.clip(1 - k / 95, .25, 1)[..., None] * .42; q = im.astype(np.float32); u = np.clip(np.arange(h) / 26, 0, 1)[:, None, None]; q[:26] = q[:26] * (.42 + .58 * sm(u[:26])); ta = cv2.GaussianBlur(ta, (0, 0), 1.6)
    return np.vstack([hi, q]).clip(0, 255).astype(np.uint8), np.vstack([ta.astype(np.uint8), a]), np.vstack([np.repeat(z[:1], PAD, 0) * 0 + G(z), z])
def man(n, i, ox, oy, s, keep=0.0, tilt=0.0, flip=False, lift=1.0):
    """His face from shot n, the middle of his eyes nailed to (ox, oy). keep: how much of his own movement stays. Returns picture, cut-out, depth on the canvas."""
    ex, ey, d, r = head(n, i); im = clip(n, i); a = alpha(n, i); a = a if a.shape == im.shape[:2] else cv2.resize(a, im.shape[1::-1]); z = dep(n, i); z = cv2.resize(z, im.shape[1::-1], interpolation=cv2.INTER_LINEAR); im, a, z = crown(im, a, z)
    B = 700; im = np.vstack([im, cv2.GaussianBlur(np.repeat(im[-3:-2], B, 0), (0, 0), sigmaX=9, sigmaY=.1)]); a = np.vstack([a, np.repeat(a[-3:-2], B, 0)]); sl = cv2.GaussianBlur((z[-4:-3] - z[-64:-63]) / 60, (0, 0), sigmaX=24, sigmaY=.1); kk = np.arange(1, B + 1, dtype=np.float32)[:, None]; z = np.vstack([z, z[-3:-2] + sl * 110 * (1 - np.exp(-kk / 110))])                    # his body goes on leaning the way it did, or the light breaks at the seam
    M = cv2.getRotationMatrix2D((0, 0), r * (1 - keep) * (-1 if flip else 1) + tilt, s); M[:, 0] *= -1 if flip else 1; M[:, 2] = np.array([ox, oy]) - M[:, :2] @ np.array([ex, ey + PAD]); g = lambda q, bm=cv2.BORDER_CONSTANT, ip=cv2.INTER_LINEAR: cv2.warpAffine(q, M, (W, H), flags=ip, borderMode=bm)
    return clean(F32(g(im, ip=cv2.INTER_CUBIC if s > 1.05 else cv2.INTER_AREA if s < .8 else cv2.INTER_LINEAR))) * lift, g(a).astype(np.float32) / 255, g(z, cv2.BORDER_REPLICATE)
# ---------------------------------------------------------------- the world: film frames without colour, out of reach
@lru_cache(maxsize=48)
def _bw(n, i, b): l = cv2.cvtColor(cv2.resize(clip(n, i), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; return cv2.GaussianBlur(l, (0, 0), b) if b > .3 else l
def sway(t, amp=1.0, seed=0, f=.42): return 150 * amp * float(wob(t, f, seed)), 90 * amp * float(wob(t, f * 1.2, seed + 4)), 5.0 * amp * float(wob(t, f * .9, seed + 8))
def world(n, i, t, cx, cy, s, ox=W / 2, oy=H / 2, blur=3.0, amp=1.0, seed=0, lo=.02, hi=.60, gam=.85, shutter=1.6, f=.42, flip=False):
    """Black-and-white film frame filling the whole canvas, swaying as if the camera were strapped to him; real motion blur."""
    g = _bw(n, int(round(i)), blur / s * 1.0); acc = np.zeros((HH, HW), np.float32); N = 5
    for k in range(N):
        q = t + (k / (N - 1) - .5) / 30 * shutter; dx, dy, r = sway(q, amp, seed, f); M = cv2.getRotationMatrix2D((0, 0), r, s); M[:, 0] *= -1 if flip else 1; M[:, 2] = np.array([ox + dx, oy + dy]) - M[:, :2] @ np.array([cx, cy]); M[:, 2] /= 2; acc += cv2.warpAffine(g, M, (HW, HH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)          # source is half size too, so the matrix stays
    return np.clip((acc / N - lo) / (hi - lo), 0, 1.3) ** gam
up = lambda q: cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR)
# ---------------------------------------------------------------- film
@lru_cache(maxsize=1)
def _grain():
    r = np.random.default_rng(77); o = []
    for k in range(4): n = r.normal(0, 1, (1100, 700)).astype(np.float32); n = cv2.GaussianBlur(n, (0, 0), .75) * 1.9 + .55 * cv2.GaussianBlur(r.normal(0, 1, (1100, 700)).astype(np.float32), (0, 0), 1.7) * 3.6; o.append(n / n.std())
    return o
def grain(i):
    r = np.random.default_rng(9000 + i); g = _grain()[int(r.integers(4))]; y, x = int(r.integers(0, 1100 - 970)), int(r.integers(0, 700 - 545)); g = g[y:y + 970, x:x + 545]; g = g[::-1] if r.integers(2) else g; g = g[:, ::-1] if r.integers(2) else g; return cv2.resize(g, (int(545 * 2), int(970 * 2)), interpolation=cv2.INTER_CUBIC)[5:5 + H, 5:5 + W]
VIG = np.clip(1.12 - .62 * (((XX - W / 2) / (W * .78)) ** 2 + ((YY - H * .44) / (H * .62)) ** 2), 0, 1)[..., None]
def film(o, i, g=1.0, bloom=.22, crush=.016, vig=1.0, tint=(1.0, 1.0, 1.0)):
    """Halation, crushed blacks, coarse grain that lives in the mid greys, a little gate weave."""
    b = cv2.resize(np.clip(o - .55, 0, 1.5), (HW // 2, HH // 2), interpolation=cv2.INTER_AREA); b = cv2.GaussianBlur(b, (0, 0), 9) + .5 * cv2.GaussianBlur(b, (0, 0), 26); o = o + bloom * cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR); o = o * (1 - vig + vig * VIG); o = np.clip(o - crush, 0, None) / (1 - crush); o = soft(o, .70); l = np.clip(lum(o), 0, 1); a = g * (.022 + .115 * np.sqrt(l) * (1 - .55 * l)); return np.clip(o + (grain(i) * a)[..., None] * np.float32(tint), 0, 1)

def demag(im):
    """Skin stays skin: under the film's yellow light lips and shadows hide a pink that a white lamp would bring out like make-up."""
    b, g, r = im[..., 0], im[..., 1], im[..., 2]; q = np.clip((r / (g + .006) - 1.15) / .40, 0, 1); g2 = g + q * np.clip(.62 * r - g, 0, None); b2 = np.minimum(b, g * 1.04 + .004); b2 = b2 + q * np.clip(.74 * g2 - b2, None, 0); return np.dstack([b2, g2, r])
def lit(im, z, lamps, amb=.02, flat=.40, sat=.66, dull=.55, pen=2.4, rim=.10, smooth=7.0, **k):
    """Relight, then take colour out of what stays dark: only the lamp has a colour here."""
    m = lum(im)[..., None]; im = m + (im - m) * np.clip(m / .16, .30, 1); im = demag(im); o = light(im, z, lamps, amb=amb, flat=flat, sat=sat, relief=1300, pen=pen, rim=rim, smooth=smooth, **k); l = lum(o)[..., None]; q = np.clip((l - .03) / .30, 0, 1) ** .8; c = np.float32(lamps[0][3]) if lamps else ONE; c = c / (c @ np.float32([.114, .587, .299])); return o * (1 - dull * (1 - q)) + l * c * dull * (1 - q)
def sink(y0, y1): return (1 - sm((YY[:, 0] - y0) / (y1 - y0)))[:, None, None]                                      # darkness rising from below
# ---------------------------------------------------------------- the wall: plaster with words scratched into it; only light from the side can read them
PW, PH = 840, 1230
@lru_cache(maxsize=3)
def _wall(mark, dig, lime):
    h, a = np.load(ND / "plates/wall_h.npy"), np.load(ND / "plates/wall_a.npy"); m = np.load(ND / f"plates/mark_{mark}.npy") if mark else 0 * h; g = h - 5.0 * dig * m; return np.dstack([cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8, np.clip(a - .17, .08, 1) * (1 - .55 * m) + lime * m])
def wall(t, mark, lamps, amp=1.0, seed=0, f=.42, s=1.0, ox=0.0, oy=0.0, dig=1.7, lime=.62, shade=None, dark=.8, throw=.16):
    """Grey picture of the wall. lamps: (x, y, distance from the wall, power, reach). shade: his cut-out, whose shadow falls away from the first lamp."""
    dx, dy, r = sway(t, amp, seed, f); M = cv2.getRotationMatrix2D((0, 0), r, s); M[:, 2] = np.array([(W / 2 + ox + dx) / 2, (H / 2 + oy + dy) / 2]) - M[:, :2] @ np.array([PW / 2, PH / 2]); q = cv2.warpAffine(_wall(mark, dig, lime), M, (HW, HH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); gx, gy, alb = q[..., 0], q[..., 1], q[..., 2]; n = 1 / np.sqrt(1 + gx * gx + gy * gy); E = 0
    for x, y, hgt, p, reach in lamps: lx, ly = x - hx, y - hy; d2 = lx * lx + ly * ly + hgt * hgt; rr = np.sqrt(d2); E = E + np.clip((hgt - gx * lx - gy * ly) / rr * n, 0, 1) * p / (1 + d2 / (reach * reach))
    if shade is not None: x, y = lamps[0][:2]; c = 1 + throw; A = np.float32([[c, 0, x * (1 - c) / 2], [0, c, y * (1 - c) / 2]]); z = cv2.warpAffine(cv2.resize(shade, (HW, HH), interpolation=cv2.INTER_AREA), A, (HW, HH), borderMode=cv2.BORDER_REPLICATE); E = E * (1 - dark * cv2.GaussianBlur(z, (0, 0), 16))
    I = np.clip(alb * E, 0, None); return up(.84 * I / (I + .80))                                                  # plaster never burns out: the scratches have to stay readable
# ---------------------------------------------------------------- words, like the subtitles burnt into an old print
from PIL import Image as _I, ImageDraw as _D, ImageFont as _T
SF = str(Path.home() / ".local/share/fonts/nikal/Arimo.ttf")
@lru_cache(maxsize=64)
def _font(px, wght=600): f = _T.truetype(SF, px); f.set_variation_by_axes([wght]); return f
@lru_cache(maxsize=200)
def _w(s, px): f = _font(px); a, d = f.getmetrics(); w = int(f.getlength(s)) + 40; im = _I.new("L", (w * 2, (a + d + 20) * 2)); g = _font(px * 2); _D.Draw(im).text((40, 20), s, 255, g); m = np.asarray(im).astype(np.float32) / 255; n = cv2.GaussianBlur(np.random.default_rng(len(s) + px).normal(0, 1, m.shape).astype(np.float32), (0, 0), 1.6) * 3.2; m = np.clip((cv2.GaussianBlur(m, (0, 0), 1.7) - .5 + .07 * n) * 3.2 + .5, 0, 1); return cv2.resize(m, (w, a + d + 20), interpolation=cv2.INTER_AREA)          # edges eaten by the bath
def sub(o, t, line, y=1452, px=60, x=W / 2, a=.93, off=None, col=(.80, .90, .95), wide=900):
    """One spoken line; every word is there from the moment he says it. Long lines take two rows."""
    ws = line; f = _font(px); sp = f.getlength(" "); L = [f.getlength(w) for _, w in ws]; rows = [[]]; run = 0
    for k, l in enumerate(L):
        if rows[-1] and run + sp + l > wide: rows.append([]); run = 0
        run += l + (sp if rows[-1] else 0); rows[-1].append(k)
    q = 1.0 if off is None else 1 - float(sm((t - off) / .10)); jx, jy = .9 * float(wob(t, 7, 3)), .9 * float(wob(t, 6, 5))
    for r, ks in enumerate(rows):
        X = x - (sum(L[k] for k in ks) + sp * (len(ks) - 1)) / 2; Y = y + (r - (len(rows) - 1) / 2) * px * 1.18
        for k in ks:
            u = float(sm((t - ws[k][0] + .035) / .07)) * q * a
            if u > .01: m = _w(ws[k][1], px); K.stamp(o, (m * 255).astype(np.uint8), X - 20 + jx, Y - px * .9 + jy, np.zeros(3, np.float32), a=u * .55, blur=7); K.stamp(o, (m * 255).astype(np.uint8), X - 20 + jx, Y - px * .9 + jy, np.float32(col), a=u)
            X += L[k] + sp
    return o
try: _env = np.load(ND / "voice/env.npy")
except FileNotFoundError: _env = np.zeros(10, np.float32)
def loud(t): return float(np.interp(t * 120, np.arange(len(_env)), _env))                                      # how loud he is right now, 0..1.2
def hit(t, *at, dec=.30, rise=.03): return max([0.0] + [float(sm((t - a + rise) / rise)) * np.exp(-max(0, t - a) / dec) for a in at])          # a lamp slammed on, dying away
