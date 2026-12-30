"""FORMA edit: "Baba" — Sanjay Dutt. Narrated, no music (the song goes on in Instagram).

    python studio/reels/baba_edit.py studio/work/baba              # -> render/baba_edit.mp4
    python studio/reels/baba_edit.py studio/work/baba --stills 1 5 ...

Look ("the tape"), unlike the other FORMA reels: his life as a 90s VHS cassette.
  palette  VHS blue #1433D9, magenta #FF2B8C, cyan #26E5FF, tilak red #DB291A, white
  type     VT323 (on-screen display), Bungee (titles), Barlow Condensed ExtraBold Italic (captions)
  moves    blue-screen PLAY opener with a tape flicker, rewind / tracking / static transitions, OSD chapter cards,
           camcorder focus brackets with tags, a rep counter, a wall of CRT screens, PAUSE -> PLAY for the comeback
  post     chroma bleed, scanlines, a rolling tracking band, head-switch noise at the bottom, grain
Shares the machinery of allu_edit (photo/clip loading, timing, type helpers).
"""
import argparse
import math
import subprocess
import sys
from pathlib import Path

import cairo
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import allu_edit as A  # noqa: E402
import sid_face as base  # noqa: E402
from sid_face import FPS, H, W, clamp, cover_scale, e_in, e_io, e_out, lerp, paint_cam, prog  # noqa: E402

BLUE = (0x14 / 255, 0x33 / 255, 0xD9 / 255)
MAG = (1.0, 0x2B / 255, 0x8C / 255)
CYAN = (0x26 / 255, 0xE5 / 255, 1.0)
TILAK = (0xDB / 255, 0x29 / 255, 0x1A / 255)
WHITE = (1, 1, 1)
BLACK = (0, 0, 0)
OSD, TITLE, CAP = "VT323", "Bungee", "Barlow Condensed"
LEAD = 2.6
A.LEAD = LEAD
FLICK = ["godfather", "steps", "news", "gym_bot", "namaste", "vest", "laale", "wave"]
TRACK = {"c1": [(0, .5)], "c2": [(0, .5), (1.5, .5), (5.0, .5), (6.5, .5), (8, .45), (9, .55), (10, .6), (11, .47), (12, .5), (13, .55)]}


