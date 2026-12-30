"""He never left. The wall goes quiet, one tile at a time. So... run. 30.72 to the end."""
from base import *
import s1_wall as s1
HIT, SLAM = 37.96, 37.70                                                                                  # the mirror arrives, then breaks on the word
SUB = rgb("ffe435"); DOT = rgb("ff4f2a")

# ------------------------------------------------ he never left: the first shot again, but now the light comes on
def never(c, t):
    u = t - 31.22; s = 1.15 + .05 * ease(u / 1.8); sx, sy, r = shake(t, .5); im = F32(cam(clip("whisper", 41 + max(0, u) * 15), 1386, 505, s, W, 1159, 540 + sx, 581 + sy, r)); im = bloom(film(im, 1.30), .3) * feather(1159, W, 40, 90)
    x = np.arange(W, dtype=np.float32); strip = np.clip((250 - x) / 70, 0, 1)[None, :, None]; fl = 0 if u < 0 else (.9, 0, .5, 0, 1)[min(4, int(u / .05))]; face_ = ease((u - .22) / .30); k = strip * fl * lerp(1, .30, ease((u - .4) / .4)) + (1 - strip) * face_ * s1.SHADE.clip(.3, 1)
    c[379:379 + 1159] = im * k
    for i, (w, a, _) in enumerate(WT["never"]):
        q = out((t - a + .05) / .28)
        if q > 0:
            m = mask(w, "sans", 118, 66 + int(46 * (1 - q)), 1196 + 112 * i, "ls", -5); b = 11 * (1 - q); put(c, cv2.GaussianBlur(m, (0, 0), b) if b > .6 else m, WHITE, q)
    c *= 1 - ease((t - 32.82) / .16)

# ------------------------------------------------ the wall switches off
CELL = {(-1, -2): ("he's just", 0, 1), (0, -2): ("waiting", 2, 2), (1, -2): ("for you", 3, 4), (-1, -1): ("to", 5, 5), (0, -1): ("stop", 6, 6), (1, -1): ("saying", 7, 7)}
def off_time(i, j):
    if (i, j) == (0, 0): return 36.30
    if (i, j) in CELL: return WT["waiting"][CELL[i, j][1]][1] - .16
    r = s1.h2(i + 40, j + 40, 997, 9) / 997; d = np.hypot(i, j * 1.2) / 4.6; return 33.10 + 2.05 * (.72 * r + .28 * (1 - min(1, d))) ** 1.15
def tv(c, q, x, y, v):
    """An old television going off: the picture folds to a line, the line to a dot."""
    h, w = q.shape[:2]; cx, cy = x + w / 2, y + h / 2
    if v < .5: hh = max(3, int(h * (1 - v / .5) ** 1.6)); ww = w; p = cv2.resize(q, (w, hh), interpolation=cv2.INTER_AREA) * (1 + 1.6 * v) + v * .5
    else: hh = max(2, int(h * .010)); ww = max(4, int(w * (1 - (v - .5) / .5) ** 1.5)); p = np.ones((hh, ww, 3), np.float32) * 1.1
    x0, y0 = int(cx - ww / 2), int(cy - hh / 2); a, b, d, e = max(0, x0), min(W, x0 + ww), max(0, y0), min(H, y0 + hh)
    if a < b and d < e: c[d:e, a:b] = p[d - y0:e - y0, a - x0:b - x0]
