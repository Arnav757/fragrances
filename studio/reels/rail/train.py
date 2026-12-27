"""The train: the first line of the couplet, cut out of a dark coach so that the light inside shines through the letters, then ordinary coaches with people in them."""
from look import *
TH, WY, WH = 250, 62, 92                                                                                              # coach height with wheels; windows: top row, height
CL_, GAP = 1300, 24; VERSE = "तू किसी रेल सी गुज़रती है"
def _rr(w, h, r): m = np.zeros((h * 4, w * 4), np.uint8); cv2.rectangle(m, (r * 4, 0), (w * 4 - r * 4, h * 4), 255, -1); cv2.rectangle(m, (0, r * 4), (w * 4, h * 4 - r * 4), 255, -1); [cv2.circle(m, (x, y), r * 4, 255, -1) for x in (r * 4, w * 4 - r * 4) for y in (r * 4, h * 4 - r * 4)]; return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
def _inside(w, h, seed, warm=0.0):
    """What you see through a window: tube light near the ceiling, berths, somebody's head."""
    q = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w].astype(np.float32); c = COLD * (1 - warm) + hexc("ffd08a") * warm; im = (.95 - .50 * (y / h)) + .75 * np.exp(-((y - 6) / 7) ** 2) * (np.abs((x / w * 1.3 + q.uniform(0, 1)) % 1 - .5) < .36); im = im * (1 + .12 * (cv2.resize(q.normal(0, 1, (4, 5)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)))
    im[int(h * .58):int(h * .63)] *= .55
    for _ in range(int(q.integers(0, 3))): cx = q.uniform(.12, .88) * w; r = h * q.uniform(.15, .19); hy = h * q.uniform(.46, .60); m = np.clip(r - np.hypot((x - cx) * 1.12, y - hy) + .5, 0, 1); sh = np.clip((h * .30 - np.abs(x - cx)) / 5, 0, 1) * np.clip((y - hy - r * .9 - np.abs(x - cx) ** 2 / (h * .9)) / 2, 0, 1); im *= 1 - .93 * np.clip(m + sh, 0, 1)
    return np.clip(im, .02, 3)[..., None] * c
@lru_cache(maxsize=1)
def verse():
    """Mask of the lit letters on one coach, the row of their headline, and where every word begins and ends."""
    f = font("Teko.ttf", 400, 600); k = 1016 / f.getlength(VERSE); px = int(400 * k); f = font("Teko.ttf", px, 600); im = Image.new("L", (CL_, 260)); d = ImageDraw.Draw(im); base = 168; d.text((110, base), VERSE, 255, f, anchor="ls"); m = np.asarray(im).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(np.float32) / 255; sp = []; x = 110.0
    for w in VERSE.split(" "): l = f.getlength(w); sp.append((x - 4, x + l + 4)); x += l + f.getlength(" ")
    return m, base, sp, px
@lru_cache(maxsize=1)
def strip(n=7):
    """The whole train once, as (light coming out of it, what it blocks, paint). The first coach carries the verse; its letters are kept apart so that each can be switched on."""
    L = n * (CL_ + GAP); E = np.zeros((TH, L, 3), np.float32); A = np.zeros((TH, L), np.float32); P = np.zeros((TH, L, 3), np.float32); y = np.arange(TH, dtype=np.float32)[:, None]
    for c in range(n):
        x0 = c * (CL_ + GAP); body = np.zeros((TH, CL_), np.float32); body[14:200] = 1; body[8:14, 14:-14] = 1; body[200:214, 30:-30] = 1; xx = np.arange(CL_, dtype=np.float32)[None]
        for bx in (150, 262, CL_ - 262, CL_ - 150): body = np.maximum(body, np.clip(21 - np.hypot(xx - bx, y - 228) + .5, 0, 1)); body[204:226, max(0, bx - 40):bx + 40] = 1
        A[:, x0:x0 + CL_] = body; A[196:212, x0 - GAP if c else 0:x0] = 1; A[40:180, x0 - 14 if c else 0:x0] = np.maximum(A[40:180, x0 - 14 if c else 0:x0], .9)
        col = np.zeros((TH, CL_, 3), np.float32) + hexc("3f6f94"); col[160:176] = hexc("d9e4dd"); col[176:200] *= .8; col[14:40] = hexc("8b959a"); col[40:43] *= .3; col[8:14] = hexc("b9c4c8"); col[200:] = hexc("4a4a4a"); col *= (1 + .5 * (fbm(CL_, TH, 40, 20 + c, 4) - .5))[..., None]; col[:, ::163] *= .5; P[:, x0:x0 + CL_] = col
        if c == 0:
            for wx in (12, CL_ - 12 - 26): E[WY + 6:WY + WH - 10, x0 + wx:x0 + wx + 26] = (_inside(26, WH - 16, 900 + wx) * _rr(26, WH - 16, 5)[..., None]) * .8
            continue
        for k in range(9):
            wx = 96 + k * 124; w = 84
            if k in (0, 8): w = 46
            m = _rr(w, WH, 9 if w > 50 else 6); q = np.random.default_rng(c * 31 + k); inn = _inside(w, WH, c * 31 + k, warm=float(q.random() < .16) * .8) * q.uniform(.55, 1.12)
            if q.random() < .10: inn *= .06
            for by in (24, 46, 68): inn[by:by + 2] *= .35
            E[WY:WY + WH, x0 + wx:x0 + wx + w] = inn * m[..., None]
    return E, A, P
def train(x, v, t, on=None, th=TH):
    """The part of the train on screen when its front is at x. v: speed in px/s (motion blur). on: brightness of every word of the verse."""
    E, A, P = strip(); L = E.shape[1]; xs = np.arange(W, dtype=np.float32) - x; i0 = np.floor(xs).astype(np.int64); f = (xs - i0)[None, :, None]; ok = ((i0 >= 0) & (i0 < L - 1))[None, :, None]; i = np.clip(i0, 0, L - 2); g = lambda q: (q[:, i] * (1 - f) + q[:, i + 1] * f) * ok; e, a, p = g(E), g(A[..., None])[..., 0], g(P)
    if x > -CL_:
        m, base, sp, px = verse(); mm = m[:TH]; b = np.zeros(CL_, np.float32); xx = np.arange(CL_)
        for (p0, p1), k in zip(sp, on if on is not None else [1] * 9): b[(xx >= p0) & (xx < p1)] = k
        inn = _verse_in() * (mm * b)[..., None]; e += g(np.pad(inn, ((0, 0), (0, L - CL_), (0, 0))))
    s = max(1, int(abs(v) / 30 * .30)) | 1
    if s > 1: e, a, p = cv2.blur(e, (s, 1)), cv2.blur(a, (s, 1)), cv2.blur(p, (s, 1))
    return e, a, p
@lru_cache(maxsize=1)
def _verse_in(): y, x = np.mgrid[0:TH, 0:CL_].astype(np.float32); im = 1.05 + .30 * np.exp(-((y - 96) / 22) ** 2) + .16 * (fbm(CL_, TH, 90, 77, 3) - .5); return (im[..., None] * COLD).astype(np.float32)
