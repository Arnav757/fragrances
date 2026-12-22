"""KHILADI: an Akshay Kumar FORMA edit styled as hand-painted 90s film posters. 9:16, Hinglish voice, no music.

    python studio/reels/akshay_edit.py studio/work/akshay                  # full render -> render/akshay_khiladi.mp4
    python studio/reels/akshay_edit.py studio/work/akshay --stills 1 5 12  # PNG stills

Inputs in <work>: src/NN.*, img/NN.png + img/NN_cut.png (lib/photoprep.py), voice/{narration.wav,words.json} (lib/hinglish.py).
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
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, LEAD, TAIL = 1080, 1920, 30, 1.0, 3.2
hexc = lambda s: tuple(int(s[i:i + 2], 16) / 255 for i in (0, 2, 4))
RED, GOLD, TEAL, CREAM, INK, PINK, SKY = map(hexc, ("D62A1E", "F7A81B", "0E7C7B", "FFF1D6", "1B1214", "E8447A", "5BB8D4"))
TITLE, CAP = "Bowlby One", "Passion One"
FONTS = Path.home() / ".local/share/fonts/studio"
SLAB = 1405
FACE = {"01": (425, 494, 495), "02": (457, 503, 479), "03": (457, 516, 412), "04": (265, 590, 485), "05": (428, 123, 56),
        "06": (399, 342, 302), "07": (350, 237, 222), "08": (300, 104, 69), "10": (396, 354, 302), "11": (604, 327, 293),
        "15": (840, 815, 582), "16": (591, 294, 263), "17": (401, 380, 305), "18": (389, 338, 258), "19": (368, 276, 251),
        "20": (421, 136, 110)}

clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
prog = lambda t, a, d: clamp((t - a) / d)
eo = lambda x: 1.0 if x >= 1 else 1 - 2 ** (-10 * x)
lerp = lambda a, b, x: a + (b - a) * x


def back(x):
    return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2


def surf(bgra):
    a = bgra[..., 3:].astype(np.float32) / 255
    p = np.dstack([(bgra[..., :3] * a).astype(np.uint8), bgra[..., 3]])
    p = np.ascontiguousarray(p)
    s = cairo.ImageSurface.create_for_data(p, cairo.FORMAT_ARGB32, p.shape[1], p.shape[0])
    return s


def paint_look(bgr):
    """Slight gouache feel: edge-preserving smooth, richer colour, a touch more contrast. Faces stay photographic."""
    sm = cv2.bilateralFilter(bgr, 7, 28, 7)
    x = cv2.addWeighted(bgr, 0.45, sm, 0.55, 0)
    hsv = cv2.cvtColor(x, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.16, 0, 255)
    x = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32) / 255
    x = np.clip(x + 0.10 * (x - 0.5) * (1 - np.abs(2 * x - 1)) * 2, 0, 1)
    return (x * 255).astype(np.uint8)


class Reel:
    def __init__(self, work):
        self.w = work
        self.words = json.loads((work / "voice/words.json").read_text())
        for x in self.words:
            x["start"] += LEAD
            x["end"] += LEAD
        self.T = self.words[-1]["end"] + TAIL
        self.srcw = {f.stem: cv2.imread(str(f)).shape[1] for f in (work / "src").glob("*.*")}
        self.chunks = self.make_chunks()
        r = np.random.default_rng(3)
        n = [cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8) for _ in range(3)]
        fib = cv2.resize(r.normal(0, 1, (H // 6, W // 6)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        vig = 1 - 0.20 * np.clip(((xx / W - 0.5) ** 2 * 1.5 + (yy / H - 0.5) ** 2 * 1.5) * 1.6, 0, 1)
        self.tex = [((vig + 0.045 * k + 0.010 * fib) * 255).clip(0, 290).astype(np.float32)[..., None] / 255 for k in n]
        S = [
            (0.0, self.s_kick), (2.31, self.s_bangkok), (4.02, self.s_chalk), (5.82, self.s_nineties), (8.0, self.s_hair),
            (9.43, self.s_leather), (11.23, self.s_wall), (13.90, self.s_khiladi), (14.75, self.s_trio), (16.2, self.s_turban),
            (17.75, self.s_shirt), (19.14, self.s_pose), (21.23, self.s_walk), (22.82, self.s_heli), (24.46, self.s_ranks),
            (27.94, self.s_eyes), (29.44, self.s_car), (30.96, self.s_suit), (32.45, self.s_hat), (33.83, self.s_white),
            (35.62, self.s_four), (38.24, self.s_end)]
        self.shots = [(a + LEAD if i else 0.0, f) for i, (a, f) in enumerate(S)]

    # ---------------------------------------------------------------- assets
    @lru_cache(None)
    def raw(self, k):
        im = paint_look(cv2.imread(str(self.w / f"img/{k}.png")))
        r = im.shape[1] / self.srcw[k]
        if k == "06":                                       # white scan borders
            m = int(30 * r)
            im = im[m // 3: -int(12 * r), m: -m]
        return im, r

    @lru_cache(None)
    def photo(self, k, w):
        im, _ = self.raw(k)
        h = round(im.shape[0] * w / im.shape[1])
        im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA if w < im.shape[1] else cv2.INTER_CUBIC)
        return surf(np.dstack([im, np.full((h, w), 255, np.uint8)])), w, h

    @lru_cache(None)
    def cut(self, k, fw, edge=9):
        """Cut-out scaled so the face is fw px wide, with a cream sticker edge. Returns surface, face x, face y, w, h."""
        im, r = self.raw(k)
        al = cv2.imread(str(self.w / f"img/{k}_cut.png"), cv2.IMREAD_UNCHANGED)[..., 3]
        fx, fy, f0 = (v * r for v in FACE[k])
        if k == "06":
            m = int(30 * r)
            al = al[m // 3: -int(12 * r), m: -m]
            fx, fy = fx - m, fy - m // 3
        n, lab, st, _ = cv2.connectedComponentsWithStats((al > 90).astype(np.uint8))
        if n > 2:                                           # keep the subject, drop stray specks
            big = 1 + int(np.argmax(st[1:, 4]))
            keep = cv2.dilate((lab == big).astype(np.uint8), np.ones((9, 9)))
            al = al * keep
        s = fw / f0
        w, h = round(im.shape[1] * s), round(im.shape[0] * s)
        it = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
        im, al = cv2.resize(im, (w, h), interpolation=it), cv2.resize(al, (w, h), interpolation=it)
        p = edge + 3
        im = cv2.copyMakeBorder(im, p, p, p, p, cv2.BORDER_REPLICATE)
        al = cv2.copyMakeBorder(al, p, p, p, p, cv2.BORDER_CONSTANT)
        a = al.astype(np.float32)[..., None] / 255
        ring = cv2.dilate(al, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * edge + 1,) * 2)) if edge else al
        ring = cv2.GaussianBlur(ring, (0, 0), 1.0) if edge else ring
        cream = np.array([c * 255 for c in CREAM[::-1]], np.float32)
        out = im * a + cream * (1 - a)
        return surf(np.dstack([out.astype(np.uint8), np.maximum(ring, al)])), fx * s + p, fy * s + p, w + 2 * p, h + 2 * p

    @lru_cache(None)
    def shade(self, k, fw):
        s, fx, fy, w, h = self.cut(k, fw)
        a = np.ndarray((h, w, 4), np.uint8, s.get_data())[..., 3]
        z = np.zeros((h, w, 4), np.uint8)
        z[..., 3] = a
        return surf(z)

    @lru_cache(None)
    def dots(self, col, cell=22, inv=False):
        """Halftone sheet: dots grow toward the bottom."""
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        u, v = (xx + yy) / math.sqrt(2), (xx - yy) / math.sqrt(2)
        d = np.hypot((u % cell) - cell / 2, (v % cell) - cell / 2)
        g = yy / H if not inv else 1 - yy / H
        a = np.clip((cell * 0.62 * g ** 1.3) - d + 0.5, 0, 1) * 255
        z = np.zeros((H, W, 4), np.uint8)
        z[..., :3] = [int(c * 255) for c in col[::-1]]
        z[..., 3] = a.astype(np.uint8)
        return surf(z)

    @lru_cache(None)
    def hindi(self, text, size, col):
        f = ImageFont.truetype(str(FONTS / "YatraOne-Regular.ttf"), size, layout_engine=ImageFont.Layout.RAQM)
        l, t, r, b = f.getbbox(text)
        im = Image.new("L", (r - l + 60, b - t + 60))
        ImageDraw.Draw(im).text((30 - l, 30 - t), text, font=f, fill=255)
        m = np.array(im)
        e = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
        a = m.astype(np.float32)[..., None] / 255
        rgb = np.array(col[::-1]) * 255 * a + np.array(INK[::-1]) * 255 * (1 - a)
        return surf(np.dstack([rgb.astype(np.uint8), e])), m.shape[1], m.shape[0]

    # ---------------------------------------------------------------- drawing
    def bg(self, c, base, ray, t, cx=W / 2, cy=760, dot=None):
        c.set_source_rgb(*base)
        c.paint()
        c.set_source_rgb(*ray)
        n, a0 = 18, t * 0.16
        for i in range(n):
            a = a0 + i * 2 * math.pi / n
            c.move_to(cx, cy)
            c.line_to(cx + 2400 * math.cos(a), cy + 2400 * math.sin(a))
            c.line_to(cx + 2400 * math.cos(a + math.pi / n), cy + 2400 * math.sin(a + math.pi / n))
            c.close_path()
        c.fill()
        if dot:
            c.set_source_surface(self.dots(dot), 0, 0)
            c.paint_with_alpha(0.55)

    def slab(self, c, col=INK, k=1.0):
        y = SLAB + 520 * (1 - eo(prog(k, 0, 0.25)))
        for off, cc in ((-16, CREAM), (0, col)):
            c.set_source_rgb(*cc)
            c.move_to(0, H)
            for i in range(28):
                c.line_to(i * 40, y + off + 13 * math.sin(i * 2.1) + 8 * math.sin(i * 5.3))
            c.line_to(W, H)
            c.close_path()
            c.fill()

    def width(self, c, s, size, font=TITLE):
        c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if font == CAP else cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size)
        return c.text_extents(s)

    def title(self, c, s, y, k, col=GOLD, col2=None, ext=INK, wmax=990, size=None, x=W / 2, rot=-0.045, depth=20, slam=True):
        """Extruded film-title lettering, slamming in from large. y is the vertical centre."""
        if k < 0:
            return
        sz = size or 100 * wmax / self.width(c, s, 100).width
        sz = min(sz, 430)
        e = self.width(c, s, sz)
        z = lerp(2.6, 1, eo(prog(k, 0, 0.22))) if slam else 1
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(z, z)
        ox, oy = -e.width / 2 - e.x_bearing, -e.height / 2 - e.y_bearing
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.move_to(ox, oy)
        c.text_path(s)
        path = c.copy_path()
        c.new_path()
        c.set_source_rgb(*ext)
        for d in range(depth, -1, -2):
            c.save()
            c.translate(d * 0.7, d)
            c.append_path(path)
            c.set_line_width(sz * 0.085)
            c.stroke_preserve()
            c.fill()
            c.restore()
        c.append_path(path)
        c.set_source_rgb(*CREAM)
        c.set_line_width(sz * 0.045)
        c.stroke()
        g = cairo.LinearGradient(0, -e.height / 2, 0, e.height / 2)
        g.add_color_stop_rgb(0, *col)
        g.add_color_stop_rgb(0.5, *col)
        g.add_color_stop_rgb(0.52, *(col2 or col))
        g.add_color_stop_rgb(1, *(col2 or col))
        c.append_path(path)
        c.set_source(g)
        c.fill()
        c.restore()

    def tag(self, c, s, x, y, k, col=RED, fg=CREAM, size=58, rot=0.04):
        if k < 0:
            return
        z = back(prog(k, 0, 0.25))
        e = self.width(c, s, size, CAP)
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(z, z)
        for d, cc in ((9, INK), (0, col)):
            c.set_source_rgb(*cc)
            c.rectangle(-e.width / 2 - 28 + d, -size * 0.62 + d, e.width + 56, size * 1.24)
            c.fill()
        c.set_source_rgb(*fg)
        c.move_to(-e.width / 2 - e.x_bearing, size * 0.31)
        c.show_text(s)
        c.restore()

    def stamp_hi(self, c, s, size, x, y, k, col=GOLD, rot=-0.06):
        if k < 0:
            return
        sf, w, h = self.hindi(s, size, col)
        z = lerp(1.9, 1, eo(prog(k, 0, 0.2)))
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(z, z)
        c.set_source_surface(sf, -w / 2, -h / 2)
        c.paint_with_alpha(prog(k, 0, 0.06))
        c.restore()

    def figure(self, c, key, fw, x, k, bottom=1440, y=None, frm=(0, 500), rot=0.0, drift=0.025, shadow=18, dur=0.35):
        """Cut-out hero: slides in from `frm`, then drifts slowly. Without y its bottom edge sits behind the slab."""
        s, fx, fy, w, h = self.cut(key, fw)
        cy = y if y is not None else bottom - (h - fy)
        p = eo(prog(k, 0, dur))
        z = 1 + drift * clamp(k / 3)
        c.save()
        c.translate(x + frm[0] * (1 - p), cy + frm[1] * (1 - p))
        c.rotate(rot)
        c.scale(z, z)
        if shadow:
            c.set_source_surface(self.shade(key, fw), -fx + shadow, -fy + shadow)
            c.paint_with_alpha(0.32)
        c.set_source_surface(s, -fx, -fy)
        c.paint()
        c.restore()

    def popout(self, c, key, w, x, y, k, col, dot=INK, top=0.2, rot=-0.02, frm=(0, 700), z0=0.03):
        """Colour panel with the subject breaking out over the top edge. (x, y) is the panel centre; w its width."""
        fw = round(FACE[key][2] * w / self.srcw[key])
        s, fx, fy, cw, ch = self.cut(key, fw, 7)
        p = eo(prog(k, 0, 0.35))
        c.save()
        c.translate(x + frm[0] * (1 - p), y + frm[1] * (1 - p))
        c.rotate(rot + 0.10 * (1 - p))
        z = 1 + z0 * clamp(k / 3)
        c.scale(z, z)
        t0 = -ch / 2 + ch * top
        hh = ch / 2 - 10 - t0
        for d, cc, m in ((20, INK, 18), (0, CREAM, 18), (0, col, 0)):
            c.set_source_rgb(*cc)
            c.rectangle(-cw / 2 + 10 - m + d, t0 - m + d, cw - 20 + 2 * m, hh + 2 * m)
            c.fill()
        c.save()
        c.rectangle(-cw / 2 + 10, t0, cw - 20, hh)
        c.clip()
        c.set_source_surface(self.dots(dot), -W / 2, -H + ch / 2 + 260)
        c.paint_with_alpha(0.35)
        c.restore()
        c.rectangle(-cw / 2 + 10, -ch / 2 - 40, cw - 20, ch + 30)
        c.clip()
        c.set_source_surface(s, -cw / 2, -ch / 2)
        c.paint()
        c.restore()

    def prnt(self, c, key, w, x, y, k, rot=0.0, frm=(0, 900), crop=None, border=18, dur=0.32, z0=0.03):
        """Whole photo as a pasted poster. crop=(top, bottom) fractions."""
        s, pw, ph = self.photo(key, w)
        a, b = crop or (0, 1)
        h = ph * (b - a)
        p = eo(prog(k, 0, dur))
        c.save()
        c.translate(x + frm[0] * (1 - p), y + frm[1] * (1 - p))
        c.rotate(rot + 0.14 * (1 - p))
        z = 1 + z0 * clamp(k / 3)
        c.scale(z, z)
        for d, cc, al in ((18, INK, 0.45), (0, CREAM, 1)):
            c.set_source_rgba(*cc, al)
            c.rectangle(-pw / 2 - border + d, -h / 2 - border + d, pw + 2 * border, h + 2 * border)
            c.fill()
        c.rectangle(-pw / 2, -h / 2, pw, h)
        c.clip()
        c.set_source_surface(s, -pw / 2, -h / 2 - a * ph)
        c.paint()
        c.restore()

    def burst(self, c, x, y, r, k, col=CREAM, col2=RED, n=16, seed=1):
        """Comic impact star."""
        if k < 0:
            return
        z = back(prog(k, 0, 0.22))
        for m, cc in ((1.0, INK), (0.93, col2), (0.72, col)):
            c.set_source_rgb(*cc)
            for i in range(2 * n):
                a = i * math.pi / n + 0.03 * math.sin(k * 9)
                q = r * m * z * ((1.0 + 0.16 * math.sin(i * 7.3 + seed)) if i % 2 == 0 else 0.66)
                c.line_to(x + q * math.cos(a), y + q * math.sin(a))
            c.close_path()
            c.fill()

    def specks(self, c, t, col, n=70, up=True, seed=5, big=7):
        r = np.random.default_rng(seed)
        X, Y, R, V = r.uniform(0, W, n), r.uniform(0, H, n), r.uniform(1.5, big, n), r.uniform(120, 420, n)
        for x, y, q, v in zip(X, Y, R, V):
            yy = (y - v * t) % H if up else (y + v * t) % H
            c.set_source_rgba(*col, 0.35 + 0.5 * abs(math.sin(t * 5 + x)))
            c.arc(x + 26 * math.sin(t * 1.7 + y), yy, q, 0, 7)
            c.fill()

    # ---------------------------------------------------------------- shots (k = seconds since the shot began, t = reel time)
    def s_kick(self, c, k, t):
        self.bg(c, GOLD, hexc("F9BC4C"), t * (1 if k < 0.55 else 0.4), 540, 800, RED)
        hit = 0.55
        self.burst(c, 540, 830, 520, k - hit, CREAM, RED)
        self.title(c, "KHILADI", 420, k - hit - 0.05, RED, hexc("A81712"), rot=-0.06)
        p = 1 - (1 - prog(k, 0.0, hit)) ** 2
        x, y = lerp(1500, 745, p), lerp(1500, 740, p) - 160 * math.sin(math.pi * p)
        s = 1 + 0.05 * clamp((k - hit) / 2.5)
        if k < hit:                                       # motion ghosts
            for g in (3, 2, 1):
                q = 1 - (1 - prog(k - g * 0.035, 0.0, hit)) ** 2
                c.push_group()
                self.figure(c, "05", 102, lerp(1500, 745, q), 1, y=lerp(1500, 740, q) - 160 * math.sin(math.pi * q), shadow=0,
                            rot=0.5 * (1 - q), drift=0)
                c.pop_group_to_source()
                c.paint_with_alpha(0.16)
        c.save()
        c.translate(540, 830)
        c.scale(s, s)
        c.translate(-540, -830)
        self.figure(c, "05", 98, x, 1, y=y, rot=0.5 * (1 - p) - 0.04, drift=0)
        c.restore()
        self.slab(c, INK, k - 0.6)
        self.tag(c, "AKSHAY KUMAR IN", 540, 215, k - 0.8, INK, GOLD, 54, -0.05)
        self.stamp_hi(c, "खिलाड़ी", 150, 800, 1290, k - 1.15, GOLD)

    def s_bangkok(self, c, k, t):
        self.bg(c, TEAL, hexc("12908E"), t, 540, 700, INK)
        self.title(c, "BANGKOK", 300, k - 0.08, GOLD, hexc("E58A12"))
        self.popout(c, "03", 640, 540, 910, k, RED, top=0.14, rot=0.03)
        self.slab(c, INK)

    def s_chalk(self, c, k, t):
        c.set_source_rgb(*INK)
        c.paint()
        s, w, h = self.photo("19", 1080)
        z = 1.09 - 0.05 * clamp(k / 1.8)
        c.save()
        c.translate(540, 800)
        c.scale(z, z)
        c.set_source_surface(s, -540, -740)
        c.paint()
        c.restore()
        self.specks(c, t, CREAM, 90, False, big=6)
        d = 4.645 - 4.02
        self.title(c, "MARTIAL", 1050, k - d, CREAM, hexc("F2D9A4"), RED, 900, rot=-0.05)
        self.title(c, "ARTS", 1245, k - d - 0.42, GOLD, None, RED, 560, rot=-0.05)
        self.slab(c, RED)

    def s_nineties(self, c, k, t):
        self.bg(c, PINK, hexc("EF6A95"), t, 540, 700, hexc("8E1743"))
        self.title(c, "THE 90s", 270, k - 0.70, GOLD, hexc("F28C13"), wmax=900)
        self.popout(c, "01", 700, 540, 880, k, TEAL, top=0.17, rot=-0.025)
        self.slab(c, INK)

    def s_hair(self, c, k, t):
        self.bg(c, GOLD, hexc("F9BC4C"), t, 540, 700, RED)
        self.title(c, "HAIR", 290, k - 0.2, RED, hexc("A81712"), wmax=760)
        self.popout(c, "02", 720, 540, 885, k, SKY, top=0.17, rot=0.025, frm=(1100, 0))
        self.slab(c, INK)

    def s_leather(self, c, k, t):
        if k < 0.86:
            self.bg(c, INK, hexc("33211F"), t, 540, 700, RED)
            self.title(c, "LEATHER", 270, k - 0.15, CREAM, hexc("F2D9A4"), RED)
            self.prnt(c, "04", 600, 540, 1000, k, -0.03, (-1100, 0), crop=(0, 0.92))
        else:
            q = k - 0.86
            self.bg(c, RED, hexc("E4463A"), t, 540, 760, INK)
            self.title(c, "LEATHER", 270, 1, CREAM, hexc("F2D9A4"), INK, slam=False)
            self.figure(c, "06", 290, 575, q, frm=(700, 0))
        self.slab(c, INK)

    def s_wall(self, c, k, t):
        """Posters slapped on a wall, one over another."""
        c.set_source_rgb(*hexc("7A3B2A"))
        c.paint()
        c.set_source_rgba(0, 0, 0, 0.25)
        for r in range(0, 26):
            c.rectangle(0, r * 76, W, 6)
            for b in range(-1, 6):
                c.rectangle(b * 210 + (105 if r % 2 else 0), r * 76, 6, 76)
        c.fill()
        for i, (key, w, x, y, rot) in enumerate((("01", 470, 270, 360, -0.09), ("04", 420, 810, 420, 0.07), ("02", 470, 300, 1000, 0.06),
                                                 ("06", 470, 800, 1060, -0.05), ("03", 600, 540, 720, 0.03))):
            self.prnt(c, key, w, x, y, k - 0.24 * i, rot, (0, -1500), dur=0.2) if k > 0.24 * i else None
        self.slab(c, INK)
        if k > 1.28:
            self.tag(c, "EK NAAM", 540, 215, k - 1.28, RED, CREAM, 92, -0.05)

    def s_khiladi(self, c, k, t):
        self.bg(c, RED, hexc("E4463A"), t * 3, 540, 720, INK)
        self.burst(c, 540, 760, 640, k, GOLD, CREAM, 20, 4)
        self.figure(c, "06", 270, 560, k + 0.2)
        self.title(c, "KHILADI", 1230, k, GOLD, hexc("F28C13"), wmax=1000, rot=-0.05)
        self.stamp_hi(c, "खिलाड़ी", 170, 300, 260, k - 0.2, CREAM)
        self.slab(c, INK)

    def s_trio(self, c, k, t):
        self.bg(c, SKY, hexc("7CCBE2"), t, 540, 800, TEAL)
        self.title(c, "HA! HA!", 330, k - 0.35, GOLD, hexc("F28C13"), RED, 880)
        self.prnt(c, "09", 990, 540, 860, k, -0.03, (-1200, 0))
        self.tag(c, "HERA PHERI", 540, 1235, k - 0.45, RED)
        self.slab(c, INK)

    def s_turban(self, c, k, t):
        self.bg(c, PINK, hexc("EF6A95"), t, 540, 760, GOLD)
        self.title(c, "COMEDY", 300, k - 0.05, CREAM, hexc("FFDFA0"), TEAL, 940, rot=0.04)
        self.popout(c, "10", 860, 540, 995, k, TEAL, top=0.16, rot=0.02, frm=(1200, 0))
        self.slab(c, INK)

    def s_shirt(self, c, k, t):
        c.set_source_rgb(*CREAM)                          # the shirt's own print becomes the wallpaper
        c.paint()
        r = np.random.default_rng(8)
        for i in range(12):
            for j in range(8):
                x, y = j * 160 + (80 if i % 2 else 0) - 20, i * 140 + 20
                q = 62 + 12 * r.uniform(-1, 1) + 7 * math.sin(t * 5 + i + j)
                for m, cc in ((1, hexc("E8622C")), (0.68, hexc("5B2A6B")), (0.36, GOLD)):
                    c.set_source_rgb(*cc)
                    c.arc(x, y, q * m, 0, 7)
                    c.fill()
        self.prnt(c, "07", 920, 540, 880, k, -0.02)
        self.title(c, "SHIRT", 270, k - 0.2, RED, hexc("A81712"), wmax=820)
        self.slab(c, INK)

    def s_pose(self, c, k, t):
        q = k - (20.45 - 19.14)
        self.bg(c, GOLD if q < 0 else TEAL, hexc("F9BC4C") if q < 0 else hexc("12908E"), t, 540, 760, RED if q < 0 else INK)
        self.burst(c, 540, 860, 470, k if q < 0 else q, CREAM, PINK if q < 0 else RED, 18)
        self.figure(c, "08", 178, 545, k + (0.25 if q >= 0 else 0), y=640, drift=0.05)
        if q < 0:
            self.title(c, "POSE", 330, k - 0.2, RED, hexc("A81712"), wmax=760)
        else:
            self.title(c, "RAJU!", 300, q, GOLD, hexc("F28C13"), RED, 880, rot=0.05)
        self.slab(c, INK)

    def s_walk(self, c, k, t):
        c.set_source_rgb(*INK)
        c.paint()
        s, w, h = self.photo("13", 1140)
        z = 1 + 0.07 * clamp(k / 1.6)
        c.save()
        c.translate(540, 700)
        c.scale(z, z)
        c.set_source_surface(s, -567, -700)
        c.paint()
        c.restore()
        self.specks(c, t, GOLD, 60)
        self.slab(c, RED)
        self.title(c, "UNIFORM", 1290, k - 0.08, GOLD, hexc("F28C13"), wmax=940)

    def s_heli(self, c, k, t):
        self.bg(c, TEAL, hexc("12908E"), t, 540, 760, INK)
        self.prnt(c, "14", 940, 540, 860, k, 0.025, (1200, 0))
        self.title(c, "MOOD", 300, k - 0.32, GOLD, hexc("F28C13"), wmax=780)
        self.slab(c, RED)

    def s_ranks(self, c, k, t):
        """SOLDIER / COP / PILOT: each lands full height, then they stack into three strips."""
        q2, q3 = 25.75 - 24.46, 26.47 - 24.46
        if k < q2:
            self.bg(c, GOLD, hexc("F9BC4C"), t, 540, 900, RED)
            self.prnt(c, "11", 1500, 555, 950, k, -0.02, (-1300, 0), z0=0.05)
            self.title(c, "SOLDIER", 370, k, RED, hexc("A81712"))
        elif k < q3:
            self.bg(c, INK, hexc("33211F"), t, 540, 800, RED)
            self.prnt(c, "12", 840, 540, 960, k - q2, -0.02, (900, 0))
            self.title(c, "COP", 230, k - q2, GOLD, hexc("F28C13"), RED, 620)
        else:
            q = k - q3
            self.bg(c, SKY, hexc("7CCBE2"), t, 540, 800, TEAL)
            self.figure(c, "15", 330, 500, q, frm=(-700, 0))
            self.title(c, "PILOT", 1235, q - 0.05, GOLD, hexc("F28C13"), wmax=820)
        self.slab(c, INK)

    def s_eyes(self, c, k, t):
        c.set_source_rgb(*INK)
        c.paint()
        for i, (key, dy, zw) in enumerate((("11", -0.10, 1.75), ("19", -0.13, 1.75), ("04", -0.10, 1.62))):
            im, r = self.raw(key)
            fx, fy, fw = (v * r for v in FACE[key])
            pw = round(1080 * im.shape[1] / (fw * zw))
            s, w, h = self.photo(key, pw)
            sc = pw / im.shape[1]
            q = eo(prog(k, 0.12 * i, 0.3))
            y0 = 120 + i * 425
            c.save()
            c.rectangle(0, y0, W, 400)
            c.clip()
            c.translate((1 - q) * (W if i % 2 else -W) + (12 if i % 2 else -12) * k, 0)
            c.set_source_surface(s, clamp(540 - fx * sc, W + 60 - w, -60), y0 + 200 - (fy + dy * fw) * sc)
            c.paint()
            c.restore()
            c.set_source_rgba(*RED, 0.16 + 0.10 * abs(math.sin(t * 7 + i)))
            c.rectangle(0, y0, W, 400)
            c.fill()
        self.specks(c, t, GOLD, 120, big=9)
        self.slab(c, RED)
        self.title(c, "AAG", 1270, k - 0.88, GOLD, hexc("F25C13"), wmax=600)

    def s_car(self, c, k, t):
        self.bg(c, CREAM, hexc("F7E2BC"), t, 540, 760, SKY)
        self.prnt(c, "20", 960, 540, 900, k, -0.015, (0, 1200))
        self.title(c, "OFF DUTY", 270, k - 0.3, TEAL, hexc("095A59"), wmax=960)
        self.slab(c, INK)

    def s_suit(self, c, k, t):
        self.bg(c, SKY, hexc("7CCBE2"), t, 540, 700, TEAL)
        self.title(c, "CLEAN", 330, k - 0.05, CREAM, hexc("F2D9A4"), wmax=960)
        self.figure(c, "18", 232, 480, k, drift=0.04)
        self.slab(c, INK)

    def s_hat(self, c, k, t):
        self.bg(c, INK, hexc("33211F"), t, 540, 700, PINK)
        self.title(c, "SHARP", 280, k - 0.05, PINK, hexc("C42A5E"), CREAM, wmax=960)
        self.popout(c, "17", 700, 540, 880, k, GOLD, top=0.13, rot=0.02, frm=(1100, 0))
        self.slab(c, PINK)

    def s_white(self, c, k, t):
        self.bg(c, GOLD, hexc("F9BC4C"), t, 540, 700, RED)
        self.title(c, "BAS.", 330, k - 0.02, RED, hexc("A81712"), wmax=800)
        self.figure(c, "16", 210, 560, k, drift=0.05)
        self.slab(c, INK)

    def s_four(self, c, k, t):
        c.set_source_rgb(*CREAM)
        c.paint()
        at = (0.0, 36.23 - 35.62, 36.79 - 35.62, 37.35 - 35.62)
        P = (("05", 53, "FIGHTER", GOLD, RED), ("08", 88, "JOKER", PINK, INK), ("15", 170, "SOLDIER", TEAL, INK), ("18", 142, "GENTLEMAN", SKY, TEAL))
        for i, (key, fw, name, col, dt) in enumerate(P):
            q = k - at[i]
            x0, y0, w, h = 24 + (i % 2) * 522, 24 + (i // 2) * 690, 510, 672
            p = eo(prog(q, 0, 0.25))
            c.save()
            c.rectangle(x0, y0, w, h)
            c.clip()
            c.set_source_rgb(*col)
            c.paint()
            c.set_source_surface(self.dots(dt), 0, y0 + h - H)
            c.paint_with_alpha(0.6)
            s, fx, fy, cw, ch = self.cut(key, fw, 6)
            if key == "05":
                cx, cy = x0 + w * 0.82, y0 + 200
            else:
                cx, cy = x0 + w / 2, y0 + h - (ch - fy) + 6
            z = 1.0 + 0.08 * clamp(q / 2)
            c.translate(cx, cy + (1 - p) * 760)
            c.scale(z, z)
            c.set_source_surface(s, -fx, -fy)
            c.paint()
            c.restore()
            self.title(c, name, y0 + h - 78, q - 0.05, CREAM, hexc("FFDFA0"), INK, 440 if i != 1 else 370, x=x0 + w / 2, rot=-0.03, depth=12)
        self.slab(c, RED)

    def s_end(self, c, k, t):
        self.bg(c, RED, hexc("E4463A"), t, 540, 740, INK)
        self.burst(c, 540, 730, 600, k, GOLD, CREAM, 20, 4)
        self.popout(c, "01", 600, 540, 660, k, TEAL, top=0.17, rot=-0.02, z0=0.05)
        self.slab(c, INK)
        self.title(c, "KHILADI", 1180, k - 0.03, GOLD, hexc("F28C13"), wmax=1000, rot=-0.05)
        q = k - 1.75
        if q > 0:
            self.stamp_hi(c, "खिलाड़ी", 104, 178, 235, q, CREAM)
            self.mark(c, 540 - 38, 1475, 100, q - 0.1)
            a = eo(prog(q, 0.5, 0.4))
            e = self.width(c, "A FORMA EDIT", 46, CAP)
            c.set_source_rgba(*CREAM, a)
            c.move_to(540 - e.width / 2 - e.x_bearing, 1645)
            c.show_text("A FORMA EDIT")

    def mark(self, c, x, y, h, k):
        s = h / 463
        u = [eo(prog(k, d, 0.3)) for d in (0, 0.1, 0.2)]
        c.save()
        c.translate(x, y)
        c.scale(s, s)
        c.set_source_rgb(*CREAM)
        c.rectangle(0, 463 - 463 * u[0], 109, 463 * u[0])
        c.rectangle(0, 0, 109 * (u[1] > 0) + 243 * u[1], 93)
        c.rectangle(0, 182, 109 * (u[2] > 0) + 197 * u[2], 93)
        c.fill()
        c.set_source_rgb(*GOLD)
        c.arc(281, 414, 50 * back(prog(k, 0.45, 0.25)) if k > 0.45 else 0, 0, 7)
        c.fill()
        c.restore()

    # ---------------------------------------------------------------- captions
    def make_chunks(self):
        out, cur = [], []
        for i, w in enumerate(self.words):
            cur.append(w)
            nxt = self.words[i + 1]["start"] if i + 1 < len(self.words) else 1e9
            if len(cur) >= 4 or w["word"][-1] in ".,?" or nxt - w["end"] > 0.5:
                out.append(cur)
                cur = []
        return out

    def caption(self, c, t):
        for i, ch in enumerate(self.chunks):
            end = min(self.chunks[i + 1][0]["start"] if i + 1 < len(self.chunks) else 1e9, ch[-1]["end"] + 0.7)
            if not ch[0]["start"] - 0.04 <= t < end - 0.04:
                continue
            txt = [w["word"].strip(".,").upper() for w in ch]
            sz = 104
            ws = [self.width(c, s, sz, CAP).x_advance for s in txt]
            gap = 26
            tot = sum(ws) + gap * (len(ws) - 1)
            if tot > 940:
                f = 940 / tot
                sz, gap, ws, tot = sz * f, gap * f, [v * f for v in ws], 940
            x = 540 - tot / 2
            for s, w, v in zip(txt, ch, ws):
                on = t >= w["start"] - 0.04
                live = on and t < w["end"] + 0.12
                self.width(c, s, sz, CAP)
                y = 1552 - (10 * (1 - prog(t, w["start"] - 0.04, 0.12)) if on else 0)
                c.move_to(x + 5, y + 6)
                c.set_source_rgba(0, 0, 0, 0.55 if on else 0.0)
                c.show_text(s)
                c.move_to(x, y)
                c.set_source_rgba(*(GOLD if live else CREAM), 1 if on else 0.28)
                c.show_text(s)
                x += v + gap
            return

    # ---------------------------------------------------------------- frame
    def shot(self, i, t):
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        c = cairo.Context(s)
        a, f = self.shots[i]
        k = t - a
        j = 0.0 if i in (0,) else max(0.0, 1 - k / 0.22)              # impact shake on every cut
        if i == 0 and 0.55 <= k < 0.9:
            j = 1.6 * (1 - (k - 0.55) / 0.35)
        if j > 0:
            n = int(t * FPS)
            c.translate(W / 2 + 13 * j * math.sin(n * 2.4), H / 2 + 13 * j * math.cos(n * 3.1))
            c.scale(1 + 0.035 * j, 1 + 0.035 * j)
            c.translate(-W / 2, -H / 2)
        f(c, k, t)
        return s

    def frame(self, t):
        i = max(n for n, (a, _) in enumerate(self.shots) if a <= t + 1e-6)
        s = self.shot(i, t)
        c = cairo.Context(s)
        k = t - self.shots[i][0]
        if i and k < 0.20 and i in (3, 8, 12, 16, 20):                # torn-paper wipe between acts
            old = self.shot(i - 1, self.shots[i][0] - 0.01)
            p = prog(k, -1 / FPS, 0.2 + 1 / FPS) ** 1.4
            r = np.random.default_rng(i)
            xs = [lerp(W + 260, -160, p) + v for v in np.cumsum(r.uniform(-26, 26, 49))]
            for off, src in ((34, None), (0, old)):
                c.move_to(-10, -10)
                for n, x in enumerate(xs):
                    c.line_to(x + off + (n * 5 - 120) + (9 if n % 2 else 0) * bool(off), n * 40)
                c.line_to(-10, H + 10)
                c.close_path()
                if src is None:
                    c.set_source_rgb(*CREAM)
                else:
                    c.set_source_surface(src, 0, 0)
                c.fill()
        elif i and k < 0.034:
            c.set_source_rgba(*CREAM, 0.45)
            c.paint()
        self.caption(c, t)
        s.flush()
        a = np.ndarray((H, W, 4), np.uint8, s.get_data())[..., :3].astype(np.float32)
        a *= self.tex[int(t * 12) % 3]
        if t > self.T - 0.35:
            a *= clamp((self.T - t) / 0.35)
        return np.clip(a, 0, 255).astype(np.uint8)


R = None


def init(work):
    global R
    cv2.setNumThreads(1)
    R = Reel(work)


def seg(a):
    n, f0, f1, out = a
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "11", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(R.frame(f / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    return n


def still(a):
    t, out = a
    cv2.imwrite(str(out), R.frame(t))
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--stills", nargs="*", type=float)
    a = ap.parse_args()
    out = a.work / "render"
    out.mkdir(exist_ok=True)
    words = json.loads((a.work / "voice/words.json").read_text())
    T = words[-1]["end"] + LEAD + TAIL
    with Pool(4, init, (a.work,)) as pool:
        if a.stills is not None:
            pool.map(still, [(t, out / f"s_{t:05.2f}.png") for t in a.stills], chunksize=1)
            return
        N = round(T * FPS)
        cuts = list(range(0, N, 60)) + [N]
        segs = [(i, x, y, out / f"seg_{i:03d}.mp4") for i, (x, y) in enumerate(zip(cuts, cuts[1:]))]
        for n in pool.imap_unordered(seg, segs, chunksize=1):
            print("segment", n, "of", len(segs), flush=True)
    (out / "list.txt").write_text("".join(f"file '{s[3].name}'\n" for s in segs))
    d = int(LEAD * 1000)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", str(out / "list.txt"), "-i", str(a.work / "voice/narration.wav"),
                    "-filter_complex", f"[1:a]adelay={d}|{d},highpass=f=75,equalizer=f=3200:t=q:w=1.1:g=2,deesser=i=0.35,"
                    "acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,apad,loudnorm=I=-14:TP=-1.5:LRA=9,volume=1.4dB,"
                    "aresample=48000,aformat=channel_layouts=stereo[a]", "-map", "0:v", "-map", "[a]", "-t", f"{N / FPS:.3f}",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "14M", "-bufsize", "28M", "-profile:v", "high",
                    "-level", "4.2", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
                    str(out / "akshay_khiladi.mp4")], check=True)
    for s in segs:
        s[3].unlink()
    print("done", out / "akshay_khiladi.mp4")


if __name__ == "__main__":
    main()
