"""7TH STONE, first half: six stones crack, the seventh has his face in it, and it takes the hit for him."""
from base import *

P2 = dict(s=1920 / 1862, ox=130, stone=(1012.9, 1576.4), a=115.2, b=69.0, ang=7.3)      # the black-and-white portrait
TX, TY = P2['stone'][0] * P2['s'] - P2['ox'], P2['stone'][1] * P2['s']


# ------------------------------------------------------------------ 0.0  six stones, one crack each
def six(t, i):
    c, _ = shot('six', min(i, 29))
    f = c.copy()
    k, q = min(i, 29) // 5, i % 5
    if q == 1:                                                                    # the moment it gives way
        f = zoomblur(f, 540, 960, .045, 13) * 1.10
    s = 1 + .16 * (1 - out(0, 3, q))
    return stamp(f, silver(str(k + 1), 470), 540, 345, s, shadow=.75, soft=26)


def carry(h):
    """The 3D stone glides to the place, size and tilt it has on his wrist in the photograph."""
    n = notes('hero')[h]
    cx, cy = n[0][0] * W, n[0][1] * H
    rx, ry = n[1][0] * W, n[1][1] * H
    L, th = math.hypot(rx - cx, ry - cy), math.degrees(math.atan2(ry - cy, rx - cx))
    e = float(ss(27, 40, h))
    s = lerp(1.0, P2['a'] * P2['s'] / L, e)
    M = pose(cx, cy, lerp(cx, TX, e), lerp(cy, TY, e), s, lerp(0, P2['ang'] - th, e))
    c, _ = shot('hero', h)
    if e > 0:                                                                      # the chain runs off into the dark, not into a straight edge
        x = np.arange(W, dtype=np.float32)[None, :, None]
        q = 60 + 190 * min(1, e * 3)
        c = c * lerp(1, np.clip(x / q, 0, 1) * np.clip((W - x) / q, 0, 1), min(1, e * 4))
    return warp(c, M)


# ------------------------------------------------------------------ 1.0  the seventh
def hero(t, i):
    h = min(40, i - 30)
    f = carry(h).copy()
    if h < 5:
        f = zoomblur(f, 540, 900, .10 * (1 - h / 5), 6)
    a = float(ss(1.42, 1.56, t) * (1 - ss(2.12, 2.26, t)))
    f = stamp(f, silver('CRACKED', 168, 6), 540, 330, lerp(1.06, 1.0, out(1.42, 2.2, t)), a, wipe=float(ss(1.40, 1.72, t)), shadow=.8, soft=26)
    return f


def turq(im, m, amount=1.0):
    """Give the stone inside mask m the one colour of this film."""
    l = im.max(-1, keepdims=True)
    c = np.clip(TURQ * (l * 1.28 + .04) + np.clip(l - .72, 0, 1) * .9, 0, 1)
    return over(im, c, m * amount)


@functools.lru_cache(2)
def portrait():
    im = img('f2').astype(np.float32) / 255
    h, w = im.shape[:2]
    m = ellipse(*P2['stone'], P2['a'] * 1.0, P2['b'] * 1.0, P2['ang'], (w, h), 2)
    g = im.mean(-1, keepdims=True) ** 1.12 * .93 * np.array([1, .985, .965], np.float32)
    # the photograph burnt this stone out to white: give it back its body, its clouds and its shine
    x0, y0 = P2['stone']; a = math.radians(P2['ang'])
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = ((xx - x0) * math.cos(a) + (yy - y0) * math.sin(a)) / P2['a']; v = (-(xx - x0) * math.sin(a) + (yy - y0) * math.cos(a)) / P2['b']
    r = np.sqrt(u * u + v * v)
    q = np.random.default_rng(8).normal(0, 1, (h, w)).astype(np.float32)
    cloud = sum(cv2.GaussianBlur(q, (0, 0), k) * k * n for k, n in ((4, .55), (11, 1.0), (24, 1.2)))
    body = .74 + .055 * cloud - .34 * np.clip(r - .45, 0, 1) ** 1.6 - .13 * v
    c = TURQ * body[..., None]
    arc = np.exp(-((np.sqrt((u * 1.02) ** 2 + (v + .10) ** 2) - .74) / .045) ** 2) * np.clip((-v - .18) * 3, 0, 1) * np.clip(1 - np.abs(u + .18) / .62, 0, 1)
    c = c + cv2.GaussianBlur(arc, (0, 0), 1.6)[..., None] * .75
    return over(g, np.clip(c, 0, 1), m).astype(np.float32)


