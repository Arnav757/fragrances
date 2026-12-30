"""24K: a Yash FORMA edit. Buried in coal, broken open by a hammer, poured as gold. 9:16, English voice, no music.

    python studio/reels/yash_24k.py studio/work/yash                 # full render -> render/yash_24k.mp4
    python studio/reels/yash_24k.py studio/work/yash --stills 1 5 12

Inputs in <work>: img/NN.png + NN_cut.png (lib/photoprep.py), src/NN.jpg, faces.json, voice/{narration.wav,words.json} (lib/hinglish.py).
Every cue is tied to a spoken word, so a new voice take re-times the whole film.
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

hexc, bgr = base.hexc, base.bgr
LEAD, TAIL = 0.35, 4.7
COAL, GOLD, PALE, EMBER, BONE, IRON = map(hexc, ("0B0A09", "E3A93C", "FFE7A6", "FF7A1A", "F3E8D2", "8C8A86"))
STEN, CAP = "Saira Stencil One", "Saira ExtraCondensed ExtraBold"


def noise(h, w, cell, seed, tile=False):
    r = np.random.default_rng(seed)
    g = r.normal(0, 1, (h // cell + 3, w // cell + 3)).astype(np.float32)
    if tile:                                                     # wraps on both axes
        n, m = h // cell, w // cell + (w % cell > 0)
        big = cv2.resize(np.tile(g[:n, :m], (3, 3)), (3 * w, 3 * h), interpolation=cv2.INTER_CUBIC)
        return big[h:2 * h, w:2 * w]
    return cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)


class Reel(sk.Reel):
    def __init__(self, work):
        base.Reel.__init__(self, work)
        for x in self.words:
            x["start"] += LEAD - base.LEAD
            x["end"] += LEAD - base.LEAD
        self.T = self.words[-1]["end"] + TAIL
        self.chunks = self.make_chunks()
        key = [w["word"].strip(".,?!'").lower() for w in self.words]

        def at(word, n=0, d=0.0):
            return self.words[[i for i, k in enumerate(key) if k == word][n]]["start"] + d
        self.at = at
        F = self.full
        self.crack = at("hammer", 0, 0.62)                       # the blow lands in the pause after "hammer"
        self.shots = [
            (0.0, self.bury, dict(fade=0)),
            (at("a", 0, -0.06), F, dict(key="25", fw=300, y=900, sat=0.10, z=0.03)),
            (at("bengaluru", 0, -0.10), self.ticket, dict(fade=0.12)),
            (at("only", 0, -0.12), self.iron, dict(key="24", fw=430, y=560, txt="₹300", hit=at("three"))),
            (at("no", 0, -0.06), self.crate, dict(fade=0.1)),
            (at("just", 0, -0.08), self.stage, dict()),
            (at("then", 0, -0.06), self.tube, dict(key="38", fade=0.06)),
            (at("then", 1, -0.06), self.strip, dict(fade=0.06)),
            (at("and", 0, -0.12), F, dict(key="39", fw=150, y=700, sat=0.35, z=0.05)),
            (at("karnataka", 0, -0.05), F, dict(key="35", fw=430, y=640, sat=0.35, z=0.05)),
            (at("yash", 0, -0.05), self.name, dict(key="21", fade=0)),
            (at("then", 2, -0.08), self.carve, dict(fade=0.15)),
            (at("he", 0, -0.08), F, dict(key="31", fw=330, y=760, sat=0.25, z=0.03)),
            (at("hammer", 0, -0.06), F, dict(key="01", fw=300, y=560, sat=0.30, z=0.16, fade=0.08)),
            (self.crack - 0.30, self.shatter, dict(key="02", fade=0.08)),
            (at("country", 0, -0.04), F, dict(key="05", fw=235, y=560, z=0.06, fire=1, fade=0, hit=1)),
            (at("heard", 0, 0.02), F, dict(key="17", fw=170, y=560, z=0.06, fire=1, fade=0, hit=1)),
            (at("the", 1, -0.06), F, dict(key="36", fw=640, y=560, z=0.05, sheen=1)),
            (at("the", 2, -0.06), self.suits, dict(fade=0.08)),
            (at("the", 3, -0.06), F, dict(key="10", fw=235, y=560, z=0.075, fire=1, heat=1)),
            (at("he", 1, -0.08), F, dict(key="14", fw=215, y=560, z=0.03)),
            (at("the", 4, -0.08), F, dict(key="19", fw=235, y=640, z=0.05, fire=1)),
            (at("waited", 0, -0.02), F, dict(key="33", fw=175, y=560, z=0.05, fade=0.1)),
            (at("chapter", 0, -0.08), F, dict(key="15", fw=250, y=520, z=0.05, sheen=1)),
            (at("over", 0, -0.08), self.count, dict(key="06", fw=150, y=640)),
            (at("remember", 0, -0.10), self.iron, dict(key="24", fw=430, y=560, txt="₹300", hit=at("three", 1), slow=1)),
            (at("fire", 0, -0.10), self.furnace, dict(key="12", fw=230, y=600)),
            (at("it", 2, -0.06), F, dict(key="04", fw=290, y=600, z=0.04, glow=1, dim=0.80, fade=0.35)),
            (at("yash", 1, -0.10), self.karat, dict(key="03", fade=0.12)),
            (self.words[-1]["end"] + 0.42, self.ingot, dict(fade=0.3))]

    # ---------------------------------------------------------------- material
    @lru_cache(None)
    def rockface(self):
        """Lit coal, plus where the gold runs through it and in what order."""
        h, w = H // 2, W // 2
        z = sum(noise(h, w, c, i + 1) * c * 0.10 for i, c in enumerate((120, 56, 27, 13, 6)))
        r1 = np.abs(noise(h, w, 78, 21) + 0.35 * noise(h, w, 22, 22))
        z = z - 7 * np.exp(-r1 * 9)
        gx, gy = cv2.Sobel(z, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(z, cv2.CV_32F, 0, 1) / 8
        n = 1 / np.sqrt(1 + gx * gx + gy * gy)
        l = np.clip((gx * 0.45 + gy * 0.6 + 0.5) * n, 0, 1.6)
        sp = np.clip((gx * 0.5 + gy * 0.45 + 0.72) * n, 0, 1.1) ** 18
        g = 0.030 + 0.135 * l + 0.30 * sp
        im = g[..., None] * bgr(hexc("E9E2DA")) * np.float32([1.06, 1.0, 0.98])
        v = np.abs(noise(h, w, 150, 41) + 0.30 * noise(h, w, 40, 42) + 0.10 * noise(h, w, 12, 43))
        vein = np.exp(-(v / 0.020) ** 2) + 0.20 * np.exp(-(v / 0.11) ** 2)
        order = np.hypot(np.arange(w)[None] - w / 2, np.arange(h)[:, None] - 420) / 700 + 0.10 * noise(h, w, 60, 44)
        up = lambda a: cv2.resize(a.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        return np.clip(up(im), 0, 1), up(vein), up(order)

    def rock(self, t, grow=0.0, glow=1.0):
        im, v, o = self.rockface()
        if grow <= 0:
            return im.copy()
        m = v * np.clip((grow - o) / 0.10, 0, 1) * glow * (0.86 + 0.14 * math.sin(t * 7))
        front = v * np.exp(-((grow - o) / 0.05) ** 2) * glow
        return im + m[..., None] * bgr(GOLD) * 1.15 + front[..., None] * bgr(PALE) * 0.9

    @lru_cache(40)
    def metal(self, txt, size, kind="gold", wmax=1000):
        """Bevelled stencil lettering, gold or raw iron, premultiplied, with a cast shadow."""
        _, c = self.ctx()
        size = size * min(1, wmax / self.width(c, txt, size, STEN).x_advance)
        e = self.width(c, txt, size, STEN)
        pad = 60
        w, h = math.ceil(e.width) + 2 * pad, math.ceil(e.height) + 2 * pad
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        self.width(c, txt, size, STEN)
        c.move_to(pad - e.x_bearing, pad - e.y_bearing)
        c.set_source_rgb(1, 1, 1)
        c.show_text(txt)
        a = self.rgba(s)[..., 3]
        bev = max(6, size * 0.045)
        d = cv2.distanceTransform((a > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        z = cv2.GaussianBlur(np.minimum(d, bev), (0, 0), 1.3)
        gx, gy = cv2.Sobel(z, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(z, cv2.CV_32F, 0, 1) / 8
        l = gx * 0.55 + gy * 0.80
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        grit = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.0)
        if kind == "gold":
            band = 0.60 + 0.24 * np.sin(yy * 7.5 + 0.5 + 0.0015 * np.arange(w)[None]) + 0.015 * grit
            x = np.clip(band + 0.55 * l, 0, 1.15)
            ks = np.float32([0, 0.3, 0.6, 0.85, 1.15])
            cols = np.stack([bgr(hexc(q)) for q in ("2E1703", "8A5510", "E0A335", "FFDC86", "FFF9E2")])
        else:
            x = np.clip(0.42 + 0.60 * l + 0.20 * grit, 0, 1)
            ks = np.float32([0, 0.4, 0.7, 1.0])
            cols = np.stack([bgr(hexc(q)) for q in ("1B1A19", "77746F", "B9B5AE", "F4F0E8")])
        im = np.dstack([np.interp(x, ks, cols[:, i]) for i in range(3)]).astype(np.float32)
        sh = cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, 6], [0, 1, 14]]), (w, h)), (0, 0), 11) * 0.8
        return np.dstack([im * a[..., None], a + (1 - a) * sh]).astype(np.float32), a

    def big(self, fr, txt, k, y, size=300, kind="gold", x=540, wmax=1000, slam=True, sheen=0.35):
        """Metal lettering slammed in at k = 0, a light sweeping over it afterwards."""
        if k < 0:
            return fr
        g, a = self.metal(txt, size, kind, wmax)
        q = (k - 0.12) / sheen if kind == "gold" else (k - 0.15) / 0.7
        q = q if q < 1.2 else (k % 2.2) / sheen
        if 0 < q < 1.2:
            h, w = a.shape
            pos = lerp(-0.2 * w, 1.25 * w, q / 1.2)
            m = np.exp(-((np.arange(w, dtype=np.float32)[None] + 0.45 * np.arange(h, dtype=np.float32)[:, None] - pos - 0.2 * h) / (0.05 * w + 18)) ** 2)
            g = g.copy()
            g[..., :3] += (a * m)[..., None] * bgr(PALE) * (0.75 if kind == "gold" else 0.25)
        p = prog(k, 0, 0.13)
        z = lerp(1.7, 1.0, p * p) if slam else 1.0
        jx = 9 * math.sin(k * 90) * math.exp(-k * 16) if slam else 0
        return self.place(fr, g, x + jx, y, z * (1 + 0.012 * k), 0, min(1, 0.15 + p))

    @lru_cache(None)
    def smoke_tex(self):
        a = sum(noise(960, 540, c, i + 60, True) * w for i, (c, w) in enumerate(((160, 0.5), (80, 0.3), (40, 0.2))))
        return smooth(np.clip(0.5 + 0.5 * a, 0, 1)).astype(np.float32)

    def smoke(self, fr, t, k=0.35, col=(0.62, 0.56, 0.50), v=34):
        a = self.smoke_tex()
        a = np.roll(a, -int(v * t) % 960, 0) * np.roll(a, int(14 * t) % 540, 1)
        a = cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR) * np.clip((self.yy - 500) / 1200, 0, 1) * k
        return fr * (1 - a[..., None]) + a[..., None] * bgr(col)

    def flames(self, t, height=0.6, k=1.0):
        """Additive fire from the bottom edge."""
        h, w = 480, 270
        a = cv2.resize(self.smoke_tex(), (w, h * 2), interpolation=cv2.INTER_AREA)
        n1 = np.roll(a, -int(330 * t) % (2 * h), 0)[:h]
        n2 = np.roll(np.roll(a, 90, 1), -int(210 * t) % (2 * h), 0)[:h]
        g = np.linspace(1, 0, h, dtype=np.float32)[:, None] / height
        x = np.clip((n1 * 0.9 + n2 * 0.7) * 1.05 - 0.10 - g * 1.15, 0, 0.92) * k
        x = cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC)[..., None]
        return np.clip(x * 1.4, 0, 1) * bgr(hexc("F0480A")) + np.clip(x * 1.5 - 0.62, 0, 1) * bgr(hexc("FFB43A")) * 0.75

    def sparks(self, fr, k, cx, cy, n=90, seed=2, v=1500):
        if not 0 < k < 1.3:
            return fr
        r = np.random.default_rng(seed)
        s, c = self.ctx()
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        for a, q, z in zip(r.uniform(-math.pi, math.pi, n), r.uniform(0.25, 1, n), r.uniform(2, 6, n)):
            f = lambda u: (cx + v * q * math.cos(a) * (1 - math.exp(-3 * u)) / 3 * 1.7, cy + v * q * math.sin(a) * (1 - math.exp(-3 * u)) / 3 * 1.7 + 900 * u * u)
            (x0, y0), (x1, y1) = f(max(0, k - 0.035)), f(k)
            al = clamp(1 - k / (0.5 + 0.8 * q))
            c.set_source_rgba(1, 0.62 + 0.3 * q, 0.22 + 0.4 * q, al)
            c.set_line_width(z)
            c.move_to(x0, y0)
            c.line_to(x1, y1)
            c.stroke()
        return self.over(fr, s)

    @staticmethod
    def tone(fr, sat):
        """Coal-dust monochrome on the way to full colour."""
        if sat >= 1:
            return fr
        g = fr.mean(axis=2, keepdims=True)
        return lerp(np.clip(g * 1.08 - 0.02, 0, 1) * np.float32([0.93, 0.99, 1.04]), fr, sat)

    # ---------------------------------------------------------------- scenes
    def full(self, k, t, o):
        """The photograph, whole; colour rises with the karats."""
        im, _ = self.layers(o["key"], o["fw"], 540, o["y"])
        z = 1.0 + o.get("z", 0.03) * k + (0.12 * (1 - eo(prog(k, 0, 0.28))) if o.get("hit") else 0)
        fr = self.warp(im, z, cy=o["y"])
        if o.get("heat"):
            dx = (3.2 * np.sin(self.yy / 24 + t * 9) * np.clip((self.yy - 900) / 600, 0, 1)).astype(np.float32)
            fr = cv2.remap(fr, (self.xx + dx).astype(np.float32), np.broadcast_to(self.yy, (H, W)).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        fr = self.tone(fr, o.get("sat", 1.0))
        if o.get("sat", 1.0) >= 1:
            fr = fr * np.float32([0.90, 0.99, 1.07])
        fr = fr * o.get("dim", 1.0)
        if o.get("glow"):
            b = cv2.resize(cv2.GaussianBlur(cv2.resize(np.clip(fr - 0.70, 0, 1), (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 9), (W, H))
            fr = fr + b * bgr(PALE) * 0.45
        fr = fr * (1 - 0.72 * smooth(np.clip((self.yy - 1080) / 640, 0, 1)))[..., None]
        if o.get("sheen"):
            q = prog(k, 0.1, 0.9)
            m = np.exp(-((self.xx + 0.5 * self.yy - lerp(-200, 2300, q)) / 120) ** 2)
            fr = fr + m[..., None] * bgr(GOLD) * 0.34
        fr = self.embers(fr, t, 60) if o.get("fire") else self.dust(fr, t)
        if o.get("hit") and k < 0.1:
            fr = fr + (1 - k / 0.1) * 0.35 * bgr(PALE)
        return fr

    @lru_cache(None)
    def shards(self):
        """The coal face, broken into pieces: (rgba, x, y, spin, speed)."""
        im, v, _ = self.rockface()
        im = im + 0.8 * v[..., None] * bgr(GOLD)
        r = np.random.default_rng(17)
        cx, cy = 540, 660
        pts = []
        for i in range(120):
            a, d = r.uniform(0, 2 * math.pi), 1500 * r.uniform(0.02, 1) ** 1.1
            pts.append((cx + d * math.cos(a), cy + d * math.sin(a)))
        pts = np.float32([p for p in pts if -80 < p[0] < W + 80 and -80 < p[1] < H + 80])
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        xx, yy = xx + 14 * noise(H, W, 90, 71), yy + 14 * noise(H, W, 90, 72)
        d1, lab = np.full((H, W), 1e12, np.float32), np.zeros((H, W), np.int32)
        for i, (x, y) in enumerate(pts):
            d = (xx - x) ** 2 + (yy - y) ** 2
            m = d < d1
            d1[m], lab[m] = d[m], i
        out = []
        for i in range(len(pts)):
            m = (lab == i).astype(np.uint8)
            if m.sum() < 60:
                continue
            x, y, w, h = cv2.boundingRect(m)
            a = np.pad(m[y:y + h, x:x + w], 3)
            e = np.clip(1 - cv2.distanceTransform(a, cv2.DIST_L2, 5) / 5, 0, 1)
            p = np.pad(im[y:y + h, x:x + w], ((3, 3), (3, 3), (0, 0)), mode="edge") * (0.9 + r.uniform(0, 0.4))
            p = p + e[..., None] * bgr(hexc("B98A4A")) * 0.5
            al = a.astype(np.float32)
            out.append((np.dstack([p * al[..., None], al]).astype(np.float32), x + w / 2, y + h / 2, r.uniform(-1, 1), r.uniform(0.7, 1.4)))
        return out

    def broken(self, fr, u, cx=540, cy=660):
        """Pieces at flight time u seconds after the blow (u = 0: whole wall)."""
        for g, x, y, sp, v in self.shards():
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy) + 1
            go = max(0, u - d / 5200)
            f = (1 - math.exp(-2.4 * go)) * 1500 * v
            X, Y = x + dx / d * f, y + dy / d * f + 900 * go * go
            fr = self.place(fr, g, X, Y, 1 + 1.3 * v * go, sp * 260 * go)
        return fr

    def bury(self, k, t, o):
        """His face, a glint of gold, then coal closes over him."""
        im, _ = self.layers("08", 520, 540, 640)
        fr = self.tone(self.warp(im, 1.10 - 0.02 * k, cy=640), 0.12)
        q = prog(k, 0.02, 0.62)
        m = np.exp(-((self.xx + 0.45 * self.yy - lerp(-250, 2200, smooth(q))) / 130) ** 2)
        lum = fr.mean(axis=2, keepdims=True)
        fr = fr * (1 - 0.70 * smooth(np.clip((self.yy - 1080) / 640, 0, 1)))[..., None]
        fr = fr + m[..., None] * bgr(GOLD) * (0.25 + 1.6 * lum)
        fr = self.dust(fr, t)
        b0, b1 = self.at("first") - 0.05, self.at("buried") + 0.12
        if t > b0:
            u = 1.05 * (1 - smooth(prog(t, b0, b1 - b0))) ** 1.25
            if u > 0.004:
                fr = self.broken(fr * lerp(0.45, 1, prog(u, 0, 1)), u)
            else:
                fr = self.rock(t)
                z = math.exp(-(t - b1) * 9)
                fr = np.roll(fr, int(16 * z * math.sin((t - b1) * 80)), 0)
                fr = self.smoke(fr, t, 0.55 * z + 0.12)
        return fr

    def ticket(self, k, t, o):
        """A one-way bus ticket, held up against the same sky."""
        fr = self.full(k + 1.5, t, dict(key="25", fw=300, y=900, sat=0.10, z=0.03)) * 0.55
        g = self.ticket_g()
        p = eo(prog(k, 0, 0.35))
        fr = self.place(fr, g, lerp(1500, 540, p), 1330, 0.94 + 0.015 * k, -5 + 14 * (1 - p))
        return self.dust(fr, t)

    @lru_cache(None)
    def ticket_g(self):
        w, h = 900, 520
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*hexc("C9BFA8"))
        c.paint()
        c.set_source_rgb(*hexc("1A1714"))
        c.set_line_width(6)
        c.rectangle(24, 24, w - 48, h - 48)
        c.stroke()
        c.set_dash([14, 12])
        c.move_to(675, 24)
        c.line_to(675, h - 24)
        c.stroke()
        for tx, sz, x, y, f in (("BUS TICKET", 52, 60, 100, CAP), ("TO", 48, 60, 190, CAP), ("BENGALURU", 122, 56, 312, STEN), ("ONE WAY", 74, 60, 440, STEN), ("NO", 54, 712, 120, CAP), ("RETURN", 54, 712, 180, CAP)):
            q = self.width(c, tx, sz, f).x_advance
            if x < 675:
                self.width(c, tx, sz * min(1, 590 / q), f)
            c.move_to(x, y)
            c.show_text(tx)
        r = np.random.default_rng(3)
        for i in range(22):
            c.rectangle(712 + i * 6.6, 250, r.choice([2, 3.5, 5]), 190)
        c.fill()
        c.set_operator(cairo.OPERATOR_CLEAR)
        for y in (0, h):
            c.arc(675, y, 24, 0, 7)
            c.fill()
        g = self.rgba(s)
        n = 1 + 0.05 * noise(h, w, 60, 5) + 0.05 * cv2.GaussianBlur(np.random.default_rng(1).normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1)
        g[..., :3] *= n[..., None]
        g = cv2.copyMakeBorder(g, 50, 50, 50, 50, cv2.BORDER_CONSTANT)
        sh = cv2.GaussianBlur(cv2.warpAffine(g[..., 3], np.float32([[1, 0, 8], [0, 1, 26]]), g.shape[1::-1]), (0, 0), 16) * 0.7
        g[..., 3] += (1 - g[..., 3]) * sh
        return g.astype(np.float32)

    def iron(self, k, t, o):
        """Where he began: a young man and a number with no shine on it."""
        fr = self.full(k, t, dict(key=o["key"], fw=o["fw"], y=o["y"], sat=0.0 if o.get("slow") else 0.10, z=0.03))
        if o.get("slow"):
            fr = fr * lerp(0.5, 1, prog(k, 0, 0.5))
        return self.big(fr, o["txt"], t - o["hit"] + 0.05, 1290, 380, "iron", wmax=880)

    @lru_cache(None)
    def crate_g(self):
        """Stencilled inventory, sprayed on the rock."""
        out = []
        for tx, sz in (("GODFATHER", 158), ("0", 330), ("PLAN B", 158), ("0", 330)):
            _, c = self.ctx()
            e = self.width(c, tx, sz, STEN)
            w, h = math.ceil(e.width) + 80, math.ceil(e.height) + 80
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
            c = cairo.Context(s)
            self.width(c, tx, sz, STEN)
            c.move_to(40 - e.x_bearing, 40 - e.y_bearing)
            c.set_source_rgb(*BONE)
            c.show_text(tx)
            g = self.rgba(s)
            fog = cv2.GaussianBlur(g, (0, 0), 9) * 0.35
            wear = np.clip(0.95 + 0.35 * noise(h, w, 9, 6) + 0.2 * noise(h, w, 30, 7), 0.25, 1)[..., None]
            out.append(np.maximum(g * wear, fog).astype(np.float32))
        return out

    def crate(self, k, t, o):
        fr = self.warp(cv2.resize(self.rock(t), None, fx=base.M, fy=base.M), 1.02 + 0.02 * k, cy=700) * 1.35
        a, b = self.at("godfather") - 0.05, self.at("plan") - 0.05
        G = self.crate_g()
        for g, x, y, q in ((G[0], 540, 330, a), (G[1], 540, 600, a + 0.42), (G[2], 540, 930, b), (G[3], 540, 1200, b + 0.42)):
            p = prog(t, q, 0.12)
            if p > 0:
                fr = self.place(fr, g, x, y, lerp(1.35, 1.0, p * p), -1.5, p * 0.95)
                n = t - q
                if n < 0.12:
                    fr = np.roll(fr, int(8 * (1 - n / 0.12)), 0)
        return self.smoke(fr, t, 0.22)

    def stage(self, k, t, o):
        """Behind the curtain: all of the light is on the other side."""
        gap = 130 + 34 * k
        x = np.abs(self.xx - 540) - gap * (0.85 + 0.25 * self.yy / H)
        fold = np.sin(np.sign(self.xx - 540) * (np.abs(self.xx - 540) - gap) / 31 + 0.7 * np.sin(self.yy / 260 + t * 0.7))
        cur = (0.050 + 0.045 * fold + 0.05 * np.clip(fold, 0, 1) ** 4)[..., None] * bgr(hexc("E8C9A8"))
        rim = np.exp(-np.clip(x, 0, None) / 46)[..., None] * bgr(PALE) * (0.35 + 0.35 * np.clip(fold, 0, 1))[..., None]
        beam = np.clip(1.15 - self.yy / 2100, 0, 1)[..., None] * bgr(hexc("FFE2A8"))
        m = np.clip(-x / 5, 0, 1)[..., None]
        fr = (cur + rim) * (1 - m) + beam * m
        g = self.figure("10", 1150)
        s = g.copy()
        s[..., :3] *= 0.10
        fr = self.place(fr.astype(np.float32).copy(), s, 520 + 12 * k, 1075, 1.0)
        fl = np.clip((self.yy - 1590) / 330, 0, 1)[..., None]
        fr = fr * (1 - 0.6 * fl)
        fr = self.dust(fr, t, 90)
        return self.big(fr, "₹50", t - self.at("fifty") + 0.05, 420, 260, "iron", x=800, wmax=420)

    def tube(self, k, t, o):
        """Television."""
        im, _ = self.layers(o["key"], 560, 540, 760)
        fr = self.tone(self.warp(im, 1.02 + 0.04 * k, cy=700), 0.45)
        on = prog(k, 0, 0.22)
        dy = int(26 * math.exp(-k * 7) * math.sin(k * 60))
        fr = np.roll(fr, dy, 0)
        n = 5 + int(10 * (1 - prog(k, 0, 0.5)))
        fr = np.dstack([np.roll(fr[..., 0], n, 1), fr[..., 1], np.roll(fr[..., 2], -n, 1)])
        fr = fr * (0.80 + 0.26 * np.sin(self.yy * math.pi / 4))[..., None] * 1.15
        fr = fr + 0.10 * np.exp(-((self.yy - (t * 1500) % (H + 400) + 200) / 90) ** 2)[..., None]
        r2 = ((self.xx - 540) / 620) ** 2 + ((self.yy - 960) / 1080) ** 2
        fr = fr * np.clip(1.25 - 0.62 * r2, 0, 1)[..., None]
        if on < 1:
            fr = fr * (np.abs(self.yy - 760) < 1200 * on ** 2 + 5)[..., None] + (1 - on) * np.exp(-((self.yy - 760) / 12) ** 2)[..., None]
        return fr.astype(np.float32)

    @lru_cache(None)
    def film(self):
        """Six early films on one strip."""
        w, fh, ks = 900, 760, (("28", 300, 330), ("27", 250, 300), ("23", 190, 330), ("26", 330, 320), ("22", 210, 270), ("28", 300, 330))
        im = np.zeros((fh * len(ks), w, 3), np.float32) + bgr(hexc("14110E"))
        for i, (key, fw, y) in enumerate(ks):
            im[i * fh + 16:(i + 1) * fh - 16, 110:w - 110] = self.tone(self.crop(key, w - 220, fh - 32, fw, y), 0.5)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, im.shape[0])
        c = cairo.Context(s)
        c.set_source_rgb(*hexc("CDB890"))
        for y in range(18, im.shape[0], 76):
            for x in (30, w - 80):
                self.rr(c, x, y, 50, 38, 9)
                c.fill()
        q = self.rgba(s)
        return np.dstack([im * (1 - q[..., 3:]) + q[..., :3], np.ones(im.shape[:2], np.float32)]).astype(np.float32)

    def strip(self, k, t, o):
        fr = self.rock(t) * 0.9
        g = self.film()
        d = self.at("and") - self.at("then", 1)
        q = prog(k, 0, d + 0.1)
        y = lerp(0, 3 * 760, 1 - (1 - q) ** 2.2)
        fr = self.place(fr, g, 540 + 30 * math.sin(k), 700 + g.shape[0] / 2 - 380 - y, 1.0, -4)
        v = abs((1 - q) ** 1.2) * 60
        if v > 6:
            fr = cv2.blur(fr, (1, int(v) | 1))
        fr = fr * (1 - 0.7 * smooth(np.clip((self.yy - 1250) / 380, 0, 1)))[..., None]
        return self.dust(fr, t)

    def name(self, k, t, o):
        """The first gold in the film is his name."""
        fr = self.full(k, t, dict(key="21", fw=330, y=600, sat=0.65, z=0.05, hit=1))
        fr = self.big(fr, "YASH", k, 1330, 400, wmax=960)
        return self.sparks(fr, k - 0.10, 540, 1330, 70)

    def carve(self, k, t, o):
        """K. G. F. runs into the rock as liquid gold."""
        g = prog(k, 0.0, 1.5)
        fr = self.warp(cv2.resize(self.rock(t, 0.15 + 1.5 * g), None, fx=base.M, fy=base.M), 1.0 + 0.03 * k, cy=700)
        a = self.at("kgf") - 0.06
        for i, l in enumerate("KGF"):
            fr = self.big(fr, l, t - a - i * 0.20, 400 + i * 390, 440, x=540, sheen=0.5)
        return self.smoke(self.dust(fr, t), t, 0.2)

    def shatter(self, k, t, o):
        """The blow. The wall goes, and everything behind it is gold."""
        u = t - self.crack
        if u < 0:
            q = prog(u, -0.24, 0.24)
            fr = self.rock(t, 1.6 * q, 1.2)
            return fr * (1 - 0.35 * q)
        im, _ = self.layers("02", 320, 540, 600)
        z = 1.0 + 0.05 * k + 0.16 * (1 - eo(prog(u, 0, 0.7)))
        fr = self.warp(im, z, cy=600) * np.float32([0.86, 1.0, 1.10])
        fr = fr * (1 - 0.72 * smooth(np.clip((self.yy - 1080) / 640, 0, 1)))[..., None]
        fr = self.embers(fr, t, 110)
        rad = 2600 * u
        d = np.hypot(self.xx - 540, self.yy - 660)
        fr = fr + (np.exp(-((d - rad) / 70) ** 2) * clamp(1 - u / 0.7) * 0.7)[..., None] * bgr(PALE)
        if u < 1.1:
            fr = self.broken(fr, u * 1.15)
        fr = self.sparks(fr, u, 540, 660, 150, 4, 2100)
        fr = fr + clamp(1 - u / 0.16) * 0.9 * bgr(PALE)
        j = 22 * math.exp(-u * 7)
        return np.roll(fr, (int(j * math.sin(u * 95)), int(j * math.cos(u * 80))), (0, 1))

    @lru_cache(None)
    def goldwall(self):
        """A struck gold coin, taller than he is, in the dark."""
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx, dy = xx - 540, yy - 700
        r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
        R = 500
        z = 10 * np.clip((R - r) / 10, 0, 1) - 8 * np.clip((R - 44 - r) / 8, 0, 1)
        z += 5 * np.exp(-((r - (R - 72)) / 6) ** 2) * (np.cos(th * 72) > 0.1)
        z += 3.0 * np.clip((r - 200) / 60, 0, 1) * np.clip((R - 110 - r) / 14, 0, 1) * np.clip(np.cos(th * 40) * 3, -1, 1)
        z = cv2.GaussianBlur(z.astype(np.float32), (0, 0), 1.4)
        gx, gy = cv2.Sobel(z, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(z, cv2.CV_32F, 0, 1) / 8
        l = 0.44 + 0.20 * np.cos(2 * (th + 0.9)) + 0.42 * (gx * 0.55 + gy * 0.8)
        cols = np.stack([bgr(hexc(q)) for q in ("1E0F02", "7A4A0E", "C98B26", "FFDC86")])
        im = np.dstack([np.interp(l, (0, 0.3, 0.6, 0.95), cols[:, i]) for i in range(3)]).astype(np.float32)
        m = np.clip(R - r, 0, 1)[..., None]
        glow = np.exp(-np.clip(r - R, 0, None) / 150)[..., None] * bgr(GOLD) * 0.30
        fr = im * m * 0.92 + (1 - m) * (self.rockface()[0] * 0.8 + glow)
        fl = np.clip((yy - 1540) / 6, 0, 1)[..., None]
        return (fr * (1 - 0.9 * fl)).astype(np.float32)

    def suits(self, k, t, o):
        """Four suits, one step each."""
        fr = self.goldwall().copy()
        a = self.at("suits") - self.at("the", 2)
        ks = ("11", "13", "18", "10")
        n = (self.at("the", 3) - self.at("the", 2)) / len(ks)
        i = min(len(ks) - 1, int(k / n))
        q = k - i * n
        for j, al in ((i - 1, clamp(1 - q / 0.12)), (i, 1.0)):
            if j < 0 or al <= 0:
                continue
            g = self.figure(ks[j], 1330)
            p = eo(prog(q, 0, 0.2)) if j == i else 1
            x = lerp(900 if j % 2 else 180, 540, p) + (0 if j == i else -500 * prog(q, 0, 0.12) * (1 if j % 2 else -1))
            ref = g[::-1].copy()
            fr = self.place(fr, ref, x, 1555 + g.shape[0] / 2, 1, 0, 0.20 * al)
            sh = g.copy()
            sh[..., :3] = 0
            fr = self.place(fr, cv2.GaussianBlur(sh, (0, 0), 22), x + 60, 1555 - g.shape[0] / 2 + 10, 1.0, 0, 0.55 * al)
            fr = self.place(fr, g, x, 1555 - g.shape[0] / 2, 1 + 0.03 * q, 0, al)
        return self.dust(fr, t)

    def count(self, k, t, o):
        """Three hundred, counted up."""
        fr = self.full(k, t, dict(key=o["key"], fw=o["fw"], y=o["y"], z=0.04, fire=1))
        a, b = self.at("over"), self.at("crore")
        p = prog(t, a, b - a)
        v = p ** 3
        if p < 1:
            n = int(300 * (12e9 / 300) ** (p ** 0.9))
            tx = f"₹{n:,}" if n < 1e5 else f"₹{n / 1e5:.0f} LAKH" if n < 1e7 else f"₹{n / 1e7:,.0f} CR"
            g, _ = self.metal_fast(tx)
            return self.place(fr, g, 540, 1350, 1 + 0.05 * math.sin(t * 60) * v)
        fr = self.big(fr, "₹1200 CR+", t - b, 1350, 300, wmax=1000)
        return self.sparks(fr, t - b - 0.1, 540, 1350, 110, 6, 1800)

    def metal_fast(self, tx):
        return self.metal(tx, 230, "gold", 940)

    def furnace(self, k, t, o):
        fr = self.full(k, t, dict(key=o["key"], fw=o["fw"], y=o["y"], z=0.05))
        b = self.at("burn") - (t - k)
        h = lerp(0.35, 0.95, smooth(prog(k, 0.1, b)))
        f = self.flames(t, h, 1.0)
        d = np.hypot((self.xx - 540) / 300, (self.yy - 610) / 330)
        f = f * smooth(np.clip(d - 0.7, 0, 1))[..., None]        # never over his face
        f = f * (1 - 0.72 * smooth(np.clip((self.yy - 1430) / 220, 0, 1)))[..., None]   # keep the words readable
        fr = fr * (1 - 0.35 * np.clip(f.max(axis=2, keepdims=True), 0, 1)) + f * 0.9
        return self.embers(fr, t, 120)

    def karat(self, k, t, o):
        """24K behind him; he stands in front of the number."""
        im, al = self.layers("03", 390, 540, 930)
        fr = self.rock(t, 1.8, 0.75) * 0.75
        n = t - self.at("twenty") + 0.05
        if n < 0:
            fr = self.full(k, t, dict(key="20", fw=350, y=640, z=0.06))
            return self.big(fr, "YASH", t - self.at("yash", 1) + 0.03, 1330, 400, wmax=960)
        fr = self.big(fr, "24K", n, 345, 540, wmax=1000, sheen=0.7)
        z = 1.0 + 0.03 * n + 0.10 * (1 - eo(prog(n, 0, 0.35)))
        a = self.warp(al, z, cy=930)
        ph = self.warp(im, z, cy=930) * np.float32([0.90, 0.99, 1.08])
        rim = np.clip(cv2.GaussianBlur(a, (0, 0), 9)[..., None] - a, 0, 1)
        fr = fr * (1 - a) + ph * a + rim * bgr(GOLD) * 0.5
        fr = fr * (1 - 0.72 * smooth(np.clip((self.yy - 1080) / 640, 0, 1)))[..., None]
        fr = self.sparks(fr, n - 0.1, 540, 330, 120, 9, 1900)
        return self.embers(fr, t, 90)

    # ---------------------------------------------------------------- the ingot
    @lru_cache(None)
    def bar(self, marked):
        """Cast bar from above, lit as a height field; the stamp is our mark."""
        w, h = 940, 620
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        dx, dy = np.abs(xx - w / 2) - (w / 2 - 90), np.abs(yy - h / 2) - (h / 2 - 90)
        d = -(np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - 46)
        z = np.minimum(d, 62) * 0.85 + 1.2 * noise(h, w, 120, 91) + 0.35 * noise(h, w, 26, 92)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(1, 1, 1)
        if marked:
            c.save()
            c.translate(170, h / 2 - 116)
            c.scale(0.50, 0.50)
            for q in ((0, 0, 109, 463), (0, 0, 352, 93), (0, 182, 306, 93)):
                c.rectangle(*q)
            c.arc(281, 414, 50, 0, 7)
            c.fill()
            c.restore()
            for tx, sz, y in (("FORMA", 118, 276), ("24 KARAT", 80, 366), ("999.9", 74, 440)):
                q = self.width(c, tx, sz, STEN).x_advance
                self.width(c, tx, sz * min(1, 372 / q), STEN)
                c.move_to(408, y)
                c.show_text(tx)
        f = cv2.GaussianBlur(self.rgba(s)[..., 3], (0, 0), 1.7)
        z = cv2.GaussianBlur(z, (0, 0), 2.2) - 9 * f
        gx, gy = cv2.Sobel(z, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(z, cv2.CV_32F, 0, 1) / 8
        l = np.clip(0.60 + 0.52 * (gx * 0.55 + gy * 0.8) + 0.09 * np.sin(yy / 70 + xx / 260) - 0.13 * f, 0, 1.1)
        cols = np.stack([bgr(hexc(q)) for q in ("2A1503", "8A540F", "DFA136", "FFDD88", "FFFAE6")])
        im = np.dstack([np.interp(l, (0, 0.3, 0.6, 0.85, 1.1), cols[:, i]) for i in range(3)]).astype(np.float32)
        a = np.clip(d + 0.5, 0, 1)
        return np.dstack([im * a[..., None], a]).astype(np.float32)

    def ingot(self, k, t, o):
        """Poured, cooled, stamped."""
        fr = self.rock(t) * (0.75 + 0.35 * clamp(1 - k / 1.4))
        cx, cy = 540, 760
        A = self.bar(False)
        a = A[..., 3]
        h, w = a.shape
        fill = smooth(prog(k, 0.05, 0.75))
        heat = 1 - smooth(prog(k, 0.75, 0.75))
        hit = 1.55
        fr = self.place(fr, np.dstack([np.zeros((h, w, 3), np.float32), cv2.GaussianBlur(a, (0, 0), 16)]), cx, cy + 18, 1.05, 0, 0.9)
        g = (self.bar(True) if k >= hit else A).copy()
        r = np.hypot((np.arange(w, dtype=np.float32)[None] - w / 2) / 1.3, np.arange(h, dtype=np.float32)[:, None] - h / 2) + 26 * noise(h, w, 90, 95)
        m = np.clip((fill * 560 - r) / 12, 0, 1)[..., None]
        flow = 0.75 + 0.25 * np.roll(noise(h, w, 70, 96, True), int(120 * k), 1)[..., None]
        molten = np.clip(bgr(hexc("FFB238")) * (0.7 + 0.5 * flow) + 0.25 * np.clip(flow - 0.8, 0, 1), 0, 1.3) * a[..., None]
        g[..., :3] = lerp(g[..., :3], molten, heat)
        if k > hit + 0.1:
            q = ((k - hit - 0.1) % 1.7) / 0.8
            if q < 1.2:
                s = np.exp(-((np.arange(w, dtype=np.float32)[None] + 0.5 * np.arange(h, dtype=np.float32)[:, None] - lerp(-150, 1400, q / 1.2)) / 70) ** 2)
                g[..., :3] += (s * a)[..., None] * bgr(PALE) * 0.45
        g = g * m
        j = 14 * math.exp(-(k - hit) * 11) * math.sin((k - hit) * 90) if k > hit else 0
        fr = self.place(fr, g, cx, cy + j, 1.0)
        if heat > 0:                                               # light thrown on the coal
            gl = np.exp(-(((self.xx - cx) / 620) ** 2 + ((self.yy - cy) / 470) ** 2))[..., None]
            fr = fr + gl * bgr(EMBER) * 0.42 * heat * fill
        st = clamp((0.78 - k) / 0.12)
        if st > 0:                                                 # the pour
            top = prog(k, 0, 0.10)
            ww = 20 + 3 * np.sin(self.yy / 60 - t * 40)
            q = np.exp(-(np.abs(self.xx - cx) / ww) ** 4) * (self.yy < cy * top) * st
            fr = fr * (1 - q[..., None]) + q[..., None] * bgr(hexc("FFD98A")) + np.exp(-(np.abs(self.xx - cx) / 70) ** 2)[..., None] * (self.yy < cy * top)[..., None] * st * bgr(EMBER) * 0.35
        fr = self.sparks(fr, k - 0.08, cx, cy, 80, 12, 1100)
        fr = self.sparks(fr, k - hit, cx, cy, 120, 13, 1900)
        if 0 < k - hit < 0.14:
            fr = fr + (1 - (k - hit) / 0.14) * 0.4 * bgr(PALE)
        s, c = self.ctx()
        p = smooth(prog(k, hit + 0.45, 0.4))
        c.set_source_rgba(*BONE, 0.95 * p)
        tx = "A   F O R M A   E D I T"
        e = self.width(c, tx, 58, CAP)
        c.move_to(540 - e.x_advance / 2, 1290)
        c.show_text(tx)
        return self.dust(self.over(fr, s), t)

    # ---------------------------------------------------------------- frame, karat meter, captions
    def level(self, t):
        a = self.at
        K = [(0, 0), (a("then"), 0), (a("tv"), 6), (a("films"), 9), (a("yash"), 14), (a("kgf"), 18), (self.crack, 18), (self.crack + 0.3, 22),
             (a("over"), 22), (a("crore"), 23), (a("pure"), 23), (a("twenty"), 23), (a("twenty", 0, 0.3), 24)]
        return float(np.interp(t, *zip(*K)))

    def meter(self, fr, t):
        """Purity, top centre."""
        if t < self.at("buried") or t > self.at("twenty") + 0.02:
            return fr
        v = self.level(t)
        s, c = self.ctx()
        n = f"{int(round(v)):02d}"
        c.set_source_rgba(0, 0, 0, 0.55)
        self.rr(c, 360, 84, 360, 66, 10)
        c.fill()
        c.set_source_rgb(*(PALE if v > 0.5 else IRON))
        self.width(c, n, 50, STEN)
        c.move_to(378, 135)
        c.show_text(n)
        self.width(c, "KARAT", 30, CAP)
        c.move_to(456, 113)
        c.show_text("KARAT")
        for i in range(24):
            on = v > i + 0.01
            c.set_source_rgba(*(GOLD if on else IRON), 1 if on else 0.35)
            c.rectangle(456 + i * 10.4, 122, 7, 14)
            c.fill()
        return self.over(fr, s)

    def frame(self, t):
        i = max(n for n, s in enumerate(self.shots) if s[0] <= t + 1e-6)
        a, f, o = self.shots[i]
        k, d = t - a, o.get("fade", 0.18)
        fr = np.ascontiguousarray(f(k, t, o)).astype(np.float32)
        if i and k < d:
            b, g, q = self.shots[i - 1]
            m = smooth(k / d)
            fr = np.ascontiguousarray(g(t - b, t, q)).astype(np.float32) * (1 - m) + fr * m
        fr = self.caption(self.meter(np.ascontiguousarray(fr), t), t) + self.grain[int(t * 24) % 4] * 0.5
        if t > self.T - 0.3:
            fr = fr * clamp((self.T - t) / 0.3)
        return (np.clip(fr, 0, 1) * 255 + 0.5).astype(np.uint8)

    def caption(self, fr, t):
        for i, ch in enumerate(self.chunks):
            end = min(self.chunks[i + 1][0]["start"] if i + 1 < len(self.chunks) else 1e9, ch[-1]["end"] + 0.4)
            if not ch[0]["start"] - 0.05 <= t < end - 0.05:
                continue
            s, c = self.ctx()
            tx = [w["word"].rstrip(".,").upper() for w in ch]
            ws = [self.width(c, x, 92, CAP).x_advance for x in tx]
            f = min(1, 900 / (sum(ws) + 24 * (len(ws) - 1)))
            x, y = W / 2 - (sum(ws) + 24 * (len(ws) - 1)) * f / 2, 1690
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            for a, w, q in zip(tx, ch, ws):
                p = prog(t, w["start"] - 0.05, 0.12)
                live = p > 0 and t < w["end"] + 0.08
                self.width(c, a, 92 * f, CAP)
                c.move_to(x, y)
                c.text_path(a)
                c.set_source_rgba(*COAL, 0.92)
                c.set_line_width(14)
                c.stroke_preserve()
                c.set_source_rgba(*(hexc("FFC145") if live else BONE), 0.68 + 0.32 * p)
                c.fill()
                x += (q + 24) * f
            return self.over(fr, s)
        return fr


if __name__ == "__main__":
    rz.Reel, rz.LEAD, rz.TAIL, rz.OUT = Reel, LEAD, TAIL, "yash_24k.mp4"
    rz.main()
