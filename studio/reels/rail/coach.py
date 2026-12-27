"""The train from close by: the painted side of a coach, its windows, the lamps it runs past, and the destination board under the window that carries the song's words."""
from look import *
def _rr(w, h, r, s=4):
    m = np.zeros((h * s, w * s), np.uint8); r = int(r * s); cv2.rectangle(m, (r, 0), (w * s - r - 1, h * s - 1), 255, -1); cv2.rectangle(m, (0, r), (w * s - 1, h * s - r - 1), 255, -1)
    for x in (r, w * s - r - 1):
        for y in (r, h * s - r - 1): cv2.circle(m, (x, y), r, 255, -1)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
@lru_cache(maxsize=8)
def rr(w, h, r): return _rr(w, h, r)
@lru_cache(maxsize=6)
def panel(P, ww, wh, yw, h, r=36, seed=0):
    """One window pitch of coach side, P wide and h tall, that repeats sideways: paint (linear), slopes, window opening. The window is ww x wh with its top on row yw."""
    y, x = np.mgrid[0:h, 0:P].astype(np.float32); x0 = (P - ww) / 2; u = ww / 610; hm = np.zeros((h, P), np.float32); aa = lambda d: np.clip(d + .5, 0, 1); cx, cy = P / 2, yw + wh / 2
    q = np.maximum(np.abs(x - cx) - (ww / 2 - r), 0); p = np.maximum(np.abs(y - cy) - (wh / 2 - r), 0); d = np.hypot(q, p) - r + np.minimum(np.maximum(np.abs(x - cx) - (ww / 2 - r), np.abs(y - cy) - (wh / 2 - r)), 0)      # distance to the opening's edge, outside positive
    f = 40 * u; hole = aa(-d); ring = aa(d) * aa(f - d); hm += 7 * u * sm(np.clip(np.minimum(d, f - d) / (9 * u), 0, 1)) * ring
    xs = np.minimum(x, P - x); hm -= 3.2 * np.exp(-(xs / (2.6 * u)) ** 2)                                         # the seam between two plates
    def rivet(xc, yc, n=1.0): return np.clip(1 - np.hypot(x - xc, y - yc) / (6.5 * u), 0, 1) ** .5 * 4.0 * n * u ** .5
    st = 62 * u
    for s in (-1, 1): rx = (s * 20 * u) % P; ry = np.round((y - 11) / st) * st + 11; dx = np.minimum(np.abs(x - rx), P - np.abs(x - rx)); hm += np.clip(1 - np.hypot(dx, y - ry) / (6.5 * u), 0, 1) ** .5 * 3.6
    b0, b1 = yw - .26 * wh, yw + wh * 1.24
    for yy in (b0, b1): hm += 3.0 * np.exp(-((y - yy) / (5 * u)) ** 2)
    for k in range(9): hm += 7.5 * np.exp(-((y - (b1 + (120 + 92 * k) * u)) / (17 * u)) ** 2)                         # pressed ribs under the windows
    hm += 13 * np.exp(-((y - (b0 - 150 * u)) / (15 * u)) ** 2)                                                                 # rain gutter
    n1 = fbm(P * 2, h, 210, 50 + seed, 5)[:, P // 2:P // 2 + P]; n2 = fbm(P * 2, h, 13, 51 + seed, 4)[:, :P]; w1 = np.clip(xs / (P * .16), 0, 1); hm += (n1 - .5) * 9 * w1 + (n2 - .5) * .9                               # tin is never quite flat
    band = aa(y - b0) * aa(b1 - y); col = hexc("174061") * (1 - band[..., None]) + hexc("6f9fb0") * band[..., None]; ln = np.exp(-((y - b0) / (5 * u)) ** 2) + np.exp(-((y - b1) / (5 * u)) ** 2); col = col * (1 - .8 * np.clip(ln, 0, 1))[..., None] + hexc("cfc9b0") * (.55 * np.clip(ln, 0, 1))[..., None]
    drip = cv2.blur(fbm(P * 2, h, 9, 52 + seed, 3)[:, :P], (1, int(150 * u) | 1)); drip = np.clip((drip - .5) * 5 + .5, 0, 1); dirt = (.35 + .65 * drip) * (.45 + .55 * n1 / .5) ; col = col * np.clip(dirt * 1.5 + .25, .3, 1.35)[..., None]
    rust = np.clip((n2 - .66) / .08, 0, 1) * np.clip((n1 - .52) / .1, 0, 1); col = col * (1 - rust[..., None]) + hexc("6b3416") * rust[..., None]
    col = col * (1 - ring[..., None]) + (hexc("9aa3a4") * (.7 + .6 * (n2 - .5))[..., None]) * ring[..., None]; gask = np.exp(-(d / (6.0 * u)) ** 2); col *= (1 - .94 * gask)[..., None]
    g = cv2.GaussianBlur(hm, (0, 0), .9); g = np.hstack([g[:, -4:], g, g[:, :4]]); nx, ny = -cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)[:, 4:-4] / 8, -cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)[:, 4:-4] / 8
    return np.clip(col, 0, 1).astype(np.float32), nx.astype(np.float32), ny.astype(np.float32), hole.astype(np.float32), d.astype(np.float32)
