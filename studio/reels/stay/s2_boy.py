"""9.55 to 20.75. A finger-drawn boy with a kite gets a tie and a briefcase. Then every morning he has asked, counted on the glass."""
from scene import *
Y, T = {}, {}
circ = lambda x, y, r, a=0, b=360, n=26, e=1.0: np.stack([x + r * np.cos(np.radians(np.linspace(a, b, n))), y + e * r * np.sin(np.radians(np.linspace(a, b, n)))], 1)
def figure(v, office=False):
    """The boy, as pen strokes. v: which redraw (they alternate, so the line is alive)."""
    g = np.random.default_rng(40 + v); hop = 0 if office else (0, 22, 8)[v]; X, Y0 = 300, 560 - hop; j = lambda p, a=2.6: np.array(p, float) + g.normal(0, a, (len(p), 2)); o = []
    o.append(j(circ(X, Y0, 62, -100, 268), 1.6)); o.append(j([[X, Y0 + 64], [X + 3, Y0 + 140], [X, Y0 + 226]]))
    if office:
        o += [j([[X, Y0 + 96], [X - 58, Y0 + 160], [X - 74, Y0 + 238]]), j([[X, Y0 + 96], [X + 58, Y0 + 160], [X + 80, Y0 + 238]]), j([[X, Y0 + 226], [X - 34, Y0 + 300], [X - 38, Y0 + 372], [X - 62, Y0 + 374]]), j([[X, Y0 + 226], [X + 32, Y0 + 300], [X + 36, Y0 + 372], [X + 60, Y0 + 374]]), j([[X - 24, Y0 + 26], [X, Y0 + 27], [X + 24, Y0 + 26]], 1)]
    else:
        up = (0, -26, -12)[v]; kick = (0, 26, 12)[v]
        o += [j([[X, Y0 + 100], [X - 62, Y0 + 72], [X - 108, Y0 + 4 + up]]), j([[X, Y0 + 100], [X + 64, Y0 + 66], [X + 122, Y0 + 6 + up]]), j([[X, Y0 + 226], [X - 58, Y0 + 282], [X - 74 - kick, Y0 + 352 - kick * .3], [X - 100 - kick, Y0 + 350 - kick * .4]]), j([[X, Y0 + 226], [X + 56, Y0 + 276], [X + 84 + kick, Y0 + 344 - kick * .5], [X + 110 + kick, Y0 + 334 - kick * .7]]), j(circ(X, Y0 + 6, 33, 18, 162, 9, .92), 1)]
    o += [j([[X - 22, Y0 - 16], [X - 21, Y0 - 7]], .5), j([[X + 22, Y0 - 16], [X + 21, Y0 - 7]], .5)]; return o, (X + 122, Y0 + 6 + (0 if office else (0, -26, -12)[v]))
def kite(v, x=808, y=560, rot=0.0):
    g = np.random.default_rng(80 + v); x += (0, 10, -6)[v]; y += (0, -10, 6)[v]; a = np.radians(rot + 16 + (0, 4, -3)[v]); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); f = lambda p, n=1.8: np.array(p, float) @ R.T + [x, y] + g.normal(0, n, (len(p), 2))
    u = np.linspace(0, 1, 14); tail = np.stack([22 * np.sin(u * 8 + v * 1.3) * (.4 + u), 112 + 88 * u], 1)
    return [f([[0, -112], [82, -14], [0, 112], [-82, -14], [0, -112]]), f([[0, -112], [0, 112]]), f([[-82, -14], [82, -14]]), f(tail, .8)], np.array([0, 112]) @ R.T + [x, y]
