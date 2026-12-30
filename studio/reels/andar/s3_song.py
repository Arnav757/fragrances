"""The song half. TUM SAATH HO / YA NA HO, KYA FARQ HAI, BEDARD THI ZINDAGI, BEDARD HAI, AGAR TUM SAATH HO."""
from pearl import *
S = C.SONG
line = lambda o, tx, h, x, y, t, t0, col, an=0, a=1.0, wt=600, rise=22, d=.20, glow=0.0: stamp(o, word(tx, h, "it", wt=wt), x, y + (1 - out((t - t0) / d, 3)) * rise, col, a * out((t - t0) / d, 3), anchor=(an, 1), blur=4 * (1 - out((t - t0) / d, 3)), glow=glow) if t > t0 else o
def row(o, t, h, cx, y, ws, a=1.0, gap=.30, **k):
    """Words on one centred line, each arriving at its own time."""
    m = [word(w, h, "it").shape[1] for w, _ in ws]; g = gap * h; x = cx - (sum(m) + g * (len(m) - 1)) / 2
    for (w, t0), q in zip(ws, m): line(o, w, h, x, y, t, t0, CREAM, a=a, **k); x += q + g
    return o
# ---------------------------------------------------------------- the man and the boy; then only the man
TY0, TY1 = 440, 1400
def here(t): k = int((t - S["yana"]) * 30); return 1.0 if k < 0 else (0, 0, .9, .9, 0, .7, .7, .5)[k] if k < 8 else 0.0
def two(t, i):
    h = TY1 - TY0; u = t - C.DROP; z = 1 + .010 * u; ka, kb = 14 + u * 24, 6 + u * 24; fa, fb = follow("stern1", ka, w=8), follow("smile", kb, w=8); p = here(t); v = max(0, t - S["yana"]); dim = 1 - .34 * ease(v / 1.5)
    A, aa = shot("stern1", ka, fa[0], fa[1], 1.36 * z, h, 258, 436); B, ab = shot("smile", kb, fb[0], fb[1], .95 * z, h, 816, 440); la, lb = lum(A), lum(B)
    man = F.film(A, 1.13 * lerp(1, .78, 1 - dim), .92, 1.14, .55, np.array([1.22, 1.03, .86], np.float32)); boy = F.film(B, 1.50, .88, 1.06, 1.0, F.ROOMWB); room = ramp(tone(la, .9, 1.1), "#04060a", "#1a222c", "#5d6c78") * .8; wall = F.film(B, 1.45, .92, 1.1, 1.0, F.ROOMWB) * vig(h, W, .75, .74, .42) * dim
    m = 1 - sm((XX[:h] - 440) / 230)[..., None]; pic = room * m + wall * (1 - m); pic = pic * (1 - aa) + man * aa; pic = pic * (1 - ab) + boy * ab * p; f = np.exp(-u * 7); pic = pic * (1 + 2.6 * f) + .5 * f ** 2; o = window(black(), pic, TY0, TY1)
    row(o, t, 126, 540, 398, (("tum", S["tum"]), ("saath", S["tum"] + .42), ("ho", S["tum"] + .98)), a=1 - .45 * ease((v - .05) / .4))
    for tx, t0, y in (("ya", S["yana"], 748), ("na", S["yana"] + .34, 916), ("ho", S["yana"] + .72, 1092)): line(o, tx, 122, 850, y, t, t0, CREAM, .5, a=1.0 if p < .05 else 0.0, d=.12)
    return finish(o, i, .30 + .5 * f, .85, .62, 34, (.75, .95, 1.2))
# ---------------------------------------------------------------- one face, two people
@lru_cache(maxsize=400)
def eyes(n, k):
    P = [(mark(n, k + d, "eyeL"), mark(n, k + d, "eyeR")) for d in range(-6, 7, 2)]; a, b = np.mean([p[0] for p in P], 0), np.mean([p[1] for p in P], 0); return (a + b) / 2, float(np.linalg.norm(b - a)), float(np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])))