def wrist(t, i):
    u = t - T['wrist']
    z = lerp(1.05, 1.0, out(0, 1.6, u, 2))
    s = P2['s'] * z
    M = pose(P2['stone'][0], P2['stone'][1], TX, TY, s)
    M[0, 2] = min(0, max(M[0, 2], W - 1300 * s)); M[1, 2] = min(0, max(M[1, 2], H - 1862 * s))
    f = cv2.warpAffine(portrait(), M, (W, H), flags=cv2.INTER_AREA)
    # the light comes up around the stone and finds his face
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt((xx - TX) ** 2 + (yy - TY) ** 2)
    R = lerp(60, 2500, float(out(.0, .75, u, 2.2)))
    lit = np.clip((R - d) / (R * .55 + 40), 0, 1)
    lit = (lit * lit * (3 - 2 * lit)).astype(np.float32)[..., None]
    f = f * lit * lerp(1.25, 1.0, float(ss(.25, .9, u)))
    if u < .2:
        a = float(1 - ss(.0, .17, u))
        b = carry(40)
        f = np.maximum(f, b * a)
    f = star(f, TX - 46, TY - 34, 250, .9 * float(ss(.02, .10, u) * (1 - ss(.12, .55, u))), rot=12)
    for k, (w_, sz, t0) in enumerate([('SALMAN', 92, 2.44), ('KHAN’S', 92, 2.66), ('WRIST', 118, 3.14)]):
        f = stamp(f, silver(w_, sz, 4), 800, (1035, 1140, 1262)[k], 1, float(ss(t0, t0 + .10, t)), wipe=float(ss(t0, t0 + .38, t)), shadow=.85, soft=26)
    return f


# ------------------------------------------------------------------ 3.75  the copy
SON, DAD = (387.0, 704.0), (609.0, 606.0)


def im103():
    return img('f5')[..., :3].astype(np.float32) / 255


@functools.lru_cache(4)
def pair(k):
    if k == 0:                                                                     # the two of them, long ago: a toner copy
        g = grey(img('f5')[..., :3].astype(np.float32) / 255)
        h, w = g.shape[:2]
        g = np.clip((im103().mean(-1, keepdims=True) - .05) * 1.02, 0, 1) ** 1.12 * np.array([1, .985, .965], np.float32)
        r = np.random.default_rng(3)
        streak = cv2.GaussianBlur(r.normal(0, 1, (h, 1)).astype(np.float32), (0, 0), 2) * .10
        g = np.clip(g * (1 + streak[..., None]) + .5 * (g - cv2.GaussianBlur(g, (0, 0), 3)), 0, 1)
        return g.astype(np.float32)
    im = img('f3').astype(np.float32) / 255
    h, w = im.shape[:2]
    m = np.maximum(ellipse(*SON, 23, 14, 101, (w, h), 1.2), ellipse(*DAD, 25, 13, 8, (w, h), 1.2))
    g = np.clip(grey(im) * 1.22, 0, 1)
    g = g * np.clip((h - 14 - np.arange(h, dtype=np.float32)[:, None, None]) / 70, 0, 1) * np.clip((np.arange(h, dtype=np.float32)[:, None, None] - 4) / 60, 0, 1)
    return turq(over(g, im, m), m, .9).astype(np.float32)


def bar(x, a):
    """The lamp of a photocopier, seen through the glass."""
    xx = np.arange(W, dtype=np.float32)[None]
    d = np.abs(xx - x)
    f = 1.7 * np.exp(-(d / 13) ** 2) + .75 * np.exp(-(d / 46) ** 2) + .30 * np.exp(-d / 170)
    y = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
    f = f * (1 - .35 * np.abs(y) ** 3) * a
    return f[..., None] * np.array([1.0, .99, .90], np.float32)


