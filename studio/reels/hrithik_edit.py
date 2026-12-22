"""HADDIYAN: a Hrithik Roshan FORMA edit. X-ray opening, then colour floods, rubber type and strobe trails. 9:16, Hinglish voice, no music.

    python studio/reels/hrithik_edit.py studio/work/hrithik2                 # full render -> render/hrithik_haddiyan.mp4
    python studio/reels/hrithik_edit.py studio/work/hrithik2 --stills 1 5 12

Inputs in <work>: img/NN.png + NN_cut.png (lib/photoprep.py), src/NN.jpg, faces.json, voice/{narration.wav,words.json} (lib/hinglish.py).
"""
import argparse
import json
import math
import subprocess
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import cairo
import cv2
import numpy as np

import ajay_edit as base
from ajay_edit import FPS, H, LH, LW, M, W, clamp, eo, lerp, prog, smooth

LEAD, TAIL = 0.45, 3.6
hexc = base.hexc
COBALT, LIME, CORAL, PAPER, INK, PINK, SKY = map(hexc, ("2036FF", "D6FF3F", "FF4A2E", "F6F3EA", "0B0B14", "FF8FC7", "8FE3FF"))
BIG, TXT = "Unbounded Black", "Outfit SemiBold"
bgr = base.bgr
OUT = "hrithik_haddiyan.mp4"


def back(x):
    """Overshooting ease, so things land with a bounce."""
    x = clamp(x)
    return 1 + 2.4 * (x - 1) ** 3 + 1.4 * (x - 1) ** 2


