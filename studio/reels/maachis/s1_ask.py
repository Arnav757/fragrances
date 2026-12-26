"""0 to 14.86: he asks. Every line has its own flame, and the flame is the only light in the room."""
from kit import *
from words import *
K, T = C.CUT, C.W
AMB, GRN, RED, BLU, GLD = "amber", "green", "red", "blue", "gold"

def candle(o, t, x, y, h, cols, a=1.0, lean=0.0, gust=0.0, seed=0, glow=.5, w=None):
    """The flame, its halo, and a dark wick; (x, y) is the foot of the wick."""
    if a <= .01 or h < 4: return o
    c = hue(cols) if isinstance(cols, str) else cols; L = lum_of(t, seed, gust); pic, al, an = flame(t, h, w, lean, gust, c, seed); o = halo(o, x + lean * .3, y - h * .55, h * .62, c[4] * .55, glow * L * a)
    yy = np.arange(int(y - h * .07), int(y + 8)); wk = [(int(round(x + 2 * np.sin((y - q) * .05))), q) for q in yy]
    for px, q in wk:
        if 0 <= q < H: o[q, max(0, px - 2):px + 3] *= .15
    return add(o, pic * L, x, y, a, al, an)

# ---------------------------------------------------------------- 1. dar lagta hai? (the words are the candle)
def strike(o, t, x, y, seed=5):
    """A match being struck: sparks thrown up and to the right, for a third of a second."""
    r = np.random.default_rng(seed); n = 90; t0 = r.uniform(0, .24, n); sp = r.uniform(500, 1700, n); an = r.normal(-.95, .42, n); life = r.uniform(.10, .34, n); sx = x - 190 + 190 * np.clip(t0 / .24, 0, 1); sy = y + 330 - 330 * np.clip(t0 / .24, 0, 1); im = np.zeros((H, W), np.float32)
    for k in range(n):
        u = t - t0[k]
        if 0 <= u < life[k]:
            p = lambda q: (int((sx[k] + sp[k] * np.cos(an[k]) * q) * 8), int((sy[k] + sp[k] * np.sin(an[k]) * q + 900 * q * q) * 8)); cv2.line(im, p(max(0, u - .028)), p(u), float((1 - u / life[k]) ** 1.2 * r.uniform(.5, 1.4)), int(r.integers(1, 4)), cv2.LINE_AA, 3)
    return o + im[..., None] * hexc("ffd9a0") + cv2.GaussianBlur(im, (0, 0), 7)[..., None] * hexc("ff7a20") * 2.2
def pillar(rows, w, x, y, gap=22):
    """Words set to one width and stacked: [(mask, left, top)], bottom."""
    q = []
    for s in rows: m = fit(s, w).astype(np.float32) / 255; q.append((m, x - m.shape[1] / 2, y)); y += m.shape[0] + gap
    return q, y
def pair(i, s, ox, oy, src_y=470):
    """The two of them nose to nose, the middle of the gap on (ox, oy); returns picture, cut-out, depth and how near their skin is."""
    g = gap(i); cx = (g[0] + g[2]) / 2; im, a, z = shot("faces", i, cx, src_y, s, ox, oy); hw = (g[2] - g[0]) / 2 * s; Z = .5 * (plane(z, max(30, ox - hw - 60 * s), oy, 1300) + plane(z, min(W - 30, ox + hw + 70 * s), oy - 60, 1300)); return im, a, z, Z