def copy(t, i):
    u = t - T['copy']
    f = np.zeros((H, W, 3), np.float32)
    xx = np.arange(W, dtype=np.float32)[None, :, None]
    x1 = lerp(-260, 1400, float(ss(-.02, .62, u)))
    x2 = lerp(-260, 1400, float(ss(1.18, 1.72, u)))
    old = wrist(t, i) * float(1 - ss(.0, .30, u)) if u < .30 else 0
    young = np.zeros_like(f)
    if u < 1.75:
        a = pair(0)
        s = .80 * lerp(1.0, 1.06, u / 1.75)
        young = warp(a, pose(a.shape[1] * .52, a.shape[0] * .40, 540, 1010, s))
        young *= edge(a, s, 1010, .40)
    now = np.zeros_like(f)
    if u > 1.1:
        a = pair(1)
        z = lerp(1.50, 1.0, float(out(1.18, 3.0, u, 2.4)))
        c = (lerp(DAD[0], 588, float(ss(1.35, 2.5, u))), lerp(DAD[1], 417, float(ss(1.35, 2.5, u))))
        s = 1.0 * z
        now = warp(a, pose(c[0], c[1], 540, lerp(990, 930, float(ss(1.35, 2.5, u))), s))
    w1 = np.clip((x1 - xx) / 60, 0, 1)
    w2 = np.clip((x2 - xx) / 60, 0, 1)
    f = old * (1 - w1) + young * w1
    f = f * (1 - w2) + now * w2
    f = f + bar(x1, float(ss(-.02, .06, u) * (1 - ss(.50, .62, u)))) + bar(x2, float(ss(1.18, 1.26, u) * (1 - ss(1.60, 1.72, u))))
    # the same stone on two wrists
    if u > 1.9:
        z = lerp(1.50, 1.0, float(out(1.18, 3.0, u, 2.4)))
        q = float(ss(1.35, 2.5, u)); s = 1.0 * z
        M = pose(lerp(DAD[0], 588, q), lerp(DAD[1], 417, q), 540, lerp(990, 930, q), s)
        d, o = M @ np.array([*DAD, 1]), M @ np.array([*SON, 1])
        f = star(f, d[0] - 6, d[1] - 5, 230, 1.1 * float(ss(1.98, 2.08, u) * (1 - ss(2.12, 2.50, u))), rot=10)
        v = float(ss(2.22, 2.52, u))
        if 0 < v < 1:                                                              # it passes from father to son
            for k in range(7):
                vv = np.clip(v - k * .035, 0, 1)
                px, py = lerp(d[0], o[0], vv), lerp(d[1], o[1], vv) - 90 * math.sin(math.pi * vv)
                f += (blob(px, py, 26 - 2.4 * k) * (.9 - .11 * k))[..., None] * np.array([1.0, 1.0, .45], np.float32)
        f = star(f, o[0], o[1] - 4, 250, 1.2 * float(ss(2.50, 2.58, u) * (1 - ss(2.64, 3.1, u))), rot=10)
    # words; and the word COPY copies itself
    a = float(1 - ss(1.18, 1.34, u))
    if a > 0:
        f = stamp(f, silver('IT’S A', 84, 6), 540, 262, 1, a * float(ss(.18, .26, u)), wipe=float(ss(.18, .46, u)), shadow=.7)
        for k in (3, 2, 1, 0):
            v = float(out(.54 + .13 * k, .54 + .13 * k + .20, u))
            if v > 0:
                f = stamp(f, silver('COPY', 210, 10), 540, 392 + 40 * k * v, 1, a * (1, .55, .32, .16)[k] * min(1, v * 3), shadow=.55 if k == 0 else 0)
    f = stamp(f, silver('OF THE ONE HIS FATHER', 74, 3), 540, 1440, 1, float(ss(1.66, 1.76, u)), wipe=float(ss(1.66, 2.30, u)), shadow=.8)
    f = stamp(f, silver('ALWAYS WORE', 128, 6), 540, 1548, 1, float(ss(2.30, 2.40, u)), wipe=float(ss(2.30, 2.75, u)), shadow=.8)
    return f


