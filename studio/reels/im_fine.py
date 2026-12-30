"""I'M FINE: Ranbir as Ved. The office you against the real you. 9:16, English voice, no music.

    python studio/reels/im_fine.py work/fine [--stills t t ...]
One feeling, not a life story. The picture lives in a small box on black until he gets out. No caption strip: words are staged in the frame.
Photos come from work/ranbir_mix/img (NN.png plus NN_cut.png).
"""
import json, subprocess, sys
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(1)
W, H, FPS = 1080, 1920, 30
WD = Path(sys.argv[1]); IMG = WD.parent / "ranbir_mix/img"; FD = Path.home() / ".local/share/fonts/fine"
LEAD, TAIL = 0.25, 3.6
WORDS = json.loads((WD / "voice/words.json").read_text())
T = [w["start"] + LEAD for w in WORDS]; TE = [w["end"] + LEAD for w in WORDS]
DUR = TE[-1] + TAIL; N = int(DUR * FPS)
F = {"sans": "inter-tight-normal", "serif": "instrument-serif-italic", "cond": "league-gothic-normal", "fat": "shrikhand-normal", "ink": "pinyon-script-normal", "brush": "yellowtail-normal"}
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (4, 2, 0)], np.float32) / 255      # BGR, like cv2
WHITE, ACID, RED, BLUE, AMBER, GREEN = map(rgb, ("f4f1ea", "e8f01c", "ff2412", "1f4dff", "ff9a1f", "36e070"))
ease = lambda x: (lambda y: y * y * (3 - 2 * y))(min(max(x, 0.0), 1.0))
out = lambda x: 1 - (1 - min(max(x, 0.0), 1.0)) ** 4
LUMA = np.array([.114, .587, .299], np.float32)


@lru_cache(maxsize=9)
def pic(k, depth):
    im = cv2.imread(str(IMG / f"{k}.png"))
    f = min(1, 2300 / max(im.shape[:2])) if k != "25" else 1
    if f < 1: im = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    if not depth: return im, None, None
    a = cv2.imread(str(IMG / f"{k}_cut.png"), -1)[..., 3]
    if f < 1: a = cv2.resize(a, im.shape[1::-1], interpolation=cv2.INTER_AREA)
    s = 480 / max(im.shape[:2]); sm = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    m = cv2.dilate((cv2.resize(a, sm.shape[1::-1]) > 12).astype(np.uint8), np.ones((9, 9)))
    fill = cv2.resize(cv2.GaussianBlur(cv2.inpaint(sm, m, 5, cv2.INPAINT_TELEA), (0, 0), 3), im.shape[1::-1], interpolation=cv2.INTER_CUBIC)
    hole = cv2.GaussianBlur(cv2.dilate(a, np.ones((9, 9))), (0, 0), 4)[..., None].astype(np.float32) / 255
    return im, a, np.clip(im * (1 - hole) + fill * hole, 0, 255).astype(np.uint8)


def curve(g, c=1.25, b=0.0): return np.clip((g - .5) * c + .5 + b, 0, 1)
def bw(x, c=1.2, gain=.62): return np.repeat(curve(x @ LUMA, c)[..., None] * gain, 3, 2)
def tint(x, col, c=1.3, b=.06):                                                   # black -> colour -> near white
    g = curve(x @ LUMA, c, b)[..., None]
    lo = np.clip(g / .62, 0, 1); hi = np.clip((g - .62) / .5, 0, 1)
    return col * lo * (1 - hi) + (col * .35 + .65) * hi
def film(x, c=1.12, sat=1.15, warm=.0):
    g = (x @ LUMA)[..., None]; y = curve(g + (x - g) * sat, c)
    return np.clip(y * np.array([1 - warm, 1, 1 + warm], np.float32), 0, 1)


def shake(t, a=1.0):
    return (a * (5 * np.sin(t * 2.1) + 3 * np.sin(t * 5.3 + 1)), a * (4 * np.sin(t * 1.7 + 2) + 3 * np.sin(t * 6.1)), a * .22 * np.sin(t * 1.3 + .5))