def hook(t, i):
    x, y0 = 540, 984; sag = 26 * ease((t - .9) / 1.8); fy = y0 + 4 + sag; fla = float(np.exp(-max(0, t - .27) / .10)) * (t >= .27); grow = 0 if t < .27 else out((t - .27) / .12) * (1 + .9 * np.exp(-(t - .30) / .16)); h = 290 * grow; flick = lum_of(t, 0, .4); shake = [jolt(t - .28, 9), jolt(t - .30, 7, 9)]
    s = 1.27 + .05 * t; im, a, z, Z = pair(3 + t * 24, s, 540 + shake[0], 904 + shake[1]); c = hue(AMB); c4 = lerp(c[4], hexc("fff0d8"), .55 * fla); L = 6.6 * min(grow, 1.9) ** 1.1 * flick * (1 + 1.1 * fla)
    sp = 0 if t > .5 else float(np.exp(-((t - .13) / .09) ** 2)) * (.7 + .4 * wob(t, 40, 3)); lamps = [(x, fy - h * .5, Z + 150, c4, L, 230)]
    if sp > .02: lamps.append((x - 150 + 620 * t, y0 + 230 - 900 * t, Z + 170, hexc("ffc890"), 4.0 * sp, 190))
    o = light(im, z, lamps, amb=.012, flat=.6); o = soft(o * ((.16 + .84 * a)[..., None] * edges(904, s, 842, 140, 260, 470)))
    q, end = pillar(("DAR", "LAGTA", "HAI?"), 430, x, y0)
    for k, ((m, px, py), on) in enumerate(zip(q, (T["dar"], T["lagta"], T["hai"]))):
        e = (t - on) / .10
        if e <= 0: continue
        m2 = m
        if k == 0:                                                                                                    # the top word melts into a pool round the wick
            hh, ww = m.shape; X = np.arange(ww) - ww / 2; cut = sag * np.exp(-(X / 120) ** 2) + 3; m2 = m * np.clip(np.arange(hh)[:, None] - cut[None] + .5, 0, 1)
        m2 = melt(m2, ease((t - on - .15) / 2.6), 7 if k < 2 else 6, 20 + k, 12, 46 if k < 2 else 120); pop = 1 + .7 * np.exp(-max(0, t - on) / .10); o = wax(o, m2, px, py, hexc("ffb465"), (x, fy - 40, 1.15 * min(grow, 1.5) * flick * pop), clamp(e), reach=360, base=.12, seed=k)
    if t < .62: o = strike(o, t, x, y0 - 30)
    if fla > .02: o = halo(o, x, fy - 150, 330, hexc("ffc890"), 1.1 * fla)
    o = candle(o, t, x, fy + 6, h, AMB, seed=0, gust=.25 + .6 * np.exp(-max(0, t - .3) / .2), glow=.42); return finish(o, i, .30, .9)

# ---------------------------------------------------------------- 2. apni kahani MUJHSE pooch raha hai?
def mujhse(t, i):
    u = t - K["mujhse"]; k = ease(u / .30); x, fy = lerp(540, 530, k), lerp(926, 1128, k); s = 1.62 + .05 * u; c = hue(AMB, GRN, ease((t - 2.95) / .35)); hit = np.exp(-max(0, t - T["mujhse"]) / .16) * (t > T["mujhse"]); h = 205 * (1 + .55 * hit); fl = lum_of(t, 2)
    im, a, z = shot("group2", C.idx("group2", 30.35) + u * 24, 893, 415, s, 540, 742); Lz = plane(z, 560, 760, 1000); o = light(im, z, [(x, fy - h * .6 - 30, Lz + 210, c[4], 1.7 * fl * (1 + .5 * hit), 260), (x + 6, 700, Lz + 250, c[4], 6.0 * fl * (1 + .5 * hit), 250)], amb=.018, relief=1000, flat=.62, cast=.45); far = np.clip((z - .22) / .2, 0, 1)[..., None]; o = soft(o * (.30 + .70 * far) * edges(742, s, 842, 90, 190, 415) * (1 - .55 * np.exp(-np.hypot((XX - x) / .75, YY - fy + h * .5) / 105))[..., None], .5)
    m = fit("MUJHSE", 940); mx, my = 540 - m.shape[1] / 2, 1136; on = t - T["mujhse"]
    if on > 0:
        M = lay(m, mx, my); g = np.exp(-np.hypot((XX - x) / 1.25, YY - fy + 60) / 300); S = np.clip(rays(M, x, fy - 70, 6, 1.1) * 2.0, 0, 1); o = o + (g * (1 - S) * .13 * fl)[..., None] * c[4]                                                     # the letters throw shadows into the lit air
        o = wax(o, m.astype(np.float32) / 255, mx, my + 16 * np.exp(-on / .06), c[1], (x, fy - 30, 1.25 * fl * (1 + .9 * np.exp(-on / .12))), clamp(on / .06), reach=330, base=.14)
    wd = word("apni kahani", 100, "it").shape[1]; v = lambda w0: c[1] * (.62 + .9 * np.exp(-max(0, t - w0) / .25))
    o = say(o, "apni", 100, 540 - wd / 2, 372, v(T["apni"]), on=t - T["apni"], glow=.15); o = say(o, "kahani", 100, 540 + wd / 2, 372, v(T["kahani"]), on=t - T["kahani"], align=1, glow=.15); wd = word("pooch raha hai?", 74, "it").shape[1]
    for s_, w0, al, px in (("pooch", T["pooch"], 0, 540 - wd / 2), ("raha", T["raha"], 0, 540 - wd / 2 + word("pooch ra", 74, "it").shape[1] - word("ra", 74, "it").shape[1]), ("hai?", T["hai2"], 1, 540 + wd / 2)): o = say(o, s_, 74, px, 1440, v(w0), on=t - w0, align=al, glow=.15)
    o = candle(o, t, x, fy + 8, h, c, seed=2, gust=.3, glow=.36); return finish(o, i, .30, .9)

