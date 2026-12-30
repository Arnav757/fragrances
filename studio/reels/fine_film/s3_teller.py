"""Down on his knees, the question, the answer, and the silence after it. 13.7 to 24.98 s."""
from base import *
GOLD, PAPER = rgb("ffb53a"), rgb("ffe9c4")

@lru_cache(maxsize=2)
def soft_dot(r): y, x = np.mgrid[-3 * r:3 * r + 1, -3 * r:3 * r + 1].astype(np.float32); return np.exp(-(x * x + y * y) / (2 * r * r))
def embers(c, t, n, born, src, col, seed=1, up=70, life=1.5, gain=.9):
    """Sparks that leave a moving point and float up. born(j), src(j) give birth time and place."""
    r = np.random.default_rng(seed); P = r.random((n, 6)); b = np.zeros((H // 2, W // 2), np.float32)
    for j in range(n):
        u = t - born(j)
        if not 0 < u < life: continue
        x, y = src(j); q = P[j]; x += (q[0] - .5) * 190 * u + 26 * np.sin(u * (3 + 4 * q[1]) + q[2] * 6); y += -up * (1.3 * q[3] - .2) * u - 40 * u * u * q[4]; d = soft_dot(1 if q[5] < .7 else 2); h = d.shape[0] // 2
        X, Y = int(x / 2), int(y / 2)
        if h <= X < W // 2 - h - 1 and h <= Y < H // 2 - h - 1: b[Y - h:Y + h + 1, X - h:X + h + 1] += d * (1 - u / life) ** 1.4 * min(1, u * 14) * (.5 + .5 * np.sin(u * 30 * q[2] + j)) ** .5
    b = cv2.resize(b + cv2.GaussianBlur(b, (0, 0), 6) * 2.2, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]; c += b * col * gain; return c
def grey(x, keep): l = curve(lum(x), 1.12, -.02)[..., None]; return l * .92 + (x - l * .92) * keep

# ------------------------------------------------ so you get down on your knees
def knees(c, t):
    tk = ws("knees", 6); td = ws("knees", 3); i = 68 - (tk - t) * 30; s = .90; cx = lerp(700, 905, ease((i - 40) / 40)); f = clamp((t - td + .02) / (tk - td)); u = t - tk
    y0 = 470 + 390 * f ** 2.3 + (jolt(u, 34, 4.2, 7) if u > 0 else 0); hgt = 758; im = F32(cam(clip("kneel", i), cx, 421, s * (1 + .035 * np.exp(-max(u, 0) * 6) * (u > 0)), W, hgt, rot=jolt(u, 1.1, 5, 8)))
    im = film(im, 1.42, .88, 1.12, .96, SHEDWB); xs = (np.arange(W, dtype=np.float32) - W / 2) / s + cx; keep = np.clip((xs - 905) / 150, 0, 1)[None, :, None]; im = grey(im, keep * keep * (3 - 2 * keep)) * feather(hgt, W, 26, 40)
    a = int(round(y0)); b = min(H, a + hgt); c[a:b] = im[:b - a]
    L = [((0, 1, 2), 330), ((3, 4, 5), 424)]                                                                 # the line waits above; the picture drops away from under it
    for ids, y in L:
        x = 66
        for j in ids:
            w, q, _ = WT["knees"][j]; k = out((t - q + .04) / .18); fall = 60 * (1 - k) * (-1 if j == 3 else 1)
            if k > 0: put(c, warpm(mask(w, "sans", 96, x, y, "ls", -4), 1, 1, 0, 0, 0, fall * .4), WHITE, k)
            x += int(font("sans", 96).getlength(w + " ") - 4 * (len(w) + 1))
    if u > -.07:                                                                                             # KNEES comes down like a weight
        k = inn((u + .07) / .07, 2); sq = 1 - .34 * np.exp(-max(u, 0) * 13) * np.cos(max(u, 0) * 34) * (u > 0); m = wide("knees", 150, 948, 236); hh = int(236 * sq); m = cv2.resize(m, (948, hh)); yb = int(y0 - 14 - 700 * (1 - k)); y1 = yb - hh
        if yb > 0: q0 = max(0, y1); mm = m[q0 - y1:].astype(np.float32)[..., None] / 255; c[q0:yb, 66:1014] = c[q0:yb, 66:1014] * (1 - mm) + WHITE * mm
    if u > 0: c[:] = split(c, 9 * np.exp(-u * 14)) * (1 + .35 * np.exp(-u * 18))
from s2_mirror import wide

# ------------------------------------------------ how does my story end?
PEN = (ws("story", 3) - .06, 17.55)
@lru_cache(maxsize=2)
def script():
    m = mask("story", "ink", 520, 560, 610, "mm"); cols = np.where(m.max(0) > 40)[0]; x0, x1 = cols[0], cols[-1]; ys = np.array([(np.argmax(m[:, x] > 90) + (H - np.argmax(m[::-1, x] > 90))) / 2 if m[:, x].max() > 90 else np.nan for x in range(W)]); g = ~np.isnan(ys)
    top = np.interp(np.arange(W), np.where(g)[0], ys[g]); return m, x0, x1, top + 70 * np.sin(np.arange(W) / 17.0)
def ask(c, t):
    i = (t - 15.62) * 30; u = (t - 15.62) / 2.8; m, x0, x1, tip = script(); p = clamp((t - PEN[0]) / (PEN[1] - PEN[0])); p = p * .6 + ease(p) * .4; px = x0 + (x1 - x0) * p; fl = 1 + .06 * np.sin(t * 31) * np.sin(t * 17)
    s = 1.12 + .07 * ease(u); hgt = 960; im = F32(cam(clip("plead", i), 745, 421, s, W, hgt, 560, 480)); lit = ease((t - PEN[0]) / .9)
    im = film(im, 1.55, .86, 1.12, .95, SHEDWB); im = grey(im, .12 + .10 * lit) * (1 + lit * .16 * (fl - .9) * 5 * np.array([.55, .9, 1.25], np.float32)) * feather(hgt, W, 200, 150, 60, 60); c[640:640 + hgt] = im
    x = 66
    for w, q, _ in WT["ask"]:
        k = out((t - q + .04) / .2)
        if k > 0: put(c, mask(w, "sans", 96, x, 292, "ls", -4), WHITE, k)
        x += int(font("sans", 96).getlength(w + " ") - 4 * (len(w) + 1))
    x = 66
    for j in (0, 1, 2):
        w, q, _ = WT["story"][j]; k = out((t - q + .05) / .3)
        if k > 0: put(c, warpm(mask(w, "felli", 132, x, 436, "ls"), 1, 1, 0, 0, 0, 16 * (1 - k)), PAPER, k, .15)
        x += int(font("felli", 132).getlength(w + " "))
    if p > 0:                                                                                                # the word writes itself in light
        r = np.clip((px - np.arange(W, dtype=np.float32)) / 26 + .5, 0, 1)[None]; hot = np.exp(-np.clip(px - np.arange(W, dtype=np.float32), 0, None) / 150)[None, :, None]; mm = (m.astype(np.float32) / 255 * r)[..., None]
        g = cv2.resize(cv2.GaussianBlur(cv2.resize(mm, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), 9), (W, H))[..., None]; c += g * GOLD * (.55 + .5 * (1 - p)) * fl; c[:] = c * (1 - mm) + mm * (GOLD * (1 - hot * .7) + (PAPER * 1.25) * hot * .7)
        if p < 1:
            yy, xx = np.ogrid[:H, :W]; ty = tip[int(clamp(px, 0, W - 1))]; d = np.hypot(xx - px, yy - ty).astype(np.float32); c += (np.exp(-d / 9) * 1.6 + np.exp(-d / 70) * .34)[..., None] * PAPER
        n = 150; B = lambda j: PEN[0] + (PEN[1] - PEN[0]) * j / n; xj = lambda j: x0 + (x1 - x0) * ((lambda q: q * .6 + ease(q) * .4)(j / n)); embers(c, t, n, B, lambda j: (xj(j), tip[int(clamp(xj(j), 0, W - 1))]), GOLD, 4)
    w, q, _ = WT["story"][4]; k = out((t - q + .05) / .3)
    if k > 0: put(c, warpm(mask(w, "felli", 230, 70, 1500, "ls"), 1, 1, 0, 0, 0, 18 * (1 - k)), PAPER, k, .2)
    c *= ease((t - 15.62) / .10) * (1 - ease((t - 18.26) / .16))

# ------------------------------------------------ why are you asking me?
BX, BY, BH = 250, 540, 842
WHY = [("why", 150), ("are", 128), ("you", 140), ("asking", 118), ("me?", 200)]
def answer(c, t):
    i = min(142, 121 - (ws("why", 4) - t) * 30); u = (t - 18.42) / 3.4; z = 1.0 + .05 * u; im = F32(cam(clip("faces", i), 790, 421, z, W, BH)); im = film(im, 1.42, .84, 1.10, 1.02, SHEDWB)
    hits = [ws("why", j) + .30 for j in range(5)]; hx, hy = 250., 330.; yy, xx = np.mgrid[:BH, :W].astype(np.float32); d = np.hypot(xx - hx, yy - hy); live = [t - q for q in hits if t > q]
    if live and min(live) < .8:                                                                              # every word lands on him
        o = np.zeros_like(d)
        for v in live: r = 950 * v; o += 15 * np.exp(-4.5 * v) * np.sin((d - r) / 20) * np.exp(-((d - r) / 95) ** 2)
        q = o / (d + 1e-3); im = cv2.remap(im, xx + (xx - hx) * q, yy + (yy - hy) * q, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    side = np.clip((xx - 470) / 170, 0, 1); side = side * side * (3 - 2 * side); wash = sum(.2 * np.clip((1050 * v - d) / 130, 0, 1) for v in live) if live else 0
    im = grey(im, np.maximum(side, wash)[..., None]); im *= feather(BH, W, 36, 44); c[BY:BY + BH] = im; x = 66
    for j, (w, q, _) in enumerate(WT["oldman"]):
        k = out((t - q + .05) / .28)
        if k > 0: put(c, warpm(mask(w.replace("...", "\u2026"), "fell", 104, x, 440, "ls"), 1, 1, 0, 0, 0, 14 * (1 - k)), PAPER, k)
        x += int(font("fell", 104).getlength(w.replace("...", "\u2026") + " "))
    for j, (w, sz) in enumerate(WHY):
        v = (t - ws("why", j) + .06) / (.36 if j < 4 else .36)
        if v <= 0 or (v >= 1.12 and j < 4): continue
        k = clamp(v); k = k * .55 + ease(k) * .45; x = lerp(716, 306, k) if j < 4 else lerp(716, 452, out(v, 3)); y = BY + lerp(440, 338, k) - 46 * np.sin(np.pi * k) + (0, -58, 74, -104, 0)[j] * np.sin(np.pi * k); g = lerp(.30, 1, out(v * 1.5, 2)); a = min(1, v * 5) * (1 - ease((v - .86) / .26) if j < 4 else 1 - ease((t - 21.74) / .12))
        m = mask(w, "fell", sz, 540, 960, "mm"); put(c, warpm(m, g, g, 540, 960, x - 540, y - 960, -7 * (1 - k) if j < 4 else 0), PAPER, a, .5)
    if t > 21.5: c *= 1 - ease((t - 21.66) / .22)

# ------------------------------------------------ silence
def tears(c, t):
    u = t - 21.95; i = 430 + max(0, u) * 15; z = 1.33 + .10 * ease(u / 2.6); hgt = 1180; q = np.array([838., 421.]); im = F32(cam(clip("tears", min(i, 467)), q[0], q[1], z, W, hgt, 540, 590)); im = film(im, 1.46, .86, 1.12, .98, SHEDWB)
    c[250:250 + hgt] = bloom(im * feather(hgt, W, 230, 250, 60, 60), .25, .7); c *= ease(u / .30); s = "it's your story."; f = font("felli", 84); x = 540 - f.getlength(s) / 2
    for j, ch in enumerate(s):
        k = ease((t - 22.90 - j * .045) / .28)
        if k > 0 and ch != " ": put(c, mask(ch, "felli", 84, int(x + f.getlength(s[:j])), 1500, "ls"), PAPER, k * .95)
_BIG = None
def dive(c, t):
    """Into the light in his eye. There is a boy in there."""
    global _BIG
    if _BIG is None: _BIG = F32(cv2.imread(str(WD / "eye_x4.png")))
    u = clamp((t - EYE) / (BURST - EYE)); s0 = 1.43; s = s0 * np.exp(np.log(235 / s0) * u ** 1.75); e = np.array(json.loads((WD / "eye.json").read_text())["iris"]); q = np.array([838., 421.]); k = ease(u * 1.7); ox, oy = lerp(540 + (e[0] - q[0]) * s0, 540, k), lerp(840 + (e[1] - q[1]) * s0, 960, k)
    im = film(F32(cam(clip("tears", 467), e[0], e[1], s, W, H, ox, oy)), 1.46, .86, 1.12, .98, SHEDWB); yy, xx = np.ogrid[:H, :W]
    if s > 2.4:
        b = film(cam(_BIG, _BIG.shape[1] / 2, _BIG.shape[0] / 2, s / 4, W, H, ox, oy), 1.46, .86, 1.12, .98, SHEDWB); m = np.clip((np.minimum(150 - np.abs((xx - ox) / s), 100 - np.abs((yy - oy) / s))) / 14, 0, 1).astype(np.float32)[..., None] * ease((s - 2.4) / 1.4); im = im * (1 - m) + b * m
    fr = 1 - ease(u * 3); m = np.clip(np.minimum(yy - 250, 1430 - yy) / 240, 0, 1).astype(np.float32)[..., None]; m = m * m * (3 - 2 * m); c[:] = im * (m * fr + 1 - fr)
    r = 6.2 * s; k = clamp(r / 1150)
    if r > 14:
        import s4_burst as B; g = max(.02, k); p = B.rays(ox, oy + 40 * g, B.ORANGE, B.ORANGE * .86, t); B.paste(p, "06", (420, 760), ox, oy + 70 * g, 1.10 * g * (1 + .05 * (t - BURST)), 3 * np.sin(t * 5), edge=CREAM, boil=int(t * 10))
        d = np.hypot(xx - ox, yy - oy).astype(np.float32); m = np.clip((r - d) / (3 + r * .08) + .5, 0, 1)[..., None]; c[:] = c * (1 - m) + p * m
    v = np.log(s / (s0 * np.exp(np.log(235 / s0) * clamp(u - .053) ** 1.75)))
    if v > .03: c[:] = zoomblur(c, min(.22, v * .45), ox, oy)
SCENES = [(13.7, 15.62, knees), (15.62, 18.42, ask), (18.42, 21.9, answer), (21.95, EYE, tears), (EYE, BURST, dive)]