class Reel(base.Reel):
    def __init__(self, work):
        super().__init__(work)
        for x in self.words:                                   # the parent class shifts by its own lead
            x["start"] += LEAD - base.LEAD
            x["end"] += LEAD - base.LEAD
        self.T = self.words[-1]["end"] + TAIL
        xx, yy = self.xx, self.yy
        self.soft = (1 - 0.30 * np.clip(((xx / W - 0.5) * 1.5) ** 2 + ((yy / H - 0.45) * 1.3) ** 2, 0, 1))[..., None]
        self.floor = (1 - 0.72 * np.clip((yy - 1330) / 300, 0, 1) ** 1.1)[..., None]
        self.melt = (1 - smooth(np.clip((yy - 1130) / 330, 0, 1)))[..., None]
        P = lambda key, fw, x, y, word=None, at=None, wy=1200, front=1, col=PAPER, **k: (
            key, dict(fw=fw, x=x, y=y, word=word, at=at, wy=wy, front=front, col=col, **k))
        D = lambda key, h, bg, e1, e2, word=None, at=None, wy=330, col=PAPER, **k: (
            self.dance, dict(key=key, h=h, bg=bg, e=(e1, e2), word=word, at=at, wy=wy, col=col, **k))
        S = [
            (-LEAD, self.xray, dict(key="02", word="DANCE", at=2.02, strike=2.28)),
            (3.28, self.spine, {}),
            (4.95, self.quiet, {}),
            (6.83, *P("13", 520, 540, 620, "2000", 7.62, 1210, col=LIME, flash=1)),
            (8.90, *P("14", 480, 540, 510, "EK FILM", 8.95, 1210, col=PAPER, label="Kaho Naa... Pyaar Hai")),
            (10.20, *P("11", 560, 540, 650, "RAATON RAAT", 10.41, 1230, col=SKY)),
            (11.28, self.fans, {}),
            (12.62, *D("07", 1080, LIME, COBALT, CORAL)),
            (13.15, *D("09", 1090, CORAL, LIME, PAPER, "NAACHA", 13.15, col=LIME, go=1)),
            (13.52, *D("04", 1110, PAPER, CORAL, COBALT, "NAACHA", 0, col=COBALT, go=-1)),
            (13.86, *D("05", 1110, COBALT, PINK, LIME, "NAACHA", 0, col=PAPER, go=1)),
            (14.20, *D("03", 1110, PINK, COBALT, PAPER, "NAACHA", 0, col=INK, go=-1)),
            (14.68, *D("02", 1130, COBALT, CORAL, LIME, "HADDIYAN", 14.70, wy=340, col=LIME, go=1, bend=2.4)),
            (15.44, *D("06", 900, LIME, CORAL, COBALT, "NAHI!", 15.56, wy=350, col=COBALT, go=1, bend=2.0, yb=1330)),
            (16.28, *P("16", 390, 540, 600, "DHOOM", 16.30, 1200, col=CORAL)),
            (16.68, *P("17", 470, 540, 610, "CHOR", 16.72, 1200, col=LIME)),
            (17.38, *P("18", 440, 540, 420, "KRRISH", 17.42, 1200, col=SKY, punch=17.42)),
            (18.94, *P("21", 390, 540, 660, "AKBAR", 19.40, 1215, col=PAPER, label="Jodhaa Akbar")),
            (19.86, *P("22", 270, 540, 500, "SHAHENSHAH", 19.88, 1210, col=LIME, punch=19.88)),
            (20.90, *P("23", 230, 560, 560, "WAR", 21.08, 1190, col=CORAL)),
            (22.28, *P("25", 330, 540, 600, "ENTRY", 23.05, 1200, col=LIME, punch=23.05, slow=1)),
            (24.42, *P("28", 270, 540, 560, "SUIT", 24.45, 1200, col=PAPER)),
            (25.33, *P("27", 330, 540, 600, "SUIT", 25.90, 1200, col=LIME)),
            (26.17, *P("29", 330, 540, 560, "KISMAT", 26.30, 1210, col=PAPER)),
            (26.67, *P("30", 260, 540, 520, "KHUL GAYI", 26.68, 1210, col=LIME)),
            (27.46, self.xray, dict(key="05", word="NAHI", at=28.40, crack=28.75)),
            (29.42, *P("10", 108, 540, 520, "DUNIYA", 29.95, 1210, col=LIME)),
            (30.70, self.chorus, {}),
            (32.35, self.finale, {})]
        self.shots = [(a + LEAD, f, o) for a, f, o in S]
        self.chunks = self.make_chunks()

    # ---------------------------------------------------------------- sources
    @lru_cache(None)
    def raw(self, k):
        im = cv2.imread(str(self.w / f"img/{k}.png"))
        al = cv2.imread(str(self.w / f"img/{k}_cut.png"), cv2.IMREAD_UNCHANGED)[..., 3]
        r = im.shape[1] / self.srcw[k]
        m = round(im.shape[1] * {"18": 0.033, "22": 0.012}.get(k, 0.004))
        my = round(im.shape[0] * {"18": 0.045}.get(k, 0.004))
        im, al = im[my:-my, m:-m], al[my:-my, m:-m]
        x = im.astype(np.float32) / 255
        g = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)[..., None]
        x = np.clip(lerp(g, x, 1.06), 0, 1)                    # brighter, punchier grade than the noir reel
        x = lerp(x, smooth(x), 0.35)
        fx, fy, fw = self.faces[k]
        return (np.clip(x, 0, 1) * 255).astype(np.uint8), al, (fx * r - m, fy * r - my, fw * r)

    @lru_cache(None)
    def figure(self, k, h):
        """Whole-body cut-out, premultiplied, h px tall, with see-through shirts filled back in."""
        im, al, _ = self.raw(k)
        a = al.copy()
        solid = (a > 60).astype(np.uint8)
        n = max(9, im.shape[1] // 90) | 1
        solid = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)))
        cs, hi = cv2.findContours(solid, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        lim = 0.012 * a.size if k == "05" else 0.0006 * a.size
        inner = np.zeros_like(a)
        for c, q in zip(cs, hi[0]):
            if q[3] >= 0 and cv2.contourArea(c) < lim:
                cv2.drawContours(inner, [c], -1, 255, -1)
        core = cv2.erode(((solid > 0) | (inner > 0)).astype(np.uint8) * 255, np.ones((7, 7), np.uint8))
        a = np.maximum(a, cv2.GaussianBlur(core, (0, 0), 1.5))
        nb, lab, st, _ = cv2.connectedComponentsWithStats((a > 100).astype(np.uint8))
        keep = 1 + int(np.argmax(st[1:, 4]))
        x, y, w, hh = st[keep][:4]
        a = np.where(cv2.dilate((lab == keep).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0, a, 0)
        s = h / hh
        cr = np.dstack([im, a])[max(0, y - 4):y + hh + 4, max(0, x - 4):x + w + 4]
        cr = cv2.resize(cr, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC).astype(np.float32) / 255
        cr[..., :3] *= cr[..., 3:]
        return cr

    def put(self, fr, g, cx, yb, z=1.0, rot=0.0, tint=None, a=1.0, flip=False):
        """Composite a premultiplied cut-out with its feet at (cx, yb); tint turns it into a flat silhouette."""
        h, w = g.shape[:2]
        A = cv2.getRotationMatrix2D((w / 2, h), rot, z)
        if flip:
            A = A @ np.float32([[-1, 0, w], [0, 1, 0], [0, 0, 1]])
        A[:, 2] += (cx - w / 2, yb - h)
        o = cv2.warpAffine(g if tint is None else g[..., 3], A, (W, H), flags=cv2.INTER_LINEAR)
        if tint is not None:
            m = o[..., None] * a
            return fr * (1 - m) + bgr(tint) * m
        return fr * (1 - o[..., 3:] * a) + o[..., :3] * a

    # ---------------------------------------------------------------- rubber type
    @lru_cache(24)
    def bigword(self, t, col, wmax=960, hmax=400):
        _, c = self.ctx()
        e = self.width(c, t, 300, BIG)
        sx = wmax / e.width
        sy = min(hmax / e.height, sx * 2.1)
        sx = min(sx, sy * 1.15)
        px, py = 60, 90
        w, h = math.ceil(e.width * sx) + 2 * px, math.ceil(e.height * sy) + 2 * py
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.select_font_face(BIG)
        c.set_font_size(300)
        c.translate(px, py)
        c.scale(sx, sy)
        c.move_to(-e.x_bearing, -e.y_bearing)
        c.set_source_rgb(*col)
        c.show_text(t)
        s.flush()
        return np.ndarray((h, s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :w].astype(np.float32).copy() / 255

    def word(self, t, col, k, y, bend=1.0, hmax=400):
        """The word pops in and wobbles as if it had no bones, then settles into a slow sway."""
        g = self.bigword(t, col, hmax=hmax)
        h, w = g.shape[:2]
        amp = bend * (10 + 34 * math.exp(-3.2 * k))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        ph = k * 9.5
        mx = xx + 0.55 * amp * np.sin(yy / h * 5.2 + ph)
        my = yy + amp * np.sin(xx / w * 6.6 - ph)
        g = cv2.remap(g, mx, my, cv2.INTER_LINEAR)
        z = 0.55 + 0.45 * back(prog(k, 0, 0.30))
        A = np.float32([[z, 0, W / 2 - z * w / 2], [0, z, y - z * h / 2]])
        return cv2.warpAffine(g, A, (W, H), flags=cv2.INTER_LINEAR) * min(1, k / 0.05)

    def lay(self, fr, g, shadow=True):
        if shadow:
            sh = cv2.resize(cv2.GaussianBlur(cv2.resize(g[..., 3], (W // 4, H // 4)), (0, 0), 6), (W, H))[..., None]
            fr = fr * (1 - 0.45 * sh)
        return fr * (1 - g[..., 3:]) + g[..., :3]

    def label(self, fr, t, k):
        if k < 0:
            return fr
        s, c = self.ctx()
        p = back(prog(k, 0, 0.35))
        e = self.width(c, t, 50, TXT)
        w = e.x_advance + 60
        c.translate(80, 955)
        c.scale(max(p, 0.01), 1)
        c.set_source_rgb(*LIME)
        base_r = 42
        c.arc(base_r, 0, base_r, math.pi / 2, 3 * math.pi / 2)
        c.arc(w - base_r, 0, base_r, -math.pi / 2, math.pi / 2)
        c.fill()
        c.set_source_rgb(*INK)
        c.move_to(30, 17)
        c.show_text(t)
        return self.over(fr, s)

    # ---------------------------------------------------------------- shots
    def photo(self, key, k, t, o, start):
        b, _ = self.layers(key, o["fw"], o["x"], o["y"])
        z = 1.0 + (0.016 if o.get("slow") else 0.03) * k + 0.09 * (1 - eo(prog(k, 0, 0.32)))
        if o.get("punch") is not None:
            q = t - (o["punch"] + LEAD)
            z += 0.07 * math.exp(-6 * q) if q >= 0 else 0
        d = 1 if int(key) % 2 else -1
        fr = self.warp(b, z, d * (12 - 12 * k) + d * 420 * (1 - eo(prog(k, 0, 0.22))) * (0 if o.get("flash") else 1))
        ft = {LIME: COBALT, SKY: COBALT, PAPER: CORAL, CORAL: INK}[o["col"]]
        fr = lerp(bgr(ft), fr * self.soft, self.melt)          # the photo melts into flat colour, no black footer
        if o.get("flash"):                                     # the X-ray world cracks open into colour
            fr = lerp(bgr(PAPER) * np.ones_like(fr), fr, eo(prog(k, 0, 0.6)))
        if o.get("label"):
            fr = self.label(fr, o["label"], k - 0.15)
        q = t - (o["at"] + LEAD) if o["at"] is not None else -1
        return self.lay(fr, self.word(o["word"], o["col"], q, o["wy"])) if q > 0 else fr

    def rings(self, fr, col, k, cy=880):
        d = np.hypot(self.xx - W / 2, self.yy - cy)
        w = 0.5 + 0.5 * np.sin(d / 46 - k * 10)
        return lerp(fr, bgr(col), (np.clip((w - 0.62) * 9, 0, 1) * 0.13)[..., None])

    def dance(self, k, t, o):
        """Flat colour, the word, a strobe trail of silhouettes, then him."""
        fr = np.ones((H, W, 3), np.float32) * bgr(o["bg"])
        fr = self.rings(fr, o["e"][0], k)
        g = self.figure(o["key"], o["h"])
        yb, go = o.get("yb", 1450), o.get("go", 1)
        if o.get("word"):
            q = t - (o["at"] + LEAD) if o["at"] else 0.35 + k
            if q > 0:
                fr = self.lay(fr, self.word(o["word"], o["col"], q, o["wy"], o.get("bend", 1.0)), False)
        fit = min(1.0, 1000 / g.shape[1])
        beat = 0.06 * math.exp(-7 * k)
        p = eo(prog(k, 0, 0.45))
        for i in range(5, 0, -1):                              # trail: opens on the hit, keeps breathing after
            off = go * i * (22 + 62 * p + 8 * math.sin(k * 6 + i))
            fr = self.put(fr, g, W / 2 - off, yb, fit * (1 + beat), -go * i * 2.6 * p, o["e"][i % 2], 0.95 - 0.15 * i)
        x = W / 2 + go * 46 * p + go * -300 * (1 - eo(prog(k, 0, 0.16)))
        return self.put(fr, g, x, yb, fit * (1 + beat + 0.02 * k), go * 1.2 * math.sin(k * 5))

    def vertebrae(self, c, x0, y0, y1, bend, k, col, a=1.0, n=13, s=1.0):
        """A drawn spine (graphic, not a scan): bend 1 is the crooked curve, 0 is straight."""
        px = None
        for i in range(n):
            u = i / (n - 1)
            f = lambda v: x0 + bend * s * (92 * math.sin(v * 2 * math.pi * 0.93 + 0.2) + 6 * math.sin(k * 3 + v * 4))
            x, y = f(u), lerp(y0, y1, u)
            an = -math.atan2(f(u + 0.02) - f(u - 0.02), (y1 - y0) * 0.04)
            p = back(prog(k, 0.03 * i, 0.25))
            if p <= 0.02:
                continue
            c.save()
            c.translate(x, y)
            c.rotate(an)
            w = lerp(84, 138, u) * s * p
            h = (y1 - y0) / n * 0.80
            c.set_source_rgba(*col, 0.92 * a)
            r = h * 0.36
            for cx, cy, st in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 1), (-w / 2 + r, -h / 2 + r, 2), (w / 2 - r, -h / 2 + r, 3)):
                c.arc(cx, cy, r, st * math.pi / 2, (st + 1) * math.pi / 2)
            c.close_path()
            c.fill()
            c.set_line_width(h * 0.26)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            for sd in (-1, 1):
                c.move_to(sd * w * 0.5, 0)
                c.line_to(sd * w * 0.98, h * 0.34)
                c.stroke()
            c.restore()

    def film(self, k):
        """Lightbox sheet for the X-ray scenes."""
        fl = 0.86 + 0.14 * min(1, k / 0.3) * (1 if (k > 0.34 or int(k * 30) % 3) else 0.6)
        fr = np.ones((H, W, 3), np.float32) * bgr(hexc("061326"))
        d = np.exp(-(((self.xx - W / 2) / 620) ** 2 + ((self.yy - 800) / 820) ** 2))[..., None]
        return (fr + d * bgr(hexc("0F4F86")) * 0.62) * fl

    def xray(self, k, t, o):
        fr = self.film(k)
        g = self.figure(o["key"], 1130)
        lum = cv2.cvtColor(np.clip(g[..., :3], 0, 1), cv2.COLOR_BGR2GRAY)
        edge = cv2.GaussianBlur(g[..., 3], (0, 0), 9)
        v = np.clip(g[..., 3] * (0.24 + 0.80 * (1 - lum) ** 1.5) * 0.85 + (g[..., 3] - edge) * 0.8, 0, 1)
        x = np.dstack([v[..., None] * bgr(hexc("BFE9FF")), v * 0.94])
        fit = min(1.0, 980 / g.shape[1])
        fr = self.put(fr, x, W / 2, 1430, fit * (1 + 0.018 * k))
        y = 170 + 1300 * ((k * 0.42) % 1)                       # scanner bar
        fr = fr + (np.exp(-((self.yy - y) / 26) ** 2) * 0.32)[..., None] * bgr(SKY)
        s, c = self.ctx()
        c.set_source_rgba(*SKY, 0.8)
        c.set_line_width(4)
        for a, b, dx, dy in ((70, 150, 1, 1), (W - 70, 150, -1, 1), (70, 1450, 1, -1), (W - 70, 1450, -1, -1)):
            c.move_to(a + 70 * dx, b)
            c.line_to(a, b)
            c.line_to(a, b + 70 * dy)
            c.stroke()
        fr = self.over(fr, s)
        q = t - (o["at"] + LEAD)
        if q > 0:
            fr = self.lay(fr, self.word(o["word"], PAPER, q, 1215, 0.35, 300))
        st = o.get("strike")
        if st is not None and t > st + LEAD:
            u = eo(prog(t, st + LEAD, 0.22))
            s, c = self.ctx()
            c.set_source_rgb(*CORAL)
            c.set_line_width(46)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.move_to(90, 1262)
            c.line_to(lerp(90, 990, u), lerp(1262, 1168, u))
            c.stroke()
            fr = self.over(fr, s)
        cr = o.get("crack")
        if cr is not None and t > cr + LEAD:                   # second time round the film cracks, colour behind it
            q = t - cr - LEAD
            s, c = self.ctx()
            r = np.random.default_rng(3)
            c.set_source_rgb(*LIME)
            for an in np.linspace(0, 2 * math.pi, 15)[:-1]:
                an += r.uniform(-0.15, 0.15)
                L = 1500 * eo(prog(q, 0, 0.7)) * r.uniform(0.7, 1)
                n = 7
                pts = [(540 + L * i / n * math.cos(an) + (r.uniform(-34, 34) if i else 0), 760 + L * i / n * math.sin(an) + (r.uniform(-34, 34) if i else 0)) for i in range(n + 1)]
                c.set_line_cap(cairo.LINE_CAP_ROUND)
                for j in range(n):                             # each crack thins out towards its tip
                    c.set_line_width(13 * (1 - j / n) + 2)
                    c.move_to(*pts[j])
                    c.line_to(*pts[j + 1])
                    c.stroke()
            b = 34 * eo(prog(q, 0, 0.2)) + 1500 * smooth(prog(q, 0.36, 0.30)) ** 2
            c.arc(540, 760, b, 0, 7)
            c.fill()
            fr = self.over(fr, s)
        return fr

    def spine(self, k, t, o):
        fr = self.film(k + 1)
        s, c = self.ctx()
        self.vertebrae(c, 540, 190, 1010, smooth(prog(k, 0.30, 0.55)), k, hexc("CFEFFF"), s=1.25)
        gl = np.ndarray((H, W, 4), np.uint8, s.get_data()).astype(np.float32)[..., :3] / 255
        gl = cv2.resize(cv2.GaussianBlur(cv2.resize(gl, (W // 6, H // 6)), (0, 0), 7), (W, H))
        fr = self.over(fr + gl * 0.45, s)
        q = t - (4.17 + LEAD)
        return self.lay(fr, self.word("TEDHI", CORAL, q, 1225, 1.5, 330)) if q > 0 else fr

    def quiet(self, k, t, o):
        """A silent portrait: the voice line jitters, breaks up and goes flat."""
        b, _ = self.layers("12", 520, 540, 600)
        fr = self.warp(b, 1.0 + 0.02 * k)
        g = fr.mean(axis=2, keepdims=True)
        fr = lerp(fr, g * bgr((0.72, 0.92, 1.18)), 0.88) * self.soft * self.floor * 0.86
        s, c = self.ctx()
        amp = 1 - smooth(prog(k, 0.35, 0.85))
        r = np.random.default_rng(8)
        h = r.uniform(0.25, 1, 45)
        for i in range(45):
            env = math.exp(-((i - 22) / 13) ** 2)
            on = 1 if (i * 7 + int(k * 14)) % 5 else 0.12
            v = 5 + 150 * env * h[i] * amp * on * abs(math.sin(k * 17 + i * 0.9))
            c.set_source_rgba(*(CORAL if amp > 0.03 else PAPER), 1)
            c.set_line_width(11)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            x = 100 + i * 20
            c.move_to(x, 1215 - v)
            c.line_to(x, 1215 + v)
            c.stroke()
        return self.over(fr, s)

    def fans(self, k, t, o):
        """One face becomes a stadium of posters."""
        b, _ = self.layers("15", 600, 540, 760)
        n = 1 if k < 0.14 else 2 if k < 0.34 else 4 if k < 0.62 else 7
        cw, ch = W // n + 1, round(W / n * 1.0)
        im = self.warp(b, 1.0, 0)[230:1310]
        tile = cv2.resize(im, (cw, ch), interpolation=cv2.INTER_AREA)
        fr = np.zeros((H, W, 3), np.float32)
        cols = (CORAL, COBALT, LIME, PINK, SKY)
        gr = tile.mean(axis=2, keepdims=True)
        for r in range(H // ch + 2):
            for q in range(n):
                y, x = r * ch - (0 if n == 1 else 60), q * (W // n)
                if n == 1:
                    tl = tile
                else:
                    cc = bgr(cols[(q * 2 + r * 3) % 5])
                    tl = lerp(bgr(INK), cc, np.clip(gr * 1.55, 0, 1)) if (q + r) % 3 else tile
                y0, y1, x1 = max(0, y), min(H, y + ch), min(W, x + cw)
                if y1 > y0:
                    fr[y0:y1, x:x1] = tl[y0 - y:y1 - y, :x1 - x]
        fr = fr * self.floor
        q = t - (11.95 + LEAD)
        return self.lay(fr, self.word("FAN", PAPER, q, 760, 1.4, 520)) if q > 0 else fr

    def chorus(self, k, t, o):
        """Everyone copies the step: rows of silhouettes land in sync behind him."""
        fr = np.ones((H, W, 3), np.float32) * bgr(CORAL)
        fr = self.rings(fr, INK, k)
        key = "03" if k < 0.58 else "05" if k < 0.86 else "02"
        kk = k if k < 0.58 else k - 0.58 if k < 0.86 else k - 0.86
        cols = (COBALT, INK, LIME, PINK, SKY, PAPER)
        g = self.figure(key, 560)
        w = "STEPS" if k < 0.58 else "COPY"
        hop = 26 * abs(math.sin(kk * 9))
        for row, (yb, n, z) in enumerate(((760, 5, 0.62), (1010, 4, 0.86))):
            for i in range(n):
                p = back(prog(k, 0.03 * i + 0.10 * row, 0.22))
                if p > 0.02:
                    fr = self.put(fr, g, W * (i + 0.5) / n, yb - hop * z, z * p, 0, cols[(i + row * 2) % 6])
        fr = self.lay(fr, self.word(w, PAPER, max(0.03, k - (0.24 if w == "STEPS" else 0.60)), 300, 1.2, 300), False) if k > 0.26 else fr
        return self.put(fr, self.figure(key, 1010), W / 2, 1460 - hop * 0.5, min(1, 960 / self.figure(key, 1010).shape[1]) * (1 + 0.05 * math.exp(-7 * kk)))

    def finale(self, k, t, o):
        q0 = 2.05
        b, _ = self.layers("01", 118, 540, 690)
        fr = self.warp(b, 1.0 + 0.025 * k + 0.12 * math.exp(-5 * k))
        fr = lerp(bgr(COBALT), fr, self.melt)
        fr = self.lay(fr, self.word("HRITHIK", LIME, k + 0.02, 1235, 1.3))
        if k > q0:                                             # a cobalt circle swallows the frame, logo on top
            R_ = 1300 * smooth(prog(k, q0, 0.40))
            m = np.clip(R_ - np.hypot(self.xx - 540, self.yy - 700), 0, 1)[..., None]
            fr = fr * (1 - m) + bgr(COBALT) * m
            q = k - q0 - 0.30
            if q > 0:
                s, c = self.ctx()
                self.mark(c, 540 - 84, 600, 222, q)
                fr = self.over(fr, s)
                fr = self.lay(fr, self.word("HRITHIK ROSHAN", PAPER, max(q - 0.1, 0.01), 1010, 0.5, 120), False)
                s, c = self.ctx()
                e = self.width(c, "a FORMA edit", 54, TXT)
                c.set_source_rgba(*LIME, eo(prog(q, 0.35, 0.4)))
                c.move_to(540 - e.width / 2 - e.x_bearing, 1160)
                c.show_text("a FORMA edit")
                fr = self.over(fr, s)
        return fr

    def mark(self, c, x, y, h, k):
        s = h / 463
        u = [back(prog(k, d, 0.35)) for d in (0, 0.08, 0.16)]
        c.save()
        c.translate(x, y)
        c.scale(s, s)
        c.set_source_rgb(*PAPER)
        c.rectangle(0, 463 - 463 * u[0], 109, 463 * u[0])
        c.rectangle(0, 0, 109 * (u[1] > 0) + 243 * u[1], 93)
        c.rectangle(0, 182, 109 * (u[2] > 0) + 197 * u[2], 93)
        c.fill()
        c.set_source_rgb(*LIME)
        c.arc(281, 414, max(0, 50 * back(prog(k, 0.32, 0.3))), 0, 7)
        c.fill()
        c.restore()

    # ---------------------------------------------------------------- captions
    def caption(self, fr, t):
        for i, ch in enumerate(self.chunks):
            end = min(self.chunks[i + 1][0]["start"] if i + 1 < len(self.chunks) else 1e9, ch[-1]["end"] + 0.5)
            if not ch[0]["start"] - 0.05 <= t < end - 0.05:
                continue
            s, c = self.ctx()
            tx = [w["word"].rstrip(".,") for w in ch]
            tx[0] = tx[0][:1].upper() + tx[0][1:]
            sz, gap = 74, 20
            ws = [self.width(c, x, sz, TXT).x_advance for x in tx]
            tot = sum(ws) + gap * (len(ws) - 1)
            f = min(1, 860 / tot)
            sz, gap, ws, tot = sz * f, gap * f, [v * f for v in ws], tot * f
            x, y, hh = 540 - tot / 2, 1560, 62
            c.set_source_rgba(*INK, 0.92)                      # pill keeps it readable on every colour
            c.arc(x + 8, y, hh, math.pi / 2, 3 * math.pi / 2)
            c.arc(x + tot - 8, y, hh, -math.pi / 2, math.pi / 2)
            c.fill()
            for a, w, v in zip(tx, ch, ws):
                p = prog(t, w["start"] - 0.05, 0.12)
                live = p > 0 and t < w["end"] + 0.08
                self.width(c, a, sz, TXT)
                c.set_source_rgba(*(LIME if live else PAPER), 0.30 + 0.70 * p)
                c.move_to(x, y + 25 * f - 7 * math.sin(math.pi * p))
                c.show_text(a)
                x += v + gap
            return self.over(fr, s)
        return fr

    def frame(self, t):
        i = max(n for n, s in enumerate(self.shots) if s[0] <= t + 1e-6)
        a, f, o = self.shots[i]
        k = t - a
        fr = self.photo(f, k, t, o, a) if isinstance(f, str) else f(k, t, o)
        q = t - (o["punch"] + LEAD) if o.get("punch") is not None else 9
        if 0 <= q < 0.16:
            n = round(12 * (1 - q / 0.16))
            if n:
                fr = np.dstack([np.roll(fr[..., 0], n, 1), fr[..., 1], np.roll(fr[..., 2], -n, 1)])
        fr = self.caption(fr, t)
        fr = fr + self.grain[int(t * 24) % 4] * 0.55
        if t > self.T - 0.3:
            fr = fr * clamp((self.T - t) / 0.3)
        return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)


def init(work):
    cv2.setNumThreads(1)
    base.R = Reel(work)                                        # seg() and still() in ajay_edit draw from here


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--stills", nargs="*", type=float)
    a = ap.parse_args()
    out = a.work / "render"
    out.mkdir(exist_ok=True)
    words = json.loads((a.work / "voice/words.json").read_text())
    N = round((words[-1]["end"] + LEAD + TAIL) * FPS)
    with Pool(4, init, (a.work,)) as pool:
        if a.stills is not None:
            pool.map(base.still, [(t, out / f"s_{t:05.2f}.png") for t in a.stills], chunksize=1)
            return
        cuts = list(range(0, N, 45)) + [N]
        segs = [(i, x, y, out / f"seg_{i:03d}.mp4") for i, (x, y) in enumerate(zip(cuts, cuts[1:])) if y > x]
        for n in pool.imap_unordered(base.seg, segs, chunksize=1):
            print("segment", n, "of", len(segs), flush=True)
    (out / "list.txt").write_text("".join(f"file '{s[3].name}'\n" for s in segs))
    d = int(LEAD * 1000)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", str(out / "list.txt"), "-i", str(a.work / "voice/narration.wav"),
                    "-filter_complex", f"[1:a]adelay={d}|{d},highpass=f=75,equalizer=f=3200:t=q:w=1.1:g=2,deesser=i=0.35,"
                    "acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,apad,loudnorm=I=-14:TP=-1.5:LRA=9,volume=1.4dB,"
                    "aresample=48000,aformat=channel_layouts=stereo[a]", "-map", "0:v", "-map", "[a]", "-t", f"{N / FPS:.3f}",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "14M", "-bufsize", "28M", "-profile:v", "high",
                    "-level", "4.2", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
                    str(out / OUT)], check=True)
    for s in segs:
        s[3].unlink()
    print("done", out / OUT)


if __name__ == "__main__":
    main()