# ---------------------------------------------------------------- 3. KAAYAR!
def kaayar_(t, i):
    u = t - K["kaayar"]; w = ease((t - K["whip"]) / .17); hitk = lambda q, d: np.exp(-max(0, t - q) / d) * (t > q); sh = 16 * hitk(K["kaa"], .10) + 24 * hitk(K["yar"], .13); dx, dy = sh * wob(t, 19, 1), sh * wob(t, 19, 2); n = i - round(K["kaayar"] * 30); Hh = fire.heat("kaayar", n); s = 1.30 + .10 * out(u / 1.2, 2); cx, cy = lerp(1064, 372, w), lerp(330, 440, w)
    im, a, z = shot("faces", 113 + u * 24, cx, cy, s, 540 + dx, 520 + dy); v = abs(ease((t + .016 - K["whip"]) / .17) - ease((t - .016 - K["whip"]) / .17)) * 692 * s
    c = hue(RED); p = clamp((t - K["kaa"] + .04) / .10); fl = 1 + .22 * wob(t, 9, 7); Z = plane(z, 560, 540, 1300); lamps = [(px, 960, Z + 330, lerp(c[4], hexc("ff7a30"), .30), 6.6 * p * fl * (1 + .5 * hitk(K["yar"], .12)), 300) for px in (250, 800)]; o = light(im, z, lamps, amb=.012, flat=.66, sat=.55, cast=.45); o = soft(o * (.10 + .90 * a[..., None]) * edges(520, s, 842, 120, 300, cy))
    if v > 6: o = cv2.blur(o, (min(max(3, int(v)) | 1, 401), 1))
    A, B = kaayar(); ga, gb = clamp((t - K["kaa"]) / .04), clamp((t - K["yar"]) / .04); sft = np.float32([[1, 0, dx * .6], [0, 1, dy * .6]]); M = cv2.warpAffine(np.maximum(A * ga, B * gb), sft, (W, H)); Hq = np.clip(cv2.warpAffine(Hh, sft, (W, H)) * 1.15, 0, 1) * sm((1540 - YY) / 75) * sm((XX - 4) / 70) * sm((W - 4 - XX) / 70)
    F1 = ramp(Hq, (0, "000000"), (.14, "240100"), (.32, "8a0a00"), (.54, "ee1c04"), (.74, "ff6a14"), (.90, "ffbf55"), (1, "fff0c0")) * 1.08; o = o * (1 - np.clip(Hq * 1.3, 0, .85))[..., None] + F1
    d = cv2.distanceTransform((M > .5).astype(np.uint8), cv2.DIST_L2, 5); rim = np.exp(-d / 3.2) * M; young = np.where(YY < 1180, hitk(K["kaa"], .16), hitk(K["yar"], .16)).astype(np.float32); n2 = fbm(W, H, 44, 12); crack = np.clip((np.abs(n2 - .5) < .022) * 1.0, 0, 1); crack = cv2.GaussianBlur(crack.astype(np.float32), (0, 0), 1.2) * (.5 + .5 * np.sin(6.3 * (fbm(W, H, 150, 13) * 3 + t * 1.6)))
    q = np.clip(rim * (.55 + .5 * Hq) + young * 1.05 + crack * .55, 0, 1); body = ramp(q, (0, "120201"), (.25, "5a0800"), (.5, "e02a06"), (.75, "ff8a30"), (1, "ffe9b8")); k = M[..., None]; o = o * (1 - k) + body * k + F1 * k * .10
    o = o + cv2.resize(cv2.GaussianBlur(cv2.resize(F1, None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA), (0, 0), 9), (W, H)) * .35 * (1 - .75 * k); o = sparks(o, u, 40, 880, 1480, "ff8a3a", 3); return finish(o, i, .22, 1.0)
