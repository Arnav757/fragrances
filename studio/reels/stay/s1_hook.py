"""0.0 to 9.55. A hand wipes the steam off his eyes. "She" is crossed out. "He" is written in."""
from scene import *
M1, M2 = {}, {}
def setup():
    # --- hook: the band over his eyes
    K = Marks(); bot = wipe(K, -170, 1250, 885, 610, .04, .50, seed=3, bow=26); K2 = Marks(); M1["bot"] = bot
    for w, m in words(["you've", "been", "hearing"], 104, 540, 392): evaporate(K2, m, dict((a, b) for a, b, _ in C.W_["wrong"])[w] + .06, seed=len(w))
    for w, m in words(["this", "song"], 104, 540, 502): evaporate(K2, m, dict((a, b) for a, b, _ in C.W_["wrong"])[w] + .06, seed=len(w) + 9)
    s, _ = pen("wrong", 312, 520, 1458, seed=5); t0 = ws("wrong", 5) - .05; a = write(K2, s, 19.5, t0, t0 + .72, seed=2, soft=3)
    u = write(K2, [(9, np.array([[214, 1530], [420, 1519], [610, 1526], [728, 1515]]))], 18, t0 + .84, t0 + 1.06, seed=9, soft=3); M1["pen"] = Pen(a, u)
    D = [drip(x, bot[x] - 6, t, f, r, i) for i, (x, t, f, r) in enumerate(((70, .55, 240, 10), (212, .80, 130, 9), (388, .62, 410, 13), (618, 1.10, 190, 10), (742, .70, 300, 12), (905, .95, 120, 9), (1010, .60, 460, 12)))] + weep([a, u], 4, 9, (60, 230), v=190)
    D.append(drip(704, 962, 1.05, 250, 10, 77, 150)); M1["tear"] = len(D) - 1                                    # one drop finds his cheek
    for i, d in enumerate(D): run(K2, d, seed=i)
    M1.update(K=K, K2=K2, D=D)
    # --- she / he: "she" is a window on his own eyes; crossed out; wiped away, and it is him
    K = Marks(); M2["bot"] = bot = wipe(K, 1260, -180, 850, 620, 6.58, 6.90, seed=22, bow=-20); S1 = Marks(); evaporate(S1, words(["she"], 600, 536, 1010, -.03)[0][1], ws("she") + .02, spread=.30, seed=1, soft=2.2)
    S2 = Marks(); a = write(S2, [(0, np.array([[112, 884], [330, 846], [600, 858], [968, 806], [990, 842], [800, 902], [520, 926], [250, 928], [120, 962]], float))], 21, ws("she", 1) - .02, ws("she", 1) + .44, seed=3, soft=3)
    T = Marks(); W1 = dict((w, t) for w, t, _ in C.W_["she"])
    for w, m in words(["asking", "him", "to", "stay"], 112, 540, 1286): evaporate(T, m, W1[w] + .05, seed=len(w) + 3)
    s, _ = pen("he", 290, 530, 480, seed=8); b = write(T, s, 20, ws("he") - .10, ws("he") + .42, seed=5, soft=3); M2["pen0"] = Pen(a); M2["pen"] = Pen(b)
    D0 = [drip(x, y, 4.62 + q, f, r, 40 + i, 170) for i, (x, y, q, f, r) in enumerate(((160, 966, 0, 150, 11), (356, 948, .35, 90, 9), (640, 934, .15, 175, 12), (842, 900, .5, 120, 10)))]; R0 = Marks()
    for i, d in enumerate(D0): run(R0, d, seed=i + 30)
    D = [drip(x, bot[x] - 6, t, f, r, 50 + i) for i, (x, t, f, r) in enumerate(((66, 7.1, 420, 12), (1012, 7.0, 330, 12)))]
    for i, d in enumerate(D): run(T, d, seed=i + 40)
    M2.update(K=K, S1=S1, S2=S2, T=T, R0=R0, D0=D0, D=D)

