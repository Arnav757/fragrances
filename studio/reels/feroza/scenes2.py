"""7TH STONE, second half: the stone is gone, he is not. From the drop on everything is in colour, on the beat."""
from base import *
from scipy.interpolate import splprep, splev

GOLD, FIRE, PINK, SEA, NIGHT = [np.array(c, np.float32) for c in ((.06, .64, 1.0), (.09, .27, .95), (.42, .20, .93), (.62, .60, .02), (.20, .07, .10))]
WHITE = np.array([1, 1, 1], np.float32)


def beat(t, t0):
    """Half-beats since t0: which one, and how far into it."""
    q = (t - t0) / HALF
    k = int(math.floor(q + 1e-3))
    return k, q - k


def flat(col, lift=.16):
    """A coloured wall with a little light on it."""
    y, x = np.ogrid[0:H, 0:W]
    d = np.sqrt(((x - W * .42) / W) ** 2 + ((y - H * .36) / H) ** 2).astype(np.float32)
    return np.clip(col * (1.04 + lift - .62 * d[..., None] ** 1.6), 0, 1.1).astype(np.float32)


def blur_of(fn, t, n, span):
    """Average of n moments inside one frame: motion blur."""
    return sum(fn(t + (j / (n - 1) - .5) * span) for j in range(n)) / n


# ------------------------------------------------------------------ 13.75  it breaks; he is still there
F1 = dict(s=1920 / 1558, cx=518, cy=779)


@functools.lru_cache(2)
def f1(colour):
    im = img('f1')[..., :3].astype(np.float32) / 255
    if colour:
        return np.clip((im - .5) * 1.05 + .5, 0, 1).astype(np.float32)
    g = np.clip((im @ np.array([.10, .52, .38], np.float32))[..., None] * 1.06 - .02, 0, 1)
    return (g * np.array([1, .985, .965], np.float32)).astype(np.float32)


def him(s, colour=False, dy=0, rot=0):
    return warp(f1(colour), pose(F1['cx'], F1['cy'], 540, 960 + dy, s, rot), border=cv2.BORDER_REPLICATE)


def blast(m, cx, cy, ax, ay, R):
    """The small stuff leaves his face first: a clear space that grows out of the middle."""
    if R <= .02:
        return m
    n, lab, st, ce = cv2.connectedComponentsWithStats((m > .12).astype(np.uint8))
    d = np.hypot((ce[:, 0] - cx) / ax, (ce[:, 1] - cy) / ay)
    go = (d < R) & (st[:, 4] < 16000)
    go[0] = False
    g = cv2.dilate(go[lab].astype(np.uint8), np.ones((7, 7), np.uint8))
    return np.where(g > 0, 0, m).astype(np.float32)


def burst(t, i):
    u = t - T['burst']
    q = min(41, max(0, int(round(u * FPS))))                                       # a 3D frame per film frame, and on the word everything stops in the air
    c, m = shot('burst', q)
    push = float(inn(15.62, T['drop'], t, 3.0))
    n = notes('burst')[34] if Path(D + 'r3d/burst/notes.json').exists() else [(.5, .5), (.5, .808), (.873, .5), (.5, .192), (.127, .5)]
    cx, cy = n[0][0] * W, n[0][1] * H
    ax = max(abs(n[k][0] - n[0][0]) for k in range(1, 5)) * W; ay = max(abs(n[k][1] - n[0][1]) for k in range(1, 5)) * H
    m = blast(m, cx, cy, ax, ay, float(ss(12, 35, q)))
    c = c * m[..., None]
    z = lerp(1.0, 3.1, push) * (1 + .05 * u / 2.6)
    M = pose(cx, cy, lerp(cx, 540, push), lerp(cy, 960, push), z)
    if z > 1.004:
        c, m = warp(c, M), warp(m, M)
    X, Y = M @ np.array([cx, cy, 1.0])
    win = ellipse(X, Y, ax * z * 1.03, ay * z * 1.03, 0, (W, H), 2.5)
    s = lerp(.83 * (1 + .03 * u), F1['s'], float(ss(0, 1, push)))
    p = warp(f1(False), pose(F1['cx'], F1['cy'] - 20 * (1 - push), lerp(X, 540, push), lerp(Y, 960, push), s), border=cv2.BORDER_REPLICATE)
    # the rim throws a soft shadow on him
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt(((xx - X) / (ax * z)) ** 2 + ((yy - Y) / (ay * z)) ** 2).astype(np.float32)
    p = p * (1 - .75 * np.clip((d - .62) / .40, 0, 1) ** 1.8 * (1 - push))[..., None] * float(ss(.02, .55, u) * .95 + .05)
    f = p * win[..., None]
    f = f * (1 - m[..., None]) + c
    if u < .34:                                                                   # the flash of it letting go
        f = f + (blob(540, 930, 900, p=1.1) * 1.5 * math.exp(-u * 13))[..., None] * np.array([.95, 1, .55], np.float32)
        f = zoomblur(f, 540, 930, .10 * math.exp(-u * 12), 6) if u < .16 else f
    if push > .02:
        f = zoomblur(f, 540, 900, .22 * push, 7)
    k = float(ss(15.10, 15.18, t) * (1 - ss(15.95, 16.12, t)))
    f = f * (1 - .62 * k * np.exp(-((yy.astype(np.float32) - 222) / 118) ** 4))[..., None]        # the metal steps back behind the word
    f = stamp(f, silver('HE DOESN’T.', 158, 6), 540, 222, lerp(1, 1.5, push), k, wipe=float(ss(15.10, 15.42, t)), shadow=.85, soft=24)
    return f


