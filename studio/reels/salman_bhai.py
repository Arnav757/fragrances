"""HOUSE FULL: a Salman Khan FORMA edit set in a single-screen cinema on Eid. 9:16, Hinglish voice, no music.

    python studio/reels/salman_bhai.py studio/work/salman_bhai                 # full render -> render/salman_bhai.mp4
    python studio/reels/salman_bhai.py studio/work/salman_bhai --stills 1 5 12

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
LEAD, TAIL = 0.35, 4.3
NIGHT, PLUM, PINK, TEAL, SUN, CREAM, RED, INK = map(hexc, ("150A2B", "3A1660", "F2356D", "12B5AE", "FFB32C", "FFF3DA", "D81E2C", "0B0516"))
SLAB, CAP, PRINT = "Alfa Slab One", "Kanit SemiBold", "Fjalla One"
SX, SY, SW, SH = 70, 110, 940, 1200                             # the cinema screen


class Reel(sk.Reel):
    def __init__(self, work):
        base.Reel.__init__(self, work)
        for x in self.words:
            x["start"] += LEAD - base.LEAD
            x["end"] += LEAD - base.LEAD
        self.T = self.words[-1]["end"] + TAIL
        self.chunks = self.make_chunks()
        self.hx, self.hy = np.meshgrid(np.arange(0, W, 2, np.float32), np.arange(0, H, 2, np.float32))
        S = [
            (-LEAD, self.facade, dict(key="24", h=1560, y=960, signs=((0.02, "EID KA DIN", SUN, 200), (1.90, "HOUSE FULL", RED, 200), (3.78, "EK HI NAAM", TEAL, 200), (4.86, "BHAI!", PINK, 420)))),
            (5.82, self.ticket, dict(key="04", fw=330, y=400, film="MAINE PYAR KIYA", year="1989", stock="F9A8C0", sign=(5.91, "SAAL 1989", PINK))),
            (7.08, self.ticket, dict(key="05", fw=220, y=300, film="MAINE PYAR KIYA", year="1989", stock="FFD36B", tear=8.02, sign=(7.11, "PYAR KIYA", PINK))),
            (8.36, self.hall, dict(key="06", fw=330, y=420, sign=(8.62, "POORA DESH", TEAL), hype=0.35)),
            (9.80, self.hall, dict(key="03", fw=440, y=470, sign=(9.84, "PREM!", PINK, 300), hype=1, confetti=1, face=(580, 640, 370))),
            (10.62, self.ticket, dict(key="09", fw=250, y=300, film="TERE NAAM", year="2003", stock="8FD8D2", tear=12.35, sign=(11.34, "TERE NAAM", TEAL))),
            (12.74, self.parting, dict(key="11", sign=(12.80, "BEECH KI MAANG", PINK))),
            (13.86, self.wall, dict(keys=("09", "10", "11", "12"), sign=(14.12, "HAR GALI", SUN))),
            (15.02, self.hall, dict(key="10", fw=360, y=440, sign=(15.06, "RADHE", PINK, 280), hype=0.8)),
            (15.80, self.stone, dict(key=None, sign=(16.24, "FIROZA", TEAL, 260))),
            (17.20, self.full, dict(key="02", fw=250, x=600, y=620, sign=(17.24, "ABBU KA TOHFA", TEAL))),
            (18.96, self.full, dict(key="01", fw=290, x=560, y=560, sign=(19.17, "STYLE NAHI", PINK))),
            (19.74, self.stone, dict(key="34", sign=(19.78, "DUA HAI", TEAL, 240))),
            (20.68, self.ticket, dict(key="13", fw=165, y=230, film="WANTED", year="2009", stock="F07B4F", sign=(20.73, "WANTED", RED, 240))),
            (21.88, self.ticket, dict(key="14", fw=310, y=350, film="DABANGG", year="2010", stock="FFD36B", tear=22.72, sign=(21.93, "DABANGG", SUN, 240))),
            (23.00, self.aviator, dict(keys=("15", "16"), sign=(23.05, "CHASHMA", SUN, 240))),
            (23.80, self.hall, dict(key="32", fw=400, y=470, sign=(23.91, "COLLAR KE PEECHE", TEAL), hype=0.4, pan=1)),
            (24.72, self.hall, dict(key="17", fw=150, y=330, sign=(25.70, "SEETIYAN!", PINK, 240), hype=1, confetti=1, face=(500, 330, 230))),
            (26.66, self.ticket, dict(key="20", fw=200, y=250, film="TIGER ZINDA HAI", year="2017", stock="F07B4F", sign=(26.71, "TIGER", SUN, 280))),
            (27.28, self.hall, dict(key="21", fw=270, y=400, sign=(27.31, "GOLI CHALAYI", RED), hype=0.8)),
            (28.28, self.ticket, dict(key="18", fw=150, y=230, film="BAJRANGI BHAIJAAN", year="2015", stock="8FD8D2", tear=29.12, sign=(28.33, "BAJRANGI", SUN, 230))),
            (29.50, self.full, dict(key="19", fw=430, x=540, y=560, rain=1, sign=(29.62, "RULA DIYA", TEAL, 230))),
            (30.86, self.stage, dict(key="23", fw=350, y=300, sign=(30.91, "SHIRT UTRI", PINK, 220))),
            (31.86, self.hall, dict(key="28", fw=230, y=330, sign=(31.90, "TAALIYAN!", SUN, 240), hype=1, confetti=1, face=(370, 430, 280))),
            (32.78, self.stage, dict(key="25", fw=250, y=400, sign=(32.84, "SUIT PEHNA", TEAL, 220))),
            (33.90, self.full, dict(key="27", fw=250, x=600, y=470, hush=1, sign=(33.99, "KHAMOSHI", None, 220))),
            (34.95, self.strip, dict(keys=("07", "08", "36", "33", "22", "37", "29", "34"), sign=(35.24, "FILM?", SUN, 280))),
            (35.76, self.full, dict(key="30", fw=300, x=540, y=560, sign=(35.80, "NAHI", RED, 300))),
            (36.56, self.full, dict(key="31", fw=330, x=500, y=560, sign=(36.61, "BHAI KO", PINK, 260))),
            (37.32, self.finale, dict(key="26", h=1420, y=900))]
        self.shots = [(a + LEAD, f, o) for a, f, o in S]

    # ---------------------------------------------------------------- bulb lettering
    @staticmethod
    def walk(path, step):
        """Points at even spacing along a flattened cairo path."""
        pts, cur, st, left = [], None, None, 0.0
        for kind, p in path:
            if kind == cairo.PATH_MOVE_TO:
                cur = st = p
                left = 0.0
                continue
            q = p if kind == cairo.PATH_LINE_TO else st
            d = math.hypot(q[0] - cur[0], q[1] - cur[1])
            while left <= d and d > 0:
                pts.append((lerp(cur[0], q[0], left / d), lerp(cur[1], q[1], left / d)))
                left += step
            left -= d
            cur = q
        return pts

    def bulbs(self, pts, w, h, r=6.0):
        """Three chase phases of glowing bulbs, additive."""
        out = []
        for ph in range(3):
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
            c = cairo.Context(s)
            for x, y in pts[ph::3]:
                c.arc(x, y, r, 0, 7)
                c.set_source_rgb(1, 0.90, 0.62)
                c.fill()
                c.arc(x, y, r * 0.55, 0, 7)
                c.set_source_rgb(1, 1, 0.94)
                c.fill()
            g = self.rgba(s)
            glow = cv2.GaussianBlur(g[..., :3], (0, 0), r * 2.1) * 1.5 * bgr((1.0, 0.72, 0.34))
            g[..., :3] += glow * (1 - g[..., 3:])
            out.append(g)
        return out

    @lru_cache(None)
    def sign_g(self, txt, col, size, wmax=950):
        _, c = self.ctx()
        size *= min(1, wmax / self.width(c, txt, size, SLAB).x_advance)
        e = self.width(c, txt, size, SLAB)
        cap = self.width(c, "H", size, SLAB).height
        P = 70
        w, h = math.ceil(e.x_advance) + 2 * P, math.ceil(cap) + 2 * P
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        self.width(c, txt, size, SLAB)
        x0, y0 = P, P + cap
        for i in range(18, -1, -1):
            c.move_to(x0 + i * 0.6, y0 + i)
            c.text_path(txt)
            c.set_source_rgb(*(INK if i > 15 else tuple(v * 0.42 for v in (col or PLUM))))
            c.set_line_width(12 if i else 8)
            c.stroke_preserve()
            c.fill()
        c.move_to(x0, y0)
        c.text_path(txt)
        g = cairo.LinearGradient(0, P, 0, y0)
        a = col or hexc("4A4258")
        g.add_color_stop_rgb(0, *(min(1, v * 1.12 + 0.06) for v in a))
        g.add_color_stop_rgb(1, *(v * 0.86 for v in a))
        c.set_source(g)
        c.fill()
        c.move_to(x0, y0)
        c.text_path(txt)
        pts = self.walk(c.copy_path_flat(), clamp(size / 9.5, 15, 34))
        c.set_source_rgba(*CREAM, 0.9 if col else 0.35)
        c.set_line_width(4)
        c.stroke()
        xs, x = [], x0
        for ch in txt:
            xs.append(x)
            x += self.width(c, ch, size, SLAB).x_advance
        idx = np.clip(np.searchsorted(np.float32(xs), np.arange(w), side="right") - 1, 0, len(txt) - 1).astype(np.float32)
        return self.rgba(s), self.bulbs(pts, w, h, clamp(size / 36, 4.0, 9)) if col else None, idx

    def sign(self, fr, o, t, y=1420):
        """Marquee word: letters strike on one after another, then the bulbs chase."""
        if not o:
            return fr
        at, txt, col = o[:3]
        k = t - LEAD - at
        if k <= 0:
            return fr
        g, ph, idx = self.sign_g(txt, col, o[3] if len(o) > 3 else 200)
        u = k - idx * 0.035
        lit = np.clip(u / 0.05, 0, 1) * np.where((u > 0.07) & (u < 0.12), 0.35, 1)
        lit = lit[None, :, None].astype(np.float32)
        l = g.copy()
        l[..., :3] *= 0.30 + 0.70 * lit
        if ph:
            n = int(t * 8)
            for i, b in enumerate(ph):
                on = (0.35 if (n + i) % 3 == 0 else 1.0) * lit
                l = l * (1 - b[..., 3:] * on) + b * on
        return self.place(fr, l, 540, y, lerp(1.22, 1.0, eo(prog(k, 0, 0.2))) if k < 0.2 else 1.0)

    @lru_cache(None)
    def border_g(self, x, y, w, h, r):
        s, c = self.ctx()
        self.rr(c, x, y, w, h, r)
        pts = self.walk(c.copy_path_flat(), 45)
        pts = pts[:len(pts) // 3 * 3]
        c.set_line_width(26)
        c.set_source_rgb(*INK)
        c.stroke_preserve()
        c.set_line_width(19)
        c.set_source_rgb(*hexc("7C1238"))
        c.stroke()
        return self.rgba(s), self.bulbs(pts, W, H, 6.5)

    def border(self, fr, t, x=26, y=26, w=W - 52, h=H - 52, r=46, on=1.0):
        g, ph = self.border_g(x, y, w, h, r)
        fr = fr * (1 - g[..., 3:]) + g[..., :3] * (0.4 + 0.6 * on)
        n = int(t * 8)
        for i, b in enumerate(ph):
            q = (0.3 if (n + i) % 3 == 0 else 1.0) * on
            fr = fr * (1 - b[..., 3:] * q) + b[..., :3] * q
        return fr

    # ---------------------------------------------------------------- house
    @lru_cache(None)
    def people(self):
        r = np.random.default_rng(8)
        out = []
        for row, (y, n, z) in enumerate(((1690, 9, 0.86), (1790, 8, 1.0), (1905, 7, 1.18))):
            for i in range(n):
                out.append((row, (i + 0.5 + r.uniform(-0.2, 0.2)) * W / n, y + r.uniform(-18, 18), z * r.uniform(0.9, 1.1), r.uniform(0, 6.28), r.random()))
        return out

    def crowd(self, fr, t, hype=0.0, rim=TEAL):
        """Heads, shoulders and waving hands: each row is one solid silhouette with a lit edge."""
        s, c = self.ctx()
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        for row in range(3):
            for grow, col in ((3.0, tuple(v * (0.55 + 0.2 * row) for v in rim)), (0, tuple(v * (1.0 - 0.36 * row) for v in hexc("22113F")))):
                c.set_source_rgb(*col)
                for rw, x, y, z, ph, u in self.people():
                    if rw != row:
                        continue
                    y -= hype * 26 * abs(math.sin(t * 6.5 + ph))
                    c.save()
                    c.translate(x, y)
                    c.scale(1, 1.18)
                    c.arc(0, 0, 47 * z + grow, 0, 7)
                    c.restore()
                    c.fill()
                    c.save()
                    c.translate(x, y + 150 * z)
                    c.scale(1, 0.92)
                    c.arc(0, 0, 100 * z + grow, math.pi, 0)
                    c.restore()
                    c.line_to(x + 100 * z + grow, H + 20)
                    c.line_to(x - 100 * z - grow, H + 20)
                    c.close_path()
                    c.fill()
                    if u > hype * 0.62:
                        continue
                    sd = 1 if ph > 3.1 else -1
                    a = sd * 0.10 + 0.20 * math.sin(t * 7 + ph)
                    c.save()
                    c.translate(x + sd * 84 * z, y + 95 * z)
                    c.rotate(a)
                    c.scale(z, z)
                    g = grow / z
                    c.move_to(-23 - g, 60)                      # sleeve narrowing to the wrist
                    c.line_to(-15 - g, -150)
                    c.line_to(15 + g, -150)
                    c.line_to(23 + g, 60)
                    c.close_path()
                    c.fill()
                    c.save()                                    # open palm, four fingers and a thumb
                    c.translate(0, -176)
                    c.scale(1, 1.15)
                    c.arc(0, 0, 25 + g, 0, 7)
                    c.restore()
                    c.fill()
                    c.set_line_width(11.5 + 2 * g)
                    for fx, tx, ty in ((-17, -29, -232), (-6, -10, -246), (6, 10, -245), (17, 28, -230), (-sd * 20, -sd * 47, -196)):
                        c.move_to(fx, -180)
                        c.line_to(tx, ty)
                        c.stroke()
                    c.restore()
        return self.over(fr, s)

    def confetti(self, fr, k, n=90, seed=4, face=None):
        s, c = self.ctx()
        r = np.random.default_rng(seed)
        for i in range(n):
            x0, v, vy, z, ph = r.uniform(0, W), r.uniform(-160, 160), r.uniform(1300, 2500), r.uniform(9, 20), r.uniform(0, 6.28)
            side = -60 if i % 2 else W + 60
            x = side + (x0 - side) * (1 - math.exp(-3.2 * k)) + v * k
            y = 1500 - vy * k + 1500 * k * k * 0.75
            if y > H + 40 or (face and math.hypot(x - face[0], (y - face[1]) * 0.8) < face[2]):      # never over his face
                continue
            c.save()
            c.translate(x, y)
            c.rotate(ph + k * 5 * (1 if i % 2 else -1))
            c.scale(1, abs(math.cos(ph + k * 9)) + 0.1)
            c.set_source_rgb(*(PINK, TEAL, SUN, CREAM)[i % 4])
            c.rectangle(-z, -z * 0.6, 2 * z, 1.2 * z)
            c.fill()
            c.restore()
        return self.over(fr, s)

    def night(self, t, lights=1.0):
        """Purple Eid sky with searchlights and a crescent."""
        y = (self.hy / H)[..., None]
        fr = bgr(NIGHT) * (1 - y) + bgr(hexc("6A1E7C")) * y
        fr = fr + bgr(PINK) * (np.exp(-((self.hy - 1650) / 420) ** 2) * 0.35)[..., None]
        for i, (x0, a0, sp) in enumerate(((120, -0.25, 0.9), (960, 0.28, 1.1), (540, 0.0, 0.7))):
            a = a0 + 0.38 * math.sin(t * sp + i * 2.1)
            dx, dy = self.hx - x0, 1750 - self.hy
            d = np.abs(np.arctan2(dx, np.maximum(dy, 1)) - a)
            fr = fr + bgr((0.75, 0.72, 1.0)) * (np.clip(1 - d / 0.085, 0, 1) ** 1.3 * np.clip(1.05 - dy / 2100, 0, 1) * (dy > 0) * 0.42 * lights)[..., None]
        fr = cv2.resize(fr.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        g = self.moon()
        return fr * (1 - g[..., 3:]) + g[..., :3]

    @lru_cache(None)
    def moon(self):
        s, c = self.ctx()
        r = np.random.default_rng(3)
        for _ in range(90):
            c.arc(r.uniform(0, W), r.uniform(0, 1000), r.uniform(0.8, 2.6), 0, 7)
            c.set_source_rgba(1, 1, 1, r.uniform(0.3, 0.9))
            c.fill()
        c.push_group()
        c.arc(190, 250, 92, 0, 7)
        c.set_source_rgb(*CREAM)
        c.fill()
        c.set_operator(cairo.OPERATOR_CLEAR)
        c.arc(228, 226, 80, 0, 7)
        c.fill()
        c.pop_group_to_source()
        c.paint()
        g = self.rgba(s)
        g[..., :3] += cv2.GaussianBlur(g[..., :3], (0, 0), 26) * 0.7 * (1 - g[..., 3:])
        return g

    def fairy(self, fr, t):
        """Festoon lights strung over the street."""
        s, c = self.ctx()
        for j, (y0, sag, n) in enumerate(((60, 120, 15), (30, 230, 17))):
            f = lambda u: (u * W, y0 + sag * 4 * u * (1 - u) + 6 * math.sin(t * 1.6 + j + u * 5))
            c.set_source_rgb(*INK)
            c.set_line_width(4)
            c.move_to(*f(0))
            for i in range(1, 41):
                c.line_to(*f(i / 40))
            c.stroke()
            for i in range(n):
                x, y = f((i + 0.5) / n)
                on = 1.0 if (i + int(t * 5) + j) % 3 else 0.45
                col = (PINK, SUN, TEAL)[(i + j) % 3]
                g = cairo.RadialGradient(x, y + 16, 2, x, y + 16, 46)
                g.add_color_stop_rgba(0, *col, 0.75 * on)
                g.add_color_stop_rgba(1, *col, 0)
                c.set_source(g)
                c.arc(x, y + 16, 46, 0, 7)
                c.fill()
                c.arc(x, y + 16, 11, 0, 7)
                c.set_source_rgb(*(min(1, lerp(v, 1, 0.45) * (0.5 + 0.5 * on)) for v in col))
                c.fill()
        return self.over(fr, s)

    # ---------------------------------------------------------------- scenes
    def facade(self, k, t, o):
        """Outside the theatre: his plywood cut-out towers over the street."""
        v = t - LEAD
        sg = [q for q in o["signs"] if q[0] <= v]
        q = sg[-1] if sg else None
        hit = q is not None and q[3] > 300
        kk = v - q[0] if q else 0
        fr = self.fairy(self.night(t), t)
        g = self.sticker(o["key"], o["h"], 15, CREAM)
        p = back(prog(k, 0, 0.5))
        sh = 16 * math.exp(-7 * kk) * math.sin(kk * 80) if hit else 0
        fr = self.place(fr, g, 540 + sh, o["y"] + (1 - p) * 260, (1 + 0.012 * k) * (1.05 if hit else 1), 1.2 * math.sin(t * 1.5) * (1 - 0.5 * hit))
        fr = fr * (1 - 0.72 * smooth(np.clip((self.yy - 1180) / 330, 0, 1)))[..., None]
        fr = self.crowd(fr, t, 1.0 if hit else 0.45, PINK)
        if hit:
            fr = self.confetti(fr, kk, 110, face=(545, 420, 250))
        return self.sign(fr, q, t, 1400)

    @lru_cache(None)
    def ticket_g(self, key, fw, y, film, year, stock):
        w, h = 900, 1240
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*hexc(stock))
        self.rr(c, 0, 0, w, h, 22)
        c.fill()
        c.set_operator(cairo.OPERATOR_CLEAR)                    # punched edges
        for i in range(25):
            for x in (0, w):
                c.arc(x, 25 + i * 49.6, 13, 0, 7)
                c.fill()
        for x in (0, w):
            c.arc(x, 930, 36, 0, 7)
            c.fill()
        c.set_operator(cairo.OPERATOR_OVER)
        c.set_source_rgb(*INK)
        c.set_line_width(5)
        self.rr(c, 38, 34, w - 76, 862, 14)
        c.stroke()
        c.set_dash([14, 13])
        c.set_line_width(5)
        c.move_to(52, 930)
        c.line_to(w - 52, 930)
        c.stroke()
        c.set_dash([])
        e = self.width(c, film, 118, SLAB)
        z = min(1, 640 / e.width)
        c.save()
        c.translate(50, 1056)
        c.scale(z, z if z > 0.75 else z ** 0.6)
        c.move_to(-e.x_bearing, 0)
        c.show_text(film)
        c.restore()
        self.width(c, year, 44, PRINT)
        c.move_to(50, 1130)
        c.show_text(f"{year}   \u2022   BALCONY   \u2022   SEAT A1")
        self.width(c, "x", 30, PRINT)
        c.move_to(50, 1180)
        c.show_text("ADMIT ONE FAN  /  SEETI ALLOWED")
        r = np.random.default_rng(int(year))
        x = 726
        while x < 838:
            q = r.choice([3, 5, 8, 11])
            c.rectangle(x, 972, q, 208)
            c.fill()
            x += q + r.choice([4, 6, 8])
        g = self.rgba(s)
        n = cv2.GaussianBlur(np.random.default_rng(2).normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.0)[..., None]
        g[..., :3] *= 1 + 0.05 * n
        self.inset(g, self.crop(key, w - 84, 854, fw, y), 42, 38, 11)
        cut = 930 + 7 * np.sin(np.arange(w) * 0.21) + 5 * np.sin(np.arange(w) * 0.57 + 1)
        m = np.clip(cut[None] - np.arange(h)[:, None], 0, 1).astype(np.float32)[..., None]
        return g, (g * m).astype(np.float32), (g * (1 - m)).astype(np.float32)

    def wallbg(self, t):
        """Foyer: slow rays in plum and night."""
        a = np.arctan2(self.hy - 720, self.hx - 540)
        m = np.clip(np.sin(a * 12 + t * 0.7) * 5 + 0.5, 0, 1)[..., None]
        d = np.clip(1.15 - np.hypot(self.hx - 540, self.hy - 720) / 1400, 0.25, 1)[..., None]
        fr = (bgr(hexc("5A1F8A")) * m + bgr(hexc("36125C")) * (1 - m)) * d
        return cv2.resize(fr.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)

    def ticket(self, k, t, o):
        """A numbered ticket slides out of the window, and gets torn at the door."""
        v = t - LEAD
        fr = self.border(self.wallbg(t), t)
        g, top, stub = self.ticket_g(o["key"], o["fw"], o["y"], o["film"], o["year"], o["stock"])
        p = eo(prog(k, 0, 0.38))
        x, y, z = 540, 715 + (1 - p) * 1300, 1.0 + 0.012 * k
        rot = lerp(-13, -2.2, p) + 0.5 * math.sin(t * 2)
        sh = np.zeros_like(g)
        sh[..., 3] = g[..., 3] * 0.42
        q = prog(v, o["tear"], 0.34) if "tear" in o else 0
        if q <= 0:
            fr = self.place(fr, sh, x + 14, y + 24, z, rot)
            fr = self.place(fr, g, x, y, z, rot)
            return self.sign(fr, o["sign"], t, 1470)
        e = q ** 1.6
        fr = self.place(fr, top, x - 70 * e, y - 1500 * e * e, z, rot - 14 * e)
        fr = self.place(fr, stub, x + 150 * e, y + 90 * q + 1100 * e * e, z, rot + 24 * e)
        return self.sign(fr, o["sign"], t, 1470)

    @lru_cache(None)
    def screen(self, key, fw, y):
        """Photo on the big screen, with its light spilling over the hall."""
        im = self.crop(key, SW, SH, fw, y)
        bg = np.zeros((H, W, 3), np.float32)
        bg[SY:SY + SH, SX:SX + SW] = im
        sp = cv2.resize(cv2.GaussianBlur(cv2.resize(bg, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 22), (W, H))
        return im, bgr(NIGHT) * 0.55 + sp * 0.60

    def hall(self, k, t, o):
        im, spill = self.screen(o["key"], o["fw"], o["y"])
        fl = 1 + 0.03 * math.sin(t * 41) - 0.35 * (1 - prog(k, 0, 0.10))
        fr = spill * fl
        z = 1.0 + 0.022 * k + 0.07 * (1 - eo(prog(k, 0, 0.28)))
        A = np.float32([[z, 0, SW / 2 * (1 - z)], [0, z, o["y"] * (1 - z)]])
        if o.get("pan"):                                        # slide across to the glasses on his back collar
            wide = self.crop(o["key"], 1500, SH, o["fw"], o["y"])
            im, A = wide, A.copy()
            A[0, 2] -= lerp(120, 470, smooth(prog(k, 0.12, 0.6))) * z
        fr[SY:SY + SH, SX:SX + SW] = cv2.warpAffine(im, A, (SW, SH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * fl
        fr = self.border(fr, t, SX - 10, SY - 10, SW + 20, SH + 20, 24)
        b = np.clip(1 - np.abs(self.hx - 540) / np.maximum(30, (1950 - self.hy) * 0.62), 0, 1) * np.clip((self.hy - 1150) / 700, 0, 1)
        fr = fr + cv2.resize((b * 0.30).astype(np.float32), (W, H))[..., None] * bgr((0.75, 0.80, 1.0))
        fr = self.crowd(fr, t, o["hype"] * eo(prog(k, 0, 0.3)))
        if o.get("confetti"):
            fr = self.confetti(fr, max(0, t - LEAD - min(o["sign"][0], 99)), 90, 6, o.get("face", (540, 560, 330)))
        return self.sign(fr, o["sign"], t, 1420)

    def full(self, k, t, o):
        """Full-bleed picture in a ring of bulbs. hush: the house goes dark but for one lamp."""
        b, _ = self.layers(o["key"], o["fw"], o["x"], o["y"])
        fr = self.warp(b, 1.0 + 0.035 * k + 0.08 * (1 - eo(prog(k, 0, 0.3))), cy=o["y"])
        fr = fr * (1 - 0.80 * smooth(np.clip((self.yy - 1130) / 430, 0, 1)))[..., None]
        hush = o.get("hush")
        if o.get("rain"):
            fr = self.rain(fr * 0.86, t)
        if hush:
            q = eo(prog(k, 0.05, 0.25))
            fr = fr * (1 - q * 0.80 * (1 - self.lamp_at(o["x"] - 20, o["y"] + 210, 640)))
        fr = self.border(fr, t, on=1 - 0.95 * eo(prog(k, 0.05, 0.25)) if hush else 1.0)
        return self.sign(fr, o["sign"], t, 1440)

    def parting(self, k, t, o):
        """The famous middle parting: the picture itself parts down the line."""
        im = self.crop(o["key"], W, 1330, 640, 620)
        fr = self.wallbg(t) * 0.7
        d = round(36 * back(prog(k, 0.10, 0.35)))
        z = 1.0 + 0.03 * k
        im = cv2.warpAffine(im, np.float32([[z, 0, 540 * (1 - z)], [0, z, 620 * (1 - z)]]), (W, 1330), flags=cv2.INTER_LINEAR)
        up = 40
        fr[up:up + 1330, 0:540 - d] = im[:, d:540]
        fr[up + 26:up + 26 + 1304, 540 + d:] = im[:1304, 540:W - d]
        s, c = self.ctx()
        for w, a in ((60, 0.10), (34, 0.20), (15, 0.9), (6, 1)):
            c.set_source_rgba(*(CREAM if w == 6 else TEAL), a)
            c.set_line_width(w)
            c.move_to(540, 40)
            c.line_to(540, 40 + 1330 * eo(prog(k, 0, 0.25)))
            c.stroke()
        fr = self.over(fr, s)
        fr = fr * (1 - 0.8 * smooth(np.clip((self.yy - 1130) / 300, 0, 1)))[..., None]
        return self.sign(self.border(fr, t), o["sign"], t, 1470)

    def wall(self, k, t, o):
        """A street wall pasted with the same boy, over and over."""
        fr = np.ones((H, W, 3), np.float32) * bgr(hexc("2B1240"))
        z = 1.25 - 0.25 * eo(prog(k, 0, 0.6))
        n = 0
        for j in range(4):
            for i in range(3):
                p = prog(k, 0.035 * n, 0.14)
                n += 1
                if p <= 0:
                    continue
                r = np.random.default_rng(n * 5)
                g = self.poster(o["keys"][(i + 2 * j + j // 2) % 4], n % 3)
                x, y = 190 + i * 350, 200 + j * 470 - 60 * k
                fr = self.place(fr, g, 540 + (x - 540) * z, 800 + (y - 800) * z, z * lerp(1.3, 1.0, eo(p)), r.uniform(-4, 4), p)
        fr = fr * (1 - 0.8 * smooth(np.clip((self.yy - 1150) / 300, 0, 1)))[..., None]
        return self.sign(self.border(fr, t), o["sign"], t, 1470)

    @lru_cache(None)
    def poster(self, key, c):
        g = np.ones((490, 372, 4), np.float32)
        g[..., :3] = bgr(hexc(("FFF3DA", "FFD36B", "8FD8D2")[c]))
        g[14:476, 14:358, :3] = self.crop(key, 344, 462, 170, 190)
        return g

    @lru_cache(None)
    def stone_g(self):
        """Oval of firoza: turquoise with dark matrix veins, in a silver bezel, on silver links."""
        s, c = self.ctx()
        for i in range(-1, 8):                                  # chain
            for sd in (-1, 1):
                x = 540 + sd * (430 + i * 104)
                y = 700 + ((x - 540) / 540) ** 2 * 70
                c.save()
                c.translate(x, y)
                c.rotate(sd * (0.13 + 0.05 * i) + (0.5 if i % 2 else -0.3))
                c.scale(1.45, 0.86)
                g = cairo.LinearGradient(0, -60, 0, 60)
                for q, v in ((0, 1.0), (0.35, 0.62), (0.55, 0.95), (1, 0.34)):
                    g.add_color_stop_rgb(q, v, v, v * 1.04)
                c.set_source(g)
                c.set_line_width(25)
                c.arc(0, 0, 45, 0, 7)
                c.stroke()
                c.restore()
        ch = self.rgba(s)
        x, y = (self.xx - 540) / 350, (self.yy - 700) / 470
        d = np.sqrt(x * x + y * y)
        r = np.random.default_rng(17)
        n = sum(cv2.resize(r.normal(0, 1, (H // q, W // q)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * a for q, a in ((160, 1.0), (70, 0.55), (30, 0.28)))
        vein = np.clip(1 - np.abs(n) / 0.075, 0, 1) ** 0.8 * 0.75
        tint = np.clip(0.5 + 0.16 * cv2.GaussianBlur(n, (0, 0), 20), 0, 1)[..., None]
        st = bgr(hexc("0B8F96")) * (1 - tint) + bgr(hexc("4FE0D6")) * tint
        st = st * (1 - vein[..., None]) + bgr(hexc("2A2018")) * vein[..., None]
        dome = np.clip(1.12 - d * 0.55 - 0.25 * (x + y), 0.3, 1.25)[..., None]
        hi = np.exp(-(((x + 0.38) / 0.22) ** 2 + ((y + 0.52) / 0.13) ** 2))[..., None]
        st = st * dome + hi * 0.75
        al = np.clip((1 - d) * 300, 0, 1)[..., None]
        bz = np.clip((1.13 - d) * 300, 0, 1)[..., None]
        ring = 0.45 + 0.5 * np.clip(np.sin(np.arctan2(y, x) * 2 + 2.2) * 0.8 + np.sin((d - 1) * 45) * 0.5, -0.7, 1)[..., None]
        ring = ring * np.float32([1.05, 1.0, 0.98])
        out = ch[..., :3], ch[..., 3:]
        rgb = out[0] * (1 - bz) + ring * bz
        a = out[1] * (1 - bz) + bz
        rgb = rgb * (1 - al) + st * al
        return np.dstack([rgb, a]).astype(np.float32), al

    def stone(self, k, t, o):
        g, al = self.stone_g()
        fr = self.wallbg(t) * 0.75
        if o["key"]:
            q = smooth(prog(k, 0.12, 0.3))
            im = np.zeros((H, W, 3), np.float32)
            im[150:1250] = self.crop(o["key"], W, 1100, 330, 500)
            sea = im * 1.02 + bgr(TEAL) * 0.05
            m = al * q
            g = np.dstack([g[..., :3] * (1 - m) + (sea * 0.92 + g[..., :3] * 0.10) * m, g[..., 3:]])
        z = lerp(1.7, 1.0, eo(prog(k, 0, 0.5))) * (1 + 0.02 * k)
        g = g.astype(np.float32)
        sh = np.zeros((H, W, 4), np.float32)
        sh[..., 3] = cv2.resize(cv2.GaussianBlur(cv2.resize(g[..., 3], (W // 4, H // 4)), (0, 0), 8), (W, H)) * 0.55
        r = (1 - eo(prog(k, 0, 0.6))) * -16
        fr = self.place(fr, sh, 550, 990, z, r)
        fr = self.place(fr, g, 540, 960, z, r)
        gl = (k * 1.1 - 0.15) * 1900 - 500                      # travelling glint
        band = np.exp(-((self.xx + (self.yy - 700) * 0.5 - gl) / 55) ** 2)[..., None]
        fr = fr + band * 0.35 * al
        return self.sign(self.border(fr, t), o["sign"], t, 1470)

    @lru_cache(None)
    def aviator_g(self, keys):
        s, c = self.ctx()
        m, d = self.ctx()

        def lens(cx, sd):
            for q in (c, d):
                q.save()
                q.translate(cx, 660)
                q.scale(sd * 1.0, 1.0)
                q.new_path()
                q.move_to(-226, -190)
                q.curve_to(-120, -232, 130, -226, 214, -176)
                q.curve_to(252, -60, 206, 170, 40, 262)
                q.curve_to(-90, 316, -222, 190, -246, -20)
                q.curve_to(-256, -110, -250, -170, -226, -190)
                q.close_path()
                q.restore()
        for cx, sd in ((278, -1), (802, 1)):
            lens(cx, sd)
            d.fill()
            c.set_source_rgb(*hexc("5E3B08"))
            c.set_line_width(30)
            c.stroke_preserve()
            c.set_source_rgb(*hexc("F4C65A"))
            c.set_line_width(20)
            c.stroke_preserve()
            c.set_source_rgb(*hexc("FFF0C0"))
            c.set_line_width(5)
            c.stroke()
        for y0, y1, w in ((480, 440, 18), (560, 520, 22)):      # bridges
            c.move_to(470, y0 + 20)
            c.curve_to(500, y1, 580, y1, 610, y0 + 20)
            for ww, col in ((w + 9, "5E3B08"), (w, "F4C65A"), (5, "FFF0C0")):
                c.set_source_rgb(*hexc(col))
                c.set_line_width(ww)
                c.stroke_preserve()
            c.new_path()
        f, a = self.rgba(s), self.rgba(m)[..., 3:]
        im = np.zeros((H, W, 3), np.float32)
        for i, key in enumerate(keys):
            im[380:980, i * 540:(i + 1) * 540] = self.crop(key, 540, 600, 230, 260)
        return f, a, im

    def aviator(self, k, t, o):
        """Chulbul's glasses, with him in both lenses."""
        f, a, im = self.aviator_g(o["keys"])
        fr = self.wallbg(t)
        gl = (k * 1.7 - 0.1) * 1700 - 200
        band = np.exp(-((self.xx + (self.yy - 660) * 0.6 - gl) / 60) ** 2)[..., None]
        g = np.dstack([(im + band * 0.7) * a, a])
        g = g * (1 - f[..., 3:]) + f
        p = back(prog(k, 0, 0.32))
        sh = np.zeros_like(g)
        sh[..., 3] = np.maximum(a[..., 0], f[..., 3]) * 0.4
        z, r = lerp(1.6, 1.0, p) * (1 + 0.03 * k), (1 - p) * 18 - 2
        fr = self.place(fr, sh.astype(np.float32), 552, 1080 - (1 - p) * 700, z, r)
        fr = self.place(fr, g.astype(np.float32), 540, 1040 - (1 - p) * 700, z, r)
        return self.sign(self.border(fr, t), o["sign"], t, 1390)

    def curtain(self, fr, t, p):
        """Turquoise velvet parting from the middle, p 0 shut to 1 open."""
        w = lerp(556, 88, p) + 10 * math.sin(t * 2) * p
        x = np.arange(W, dtype=np.float32)
        d = np.minimum(x, W - 1 - x)
        yy = self.yy[:, :1]
        hem = w + 16 * p * np.sin(yy / 260 + t * 2)
        u = d[None] / hem
        fold = 0.52 + 0.34 * np.sin(u * 34 + 0.6 * np.sin(yy / 420)) + 0.12 * np.sin(u * 79 + 1)
        fold = fold * np.clip(1.15 - yy / 2600, 0.4, 1)
        col = bgr(hexc("0C8F8C")) * fold[..., None] * 1.5 + 0.10 * np.clip(fold - 0.7, 0, 1)[..., None]
        m = np.clip((hem - d[None]) / 2 + 0.5, 0, 1)[..., None]
        shd = np.clip(1 - (d[None] - hem) / 60, 0, 1)[..., None] * 0.5
        return (fr * (1 - shd)) * (1 - m) + col * m

    def stage(self, k, t, o):
        """Curtain up."""
        b, _ = self.layers(o["key"], o["fw"], 540, o["y"] + 90)
        fr = self.warp(b, 1.0 + 0.04 * k + 0.10 * (1 - eo(prog(k, 0, 0.45))), cy=o["y"])
        fr = fr * (1 - 0.8 * smooth(np.clip((self.yy - 1130) / 430, 0, 1)))[..., None]
        fr = self.curtain(fr, t, eo(prog(k, 0.02, 0.5))).astype(np.float32)
        return self.sign(self.border(fr, t), o["sign"], t, 1440)

    def strip(self, k, t, o):
        """A reel of film races through the gate."""
        n = len(o["keys"])
        fr = np.ones((H, W, 3), np.float32) * bgr(INK)
        off = 3300 * eo(prog(k, -0.05, 0.95)) + 40 * k
        for i in range(-1, 9):
            y = 60 + i * 700 - off % 700
            j = int(off // 700) + i
            if y > H or y < -700:
                continue
            c = self.crop(o["keys"][j % n], 760, 660, 220, 300)
            a, b = max(0, int(y)), min(H, int(y) + 660)
            if b > a:
                fr[a:b, 160:920] = c[a - int(y):b - int(y)]
        s, c = self.ctx()
        for i in range(-1, 18):
            y = i * 117 - off % 117 + 20
            for x in (48, 972):
                self.rr(c, x, y, 62, 74, 14)
        c.set_source_rgb(*bgr(CREAM)[::-1])
        c.fill()
        fr = self.over(fr, s)
        bl = int(60 * (1 - prog(k, 0.1, 0.6)))                  # speed blur
        if bl > 2:
            fr = cv2.blur(fr, (1, bl))
        fr = fr * (1 - 0.8 * smooth(np.clip((self.yy - 1130) / 330, 0, 1)))[..., None]
        return self.sign(fr, o["sign"], t, 1440)

    @lru_cache(None)
    def mark(self):
        """FORMA mark as a round marquee."""
        n, R = 860, 340
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        c = cairo.Context(s)
        for r, col in ((R + 26, INK), (R + 18, hexc("7C1238")), (R - 18, INK), (R - 24, PLUM)):
            c.arc(n / 2, n / 2, r, 0, 7)
            c.set_source_rgb(*col)
            c.fill()
        z = 380 / 463
        c.save()
        c.translate(n / 2 - 172 * z, n / 2 - 231 * z)
        c.scale(z, z)
        c.set_source_rgb(*CREAM)
        for q in ((0, 0, 109, 463), (0, 0, 352, 93), (0, 182, 306, 93)):
            c.rectangle(*q)
        c.fill()
        c.set_source_rgb(*SUN)
        c.arc(281, 414, 50, 0, 7)
        c.fill()
        c.restore()
        pts = [(n / 2 + R * math.cos(i * 2 * math.pi / 48), n / 2 + R * math.sin(i * 2 * math.pi / 48)) for i in range(48)]
        return self.rgba(s), self.bulbs(pts, n, n, 9)

    def finale(self, k, t, o):
        """Everyone out on the street for one name; then the house lights spell whose edit it is."""
        q = k - 2.1
        fr = self.fairy(self.night(t), t)
        g = self.sticker(o["key"], o["h"], 15, CREAM)
        p = back(prog(k, 0, 0.4))
        out = prog(q, -0.12, 0.42) ** 2
        fr = self.place(fr, g, 540, o["y"] + (1 - p) * 300 + 1900 * out, 1 + 0.012 * k, 1.0 * math.sin(t * 1.5))
        fr = fr * (1 - 0.72 * smooth(np.clip((self.yy - 1180) / 330, 0, 1)))[..., None]
        fr = self.crowd(fr, t, 1.0 if q < 0.2 else 0.6, PINK)
        fr = self.confetti(fr, k, 120, 9, face=(620, 500, 290) if q < 0.3 else None)
        if q < 0:
            return self.sign(fr, (37.36, "BHAI!", PINK, 420), t, 1400)
        m, ph = self.mark()
        l = m.copy()
        n = int(t * 8)
        for i, b in enumerate(ph):
            on = (0.35 if (n + i) % 3 == 0 else 1.0) * prog(q, 0.25, 0.1)
            l = l * (1 - b[..., 3:] * on) + b * on
        fr = self.place(fr, l, 540, 720, 1.0 * back(prog(q, 0.05, 0.4)))
        fr = self.confetti(fr, max(0, q - 0.1), 80, 12) if q > 0.1 else fr
        return self.sign(fr, (39.85, "A FORMA EDIT", TEAL, 170), t, 1330)

    # ---------------------------------------------------------------- captions
    def meter(self, fr, t):
        return fr

    def caption(self, fr, t):
        for i, ch in enumerate(self.chunks):
            end = min(self.chunks[i + 1][0]["start"] if i + 1 < len(self.chunks) else 1e9, ch[-1]["end"] + 0.35)
            if not ch[0]["start"] - 0.05 <= t < end - 0.05:
                continue
            s, c = self.ctx()
            tx = [w["word"].rstrip(".,") for w in ch]
            tx[0] = tx[0][:1].upper() + tx[0][1:]
            ws = [self.width(c, x, 72, CAP).x_advance for x in tx]
            f = min(1, 900 / (sum(ws) + 24 * (len(ws) - 1)))
            x, y = W / 2 - (sum(ws) + 24 * (len(ws) - 1)) * f / 2, 1648
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            for a, w, q in zip(tx, ch, ws):
                p = prog(t, w["start"] - 0.05, 0.12)
                live = p > 0 and t < w["end"] + 0.08
                self.width(c, a, 72 * f, CAP)
                c.move_to(x, y)
                c.text_path(a)
                c.set_source_rgba(*INK, 0.85)
                c.set_line_width(14)
                c.stroke_preserve()
                c.set_source_rgba(*(hexc("4FE8DE") if live else CREAM), 0.5 + 0.5 * p)
                c.fill()
                x += (q + 24) * f
            return self.over(fr, s)
        return fr


if __name__ == "__main__":
    rz.Reel, rz.LEAD, rz.TAIL, rz.OUT = Reel, LEAD, TAIL, "salman_bhai.mp4"
    rz.main()