def breath(t, t0, dur, x, y, seed=1, spread=900):
    """Steam coming back from (x, y) outward: 0 before, 1 when it has covered everything."""
    r = np.hypot((XX - x) * 1.15, YY - y) + 260 * (noise(230, seed) - .5); return sm((ease((t - t0) / dur) * (spread + 700) - r) / 420 + .0) if t > t0 else 0.0
def hook(t, i):
    im = grade(clip("tears", 574 + t * 15), 1.24, .90, 1.10, .95); z = 1.10 + .10 * ease(t / 3.6); cx = 905 - 10 * t; sc = stage(im, cx, 400, z, 560, 900)
    b = breath(t, 2.98, .60, 560, 1500); c = np.maximum(M1["K"].clear(t), M1["K2"].clear(t, dry=(4, 4, .3))) * (1 - b); touch = None
    if t < .60: x = lerp(-170, 1250, clamp((t - .04) / .46)); touch = (palm(x - 40, 920, 1 - ease((t - .44) / .14), 1.25, .55, (16, 90)), SKIN)
    h = M1["pen"].hand(t, (160, 300), 1.25)
    if h is not None: touch = (h, SKIN)
    calm = 1 - .85 * np.exp(-(((XX - 640) / 260) ** 2 + ((YY - 850) / 130) ** 2)); D = [M1["D"][M1["tear"]]] + M1["D"][:-1]
    q = heads(D, t); o = look(sc, c, VIOLET, drops=[(x, y, r, (1 - float(np.max(b)) * .9) * (.8 if abs(x - 704) < 14 and y < 1190 else 1), .12 if abs(x - 704) < 14 and y < 1190 else 1) for x, y, r, _ in q], touch=touch, calm=calm, sharp=0, shade=below(1170, .5)); return finish(o, i)
def she(t, i):
    w = ease((t - 6.52) / .16); k0 = 38 + (t - 3.3) * 13; k1 = 9 + (t - 6.62) * 15; sc = 0
    if w < 1: sc = stage(grade(clip("lookup", k0), 1.34, .84, 1.06, 1.0), np.interp(k0, (36, 48, 60, 72, 84), (571, 562, 562, 575, 593)), 276, 2.62 + .10 * ease((t - 3.5) / 3), 545, 872) * (1 - w)          # his eyes, seen through "she"
    if w > 0: q = ease((t - 6.7) / 2.6); sc = sc + stage(grade(clip("lookup", max(k1, 6)), 1.12, .91, 1.10, .98), 566, 292, 1.12 + .13 * q, 540, 850, 70, .6) * w                                              # and then he looks up
    b = breath(t, 9.05, .55, 540, 700, 3); gone = 1 - ease((t - 6.62) / .22); mute = 1 - .50 * ease((t - ws("she", 1) - .34) / .5); c = np.maximum(np.maximum(M2["S1"].clear(t) * mute, M2["S2"].clear(t)), M2["R0"].clear(t)) * gone if gone > 0 else 0
    c = np.maximum(np.maximum(c, M2["K"].clear(t)), M2["T"].clear(t)) * (1 - b); touch = None
    if 6.5 < t < 7.05: touch = (palm(lerp(1260, -180, clamp((t - 6.58) / .32)) + 40, 865, 1 - ease((t - 6.86) / .13), 1.3, -.55, (16, 90)), SKIN)
    for P in (M2["pen0"], M2["pen"]):
        h = P.hand(t, (170, 330), 1.25)
        if h is not None: touch = (h if touch is None else np.maximum(h, touch[0]), SKIN)
    calm = 1 - .8 * np.exp(-(((XX - 560) / 270) ** 2 + ((YY - 830) / 130) ** 2)) * w; o = look(sc, c, VIOLET, drops=[(x, y, r, gone) for x, y, r, _ in heads(M2["D0"], t)] + [(x, y, r, 1 - float(np.max(b)) * .9) for x, y, r, _ in heads(M2["D"], t)], touch=touch, calm=calm, sharp=0, shade=lerp(1.0, np.minimum(above(520, .55), below(1160, .45)), w) if w > 0 else None); return finish(o, i)
