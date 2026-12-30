"""The mirror asks again, and again, and again. Then his face comes apart around the question. 7.25 to 13.7 s."""
from base import *

# ------------------------------------------------ the infinity mirror
VP = np.array([905., 318.]); ZB = W / 1600; TOP = 600                                                       # every reflection is half the last one, around this point
MIR = np.float32([[690, -8], [1592, -8], [1587, 858], [690, 596]]); LEVEL = [None, ACID, BLUE, RED]
S_END, T0 = 3.42, 8.95
def depth(t): return S_END * clamp((t - T0) / (LAND - T0)) ** 1.55
def pong(i, n): i = i % (2 * n - 2); return i if i < n else 2 * n - 2 - i
def lamp(u):
    """A tube light that takes a moment to make up its mind."""
    for a, b, v in ((0, .03, 0), (.03, .07, .8), (.07, .17, .02), (.17, .20, .6), (.20, .27, .05)):
        if u < b: return v
    return 1 + .10 * np.exp(-(u - .27) * 9) * np.cos(u * 90)
@lru_cache(maxsize=4)
def poly(kind):
    m = np.zeros((1068, 1856), np.float32)
    if kind == "mirror": cv2.fillConvexPoly(m, MIR.astype(np.int32), 1.0, cv2.LINE_AA)
    else: m[:] = feather(1068, 1856, 150, 190, 330, 260)[..., 0]
    return m
def level(k, i):
    x = F32(clip("bath", i)); im = film(x, 1.34, .92) if LEVEL[k] is None else tint(x, LEVEL[k], 1.5, .16, .70)
    return im, cv2.imread(str(WD / f"clips/bath/a{int(i):04d}.png"), 0) if (WD / f"clips/bath/a{int(i):04d}.png").exists() else np.zeros((1068, 1856), np.uint8)

def mirror(c, t):
    s = depth(t); C = np.array([lerp(VP[0] * ZB, 540, ease(s / 2)), lerp(TOP + VP[1] * ZB, 800, ease(s / 2))]); base = (t - 7.25) * 24
    warp = lambda im, k, f=cv2.INTER_LINEAR: cv2.warpAffine(im, np.float32([[ZB * 2 ** (s - k), 0, C[0] - ZB * 2 ** (s - k) * VP[0]], [0, ZB * 2 ** (s - k), C[1] - ZB * 2 ** (s - k) * VP[1]]]), (W, H), flags=f)
    lit = lamp(t - 7.25); wake = ease((t - ws("mirror", 1)) / .45); parent = None
    for k in range(len(LEVEL)):
        z = ZB * 2 ** (s - k)
        if z * 1856 < 26: break
        if k and wake <= 0: break
        i = pong(base + 26 * k + 4, 109); im, al = level(k, i)
        if z < .5: q = max(1, int(.5 / z)); im = cv2.blur(im, (q, q))
        L = warp(im, k)
        if k == 0: m = np.zeros((H, W), np.float32); y0, y1 = C[1] - z * VP[1], C[1] + z * (1068 - VP[1]); m[int(max(0, y0)):int(max(0, min(H, y1)))] = 1
        else: m = warp(poly("room"), k) * parent * wake
        c[:] = c * (1 - m[..., None]) + L * m[..., None] * (lit if k == 0 else 1)
        fig = al.astype(np.float32) / 255; fig[:, :1010] = 0; parent = warp(poly("mirror") * (1 - fig), k)
        tw = (ws("mirror", 3), 9.52, 9.86, 10.14)[k]                                                                # one "again" in each mirror
        if t >= tw - .02:
            w = cv2.warpAffine(mask("again", "sans", 176, 948, 112, "mm", -7, 1856, 1068), np.float32([[z, 0, C[0] - z * VP[0]], [0, z, C[1] - z * VP[1]]]), (W, H), flags=cv2.INTER_LINEAR)
            put(c, w, WHITE, out((t - tw + .03) / .14) * (1 - ease((z - 3.2) / 2)), .25)
    c *= 1 - .92 * ease((s - 2.7) / .7)
    if s > .9:                                                                                                       # someone is already standing at the end of it
        z = 2 ** (s - S_END); i = 40 + (t - 9.6) * 30; q = (EM * z, C[0], C[1] + (EY - 800) * z); a = A32(face("stern1", i, *q, raw=alpha)); m = cv2.GaussianBlur(a, (0, 0), 1.2)[..., None] * ease((s - .9) / .5)
        c[:] = c * (1 - m) + tint(face("stern1", i, *q), RED, 1.5, .02, .74) * m
    v = s - depth(t - 1 / FPS)
    if v > .012: c[:] = zoomblur(c, min(.34, v * 1.2), C[0], C[1])
    if t < 9.4:
        ln = [("nights", 0, 3, 66, 470, "but some nights,"), ("mirror", 0, 3, 66, 560, "the mirror asks")]
        for key, a, b, x, y, full in ln:
            px = x
            for j in range(a, b):
                w, q, _ = WT[key][j]; k = out((t - q + .04) / .2)
                if k > 0: put(c, warpm(mask(w, "sans", 96, px, y, "ls", -4), 1, 1, 0, 0, 0, 14 * (1 - k)), WHITE, k * (1 - ease((t - 9.05) / .25)))
                px += int(font("sans", 96).getlength(w + " ") - 4 * (len(w) + 1))
    c[:] = bloom(c, .28 if s < .1 else .4, .6)