def edge(a, s, y, ay):
    """Fade the picture's top and bottom into the dark."""
    h = a.shape[0] * s
    y0 = y - ay * h
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    return np.clip((yy - y0) / 150, 0, 1) * np.clip((y0 + h - yy) / 170, 0, 1)


# ------------------------------------------------------------------ 7.0  whatever comes at him
B11 = (717.6, 2000.5, 67.3, 40.9, 90.5)
WORDS = [('FLOP', 7.24, 7.93, (-520, 1600), (372, 1265), -14), ('FINISHED', 7.72, 8.40, (1650, 1450), (735, 1225), 12), ('OVERRATED', 8.18, 8.86, (-560, 1100), (385, 1330), -9),
         ('TOO OLD', 8.64, 9.30, (1700, 1850), (730, 1285), 15), ('CAN’T ACT', 9.10, 9.80, (540, 2600), (480, 1290), -7)]


@functools.lru_cache(8)
def scrap(k):
    """A headline torn out of a newspaper."""
    w_ = WORDS[k][0]
    r = np.random.default_rng(30 + k)
    f = FONTS + ('maachis/gloock.ttf', 'studio/AbrilFatface-Regular.ttf', 'studio/Ultra-Regular.ttf', 'studio/PlayfairDisplay[wght].ttf', 'maachis/chonburi.ttf')[k]
    size = 250
    m = mask(w_, size, 0, f, (900,) if 'wght' in f else None)
    s = 860 / m.shape[1]
    m = cv2.resize(m, None, fx=s, fy=min(s, 1.6), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    ys = np.where(m.max(1) > .1)[0]
    m = m[ys.min():ys.max() + 1]
    wd, hd = 980, m.shape[0] + 330
    p = np.full((hd, wd), .80, np.float32)
    p += cv2.GaussianBlur(r.normal(0, 1, (hd, wd)).astype(np.float32), (0, 0), 1.1) * .055 + cv2.GaussianBlur(r.normal(0, 1, (hd, wd)).astype(np.float32), (0, 0), 38) * 1.6
    ink = np.zeros_like(p)
    ink[96:96 + m.shape[0], 58:58 + m.shape[1]] = m
    ink[62:67, 58:922] = 1
    y = 96 + m.shape[0] + 46
    while y < hd - 40:                                                             # columns of small print, never meant to be read
        for c in range(4):
            x = 58 + c * 220
            ln = 200 if r.random() < .82 else int(r.uniform(60, 170))
            while ln > 14:
                q = int(min(ln, r.uniform(12, 52)))
                ink[y:y + 7, x:x + q] = .72
                x += q + 9; ln -= q + 9
        y += 19
    ink *= np.clip(1.05 + cv2.GaussianBlur(r.normal(0, 1, (hd, wd)).astype(np.float32), (0, 0), 1.3) * .5, .4, 1)
    p = p * (1 - .93 * ink) + .05 * ink
    yy, xx = np.mgrid[0:hd, 0:wd].astype(np.float32)
    n = cv2.GaussianBlur(r.normal(0, 1, (hd, wd)).astype(np.float32), (0, 0), 9) * 9
    n += cv2.GaussianBlur(r.normal(0, 1, (hd, wd)).astype(np.float32), (0, 0), 2) * 2
    d = np.minimum(np.minimum(xx, wd - 1 - xx), np.minimum(yy, hd - 1 - yy)) - 20 + n * 6
    al = np.clip(d / 2.5, 0, 1)
    p = np.where((d < 11) & (d > 0), np.clip(p * 1.0 + .16, 0, 1), p)
    c = np.stack([p * .955, p * .985, p], -1)
    return np.clip(c, 0, 1).astype(np.float32), al.astype(np.float32)


def fly(k, t, sx, sy):
    """Scrap k on its way: out of the dark behind the camera, a moment to read it, then the stone pulls it in.
    Returns its colour (times alpha), alpha and shadow."""
    _, t0, t1, start, mid, tilt = WORDS[k]
    u = (t - t0) / (t1 - t0)
    if not 0 <= u <= 1:
        return None
    c, al = scrap(k)
    h, w = al.shape
    g = float(out(0, .42, u, 3)); p = float(inn(.46, 1.0, u, 2.6))
    x = lerp(lerp(start[0], mid[0], g), sx, p); y = lerp(lerp(start[1], mid[1], g) - 40 * math.sin(math.pi * u), sy, p)
    s = lerp(lerp(1.9, .80, g), .05, p ** .8)
    a, b, r = lerp(-65 + 14 * k, 9, g) + 62 * p, lerp(54 - 25 * k, -11 + 6 * (k % 3), g) - 40 * p, lerp(tilt * 3.2, tilt, g) + tilt * 3.0 * p
    ax, by, cz = map(math.radians, (a, b, r))
    Rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]])
    Ry = np.array([[math.cos(by), 0, math.sin(by)], [0, 1, 0], [-math.sin(by), 0, math.cos(by)]])
    Rz = np.array([[math.cos(cz), -math.sin(cz), 0], [math.sin(cz), math.cos(cz), 0], [0, 0, 1]])
    q = np.array([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]]) * s
    q = q @ (Rz @ Ry @ Rx).T
    z = 1500 / (1500 + q[:, 2])
    pts = np.stack([x + q[:, 0] * z, y + q[:, 1] * z], 1).astype(np.float32)
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), pts)
    fl = cv2.INTER_AREA if s < .5 else cv2.INTER_LINEAR
    m = cv2.warpPerspective(al, M, (W, H), flags=fl)
    if m.max() < .02:
        return None
    pc = cv2.warpPerspective(c, M, (W, H), flags=fl, borderMode=cv2.BORDER_REPLICATE)
    nrm = (Rz @ Ry @ Rx)[:, 2]
    shade = .62 + .48 * abs(float(nrm @ np.array([-.25, -.42, .87])))
    sh = cv2.warpAffine(cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA), np.float64([[1, 0, 7 * s + 2], [0, 1, 11 * s + 2]]), (W // 4, H // 4))
    sh = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 5.5 * s + 1), (W, H), interpolation=cv2.INTER_LINEAR) * .55 * (1 - p)
    return pc * shade * m[..., None], m, sh