def view(k, w, h, cx, cy, z, t, depth=True, par=(0, 0), hand=1.0, fz=1.0, rot=0.0):
    """Cover a w x h window. cx, cy: what sits in the middle (0-1 of the photo). Returns full, alpha, clean background as floats."""
    im, a, bg = pic(k, depth); ih, iw = im.shape[:2]
    s = z * max(w / iw, h / ih); sx, sy, r = shake(t, hand); m = 14 * hand
    px = min(max(cx * iw, (w / 2 + m) / s), iw - (w / 2 + m) / s) if w + 2 * m < iw * s else iw / 2
    py = min(max(cy * ih, (h / 2 + m) / s), ih - (h / 2 + m) / s) if h + 2 * m < ih * s else ih / 2
    def warp(src, dx=0, dy=0, q=1.0, interp=cv2.INTER_LINEAR):
        M = cv2.getRotationMatrix2D((px, py), r + rot, s * q); M[0, 2] += w / 2 - px + sx + dx; M[1, 2] += h / 2 - py + sy + dy
        return cv2.warpAffine(src, M, (int(w), int(h)), flags=interp, borderMode=cv2.BORDER_REFLECT)
    q = cv2.INTER_AREA if s < .7 else cv2.INTER_CUBIC
    if not depth: return warp(im, interp=q).astype(np.float32) / 255, None, None
    fg = warp(im, *par, fz, q).astype(np.float32) / 255; al = warp(a, *par, fz).astype(np.float32)[..., None] / 255
    return fg, al, warp(bg, -par[0] * .4, -par[1] * .4, 1.02, q).astype(np.float32) / 255


@lru_cache(maxsize=160)
def mask(text, font, size, x, y, anchor="mm", track=0, w=W, h=H, stretch=1.0):
    f = ImageFont.truetype(str(FD / f"{F[font]}.ttf"), size); im = Image.new("L", (w, h)); d = ImageDraw.Draw(im)
    if track:
        tw = sum(f.getlength(c) + track for c in text) - track; cx = x - tw / 2 if anchor[0] == "m" else x - tw if anchor[0] == "r" else x
        for c in text: d.text((cx, y), c, 255, f, "l" + anchor[1]); cx += f.getlength(c) + track
    else: d.text((x, y), text, 255, f, anchor)
    m = np.asarray(im)
    if stretch != 1: M = np.float32([[1, 0, 0], [0, stretch, y - stretch * y]]); m = cv2.warpAffine(m, M, (w, h))
    return m


def put(c, m, col, a=1.0, glow=0.0):
    m = m.astype(np.float32)[..., None] / 255
    if glow: g = cv2.GaussianBlur(m, (0, 0), 16)[..., None]; c += g * col * glow
    c *= 1 - m * a; c += m * a * col; return c


def scale_m(m, z, cx=W / 2, cy=H / 2):
    M = cv2.getRotationMatrix2D((cx, cy), 0, z); return cv2.warpAffine(m, M, m.shape[1::-1], flags=cv2.INTER_LINEAR)


def box(cx, cy, w, h): w, h = int(w) // 2 * 2, int(h) // 2 * 2; x, y = int(cx - w / 2), int(cy - h / 2); return x, y, w, h
def blit(c, x, y, im): c[y:y + im.shape[0], x:x + im.shape[1]] = im
def split(im, d):
    d = int(d)
    if d: im = np.dstack([np.roll(im[..., 0], -d, 1), im[..., 1], np.roll(im[..., 2], d, 1)])
    return im
def bloom(im, k=.35, th=.62, s=18):
    sm = cv2.resize(np.maximum(im - th, 0), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    return im + cv2.resize(cv2.GaussianBlur(sm, (0, 0), s / 4), im.shape[1::-1]) * np.array([.6, .85, 1.5], np.float32) * k * 3
def zoomblur(im, k):
    h, w = im.shape[:2]; o = im.copy()
    for i in range(1, 7): M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, 1 + k * i / 6); o += cv2.warpAffine(im, M, (w, h), borderMode=cv2.BORDER_REFLECT)
    return o / 7


