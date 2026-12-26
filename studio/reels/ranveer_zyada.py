"""ZYADA (too much): a Ranveer Singh FORMA edit. Die-cut stickers, clashing prints, ransom-note type, a meter that breaks. 9:16, Hinglish voice, no music.

    python studio/reels/ranveer_zyada.py studio/work/ranveer2                 # full render -> render/ranveer_zyada.mp4
    python studio/reels/ranveer_zyada.py studio/work/ranveer2 --stills 1 5 12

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
import hrithik_edit as hr
from ajay_edit import FPS, H, W, clamp, eo, lerp, prog, smooth
from hrithik_edit import back

LEAD, TAIL = 0.35, 3.5
hexc, bgr = base.hexc, base.bgr
MAGENTA, TANG, SUN, JADE, PLUM, CREAM, INK, SKYB, RED, BABY = map(hexc, (
    "F0148C", "FF7A1A", "FFD21F", "00A66F", "4B1E8C", "FFF6E3", "140C1C", "27A8F0", "E3142D", "FFB3D9"))
CAP = "Archivo Black"
FONTS = ("Rubik Mono One", "Chango", "Shrikhand", "Ultra", "Archivo Black", "Abril Fatface", "Bungee", "Titan One", "Dela Gothic One", "Righteous")
PAIRS = ((MAGENTA, SUN), (SUN, INK), (CREAM, RED), (JADE, CREAM), (INK, CREAM), (SKYB, INK), (TANG, PLUM), (PLUM, BABY), (BABY, MAGENTA), (RED, CREAM))
OUT = "ranveer_zyada.mp4"


class Reel(hr.Reel):
    def __init__(self, work):
        base.Reel.__init__(self, work)
        for x in self.words:
            x["start"] += LEAD - base.LEAD
            x["end"] += LEAD - base.LEAD
        self.T = self.words[-1]["end"] + TAIL
        self.chunks = self.make_chunks()
        self.hx, self.hy = np.meshgrid(np.arange(0, W, 2, np.float32), np.arange(0, H, 2, np.float32))
        self.leo = self.leopard()
        K = lambda key, h, pat, c1, c2, word=None, at=None, **k: (self.look, dict(key=key, h=h, pat=pat, c=(c1, c2), word=word, at=at, **k))
        F = lambda key, fw, x, y, pat, c1, c2, word=None, at=None, **k: (self.role, dict(key=key, fw=fw, x=x, y=y, pat=pat, c=(c1, c2), word=word, at=at, **k))
        S = [
            (-LEAD, *K("01", 1120, "swirl", TANG, PLUM, "ZYADA", 1.60)),
            (2.70, *K("28", 1080, "stripe", RED, hexc("B80D22"), "GALAT!", 2.77, half=1, slam=1)),
            (3.62, self.pile, dict(order=("08", "04", "02", "06", "07", "03", "09", "10", "05", "01"), step=0.085, words=((3.81, "BAHUT"), (4.09, "ZYADA!")), off=0)),
            (4.86, self.ads, {}),
            (9.42, self.nametag, {}),
            (10.90, *F("14", 540, 560, 530, "bulbs", RED, SUN, "BAARAAT", 11.80, label="Band Baaja Baaraat")),
            (12.62, self.parade, {}),
            (14.84, *K("12", 1230, "leo", SUN, INK, "KAPDE", 14.87, half=1)),
            (16.10, *K("03", 1110, "zig", MAGENTA, JADE, "PRINT", 16.14)),
            (16.56, *K("11", 1220, "check", JADE, CREAM, "PE PRINT", 16.58, half=1)),
            (17.32, *K("02", 1120, "dots", SUN, SKYB, "RANG", 17.36)),
            (17.72, *F("27", 390, 540, 475, "swirl", MAGENTA, SUN, "PE RANG", 17.74)),
            (18.52, *K("07", 1120, "ging", BABY, MAGENTA, "PINK", 18.56)),
            (19.22, *K("04", 1120, "stripe", SUN, RED, "DHAARIYAN", 19.26)),
            (20.32, self.pile, dict(order=("10", "31", "32", "08", "05", "03", "04", "07", "06", "02"), step=0.06, words=((20.38, "SAB"), (20.75, "SAATH!")), off=3)),
            (21.34, self.camera, {}),
            (24.62, *F("18", 480, 540, 600, "zig", TANG, CREAM)),
            (25.02, *F("17", 330, 540, 520, "zig", TANG, CREAM, "BAJIRAO", 25.02)),
            (25.68, *F("20", 500, 540, 495, "leo", hexc("8A5A2B"), INK, "KHILJI", 25.71)),
            (26.20, *F("21", 520, 560, 560, "leo", hexc("8A5A2B"), INK, "KHILJI", 0)),
            (26.66, *F("22", 430, 480, 440, "stripe", INK, SUN, "SIMMBA", 26.69)),
            (27.50, *F("23", 420, 540, 480, "stripe", SKYB, CREAM, "KAPIL DEV", 27.54)),
            (28.62, *F("24", 340, 540, 620, "check", RED, INK, "DHURANDHAR", 28.68)),
            (29.10, *F("25", 500, 540, 640, "check", RED, INK, "DHURANDHAR", 0)),
            (29.62, self.slot, {}),
            (31.00, self.volume, {}),
            (32.74, *K("05", 1190, "dots", TANG, CREAM, "HAAN", 32.91)),
            (33.54, *K("09", 1130, "swirl", MAGENTA, SUN, "RANVEER", 33.57)),
            (34.28, self.pile, dict(order=("07", "02", "31", "04", "10", "05", "08", "03", "09", "06", "01"), step=0.05, words=((34.31, "ZYADA"),), off=6)),
            (35.34, self.kam, {}),
            (36.34, *K("32", 1120, "leo", MAGENTA, INK, "MAZA!", 36.38)),
            (37.62, self.finale, {})]
        self.shots = [(a + LEAD, f, o) for a, f, o in S]
        self.meterk = [(-1, 12), (1.5, 18), (1.75, 40), (3.5, 40), (4.3, 180), (4.85, 180), (4.95, 4), (10.8, 4), (11.9, 70), (14, 100), (14.9, 120),
                       (16.2, 150), (17.4, 190), (18.6, 230), (19.3, 260), (20.8, 380), (21.3, 380), (22.0, 100), (23.9, 100), (24.05, 0), (24.6, 0), (25, 120),
                       (25.8, 240), (26.8, 360), (27.6, 480), (28.8, 640), (31.0, 700), (32.1, 999), (35.2, 999), (35.45, 0), (36.3, 0), (36.6, 999), (60, 999)]

    # ---------------------------------------------------------------- sources
    @lru_cache(None)
    def raw(self, k):
        im = cv2.imread(str(self.w / f"img/{k}.png"))
        al = cv2.imread(str(self.w / f"img/{k}_cut.png"), cv2.IMREAD_UNCHANGED)[..., 3]
        r = im.shape[1] / self.srcw[k]
        m = round(im.shape[1] * {"18": 0.03, "22": 0.012}.get(k, 0.004))
        my = round(im.shape[0] * {"18": 0.025, "22": 0.022}.get(k, 0.004))
        im, al = im[my:-my, m:-m], al[my:-my, m:-m]
        x = im.astype(np.float32) / 255
        g = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)[..., None]
        x = np.clip(lerp(g, x, 1.10), 0, 1)
        x = lerp(x, smooth(x), 0.30)
        fx, fy, fw = self.faces[k]
        return (np.clip(x, 0, 1) * 255).astype(np.uint8), al, (fx * r - m, fy * r - my, fw * r)

    @lru_cache(None)
    def crop(self, k, w, h, fw, y):
        """Plain rectangular crop with the face at (w/2, y)."""
        im, _, (fx, fy, f0) = self.raw(k)
        s = max(fw / f0, w / im.shape[1], h / im.shape[0])
        px = clamp(w / 2 - fx * s, w - im.shape[1] * s, 0)
        py = clamp(y - fy * s, h - im.shape[0] * s, 0)
        return cv2.warpAffine(im, np.float32([[s, 0, px], [0, s, py]]), (w, h), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC).astype(np.float32) / 255

    @lru_cache(None)
    def sticker(self, k, h, edge=13, tint=None):
        """Die-cut sticker: cut-out, white border, soft drop shadow, all premultiplied."""
        g = self.figure(k, h)
        p = edge + 26
        g = cv2.copyMakeBorder(g, p, p, p, p, cv2.BORDER_CONSTANT)
        a = g[..., 3]
        kr = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * edge + 1, 2 * edge + 1))
        rim = cv2.GaussianBlur(cv2.dilate((a > 0.35).astype(np.float32), kr), (0, 0), 1.3)
        sh = cv2.GaussianBlur(cv2.warpAffine(rim, np.float32([[1, 0, 9], [0, 1, 14]]), (g.shape[1], g.shape[0])), (0, 0), 9) * 0.45
        col = g[..., :3] + (1 - a[..., None]) * rim[..., None] * (bgr(tint) if tint else np.float32([0.98, 0.99, 1.0]))
        al = np.maximum(a, rim)
        return np.dstack([col, al + (1 - al) * sh]).astype(np.float32)

    def place(self, fr, g, cx, cy, z=1.0, rot=0.0, a=1.0):
        """Composite a premultiplied RGBA centred at (cx, cy), touching only its own box."""
        h, w = g.shape[:2]
        if z <= 0.01:
            return fr
        A = cv2.getRotationMatrix2D((w / 2, h / 2), rot, z)
        c = np.abs(A[:, :2])
        bw, bh = math.ceil(c[0] @ (w, h)) + 2, math.ceil(c[1] @ (w, h)) + 2
        x0, y0 = round(cx - bw / 2), round(cy - bh / 2)
        X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + bw), min(H, y0 + bh)
        if X1 <= X0 or Y1 <= Y0:
            return fr
        A[:, 2] += (cx - w / 2 - X0, cy - h / 2 - Y0)
        o = cv2.warpAffine(g, A, (X1 - X0, Y1 - Y0), flags=cv2.INTER_AREA if z < 0.6 else cv2.INTER_LINEAR)
        r = fr[Y0:Y1, X0:X1]
        r[:] = r * (1 - o[..., 3:] * a) + o[..., :3] * a
        return fr

    # ---------------------------------------------------------------- prints
    def leopard(self):
        m = np.zeros((1200, 1200), np.uint8)
        r = np.random.default_rng(12)
        core = m.copy()
        for gy in range(0, 1200, 120):
            for gx in range(0, 1200, 120):
                x, y = gx + r.integers(-26, 26) + (60 if gy // 120 % 2 else 0), gy + r.integers(-26, 26)
                ax, st = (int(r.integers(30, 46)), int(r.integers(24, 36))), int(r.integers(0, 360))
                for dx in (0, -1200, 1200):
                    for dy in (0, -1200, 1200):
                        cv2.ellipse(core, (int(x + dx), int(y + dy)), (ax[0] - 6, ax[1] - 6), st, 0, 360, 255, -1, cv2.LINE_AA)
                        for q in range(3):
                            cv2.ellipse(m, (int(x + dx), int(y + dy)), ax, st, q * 120 + 12, q * 120 + 88, 255, 17, cv2.LINE_AA)
        return m.astype(np.float32) / 255, core.astype(np.float32) / 255

    def pattern(self, name, c1, c2, t):
        x, y = self.hx, self.hy
        aa = lambda v, s=0.06: np.clip(v / s + 0.5, 0, 1)
        if name == "leo":
            sx, sy = int(t * 60) % 1200, int(t * 40) % 1200
            ix, iy = (np.arange(0, W, 2) + sx) % 1200, (np.arange(0, H, 2) + sy) % 1200
            m, core = self.leo[0][np.ix_(iy, ix)], self.leo[1][np.ix_(iy, ix)]
            b = np.float32(bgr(c1)) * (1 - 0.30 * core[..., None])
            out = b * (1 - m[..., None]) + bgr(c2) * m[..., None]
            return cv2.resize(out, (W, H), interpolation=cv2.INTER_LINEAR)
        if name == "stripe":
            v = np.sin((x + y * 0.55 + t * 150) / 34)
        elif name == "check":
            v = np.sin((x + t * 70) * math.pi / 135) * np.sin((y + t * 70) * math.pi / 135)
        elif name == "dots":
            u, w = (x + t * 60) % 180 - 90, (y + t * 90) % 180 - 90
            u2, w2 = (x + t * 60 + 90) % 180 - 90, (y + t * 90 + 90) % 180 - 90
            v = (44 - np.minimum(np.hypot(u, w), np.hypot(u2, w2))) / 40
        elif name == "swirl":
            v = np.sin((y + 90 * np.sin(x / 150 + t * 1.6) + 60 * np.sin(x / 70 - t) - t * 130) / 40)
        elif name == "zig":
            v = np.sin((y + 60 * np.abs(((x + 80) / 80) % 2 - 1) * 1.6 - t * 170) / 29)
        else:                                                  # gingham
            a, b = np.sin((x + t * 50) * math.pi / 60) > 0, np.sin((y + t * 50) * math.pi / 60) > 0
            m = (a.astype(np.float32) + b)[..., None] / 2
            return cv2.resize((bgr(c1) * (1 - m) + bgr(c2) * m).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        m = aa(v, 0.12)[..., None].astype(np.float32)
        return cv2.resize((bgr(c1) * (1 - m) + bgr(c2) * m).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)

    # ---------------------------------------------------------------- ransom-note type
    @lru_cache(None)
    def tile(self, ch, i):
        r = np.random.default_rng(i * 31 + ord(ch))
        font = FONTS[(i * 3 + ord(ch)) % len(FONTS)]
        bg, fg = PAIRS[(i * 7 + ord(ch) // 3) % len(PAIRS)]
        _, c = self.ctx()
        e = self.width(c, ch, 260, font)
        sy = 250 / max(e.height, 60) if ch.isalnum() else 1.0
        sx = min(sy, 1.25) if e.width * sy < 290 else 290 / e.width
        gw, gh = e.width * sx, e.height * sy
        w, h = gw + 62, 250 + 64
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, math.ceil(w) + 40, math.ceil(h) + 40)
        c = cairo.Context(s)
        j = [(x + r.uniform(-9, 9), y + r.uniform(-9, 9)) for x, y in ((20, 20), (20 + w, 20), (20 + w, 20 + h), (20, 20 + h))]
        for off, col, al in ((9, (0, 0, 0), 0.32), (0, bg, 1)):
            c.set_source_rgba(*col, al)
            for n, p in enumerate(j):
                (c.line_to if n else c.move_to)(p[0] + off * 0.7, p[1] + off)
            c.close_path()
            c.fill()
        c.select_font_face(font)
        c.set_font_size(260)
        c.translate(20 + (w - gw) / 2, 20 + (h - gh) / 2)
        c.scale(sx, sy)
        c.move_to(-e.x_bearing, -e.y_bearing)
        c.set_source_rgb(*fg)
        c.show_text(ch)
        s.flush()
        return np.ndarray((s.get_height(), s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :s.get_width()].astype(np.float32).copy() / 255

    def ransom(self, fr, txt, k, y, wmax=925, zmax=0.86, seed=0):
        """Every letter is its own scrap of paper; they slap down one by one and keep twitching."""
        if k <= 0:
            return fr
        items = [(c, self.tile(c, i + seed)) if c != " " else None for i, c in enumerate(txt)]
        ws = [(g[1].shape[1] - 48) if g else 70 for g in items]
        z = min(zmax, wmax / sum(ws))
        x = W / 2 - sum(ws) * z / 2
        for i, (g, w) in enumerate(zip(items, ws)):
            if g:
                p = prog(k, 0.022 * i, 0.16)
                r = np.random.default_rng(i * 97 + seed * 13 + int(k * 7) * 5)
                rot = r.uniform(-5, 5) + (1 if i % 2 else -1) * 2.5
                if p > 0:
                    fr = self.place(fr, g[1], x + w * z / 2, y + r.uniform(-7, 7) + (14 if i % 2 else -14) * z, z * lerp(1.9, 1.0, eo(p)), rot, min(1, p * 4))
            x += w * z
        return fr

    # ---------------------------------------------------------------- the meter
    def meter(self, fr, t):
        v = t - LEAD
        if v > 37.6:
            return fr
        ks = self.meterk
        n = max(i for i, q in enumerate(ks) if q[0] <= v)
        val = lerp(ks[n][1], ks[n + 1][1], (v - ks[n][0]) / (ks[n + 1][0] - ks[n][0]))
        s, c = self.ctx()
        sh = min(1, max(0, val - 150) / 700)
        c.translate(64 + 7 * sh * math.sin(t * 61), 128 + 7 * sh * math.sin(t * 47))
        c.set_source_rgb(*INK)
        self.rr(c, 0, 0, 470, 96, 20)
        c.fill()
        c.set_source_rgb(*CREAM)
        c.set_line_width(5)
        self.rr(c, 0, 0, 470, 96, 20)
        c.stroke()
        self.width(c, "x", 30, CAP)
        c.move_to(24, 42)
        c.show_text("ZYADA METER")
        txt = "ERROR" if val > 900 and int(t * 7) % 2 else f"{round(val)}%"
        e = self.width(c, txt, 38, CAP)
        c.set_source_rgb(*(SUN if val <= 100 else MAGENTA if val < 500 else RED))
        c.move_to(446 - e.x_advance, 45)
        c.show_text(txt)
        c.set_source_rgba(*CREAM, 0.22)
        self.rr(c, 24, 60, 422, 18, 9)
        c.fill()
        f = min(1, val / 100)
        if f > 0.03:
            c.set_source_rgb(*(SUN if val <= 100 else MAGENTA if val < 500 else RED))
            over = min(420, max(0, val - 100) * 0.8)             # past 100% the bar runs straight out of its box
            self.rr(c, 24, 60, 422 * f + over, 18, 9)
            c.fill()
        return self.over(fr, s)

    @staticmethod
    def rr(c, x, y, w, h, r):
        r = min(r, w / 2, h / 2)
        c.new_path()
        for a, b, q in ((x + w - r, y + r, 3), (x + w - r, y + h - r, 0), (x + r, y + h - r, 1), (x + r, y + r, 2)):
            c.arc(a, b, r, q * math.pi / 2, (q + 1) * math.pi / 2)
        c.close_path()

    # ---------------------------------------------------------------- scenes
    def look(self, k, t, o):
        """One outfit, one clashing print."""
        fr = self.pattern(o["pat"], *o["c"], t)
        g = self.sticker(o["key"], o["h"])
        fit = min(1.0, 1040 / g.shape[1])
        h = g.shape[0] * fit
        p = back(prog(k, 0, 0.26))
        cy = (1500 if o.get("half") else 1452) - h / 2
        rot = lerp(-22, 0, p) + 2.2 * math.sin(k * 5.2)
        q = t - ((o["at"] or 0) + LEAD) if o.get("word") else -1
        sh = 22 * math.exp(-8 * q) * math.sin(q * 70) if q > 0 and o.get("slam") else 0
        z = fit * lerp(0.4, 1.0, p) * (1 + 0.02 * k + (0.05 * math.exp(-7 * q) if q > 0 else 0))
        fr = self.place(fr, g, W / 2 + sh, cy + 9 * math.sin(k * 7), z, rot)
        return self.ransom(fr, o["word"], q, 1290, seed=int(o["key"])) if q > 0 else fr

    def pile(self, k, t, o):
        ps = ("swirl", "leo", "check", "dots", "zig", "ging", "stripe")
        cs = ((MAGENTA, SUN), (TANG, INK), (JADE, BABY), (SKYB, SUN), (PLUM, TANG), (CREAM, RED), (SUN, MAGENTA))
        n = int(k / 0.17) + o["off"]
        fr = self.pattern(ps[n % 7], *cs[n % 7], t)
        spots = ((230, 520), (850, 560), (540, 480), (180, 980), (900, 1010), (380, 760), (720, 790), (540, 1000), (300, 1180), (790, 1210), (540, 720))
        N = len(o["order"])
        for i, key in enumerate(o["order"]):
            p = prog(k, i * o["step"], 0.18)
            if p <= 0:
                continue
            top = i == N - 1
            g = self.sticker(key, 900 if top else 720)
            x, y = (W / 2, 800) if top else spots[i % len(spots)]
            r = np.random.default_rng(i + 40)
            rot = (0 if top else r.uniform(-24, 24)) + 3 * math.sin(t * 6 + i)
            z = lerp(1.7, 1.0, eo(p)) * min(1, 1040 / g.shape[1]) * (1 + 0.025 * math.sin(t * 9 + i))
            fr = self.place(fr, g, x, y, z, rot, min(1, p * 4))
        w = [x for x in o["words"] if t >= x[0] + LEAD]
        return self.ransom(fr, w[-1][1], t - w[-1][0] - LEAD, 1290, seed=len(w) + o["off"]) if w else fr

    def paper(self):
        fr = np.ones((H, W, 3), np.float32) * bgr(hexc("EFE6D2"))
        ln = ((self.yy % 74) < 2.2).astype(np.float32)[..., None] * 0.16
        return fr * (1 - ln * np.float32([0.2, 0.6, 1.0]))

    def framed(self, k, w, h, fw, y, bw=False, b=16, low=16):
        im = self.crop(k, w, h, fw, y)
        if bw:
            g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
            g = cv2.GaussianBlur(np.clip((g - 0.08) * 1.12, 0, 1), (0, 0), 1.6)
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)      # newspaper halftone
            u, v = (xx + yy) * 0.7071, (xx - yy) * 0.7071
            th = 0.5 + 0.25 * (np.cos(u * 2 * math.pi / 7.5) + np.cos(v * 2 * math.pi / 7.5))
            m = np.clip((g - th * 0.86 + 0.02) * 5 + 0.5, 0, 1)
            im = lerp(m, g, 0.45)[..., None] * bgr(hexc("FFF9EA")) + (1 - lerp(m, g, 0.45)[..., None]) * bgr(hexc("1B1616"))
        out = np.ones((h + b + low, w + 2 * b, 4), np.float32)
        out[..., :3] = bgr(hexc("FFFDF6"))
        out[b:b + h, b:b + w, :3] = im
        return out

    def shade(self, fr, g, cx, cy, z=1.0, rot=0.0, a=1.0):
        s = np.zeros_like(g)
        s[..., 3] = 0.30 * a
        fr = self.place(fr, s, cx + 10, cy + 16, z, rot)
        return self.place(fr, g, cx, cy, z, rot, a)

    def ads(self, k, t, o):
        """Colour switches off: a page from an ad agency, typed out."""
        fr = self.paper()
        v = t - LEAD
        first = v < 8.04
        g = self.framed_c("15" if first else "16", 640, 760, 420 if first else 300, 380 if first else 340)
        kk = k if first else v - 8.04
        fr = self.shade(fr, g, 540, 770, lerp(1.12, 1.0, eo(prog(kk, 0, 0.3))), -2.5 if first else 2)
        s, c = self.ctx()
        c.set_source_rgb(*INK)
        txt = "HEADLINE: yahan likho."
        n = int(clamp((v - 5.6) / 1.5) * len(txt))
        self.width(c, "x", 66, "Special Elite")
        c.move_to(96, 330)
        c.show_text(txt[:n] + ("_" if int(t * 4) % 2 else ""))
        self.width(c, "x", 40, "Special Elite")
        c.move_to(600, 215)
        c.show_text("Client: koi aur")
        fr = self.over(fr, s)
        q = v - 8.08
        if q > 0:                                              # rubber stamp
            fr = self.place(fr, self.stamp("COPYWRITER"), 540, 1265, lerp(1.7, 1.0, eo(prog(q, 0, 0.16))), 6, min(1, q / 0.05))
        return fr

    @lru_cache(None)
    def framed_c(self, *a):
        return self.framed(*a, bw=True)

    @lru_cache(None)
    def stamp(self, txt):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 960, 230)
        c = cairo.Context(s)
        c.set_source_rgb(*RED)
        c.set_line_width(13)
        self.rr(c, 12, 12, 936, 206, 22)
        c.stroke()
        e = self.width(c, txt, 118, CAP)
        z = 850 / e.width
        c.translate(480 - e.width * z / 2, 115)
        c.scale(z, z * 1.15)
        c.move_to(-e.x_bearing, -e.y_bearing - e.height / 2)
        c.show_text(txt)
        s.flush()
        a = np.ndarray((230, 960, 4), np.uint8, s.get_data()).astype(np.float32) / 255
        r = cv2.GaussianBlur(np.random.default_rng(1).normal(0, 1, (230, 960)).astype(np.float32), (0, 0), 2.2)
        return a * np.clip(1.15 - np.clip(r * 5 - 0.6, 0, 1) * 0.8, 0, 1)[..., None]

    def nametag(self, k, t, o):
        fr = self.paper()
        fr = self.shade(fr, self.framed_c("13", 700, 900, 260, 400), 540, 760, 1 + 0.03 * k, 2.5)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 820, 440)
        c = cairo.Context(s)
        c.set_source_rgb(*RED)
        self.rr(c, 0, 0, 820, 440, 46)
        c.fill()
        c.set_source_rgb(1, 1, 1)
        c.rectangle(0, 158, 820, 222)
        c.fill()
        for tx, sz, y in (("HELLO", 84, 84), ("mera naam hai", 44, 136)):
            e = self.width(c, tx, sz, CAP)
            c.move_to(410 - e.width / 2 - e.x_bearing, y)
            c.show_text(tx)
        c.set_source_rgb(*INK)
        q = prog(t - LEAD, 9.95, 0.5)
        tx = "? ? ?"[:math.ceil(q * 5)]
        e = self.width(c, "? ? ?", 190, "Permanent Marker")
        c.move_to(410 - e.width / 2, 335)
        c.show_text(tx)
        s.flush()
        g = np.ndarray((440, 820, 4), np.uint8, s.get_data()).astype(np.float32) / 255
        return self.place(fr, g, 540, 1235, back(prog(k, 0.05, 0.3)), -5 + 1.5 * math.sin(k * 6))

    def role(self, k, t, o):
        """Film look: full photo inside a border of moving print."""
        b, _ = self.layers(o["key"], o["fw"], o["x"], o["y"])
        fr = self.warp(b, 1.0 + 0.035 * k + 0.12 * (1 - eo(prog(k, 0, 0.28))))
        fr = fr * (1 - 0.55 * smooth(np.clip((self.yy - 1080) / 560, 0, 1)))[..., None]
        if o["pat"] == "bulbs":
            s, c = self.ctx()
            c.set_source_rgb(*o["c"][0])
            c.set_line_width(112)
            c.rectangle(0, 0, W, H)
            c.stroke()
            pts = [(x, y) for x in np.linspace(30, W - 30, 13) for y in (30, H - 30)] + [(x, y) for y in np.linspace(30, H - 30, 23)[1:-1] for x in (30, W - 30)]
            for x, y in pts:
                on = (int((x + y) / 80) + int(t * 9)) % 3
                c.set_source_rgba(*(SUN if on else CREAM), 1 if on else 0.4)
                c.arc(x, y, 17, 0, 7)
                c.fill()
            fr = self.over(fr, s)
        else:
            e = 46
            m = np.maximum(np.abs(self.xx - W / 2) - (W / 2 - e), np.abs(self.yy - H / 2) - (H / 2 - e))
            line = np.clip(4 - np.abs(m + 3), 0, 1)[..., None]
            fr = np.where((m > 0)[..., None], self.pattern(o["pat"], *o["c"], t), fr) * (1 - line) + bgr(CREAM) * line
        if o.get("label"):
            pass
        if not o.get("word"):
            return fr
        q = t - o["at"] - LEAD if o["at"] else 0.6 + k
        return self.ransom(fr, o["word"], q, 1290, wmax=900, seed=int(o["key"]) // 2 if o["pat"] in ("leo", "check") else int(o["key"]))

    def parade(self, k, t, o):
        """The baaraat: every version of him dances across, and it does not stop."""
        fr = self.pattern("stripe", SUN, TANG, t)
        ks = ("01", "03", "07", "04", "02", "06", "09", "05", "10", "08")
        for row, (cy, h, v, d) in enumerate(((560, 640, 520, 1), (1010, 820, -640, -1))):
            step = 440 if row == 0 else 560
            L = step * len(ks)
            for i in range(len(ks)):
                x = (i * step + v * k + (200 if row else 0)) % L - step
                if x < W + 420:
                    g = self.sticker(ks[(i * 3 + row * 4) % len(ks)], h)
                    b = abs(math.sin(t * 8 + i * 1.3))
                    fr = self.place(fr, g, x, cy - 46 * b, min(1, step * 1.35 / g.shape[1]), 7 * math.sin(t * 8 + i))
        q = t - LEAD
        return self.ransom(fr, "BAARAAT", q - 12.94, 1330, seed=3) if q < 14.0 else self.ransom(fr, "NON-STOP", q - 14.02, 1330, seed=5)

    def camera(self, k, t, o):
        """Silence. REC goes on, he poses, and then only his outline is left."""
        v = t - LEAD
        fr = np.ones((H, W, 3), np.float32) * bgr(hexc("ECEAE6")) * (1 - 0.16 * np.clip(np.hypot((self.xx - 540) / 800, (self.yy - 760) / 1100), 0, 1))[..., None]
        g = self.sticker("29", 1130)
        gone = v - 23.93
        x, y = 540, 860
        if gone < 0.12:
            a = 1 if gone < 0 else (0 if int(gone * 60) % 2 else 1)
            fr = self.place(fr, g, x, y, 1 + 0.02 * k, 0, a)
        if gone > 0:
            h, w = self.figure("29", 1130).shape[:2]
            al = np.pad((self.figure("29", 1130)[..., 3] > 0.5).astype(np.uint8), 30)
            cs, _ = cv2.findContours(al, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cn = max(cs, key=len)[:, 0].astype(np.float32) * (1 + 0.02 * k)
            cn += (x - (w + 60) * (1 + 0.02 * k) / 2, y - (h + 60) * (1 + 0.02 * k) / 2)
            s, c = self.ctx()
            c.set_source_rgb(*INK)
            c.set_line_width(7)
            c.set_dash([26, 18], t * 60)
            for i, pt in enumerate(cn[::3]):
                (c.line_to if i else c.move_to)(*map(float, pt))
            c.close_path()
            c.stroke()
            fr = self.over(fr, s)
        s, c = self.ctx()
        c.set_source_rgb(*INK)
        c.set_line_width(7)
        for a, b, dx, dy in ((70, 290, 1, 1), (W - 70, 290, -1, 1), (70, 1450, 1, -1), (W - 70, 1450, -1, -1)):
            c.move_to(a + 90 * dx, b)
            c.line_to(a, b)
            c.line_to(a, b + 90 * dy)
            c.stroke()
        if v > 21.92:
            if int(t * 2.5) % 2:
                c.set_source_rgb(*RED)
                c.arc(812, 176, 21, 0, 7)
                c.fill()
            c.set_source_rgb(*INK)
            self.width(c, "x", 60, CAP)
            c.move_to(850, 198)
            c.show_text("REC")
        fr = self.over(fr, s)
        return self.ransom(fr, "GAAYAB", gone, 1290, seed=2) if gone > 0 else fr

    def slot(self, k, t, o):
        """Slot machine: three reels of faces, never the same man twice."""
        fr = self.pattern("check", MAGENTA, SUN, t)
        ks = ("18", "21", "23", "25", "14", "28", "20", "22", "26", "19", "12", "16")
        cw, ch, x0, y0 = 316, 400, 48, 330
        VH = 800
        for col in range(3):
            stop = 0.55 + 0.22 * col
            u = prog(k, 0, stop)
            pos = (9 + 2 * col) * (1 - (1 - u) ** 2.2) + 0.5
            win = np.zeros((VH, cw, 3), np.float32)
            i0 = math.floor(pos)
            for i in range(i0 - 1, i0 + 4):
                y = round((i - pos) * ch + VH / 2 - ch / 2 + 0 * ch)
                a, b = max(0, y), min(VH, y + ch)
                if b > a:
                    win[a:b] = self.crop(ks[(i * 5 + col * 4) % len(ks)], cw, ch, 175, 185)[a - y:b - y]
            sp = 26 * (1 - u)
            if sp > 1.5:
                win = cv2.blur(win, (1, int(sp * 2) | 1))
            x = x0 + col * (cw + 18)
            fr[y0 - 12:y0 + VH + 12, x - 9:x + cw + 9] = bgr(INK)
            fr[y0:y0 + VH, x:x + cw] = win
        q = t - LEAD
        return self.ransom(fr, "NAYA AADMI", q - 30.05, 1310, seed=4)

    def volume(self, k, t, o):
        v = t - LEAD
        hot = eo(prog(v, 31.75, 0.3))
        fr = np.ones((H, W, 3), np.float32) * bgr(INK)
        s, c = self.ctx()
        cols = (MAGENTA, TANG, SUN, JADE, SKYB)
        for i in range(12):
            amp = lerp(0.18, 0.95, hot) * (0.45 + 0.55 * abs(math.sin(t * (7 + i % 5) + i * 1.7)))
            n = int(amp * 26)
            for j in range(n):
                c.set_source_rgb(*cols[min(4, j // 6)])
                self.rr(c, 20 + i * 88, 1480 - j * 52, 74, 40, 8)
                c.fill()
        fr = self.over(fr, s)
        sh = 16 * hot * math.exp(-1.5 * max(0, v - 31.8))
        g = self.sticker("06", 1130)
        fr = self.place(fr, g, 540 + sh * math.sin(t * 73), 850 + sh * math.sin(t * 59), min(1, 1020 / g.shape[1]) * (lerp(0.8, 1.0, hot) + 0.02 * math.sin(t * 16)), 4 * math.sin(t * 9))
        return self.ransom(fr, "FULL VOLUME" if v >= 32.04 else "FULL", v - (32.04 if v >= 32.04 else 31.8), 1290, seed=7)

    def kam(self, k, t, o):
        """Less: a blank wall and one small beige man."""
        fr = np.ones((H, W, 3), np.float32) * bgr(hexc("E9E4DA"))
        fr = self.place(fr, self.sticker("30", 420, 6), 540, 900, 1.0, 0)
        s, c = self.ctx()
        e = self.width(c, "kam.", 60, "Outfit SemiBold")
        c.set_source_rgb(0.45, 0.42, 0.38)
        c.move_to(540 - e.width / 2, 1230)
        c.show_text("kam.")
        return self.over(fr, s)

    def finale(self, k, t, o):
        fr = self.pattern("swirl", MAGENTA, SUN, t)
        ring = ("04", "07", "03", "10", "08", "05", "02", "06", "09", "31", "32", "03")
        for i, key in enumerate(ring):
            p = back(prog(k, 0.03 * i, 0.28))
            a = 2 * math.pi * i / len(ring) + t * 0.55
            g = self.sticker(key, 620)
            fr = self.place(fr, g, 540 + 430 * math.cos(a) * p, 800 + 610 * math.sin(a) * p, 0.95 * p * min(1, 640 / g.shape[1]), 8 * math.sin(t * 5 + i))
        g = self.sticker("01", 980)
        fr = self.place(fr, g, 540, 780, min(1, 1000 / g.shape[1]) * lerp(1.5, 1.0, eo(prog(k, 0.1, 0.3))) * (1 + 0.02 * math.sin(t * 9)), 2.5 * math.sin(t * 5), min(1, prog(k, 0.1, 0.08)))
        fr = self.ransom(fr, "RANVEER", k - 0.25, 1270, wmax=900, seed=11)
        fr = self.ransom(fr, "SINGH", k - 0.45, 1520, wmax=680, zmax=0.72, seed=15)
        q = k - 1.75
        if q > 0:                                              # the last sticker is the logo
            fr = fr * (1 - 0.35 * eo(prog(q, 0, 0.3)))
            fr = self.place(fr, self.badge(), 540, 830, lerp(2.0, 1.0, eo(prog(q, 0, 0.22))) * (1 + 0.012 * math.sin(t * 4)), lerp(-30, -6, eo(prog(q, 0, 0.3))), min(1, q / 0.05))
        return fr

    @lru_cache(None)
    def badge(self):
        n = 820
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        c = cairo.Context(s)
        for r, col, al, dy in ((390, (0, 0, 0), 0.35, 14), (388, (1, 1, 1), 1, 0), (364, INK, 1, 0)):
            c.set_source_rgba(*col, al)
            c.arc(n / 2, n / 2 + dy, r, 0, 7)
            c.fill()
        z = 300 / 463
        c.save()
        c.translate(n / 2 - 114, 200)
        c.scale(z, z)
        c.set_source_rgb(*CREAM)
        c.rectangle(0, 0, 109, 463)
        c.rectangle(0, 0, 352, 93)
        c.rectangle(0, 182, 306, 93)
        c.fill()
        c.set_source_rgb(*MAGENTA)
        c.arc(281, 414, 50, 0, 7)
        c.fill()
        c.restore()
        c.set_source_rgb(*SUN)
        e = self.width(c, "a FORMA edit", 58, CAP)
        c.move_to(n / 2 - e.width / 2 - e.x_bearing, 610)
        c.show_text("a FORMA edit")
        s.flush()
        return np.ndarray((n, n, 4), np.uint8, s.get_data()).astype(np.float32).copy() / 255

    # ---------------------------------------------------------------- captions
    def make_chunks(self):
        out, cur = [], []
        for w in self.words:
            cur.append(w)
            if len(cur) >= 6 or w["word"][-1] in ".,?!":
                out.append(cur)
                cur = []
        return out + ([cur] if cur else [])

    def caption(self, fr, t):
        for i, ch in enumerate(self.chunks):
            end = min(self.chunks[i + 1][0]["start"] if i + 1 < len(self.chunks) else 1e9, ch[-1]["end"] + 0.35)
            if not ch[0]["start"] - 0.05 <= t < end - 0.05:
                continue
            s, c = self.ctx()
            tx = [w["word"].rstrip(".,") for w in ch]
            tx[0] = tx[0][:1].upper() + tx[0][1:]
            sz, gap = 66, 20
            ws = [self.width(c, x, sz, CAP).x_advance for x in tx]
            tot = sum(ws) + gap * (len(ws) - 1)
            f = min(1, 850 / tot)
            sz, gap, ws, tot = sz * f, gap * f, [v * f for v in ws], tot * f
            c.translate(540, 1590)
            c.rotate(math.radians(-1.2 if i % 2 else 1.2))
            c.set_source_rgb(*INK)
            c.rectangle(-tot / 2 - 36, -58, tot + 72, 112)
            c.fill()
            x = -tot / 2
            for a, w, v in zip(tx, ch, ws):
                p = prog(t, w["start"] - 0.05, 0.1)
                live = p > 0 and t < w["end"] + 0.08
                self.width(c, a, sz, CAP)
                c.set_source_rgba(*(SUN if live else (1, 1, 1)), 0.35 + 0.65 * p)
                c.move_to(x, 23 * f)
                c.show_text(a)
                x += v + gap
            return self.over(fr, s)
        return fr

    def frame(self, t):
        i = max(n for n, s in enumerate(self.shots) if s[0] <= t + 1e-6)
        a, f, o = self.shots[i]
        fr = np.ascontiguousarray(f(t - a, t, o)).astype(np.float32)
        fr = self.caption(self.meter(fr, t), t)
        fr = fr + self.grain[int(t * 24) % 4] * 0.40
        if t > self.T - 0.2:
            fr = fr * clamp((self.T - t) / 0.2)
        return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)


def init(work):
    cv2.setNumThreads(1)
    base.R = Reel(work)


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
                    "acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,apad,loudnorm=I=-14:TP=-1.5:LRA=9,volume=1.2dB,"
                    "aresample=48000,aformat=channel_layouts=stereo[a]", "-map", "0:v", "-map", "[a]", "-t", f"{N / FPS:.3f}",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "14M", "-bufsize", "28M", "-profile:v", "high",
                    "-level", "4.2", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
                    str(out / OUT)], check=True)
    for s in segs:
        s[3].unlink()
    print("done", out / OUT)


if __name__ == "__main__":
    main()
