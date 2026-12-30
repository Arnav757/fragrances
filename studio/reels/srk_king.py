"""PATTE: a Shah Rukh Khan FORMA edit dealt as a deck of cards. Four suits, four sides of him, one King. 9:16, Hinglish voice, no music.

    python studio/reels/srk_king.py studio/work/srk_king                 # full render -> render/srk_king.mp4
    python studio/reels/srk_king.py studio/work/srk_king --stills 1 5 12

Inputs in <work>: img/NN.png + NN_cut.png (lib/photoprep.py), src/NN.jpg, faces.json, voice/{narration.wav,words.json} (lib/hinglish.py).
"""
import math
from functools import lru_cache

import cairo
import cv2
import numpy as np

import ajay_edit as base
import ranveer_zyada as rz
from ajay_edit import H, W, clamp, eo, lerp, prog, smooth
from hrithik_edit import back

hexc, bgr = base.hexc, base.bgr
LEAD, TAIL = 0.35, 3.9
IVORY, INK, RED, GOLD, PALE = map(hexc, ("FBF4E4", "15120F", "C4122B", "D9A441", "FFE7A8"))
DECO, CAP = "Limelight", "Yeseva One"
CW, CH = 900, 1240                                              # card size
FELT = {"c": ("0E4A35", "0A3325"), "s": ("23232B", "08080B"), "h": ("8E1024", "4A0611"), "d": ("142A5C", "080F28"), "k": ("5A0D1C", "1C0308")}
SUITS = "cshd"