def quiet(c, t):
    S = W / 7 * (7 / 3.05) ** ease((t - 33.0) / 2.4) * (1 + .012 * (t - 33)); near = ease((t - 34.75) / .8); Sy = S * 16 / 9; ex = ease((t - 33.05) / .25) if t < 33.4 else 1
    n = int(W / S / 2) + 2; k = int(H / Sy / 2) + 2; cy = lerp(960, 1080, ease((t - 33.6) / 1.6))
    for j in range(-k, k + 1):
        for i in range(-n, n + 1):
            x0, x1, y0, y1 = (int(round(540 + (i - .5) * S)), int(round(540 + (i + .5) * S)), int(round(cy + (j - .5) * Sy)), int(round(cy + (j + .5) * Sy)))
            A, B, C_, D = max(x0, 0), min(x1, W), max(y0, 0), min(y1, H)
            if A >= B or C_ >= D: continue
            v = (t - off_time(i, j)) / (.20 if (i, j) == (0, 0) else .15)
            if v >= 1:
                if (i, j) in CELL:                                                                                  # words sit where the faces were
                    txt, a, b = CELL[i, j]; ws_ = txt.split(); f = max(12, int(S * .27)); full = font("sans", f).getlength(txt); xx = 540 + i * S - full / 2
                    if j == -1: g = font("sans", f); xx = lerp(xx, 540 - g.getlength("to stop saying") / 2 + g.getlength(("", "to ", "to stop ")[i + 1]), near)
                    for q, w in enumerate(ws_):
                        k2 = out((t - WT["waiting"][a + q][1] + .05) / .16)
                        if k2 > 0: put(c, mask(w, "sans", f, int(xx), (y0 + y1) // 2, "lm", -max(1, f // 30)), WHITE, k2 * (1 - ease((t - 36.22) / .1)))
                        xx += font("sans", f).getlength(w + " ")
                continue
            vv, o, l = s1.look(i + s1.TI, j + s1.TJ); q = s1.tile(vv, o, l, t, x1 - x0, y1 - y0, 1.0 if (i, j) != (0, 0) else 1 - ease((t - 35.3) / .1))
            if (i, j) == (0, 0) and t > 35.3:
                for z, (w, a, _) in enumerate(WT["fine2"]):
                    h_, w_ = q.shape[:2]; f = int(w_ * .15)
                    if t >= a - .03: q = put(q, mask(w, "arch", f, int(w_ * (.42 if z == 0 else .46)), int(h_ * .835), "rm" if z == 0 else "lm", 0, w_, h_, 100, 620), SUB)
            if v > 0: tv(c, q, x0, y0, v)
            else: c[C_:D, A:B] = q[C_ - y0:D - y0, A - x0:B - x0]
    c *= ex
    if t > 36.48: c *= 0

# ------------------------------------------------ so...
def so(c, t):
    i = 72 - (SLAM - t) * 30; u = t - 36.62; hgt = 758; im = F32(cam(clip("rise", i), 640 - 60 * ease((t - 37.25) / .45), 421, .90 * (1 + .03 * u), W, hgt)); im = film(im, 1.42, .86, 1.12, .92, SHEDWB); im = im * feather(hgt, W, 26, 40) * ease(u / .16); k = ease((t - SLAM + .20) / .20)
    if k > 0: n = int(3 + 260 * k) | 1; im = cv2.blur(im, (n, 1))
    c[600:600 + hgt] = im; k = out((t - ws("so") + .05) / .25)
    if k > 0: put(c, mask("so\u2026", "sans", 132, 66, 520, "ls", -5), WHITE, k)

# ------------------------------------------------ run: out through the mirror
CX, CY = 560, 1130
_P = {}
def plate():
    """The hillside without him, him without the hillside."""
    if not _P:
        im = cv2.imread(str(PH / "25.png")); a = cv2.imread(str(PH / "25_cut.png"), -1)[..., 3]; s = 1500 / 2100; im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA); a = cv2.resize(a, im.shape[1::-1], interpolation=cv2.INTER_AREA)
        q = cv2.resize(im, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); m = cv2.dilate(cv2.resize(a, q.shape[1::-1]), np.ones((11, 11), np.uint8)); fill = cv2.resize(cv2.inpaint(q, (m > 20).astype(np.uint8) * 255, 6, cv2.INPAINT_TELEA), im.shape[1::-1], interpolation=cv2.INTER_CUBIC).astype(np.float32)
        h, w = a.shape; yy, xx = np.mgrid[:h, :w].astype(np.float32); hill = cv2.remap(im, xx + 680, yy - 200, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); road = cv2.remap(im, xx + 680, yy + 116, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)      # borrow the hillside next to him
        line = 893 - .295 * (xx - 714); qq = im[::4, ::4].astype(np.float32); ok = ((yy < line - 16)[::4, ::4] & (cv2.dilate(m, np.ones((9, 9), np.uint8)) < 20)).astype(np.float32); g = lambda z: cv2.GaussianBlur(z, (0, 0), 34); sky = cv2.resize(g(qq * ok[..., None]) / (g(ok)[..., None] + 1e-4), (w, h), interpolation=cv2.INTER_CUBIC); ks = np.clip((line + 20 - yy) / 40, 0, 1)[..., None]; fill = fill * (1 - ks) + sky * ks      # sky is filled from sky only, so the dark hill can't bleed into it
        k1 = np.clip((yy - (893 - .295 * (xx - 714)) + 14) / 30, 0, 1)[..., None]; k2 = np.clip((yy - 1190) / 70, 0, 1)[..., None]; fill = fill * (1 - k1) + (hill * (1 - k2) + road * k2) * k1
        k = cv2.GaussianBlur(cv2.dilate(a, np.ones((25, 25), np.uint8)), (0, 0), 7).astype(np.float32)[..., None] / 255; _P.update(im=im, a=a, bg=(im * (1 - k) + fill * k).astype(np.uint8))
    return _P
@lru_cache(maxsize=1)
def cracks():
    """Glass broken from one point: rings of uneven wedges."""
    r = np.random.default_rng(11); n = 13; th = np.sort(np.linspace(0, 2 * np.pi, n, endpoint=False) + r.uniform(-.16, .16, n)); R = [0, 150, 380, 760, 1700]; P = [[(CX + R[k] * r.uniform(.8, 1.2) * np.cos(a + r.uniform(-.09, .09)), CY + R[k] * r.uniform(.8, 1.2) * np.sin(a + r.uniform(-.09, .09))) if k else (CX, CY) for a in th] for k in range(5)]; S = []
    for k in range(4):
        for j in range(n):
            q = [P[k][j], P[k][(j + 1) % n], P[k + 1][(j + 1) % n], P[k + 1][j]]; q = np.float32(q if k else [q[0], q[2], q[3]])
            if k and r.random() < .75: S += [q[[0, 1, 2]], q[[0, 2, 3]]]
            else: S.append(q)
    return S
YY, XX = np.mgrid[:H, :W].astype(np.float32)
def shift_in(f, q, e):
    """One piece of glass slips a few pixels, still in its frame."""
    x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int), (W, H))
    if x1 - x0 < 2 or y1 - y0 < 2: return f
    m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillConvexPoly(m, np.round((q - (x0, y0)) * 16).astype(np.int32), 255, cv2.LINE_AA, 4); k = m.astype(np.float32)[..., None] / 255
    b = f[y0:y1, x0:x1]; g = cv2.warpAffine(b, np.float32([[1, 0, e[0]], [0, 1, e[1]]]), (x1 - x0, y1 - y0), borderMode=cv2.BORDER_REPLICATE) * (1 + .022 * e[0]); f = f.copy(); f[y0:y1, x0:x1] = b * (1 - k) + g * k; return f