@functools.lru_cache(2)
def fist():
    im = img('b11').astype(np.float32) / 255
    h, w = im.shape[:2]
    m = ellipse(*B11[:2], B11[2] + 1, B11[3] + 1, B11[4], (w, h), 1.5)
    g = grey(im)
    g = np.clip(g * .98, 0, 1)
    return turq(over(g, im, m), m, .92).astype(np.float32), img('b11_cut')[..., 3].astype(np.float32) / 255


def veinlets(t):
    """The first hairlines on the stone in the photograph, one per hit."""
    r = np.random.default_rng(12)
    m = np.zeros((420, 640), np.float32)
    for k, (_, _, t1, *_r) in enumerate(WORDS):
        v = float(out(t1, t1 + .16, t))
        a = r.uniform(0, 2 * math.pi); q = np.array([320 + 170 * math.cos(a) * .3, 210 + 100 * math.sin(a) * .3])
        for b in range(3):
            p, d = q.copy(), a + b * 2.1 + r.uniform(-.4, .4)
            pts = [p.copy()]
            for _ in range(13):
                d += r.normal(0, .42); p = p + 24 * np.array([math.cos(d), math.sin(d) * .7]); pts.append(p.copy())
            n = int(len(pts) * v)
            if n > 1:
                cv2.polylines(m, [np.int32(np.array(pts[:n]) * 16)], False, 1.0, 3 if b == 0 else 2, cv2.LINE_AA, 4)
    return cv2.GaussianBlur(m, (0, 0), .8)