# ---------------------------------------------------------------- scenes
def morning(c, t):
    """Same shot, same words, three days. Only the colour changes."""
    i = 0 if t < T[2] - .1 else 1 if t < T[4] - .1 else 2; t0 = [0, T[2] - .1, T[4] - .1][i]; u = t - t0
    x, y, w, h = box(W / 2, 930, 860, 1075)
    fg, a, bg = view("21", w, h, .235, .30, 1.30 + .07 * out(u / .5) + .02 * u, t, par=(-10 + 14 * u, 0), hand=.8, fz=1.02)
    col = (ACID, BLUE, RED)[i]; g = tint(fg, col, 1.35, .10); b = bw(bg, 1.25, .5)
    im = b * (1 - a) + g * a
    if i == 2 and u > .34:                                                          # he slips for a moment
        for j, (r0, r1, d) in enumerate(((.10, .155, 46), (.155, .20, -70), (.20, .26, 30))):
            p, q = int(r0 * h), int(r1 * h); im[p:q] = np.roll(im[p:q], int(d * (1 if (int(t * 15) + j) % 2 else -.5)), 1)
    fl = max(0, 1 - u / .13); im = bloom(split(im, 14 * fl), .3) * (1 + 2.4 * fl) + fl * .25 * col
    blit(c, x, y, im)
    lab = ("mon", "tue", "wed")[i]; put(c, mask(lab, "sans", 30, x + 4, y - 30, "ls"), WHITE, .9); put(c, mask("9:00 am", "sans", 30, x + w - 4, y - 30, "rs"), WHITE, .9)
    k = i * 2; tc = rgb("0b0b0b") if i == 0 else WHITE
    if t > T[k]: put(c, mask("good", "sans", 74, 500, 1235, "rm", -3), tc)
    if t > T[k + 1]: put(c, mask("morning", "sans", 74, 522, 1235, "lm", -3), tc)


def lift(c, t):
    x, y, w, h = box(W / 2, 930, 860, 1075); u = t - T[6] + .1
    im, _, _ = view("05", w, h, .5, .42, 1.12 + .05 * u, t, depth=False, hand=.8)
    red = tint(im, RED, 1.4, .02)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); m = np.exp(-(((xx - w * .5) / (w * .30)) ** 4 + ((yy - h * .62) / (h * .55)) ** 4))[..., None]
    im = bw(im, 1.3, .55) * (1 - m) + red * m; fl = max(0, 1 - u / .1); blit(c, x, y, bloom(im, .3) * (1 + 1.6 * fl))
    for k, s, xx_ in ((6, "how", 330), (7, "are", 540), (8, "you?", 750)):
        if t > T[k]: put(c, mask(s, "sans", 74, xx_, 478, "mm", -3), WHITE)


def fine(c, t):
    """I'm fine: the lie is huge, and it stands behind him."""
    x, y, w, h = box(W / 2, 930, 1080, 900); u = t - T[9] + .22
    fg, a, bg = view("24", w, h, .53, .50, 1.0 + .035 * u, t, par=(0, 6), hand=.9)
    b = bw(bg, 1.2, .42); cv = np.zeros((H, W, 3), np.float32); blit(cv, x, y, b)
    e = out((t - T[9]) / .35)
    if t > T[9]: put(cv, mask("I'm", "serif", 176, 150, 740, "mm"), ACID, 1, .10)
    if t > T[11]: put(cv, mask("fine.", "serif", 176, 922, 800 - int(30 * (1 - out((t - T[11]) / .3))), "mm"), ACID, 1, .10)
    im = cv[y:y + h, x:x + w]; im = im * (1 - a) + tint(fg, AMBER, 1.35, .22) * a; blit(c, x, y, bloom(im, .28))


