"""20.75 to 39.8. "Listen again". Then she sings, and he writes it on the glass from his side."""
from scene import *
from s1_hook import breath
Z, L1, L2, L3 = {}, {}, {}, {}
def fit(text, maxw, y, seed, top=999, x=540):
    """Finger writing, as large as the width allows."""
    _, w = pen(text, 100, 0, 0, seed=seed); size = min(top, 100 * maxw / w); return pen(text, size, x, y, seed=seed)[0], size
def split(S, r, M, parts, seed=0):
    """Write strokes in groups, each group over its own time: parts = [(share of the length, t0, t1)]."""
    tot = sum(length(s) for _, s in S); o = []; acc = 0; k = 0; groups = [[] for _ in parts]; lim = np.cumsum([p[0] for p in parts]) * tot
    for q in S:
        while k < len(parts) - 1 and acc + length(q[1]) * .5 > lim[k]: k += 1
        groups[k].append(q); acc += length(q[1])
    for g, (_, a, b) in zip(groups, parts):
        if g: o += write(M, g, r, a, b, seed=seed, soft=3)
    return o
def halo(M, x, y, rx, ry, t0, t1, seed, edge=.09):
    d = np.sqrt(((XX - x) / rx) ** 2 + ((YY - y) / ry) ** 2) + (noise(150, seed) - .5) * .16 + (noise(36, seed + 1) - .5) * .035; on = d < 1; p = sm((1 - d) / edge); M.t[on] = np.minimum(M.t[on], (t0 + (t1 - t0) * np.clip(d, 0, 1) ** .8)[on]); M.p = np.maximum(M.p, p.astype(np.float32))