def setup():
    if not Y:
        t0 = ws("boy") - .10; K = [Marks() for _ in range(3)]; Q = [Marks() for _ in range(3)]; runs = None
        for v in range(3):
            S, h = figure(v); k, b = kite(v); u = np.linspace(0, 1, 12); st = np.stack([lerp(h[0], b[0], u), lerp(h[1], b[1], u) + 70 * np.sin(np.pi * u)], 1)
            r = write(K[v], [(0, s) for s in S], 10.5, t0, t0 + .92, seed=v); r2 = write(Q[v], [(0, s) for s in [*k[:3], st, k[3]]], 9, t0 + .96, t0 + 1.62, seed=v + 5); runs = runs or (r, r2)
        Y["pen"] = Pen(*runs); Y["K"], Y["Q"] = K, Q; O = [Marks() for _ in range(3)]
        for v in range(3): write(O[v], [(0, s) for s in figure(v, True)[0]], 10.5, 0, .02, seed=v)
        Y["O"] = O; E = Marks(); tt = ws("tie", 2) - .12; X, Y0 = 300, 560; z = np.array([[X - 19, Y0 + 72], [X + 19, Y0 + 72], [X + 10, Y0 + 98], [X - 10, Y0 + 98], [X - 19, Y0 + 72], [X + 10, Y0 + 90]]); bl = np.array([[X - 9, Y0 + 108], [X - 31, Y0 + 222], [X, Y0 + 262], [X + 31, Y0 + 222], [X + 9, Y0 + 108], [X - 8, Y0 + 134], [X + 14, Y0 + 158], [X - 18, Y0 + 180], [X + 21, Y0 + 204], [X - 20, Y0 + 222], [X + 12, Y0 + 236]])
        a = write(E, [(0, z), (0, bl)], 8.5, tt, tt + .38, seed=3); ts = ws("salary", 2) - .10; bx, by = X + 96, Y0 + 296
        c = write(E, [(0, np.array([[bx - 20, by - 48], [bx - 18, by - 70], [bx + 20, by - 70], [bx + 22, by - 48]])), (0, np.array([[bx - 74, by - 46], [bx + 76, by - 48], [bx + 74, by + 58], [bx - 72, by + 60], [bx - 74, by - 46]]))], 9.5, ts, ts + .34, seed=6)
        d = write(E, [(0, np.array([[bx - 24, by - 22], [bx + 26, by - 24]])), (0, np.array([[bx - 24, by - 4], [bx + 24, by - 5]])), (0, np.array([[bx - 20, by - 22], [bx + 4, by - 20], [bx + 14, by - 8], [bx + 2, by + 8], [bx - 18, by + 10], [bx + 16, by + 44]]))], 5.5, ts + .36, ts + .62, seed=8)
        Y["E"], Y["pen2"], Y["pen3"] = E, Pen(a), Pen(c, d); tie = np.zeros((H, W), np.float32); cv2.fillPoly(tie, [np.int32([[X - 34, Y0 + 60], [X + 34, Y0 + 60], [X + 24, Y0 + 104], [X + 46, Y0 + 224], [X, Y0 + 278], [X - 46, Y0 + 224], [X - 24, Y0 + 104]])], 1.0); Y["red"] = cv2.GaussianBlur(tie, (0, 0), 3)[..., None]
        L = Marks(); w = {k_: b_ for k_, b_, _ in C.W_["boy"]}
        for n_, m in words(["the", "boy", "he", "left", "behind"], 92, 540, 396): evaporate(L, m, w[n_] + .05, seed=len(n_) + 2)
        for key, y in (("tie", 836), ("salary", 936)):
            for n, (_, m) in enumerate(words([q[0] for q in C.W_[key]], 92, 756, y)): evaporate(L, m, ws(key, n) + .05, seed=n + y)
        B = Marks(); Y["bot"] = wipe(B, -170, 1250, 1270, 560, 9.72, 10.08, seed=31, bow=18); D = [drip(x, Y["bot"][x] - 6, t, f, r, 60 + i) for i, (x, t, f, r) in enumerate(((120, 10.3, 170, 10), (330, 10.7, 260, 12), (610, 10.4, 120, 9), (780, 11.0, 300, 13), (960, 10.6, 190, 10)))] + weep([a, c], 9, 3, (60, 150))
        for i, q in enumerate(D): run(L, q, seed=i)
        Y.update(L=L, B=B, D=D)
        # --- the count
        g = np.random.default_rng(5); A, G = Marks(), Marks(); T["z"] = Z = 3.3; cx, cy = 540, 900; cw, ch = 196, 212; T["c"] = (cx, cy); runs = []
        def five(x, y, k, jit=1.0): return [np.array([[x + (-51 + 34 * n) * k + g.normal(0, 3) * k * jit, y + (-74 + g.normal(0, 5) * jit) * k], [x + (-51 + 34 * n) * k + g.normal(0, 4) * k * jit, y + (74 + g.normal(0, 5) * jit) * k]]) for n in range(4)] + [np.array([[x + (-84 + g.normal(0, 4) * jit) * k, y + (48 + g.normal(0, 6) * jit) * k], [x + (84 + g.normal(0, 4) * jit) * k, y + (-46 + g.normal(0, 6) * jit) * k]])]
        T["low"] = []; F0 = five(0, 0, 1, .6); t0 = ws("morning") - .06; when = [t0 + .02, t0 + .22, t0 + .42, t0 + .62, t0 + .90]
        for n, s in enumerate(F0): runs += write(A, [(0, s * Z + [cx, cy])], 9.2 * Z, when[n], when[n] + (.15 if n < 4 else .20), seed=n, soft=4); G.line(s + [cx, cy], 9.2, -9, -8, seed=n)
        for r in range(-5, 6):
            for q in range(-3, 4):
                if (r, q) == (0, 0) or r == -2: continue                                                              # one row of the wall is left free for words
                x, y = cx + q * cw + g.normal(0, 7), cy + r * ch + g.normal(0, 7)
                if -400 < r * ch < 700 and abs(q) < 3: T["low"] += [(x + (-51 + 34 * n) + g.normal(0, 3), y + 74) for n in range(4) if g.random() < .62]
                for n, s in enumerate(five(x, y, 1 + g.normal(0, .04))[: 5 if (r, q) != (4, 2) else 3]): G.line(s, 9.2 + g.normal(0, .7), -9, -8, seed=int(g.integers(1e6)))
        T["pen"] = Pen(runs); D = [drip(x, y, ws("one") + .05 + g.uniform(0, .95), g.uniform(300, 1150), g.uniform(9, 17), 200 + i, g.uniform(330, 620)) for i, (x, y) in enumerate(T["low"])]; R = Marks()
        for i, q in enumerate(D): run(R, q, seed=i)
        E1, Y1, O1 = Marks(), Marks(), Marks()
        for n, (_, m) in enumerate(words(["every", "morning"], 124, 540, 486)): evaporate(E1, m, ws("morning", n) + .05, seed=n + 21)
        for n, (_, m) in enumerate(words(["for", "years"], 128, 540, 520)): evaporate(Y1, m, -9, seed=n + 23)
        for n, (_, m) in enumerate(words(["he's", "asked", "for", "one", "thing"], 87, 540, 508)): evaporate(O1, m, ws("one", n) + .05, seed=n + 25)
        T["E1"], T["Y1"], T["O1"] = E1, Y1, O1
        T.update(A=A, G=G, D=D, R=R)