def sparks(o, u, n, y0, y1, col, seed=0, x0=60, x1=1020, rate=1.6, up=520, size=2.2, a=1.0):
    """Embers carried up by the heat."""
    if n <= 0: return o
    r = np.random.default_rng(seed); im = np.zeros((H, W), np.float32); N = int(n * 3)
    for k in range(N):
        t0, life, x, y, v, sw, ph, sz, b = r.uniform(-.4, 2.4), r.uniform(.5, 1.5), r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(.5, 1.5) * up, r.uniform(20, 90), r.uniform(0, 6), r.uniform(.5, 1.3) * size, r.uniform(.4, 1.3); q = (u - t0) * rate / 1.6
        if not 0 < q < life: continue
        f = lambda w_: (x + sw * np.sin(ph + w_ * 5.0) * w_ + 26 * wob(w_ + ph, 3, k % 9), y - v * w_ + 60 * w_ * w_); p1, p2 = f(q), f(q - .022); cv2.line(im, (int(p2[0] * 8), int(p2[1] * 8)), (int(p1[0] * 8), int(p1[1] * 8)), float(b * np.sin(np.pi * q / life) ** .6 * (.65 + .35 * np.sin(q * 60 + ph))), max(1, int(round(sz))), cv2.LINE_AA, 3)
    return o + (im[..., None] * hexc("ffe6b8") + cv2.GaussianBlur(im, (0, 0), 5)[..., None] * hexc(col) * 2.4) * a

# ---------------------------------------------------------------- 4. kisse darta hai? hai kaun yahaan? (the light goes looking, and finds only him)
SELVES = [("stern1", 66, 600, 372, .74, 912, 372, 8.36), ("smile", 90, 890, 330, .47, 146, 372, 8.62), ("grin", 78, 250, 470, .52, 112, 838, 8.88), ("weary", 60, 460, 300, .74, 946, 800, 9.14)]
PATH = [(6.95, 800, 1010, 420), (8.02, 790, 1000, 420), (8.20, 842, 640, -260), (8.36, 758, 330, -300), (8.50, 540, 262, -300), (8.62, 330, 340, -300), (8.76, 262, 520, -300), (8.88, 262, 740, -300), (9.02, 520, 900, -260), (9.14, 806, 850, -260), (9.42, 800, 1010, 420), (9.75, 700, 950, 420)]
def where(t):
    """The wandering flame: x, y, how far in front of him (negative: behind him)."""
    P = np.array(PATH, float); k = int(np.clip(np.searchsorted(P[:, 0], t) - 1, 0, len(P) - 2)); g = lambda j: P[int(np.clip(j, 0, len(P) - 1))]; a, b = g(k), g(k + 1); q = clamp((t - a[0]) / (b[0] - a[0])); m0, m1 = [(g(j + 1)[1:] - g(j - 1)[1:]) / max(g(j + 1)[0] - g(j - 1)[0], .05) * (b[0] - a[0]) for j in (k, k + 1)]; h = lambda p0, p1, d0, d1: (2 * q ** 3 - 3 * q ** 2 + 1) * p0 + (q ** 3 - 2 * q ** 2 + q) * d0 + (3 * q ** 2 - 2 * q ** 3) * p1 + (q ** 3 - q ** 2) * d1
    return h(a[1:], b[1:], m0, m1) if t > 8.02 else a[1:]