SPOTS = [(150, 210, 34), (820, 160, 44), (470, 120, 28), (930, 330, 30), (210, 400, 40), (640, 260, 54), (120, 1560, 44), (890, 1620, 34), (520, 1700, 60), (300, 1800, 30), (760, 1790, 40), (90, 1690, 28),
         (930, 1500, 40), (420, 1580, 32), (660, 1560, 28), (390, 300, 30), (960, 90, 26), (70, 90, 30), (620, 1850, 28), (980, 1860, 30), (90, 1010, 26), (995, 1010, 26), (90, 800, 24), (1000, 760, 24), (80, 1240, 28), (990, 1240, 26)]


def tellit(c, t):
    """The more he says it the smaller his room gets."""
    a0, a1 = T[12] - .12, T[21] - .28; p = ease((t - a0) / (a1 - a0)); bx, by, w, h = box(W / 2, 930, 860 - 210 * p, 1075 - 330 * p)
    if t < T[17] - .06:
        im, _, _ = view("20", w, h, .47, .47, 1.85 + .12 * p, t, depth=False, hand=.8); im = tint(im, AMBER, 1.35, .10) * .95
    else:
        im, _, _ = view("24", w, h, .54, .46, 1.18, t, depth=False, hand=.8); im = curve(np.repeat((im @ LUMA)[..., None], 3, 2) * 1.7, 1.25, .04); u = t - T[17]; n = 7; hh = h // n + 1
        for j in range(n):                                                         # slices that never quite line up
            d = (1 if j % 2 else -1) * (26 + 11 * ((j * 5) % 4)) * (1 - .75 * ease(u / 1.1)); im[j * hh:(j + 1) * hh] = np.roll(im[j * hh:(j + 1) * hh], int(d), 1)
    blit(c, bx, by, bloom(im, .25)); n = int(len(SPOTS) * ease((t - a0) / (a1 - a0 - .35)) + .999)
    for j, (sx, sy, sz) in enumerate(SPOTS[:n]): put(c, mask("i'm fine", "sans", sz, sx, sy, "mm", -1), ACID, .95 if j == n - 1 else .72)


