"""KISE CHAHIYE / MAN KA SONA / AANKH KI MOTI: three selves say his line; the last word loses its O."""
from pearl import *
WY0, WY1 = 500, 1364; WH = WY1 - WY0
def hold(oy, s, cy, sh, h=WH):
    """Keep the picture covering the window from top to bottom."""
    return clamp(oy, h - (sh - cy) * s, cy * s)
def setup():
    for t in ("KISE",): fit(t, 500)
    fit("CHAHIYE?", 500); fit("SONA", 610)
# ---------------------------------------------------------------- KISE CHAHIYE?
def kise(t, i):
    n, k = C.lips("kise", t); f = follow(n, k); s = 1.17 + .05 * t / 1.5; w1, w2 = C.W["KISE"], C.W["CHAHIYE"]; oy = hold(440, s, f[1], 1068); im, a = shot(n, k, f[0], f[1], s, WH, 335, oy)
    l = lum(im); hit = np.exp(-max(0, t - w1) * 11) * (t > w1) * .5 + np.exp(-max(0, t - w2) * 11) * (t > w2) * .35
    man = ramp(tone(l, 1.32 + hit, .95, 1.14, .34), "#020203", "#4b4c50", "#c9c8c6", "#fffdf8"); back = ramp(tone(l, .75, 1.1), "#030304", "#26272b", "#7d7d80") * vig(WH, W, .9, .30, .45)
    beam = (np.exp(-(((XX[:WH] - 330) / 330) ** 2 + ((YY[:WH] - 330) / 420) ** 2)) * .075)[..., None]; pic = (back + beam) * (1 - a) + man * a; o = window(black(), pic, WY0, WY1); A = np.zeros((H, W), np.float32); A[WY0:WY1] = a[..., 0]; keep = 1 - A
    x0 = 556; m1 = fit("KISE", 500); m2 = fit("CHAHIYE?", 500); top = 346
    if t >= w1:
        u = (t - w1) * 30; e = out(u / 5, 3); stamp(o, m1, x0 + 250, top + m1.shape[0], WHITE, min(1, .55 + u / 3), s=1 + .22 * (1 - e), blur=9 * (1 - e), anchor=(.5, 1), mul=keep)
    if t >= w2:                                                                                                              # the letters come up out of the line, one frame apart
        L = [word(c, round(m2.shape[0] - 4)) for c in "CHAHIYE?"]; g = (500 - sum(q.shape[1] for q in L)) / 7; x = x0; y = top + m1.shape[0] + 26; gate = keep * (YY > y - 6)
        for j, q in enumerate(L): u = (t - w2) * 30 - j * 1.05; e = out(u / 6, 3); (u > 0) and stamp(o, q, x, y + (1 - e) * q.shape[0] * .9, WHITE, min(1, u / 2), sx=1, mul=gate); x += q.shape[1] + g
    return finish(o, i, .17, 1.0, .74, 24, (.92, .96, 1.12))