def level(n, k, D, h, oy, z=1.0):
    """The face, its eyes level, D px apart and centred on x = 540; the film frame's own left edge melts away."""
    m, d, an = eyes(n, round(k)); s = D / d * z; im, a = shot(n, k, m[0], m[1], s, h, 540, oy, rot=an); x0 = 540 - m[0] * s; e = sm((XX[:h] - x0 - 14) / 190)[..., None] if x0 > -14 else 1.0; return im, a * e
def farq(t, i):
    y0, y1 = 384, 1330; h = y1 - y0; u = t - C.CUT["farq"]; z = 1 + .012 * u; A, aa = level("plea", 62 + u * 24, 176, h, 402, z); B, ab = level("grin", 9 + u * 24, 176, h, 402, z); la, lb = lum(A), lum(B); c = ease((u - 2.35) / 1.15)
    L = ramp(tone(la, 1.14, .92, 1.22, .35), "#02040b", "#12305e", "#5f9be0", "#eaf5ff") * (aa * .92 + .08 * (1 - aa)); Rr = ramp(tone(lb, 1.55, .95, 1.2, .35), "#0b0201", "#6b120a", "#ec5128", "#fff0d8") * (ab + .34 * (1 - ab)); g1 = ramp(tone(la, 1.16, .95, 1.2, .35), "#040405", "#4a4a4c", "#b9b7b4", "#fffdf8") * (aa * .95 + .05 * (1 - aa)); g2 = ramp(tone(lb, 1.45, .95, 1.2, .35), "#040405", "#4a4a4c", "#b9b7b4", "#fffdf8") * (ab + .10 * (1 - ab))
    L = lerp(L, g1, c); Rr = lerp(Rr, g2, c); xs = lerp(1130, 540, ease((u - .10) / .55)) + 150 * np.sin(np.clip((u - .95) / 1.5, 0, 1) * 2 * np.pi) * -1; q = sm((XX[:h] - xs) / 3 + .5)[..., None]; pic = L * (1 - q) + Rr * q
    pic += (np.exp(-((XX[:h] - xs) / 2.4) ** 2) * .9 + np.exp(-np.abs(XX[:h] - xs) / 26) * .16)[..., None] * hexc("fff3e0") * (1 - c); pic *= vig(h, W, .55, .5, .42); o = window(black(), pic, y0, y1); f = np.exp(-u * 12); o *= 1 + .9 * f
    big = word("FARQ", 318); bx, by = 540 - big.shape[1] / 2, 1176; off = 30 * (1 - c); left = 1 - sm((XX - xs) / 2 + .5); e = out((t - S["farq"]) / .16, 3); yt = by - 4
    if e > 0:
        cl, cr = lerp(hexc("8fc0f5"), WHITE, c), lerp(hexc("ff6a3c"), WHITE, c); k = dict(anchor=(0, 0), blur=7 * (1 - e)); stamp(o, big, bx, yt - off + (1 - e) * 50, cl, e, mul=left, **k); stamp(o, big, bx, yt + off - (1 - e) * 50, cr, e, mul=1 - left, **k)
    line(o, "kya", 104, bx - 46, 1398, t, S["kya"], CREAM, 1); line(o, "hai", 104, bx + big.shape[1] + 46, 1398, t, S["hai1"], CREAM, 0); return finish(o, i, .28, .85, .64, 28, (.85, .95, 1.15))
