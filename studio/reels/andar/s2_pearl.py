"""The fall, KISE PADI, and the slow walk up to the pearl: ANDAR KYA HAI?"""
from pearl import *
import s1_voice as V
G, DEPTH, R0 = 15868.0, 2400.0, 40.0                                                                                         # 2400 px = half a second of falling
B = ((C.LAND, .27), (C.LAND + .27, .14), (C.LAND + .41, .07))                                                                # bounces: start, time in the air
def lift(t): return sum(.5 * G * (t - a) * (a + d - t) for a, d in B if a <= t < a + d)
ENTER = C.VOICE["padi"][2] - .07                                                                                             # the screen comes on behind it
# ---------------------------------------------------------------- the fall
def fall(t, i):
    u = (t - C.FALL) / (C.LAND - C.FALL); w = .5 * G * (t - C.FALL) ** 2; v = G * (t - C.FALL) / 30; ys = np.interp(u, np.linspace(0, 1, 21), 1402 + np.interp(np.linspace(0, 1, 21), [0, .15, .32, .5, .75, 1], [0, 58, 86, 40, -120, -212])); R = lerp(V.OR, R0, ease(u * 1.05)); x = lerp(V.OX, 540, ease(u)); cm = w - (ys - 1402)
    o = black()
    if cm < H: q = V.moti(t, i, pearl=False); k = max(1, int(v * .55)); q = cv2.blur(q, (1, k), borderType=cv2.BORDER_CONSTANT) if k > 2 else q; c = int(round(cm)); c = max(c, 0); o[:H - c] = q[c:]
    r = np.random.default_rng(4); s = np.zeros((H, W), np.float32)                                                             # dust standing still in the air, streaked by the camera
    for _ in range(46): X, Y, b, z = r.uniform(0, W), r.uniform(0, 4200), r.uniform(.05, .34), r.uniform(.5, 1.5); yy = Y + 500 - cm * z; cv2.line(s, (int(X), int(yy)), (int(X), int(yy - max(3, v * .6 * z))), float(b), 1 if z < 1.1 else 2, cv2.LINE_AA)
    o += cv2.GaussianBlur(s, (0, 0), .9)[..., None] * hexc("cfe4ee") * sm(u * 5) * .8; fy = ys + (DEPTH - w) + R; draw(o, x, ys, R, reflect=.55, floor_y=fy, roll=1.2 * t, screen=.5 * (1 - u), scol=(1.0, .86, .62), blur=0)
    return finish(o, i, .34, .85, .66, 30, (1.25, .95, .70))
# ---------------------------------------------------------------- KISE PADI
SY0, SY1, HZ = 318, 872, 918                                                                                                 # the screen, and the line where the floor starts
@lru_cache(maxsize=1)
def ripple(): r = np.random.default_rng(12); n = cv2.GaussianBlur(cv2.resize(r.normal(0, 1, (90, 24)).astype(np.float32), (W, 640), interpolation=cv2.INTER_CUBIC), (0, 0), 6); return n / n.std()
def hall(t, on):
    """A film screen in the dark, and its light lying on a black polished floor."""
    n, k = C.lips("padi", t); f = follow(n, k); h = SY1 - SY0; s = .84; im, a = shot(n, k, f[0], f[1], s, h, min(372, f[0] * s), hold2(306, s, f[1], h)); l = lum(im); man = F.film(im, 1.22, .95, 1.12, .50, np.array([1.16, 1.02, .88], np.float32)); back = ramp(tone(l, .85, 1.1), "#030405", "#23282d", "#7c8790") * vig(h, W, .8, .34, .5)
    pic = (back * (1 - a) + man * a) * on; o = window(black(), pic, SY0, SY1); d = 560; m = cv2.resize(pic[::-1], (W, d), interpolation=cv2.INTER_LINEAR); far = np.linspace(0, 1, d, dtype=np.float32)[:, None, None]; m1 = cv2.GaussianBlur(m, (0, 0), 9, sigmaY=26); m2 = cv2.GaussianBlur(m, (0, 0), 34, sigmaY=80); m = m1 * (1 - far) + m2 * far
    q = (.23 * (1 - far) ** 1.5 * np.minimum(1, far * 14)) * (1 + .10 * ripple()[:d, :, None]); o[HZ:HZ + d] += m * q; return o