class Reel(rz.Reel):
    def __init__(self, work):
        base.Reel.__init__(self, work)
        for x in self.words:
            x["start"] += LEAD - base.LEAD
            x["end"] += LEAD - base.LEAD
        self.T = self.words[-1]["end"] + TAIL
        self.chunks = self.make_chunks()
        self.hx, self.hy = np.meshgrid(np.arange(0, W, 2, np.float32), np.arange(0, H, 2, np.float32))
        x, y = (self.hx - 540) / 100, -(self.hy - 700) / 100
        th = np.arctan2(y, x)
        self.hf = np.log(np.hypot(x, y) / (2 - 2 * np.sin(th) + np.sin(th) * np.sqrt(np.abs(np.cos(th))) / (np.sin(th) + 1.4) + 1e-3) + 1e-3)
        C = lambda t, key, fw, y, rank, word=None, at=None, **k: dict(t=t, key=key, fw=fw, y=y, rank=rank, word=word, at=at, **k)
        S = [
            (-LEAD, self.kings, {}),
            (4.70, self.ace, dict(key="04", fw=230, y=520, s="c", word="PEHLA PATTA", at=4.76, end=6.28)),
            (6.28, self.deal, dict(s="c", cards=(C(6.28, "03", 390, 500, "2", "DILLI", 6.34), C(7.84, "06", 330, 460, "5", "NO GODFATHER", 7.89),
                                                 C(9.00, "05", 280, 440, "8", "NO KHANDAAN", 9.03), C(10.40, "02", 370, 480, "10", "EK SAPNA", 11.23)))),
            (12.20, self.ace, dict(key="10", fw=270, y=520, s="s", word="KAALA PATTA", at=13.12, end=14.42)),
            (14.42, self.deal, dict(s="s", cards=(C(14.42, "07", 340, 470, "7", "BAAZIGAR", 14.46), C(15.90, "11", 150, 440, "J", "DARR", 15.95, hit=1), C(17.12, "09", 360, 520, "Q", "VILLAIN", 17.17), C(17.72, "12", 380, 470, "K", "VILLAIN", 0)))),
            (18.20, self.turn, dict(key="13")),
            (19.45, self.ace, dict(key="16", fw=270, y=520, s="h", word="DIL KA PATTA", at=20.38, end=22.0)),
            (22.00, self.deal, dict(s="h", cards=(C(22.00, "15", 330, 540, "10", "RAJ", 22.05), C(22.72, "17", 330, 460, "J", "RAJ", 0),
                                                  C(23.44, "20", 340, 480, "Q", "RAHUL", 23.49), C(23.96, "19", 320, 440, "K", "RAHUL", 0)))),
            (24.46, self.arms, dict(cuts=((24.46, "14"), (25.55, "18"), (26.10, "22"), (26.46, "21"), (26.80, "14")))),
            (27.40, self.ace, dict(key="23", fw=300, y=570, s="d", word="ACTION", at=28.13, end=29.74)),
            (29.74, self.deal, dict(s="d", cards=(C(29.74, "25", 300, 460, "9", "DON", 29.79, hit=1), C(30.05, "28", 370, 480, "10", "PATHAAN", 30.09, hit=1),
                                                  C(30.56, "29", 270, 420, "J", "PATHAAN", 0), C(30.97, "27", 280, 440, "Q", "JAWAN", 31.01, hit=1),
                                                  C(32.24, "35", 330, 460, "57", "UMAR 57", 32.55)))),
            (33.50, self.storm, dict(s="d", keys=("25", "28", "34", "24", "37", "29", "36", "26", "23", "35"), step=0.13, fin="27", words=((33.79, "SABSE BADI"), (34.88, "HIT!")))),
            (35.54, self.sea, dict(key="31", fw=190, x=300, y=430, word="MANNAT", at=35.76)),
            (37.05, self.sea, dict(key="32", fw=250, x=330, y=350, word="WAHI BHEED", at=37.49)),
            (37.92, self.sea, dict(key="33", fw=300, x=540, y=620, word="WAHI PYAAR", at=37.96, hearts=1)),
            (38.46, self.sea, dict(key="30", fw=136, x=500, y=346, word="WAHI PYAAR", at=0, hearts=1)),
            (39.20, self.storm, dict(s="k", keys=("04", "07", "15", "19", "24", "09", "16", "29", "03", "12", "20", "34"), step=0.125, fin="05", words=((39.55, "PATTE"), (40.0, "BADALTE RAHE")))),
            (41.00, self.deal, dict(s="k", cards=(C(41.00, "35", 330, 460, "K", "BAADSHAH", 41.04), C(42.26, "36", 200, 420, "K", "WAHI RAHA", 42.32)))),
            (43.42, self.finale, {})]
        self.shots = [(a + LEAD, f, o) for a, f, o in S]

    # ---------------------------------------------------------------- sources
    @lru_cache(None)
    def raw(self, k):
        im = cv2.imread(str(self.w / f"img/{k}.png"))
        al = cv2.imread(str(self.w / f"img/{k}_cut.png"), cv2.IMREAD_UNCHANGED)[..., 3]
        r = im.shape[1] / self.srcw[k]
        m = round(im.shape[1] * 0.006)
        im, al = im[m:-m, m:-m], al[m:-m, m:-m]
        x = im.astype(np.float32) / 255
        g = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)[..., None]
        x = np.clip(lerp(g, x, 1.03), 0, 1)
        x = lerp(x, smooth(x), 0.28) * bgr((1.02, 1.0, 0.97))
        fx, fy, fw = self.faces[k]
        return (np.clip(x, 0, 1) * 255).astype(np.uint8), al, (fx * r - m, fy * r - m, fw * r)

    @staticmethod
    def rgba(s):
        s.flush()
        return np.ndarray((s.get_height(), s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :s.get_width()].astype(np.float32).copy() / 255

    # ---------------------------------------------------------------- pips
    @staticmethod
    def pip(c, s, x, y, z, stem=1.0):
        """Path of one suit, centred, about 2z tall."""
        c.save()
        c.translate(x, y)
        c.scale(z, z)
        c.new_path()
        if s in "hs":
            f = 1 if s == "h" else -1
            dy = 0 if s == "h" else -0.12
            c.move_to(0, f * 0.95 + dy)
            c.curve_to(-0.35, f * 0.45 + dy, -1.0, f * 0.15 + dy, -0.98, f * -0.38 + dy)
            c.curve_to(-0.95, f * -0.98 + dy, -0.18, f * -1.02 + dy, 0, f * -0.42 + dy)
            c.curve_to(0.18, f * -1.02 + dy, 0.95, f * -0.98 + dy, 0.98, f * -0.38 + dy)
            c.curve_to(1.0, f * 0.15 + dy, 0.35, f * 0.45 + dy, 0, f * 0.95 + dy)
            c.close_path()
        elif s == "d":
            c.move_to(0, -1.08)
            c.curve_to(0.2, -0.6, 0.5, -0.25, 0.82, 0)
            c.curve_to(0.5, 0.25, 0.2, 0.6, 0, 1.08)
            c.curve_to(-0.2, 0.6, -0.5, 0.25, -0.82, 0)
            c.curve_to(-0.5, -0.25, -0.2, -0.6, 0, -1.08)
            c.close_path()
        else:
            for a, b in ((0, -0.48), (-0.5, 0.22), (0.5, 0.22)):
                c.new_sub_path()
                c.arc(a, b, 0.48, 0, 2 * math.pi)
            c.rectangle(-0.2, -0.3, 0.4, 0.6)
        if s in "cs" and stem > 0.02:
            c.new_sub_path()
            c.move_to(0, 0.2)
            c.curve_to(-0.04, 0.6, -0.12, 0.85 * stem, -0.4 * stem, 1.02 * stem)
            c.line_to(0.4 * stem, 1.02 * stem)
            c.curve_to(0.12, 0.85 * stem, 0.04, 0.6, 0, 0.2)
            c.close_path()
        c.restore()

    @staticmethod
    def ink(s):
        return RED if s in "hd" else INK

    def index(self, c, rank, s, plate=True):
        """Corner rank and suit, top left and (upside down) bottom right."""
        for f in (0, 1):
            c.save()
            if f:
                c.translate(CW, CH)
                c.rotate(math.pi)
            if plate:
                c.set_source_rgb(*IVORY)
                self.rr(c, 0, 0, 150, 236, 40)
                c.fill()
            e = self.width(c, rank, 112, DECO)
            z = min(1, 104 / e.width)
            c.set_source_rgb(*self.ink(s))
            c.save()
            c.translate(80, 124)
            c.scale(z, 1)
            c.move_to(-e.width / 2 - e.x_bearing, 0)
            c.show_text(rank)
            c.restore()
            self.pip(c, s, 80, 180, 38)
            c.fill()
            c.restore()

    def blank(self):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, CW, CH)
        c = cairo.Context(s)
        c.set_source_rgb(*IVORY)
        self.rr(c, 0, 0, CW, CH, 48)
        c.fill()
        return s, c

    def inset(self, card, im, x0=38, y0=38, r=26):
        """Lay a picture into the card with rounded corners."""
        h, w = im.shape[:2]
        m = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(m)
        self.rr(c, 0, 0, w, h, r)
        c.fill()
        a = self.rgba(m)[..., 3:]
        v = card[y0:y0 + h, x0:x0 + w]
        v[..., :3] = v[..., :3] * (1 - a) + im * a

    @lru_cache(None)
    def card(self, key, fw, y, rank, s):
        """Photo card."""
        g = self.rgba(self.blank()[0])
        self.inset(g, self.crop(key, CW - 76, CH - 76, fw, y))
        t = cairo.ImageSurface(cairo.FORMAT_ARGB32, CW, CH)
        self.index(cairo.Context(t), rank, s)
        o = self.rgba(t)
        return g * (1 - o[..., 3:]) + o

    @lru_cache(None)
    def court(self, key, s, fw=225):
        """Double-headed King: the same bust the right way up and upside down, like a real court card."""
        w, h = CW - 76, CH - 76
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        a = np.arctan2(yy - 330, xx - w / 2)
        ray = np.clip(np.sin(a * 22) * 6 + 0.5, 0, 1)[..., None]
        c1, c2 = (("A50F24", "7D0A1A") if s in "hd" else ("1D1B22", "35313B"))
        bg = bgr(hexc(c1)) * ray + bgr(hexc(c2)) * (1 - ray)
        d = np.hypot(yy - 330, xx - w / 2)
        halo = np.clip(3 - np.abs(d - 268), 0, 1)[..., None] + np.clip(3 - np.abs(d - 288) * 2, 0, 1)[..., None]
        bg = bg * (1 - np.clip(halo, 0, 1)) + bgr(GOLD) * np.clip(halo, 0, 1)
        im, al, (fx, fy, f0) = self.raw(key)
        z = fw / f0
        A = np.float32([[z, 0, w / 2 - fx * z], [0, z, 330 - fy * z]])
        fl = cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC
        p = cv2.warpAffine(im, A, (w, h), flags=fl).astype(np.float32) / 255
        m = (cv2.warpAffine(al, A, (w, h), flags=cv2.INTER_LINEAR).astype(np.float32) / 255)[..., None]
        top = bg * (1 - m) + p * m
        d = yy - (h / 2 - 0.22 * (xx - w / 2))
        k = np.clip(0.5 - d, 0, 1)[..., None]
        out = top * k + top[::-1, ::-1] * (1 - k)
        for off, wd, col in ((0, 13, GOLD), (0, 7, IVORY), (0, 2.5, self.ink(s))):
            q = np.clip(wd - np.abs(d - off) + 0.5, 0, 1)[..., None]
            out = out * (1 - q) + bgr(col) * q
        g = self.rgba(self.blank()[0])
        self.inset(g, out.astype(np.float32))
        t = cairo.ImageSurface(cairo.FORMAT_ARGB32, CW, CH)
        c = cairo.Context(t)
        c.set_source_rgb(*GOLD)
        c.set_line_width(6)
        self.rr(c, 54, 54, CW - 108, CH - 108, 18)
        c.stroke()
        self.index(c, "K", s)
        o = self.rgba(t)
        return g * (1 - o[..., 3:]) + o

    @lru_cache(None)
    def reverse(self):
        """Card back: red and gold lattice round the FORMA mark."""
        s, c = self.blank()
        c.set_source_rgb(*hexc("8A0D20"))
        self.rr(c, 34, 34, CW - 68, CH - 68, 28)
        c.fill_preserve()
        c.clip()
        c.set_source_rgba(*GOLD, 0.75)
        c.set_line_width(3)
        for i in range(-30, 50):
            for f in (1, -1):
                c.move_to(i * 58, 0)
                c.line_to(i * 58 + f * CH, CH)
                c.stroke()
        c.set_source_rgb(*GOLD)
        for j in range(44):
            for i in range(34):
                c.arc(i * 29 + 0, j * 29, 4.5 if (i + j) % 2 == 0 else 0.01, 0, 7)
                c.fill()
        c.reset_clip()
        c.set_line_width(8)
        self.rr(c, 60, 60, CW - 120, CH - 120, 20)
        c.stroke()
        for r, col in ((236, GOLD), (222, hexc("5E0713")), (206, GOLD), (201, hexc("8A0D20"))):
            c.set_source_rgb(*col)
            c.arc(CW / 2, CH / 2, r, 0, 7)
            c.fill()
        z = 236 / 463
        c.translate(CW / 2 - 90, CH / 2 - 118)
        c.scale(z, z)
        c.set_source_rgb(*IVORY)
        for q in ((0, 0, 109, 463), (0, 0, 352, 93), (0, 182, 306, 93)):
            c.rectangle(*q)
        c.fill()
        c.set_source_rgb(*GOLD)
        c.arc(281, 414, 50, 0, 7)
        c.fill()
        return self.rgba(s)

    @lru_cache(None)
    def shade_g(self):
        a = np.zeros((CH + 120, CW + 120), np.float32)
        a[60:-60, 60:-60] = 1
        g = np.zeros(a.shape + (4,), np.float32)
        g[..., 3] = cv2.GaussianBlur(a, (0, 0), 24) * 0.55
        return g

    def put_card(self, fr, g, x, y, z=1.0, rot=0.0, turn=0.0, a=1.0):
        """Card with shadow; turn (radians) spins it about its own upright axis, showing the back past 90 degrees."""
        fr = self.place(fr, self.shade_g(), x + 14, y + 24, z, rot, a * abs(math.cos(turn)) ** 0.5)
        if abs(turn) < 0.01:
            return self.place(fr, g, x, y, z, rot, a)
        cs, sn = math.cos(turn), math.sin(turn)
        if cs < 0:
            g, cs = self.reverse(), -cs
            sn = -sn
        r = math.radians(-rot)
        pts = []
        for px, py in ((-CW / 2, -CH / 2), (CW / 2, -CH / 2), (CW / 2, CH / 2), (-CW / 2, CH / 2)):
            f = 2200 / (2200 + px * sn)
            u, v = px * cs * f * z, py * f * z
            pts.append((x + u * math.cos(r) - v * math.sin(r), y + u * math.sin(r) + v * math.cos(r)))
        if cs < 0.03:
            return fr
        P = cv2.getPerspectiveTransform(np.float32([(0, 0), (CW, 0), (CW, CH), (0, CH)]), np.float32(pts))
        l = cv2.warpPerspective(g, P, (W, H), flags=cv2.INTER_LINEAR)
        l[..., :3] *= 1 - 0.45 * abs(sn)
        return fr * (1 - l[..., 3:] * a) + l[..., :3] * a

    # ---------------------------------------------------------------- table
    @lru_cache(None)
    def table(self, s):
        """Felt with a woven lattice of pips; oversize so it can drift."""
        a, b = (bgr(hexc(q)) for q in FELT[s])
        w, h = W + 200, H + 200
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(sf)
        for j in range(22):
            for i in range(13):
                self.pip(c, SUITS[(i + j) % 4] if s == "k" else s, i * 100 + (50 if j % 2 else 0), j * 100, 25)
                c.set_source_rgba(*GOLD, 0.17)
                c.fill()
        p = self.rgba(sf)
        out = np.ones((h, w, 3), np.float32) * a
        n = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.2)[..., None]
        out = out * (1 + 0.10 * n)
        return out * (1 - p[..., 3:]) + p[..., :3], b

    @lru_cache(None)
    def pool(self):
        d = np.clip(np.hypot((self.xx - 540) / 900, (self.yy - 700) / 1150), 0, 1)
        return smooth(1 - d)[..., None]

    def felt(self, s, t):
        g, b = self.table(s)
        o = int((t * 34) % 200)
        g = g[o:o + H, o // 2:o // 2 + W]
        p = self.pool()
        return g * (0.35 + 0.95 * p) * 1.0 + b * (1 - p) * 0.4

    def title(self, fr, txt, k, y=1452, wmax=960, size=200):
        """Deco gold letters turned over one at a time, like cards."""
        if k <= 0:
            return fr
        s, c = self.ctx()
        z = min(1, wmax / self.width(c, txt, size, DECO).x_advance)
        sz = size * z
        x = W / 2 - self.width(c, txt, sz, DECO).x_advance / 2
        cap = self.width(c, "H", sz, DECO).height
        for i, ch in enumerate(txt):
            adv = self.width(c, ch, sz, DECO).x_advance
            p = prog(k, 0.026 * i, 0.22)
            if p > 0:
                c.save()
                c.translate(x + adv / 2, y + cap / 2)
                c.scale(max(0.02, back(p)), 1)
                c.set_line_join(cairo.LINE_JOIN_ROUND)
                c.move_to(-adv / 2, 0)
                c.text_path(ch)
                c.set_source_rgba(*INK, 0.92)
                c.set_line_width(20)
                c.stroke_preserve()
                g = cairo.LinearGradient(0, -cap, 0, 0)
                sh = 0.5 + 0.42 * math.sin(k * 2.6 - i * 0.45)
                for q, col in ((0, PALE), (clamp(sh - 0.22), GOLD), (clamp(sh), (1, 0.98, 0.88)), (clamp(sh + 0.22), GOLD), (1, hexc("A86F1F"))):
                    g.add_color_stop_rgb(q, *col)
                c.set_source(g)
                c.fill()
                c.restore()
            x += adv
        return self.over(fr, s)

    # ---------------------------------------------------------------- scenes
    def kings(self, k, t, o):
        """Four Kings fan out; three are thrown away; one is left."""
        v = t - LEAD
        fr = self.felt("k", t)
        ks = (("03", "c"), ("08", "s"), ("27", "d"), ("01", "h"))
        shut = smooth(prog(v, 2.20, 0.42))
        solo = eo(prog(v, 3.05, 0.45))
        for i, (key, s) in enumerate(ks):
            p = eo(prog(k, 0.13 * (i - 1), 0.42)) if i else 1.0
            if p <= 0:
                continue
            last = i == 3
            gx, gy = ((288, 400), (792, 412), (288, 1036), (792, 1048))[i]
            x, y = lerp(gx, 540, shut), lerp(gy, 760, shut)
            rot, z = (-3, 2.5, 2, -3)[i] * (1 - shut) + (0, 3, -3, 0)[i] * shut, lerp(0.51, 0.72, shut)
            x += (1 - p) * 900
            y += (1 - p) * 300
            rot -= (1 - p) * 60
            away = prog(v, 2.72 + 0.10 * i, 0.38) ** 2
            if not last and away > 0:
                an = (2.6, 4.2, 5.6)[i]
                x += math.cos(an) * 1500 * away
                y += math.sin(an) * 1700 * away
                rot += 260 * away
                z *= 1 + 0.5 * away
            if last:
                z = lerp(z, 1.0, solo)
                y = lerp(y, 760, solo)
            if away < 1 or last:
                turn = math.pi * (1 - smooth(prog(k, 0.13 * (i - 1), 0.40))) if i else 0
                if last and solo > 0:
                    turn = 2 * math.pi * (1 - solo) if solo < 0.995 else 0
                fr = self.put_card(fr, self.court(key, s), x, y, z * (1 + 0.012 * math.sin(t * 2 + i)), rot, turn)
        if v < 2.2:
            return self.title(fr, "4 BAADSHAH", v - 0.54)
        return self.title(fr, "SIRF EK", v - 3.61, size=230) if v > 3.6 else self.title(fr, "BOLLYWOOD", v - 2.21)

    def mask_pip(self, s, z, x=CW / 2, y=CH / 2, rot=0.0, stem=1.0):
        q = cairo.ImageSurface(cairo.FORMAT_ARGB32, CW, CH)
        c = cairo.Context(q)
        c.translate(x, y)
        c.rotate(rot)
        self.pip(c, s, 0, 0, z, stem)
        c.fill()
        return self.rgba(q)[..., 3:]

    @lru_cache(None)
    def ace_base(self, s):
        q, c = self.blank()
        c.set_source_rgb(*GOLD)
        c.set_line_width(6)
        self.rr(c, 40, 40, CW - 80, CH - 80, 26)
        c.stroke()
        g = self.rgba(q)
        t = cairo.ImageSurface(cairo.FORMAT_ARGB32, CW, CH)
        self.index(cairo.Context(t), "A", s, plate=True)
        return g, self.rgba(t)

    def ace(self, k, t, o):
        """Ace: he is inside the pip, then the pip opens until he fills the card."""
        v = t - LEAD
        s = o["s"]
        fr = self.felt(s, t)
        g, ix = self.ace_base(s)
        im = np.zeros((CH, CW, 3), np.float32)
        im[38:-38, 38:-38] = self.crop(o["key"], CW - 76, CH - 76, o["fw"], o["y"])
        op = prog(v, o["end"] - 0.62, 0.5) ** 2.2
        z = 372 * back(prog(k, 0.16, 0.34)) * (1 + 0.03 * k) * (1 + 4.2 * op)
        if z > 4:
            m = self.mask_pip(s, z, y=lerp(CH / 2, o["y"] + 60, op))
            edge = np.clip(cv2.GaussianBlur(m[..., 0], (0, 0), 5) * 2.2, 0, 1)[..., None] * (1 - m)
            inside = np.zeros((CH, CW, 1), np.float32)
            inside[38:-38, 38:-38] = 1
            m = np.maximum(m, smooth(prog(op, 0.12, 0.35)))           # stem and gaps close as it opens
            m, edge = m * inside, edge * inside * (1 - prog(op, 0.12, 0.35))
            col = g[..., :3] * (1 - edge) + bgr(self.ink(s)) * edge
            g = np.dstack([col * (1 - m) + im * m, g[..., 3:]])
        g = g * (1 - ix[..., 3:]) + ix
        p = eo(prog(k, 0, 0.45))
        fr = self.put_card(fr, g.astype(np.float32), 540 + (1 - p) * 700, 760 + (1 - p) * 500, 1.0 + 0.012 * k, (1 - p) * -38 - 1.5, math.pi * (1 - smooth(prog(k, 0, 0.34))))
        return self.title(fr, o["word"], v - o["at"])

    def deal(self, k, t, o):
        """Cards land on the pile, each on its word."""
        v = t - LEAD
        fr = self.felt(o["s"], t)
        cs = [q for q in o["cards"] if q["t"] <= v + 1e-6]
        suit = "h" if o["s"] == "k" else o["s"]
        n = len(cs)
        for j, q in enumerate(cs):
            if j < n - 3:
                continue
            r = np.random.default_rng(int(q["key"]) * 7)
            kk = v - q["t"]
            p = eo(prog(kk, 0, 0.42))
            side = 1 if (j + int(q["key"])) % 2 else -1
            sit = r.uniform(3, 7) * side if j < n - 1 else 1.4 * side
            rest = sit if j == n - 1 else lerp(1.4 * side, sit, eo(prog(v - cs[j + 1]["t"], 0, 0.3)))
            x = 540 + (1 - p) * 950 * side + (0 if j == n - 1 else r.uniform(-24, 24))
            fall = prog(kk, 0, 0.30)
            sh = 0
            if q.get("hit") and j == n - 1:
                sh = 20 * math.exp(-8 * max(0, kk - 0.15)) * math.sin(kk * 85)
            g = self.card(q["key"], q["fw"], q["y"], q["rank"], suit)
            fr = self.put_card(fr, g, x + sh, 760 + (1 - p) * 260, lerp(1.35, 1.0, p) + (0.014 * kk if j == n - 1 else 0), rest + (1 - p) * 50 * side, 0 if fall >= 1 else math.pi * (1 - smooth(fall)) * side)
        q = cs[-1]
        if q["word"]:
            return self.title(fr, q["word"], v - q["at"] if q["at"] else 1.0 + v - q["t"], size=230 if len(q["word"]) < 8 else 200)
        return fr

    def turn(self, k, t, o):
        """Turn a spade upside down, lose the stem, and it is a heart."""
        v = t - LEAD
        fr = self.felt("s", t)
        u = smooth(prog(v, 18.36, 0.36))
        fr = lerp(fr, self.felt("h", t), eo(prog(v, 18.55, 0.4)))
        g, _ = self.ace_base("h")
        beat = max(0, math.sin((v - 18.75) * 9)) ** 5 * 0.05 if v > 18.75 else 0
        z = 385 * (1 + beat) * (1 + 0.03 * k)
        m = self.mask_pip("s", z, rot=math.pi * u, stem=1 - u)
        im = np.zeros((CH, CW, 3), np.float32)
        src = self.raw(o["key"])[0]
        q = 830 / src.shape[1]
        im = cv2.warpAffine(src, np.float32([[q, 0, 35], [0, q, CH / 2 - 420]]), (CW, CH), flags=cv2.INTER_AREA).astype(np.float32) / 255
        a = smooth(prog(v, 18.62, 0.22))
        col = bgr(tuple(lerp(p, q, u) for p, q in zip(INK, RED)))
        fill = np.ones((CH, CW, 3), np.float32) * col * (1 - a) + im * a
        edge = np.clip(cv2.GaussianBlur(m[..., 0], (0, 0), 6) * 2.2, 0, 1)[..., None] * (1 - m) * a
        c = g[..., :3] * (1 - edge) + bgr(RED) * edge
        g = np.dstack([c * (1 - m) + fill * m, g[..., 3:]]).astype(np.float32)
        p = eo(prog(k, 0, 0.28))
        fr = self.put_card(fr, g, 540, 760, lerp(1.25, 1.0, p), lerp(8, -1, p))
        return self.title(fr, "DIL LE GAYA", v - 18.55)

    def hearts(self, fr, t, k, n=16, a=1.0, face=None):
        s, c = self.ctx()
        r = np.random.default_rng(21)
        for i in range(n):
            x, sp, z, ph = r.uniform(30, W - 30), r.uniform(260, 520), r.uniform(16, 46), r.uniform(0, 2100)
            y = H + 80 - (ph + t * sp) % (H + 300)
            x += 26 * math.sin(t * 2 + i)
            q = clamp((math.hypot(x - face[0], y - face[1]) - face[2]) / 90) if face else 1   # stay off his face
            self.pip(c, "h", x, y, z)
            c.set_source_rgba(*((1, 0.35, 0.42) if i % 3 else PALE), a * min(1, k * 4) * 0.9 * q)
            c.fill()
        return self.over(fr, s)

    def arms(self, k, t, o):
        """The pose: he bursts out of the frame while hearts rush outward behind him."""
        v = t - LEAD
        i = max(n for n, q in enumerate(o["cuts"]) if q[0] <= v + 1e-6)
        a, key = o["cuts"][i]
        kk = v - a
        cols = ((hexc("C4122B"), hexc("8E0A1E")), (hexc("F2B8B0"), hexc("E8798A")), (hexc("8E0A1E"), hexc("D9A441")), (hexc("FBF4E4"), hexc("D8283F")), (hexc("C4122B"), hexc("F2B8B0")))[i]
        m = np.clip(np.sin(self.hf * 6.5 - t * 7) * 7 + 0.5, 0, 1)[..., None]
        fr = cv2.resize((bgr(cols[0]) * (1 - m) + bgr(cols[1]) * m).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        im, al, (fx, fy, f0) = self.raw(key)
        p = back(prog(kk, 0, 0.30))
        z = 1140 / im.shape[1] * lerp(0.72, 1.0, p) * (1 + 0.035 * kk)
        top = {"14": 470, "18": 400, "22": 900, "21": 470}[key]
        px = 540 - (im.shape[1] / 2) * z
        A = np.float32([[z, 0, px], [0, z, top - fy * z + (1 - p) * 220]])
        ph = cv2.warpAffine(im, A, (W, H), flags=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC).astype(np.float32) / 255
        ma = cv2.warpAffine(al, A, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255
        end = top + (im.shape[0] - fy) * z                      # melt the cut bottom edge away if it shows
        ma = (ma * np.clip((end - 8 - self.yy) / 140, 0, 1))[..., None]
        fr = self.hearts(fr, t, k, 18)
        sh = cv2.GaussianBlur(cv2.resize(ma, (W // 4, H // 4)), (0, 0), 7)
        sh = cv2.resize(sh, (W, H))[..., None]
        sh = np.roll(sh, 22, axis=0) * 0.5
        fr = fr * (1 - sh * (1 - ma))
        fr = fr * (1 - ma) + ph * ma
        fr = fr * (1 - 0.62 * smooth(np.clip((self.yy - 1230) / 420, 0, 1)))[..., None]
        if v < 25.55:
            return self.title(fr, "BAAHEIN KHULI", v - 24.51)
        return self.title(fr, "PIGHAL GAYI", v - 26.46) if v >= 26.44 else self.title(fr, "DUNIYA", v - 25.79)

    def storm(self, k, t, o):
        """Cards thrown at the camera, and the last one stays."""
        v = t - LEAD
        fr = self.felt(o["s"], t)
        suit = "h" if o["s"] == "k" else o["s"]
        n = len(o["keys"])
        rk = ("A", "3", "5", "7", "9", "J", "Q", "K", "2", "4", "6", "8")
        r = np.random.default_rng(5)
        fin = eo(prog(k, 0.02, 0.3))
        fr = self.put_card(fr, self.card(o["fin"], 300, 460, "K", suit), 540, 760, 0.92 + 0.02 * k, 1.2)
        for i in range(n - 1, -1, -1):
            an, sp = r.uniform(0, 6.28), r.uniform(200, 420) * (1 if i % 2 else -1)
            u = prog(k, i * o["step"], 0.42)
            if u >= 1:
                continue
            q = u ** 1.8
            tw = o["keys"][i]
            fr = self.put_card(fr, self.card(tw, 330, 470, rk[i % 12], SUITS[i % 4] if o["s"] == "k" else suit),
                               540 + math.cos(an) * 1500 * q, 760 + math.sin(an) * 1900 * q, 0.92 + 0.02 * k + 0.7 * q, (i % 3 - 1) * 3 + sp * q)
        w = [x for x in o["words"] if v >= x[0]]
        return self.title(fr, w[-1][1], v - w[-1][0], size=240) if w else fr

    def sea(self, k, t, o):
        """Outside Mannat: full picture, gold edge, and the crowd's love rising."""
        v = t - LEAD
        b, _ = self.layers(o["key"], o["fw"], o["x"], o["y"])
        fr = self.warp(b, 1.0 + 0.05 * k + 0.08 * (1 - eo(prog(k, 0, 0.3))), cy=o["y"])
        fr = fr * (1 - 0.80 * smooth(np.clip((self.yy - 1080) / 480, 0, 1)))[..., None]
        s, c = self.ctx()
        c.set_source_rgb(*GOLD)
        c.set_line_width(7)
        self.rr(c, 30, 30, W - 60, H - 60, 44)
        c.stroke()
        fr = self.over(fr, s)
        if o.get("hearts"):
            fr = self.hearts(fr, t, 1, 24, face=(o["x"], o["y"] + 60, 300))
        return self.title(fr, o["word"], v - o["at"] if o["at"] else 1 + k)

    def finale(self, k, t, o):
        """The whole deck opens into a wheel behind one King, who turns over to show whose deck it is."""
        fr = self.felt("k", t)
        ks = ("04", "07", "15", "23", "03", "09", "17", "28", "05", "12", "20", "27", "02", "08", "19", "35")
        n = len(ks)
        for i in range(n):
            p = back(prog(k, 0.022 * i, 0.32))
            if p <= 0:
                continue
            a = 2 * math.pi * i / n + t * 0.22
            x, y = 540 + 560 * p * math.sin(a), 790 - 660 * p * math.cos(a)
            fr = self.put_card(fr, self.card(ks[i], 330, 470, ("A", "7", "10", "9", "2", "Q", "J", "10", "8", "9", "Q", "J", "5", "K", "K", "K")[i], "cshd"[i % 4]),
                               x, y, 0.40, -math.degrees(a))
        fr = fr * (1 - 0.82 * smooth(np.clip((self.yy - 1180) / 260, 0, 1)))[..., None]
        q = k - 1.9
        u = smooth(prog(q, 0, 0.55))
        z = lerp(1.6, 0.86, eo(prog(k, 0, 0.35))) * (1 + 0.008 * math.sin(t * 2.4))
        fr = self.put_card(fr, self.court("01", "h"), 540, 770, z, -1.5, math.pi * u if 0 < u < 1 else 0) if u < 1 else self.put_card(fr, self.reverse(), 540, 770, z, -1.5)
        if q < 0.2:
            return self.title(fr, "KING KHAN", k - 0.12, y=1470, size=230)
        return self.title(fr, "a FORMA edit", q - 0.35, y=1470, wmax=820)

    # ---------------------------------------------------------------- suit row and captions
    def make_chunks(self):
        out, cur = [], []
        for w in self.words:
            cur.append(w)
            if w["word"][-1] in ".,?!" or w is self.words[-1]:
                n = math.ceil(len(cur) / 4)
                z = math.ceil(len(cur) / n)
                out += [cur[i:i + z] for i in range(0, len(cur), z)]
                cur = []
        return out

    def meter(self, fr, t):
        """Four suits at the top; the one in play is lit."""
        v = t - LEAD
        if not 4.7 <= v < 43.4:
            return fr
        cur = 0 if v < 12.2 else 1 if v < 18.6 else 2 if v < 27.4 else 3 if v < 35.54 else 4
        s, c = self.ctx()
        for i, q in enumerate(SUITS):
            on = i == cur or cur == 4
            z = 25 if on else 17
            self.pip(c, q, 540 + (i - 1.5) * 86, 78, z)
            c.set_source_rgba(0, 0, 0, 0.55)
            c.set_line_width(6)
            c.stroke_preserve()
            c.set_source_rgba(*(PALE if on else GOLD), 1 if on else 0.55)
            c.fill()
        return self.over(fr, s)

    def caption(self, fr, t):
        for i, ch in enumerate(self.chunks):
            end = min(self.chunks[i + 1][0]["start"] if i + 1 < len(self.chunks) else 1e9, ch[-1]["end"] + 0.35)
            if not ch[0]["start"] - 0.05 <= t < end - 0.05:
                continue
            s, c = self.ctx()
            tx = [w["word"].rstrip(".,") for w in ch]
            tx[0] = tx[0][:1].upper() + tx[0][1:]
            ws = [self.width(c, x, 72, CAP).x_advance for x in tx]
            tot = sum(ws) + 22 * (len(ws) - 1)
            f = min(1, 900 / tot)
            x, y = W / 2 - tot * f / 2, 1640
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            for a, w, q in zip(tx, ch, ws):
                p = prog(t, w["start"] - 0.05, 0.12)
                live = p > 0 and t < w["end"] + 0.08
                self.width(c, a, 72 * f, CAP)
                c.move_to(x, y)
                c.text_path(a)
                c.set_source_rgba(0, 0, 0, 0.75)
                c.set_line_width(13)
                c.stroke_preserve()
                c.set_source_rgba(*(hexc("FFC94D") if live else IVORY), 0.45 + 0.55 * p)
                c.fill()
                x += (q + 22) * f
            return self.over(fr, s)
        return fr


if __name__ == "__main__":
    rz.Reel, rz.LEAD, rz.TAIL, rz.OUT = Reel, LEAD, TAIL, "srk_king.mp4"
    rz.main()