# ---------------------------------------------------------------- MAN KA SONA
@lru_cache(maxsize=1)
def lava():
    r = np.random.default_rng(5); n = sum(cv2.resize(r.random((H // d + 2, W // d + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * q for d, q in ((190, .5), (80, .3), (34, .2))); return (n - n.mean()) / n.std()
@lru_cache(maxsize=1)
def dust():
    r = np.random.default_rng(9); n = 90; return dict(x=r.uniform(-60, W + 60, n), y=r.uniform(WY0, WY1 + 260, n), v=r.uniform(70, 330, n), s=r.uniform(1.3, 5.2, n) ** 1.05, p=r.uniform(0, 6.3, n), b=r.uniform(.25, 1, n), w=r.uniform(6, 30, n))
def motes(o, t, a, col, y0=WY0 - 120, y1=WY1 + 40):
    d = dust(); g = np.zeros((H // 2, W // 2), np.float32); g2 = g.copy()
    for x, y, v, s, p, b, w in zip(*(d[k] for k in "xyvspbw")):
        Y = y0 + (y - v * t - y0) % (y1 - y0 + 200); X = x + w * np.sin(t * 2.2 + p); e = b * (.55 + .45 * np.sin(t * 7 + p)); (cv2.circle(g2 if s > 3.6 else g, (int(X * 4), int(Y * 4)), int(s * 8), float(e), -1, cv2.LINE_AA, 3))
    q = cv2.GaussianBlur(g, (0, 0), .7) + cv2.GaussianBlur(g2, (0, 0), 3.0) * .55; return o + cv2.resize(q, (W, H))[..., None] * col * a
def sona(t, i):
    n, k = C.lips("sona", t); f = follow(n, k); s = 1.10 + .035 * (t - 1.5); oy = hold(446, s, f[1], 1068); im, a = shot(n, k, f[0], f[1], s, WH, 214, oy); l = lum(im); w0, w1 = C.W["MAN"], C.W["SONA"]
    hx, hy = 262, WY0 + 800; R = 40 + 150 * ease((t - w0) / .36) + 1700 * inn((t - w1) / .46, 1.7); D = np.hypot((XX - hx) * .92, YY - hy) + lava() * (15 + .028 * R); fl = sm((R - D) / 130); edge = np.exp(-((R - 50 - D) / 62) ** 2) * (R > 60)
    cold = ramp(tone(l, 1.35, 1.0, 1.1, .3), "#020203", "#34363a", "#a9aaac", "#f4f2ee"); man = ramp(tone(l, 1.42, .95, 1.12, .36), "#0d0500", "#7a3f04", "#e29a1c", "#ffdb74", "#fffbe6"); wall = ramp(tone(l, 1.5, 1.0), "#080300", "#4a2502", "#b06d0c", "#f0b84a") * vig(WH, W, .75, .36, .55)
    P = lambda x, y: cv2.GaussianBlur(x, (0, 0), 1) if y else x; dark = cold * (.35 * (1 - a) + .92 * a); lit = wall * (1 - a) + man * a; q = fl[WY0:WY1, :, None]; o = window(black(), dark * (1 - q) + lit * q + (edge[WY0:WY1, :, None] * hexc("ffcf66") * .38), WY0, WY1); A = np.zeros((H, W), np.float32); A[WY0:WY1] = a[..., 0]
    m = fit("SONA", 610); x, y = 437, 684; e = out((t - w1) / .5, 3); gr = np.clip((YY[:, :, None] - y) / m.shape[0], 0, 1); sheen = np.exp(-(((XX - (300 + 1500 * ((t - w1) / .62))) + (YY - 900) * .35) / 95) ** 2)[..., None]
    metal = hexc("fff3c4") * (1 - gr) + hexc("f2a51e") * gr + sheen * .9; body = np.zeros((H, W), np.float32); h, w = m.shape; body[y:y + h, x:x + w] = m / 255.; under = cv2.GaussianBlur(body, (0, 0), 16) * fl; o *= 1 - (under * .55 * (1 - A))[..., None]
    b = (body * fl * (1 - A))[..., None]; o = o * (1 - b) + metal * b; rimm = (np.clip(body - np.roll(np.roll(body, 3, 0), 2, 1), 0, 1) * fl * (1 - A))[..., None]; o += rimm * .5
    for tx, tw, px in (("mann", w0, 452), ("ka", C.W["KA"], 452 + word("mann", 96, "it").shape[1] + 34)): u = out((t - tw) / .16, 3); stamp(o, word(tx, 96, "it"), px, 520 + (1 - u) * 18, CREAM, u, blur=3 * (1 - u))
    o = motes(o, t, .95 * sm((t - w1 - .05) / .3), hexc("ffd06a")); return finish(o, i, .42 + .5 * np.exp(-((t - w1 - .3) / .12) ** 2), .8, .62, 34, (.45, .85, 1.35))
# ---------------------------------------------------------------- AANKH KI MOTI
OX, OY, OR = 405, 1402, 104                                                                                                  # the O of MOTI
def moti(t, i, pearl=True):
    n, k = C.lips("aankh", t); k = min(k, 639); f = follow(n, min(k, 628)); s = 1.085 + .04 * (t - 2.5); oy = hold(462, s, f[1], 842); im, a = shot(n, k, f[0], f[1], s, WH, 418, oy); l = lum(im)
    man = ramp(tone(l, 1.5, .92, 1.15, .34), "#01040a", "#12344d", "#6fa3bb", "#eef8fb"); back = ramp(tone(l, 1.0, 1.1), "#01040a", "#0a2436", "#2c5c74", "#8fc0cf") * vig(WH, W, .8, .52, .42)
    skin = F.film(im, 1.35, .95, 1.05, .8, F.SHEDWB); pic = back * (1 - a) + (man * .72 + skin * man * .55) * a; g = sm((YY[:WH] - 520) / 300)[..., None]; pic = pic * (1 - .80 * g) * (1 - g * np.array([0, .16, .36], np.float32)); o = window(black(), pic, WY0, WY1); w = C.W
    return letters(o, t, pearl=pearl)
def letters(o, t, dy=0.0, pearl=True):
    w = C.W
    for tx, tw, y in (("aankh", w["AANKH"], 640), ("ke", w["KI"], 776)): u = out((t - tw) / .18, 3); stamp(o, word(tx, 96, "it"), 690, y + (1 - u) * 20 + dy, PEARL, u, blur=3 * (1 - u))
    for c, tw, cx in (("M", w["MOTI"], 150), ("T", w["TI"], 672), ("I", w["TI"] + .05, 925)): u = out((t - tw) / .17, 3); stamp(o, word(c, 336), cx, OY + 168 + dy + (1 - u) * 60, PEARL, min(1, u * 1.3), blur=6 * (1 - u), anchor=(.5, 1))
    if pearl and t > w["MOTI"]:
        u = t - w["MOTI"] - .02; z = spring(u, 2.6, 9); q = max(0, t - 3.36); sh = 5 * min(1, q / .2) * np.sin(t * 74) * (t < C.FALL); draw(o, OX + sh, OY + dy, max(2, OR * z), light=1.0, roll=1.2 * t, screen=.5, scol=(1.0, .86, .62))
    return o
def moti_f(t, i): return finish(moti(t, i), i, .34, .85, .66, 30, (1.25, .95, .70))
