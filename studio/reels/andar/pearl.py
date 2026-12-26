"""The pearl: the O of MOTI, a tear, and at last a window. Opaque nacre that turns to glass as we come close."""
from kit import *
def unit(v): v = np.array(v, np.float32); return v / np.linalg.norm(v)
KEY, FILL = unit((-.46, .78, .58)), unit((.80, -.10, .45))
def box(rx, ry, cx, cy, w, h, e): return sm((w - np.abs(rx - cx)) / e + .5) * sm((h - np.abs(ry - cy)) / e + .5)
def shade(x, y, k=0.0, inside=None, light=1.0, screen=0.0, scol=(1, 1, 1), floor=1.0, roll=0.0, t=0.0):
    """Colour of a unit sphere at (x, y), y up. k: 0 nacre, 1 glass. inside(x, y, r): picture seen through it. screen: light of the film screen behind and above."""
    r2 = x * x + y * y; r = np.sqrt(r2); z = np.sqrt(np.clip(1 - r2, 0, 1)); fr = (1 - z) ** 3
    d = lambda L, w: np.clip((x * L[0] + y * L[1] + z * L[2] + w) / (1 + w), 0, 1)
    key = d(KEY, .22) ** 1.5; fill = d(FILL, .1) ** 2; under = np.clip(-y, 0, 1) ** 2 * (1 - z) * floor
    ph = 5.4 * z + 1.3 * (x * np.cos(roll + .6) + y * np.sin(roll + .6)) + roll                                                                  # nacre: slow bands of rose and green that slide as it turns
    irid = np.stack([.5 + .5 * np.cos(ph + a) for a in (4.1, 2.0, 0.0)], -1).astype(np.float32); body = np.array([.86, .90, .95], np.float32) * .82 + irid * .16
    wave = .5 + .5 * np.sin(7 * (x * np.cos(roll) + y * np.sin(roll)) + 3 * z + roll); body = body * (.95 + .05 * wave[..., None])
    c = body * ((.045 + 1.02 * key + .16 * fill + .10 * under) * light)[..., None]
    # what it reflects: a tall soft window up left, the film screen as a bar above, a rim
    Rx, Ry = 2 * z * x, 2 * z * y; front = sm((2 * z * z - 1) / .25); soft = box(Rx, Ry, -.50, .66, .15, .20, .16); hot = box(Rx, Ry, -.50, .66, .085, .13, .05); low = box(Rx, Ry, .62, -.52, .22, .07, .22)
    spec = ((soft * .55 + hot * .9 + low * .10) * front)[..., None] * np.array([1.0, .98, .96], np.float32) * light
    if screen: top = np.exp(-((r - .90) / .055) ** 2) * sm((y - .30) / .5) * sm((.72 - np.abs(x)) / .3); c = c + (top * .9 * screen + fr * np.clip(y + .3, 0, 1) * .5 * screen)[..., None] * np.array(scol, np.float32)      # the screen stands behind it: a bright line along the upper rim
    rim = (fr * (.35 + .65 * np.clip(y * .8 + .4, 0, 1)) * .55 * light)[..., None] * np.array([1.0, .95, .90], np.float32)
    if k > 0 and inside is not None:
        g = inside(x, y, r) * ((.30 + .70 * z ** .55) * (1 - .55 * fr))[..., None]                                             # darker to the edge, like thick glass
        g = g + body * (key * .10 * light + fr * .22 * light)[..., None]
        c = c * (1 - k) + g * k
    return c * (1 - .0 * k) + spec * (1 - .35 * k) + rim