def yahaan(t, i):
    u = t - K["yahaan"]; x, y, lz = where(t); x0, y0, _ = where(t - .05); vx, vy = (x - x0) / .05, (y - y0) / .05; c = hue(BLU); fl = lum_of(t, 4, .3); o = black(); h = 200.0; lean = float(np.clip(-vx * .05, -80, 80)); behind = lz < 0
    for n, i0, cx, cy, s, px, py, tn in SELVES:                                                                       # found by the light one after another, and they stay
        near = float(np.exp(-((t - tn) / .13) ** 2)) if t < tn else .40 + .60 * float(np.exp(-(t - tn) / .22))
        if near < .02: continue
        im, a = cut(n, i0 + (t - tn) * 24, cx, cy, s * (1 + .08 * (t - tn)), px, py); hs = 1068; low = py + (hs - cy) * s; a = a * (1 - sm((YY - low + 260) / 240)); l = np.clip(cv2.GaussianBlur(lum(im), (0, 0), .7) * (2.0 if n in ("smile", "grin") else 1.45), 0, 1) ** 1.3; d = np.hypot(XX - x, YY - y) / 330; q = l[..., None] * lerp(hexc("2a5cf0"), hexc("b4d2ff"), l[..., None] ** 1.3) * (near * (.62 + .95 / (1 + d * d)))[..., None] * fl; al = (a * min(1, near * 3))[..., None]; o = o * (1 - al) + soft(q) * al
    if behind: o = candle(o, t, x, y + h * .4, h, BLU, lean=lean, gust=.8, seed=4, glow=.55)
    back = ease((t - 7.95) / .42); s = (.98 + .05 * u) * (1 - .24 * back); ox, oy = lerp(540, 628, back), lerp(640, 700, back); im, a, z = shot("listen", C.idx("listen", 34.4) + u * 24, 905, 330, s, ox, oy); a = a * sm((YY - oy + 330 * s - 4 + 30 * (fbm(W, H, 60, 63) - .5)) / 90); Z = plane(z, ox - 10, oy + 40, 1300); q = light(im, z, [(x, y - 60, Z + 190, c[4], 7.6 * fl, 300)] if not behind else [(x, y, Z - 130, c[4], 8.0 * fl, 330)], amb=.03, flat=.55, sat=.35, rim=.35 if not behind else .8); q = q * edges(oy, s, 842, 120, 220, 330); al = np.clip(a * 1.05, 0, 1)[..., None]; near = np.clip((z - .15) / .25, 0, 1)[..., None]; g = ease((t - 8.02) / .16); k = np.maximum(al, near * .92 * (1 - g)) * (1 - g * sm((XX - 700) / 60) * sm((760 - YY) / 80))[..., None]; o = o * (1 - k) + soft(q) * k
    if not behind: o = candle(o, t, x, y + h * .4, h, BLU, lean=lean, gust=.4, seed=4, glow=.45)
    two = t >= T["kaun"] - .08; rows = (("KISSE", T["kisse"], 1190), ("DARTA HAI?", T["darta"], 1322)) if not two else (("HAI KAUN", T["kaun"], 1176), ("YAHAAN?", T["yahaan"], 1318))
    for s_, on, py in rows:
        e = t - on; 
        if e <= 0: continue
        m = word(s_, 108 if not two else 118); o = wax(o, m.astype(np.float32) / 255, 540 - m.shape[1] / 2 + 10 * wob(t, 9, 5) * np.exp(-e / .2), py + 18 * np.exp(-e / .06), c[1], (x, y, (1.5 if not behind else 1.1) * fl * (1 + .8 * np.exp(-e / .12))), clamp(e / .06), reach=420, base=.36)
    return finish(o, i, .32, .9)

