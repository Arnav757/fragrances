"""Steamed-up glass: fog you can wipe, write in and watch run.

Everything on the glass is a map of WHEN each pixel becomes clear, so writing, wiping and dripping are one lookup per frame.
"""
import re, html
from functools import lru_cache
from pathlib import Path
import cv2, numpy as np
cv2.setNumThreads(1)
W, H = 1080, 1920
FAR = 1e6
FD = Path.home() / ".local/share/fonts/stay"
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
clamp = lambda x, a=0.0, b=1.0: min(max(x, a), b)
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


# ------------------------------------------------ textures that never change
def noise(cell, seed, h=H, w=W, sx=1.0, sy=1.0):
    r = np.random.default_rng(seed); n = r.random((int(h / cell / sy) + 4, int(w / cell / sx) + 4)).astype(np.float32)
    n = cv2.resize(n, (int(n.shape[1] * cell * sx), int(n.shape[0] * cell * sy)), interpolation=cv2.INTER_CUBIC)
    return n[:h, :w]
def beads(n, r0, r1, seed, pw=2.6):
    """Small drops standing on the glass: slope (nx, ny) and cover."""
    r = np.random.default_rng(seed); nx, ny, m = (np.zeros((H, W), np.float32) for _ in range(3))
    for x, y, u, e in zip(r.integers(0, W, n), r.integers(0, H, n), r.random(n) ** pw, r.uniform(.9, 1.25, n)):
        R = r0 + (r1 - r0) * u; k = int(R * e + 2); a, b, c, d = max(0, y - k), min(H, y + k + 1), max(0, x - k), min(W, x + k + 1)
        px, py = (XX[a:b, c:d] - x) / R, (YY[a:b, c:d] - y) / (R * e); q = px * px + py * py; c0 = np.clip((1.08 - q) * R * .8, 0, 1); hit = c0 > m[a:b, c:d]
        nx[a:b, c:d][hit] = px[hit]; ny[a:b, c:d][hit] = py[hit]; m[a:b, c:d][hit] = c0[hit]
    return nx, ny, m
_T = {}
def tex():
    if not _T:
        lo = .55 * noise(420, 1) + .30 * noise(150, 2) + .15 * noise(60, 3); st = noise(70, 4, sy=9) * .6 + noise(26, 5, sy=26) * .4       # patches, old runs
        r = np.random.default_rng(6); fine = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .9); mid = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 2.2)
        _T.update(lo=lo - lo.mean(), st=st - st.mean(), fine=fine / fine.std(), mid=mid / mid.std())
        _T["b"] = beads(15000, 1.1, 4.6, 7); _T["d"] = beads(620, 3.5, 9.5, 8, 3.2)
    return _T


# ------------------------------------------------ marks: (when, how clear)
class Marks:
    def __init__(s): s.t = np.full((H, W), FAR, np.float32); s.p = np.zeros((H, W), np.float32)
    def dot(s, x, y, r, t, soft=2.6, k=1.0):
        q = int(r + soft + 2); a, b, c, d = max(0, int(y) - q), min(H, int(y) + q + 1), max(0, int(x) - q), min(W, int(x) + q + 1)
        if a >= b or c >= d: return
        e = np.sqrt((XX[a:b, c:d] - x) ** 2 + (YY[a:b, c:d] - y) ** 2); p = np.clip((r + soft * .5 - e) / soft, 0, 1) * k; on = p > 0; T, P = s.t[a:b, c:d], s.p[a:b, c:d]
        T[on] = np.minimum(T[on], t); np.maximum(P, p, out=P)
    def line(s, pts, r, t0, t1, step=2.5, ease=.25, wob=.10, seed=0, soft=2.6, k=1.0):
        """A fingertip dragged along pts between t0 and t1; it presses a little harder in the middle."""
        P = resample(pts, step); n = len(P); u = np.linspace(0, 1, n); g = np.random.default_rng(seed); w = cv2.GaussianBlur(g.normal(0, 1, (1, n + 40)).astype(np.float32), (0, 0), 14)[0, 20:20 + n]; w /= max(1e-6, w.std())
        tt = t0 + (t1 - t0) * ((1 - ease) * u + ease * sm(u)); rr = r * (1 + wob * w * .6 + .10 * np.sin(np.pi * u) - .06)
        for (x, y), t, q in zip(P, tt, rr): s.dot(x, y, q, t, soft, k)
        return P, tt
    def clear(s, t, dry=None, tau=.05):
        """0 fogged, 1 clear. dry=(delay, length, floor): the steam slowly comes back."""
        c = s.p * np.clip((t - s.t) / tau + 1, 0, 1)
        if dry: d, L, f = dry; c = c * (1 - (1 - f) * sm((t - s.t - d) / L))
        return c
