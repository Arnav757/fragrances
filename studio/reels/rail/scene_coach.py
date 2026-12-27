"""Close to the train: her window goes by (S3), the two of them in one coach (S5), and the wheel of windows that brings her back to life (S7)."""
from coach import *
from scene_man import courier, typed
import beats as B
Q = lambda n: clip(n, 0).shape[1] / 588                                                                                # crops below are given for a picture 588 wide, whatever the recording's size
def shot(n, x, cx, cy, z, ww, wh, **k): q = Q(n); m = len(list((CL / n).glob("u*.jpg"))) - 1.001; return pane(slowmo(n, float(np.clip(x, 0, m))), cx * q, cy * q, z / q, ww, wh, **k)
def sweep(t, T=.62, v=1500.0, y=260, w=230, p=.055, x0=0.0, n=4):
    """Lamps along the line, one every T seconds, running past from left to right (the camera rides with the train)."""
    k = np.floor(t / T); return [(x0 - 520 + (t - (k - j) * T) * v, y + 130 * wob(k - j, 1, 5), w, p * (.75 + .5 * abs(wob(k - j, .7, 8)))) for j in range(n)]
# ---------------------------------------------------------------- S3: her window
S1 = lambda: Side(1010, 820, 760, 500)
@lru_cache(maxsize=1)
def side1(): return S1()
def her_x(t):
    """Left edge of her plate: she comes in fast, nearly stops in front of us, and is gone."""
    T = B.CUT["her"]; u = (t - T) / (B.CUT["pul"] - T); c = u - .50; return 35 - 95 * c - 5200 * np.sign(c) * abs(c) ** 2.7 * 2.05
def her(t, i):
    x = her_x(t); v = abs(her_x(t + .5 / 30) - her_x(t - .5 / 30)); S = side1(); fr = lerp(72, 94, (t - B.CUT["her"]) / .90)
    def panes(k): return shot("smile", fr, 214, 146, 2.44, 820, 760, gain=3.1) if k == 0 else dark_inside(820, 760, 400 + k % 7, .30)
    lamps = [(x + 505 + 1500 * s, 300, 420, .045) for s in (-1.1, .15, 1.25)]; o = S.draw(x, panes, lamps, amb=.012, smear=v * .55, haze=1.3); return glow(o, 26, .10, .06)
# ---------------------------------------------------------------- S5: two windows, one coach
YB = 1190
@lru_cache(maxsize=1)
def side2(): return Side(520, 448, 560, 412, YB, r=26)
def bhaag(t, i):
    T0, T1 = B.CUT["bhaag"], B.CUT["dukh"]; S = side2(); j = (t * 1.62) % 1; kn = 5.0 * np.exp(-j * 9) * np.sin(j * 40) + 3.0 * np.exp(-((j - .28) % 1) * 9) * np.sin(((j - .28) % 1) * 42); sway = 3.2 * wob(t, 1.3, 4); x0 = 20 + 5 * wob(t, .8, 9)
    out = B.LIGHTS_OUT; on = 1.0 if t < out else [.10, 1.05, .05, .02, .85, .30, .05, .5, .06, .02][min(9, int((t - out) * 30 / 2))]; on = on if t < out + .66 else 0.0; fb = lerp(14, 74, float(np.clip((t - T0) / (out - T0), 0, 1))); him = (B.rec("bhaag", t) - _t("med2")) * 24
    def panes(k):
        if k == 0: return shot("med2", him, 178, 126, 2.02, 448, 560, gain=3.5, shade=.7, cut=.0030)
        if k == 1: g = shot("sheup", fb, 356, 136, 1.80, 448, 560, gain=2.2, shade=.7); return g * on + .0016 * COLD
        return dark_inside(448, 560, 700 + k, .5)
    o = S.draw(x0, panes, sweep(t, .60, 1650, 130, 230, .115), amb=.007, haze=1.0, glare=1.4, dy=sway + kn); o[-90:] *= np.linspace(1, .0, 90)[:, None, None] ** .8; f = np.vstack([o, river(o, YB, t, amp=.9, seed=3)]); f = glow(f, 24, .10, .06)
    w = B.WORDS["bhaag"]; courier(f, t, w[:5], 1262, off=T1 - .02); courier(f, t, w[5:], 1328, off=T1 - .02); return f
