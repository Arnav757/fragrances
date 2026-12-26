"""There was a boy. Who sang. Who danced. Who laughed too LOUD. 24.98 to 30.72 s. Photographs, flat colour, one idea per word."""
from base import *
LM = json.loads((WD / "still/lm.json").read_text()); ENV = np.load(WD / "voice/env.npy")
ORANGE, SKY, MINT, PLUM = map(rgb, ("ff6a1a", "38b6ff", "27d3a2", "2a0f4a"))
def loud(t): i = t * FPS; j = int(i); return float(np.interp(i, [j, j + 1], ENV[[min(j, len(ENV) - 1), min(j + 1, len(ENV) - 1)]]))
@lru_cache(maxsize=16)
def pic(k):
    q = cv2.imread(str(WD / f"still/{k}.png"), -1)
    if k in ("06", "17", "25"): o = cv2.imread(str(PH / f"{k}_cut.png"), -1)[..., 3]; o = cv2.resize(o, q.shape[1::-1], interpolation=cv2.INTER_AREA); q = q.copy(); q[..., 3] = o if k != "06" else np.minimum(o, q[..., 3])
    return q
@lru_cache(maxsize=24)
def rim(k, r): a = cv2.copyMakeBorder(pic(k)[..., 3], 40, 0, 40, 40, cv2.BORDER_CONSTANT); return cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))), (0, 0), 1.3)
def paste(c, k, at, ox, oy, s, rot=0.0, flip=False, look=None, edge=None, r=12, a=1.0, boil=0, shadow=0.0):
    """A cut-out: the photo's point `at` lands on (ox, oy)."""
    q = pic(k); al = cam(q[..., 3], *at, s, ox=ox, oy=oy, rot=rot, flip=flip)
    if shadow: put(c, cv2.GaussianBlur(np.roll(al, (26, 22), (0, 1)), (0, 0), 16), INK, shadow * a)
    if edge is not None: put(c, cam(rim(k, r + (boil % 3) * 2), at[0] + 40, at[1] + 40, s, ox=ox, oy=oy, rot=rot + (boil % 3 - 1) * .5, flip=flip), edge, a)
    im = F32(cam(q[..., :3], *at, s, ox=ox, oy=oy, rot=rot, flip=flip, border=cv2.BORDER_REPLICATE)); im = look(im) if look else pop(im); return over(c, im, A32(al) * a)
def pop(x): l = lum(x)[..., None]; return np.clip(soft(((l + (x - l) * 1.18) * 1.10 - .42) * 1.16 + .42), 0, 1)
def dots(l, cell=15, ang=32):
    """Halftone: grey level to ink dots."""
    h, w = l.shape; a = np.deg2rad(ang); yy, xx = np.mgrid[:h, :w].astype(np.float32); u, v = (xx * np.cos(a) + yy * np.sin(a)) * np.pi / cell, (yy * np.cos(a) - xx * np.sin(a)) * np.pi / cell; return np.clip((l - (.5 + .5 * np.cos(u) * np.cos(v))) * 5 + .5, 0, 1)[..., None].astype(np.float32)
@lru_cache(maxsize=2)
def polar(cx, cy): yy, xx = np.mgrid[:H, :W].astype(np.float32); return np.hypot(xx - cx, yy - cy), np.arctan2(yy - cy, xx - cx)
def rays(cx, cy, a, b, t, n=18, sp=.5): d, th = polar(cx, cy); k = np.clip(np.sin(th * n + t * sp * 6) * d / 26 + .5, 0, 1)[..., None]; return a * (1 - k) + b * k
def scribble(c, pts, col, w, k, seed, wob=5):
    """A chalk line that redraws itself, k is how much of it is drawn."""
    n = max(2, int(len(pts) * clamp(k)));
    if k <= 0: return
    r = np.random.default_rng(seed); q = pts[:n] + cv2.GaussianBlur(r.normal(0, wob * 3, (len(pts), 2)).astype(np.float32), (1, 7), 2)[:n]; m = np.zeros((H, W), np.uint8); cv2.polylines(m, [np.round(q * 16).astype(np.int32)], False, 255, w, cv2.LINE_AA, 4); put(c, m, col)
def star(x, y, r, a0=0): a = np.linspace(0, 4 * np.pi, 90) - np.pi / 2 + a0; s = np.array([[np.cos(-np.pi / 2 + a0 + k * 4 * np.pi / 5), np.sin(-np.pi / 2 + a0 + k * 4 * np.pi / 5)] for k in range(6)]) * r + (x, y); return np.concatenate([np.linspace(s[i], s[i + 1], 16) for i in range(5)]).astype(np.float32)
def curl(x, y, r, n=2.6): a = np.linspace(0, n * 2 * np.pi, 80); return np.stack([x + np.cos(a) * r * a / a[-1], y + np.sin(a) * r * a / a[-1]], 1).astype(np.float32)

