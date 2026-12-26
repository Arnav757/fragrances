"""CHITTHI: an Irrfan Khan FORMA edit. A handwritten letter to him; every film is an enclosure. 9:16, Hinglish voice, no music.

    python studio/reels/irrfan_chitthi.py studio/work/irrfan                 # full render -> render/irrfan_chitthi.mp4
    python studio/reels/irrfan_chitthi.py studio/work/irrfan --stills 1 5 12

Inputs in <work>: img/NN.png + NN_cut.png (lib/photoprep.py), src/NN.jpg, faces.json, voice/{narration.wav,words.json} (lib/hinglish.py).
"""
import math
from functools import lru_cache

import cairo
import cv2
import numpy as np

import ajay_edit as base
import ranveer_zyada as rz
import srk_king as sk
from ajay_edit import H, W, clamp, eo, lerp, prog, smooth
from hrithik_edit import back

hexc, bgr = base.hexc, base.bgr
LEAD, TAIL = 0.45, 4.9
PAPER, INK, RED, WHITE, DESK, WAX, GOLD = map(hexc, ("F1E6CF", "1C2C74", "A92B22", "FFF8EA", "18233F", "9C1F1B", "C79A3E"))
HAND, SERIF = "La Belle Aurore", "Crimson Text SemiBold"