class Baba(A.Edit):
    def __init__(self, work):
        super().__init__(work)
        self.clips["c0"] = A.Clip(work / "clips" / "c0.mp4")
        self.hits = sorted({s["t"] for s in self.S if s["tr"] in ("cut", "static")} |
                           {s["t"] + 0.15 for s in self.S if s.get("slam")})
        rng = np.random.default_rng(3)
        self.noise = [rng.integers(0, 255, (H // 6, W // 6), dtype=np.uint8) for _ in range(6)]
        self.scan = np.ones((H, 1, 1), np.float32)
        self.scan[::3] = 0.9
        x = np.arange(256) / 255.0
        s = np.clip(x + 0.18 * (x - 0.5) * (1 - np.abs(2 * x - 1)), 0, 1)
        self.lut = [np.clip(255 * (0.03 + 0.95 * s), 0, 255).astype(np.uint8),         # lifted blue blacks
                    np.clip(255 * (0.01 + 0.97 * s), 0, 255).astype(np.uint8),
                    np.clip(255 * (s * 1.02), 0, 255).astype(np.uint8)]

    # ------------------------------------------------------------ timing
    def build_shots(self):
        Ls, Le = self.Ls, self.Le
        S = []

        def add(t, kind, tr="cut", **o):
            S.append(dict(t=t, kind=kind, tr=tr, **o))

        add(0.0, "opener")
        add(Ls[0] - 0.06, "full", "static", key="laale", z=(1.0, 1.08), date="2025")
        add(self.w("before", 0, Ls[0] + 1.6, n=2) - 0.06, "full", "rewind", key="godfather", z=(1.38, 1.28), date="1993")
        add(self.w("Baba", 0, Ls[0] + 3.0) - 0.06, "clip", "cut", clip="c1", src=2.6, rate=0.8, slam="BABA", date="1999")
        add(self.w("original", 0, Le[0] - 1.4) - 0.06, "clip", "track", clip="c2", src=1.6, rate=0.75, lb=True, date="1999")
        # CH 01 — the look
        add(Ls[1] - 0.06, "eyes", "static", key="godfather", ch=("01", "THE LOOK"), date="1993")
        add(self.w("cigarette", 1, Ls[1] + 2.4) - 0.3, "full", "cut", key="news", z=(1.0, 1.06), date="1994",
            tags=[("cigarette", "CIGARETTE", (0.33, 0.27)), ("Yamaha.", "YAMAHA RX100", (0.68, 0.46))])
        add(self.w("never", 1, Le[1] - 2.3) - 0.06, "clip", "track", clip="c2", src=6.8, rate=0.8, date="1999")
        add(self.w("himself.", 1, Le[1] - 0.6) - 0.5, "clip", "cut", clip="c1", src=3.0, rate=0.8, date="1999")
        # CH 02 — the body
        add(Ls[2] - 0.06, "full", "static", key="steps", z=(1.04, 1.12), ch=("02", "THE BODY"), date="1992")
        add(self.w("built", 2, Ls[2] + 1.4) - 0.06, "full", "cut", key="gym_bot", z=(1.0, 1.1), reps=True, date="1991")
        add(self.w("No", 2, Ls[2] + 2.6) - 0.06, "full", "track", key="gym_top", z=(1.0, 1.1), date="1991")
        add(self.w("Just", 2, Le[2] - 1.2) - 0.06, "split", "cut", keys=("gym_top", "gym_bot"), date="1991")
        # CH 03 — pause
        add(Ls[3] - 0.06, "full", "static", key="van", z=(1.0, 1.1), mono=True, pause=True, ch=("03", "PAUSE"), date="1993")
        add(self.w("whole", 3, Le[3] - 1.3) - 0.3, "tvwall", "cut", key="van", mono=True, pause=True, date="1993")
        # CH 04 — play
        add(Ls[4] - 0.06, "clip", "rewind", clip="c0", src=4.3, rate=0.8, ch=("04", "PLAY"), play=True, date="2016", credit=True)
        add(self.w("Hands", 4, Ls[4] + 1.3) - 0.06, "full", "cut", key="namaste", z=(1.02, 1.1), date="1995")
        add(self.w("head", 4, Ls[4] + 2.2) - 0.06, "clip", "track", clip="c0", src=8.2, rate=0.8, date="2016", credit=True)
        add(self.w("waving", 4, Le[4] - 1.4) - 0.06, "full", "cut", key="wave", z=(1.0, 1.08), date="2016")
        # Vaastav
        add(Ls[5] - 0.06, "clip", "static", clip="c1", src=7.2, rate=0.7, osd="VAASTAV · 1999", date="1999")
        add(self.w("walked", 5, Ls[5] + 1.0) - 0.06, "clip", "cut", clip="c1", src=12.3, rate=0.6, date="1999")
        add(self.w("white,", 5, Ls[5] + 2.0) - 0.06, "clip", "cut", clip="c1", src=1.9, rate=0.8, date="1999")
        add(self.w("screen", 5, Le[5] - 1.2) - 0.06, "clip", "track", clip="c2", src=11.0, rate=0.8, lb=True, date="1999")
        # CH 05 — today
        add(Ls[6] - 0.06, "full", "static", key="vest", z=(1.0, 1.05), ch=("05", "TODAY"), date="2016",
            tags=[("silver", "SILVER BEARD", (0.44, 0.28)), ("tattoos,", "THE INK", (0.69, 0.42)),
                  ("vest", "WHITE VEST", (0.5, 0.62)), ("grin.", "THAT GRIN", (0.41, 0.2))])
        add(self.w("Still", 6, Le[6] - 2.0) - 0.06, "full", "rewind", key="laale", z=(1.06, 1.16), date="2025")
        add(Ls[7] - 0.06, "end", "static")
        for i, s in enumerate(S):
            s["d"] = (S[i + 1]["t"] - s["t"]) if i + 1 < len(S) else (self.Le[7] - s["t"] + 2.8)
        return S

    def slam_times(self):
        return []

    # ------------------------------------------------------------ helpers
    def osd(self, ctx, s, x, y, size=58, rgb=WHITE, a=1.0, align="l"):
        self.text(ctx, s, x + 3, y + 3, size, OSD, BLACK, 0.6 * a, align=align)
        return self.text(ctx, s, x, y, size, OSD, rgb, a, align=align)

    def rgb_title(self, ctx, s, x, y, size, a=1.0, split=8.0):
        for rgb, dx in ((CYAN, -split), (MAG, split)):
            self.text(ctx, s, x + dx, y, size, TITLE, rgb, 0.85 * a)
        self.text(ctx, s, x, y, size, TITLE, WHITE, a)

    def draw_clip(self, ctx, s, k, u):
        f, src = self.clip_frame(s, k)
        fh, fw = f.shape[:2]
        z = 1.0 + 0.05 * u
        cw, chh = W / z, H / z
        if fw == W:
            x0 = (fw - cw) / 2
        else:
            cx = A.interp(TRACK[s["clip"]], src) * fw
            x0 = min(max(cx - cw / 2, 0), fw - cw)
        y0 = (fh - chh) * 0.45
        crop = f[int(y0):int(y0 + chh), int(x0):int(x0 + cw)]
        crop = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)
        surf = base.to_surface(cv2.cvtColor(np.ascontiguousarray(crop), cv2.COLOR_BGR2BGRA))
        ctx.set_source_surface(surf, 0, 0)
        ctx.paint()

    def draw_shot(self, ctx, i, t):
        s = self.S[i]
        k = t - s["t"]
        u = clamp(k / max(s["d"], 0.1))
        kind = s["kind"]
        if kind == "opener":
            self.opener(ctx, k)
        elif kind == "tvwall":
            self.tvwall(ctx, s, k, u)
        elif kind == "split":
            self.split(ctx, s, k, u)
        elif kind == "end":
            self.end(ctx, k)
        elif kind == "full":
            key = s["key"]
            z = lerp(*s["z"], e_io(u) * 0.4 + u * 0.6)
            c = self.cam(key, z)
            ph = self.ph[key]
            paint_cam(ctx, ph.full, ph.w, ph.h, *c)
            if s.get("tags"):
                self.tags(ctx, s, key, c, t)
            if s.get("reps"):
                self.reps(ctx, k)
        else:
            super().draw_shot(ctx, i, t)

    def eyes(self, ctx, s, k, u):
        key = s["key"]
        ph = self.ph[key]
        fx, fy, fw = self.faces[key]
        sc = cover_scale(ph.w, ph.h) * lerp(1.7, 1.85, u)
        ctx.set_source_rgb(*BLACK)
        ctx.paint()
        hh = lerp(H, 560, e_io(prog(k, 0, 0.45)))
        ctx.save()
        ctx.rectangle(0, H / 2 - hh / 2 - 100, W, hh)
        ctx.clip()
        paint_cam(ctx, ph.full, ph.w, ph.h, fx, fy - fw * 0.12, sc, oy=-100)
        ctx.restore()
        a = e_out(prog(k, 0.3, 0.3))
        self.rgb_title(ctx, "HALF-CLOSED", W / 2, H / 2 + 330, self.fit(ctx, "HALF-CLOSED", TITLE, 120, W - 120), a, split=5)
        self.osd(ctx, "EYES  ·  LONG HAIR  ·  NO EFFORT", W / 2, H / 2 + 410, 46, CYAN, a, align="c")

    def bracket(self, ctx, x, y, r, p, rgb=WHITE):
        L = r * 0.45
        ctx.new_path()
        ctx.set_source_rgba(*rgb, 0.95 * p)
        ctx.set_line_width(6)
        rr = r * lerp(1.6, 1.0, e_out(p))
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            ctx.move_to(x + sx * rr, y + sy * rr - sy * L)
            ctx.line_to(x + sx * rr, y + sy * rr)
            ctx.line_to(x + sx * rr - sx * L, y + sy * rr)
        ctx.stroke()

    def tags(self, ctx, s, key, c, t):
        ph = self.ph[key]
        for word, label, (fx, fy) in s["tags"]:
            ts = self.w(word.strip(".,"), self.line_of(s["t"]), None)
            if ts is None or t < ts - 0.05:
                continue
            k = t - ts + 0.05
            x, y = self.img_to_canvas(key, c, ph.w * fx, ph.h * fy)
            p = e_out(prog(k, 0, 0.25))
            self.bracket(ctx, x, y, 95, p)
            a = e_out(prog(k, 0.12, 0.2))
            ctx.set_font_size(54)
            ctx.select_font_face(OSD)
            tw = ctx.text_extents(label).x_advance
            lx = min(max(x - tw / 2, 40), W - 40 - tw)
            ly = y - 140 if y > 500 else y + 190
            ctx.set_source_rgba(*BLUE, 0.92 * a)
            ctx.rectangle(lx - 16, ly - 46, tw + 32, 62)
            ctx.fill()
            self.text(ctx, label, lx, ly, 54, OSD, WHITE, a, align="l")

    def line_of(self, t):
        j = 0
        for i, ls in enumerate(self.Ls):
            if t >= ls - 0.4:
                j = i
        return j

    def reps(self, ctx, k):
        n = min(12, int(k / 0.22) + 1)
        a = e_out(prog(k, 0, 0.2))
        self.osd(ctx, "REPS", 70, 1360, 60, CYAN, a)
        self.text(ctx, f"{n:02d}", 70, 1500, 170, TITLE, WHITE, a, align="l")
        for j in range(12):
            ctx.rectangle(70 + j * 34, 1540, 24, 34)
            ctx.set_source_rgba(*(TILAK if j < n else WHITE), (1.0 if j < n else 0.3) * a)
            ctx.fill()

    def split(self, ctx, s, k, u):
        ctx.set_source_rgb(*BLACK)
        ctx.paint()
        hh = (H - 16) / 2
        for j, key in enumerate(s["keys"]):
            ph = self.ph[key]
            e = e_out(prog(k, 0.08 * j, 0.35))
            y = j * (hh + 16)
            ctx.save()
            ctx.rectangle(0, y, W, hh)
            ctx.clip()
            sc = max(W / ph.w, hh / ph.h) * (1.04 + 0.05 * u)
            fx, fy = self.faces[key][:2] if key in self.faces else (ph.w / 2, ph.h / 2)
            cx = min(max(fx, W / 2 / sc), ph.w - W / 2 / sc)
            cy = min(max(fy + 0.1 * hh / sc, hh / 2 / sc), ph.h - hh / 2 / sc)
            ctx.translate(W / 2 + (1 - e) * (W if j else -W), y + hh / 2)
            ctx.scale(sc, sc)
            ctx.set_source_surface(ph.full, -cx, -cy)
            ctx.get_source().set_filter(cairo.FILTER_GOOD)
            ctx.paint()
            ctx.restore()
        a = e_out(prog(k, 0.25, 0.2))
        self.rgb_title(ctx, "IRON", W / 2, hh - 60, 150, a)
        self.rgb_title(ctx, "+ SWEAT", W / 2, H - 120, 150, e_out(prog(k, 0.55, 0.2)))

    def tvwall(self, ctx, s, k, u):
        ctx.set_source_rgb(0.04, 0.04, 0.05)
        ctx.paint()
        ph = self.ph[s["key"]]
        cols, rows = 3, 4
        mx, my, g = 40, 300, 22
        tw = (W - 2 * mx - g * (cols - 1)) / cols
        th = tw * 1.0
        n = cols * rows
        for j in range(n):
            a = e_out(prog(k, 0.05 + 0.06 * j, 0.15))
            if a <= 0:
                continue
            x = mx + (j % cols) * (tw + g)
            y = my + (j // cols) * (th + g)
            ctx.save()
            r = 26
            ctx.new_path()
            ctx.arc(x + tw - r, y + r, r, -math.pi / 2, 0)
            ctx.arc(x + tw - r, y + th - r, r, 0, math.pi / 2)
            ctx.arc(x + r, y + th - r, r, math.pi / 2, math.pi)
            ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
            ctx.close_path()
            ctx.clip()
            fx, fy, fw = self.faces[s["key"]]
            sc = max(tw / ph.w, th / ph.h) * (1.5 + 0.25 * ((j * 7) % 5) / 4)
            ctx.translate(x + tw / 2, y + th / 2)
            ctx.scale(sc, sc)
            ctx.set_source_surface(ph.full, -fx, -fy)
            ctx.paint_with_alpha(a)
            ctx.restore()
            ctx.set_source_rgba(1, 1, 1, 0.08 * a)   # glass sheen
            ctx.rectangle(x, y, tw, th * 0.35)
            ctx.fill()
        a = e_out(prog(k, 0.6, 0.3))
        self.osd(ctx, "EVERY CHANNEL.", W / 2, my + rows * (th + g) + 90, 76, WHITE, a, align="c")

    def opener(self, ctx, k):
        """Blue screen PLAY, then the tape flickers through his life and lands on BABA."""
        if k < 0.75:
            ctx.set_source_rgb(*BLUE)
            ctx.paint()
            self.osd(ctx, "PLAY >", 80, 200, 90, WHITE, 1.0 if int(k * 6) % 2 == 0 or k > 0.35 else 0.0)
            self.osd(ctx, "SP", W - 80, 200, 90, WHITE, align="r")
            self.osd(ctx, "TAPE 1 / FORMA", W / 2, H / 2 + 20, 70, WHITE, e_out(prog(k, 0.1, 0.2)), align="c")
            return
        kk = k - 0.75
        step = 0.13
        idx = min(int(kk / step), len(FLICK) - 1)
        key = FLICK[idx]
        ph = self.ph[key]
        c = self.cam(key, 1.12 if idx < len(FLICK) - 1 else lerp(1.12, 1.0, e_out(prog(kk, step * idx, 0.6))))
        paint_cam(ctx, ph.full, ph.w, ph.h, *c)
        if kk > step * (len(FLICK) - 1) + 0.15:
            a = e_out(prog(kk, step * (len(FLICK) - 1) + 0.15, 0.2))
            sz = self.fit(ctx, "BABA", TITLE, 330, W - 100)
            self.rgb_title(ctx, "BABA", W / 2, 1500, sz * lerp(1.25, 1.0, a), a, split=lerp(30, 9, a))
            self.osd(ctx, "SANJAY DUTT  ·  1981 - NOW", W / 2, 1590, 54, WHITE, a, align="c")

    def end(self, ctx, k):
        ctx.set_source_rgb(*BLUE)
        ctx.paint()
        self.osd(ctx, "STOP", 80, 200, 90, WHITE)
        a = e_out(prog(k, 0.1, 0.3))
        sz = self.fit(ctx, "SANJAY DUTT", TITLE, 160, W - 100)
        self.rgb_title(ctx, "SANJAY DUTT", W / 2, 860, sz, a, split=lerp(20, 6, a))
        self.osd(ctx, "THEY DON'T MAKE THEM", W / 2, 990, 66, WHITE, e_out(prog(k, 0.5, 0.3)), align="c")
        self.osd(ctx, "LIKE BABA ANYMORE.", W / 2, 1060, 66, WHITE, e_out(prog(k, 0.8, 0.3)), align="c")
        self.osd(ctx, "A FORMA EDIT", W / 2, 1640, 48, WHITE, 0.85 * e_out(prog(k, 1.3, 0.3)), align="c")
        u1, u2, u3 = (e_out(prog(k, 1.1 + d, 0.35)) for d in (0.0, 0.1, 0.2))
        ms = 0.3
        ctx.save()
        ctx.translate(W / 2 - 352 * ms / 2, 1530 - 463 * ms)
        ctx.scale(ms, ms)
        ctx.set_source_rgb(*WHITE)
        if u1 > 0:
            ctx.rectangle(0, 463 - 463 * u1, 109, 463 * u1)
        if u2 > 0:
            ctx.rectangle(0, 0, 109 + 243 * u2, 93)
        if u3 > 0:
            ctx.rectangle(0, 182, 109 + 197 * u3, 93)
        ctx.fill()
        d = e_out(prog(k, 1.55, 0.3))
        if d > 0:
            ctx.set_source_rgb(*TILAK)
            ctx.arc(281, 414, 50 * d, 0, 2 * math.pi)
            ctx.fill()
        ctx.restore()

    # ------------------------------------------------------------ transitions + overlays
    def frame(self, ctx, t):
        i = self.shot_index(t)
        s = self.S[i]
        k = t - s["t"]
        TR = {"static": 0.18, "rewind": 0.45, "track": 0.35, "cut": 0.0}[s["tr"]]
        if i > 0 and k < TR:
            u = k / TR
            if s["tr"] == "static":
                self.draw_shot(ctx, i, t)
                n = self.noise[int(t * FPS) % len(self.noise)]
                surf = base.to_surface(cv2.cvtColor(cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2BGRA))
                ctx.set_source_surface(surf, 0, 0)
                ctx.paint_with_alpha(0.85 * (1 - u))
            elif s["tr"] == "rewind":
                # old shot scrubs backwards in sheared bands, then the new one rolls in
                src = i - 1 if u < 0.55 else i
                band = 9
                bh = H / band
                for j in range(band):
                    off = math.sin(j * 1.7 + t * 40) * 120 * (1 - abs(u - 0.55) * 1.6)
                    ctx.save()
                    ctx.rectangle(0, j * bh, W, bh + 1)
                    ctx.clip()
                    ctx.translate(off, -((u * 2.3) % 1.0) * H * 0.12)
                    self.draw_shot(ctx, src, t)
                    ctx.restore()
                self.osd(ctx, "<< REW", 80, 320, 80, WHITE)
            else:   # tracking band sweeps up and reveals the new shot
                self.draw_shot(ctx, i - 1, t)
                y = lerp(H, -120, e_io(u))
                ctx.save()
                ctx.rectangle(0, y, W, H - y)
                ctx.clip()
                self.draw_shot(ctx, i, t)
                ctx.restore()
                n = self.noise[int(t * FPS) % len(self.noise)]
                band = cv2.resize(n, (W, 120), interpolation=cv2.INTER_NEAREST)
                surf = base.to_surface(cv2.cvtColor(band, cv2.COLOR_GRAY2BGRA))
                ctx.set_source_surface(surf, 0, y - 60)
                ctx.paint_with_alpha(0.7)
        else:
            self.draw_shot(ctx, i, t)
        self.overlays(ctx, t, i, k)

    def overlays(self, ctx, t, i, k):
        s = self.S[i]
        if s["kind"] in ("opener", "end"):
            return
        if s.get("lb"):
            bh = 170 * e_out(prog(k, 0, 0.3))
            ctx.set_source_rgb(*BLACK)
            ctx.rectangle(0, 0, W, bh)
            ctx.rectangle(0, H - bh, W, bh)
            ctx.fill()
        # OSD chrome
        if s.get("pause"):
            label = "PAUSE ||" if int(t * 2) % 2 == 0 else ""
        elif s.get("play") and k < 1.2:
            label = "PLAY >"
            if k < 0.5:
                self.rgb_title(ctx, "PLAY >", W / 2, H / 2 + 60, 200, 1 - prog(k, 0.3, 0.2), split=10)
        else:
            label = "PLAY >"
        self.osd(ctx, label, 70, 210, 62)
        self.osd(ctx, "SP", W - 70, 210, 62, align="r")
        tc = t
        self.osd(ctx, f"{int(tc // 60):01d}:{int(tc % 60):02d}:{int((tc * 30) % 30):02d}", W - 70, 280, 50, WHITE, 0.85, align="r")
        if s.get("date"):
            self.osd(ctx, f"{s['date']}", 70, 280, 50, CYAN, 0.9)
        if s.get("credit"):
            self.osd(ctx, "FOOTAGE: WILDFILMSINDIA", 70, 1440, 40, WHITE, 0.8)
        if s.get("osd"):
            self.osd(ctx, s["osd"], W / 2, 470, 72, WHITE, e_out(prog(k, 0.1, 0.25)), align="c")
        if s.get("ch"):
            num, title = s["ch"]
            a = e_out(prog(k, 0.0, 0.2)) * (1 - prog(k, 1.4, 0.3))
            if a > 0:
                ctx.set_source_rgba(*BLUE, 0.92 * a)
                ctx.rectangle(60, 340, 520, 150)
                ctx.fill()
                self.osd(ctx, f"CH {num}", 90, 400, 56, CYAN, a)
                self.text(ctx, title, 90, 470, 62, TITLE, WHITE, a, align="l")
        if s.get("slam"):
            a = e_out(prog(k, 0.15, 0.1))
            if a > 0:
                sz = self.fit(ctx, s["slam"], TITLE, 340, W - 80)
                sc = lerp(1.7, 1.0, e_out(prog(k, 0.15, 0.16)))
                ctx.save()
                ctx.translate(W / 2, 1120)
                ctx.scale(sc, sc)
                self.rgb_title(ctx, s["slam"], 0, sz * 0.35, sz, a, split=10)
                ctx.restore()
        self.caption(ctx, t, s)

    def caption(self, ctx, t, s):
        cur = None
        for c in self.chunks:
            if c[0]["s"] - 0.05 <= t < c[-1]["n"]:
                cur = c
        if s["kind"] == "split":
            return
        if not cur or (s.get("slam") and any(w_["w"].strip(".,").lower() == "baba" for w_ in cur)):
            return
        y = 1600
        size = 104
        ctx.select_font_face(CAP, cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)
        words = [w_["w"].upper() for w_ in cur]
        sp = ctx.text_extents(" ").x_advance + 4
        ws = [ctx.text_extents(x).x_advance for x in words]
        tot = sum(ws) + sp * (len(cur) - 1)
        if tot > W - 110:
            size *= (W - 110) / tot
            ctx.set_font_size(size)
            sp = ctx.text_extents(" ").x_advance + 4
            ws = [ctx.text_extents(x).x_advance for x in words]
            tot = sum(ws) + sp * (len(cur) - 1)
        x = W / 2 - tot / 2
        fade = clamp((t - cur[0]["s"] + 0.05) / 0.08) * (1 - clamp((t - cur[-1]["n"] + 0.08) / 0.08))
        for w_, wd, txt in zip(cur, ws, words):
            if t < w_["s"]:
                x += wd + sp
                continue
            act = w_["s"] <= t < w_["e"] + 0.08
            pop = e_out(prog(t, w_["s"], 0.12))
            dy = lerp(18, 0, pop)
            for rgb, ox, oy in ((MAG, 6, 6), (BLACK, 3, 3)):
                ctx.move_to(x + ox, y + oy + dy)
                ctx.set_source_rgba(*rgb, fade * (0.9 if rgb == MAG else 0.6))
                ctx.show_text(txt)
            ctx.move_to(x, y + dy)
            ctx.set_source_rgba(*(CYAN if act else WHITE), fade)
            ctx.show_text(txt)
            x += wd + sp

    # ------------------------------------------------------------ post: the VHS
    def post(self, surf, t):
        buf = np.ndarray((H, W, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
        img = np.ascontiguousarray(buf[..., :3])
        st = self.S[self.shot_index(t)]
        b, g, r = cv2.split(img)
        img = cv2.merge([cv2.LUT(b, self.lut[0]), cv2.LUT(g, self.lut[1]), cv2.LUT(r, self.lut[2])])
        if st.get("mono"):
            gr = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            img = cv2.merge([gr, gr, gr])
        hk = min([t - h for h in self.hits if 0 <= t - h < 0.18], default=None)
        if hk is not None:
            amt = 1 - hk / 0.18
            z = 1 + 0.03 * amt
            M = np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H / 2]])
            img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        # chroma bleed: smear and shift colour horizontally, keep luma sharp
        ycc = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb)
        cr = cv2.blur(ycc[..., 1], (13, 1))
        cb = cv2.blur(ycc[..., 2], (13, 1))
        ycc[..., 1] = np.roll(cr, 5, axis=1)
        ycc[..., 2] = np.roll(cb, -3, axis=1)
        img = cv2.cvtColor(ycc, cv2.COLOR_YCrCb2BGR)
        f = img.astype(np.float32)
        # line jitter in a slow rolling tracking band
        by = int((t * 260) % (H + 400)) - 200
        y0, y1 = max(by, 0), min(by + 70, H)
        if y1 > y0 and st["kind"] not in ("end",):
            sh = int(10 * math.sin(t * 50))
            f[y0:y1] = np.roll(f[y0:y1], sh, axis=1) * 1.08 + 10
        # head-switching noise at the very bottom
        f[H - 18:] = np.roll(f[H - 18:], int(14 + 6 * math.sin(t * 31)), axis=1)
        gn = cv2.resize(self.grain[int(t * FPS) % len(self.grain)], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        f = f * self.scan * self.vig + gn * 6.0
        buf[..., :3] = np.clip(f, 0, 255).astype(np.uint8)
        surf.mark_dirty()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--stills", nargs="*", type=float)
    a = ap.parse_args()
    ed = Baba(a.work)
    R = a.work / "render"
    R.mkdir(exist_ok=True)
    print("total", round(ed.T, 2), "lines", [round(x, 2) for x in ed.Ls])
    if a.stills is not None:
        for t in a.stills:
            ed.compose(t).write_to_png(str(R / f"e_{t:05.2f}.png"))
        return
    vid = R / "video.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-tune", "film", "-pix_fmt", "yuv420p", "-an", str(vid)],
                         stdin=subprocess.PIPE)
    for i in range(int(round(ed.T * FPS))):
        p.stdin.write(bytes(ed.compose(i / FPS).get_data()))
    p.stdin.close()
    assert p.wait() == 0
    out = R / "baba_edit.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(a.work / "voice" / "narration.wav"),
                    "-filter_complex", f"[1:a]adelay={int(LEAD * 1000)}|{int(LEAD * 1000)},highpass=f=75,equalizer=f=3200:t=q:w=1.1:g=2.5,"
                    "deesser=i=0.35,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,apad,"
                    "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,aformat=channel_layouts=stereo[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "14M", "-bufsize", "28M",
                    "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest",
                    "-movflags", "+faststart", str(out)], check=True)
    print("done:", out)


if __name__ == "__main__":
    main()
