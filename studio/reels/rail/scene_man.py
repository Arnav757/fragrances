"""Vicky by the river, the train passing behind him out of focus: the hook, "humko shayari pasand hai", and the line about grief."""
from steel import *; from train import *
import beats as B, json
T0 = {}
def _t0(n):
    if n not in T0: T0[n] = json.loads((CL / n / "t.json").read_text())[0]
    return T0[n]
def frame(n, sec):
    """Film frame of shot n that was on screen at this second of its recording."""
    return max(0, int(round((sec - _t0(n)) * 24)))
@lru_cache(maxsize=8)
def _count(n): return len(list((CL / n).glob("u*.jpg")))
def man(n, i, ex, ey, x, y, s, wide=1320.0):
    """Shot n so that the point (ex, ey), given for a picture 1320 wide, lands on (x, y). Returns linear picture and cut-out."""
    i = int(np.clip(i, 0, _count(n) - 1)); im = clip(n, i); q = im.shape[1] / wide; a = alpha(n, i); g = place(im, ex * q, ey * q, s / q, x, y); m = place(a, ex * q, ey * q, s / q, x, y).astype(np.float32) / 255; return lin(g), m
def edge(m, r=9.0, dx=0.0, dy=-1.0):
    """Where light coming from behind catches the outline: the side of the cut-out facing (dx, dy)."""
    b = cv2.GaussianBlur(m, (0, 0), r); gx, gy = cv2.Sobel(b, cv2.CV_32F, 1, 0, ksize=3) / 8 * r * 2.5, cv2.Sobel(b, cv2.CV_32F, 0, 1, ksize=3) / 8 * r * 2.5; return np.clip(-(gx * dx + gy * dy), 0, 1) * m