def resample(p, step=2.5):
    p = np.asarray(p, np.float64); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = max(2, int(d[-1] / step) + 1); u = np.linspace(0, d[-1], n)
    return np.stack([np.interp(u, d, p[:, 0]), np.interp(u, d, p[:, 1])], 1)
def length(p): return float(np.hypot(*np.diff(np.asarray(p), axis=0).T).sum())


# ------------------------------------------------ a real pen path for every letter (EMS single-stroke fonts, OFL)
@lru_cache(maxsize=4)
def penfont(name):
    s = (FD / f"{name}.svg").read_text(encoding="utf8"); up = float(re.search(r'units-per-em="([\d.]+)"', s)[1]); G = {}
    for m in re.finditer(r"<glyph\b([^>]*?)/?>", s, re.S):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', m[1])); u = html.unescape(a.get("unicode", ""))
        if len(u) == 1: G[u] = (float(a.get("horiz-adv-x", up / 2)), _path(a.get("d", "")))
    return up, G
def _path(d):
    out = []; tk = re.findall(r"[MLC]|-?\d*\.?\d+(?:e[-+]?\d+)?", d); i = 0; p = np.zeros(2); cur = []
    def pt(): nonlocal i; q = np.array([float(tk[i]), float(tk[i + 1])]); i += 2; return q
    while i < len(tk):
        if tk[i].isalpha(): c = tk[i]; i += 1
        if c == "M": p = pt(); cur = [p]; out.append(cur); c = "L"
        elif c == "L": p = pt(); cur.append(p)
        else: a, b, e = pt(), pt(), pt(); t = np.linspace(0, 1, 13)[1:, None]; cur.extend(list((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t * t * b + t ** 3 * e)); p = e
    return [np.array(o) for o in out if len(o) > 1]
def smooth(p, k=3):
    p = resample(p, 4.0); n = len(p)
    if n < 8: return p
    q = np.pad(p, ((k * 3, k * 3), (0, 0)), "edge"); g = np.exp(-.5 * (np.arange(-k * 3, k * 3 + 1) / k) ** 2); g /= g.sum()
    o = np.stack([np.convolve(q[:, j], g, "valid") for j in (0, 1)], 1); o[0], o[-1] = p[0], p[-1]; return o
def pen(text, size, x, y, anchor="m", track=0.0, seed=1, rough=1.0, name="EMSCasualHand"):
    """[(letter index, stroke)], a little uneven like a hand. y is the baseline; size is the em."""
    up, G = penfont(name); g = np.random.default_rng(seed); k = size / up; cx = 0; o = []
    for n, ch in enumerate(text):
        adv, S = G.get(ch, G[" "]); a = np.deg2rad(g.normal(0, 1.7) * rough); q = 1 + g.normal(0, .035) * rough; dy = g.normal(0, .012) * rough * size; R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) * q
        for st in S: o.append((n, (st * [1, -1] * k) @ R.T + [cx, dy]))
        cx += (adv + track * up) * k
    off = -cx / 2 if anchor == "m" else -cx if anchor == "r" else 0
    return [(n, smooth(s + [x + off, y], 2)) for n, s in o], cx
def write(M, strokes, r, t0, t1, lift=.16, seed=0, **kw):
    """Write strokes one after another between t0 and t1. Returns [(stroke points, times)]."""
    L = np.array([max(24.0, length(s)) for _, s in strokes]); J = np.r_[0, [np.hypot(*(strokes[i][1][0] - strokes[i - 1][1][-1])) for i in range(1, len(strokes))]] * lift; T = (L + J).sum(); u = t0; out = []
    for i, (_, s) in enumerate(strokes):
        u += J[i] / T * (t1 - t0); d = L[i] / T * (t1 - t0); out.append(M.line(s, r, u, u + d, seed=seed + i, **kw)); u += d
    return out