HX, HY, HS = 540, 655, 19.6
def setup():
    # --- listen again, then a palm on the other side
    K = Marks(); w = C.W_["listen"]
    for n, (_, m) in enumerate(words(["listen", "again"], 158, 540, 900)): evaporate(K, m, w[n][1] + .06, spread=.38, seed=n + 60, soft=2)
    D = [drip(742, 905, 21.90, 430, 12, 91, 150)]; run(K, D[0], seed=1); K2 = Marks(); con, sil = handprint(545, 868, 1.76, -.05, 2); left, _ = handprint(545, 868, 1.76, -.05, 2, .20); K2.t[left > .02] = 22.80; K2.p = left; arm = np.zeros((H // 4, W // 4), np.float32); cv2.line(arm, (int(545 / 4), 255), (int(585 / 4), 430), 1.0, 50, cv2.LINE_AA); arm = cv2.resize(cv2.GaussianBlur(arm, (0, 0), 13), (W, H)) * (1 - sm((YY - 1060) / 460)); Z["hand"] = np.maximum(cv2.GaussianBlur(sil, (0, 0), 7), arm * .62); Z["far"] = cv2.GaussianBlur(Z["hand"], (0, 0), 26); Z["skin"] = np.array([.35, .43, .60], np.float32) * (.78 + .40 * cv2.GaussianBlur(con, (0, 0), 5))[..., None]; D2 = [drip(x, y, 23.0 + q, f, r, 95 + i, 120) for i, (x, y, q, f, r) in enumerate(((470, 1058, .14, 70, 11), (640, 1052, .34, 48, 9), (556, 1070, .24, 104, 12)))]
    for i, d in enumerate(D2): run(K2, d, seed=i + 3)
    Z.update(K=K, K2=K2, D=D, D2=D2)
    # --- pal bhar / thehar jaao
    K = Marks(); bot = wipe(K, 1260, -180, 650, 570, 24.22, 24.55, seed=51, bow=20); K2 = Marks(); R = Marks(); s1, z1 = fit("pal bhar", 740, 1202, 11); s2, z2 = fit("thehar jaao", 880, 1416, 12)
    a = write(K2, s1, 14.5, 24.50, 25.45, seed=1, soft=3); b = split(s2, 13.5, K2, [(.56, 25.55, 26.42), (.44, 26.50, 27.20)], seed=2); L1["pen"] = Pen(a, b); L1["hold"] = (26.44, 27.34)
    D = [drip(x, bot[x] - 6, t, f, r, 110 + i) for i, (x, t, f, r) in enumerate(((60, 24.9, 420, 12), (268, 25.3, 90, 9), (1022, 24.7, 520, 13), (840, 25.6, 100, 9)))] + weep([a, b], 14, 7, (70, 250), v=170)
    for i, d in enumerate(D): run(R, d, seed=i)
    L1.update(K=K, K2=K2, R=R, D=D)
    # --- dil ye sambhal jaaye
    u = np.linspace(0, 2 * np.pi, 120)[::-1]; h = np.stack([HX + HS * 16 * np.sin(u) ** 3, HY - HS * (13 * np.cos(u) - 5 * np.cos(2 * u) - 2 * np.cos(3 * u) - np.cos(4 * u))], 1); h += np.stack([rough(120, 9, 3), rough(120, 9, 4)], 1) * 4; h[-6:] += np.linspace(0, 1, 6)[:, None] * np.array([10, -26])
    K = Marks(); a = write(K, [(0, h)], 15, 28.14, 28.80, seed=7, soft=3); m = np.zeros((H, W), np.float32); cv2.fillPoly(m, [np.int32(h)], 1.0); m = cv2.GaussianBlur(m, (0, 0), 6); q = Marks(); wipe(q, 180, 900, HY, 760, 28.84, 29.22, seed=61, bow=0, streak=.65); q.p *= m; on = q.p > .01; K.t[on] = np.minimum(K.t[on], q.t[on]); K.p = np.maximum(K.p, q.p)
    K2 = Marks(); R = Marks(); s1, _ = fit("dil ye", 480, 1140, 13, x=470); s2, _ = fit("sambhal jaaye", 890, 1432, 14); b = write(K2, s1, 14.5, 28.98, 29.60, seed=3, soft=3); c = split(s2, 12.5, K2, [(.56, 29.70, 30.38), (.44, 30.46, 31.00)], seed=4); L2["pen"] = Pen(a); L2["pen2"] = Pen(b, c)
    g = np.random.default_rng(8); low = [(x, float(np.max(h[np.abs(h[:, 0] - x) < 16, 1], initial=HY))) for x in range(300, 800, 38)]; D = [drip(HX + 3, HY + HS * 17, 30.95, 560, 13, 120, 260)] + [drip(x, y + 8, 30.9 + g.uniform(0, .8), g.uniform(240, 800), g.uniform(9, 15), 121 + i, g.uniform(260, 520)) for i, (x, y) in enumerate(low) if abs(x - HX) > 25] + weep([b, c], 16, 5, (60, 220), v=180)
    for i, d in enumerate(D): run(R, d, seed=i)
    L2.update(K=K, K2=K2, R=R, D=D)
    # --- kaise tumhein / roka karoon
    K = Marks(); halo(K, 540, 800, 1050, 330, 32.36, 33.15, 71); K2 = Marks(); R = Marks(); s1, _ = fit("kaise tumhein", 900, 408, 15); s2, _ = fit("roka karoon", 860, 1330, 16); a = split(s1, 12.5, K2, [(.42, 32.56, 33.14), (.58, 33.24, 33.94)], seed=5); b = split(s2, 13.5, K2, [(.42, 34.10, 34.68), (.58, 34.80, 35.62)], seed=6); L3["pen"] = Pen(a); L3["pen2"] = Pen(b)
    D = [drip(x, 800 + 330 * np.sqrt(1 - ((x - 540) / 1050) ** 2) - 14, t, f, r, 150 + i) for i, (x, t, f, r) in enumerate(((150, 33.6, 330, 12), (430, 34.2, 110, 9), (700, 33.8, 90, 9), (948, 33.5, 480, 13)))] + weep([a, b], 18, 6, (60, 210), v=170)
    for i, d in enumerate(D): run(R, d, seed=i)
    T = Marks(); t = 36.85
    for n, (wd, m) in enumerate(words(["don't", "leave", "him", "there."], 108, 540, 1262)): evaporate(T, m, t + n * .18, spread=.34, seed=n + 80)
    for _, m in words(["FORMA"], 50, 548, 1420, track=.34, axes=(700,)): evaporate(T, m, 38.05, spread=.5, seed=99, soft=1.2)
    L3.update(K=K, K2=K2, R=R, D=D, T=T)

FX = lambda k: np.interp(k, (0, 45, 60, 75, 90, 105, 120, 135), (340, 353, 325, 340, 345, 305, 287, 257))          # his face in "plea", by film frame
def listen(t, i):
    im = grade(clip("plea", 4 + (t - 20.7) * 11), 1.20, .90, 1.08, .98); p = ease((t - 20.7) / 2.4); sc = stage(im, FX(4 + (t - 20.7) * 11), 300, lerp(.92, 1.42, p), 540, lerp(900, 800, p), 220, .55); b = breath(t, 22.12, .55, 540, 860, 11, 700)
    c = np.maximum(Z["K"].clear(t) * (1 - b), Z["K2"].clear(t)); a = ease((t - 22.52) / .24) ; touch = None
    if a > .01: k = ease((t - 22.74) / .12); touch = (lerp(Z["far"] * .75, Z["hand"] * .92, k) * a, Z["skin"])
    o = look(sc, c, NIGHT * 1.12, drops=[(x, y, r, 1 - float(np.max(b))) for x, y, r, _ in heads(Z["D"], t)] + heads(Z["D2"], t), touch=touch, sharp=0); return finish(o, i, .38)
def pal(t, i):
    a, b = L1["hold"]; td = t if t < a else a if t < b else t - (b - a); gl = ease((t - 24.14) / .46); k = 38 + (td - 23.3) * 15; im = grade(clip("plea", k), 1.14, .91, 1.10, 1.0); sc = stage(im, FX(k), 296, lerp(1.10, .98, gl) + .06 * ease((td - 24.4) / 3), lerp(472, 536, gl), lerp(772, 650, gl), 90, .55); b0 = breath(t, 27.70, .46, 540, 1300, 12)
    c = np.maximum(np.maximum(L1["K"].clear(t), L1["K2"].clear(t)), L1["R"].clear(td)); c = np.maximum(c, Z["K2"].clear(t) * (1 - ease((t - 24.28) / .45))) * (1 - b0); touch = None
    if t < 23.50: u = ease((t - 23.24) / .18); touch = (lerp(Z["hand"] * .92, Z["far"] * .55, u) * (1 - ease((t - 23.33) / .16)), Z["skin"])                       # the hand leaves, its print stays, and he is behind it
    elif 24.15 < t < 24.70: touch = (palm(lerp(1260, -180, clamp((t - 24.22) / .33)) + 40, 670, 1 - ease((t - 24.50) / .14), 1.3, -.55, (16, 90)), SKIN)
    h = L1["pen"].hand(t, (150, 300), 1.15)
    if h is not None: touch = (h, SKIN)
    calm = 1 - .85 * np.exp(-(((XX - 540) / 250) ** 2 + ((YY - lerp(752, 600, gl)) / 130) ** 2)); o = look(sc, c, lerp(NIGHT * 1.12, VIOLET, ease((t - 24.0) / .7)), drops=[(x, y, r, 1 - float(np.max(b0))) for x, y, r, _ in heads(L1["D"], td)], touch=touch, calm=calm, sharp=0, shade=below(985)); return finish(o, i)
def dil(t, i):
    k = (t - 28.0) * 14.6; im = grade(clip("plead", k), 1.42, .78, 1.04, .92); cx = np.interp(k, (0, 25, 50, 62, 75, 88), (750, 786, 830, 852, 842, 868)); sc = stage(im, cx, 440, .68 + .05 * ease((t - 28.8) / 3), 540, 655, 80, .5); b0 = breath(t, 31.80, .50, 540, 600, 13)
    c = np.maximum(np.maximum(L2["K"].clear(t), L2["K2"].clear(t)), L2["R"].clear(t)) * (1 - b0); touch = None
    for P in (L2["pen"], L2["pen2"]):
        h = P.hand(t, (150, 300), 1.15)
        if h is not None: touch = (h if touch is None else np.maximum(h, touch[0]), SKIN)
    if 28.78 < t < 29.36: h = palm(lerp(260, 830, clamp((t - 28.84) / .38)), 700, ease((t - 28.78) / .08) * (1 - ease((t - 29.2) / .14)), 1.0, .4, (14, 70)); touch = (h if touch is None else np.maximum(h, touch[0]), SKIN)
    calm = 1 - .85 * np.exp(-(((XX - 540) / 210) ** 2 + ((YY - 610) / 130) ** 2)); o = look(sc, c, lerp(VIOLET, MAUVE, ease((t - 28) / .8)) * 1.06, drops=[(x, y, r, 1 - float(np.max(b0))) for x, y, r, _ in heads(L2["D"], t)], touch=touch, calm=calm, sharp=0, shade=below(985, .30)); return finish(o, i)
def kaise(t, i):
    k = (t - 32.25) * 14.6; im = grade(clip("bath", k), 1.62, .84, 1.06, .92, F.ROOMWB); p = ease((t - 33.5) / 3.1); s = lerp(.605, .90, p); sc = stage(im, lerp(928, 1250, p), lerp(500, 470, p), s, 540, 800, 60, .5)
    q = ease((t - 36.10) / 1.05); e = ease((t - 39.00) / .44); Rr = lerp(lerp(1500, 236, q), -260, e); d = np.hypot((XX - 580) * 1.12, (YY - 742) * .92) + 70 * (noise(170, 14) - .5); shut = sm((d - Rr) / 190); txt = ease((t - 36.05) / .55)
    c = np.maximum(L3["K"].clear(t) * (1 - shut), np.maximum(L3["K2"].clear(t), L3["R"].clear(t)) * (1 - txt)); c = np.maximum(c, L3["T"].clear(t) * (1 - ease((t - 39.12) / .32))); touch = None
    for P in (L3["pen"], L3["pen2"]):
        h = P.hand(t, (150, 300), 1.15)
        if h is not None: touch = (h if touch is None else np.maximum(h, touch[0]), SKIN)
    o = look(sc, c, lerp(lerp(MAUVE, VIOLET, ease((t - 32.3) / 1.0)), NIGHT * 1.02, txt), warm=lerp(.42, .12, txt), under=(np.array([.34, .66, .90], np.float32) * .92, (txt * sm((YY - 1110) / 40))[..., None]) if txt > 0 else None, drops=[(x, y, r, 1 - txt) for x, y, r, _ in heads(L3["D"], t)], touch=touch, sharp=0, shade=lerp(np.minimum(above(520, .6), below(1090, .5)), 1.0, txt)); return finish(o, i, lerp(.30, .42, txt))
def cover():
    """Cover image: his face in his own palm print, and the hook line."""
    K = Marks()
    for y, l in ((1236, ["you've", "been", "hearing"]), (1350, ["this", "song"])):
        for _, m in words(l, 108, 540, y): evaporate(K, m, 0, seed=len(l) + y)
    s, w = pen("wrong", 270, 520, 1575, seed=5); a = write(K, s, 18, 0, .5, seed=2, soft=3); u = write(K, [(9, np.array([[238, 1636], [420, 1626], [600, 1634], [716, 1622]]))], 16, .6, .8, seed=9, soft=3); D = weep([a, u], 4, 5, (40, 110), v=400)
    for i, d in enumerate(D): run(K, d, seed=i)
    k = 50; im = grade(clip("plea", k), 1.22, .90, 1.10, 1.0); sc = stage(im, FX(k), 296, 1.12, 476, 776, 90, .55); c = np.maximum(Z["K2"].clear(99), K.clear(9)); o = look(sc, c, lerp(NIGHT * 1.12, VIOLET, .55), sharp=0, calm=1 - .92 * np.exp(-(((XX - 540) / 230) ** 2 + ((YY - 755) / 110) ** 2)), under=(lerp(np.array([.50, .77, .96], np.float32), np.array([.20, .47, .80], np.float32), np.clip((YY - 1160) / 520, 0, 1)[..., None]), sm((YY - 1130) / 30)[..., None])); return finish(o, 700, grain=.45)