def hold2(oy, s, cy, h): return clamp(oy, h - (1068 - cy) * s, cy * s)
def ring(o, t, x, y, col):
    """The floor answers each touch with one thin ring of light."""
    for a, p in ((C.LAND, 1.0), (C.LAND + .27, .45), (C.LAND + .41, .2)):
        u = (t - a) / .62
        if 0 < u < 1: e = np.zeros((H, W), np.float32); r = 40 + 330 * out(u, 2); cv2.ellipse(e, (int(x), int(y)), (int(r), int(r * .20)), 0, 0, 360, 1.0, 2, cv2.LINE_AA); o += cv2.GaussianBlur(e, (0, 0), 1.2 + 5 * u)[..., None] * col * (.55 * p * (1 - u) ** 2)
    return o
def rest(t, i):
    on = 0 if t < ENTER else (.55, .12, .85)[int((t - ENTER) * 30)] if t < ENTER + .1 else 1.0; off = t - C.CUT["dark"]; on *= 1 if off < 0 else (.35, .7, .08)[int(off * 30)] if off < .1 else 0
    o = hall(t, on) if on > 0 else black(); fy = 1190 + R0; x = 540; h = lift(t); ring(o, t, x, fy, hexc("cfe0ea")); draw(o, x, 1190 - h, R0, reflect=.55, floor_y=fy, roll=1.2 * min(t, 4.7) + .3 * ease((t - 4.62) / .7), screen=.9 * on, scol=(.80, .92, 1.0), light=.80)
    for tx, tw, px, an in (("kise", C.W["KISE2"], 540 - R0 - 34, 1), ("padi", C.W["PADI"], 540 + R0 + 34, 0)):
        u = out((t - tw) / .16, 3) * (1 - ease((t - C.CUT["dark"] - .05) / .25)); m = word(tx, 92, "it"); stamp(o, m, px, 1190 + 62 + (1 - out((t - tw) / .16, 3)) * 14, PEARL, u, anchor=(an, 1), blur=2.5 * (1 - u))
    return finish(o, i, .30, .85, .62, 28, (.95, .95, 1.05))
# ---------------------------------------------------------------- ANDAR KYA HAI?
def size(t):
    a = C.WALK; v = C.CUT["dive"]
    return lerp(R0, 436, ease((t - a) / 1.34) ** 1.2) * (1 + .05 * clamp((t - 6.7) / .8)) if t < v else 457.8 * np.exp(1.95 * inn((t - v) / (C.DROP - v), 2.1))
def inner(t):
    n, k = C.lips("andar", t); k = clamp(k, 0, 101); return F.film(clean(F32(clip(n, k)))[:1008], 1.42, .88, 1.05, .95, F.ROOMWB)
def look(t, i):
    R = size(t); v = clamp((t - C.CUT["dive"]) / (C.DROP - C.CUT["dive"])); g = ease((R - R0) / 396); fy = lerp(1190 + R0, 1392, g); cy = fy - R if v <= 0 else lerp(1392 - 457.8, 930, ease(v)); k = .96 * ease((t - 5.72) / .85); o = black()
    im = inner(max(t, 5.40)) if k > 0 else None; flat = ease((v - .35) / .6); see = bulge(im, 1285, 560, 740, flat, R / 1.85) if k > 0 else None; light = lerp(.80, .92, g)
    if k > 0 and v < .6:                                                                                                       # what is inside lights the floor around it
        c = im[::16, ::16].reshape(-1, 3).mean(0); d = np.sqrt(((XX - 540) / (R * 1.45)) ** 2 + ((YY - fy) / (R * np.where(YY > fy, .34, .13))) ** 2); o += (np.exp(-d ** 2 * 1.3) * k * .50 * (1 - v / .6))[..., None] * c
    draw(o, 540, cy, R, reflect=.42 * (1 - v), floor_y=fy if v <= 0 else cy + R, k=k, inside=see, roll=5.94 + .25 * (t - 5.3), light=light * (1 - v))
    if t > C.W["ANDAR"] - .05:
        ms = [word(x, 186) for x in ("ANDAR", "KYA", "HAI?")]; gap = 64; tot = sum(m.shape[1] for m in ms) + 2 * gap; x = 540 - tot / 2; z = 1 + 1.5 * inn(v * 1.4, 2)
        for m, tw in zip(ms, (C.W["ANDAR"], C.W["KYA"], C.W["HAI"])): u = out((t - tw) / .16, 3); stamp(o, m, 540 + (x - 540) * z, 455 + (1 - u) * 22 - 560 * (z - 1), GOLD, u * (1 - ease(v * 1.7)), s=z, blur=4 * (1 - u) + 14 * v, anchor=(0, 1)); x += m.shape[1] + gap
    if v > 0: o = F.zoomblur(o, .02 + .22 * v ** 2, 540, 930); o = o * (1 + 1.1 * inn(v, 5)) + .55 * inn(v, 7)
    return finish(o, i, .34, .85, .62, 30)