# ------------------------------------------------------------------ 16.36  colour
PIN = (470, 1320)
PILE = [('b03', (796, 1718), .74, -7.5), ('b05', (299, 1446), .82, 5.0), ('b02', (714, 875), .84, -4.0), ('b04', (811, 1443), .84, 5.5), ('b08', (748, 1252), .86, -2.5)]


@functools.lru_cache(8)
def print_(k):
    """A photograph with its paper edge."""
    im = img(k)[..., :3].astype(np.float32) / 255
    b = 14
    p = np.pad(im, ((b, b), (b, b), (0, 0)), constant_values=.97)
    a = np.zeros(p.shape[:2], np.float32); a[1:-1, 1:-1] = 1
    return p, a, b


def lay(f, k, u, sink):
    """Print k drops onto the pile; u seconds since it touched down (negative: still falling)."""
    name, (sx, sy), s, rot = PILE[k]
    p, a, b = print_(name)
    e = float(np.clip((u + .10) / .10, 0, 1))                                     # it falls for three frames
    e = e ** 1.7
    z = s * lerp(1.75, 1.0, e) * (1 + .020 * math.exp(-max(u, 0) * 16) * math.cos(max(u, 0) * 60)) * (1 - .012 * sink)
    M = pose(sx + b, sy + b, lerp(PIN[0] - 60, PIN[0], e), lerp(PIN[1] + 220, PIN[1], e), z, rot + lerp(15 * (-1) ** k, 0, e) + .7 * sink * (-1) ** k)
    m = warp(a, M)
    sh = cv2.resize(cv2.GaussianBlur(cv2.resize(warp(a, M + np.array([[0, 0, lerp(150, 10, e)], [0, 0, lerp(230, 22, e)]])), (W // 4, H // 4)), (0, 0), lerp(22, 6, e)), (W, H))
    f = f * (1 - sh * lerp(.25, .55, e))[..., None]
    return over(f, warp(p, M, border=cv2.BORDER_REPLICATE), m)


def pile(t, i):
    f = him(F1['s'] * 1.02, True) * .55
    k, _ = beat(t, T['drop'] + 2 * HALF)
    t0 = T['drop'] + 2 * HALF
    for j in range(len(PILE)):
        u = t - (t0 + j * HALF)
        if u > -.10:
            sink = sum(1 - math.exp(-max(0, t - (t0 + q * HALF)) * 9) for q in range(j + 1, len(PILE)) if t > t0 + q * HALF)
            fn = lambda tt, g=f, j=j, sink=sink: lay(g, j, tt - (t0 + j * HALF), sink)
            f = blur_of(fn, t, 15, .026) if u < .01 else fn(t)                       # 15 exposures: a smooth streak, no ghost copies
    u = t - (t0 + k * HALF)                                                       # the stone rings each time a photo lands on it
    if 0 <= u < .5:
        R = 70 + 900 * u; yy, xx = np.ogrid[0:H, 0:W]
        d = np.abs(np.sqrt((xx - PIN[0]) ** 2 + (yy - PIN[1]) ** 2) - R)
        f = f + (np.exp(-(d / (7 + 40 * u)) ** 2) * .8 * math.exp(-u * 9))[..., None] * np.array([1, 1, .5], np.float32)
        f = star(f, PIN[0], PIN[1] - 6, 300, 1.2 * math.exp(-u * 8), rot=12)
    return f


def gem(name, u):
    """The word with the light running over it as it lands."""
    k = float(5 * ss(.02, .62, u) - 3 * ss(.80, 1.9, u))
    a, get = int(min(k, 4.999)), (lambda q: hud(int(name[-1]), q)) if name[:-1] == 'Hud' else (lambda q: jewel(name, q))
    c0, m0 = get(a)
    w = k - a
    return (c0, m0) if w < .02 else (c0 * (1 - w) + get(a + 1)[0] * w, m0)


def word(f, name, x, y, w_, u, tilt=0.0, sh=.6):
    """A jewelled word slams down."""
    if u < -.07:
        return f
    c, m = gem(name, u)
    e = float(np.clip((u + .07) / .10, 0, 1)) ** 1.5
    s = w_ / c.shape[1] * lerp(1.9, 1.0, e) * (1 + .035 * math.exp(-max(0, u) * 14) * math.cos(max(0, u) * 55))
    return stamp(f, (c, m), x, y, s, min(1, e * 1.6), rot=tilt + 5 * (1 - e), shadow=sh, soft=20)


def hud(k, light=2):
    c, m = jewel('Hud Hud', light)
    m = jewel('Hud Hud', 2)[1]
    col = np.where(m[:, m.shape[1] * 2 // 5: m.shape[1] * 3 // 5].max(0) < .05)[0]
    x = m.shape[1] * 2 // 5 + (int(col.mean()) if len(col) else m.shape[1] // 10)
    return (c[:, :x], m[:, :x]) if k == 0 else (c[:, x:], m[:, x:])


def drop(t, i):
    u = t - T['drop']
    if u < 2 * HALF - .10:
        s = F1['s'] * (1 + .09 * math.exp(-u * 7) + .02 * u)
        c, g = him(s, True), him(s, False)
        R = 60 + 5200 * u                                                          # colour runs out from him like a shock wave
        yy, xx = np.ogrid[0:H, 0:W]
        d = np.sqrt((xx - 540) ** 2 + (yy - 900) ** 2).astype(np.float32)
        w = np.clip((R - d) / 110 + .5, 0, 1)
        f = over(g, c, w)
        f = f + (np.exp(-((d - R) / 90) ** 2) * 1.2)[..., None] * np.array([1.0, 1.0, .6], np.float32)
        f = f + WHITE * (.55 * math.exp(-u * 20))
        if u < .15:
            f = zoomblur(f, 540, 900, .16 * (1 - u / .15), 7)
        for k in range(2):
            f = word(f, f'Hud{k}', (277, 802)[k], (1526, 1498)[k], 520, u - k * HALF, (-3, -3)[k])
        return f, dict(vig=.55)
    f = pile(t, i)
    f = word(f, 'Dabangg', 540, 1536, 1010, t - (T['drop'] + 5 * HALF), -3)
    e = float(inn(T['strip'] - .17, T['strip'], t, 2.4))                           # and into the stone
    if e > 0:
        f = warp(f, pose(*PIN, lerp(PIN[0], 540, e), lerp(PIN[1], 960, e), 1 + 5 * e), border=cv2.BORDER_REPLICATE)
        f = zoomblur(f, 540, 960, .5 * e, 9)
    return f, dict(vig=.55)


# ------------------------------------------------------------------ 19.37  the bracelet as a strip of film
UNIT, ZS = 1.0905983 * H, 1.10
OA, OB = .37278 * W, .30769 * H
SLOT = 2 * HALF
REEL = [('grin', 4, GOLD), ('tee', 6, FIRE), ('wave', 2, SEA), ('phone', 6, PINK)]


def oval(k, t):
    """What sits in setting k."""
    if k < 0 or k > 3:
        return None
    n, a, _ = REEL[k]
    j = int(np.clip(a + (t - T['strip'] - k * SLOT + .10) * FPS, 0, 39 if n != 'wave' else 26))
    im = raw(D + f'clips/{FOLD.get(n, n)}/u{j:04d}.jpg').astype(np.float32) / 255
    if n in ROOM:                                                                  # a close-up: step back so the whole head fits, the missing floor is out of focus
        up, dn = ROOM[n]
        q = cv2.copyMakeBorder(im, up, dn, 0, 0, cv2.BORDER_REPLICATE)
        b = cv2.GaussianBlur(q, (0, 0), 22)
        y = np.arange(q.shape[0], dtype=np.float32)
        e = np.clip(np.minimum(y - up, q.shape[0] - dn - 1 - y) / 60, 0, 1)[:, None, None]
        im = q * e + b * (1 - e) * (1 - .5 * np.clip((y - (q.shape[0] - dn)) / dn, 0, 1))[:, None, None]
    return im


FOLD = dict(grin='grin_c', tee='tee_c')
ROOM = dict(wave=(60, 330), grin=(90, 420), tee=(40, 130))


def scroll(t):
    q = (t - T['strip']) / SLOT
    k = math.floor(q + .16)
    u = (q + .16 - k) / .36
    return k - 1 + float(1 - (1 - min(1, max(0, u))) ** 4.5) if k >= 1 else 0.0


def chain(o, t, z, content=True, n=1):
    """The hanging chain at scroll position o (in settings), zoom z."""
    f = np.zeros((H, W, 3), np.float32)
    k0 = int(round(o))
    yy = np.arange(H, dtype=np.float32)
    pos = o + (yy - H / 2) / (UNIT * z)
    band = np.clip(np.floor(pos + .5), 0, 3).astype(int)
    fr = pos + .5 - np.floor(pos + .5)
    cols = np.stack([REEL[k][2] for k in range(4)])
    f[:] = cols[band][:, None]
    x = np.arange(W, dtype=np.float32)
    f *= (1.12 - .5 * ((x - 400) / W) ** 2)[None, :, None]
    ph = (o * 6) % 6
    j = int(round(ph)) % 6
    rem = (ph - round(ph)) / 6                                                     # what the nearest 3D frame does not cover
    c, m = shot('strip', (6 - j) % 6 if STRIPDIR < 0 else j)
    M = pose(540, 960, 540, 960 - rem * UNIT * z, z)
    c, m = warp(c, M), warp(m, M)
    gap = abs(rem) * UNIT * z - (z - 1) * H / 2
    if gap > -2:                                                                   # fill the end the frame does not reach with the frame half a unit on
        c2, m2 = shot('strip', (j + 3) % 6)
        M2 = pose(540, 960, 540, 960 - (rem - .5 * (1 if rem > 0 else -1)) * UNIT * z, z)
        c2, m2 = warp(c2, M2), warp(m2, M2)
        y1 = 960 - rem * UNIT * z + (H / 2 * z - 3) * (1 if rem > 0 else -1)
        q = (yy > y1) if rem > 0 else (yy < y1)
        c, m = np.where(q[:, None, None], c2, c), np.where(q[:, None], m2, m)
    if content:
        for k in (k0 - 1, k0, k0 + 1):
            y = H / 2 + (k - o) * UNIT * z
            if not -OB * z < y < H + OB * z:
                continue
            im = oval(k, t)
            if im is None:
                continue
            s = (2 * OB * z + 60) / im.shape[0]
            pic = warp(im, pose(im.shape[1] / 2, im.shape[0] / 2, 540, y, s), border=cv2.BORDER_REPLICATE)
            e = ellipse(540, y, OA * z + 14, OB * z + 14, 0, (W, H), 1.5)
            d = np.sqrt(((x[None] - 540 - 14) / (OA * z)) ** 2 + ((yy[:, None] - y - 26) / (OB * z)) ** 2)
            pic = pic * (1 - .6 * np.clip((d - .80) / .24, 0, 1) ** 1.5)[..., None]
            f = over(f, pic, e)
    sh = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, H))
    sh = warp(sh, np.float64([[1, 0, 20], [0, 1, 34]]), border=cv2.BORDER_REPLICATE)
    inside = 0
    f = f * (1 - .42 * sh * (1 - m))[..., None]
    return over(f, c, m)


STRIPDIR = 1


def strip(t, i):
    u = t - T['strip']
    z = ZS * (1 + .55 * math.exp(-u * 13)) * (1 + .012 * math.sin(u * 2.1))
    v = abs(scroll(t + .016) - scroll(t - .016))
    if v > .015:                                                                   # five exposures, and the gaps between them smeared shut
        f = blur_of(lambda q: chain(scroll(q), t, z), t, 5, .030)
        f = cv2.blur(f, (1, max(1, int(abs(scroll(t + .015) - scroll(t - .015)) * UNIT * z / 4) | 1)))
    else:
        f = chain(scroll(t), t, z)
    if u < .12:
        f = zoomblur(f, 540, 960, .3 * (1 - u / .12), 7)
    return f, dict(vig=.45)


# ------------------------------------------------------------------ 22.38  through his glasses, one film to the next
LENS = dict(
    s01=[(403, 609), (421, 569), (463, 537), (515, 511), (560, 499), (605, 495), (644, 503), (680, 537), (702, 582), (708, 627), (699, 666), (677, 698), (644, 718), (605, 727), (554, 724), (496, 705), (444, 673), (415, 640)],
    s09=[(507, 650), (555, 636), (602, 628), (690, 627), (783, 632), (810, 655), (816, 696), (813, 748), (800, 795), (783, 839), (752, 892), (707, 913), (617, 919), (526, 908), (489, 877), (466, 809), (457, 741), (474, 688)],
    s04=[(426, 421), (470, 420), (517, 420), (560, 421), (596, 425), (606, 439), (611, 475), (610, 514), (602, 536), (576, 546), (541, 554), (494, 554), (478, 546), (454, 514), (434, 483), (421, 455), (420, 435)],
    s07=[(407, 813), (426, 776), (464, 738), (524, 718), (615, 719), (675, 738), (750, 768), (796, 794), (809, 825), (796, 859), (750, 911), (690, 960), (637, 983), (569, 998), (502, 988), (456, 964), (422, 919), (410, 866)])
GL = [('s01', (520, 1010), 0), ('s09', (650, 1090), 0), ('s04', (470, 700), 0), ('s07', (640, 1000), 0), ('crowd', None, 0)]
TURN = dict(s01=-16, s09=9, s04=-5, s07=14)


@functools.lru_cache(6)
def glass(k):
    """Photo, and the mask of the lens we fall into."""
    im = img(k)[..., :3].astype(np.float32) / 255
    h, w = im.shape[:2]
    p = np.array(LENS[k], float)
    tck, _ = splprep(np.vstack([p, p[:1]]).T, s=len(p) * 2.0, per=True)
    q = np.stack(splev(np.linspace(0, 1, 240), tck), 1)
    m = np.zeros((h * 2, w * 2), np.uint8)
    cv2.fillPoly(m, [np.int32(q * 2 * 16)], 255, cv2.LINE_AA, 4)
    m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return im, m, q.mean(0), q


PAD = .8


@functools.lru_cache(6)
def roomy(k):
    """The photo with soft surroundings on every side, for looking at it through a glass that is bigger than it."""
    im = glass(k)[0]
    h, w = im.shape[:2]
    p, v = int(w * PAD) // 8 * 8, int(h * .4) // 8 * 8
    q = cv2.copyMakeBorder(cv2.resize(im, (w // 8, h // 8), interpolation=cv2.INTER_AREA), v // 8, v // 8, p // 8, p // 8, cv2.BORDER_REPLICATE)
    q = cv2.GaussianBlur(q, (0, 0), 14)
    q = cv2.resize(q, (w + 2 * p, h + 2 * v), interpolation=cv2.INTER_CUBIC) * .8
    x, y = np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)
    e = np.clip(np.minimum(x, w - 1 - x) / 70, 0, 1)[None, :] * np.clip(np.minimum(y / 40, (h - 1 - y) / 90), 0, 1)[:, None]
    e = (e * e * (3 - 2 * e))[..., None]
    q[v:v + h, p:p + w] = q[v:v + h, p:p + w] * (1 - e) + im * e
    return q.astype(np.float32), p, v


def through(k, M):
    q, p, v = roomy(k)
    M = M.copy(); M[:, 2] -= M[:, 0] * p + M[:, 1] * v
    return warp(q, M, border=cv2.BORDER_REPLICATE)


@functools.lru_cache(8)
def full(k):
    """Photo filling the screen: its transform."""
    if k == 'crowd':
        return crowd_pose(T['crowd'])
    im = glass(k)[0]
    h, w = im.shape[:2]
    cx, cy = dict((a, b) for a, b, _ in GL)[k]
    s = max(W / w, H / h) * 1.03
    x, y = np.clip(540 - cx * s, W - w * s, 0), np.clip(960 - cy * s, H - h * s, 0)
    return np.float64([[s, 0, x], [0, s, y]])


@functools.lru_cache(8)
def inside_(k):
    """The same photo when its lens fills the screen."""
    _, _, c, q = glass(k)
    r = math.radians(TURN[k])
    d = (q - c) @ np.array([[math.cos(r), math.sin(r)], [-math.sin(r), math.cos(r)]])
    hull = d.astype(np.float32).reshape(-1, 1, 2)
    s = 1.0
    while min(cv2.pointPolygonTest(hull * s, (x, y), True) for x in (-540, 540) for y in (-960, 960)) < 8:
        s *= 1.03
    return pose(c[0], c[1], 540, 960, s, TURN[k])


def mul(A, B):
    return (np.vstack([A, [0, 0, 1]]) @ np.vstack([B, [0, 0, 1]]))[:2]


def inv(A):
    return cv2.invertAffineTransform(A)


def between_(A, B, p):
    """From framing A to framing B at a steady rate of zoom, turning on the way."""
    sa, sb = math.hypot(A[0, 0], A[1, 0]), math.hypot(B[0, 0], B[1, 0])
    ra, rb = math.atan2(A[1, 0], A[0, 0]), math.atan2(B[1, 0], B[0, 0])
    s = sa * (sb / sa) ** p; r = ra + (rb - ra) * p
    fix = inv(B) @ np.array([540, 960, 1.0])
    # the point we fall towards walks from where it is on screen to the middle
    a = A @ np.array([fix[0], fix[1], 1.0]); w = (1 - (sa / sb) ** p) / (1 - sa / sb)
    x, y = a[0] + (540 - a[0]) * w, a[1] + (960 - a[1]) * w
    R = s * np.array([[math.cos(r), -math.sin(r)], [math.sin(r), math.cos(r)]])
    return np.hstack([R, (np.array([x, y]) - R @ fix)[:, None]])


def depth(u):
    """How deep we are inside a photo after a fraction u of its time: land hard, look, fall."""
    a, m = .17, .36
    return -a + (a + .02) * (1 - (1 - min(u, m) / m) ** 4) if u < m else .02 + (1 - a - .02) * ((u - m) / (1 - m)) ** 2.9


def shades(t, i):
    u = (t - T['shades']) / SLOT
    k = min(4, int(u + 1e-3))                                                     # 4: the first moments of the street, still leaving the last pair
    p = depth(u - k)

    def at(k, p, tt):
        A = between_(full(GL[k][0]), inside_(GL[k][0]), p)
        nxt = GL[k + 1][0]
        im, m, c, q = glass(GL[k][0])
        f = warp(im, A, border=cv2.BORDER_REFLECT_101)
        mm = warp(m, A)
        B_ = mul(A, mul(inv(inside_(GL[k][0])), full(nxt)))
        g = crowd_full(B_, tt) if nxt == 'crowd' else through(nxt, B_)
        if nxt != 'crowd' and p > .55:                                             # and inside that one, the next
            n2 = GL[k + 2][0]
            C = mul(B_, mul(inv(inside_(nxt)), full(n2)))
            g2 = crowd_full(C, tt) if n2 == 'crowd' else through(n2, C)
            g = over(g, g2 * .9, warp(glass(nxt)[1], B_) * .85)
        if p < .8:                                                                 # it is a reflection: the glass keeps its tint and shine
            tint = float(1 - ss(.25, .8, p))
            g = g * (1 - tint * .30) + f * tint * .22
            edge = np.clip(mm - cv2.GaussianBlur(mm, (0, 0), 14), 0, 1)
            g = g * (1 - .9 * edge * tint)[..., None]
        return over(f, g, mm)

    if (u - k < .16 and k > 0) or k == 4:                                                      # the rim of the last pair is still leaving the frame
        q = 1 + p
        f = at(k - 1, q, t)
        v = 7
    else:
        f = at(k, max(p, -.17) if k else p, t)
        v = 5
    speed = abs(depth(min(.999, u - k + .02)) - depth(max(0, u - k - .02))) / .04
    if speed > .6:
        f = zoomblur(f, 540, 960, min(.16, .055 * speed), v)
    if k == 0 and u < .22:                                                         # out of the last setting of the chain
        z = ZS * 1.9 * (1 + 3.2 * u / .22)
        c, m = shot('strip', 0)
        M = pose(540, 960, 540, 960, z)
        f = over(f, warp(c, M), warp(m, M))
        f = zoomblur(f, 540, 960, .2, 7)
    return f, dict(vig=.6)


# ------------------------------------------------------------------ 25.39  the people below
@functools.lru_cache(2)
def people():
    """The street from behind him, and his outline (only the shout needs it, to stand behind him)."""
    im = raw(STUDIO + 'work/salman_bhai/img/30.png')[..., :3]
    a = raw(STUDIO + 'work/salman_bhai/img/30_cut.png')[..., 3]
    h = int(im.shape[0] * .925)                                                    # the caption strip of the repost stays out
    return (im[:h] / 255.).astype(np.float32), (a[:h] / 255.).astype(np.float32)


def crowd_x(t):
    """The street; then a quick turn of the head to his hand."""
    return lerp(560, 1700, float(ss(T['crowd'] + 2 * HALF - .06, T['crowd'] + 2 * HALF + .24, t)))


def sweep(f, px):
    """Smear along a sideways camera move of px pixels per frame."""
    n = int(abs(px) * .55)
    return cv2.blur(cv2.blur(f, (max(1, n // 2) | 1, 1)), (max(1, n // 2) | 1, 1)) if n > 3 else f


def crowd_pose(t):
    h = people()[0].shape[0]
    return pose(crowd_x(t), h / 2, 540, 960, H / h * 1.02)


def crowd_full(M, t):
    return warp(people()[0], M, border=cv2.BORDER_REFLECT_101)


def pov(t):
    M = crowd_pose(t)
    im, a = people()
    f = warp(im, M, border=cv2.BORDER_REPLICATE)
    x, y = M @ np.array([560, 420, 1.0])                                          # the shout stands in the street, behind him
    g = word(f, 'Dabangg', x, y, 1010, t - T['crowd'] - HALF, -4)
    return over(g, f, warp(a, M))


def wide(t):
    """From his thumb to the last man on the road."""
    im = raw(STUDIO + 'work/salman_bhai/img/29.png')[..., :3]
    h, w = im.shape[:2]
    s = H / h * 1.02
    e = float(ss(T['crowd'] + 5 * HALF - .12, T['crowd'] + 5 * HALF + .26, t))
    return warp(im.astype(np.float32) / 255, pose(lerp(960, 3080, e), h / 2, 540, 960, s * lerp(1.0, 1.05, e)), border=cv2.BORDER_REPLICATE)


def selfie(t):
    im = raw(STUDIO + 'work/salman_bhai/img/31.png')[..., :3]
    h, w = im.shape[:2]
    u = t - (T['crowd'] + 6 * HALF)
    s = H / (h * .955) * (1 + .10 * math.exp(-u * 9) + .03 * u)
    return warp(im.astype(np.float32) / 255, pose(850, h * .955 * .47, 540, 960 * .94, s), border=cv2.BORDER_REPLICATE)


def crowd(t, i):
    k, u = beat(t, T['crowd'])
    if t - T['crowd'] < .16 * SLOT:
        return shades(t, i)
    if k < 4:
        f = sweep(pov(t), (crowd_x(t + 1 / FPS) - crowd_x(t)) * H / 1480)
    elif k < 6:
        a, b = [ss(T['crowd'] + 5 * HALF - .12, T['crowd'] + 5 * HALF + .26, q) for q in (t, t + 1 / FPS)]
        f = sweep(wide(t), (b - a) * 2120)
        q = t - (T['crowd'] + 4 * HALF)
        if q < .10:                                                                # whip in
            f = sweep(f, 420 * (1 - q / .10))
    else:
        f = selfie(t)
        q = t - (T['crowd'] + 6 * HALF)
        f = f + WHITE * .45 * math.exp(-q * 22)
    return f, dict(vig=.6)


# ------------------------------------------------------------------ 28.41  man balwan, laage chattan
@functools.lru_cache(1)
def standing():
    c = img('h1_cut').copy()
    q = c[1225:1345, 188:262, 3]                                                   # a scrap of the street left inside the loop of his own bracelet
    q[q < 225] = 0
    c[:, :3, 3] = 0; c[:, -3:, 3] = 0                                              # the border of the cut-out left a hairline on the wall
    return c


def ring(t, i):
    u = t - T['ring']
    k = min(94, max(0, i - round(T['ring'] * FPS)))
    f = flat(GOLD, .10)
    e = float(out(-.02, .30, u, 3))
    # the sun behind him
    yy, xx = np.ogrid[0:H, 0:W]
    d = np.sqrt((xx - 540) ** 2 + (yy - 830) ** 2).astype(np.float32)
    f = over(f, np.broadcast_to(FIRE * 1.02, f.shape), np.clip((430 * e * (1 + .03 * math.sin(u * 4)) - d) / 2 + .5, 0, 1))
    b, bm = streak(*shot_('ring', k, '_b'), 11)                                    # it runs a third of a link per frame: without blur it would jitter
    f = over(f, b * .86, bm)
    k2 = u - 4.2 * HALF
    if k2 < -.06:
        f = word(f, 'Man', 290, 204, 500, u, -4); f = word(f, 'Balwan', 560, 398, 930, u - 1.0 * HALF, -4)
    else:
        f = word(f, 'Laage', 330, 200, 580, k2, -4); f = word(f, 'Chattan', 560, 398, 940, k2 - 1.0 * HALF, -4)
    c = standing()
    s = 1.0 * (1 + .012 * math.exp(-(u % (2 * HALF)) * 9)) * lerp(1.18, 1, e)
    M = pose(486, 1441, 540, 1935, s)
    a = warp(c[..., 3].astype(np.float32) / 255, M)
    sh = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4)), (0, 0), 9), (W, H))
    f = f * (1 - .30 * warp(sh, np.float64([[1, 0, 26], [0, 1, 30]])))[..., None]
    f = over(f, warp(c[..., :3].astype(np.float32) / 255, M), a)
    g, gm = streak(*shot_('ring', k, '_f'), 19)
    sh = cv2.resize(cv2.GaussianBlur(cv2.resize(gm, (W // 4, H // 4)), (0, 0), 5), (W, H))
    f = f * (1 - .45 * warp(sh, np.float64([[1, 0, 8], [0, 1, 40]]), border=cv2.BORDER_REPLICATE) * (1 - gm))[..., None]     # the shadow runs on past the edge of the picture
    f = over(f, g, gm)
    f = f + WHITE * .7 * math.exp(-u * 20)
    return f, dict(vig=.45)


def streak(c, m, n):
    """Motion blur along the way the chain runs: n pixels, colour and edge together."""
    p = np.dstack([c * m[..., None], m]).astype(np.float32)
    q = [cv2.filter2D(p, -1, np.full((1, j), 1 / j, np.float32), borderType=cv2.BORDER_REPLICATE) for j in (n, n // 4 * 2 + 1)]
    w = np.sqrt(np.clip(1 - ((np.arange(W, dtype=np.float32) - W / 2) / (W * .56)) ** 2, 0, 1))[None, :, None]   # full speed across the middle, slower where it turns away
    p = q[0] * w + q[1] * (1 - w)
    return p[..., :3] / np.maximum(p[..., 3], 1e-3)[..., None], p[..., 3]


def shot_(name, i, suf):
    a = cv2.imread(D + f'r3d/{name}/f{i:04d}{suf}.png', cv2.IMREAD_UNCHANGED)
    a = cv2.resize(a.astype(np.float32) / np.iinfo(a.dtype).max, (W, H), interpolation=cv2.INTER_CUBIC)
    c = a[..., :3]
    return np.clip(c + .35 * (c - cv2.GaussianBlur(c, (0, 0), 1.6)), 0, 1), np.clip(a[..., 3], 0, 1)


# ------------------------------------------------------------------ 31.58  a new stone
def end(t, i):
    from scenes1 import between
    u = t - T['end']
    k = min(100, max(0, i - round(T['end'] * FPS)))
    f = between('end', k).copy()
    f = f * float(ss(-.05, .25, u))
    f = f + WHITE * .55 * math.exp(-u * 16)
    a = float(1 - ss(2.72, 2.95, u))
    dim = float(ss(1.30, 1.60, u)) * a                                              # the chain goes quiet under the last line
    f = f * (1 - .84 * dim * ss(1350, 1450, np.arange(H, dtype=np.float32)))[:, None, None]
    for j, (w_, t0, y) in enumerate([('61 YEARS', .30, 226), ('7 STONES', .92, 340), ('1 BHAI', 1.54, 1470)]):
        f = stamp(f, silver(w_, (108, 108, 190)[j], 6), 540, y, 1, a * float(ss(t0, t0 + .08, u)), wipe=float(ss(t0, t0 + .34, u)), shadow=.8, soft=24)
    f = stamp(f, silver('FORMA', 42, 16), 540, 1602, 1, a * .9 * float(ss(1.9, 2.2, u)))
    return f