def _wrap(q, x0, P):
    xs = (np.arange(W, dtype=np.float32) - x0) % P; i = np.floor(xs).astype(np.int64) % P; f = (xs - np.floor(xs)); f = f[None, :, None] if q.ndim == 3 else f[None]; return q[:, i] * (1 - f) + q[:, (i + 1) % P] * f
def pane(im, cx, cy, z, ww, wh, gain=1.0, shade=.55, col=(1, 1, 1), cut=0.0):
    """A piece of a film frame behind glass: (cx, cy) of the frame in the middle, z screen pixels per frame pixel, the edges falling off into the shadow of the frame."""
    g = np.clip(lin(place(im, cx, cy, z, ww / 2, wh / 2, ww, wh)) - cut, 0, None) * gain * np.float32(col); y, x = np.mgrid[0:wh, 0:ww].astype(np.float32); e = np.minimum(np.minimum(x, ww - x) * 1.1, np.minimum(y * .8, (wh - y) * 1.3)); return g * (1 - shade * np.exp(-np.clip(e, 0, None) / (ww * .055)))[..., None]
class Side:
    """The coach on screen. P: window pitch, ww x wh: window, yw: its top row, h: how much of the side is seen."""
    def __init__(s, P, ww, wh, yw, h=H, r=36, seed=0): s.P, s.ww, s.wh, s.yw, s.h, s.r = P, ww, wh, yw, h, r; s.a, s.nx, s.ny, s.hole, s.d = panel(P, ww, wh, yw, h, r, seed); s.m = rr(ww, wh, r)
    def draw(s, x0, panes, lamps=(), amb=.004, smear=0, dy=0.0, board=None, haze=1.0, glare=1.0):
        """x0: left edge of plate 0 on screen. panes(k) -> linear picture for window k or None. lamps: (x, y, width, power) lights outside that the train runs past. smear: motion blur in pixels. board: (picture, mask, top row) hung on plate k = 0, 1, ..: board(k)."""
        P, h = s.P, s.h; A, nx, ny, hole = _wrap(s.a, x0, P), _wrap(s.nx, x0, P), _wrap(s.ny, x0, P), _wrap(s.hole, x0, P); Y, X = YY[:h], XX[:h]; E = np.full((h, W), amb, np.float32) * (.6 + .8 * np.clip((Y - s.yw) / 1600 + .5, 0, 1)) * np.clip(1 - ny * 1.6, .2, 2.4)
        for lx, ly, lw, p in lamps:
            dx, dyy = lx - X, ly - Y; r = np.sqrt(dx * dx + dyy * dyy + 360.0 ** 2); q = np.clip((360 + 420 * (nx * dx + ny * dyy) / r * 3.2) / r, 0, 2.2); E += p * q * np.exp(-(dx / lw) ** 2) / (1 + (np.abs(dyy) / 1100) ** 2)
        em = np.zeros((h, W, 3), np.float32); k0 = int(np.floor(-x0 / P)); k1 = int(np.floor((W - 1 - x0) / P)); B = []
        for k in range(k0, k1 + 1):
            g = panes(k); left = x0 + k * P
            if g is not None: _put(em, g * s.m[..., None], left + (P - s.ww) / 2, s.yw)
            if board is not None and board(k) is not None: B.append((left, board(k)))
        c = COLD * .9; paint = A * E[..., None] * c
        for left, (bi, bm, by) in B: bx = left + (P - bi.shape[1]) / 2; pi, pm = np.zeros((h, W, 3), np.float32), np.zeros((h, W), np.float32); _put(pi, bi * bm[..., None], bx, by); _put(pm, bm, bx, by); sh = cv2.GaussianBlur(pm, (0, 0), 9); sh = np.roll(sh, 9, 0); paint = paint * (1 - .75 * np.clip(sh, 0, 1) * (1 - pm))[..., None]; Eb = E * 1.0; paint = paint * (1 - pm[..., None]) + pi * (Eb[..., None] * c + .0)
        if haze: s4 = cv2.resize(em, (W // 4, h // 4), interpolation=cv2.INTER_AREA); hz = cv2.resize(cv2.GaussianBlur(s4, (0, 0), 9) * .5 + cv2.GaussianBlur(s4, (0, 0), 30) * .5, (W, h)); paint += (A + .02) * hz * .34 * haze
        o = paint * (1 - hole[..., None]) + em
        if glare:                                                                                                    # lamps seen in the glass, slanted
            gl = np.zeros((h, W), np.float32)
            for lx, ly, lw, p in lamps: gl += p * np.exp(-(((X - lx) + (Y - s.yw - s.wh / 2) * .30) / (lw * .34)) ** 2)
            o += (gl * hole * .050 * glare)[..., None] * COLD
        if smear > 2: o = cv2.blur(o, (int(smear) | 1, 1))
        if abs(dy) > .05: o = cv2.warpAffine(o, np.float32([[1, 0, 0], [0, 1, dy]]), (W, h), borderMode=cv2.BORDER_REPLICATE)
        return o
def _put(o, g, x, y):
    """Paste (add) a picture at a fractional x, whole y."""
    x0 = int(np.floor(x)); f = x - x0; h, w = g.shape[:2]; y = int(round(y))
    if f > .01: g = cv2.warpAffine(g, np.float32([[1, 0, f], [0, 1, 0]]), (w + 1, h)); w += 1
    X0, X1, Y0, Y1 = max(x0, 0), min(x0 + w, o.shape[1]), max(y, 0), min(y + h, o.shape[0])
    if X1 > X0 and Y1 > Y0: o[Y0:Y1, X0:X1] += g[Y0 - y:Y1 - y, X0 - x0:X1 - x0]
@lru_cache(maxsize=12)
def dark_inside(ww, wh, seed, lit=1.0):
    """A window with somebody else in it: tube light, berths, a head and shoulders, all a little out of focus."""
    q = np.random.default_rng(seed); y, x = np.mgrid[0:wh, 0:ww].astype(np.float32); im = .62 - .40 * (y / wh) + .9 * np.exp(-((y - wh * .06) / (wh * .035)) ** 2) * (np.abs(x / ww - q.uniform(.3, .7)) < .36); im[int(wh * .60):int(wh * .66)] *= .45; im *= 1 - .25 * np.exp(-((x - ww * q.uniform(.1, .9)) / (ww * .02)) ** 2)
    for _ in range(int(q.integers(1, 3))):
        cx, hy, r = q.uniform(.2, .8) * ww, q.uniform(.44, .56) * wh, wh * q.uniform(.12, .145); head = np.clip((r - np.hypot((x - cx) * 1.18, y - hy)) / 2 + .5, 0, 1); neck = (np.abs(x - cx) < r * .42) & (y > hy) & (y < hy + r * 1.7); sh = np.clip((y - (hy + r * 1.25 + (np.abs(x - cx) / (r * 2.3)) ** 2.4 * r * .8)) / 3 + .5, 0, 1) * np.clip((r * 2.5 - np.abs(x - cx)) / 6, 0, 1); im *= 1 - .94 * np.clip(np.maximum(np.maximum(head, neck), sh), 0, 1)
    return cv2.GaussianBlur((np.clip(im, .01, 2)[..., None] * COLD * lit).astype(np.float32), (0, 0), ww / 260)
@lru_cache(maxsize=24)
def board(lines, w, h, seed=0, paint="f0b414", inkc="0b0906", fonts=(("PalanquinDark-Bold.ttf", None), ("Poppins-Black.ttf", None))):
    """A painted tin board: lines = ((text, size, baseline as a fraction of h, which font), ...). Returns paint and mask."""
    s = 2; im = Image.new("L", (w * s, h * s)); d = ImageDraw.Draw(im); d.rounded_rectangle((9 * s, 9 * s, (w - 9) * s, (h - 9) * s), 8 * s, outline=255, width=4 * s)
    for tx, px, by, fi in lines:
        f = font(fonts[fi][0], int(px * s), fonts[fi][1]); L = f.getlength(tx); d.text(((w * s - L) / 2, by * h * s), tx, 255, f, anchor="ls")
    k = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255; n = fbm(w, h, 120, 90 + seed, 5); n2 = fbm(w, h, 7, 91 + seed, 3); worn = np.clip((n2 - .74) / .06, 0, 1) * np.clip((n - .52) / .1, 0, 1); k = k * (1 - .45 * worn); c = hexc(paint) * (.72 + .5 * n)[..., None] * (1 - k[..., None]) + hexc(inkc) * k[..., None]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); eg = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)); chip = np.clip((fbm(w, h, 16, 92 + seed, 4) - .80 + .13 * np.exp(-eg / 16)) / .03, 0, 1); c = c * (1 - chip[..., None]) + hexc("5a2f18") * chip[..., None]; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    for sx in (24, w - 24):
        for sy in (24, h - 24): b = np.clip(7 - np.hypot(x - sx, y - sy) + .5, 0, 1); c = c * (1 - b[..., None]) + hexc("8d8f8c") * (.6 + .5 * np.clip((sy - y + sx - x) / 10, -1, 1))[..., None] * b[..., None]
    return np.clip(c, 0, 1).astype(np.float32) * 3.0, rr(w, h, 12)
