"""The couplet as one picture: the train (she) runs over the bridge (him) while he sits under it with his friends, pointing up at it. S2, S4 and, when the song sings the second line, S9: the bridge without a train, and the train still passing in the water."""
from steel import *; from train import *
from scene_man import courier, frame
import beats as B
YW, DK, D2 = 1100, 566, 262
ROW1, ROW2 = ("मैं किसी पुल सा", 985, 48, 26), ("थरथराता हूँ", 985, 48, 36)
@lru_cache(maxsize=1)
def _mist(): return fbm(W, H, 420, 31, 5)
def sky(up, e, k=1.0):
    """Mist over the river, lit from inside the train."""
    g = cv2.GaussianBlur(e.sum(0)[None], (0, 0), sigmaX=110, sigmaY=.1); y = YY[:up.shape[0]]; up += np.exp(-((y - 430) / 330) ** 2)[..., None] * np.float32([.0030, .0023, .0016]); up += g * (np.exp(-((y - (DK - 110)) / 190) ** 2) * (.75 + .5 * _mist()[:up.shape[0]]))[..., None] * .00026 * k; return up
def words(row, hits, base, peak):
    """Brightness of the steel along the row: each word from the moment it is said. hits: one number 0..1 a word."""
    g = np.full(W, base, np.float32); x = np.arange(W, dtype=np.float32)
    for (a, b), h in zip(spans(row[0], row[1]), hits): g += (peak - base) * h * np.clip((x - row[2] - a + 14) / 12, 0, 1) * np.clip((row[2] + b + 14 - x) / 12, 0, 1)
    return g
def bridge(x, v, t, on=None, vib=0.0, fire=1.0, g1=None, g2=None, face=1.0, tr=1.0, amb=(.004, .0035, .003), lamps=(), near=0.0):
    """Everything above the waterline. x, v: where the train's front is and how fast it goes; tr: brightness of the train (0: there is none)."""
    up = black(YW); T0 = DK - TH + 8
    if tr > 0:
        e, a, p = train(x, v, t, on); e = e * tr; sky(up, e); R = up[T0:T0 + TH]; R *= 1 - a[..., None]; s = cv2.GaussianBlur(e, (0, 0), 12) * .055 + cv2.GaussianBlur(e, (0, 0), 46) * .05 + .0045; R += p * a[..., None] * s; R += e * 1.5
    else: e = np.zeros((TH, W, 3), np.float32); sky(up, e)
    if near > 0: up += (np.exp(-((XX[:YW] - W) / 260) ** 2 - ((YY[:YW] - (DK - 120)) / 130) ** 2) * near)[..., None] * COLD
    L = Light(e, DK, lamps=[(250, 1290, 230, FIRE, 2.5 * fire, 470)] + list(lamps), amb=amb); build(up, ROW1[0], ROW1[1], ROW1[2], DK, L, pitch=ROW1[3], vib=vib, t=t, face=face, gain=g1); build(up, ROW2[0], ROW2[1], ROW2[2], DK + D2, L, pitch=ROW2[3], vib=vib * 1.5, t=t, seed=5, face=face, gain=g2); return up
def group(o, n, i, x=430, y=1440, s=1.72, ex=4.5, src=(395, 520), warm=1.0, k=1.0):
    """The film's own wide shot: he leans back by the fire and points up. Only the people and the fire are taken over, the dark water round them is ours."""
    im = clip(n, i); q = im.shape[1] / 1320; g = place(lin(im), src[0] * q, src[1] * q, s / q, x, y); dx, dy = (XX - x - 40) / (355 * s), (YY - y - 5) / (112 * s); m = np.exp(-(dx ** 4 + dy ** 4)); o *= 1 - (m * .92)[..., None]; o += np.clip(g * ex - .010, 0, None) * m[..., None] * 1.25 * k; return o