def far_train(t, x, v, y, s, r, h, bright=1.0, on=None, warm=None):
    """The train far behind him, thrown out of focus. y: row of its deck, s: size, r: radius of the discs."""
    q = 2; xx = (x - W / 2) ; e, a, p = train(0, 0, t, on) if False else _span(x, s, on, t); o = np.zeros((h // q, W // q, 3), np.float32); hh = e.shape[0]; y0 = int((y - TH * s) / q); e2 = e * bright
    a0, a1 = max(0, y0), min(o.shape[0], y0 + hh); o[a0:a1] = e2[a0 - y0:a1 - y0]; sh = abs(v) / 30 * .5 / q
    if sh > 1.5: o = cv2.blur(o, (int(sh) | 1, 1))
    o = defocus(o, r / q); return cv2.resize(o, (W, h), interpolation=cv2.INTER_LINEAR)
def _span(x, s, on, t):
    """The visible stretch of the train at size s, drawn at half size."""
    from train import strip; E, A, P = strip(); w2, h2 = W // 2, int(TH * s / 2); k = s / 2; M = np.float32([[k, 0, x / 2], [0, k, 0]]); e = cv2.warpAffine(E, M, (w2, h2), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR); return e, None, None
def courier(o, t, words, y, x=None, px=46, col=(.80, .86, .84), a=.92, off=None, center=True, lead=.03):
    """A line of the script. words: [(second, word)]; each is there from the moment it is said."""
    f = font("CourierPrime-Regular.ttf", px); sp = f.getlength(" "); L = [f.getlength(w) for _, w in words]; wide = sum(L) + sp * (len(L) - 1); X = W / 2 - wide / 2 if x is None else x; q = 1.0 if off is None else 1 - float(sm((t - off) / .12))
    for (at, w), l in zip(words, L):
        u = float(np.clip((t - at + lead) / .05, 0, 1)) * q * a
        if u > .01: m, (ax, ay), _ = text(w, px); ink(o, cv2.GaussianBlur(m, (0, 0), 6), X - ax, y - ay, np.zeros(3, np.float32), u * .7); ink(o, m, X - ax, y - ay, np.float32(col), u)
        X += l + sp
    return o
def typed(o, t, s, at, y, off=None, cps=24, x=None, px=46, **k):
    """A line typed letter by letter, like on the page of a script."""
    n = int(np.clip((t - at) * cps, 0, len(s)))
    if n <= 0: return o
    f = font("CourierPrime-Regular.ttf", px); X = (W - f.getlength(s)) / 2 if x is None else x; q = k.pop("a", .92) * (1.0 if off is None else 1 - float(sm((t - off) / .12))); m, (ax, ay), _ = text(s[:n], px); ink(o, cv2.GaussianBlur(m, (0, 0), 6), X - ax, y - ay, np.zeros(3, np.float32), q * .7); return ink(o, m, X - ax, y - ay, np.float32(k.get("col", (.80, .86, .84))), q)
YH = 1290                                                                                                               # the waterline in his close shots
def _n(n): return len(list((CL / n).glob("u*.jpg")))
def face(n, x, ex, ey, ox, oy, z, gain=2.6, cut=.0024):
    """A close shot of him by the fire, as light: his picture on a black river. (ex, ey) in a picture 1320 wide lands on (ox, oy); z: screen pixels per pixel of that picture."""
    im = slowmo(n, float(np.clip(x, 0, _n(n) - 1.001))); q = im.shape[1] / 1320; g = np.clip(lin(place(im, ex * q, ey * q, z / q, ox, oy)) - cut, 0, None) * gain; bot = 1 - sm((YY - (YH - 170)) / 165); x0, x1 = ox - ex * z, ox + (1320 - ex) * z; side = sm((XX - x0) / 60) * sm((x1 - XX) / 60); y0 = oy - ey * z; return (g * (bot * side * sm((YY - y0) / 90))[..., None])[:YH]
def cold(g, k):
    """The passing windows fall on him from above: the same picture seen by cold light."""
    l = lum(g); top = np.clip(1.25 - (YY[:YH] - 700) / 620, .12, 1.2); return g + (l * top * k)[..., None] * COLD * np.float32([1.10, 1.0, .82])
def _lead(t):
    """The recording starts too late for the seconds before he speaks: they run slowly, then catch up with his voice at 1.35 s."""
    e = B.rec("shayari", 1.35); s = (e - .1) / 1.25; u = (t - 1.15) / .2
    return B.rec("shayari", t) if t >= 1.35 else s * t if t < 1.15 else s * 1.15 + .2 * (s * u + (1 - s) * u * u / 2)
def hook(t, i):
    """S1, 0 to 3.6 s. The train is already passing when the reel begins."""
    x = 700 - 1450 * (t + 2.2); up = black(YH); fade = float(1 - sm((t - 2.75) / .8)); far = far_train(t, x, 1450, 748, 1.75, 36, YH, bright=.62 * fade); s = cv2.GaussianBlur(far.sum(0)[None], (0, 0), sigmaX=150, sigmaY=.1); up += s * np.exp(-((YY[:YH] - 520) / 260) ** 2)[..., None] * .00042 * (.7 + .6 * _haze()[:YH, :, None]); up += far
    w = float(lum(cv2.GaussianBlur(far[380:620].mean(0)[None], (0, 0), sigmaX=90, sigmaY=.1))[0, 430]); n = (_lead(t) - _t0("med1")) * 24; g = face("med1", n, 310, 322, 430, 905, 1.50 + .035 * t, gain=3.0); up += cold(g, 2.4 * w)
    o = np.vstack([up, river(up, YH, t, amp=.75)]); o = glow(o, 24, .10, .05); typed(o, t, "this train wasn't in the script.", .03, 318, off=B.CUT["rail"] - .05, cps=30, px=50); courier(o, t, B.WORDS["shayari"], 1392, off=B.CUT["rail"] - .05); return o
@lru_cache(maxsize=1)
def _haze(): return fbm(W, H, 380, 77, 5)
def dukh(t, i):
    """S6: no train any more. Only the fire, and the line that was the last thing he could say in one piece."""
    T = B.CUT["dukh"]; u = t - T; c = 16.32; fl = 1 + .10 * wob(t, 7.5, 3) + .06 * wob(t, 17, 6); dip = 1 - .85 * float(np.exp(-((t - c) / .07) ** 2)); z = 1.42 + .05 * u
    if t < c: g = face("med2", (B.rec("dukh", t) - _t0("med2")) * 24, 400, 283, 430, 850, z, gain=3.3, cut=.0032)
    else: g = face("down", (34.55 + (t - c) * .92 - _t0("down")) * 24, 372, 300, 430, 850, z, gain=3.3, cut=.0032)
    up = black(YH) + g * fl * dip * float(sm((u + .02) / .16)); up *= 1 - .75 * float(sm((t - 17.72) / .42)); o = np.vstack([up, river(up, YH, t, amp=.6)]); o = glow(o, 24, .10, .05); w = B.WORDS["dukh"]; courier(o, t, w[:4], 1384, off=17.9); courier(o, t, w[4:], 1450, off=17.9); return typed(o, t, "neither were the tears.", 16.62, 318, off=18.05, cps=26, px=50)