def bad(t, i):
    a, al = fist()
    hits = [w_[2] for w_ in WORDS]
    e = float(ss(7.0, 10.25, t))
    rush = float(inn(10.30, 10.92, t, 3.2))
    s = lerp(.835, .985, e) * lerp(1, 9.5, rush)
    kick = sum(math.exp(-(t - q) * 13) * (t >= q) for q in hits)
    shx = sum(math.exp(-(t - q) * 11) * math.sin((t - q) * 95 + k) * (t >= q) for k, q in enumerate(hits)) * 9
    s *= 1 + .022 * kick
    # where the stone sits on screen: it climbs as we push in, then fills the frame
    x = lerp(lerp(596, 560, e), 540, float(ss(0, .35, rush))) + shx; y = lerp(lerp(1672, 1480, e), 960, float(ss(0, .5, rush)))
    M = pose(B11[0], B11[1], x, y, s)
    M[0, 2] = min(0, max(M[0, 2], W - 1300 * s))                                    # the photo never shows its edge, also not while we fall into the stone
    M[1, 2] = min(0, max(M[1, 2], H - 2353 * s))
    f = warp(a, M, border=cv2.BORDER_REPLICATE)
    if rush < .02:                                                                 # the wall behind him sits further back
        m = warp(al, M)
        z = 1.045
        M2 = pose(650, 900, *(M @ np.array([650, 900, 1])), s * z)
        b = cv2.GaussianBlur(warp(a, M2, border=cv2.BORDER_REPLICATE), (0, 0), 7) * .72
        f = over(b, f, m)
    f = f * lerp(1, .88, float(ss(7.2, 7.6, t)))
    p = M @ np.array([B11[0], B11[1], 1.0])
    # hairlines on the stone
    v = veinlets(t)
    k = 2 * B11[2] * 1.02 / 640 * s
    mv = warp(v, pose(320, 210, p[0], p[1], k, 90)) * warp(ellipse(320, 210, 312, 196, 0, (640, 420), 3), pose(320, 210, p[0], p[1], k, 90))
    f = f * (1 - .88 * np.clip(mv * 1.4, 0, 1))[..., None]
    # every hit lights him from below in the colour of the stone
    if kick > .01:
        l = blob(p[0], p[1], 520 * s, p=1.3) * kick
        f = f * (1 + .95 * l[..., None] * np.array([1.05, 1.05, .15], np.float32)) + (blob(p[0], p[1], 120 * s, p=1.6) * min(kick, 1.2) * .75)[..., None] * np.array([1, 1, .35], np.float32)
        q = max([q for q in hits if t >= q])
        R = 90 + 1500 * (t - q); yy, xx = np.ogrid[0:H, 0:W]
        d = np.abs(np.sqrt((xx - p[0]) ** 2 + ((yy - p[1]) * 1.15) ** 2) - R)
        f = f + (np.exp(-(d / (10 + 60 * (t - q))) ** 2) * .55 * math.exp(-(t - q) * 9))[..., None] * np.array([1, .98, .45], np.float32)
    for k in range(5):                                                            # several exposures per frame: real motion blur
        u = (t - WORDS[k][1]) / (WORDS[k][2] - WORDS[k][1])
        if not -.05 <= u <= 1.05:
            continue
        n = 11 if u < .16 or u > .78 else 5 if u < .30 or u > .62 else 1
        q = [fly(k, t + (j / (n - 1) - .5) * .024 if n > 1 else t, p[0], p[1]) for j in range(n)]
        q = [x for x in q if x is not None]
        if q:
            c, m, sh = [sum(x[j] for x in q) / n for j in range(3)]
            f = f * (1 - sh)[..., None] * (1 - m)[..., None] + c
    a = 1 - rush * 6 if rush < .16 else 0
    f = stamp(f, silver('THE STONE TAKES IT FIRST', 78, 2), 540, lerp(1010, 985, e), 1, a * float(ss(9.44, 9.52, t)), wipe=float(ss(9.44, 10.28, t)), shadow=.95, soft=24)
    if rush > 0:
        f = zoomblur(f, p[0], p[1], .55 * rush, 9)
        f = over(f, np.broadcast_to(TURQ * .30, f.shape), np.full((H, W), .75 * float(ss(.45, 1, rush)), np.float32))
    return f