# ---------------------------------------------------------------- 5. tu bata. BOL.
def bata(t, i):
    b = t >= K["bol"]; u = t - (K["bol"] if b else K["bata"]); n = (84 + u * 24) if b else (24 + u * 24); c = hue(GLD); e = t - T["bol"]; fl = lum_of(t, 6, .2); boom = float(np.exp(-max(0, e) / .16)) * (e > 0); x, y0 = 540, 994; h = 250 * (1 + 1.15 * boom); lean = -190 * boom * np.cos(max(0, e) * 9) if e > 0 else 0.0; z_ = 1.62 if b else 1.36; dx, dy = 20 * boom * wob(t, 17, 1), 14 * boom * wob(t, 17, 2)
    im, a, z, Z = pair(n, z_ + .06 * u, 540 + dx, 904 + dy); o = light(im, z, [(x + lean * .5, y0 - h * .5, Z + 150, c[4], (6.0 + 8 * boom) * fl, 240)], amb=.012, sat=.76, flat=.6); o = soft(o * ((.14 + .86 * a)[..., None] * edges(904, z_ + .06 * u, 842, 140, 260, 470)))
    rows, on = ((("BOL.",), (T["bol"],)) if b else (("TU", "BATA."), (T["tu1"], T["bata"]))); q, end = pillar(rows, 400 if b else 392, x, y0, 24)
    for k, ((m, px, py), w0) in enumerate(zip(q, on)):
        g = t - w0
        if g > 0: o = wax(o, melt(m, ease((g - .1) / 1.3) * .8, 5, 40 + k, 10, 60), px, py + 14 * np.exp(-g / .05), hexc("ffd79a"), (x, y0 - 40, 1.25 * fl * (1 + .8 * np.exp(-g / .1) + boom)), clamp(g / .05 + .7 * b), reach=330, base=.07, seed=k)
    o = candle(o, t, x, y0 + 8, h, GLD, lean=lean, gust=.2 + 1.2 * boom, seed=6, glow=.42 + .5 * boom); o = o + np.exp(-np.hypot(XX - x, YY - y0 + h * .5) / 300)[..., None] * hexc("ffd9a0") * 1.15 * boom ** 4
    if e > 0: o = sparks(o, e + .2, int(26 * clamp(1 - e / .6)), 700, 980, "ffb050", 8, 330, 760, 2.2, 700, 2.0)
    return finish(o, i, .30, .9)

