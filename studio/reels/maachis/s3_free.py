"""HAI + 1.15 s to the end: the picture's own border closes in on him, burns away like a fuse, and lets him out."""
from kit import *
from words import *
from s1_ask import sparks, smoke, candle, GLD, AMB
from s2_burn import burn, daylight, inks
K, S, T = C.CUT, C.SUNG, C.W
WHT = hexc("fff4e0")

# ---------------------------------------------------------------- the border closes in: (frames, shot, first frame, source centre, source width, box w, box h, gain)
BOX = [(8, "kneel", 104, (1010, 480), 1130, 1000, 640, 1.35), (7, "teller", 17, (770, 470), 640, 880, 780, 1.0), (6, "lean", 24, (800, 350), 560, 740, 860, 1.5), (6, "group2", 118, (900, 400), 660, 820, 560, 1.25), (5, "faces", 88, (735, 430), 1040, 740, 440, 1.5), (5, "plead", 40, (800, 330), 420, 470, 680, 1.35), (4, "faces", 108, (1010, 330), 560, 560, 420, 1.5), (4, "gasp", 22, (805, 350), 380, 380, 470, 1.35), (4, "group2", 126, (888, 512), 330, 440, 270, .78), (3, "faces", 116, (955, 300), 330, 400, 190, 1.6), (99, "tears", 470, (985, 367), 420, 620, 200, 1.5)]
BC = (540, 850)
def film(im, g): x = np.clip(im * g, 0, None); l = lum(x)[..., None]; return soft(np.clip(l + (x - l) * 1.06, 0, None), .7)
def border(o, x, y, w, h, th=6, a=1.0, keep=None):
    """A thin white line round the picture; keep: canvas mask of what is left of it."""
    m = np.zeros((H, W), np.float32); x0, y0, x1, y1 = [int(round(v)) for v in (x - w / 2, y - h / 2, x + w / 2, y + h / 2)]; cv2.rectangle(m, (x0 - th // 2, y0 - th // 2), (x1 + th // 2, y1 + th // 2), 1.0, th); m = m * a * (1 if keep is None else keep); return o * (1 - m[..., None]) + WHT * m[..., None]
def box(t, i):
    f = i - int(np.ceil(K["box"] * 30 - 1e-6)); k = 0
    while f >= BOX[k][0]: f -= BOX[k][0]; k += 1
    _, n, i0, (cx, cy), sw, bw, bh, g = BOX[k]; u = f / 30
    if k == len(BOX) - 1: return fuse(t, i, u)
    q = 1 + .05 * np.exp(-f / 1.2) - .02 * u; w, h = bw * q, bh * q; s = w / sw * (1 + .25 * u); im, a = cut(n, i0 + u * 24, cx, cy, s, *BC); x0, y0 = BC[0] - w / 2, BC[1] - h / 2; m = ((XX > x0) & (XX < x0 + w) & (YY > y0) & (YY < y0 + h)).astype(np.float32)[..., None]; o = film(im, g) * m; o = border(o, *BC, w, h, 6); return finish(o + (.22 * m * WHT if f == 0 else 0), i, .22, .9, th=.7)

# ---------------------------------------------------------------- teri na...: the border is a fuse
def corner(p, w, h):
    """The point p (0..1) of the way round the border, clockwise from the bottom left corner."""
    P = 2 * (w + h); d = (p % 1) * P; x0, y0 = BC[0] - w / 2, BC[1] - h / 2
    if d < h: return x0, y0 + h - d
    if d < h + w: return x0 + d - h, y0
    if d < 2 * h + w: return x0 + w, y0 + d - h - w
    return x0 + w - (d - 2 * h - w), y0 + h
def run(t): u = clamp((t - K["fuse"]) / (K["free"] - K["fuse"] - .06)); return .62 * u + .38 * u ** 2.6                 # it starts slowly and ends in a hurry
@lru_cache(maxsize=1)
def when():
    """Border points and the moment the fuse passes each."""
    N = 150; ts = np.linspace(K["fuse"], K["free"], 600); r = np.array([run(q) for q in ts]); p = np.arange(N) / N; return np.array([corner(q, 620, 200) for q in p], np.float32), np.interp(p, r, ts)
def spark(o, x, y, t, i, a=1.0):
    """The burning end of a fuse."""
    r = np.random.default_rng(1000 + i); m = np.zeros((H, W), np.float32)
    for _ in range(34): an, ln, st = r.uniform(0, 6.283), r.gamma(2.0, 26), r.uniform(4, 16); p = lambda d: (int((x + np.cos(an) * d) * 8), int((y + np.sin(an) * d + d * d * .0022) * 8)); cv2.line(m, p(st), p(st + ln), float(r.uniform(.4, 1.3)), int(r.integers(1, 4)), cv2.LINE_AA, 3)
    o = o + m[..., None] * hexc("ffe9b8") * a + cv2.GaussianBlur(m, (0, 0), 6)[..., None] * hexc("ff8a28") * 2.2 * a; return halo(halo(o, x, y, 16, hexc("fff6d8"), 3.2 * a), x, y, 150, hexc("ff9a3c"), .75 * a)
def fuse(t, i, u):
    w, h = 620, 200; s = 620 / 420; im, a = cut("tears", 470 + u * 24, 985, 367, s, *BC); p = run(t); lit = t >= K["fuse"]; x0, y0 = BC[0] - w / 2, BC[1] - h / 2; warm = ease((t - K["fuse"]) / 2.4); pic = film(im, 1.5 + .25 * warm) * lerp(np.ones(3, np.float32), np.array([.80, .98, 1.10], np.float32), warm); pic = pic * edges(BC[1], s, 842, 150, 230, 367); inside = ((XX > x0) & (XX < x0 + w) & (YY > y0) & (YY < y0 + h)).astype(np.float32)[..., None]
    if not lit: o = border(pic * inside, *BC, w, h, 6); return finish(o + (.22 * inside * WHT if u == 0 else 0), i, .22, .9, th=.7)
    P, when_ = when(); q = 4; yy, xx = np.mgrid[0:H // q, 0:W // q].astype(np.float32) * q; D = np.full(yy.shape, 1e4, np.float32)                                      # the dark round the box burns outwards from wherever the fuse has been
    for (px, py), tw in zip(P, when_):
        age = t - tw
        if age > 0: D = np.minimum(D, np.hypot(xx - px, yy - py) - 170 * age ** 1.35)
    D = cv2.resize(D, (W, H), interpolation=cv2.INTER_LINEAR) + (fbm(W, H, 130, 41) - .5) * 150 + (fbm(W, H, 34, 42) - .5) * 44 + 8; night = np.ones((H, W, 3), np.float32) * np.array([.012, .013, .016], np.float32) * (.6 + .8 * fbm(W, H, 40, 44))[..., None]; o = burn(night, pic, D, 0.0, t, seed=5, flames=.8, scorch=60); o = o * (1 - inside) + pic * inside
    hx, hy = corner(p, w, h); keep = np.zeros((H, W), np.float32); pts = np.array([corner(q_, w, h) for q_ in np.linspace(p, 1, 80)]); cv2.polylines(keep, [np.round(pts * 8).astype(np.int32)], False, 1.0, 12, cv2.LINE_AA, 3); o = border(o, *BC, w, h, 6, keep=keep); e = t - S["teri"]
    d = np.hypot(XX - hx, YY - hy); o = o + (np.exp(-d / 170) * .10)[..., None] * hexc("ffb060"); sh = lay(word("teri na", 128, "it"), 540, 1462, anchor=(.5, 1.42 * 128 / word("teri na", 128, "it").shape[0])); q = (np.clip(cv2.GaussianBlur(cv2.dilate(sh, np.ones((21, 21))), (0, 0), 12) * 1.25, 0, 1) * clamp(e / .16))[..., None]; o = o * (1 - q) + np.minimum(o, .85) * .17 * q; o = say(o, "teri na", 128, 540, 1462, hexc("ffe2b0") * (.95 + .6 * np.exp(-e / .3)), on=e, align=.5, glow=.25)
    o = spark(o, hx, hy, t, i, 1.0) if p < 1 else o; return finish(o, i, .30, .9, th=.65)

# ---------------------------------------------------------------- HADEIN: nothing round the picture any more
MAN = ((0, "2a0508"), (.10, "2a0508"), (.24, "8c1208"), (.40, "ee5a1c"), (.56, "ffc48a"), (.76, "fff1da"), (1, "fffaf0")); VED = ((0, "06163a"), (.12, "06163a"), (.27, "0f58a6"), (.44, "35b0b4"), (.60, "ffe0b0"), (1, "fff8ea")); CREAM, DARK = hexc("fff3d6"), hexc("32060a")
# (shot, first frame, source point, zoom, lands on, gain, seconds after the bang): first two behind the old man, last two in front of the word
ALL = [("grin", 66, (250, 470), .72, (150, 570), 1.75, .20, 1), ("stern1", 60, (600, 372), .84, (930, 380), 1.45, .30, 1), ("lean", 47, (822, 240), 1.0, (196, 1500), 1.9, .42, .25), ("smile", 60, (890, 335), .70, (892, 1500), 1.75, .52, 1)]
def stick(o, name, fr, src, s, at, gain, stops, n, line=9, sh=(10, 14), gam=.9, low=None, dome=None):
    """A printed cut-out with a cream line round it and a hard shadow."""
    im, a = cut(name, fr, *src, s, *at)
    if dome: a = a * np.clip((YY - (at[1] - src[1] * s + 4 + .0032 * (XX - at[0] - (dome - src[0]) * s) ** 2 / s)) / 2, 0, 1)                    # hair cut by the top of the film frame: round it like scissors would
    m = np.clip((a - .35) / .3, 0, 1); q = cv2.resize(m, (W // 2, H // 2), interpolation=cv2.INTER_AREA); d = cv2.distanceTransform((q < .5).astype(np.uint8), cv2.DIST_L2, 5); ln = cv2.resize(np.clip((line - 2 * d) / 1.6 + .5, 0, 1), (W, H)); hard = cv2.warpAffine(ln, np.float32([[1, 0, sh[0]], [0, 1, sh[1]]]), (W, H))
    if low is not None: k = np.clip((low - YY + (n - .5) * 60) / 14, 0, 1); m, ln, hard = m * k, ln * k, hard * k
    o = o * (1 - hard[..., None] * .82) + DARK * hard[..., None] * .82; o = o * (1 - ln[..., None]) + CREAM * ln[..., None]; m = m[..., None]; return o * (1 - m) + inks(im, n, gain, gam, stops) * m
def free(t, i, txt="HADEIN", w0=1090):
    """No border left: a matchbox label that runs off every side of the screen, the storyteller in the middle and all of him around."""
    e = max(0, t - K["free"]); hit = float(np.exp(-e / .06)); boom = float(np.exp(-e / .22)); st = i // 2; r = np.random.default_rng(500 + st); jx, jy = r.uniform(-1.6, 1.6, 2); n = fbm(W, H, 5, 71 + st % 3, 2); dirt = fbm(W, H, 260, 79); cx, cy = 540, 640; z = 1 + .035 * e + .10 * boom
    an = np.arctan2(YY - cy, XX - cx) + .10 * e + .5 * (1 - out(e / .5)); rr = np.hypot(XX - cx, YY - cy); ray = np.clip(np.sin(an * 16) * rr * 16 / 16 / 1.4 + .5, 0, 1)[..., None]; o = lerp(hexc("ffc81f"), hexc("e6331a"), ray); R0 = 340 * z * (1 + .10 * boom); disc = np.clip((R0 - rr) / 1.5 + .5, 0, 1)[..., None]; ring = np.clip((16 - np.abs(rr - R0 - 30)) / 1.5 + .5, 0, 1)[..., None] * 1.0; o = o * (1 - ring) + CREAM * ring; o = o * (1 - disc) + hexc("fff0c2") * disc; o = o * (1 - .13 * (dirt - .5) - .07 * (n - .5))[..., None]
    pop = lambda on: spring((e - on) / .34) if e > on else 0.0
    def put(o, k, low=None):
        name, fr, src, s, at, g, on, rate = ALL[k]
        if e <= on: return o
        q = pop(on); return stick(o, name, fr + (st * 2 / 30 - K["free"]) * 24 * rate, src, s * z * (.55 + .45 * q), (at[0] + jx, at[1] + jy + 90 * (1 - q)), g, VED, n, low=low, dome=841 if name == "lean" else None)
    for k in (0, 1): o = put(o, k)
    q = .72 + .28 * pop(-.02); o = stick(o, "teller2", min(33, 14 + (st * 2 / 30 - K["free"]) * 11), (590, 410), 1.21 * z * q, (540 + jx, 600 + jy), 1.15, MAN, n, line=11)
    gy = 1640 + jy; g = np.clip((YY - gy) / 1.5 + .5, 0, 1)[..., None]; o = o * (1 - g) + hexc("8c1208") * (1 - .13 * (dirt - .5))[..., None] * g; tri = np.clip((26 - np.abs((XX + 30) % 60 - 30) * .87 - (YY - gy - 22)) / 1.5, 0, 1) * (YY > gy + 22); w_ = np.maximum(tri, np.clip((7 - np.abs(YY - gy - 8)) / 1.5, 0, 1))[..., None]; o = o * (1 - w_) + CREAM * w_
    q = pop(.08); m = word(txt, 470); k = w0 / m.shape[1] * (1 + .028 * e) * (.40 + .60 * q); M = lay(m, 540 + jx, 1120 + jy, s=k, rot=2.2 * (1 - min(1, q)), anchor=(.5, .5)); S_ = M.copy()
    if e > .08:
        for j in range(2, 23, 2): S_ = np.maximum(S_, cv2.warpAffine(M, np.float32([[1, 0, j * .8], [0, 1, j]]), (W, H)))
        S_ = S_[..., None]; o = o * (1 - S_) + DARK * S_; d = cv2.distanceTransform((M > .5).astype(np.uint8), cv2.DIST_L2, 5); inl = (np.clip(1.6 - np.abs(d - 13), 0, 1) * M)[..., None]; g = (M * np.clip((n - .036) * 9, 0, 1))[..., None]; o = o * (1 - g) + CREAM * g; o = o * (1 - inl * .85) + hexc("e6331a") * inl * .85
    for k in (2, 3): o = put(o, k)
    o = burst(o, e); return finish(o + hit * hexc("fff6e4") * 1.2, i, .05, .9, th=.95)
def burst(o, e, n=170, seed=8):
    """What is left of the border, thrown outwards."""
    if e > .8: return o
    r = np.random.default_rng(seed); m = np.zeros((H, W), np.float32)
    for _ in range(n):
        x, y = corner(r.uniform(), 620, 200); an = np.arctan2(y - BC[1], x - BC[0]) + r.normal(0, .5); v, ln = r.gamma(2.0, 620), r.uniform(.2, .8); f = lambda q: (int((x + np.cos(an) * v * q * (1 - .4 * q)) * 8), int((y + np.sin(an) * v * q * (1 - .4 * q) + 500 * q * q) * 8))
        if e < ln: cv2.line(m, f(max(0, e - .02)), f(e), float(r.uniform(.4, 1.3) * (1 - e / ln)), int(r.integers(2, 6)), cv2.LINE_AA, 3)
    return o + m[..., None] * hexc("fff0c8") + cv2.GaussianBlur(m, (0, 0), 7)[..., None] * hexc("ff8a28") * 2.4

# ---------------------------------------------------------------- he leaves and the light goes with him; the question stays, and it is yours
OUT = K["end"] + 2.62                                                                                                  # the moment the flame is blown out
def end(t, i):
    e = t - K["end"]; fr = min(71, 41 + e * 24); s = 1.22 + .03 * e; im, a, z = shot("rise", fr, 1000, 150, s, 640, 560); go = ease(e / 1.25); pos = lerp(np.array([300.0, 640.0]), np.array([-420.0, 420.0]), go); day = 1 - ease((e - .55) / .75); y0 = 1236; x = 540; on = e - .70; h = 0 if on < 0 else 196 * out(on / .22, 2) * (1 + .7 * np.exp(-on / .10)); fl = lum_of(t, 12, .3); v = 1.0 if t < OUT else 0.0; bl = ease((t - OUT + .22) / .22) * v; h = h * v * (1 - .55 * bl); Z = plane(z, 720, 760, 1200)
    lamps = [(pos[0], pos[1], Z + 260, hexc("ffd9a0"), 8.5 * day, 520)] if day > .01 else []
    if h > 3: lamps += [(x, y0 - h * .55, Z + 300, hue(AMB)[4], 4.2 * (h / 196) ** .8 * fl, 330), (640, 700, Z + 360, hue(AMB)[4], 3.4 * (h / 196) ** .8 * fl, 330)]
    o = light(im, z, lamps, amb=.012 + .05 * day, flat=.45, relief=1200, sat=.85, cast=0, turn=0) if lamps else im * .010; o = soft(o * edges(560, s, 842, 170, 420, 150) * (.35 + .65 * a)[..., None])
    m = fit("TU BATA.", 600).astype(np.float32) / 255; mx = x - m.shape[1] / 2
    if on > -.12: L = (x, y0 - 30, (1.25 * (h / 196) ** .8 * fl if h > 3 else 0) + 1e-3); o = wax(o, melt(m, .6 * ease((on - .1) / 1.6), 6, 91, 10, 40), mx, y0, hexc("ffb465"), L, clamp((on + .12) / .16), reach=360, base=.06 if v else .015, seed=4)
    f = word("FORMA", 46, "cap", track=.42); ff = clamp((on - .45) / .3) * ((.70 * fl * (1 - .5 * bl)) if v else .06 + .3 * np.exp(-(t - OUT) / .12)); o = stamp(o, f, x + 8, 1500, hexc("ffce94") * ff, clamp((on - .45) / .3), anchor=(.5, .5))
    if h > 3: o = candle(o, t, x, y0 + 8, h, AMB, lean=120 * bl, gust=.25 + 1.6 * bl, seed=12, glow=.42)
    if t >= OUT: o = smoke(o, t - OUT + .02, x, y0 - 2, seed=3, gust=150)
    return finish(o, i, .30, .9, fade=1 - ease((t - C.DUR + .20) / .16))