def mirror(c, t):
    a0 = T[24] - .3
    if t < a0:
        put(c, mask("but some nights", "sans", 58, W // 2, 930, "mm", -2), WHITE, ease((t - T[21] + .1) / .25) * (1 - ease((t - a0 + .22) / .2))); return
    u = t - a0; x, y, w, h = box(W / 2, 930, 1080, 1010); q = T[28]
    fg, a, bg = view("21", w, h, .5, .44, 1.06 + .025 * u, t, par=(4 * u, 0), hand=1.0)
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]; man = np.clip((.60 - xx) / .08, 0, 1)
    fl = .88 + .12 * np.sin(t * 31) * (np.sin(t * 7) > .55)                         # a tired tube light
    cold = tint(bg, rgb("2f6fb8"), 1.25, -.05) * .55 * fl; heat = ease((t - q) / 1.6)
    him = tint(fg, rgb("4f9be0"), 1.25, .02) * .9 * (1 - heat) + film(fg, 1.25, 1.7, .10) * 1.18 * heat; back = bw(fg, 1.3, .34)
    cv = np.zeros((H, W, 3), np.float32); blit(cv, x, y, cold)
    for k, s, yy in ((24, "your", 560), (25, "mirror", 640), (26, "asks", 720), (27, "again.", 800)):
        if T[k] < t < q - .1: put(cv, mask(s, "sans", 74, 498, yy, "lm", -3), WHITE)
    for k, s, yy in ((28, "HOW", 610), (29, "ARE", 800), (30, "YOU?", 990)):
        if t > T[k]: put(cv, mask(s, "cond", 236, 640, yy, "mm"), RED, 1, .06)
    im = cv[y:y + h, x:x + w]; im = im * (1 - a) + (him * man + back * (1 - man)) * a
    e = ease(u / .3); blit(c, x, y, bloom(im, .25) * e)
    b = int(120 * ease((t - q - .8) / 1.0));                                       # the walls lean in before it breaks
    if b: c[y:y + b // 5] = 0; c[y + h - b:y + h] = 0


# burst: (start, photo, cx, cy, zoom, grade, depth)
def cuts():
    b, s, d, l = T[31], T[36], T[38], T[40]
    return [(b - .10, "33", .45, .50, 1.0, "warm"), (T[33], "08", .45, .38, 1.02, "green"), (T[34], "34", .55, .47, 1.0, "film"), (T[35] - .06, "03", .43, .45, 1.0, "blue"),
            (s - .04, "18", .47, .42, 1.14, "redgold"), (s + .26, "17", .52, .30, 1.8, "red"), (s + .42, "19", .45, .80, 1.7, "acid"), (s + .54, "18", .36, .30, 1.5, "bw"), (T[37] - .05, "23", .42, .40, 1.0, "film"),
            (d - .04, "16", .45, .38, 1.0, "gold"), (d + .28, "10", .32, .60, 1.05, "blue"), (d + .42, "13", .48, .45, 1.0, "red"), (d + .55, "16", .43, .30, 1.7, "film"), (T[39] - .06, "12", .5, .3, 1.0, "acid"),
            (l - .04, "14", .42, .42, 1.0, "film"), (l + .34 * (T[41] - l), "31", .5, .3, 1.35, "gold"), (l + .67 * (T[41] - l), "32", .6, .45, 1.1, "blue"), (T[41], "14", .33, .25, 1.45, "red"), (T[41] + .16, "33", .42, .42, 1.3, "acid"), (T[42], "14", .37, .33, 1.18, "film")]


def grade(im, g):
    if g == "film": return film(im, 1.15, 1.35, .06)
    if g == "warm": return film(im, 1.02, .75, .12) * .95
    if g == "bw": return bw(im, 1.5, 1.1)
    if g == "redgold": return tint(im, RED, 1.5, .05) * .55 + film(im, 1.2, 1.5, .1) * .55
    return tint(im, {"red": RED, "blue": BLUE, "gold": AMBER, "acid": ACID, "green": GREEN}[g], 1.45, .08)


def burst(c, t):
    cs = cuts(); i = max(j for j, q in enumerate(cs) if t >= q[0] - 1e-6); t0, k, cx, cy, z, g = cs[i]; u = t - t0; t1 = cs[i + 1][0] if i + 1 < len(cs) else T[43] - .1
    deep = k in ("14", "16", "33", "34", "08"); big = t1 - t0 > .3
    p = out(u / .45); fg, a, bg = view(k, W, H, cx, cy, z * (1.16 - .12 * p + .05 * u), t, depth=deep, par=(0, 8 * (1 - p)), hand=1.6, rot=(-1) ** i * 1.6 * (1 - p))
    word = [(35, None), (34, "boy"), (36, "sang"), (38, "danced"), (40, "laughed")]
    cv = np.zeros((H, W, 3), np.float32)
    if deep: cv[:] = (grade(bg, g) if g != "film" else bw(bg, 1.3, .55)); fgg = grade(fg, g) if g != "film" else film(fg, 1.08, 1.35, .05) * .95
    else: cv[:] = grade(fg, g)
    def pop(k0): return 1 + .5 * (1 - out((t - T[k0]) / .22))
    if T[31] <= t < T[35] - .06:
        pass
    if T[36] - .04 <= t < T[37] - .05: over = ("sang", "brush", 470, 1560, ACID, 36)
    elif T[38] - .04 <= t < T[39] - .06: over = ("danced", "fat", 252, 1590, {"red": WHITE, "film": ACID}.get(g, RED), 38)
    elif T[34] <= t < T[35] - .06: over = ("boy", "cond", 640, 1560, RED, 34)
    elif T[40] - .04 <= t < T[41]: over = ("LAUGHED", "cond", 350, 1590, ACID if g == "film" else RED, 40)
    elif T[41] <= t < T[42]: over = ("TOO", "cond", 540, 1590, WHITE, 41)
    else: over = None
    im = cv
    if deep: im = im * (1 - a) + fgg * a
    if over: s, f, sz, yy, col, k0 = over; im = put(im, scale_m(mask(s, f, sz, W // 2, yy, "mm"), pop(k0), W / 2, yy), col, 1, .05)
    if T[31] <= t < T[34]: im = put(im, mask("there" if t < T[32] else "was a", "sans", 150, W // 2, 1540, "mm", -6), WHITE)
    if t > T[42]: im = put(im, scale_m(mask("LOUD", "cond", 700, W // 2, 1600, "mm"), pop(42) + .05 * (t - T[42]), W / 2, 1600), ACID, 1, .05)
    fl = max(0, 1 - u / .1); f = int(round(u * FPS))
    if f == 0 and i % 5 == 2: im = 1 - im
    if big: im = zoomblur(im, .10 * (1 - p)) if p < .93 else im
    im = split(im, 26 * fl + (4 if t > T[42] else 0)); im = bloom(im, .3) * (1 + 1.5 * fl * (i % 2 == 0)); c[:] = im


def never(c, t):
    q = T[46] - .22
    if t < q:
        u = t - T[43] + .1; x, y, w, h = box(W / 2, 930, 1080, 400); im, _, _ = view("28", w, h, .5, .42, 1.05 + .05 * u, t, depth=False, hand=.7)
        im = np.clip(film(im * 1.7, 1.25, 1.4, .06) * 1.25, 0, 1.3); h2 = int(h * out(u / .3)) // 2 * 2; o = (h - h2) // 2; blit(c, x, y + o, bloom(im, .3)[o:o + h2] if h2 else im[:0])
        for k, s, xx in ((43, "he", 330), (44, "never", 515), (45, "left", 715)):
            if t > T[k]: put(c, mask(s, "sans", 74, xx, 1230, "mm", -3), WHITE)
        return
    u = t - q; kf = T[55]; p = ease((t - kf + .22) / .3); x, y, w, h = box(W / 2, 960, 1080 - 860 * p, 1500 - 1480 * p)
    if h > 60 and t < TE[56] + .25:
        fg, a, bg = view("22", w, h, .5, .62, 1.0 + .03 * u, t, par=(0, 8), hand=.9); im = bw(bg, 1.1, .5) * (1 - a) + film(fg, 1.12, 1.15, .05) * a
        cv = np.zeros((H, W, 3), np.float32); blit(cv, x, y, bloom(im, .3))
        if t < kf - .2:
            for k, s, yy in ((46, "he", 0), (47, "is", 0), (48, "just", 0), (49, "waiting", 1), (50, "for", 1), (51, "you", 1), (52, "to stop", 2), (54, "saying", 2)):
                if t > T[k]:
                    xs = {46: 250, 47: 374, 48: 470, 49: 250, 50: 616, 51: 762, 52: 250, 54: 560}[k]; put(cv, mask(s, "serif", 120, xs, 1390 + 112 * yy, "ls"), ACID if k == 51 else WHITE)
        c[:] = cv
    if t > T[55]: put(c, mask("i'm fine", "sans", 58, W // 2, 960, "mm", -2), ACID, 1 - ease((t - TE[56] - .28) / .2))
    k = out((t - TE[56] - .02) / .22)
    if k > 0 and t < TE[56] + .5: x0 = W // 2 - 125; c[962:968, x0:x0 + int(250 * k)] = RED


def run(c, t):
    r = T[58]
    if t < r - .03:
        if t > T[57]: put(c, mask("so", "sans", 74, W // 2, 960, "mm", -3), WHITE)
        return
    u = t - r + .03; e = out(u / .75); zz = 2.5 - 1.42 * e + .02 * u; w, h = W, H
    fg, a, bg = view("25", w, h, .435, .52, zz, t, par=(int(150 * (1 - e) - 16 * u), 0), hand=1.4, fz=1.0)
    k = 1 - e
    if k > .03: n = int(2 + 120 * k); bg = cv2.blur(bg, (n, 1))
    cv = film(bg, 1.18, 1.5, .07) * 1.06
    if t > r: put(cv, scale_m(mask("RUN", "cond", 860, W // 2, 440, "mm"), 1 + .6 * (1 - out(u / .3)) + .015 * u, W / 2, 440), RED)
    for j, col in enumerate((BLUE, ACID, RED)):                                     # three days of him trailing behind
        g = 1 - ease((u - .25 - .12 * j) / .75); d = (3 - j) * (70 + 150 * k)
        if g > .01: M = np.float32([[1, 0, d], [0, 1, (3 - j) * 10]]); al = cv2.warpAffine(a, M, (W, H))[..., None] * g * .85; cv = cv * (1 - al) + cv2.warpAffine(tint(fg, col, 1.35, .15), M, (W, H)) * al
    im = cv * (1 - a) + film(fg, 1.2, 1.4, .1) * a * 1.05; fl = max(0, 1 - u / .16); im = bloom(split(im, 20 * fl), .25) * (1 + 2.2 * fl)
    c[:] = im; q = DUR - 1.35
    if t > q:                                                                      # small, like a signature
        c *= 1 - ease((t - q) / .16); v = t - q - .16
        if v > 0:
            tr = int(46 - 30 * out(v / .6)); put(c, mask("FORMA", "sans", 92, W // 2 - 14, 950, "mm", tr), WHITE, ease(v / .25))
            d = out((v - .3) / .25)
            if d > 0:
                f = ImageFont.truetype(str(FD / f"{F['sans']}.ttf"), 92); tw = sum(f.getlength(x) + tr for x in "FORMA") - tr
                cv2.circle(c, (int(W / 2 - 14 + tw / 2 + 30), 972), int(11 * (d + .35 * np.sin(np.pi * d))), tuple(float(x) for x in rgb("ff4f2a")), -1, cv2.LINE_AA)


GR = None
def frame(i):
    global GR
    t = i / FPS; c = np.zeros((H, W, 3), np.float32)
    if t < T[6] - .1: morning(c, t)
    elif t < T[9] - .22: lift(c, t)
    elif t < T[12] - .12: fine(c, t)
    elif t < T[21] - .28: tellit(c, t)
    elif t < T[31] - .10: mirror(c, t)
    elif t < T[43] - .1: burst(c, t)
    elif t < T[57] - .05: never(c, t)
    else: run(c, t)
    if GR is None:
        r = np.random.default_rng(3); GR = [cv2.GaussianBlur(r.normal(0, 1, (H + 64, W + 64)).astype(np.float32), (0, 0), .8) for _ in range(3)]
    r = np.random.default_rng(i); g = GR[i % 3]; oy, ox = r.integers(0, 64, 2); lum = np.clip(c @ LUMA, 0, 1)
    c += (g[oy:oy + H, ox:ox + W] * (.012 + .115 * lum * (1 - .55 * lum)))[..., None]
    return (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8)


def seg(j):
    a, b = j; f = WD / f"render/s{a:05d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "fast", "-pix_fmt", "yuv420p", "-threads", "1", str(f)], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(frame(i).tobytes())
    p.stdin.close(); p.wait(); print("seg", a, flush=True); return f


if __name__ == "__main__":
    R = WD / "render"
    if "--stills" in sys.argv:
        def one(s): cv2.imwrite(str(R / f"st_{float(s):06.2f}.jpg"), frame(int(float(s) * FPS)))
        with Pool(4) as p: p.map(one, sys.argv[sys.argv.index("--stills") + 1:], chunksize=1)
        sys.exit()
    with Pool(4) as p: fs = p.map(seg, [(a, min(a + 30, N)) for a in range(0, N, 30)], chunksize=1)
    (R / "l.txt").write_text("".join(f"file '{f.name}'\n" for f in fs))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(R / "l.txt"), "-i", str(WD / "voice/final.wav"), "-filter_complex",
                    f"[1:a]adelay={int(LEAD * 1000)}:all=1,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=160,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,apad[a]",
                    "-map", "0:v", "-map", "[a]", "-t", f"{N / FPS:.3f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ac", "2", "-movflags", "+faststart", str(R / "im_fine.mp4")], check=True)
    [f.unlink() for f in fs]; print("done", N / FPS)
