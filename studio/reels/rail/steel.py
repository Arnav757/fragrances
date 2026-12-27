"""The bridge: the second line of the couplet, built out of riveted lattice girders. Its headline is the deck the train runs on."""
from look import *
TEKO = "Teko.ttf"
def _mask(s, px, wght=700):
    f = font(TEKO, px, wght); a, d = f.getmetrics(); w = int(f.getlength(s)); P = 60; im = Image.new("L", (w + 2 * P, a + d + 2 * P)); ImageDraw.Draw(im).text((P, P + a), s, 255, f, anchor="ls"); m = np.asarray(im); return m, P + a
def fitw(s, w, wght=700): m, _ = _mask(s, 400, wght); xs = np.where(m.max(0) > 100)[0]; return int(400 * w / (xs[-1] - xs[0] + 1))
@lru_cache(maxsize=8)
def girder(s, width, pitch=34, bar=6.5, rim=8.5, deck=0):
    """One word row as steel: returns coverage, height map, paint, and where its headline sits (row of the deck's top edge)."""
    px = fitw(s, width); m, base = _mask(s, px); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); xs = np.where(m.max(0) > 100)[0]; m = m[:, max(0, xs[0] - 30):xs[-1] + 31]; row = (m > 128).sum(1); hd = int(np.argmax(row > .55 * row.max())); h, w = m.shape; big = cv2.resize(m, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); D = cv2.resize(cv2.distanceTransform((big > 128).astype(np.uint8), cv2.DIST_L2, 5), (w, h), interpolation=cv2.INTER_AREA) / 2
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); a = (x + y * .86) / pitch; b = (x - y * .86) / pitch; k = .66 * pitch; da = np.abs(a - np.round(a)) * k; db = np.abs(b - np.round(b)) * k; aa = lambda d, r: np.clip(r - d + .5, 0, 1); lat = np.maximum(aa(da, bar / 2), aa(db, bar / 2)); inside = np.clip(D + .0, 0, 1); flange = np.clip(rim - D + .5, 0, 1) * inside; knot = aa(np.hypot(da, db), 7.0)
    cov = np.maximum(flange, np.maximum(lat, knot) * inside); hm = 5.0 * flange * np.clip(D / 2.2, 0, 1) + 2.4 * lat * inside + 1.6 * knot * inside
    ring = np.abs(D - rim * .52); u = np.arctan2(cv2.Sobel(D, cv2.CV_32F, 0, 1), cv2.Sobel(D, cv2.CV_32F, 1, 0)); s1 = np.where(np.abs(np.cos(u)) > .7, y, x); riv = aa(np.hypot(ring, (s1 / 13 - np.round(s1 / 13)) * 13), 1.9) * flange; hm += 2.0 * riv
    paint = .42 + .16 * (fbm(w, h, 120, 7, 5) - .5) + .16 * (fbm(w, h, 14, 8, 4) - .5) + .12 * riv + .16 * flange; rust = .55 * sm((fbm(w, h, 70, 9, 5) - .56) / .14); col = np.float32([.88, .92, .94]) * (1 - rust[..., None]) + np.float32([.42, .60, .90]) * rust[..., None]
    return cov.astype(np.float32), hm.astype(np.float32), (np.clip(paint, .06, 1)[..., None] * col).astype(np.float32), hd, D.astype(np.float32)

@lru_cache(maxsize=8)
def spans(s, width):
    """Where each word begins and ends, from the left end of the row."""
    px = fitw(s, width); f = font(TEKO, px, 700); m, _ = _mask(s, px); x = 60 - np.where(m.max(0) > 100)[0][0]; o = []; sp = f.getlength(" ")
    for w in s.split(" "): l = f.getlength(w); o.append((float(x), float(x + l))); x += l + sp
    return o
@lru_cache(maxsize=8)
def _slopes(s, width, pitch):
    c, h, p, hd, D = girder(s, width, pitch); g = cv2.GaussianBlur(h, (0, 0), .8); return -cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8 * 1.5, -cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8 * 1.5