# ---------------------------------------------------------------- the word stands, everything else is thrown at it
CUTS = [("gasp", 22, 0), ("stern2", 126, 1), ("plead", 44, 0), ("smile", 60, 2), ("tears", 470, 0), ("stern1", 60, 1), ("plead", 14, 0), ("smile", 150, 2), ("gasp", 46, 0), ("weary", 98, 1), ("plead", 60, 0), ("smile", 110, 2), ("tears", 540, 0), ("stern2", 140, 1), ("gasp", 30, 0), ("tears", 600, 0)]
BY0, BY1, STEP = 336, 1346, 7
def burst(t, i):
    k = round((t - C.CUT["burst"]) * 30); j, e = divmod(max(k, 0), STEP); n, i0, sty = CUTS[min(j, len(CUTS) - 1)]; h = BY1 - BY0; r = np.random.default_rng(j + 3); f = follow(n, i0 + 3, w=6); L = C and mark(n, i0 + 3, "top"), mark(n, i0 + 3, "chin"); fh = float(np.linalg.norm(np.array(L[0]) - np.array(L[1]))); p = np.exp(-e * .75)
    s = min(500 / fh, 1.75) * (1 + .16 * p + .012 * e); sh = clip(n, i0).shape[0]; oy = hold(690, s, f[1], sh, h); ox = 540 + r.uniform(-40, 40); im, a = shot(n, i0 + e * .8, f[0], f[1], s, h, ox, oy); y00 = oy - f[1] * s; a = a * crown(h, ox, oy - 40 * s, fh * s, y00) if y00 > 4 else a; l = lum(im); red, ink = hexc("e01914"), hexc("050304")
    if sty == 0: bg, man, col = np.zeros((h, W, 3), np.float32) + ink, ramp(tone(l, 1.7, .92, 1.25, .34), "#070101", "#6e0906", "#ee2a1c", "#ffe9dc"), WHITE
    elif sty == 1: bg, man, col = np.zeros((h, W, 3), np.float32) + red * .92, ramp(tone(l, 1.6, .95, 1.35, .36), "#040405", "#3c3b3d", "#c2bfbc", "#ffffff"), ink
    else: bg, man, col = np.zeros((h, W, 3), np.float32) + hexc("f1ece4"), ramp(tone(l, 1.6, .95, 1.4, .36), "#060304", "#5c0a08", "#d92a1f", "#ffe7dc"), red
    big = fit("BEDARD", 1016); M = np.zeros((H, W), np.float32); y = 246; M[y:y + big.shape[0], 32:32 + big.shape[1]] = big / 255.; mw = M[BY0:BY1, :, None]; pic = bg * (1 - mw) + col * mw; pic = pic * (1 - a) + man * a
    if e < 2: pic = F.zoomblur(pic, .10 * p, 540, 660); pic = F.split(pic, 9 * p)
    o = black(); o[BY0:BY1] = pic; top = M[:BY0, :, None]; o[:BY0] = o[:BY0] * (1 - top) + (WHITE if sty != 2 else red) * top; o = o * (1 + .8 * p) if e < 2 else o
    line(o, "thi zindagi", 112, 540, 1548, t, S["zindagi"], CREAM, .5, d=.12); return finish(o, i, .20, .9, .72, 26, (.55, .7, 1.3))
def crown(h, cx, ey, fh, y0):
    """Mask for a head whose top was outside the film frame: a soft dome over the eyes, opening into the shoulders below them."""
    y, x = YY[:h], XX[:h]; ry = max(60, ey - y0 - 6); rx = .60 * fh + np.clip(y - ey, 0, None) * 2.2; d = np.sqrt(((x - cx) / rx) ** 2 + (np.clip(ey - y, 0, None) / ry) ** 2); return (1 - sm((d - .80) / .20))[..., None]
def hold(oy, s, cy, sh, h): return clamp(oy, h - (sh - cy) * s, cy * s) if sh * s >= h else h - (sh - cy) * s
# ---------------------------------------------------------------- and then nothing moves
def still(t, i):
    u = t - C.CUT["still"]; y0, y1 = 620, 1260; h = y1 - y0; k = min(584.5 + (t - C.CUT["still"]) * 15.4, 639); s = .80 + .012 * u; im = cam(clip("tears", k), 1146 - 6 * u, 421, s, W, h, 540, h / 2); x = F.film(clean(F32(im)), 1.28, .88, 1.10, .72, np.array([1.10, 1.0, .95], np.float32)); x = x * vig(h, W, .55, .48, .45); fade = ease((u - .10) / .5)
    o = window(black(), x * fade, y0, y1); line(o, "bedard", 92, 1024, 910, t, S["hai"], CREAM, 1, a=.92, d=.6, rise=0); line(o, "hai", 92, 1024, 1040, t, S["hai"] + .85, CREAM, 1, a=.92, d=.6, rise=0); return finish(o, i, .26, .95, .62, 30, (.8, .95, 1.15), fade=1 - ease((u - 3.42) / .11))