# ------------------------------------------------ one face, three moods
EM, EY = 352, 800                                                                                           # eyes to mouth on screen, eye line when whole
def face(n, i, em, ox, oy, w=W, h=H, flip=False, raw=None):
    a, b, m = mark(n, i, "eyeL"), mark(n, i, "eyeR"), mark(n, i, "mouth"); mid = (a + b) / 2; th = np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])); s = em / np.hypot(*(m - mid))
    x = cam((raw or clip)(n, i), mid[0] + (m[0] - mid[0]) * .5, mid[1], s, w, h, ox, oy, -th if flip else th, flip, cv2.BORDER_REPLICATE); return x if raw else F32(x)
MOOD = {"stern": lambda t, h, oy: tint(face("stern1", 48 + (t - 10.2) * 30, EM, 540, oy, W, h), RED, 1.5, .02, .74),
        "tears": lambda t, h, oy: tint(face("tears", 428 + (t - 10.2) * 30, EM, 540, oy, W, h, True), BLUE, 1.45, .16, .62),
        "smile": lambda t, h, oy: tint(face("smile", 40 + (t - 10.2) * 30, EM, 540, oy, W, h), ACID, 1.75, -.03, .72)}
CUT = [(-262, -40), (-74, 116), (104, 452)]                                                                   # forehead and brows, eyes, nose to chin
SPIN = [("stern", "stern"), ("stern", "smile", "stern", "tears"), ("stern", "tears", "stern", "smile")]
WORDS = [("how", "HOW"), ("are", "ARE"), ("you", "YOU?")]; HW = 208
def strip(name, t, j): y0, y1 = CUT[j]; return MOOD[name](t, y1 - y0, -y0)
@lru_cache(maxsize=64)
def wide(txt, wd, w, h):
    """A word drawn at a given letter width, then fitted to the band."""
    f = font("any", 300, wd, 900); b = f.getbbox(txt); im = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), txt, 255, f); return cv2.resize(np.asarray(im), (w, h), interpolation=cv2.INTER_AREA)

def pieces(c, t):
    tw = [ws(k) for k, _ in WORDS]; shut = inn((t - 13.22) / .30, 3); gap = [HW * spring(t - q + .05, 1.9, 7.5) * (1 - shut) for q in tw]
    whole = sum(b - a for a, b in CUT); k = clamp(sum(gap) / (3 * HW)); y = lerp(EY + CUT[0][0], 178, k) if shut == 0 else lerp(178, 960 - whole / 2, shut)
    if t < tw[0] - .05:
        im = MOOD["stern"](t, H, EY); c[:] = im; return grid(c, t)
    out_ = 1 - ease((t - tw[0] + .05) / .25)                                                                 # the rest of the picture falls away as he splits
    if out_ > 0: c[:] = MOOD["stern"](t, H, EY) * out_ * .9
    for j in range(3):
        h = CUT[j][1] - CUT[j][0]; seq = SPIN[j]; u = (t - tw[j] + .16) / .30; p = clamp(1 - (1 - clamp(u)) ** 2.2) * (len(seq) - 1) if len(seq) > 2 else 0
        a = min(int(p), len(seq) - 1); fr = p - a; x = strip(seq[a], t, j)
        if fr > .01: o = int(h * fr); x = np.vstack([x[o:], strip(seq[min(a + 1, len(seq) - 1)], t, j)[:o]]); q = max(3, int(46 * (1 - clamp(u)))) | 1; x = cv2.blur(x, (1, q))
        j0 = jolt(t - tw[j], 26, 9, 10) if j else 0; yy = int(round(y)); a0, a1 = max(0, yy), min(H, yy + h)
        if a1 > a0: xx = x[:, np.clip(np.arange(W) - int(j0), 0, W - 1)]; c[a0:a1] = xx[a0 - yy:a1 - yy]
        y += h; g = gap[j]
        if g > 3:
            c[int(round(y)):int(round(y + g))] = 0; e = clamp((t - tw[j] + .05) / .55); wd = int(50 + 100 * out(e, 3)) // 5 * 5; hh = int(max(4, (g - 34))); ww = int(lerp(620, 1012, out(e, 3))) // 4 * 4
            if hh > 8:
                m = wide(WORDS[j][1], wd, ww, hh); x0 = (W - ww) // 2; y0 = int(round(y + (g - hh) / 2)); a0, a1 = max(0, y0), min(H, y0 + hh); mm = m[a0 - y0:a1 - y0].astype(np.float32)[..., None] / 255
                c[a0:a1, x0:x0 + ww] = c[a0:a1, x0:x0 + ww] * (1 - mm) + WHITE * mm
        y += max(0, g)
    hit = max([np.exp(-(t - q) * 16) if t >= q else 0 for q in tw]); c[:] = split(bloom(c, .25, .7), 12 * hit) * (1 + .5 * hit)
    if shut > 0:
        z = ease((t - 13.40) / .16); ln = np.exp(-((np.arange(H) - 960) / (2 + 26 * (1 - z))) ** 2)[:, None, None].astype(np.float32); c[:] = c * (1 - z) ** 2 * (1 + 2 * shut) + ln * WHITE * z * (1 - ease((t - 13.56) / .10))
def grid(c, t): c[:] = bloom(split(c, 10 * np.exp(-(t - LAND) * 14)), .25, .7) * (1 + .6 * np.exp(-(t - LAND) * 12))
SCENES = [(7.25, LAND, mirror), (LAND, 13.7, pieces)]