# ---------------------------------------------------------------- 6. kya hai tere DIL ke andar?
def beat(t, on, d=.16): return float(np.exp(-max(0, t - on) / d) + .7 * np.exp(-max(0, t - on - .19) / d) * (t > on + .19)) if t > on else 0.0
def dil(t, i):
    u = t - K["dil"]; on = t - T["dil"]; B = sum(beat(t, q) for q in (T["dil"], T["dil"] + .74)); p = clamp(on / .10); c = hexc("ff5a2a"); s = 1.52 + .10 * u + .02 * B; x, y = 520, 1100; fl = 1 + .06 * wob(t, 7, 3); pw = p * (5.2 + 5.5 * B) * fl; im, a, z = shot("lean", 6 + u * 24, 762, 560, s, x, y)
    pre = 1 - p; o = light(im, z, [(x, y + 10, plane(z, x, y, 1300) + 170, c, pw * .34, 260), (x + 70, y - 215, plane(z, 545, 640, 1300) + 210, hexc("ff7a48"), pw * .95, 270), (300, 700, 1500, hexc("ff9a60"), 1.6 * pre + .5, 520)], amb=.016, flat=.55, sat=.6); o = soft(o * edges(y, s, 842, 120, 220, 560))
    m = word("DIL", 150); k = 1 + .10 * B; M = lay(m, x, y, s=k, anchor=(.5, .5)); g = np.exp(-np.hypot((XX - x) / 1.15, YY - y) / (120 + 40 * B)); skin = (g * p * (.55 + .5 * B))[..., None]
    o = o + skin * hexc("ff3a12") * .60; R = np.clip(rays(M, x, y, 6, .95) * 1.5, 0, 1); o = o + (R * p * (.42 + .5 * B))[..., None] * hexc("ff7a34"); sh = cv2.GaussianBlur(cv2.dilate(M, np.ones((9, 9))), (0, 0), 13); o = o * (1 - (.78 * p * sh)[..., None] * lerp(hexc("30b0ff"), np.ones(3, np.float32), .55)); o = o * (1 - M[..., None] * p) + M[..., None] * p * lerp(hexc("ffdca6"), hexc("fff8ea"), min(1, B)) * (1.05 + .25 * B)                                        # the word is the light, shining through cloth
    for s_, w0, py, hh in (("kya hai tere", T["kya"], 322, 104), ("ke andar?", T["andar"], 1470, 104)):
        e = t - w0
        if e > 0: q = ease(e / .16); o = say(o, s_, hh, 540, py, hexc("ffb98c") * (.62 + .30 * B + .7 * np.exp(-e / .2)), on=e, align=.5, glow=.2 * np.exp(-e / .3) + .12 * B)
    return finish(o, i, .36, .9)

# ---------------------------------------------------------------- 7. chahta kya hai TU? (and the flame goes out)
TUQ = (540, 1212, 228)
def life(t):
    """Height of the last flame, 1 to 0: it shrinks, flutters, lets go."""
    d = K["dead"]; return 0.0 if t >= d else float((.30 + .70 * (1 - ease((t - 13.45) / (d - 13.45)))) * (1 + .20 * wob(t, 12, 8) * ease((t - 13.7) / .4)) * (1 if t < d - .10 else out((d - t) / .10, 2)))
def tu(t, i):
    u = t - K["tu"]; v = life(t); x, y0, hh = TUQ; c = hue(AMB, BLU, .55 * ease((t - 13.9) / .4)); h = 235 * v; fl = lum_of(t, 7, .5); s = 1.30 + .09 * u; im, a, z = shot("tears", 392 + u * 24, 985, 385, s, 540, 640)
    o = light(im, z, [(x, y0 - 20 - h * .5, plane(z, 560, 760, 1300) + 200, c[4], 7.6 * v ** .8 * fl, 330 * (.40 + .60 * v))], amb=.016 * ease(v * 3), flat=.55, sat=.7); o = soft(o * edges(640, s, 842, 120, 220, 385)); f = np.array([985, 385]); P = lambda q: (np.array(q) - f) * s + (540, 640)
    for e in ("irisL", "irisR"):                                                                                    # the flame, tiny, in both eyes
        if v > 0: q = P(mark("tears", 392 + u * 24, e)); pic, al, an = flame(t, max(6, 30 * v), cols=c, seed=7, ss=3); o = add(o, pic * .9, q[0] + 3, q[1] + 7 + 9 * v, .85, None, an)
    m = word("TU?", hh).astype(np.float32) / 255; e = t - T["tu"]; ember = ease((t - K["dead"] + .1) / .15)
    if e > 0: o = wax(o, melt(m, .5 * ease(e / .5), 5, 77, 10, 46), x - m.shape[1] / 2, y0, hexc("ffae58"), (x, y0 - 24, (1.35 * v * fl + .5 * np.exp(-e / .1)) * (1 - ember)), clamp(e / .05), reach=270, base=.05 * (1 - ember), seed=3)
    if ember > 0: o = coal(o, m[:, :], x - m.shape[1] / 2, y0, t, ember * (1 - .35 * ease((t - K["dead"]) / .5)))
    g = t - T["chahta"]
    if g > 0: cc = hexc("ffc07a") * (.95 * v ** .5 * fl + .02); o = say(o, "chahta", 86, 462, 1160, cc, on=g, align=1); o = say(o, "kya hai", 86, 612, 1160, cc, on=t - T["kya2"])
    o = candle(o, t, x, y0 + 6, h, c, seed=7, gust=.5 + (1 - v), glow=.40 * v ** .5) if v > .02 else o
    if t >= K["dead"] - .03: o = smoke(o, t - K["dead"] + .03, x, y0 - 4, seed=5)
    return finish(o, i, .32, .9)