class Reel(sk.Reel):
    def __init__(self, work):
        base.Reel.__init__(self, work)
        for x in self.words:
            x["start"] += LEAD - base.LEAD
            x["end"] += LEAD - base.LEAD
        self.T = self.words[-1]["end"] + TAIL
        self.chunks = self.make_chunks()
        self.hx, self.hy = np.meshgrid(np.arange(0, W, 2, np.float32), np.arange(0, H, 2, np.float32))
        P, F = self.page, self.full
        S = [
            (-LEAD, self.opening, dict(fade=0)),
            (1.42, P, dict(prints=[("04", 760, 900, 300, 330, 540, 600, -2.5, 0)], w=[(1.66, 0.5, "Salaam Bombay!", 540, 1235, 150), (2.62, 0.7, "role: chitthi likhne wala", 540, 1420, 112)], pen=1)),
            (3.74, self.cut, dict(fade=0)),
            (6.24, self.tv, dict(key="06")),
            (7.90, F, dict(key="03", fw=560, y=640, dim=1, w=[(9.02, 0.8, "acting chhod doon?", 540, 1390, 150)])),
            (11.02, self.stamps, dict(key="07", fw=330, y=330, name="MAQBOOL", year="2004", at=11.5, w=[(11.55, 0.5, "Maqbool", 540, 1430, 250)])),
            (12.35, self.eyelines, dict()),
            (15.24, self.leap, dict(fade=0.1)),
            (17.40, F, dict(key="12", fw=250, y=500, w=())),
            (18.50, self.award, dict(key="13", fw=320, y=480)),
            (20.64, F, dict(key="15", fw=262, y=640, w=[(20.84, 0.6, "The Lunchbox", 540, 1420, 205)])),
            (21.82, F, dict(key="16", fw=300, y=640, w=[(22.04, 0.5, "Dear Ila,", 480, 1420, 230)])),
            (23.46, F, dict(key="17", fw=600, y=640)),
            (24.70, self.world, dict(key="18", fw=235, y=700)),
            (26.32, self.airmail, dict(key="24")),
            (27.68, F, dict(key="23", fw=520, y=640, slow=1, w=[(28.72, 1.0, "( khamoshi )", 540, 1400, 170)])),
            (30.24, F, dict(key="25", fw=430, y=620, w=[(30.52, 0.5, "kam shabd.", 540, 1420, 185)])),
            (31.88, F, dict(key="02", fw=1500, y=760, slow=1, eyes=1)),
            (34.15, self.laughs, dict(keys=(("29", 34.15), ("22", 34.38), ("31", 34.60), ("32", 34.82), ("36", 35.04)))),
            (35.40, F, dict(key="30", fw=480, y=680, fade=0, hit=1, w=[(35.44, 0.22, "Uff!", 540, 1400, 330)])),
            (36.30, P, dict(prints=[("34", 860, 760, 330, 330, 540, 500, 1.8, 0)], w=[(36.36, 0.8, "Bas, itna hi kehna tha.", 540, 1090, 128), (37.25, 0.45, "Aapke,", 330, 1270, 140), (37.66, 0.7, "hum sab.", 520, 1420, 170)], pen=1)),
            (38.62, self.replies, dict()),
            (41.30, self.finale, dict(fade=0.3))]
        self.shots = [(a + LEAD, f, o) for a, f, o in S]
        self.dark = False

    # ---------------------------------------------------------------- paper and light
    @lru_cache(None)
    def sheet(self, w=W, h=H, seed=1, col=PAPER, folds=True):
        r = np.random.default_rng(seed)
        big = cv2.resize(r.normal(0, 1, (h // 160 + 3, w // 160 + 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        fib = cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.1)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        v = 1 + 0.016 * big + 0.055 * fib + 0.007 * np.sin(yy * 1.05)
        if folds:
            for f in (0.335, 0.668):
                d = yy - h * f
                v += -0.10 * np.exp(-(d / 3.0) ** 2) + 0.05 * np.exp(-((d - 7) / 6) ** 2) - 0.035 * np.exp(-np.abs(d) / 60) * (d > 0)
        e = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        im = bgr(col)[None, None] * v[..., None]
        im *= 1 - (np.float32([0.26, 0.16, 0.09]) * np.exp(-e / 70)[..., None])      # foxed edges
        return np.clip(im, 0, 1).astype(np.float32)

    @lru_cache(None)
    def window(self):
        """Soft window panes and a leafy branch, oversize so they can drift."""
        w, h = W // 4 + 160, H // 4 + 160
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u, v = xx + 0.42 * yy, yy - 0.30 * xx
        a = np.clip((np.abs((u % 210) - 105) < 92).astype(np.float32) * (np.abs((v % 190) - 95) < 84), 0, 1)
        a *= (u > 120) * (u < 540)
        a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 5)
        L = np.zeros((h, w), np.float32)
        r = np.random.default_rng(8)
        for i in range(46):
            p = i / 46
            x, y = w * (0.98 - 0.75 * p) + r.normal(0, 26), h * (0.02 + 0.42 * p) + r.normal(0, 34)
            cv2.ellipse(L, (int(x), int(y)), (int(r.uniform(16, 30)), int(r.uniform(5, 9))), r.uniform(20, 160), 0, 360, 1, -1)
        return a, cv2.GaussianBlur(L, (0, 0), 3)

    def light(self, fr, t, k=1.0):
        a, L = self.window()
        s = (W // 4, H // 4)
        a = cv2.warpAffine(a, np.float32([[1, 0, -60 - 2.2 * t], [0, 1, -70]]), s, borderMode=cv2.BORDER_REPLICATE)
        L = cv2.warpAffine(L, np.float32([[1, 0.02 * math.sin(t * 1.3), -80 + 5 * math.sin(t * 0.9)], [0.015 * math.sin(t * 1.1), 1, -80 + 3 * math.sin(t * 1.7)]]), s)
        m = cv2.resize(a * (1 - 0.6 * L), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        lo, hi = np.float32([0.84, 0.78, 0.74]), np.float32([0.98, 1.06, 1.12])
        return fr * (1 - k + k * (lo * (1 - m) + hi * m))

    # ---------------------------------------------------------------- handwriting
    @lru_cache(None)
    def script(self, txt, size, col):
        _, c = self.ctx()
        e = self.width(c, txt, size, HAND)
        p = int(size * 0.4)
        w, h = math.ceil(max(e.width + e.x_bearing, e.x_advance)) + 2 * p, math.ceil(size * 1.75)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        self.width(c, txt, size, HAND)
        c.move_to(p, size * 1.12)
        c.text_path(txt)
        c.set_source_rgb(*col)
        c.set_line_width(size * 0.022)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke_preserve()
        c.fill()
        g = self.rgba(s)
        r = np.random.default_rng(len(txt))
        flow = cv2.resize(r.uniform(0.80, 1.0, (3, w // 26 + 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)[..., None]
        g = g * flow
        col_y = (g[..., 3] * np.arange(h)[:, None]).sum(0) / np.maximum(g[..., 3].sum(0), 1e-3)
        ok = g[..., 3].sum(0) > 1
        col_y = np.interp(np.arange(w), np.where(ok)[0], col_y[ok]) if ok.any() else np.full(w, h / 2)
        return g, cv2.GaussianBlur(col_y.astype(np.float32)[None], (0, 0), 6)[0]

    @lru_cache(None)
    def pen_g(self):
        """Fountain pen, tip at (40, 40), barrel running down-right."""
        n = 900
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        c = cairo.Context(s)
        c.translate(40, 40)
        c.rotate(math.radians(50))

        def grad(x0, a, b, m):
            g = cairo.LinearGradient(0, -m, 0, m)
            for p, q in ((0, a), (0.32, b), (0.5, a), (1, tuple(v * 0.35 for v in a))):
                g.add_color_stop_rgb(p, *q)
            c.set_source(g)
        grad(0, GOLD, hexc("FFE9AE"), 24)
        c.move_to(0, 0)
        c.curve_to(40, -8, 78, -26, 118, -21)
        c.line_to(118, 21)
        c.curve_to(78, 26, 40, 8, 0, 0)
        c.fill()
        c.set_source_rgb(0.15, 0.1, 0.05)
        c.set_line_width(2)
        c.move_to(4, 0)
        c.line_to(76, 0)
        c.stroke()
        c.arc(80, 0, 5, 0, 7)
        c.fill()
        grad(0, hexc("141B33"), hexc("5C6C9E"), 34)
        c.move_to(112, -23)
        c.curve_to(200, -30, 230, -34, 290, -36)
        c.line_to(1100, -40)
        c.line_to(1100, 40)
        c.line_to(290, 36)
        c.curve_to(230, 34, 200, 30, 112, 23)
        c.close_path()
        c.fill()
        grad(0, GOLD, hexc("FFE9AE"), 38)
        c.rectangle(290, -39, 20, 78)
        c.fill()
        g = self.rgba(s)
        sh = cv2.GaussianBlur(cv2.warpAffine(g[..., 3], np.float32([[1, 0, -16], [0, 1, 42]]), (n, n)), (0, 0), 14) * 0.38
        g[..., 3] = g[..., 3] + (1 - g[..., 3]) * sh
        return g

    def write(self, fr, w, t, col=INK, pen=False, rot=3.0, a=1.0):
        t0, dur, txt, x, y, size = w
        k = t - LEAD - t0
        if k <= 0:
            return fr
        _, c = self.ctx() if (txt, size) not in self.fit else (0, 0)
        if c:
            q = self.width(c, txt, size, HAND).x_advance
            self.fit[txt, size] = size * min(1, 930 / q)
        g, cy = self.script(txt, self.fit[txt, size], col)
        h, n = g.shape[:2]
        p = prog(k, 0, dur)
        e = lerp(20, n + 60, p)
        if p < 1:
            xs, ys = np.arange(n, dtype=np.float32)[None], np.arange(h, dtype=np.float32)[:, None]
            g = g * np.clip((e - xs - (h * 0.6 - ys) * -0.18) / 16, 0, 1)[..., None]
        fr = self.place(fr, g, x, y, 1.0, rot, a)
        if pen and p < 1:
            i = int(clamp(e, 0, n - 1))
            dx, dy = e - n / 2, cy[i] - h / 2 + 7 * math.sin(k * 46)
            r = math.radians(rot)
            tx, ty = x + dx * math.cos(r) + dy * math.sin(r), y - dx * math.sin(r) + dy * math.cos(r)
            fr = self.place(fr, self.pen_g(), tx + 410, ty + 410)
        return fr

    fit = {}

    def writes(self, fr, o, t, col=INK, pen=False):
        for w in o.get("w", ()):
            fr = self.write(fr, w, t, col, pen)
        return fr

    # ---------------------------------------------------------------- things in the envelope
    @staticmethod
    def shadow(g, dx=10, dy=22, bl=16, k=0.42, pad=60):
        g = cv2.copyMakeBorder(g, pad, pad, pad, pad, cv2.BORDER_CONSTANT)
        h, w = g.shape[:2]
        s = cv2.GaussianBlur(cv2.warpAffine(g[..., 3], np.float32([[1, 0, dx], [0, 1, dy]]), (w, h)), (0, 0), bl) * k
        g[..., 3] = g[..., 3] + (1 - g[..., 3]) * s
        return g

    @lru_cache(None)
    def print_g(self, key, w, h, fw, y, tape=True):
        """A photographic print with a white edge and a strip of tape."""
        b = max(12, w // 32)
        im = self.crop(key, w, h, fw, y)
        o = np.ones((h + 2 * b, w + 2 * b, 3), np.float32) * bgr(hexc("FBF6EA"))
        o[b:-b, b:-b] = np.clip(im * 0.97 + 0.02, 0, 1)
        g = self.shadow(np.dstack([o, np.ones(o.shape[:2], np.float32)]).astype(np.float32))
        if tape:
            tw, th = 210, 62
            r = np.random.default_rng(w)
            m = np.ones((th, tw), np.float32)
            for i, j in enumerate(r.integers(0, 7, th)):
                m[i, :j] = 0
                m[i, tw - r.integers(1, 7):] = 0
            T = np.dstack([np.full((th, tw, 3), 1, np.float32) * bgr(hexc("EBD9A6")) * (0.95 + 0.05 * np.sin(np.arange(tw) / 9.0))[None, :, None], m]).astype(np.float32)
            T[..., :3] *= m[..., None]
            T *= 0.74
            x, yy = g.shape[1] // 2 - tw // 2, 60 - th // 2
            z = g[yy:yy + th, x:x + tw]
            z[:] = z * (1 - T[..., 3:]) + T
        return g

    @lru_cache(None)
    def torn(self, key, h, fw, y, seed):
        """Full-width strip torn out of a photograph."""
        w = 1000
        im = self.crop(key, w, h, fw, y)
        r = np.random.default_rng(seed)

        def edge(a):
            n = cv2.resize(r.normal(0, 1, (1, 26)).astype(np.float32), (w, 1), interpolation=cv2.INTER_CUBIC)[0] * 7
            return n + cv2.GaussianBlur(r.normal(0, 1, (1, w)).astype(np.float32), (0, 0), 1.6)[0] * 5 + a
        yy = np.arange(h, dtype=np.float32)[:, None]
        t0, b0, t1, b1 = edge(20), h - edge(20), edge(9), h - edge(9)
        ph = np.clip(yy - t0 - 8, 0, 1) * np.clip(b0 - 8 - yy, 0, 1)
        pa = np.clip(yy - np.minimum(t0, t1), 0, 1) * np.clip(np.maximum(b0, b1) - yy, 0, 1)
        col = im * ph[..., None] + bgr(WHITE) * 0.98 * (1 - ph[..., None])
        return self.shadow(np.dstack([col * pa[..., None], pa]).astype(np.float32), 5, 14, 11)

    @lru_cache(None)
    def stamp_g(self, key, fw, y, w=640, h=800, tag="IRRFAN KHAN"):
        """Perforated postage stamp."""
        pad = 46
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*hexc("FBF5E6"))
        c.paint()
        c.set_operator(cairo.OPERATOR_CLEAR)
        n, m = round(w / 40), round(h / 40)
        for i in range(n + 1):
            for yy in (0, h):
                c.arc(i * w / n, yy, 11.5, 0, 7)
                c.fill()
        for i in range(m + 1):
            for xx in (0, w):
                c.arc(xx, i * h / m, 11.5, 0, 7)
                c.fill()
        c.set_operator(cairo.OPERATOR_OVER)
        c.set_source_rgb(*INK)
        self.width(c, tag, w * 0.062, SERIF)
        c.move_to(pad, h - 38)
        c.show_text(tag)
        if not tag:
            e = self.width(c, "FORMA", w * 0.062, SERIF)
            c.move_to(w - pad - e.x_advance, h - 38)
            c.show_text("FORMA")
        g = self.rgba(s)
        im = self.crop(key, w - 2 * pad, h - pad - 92, fw, y)
        g[pad:h - 92, pad:w - pad, :3] = im
        return self.shadow(g)

    @lru_cache(None)
    def postmark(self, top, mid, col=RED):
        n = 520
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n + 420, n)
        c = cairo.Context(s)
        c.set_source_rgb(*col)
        for r, w in ((226, 9), (150, 5)):
            c.set_line_width(w)
            c.arc(n / 2, n / 2, r, 0, 7)
            c.stroke()
        e = self.width(c, mid, 100, SERIF)
        c.move_to(n / 2 - e.x_advance / 2, n / 2 + 32)
        c.show_text(mid)
        self.width(c, "A", 50, SERIF)
        adv = [c.text_extents(x).x_advance + 5 for x in top]
        an = -math.pi / 2 - sum(adv) / 188 / 2
        for x, d in zip(top, adv):
            an += d / 188 / 2
            c.save()
            c.translate(n / 2 + 172 * math.cos(an), n / 2 + 172 * math.sin(an))
            c.rotate(an + math.pi / 2)
            c.move_to(-d / 2, 0)
            c.show_text(x)
            c.restore()
            an += d / 188 / 2
        c.set_line_width(8)
        for i in range(5):
            y = n / 2 - 120 + i * 60
            c.move_to(n / 2 + 232, y)
            for j in range(5):
                x = n / 2 + 232 + j * 84
                c.curve_to(x + 28, y - 22, x + 56, y + 22, x + 84, y)
        c.stroke()
        g = self.rgba(s)
        r = np.random.default_rng(4)
        wear = cv2.GaussianBlur(r.normal(0, 1, g.shape[:2]).astype(np.float32), (0, 0), 2.2) * 4
        return (g * np.clip(0.86 + 0.5 * wear, 0.12, 0.92)[..., None]).astype(np.float32)

    def thud(self, fr, g, k, x, y, rot, z=1.0):
        """Something stamped down hard at k = 0."""
        if k < 0:
            return fr
        p = prog(k, 0, 0.13)
        return self.place(fr, g, x, y, z * lerp(1.7, 1.0, p * p), rot, min(1, 0.2 + p))

    # ---------------------------------------------------------------- scenes
    def opening(self, k, t, o):
        """Lines of a letter; the first line is his eyes."""
        self.dark = False
        fr = self.light(self.sheet().copy(), t)
        p = eo(prog(k, 0, 0.6))
        fr = self.place(fr, self.torn("02", 560, 1010, 250, 2), 540 + 30 * (1 - p), 560, 1.0 + 0.015 * k, 2.2)
        fr = self.write(fr, (0.0 - 0.1, 0.85, "Irrfan Sahab,", 520, 1090, 235), t, pen=True)
        return fr

    def page(self, k, t, o):
        self.dark = False
        fr = self.light(self.sheet().copy(), t)
        for key, w, h, fw, y, cx, cy, rot, d in o["prints"]:
            p = eo(prog(k, d, 0.4))
            fr = self.place(fr, self.print_g(key, w, h, fw, y), cx, cy - 60 * (1 - p), 1.0 + 0.05 * (1 - p) + 0.006 * k, rot + 3 * (1 - p), min(1, p * 1.6))
        return self.writes(fr, o, t, pen=bool(o.get("pen")))

    def cut(self, k, t, o):
        """The role is struck out, then the page itself is cut."""
        self.dark = False
        n = t - LEAD
        a = self.sheet().copy()
        a = self.place(a, self.print_g("04", 760, 900, 300, 330), 540, 600, 1.014, -2.5)
        a = self.write(a, (1.66, 0.5, "Salaam Bombay!", 540, 1235, 150), t)
        a = self.write(a, (2.62, 0.7, "role: chitthi likhne wala", 540, 1420, 112), t)
        p = eo(prog(n, 4.10, 0.28))
        if p > 0:
            s, c = self.ctx()
            c.set_source_rgba(*RED, 0.9)
            c.set_line_width(13)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.move_to(110, 1432)
            for i in range(1, int(40 * p) + 1):
                q = i / 40
                c.line_to(110 + 860 * q, 1432 - 44 * q + 7 * math.sin(q * 19))
            c.stroke()
            a = self.over(a, s)
        q = prog(n, 5.03, 0.20)                                  # the blade crosses
        d = prog(n, 5.20, 0.42) ** 1.7                           # and the lower part drops
        if q <= 0:
            return self.light(a, t)
        ln = 1290 - 0.075 * (self.xx - 540)
        up = np.clip(ln - self.yy, 0, 1)[..., None]
        low = np.dstack([a * (1 - up), 1 - up]).astype(np.float32)
        out = np.ones((H, W, 3), np.float32) * bgr(DESK)
        self.dark = d > 0.25
        gap = 6 + 22 * prog(n, 5.2, 0.2)
        sh = np.exp(-np.clip(self.yy - ln, 0, None) / 40)[..., None] * 0.6
        out = out * (1 - sh)
        out = out * (1 - up) + a * up
        out = self.place(out, self.shadow(low, 0, 8, 14, 0.4), 540 + 60 * d, 960 + gap + 900 * d, 1.0, -9 * d)
        x = W * q
        m = (self.xx < x)[..., None]
        out = np.where(m, out, a)
        out = self.light(out, t)
        if q < 1:
            fl = np.exp(-(((self.xx - x) / 60) ** 2 + ((self.yy - ln) / 14) ** 2))[..., None]
            out = out + fl
        return out

    def tv(self, k, t, o):
        """A television, drawn in ink, switched on."""
        self.dark = False
        fr = self.sheet().copy()
        X, Y, w, h = 120, 330, 700, 620
        im = self.crop(o["key"], w, h, 330, 280)
        z = 1.02 + 0.02 * k
        im = cv2.warpAffine(im, np.float32([[z, 0, w / 2 * (1 - z)], [0, z, h / 2 * (1 - z)]]), (w, h))
        on = prog(k, 0.12, 0.25)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.random.default_rng(int(t * 30))
        g = im.mean(axis=2, keepdims=True)
        im = (g * np.float32([1.12, 1.05, 0.88]) * 1.15) * (0.86 + 0.14 * np.sin(yy * 1.6 + t * 40))[..., None]
        im = im + r.normal(0, 0.055, (h, w, 1)).astype(np.float32) + 0.10 * np.exp(-((yy - (t * 330) % (h + 200) + 100) / 45) ** 2)[..., None]
        im = im * np.clip(1.15 - ((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 1.2, 0, 1)[..., None]
        if on < 1:
            im = im * (np.abs(yy - h / 2) < h / 2 * max(0.01, on ** 2))[..., None] + (np.abs(yy - h / 2) < 4)[..., None] * (1 - on)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(1, 1, 1)
        self.rr(c, 0, 0, w, h, 90)
        c.fill()
        m = self.rgba(s)[..., 3:]
        fr[Y:Y + h, X:X + w] = fr[Y:Y + h, X:X + w] * (1 - m) + im * m
        s, c = self.ctx()
        c.set_source_rgba(*INK, 0.92)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        j = int(t * 7) % 3                                        # the drawing breathes, like boiled animation
        r = np.random.default_rng(j)
        for i, lw in enumerate((8, 4)):
            c.set_line_width(lw)
            q = r.uniform(-4, 4, 12)
            self.rr(c, 60 + q[0], 268 + q[1], 960 + q[2], 748 + q[3], 74)
            c.stroke()
            self.rr(c, X - 14 + q[4], Y - 14 + q[5], w + 28, h + 28, 98)
            c.stroke()
            c.arc(925 + q[6], 430 + q[7], 48, 0, 6.2)
            c.stroke()
            c.arc(925 + q[8], 580 + q[9], 48, 0, 6.2)
            c.stroke()
        for x, y, x2, y2 in ((925, 430, 950, 396), (925, 580, 900, 548), (500, 264, 290, 92), (560, 264, 800, 70), (220, 1020, 180, 1100), (860, 1020, 900, 1100)):
            c.move_to(x + r.uniform(-3, 3), y)
            c.line_to(x2 + r.uniform(-3, 3), y2)
        for i in range(6):
            c.move_to(872, 710 + i * 34)
            c.line_to(980 + r.uniform(-4, 4), 710 + i * 34)
        c.stroke()
        fr = self.light(self.over(fr, s), t)
        fr = self.write(fr, (6.30, 0.5, "das saal se zyada", 540, 1290, 190), t)
        s, c = self.ctx()                                        # years crossed off
        c.set_source_rgba(*INK, 0.9)
        c.set_line_width(8)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(10):
            if k > 0.5 + i * 0.07:
                g5, u = divmod(i, 5)
                x = 330 + g5 * 230 + u * 36
                if u < 4:
                    c.move_to(x, 1420)
                    c.line_to(x - 8, 1505)
                else:
                    c.move_to(x - 172, 1492)
                    c.line_to(x - 14, 1430)
        c.stroke()
        return self.over(fr, s)

    def full(self, k, t, o):
        """The photograph, whole, with ink on top."""
        self.dark = True
        im, _ = self.layers(o["key"], o["fw"], 540, o["y"])
        r = 0.010 if o.get("slow") else 0.018
        z = 1.0 + r * k + (0.10 * (1 - eo(prog(k, 0, 0.3))) if o.get("hit") else 0)
        fr = self.warp(im, z, cy=o["y"])
        if o.get("dim"):
            fr = np.clip(fr * 2.1, 0, 1) * (1 - 0.35 * smooth(prog(k, 0.9, 1.6)))
        v = np.clip((self.yy - 1050) / 620, 0, 1)[..., None]
        fr = fr * (1 - 0.66 * v) * np.float32([0.96, 1.0, 1.03])
        fr = self.light(np.ascontiguousarray(fr), t, 0.45)
        return self.writes(self.dust(fr, t), o, t, WHITE)

    def stamps(self, k, t, o):
        self.dark = False
        fr = self.light(self.sheet().copy(), t)
        p = eo(prog(k, 0, 0.35))
        fr = self.place(fr, self.stamp_g(o["key"], o["fw"], o["y"], 780, 980), 540, 640, 1.0 + 0.08 * (1 - p) + 0.01 * k, -2 + 4 * (1 - p), min(1, 2 * p))
        fr = self.thud(fr, self.postmark(o["name"], o["year"]), t - LEAD - o["at"], 900, 1040, 10, 0.86)
        return self.writes(fr, o, t)

    def eyelines(self, k, t, o):
        """A letter whose lines are his eyes, underlined as they are read."""
        self.dark = False
        fr = self.light(self.sheet().copy(), t)
        n = t - LEAD
        for i, (key, fw, at, ey) in enumerate((("09", 700, 12.35, 200), ("10", 760, 12.62, 262), ("25", 760, 12.90, 185), ("08", 600, 13.25, 262))):
            p = eo(prog(n, at, 0.35))
            if p <= 0:
                continue
            y = 235 + i * 298
            fr = self.place(fr, self.torn(key, 300, fw, ey, i + 5), 540 + (1 - p) * (260 if i % 2 else -260), y, 1, (-1.4, 1.0, -0.8, 1.5)[i], min(1, p * 1.5))
            u = prog(n, 13.6 + i * 0.22, 0.24)
            if u > 0:
                s, c = self.ctx()
                c.set_source_rgba(*RED, 0.9)
                c.set_line_width(10)
                c.set_line_cap(cairo.LINE_CAP_ROUND)
                c.move_to(90, y + 146)
                c.curve_to(90 + 300 * u, y + 134, 90 + 600 * u, y + 158, 90 + 900 * u, y + 142)
                c.stroke()
                fr = self.over(fr, s)
        return self.write(fr, (13.95, 0.6, "sab yahin likha hai", 540, 1490, 185), t)

    def leap(self, k, t, o):
        """The poster's leap, thrown across the page with a runner's trail behind it."""
        self.dark = False
        fr = self.light(self.sheet(seed=3, col=hexc("E9D3A6")).copy(), t)
        g = self.print_g("11", 800, 1120, 126, 322, False)
        q = eo(prog(k, 0, 0.5))
        for i in range(3, -1, -1):
            pp = q - i * 0.09 * (1 - q)
            fr = self.place(fr, g, lerp(1500, 540, pp), 690 - 150 * math.sin(math.pi * pp), 1.0 + 0.008 * k, -3 + 16 * (1 - pp), 1 if i == 0 else 0.16)
        return self.write(fr, (15.36, 0.7, "Paan Singh Tomar", 540, 1440, 215), t)

    @lru_cache(None)
    def medal(self):
        n = 520
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) - n / 2
        r, th = np.hypot(xx, yy), np.arctan2(yy, xx)
        R = 226 + 9 * np.cos(th * 30)
        m = np.clip(R - r, 0, 1)
        l = 0.78 + 0.30 * np.cos(th + 2.3) * np.where(r > 196, 1, -0.45) + 0.10 * np.exp(-((r - 196) / 4) ** 2)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        c = cairo.Context(s)
        c.set_source_rgb(*hexc("5A3A0C"))
        for tx, sz, y in (("NATIONAL", 62, 178), ("AWARD", 84, 262), ("Best Actor", 54, 330), ("2012", 50, 388)):
            e = self.width(c, tx, sz, SERIF)
            c.move_to(n / 2 - e.x_advance / 2, y)
            c.show_text(tx)
        f = self.rgba(s)
        hi = cv2.warpAffine(f[..., 3], np.float32([[1, 0, 2], [0, 1, 3]]), (n, n))[..., None]
        im = np.clip(bgr(hexc("E2B44E")) * l[..., None] + 0.25 * hi, 0, 1) * (1 - f[..., 3:]) + f[..., :3]
        return self.shadow(np.dstack([im * m[..., None], m]).astype(np.float32), 8, 18, 14, 0.5)

    def award(self, k, t, o):
        fr = self.full(k, t, o)
        q = t - LEAD - 18.56
        fr = self.thud(fr, self.medal(), q, 540, 1290, 6, 0.96)
        if 0 < q - 0.2 < 0.6:
            gl = lerp(200, 900, (q - 0.2) / 0.6)
            m = np.exp(-((self.xx + 0.5 * (self.yy - 1290) - gl) / 38) ** 2) * (np.hypot(self.xx - 540, self.yy - 1290) < 212)
            fr = fr + 0.55 * m[..., None]
        return fr

    @lru_cache(None)
    def mail(self, i):
        """Small envelopes, some airmail."""
        w, h = 300, 190
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*hexc(("FBF3E0", "EAD9B4", "F6EBD2")[i % 3]))
        c.paint()
        if i % 2:
            c.set_line_width(13)
            for j in range(-2, 26):
                c.set_source_rgb(*(RED if j % 2 else INK))
                for a, b in ((0, 12), (h - 12, h)):
                    c.move_to(j * 26, b)
                    c.line_to(j * 26 + 13, b)
                    c.line_to(j * 26 + 21, a)
                    c.line_to(j * 26 + 8, a)
                    c.fill()
        c.set_source_rgba(0.35, 0.25, 0.12, 0.55)
        c.set_line_width(2.5)
        c.move_to(0, 0)
        c.line_to(w / 2, h * 0.58)
        c.line_to(w, 0)
        c.stroke()
        c.set_source_rgb(*WAX)
        c.arc(w / 2, h * 0.56, 19, 0, 7)
        c.fill()
        return self.shadow(self.rgba(s), 5, 12, 8, 0.4, 30)

    def world(self, k, t, o):
        """Letters, everywhere."""
        q = {**o, "w": ()}
        fr = self.full(k, t, q)
        r = np.random.default_rng(12)
        for i in range(30):
            x0, v, y, z, a = r.uniform(-1500, 900), r.uniform(900, 1700), r.uniform(60, 1580), r.uniform(0.45, 1.15), r.uniform(-30, 30)
            x = x0 + v * k - 100
            y = y - 90 * math.sin(k * 2 + i) - 60 * k
            if 330 < y < 960 and z > 0.6:                        # keep the faces clear
                y = y - 620 if i % 2 else y + 640
            fr = self.place(fr, self.mail(i % 6), x, y, z, a + 26 * math.sin(k * 3 + i))
        return self.writes(fr, o, t, WHITE)

    def airmail(self, k, t, o):
        """An airmail envelope from far away, his portrait on the stamp."""
        self.dark = False
        fr = self.sheet(seed=5, col=hexc("DCE6EA"), folds=False).copy()
        s, c = self.ctx()
        for j in range(-3, 34):
            c.set_source_rgb(*(RED if j % 2 else INK))
            for y in (0, H - 62):
                c.move_to(j * 74 - 30, y + 62)
                c.line_to(j * 74 + 10, y + 62)
                c.line_to(j * 74 + 40, y)
                c.line_to(j * 74, y)
                c.fill()
        for j in range(-1, 28):
            c.set_source_rgb(*(RED if j % 2 else INK))
            for x in (0, W - 46):
                c.move_to(x, j * 74 + 30)
                c.line_to(x + 46, j * 74)
                c.line_to(x + 46, j * 74 + 40)
                c.line_to(x, j * 74 + 70)
                c.fill()
        fr = self.light(self.over(fr, s), t)
        p = eo(prog(k, 0, 0.35))
        fr = self.place(fr, self.stamp_g(o["key"], 310, 400, 740, 900, "LIFE OF PI"), 560, 640, 1.0 + 0.08 * (1 - p) + 0.01 * k, 3 - 5 * (1 - p), min(1, 2 * p))
        fr = self.thud(fr, self.postmark("LIFE OF PI", "2012", INK), t - LEAD - 26.88, 830, 1050, 10, 0.86)
        return self.write(fr, (26.36, 0.55, "Hollywood se", 540, 1400, 235), t)

    def laughs(self, k, t, o):
        """Prints of him laughing, thrown down one on another."""
        self.dark = False
        fr = self.light(self.sheet().copy(), t)
        n = t - LEAD
        R = (-5, 4, -2.5, 5.5, -3)
        for i, (key, at) in enumerate(o["keys"]):
            p = eo(prog(n, at - 0.02, 0.2))
            if p > 0:
                fr = self.place(fr, self.print_g(key, 800, 1000, 330, 400, False), 540 + (-22, 26, -12, 20, 0)[i], 690 + (0, 18, -10, 12, 0)[i], lerp(1.25, 1.0, p), R[i] + 6 * (1 - p), min(1, p * 2))
        return self.write(fr, (34.22, 0.5, "dil khol ke", 540, 1420, 195), t)

    def desk(self, t):
        r = self.sheet(seed=9, col=hexc("2A3A63"), folds=False)
        return self.light(r * 0.9, t)

    def replies(self, k, t, o):
        """The answer: his films, laid out one by one."""
        self.dark = True
        fr = self.desk(t)
        n = t - LEAD
        items = (("07", 330, 38.70, 290, 330, -5), ("12", 170, 39.02, 790, 330, 4), ("15", 190, 39.36, 290, 800, 3),
                 ("23", 300, 39.72, 790, 800, -4), ("22", 250, 40.04, 290, 1270, -3), ("16", 230, 40.32, 790, 1270, 5))
        z = 1.0 + 0.012 * k
        for key, fw, at, x, y, rot in items:
            p = eo(prog(n, at, 0.3))
            if p > 0:
                g = self.stamp_g(key, fw, 170, 440, 440, "")
                fr = self.place(fr, g, 540 + (x - 540) * z, 800 + (y - 800) * z, lerp(1.5, 1.04, p) * z, rot + 10 * (1 - p), min(1, p * 2))
        return fr

    @lru_cache(None)
    def seal(self):
        """Wax, pressed with our mark."""
        n = 440
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) - n / 2
        r, th = np.hypot(xx, yy), np.arctan2(yy, xx)
        R = 186 + 9 * np.sin(th * 3 + 1) + 7 * np.sin(th * 5 + 2.2) + 4 * np.sin(th * 9)
        z = np.clip((R - r) / 30, 0, 1) ** 0.6 * 26                # height field
        z = z - 13 * np.clip((142 - r) / 7, 0, 1)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        c = cairo.Context(s)
        c.set_source_rgb(1, 1, 1)
        c.translate(n / 2 - 72, n / 2 - 92)
        c.scale(0.40, 0.40)
        for q in ((0, 0, 109, 463), (0, 0, 352, 93), (0, 182, 306, 93)):
            c.rectangle(*q)
        c.arc(281, 414, 50, 0, 7)
        c.fill()
        f = cv2.GaussianBlur(self.rgba(s)[..., 3], (0, 0), 1.6)
        z = cv2.GaussianBlur(z + 9 * f, (0, 0), 1.5)
        gx, gy = cv2.Sobel(z, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(z, cv2.CV_32F, 0, 1) / 8
        nz = 1 / np.sqrt(1 + gx * gx + gy * gy)
        l = np.clip((gx * 0.5 + gy * 0.65 + 0.75) * nz, 0, 2)
        sp = np.clip((gx * 0.42 + gy * 0.55 + 0.9) * nz, 0, 1.2) ** 16
        m = np.clip(R - r, 0, 1)
        im = bgr(hexc("B3241E"))[None, None] * (0.25 + 0.85 * l)[..., None] + 0.20 * sp[..., None] + 0.16 * f[..., None]
        im = np.clip(im, 0, 1)
        return self.shadow(np.dstack([im * m[..., None], m]).astype(np.float32), 6, 14, 10, 0.55)

    @lru_cache(None)
    def envelope(self, part, open_=1.0):
        """back: inside panel; front: pocket; flap: triangle."""
        w, h = 900, 600
        im = self.sheet(w, h, 21, hexc("F4E8CC"), False)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(1, 1, 1)
        if part == "back":
            c.paint()
            im = im * 0.72
        elif part == "front":
            c.move_to(0, 0)
            c.line_to(w / 2, 330)
            c.line_to(w, 0)
            c.line_to(w, h)
            c.line_to(0, h)
            c.fill()
        else:
            c.move_to(0, 0)
            c.line_to(w / 2 - 40, 366)
            c.curve_to(w / 2 - 14, 388, w / 2 + 14, 388, w / 2 + 40, 366)
            c.line_to(w, 0)
            c.fill()
        m = self.rgba(s)[..., 3:]
        g = np.dstack([im * m, m]).astype(np.float32)
        if part == "front":
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
            c = cairo.Context(s)
            c.set_source_rgba(0.35, 0.24, 0.10, 0.5)
            c.set_line_width(3)
            c.move_to(0, h)
            c.line_to(w / 2, 300)
            c.line_to(w, h)
            c.stroke()
            q = self.rgba(s)
            g[..., :3] = g[..., :3] * (1 - q[..., 3:] * m) + q[..., :3] * m
        return self.shadow(g, 0, 14 if part != "flap" else 7, 14, 0.4 if part != "back" else 0.55)

    @lru_cache(None)
    def note(self):
        w, h = 820, 520
        im = self.sheet(w, h, 31, PAPER, False).copy()
        g = np.dstack([im, np.ones((h, w), np.float32)]).astype(np.float32)
        q, _ = self.script("Irrfan Sahab,", 120, INK)
        x, y = 70, 30
        hh, ww = min(h - y, q.shape[0]), min(w - x, q.shape[1])
        z = g[y:y + hh, x:x + ww]
        z[:] = z * (1 - q[:hh, :ww, 3:]) + q[:hh, :ww]
        return self.shadow(g, 0, 8, 10, 0.35)

    def flap(self, fr, a, cx, y, z):
        """Flap hinged on y; a runs from 1 (up) to -1 (down)."""
        g = self.envelope("flap")
        if a > 0:
            g = g[::-1]
        s = max(0.02, abs(a))
        h = g.shape[0]
        g = cv2.resize(g, (g.shape[1], max(2, round(h * s))), interpolation=cv2.INTER_AREA)
        g[..., :3] *= 0.80 if a > 0 else 0.72 + 0.28 * s
        off = (h / 2 - 60) * s
        return self.place(fr, np.ascontiguousarray(g), cx, y + (-off if a > 0 else off) * z, z)

    def finale(self, k, t, o):
        """Folded, sealed, sent."""
        self.dark = True
        fr = self.desk(t)
        cx, top = 540, 560
        a = lerp(1, -1, smooth(prog(k, 0.75, 0.5)))
        fr = self.place(fr, self.envelope("back"), cx, top + 300)
        if a > 0:
            fr = self.flap(fr, a, cx, top, 1.0)
        d = smooth(prog(k, 0.1, 0.65))
        fr = self.place(fr, self.note(), cx, lerp(top - 150, top + 310, d))
        fr = self.place(fr, self.envelope("front"), cx, top + 300)
        if a <= 0:
            fr = self.flap(fr, a, cx, top, 1.0)
        fr = self.thud(fr, self.seal(), k - 1.42, cx, top + 340, 5)
        q = k - 1.42
        if 0 < q < 0.35:
            fr = fr * (1 + 0.25 * (1 - q / 0.35))
        fr = self.write(fr, (43.05, 0.7, "Irrfan Sahab ke naam", 540, 1330, 165), t, WHITE)
        s, c = self.ctx()
        p = smooth(prog(k, 2.5, 0.4))
        c.set_source_rgba(*WHITE, 0.92 * p)
        tx = "A   F O R M A   E D I T"
        e = self.width(c, tx, 42, SERIF)
        c.move_to(540 - e.x_advance / 2, 1480)
        c.show_text(tx)
        return self.dust(self.over(fr, s), t)

    # ---------------------------------------------------------------- frame and captions
    def meter(self, fr, t):
        return fr

    def frame(self, t):
        i = max(n for n, s in enumerate(self.shots) if s[0] <= t + 1e-6)
        a, f, o = self.shots[i]
        k, d = t - a, o.get("fade", 0.2)
        fr = np.ascontiguousarray(f(k, t, o)).astype(np.float32)
        dark = self.dark
        if i and k < d:
            b, g, q = self.shots[i - 1]
            old = np.ascontiguousarray(g(t - b, t, q)).astype(np.float32)
            m = smooth(k / d)
            fr = old * (1 - m) + fr * m
            self.dark = dark
        fr = self.caption(fr, t) + self.grain[int(t * 24) % 4] * 0.42
        if t > self.T - 0.3:
            fr = fr * clamp((self.T - t) / 0.3)
        return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)

    def caption(self, fr, t):
        for i, ch in enumerate(self.chunks):
            end = min(self.chunks[i + 1][0]["start"] if i + 1 < len(self.chunks) else 1e9, ch[-1]["end"] + 0.4)
            if not ch[0]["start"] - 0.05 <= t < end - 0.05:
                continue
            s, c = self.ctx()
            tx = [w["word"].rstrip(".,") for w in ch]
            tx[0] = tx[0][:1].upper() + tx[0][1:]
            ws = [self.width(c, x, 78, SERIF).x_advance for x in tx]
            f = min(1, 900 / (sum(ws) + 22 * (len(ws) - 1)))
            x, y = W / 2 - (sum(ws) + 22 * (len(ws) - 1)) * f / 2, 1692
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            for a, w, q in zip(tx, ch, ws):
                p = prog(t, w["start"] - 0.05, 0.14)
                live = p > 0 and t < w["end"] + 0.08
                self.width(c, a, 78 * f, SERIF)
                c.move_to(x, y)
                c.text_path(a)
                c.set_source_rgba(*(hexc("0B0F1C") if self.dark else PAPER), 0.92)
                c.set_line_width(15)
                c.stroke_preserve()
                col = (hexc("FFD98A") if live else WHITE) if self.dark else (RED if live else hexc("1A1510"))
                c.set_source_rgba(*col, 0.68 + 0.32 * p)
                c.fill()
                x += (q + 22) * f
            return self.over(fr, s)
        return fr


if __name__ == "__main__":
    rz.Reel, rz.LEAD, rz.TAIL, rz.OUT = Reel, LEAD, TAIL, "irrfan_chitthi.mp4"
    rz.main()