# ------------------------------------------------ water running down
def drip(x, y, t0, fall, r, seed, v=150.0):
    """Path of one drop: it sticks, slips, and wanders a little. Returns t, x, y, r (30 per second)."""
    g = np.random.default_rng(seed); n = 1200; w = cv2.GaussianBlur(g.normal(0, 1, (1, n)).astype(np.float32), (0, 0), 9)[0]; w /= w.std(); go = np.clip(.55 + 1.0 * w, 0, None) ** 1.7; go[:10] *= np.linspace(.05, 1, 10)
    s = np.cumsum(go) * v / 30; e = int(np.searchsorted(s, fall)) + 1; e = min(max(e, 3), n); s = np.minimum(s[:e], fall); q = np.interp(s, np.arange(0, 4000, 26), cv2.GaussianBlur(g.normal(0, 1, (1, 154)).astype(np.float32), (0, 0), 2.2)[0]) * r * .85
    return t0 + np.arange(e) / 30, x + q - q[0], y + s, r * (1 - .30 * s / max(fall, 1) + .10 * w[:e] * .3)
def run(M, D, tail=.52, seed=0):
    """Lay the clear trail of a drop on M (thin, uneven, with beads left behind)."""
    t, x, y, r = D; g = np.random.default_rng(seed); P = np.stack([x, y], 1); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    if d[-1] < 4: return
    u = np.arange(0, d[-1], 2.2); X, Y, T, R = (np.interp(u, d, a) for a in (x, y, t, r)); w = cv2.GaussianBlur(g.normal(0, 1, (1, len(u) + 8)).astype(np.float32), (0, 0), 5)[0][:len(u)]; w = w / max(1e-6, w.std())
    for a, b, c, q in zip(X, Y, T, R * tail * (1 + .16 * w)): M.dot(a, b, max(1.6, q), c + .03, 2.2, .93)
def heads(D, t):
    """Where the drops are now: x, y, radius, how alive."""
    o = []
    for tt, x, y, r in D:
        if t < tt[0]: continue
        i = min(len(tt) - 1, int((t - tt[0]) * 30)); a = clamp((t - tt[0]) / .25); o.append((x[i], y[i], r[i] * a, 1.0))
    return o