def coal(o, m, x, y, t, a, seed=2, cols=("1a0400", "8a1200", "ff4a10", "ffc070")):
    """A word that has stopped burning: black letters with embers crawling along their edges."""
    h, w = m.shape; x, y = int(round(x)), int(round(y)); d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5); n1, n2 = fbm(w, h, 60, seed), fbm(w, h, 34, seed + 1); q = np.clip(1.15 - d / 13 + (n1 - .5) * 1.5, 0, 1) * (.55 + .45 * np.sin(6.3 * (n2 * 2 + t * .9))) + np.clip((n2 - .60) * 4, 0, 1) * .5 * (.5 + .5 * np.sin(6.3 * (n1 * 3 - t * .7))); q = np.clip(q, 0, 1) * m; col = ramp(q, *cols); R = o[y:y + h, x:x + w]; k = m[..., None]; R *= 1 - k * min(1, a * 3); R += col * k * a; g = cv2.GaussianBlur((q * a)[..., None].repeat(3, 2) * hexc("ff4a10"), (0, 0), 14); R += g * .6; return o
def smoke(o, t, x, y, a=1.0, seed=3, up=1250, strands=260, col=(.66, .64, .64), gust=0.0):
    """What a dead flame leaves: a thin sheet of smoke that shoots up, stays straight for a moment, then folds. Drawn as light piling up where the sheet folds. gust: the breath that blew it out carries the first part sideways."""
    if t <= 0: return o
    n = 1500; age = np.linspace(0, min(t, 2.0), n)[None]; q = np.linspace(-1, 1, strands)[:, None]; hh = up * age * (.62 + .38 * np.minimum(1, age / .35)); T0 = t - age; z = hh / (hh + 300); amp = z ** 1.25 * np.clip(hh / 300, 0, 2.4)
    X = x + q * (1.2 + 26 * z ** 2) + (80 * wob(T0 * 1.0 + q * .11 * z, 1.7, seed) + 46 * wob(T0 * 1.4 + q * .40 * z + 7, 3.1, seed + 1)) * amp + gust * (1 - np.exp(-age * 9)) * np.exp(-T0 * 8); Y = np.broadcast_to(y - hh, X.shape); top = hh[:, -1:]
    f = np.exp(-hh / 640) * np.clip((top - hh) / (.70 * top + 1), 0, 1) ** 1.5 * np.clip(hh / 40, 0, 1) * (.38 + .62 * z) * (top / n) * np.ones_like(X); ok = (X > 1) & (X < W - 2) & (Y > 1) & (Y < H - 2); X, Y, f = X[ok], Y[ok], f[ok]; xi, yi = X.astype(int), Y.astype(int); fx, fy = X - xi, Y - yi; im = sum(np.bincount((yi + b) * W + xi + c, f * (fy if b else 1 - fy) * (fx if c else 1 - fx), W * H) for b in (0, 1) for c in (0, 1)).reshape(H, W).astype(np.float32)
    im = 1 - np.exp(-(cv2.GaussianBlur(im, (0, 0), 1.2) * .72 + cv2.GaussianBlur(im, (0, 0), 5) * .5) * 2.1 * 240 / strands * .30); return o + (im * a)[..., None] * np.array(col, np.float32)
