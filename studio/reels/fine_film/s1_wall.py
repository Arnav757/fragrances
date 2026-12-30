"""Whisper, the smile, the wall of smiles that is his crying face, and then just the eyes. 0.0 to 7.25 s."""
from base import *

SHADE = (lambda x: (.30 + .70 * x * x * (3 - 2 * x))[None, :, None])(np.clip((np.arange(W, dtype=np.float32) - 60) / 300, 0, 1))          # calm the bright strip so the words read
def hook(c, t):
    s = 1.15 + .05 * ease(t / 1.4); sx, sy, r = shake(t, .7); im = F32(cam(clip("whisper", 6 + t * 30), 1386, 505, s, W, 1159, 540 + sx, 581 + sy, r))
    im = bloom(film(im, 1.28), .30); im *= feather(1159, W, 40, 90) * SHADE; y0 = 379; c[y0:y0 + 1159] = im
    for i, (w, a, _) in enumerate(W_how1):
        k = out((t - a + .05) / .28)
        if k > 0:
            m = mask(w, "sans", 118, 66 + int(46 * (1 - k)), 1196 + 112 * i, "ls", -5); b = 11 * (1 - k)
            if b > .6: m = cv2.GaussianBlur(m, (0, 0), b)
            put(c, m, WHITE, k)
W_how1 = WT["how1"]

# ------------------------------------------------ one tile
G = 27; TI, TJ = 21, 11                                                                                     # the tile that ends up as the light in his eye
CX, CW = 604, 601
SAY = ["i'm fine", "all good", "just tired", "theek hoon", "it's nothing", "kuch nahi", "long day", "i'm okay", "busy hoon", "no, really", "sab badhiya", "haan, fine", "don't worry", "same old"]
HUE = [None, (INK, ACID), (RED, CREAM), (rgb("060a22"), BLUE), (PINK, INK), (rgb("04302c"), AMBER), (ACID, INK), (INK, RED), (BLUE, CREAM), (rgb("180416"), PINK)]
def variant(v, x, a):
    if v == 0: return film(x, 1.22, 1.0, 1.12, .96)
    bg, fg = HUE[v]; L = curve(lum(x) ** .82, 1.55, .12)[..., None]
    if v in (4, 6): return bg * (1 - a) + (bg * L + fg * (1 - L)) * a                                        # dark ink printed on colour
    if v in (2, 8): return bg * (1 - a) + (bg * .16 * (1 - L) + fg * L) * a
    lo = np.clip(L / .7, 0, 1); hi = np.clip((L - .7) / .45, 0, 1); return bg * (1 - a) + (bg * (1 - lo) + fg * lo * (1 - hi) + (fg * .4 + .6) * hi) * a
def h2(i, j, m, k=0): return ((i * 73856093) ^ (j * 19349663) ^ (k * 83492791)) % 9973 % m
def look(i, j):
    if (i, j) == (TI, TJ): return 0, 0, 0
    v = 1 + h2(i, j, 9, 1); return v if (i, j) != (TI - 1, TJ) else 2, h2(i, j, 6, 2), 1 + h2(i, j, len(SAY) - 1, 3)
MINI = None
def mini():
    """All smile frames, small, with their cut-outs. Built once, shared by the workers."""
    global MINI
    if MINI is None:
        f = WD / "clips/smile_mini.npy"
        if not f.exists():
            q = np.empty((_span("smile")[1] + 1, 480, 270, 4), np.uint8)
            for i in range(len(q)): q[i, ..., :3] = cv2.resize(_img("smile", "u", i)[:, CX:CX + CW], (270, 480), interpolation=cv2.INTER_AREA); q[i, ..., 3] = cv2.resize(_alp("smile", i)[:, CX:CX + CW], (270, 480), interpolation=cv2.INTER_AREA)
            g = f.with_name(f"mini_{np.random.randint(1e9)}.npy"); np.save(g, q); g.rename(f)
        MINI = np.load(f, mmap_mode="r")
    return MINI