# ---------------------------------------------------------------- both of them, folded back into the pearl
FOLD, REST = C.CUT["end"] + 2.05, C.CUT["end"] + 3.45
def end(t, i):
    u = t - C.CUT["end"]; k = clamp(20 + u * 24, 0, 210); im = F.film(clean(F32(clip("bath", k))[:1030]), 1.42, .90, 1.08, .92, F.ROOMWB); v = 1 - ease((t - FOLD) / (REST - FOLD)); o = black(); q = v ** 1.9; roll = ease((t - C.VOICE["again"][2] - .82) / .75); R1 = lerp(176, 55, roll); R = R1 * (1700 / R1) ** q; s = 1080 / 1856 * (1 + .02 * u); fy = 1190 + 40; cy = lerp(fy - R, 905, ease(v * 1.35)) if v < 1 else 905
    fin = ease((u + .02) / .5); see = bulge(im, 928, 515, 1120, ease((v - .30) / .62), R / s, soft=46 * (1 - ease((v - .30) / .45)), dark=150 * (1 - ease((v - .25) / .6))); a = ease((1 - v) / .5); glass = 1 - .96 * ease((t - REST - .05) / .7)
    L = [word(c, 110) for c in "FRMA"]; gap = 46; tot = 110 + sum(m.shape[1] for m in L) + 4 * gap; x0 = 540 - tot / 2; px = lerp(540, x0 + L[0].shape[1] + gap + 55, roll)
    if v >= .999: pic = cam(im, 928, 515, s, W, 1920, 540, 905, border=cv2.BORDER_CONSTANT); o = pic * fin
    else:
        if v < .5: c = im[::16, ::16].reshape(-1, 3).mean(0); d = np.sqrt(((XX - px) / (R * 1.45)) ** 2 + ((YY - cy - R) / (R * np.where(YY > cy + R, .34, .13))) ** 2); o += (np.exp(-d ** 2 * 1.3) * (1 - v * 2) * .4 * glass)[..., None] * c
        draw(o, px, cy, R, reflect=.45 * ease((.35 - v) / .3), floor_y=cy + R, k=glass if a > .02 else 1.0, inside=see, light=.85 * a, roll=5.94 + 3.0 * roll)
    if v >= .6: g = clamp((v - .6) / .3); line(o, "agar tum", 102, 402, 830, t, S["agar"], CREAM, .5, a=g, d=.35); line(o, "saath ho", 102, 402, 976, t, S["saath"], CREAM, .5, a=g, d=.35)
    w0 = C.VOICE["again"][2]; g = 1 - ease((t - w0 - .82) / .25)
    for tx, t0, x in (("andar", w0 + .06, 0), ("kya", w0 + .35, 1), ("hai?", w0 + .45, 2)):
        ws = [word(z, 76, "it").shape[1] for z in ("andar", "kya", "hai?")]; line(o, tx, 76, 540 - (sum(ws) + 48) / 2 + sum(ws[:x]) + 24 * x, 1424, t, t0, CREAM, 0, a=g)
    if roll > 0:
        xs = [x0, x0 + L[0].shape[1] + gap + 110 + gap]; xs += [xs[1] + L[1].shape[1] + gap]; xs += [xs[2] + L[2].shape[1] + gap]
        for m, x, dl in zip(L, xs, (.30, .06, .0, -.05)): e = ease((roll - .25 - dl * .6) / .5); stamp(o, m, x, 1190 + 40, PEARL, e * .95, anchor=(0, 1), blur=3 * (1 - e))
    return finish(o, i, .30, .85, .62, 30, (.8, .95, 1.15))