class Light:
    """What falls on the bridge: the train's windows (a bright strip lying on the deck) and lamps (x, y, distance in front, colour, power, reach)."""
    def __init__(s, strip, deck, lamps=(), amb=(.004, .0035, .003), k=1.0):
        g = strip.reshape(-1, W, 3).sum(0)[None]; s.lv = [18, 42, 90, 190, 380]; s.sg = [16, 34, 66, 120, 210]; s.b = [cv2.GaussianBlur(g, (0, 0), sigmaX=q, sigmaY=.1, borderType=cv2.BORDER_REPLICATE)[0] for q in s.sg]; s.deck, s.lamps, s.amb, s.k = deck, lamps, np.float32(amb), k
    def on(s, X, Y, nx, ny):
        d = np.abs(Y - s.deck); u = np.interp(d.ravel(), s.lv, np.arange(5)).reshape(d.shape).astype(np.float32); B = np.stack(s.b); xi = np.clip(X, 0, W - 1).astype(np.int32); lo = np.clip(u.astype(np.int32), 0, 3); f = (u - lo)[..., None]; g = B[lo, xi] * (1 - f) + B[lo + 1, xi] * f; up = np.clip(.42 - ny * np.sign(Y - s.deck + .1) * 1.1, .04, 1.6)
        E = g * (up / (1 + (d / 150) ** 1.7) * .020 * s.k)[..., None] + s.amb
        for x, y, z, col, p, reach in s.lamps: dx, dy = x - X, y - Y; r = np.sqrt(dx * dx + dy * dy + z * z); E = E + (np.clip((z + 160 * (nx * dx + ny * dy) / r) / r + .10, 0, 1.5) * p / (1 + (r / reach) ** 2))[..., None] * np.float32(col)
        return E
def build(o, s, width, x0, deck, L, pitch=34, vib=0.0, t=0.0, van=(540, 1080), depth=.060, seed=0, n=9, face=1.0, gain=None):
    """Draw one row of girders with its headline's top edge on row `deck`, its left end at x0. vib: how hard it shakes, in pixels."""
    c, h, p, hd, D = girder(s, width, pitch); nx, ny = _slopes(s, width, pitch); hh, ww = c.shape; ox, oy = x0 - 30, deck - hd; H_, W_ = o.shape[:2]; y0, y1 = max(0, int(oy) - 14), min(H_, int(oy) + hh + 14); Y, X = np.mgrid[y0:y1, 0:W_].astype(np.float32); R = o[y0:y1]
    sx, sy = 0.0, 0.0; jobs = [(0.0, 0.0)]
    if vib > .15: q = np.random.default_rng(int(t * 30) * 13 + seed); jobs = [(vib * q.normal(0, .55), vib * q.normal(0, .8)) for _ in range(3)]                                                                     # a trembling thing is seen in several places at once
    if vib > .15: ph = X / W_ * 7.0 + seed; sx = vib * .7 * np.sin(2 * np.pi * 17.3 * t + ph * 2.1) * wob(t, 9, seed + 2); sy = vib * np.sin(2 * np.pi * 13.1 * t + ph) 
    def at(img, z, jx=0.0, jy=0.0):
        k = 1 / (1 + depth * z); mx = (X + sx + jx - van[0]) / k + van[0] - ox; my = (Y + sy + jy - van[1]) / k + van[1] - oy; return cv2.remap(img, np.float32(mx), np.float32(my), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    rim = np.clip(7.5 - D, 0, 1) * np.clip(D, 0, 1); E0 = L.on(X, Y, np.zeros_like(X), np.zeros_like(X))
    b = at(c, 1.0); R *= 1 - b[..., None] * .92; R += b[..., None] * E0 * .016                                                   # the far lattice, seen through the near one
    for i in range(n): z = 1 - (i + 1) / (n + 1); m = at(rim, z)[..., None]; R *= 1 - m; R += m * E0 * (.010 + .034 * (1 - z))    # the walls of each girder
    acc, cov = 0, 0
    for jx, jy in jobs:
        m = at(c, 0, jx, jy); q = L.on(X, Y, at(nx, 0, jx, jy), at(ny, 0, jx, jy)) * at(p, 0, jx, jy) * .34 * (face if gain is None else gain[None, :, None]); acc = acc + q * m[..., None] / len(jobs); cov = cov + m / len(jobs)
    R *= 1 - cov[..., None]; R += acc; o[y0:y1] = R; return o