from base import _img, _alp, _span
def fidx(t, o): return (4 + int((t - 1.36) * 30) + o * 27) % 174
def tile(v, o, l, t, w, h, lab=1.0):
    i = fidx(t, o)
    if w > 300: x, a = F32(cv2.resize(clip("smile", i)[:, CX:CX + CW], (w, h), interpolation=cv2.INTER_CUBIC)), A32(cv2.resize(alpha("smile", i)[:, CX:CX + CW], (w, h)))
    else: q = cv2.resize(np.asarray(mini()[i]), (w, h), interpolation=cv2.INTER_AREA); x, a = F32(q[..., :3]), A32(q[..., 3])
    im = variant(v, x, a)
    if w >= 84 and lab > 0:
        dark = v in (2, 4, 6, 8); m = mask(SAY[l], "arch", max(9, int(w * .112)), w // 2, int(h * .835), "mm", 0, w, h, 100, 620)
        im = put(im, cv2.GaussianBlur(mask(SAY[l], "arch", max(9, int(w * .112)), w // 2, int(h * .838), "mm", 0, w, h, 100, 620), (0, 0), max(.6, w * .006)), INK, .55 * lab) if not dark else im
        im = put(im, m, WHITE if v in (4,) else INK if v == 6 else rgb("ffe435"), lab)
    return im

def target(t):
    """The picture hidden in the wall: his whole face, held steady on the light in his eye."""
    i = 440 + (t - 2.4) * 22; e = mark("tears", i, "irisR"); cw = 560.0; ch = cw * 16 / 9; x0 = e[0] - (TI + .5) / G * cw; y0 = e[1] - (TJ + .5) / G * ch
    x = F32(clip("tears", i)); x = film(x * feather(842, 1856, 90, 60), 1.62, .74, 1.10, 1.12, SHEDWB, .30)
    return cam(x, x0, y0, W / cw, W, H, 0, 0)

def wall(c, t):
    p = clamp((t - WALL0) / 2.55); p = p * p * (3 - 2 * p) * .86 + p * .14 if p < 1 else 1.0
    S1 = W / G * (1 + .05 * ease((t - WALL0 - 2.5) / 1.3)); S = W * (S1 / W) ** p
    us, vs = TI * G / (G - 1), TJ * G / (G - 1); xs, ys = us * W / G, vs * H / G; Sy = S * 16 / 9                       # the point that never moves
    if p >= 1: us, vs = TI + .5 - 4, TJ + .5; xs, ys = us * W / G, vs * H / G
    ua = (np.arange(W) + .5 - xs) / S + us; va = (np.arange(H) + .5 - ys) / Sy + vs; i0, i1, j0, j1 = int(np.floor(ua[0])), int(np.floor(ua[-1])), int(np.floor(va[0])), int(np.floor(va[-1]))
    m = ease((160 - S) / 110)
    if S > 96:
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                xa, xb = int(round(xs + (i - us) * S)), int(round(xs + (i + 1 - us) * S)); ya, yb = int(round(ys + (j - vs) * Sy)), int(round(ys + (j + 1 - vs) * Sy))
                A, B, C_, D = max(xa, 0), min(xb, W), max(ya, 0), min(yb, H)
                if A >= B or C_ >= D: continue
                v, o, l = look(i, j); first = (i, j) == (TI, TJ)
                q = tile(v, o, l, t, xb - xa, yb - ya, 0 if first and t < WALL0 + .1 else 1.0); c[C_:D, A:B] = q[C_ - ya:D - ya, A - xa:B - xa]
    else:
        w, h = max(8, int(np.ceil(S))), max(14, int(np.ceil(Sy))); V, O = len(HUE), 6; at = np.stack([tile(v, o, 0, t, w, h) for v in range(V) for o in range(O)])
        ii, jj = np.floor(ua).astype(int), np.floor(va).astype(int); fx = np.minimum(((ua - ii) * w).astype(int), w - 1); fy = np.minimum(((va - jj) * h).astype(int), h - 1)
        K = np.array([[(lambda q: q[0] * O + q[1])(look(i, j)) for i in range(i0, i1 + 1)] for j in range(j0, j1 + 1)]); c[:] = at[K[(jj - j0)[:, None], (ii - i0)[None]], fy[:, None], fx[None]]
    if m > 0:
        P = target(t); big = cv2.warpAffine(P, np.float32([[G / W * S, 0, xs - us * S], [0, G / H * Sy, ys - vs * Sy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        L = lum(c)[..., None]; pl = lum(big)[..., None]; tex = .34 + 1.30 * np.clip(L, 0, 1); mos = big * tex * .80 + c * pl * .50
        if S < 60: mos *= .93 + .07 * ((fx > 0) & True)[None, :, None] * ((fy > 0) & True)[:, None, None]
        c[:] = c * (1 - m) + mos * m
        off = (t - we("eyes") + .52) / .46                                                                          # everyone else leaves; only the eyes stay lit
        if off > 0:
            u = (np.arange(i0, i1 + 1) + .5) / G; v = (np.arange(j0, j1 + 1) + .5) / G; d = np.minimum(np.hypot((u - .455)[None] * 1.0, (v - .435)[:, None] * 2.6), np.hypot((u - .79)[None] * 1.0, (v - .435)[:, None] * 2.6))
            r = np.array([[h2(i, j, 97, 5) / 97 for i in range(i0, i1 + 1)] for j in range(j0, j1 + 1)]); on = np.clip((1.08 * (1 - off) + .10 - d + .22 * (r - .5)) / .05, 0, 1)
            ii, jj = np.floor(ua).astype(int) - i0, np.floor(va).astype(int) - j0; c *= on[jj[:, None], ii[None]][..., None].astype(np.float32)
    v = abs(S - W * (S1 / W) ** (lambda q: q * q * (3 - 2 * q) * .86 + q * .14)(clamp((t - WALL0 - 1 / FPS) / 2.55))) / S
    if .02 < v and p < 1: c[:] = zoomblur(c, min(.30, v * .75), xs, ys)
    if t < WALL0 + .9:                                                                                               # first smile: a subtitle, like a film
        z = S / W; k = 1 - ease((t - WALL0 - .1) / .12)
        for i, (w, a, _) in enumerate(WT["fine1"]):
            if t >= a - .03 and k > 0: put(c, warpm(mask(w, "arch", 132, 480 if i == 0 else 506, 1600, "rm" if i == 0 else "lm", 0, W, H, 100, 620), 1 + .10 * (1 - out((t - a) / .16)), 1 + .10 * (1 - out((t - a) / .16)), 540, 1600), rgb("ffe435"), k)
    fl = max(0, 1 - (t - 1.36) / .10); c[:] = bloom(split(c, 14 * fl), .22, .72) * (1 + 1.5 * fl)

def eyes(c, t):
    """No tricks. Just look."""
    u = t - 5.62; i = 306 + u * 15; e = (mark("tears", i, "irisL") + mark("tears", i, "irisR")) / 2; h = int(330 * out(u / .22, 3) * (1 - inn((t - 7.02) / .20)))
    if h < 2: return
    im = F32(cam(clip("tears", i), e[0] + 26, e[1] + 6, 2.02 + .07 * u, W, 330, None, None, .15 * np.sin(u))); im = bloom(film(im, 1.5, .84, 1.14, 1.0, SHEDWB), .25, .7); y = 960 - h // 2; c[y:y + h] = im[165 - h // 2:165 - h // 2 + h]