def boy(t, i):
    from s1_hook import breath
    k = 28 + (t - 9.6) * 15; im = grade(clip("smile", min(k, 118)), 1.30, .90, 1.10, .92, F.ROOMWB); sc = stage(im, 905, 534, .605 + .03 * ease((t - 9.6) / 5), 540, 1270); tie = ws("tie", 2) + .30; gone = ease((t - tie + .1) / 1.5)
    rk = Y["red"] * ease((t - ws("tie", 2) + .12) / .10); sc = sc * (1 - rk) + rk * RED * 1.15; v = int(t * 6) % 3; pv = (v - 1) % 3; f = (t * 6) % 1; pw = [0.0] * 3; pw[v] = clamp(.45 + f * 3); pw[pv] = max(pw[pv], .85 - f * 1.5)
    sw = ease((t - tie) / .16); c = np.maximum(Y["L"].clear(t), Y["B"].clear(t) * (1 - breath(t, tie + .15, 1.5, 200, 1700, 8, 1300)))
    for n in range(3):
        if t < tie + .2: c = np.maximum(c, Y["K"][n].clear(t) * pw[n] * (1 - sw))
        if t > tie: c = np.maximum(c, Y["O"][n].clear(99) * pw[n] * sw)
        q = Y["Q"][n].clear(t) * pw[n]
        if t > tie + .05: u = t - tie - .05; q = F.warpm(q, 1 - .10 * u, 1 - .10 * u, 800, 560, 110 * u + 300 * u * u, -30 * u - 20 * u * u + 14 * np.sin(u * 6), 9 * np.sin(u * 5) + 12 * u) * (1 - ease((u - 1.0) / .5))
        c = np.maximum(c, q)
    c = np.maximum(c, Y["E"].clear(t)); b0 = 1 - 0; b = breath(t, 15.02, .55, 540, 900, 6); c = c * (1 - b); touch = None
    if 9.6 < t < 10.22: x = lerp(-170, 1250, clamp((t - 9.72) / .36)); touch = (palm(x - 40, 1290, 1 - ease((t - 10.04) / .14), 1.2, .55, (16, 90)), SKIN)
    for P in (Y["pen"], Y["pen2"], Y["pen3"]):
        h = P.hand(t, (150, 300), 1.05)
        if h is not None: touch = (h if touch is None else np.maximum(h, touch[0]), SKIN)
    calm = 1 - .8 * np.exp(-(((XX - 555) / 230) ** 2 + ((YY - 1180) / 170) ** 2)); T0 = lerp(VIOLET, BLUE, ease((t - 9.6) / .8)); T0 = lerp(T0, NIGHT * 1.15, gone * .5)
    o = look(sc, c, T0, drops=[(x, y, r, 1 - float(np.max(b))) for x, y, r, _ in heads(Y["D"], t)], touch=touch, calm=calm, sharp=0, shade=np.maximum(above(1010, .5), rk[..., 0])); return finish(o, i)