def slow(u): return u * 1.7 if u < .14 else .238 + (u - .14) * .16 if u < .55 else .3036 + (u - .55) * .16 + 1.5 * (u - .55) ** 2      # burst, hang in the air, then rush past
def glass(c, tex, u, behind):
    tau = slow(u); r = np.random.default_rng(5)
    for q in cracks():
        p = q.mean(0); e = r.random(8); z = 1 + (e[0] * 1.9 - .70) * tau * 1.6; front = z >= 1.0
        if front == behind or z < .1 or z > 5: continue
        v = p - (CX, CY); d = np.hypot(*v) + 1; o = p + v / d * (420 + 1500 * e[1]) * tau * (1 + 1.6 * max(0, z - 1)) + np.array([420 * tau, -60 * tau + 900 * tau * tau * .6]); ang = (e[2] - .5) * 5.5 * tau; sq = np.cos((e[3] - .5) * 7 * tau); sq = np.sign(sq) * max(.12, abs(sq)) if sq else .12
        M = np.float32([[np.cos(ang) * sq, -np.sin(ang)], [np.sin(ang) * sq, np.cos(ang)]]) * z; Q = (q - p) @ M.T + o; x0, y0 = np.floor(Q.min(0)).astype(int) - 2; x1, y1 = np.ceil(Q.max(0)).astype(int) + 2; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 - x0 < 3 or y1 - y0 < 3: continue
        T_ = np.hstack([M, (o - M @ p - (x0, y0))[:, None]]).astype(np.float32); im = cv2.warpAffine(tex[int(e[4] * 4) if u > .02 else 0], T_, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillConvexPoly(m, np.round((Q - (x0, y0)) * 16).astype(np.int32), 255, cv2.LINE_AA, 4); ln = np.zeros_like(m); cv2.polylines(ln, [np.round((Q - (x0, y0)) * 16).astype(np.int32)], True, 255, 2, cv2.LINE_AA, 4)
        if z > 1.7: b = (z - 1.7) * 7; m = cv2.GaussianBlur(m, (0, 0), b); im = cv2.GaussianBlur(im, (0, 0), b)
        k = m.astype(np.float32)[..., None] / 255 * .97; sh = .62 + .60 * abs(sq) + .5 * max(0, np.cos((e[3] - .5) * 7 * tau * 2 + e[5] * 6)) ** 12; box = c[y0:y1, x0:x1]; box *= 1 - k; box += k * im * sh; box += ln.astype(np.float32)[..., None] / 255 * .5
def smile_full(t): i = 60 + (t - HIT) * 30; x = F32(cam(clip("smile", i), 800, 520, 1.80, W, H, border=cv2.BORDER_REPLICATE)); return x, A32(cam(alpha("smile", i), 800, 520, 1.80, W, H, border=cv2.BORDER_REPLICATE))
@lru_cache(maxsize=2)
def textures(): x, a = smile_full(HIT); return [film(x, 1.22, 1.0, 1.12, .96), s1.variant(6, x, a), s1.variant(8, x, a), s1.variant(2, x, a)]
def run(c, t):
    u = t - HIT
    if u < 0:                                                                                               # he runs straight at the mirror: a whip in, a beat, then it cracks
        x, _ = smile_full(t); f = film(x, 1.22, 1.0, 1.12, .96); v = t - SLAM; put(f, mask("I'm fine.", "arch", 132, 540, 1600, "mm", 0, W, H, 100, 620), SUB); n = int(420 * (1 - ease(v / .10))) | 1
        if n > 2: f = cv2.blur(f, (n, 1))
        r = 2300 * out((u + .11) / .11, 2)
        if u > -.11:
            m = np.zeros((H, W), np.uint8); d = np.hypot(XX - CX, YY - CY)
            for j, q in enumerate(cracks()):
                z = np.random.default_rng(j); e = z.normal(0, 8, 2) * (u + .11) / .11; g, w_ = z.uniform(.25, 1), int(z.choice([1, 1, 2, 2, 4])); f = shift_in(f, q, e) if np.hypot(*(q.mean(0) - (CX, CY))) < r else f
                l = np.zeros_like(m); cv2.polylines(l, [np.round((q + e) * 16).astype(np.int32)], True, int(255 * g), w_, cv2.LINE_AA, 4); m = np.maximum(m, l)
            k = (m.astype(np.float32) / 255 * np.clip((r - d) / 120, 0, 1))[..., None]; f = f * (1 - k) + k * np.float32([1, 1, 1]); c[:] = split(f, 5)
        else: c[:] = f
        return
    P = plate(); e = out(u / .5, 3); go = max(0, u - 2.15); k = 1.27 * (1 + .10 * (1 - e)) + .012 * u; cx = 980      # the world slides back as he goes
    bg = cam(P["bg"], cx, 745, k, ox=540 + 60 * u + 700 * go * go, oy=960, border=cv2.BORDER_REPLICATE); n = int(1 + 90 * (1 - e) + 500 * go * go) | 1; bg = cv2.blur(bg, (n, 1)) if n > 2 else bg; im = film(F32(bg), 1.06, 1.12, 1.14, 1.35, np.array([.97, .99, 1.05], np.float32), .44); c[:] = im
    k2 = spring(u + .02, 1.7, 6); fall = ease((u - 2.72) / .22); wd = int(50 + 100 * out(u / .45, 3)) // 5 * 5; hh = int(560 * k2 * (1 - fall)); ww = int(lerp(700, 960, out(u / .45, 3)))
    if hh > 6: put(c, place(runw(wd), ww, hh, 540 - 40 * u * .5, 500 + 280 * fall), RED, 1)
    fx = 540 + 330 * (1 - out(u / .40, 3)) - 26 * u - 4200 * go * go; fy = 1210 - 70 * np.sin(np.pi * clamp(u / 2.9)) ; ro = 5 * (1 - e) - 2.2 * u * .5; al = cam(P["a"], cx, 1010, k * 1.02, ox=fx, oy=fy, rot=ro)
    glass(c, textures(), u, True)
    for j, col in enumerate((BLUE, ACID, RED)):                                                             # the three faces he wore, left behind him
        g = 1 - ease((u - .9 - .18 * j) / .9); d = (3 - j) * (60 + 210 * (1 - out(u / .9, 2)) + 1100 * go)
        if g > .01: q = np.float32([[1, 0, d], [0, 1, (3 - j) * 7]]); aa = cv2.warpAffine(al, q, (W, H)).astype(np.float32)[..., None] / 255 * g * .86; c *= 1 - aa; c += aa * cv2.warpAffine(tint(F32(cam(P["im"], cx, 1010, k * 1.02, ox=fx, oy=fy, rot=ro)), col, 1.35, .15), q, (W, H))
    him = film(F32(cam(P["im"], cx, 1010, k * 1.02, ox=fx, oy=fy, rot=ro)), 1.30, .92, 1.14, 1.20, np.array([.97, 1.0, 1.05], np.float32), .40); a = A32(al)
    if go > .05: n = int(700 * go) | 1; him = cv2.blur(him * a, (n, 1)); a = cv2.blur(a, (n, 1))[..., None]; c *= 1 - a; c += him
    else: over(c, him, a)
    glass(c, textures(), u, False); fl = np.exp(-u * 13); c[:] = split(bloom(c, .22, .74), 16 * fl) * (1 + .9 * fl)
@lru_cache(maxsize=24)
def runw(wd): f = font("anyi", 420, wd, 900); b = f.getbbox("RUN"); im = Image.new("L", (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(im).text((-b[0], -b[1]), "RUN", 255, f); return np.asarray(im)
def place(m, w, h, cx, cy):
    o = np.zeros((H, W), np.uint8); q = cv2.resize(m, (int(w), int(h)), interpolation=cv2.INTER_AREA); x0, y0 = int(cx - w / 2), int(cy - h / 2); a, b, d, e = max(0, x0), min(W, x0 + q.shape[1]), max(0, y0), min(H, y0 + q.shape[0]); o[d:e, a:b] = q[d - y0:e - y0, a - x0:b - x0]; return o

# ------------------------------------------------ small, like a signature
def sign(c, t):
    v = t - SIGN; tr = int(46 - 30 * out(v / .6)); f = font("sans", 92); tw = sum(f.getlength(x) + tr for x in "FORMA") - tr; put(c, mask("FORMA", "sans", 92, W // 2 - 14, 930, "mm", tr), WHITE, ease(v / .25)); tx, ty = W / 2 - 14 + tw / 2 + 30, 952
    k = out(v / .42, 3); cv2.circle(c, (int(lerp(540, tx, k)), int(lerp(780, ty, k) - 150 * np.sin(np.pi * k))), int(lerp(22, 11, k)), tuple(float(x) for x in DOT), -1, cv2.LINE_AA)
    put(c, mask("how are you, really?", "sans", 50, W // 2, 1052, "mm", 0), WHITE, .82 * ease((v - .45) / .3))
SCENES = [(31.2, 33.0, never), (33.0, 36.55, quiet), (36.62, SLAM, so), (SLAM, SIGN - .07, run), (SIGN - .07, DUR + 1, sign)]
