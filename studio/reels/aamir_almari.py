"""ALMARI: an Aamir Khan FORMA edit. One wardrobe, a different man behind every door. 9:16, Hinglish voice, no music.

    python studio/reels/aamir_almari.py studio/work/aamir                 # full render -> render/aamir_almari.mp4
    python studio/reels/aamir_almari.py studio/work/aamir --stills 1 5 12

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
LEAD, TAIL = 0.35, 4.9
OAK, WALNUT, DARK, BRASS, CREAM, INK = map(hexc, ("A8683A", "6B3A1E", "1C0D07", "E3B45C", "FBF1DC", "140A06"))
RUST, OLIVE, MUST, NAVY, BRICK, SAGE = map(hexc, ("C4481F", "5C6B2E", "E0A021", "1F3A5F", "8E2323", "2F6B5E"))
FAT, CAP, TYPE = "Bowlby One", "Poppins SemiBold", "Courier Prime"
X0, X1, Y0, Y1, CYR = 62, 1018, 66, 1340, 700                    # wardrobe opening, and the height the camera pushes in on
ZIN = 1.32


class Reel(sk.Reel):
    def __init__(self, work):
        base.Reel.__init__(self, work)
        for x in self.words:
            x["start"] += LEAD - base.LEAD
            x["end"] += LEAD - base.LEAD
        self.T = self.words[-1]["end"] + TAIL
        self.chunks = self.make_chunks()
        self.hx, self.hy = np.meshgrid(np.arange(0, W, 2, np.float32), np.arange(0, H, 2, np.float32))
        D, F = self.door, self.full
        har = (1.62, "HAR DARWAZA", RUST, "KHOLO, DEKHO")
        S = [
            (-LEAD, D, dict(key="01", fw=165, y=520, ajar=0.10, sp=0.75, sign=(0.10, "EK ALMARI", RUST, "PROPERTY OF A. KHAN"))),
            (1.42, D, dict(key="12", fw=230, y=430, sp=0.2, sign=har)),
            (1.86, D, dict(key="16", fw=260, y=440, sp=0.2, sign=har)),
            (2.32, D, dict(key="23", fw=480, y=600, sp=0.2, sign=har)),
            (2.76, D, dict(key="30", fw=370, y=540, sp=0.2, sign=har)),
            (3.20, D, dict(key="11", fw=330, y=500, sp=0.2, sign=har)),
            (3.64, D, dict(key="02", fw=300, y=520, x=520, sp=0.35, sign=(3.86, "NAYA AADMI", OLIVE, "LOOK NO. ???"))),
            (4.86, D, dict(key="07", fw=250, y=400, sign=(5.20, "SAAL 1988", BRICK, "LOOK NO. 01"))),
            (6.34, D, dict(key="03", fw=370, y=420, x=640, sign=(6.42, "QAYAMAT SE\nQAYAMAT TAK", BRICK, "1988"))),
            (7.50, F, dict(key="04", fw=470, y=560, sign=(6.42, "QAYAMAT SE\nQAYAMAT TAK", BRICK, "1988"))),
            (8.38, self.rail, dict(keys=("08", "34", "09", "06", "05"), sign=(9.17, "CHOCOLATE\nBOY", hexc("5A2A16"), "100% PURE"))),
            (10.16, D, dict(key="10", fw=400, y=480, sign=(10.42, "RANGEELA", MUST, "1995"))),
            (10.88, F, dict(key="11", fw=360, y=480, sign=(10.93, "TAPORI", MUST, "RANGEELA, 1995"))),
            (12.04, D, dict(key="13", fw=300, y=450, wall=("B5642A", "D98B45"), sign=(12.11, "LAGAAN", RUST, "2001"))),
            (12.64, F, dict(key="14", fw=205, y=430, x=500, sign=(12.70, "BHUVAN", RUST, "LAGAAN, 2001"))),
            (13.76, D, dict(key="15", fw=340, y=440, x=450, wall=("1E6F78", "2C8F94"), sign=(14.00, "AKASH", SAGE, "DIL CHAHTA HAI, 2001"))),
            (15.48, D, dict(key="16", fw=290, y=460, sign=(15.56, "GHAJINI", BRICK, "2008"))),
            (16.74, F, dict(key="18", fw=470, y=560, sweat=1, sign=(17.04, "EK SAAL KA\nPASEENA", BRICK, "GHAJINI, 2008"))),
            (18.68, self.mirror, dict(key="17", fw=270, y=520, x=760, sign=(18.94, "SHEESHA", NAVY, "KAUN HAI YEH?"))),
            (21.24, D, dict(key="19", fw=500, y=600, sign=(21.30, "UMAR 44", SAGE, "3 IDIOTS, 2009"))),
            (22.70, D, dict(key="20", fw=290, y=440, sign=(22.76, "COLLEGE KA\nRANCHO", SAGE, "ROLL NO. 1"))),
            (24.14, D, dict(key="21", fw=372, y=1085, wall=("1F6B52", "2A8265"), shout="AAL IZZ\nWELL", sign=(24.67, "MAAN LIYA!", MUST, "3 IDIOTS, 2009"))),
            (25.72, D, dict(key="22", fw=620, y=950, wall=("7A1230", "97223F"), sign=(25.77, "PK", OLIVE, "2014"))),
            (26.70, self.shutters, dict(sign=(26.76, "PALAK NAHI\nJHAPKI", OLIVE, "BLINKS: 00"))),
            (28.28, D, dict(key="26", fw=350, y=450, sign=(28.34, "DANGAL", RUST, "2016"))),
            (29.46, self.scale, dict(key="25", fw=260, y=330, a=66, b=97, at=29.80, d=0.75, sign=(29.80, "WAZAN BADHA", RUST, "DANGAL, 2016"))),
            (31.26, D, dict(key="27", fw=152, y=215, sign=(31.51, "PHIR SE", RUST, "DANGAL, 2016"))),
            (32.50, self.scale, dict(key="28", fw=330, y=430, a=97, b=70, at=32.62, d=0.9, sign=(33.08, "BAHA DIYA", RUST, "DANGAL, 2016"))),
            (33.98, self.flip, dict(part="body", heads=("31",), bodies=("31", "08", "14", "33", "32", "26"), sign=(34.33, "KAPDE BADLE", MUST, "MIX & MATCH"))),
            (35.38, self.flip, dict(part="head", heads=("26", "08", "30", "33", "31", "32"), bodies=("26",), sign=(35.44, "CHEHRA BADLA", BRICK, "MIX & MATCH"))),
            (36.80, self.empty, dict(sign=(37.02, "ASLI AAMIR?", NAVY, "SIZE: UNKNOWN"))),
            (38.80, D, dict(key="31", fw=330, y=500, sign=(38.88, "SHAYAD...", NAVY, "SIZE: UNKNOWN"))),
            (40.34, self.finale, dict(keys=("05", "10", "13", "16", "31", "20", "23", "29", "30", "26", "28", "33")))]
        self.shots = [(a + LEAD, f, o) for a, f, o in S]

    # ---------------------------------------------------------------- joinery
    @lru_cache(None)
    def wood(self, w, h, seed, tone=1.0):
        """Procedural walnut, grain running down."""
        r = np.random.default_rng(seed)
        a = cv2.resize(r.normal(0, 1, (h // 90 + 3, w // 5 + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        b = cv2.resize(r.normal(0, 1, (h // 260 + 3, w // 60 + 3)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        x = np.arange(w, dtype=np.float32)[None]
        ring = 0.5 + 0.5 * np.sin(x / 11 + b * 5.5)
        fine = cv2.resize(r.normal(0, 1, (h // 26 + 2, w)).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
        v = np.clip(0.42 + 0.26 * (ring - 0.5) + 0.13 * a + 0.08 * fine, 0, 1)[..., None]
        return ((bgr(WALNUT) * 0.55) * (1 - v) + bgr(OAK) * v) * tone

    @staticmethod
    def bevel(im, x, y, w, h, d=16, up=False):
        """Bevelled edge: lit from the top left."""
        s = -1 if up else 1
        for i in range(d):
            q = (1 - i / d) * 0.55 * s
            im[y + i, x + i:x + w - i] *= 1 - q
            im[y + h - 1 - i, x + i:x + w - i] *= 1 + q * 0.7
            im[y + i:y + h - i, x + i] *= 1 - q * 0.8
            im[y + i:y + h - i, x + w - 1 - i] *= 1 + q * 0.5

    def knob(self, im, x, y, r):
        yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32)
        d = np.hypot(xx - x, yy - y) / r
        sh = np.exp(-np.hypot(xx - x - r * 0.35, yy - y - r * 0.6) ** 2 / (2 * (r * 0.75) ** 2))[..., None]
        im[:] = im * (1 - 0.55 * sh)
        m = np.clip((1 - d) * r / 1.5, 0, 1)[..., None]
        l = np.clip(0.95 - 0.55 * d - 0.35 * ((xx - x) + (yy - y)) / r, 0.25, 1.1)[..., None]
        hi = np.exp(-((xx - x + r * 0.35) ** 2 + (yy - y + r * 0.4) ** 2) / (r * 0.22) ** 2)[..., None]
        im[:] = im * (1 - m) + (bgr(BRASS) * l + hi * 0.8) * m

    @lru_cache(None)
    def leaf(self):
        """Left door: two raised panels and a brass knob on its free edge."""
        w, h = (X1 - X0) // 2, Y1 - Y0
        im = self.wood(w, h, 5, 1.12).copy()
        self.bevel(im, 0, 0, w, h, 9, True)
        for y, ph in ((56, 470), (590, h - 646)):
            p = self.wood(w - 140, ph - 90, y, 1.3)
            self.bevel(im, 40, y, w - 80, ph, 15)
            im[y + 45:y + 45 + p.shape[0], 70:70 + p.shape[1]] = p
            self.bevel(im, 70, y + 45, w - 140, ph - 90, 20, True)
        self.knob(im, w - 34, 640, 21)
        out = np.dstack([np.clip(im, 0, 1), np.ones((h, w), np.float32)]).astype(np.float32)
        return out, np.ascontiguousarray(out[:, ::-1])

    @lru_cache(None)
    def cabinet(self):
        """Carcass with an opening on top and two drawers below, premultiplied RGBA."""
        im = self.wood(W, H, 11, 0.92).copy()
        self.bevel(im, X0 - 22, Y0 - 22, X1 - X0 + 44, Y1 - Y0 + 44, 14, True)
        for y in (Y1 + 34, Y1 + 330):
            d = self.wood(H, W, y, 1.12)[: W - 90, :270].transpose(1, 0, 2).copy()
            self.bevel(d, 0, 0, d.shape[1], 270, 14, True)
            if y + 270 <= H:
                im[y:y + 270, 45:W - 45] = d
        a = np.ones((H, W), np.float32)
        im[Y0:Y1, X0:X1] = 0
        x, y = np.meshgrid(np.arange(X1 - X0, dtype=np.float32), np.arange(Y1 - Y0, dtype=np.float32))
        e = np.minimum(np.minimum(x, X1 - X0 - 1 - x), np.minimum(y * 0.55, (Y1 - Y0 - 1 - y)))
        a[Y0:Y1, X0:X1] = 0.85 * np.exp(-e / 26)                 # the inside falls into shadow at its edges
        return np.dstack([np.clip(im, 0, 1), a]).astype(np.float32)

    def push(self, g, z):
        A = np.float32([[z, 0, 540 * (1 - z)], [0, z, CYR * (1 - z)]])
        return cv2.warpAffine(g, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    def leaves(self, fr, ang, z=1.0, geo=(X0, X1, Y0, Y1), cam=(540, CYR), tex=None):
        """Both doors, swung ang radians toward us, in true perspective."""
        x0, x1, y0, y1 = geo
        w, cy = (x1 - x0) / 2, (y0 + y1) / 2
        L = tex or self.leaf()
        th, tw = L[0].shape[:2]
        D = 3.2 * (y1 - y0)
        f = D / (D - w * math.sin(ang) * 1.6)
        for sd, g in ((0, L[0]), (1, L[1])):
            hx = x1 if sd else x0
            ex = hx + (-1 if sd else 1) * w * math.cos(ang) * f
            q = [(hx, y0), (ex, cy + (y0 - cy) * f), (ex, cy + (y1 - cy) * f), (hx, y1)]
            q = [(cam[0] + (a - cam[0]) * z, cam[1] + (b - cam[1]) * z) for a, b in q]
            s = [(0, 0), (tw, 0), (tw, th), (0, th)] if not sd else [(tw, 0), (0, 0), (0, th), (tw, th)]
            xs, ys = [p[0] for p in q], [p[1] for p in q]
            X, Y, X2, Y2 = max(0, math.floor(min(xs))), max(0, math.floor(min(ys))), min(W, math.ceil(max(xs))), min(H, math.ceil(max(ys)))
            if X2 - X < 2 or Y2 - Y < 2:
                continue
            M = cv2.getPerspectiveTransform(np.float32(s), np.float32([(a - X, b - Y) for a, b in q]))
            o = cv2.warpPerspective(g, M, (X2 - X, Y2 - Y), flags=cv2.INTER_LINEAR)
            r = fr[Y:Y2, X:X2]
            r[:] = r * (1 - o[..., 3:]) + o[..., :3] * (0.42 + 0.58 * max(0.0, math.cos(ang)) ** 0.8)
        return fr

    def rack(self, fr, z=ZIN):
        """Lay the carcass over a picture."""
        g = self.push(self.cabinet(), z)
        return fr * (1 - g[..., 3:]) + g[..., :3]

    # ---------------------------------------------------------------- woven labels
    @lru_cache(None)
    def label_g(self, txt, col, sub):
        """A clothing label: satin-stitched letters on woven cloth, tacked at the corners."""
        ls = txt.split("\n")
        _, c = self.ctx()
        size = min(190 if len(ls) == 1 else 128, 860 / max(self.width(c, x, 100, FAT).x_advance for x in ls) * 100)
        cap = self.width(c, "H", size, FAT).height
        gap = 26
        tw = max(self.width(c, x, size, FAT).x_advance for x in ls)
        w, h = math.ceil(max(tw, 430)) + 110, math.ceil(cap * len(ls) + gap * (len(ls) - 1)) + 152
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        idx = np.zeros((h, w), np.float32)
        for i, x in enumerate(ls):
            e = self.width(c, x, size, FAT)
            y = 48 + cap + i * (cap + gap)
            c.move_to(w / 2 - e.x_advance / 2, y)
            c.text_path(x)
            idx[round(y - cap - gap / 2):] = i
        c.set_source_rgb(1, 1, 1)
        c.fill()
        m = self.rgba(s)[..., 3]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        weave = 1 + 0.07 * np.sin(xx * 1.5) * np.sin(yy * 1.5) + 0.05 * np.sin(yy * 0.78)
        r = np.random.default_rng(3)
        cloth = bgr(col)[None, None] * (weave + cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 9) * 0.5)[..., None]
        ed = np.minimum(xx, w - 1 - xx)
        cloth *= (np.clip(ed / 26, 0.55, 1) * np.where((ed > 24) & (ed < 28), 0.7, 1))[..., None]      # folded ends
        d = cv2.GaussianBlur(m, (0, 0), 4)
        gx, gy = cv2.Sobel(d, cv2.CV_32F, 1, 0), cv2.Sobel(d, cv2.CV_32F, 0, 1)
        lit = np.clip(1.10 + (gx * 0.8 + gy * 1.1) * 0.9, 0.55, 1.25)
        th = 0.92 + 0.10 * np.sin((xx * 0.42 + yy) * 1.9) * np.sign(np.sin(xx * 0.23 + yy * 0.02) + 1.4)
        thread = bgr(CREAM)[None, None] * (lit * th)[..., None]
        sh = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, 3], [0, 1, 6]]), (w, h)), (0, 0), 4)[..., None]
        blank = np.clip(cloth, 0, 1)
        full = np.clip(cloth * (1 - 0.55 * sh) * (1 - m[..., None]) + thread * m[..., None], 0, 1)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*CREAM)
        e = self.width(c, sub, 36, TYPE)
        c.move_to(w / 2 - e.x_advance / 2, h - 37)
        c.show_text(sub)
        c.set_line_width(5)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for y in (24, h - 24):                                   # tacking stitches
            for sd in (0, 1):
                for i in range(3):
                    x = 44 + i * 26
                    x = w - x if sd else x
                    c.move_to(x - 8, y - 4)
                    c.line_to(x + 8, y + 4)
        c.stroke()
        g = self.rgba(s)
        P = 30
        out = []
        for im in (blank, full):
            im = im * (1 - g[..., 3:]) + g[..., :3]
            q = np.zeros((h + 2 * P, w + 2 * P, 4), np.float32)
            q[P + 10:P + h + 10, P + 6:P + w + 6, 3] = 0.6
            q[..., 3] = cv2.GaussianBlur(q[..., 3], (0, 0), 9)
            q[P:P + h, P:P + w, :3] = im
            q[P:P + h, P:P + w, 3] = 1
            out.append(q)
        pos = np.pad((xx / w + idx) / len(ls), P)
        return out[0], out[1], pos

    def sign(self, fr, o, t, y=1445):
        if not o:
            return fr
        k = t - LEAD - o[0]
        if k <= 0:
            return fr
        a, b, pos = self.label_g(o[1], o[2], o[3])
        p = k / 0.26                                             # the needle runs along the word
        g = b
        if p < 1.05:
            m = np.clip((p - pos) * 26, 0, 1)[..., None]
            g = a * (1 - m) + b * m
            g[..., :3] += (np.exp(-((pos - p) / 0.018) ** 2) * g[..., 3] * 0.7)[..., None]
        z = lerp(1.35, 1.0, eo(prog(k, 0, 0.16)))
        r = -1.6 + 3.2 * math.exp(-5 * k) * math.cos(k * 16)
        return self.place(fr, g, 540, y - 34 * ("\n" in o[1]), z, r)

    # ---------------------------------------------------------------- scenes
    @lru_cache(None)
    def paper_g(self, c1, c2):
        """Old ogee wallpaper."""
        w, h = base.LW, base.LH
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        v = np.cos(xx * math.pi / 66) + np.cos(yy * math.pi / 110) + 0.35 * np.cos(xx * math.pi / 33) * np.cos(yy * math.pi / 55)
        m = np.clip(np.abs(np.abs(v) - 0.62) * -16 + 3.0, 0, 1) + np.clip((np.abs(v) - 1.75) * 12, 0, 1)
        im = bgr(hexc(c1)) * (1 - np.clip(m, 0, 1)[..., None]) + bgr(hexc(c2)) * np.clip(m, 0, 1)[..., None]
        return (im * np.clip(1.15 - np.hypot(xx - w / 2, yy - 700) / 1500, 0.35, 1)[..., None]).astype(np.float32)

    @lru_cache(None)
    def inside(self, key, fw, x, y, wall=None):
        b, a = self.layers(key, fw, x, y)
        if wall:
            sh = cv2.GaussianBlur(cv2.warpAffine(a[..., 0], np.float32([[1, 0, 34], [0, 1, 26]]), (base.LW, base.LH)), (0, 0), 24)[..., None]
            b = self.paper_g(*wall) * (1 - 0.55 * sh) * (1 - a) + b * a
        yy = np.arange(base.LH, dtype=np.float32)[:, None, None] / base.M
        return (b * (1 - 0.55 * smooth(np.clip((yy - 1150) / 420, 0, 1)))).astype(np.float32)

    def view(self, o, k):
        b = self.inside(o["key"], o["fw"], o.get("x", 540), o["y"], o.get("wall"))
        return self.warp(b, 1.0 + 0.030 * k + 0.05 * (1 - eo(prog(k, 0, 0.5))), cy=o["y"]).astype(np.float32)

    def door(self, k, t, o):
        """Doors swing open and we walk in."""
        sp = o.get("sp", 0.34)
        fr = self.view(o, k)
        p = eo(prog(k + o.get("ajar", 0) * sp, 0, sp))
        z = lerp(1.0, ZIN, smooth(prog(k, 0, sp * 1.7)))
        if o.get("shout"):                                       # painted on the wall behind them
            s, c = self.ctx()
            for i, x in enumerate(o["shout"].split("\n")):
                q = back(prog(k, 0.10 + 0.16 * i, 0.24))
                if q <= 0:
                    continue
                e = self.width(c, x, 100, FAT)
                m = min(2.5, 820 / e.width)
                c.save()
                c.translate(540, 235 + i * 235)
                c.rotate(-0.07 + 0.02 * math.sin(t * 6 + i))
                c.scale(m * q, m * q)
                c.move_to(-e.width / 2 - e.x_bearing + 3, 39)
                c.set_source_rgba(0, 0, 0, 0.45)
                c.show_text(x)
                c.move_to(-e.width / 2 - e.x_bearing, 35)
                c.set_source_rgb(*(CREAM if i else hexc("FFC95A")))
                c.show_text(x)
                c.restore()
            fr = self.over(fr, s)
        fr = self.rack(fr * lerp(0.35, 1, p), z)
        if p < 1:
            fr = self.leaves(fr, p * 1.72, z)
        return self.sign(fr, o["sign"], t)

    def full(self, k, t, o):
        fr = self.view(o, k)
        if o.get("sweat"):
            fr = self.drops(fr, t)
        return self.sign(self.rack(fr), o["sign"], t)

    def drops(self, fr, t):
        """Beads of sweat running down the glass."""
        s, c = self.ctx()
        r = np.random.default_rng(5)
        for i in range(46):
            x, v, ph, q = r.uniform(20, W - 20), r.uniform(60, 420), r.uniform(0, 1), r.uniform(4, 9)
            if 330 < x < 750 and i % 4:                          # keep his face clear
                continue
            y = ((ph + t * v / 1500) % 1) * 1500 - 40
            g = cairo.LinearGradient(0, y - q * 14, 0, y)
            g.add_color_stop_rgba(0, 1, 1, 1, 0)
            g.add_color_stop_rgba(1, 1, 1, 1, 0.35)
            c.set_source(g)
            c.rectangle(x - q * 0.35, y - q * 14, q * 0.7, q * 14)
            c.fill()
            c.save()
            c.translate(x, y)
            c.scale(1, 1.35)
            c.arc(0, 0, q, 0, 7)
            c.restore()
            c.set_source_rgba(1, 1, 1, 0.55)
            c.fill()
            c.arc(x - q * 0.3, y - q * 0.4, q * 0.3, 0, 7)
            c.set_source_rgba(1, 1, 1, 0.95)
            c.fill()
        return self.over(fr, s)

    @lru_cache(None)
    def hanger(self, key):
        """A print clipped to a trouser hanger."""
        w, h = 700, 1120
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for wd, col in ((17, "6E4A12"), (12, "E3B45C"), (4, "FFF0BE")):
            c.set_source_rgb(*hexc(col))
            c.set_line_width(wd)
            c.arc(350, 42, 26, math.pi * 0.95, math.pi * 2.35)
            c.curve_to(362, 78, 350, 82, 350, 112)
            c.stroke()
        c.set_source_rgb(*hexc("4A2712"))
        self.rr(c, 40, 104, 620, 40, 18)
        c.fill()
        c.set_source_rgb(*hexc("B5753F"))
        self.rr(c, 44, 107, 612, 22, 11)
        c.fill()
        c.set_source_rgb(*hexc("FFFaf0"))
        c.rectangle(20, 172, 660, 930)
        c.fill()
        g = self.rgba(s)
        g[190:190 + 850, 38:38 + 624, :3] = self.crop(key, 624, 850, 300, 330)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        for x in (130, 570):
            c.rectangle(x - 22, 122, 44, 74)
            c.set_source_rgb(*hexc("8A6420"))
            c.fill()
            c.rectangle(x - 18, 124, 36, 66)
            c.set_source_rgb(*BRASS)
            c.fill()
            c.rectangle(x - 18, 150, 36, 5)
            c.set_source_rgb(*hexc("8A6420"))
            c.fill()
        q = self.rgba(s)
        return (g * (1 - q[..., 3:]) + q).astype(np.float32)

    @lru_cache(None)
    def closet(self):
        """Dim back wall and a brass rail."""
        fr = cv2.resize(self.wood(W // 2, H // 2, 21, 0.62), (W, H)) * np.clip(1.25 - np.hypot(self.xx - 540, self.yy - 640) / 1050, 0.18, 1)[..., None]
        d = np.clip(1 - np.abs(self.yy - 96) / 17, 0, 1)
        rod = (d > 0)[..., None]
        l = np.clip(1.15 - np.abs((self.yy - 90) / 17), 0.2, 1)[..., None]
        fr = fr * (1 - 0.6 * np.exp(-((self.yy - 128) / 22) ** 2))[..., None]
        return (fr * (1 - rod) + bgr(BRASS) * l * rod).astype(np.float32)

    def hang(self, fr, g, x, a, z=1.0):
        """Swing a hanger from its hook on the rail."""
        h = g.shape[0]
        L = (h / 2 - 40) * z
        r = math.radians(a)
        cx, cy = x + L * math.sin(r), 92 + L * math.cos(r)
        sh = np.zeros_like(g)
        sh[170:, 20:680, 3] = 0.42
        fr = self.place(fr, sh, cx + 22, cy + 30, z, a)
        return self.place(fr, g, cx, cy, z, a)

    def rail(self, k, t, o):
        """Flick along the rail until the right one stops in front of us."""
        fr = self.closet().copy()
        n = len(o["keys"])
        f = lambda q: (n - 1) * 760 * eo(prog(q, -0.12, 0.98))
        off, v = f(k), (f(k + 0.03) - f(k - 0.03)) / 0.06
        for i, key in enumerate(o["keys"]):
            x = 540 + i * 760 - off
            if -700 < x < W + 700:
                a = clamp(v * 0.0042, -16, 16) + 4.5 * math.exp(-2.6 * max(0, k - 0.6)) * math.sin(k * 9) * (k > 0.6) + 0.5 * math.sin(t * 2 + i)
                fr = self.hang(fr, self.hanger(key), x, -a, 1.12)
        return self.sign(self.rack(fr), o["sign"], t, 1420)

    def mirror(self, k, t, o):
        """He looks into the wardrobe mirror. Someone else looks back."""
        q = smooth(prog(k, 0.98, 0.32))
        a = self.view(o, k * (1 - q))
        if q > 0:
            b = self.warp(self.inside(o["key"], 520, 540, 560), 1.0 + 0.03 * (k - 1), cy=560)
            a = a * (1 - q) + b * q
        w = np.sin(self.yy[:, :1] / 34 + t * 9) * 16 * math.sin(math.pi * q)       # the glass ripples as he changes
        if 0 < q < 1:
            a = cv2.remap(a.astype(np.float32), (self.xx + w).astype(np.float32), self.yy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        gl = (k * 0.55 - 0.1) * 2600 - 500
        band = np.exp(-((self.xx + self.yy * 0.55 - gl) / 70) ** 2) + 0.6 * np.exp(-((self.xx + self.yy * 0.55 - gl - 190) / 26) ** 2)
        a = a + band[..., None] * 0.22
        o2 = o["sign"] if t - LEAD < 19.72 else (19.78, "KOI AUR", NAVY, "KAUN HAI YEH?")
        return self.sign(self.rack(a), o2, t)

    def shutters(self, k, t, o):
        """Three pairs of eyes. Two of them blink."""
        fr = self.closet() * 0.6
        L = self.leaf()
        rows = (("18", 105, 640), ("22", 505, 640), ("19", 905, 640))
        for i, (key, y, fw) in enumerate(rows):
            h = 370
            im = self.crop(key, 956, h, fw, h * 0.60 if key != "22" else h * 0.56)
            z = 1.0 + 0.03 * k
            im = cv2.warpAffine(im, np.float32([[z, 0, 478 * (1 - z)], [0, z, h / 2 * (1 - z)]]), (956, h), flags=cv2.INTER_LINEAR)
            fr[y:y + h, X0:X1] = im * (1.0 if i == 1 else 0.72)
            if i != 1:
                b = (k * 1.9 + i * 0.35) % 1                    # wooden shutters snap shut and open
                s = max(0, 1 - abs(b - 0.5) / 0.16)
                c = round(h / 2 * smooth(min(1, s * 1.6)))
                if c > 1:
                    pl = self.wood(956, h // 2, 40 + i, 1.05).copy()
                    fr[y:y + c, X0:X1] = pl[h // 2 - c:]
                    fr[y + h - c:y + h, X0:X1] = pl[:c]
                    fr[y + c - 5:y + c, X0:X1] *= 0.4
        s, c = self.ctx()
        c.set_line_width(12)
        c.set_source_rgb(*BRASS)
        c.rectangle(X0 - 2, 503, X1 - X0 + 4, 374)
        c.stroke()
        fr = self.over(fr, s)
        g = self.push(self.cabinet(), 1.0)
        fr = fr * (1 - g[..., 3:]) + g[..., :3]
        return self.sign(fr, o["sign"], t, 1420)

    @lru_cache(None)
    def dial(self, key, fw, y):
        """Weighing-machine dial with him inside the ring."""
        n, R = 1000, 480
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        c = cairo.Context(s)
        for r, col in ((R + 14, "6E4A12"), (R + 8, "E3B45C"), (R - 10, "8A6420"), (R - 16, "FBF1DC")):
            c.arc(500, 500, r, 0, 7)
            c.set_source_rgb(*hexc(col))
            c.fill()
        for v in range(60, 101):
            a = self.kg(v)
            big = v % 5 == 0
            r1 = R - 26
            r0 = r1 - (30 if big else 16)
            c.move_to(500 + r0 * math.sin(a), 500 - r0 * math.cos(a))
            c.line_to(500 + r1 * math.sin(a), 500 - r1 * math.cos(a))
            c.set_source_rgb(*INK)
            c.set_line_width(6 if big else 3)
            c.stroke()
            if v % 10 == 0:
                e = self.width(c, str(v), 50, FAT)
                rr = r0 - 34
                c.move_to(500 + rr * math.sin(a) - e.x_advance / 2, 500 - rr * math.cos(a) + e.height / 2)
                c.show_text(str(v))
        g = self.rgba(s)
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        m = np.clip(352 - np.hypot(xx - 500, yy - 500), 0, 1)[..., None]
        im = np.zeros((n, n, 3), np.float32)
        im[148:852, 148:852] = self.crop(key, 704, 704, fw, y)
        g[..., :3] = g[..., :3] * (1 - m) + im * m
        ring = np.exp(-((np.hypot(xx - 500, yy - 500) - 352) / 5) ** 2)[..., None]
        g[..., :3] = g[..., :3] * (1 - ring) + bgr(BRASS) * ring
        return g.astype(np.float32)

    @staticmethod
    def kg(v):
        return math.radians(-138 + (v - 60) / 40 * 276)

    def scale(self, k, t, o):
        fr = self.closet() * 1.0
        q = prog(t - LEAD, o["at"], o["d"])
        v = lerp(o["a"], o["b"], back(q) if o["b"] > o["a"] else eo(q)) + 0.35 * math.sin(t * 23) * math.exp(-3 * max(0, t - LEAD - o["at"] - o["d"])) * (q > 0)
        z = lerp(0.7, 1.0, back(prog(k, 0, 0.3)))
        fr = self.place(fr, np.dstack([np.zeros((1000, 1000, 3), np.float32), self.dial(o["key"], o["fw"], o["y"])[..., 3] * 0.5]), 552, 690, z)
        fr = self.place(fr, self.dial(o["key"], o["fw"], o["y"]), 540, 665, z)
        s, c = self.ctx()
        a = self.kg(v)
        c.translate(540, 665)
        c.scale(z, z)
        c.rotate(a)
        for d, col in ((6, (0, 0, 0, 0.35)), (0, (*RUST, 1))):
            c.move_to(-17 + d, -345 + d)
            c.line_to(d, -462 + d)
            c.line_to(17 + d, -345 + d)
            c.close_path()
            c.set_source_rgba(*col)
            c.fill()
        fr = self.over(fr, s)
        g = self.push(self.cabinet(), 1.12)
        fr = fr * (1 - g[..., 3:]) + g[..., :3]
        return self.sign(fr, o["sign"], t, 1420)

    @lru_cache(None)
    def half(self, key, part):
        im = self.crop(key, W, 1560, 330, 430)
        return im[:690] if part == "head" else im[690:]

    def flip(self, k, t, o):
        """A children's flap book: heads on top, clothes below, turned one at a time."""
        fr = self.closet() * 1.0
        step = 0.2
        part = o["part"]
        ks = o["bodies"] if part == "body" else o["heads"]
        i = min(int(k / step), len(ks) - 1)
        p = eo(clamp((k - i * step) / 0.13)) if i else 1.0
        for name, ys, y1 in (("head", 0, 690), ("body", 700, 1570)):
            if name != part:
                fr[ys:y1] = self.half((o["heads"] if name == "head" else o["bodies"])[0], name)
                continue
            new = self.half(ks[i], name)
            if p < 1:
                d = round((1 - p) * W)
                old = self.half(ks[i - 1], name)
                fr[ys:y1, :d] = old[:, W - d:]
                fr[ys:y1, d:] = new[:, :W - d]
                fr[ys:y1, max(0, d - 6):d + 6] = 0.95
            else:
                fr[ys:y1] = new
        fr[1140:1570] *= np.linspace(1, 0.45, 430, dtype=np.float32)[:, None, None]
        fr[686:704] = bgr(CREAM)
        s, c = self.ctx()                                        # binding rings
        for x in (150, 540, 930):
            for w, col in ((15, "6E4A12"), (9, "E3B45C"), (3, "FFF0BE")):
                c.save()
                c.translate(x, 695)
                c.scale(1, 1.9)
                c.arc(0, 0, 17, 0, 7)
                c.restore()
                c.set_line_width(w)
                c.set_source_rgb(*hexc(col))
                c.stroke()
        return self.sign(self.rack(self.over(fr, s)), o["sign"], t)

    @lru_cache(None)
    def bare(self):
        """An empty wooden hanger."""
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 760, 420)
        c = cairo.Context(s)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        for wd, col in ((19, "6E4A12"), (13, "E3B45C"), (4, "FFF0BE")):
            c.set_source_rgb(*hexc(col))
            c.set_line_width(wd)
            c.arc(380, 42, 27, math.pi * 0.95, math.pi * 2.35)
            c.curve_to(392, 80, 380, 86, 380, 126)
            c.stroke()
        for wd, col, d in ((54, "3A1C0C", 4), (44, "A8683A", 0), (12, "D99A60", -10)):
            c.set_source_rgb(*hexc(col))
            c.set_line_width(wd)
            c.move_to(70, 322 + d)
            c.curve_to(190, 210 + d, 330, 150 + d, 380, 146 + d)
            c.curve_to(430, 150 + d, 570, 210 + d, 690, 322 + d)
            c.stroke()
        for wd, col in ((22, "3A1C0C"), (15, "8E5630")):
            c.set_source_rgb(*hexc(col))
            c.set_line_width(wd)
            c.move_to(96, 330)
            c.line_to(664, 330)
            c.stroke()
        return self.rgba(s)

    def empty(self, k, t, o):
        """Nobody home: one hanger, still swinging."""
        fr = self.closet() * 1.05
        g = self.bare()
        a = 15 * math.exp(-0.75 * k) * math.cos(k * 5.2)
        r = math.radians(a)
        for dx, dy, sh in ((30, 44, 1), (0, 0, 0)):
            q = g
            if sh:
                q = np.zeros_like(g)
                q[..., 3] = cv2.GaussianBlur(g[..., 3], (0, 0), 9) * 0.55
            fr = self.place(fr, q, 540 + dx + 236 * math.sin(r), 92 + dy + 236 * math.cos(r), 1.4, a)
        # a question mark cut from light where he should be
        s, c = self.ctx()
        e = self.width(c, "?", 620, FAT)
        c.move_to(540 - e.width / 2 - e.x_bearing, 1130)
        c.text_path("?")
        c.set_source_rgba(*BRASS, 0.16 + 0.10 * math.sin(t * 5))
        c.fill_preserve()
        c.set_dash([20, 16])
        c.set_dash([20, 16], t * 40)
        c.set_line_width(6)
        c.set_source_rgba(*CREAM, 0.85)
        c.stroke()
        fr = self.over(fr, s)
        p = eo(prog(k, 0, 0.34))
        z = lerp(1.0, ZIN * 0.9, smooth(prog(k, 0, 0.6)))
        fr = self.rack(fr, z)
        if p < 1:
            fr = self.leaves(fr, p * 1.72, z)
        return self.sign(fr, o["sign"], t)

    @lru_cache(None)
    def small(self):
        L = self.leaf()[0]
        g = cv2.resize(L, (153, 306), interpolation=cv2.INTER_AREA)
        return g, np.ascontiguousarray(g[:, ::-1])

    @lru_cache(None)
    def mark(self):
        """FORMA mark on a brass plate."""
        n, R = 560, 250
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        d = np.hypot(xx - 280, yy - 280)
        brush = cv2.GaussianBlur(np.random.default_rng(6).normal(0, 1, (n, n)).astype(np.float32), (41, 1), 0) * 0.10
        l = np.clip(0.95 - 0.22 * ((xx - 280) + (yy - 280)) / R + brush, 0.4, 1.25)
        l = np.where((d > R - 26) & (d < R - 20), l * 0.6, l)[..., None]
        m = np.clip(R - d, 0, 1)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
        c = cairo.Context(s)
        z = 270 / 463
        c.translate(280 - 172 * z, 280 - 231 * z)
        c.scale(z, z)
        c.set_source_rgb(*DARK)
        for q in ((0, 0, 109, 463), (0, 0, 352, 93), (0, 182, 306, 93)):
            c.rectangle(*q)
        c.fill()
        c.set_source_rgb(*RUST)
        c.arc(281, 414, 50, 0, 7)
        c.fill()
        f = self.rgba(s)
        hi = cv2.warpAffine(f[..., 3], np.float32([[1, 0, 3], [0, 1, 4]]), (n, n))[..., None]
        im = bgr(BRASS) * l
        im = np.clip(im + hi * 0.25 * (1 - f[..., 3:]), 0, 1) * (1 - f[..., 3:]) + f[..., :3]
        sh = cv2.GaussianBlur((np.hypot(xx - 290, yy - 296) < R).astype(np.float32), (0, 0), 9) * 0.6
        return np.dstack([im * m[..., None], np.maximum(m, sh)]).astype(np.float32)

    def finale(self, k, t, o):
        """Every door at once. Then the wardrobe shuts, with our plate on it."""
        q = k - 2.0
        fr = self.closet() * 0.8
        for i, key in enumerate(o["keys"]):
            c, r = i % 3, i // 3
            x, y = 72 + c * 318, 76 + r * 316
            p = eo(prog(k, 0.035 * ((i * 5) % 12), 0.26))
            z = 1.0 + 0.02 * k
            im = self.crop(key, 306, 306, 135, 140)
            im = cv2.warpAffine(im, np.float32([[z, 0, 153 * (1 - z)], [0, z, 140 * (1 - z)]]), (306, 306), flags=cv2.INTER_LINEAR)
            fr[y:y + 306, x:x + 306] = im
            if p < 1:
                fr = self.leaves(fr, p * 1.6, 1.0, (x, x + 306, y, y + 306), tex=self.small())
        fr = np.ascontiguousarray(fr).astype(np.float32)
        fr = self.rack(fr, 1.0)
        if q <= 0:
            return self.sign(fr, (40.38, "SAB.", RUST, "ALL SIZES. ALL LIVES."), t, 1450)
        a = 1.72 * (1 - prog(q, 0, 0.34) ** 1.6)
        fr = self.leaves(fr, a, 1.0)
        b = prog(q, 0.42, 0.26)
        if b > 0:
            fr = self.place(fr, self.mark(), 540, 680, lerp(1.7, 1.0, eo(b)), 0, min(1, b * 2))
        gl = (q - 0.85) * 1500
        band = np.exp(-((self.xx + (self.yy - 680) * 0.5 - gl) / 40) ** 2) * (np.hypot(self.xx - 540, self.yy - 680) < 249)
        fr = fr + band[..., None] * 0.5
        return self.sign(fr, (42.95, "A FORMA EDIT", RUST, "HAND FINISHED"), t, 1450)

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
            ws = [self.width(c, x, 66, CAP).x_advance for x in tx]
            f = min(1, 900 / (sum(ws) + 22 * (len(ws) - 1)))
            x, y = W / 2 - (sum(ws) + 22 * (len(ws) - 1)) * f / 2, 1692
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            for a, w, q in zip(tx, ch, ws):
                p = prog(t, w["start"] - 0.05, 0.12)
                live = p > 0 and t < w["end"] + 0.08
                self.width(c, a, 66 * f, CAP)
                c.move_to(x, y)
                c.text_path(a)
                c.set_source_rgba(*INK, 0.9)
                c.set_line_width(14)
                c.stroke_preserve()
                c.set_source_rgba(*(hexc("FFC95A") if live else CREAM), 0.5 + 0.5 * p)
                c.fill()
                x += (q + 22) * f
            return self.over(fr, s)
        return fr


if __name__ == "__main__":
    rz.Reel, rz.LEAD, rz.TAIL, rz.OUT = Reel, LEAD, TAIL, "aamir_almari.mp4"
    rz.main()
