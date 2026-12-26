"""MIXTAPE: a Ranbir Kapoor FORMA edit played as a cassette. Side A is love (warm 70s sleeve art), then the tape flips to Side B, heartbreak. 9:16, Hinglish voice, no music.

    python studio/reels/ranbir_mixtape.py studio/work/ranbir_mix                 # full render -> render/ranbir_mixtape.mp4
    python studio/reels/ranbir_mixtape.py studio/work/ranbir_mix --stills 1 5 12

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
LEAD, TAIL = 0.45, 3.9
CREAM, INK, RUST, ORANGE, MUSTARD, TEAL, ROSE, NIGHT, BLOOD, ICE = map(hexc, (
    "FBEFD9", "2A1710", "C8401F", "F0802B", "F5B83D", "1F7F7A", "F3B8A4", "07080D", "E5202E", "DCE6F2"))
FAT, SERIF, MONO, HAND, CAP = "Bagel Fat One", "Instrument Serif", "Space Mono", "Caveat Brush", "Poppins SemiBold"
SLEEVES = ((CREAM, (RUST, ORANGE, MUSTARD, TEAL), RUST), (MUSTARD, (TEAL, CREAM, ORANGE, RUST), INK), (TEAL, (MUSTARD, ORANGE, RUST, CREAM), CREAM), (ROSE, (CREAM, MUSTARD, RUST, TEAL), RUST))
SIDE_B = ("17", "19", "20", "21", "22", "23", "24", "25", "26", "27", "28", "29", "30")
FLIP = 21.72                                                    # voice time at which the tape is edge-on
TRACKS = ((3.6, "PYAAR"), (5.6, "SAAWARIYA"), (11.5, "WAKE UP SID"), (15.78, "YEH JAWAANI"), (22.8, "DARD"), (24.62, "ROCKSTAR"), (28.2, "TAMASHA"), (31.5, "ANIMAL"), (36.72, "RANBIR"))


class Reel(rz.Reel):
    def __init__(self, work):
        base.Reel.__init__(self, work)
        for x in self.words:
            x["start"] += LEAD - base.LEAD
            x["end"] += LEAD - base.LEAD
        self.T = self.words[-1]["end"] + TAIL
        self.chunks = self.make_chunks()
        self.hx, self.hy = np.meshgrid(np.arange(0, W, 2, np.float32), np.arange(0, H, 2, np.float32))
        self.edge = np.clip(np.hypot((self.xx - W / 2) / 760, (self.yy - 860) / 1180), 0, 1.3)[..., None] ** 2
        A = lambda key, fw, y, word, at, sl, **k: (self.sleeve, dict(key=key, fw=fw, y=y, word=word, at=at, sl=sl, **k))
        B = lambda key, fw, x, y, word=None, at=None, **k: (self.dark, dict(key=key, fw=fw, x=x, y=y, word=word, at=at, **k))
        S = [
            (-LEAD, self.intro, {}),
            (3.56, self.deck, dict(side="A")),
            (4.70, *A("16", 330, 560, "PYAAR", 4.74, 0, heart=1)),
            (5.56, *A("01", 430, 560, "PEHLI FILM", 5.63, 2)),
            (6.64, *A("02", 190, 420, "SAAWARIYA", 6.71, 1)),
            (7.88, self.flop, dict(key="03")),
            (8.98, self.eyes, dict(rows=("01", "34", "32", "12"))),
            (10.16, *A("04", 400, 620, "YAAD", 10.56, 2)),
            (11.50, *A("05", 330, 610, "SID", 12.0, 1)),
            (12.80, *A("06", 230, 430, "AALSI", 12.86, 3)),
            (13.30, *A("09", 330, 540, "CONFUSED", 13.33, 0)),
            (14.28, self.prints, dict(keys=("07", "08", "09", "05"), word="HUMARE JAISA", at=14.65, sl=2)),
            (15.76, *A("10", 270, 590, "BUNNY", 16.07, 0)),
            (17.20, *A("11", 330, 560, "BAG UTHAYA", 17.25, 1)),
            (18.36, *A("13", 330, 520, "GENERATION", 18.91, 3)),
            (19.40, self.prints, dict(keys=("10", "15", "12", "14"), word="GHOOMNA", at=19.57, sl=0, route=1)),
            (20.98, self.flip, {}),
            (24.62, *B("17", 175, 540, 560, "Jordan", 24.68)),
            (25.74, *B("19", 330, 540, 700, "dil toota", 25.78, crack=26.0)),
            (26.68, *B("18", 480, 520, 640, "awaaz", 27.18, waves=27.18)),
            (28.20, *B("24", 430, 560, 640, "Ved", 28.24)),
            (29.36, self.mirror, {}),
            (30.60, self.two, {}),
            (31.50, *B("25", 120, 540, 780)),
            (32.12, *B("26", 330, 560, 560, "ANIMAL", 32.16, punch=32.16)),
            (32.86, *B("27", 420, 500, 600, "ANIMAL", 0)),
            (33.36, self.sameeyes, {}),
            (34.86, *B("29", 400, 520, 640, "bas ab", 34.9)),
            (35.72, *B("30", 560, 560, 680, "darr", 35.76, punch=35.76)),
            (36.70, *A("31", 400, 560, "PYAAR", 36.75, 0, heart=1)),
            (37.62, *B("23", 420, 560, 700, "dard", 37.86)),
            (38.88, *A("32", 440, 600, "RANBIR", 39.0, 2)),
            (39.76, self.fade, {}),
            (41.84, self.finale, {})]
        self.shots = [(a + LEAD, f, o) for a, f, o in S]

    # ---------------------------------------------------------------- sources
    @lru_cache(None)
    def raw(self, k):
        im = cv2.imread(str(self.w / f"img/{k}.png"))
        al = cv2.imread(str(self.w / f"img/{k}_cut.png"), cv2.IMREAD_UNCHANGED)[..., 3]
        r = im.shape[1] / self.srcw[k]
        m = round(im.shape[1] * 0.005)
        im, al = im[m:-m, m:-m], al[m:-m, m:-m]
        x = im.astype(np.float32) / 255
        g = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)[..., None]
        if k in SIDE_B:                                        # cold shadows, colour half gone
            x = lerp(g, x, 0.72)
            x = lerp(x, smooth(np.clip(x, 0, 1)), 0.45)
            x = x * (1 + (0.5 - g) * bgr((-0.10, 0.0, 0.16)))
        else:                                                  # faded warm print
            x = lerp(g, x, 0.95)
            x = 0.035 + 0.965 * lerp(x, smooth(np.clip(x, 0, 1)), 0.22)
            x = x * bgr((1.05, 1.0, 0.91)) + (1 - g) ** 2 * bgr((0.035, 0.012, 0.0))
        fx, fy, fw = self.faces[k]
        return (np.clip(x, 0, 1) * 255).astype(np.uint8), al, (fx * r - m, fy * r - m, fw * r)

    # ---------------------------------------------------------------- the cassette
    @staticmethod
    def rgba(s):
        s.flush()
        return np.ndarray((s.get_height(), s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :s.get_width()].astype(np.float32).copy() / 255

    def tape(self, side, t, name=None, title=True, wound=0.2, logo=False):
        """Draw the cassette, 960x620, reels turning."""
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 960, 640)
        c = cairo.Context(s)
        warm = side == "A"
        body, lab, ink = (hexc("E9672B"), CREAM, INK) if warm else (hexc("15161D"), hexc("D9DCE2"), hexc("14151C"))
        c.translate(20, 20)
        c.set_source_rgba(0, 0, 0, 0.35)
        self.rr(c, 6, 14, 920, 586, 40)
        c.fill()
        g = cairo.LinearGradient(0, 0, 0, 586)
        for p, m in ((0, 1.15), (0.06, 1.0), (0.94, 0.86), (1, 0.6)):
            g.add_color_stop_rgb(p, *[min(1, v * m + (0.05 if p == 0 else 0)) for v in body])
        c.set_source(g)
        self.rr(c, 0, 0, 920, 586, 38)
        c.fill()
        for x, y in ((34, 34), (886, 34), (34, 552), (886, 552)):  # screws
            c.set_source_rgba(0, 0, 0, 0.45)
            c.arc(x, y, 13, 0, 7)
            c.fill()
            c.set_source_rgba(1, 1, 1, 0.35)
            c.set_line_width(4)
            c.move_to(x - 7, y - 5)
            c.line_to(x + 7, y + 5)
            c.stroke()
        c.set_source_rgb(*lab)
        self.rr(c, 62, 44, 796, 396, 22)
        c.fill()
        cols = (RUST, ORANGE, MUSTARD, TEAL) if warm else (BLOOD, hexc("8D1620"), hexc("3B3F4D"), hexc("23252F"))
        for i, q in enumerate(cols):
            c.set_source_rgb(*q)
            c.rectangle(62, 236 + i * 40, 796, 40)
            c.fill()
        self.rr(c, 62, 44, 104, 104, 22)
        c.set_source_rgb(*(RUST if warm else BLOOD))
        c.fill()
        e = self.width(c, side, 92, FAT)
        c.set_source_rgb(*lab)
        c.move_to(114 - e.width / 2 - e.x_bearing, 96 - e.height / 2 - e.y_bearing)
        c.show_text(side)
        c.set_source_rgba(*ink, 0.35)
        c.set_line_width(3)
        for y in (150, 214):
            c.move_to(190, y)
            c.line_to(830, y)
            c.stroke()
        if logo:
            z = 118 / 463
            c.save()
            c.translate(420, 66)
            c.scale(z, z)
            c.set_source_rgb(*ink)
            for q in ((0, 0, 109, 463), (0, 0, 352, 93), (0, 182, 306, 93)):
                c.rectangle(*q)
            c.fill()
            c.set_source_rgb(*(RUST if warm else BLOOD))
            c.arc(281, 414, 50, 0, 7)
            c.fill()
            c.restore()
        elif name:
            n = math.ceil(clamp(title if title is not True else 1) * len(name))
            e = self.width(c, name, 104, HAND)
            z = min(1, 610 / e.width)
            c.save()
            c.translate(200, 142)
            c.scale(z, 1)
            c.set_source_rgb(*ink)
            c.move_to(0, 0)
            c.show_text(name[:n])
            c.restore()
        c.set_source_rgb(*hexc("120C0A"))                      # window and reels
        self.rr(c, 190, 246, 540, 140, 70)
        c.fill()
        c.save()
        self.rr(c, 330, 256, 260, 120, 14)
        c.clip()
        for cx, r in ((264, lerp(215, 95, wound)), (656, lerp(95, 215, wound))):
            c.set_source_rgb(*hexc("4A2B1C"))
            c.arc(cx, 316, r, 0, 7)
            c.fill()
            c.set_source_rgba(1, 1, 1, 0.10)
            c.set_line_width(2)
            for q in range(4):
                c.arc(cx, 316, r - 12 - q * 13, 0, 7)
                c.stroke()
        c.restore()
        for cx in (264, 656):
            c.set_source_rgb(*hexc("F4EFE6"))
            c.arc(cx, 316, 56, 0, 7)
            c.fill()
            c.set_source_rgb(*hexc("120C0A"))
            c.arc(cx, 316, 36, 0, 7)
            c.fill()
            c.save()
            c.translate(cx, 316)
            c.rotate(-t * 3.4)
            c.set_source_rgb(*hexc("F4EFE6"))
            for q in range(6):
                c.rotate(math.pi / 3)
                c.rectangle(-6, -40, 12, 20)
                c.fill()
            c.restore()
        c.set_source_rgba(0, 0, 0, 0.22)                       # head housing
        c.move_to(180, 586)
        c.line_to(216, 474)
        c.line_to(704, 474)
        c.line_to(740, 586)
        c.close_path()
        c.fill()
        for x in (270, 380, 540, 650):
            c.set_source_rgba(0, 0, 0, 0.6)
            c.arc(x, 538, 15, 0, 7)
            c.fill()
        return self.rgba(s)

    # ---------------------------------------------------------------- Side A: record-sleeve art
    def flat(self, sl, t):
        """Whole-frame sleeve: colour with slow sun rings."""
        bg, st, _ = SLEEVES[sl]
        d = np.hypot(self.hx - W / 2, self.hy - 760) + 14 * np.sin(t * 1.4)
        out = np.ones(d.shape + (3,), np.float32) * bgr(bg)
        for i, q in enumerate(st):
            r = 760 - i * 62
            m = np.clip(r - d + 0.5, 0, 1)[..., None]
            out = out * (1 - m) + bgr(q) * m
        m = np.clip(760 - 4 * 62 - d + 0.5, 0, 1)[..., None]
        out = out * (1 - m) + bgr(bg) * m
        return cv2.resize(out.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)

    def fat(self, fr, txt, k, y, col, shadow, wmax=930, size=250):
        """Round 70s letters that drop in one by one with a stacked shadow."""
        if k <= 0:
            return fr
        s, c = self.ctx()
        z = min(1, wmax / self.width(c, txt, size, FAT).x_advance)
        sz = size * z
        x0 = x = W / 2 - self.width(c, txt, sz, FAT).x_advance / 2
        cap = self.width(c, "H", sz, FAT).height
        for i, ch in enumerate(txt):
            adv = self.width(c, ch, sz, FAT).x_advance
            p = back(prog(k, 0.028 * i, 0.26))
            if prog(k, 0.028 * i, 0.26) > 0:
                yy = y + cap / 2 - (1 - p) * 170 + 5 * math.sin(k * 5 + i * 0.7)
                c.save()
                c.translate(x + adv / 2, yy)
                c.rotate((1 - p) * 0.5 * (1 if i % 2 else -1))
                c.set_source_rgb(*(INK if col == CREAM else CREAM))
                c.set_line_width(22)
                c.set_line_join(cairo.LINE_JOIN_ROUND)
                c.move_to(-adv / 2 + 4, 5)
                c.text_path(ch)
                c.stroke()
                c.restore()
            x += adv
        for i, ch in enumerate(txt):
            adv = self.width(c, ch, sz, FAT).x_advance
            if i == 0:
                x = x0
            p = back(prog(k, 0.028 * i, 0.26))
            if prog(k, 0.028 * i, 0.26) > 0:
                yy = y + cap / 2 - (1 - p) * 170 + 5 * math.sin(k * 5 + i * 0.7)
                c.save()
                c.translate(x + adv / 2, yy)
                c.rotate((1 - p) * 0.5 * (1 if i % 2 else -1))
                for d in range(12, -1, -3):
                    c.set_source_rgba(*(shadow if d else col), 1)
                    c.move_to(-adv / 2 + d * 0.7, d)
                    c.show_text(ch)
                c.restore()
            x += adv
        return self.over(fr, s)

    @lru_cache(None)
    def heart(self, col):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 260, 240)
        c = cairo.Context(s)
        c.move_to(130, 215)
        c.curve_to(-60, 100, 40, -30, 130, 62)
        c.curve_to(220, -30, 320, 100, 130, 215)
        c.set_source_rgb(*col)
        c.fill_preserve()
        c.set_source_rgb(*CREAM)
        c.set_line_width(9)
        c.stroke()
        return self.rgba(s)

    def stripes(self, fr, sl, k, t, y0=1165):
        """Four wavy stripes rise and settle under the photo; below them is flat sleeve colour."""
        bg, st, _ = SLEEVES[sl]
        rise = (1 - eo(prog(k, 0, 0.42))) * 200
        a = max(0, int(y0 - 70))
        d = self.yy[a:] - (y0 + rise + 34 * np.sin(self.xx[a:] / 165 + t * 1.5 + sl))
        out = fr[a:]
        for i, q in enumerate(st):
            m = np.clip(d - i * 27, 0, 1)[..., None]
            out = out * (1 - m) + bgr(q) * m
        m = np.clip(d - 4 * 27, 0, 1)[..., None]
        fr[a:] = out * (1 - m) + bgr(bg) * m
        return fr

    def leak(self, fr, k, t):
        """Film-burn light leak on every Side A cut."""
        a = math.exp(-5.5 * k)
        if a < 0.02:
            return fr
        x = lerp(-200, 1300, (t * 0.37) % 1)
        g = np.exp(-(((self.hx - x) / 420) ** 2 + ((self.hy - 500) / 900) ** 2))[..., None] * bgr((1.0, 0.52, 0.16)) * 1.15 * a
        g = cv2.resize(g.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        return 1 - (1 - np.clip(fr, 0, 1)) * (1 - np.clip(g, 0, 1))

    def sleeve(self, k, t, o):
        im = self.crop(o["key"], 1188, 1500, o["fw"] * 1.1, o["y"] * 1.1)
        z = (1.0 + 0.030 * k + 0.10 * (1 - eo(prog(k, 0, 0.35)))) / 1.1
        A = np.float32([[z, 0, W / 2 - 594 * z], [0, z, o["y"] - o["y"] * 1.1 * z]])
        fr = np.zeros((H, W, 3), np.float32)
        fr[:1500] = cv2.warpAffine(im, A, (W, 1500), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        fr = self.stripes(fr, o["sl"], k, t)
        col = SLEEVES[o["sl"]][2]
        fr = self.fat(fr, o["word"], t - o["at"] - LEAD, 1410, col, INK if col != INK else CREAM)
        if o.get("heart"):
            for i, (x, y, s) in enumerate(((170, 1080, 0.8), (930, 1010, 1.1), (840, 300, 0.6))):
                q = k - 0.12 - 0.1 * i
                if q > 0:
                    b = 1 + 0.12 * max(0, math.sin(t * 9)) ** 4
                    fr = self.place(fr, self.heart(RUST), x, y - 40 * q, s * b * back(prog(q, 0, 0.25)), 12 * math.sin(t * 3 + i))
        return self.leak(fr, k, t)

    @lru_cache(None)
    def polaroid(self, key, fw=170):
        g = np.ones((640, 540, 4), np.float32)
        g[..., :3] = bgr(hexc("FFFBF2"))
        g[26:514, 26:514, :3] = self.crop(key, 488, 488, fw, 235)
        return g

    def prints(self, k, t, o):
        """Prints dropped on the sleeve; with a route they are joined by a travelling dotted line."""
        fr = self.flat(o["sl"], t)
        spots = ((300, 440, -9), (780, 500, 7), (310, 930, 6), (775, 985, -6))
        if o.get("route"):
            s, c = self.ctx()
            c.set_source_rgb(*TEAL)
            c.set_line_width(12)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.set_dash([2, 30], -t * 160)
            c.move_to(-40, 210)
            c.curve_to(420, 60, 1300, 300, 780, 700)
            c.curve_to(300, 1000, -300, 700, 120, 1200)
            c.curve_to(300, 1330, 900, 1330, 1130, 1120)
            c.stroke()
            fr = self.over(fr, s)
        for i, (key, (x, y, r)) in enumerate(zip(o["keys"], spots)):
            p = prog(k, 0.10 * i, 0.24)
            if p > 0:
                g = self.polaroid(key)
                e = eo(p)
                fr = self.shade(fr, g, x, y - (1 - e) * 500, 0.92 * lerp(1.25, 1, e), r + (1 - e) * 25 + 1.4 * math.sin(t * 2.4 + i))
        col = SLEEVES[o["sl"]][2]
        return self.leak(self.fat(fr, o["word"], t - o["at"] - LEAD, 1410, col, INK if col != INK else CREAM), k, t)

    def intro(self, k, t, o):
        """A tape drops in, plays, and the camera falls through its window."""
        v = t - LEAD
        dive = smooth(prog(v, 1.72, 0.95))
        fr = self.flat(0, t)
        hit = eo(prog(k, 0.0, 0.42))
        g = self.tape("A", t * (1 + 5 * dive), "Ranbir", prog(v, 0.15, 0.9), 0.15 + 0.02 * k)
        jolt = 14 * math.exp(-9 * max(0, k - 0.30)) * math.sin(k * 60)
        man = self.sticker("31", 1000)
        fr = self.place(fr, man, 540, 640 + (1 - eo(prog(k, 0, 0.3))) * 260 + 200 * dive, 1 + 0.02 * k, 1.5 * math.sin(k * 4), 1 - min(1, 4 * dive))
        z = 0.98 * lerp(1.0, 9.5, dive ** 2.2) * lerp(1.7, 1.0, hit) * (1 + 0.015 * k)
        oy = (640 / 2 - 336) * z                               # keep the window centred while diving
        fr = self.place(fr, g, 540, 1015 - 215 * dive + oy * dive + jolt, z, lerp(-16, -4, hit) * (1 - dive))
        if v < 1.72:
            fr = self.fat(fr, "HIT", v - 0.58, 1420, RUST, INK, size=250)
        q = prog(v, 2.35, 0.33)
        if q > 0:
            kk = v - 2.35
            im = self.crop("22", 1188, 2112, 610, 860)
            zz = (1.0 + 0.30 * (1 - eo(q)) + 0.03 * kk) / 1.1
            ph = cv2.warpAffine(im, np.float32([[zz, 0, W / 2 - 594 * zz], [0, zz, 782 - 860 * zz]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            ph = ph * (1 - 0.75 * smooth(np.clip((self.yy - 1130) / 420, 0, 1)))[..., None]
            fr = lerp(fr, ph, smooth(q))
            fr = self.serif(fr, "feel", v - 2.69, 1300, CREAM, size=420)
        return fr

    def deck(self, k, t, o):
        fr = self.flat(1, t)
        p = back(prog(k, 0, 0.32))
        fr = self.place(fr, self.tape("A", t, "Pyaar", prog(k, 0.25, 0.7), 0.2), 540, 760 + (1 - p) * 900, 1.05, lerp(14, -3, p))
        return self.leak(self.fat(fr, "SIDE A", k - 0.24, 1360, RUST, INK), k, t)

    def flop(self, k, t, o):
        """The tape jams: the picture freezes, colour drains and ribbon spills everywhere."""
        im = self.crop(o["key"], W, 1340, 330, 560)
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)[..., None]
        d = prog(k, 0.05, 0.3)
        fr = np.zeros((H, W, 3), np.float32)
        fr[:1340] = lerp(im, g * bgr(hexc("E8DCCB")), d)
        j = int(30 * math.exp(-5 * k) * math.sin(k * 90))
        fr = np.roll(fr, j, axis=0)
        fr = self.stripes(fr, 0, 1, 0)
        s, c = self.ctx()
        r = np.random.default_rng(8)
        pts = [(-60.0, 230.0)]
        for i in range(9):                                     # down the left edge, clear of his face
            pts.append((70 + 62 * math.sin(i * 2.2), 260 + i * 62.0))
        for i in range(16):                                    # then a tangle across the chest
            pts.append(((110 if i % 2 else 970) + r.uniform(-90, 90), 810 + i * 21 + r.uniform(-45, 45)))
        n = int(1 + eo(prog(k, 0, 0.8)) * (len(pts) - 2))
        for wd, col in ((30, hexc("1D0F0A")), (22, hexc("5A3524")), (4, hexc("A9765A"))):
            c.set_line_width(wd)
            c.set_source_rgb(*col)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.move_to(*pts[0])
            for i in range(1, n + 1):
                a, b = pts[i - 1], pts[i]
                e = pts[min(i + 1, len(pts) - 1)]
                c.curve_to(a[0] + (110 if i > 10 else 30) * math.sin(i * 2.1), a[1] + (90 if i > 10 else 24), b[0] - (e[0] - a[0]) * 0.2, b[1] - (70 if i > 10 else 24), *b)
            c.stroke()
        fr = self.over(fr, s)
        return self.fat(fr, "FLOP!", k - 0.05, 1410, RUST, INK, size=300)

    @lru_cache(None)
    def strip(self, k, w, h, fw):
        im, _, (fx, fy, f0) = self.raw(k)
        s = max(fw / f0, w / im.shape[1])
        ey = fy - 0.16 * f0
        px = clamp(w / 2 - fx * s, w - im.shape[1] * s, 0)
        py = clamp(h / 2 - ey * s, h - im.shape[0] * s, 0)
        return cv2.warpAffine(im, np.float32([[s, 0, px], [0, s, py]]), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) / 255

    def eyes(self, k, t, o):
        fr = self.flat(3, t)
        for i, key in enumerate(o["rows"]):
            p = eo(prog(k, 0.09 * i, 0.3))
            if p <= 0:
                continue
            g = np.ones((272, 1000, 4), np.float32)
            g[..., :3] = bgr(CREAM)
            g[9:-9, 9:-9, :3] = self.strip(key, 982, 254, 600)
            fr = self.shade(fr, g, 540 + (1 - p) * 1100 * (1 if i % 2 else -1), 350 + i * 268, 1.0, (-1.2, 0.9, -0.6, 1.1)[i])
        return self.leak(self.fat(fr, "AANKHEIN", t - 9.42 - LEAD, 1430, RUST, INK), k, t)

    # ---------------------------------------------------------------- the flip
    def flip(self, k, t, o):
        """The cassette turns over in 3D; edge-on, the whole world changes side."""
        v = t - LEAD
        a = math.pi * smooth(prog(v, 21.25, 0.94))
        warm = v < FLIP
        dark = prog(v, FLIP - 0.12, 0.12) if warm else 1.0
        fr = self.flat(1, t) * (1 - 0.9 * dark) if warm else self.void(t)
        name, side = ("Pyaar", "A") if warm else ("Dard", "B")
        g = self.tape(side, t if v < 21.2 or v > 22.5 else 0.3, name, True if warm else prog(v, 23.86, 0.35), 0.85 if warm else 0.12)
        ca, sa = math.cos(a), math.sin(a)
        if not warm:
            ca = -ca
        z = 1.05 * (1 - 0.10 * sa)
        f = 1700
        q = []
        for x, y in ((-480, -320), (480, -320), (480, 320), (-480, 320)):
            yy, zz = y * ca, y * sa * (1 if warm else -1)
            s = z * f / (f + zz)
            q.append((540 + x * s, 780 + yy * s))
        P = cv2.getPerspectiveTransform(np.float32([(0, 0), (960, 0), (960, 640), (0, 640)]), np.float32(q))
        if abs(ca) > 0.02:
            l = cv2.warpPerspective(g, P, (W, H), flags=cv2.INTER_LINEAR)
            l[..., :3] *= 1 - 0.55 * sa
            fr = fr * (1 - l[..., 3:]) + l[..., :3]
        if warm:
            return self.fat(fr, "PALTO", v - 21.58, 1360, RUST, INK) if dark < 0.5 else fr
        if v < 23.84:
            return self.serif(fr, "side B", v - 22.86, 1300, ICE, size=300)
        fr = self.serif(fr, "dard", v - 23.86, 1300, BLOOD, size=420)
        return self.track(fr, t, 0.5 * math.exp(-5 * max(0, v - 23.86)))

    # ---------------------------------------------------------------- Side B
    def void(self, t):
        g = np.exp(-(((self.hx - 540) / 620) ** 2 + ((self.hy - 780) / 640) ** 2))[..., None]
        g = g * bgr(hexc("4A0D16")) * (0.75 + 0.1 * math.sin(t * 2.2)) + bgr(NIGHT)
        return cv2.resize(g.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)

    @lru_cache(None)
    def smask(self, txt, size):
        _, c = self.ctx()
        c.select_font_face(SERIF, cairo.FONT_SLANT_ITALIC)
        c.set_font_size(size)
        e = c.text_extents(txt)
        z = min(1, 960 / e.width)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, math.ceil(e.width * z) + 80, math.ceil(e.height * z) + 60)
        c = cairo.Context(s)
        c.select_font_face(SERIF, cairo.FONT_SLANT_ITALIC)
        c.set_font_size(size * z)
        e = c.text_extents(txt)
        c.move_to(40 - e.x_bearing, 30 - e.y_bearing)
        c.set_source_rgb(1, 1, 1)
        c.show_text(txt)
        return self.rgba(s)[..., 3:]

    def serif(self, fr, txt, k, y, col, size=380):
        """Quiet italic that comes into focus, with worn-tape colour ghosts either side."""
        if k <= 0:
            return fr
        m = self.smask(txt, size)
        p = eo(prog(k, 0, 0.45))
        b = (1 - p) * 16
        if b > 0.6:
            m = cv2.GaussianBlur(m, (0, 0), b)[..., None]
        off = 7 + 26 * (1 - p) + 3 * math.sin(k * 11)
        z = lerp(1.14, 1.0, p) * (1 + 0.012 * k)
        for dx, q, a in ((-off, hexc("1FB8D9"), 0.45), (off, BLOOD, 0.55), (0, col, 1.0)):
            fr = self.place(fr, np.dstack([m * bgr(q), m]).astype(np.float32), 540 + dx, y, z, 0, a * min(1, k / 0.08))
        return fr

    def track(self, fr, t, a):
        """Worn-tape tracking error: bands slip sideways and the channels part."""
        if a < 0.02:
            return fr
        r = np.random.default_rng(int(t * 24))
        fr = fr.copy()
        for _ in range(7):
            y, h = int(r.integers(0, H - 200)), int(r.integers(12, 170))
            fr[y:y + h] = np.roll(fr[y:y + h], int(r.normal(0, 150) * a), axis=1)
        n = int(24 * a)
        if n:
            fr[..., 2] = np.roll(fr[..., 2], n, axis=1)
            fr[..., 0] = np.roll(fr[..., 0], -n, axis=1)
        y = int((t * 1400) % H)
        fr[y:y + 26] = fr[y:y + 26] * 0.6 + 0.4 * a * r.random((len(fr[y:y + 26]), W, 1)).astype(np.float32)
        return fr

    def shadow(self, fr, x=0.82):
        return fr * (1 - x * smooth(np.clip((self.yy - 1060) / 480, 0, 1)))[..., None] * (1 - 0.42 * self.edge)

    def dark(self, k, t, o):
        v = t - LEAD
        b, _ = self.layers(o["key"], o["fw"], o["x"], o["y"])
        pq = v - o["punch"] if "punch" in o else -1
        hit = 0.10 * math.exp(-6 * pq) if pq > 0 else 0
        fr = self.shadow(self.warp(b, 1.0 + 0.028 * k + hit, cy=o["y"]))
        if o["key"] == "17":                                   # stage lamp breathing over the guitar
            fr = fr * 1.35 + self.lamp(W * 0.55, 200, 620) * bgr(hexc("7A3A12")) * (0.35 + 0.1 * math.sin(t * 5))
        if o["key"] == "19":
            fr = fr * 1.7
        if "waves" in o and v > o["waves"]:
            q = v - o["waves"]
            s, c = self.ctx()
            for i in range(6):
                u = (q * 0.9 + i / 6) % 1
                c.set_source_rgba(*CREAM, 0.42 * (1 - u) * min(1, q * 4))
                c.set_line_width(5)
                c.arc(430, 830, 120 + 980 * u, 0, 7)
                c.stroke()
            fr = self.over(fr, s)
        if "crack" in o:
            fr = self.crackit(fr, v - o["crack"])
        if o.get("word"):
            fr = self.serif(fr, o["word"], (v - o["at"]) if o["at"] else 0.8 + k, 1330, BLOOD if o["word"] in ("ANIMAL", "darr", "dard") else CREAM)
        return self.track(fr, t, 0.9 * math.exp(-13 * k) + (0.5 * math.exp(-9 * pq) if pq > 0 else 0))

    def crackit(self, fr, k):
        """The frame splits along a jagged heart-line and the halves slide apart."""
        if k <= 0:
            return fr
        r = np.random.default_rng(4)
        ys = np.linspace(0, H, 15)
        xs = 540 + np.where(np.arange(15) % 2, 1, -1) * r.uniform(30, 120, 15) + (ys - 960) * 0.10
        line = np.interp(np.arange(H), ys, xs)[:, None]
        d = 11 * eo(prog(k, 0, 0.25)) + 8 * k
        L = cv2.warpAffine(fr, np.float32([[1, 0, -d], [0, 1, 10]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
        R = cv2.warpAffine(fr, np.float32([[1, 0, d], [0, 1, -10]]), (W, H), borderMode=cv2.BORDER_REPLICATE)
        lm = np.clip(line - d - self.xx, 0, 1)[..., None]
        rm = np.clip(self.xx - line - d, 0, 1)[..., None]
        return L * lm + R * rm + (1 - lm - rm) * bgr(hexc("B01420"))

    def mirror(self, k, t, o):
        """Three panes of one mirror, each a beat behind the last."""
        im = self.crop("20", 1100, 1500, 175, 640)
        fr = self.void(t) * 0.6
        for i, x in enumerate((192, 540, 888)):
            q = max(0, k - 0.10 * i)
            p = eo(prog(k, 0.09 * i, 0.3))
            if p <= 0:
                continue
            z = 1 + 0.05 * q + 0.04 * i
            c0 = (375, 550, 725)[1]
            A = np.float32([[z, 0, 168 - c0 * z + (i - 1) * 24 * math.sin(k * 1.3)], [0, z, 640 - 640 * z]])
            pane = cv2.warpAffine(im, A, (336, 1180), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if i != 1:
                pane = pane[:, ::-1] * (0.72 if i else 0.6)
            y = int(150 + (1 - p) * (900 if i % 2 else -900))
            a, b = max(0, y), min(H, y + 1180)
            if b > a:
                fr[a:b, x - 168:x + 168] = pane[a - y:b - y]
        fr = self.shadow(fr, 0.7)
        return self.serif(fr, "aaina", t - 29.56 - LEAD, 1345, CREAM)

    def two(self, k, t, o):
        """One face, cut down the middle: the man at the desk and the man inside."""
        a = self.shadow(self.warp(self.layers("22", 560, 540, 640)[0], 1.02 + 0.03 * k, cy=640))
        b = self.shadow(self.warp(self.layers("21", 560, 540, 640)[0], 1.02 + 0.03 * k, cy=640))
        g = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)[..., None]
        b = lerp(g, b, 0.25) * bgr((0.86, 0.96, 1.12))
        e = 540 + (1 - eo(prog(k, 0, 0.3))) * 560
        m = np.clip(self.xx - e, 0, 1)[..., None]
        fr = a * (1 - m) + b * m
        fr = np.where((np.abs(self.xx - e) < 3)[..., None], bgr(CREAM), fr).astype(np.float32)
        return self.track(self.serif(fr, "do log", t - 30.65 - LEAD, 1330, CREAM), t, 0.8 * math.exp(-12 * k))

    def sameeyes(self, k, t, o):
        """The same eyes, Side A over Side B."""
        fr = np.ones((H, W, 3), np.float32) * bgr(NIGHT)
        p = eo(prog(k, 0, 0.35))
        for key, y, d, fw in (("34", 190, -1, 720), ("28", 740, 1, 640)):
            g = self.strip(key, 1140, 520, fw * 1.05)
            z = 1 + 0.03 * k
            g = cv2.warpAffine(g, np.float32([[z, 0, 540 - 570 * z], [0, z, 260 - 260 * z]]), (W, 520), borderMode=cv2.BORDER_REPLICATE)
            if key == "28":
                g = np.clip(g * 1.55, 0, 1)
            x = int((1 - p) * W * d)
            if x < 0:
                fr[y:y + 520, :W + x] = g[:, -x:]
            elif x < W:
                fr[y:y + 520, x:] = g[:, :W - x]
        fr = self.serif(fr, "wahi aankhein", t - 33.4 - LEAD, 1400, CREAM, size=300)
        return self.track(fr, t, 0.8 * math.exp(-12 * k))

    # ---------------------------------------------------------------- ending
    def fade(self, k, t, o):
        """Not seen (he dissolves out of focus), then felt (the picture comes back on a heartbeat)."""
        v = t - LEAD
        felt = v - 40.84
        if felt < 0:
            im = self.crop("32", W, H, 440, 700)
            u = smooth(prog(k, 0.0, 0.85))
            q = max(1, 60 * u)
            sm = cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
            bl = cv2.resize(cv2.GaussianBlur(sm, (0, 0), q / 3 + 0.3), (W, H), interpolation=cv2.INTER_CUBIC)
            fr = lerp(im, bl, min(1, u * 5)) * (1 - 0.72 * u)
            return self.serif(self.shadow(fr, 0.6), "dikhta nahi", v - 39.78, 1330, CREAM, size=300)
        beat = sum(math.exp(-9 * (felt - b)) for b in (0.02, 0.24, 0.80) if felt >= b)
        fr = self.warp(self.layers("33", 470, 560, 660)[0], 1.0 + 0.03 * felt + 0.05 * beat, cy=660)
        fr = self.shadow(fr, 0.55) + 0.20 * beat * np.clip(self.edge, 0, 1) * bgr(RUST)
        return self.leak(self.serif(fr, "mehsoos", v - 40.86, 1330, CREAM, size=340), felt, t)

    def finale(self, k, t, o):
        """Every print orbits the tape; his name is on the label, then ours."""
        fr = self.flat(0, t)
        ring = ("16", "01", "17", "05", "26", "13", "18", "31", "22", "10", "30", "32")
        for i, key in enumerate(ring):
            p = back(prog(k, 0.035 * i, 0.3))
            if p <= 0:
                continue
            a = 2 * math.pi * i / len(ring) + t * 0.32
            fr = self.shade(fr, self.polaroid(key), 540 + 440 * math.cos(a) * p, 800 + 640 * math.sin(a) * p, 0.50 * p, 10 * math.sin(a * 2))
        p = back(prog(k, 0.12, 0.34))
        q = k - 1.75
        logo = q > 0.16
        sq = 1.0
        if 0 < q < 0.32:
            sq = max(0.04, abs(math.cos(math.pi * q / 0.32)))   # quick turn to the FORMA side
        g = self.tape("A", t, "Ranbir Kapoor", prog(k, 0.3, 0.9), 0.5, logo=logo)
        if sq < 1:
            h = max(8, round(640 * sq))
            g = cv2.resize(g, (960, h), interpolation=cv2.INTER_AREA)
        fr = self.place(fr, g, 540, 790, max(0.01, p) * 1.04 * (1 + 0.008 * math.sin(t * 3)), -3)
        if not logo:
            fr = self.fat(fr, "RANBIR", k - 0.45, 1255, RUST, INK, size=210)
            return self.fat(fr, "KAPOOR", k - 0.6, 1450, RUST, INK, size=210)
        return self.fat(fr, "a FORMA edit", q - 0.2, 1330, RUST, INK, wmax=860, size=170)

    # ---------------------------------------------------------------- player bar and captions
    def make_chunks(self):
        out, cur = [], []
        for w in self.words:
            cur.append(w)
            if len(cur) >= 4 or w["word"][-1] in ".,?!":
                out.append(cur)
                cur = []
        return out + ([cur] if cur else [])

    def meter(self, fr, t):
        """Now-playing strip: side, track, tape counter and level bars."""
        v = t - LEAD
        if v < 3.6 or v > 41.8 or 21.0 < v < 22.8:
            return fr
        n = max(i for i, q in enumerate(TRACKS) if q[0] <= v)
        a, name = TRACKS[n]
        end = TRACKS[n + 1][0] if n + 1 < len(TRACKS) else 41.8
        b = 22.8 <= v < 36.72
        col = BLOOD if b else MUSTARD
        s, c = self.ctx()
        c.set_source_rgba(*(NIGHT if b else INK), 0.86)
        self.rr(c, 60, 104, 660, 84, 42)
        c.fill()
        c.set_source_rgb(*col)
        c.arc(102, 146, 28, 0, 7)
        c.fill()
        e = self.width(c, "B" if b else "A", 40, FAT)
        c.set_source_rgb(*(CREAM if b else INK))
        c.move_to(102 - e.width / 2 - e.x_bearing, 146 - e.height / 2 - e.y_bearing)
        c.show_text("B" if b else "A")
        c.select_font_face(MONO, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(36)
        c.set_source_rgb(*CREAM)
        c.move_to(148, 147)
        c.show_text(name)
        c.set_source_rgba(*CREAM, 0.25)
        c.rectangle(148, 163, 420, 6)
        c.fill()
        c.set_source_rgb(*col)
        c.rectangle(148, 163, 420 * prog(v, a, end - a), 6)
        c.fill()
        for i in range(7):
            h = 8 + 40 * abs(math.sin(t * (6 + i * 0.9) + i * 1.9)) * (0.9 if i % 2 else 0.65)
            c.rectangle(596 + i * 14, 168 - h, 9, h)
            c.fill()
        return self.over(fr, s)

    def caption(self, fr, t):
        """Lyrics: the sung word lights up."""
        v = t - LEAD
        b = 21.62 <= v < 36.68 or 37.6 <= v < 38.86 or 2.4 < v < 3.55 or 39.74 <= v < 41.84
        for i, ch in enumerate(self.chunks):
            end = min(self.chunks[i + 1][0]["start"] if i + 1 < len(self.chunks) else 1e9, ch[-1]["end"] + 0.35)
            if not ch[0]["start"] - 0.05 <= t < end - 0.05:
                continue
            s, c = self.ctx()
            tx = [w["word"].rstrip(".,") for w in ch]
            tx[0] = tx[0][:1].upper() + tx[0][1:]
            ws = [self.width(c, x, 62, CAP).x_advance for x in tx]
            tot = sum(ws) + 19 * (len(ws) - 1)
            f = min(1, 860 / tot)
            x, y = W / 2 - tot * f / 2, 1612
            c.set_source_rgba(*(NIGHT if b else INK), 0.0 if b else 0.92)
            self.rr(c, x - 36, y - 66, tot * f + 72, 92, 46)
            c.fill()
            for a, w, q in zip(tx, ch, ws):
                p = prog(t, w["start"] - 0.05, 0.12)
                live = p > 0 and t < w["end"] + 0.08
                self.width(c, a, 62 * f, CAP)
                if b:
                    c.set_source_rgba(0, 0, 0, 0.7)
                    c.move_to(x + 2, y - 2 * f + 4)
                    c.show_text(a)
                c.set_source_rgba(*((hexc("FF6A6A") if b else MUSTARD) if live else CREAM), 0.42 + 0.58 * p)
                c.move_to(x, y - 2 * f)
                c.show_text(a)
                x += (q + 19) * f
            return self.over(fr, s)
        return fr


if __name__ == "__main__":
    rz.Reel, rz.LEAD, rz.TAIL, rz.OUT = Reel, LEAD, TAIL, "ranbir_mixtape.mp4"
    rz.main()