def push(o, z, cx=540, cy=760):
    return o if z < 1.0005 else cv2.warpAffine(o, np.float32([[z, 0, cx - cx * z], [0, z, cy - cy * z]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
# ---------------------------------------------------------------- what the shaking bridge lets go of
def _bits(seed, n, t0, t1):
    q = np.random.default_rng(seed); return [(q.uniform(60, 1020), DK + q.choice([18, D2 + 14, D2 + 160]), t0 + (t1 - t0) * q.beta(1.2, 1.6), q.uniform(-30, 30), q.uniform(1.0, 3.4), q.uniform(.4, 1)) for _ in range(n)]
def fall(o, t, bits, light=1.0, yw=YW):
    """Rust and dust, lit from above, falling to the water. Returns the rings it makes."""
    R = []
    for x, y, at, vx, r, b in bits:
        u = t - at
        if u < 0: continue
        yy = y + 900 * u * u; hit = ((yw + 60 + 420 * ((x * 7.31) % 1) - y) / 900) ** .5
        if u < hit: c = (x + vx * u, yy); ln = 900 * u * 2 / 30 * .5; cv2.line(o, (int(c[0] * 8), int((yy - ln) * 8)), (int(c[0] * 8), int(yy * 8)), [float(q) for q in COLD * .55 * b * light], max(1, int(r * .8)), cv2.LINE_AA, 3)
        elif u - hit < 1.6: R.append((x + vx * hit, y + 900 * hit * hit, u - hit, .10 * r))
    return R
def rail(t, i):
    """S2: the first line of the couplet arrives as a train, word by word, as he says it."""
    T = B.CUT["rail"]; x, v = B.train_x(t); on = [float(np.clip((t - a + .05) / .06, 0, 1)) * 1.1 for a, _ in B.WORDS["rail"]]; u = float(sm((t - T) / (B.CUT["her"] - T))); near = .035 * float(sm((t - T) / .5) * (1 - sm((t - 4.35) / .4))); vib = .8 * float(sm((t - 4.6) / 1.4))
    up = bridge(x, v, t, on, vib=vib, face=.80, near=near); o = np.vstack([up, river(up, YW, t, amp=.9 + .3 * u)]); o = group(o, "wide", _w(B.rec("rail", t))); o = push(o, 1.045 - .045 * u); o = glow(o, 20, .10, .05); return courier(o, t, B.WORDS["rail"], 1206, off=B.CUT["her"] - .05)
def _w(sec): return int(np.clip(frame("wide", sec), 0, len(list((CL / "wide").glob("u*.jpg"))) - 1))
BITS = _bits(3, 60, 8.62, 10.1)
def pul(t, i):
    """S4: the second line is the bridge under the train, and it trembles when he says so."""
    x, v = B.train2_x(t); w = B.WORDS["pul"]; h = [float(sm((t - a + .05) / .10)) for a, _ in w]; pop = [float(np.exp(-max(0, t - a) / .22)) * (t > a - .05) for a, _ in w]; th = w[4][0]; k = float(sm((t - th + .06) / .16)); vib = .9 + 5.2 * k * (1 - .45 * float(sm((t - 9.7) / .6)))
    g1 = words(ROW1, [a * (1 + .8 * p) for a, p in zip(h[:4], pop[:4])], .75, 2.5); g2 = words(ROW2, [a * (1 + .7 * p) for a, p in zip(h[4:], pop[4:])], .60, 2.5); up = bridge(x, v, t, vib=vib, g1=g1, g2=g2); rings = fall(up, t, BITS); o = np.vstack([up, river(up, YW, t, amp=1.1 + 1.3 * k, rings=rings)])
    fall(o, t, BITS); o = group(o, "wide", _w(B.rec("pul", t))); z = 1.0 + .045 * float(sm((t - B.CUT["pul"]) / 3.2)); o = push(o, z); q = np.random.default_rng(i); jx, jy = q.normal(0, 1.6 * k, 2); o = cv2.warpAffine(o, np.float32([[1, 0, jx], [0, 1, jy]]), (W, H), borderMode=cv2.BORDER_REPLICATE) if k > .02 else o; o = glow(o, 20, .10, .05); return courier(o, t, w, 1206, off=B.CUT["bhaag"] - .05)

# ---------------------------------------------------------------- S9: the song's second line. The bridge is empty; the train still passes in the water
from coach import Side, dark_inside, rr
from scene_coach import shot
from scene_man import typed, _n, _t0
HB = 760                                                                                                                # how deep the water shows the train
@lru_cache(maxsize=1)
def side9(): return Side(720, 570, 500, 132, HB, r=28)
def her9(t):
    u = float(np.clip((t - B.CUT["water"]) / 4.9, 0, 1)); return 540 + 3600 * (1 - u) ** 2.3, 3600 * 2.3 / 4.9 * (1 - u) ** 1.3
BITS9 = _bits(9, 70, B.SUNG["thar"], B.SUNG["thar"] + 1.9)
def water(t, i):
    T, th = B.CUT["water"], B.SUNG["thar"]; xh, v = her9(t); k = float(sm((t - th) / .35) * (1 - sm((t - th - 1.7) / .9))); gone = float(sm((t - th - .55) / 1.35)); fl = 1 + .10 * wob(t, 7.5, 3) + .06 * wob(t, 17, 6); fire = .55 * fl * float(sm((t - T + .1) / .5)); x0 = xh - 360
    wipe = [float(sm((t - (B.SUNG["main"] + .85 * j)) / .5)) for j in range(4)]; w2 = [float(sm((t - th + .1) / .25)), float(sm((t - th - 1.1) / .3))]; dim = 1 - .93 * gone; g1 = words(ROW1, wipe, .16, 1.9) * dim; g2 = words(ROW2, w2, .16, 2.1) * dim
    P = [(x0 + 360 + 720 * j, 1300, 330, COLD, 1.15 * dim, 520) for j in range(-1, 3)]; caust = None
    up = bridge(0, 0, t, tr=0, vib=5.5 * k, fire=fire, g1=g1, g2=g2, amb=(.0030, .0026, .0020), lamps=[p for p in P if -300 < p[0] < 1400])
    n = min(_n("far") - 1.001, 6 + (t - T) * 9.0); im = lin(__import__("look").slowmo("far", n)); q = im.shape[1] / 588; s = 2.25; g = place(im, 160 * q, 236 * q, s / q, 505, YW + 44); m = np.exp(-((XX - 560) / 330) ** 4 - ((YY - (YW + 24)) / 150) ** 4)[:YW]; g = np.clip(g[:YW] - .0036, 0, None) * 3.6 * fl; hot = np.clip((g.max(2, keepdims=True) - .40) / .7, 0, 1); g = g * (1 - hot * (1 - np.float32([.16, .52, 1.12]))) / (1 + .12 * g.max(2, keepdims=True)); a = np.clip(lum(cv2.GaussianBlur(g, (0, 0), 3)) * 30, 0, 1) * m; up = up * (1 - .9 * a)[..., None] + g * m[..., None]
    rings = fall(up, t, BITS9, light=.6)
    fr = 108 + 13.0 * max(0.0, t - 36.6); lit = dim * (1 - .5 * k * abs(wob(t, 11, 2)))
    def panes(j): return shot("sheup", fr, 372, 140, 2.0, 570, 500, gain=5.2 * lit, shade=.8, cut=.0006) if j == 0 else dark_inside(570, 500, 600 + j % 9, .42 * lit)
    S = side9().draw(x0, panes, [(540, -200, 900, .030 * dim)], amb=.007 * dim, smear=v / 30 * .5, haze=1.0); y = np.arange(HB, dtype=np.float32)[:, None, None]; kd = sm((y - 84) / 60) * (1 - sm((y - HB + 120) / 118)); mir = up.copy(); seg = mir[YW - HB:YW][::-1]; seg = seg * (1 - kd) + S * kd * 1.25; mir[YW - HB:YW] = seg[::-1]; mir[:YW - HB] *= .25
    o = np.vstack([up, river(mir, YW, t, amp=.085 + .55 * float(np.clip(v / 1100, 0, 1)) + 3.4 * k * float(sm((t - th) / 1.2)) + .30 * gone, grain=.55, rings=rings)]); o = glow(o, 22, .10, .06); E = B.CUT["end"]
    if t >= E: o *= 1 - float(sm((t - E) / .5))
    typed(o, t, "some trains never finish passing.", 41.55, 1330, off=E, cps=24); return typed(o, t, "forma", E + .42, 960, cps=16, px=44, a=.72)
