"""The scenes of BAAHAR NIKAL. Each takes (t, i) and returns the picture before film() puts it on stock."""
from look import *
from look import _I, _D, _T
CUT, L = B.CUT, B.W
GREEN = np.float32([.60, 1.0, .78]); STEEL = np.float32([1.0, .97, .86]); RED = np.float32([.11, .13, .88]); WARM = np.float32([.66, .86, 1.0])
line = lambda o, t, k, off=None, **q: sub(o, t, L[k], off=off, **q) if off is None or t < off + .1 else o
def put(w, o, a): a = a[..., None]; w = w[..., None] if w.ndim == 2 else w; return w * (1 - a) + o * a
def hold(t, a, b, n=34):
    """Frame of a short clip, running there and back."""
    u = (a + b * t) % (2 * n - 2); return u if u < n else 2 * n - 2 - u
# ---------------------------------------------------------------- 0: are you scared?
def ask(t, i):
    im, a, z = man("listen", 4 + 24 * t, 590, 790, 1.10); Z = plane(z, 590, 880, 1300); x, y, h, p = keys(t, (0, 1000, 700, 340, 7.8), (.40, 860, 330, 330, 7.6), (.80, 660, 240, 360, 5.0), (1.10, 1010, 690, 330, 7.2), (1.55, 1090, 940, 210, 7.6), (2.0, 860, 1420, 230, 4.6)); o = lit(im, z, [(x, y, Z + h, GREEN, p * (.86 + .22 * loud(t)), 430)], flat=.40) * sink(1040, 1420)
    w = up(world("teller", hold(t, 4, 15), t, 751, 331, 2.0, ox=890, oy=670, blur=2.0, amp=.85, hi=.50)) * .50 * sink(1150, 1700)[..., 0]; o = put(w, o, a); line(o, t, "dar", 1.0); return line(o, t, "lagta", 1.92)
# ---------------------------------------------------------------- 2.0: you ask me for your own story?
def _old(i, ox, oy, s):
    """The old man of the shot group2 from the doubled window; source point (905, 300) lands on (ox, oy)."""
    k = int(np.clip(round(i), 98, 153)); d = WD / "clips/group2x"; im = cv2.imread(str(d / f"u{k:04d}.jpg")); a = cv2.imread(str(d / f"a{k:04d}.png"), 0); z = dep("group2", i); c = clip("group2", k).shape[1] / z.shape[1];
    M = np.float32([[s / 2, 0, ox - (905 - 600) * s], [0, s / 2, oy - 300 * s]]); Mz = np.float32([[s * c, 0, ox - 905 * s], [0, s * c, oy - 300 * s]]); W_ = lambda q, m, bm: cv2.warpAffine(q, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=bm); return clean(F32(W_(im, M, cv2.BORDER_CONSTANT))), W_(a, M, cv2.BORDER_CONSTANT).astype(np.float32) / 255, W_(z, Mz, cv2.BORDER_REPLICATE)
def kahani(t, i):
    u = (t - CUT["kahani"]) / 2.14; f = B.frame("group2", "apni", t); hx_, hy_, *_ = TR["group2"][str(int(np.clip(round(f), 80, 163)))]; s = 2.16 + .22 * float(sm(u)); im, a, z = _old(f, 560, 700, s); Z = plane(z, 560, 760, 1300); q = loud(t); x, y, h, p = keys(t, (2.0, 330, 820, 330, 8.5), (3.0, 520, 900, 380, 9.0), (4.14, 700, 860, 330, 9.0))
    o = lit(im, z, [(x, y, Z + h, GREEN * .6 + STEEL * .4, p * (.80 + .45 * q), 330)], amb=.0, flat=.62); m = np.exp(-(((XX - 560) / 330) ** 2 + ((YY - 800) / 430) ** 2) ** 1.6)[..., None] * a[..., None]; g = lum(im)[..., None]; bw = np.clip((g - .02) / .62, 0, 1.2) ** .95 * .34; o = bw * (1 - m * .75) + (o * m + g * 0); o = o * (sm(YY / 260) * 1.0)[..., None] * sink(1250, 1750); return line(o, t, "apni", 4.06, wide=560, y=1440)