def draw(o, cx, cy, R, reflect=0.0, floor_y=None, a=1.0, blur=0, **kw):
    """Put the pearl on the canvas; reflect: strength of its mirror image in the black floor at floor_y."""
    ss = 3 if R < 70 else 2 if R < 170 else 1
    def patch(flip):
        c0 = (2 * floor_y - cy) if flip else cy; p = 3 + int(R * .16 * flip); x0, x1 = max(0, int(cx - R - p)), min(W, int(cx + R + p + 1)); y0, y1 = max(0, int(c0 - R - p)), min(H, int(c0 + R + p + 1))
        if x1 <= x0 or y1 <= y0: return
        w, h = x1 - x0, y1 - y0; gx = ((np.arange(w * ss) + .5) / ss + x0 - cx) / R; gy = -((np.arange(h * ss) + .5) / ss + y0 - c0) / R * (-1 if flip else 1); X, Y = np.meshgrid(gx.astype(np.float32), gy.astype(np.float32)); r = np.sqrt(X * X + Y * Y)
        m = np.clip((1 - r) * R * ss + .5, 0, 1); q = np.minimum(1, .9995 / np.maximum(r, 1e-6)); c = shade(X * q, Y * q, **kw) * m[..., None]
        if ss > 1: c = cv2.resize(c, (w, h), interpolation=cv2.INTER_AREA); m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
        m = m[..., None] * a; c = c * a
        if flip:                                                                                                             # sharp where it touches the floor, softer and dimmer further down
            d = (np.arange(y0, y1) + .5 - floor_y); k = np.clip(d / (R * .55), 0, 1)[:, None, None].astype(np.float32); f = (np.clip(1 - d / (R * 1.35), 0, 1) ** 1.7 * reflect * (d > 0))[:, None, None].astype(np.float32); s = max(.8, R * .045)
            o[y0:y1, x0:x1] += (c * (1 - k) + cv2.GaussianBlur(c, (0, 0), s * .6, sigmaY=s * 1.5) * k) * f
        else:
            if blur: c, m = cv2.blur(c, (1, blur)), cv2.blur(m, (1, blur))[..., None]
            o[y0:y1, x0:x1] = o[y0:y1, x0:x1] * (1 - m) + c
    if reflect and floor_y is not None: patch(True)
    patch(False); return o
PAD = 320
def surround(im, soft=46):
    """The picture with a wide soft border: its own edge colours, out of focus, so a lens can look past the frame without seeing the scene mirrored."""
    h, w = im.shape[:2]; q = cv2.GaussianBlur(cv2.resize(im, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), 5); q = cv2.resize(q, (w, h), interpolation=cv2.INTER_CUBIC); pad = lambda x: cv2.copyMakeBorder(x, PAD, PAD, PAD, PAD, cv2.BORDER_REPLICATE)
    y, x = np.arange(h, dtype=np.float32), np.arange(w, dtype=np.float32); m = np.minimum.outer(np.minimum(y, h - 1 - y), np.minimum(x, w - 1 - x)); m = cv2.copyMakeBorder(sm(m / soft).astype(np.float32), PAD, PAD, PAD, PAD, cv2.BORDER_CONSTANT)[..., None]; return pad(im) * m + pad(np.clip(q, 0, None)) * (1 - m)
def bulge(im, cx, cy, E, flat=0.0, scale=1.0, soft=46, dark=200.0):
    """Sampler: the picture wrapped inside the ball. flat -> 1 unrolls it to a plain picture at that scale (source px per unit). dark: how far past its edges it can still be seen, in source px (0: a clean cut)."""
    h, w = im.shape[:2]; big = surround(im, soft) if soft else cv2.copyMakeBorder(im, PAD, PAD, PAD, PAD, cv2.BORDER_REPLICATE)
    def f(x, y, r):                                                                                                          # the middle stays true, only the rim bends
        q = (1 + .5 * r ** 7) / 1.5 * E * (1 - flat) + flat * scale; X, Y = (cx + x * q).astype(np.float32), (cy - y * q).astype(np.float32)
        o = cv2.remap(big, X + PAD, Y + PAD, cv2.INTER_CUBIC if scale < 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        d = np.maximum(np.maximum(-Y, Y - h + 1), np.maximum(-X, X - w + 1)); return o * np.where(d <= 0, 1, np.exp(-np.clip(d, 0, None) / (1 + dark)))[..., None].astype(np.float32)
    return f