# ------------------------------------------------ looking through it
def look(scene, clear, tint, dens=1.0, focus=0.0, drops=(), warm=.42, lift=(.42, .46), light=(-.45, -.9), sharp=None, tooth=1.0, touch=None, calm=None, shade=None, under=None):
    """scene, clear: what is behind, and how clear the glass is. focus 0: on the glass, 1: on what is behind it."""
    X = tex(); s8 = cv2.resize(scene, (W // 8, H // 8), interpolation=cv2.INTER_AREA); B = cv2.resize(cv2.GaussianBlur(s8, (0, 0), 4.6), (W, H), interpolation=cv2.INTER_CUBIC); l = np.clip(B @ np.array([.114, .587, .299], np.float32), 0, 1)[..., None]
    g = 1 - .72 * focus; veil = tint * (lift[0] + lift[1] * l ** .62); veil = veil * (1 - warm * .5) + B * warm * .95
    veil *= (1 + .42 * X["lo"] + .07 * X["st"] + g * tooth * (.022 * X["fine"] + .018 * X["mid"]))[..., None]
    if touch is not None: k = touch[0][..., None]; veil = veil * (1 - k) + touch[1] * (.35 + .65 * veil / (tint + .05)) * k; scene = scene * (1 - np.clip(k * 1.3, 0, 1)) + touch[1] * np.clip(k * 1.3, 0, 1)
    if focus > .02: clear = cv2.GaussianBlur(clear, (0, 0), .5 + 9 * focus)
    if focus < .98: S = blurred(scene, 11 * (1 - focus) if sharp is None else sharp)
    else: S = scene
    if shade is not None: S = S * shade[..., None]                                                    # what is behind the letters can be darker than what lights the steam
    if under is not None: S = S * (1 - under[1]) + under[0] * under[1]                                                 # or a plain warm light
    nx, ny, m = X["b"]; dx, dy, dm = X["d"]; c1 = cv2.GaussianBlur(clear, (0, 0), 2.6); gx = cv2.Sobel(c1, cv2.CV_32F, 1, 0, ksize=3, scale=.25); gy = cv2.Sobel(c1, cv2.CV_32F, 0, 1, ksize=3, scale=.25)
    edge = np.clip(np.hypot(gx, gy) * 9, 0, 1); wet = np.clip(clear * 1.15, 0, 1) * g * (1 if calm is None else calm); bm = m * wet * (.20 + .80 * edge) + dm * wet * .75                 # beads sit where a finger has been, thick along its edge
    mx = XX - gx * 150 * g - (nx * m * (1 - dm) * 7 + dx * dm * 26) * wet; my = YY - gy * 150 * g - (ny * m * (1 - dm) * 7 + dy * dm * 26) * wet
    R = cv2.remap(S, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
    a = np.clip(dens * (1 - clear) * (1 + .16 * X["lo"]), 0, 1)[..., None]; o = R * (1 - a) + veil * a
    lx, ly = light; rim = (gx * lx + gy * ly) * g; T = tint * .9 + .1
    o += (np.clip(rim, 0, .16) * 2.3)[..., None] * T * (.25 + l); o *= 1 - np.clip(-rim * 3.0, 0, .38)[..., None]                                       # water piled up at the edge of a stroke catches the light
    h = (nx * lx + ny * ly) * m * (1 - dm) + (dx * lx + dy * ly) * dm; o += (np.clip(h, 0, 1) ** 2 * bm * .22 - np.clip(-h, 0, 1) * bm * .10)[..., None] * (T * (.35 + l))
    for d in drops: drop(o, s8, d, T, g, l)
    return o
def blurred(x, s):
    if s < .4: return x
    if s < 3: return cv2.GaussianBlur(x, (0, 0), s)
    q = 4 if s > 5 else 2; y = cv2.resize(x, (W // q, H // q), interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(y, (0, 0), s / q), (W, H), interpolation=cv2.INTER_CUBIC)
def drop(o, s8, d, T, g, l):
    """One drop: the world upside down inside it, dark at its top edge, a point of light."""
    x, y, r, k, *z = d; z = z[0] if z else 1.0                                                      # z small: it magnifies what is right behind it instead of turning the room upside down
    if r < 2.5 or k <= 0: return
    ry = r * 1.28; q = int(ry + 4); a, b, c, e = max(0, int(y) - q), min(H, int(y) + q + 1), max(0, int(x) - q), min(W, int(x) + q + 1)
    if a >= b or c >= e: return
    px, py = (XX[a:b, c:e] - x) / r, (YY[a:b, c:e] - y) / ry; px = px * (1 + .22 * np.clip(-py, 0, 1)); f = px * px + py * py; m = (np.clip((1 - f) * r * .55, 0, 1) * k)[..., None]
    lens = cv2.remap(s8, np.clip((x - px * 300 * z) / 8, 0, W // 8 - 1).astype(np.float32), np.clip((y - py * 420 * z) / 8, 0, H // 8 - 1).astype(np.float32), cv2.INTER_LINEAR)
    sh = np.clip(1.10 - .75 * f ** 2.2 - .22 * np.clip(-py, 0, 1) + .55 * np.clip(py, 0, 1) ** 1.5, .12, 1.7)[..., None]; sp = np.exp(-((px + .36) ** 2 + (py + .46) ** 2) * 26)[..., None] * .95 + np.exp(-((px - .1) ** 2 * 3 + (py - .62) ** 2 * 16))[..., None] * .22
    dk = (np.exp(-((px) ** 2 + (py - .5) ** 2) * 1.6) * .16 * k)[..., None]; P = o[a:b, c:e]; P *= 1 - dk * (1 - m); P[:] = P * (1 - m) + (lens * 1.18 * sh + sp * T * (.5 + l[a:b, c:e])) * m


# ------------------------------------------------ a hand across the glass
def rough(n, sig, seed):
    g = np.random.default_rng(seed); x = cv2.GaussianBlur(g.normal(0, 1, (1, n + 600)).astype(np.float32), (0, 0), sig)[0, 300:300 + n]; return (x - x.mean()) / x.std()
def wipe(M, x0, x1, y, h, t0, t1, seed=0, tilt=0.0, bow=40, streak=.5, rag=1.0, edge=15):
    """Clear a band y +- h/2 from x0 to x1 (either way). Fingers leave streaks; the edges are soft and uneven. Returns the lower edge."""
    u = (XX - x0) / (x1 - x0); cy = y + tilt * (u - .5) + bow * np.sin(np.pi * np.clip(u, -.2, 1.2) * 1.15 + .3)
    top = cy[0] - h / 2 + (rough(W, 90, seed) * 16 + rough(W, 24, seed + 1) * 4) * rag; bot = cy[0] + h / 2 + (rough(W, 110, seed + 2) * 20 + rough(W, 28, seed + 3) * 5) * rag; d = np.minimum(YY - top[None], bot[None] - YY)
    v = (YY - cy) / h; bend = noise(170, seed + 4, sx=3) * 26; k = (YY - cy + bend).astype(np.float32); ln = lambda sig, sd: np.interp(k, np.linspace(-h, h, 700), rough(700, sig, sd)).astype(np.float32)
    along = noise(120, seed + 5, sx=3.2) - .5; film = np.clip(ln(2.2, seed + 6) * .55 + ln(7, seed + 7) * .4 + along * 1.5 - 1.05, 0, 1) * streak                                              # thin lines the palm missed
    near = np.exp(-np.clip(d, 0, None) / 60); film = np.clip(film * (.35 + 1.7 * near) + near * np.clip(ln(5, seed + 8) * .5 + along * .8 + .06, 0, 1) * .85, 0, 1)
    skim = np.clip(ln(4.5, seed + 9) * .5 + along - .12, 0, 1) * np.clip(1 + d / 85, 0, 1) * (d < 0) * .55                                                                                        # and fingertips that only skimmed the edge
    end = np.clip((u + .02) / .05, 0, 1) * np.clip((1.02 - u + .08 * along) / .06, 0, 1); p = np.maximum(sm(d / edge + .5) * (1 - film), skim) * end
    T = t0 + (t1 - t0) * (u + .055 * (1 - np.cos(np.clip(v, -.6, .6) * np.pi)) + .03 * v); on = p > .004; M.t[on] = np.minimum(M.t[on], T[on]); M.p = np.maximum(M.p, p.astype(np.float32)); return bot


# ------------------------------------------------ words the steam leaves out, and the hand behind the glass
def evaporate(M, mask, t, spread=.30, seed=0, soft=1.6, k=1.0):
    """Letters (0..255 mask) clear out of the fog around time t, in patches."""
    m = np.clip((cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), soft) - .5) * 2.2 + .5, 0, 1) * k; ys, xs = np.where(m > .01)
    if not len(ys): return
    a, b, c, e = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; n = noise(34, seed)[a:b, c:e]; n = (n - n.min()) / (np.ptp(n) + 1e-6); T, P, q = M.t[a:b, c:e], M.p[a:b, c:e], m[a:b, c:e]; on = q > .01
    T[on] = np.minimum(T[on], (t + spread * (n - .35))[on]); np.maximum(P, q, out=P)
SKIN = np.array([.31, .40, .60], np.float32)
def hand(tip, wrist, a=1.0, size=1.0, k=1.0):
    """A finger, a fist and an arm touching the glass from behind: clear at the tip, lost further back. Returns a mask for look(touch=...)."""
    q = 4; (tx, ty), (wx, wy) = tip, wrist; o = np.zeros((H // q, W // q), np.float32); at = lambda u: tuple(int(v / q * 16) for v in (tx + (wx - tx) * u, ty + (wy - ty) * u))
    for u0, u1, r, b, g in ((0, .10, 23, 4, .92), (.02, .40, 27, 9, .80), (.34, .60, 31, 14, .62), (.55, .92, 70, 26, .46), (.92, 1.75, 58, 42, .28)):
        c = np.zeros_like(o); cv2.line(c, at(u0), at(u1), 1.0, max(1, int(2 * r * size / q)), cv2.LINE_AA, 4); o = np.maximum(o, cv2.GaussianBlur(c, (0, 0), b * size / q) * g)
    return cv2.resize(o, (W, H), interpolation=cv2.INTER_LINEAR) * a * k
def handprint(x, y, k=1.0, rot=0.0, seed=0, lift=.80):
    """An open palm on glass. Returns (contact 0..1: pads that really touch, silhouette 0..1), full size."""
    q = 2; X = (XX[::q, ::q] - x) / k; Y = (YY[::q, ::q] - y) / k; c, s = np.cos(rot), np.sin(rot); X, Y = c * X + s * Y, c * Y - s * X; n = noise(26, seed)[::q, ::q] - .5; n2 = noise(9, seed + 1)[::q, ::q] - .5
    con = np.zeros_like(X); sil = np.zeros_like(X); X = X + n * 7; Y = Y + n * 5
    def limb(ax, ay, bx, by, r0, r1, pads):
        nonlocal con, sil
        dx, dy = bx - ax, by - ay; L = np.hypot(dx, dy); u = ((X - ax) * dx + (Y - ay) * dy) / (L * L); uc = np.clip(u, 0, 1); r = r0 + (r1 - r0) * uc; d = np.hypot(X - ax - uc * dx, Y - ay - uc * dy); knuckle = sum(np.exp(-((u - v) / .055) ** 2) for v in pads); r = r * (1 - .10 * np.clip(knuckle, 0, 1))
        body = sm((r - d) / 6 + .5); sil = np.maximum(sil, body); con = np.maximum(con, sm((r * .93 - d) / 8 + .5) * (1 - .62 * np.clip(knuckle, 0, 1)) * (1 - .55 * sm((.10 - u) / .10)))
    for b, a, ln, r in ((-68, -13, 168, 21), (-23, -4, 190, 22), (23, 5, 176, 21), (65, 16, 136, 18.5)): t = np.radians(a); limb(b, -92, b + np.sin(t) * ln, -92 - np.cos(t) * ln, r + 1.5, r - 2.5, (.36, .67))
    limb(-62, 52, -146, -52, 32, 22, (.52,)); wd = 54 - 24 * sm((Y - 10) / 110) + 4 * np.exp(-((Y + 60) / 40) ** 2); e = np.hypot(np.maximum(np.abs(X + 5 * sm((Y - 10) / 110)) - wd, 0), np.maximum(np.abs(Y - 4) - 60, 0)); pal = sm((43 - e) / 7 + .5); sil = np.maximum(sil, pal)
    hollow = np.exp(-(((X - 6) / 44) ** 2 + ((Y - 14) / 56) ** 2)); crease = np.exp(-((Y + 38 - .0022 * (X + 70) ** 2 + 10) / 5) ** 2) * (np.abs(X) < 82) + np.exp(-((Y + 8 + .0030 * (X - 70) ** 2 - 26) / 5) ** 2) * (np.abs(X) < 82)
    con = np.maximum(con, sm((38 - e) / 11 + .5) * (1 - lift * hollow) * (1 - lift * .5 * np.clip(crease, 0, 1))); con = np.clip(con * (1 + n2 * .09) * .94, 0, 1); up = lambda m: cv2.resize(m.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR); return up(con), up(sil)
def palm(x, y, a=1.0, size=1.0, rot=0.0, blur=(14, 0)):
    """An open hand flat against the glass."""
    q = 4; o = np.zeros((H // q, W // q), np.float32); R = np.array([[np.cos(rot), -np.sin(rot)], [np.sin(rot), np.cos(rot)]]) * size
    def cap(p0, p1, r, g): A, B = R @ p0 + [x, y], R @ p1 + [x, y]; c = np.zeros_like(o); cv2.line(c, tuple(int(v / q * 16) for v in A), tuple(int(v / q * 16) for v in B), 1.0, max(1, int(2 * r * size / q)), cv2.LINE_AA, 4); np.maximum(o, c * g, out=o)
    for i, (px, tx, ty, r) in enumerate(((-88, -128, -250, 27), (-30, -44, -300, 29), (30, 42, -288, 28), (84, 122, -226, 24))): cap(np.array([px, -70]), np.array([tx, ty]), r, .85)
    cap(np.array([-96, 40]), np.array([-208, -62]), 31, .85); cap(np.array([-46, 10]), np.array([48, 16]), 92, .80); cap(np.array([-20, 90]), np.array([-10, 420]), 74, .45)
    o = cv2.GaussianBlur(o, (0, 0), sigmaX=max(.5, blur[0] / q + blur[1] / q), sigmaY=max(.5, blur[0] / q)); return cv2.resize(o, (W, H), interpolation=cv2.INTER_LINEAR) * a