# ------------------------------------------------ there was a boy
B0 = [BURST - .7, ws("boy", 1) - .02, ws("boy", 2) - .02, ws("boy", 3) - .05]
def boy(c, t):
    j = sum(t >= b for b in B0) - 1; j = max(0, j); u = t - max(B0[j], BURST - .2); f = int(t * 10); z = 1 + .10 * np.exp(-max(u, 0) * 9)
    if j == 0:
        c[:] = rays(540, 1000, ORANGE, ORANGE * .86, t); paste(c, "06", (420, 760), 540, 1030, 1.10 * (1 + .05 * (t - BURST)), 3 * np.sin(t * 5), edge=CREAM, boil=f, shadow=.35)
        if t > BURST: put(c, mask("there", "chalk", 210, 540, 178, "mm"), CREAM, out((t - ws("boy", 0) + .05) / .1))
    elif j == 1:
        c[:] = rays(540, 900, SKY, SKY * .88, t); paste(c, "07", (400, 640), 540, 960, 1.30 * z, -4 + 2 * np.sin(t * 9), edge=CREAM, boil=f, shadow=.35); put(c, mask("was", "chalk", 250, 850, 250, "mm"), INK)
    elif j == 2:
        c[:] = rays(540, 900, MINT, MINT * .86, t); paste(c, "33", (520, 760), 560, 1010, .98 * z, 3, edge=CREAM, boil=f, shadow=.35); put(c, mask("a", "chalk", 300, 190, 470, "mm"), CREAM)
    else:
        c[:] = rays(540, 1010, PINK, PINK * .88, t, 16, .8)
        for i, (ch, x, col, r) in enumerate((("b", 176, ACID, -8), ("o", 510, CREAM, 4), ("y", 878, BLUE, 5))):                                   # the word jumps up behind him
            k = spring(t - B0[3] - i * .045, 2.6, 6); hop = 16 * np.sin(t * 13 + i * 1.7) * clamp((u - .2) * 5); m = mask(ch, "fat", 560, 540, 400, "mm"); m = warpm(m, k, k, 540, 400, x - 540, hop - (56 if ch == "y" else 0), r + 3 * np.sin(t * 8 + i)); put(c, cv2.dilate(m, np.ones((9, 9), np.uint8)), INK, .9); put(c, m, col)
        paste(c, "08", (490, 700), 540, 1400, 1.10 * (1 + .05 * np.exp(-u * 8)) * (1 + .04 * u), 2.4 * np.sin(t * 7), edge=CREAM, boil=f, shadow=.35)
        for i, p in enumerate((star(150, 930, 80), curl(935, 930, 82), star(985, 1330, 58, .3), curl(98, 1330, 62, 2.1))): scribble(c, p, CREAM, 9, (u - .10 - .06 * i) / .22, f * 7 + i)
    c[:] = np.clip(c, 0, 1)

# ------------------------------------------------ who sang
def halo(m, r=9): return cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))), (0, 0), 1)      # sticker edge, so ink reads on any wave
def sang(c, t):
    t0 = ws("sang", 1); e = loud(t); mx, my = 548, 1060; d, th = polar(mx, my); w = 118.0
    dd = d + (10 + 44 * e) * np.sin(th * 9 + np.sin(d / 130) * 1.2) * np.clip(d / 500, 0, 1) - (t - 26.2) * 900; pal = np.stack([RED, CREAM, PLUM, AMBER]); c[:] = pal[np.floor(dd / w).astype(int) % 4]
    c[:] = cv2.GaussianBlur(c, (0, 0), .9)
    u = t - 26.22; paste(c, "18", (450, 603), mx + 6 * np.sin(t * 40) * e, my, 1.12 * (1 + .16 * np.exp(-max(0, u) * 8) + .07 * e), -2 + 3 * np.sin(t * 6), edge=CREAM, r=10, look=lambda x: np.repeat(curve(lum(x), 1.5, .05)[..., None], 3, 2) * np.array([.93, .97, 1.0], np.float32), shadow=.4)
    if t > ws("sang") - .04 and t < t0 - .02: m = mask("who", "chalk", 230, 540, 235, "mm"); put(c, halo(m), CREAM); put(c, m, INK, 1)
    if t >= t0 - .03:                                                                                        # four letters, one sound meter
        x = 60; hs = [clamp(.34 + 1.05 * loud(t - q * .035) + .16 * np.sin(t * 27 + q * 1.9), .3, 1.3) for q in range(4)]; L = np.zeros((H, W), np.uint8)
        for q, ch in enumerate("SANG"):
            g = letter(ch, 130, 236, 300); hh = int(300 * hs[q] * out((t - t0 + .03) / .10)); m = cv2.resize(g, (236, max(4, hh))); y1 = 400; y0 = y1 - hh
            q0 = max(0, y0); L[q0:y1, x:x + 236] = m[q0 - y0:]; x += 242
        put(c, halo(L), CREAM); put(c, L, INK)
