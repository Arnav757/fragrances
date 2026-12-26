"""NAZAR: an Ajay Devgn FORMA edit. Dark noir, eyelid blinks between chapters, condensed words behind him. 9:16, Hinglish voice, no music.

    python studio/reels/ajay_edit.py studio/work/ajay                 # full render -> render/ajay_nazar.mp4
    python studio/reels/ajay_edit.py studio/work/ajay --stills 1 5 12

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
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, LEAD, TAIL = 1080, 1920, 30, 1.0, 3.6
hexc = lambda s: tuple(int(s[i:i + 2], 16) / 255 for i in (0, 2, 4))
AMBER, BONE, STEEL, BLOOD, BLUE, BLACK = map(hexc, ("F0A33A", "F1E9DC", "6FA3B8", "E0361F", "2C6BFF", "060607"))
BIG, TXT, TXI = "Anton", "Barlow Condensed SemiBold", "Barlow Condensed Medium"
FD = Path.home() / ".local/share/fonts/studio"
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
prog = lambda t, a, d: clamp((t - a) / d)
eo = lambda x: 1.0 if x >= 1 else 1 - 2 ** (-10 * x)
lerp = lambda a, b, x: a + (b - a) * x
smooth = lambda x: x * x * (3 - 2 * x)
M = 1.10                                                  # layers are built 10% oversize so moves never show an edge
LW, LH = round(W * M), round(H * M)


def bgr(c):
    return np.array(c[::-1], np.float32)


class Reel:
    def __init__(self, work):
        self.w = work
        self.words = json.loads((work / "voice/words.json").read_text())
        for x in self.words:
            x["start"] += LEAD
            x["end"] += LEAD
        self.T = self.words[-1]["end"] + TAIL
        self.faces = json.loads((work / "faces.json").read_text())
        self.srcw = {f.stem: Image.open(f).size[0] for f in (work / "src").glob("*.jpg")}
        self.chunks = self.make_chunks()
        r = np.random.default_rng(5)
        self.grain = [cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.9)[..., None] * 0.030 for _ in range(4)]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.xx, self.yy = xx, yy
        v = 1 - 0.55 * np.clip(((xx / W - 0.5) * 1.55) ** 2 + ((yy / H - 0.42) * 1.25) ** 2, 0, 1)
        floor = 1 - np.clip((yy - 1290) / 330, 0, 1) ** 1.2 * 0.94
        self.vig = (v * floor)[..., None]
        self.beam = np.exp(-(((xx - W / 2) * 0.93 + (yy - 700) * 0.36) / 300) ** 2)[..., None]
        self.lamp = lambda x, y, s: np.exp(-(((xx - x) / s) ** 2 + ((yy - y) / s) ** 2))[..., None]
        self.redl, self.blul = self.lamp(-60, 500, 720), self.lamp(W + 60, 500, 720)
        self.firel, self.topl = self.lamp(W / 2, 1500, 900), self.lamp(W * 0.8, -100, 1100)
        # (start in voice time, key, face width px, face x, face y, options)
        S = [
            (-LEAD, self.open_eyes, {}),
            (1.38, "01", dict(fw=600, x=560, y=640, word="NAZAR", at=2.38, wy=1230, front=1, col=AMBER, lid=0.32, punch=2.38)),
            (3.28, "05", dict(fw=440, x=430, y=660, word="1991", at=3.5, wy=1215, front=1, label="Pehli film: Phool Aur Kaante", col=BONE)),
            (4.22, "08", dict(fw=160, x=545, y=690, word="BIKES", at=4.40, wy=330, col=AMBER)),
            (5.05, "09", dict(fw=150, x=600, y=560, word="BIKES", at=0, wy=350, col=BONE)),
            (5.60, self.split, {}),
            (6.95, "03", dict(fw=470, x=560, y=620, word="ENTRY", at=7.25, wy=1220, front=1, col=AMBER)),
            (8.03, "13", dict(fw=230, x=520, y=620, word="HISTORY", at=8.03, wy=1190, front=1, col=BONE)),
            (9.24, "04", dict(fw=560, x=530, y=640, word="90s", at=9.35, wy=1200, front=1, col=AMBER, lid=0.2)),
            (10.42, "02", dict(fw=500, x=520, y=650, word="SABKA", at=10.42, wy=1220, front=1, col=BONE)),
            (11.76, self.strips, {}),
            (12.62, "06", dict(fw=640, x=540, y=680, word="SIRF ISKI", at=12.62, wy=1230, front=1, col=AMBER, punch=12.62)),
            (13.56, "14", dict(fw=250, x=560, y=560, gel="cop", lid=0.2, label="Phir aayi vardi")),
            (14.96, "10", dict(fw=300, x=540, y=700, word="SINGHAM", at=14.98, wy=350, col=AMBER, gel="cop", punch=14.98)),
            (16.20, "11", dict(fw=820, x=545, y=330, word="MOOCHH", at=16.25, wy=1190, front=1, col=BONE, gel="cop")),
            (17.48, "11", dict(fw=520, x=540, y=640, word="AVIATORS", at=17.52, wy=1200, front=1, col=AMBER, gel="cop", glint=1)),
            (18.65, "12", dict(fw=225, x=500, y=690, word="CHAAL", at=18.88, wy=320, col=BONE)),
            (20.18, "10", dict(fw=255, x=540, y=700, word="SIDE!", at=20.48, wy=320, col=BLOOD, gel="cop", punch=20.48, shove=1)),
            (21.50, "15", dict(fw=290, x=540, y=680, word="DRISHYAM", at=21.85, wy=350, col=STEEL, gel="cold", lid=0.24)),
            (23.32, "16", dict(fw=330, x=520, y=620, word="SHAANT", at=23.34, wy=1190, front=1, col=BONE, gel="cold", slow=1)),
            (24.44, "15", dict(fw=430, x=540, y=640, gel="cold", slow=1, close=(25.7, 0.75))),
            (27.04, "17", dict(fw=205, x=530, y=520, word="BHOLAA", at=27.36, wy=1215, front=1, col=AMBER, gel="fire", lid=0.2)),
            (28.70, "18", dict(fw=350, x=530, y=640, word="TRISHUL", at=28.75, wy=1200, front=1, col=BONE, gel="fire")),
            (29.55, "18", dict(fw=760, x=540, y=640, word="TOOFAN", at=30.02, wy=1210, front=1, col=BLOOD, gel="fire", punch=30.02)),
            (30.92, "24", dict(fw=205, x=520, y=640, word="OFF CAM", at=31.15, wy=330, col=BONE, lid=0.2)),
            (32.60, "20", dict(fw=250, x=540, y=560, word="BLACK SUIT", at=32.62, wy=1220, front=1, col=BONE, spot=1)),
            (33.90, "19", dict(fw=160, x=560, y=650, word="AMBER", at=33.95, wy=330, col=AMBER, spot=1)),
            (35.52, "21", dict(fw=230, x=560, y=690, word="ZERO", at=35.58, wy=350, col=STEEL)),
            (35.90, "22", dict(fw=205, x=540, y=690, word="EFFORT", at=0, wy=350, col=AMBER)),
            (36.62, self.faces_run, {}),
            (38.34, self.finale, {})]
        self.shots = [(a + LEAD, f, o) for a, f, o in S]

    # ---------------------------------------------------------------- photo layers
    @lru_cache(None)
    def raw(self, k):
        im = cv2.imread(str(self.w / f"img/{k}.png"))
        al = cv2.imread(str(self.w / f"img/{k}_cut.png"), cv2.IMREAD_UNCHANGED)[..., 3]
        r = im.shape[1] / self.srcw[k]
        if k in ("02", "03", "04", "05", "06"):               # trim scan borders
            m = int(im.shape[1] * 0.012)
            im, al = im[m:-m, m:-m], al[m:-m, m:-m]
        else:
            m = 0
        x = im.astype(np.float32) / 255
        g = cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)[..., None]
        x = lerp(g, x, 0.80)                                  # one grade for every source: calmer colour, deeper blacks, split tone
        x = np.clip((x - 0.03) * 1.05, 0, 1)
        x = x ** 1.12
        x = x * (1 + (g - 0.45) * 0.25)
        x = x + (1 - g) ** 3 * bgr((0.004, 0.018, 0.030)) + g ** 2 * bgr((0.030, 0.012, -0.030))
        fx, fy, fw = self.faces[k]
        return (np.clip(x, 0, 1) * 255).astype(np.uint8), al, (fx * r - m, fy * r - m, fw * r)

    @lru_cache(40)
    def layers(self, k, fw, x, y):
        """(base, alpha): full oversize frame with the photo melted into its own blurred backdrop, plus the subject matte."""
        im, al, (fx, fy, f0) = self.raw(k)
        s = max(fw / f0, LW / im.shape[1])
        w, h = im.shape[1] * s, im.shape[0] * s
        px = clamp(x * M - fx * s, LW - w, 0)
        py = y * M - fy * s
        if py > 0 and py < 260:                               # avoid a thin strip above the photo
            py = 0
        A = np.float32([[s, 0, px], [0, s, py]])
        fl = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
        ph = cv2.warpAffine(im, A, (LW, LH), flags=fl, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) / 255
        ma = cv2.warpAffine(al, A, (LW, LH), flags=cv2.INTER_LINEAR).astype(np.float32) / 255
        yy = np.arange(LH, dtype=np.float32)
        cov = np.clip((yy - py) / 170, 0, 1) if py > 1 else np.ones(LH, np.float32)
        if py + h < LH:
            cov = cov * np.clip((py + h - yy) / 200, 0, 1)
        cov = (cov * cov * (3 - 2 * cov))[:, None, None]
        sm = cv2.resize(ph, (LW // 8, LH // 8), interpolation=cv2.INTER_AREA)
        bg = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 14), (LW, LH), interpolation=cv2.INTER_CUBIC) * 0.55
        return ph * cov + bg * (1 - cov), (ma * cov[..., 0])[..., None]

    def warp(self, im, z, dx=0.0, dy=0.0, cy=700):
        z = z / M
        A = np.float32([[z, 0, W / 2 - z * LW / 2 + dx], [0, z, cy - z * cy * M + dy]])
        out = cv2.warpAffine(im, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return out if out.ndim == 3 else out[..., None]

    # ---------------------------------------------------------------- type
    def ctx(self):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        return s, cairo.Context(s)

    @staticmethod
    def over(fr, s, a=1.0):
        s.flush()
        p = np.ndarray((H, W, 4), np.uint8, s.get_data()).astype(np.float32) / 255
        return fr * (1 - p[..., 3:] * a) + p[..., :3] * a

    def width(self, c, t, size, font):
        c.select_font_face(font)
        c.set_font_size(size)
        return c.text_extents(t)

    @lru_cache(16)
    def bigword(self, t, col, wmax=1010, hmax=430):
        """Condensed word at full width; returns premultiplied (H-crop) RGBA float and its height."""
        _, c = self.ctx()
        e = self.width(c, t, 300, BIG)
        sx = wmax / e.width
        sy = min(sx * 1.0, hmax / e.height)
        sx = min(sx, sy * 1.28)
        w, h = math.ceil(e.width * sx) + 40, math.ceil(e.height * sy) + 40
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.select_font_face(BIG)
        c.set_font_size(300)
        c.translate(20, 20)
        c.scale(sx, sy)
        c.move_to(-e.x_bearing, -e.y_bearing)
        c.set_source_rgb(*col)
        c.show_text(t)
        s.flush()
        return np.ndarray((h, s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :w].astype(np.float32) / 255

    def word(self, t, col, k, y, front=False, z=1.0):
        """RGBA frame layer: letters are revealed by a wipe from below, then drift."""
        g = self.bigword(t, col)
        h, w = g.shape[:2]
        p = eo(prog(k, 0, 0.3))
        zz = z * lerp(1.12, 1.0, p) * (1 + 0.012 * k)
        A = np.float32([[zz, 0, W / 2 - zz * w / 2], [0, zz, y - zz * h / 2 + (1 - p) * h * 0.75]])
        o = cv2.warpAffine(g, A, (W, H), flags=cv2.INTER_LINEAR)
        o[int(y + h * zz / 2 + 6):] = 0
        return o * min(1, k / 0.06)

    @lru_cache(None)
    def hindi(self, t, size, col):
        f = ImageFont.truetype(str(FD / "RozhaOne-Regular.ttf"), size, layout_engine=ImageFont.Layout.RAQM)
        l, a, r, b = f.getbbox(t)
        im = Image.new("L", (r - l + 20, b - a + 20))
        ImageDraw.Draw(im).text((10 - l, 10 - a), t, font=f, fill=255)
        m = np.array(im).astype(np.float32)[..., None] / 255
        return np.dstack([m * bgr(col), m])

    def paste(self, fr, g, x, y, a=1.0):
        h, w = g.shape[:2]
        x, y = round(x - w / 2), round(y - h / 2)
        r = fr[y:y + h, x:x + w]
        r[:] = r * (1 - g[..., 3:] * a) + g[..., :3] * a
        return fr

    def label(self, fr, t, k):
        if k < 0:
            return fr
        s, c = self.ctx()
        a = eo(prog(k, 0, 0.5))
        c.set_source_rgba(*AMBER, a)
        c.rectangle(74, 236, 5, 58 * a)
        c.fill()
        self.width(c, t, 54, TXI)
        c.set_source_rgba(0, 0, 0, 0.6 * a)
        c.move_to(101 + 2, 284 + 3)
        c.show_text(t)
        c.set_source_rgba(*BONE, a)
        c.move_to(101 - 24 * (1 - a), 284)
        c.show_text(t)
        return self.over(fr, s)

    # ---------------------------------------------------------------- light, weather
    def light(self, fr, t, k, o):
        gel = o.get("gel")
        sweep = self.warp_beam(lerp(-700, 760, smooth(prog(k, 0.0, 1.5))))
        fr = fr * (0.80 + 0.42 * sweep)
        if gel == "cop":
            a, b = 0.5 + 0.5 * math.sin(t * 8.2), 0.5 - 0.5 * math.sin(t * 8.2)
            fr = fr * (1 - 0.10) + self.redl * bgr(BLOOD) * 0.42 * a ** 2 + self.blul * bgr(BLUE) * 0.46 * b ** 2
        elif gel == "cold":
            g = fr.mean(axis=2, keepdims=True)
            fr = lerp(fr, g * bgr((0.78, 1.0, 1.12)), 0.45) + self.topl * bgr(STEEL) * 0.10
        elif gel == "fire":
            f = 0.75 + 0.15 * math.sin(t * 11) + 0.10 * math.sin(t * 23.7)
            fr = fr + self.firel * bgr((1.0, 0.36, 0.06)) * 0.30 * f
        else:
            fr = fr + self.topl * bgr(AMBER) * 0.05
        if o.get("spot"):
            p = smooth(prog(k, 0, 0.45))
            fr = fr * (0.10 + 0.98 * self.lamp_at(lerp(-200, 560, p), 720, 720))
        return fr

    def warp_beam(self, dx):
        return cv2.warpAffine(self.beam[..., 0], np.float32([[1, 0, dx], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REPLICATE)[..., None]

    def lamp_at(self, x, y, r):
        d = np.hypot(self.xx - x, (self.yy - y) * 0.8)
        return np.clip((r - d) / 200 + 0.5, 0, 1)[..., None]

    def rain(self, fr, t):
        s, c = self.ctx()
        r = np.random.default_rng(2)
        for x, y, v, l in zip(r.uniform(-100, W + 200, 150), r.uniform(0, H, 150), r.uniform(1900, 3000, 150), r.uniform(50, 130, 150)):
            yy = (y + v * t) % (H + 200) - 100
            xx = x - 0.12 * yy
            c.set_source_rgba(0.80, 0.92, 1, 0.10 + l / 900)
            c.set_line_width(1.2 + l / 90)
            c.move_to(xx, yy)
            c.line_to(xx - 0.12 * l, yy + l)
            c.stroke()
        return self.over(fr, s)

    def embers(self, fr, t, n=90):
        s, c = self.ctx()
        r = np.random.default_rng(9)
        for x, y, v, q in zip(r.uniform(0, W, n), r.uniform(0, H, n), r.uniform(220, 620, n), r.uniform(1.5, 6, n)):
            yy = (y - v * t) % H
            c.set_source_rgba(1, 0.45 + 0.4 * abs(math.sin(x)), 0.12, 0.35 + 0.6 * abs(math.sin(t * 6 + x)))
            c.arc(x + 40 * math.sin(t * 2 + y), yy, q, 0, 7)
            c.fill()
        return self.over(fr, s)

    def dust(self, fr, t, n=46):
        s, c = self.ctx()
        r = np.random.default_rng(4)
        for x, y, v, q in zip(r.uniform(0, W, n), r.uniform(0, 1400, n), r.uniform(-26, 26, n), r.uniform(1, 3.4, n)):
            c.set_source_rgba(1, 0.92, 0.78, 0.10 + 0.24 * abs(math.sin(t * 0.9 + x)))
            c.arc((x + v * t) % W, (y - 18 * t) % 1400, q, 0, 7)
            c.fill()
        return self.over(fr, s)

    def lids(self, fr, op, cy=640):
        """Eyelids: op 0 = shut, 1 = wide open. Two curved lids with a soft lash edge."""
        if op >= 1:
            return fr
        u = (self.xx - W / 2) / (W / 2)
        half = op * 1500 * (1 - 0.62 * u * u) - 30 * (1 - op)
        d = np.minimum(self.yy - (cy - half), (cy + half * 0.95) - self.yy)
        return fr * np.clip(d / 46, 0, 1)[..., None]

    # ---------------------------------------------------------------- shots
    def photo(self, key, k, t, o, start):
        """Generic scene: photo, word behind the subject (or in front), subject again, light."""
        b, m = self.layers(key, o["fw"], o["x"], o["y"])
        d = 1 if int(key) % 2 else -1
        z = 1.0 + (0.018 if o.get("slow") else 0.034) * k + 0.07 * (1 - eo(prog(k, 0, 0.35)))
        dx = d * (10 - 9 * k)
        if o.get("shove"):
            q = t - (o["at"] + LEAD)
            dx += 26 * math.sin(q * 40) * math.exp(-7 * q) if q > 0 else 0
        if "punch" in o:
            q = t - (o["punch"] + LEAD)
            z += 0.075 * math.exp(-6 * q) if q >= 0 else 0
        fr = self.warp(b, z, dx)
        if o.get("word"):
            q = t - (o["at"] + LEAD) if o["at"] else k + 0.35
            if q > 0:
                g = self.word(o["word"], o["col"], q, o["wy"])
                if o.get("front"):
                    fr = self.light(fr, t, k, o) * self.vig
                    sh = cv2.warpAffine(g[..., 3], np.float32([[1, 0, 0], [0, 1, 16]]), (W, H))
                    sh = cv2.resize(cv2.GaussianBlur(cv2.resize(sh, (W // 4, H // 4)), (0, 0), 7), (W, H))[..., None]
                    fr = fr * (1 - 0.65 * sh)
                    fr = fr * (1 - g[..., 3:]) + g[..., :3]
                    return self.finish(fr, key, k, t, o)
                a = self.warp(m, z, dx)
                w = fr * (1 - g[..., 3:]) + g[..., :3]
                halo = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 8, H // 8)), (0, 0), 5), (W, H))[..., None]
                w = w * (1 - 0.55 * halo * g[..., 3:] )
                fr = w * (1 - a) + fr * a
        fr = self.light(fr, t, k, o) * self.vig
        return self.finish(fr, key, k, t, o)

    def finish(self, fr, key, k, t, o):
        gel = o.get("gel")
        fr = self.rain(fr, t) if gel == "cold" else self.embers(fr, t) if gel == "fire" else self.dust(fr, t)
        if o.get("glint"):
            q = prog(k, 0.15, 0.7)
            if 0 < q < 1:
                s, c = self.ctx()
                x, y, a = lerp(430, 700, q), 392, math.sin(math.pi * q)
                for L, wd in ((330 * a, 5), (170 * a, 4)):
                    for an in ((0, math.pi / 2) if wd == 5 else (math.pi / 4, 3 * math.pi / 4)):
                        for si in (1, -1):
                            gr = cairo.LinearGradient(x, y, x + si * L * math.cos(an), y + si * L * math.sin(an))
                            gr.add_color_stop_rgba(0, 1, 0.97, 0.88, a)
                            gr.add_color_stop_rgba(1, 1, 0.9, 0.7, 0)
                            c.set_source(gr)
                            c.set_line_width(wd)
                            c.move_to(x, y)
                            c.line_to(x + si * L * math.cos(an), y + si * L * math.sin(an))
                            c.stroke()
                fr = self.over(fr, s)
        if o.get("label"):
            fr = self.label(fr, o["label"], k - 0.12)
        if "close" in o:                                       # lids lower until only the eyes are left
            a, d = o["close"]
            fr = self.lids(fr, lerp(1, 0.072, smooth(prog(t, a + LEAD, d))), 566)
        return fr

    def eyes(self, key, zoom, x=540, y=640):
        return self.layers(key, zoom, x, y)

    def open_eyes(self, k, t, o):
        b, _ = self.layers("06", 1500, 560, 760)              # extreme close-up, eye line near y = 640
        fr = self.warp(b, 1.0 + 0.03 * k, -14 * k, cy=640)
        x = lerp(-250, 760, smooth(prog(k, 0.12, 1.5)))
        fr = fr * (0.05 + 1.25 * np.exp(-((self.xx - x) / 430) ** 2)[..., None])
        op = 0.10 * smooth(prog(k, 0.1, 0.5)) + 0.03 * smooth(prog(k, 1.2, 1.0))
        fr = self.lids(fr, op, 610)
        return self.dust(fr, t)

    def split(self, k, t, o):
        """The 1991 stunt idea: the frame itself splits as he stands across two trucks."""
        b, _ = self.layers("07", 98, 540, 480)
        fr = self.warp(b, 1.10 - 0.09 * eo(prog(k, 0, 0.5)) + 0.02 * k)
        fr = self.light(fr, t, k, {}) * self.vig
        q = k - 0.10
        if q > 0:
            p = eo(prog(q, 0.10, 0.4))                         # the word does the split with him
            for w, x0, x1 in (("SP", 296, 252), ("LIT", 768, 812)):
                g = self.bigword(w, BONE if w == "SP" else AMBER, 460 if w == "SP" else 470, 380)
                fr = self.paste(fr, g, lerp(x0, x1, p), 1235, min(1, q / 0.06))
        return self.dust(fr, t)

    def strips(self, k, t, o):
        fr = np.zeros((H, W, 3), np.float32) + bgr(BLACK)
        ks = (("04", 900, -0.10), ("02", 900, -0.10), ("03", 900, -0.12), ("01", 900, -0.10))
        for i, (key, fw, _) in enumerate(ks):
            q = k - 0.14 * i
            if q <= 0:
                continue
            b, _ = self.layers(key, fw, 560, 760)
            p = eo(prog(q, 0, 0.28))
            f = self.warp(b, 1.0 + 0.03 * k, (1 - p) * (900 if i % 2 else -900), cy=640)
            hh = round(268 * p)
            y0 = 190 + i * 290
            c = 660
            fr[y0 + 134 - hh // 2:y0 + 134 - hh // 2 + hh] = f[c - hh // 2:c - hh // 2 + hh]
        fr = fr * (0.8 + 0.45 * self.warp_beam(lerp(-600, 700, prog(k, 0, 0.9))))
        return self.dust(fr, t)

    def faces_run(self, k, t, o):
        """Every face locked on the same eye line, faster and faster."""
        ks = ("01", "05", "25", "23", "10", "26", "15", "18", "21", "24", "02", "22", "03", "11", "04", "16")
        cut = [0.0]
        d = 0.21
        for _ in ks[1:]:
            cut.append(cut[-1] + d)
            d = max(0.067, d * 0.885)
        i = max(j for j, c in enumerate(cut) if c <= k + 1e-6)
        b, _ = self.layers(ks[i], 520, 540, 660)
        fr = self.warp(b, 1.0 + 0.10 * k / 1.7 + 0.03 * (1 - prog(k - cut[i], 0, 0.07)))
        fr = fr * (0.92 + 0.12 * (i % 2)) * self.vig
        return self.dust(fr, t)

    def finale(self, k, t, o):
        b, m = self.layers("06", 600, 540, 690)
        q0 = 2.55                                             # after the title holds, the eyes close and the logo stays
        z = 1.0 + 0.02 * k + 0.09 * math.exp(-6 * k)
        fr = self.warp(b, z)
        fr = self.light(fr, t, k, {}) * self.vig
        g = self.word("NAZAR", AMBER, k + 0.02, 1215)
        fr = fr * (1 - g[..., 3:]) + g[..., :3]
        fr = self.dust(fr, t)
        h = self.hindi("नज़र", 150, BONE)
        fr = self.paste(fr, h, 880, 260, eo(prog(k, 0.35, 0.5)))
        fr = self.lids(fr, 1 - smooth(prog(k, q0, 0.42)), 640)
        q = k - q0 - 0.40
        if q > 0:
            s, c = self.ctx()
            a = eo(prog(q, 0, 0.5))
            sz = 118
            e = self.width(c, "AJAY DEVGN", sz, BIG)
            c.set_source_rgba(*BONE, a)
            c.move_to(540 - e.width / 2 - e.x_bearing, 1190)
            c.show_text("AJAY DEVGN")
            e = self.width(c, "a FORMA edit", 54, TXI)
            c.set_source_rgba(*AMBER, eo(prog(q, 0.25, 0.4)))
            c.move_to(540 - e.width / 2 - e.x_bearing, 1275)
            c.show_text("a FORMA edit")
            self.mark(c, 540 - 84, 760, 222, q)
            fr = self.over(fr, s)
        return fr

    def mark(self, c, x, y, h, k):
        s = h / 463
        u = [eo(prog(k, d, 0.35)) for d in (0, 0.08, 0.16)]
        c.save()
        c.translate(x, y)
        c.scale(s, s)
        c.set_source_rgb(*BONE)
        c.rectangle(0, 463 - 463 * u[0], 109, 463 * u[0])
        c.rectangle(0, 0, 109 * (u[1] > 0) + 243 * u[1], 93)
        c.rectangle(0, 182, 109 * (u[2] > 0) + 197 * u[2], 93)
        c.fill()
        c.set_source_rgb(*AMBER)
        c.arc(281, 414, 50 * eo(prog(k, 0.32, 0.25)), 0, 7)
        c.fill()
        c.restore()

    # ---------------------------------------------------------------- captions
    def make_chunks(self):
        out, cur = [], []
        for i, w in enumerate(self.words):
            cur.append(w)
            nxt = self.words[i + 1]["start"] if i + 1 < len(self.words) else 1e9
            if len(cur) >= 5 or w["word"][-1] in ".,?" or nxt - w["end"] > 0.5:
                out.append(cur)
                cur = []
        return out

    def caption(self, fr, t):
        for i, ch in enumerate(self.chunks):
            end = min(self.chunks[i + 1][0]["start"] if i + 1 < len(self.chunks) else 1e9, ch[-1]["end"] + 0.6)
            if not ch[0]["start"] - 0.05 <= t < end - 0.05:
                continue
            s, c = self.ctx()
            tx = [w["word"].rstrip(".,") for w in ch]
            tx[0] = tx[0][:1].upper() + tx[0][1:]
            sz, gap = 88, 22
            ws = [self.width(c, x, sz, TXT).x_advance for x in tx]
            tot = sum(ws) + gap * (len(ws) - 1)
            if tot > 940:
                f = 940 / tot
                sz, gap, ws, tot = sz * f, gap * f, [v * f for v in ws], 940
            x = 540 - tot / 2
            for a, w, v in zip(tx, ch, ws):
                p = prog(t, w["start"] - 0.05, 0.14)
                live = p > 0 and t < w["end"] + 0.10
                self.width(c, a, sz, TXT)
                for dx, dy, col, al in ((3, 4, BLACK, 0.8 * p), (0, 0, AMBER if live else BONE, 0.22 + 0.78 * p)):
                    c.set_source_rgba(*col, al)
                    c.move_to(x + dx, 1530 + dy + 8 * (1 - p))
                    c.show_text(a)
                x += v + gap
            return self.over(fr, s)
        return fr

    # ---------------------------------------------------------------- frame
    def frame(self, t):
        i = max(n for n, s in enumerate(self.shots) if s[0] <= t + 1e-6)
        a, f, o = self.shots[i]
        k = t - a
        fr = self.photo(f, k, t, o, a) if isinstance(f, str) else f(k, t, o)
        if o.get("lid"):
            fr = self.lids(fr, smooth(prog(k, -0.02, o["lid"])) ** 1.5 if k < o["lid"] else 1)
        if i + 1 < len(self.shots) and self.shots[i + 1][2].get("lid") and self.shots[i + 1][0] - t < 0.11 and i:
            fr = self.lids(fr, clamp((self.shots[i + 1][0] - t) / 0.11) ** 1.3)
        q = t - (o["punch"] + LEAD) if "punch" in o else 9
        if 0 <= q < 0.16 or (f == self.finale and k < 0.16):       # colour fringe on the hits only
            n = round(10 * (1 - (q if q < 9 else k) / 0.16))
            if n:
                fr = np.dstack([np.roll(fr[..., 0], n, 1), fr[..., 1], np.roll(fr[..., 2], -n, 1)])
        fr = self.caption(fr, t)
        fr = fr + self.grain[int(t * 24) % 4] * (0.35 + fr.mean(axis=2, keepdims=True))
        if t > self.T - 0.4:
            fr = fr * clamp((self.T - t) / 0.4)
        return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)


R = None


def init(work):
    global R
    cv2.setNumThreads(1)
    R = Reel(work)


def seg(a):
    n, f0, f1, out = a
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-threads", "1", "-preset", "veryfast", "-crf", "11", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(R.frame(f / FPS).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    return n


def still(a):
    t, out = a
    cv2.imwrite(str(out), R.frame(t))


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
            pool.map(still, [(t, out / f"s_{t:05.2f}.png") for t in a.stills], chunksize=1)
            return
        cuts = list(range(0, N, 45)) + [N]
        segs = [(i, x, y, out / f"seg_{i:03d}.mp4") for i, (x, y) in enumerate(zip(cuts, cuts[1:])) if y > x]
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
                    str(out / "ajay_nazar.mp4")], check=True)
    for s in segs:
        s[3].unlink()
    print("done", out / "ajay_nazar.mp4")


if __name__ == "__main__":
    main()