# ------------------------------------------------------------------ 10.9  the veins
@functools.lru_cache(6)
def between(name, i):
    """Odd frames are drawn from their neighbours along the movement."""
    if i % 2 == 0:
        return shot(name, i)[0]
    a, b = shot(name, i - 1)[0], shot(name, i + 1)[0]
    ga, gb = [cv2.resize(np.uint8(x[..., 1] * 255), (W // 3, H // 3), interpolation=cv2.INTER_AREA) for x in (a, b)]
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    fl = cv2.resize(cv2.GaussianBlur(dis.calc(ga, gb, None), (0, 0), 4), (W, H)) * 3
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x = cv2.remap(a, xx - fl[..., 0] / 2, yy - fl[..., 1] / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    y = cv2.remap(b, xx + fl[..., 0] / 2, yy + fl[..., 1] / 2, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return (x + y) / 2


def veins(t, i):
    k = i - round(T['veins'] * FPS)
    f = between('veins', min(90, max(0, k))).copy()
    if k < 7:
        f = over(zoomblur(f, 540, 900, .35 * (1 - k / 7) ** 2, 7), np.broadcast_to(TURQ * .30, f.shape), np.full((H, W), .75 * (1 - k / 7) ** 2, np.float32))
    j = t - 12.86                                                                  # it starts to tremble
    if j > 0:
        f = warp(f, pose(540, 960, 540 + 5 * j * math.sin(t * 131), 960 + 6 * j * math.cos(t * 117), 1.012 + .02 * j), border=cv2.BORDER_REPLICATE)
    a = float(1 - ss(12.55, 12.72, t))
    k2 = max(a * float(ss(11.30, 11.50, t)), float(ss(13.06, 13.16, t) * (1 - ss(13.55, 13.72, t))))   # the metal steps back behind the big words
    if k2 > 0:
        yy, xx = np.arange(H, dtype=np.float32)[:, None], np.arange(W, dtype=np.float32)[None]
        f = f * (1 - .66 * k2 * np.exp(-((yy - 398) / 112) ** 4) * np.exp(-((xx - 540) / 440) ** 6))[..., None]
    f = stamp(f, silver('IT GETS', 96, 4), 540, 235, 1, a * float(ss(11.1, 11.2, t)), wipe=float(ss(11.1, 11.4, t)), shadow=.8, soft=24)
    f = stamp(f, silver('VEINS', 230, 10), 540, 385, 1, a * float(ss(11.34, 11.44, t)), wipe=float(ss(11.34, 11.85, t)), shadow=.8, soft=24)
    f = stamp(f, silver('THEN IT', 96, 4), 540, 235, 1, float(ss(12.86, 12.94, t)), wipe=float(ss(12.86, 13.1, t)), shadow=.8, soft=24)
    if t > 13.12:
        f = broken(f, silver('CRACKS', 214, 8), 540, 385, t - 13.14)
    return f


@functools.lru_cache(1)
def cuts():
    """Cracks that run through the word."""
    r = np.random.default_rng(5)
    q = np.zeros((600, 1200), np.uint8)
    for x0 in (170, 330, 480, 640, 800, 960, 1060):
        p, d = np.array([x0 + r.uniform(-20, 20), 0.0]), math.pi / 2 + r.uniform(-.5, .5)
        pts = [p.copy()]
        while p[1] < 600:
            d += r.normal(0, .55); d = np.clip(d, .5, 2.6); p = p + 26 * np.array([math.cos(d), math.sin(d)]); pts.append(p.copy())
        cv2.polylines(q, [np.int32(np.array(pts) * 16)], False, 255, 5, cv2.LINE_AA, 4)
    n, lab = cv2.connectedComponents((q < 90).astype(np.uint8), connectivity=4)
    return q.astype(np.float32) / 255, lab, n


def broken(f, piece, x, y, u):
    c, m = piece
    h, w = m.shape
    line, lab, n = cuts()
    line, lab = cv2.resize(line, (w, h)), cv2.resize(lab.astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST).astype(int)
    a = float(ss(0, .05, u)); v = float(out(.05, .30, u))
    r = np.random.default_rng(4)
    for k in range(1, n):
        mm = m * (lab == k) * (1 - line * v)
        if mm.max() < .1:
            continue
        dx, dy, ro = r.uniform(-11, 11) * v, r.uniform(-15, 17) * v, r.uniform(-3.2, 3.2) * v
        f = stamp(f, (c, mm), x + dx, y + dy, lerp(1.12, 1.0, float(out(0, .12, u))), a, rot=ro, shadow=.5, soft=18)
    return f