# ---------------------------------------------------------------- the wall and what he calls him
def _name(t, k, shot_, line_, f, mark, at, lamp, col, base, seed, x0=590, y0=960, s=1.02, dec=.34):
    im, a, z = man(shot_, f, x0, y0, s); Z = plane(z, x0, y0 + 90, 1300); e = max(base, hit(t, *at, dec=dec) * 1.05, loud(t) * .85); e = e * (0.985 if t > at[0] - .03 else .5); x, y, h, p, wd = lamp; j = 9 * np.exp(-max(0, t - at[-1]) / .09) * np.sin(70 * (t - at[-1])) if t > at[-1] else 0.0
    o = lit(im, z, [(x, y, Z + h, col, p * e, 520)], amb=.006, flat=.40); w = wall(t, mark, [(x + (90 if x > 540 else -90), y - 150, wd, 9.5 * e, 430)], amp=.42, seed=seed, shade=a, oy=j + 8, dark=.60, s=.93); return put(w * (sm(YY / 170) * sink(1200, 1650)[..., 0]), o * sink(1150, 1500), a)
def kaayar(t, i): b = L["kaayar"][0][0]; return line(_name(t, 0, "tears", "kaayar", 142 + 24 * (t - CUT["kaayar"]), "kaayar", (b, b + .21), (1010, 640, 300, 8.4, 330), STEEL, .03 if t < 4.95 else 0.0, 3), t, "kaayar", 4.98)
# ---------------------------------------------------------------- 5.1: who are you afraid of? who is even here?
SELF = [("stern1", 42, 178, 742, 150, "beta", 1), ("grin", 52, 968, 706, 156, "manager", -1), ("weary", 42, 356, 596, 122, "engineer", 1), ("stern2", 92, 735, 566, 118, "sharif", 1), ("smile", 42, 545, 470, 104, "normal", 1)]
FACEH = lambda n, i: (lambda e: e[7] - (e[1] + e[3]) / 2)(eyes(n, i))
@lru_cache(maxsize=4)
def _tag(s): f = _T.truetype(str(Path.home() / ".local/share/fonts/studio/IBMPlexMono-Medium.ttf"), 52); im = _I.new("L", (int(f.getlength(s)) + 24, 76)); _D.Draw(im).text((12, 2), s, 255, f); return cv2.resize(np.asarray(im), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
def _box(o, x, y, w, h, s, a):
    c = np.float32([.88, .92, .92]); x0, y0, x1, y1 = int(x - w / 2), int(y - h / 2), int(x + w / 2), int(y + h / 2); q = 26
    for X, Y, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        for (p, r) in (((X, Y), (X + dx * q, Y + dy * 2)), ((X, Y), (X + dx * 2, Y + dy * q))): u0, u1 = sorted((p[0], r[0])); v0, v1 = sorted((p[1], r[1])); u0, u1, v0, v1 = max(u0, 0), min(u1, W), max(v0, 0), min(v1, H); o[v0:v1, u0:u1] = o[v0:v1, u0:u1] * (1 - a) + c * a
    m = _tag(s); X, Y = max(6, x0), y0 - m.shape[0] - 5; X = min(X, W - m.shape[1] - 6); R = o[Y:Y + m.shape[0], X:X + m.shape[1]]; k = (m[:R.shape[0], :R.shape[1]].astype(np.float32) / 255 * a)[..., None]; R *= 1 - k; R += c * k
def crowd(t, i):
    T0 = CUT["crowd"]; lx = float(np.interp(t, [6.92, 8.14], [-160, 1260])); go = float(sm((t - 6.86) / .10)) * float(1 - sm((t - 8.14) / .14)); o = up(world("teller", 12, t, 700, 300, 2.0, blur=11, amp=.5, seed=9, hi=.7)) * .10 * sink(1000, 1450)[..., 0]; o = np.repeat(o[..., None], 3, 2)
    for k, (n, f0, x, y, fh, s, fl) in sorted(enumerate(SELF), key=lambda q: q[1][4]):
        on = float(sm((t - T0 - .10 - .13 * k) / .16)); d = lx - x; gone = d > 0 and go > 0 or t > 8.14; dx, dy, _r = sway(t, .16, 20 + k); g = np.clip(1 - max(0, d) / 60, 0, 1) if gone else 1.0
        if t > 8.14: g = 0.0
        if on > .01 and g > .01:
            f = f0 + (10 if n == "weary" else 20) * (t - T0); sc = fh / FACEH(n, f); im, a, _z = man(n, f, x + dx, y + dy, sc, keep=.7, flip=fl < 0); l = lum(im); l = np.clip((l - .015) / .50, 0, 1.2) ** .9; near = np.exp(-(d / 190) ** 2) * go; o = put(o, (l * (.50 + 1.4 * near) * (sm((y + fh * 3.6 - YY) / (fh * 1.7))))[..., None] * ONE, a * on * g)
        _box(o, x + dx, y + dy + fh * .28, fh * 2.05, fh * 2.55, "koi nahi" if g < .5 else s, .62 * on * float(1 - sm((t - 8.10) / .22)))
    f = B.frame("listen", "kisse", t); im, a, z = man("listen", f, 540, 1010, .92); Z = plane(z, 540, 1080, 1300); top = (760, 420, Z + 330, GREEN * .5 + STEEL * .5, 9.0 * (.80 + .45 * loud(t)) * (1 - .80 * go), 430); lamps = [top] + ([(lx, 900, Z + 300, STEEL, 7.5 * go, 330)] if go > .02 else []); q = lit(im, z, lamps, amb=.004, flat=.40) * sink(1200, 1480)
    if go > .02: o = o + (np.exp(-((XX - lx) / 90) ** 2) * np.exp(-((YY - 640) / 520) ** 2) * .055 * go)[..., None] * STEEL
    o = put(o, q, a); line(o, t, "kisse", 6.62); return line(o, t, "kaun", 8.34)
# ---------------------------------------------------------------- 8.4: nose to nose
def bata(t, i):
    two = t >= 9.03; f = B.frame("faces", "bol" if two else "bata", t); s = 1.25 if not two else 1.37 + .05 * (t - 9.03); at = L["bata"][0][0] if not two else L["bol"][0][0]; j = 13 * np.exp(-max(0, t - at) / .08) * np.sin(62 * (t - at)) if t > at else 0.0; im, a, z = shot("faces", f, 850 if not two else 825, 340, s, 540 + j, 800, rot=-1.0 if two else 1.2); g = gap(f); M = lambda x, y: (540 + j + (x - 825) * s, 800 + (y - 340) * s); x, y = M((g[0] + g[2]) / 2, (g[1] + g[3]) / 2); Z = plane(z, *np.clip(M(g[2] + 60, g[3]), 60, 1000), 1300); e = .45 + .75 * loud(t) + .5 * hit(t, at, dec=.2)
    o = lit(im, z, [(x + 10, y + 40, Z + 190, STEEL * .7 + GREEN * .3, 8.0 * e, 330)], amb=.004, flat=.40, sat=.40); bw = np.clip((lum(im) - .02) / .7, 0, 1)[..., None] * .20; o = put(bw * ONE, o, a) * edges(800, s, 842, 240, 300, 340); o = line(o, t, "bata", 9.02) if not two else line(o, t, "bol", 9.84); return o
# ---------------------------------------------------------------- 9.9: what is inside your heart?
def andar(t, i):
    u = (t - 9.9) / 4.5; f = (t - 9.21) * 24; s = 1.14 + .34 * float(sm(u)); im, a, z = man("tears", max(f, 15), 590, 830, s); Z = plane(z, 590, 830 + 85 * s, 1300); x, y, h, p, r = keys(t, (9.90, 1080, 900, 170, 0, 250), (10.15, 960, 980, 170, 10, 250), (10.95, 660, 1290, 170, 10, 260), (11.70, 170, 960, 190, 11, 300), (12.45, 420, 380, 240, 9.5, 300), (13.10, 900, 560, 230, 10, 290), (13.72, 800, 830, 300, 9.0, 330), (14.36, 760, 800, 330, 9.5, 340)); x += 22 * float(wob(t, 2.1, 31)); y += 18 * float(wob(t, 2.4, 33))
    off = 1 - float(sm((t - CUT["dead"]) / .05)); o = lit(im, z, [(x, y, Z + h, STEEL, p * off * (.90 + .20 * loud(t)), r)], amb=.0035 + .075 * (1 - off) * (1 + .5 * hit(t, 14.56, 14.75, dec=.12)), flat=.42) * sink(1150, 1500) * a[..., None]; m = np.exp(-(((XX - x) / 300) ** 2 + ((YY - y) / 300) ** 2)); d = fbm(W, H, 300, 91, 4); o = o + (m * (.020 + .030 * d) * off * (1 - a * .8))[..., None] * STEEL
    line(o, t, "andar", 12.40); return line(o, t, "tu", 14.42)
# ---------------------------------------------------------------- 15.0: me? what do I want?
def main(t, i):
    f = B.frame("tears", "main", t); on = float(sm((t - CUT["main"]) / .16)); im, a, z = man("tears", f, 590, 830, 1.12, keep=.45); im = demag(im); l = lum(im)[..., None]; o = np.clip(l + (im - l) * .74, 0, None) ** .94 * 1.45 * sink(1120, 1480); w = up(world("teller", hold(t, 9, 12), t, 751, 331, 1.7, ox=930, oy=690, blur=8, amp=.45, seed=5, hi=.55)) * .26 * sink(1150, 1650)[..., 0]; o = put(w, o, a) * on; return line(o, t, "main", 16.62)
# ---------------------------------------------------------------- 16.7: Heer in his heart, and he looks for her in the wasteland
PULSE = (16.90, 17.60, 17.86)
def heer(t, i):
    f = B.frame("tears", "heer", t); u = (t - 16.7) / 1.8; s = 1.06; im, a, z = man("tears", f, 590, 790, s, keep=.2); Z = plane(z, 590, 880, 1300); e = float(sm((t - 16.76) / .5)) * (.72 + .30 * hit(t, 17.02, 17.19, 17.86, 18.03, dec=.16) + .20 * loud(t)); y = 1400 - 50 * u; o = lit(im, z, [(610, y, Z + 210, RED, 12.5 * e, 420), (610, y, Z + 420, RED, 3.2 * e, 700)], amb=.004, flat=.42) * a[..., None] * sink(1230, 1430)
    d = np.sqrt(((XX - 600) / 1.0) ** 2 + ((YY - 1345) / .85) ** 2); g = np.exp(-(d / 230) ** 2) * .34 + np.exp(-(d / 100) ** 2) * .34; o = o + (g * e)[..., None] * np.float32([.10, .16, 1.0]) * .85; return sub(o, t, L["heer"][:4], off=CUT["waste"] - .06)
@lru_cache(maxsize=1)
def _waste(): q = np.load(ND / "plates/waste.npz"); return {k: q[k] for k in q.files}
def waste(t, i):
    q = _waste(); fx, fy, px, cx, FY, G = q["foot"]; u = (t - CUT["waste"]) / (CUT["farebi"] - CUT["waste"]); zoom = 1.50 - .48 * float(sm(u * .55 + .45) - sm(.45)) / float(1 - sm(.45)); e = .80 + .35 * hit(t, 18.70, 19.55, 20.35, dec=.22) + .2 * loud(t); gz = np.float32([cx + 3, FY - 4, G + 19]); D = gz - q["P"]; d2 = (D ** 2).sum(-1); nl = np.clip((q["N"] * D).sum(-1) / np.sqrt(d2 + 1e-3), 0, 1); red = nl / (1 + d2 / 15 ** 2) * 2.4 * e
    k = np.clip(q["key"] - .05, 0, 1) ** 1.25 * (1 - q["fog"]) * 1.75 + q["fog"] * .12; o = k[..., None] * np.float32([1.04, 1.0, .95]) + red[..., None] * RED * (1 - q["fog"])[..., None]
    f = 4 + 15 * (t - CUT["waste"]); im = clip("kneel", f); a = alpha("kneel", f); a = cv2.resize(a, im.shape[1::-1]); hpx = 31.0 * px; sc = hpx / 842; step = 5.0 * (t - CUT["waste"]); M = np.float32([[sc, 0, fx - 300 * sc + step], [0, sc, fy - 842 * sc + 3]]); big = 2; mm = M * big; hh, ww = int(hpx * big) + 20, int(620 * sc * big); mm[0, 2] -= (fx - ww / 2 / big) * big; mm[1, 2] -= (fy - hh / big + 8) * big; c = cv2.warpAffine(cv2.GaussianBlur(im, (0, 0), 1.6), mm, (ww, hh), flags=cv2.INTER_AREA); ca = cv2.warpAffine(cv2.GaussianBlur(a, (0, 0), 1.6), mm, (ww, hh), flags=cv2.INTER_AREA).astype(np.float32) / 255
    c = cv2.resize(c, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA).astype(np.float32) / 255; ca = cv2.resize(ca, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); h, w = ca.shape; vy = np.linspace(0, 1, h)[:, None]; ca = ca * (1 - sm((vy - .84) / .14)); X, Y = round(fx - ww / 2 / big), round(fy - hh / big + 8); vx = np.linspace(0, 1, w)[None]; l = lum(c)
    fig = l[..., None] * ONE * .42 + l[..., None] * RED * (3.4 * e * np.exp(-((vy - .34) / .20) ** 2) * sm((vx - .30) / .4))[..., None]; R = o[Y:Y + h, X:X + w]; R *= 1 - ca[..., None]; R += fig * ca[..., None]
    hx0, hy0 = fx + step + 20, fy - hpx * .66; d = np.hypot(XX - hx0, YY - hy0); o = o + (np.exp(-(d / 10) ** 2) * 1.0 + np.exp(-(d / 24) ** 2) * .22 + np.exp(-(d / 170) ** 2) * .035)[..., None] * np.float32([.12, .20, 1.0]) * e
    n = fbm(W + 900, H, 340, 93, 4)[:, int(330 * (t - 18.5)):][:, :W]; n2 = fbm(W + 1400, H, 150, 94, 3)[:, int(600 * (t - 18.5)):][:, :W]; band = np.exp(-((YY - fy - 40) / 420) ** 2); dust = np.clip(n * n2 * 2.6 - .42, 0, 1) * band * .22; o = o * (1 - dust[..., None] * .5) + dust[..., None] * np.float32([.55, .55, .55]) + (dust * np.exp(-(np.hypot(XX - hx0, (YY - hy0) * 1.4) / 210) ** 2) * .9 * e)[..., None] * RED
    A = cv2.getRotationMatrix2D((float(fx), float(fy - hpx * .5)), 1.6 * (1 - u), zoom); A[1, 2] += -120 * (1 - u) - 40; o = cv2.warpAffine(o, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * (1 - .62 * sm((YY - 1180) / 620))[..., None]; return sub(o, t, L["heer"][4:], off=CUT["farebi"] - .05)
def farebi(t, i): b = L["farebi"][0][0]; return line(_name(t, 1, "tears", "farebi", B.frame("tears", "farebi", t), "farebi", (b, b + .33), (1030, 700, 290, 10.5, 330), RED, .05, 5), t, "farebi", 21.84)
def dhoke(t, i): b = L["dhoke"][0][0]; return line(_name(t, 1, "tears", "dhoke", B.frame("tears", "dhoke", t), "dhoke", (b, b + .28), (180, 720, 300, 11.0, 330), RED, .05, 6), t, "dhoke", 22.84)
# ---------------------------------------------------------------- 22.9: get out. come out.
def _teller(t, shot_, f, cx, cy, s, ox, oy, lamp, e):
    im, a, z = shot(shot_, f, cx, cy, s, ox, oy); x, y, h, p, r = lamp; Z = plane(z, np.clip(ox, 40, 1040), np.clip(oy, 40, 1800), 1300); o = lit(im, z, [(x, y, Z + h, RED, p * e, r)], amb=.004, flat=.55, sat=.8); bw = np.clip((lum(im) - .02) / .7, 0, 1)[..., None] * .13; return (put(bw * ONE, o, a) + bw * .25) * edges(oy, s, 842, 260, 320, cy) * (.28 + .72 * sink(980, 1420))
def nikal(t, i):
    N_ = L["nikal"]; b = [N_[0][0], N_[2][0], N_[4][0] - .24]; e = .52 + .78 * loud(t); j = lambda at: 14 * np.exp(-max(0, t - at) / .08) * np.sin(62 * (t - at)) if t > at else 0.0
    if t < 23.56: o = _teller(t, "bow", B.frame("bow", "nikal", t), 1075, 270, 1.62, 590 + j(b[0]), 760, (300, 760, 330, 9.5, 430), e); return sub(o, t, N_[:2], off=23.52)
    if t < 24.66:
        f = 612 + 24 * (t - 23.56); im, a, z = man("tears", f, 520, 960, 1.0); Z = plane(z, 520, 1040, 1300); st = 0 if t < 23.66 else 1 if t < 23.90 else 2; w = np.repeat((up(world("teller", 12, t, 700, 300, 2.0, blur=11, amp=.5, seed=9, hi=.7)) * .07 * sink(1000, 1450)[..., 0])[..., None], 3, 2)
        if st: fh, x, y = ((150, 800, 640), (262, 800, 640))[st - 1]; g = 60 + 24 * (t - 23.56); q, qa, _ = man("smile", g, x, y, fh / FACEH("smile", g), keep=.8); l = np.clip((lum(q) - .015) / .5, 0, 1.2) ** .9; w = put(w, (l * (.50 + .25 * loud(t)))[..., None] * ONE * sink(*((860, 1180) if st == 1 else (1150, 1600))), qa)
        o = lit(im, z, [(960, 1120, Z + 300, RED, 11.0 * e, 460)], amb=.006, flat=.4) * sink(1180, 1500); return sub(put(w, o, a), t, N_[2:4], off=24.60)
    dark = 1 - float(sm((t - 25.58) / .06)); f = B.frame("bow", "nikal", t); o = _teller(t, "bow", f, 1000, 260, 1.75, 560 + j(b[2]), 740, (300, 780, 330, 8.0, 430), e) if t < 24.90 else _teller(t, "rise", min(B.frame("rise", "nikal", t), 20), 1090, 260, 1.85, 580 + j(b[2]), 740, (300, 780, 330, 8.0, 430), e); return sub(o * dark, t, N_[4:], off=25.60)
# ---------------------------------------------------------------- 25.86: the song. somebody else has been in there all along
def _lamp(t):
    """One slow lamp. It leaves on the right, and comes back from the left on somebody else."""
    return keys(t, (25.86, 40, 760, 330, 0), (26.02, 110, 740, 340, 7.4), (27.60, 1010, 760, 340, 7.4), (28.02, 1330, 820, 300, 0), (28.20, -240, 760, 420, 0), (28.60, 90, 720, 460, 7.0), (29.90, 420, 640, 620, 7.0), (31.2, 620, 620, 700, 7.0), (32.53, 660, 640, 700, 7.0))
def drop(t, i):
    x, y, h, p = _lamp(t); calm = 1 - float(sm((t - 28.3) / 2.6)); X0, Y0 = 575, 830; other = t >= 28.12; push = float(np.clip((t - 28.12) / (CUT["hai"] - 28.12), 0, 1))
    if not other: f = 440 + 24 * (t - 25.86); im, a, z = man("tears", f, X0, Y0, 1.10, keep=.15); Z = plane(z, X0, Y0 + 90, 1300); o = lit(im, z, [(x, y, Z + h, WARM, p, 470)], amb=.006, flat=.34, sat=.58, dull=.45)
    else: f = 42 + 23.5 * (t - 28.12); im, a, z = man("smile", min(f, 139), X0 - 20, Y0, 338 * (1.02 + .20 * push) / FACEH("smile", 80), keep=float(sm((t - 29.6) / 1.5)) * .9 + .05); Z = plane(z, X0 - 20, Y0 + 90, 1300); o = lit(im, z, [(x, y, Z + h, np.float32([.93, .97, 1.0]), p, 520)], amb=.006, flat=.22, sat=.20, dull=.45, cast=.45, bump=.10)
    w = wall(t, "song", [(x, y + 60, 400, 5.2 * p / 7, 560)], amp=.42 * calm + .02, seed=7, shade=a, dark=.62, s=.94 + .05 * push, dig=1.5, lime=1.15); o = o * sink(1230, 1560); return song(put(w * (sm(YY / 170) * sink(1300, 1750)[..., 0]), o, a), t)
def song(o, t):
    T = B.SUNG
    for k, (a, b) in dict(tu=(T["tu"], T["koi"]), koi=(T["koi"], T["aur"]), aur=(T["aur"], T["hai"]), hai=(T["hai"], CUT["black"])).items():
        if a - .05 <= t < b: o = sub(o, t, [(a, k)], off=b - .16, px=74, col=(.66, .86, 1.0))
    return o
def hai(t, i):
    """He gets up and goes. What was written behind him all this time can be read."""
    T0 = CUT["hai"]; f = 33 + 22.5 * (t - T0); v = float(sm((t - T0 - .45) / .95)); s = 1.42; im = clip("rise", min(f, 70)); a = alpha("rise", min(f, 70)); a = a if a.shape == im.shape[:2] else cv2.resize(a, im.shape[1::-1]); z = dep("rise", min(f, 70)); z = cv2.resize(z, im.shape[1::-1], interpolation=cv2.INTER_LINEAR); xx = np.arange(a.shape[1], dtype=np.float32); a = (a * (1 - sm((xx - 800) / 60))[None]).astype(np.uint8); ox, oy = 560 - 980 * v, 780 + 60 * v; M = np.float32([[s, 0, ox - 405 * s], [0, s, oy - 185 * s]]); g = lambda q, bm=cv2.BORDER_CONSTANT: cv2.warpAffine(q, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=bm)
    im, a, z = clean(F32(g(im))), g(a).astype(np.float32) / 255, g(z, cv2.BORDER_REPLICATE); a = a * sm((YY - (oy - 185 * s)) / 60); Z = plane(z, np.clip(ox, 60, 1020), 900, 1300); p = 7.0 * float(1 - sm((t - CUT["black"] + .03) / .03)); lx, ly, lh = keys(t, (32.53, 660, 700, 430), (33.7, 420, 1290, 520), (36, 380, 1330, 520)); o = lit(im, z, [(700, 600, Z + 420, WARM, p * .62, 520)], amb=.004, flat=.30, sat=.6, dull=.45) * a[..., None] * sink(1230, 1560); w = wall(t, "song", [(lx, ly, lh, p * .72, 760)], amp=.02, seed=7, shade=a, dark=.62, s=.99 - .05 * float(sm((t - T0) / 2.0)), dig=1.5, lime=1.15); o = o + (w * (sm(YY / 170) * sink(1350, 1800)[..., 0]) * (1 - a))[..., None] * np.float32([.90, .97, 1.0]); return song(o, t)
def black(t, i):
    o = black_(); T0 = CUT["black"]; a = [(T0 + .22, "baahar"), (T0 + .22, "nikal.")]; b = [(T0 + 1.0, "kamre"), (T0 + 1.0, "se"), (T0 + 1.0, "nahi.")]; o = sub(o, t, a, y=890, px=96, wide=1040); o = sub(o, t, b, y=1016, px=66, a=.80, wide=1040); u = float(sm((t - T0 - 1.45) / .3)); return sub(o, t, [(T0 + 1.5, "forma")], y=1330, px=44, a=.62) if u > 0 else o
black_ = K.black