import json
@lru_cache(maxsize=None)
def _t(n): return json.loads((CL / n / "t.json").read_text())[0]

# ---------------------------------------------------------------- S7: a train is a strip of film: when a window passes in exactly one frame, the windows stand still and the people in them move
P1, LOCK = 1010, 1.60
STOPS = [("वाराणसी", "VARANASI"), ("मुग़लसराय", "MUGHAL SARAI"), ("इलाहाबाद", "ALLAHABAD"), ("सतना", "SATNA"), ("कटनी", "KATNI"), ("जबलपुर", "JABALPUR"), ("इटारसी", "ITARSI")]
LYR = [("तू किसी रेल सी", "TU KISI RAIL SI"), ("गुज़रती है", "GUZARTI HAI")]
def tin(a, b, seed): return board(((a, 112, .53, 0), (b, 70, .87, 1)), 820, 250, seed)
@lru_cache(maxsize=1)
def _wheel():
    """Plates gone by at every frame of the scene, so that the wheel stands exactly still at the lock."""
    n = round((B.CUT["fair"] - B.CUT["back"]) * B.FPS) + 2; u = np.arange(n) / B.FPS; s = 1 - .37 * np.clip(1 - u / LOCK, 0, 1) ** 1.5; c = np.cumsum(s); k = int(LOCK * B.FPS) + 1; return c - c[k] + np.ceil(c[k]), s
def back(t, i):
    T = B.CUT["back"]; u = t - T; j = int(round(u * B.FPS)); N, sp = _wheel(); n, s = N[min(j, len(N) - 1)], sp[min(j, len(sp) - 1)]; q = np.random.default_rng(900 + j); go = float(np.clip(1 - u / LOCK, 0, 1)); S = side1(); fr = 0 + 11.2 * max(0, u - .25); op = float(sm((t - (B.CUT["fair"] - 1.15)) / 1.10))
    k0 = int(np.floor(n)); x0 = 35 - (n - k0) * P1 + q.normal(0, 1.1) * (1 - op); lit = 1 + q.normal(0, .035 + .10 * go) * (1 - op); hers = q.random() > go * 1.15
    def panes(k): return shot("smile", fr, 214, 146, 2.44, 820, 760, gain=3.1 * lit) if hers else dark_inside(820, 760, 400 + (k0 + k) % 9, .34 * lit)
    ly = LYR[0] if t < B.SUNG["guzarti"] - .1 else LYR[1]; flip = u < .95 or (t > B.SUNG["guzarti"] - .42 and t < B.SUNG["guzarti"] - .10)
    a, b = STOPS[(k0 * 3 + j) % 7] if flip else ly; bd = tin(a, b, (k0 + j) % 3 if flip else 0); by = 1344 + (q.normal(0, 5) if flip else 0)
    if op < 1:
        lamps = sweep(t, .47, 2300, 300, 300, .060) + [(540, 1760, 700, .12)]; o = S.draw(x0, panes, lamps, amb=.013, smear=s * P1 * .42 * go ** 1.1, dy=q.normal(0, 1.0 + 4 * go), board=lambda k: (bd[0], bd[1], by), haze=1.3); o *= 1 + 1.6 * np.exp(-u / .10)
    else: o = black()
    if op > 0:                                                                                                          # the train falls away, the window opens to the width of the film and rises to where the fair begins
        from scene_fair import SW, SH, SX, Y1, ZM, CX, CY
        ww, wh, x, y = (int(round(lerp(a, b, op))) for a, b in ((820, SW), (760, SH), (130, SX), (500, Y1))); z, cx, cy, r = lerp(2.44, ZM, op), lerp(214, CX, op), lerp(146, CY, op), int(lerp(36, 20, op)); g = shot("smile", fr, cx, cy, z, ww, wh, gain=3.1, shade=.55 * (1 - op)); o *= (1 - op) ** 1.5; m = rr(ww, wh, r)[..., None]; o[y:y + wh, x:x + ww] = o[y:y + wh, x:x + ww] * (1 - m) + g * m
    return glow(o, 26, .10, .06)