def tally(t, i):
    from s1_hook import breath
    z = lerp(T["z"], 1.0, ease((t - ws("years") + .10) / 1.15)); cx, cy = T["c"]; c = np.zeros((H, W), np.float32); y = ease((t - ws("years") + .1) / 1.0)
    if z > 1.001:
        c = F.warpm(T["A"].clear(t), z / T["z"], z / T["z"], cx, cy) if z < T["z"] else T["A"].clear(t)
        if z < T["z"]: c = np.maximum(c, F.warpm(T["G"].clear(t), z, z, cx, cy))
    else: c = T["G"].clear(t)
    if t < 17.1: c = np.maximum(c, T["E1"].clear(t) * (1 - ease((t - 16.82) / .22)))
    elif t < 18.6: Q = T["Y1"].clear(t); c = np.maximum(c, (F.warpm(Q, z, z, cx, cy) if z > 1.001 else Q) * (1 - ease((t - 18.30) / .24)))
    if t > 18.5: c = np.maximum(c, T["O1"].clear(t))
    c = np.maximum(c, T["R"].clear(t)); im = grade(clip("weary", 20 + (t - 15.55) * 14), 1.16, .90, 1.10, .98); s = lerp(1.78, 1.52, y) + .06 * ease((t - 18) / 2.5); sc = stage(im, 497, 300, s, 540, 840, 220, .35)
    d = 24.0 * max(0, t - ws("years") + .1); day = .5 + .5 * np.sin(d * .9) if y > 0 and t < 18.35 else .5; T0 = lerp(BLUE, MAUVE, y) * lerp(1, 1.22, y); T0 = T0 * lerp(1, .62 + .72 * day, (1 - abs(2 * clamp((t - 17.0) / 1.35) - 1)) if 17.0 < t < 18.35 else 0); b = breath(t, 19.72, .85, 540, 960, 9, 1100); c = c * (1 - b)
    h = T["pen"].hand(t, (230, 420), 2.6) if t < 17.2 else None; dens = 1 - (.12 * y + (.14 * y + .30 * ease((t - ws("one")) / .9)) * np.exp(-(((XX - 540) / 330) ** 2 + ((YY - 830) / 430) ** 2))) * (1 - b)
    o = look(sc, c, T0, dens=dens, drops=[(x, yy, r, 1 - float(np.max(b))) for x, yy, r, _ in heads(T["D"], t)], touch=None if h is None else (h, SKIN), sharp=0); return finish(o, i)