@lru_cache(maxsize=64)
def letter(ch, wd, w, h): f = font("any", 420, wd, 900); b = f.getbbox(ch); im = Image.new("L", (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(im).text((-b[0], -b[1]), ch, 255, f); return cv2.resize(np.asarray(im), (w, h), interpolation=cv2.INTER_AREA)

# ------------------------------------------------ who danced
RAIN = [RED, ORANGE, ACID, GREEN, SKY, BLUE, PINK]
def danced(c, t):
    t0 = 27.38; u = t - t0; d, th = polar(540, 1010); k = ((th + u * 1.4 + d / 900) * 7 / np.pi); a = np.floor(k).astype(int) % 2; c[:] = np.where(a[..., None] == 0, PLUM, PLUM * 1.75); c *= np.clip(1.25 - d / 1500, .3, 1)[..., None]
    pose = lambda v: (11 * np.sin(v * 2 * np.pi * 2.1), 520 + 46 * np.sin(v * 2 * np.pi * 2.1), 44 * abs(np.sin(v * 2 * np.pi * 2.1)))
    for j in range(9):                                                                                      # a ring of him, turning
        a = 2 * np.pi * j / 9 + u * 1.9; r = 640 * out(u / .28, 3); col = RAIN[j % 7]; x, y = 540 + r * np.cos(a), 1010 + r * 1.12 * np.sin(a); paste(c, "17", (500, 460), x, y, 1.05, -np.degrees(a) - 90 + 180, look=lambda q, col=col: tint(q, col, 1.3, .14, .55), a=.96)
    for j in range(6, 0, -1):                                                                               # and the light he leaves behind
        ro, x, hop = pose(u - j * .055)
        if u - j * .055 > 0: col = RAIN[(j + int(t * 6)) % 7]; q = cam(pic("03")[..., 3], 690, 760, 1.08, ox=x, oy=1320 - hop, rot=ro); put(c, q, col, .80)
    ro, x, hop = pose(max(0, u)); paste(c, "03", (690, 760), x, 1320 - hop, 1.08 * (1 + .12 * np.exp(-max(0, u) * 8)), ro, edge=CREAM, r=9, look=lambda q: pop(q ** .86 * 1.02))
    if t < ws("danced", 1) - .02:
        if t > ws("danced") - .05: put(c, mask("who", "chalk", 230, 540, 330, "mm"), CREAM)
        return
    x = 540 - sum(font("fat", 250).getlength(q) for q in "danced") / 2
    for j, ch in enumerate("danced"):
        w = font("fat", 250).getlength(ch); v = t - ws("danced", 1) - j * .03; ph = u * 13 + j * 1.05; k = spring(v + .05, 2.4, 6); m = warpm(mask(ch, "fat", 250, 540, 960, "mm"), k, k, 540, 960, x + w / 2 - 540, 335 - 960 + 30 * np.sin(ph), 11 * np.sin(ph + .8)); put(c, np.roll(m, (9, 7), (0, 1)), INK, .9); put(c, m, (ACID, CREAM, PINK)[j % 3]); x += w

# ------------------------------------------------ who laughed too LOUD
HA = [("14", (560, 540), 1.10, ACID, INK, 0), ("33", (490, 760), 1.06, RED, CREAM, 0), ("15", (740, 620), 1.12, SKY, INK, 0), ("31", (540, 480), 1.18, AMBER, INK, 0), ("32", (770, 690), 1.02, PINK, CREAM, 0)]
@lru_cache(maxsize=8)
def haha(fnt, sz, dy):
    f = font(fnt, sz); dx = int(f.getlength("HA") + sz * .22); im = Image.new("L", (W + 2 * dx, H)); d = ImageDraw.Draw(im); [d.text((x + (r % 2) * dx // 2 - dx, r * dy + 30), "HA", 255, f) for r in range(-1, H // dy + 2) for x in range(0, W + 4 * dx, dx)]; return np.asarray(im), dx
def laughed(c, t):
    a, b = ws("laughed") - .06, ws("too") - .04; j = min(4, int((t - a) / (b - a) * 5)); k, at, s, bg, fg, _ = HA[j]; u = (t - a) - j * (b - a) / 5; st = int((t - a) * 30) % 6; z = 1 + .07 * (st // 2) + .10 * np.exp(-u * 20)
    c[:] = bg; m, dx = haha(("fat", "chalk", "cond", "brush", "rozha")[j], 300, 290); o = int((t - a) * 900) % dx; put(c, m[:, o:o + W], fg, 1); paste(c, k, at, 540 + 14 * np.sin(t * 70), 1020 + 10 * np.cos(t * 83), s * z, 5 * np.sin(t * 52), edge=CREAM, r=11, boil=int(t * 12), shadow=.4)
def too(c, t):
    """The Os are open mouths."""
    a = ws("too"); u = t - a; c[:] = CREAM; g = letter("T", 60, 1000, 560); z = spring(u + .06, 2.2, 7); q = dict(T=(40, 170, 1000, 470),); m = np.zeros((H, W), np.uint8); hh = int(470 * min(1.12, z)); m[170 + 470 - hh if hh < 640 else 0:640, 40:1040] = cv2.resize(letter("T", 150, 1000, 560), (1000, hh)); put(c, m, RED)
    d1, _ = polar(540, 930); yy, xx = np.ogrid[:H, :W]
    for i, (cy, k, at, s, col) in enumerate(((905, "14", (545, 515), 2.0, ACID), (1405, "33", (462, 800), 1.75, SKY))):
        r = 238 * min(1.08, spring(u + .02 - i * .07, 2.4, 7)); e = np.hypot((xx - 540) / 2.02, yy - cy).astype(np.float32)
        if r < 6: continue
        o = np.clip(r - e, 0, 1)[..., None]; n = np.clip(r * .70 - e, 0, 1)[..., None]; c[:] = c * (1 - o) + RED * o; p = np.empty_like(c); p[:] = col; paste(p, k, at, 540, cy, s * (1 + .10 * np.sin(t * 46 + i)), 5 * np.sin(t * 50 + i), look=pop); c[:] = c * (1 - n) + p * n
def shout(c, t):
    a = ws("loud"); u = t - a + .06; e = max(loud(t), np.exp(-max(0, u - .35) * 5) * .7); sh = 26 * e; rx, ry = sh * np.sin(t * 91), sh * np.cos(t * 77); pal = (RED, CREAM, INK) if u < .34 else (CREAM, RED, INK)
    p = np.empty_like(c); p[:] = pal[0]; paste(p, "14", (560, 560), 540 + rx * .6, 980 + ry * .6, 1.42 * (1 + .25 * u), 4 * np.sin(t * 44), look=lambda x: x); l = lum(p); al = cam(pic("14")[..., 3], 560, 560, 1.42 * (1 + .25 * u), ox=540 + rx * .6, oy=980 + ry * .6, rot=4 * np.sin(t * 44)); dt = dots(np.clip(curve(l, 1.45, .14), 0, 1), 11); face_ = pal[2] * (1 - dt) + pal[1] * dt; c[:] = pal[0]
    z = 1 + .55 * out(u / .5, 3)
    for j in range(6, 0, -1):                                                                               # the shout rings outward from his mouth
        r = 250 + 1500 * out((u - .055 * j) / .75, 2); d, th = polar(470, 900); ring = np.clip(1 - np.abs(d + 26 * e * np.sin(th * 11 + j) - r) / (20 + 5 * j), 0, 1)[..., None] if u > .055 * j else None
        if ring is not None: over(c, np.broadcast_to(pal[1] if j % 2 else pal[2], c.shape), np.clip(ring * 6, 0, 1))
    over(c, face_, A32(al)); m = warpm(word4(), 1 + .10 * e, 1 + .10 * e, 540, 960, rx, ry, 1.6 * np.sin(t * 60)); put(c, np.roll(m, (14, 12), (0, 1)), pal[2]); put(c, m, pal[1])
    c[:] = split(c, 11 * e); c[:] = c * (1 + .5 * np.exp(-max(0, u) * 14))
@lru_cache(maxsize=1)
def word4():
    m = np.zeros((H, W), np.uint8); m[1200:1550, 90:990] = cv2.resize(wide_("LOUD"), (900, 350), interpolation=cv2.INTER_AREA); return m
def wide_(txt): f = font("any", 420, 110, 900); b = f.getbbox(txt); im = Image.new("L", (b[2] - b[0], b[3] - b[1])); ImageDraw.Draw(im).text((-b[0], -b[1]), txt, 255, f); return np.asarray(im)
SCENES = [(BURST, 26.22, boy), (26.22, 27.38, sang), (27.38, ws("laughed") - .06, danced), (ws("laughed") - .06, ws("too") - .04, laughed), (ws("too") - .04, ws("loud") - .06, too), (ws("loud") - .06, DARK, shout)]
