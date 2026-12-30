"""FORMA edit: "Same Face" — Shahid Kapoor. Narrated, no music (the song goes on in Instagram).

    python studio/reels/shahid_edit.py studio/work/shahid               # -> render/shahid_edit.mp4
    python studio/reels/shahid_edit.py studio/work/shahid --stills 1 5 ...

Look ("casting file"), unlike the other FORMA reels:
  palette  bone #F1ECE2, ink #0B0B0C, crimson #B3121B, mint #A8E6C6 (from the Kabir Singh poster)
  type     Archivo Black (names, slams), Instrument Serif italic (captions, roman numerals), DM Mono (file meta)
  moves    face-locked flicker with a registration reticle, a four-men quad split, role cards with giant roman
           numerals, face-matched dissolves between eras, dossier callouts with leader lines, a camera-shutter
           transition, a wall of every face, per-era grades (warm / cold snow / purple stage / crimson rage)
  post     per-era grade, highlight bloom, fine grain, vignette, crimson/mint split on hits
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cairo
import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import allu_edit as A  # noqa: E402
import sid_face as base  # noqa: E402
from sid_face import FPS, H, W, clamp, cover_scale, e_in, e_io, e_out, lerp, paint_cam, prog  # noqa: E402

INK = (0x0B / 255, 0x0B / 255, 0x0C / 255)
BONE = (0xF1 / 255, 0xEC / 255, 0xE2 / 255)
CRIM = (0xB3 / 255, 0x12 / 255, 0x1B / 255)
MINT = (0xA8 / 255, 0xE6 / 255, 0xC6 / 255)
WHITE = (1, 1, 1)
HEAD, SER, META = "Archivo Black", "Instrument Serif", "DM Mono"
LEAD = 2.4
A.LEAD = LEAD
LOCK = ["young", "jwm", "award", "snow", "gunfinger", "scream", "stage", "smoke", "shades", "drink", "specs", "redtint"]
MORPH = ["young", "jwm", "award", "specs", "snow", "gunfinger", "scream", "stage", "smoke", "drink", "bluegl", "shades", "bike", "holi"]
YEARS = ["2003", "2007", "2008", "2009", "2014", "2014", "2016", "2016", "2019", "2019", "2019", "2019", "2019", "NOW"]
WALL = ["young", "jwm", "award", "burj", "specs", "holi", "snow", "gunfinger", "scream",
        "stage", "back", "smoke", "drink", "bluegl", "shades", "redtint", "bike", "kposter"]
FACE_FIX = {}  # filled from faces.json; manual extras below


class Edit(A.Edit):
    def __init__(self, work: Path):
        tr = json.loads((work / "tracks.json").read_text())
        A.TRACK.clear()
        for c, pts in tr.items():
            xs = [p[1] for p in pts]
            sm = []
            for j in range(len(pts)):      # median of 5 to kill stray detections
                win = sorted(xs[max(0, j - 2):j + 3])
                sm.append((pts[j][0], win[len(win) // 2]))
            A.TRACK[c] = sm or [(0, 0.5)]
        A.TRACK["c3"] = [(0, .45), (1.0, .45), (2.6, .44), (3.6, .45), (4.4, .43), (5.0, .44), (6.6, .44)]
        self._clipnames = ("c1", "c2", "c3", "c4")
        super().__init__(work)

    # base __init__ only loads c1/c2
    def build_shots(self):
        self.clips = {k: A.Clip(self.work / "clips" / f"{k}.mp4") for k in ("c1", "c2", "c3", "c4")}
        Ls, Le = self.Ls, self.Le
        S = []

        def add(t, kind, tr="cut", **o):
            S.append(dict(t=t, kind=kind, tr=tr, **o))

        w = self.w
        add(0.0, "lock")
        add(w("Four", 0, Ls[0] + 1.2) - 0.06, "quad", "shutter")
        # I — Aditya
        add(Ls[1] - 0.06, "card", "flash", key="jwm", z=(1.0, 1.08), role=("I", "ADITYA", "JAB WE MET  ·  2007"), grade="warm")
        add(w("black", 1, Ls[1] + 2.2) - 0.06, "full", "match", key="jwm", z=(1.35, 1.45), grade="warm",
            tags=[("BLACK SHIRT", 0.62, 0.78, -1)])
        add(w("smile", 1, Le[1] - 1.0) - 0.06, "clip", "cut", clip="c2", src=5.6, rate=1.0, grade="warm")
        add(w("again", 1, Le[1] - 0.4) + 0.12, "clip", "cut", clip="c3", src=2.9, rate=1.0, grade="warm")
        # II — Haider
        add(Ls[2] - 0.06, "card", "shutter", key="snow", z=(1.0, 1.06), role=("II", "HAIDER", "HAIDER  ·  2014"), grade="cold", snow=True)
        add(w("shaved", 2, Ls[2] + 1.0) - 0.06, "full", "match", key="gunfinger", z=(1.05, 1.12), grade="cold",
            tags=[("SHAVED HEAD", 0.64, 0.12, 1)])
        add(w("walked", 2, Ls[2] + 2.2) - 0.06, "clip", "cut", clip="c1", src=6.55, rate=0.8, grade="cold", snow=True)
        add(w("asked", 2, Ls[2] + 3.6) - 0.06, "clip", "cut", clip="c1", src=1.0, rate=1.0, grade="cold")
        add(w("one", 2, Le[2] - 0.9, n=1) - 0.06, "clip", "cut", clip="c1", src=8.1, rate=0.7, grade="cold", quote=True)
        # III — Tommy Singh
        add(Ls[3] - 0.06, "card", "flash", key="scream", z=(1.0, 1.08), role=("III", "TOMMY SINGH", "UDTA PUNJAB  ·  2016"), grade="stage")
        add(w("tattoos", 3, Ls[3] + 2.0) - 0.06, "full", "shutter", key="back", z=(1.02, 1.1), grade="mono",
            tags=[("BORN TO FLY", 0.42, 0.74, -1)])
        add(w("rockstar", 3, Ls[3] + 3.0) - 0.06, "full", "cut", key="stage", z=(1.0, 1.1), grade="stage")
        add(w("falling", 3, Le[3] - 1.0) - 0.06, "full", "cut", key="scream", z=(1.55, 1.7), grade="stage", shake=True)
        # IV — Kabir Singh
        add(Ls[4] - 0.06, "card", "flash", key="redtint", z=(1.0, 1.07), role=("IV", "KABIR SINGH", "KABIR SINGH  ·  2019"), grade="rage")
        add(w("beard", 4, Ls[4] + 1.6) - 0.06, "full", "match", key="smoke", z=(1.05, 1.15), grade="rage")
        add(w("glasses", 4, Ls[4] + 2.3) - 0.06, "full", "match", key="shades", z=(1.0, 1.08), grade="rage",
            tags=[("THE GLASSES", 0.62, 0.42, 1)])
        add(w("bike", 4, Ls[4] + 3.0) - 0.06, "full", "cut", key="bike", z=(1.0, 1.06), grade="rage")
        add(w("Love", 4, Le[4] - 1.6) - 0.06, "clip", "shutter", clip="c4", src=7.2, rate=0.8, grade="rage", fit=0.62)
        add(w("rage", 4, Le[4] - 0.4) - 0.05, "clip", "flash", clip="c4", src=12.55, rate=0.9, grade="rage", slam="RAGE.", fit=0.7)
        # off screen
        add(Ls[5] - 0.06, "full", "shutter", key="specs", z=(1.0, 1.08), grade="clean", offscreen=True)
        add(w("Slick", 5, Ls[5] + 1.0) - 0.06, "full", "match", key="specs", z=(1.3, 1.38), grade="clean",
            tags=[("SLICK HAIR", 0.66, 0.1, 1)])
        add(w("sharp", 5, Ls[5] + 1.8) - 0.06, "full", "cut", key="burj", z=(1.0, 1.07), grade="mono",
            tags=[("SHARP SUIT", 0.4, 0.82, -1)])
        add(w("half", 5, Ls[5] + 2.6) - 0.06, "full", "match", key="award", z=(1.05, 1.15), grade="clean",
            tags=[("HALF SMILE", 0.47, 0.6, 1)])
        add(w("Still", 5, Le[5] - 1.2) - 0.06, "full", "match", key="young", z=(1.0, 1.08), grade="warm", choc=True)
        # twenty years
        add(Ls[6] - 0.06, "morph", "flash")
        add(w("Only", 6, Le[6] - 1.6) - 0.06, "wall", "shutter")
        add(Ls[7] - 0.06, "end", "shutter")
        for i, s in enumerate(S):
            s["d"] = (S[i + 1]["t"] - s["t"]) if i + 1 < len(S) else (self.Le[7] - s["t"] + 3.0)
        return S

    def slam_times(self):
        return [s["t"] + 0.05 for s in self.S if s.get("slam")] if hasattr(self, "S") else []

    # ------------------------------------------------------------ helpers
    def font(self, ctx, fam, size, italic=False):
        ctx.select_font_face(fam, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(size)

    def say(self, ctx, s, x, y, size, fam, rgb=WHITE, a=1.0, align="c", track=0.0, italic=False, shadow=0.0):
        if a <= 0:
            return 0
        self.font(ctx, fam, size, italic)
        ws = [ctx.text_extents(ch).x_advance + track for ch in s]
        tw = sum(ws) - track
        x0 = x - tw / 2 if align == "c" else (x if align == "l" else x - tw)
        if shadow:
            ctx.set_source_rgba(0, 0, 0, shadow * a)
            xx = x0
            for ch, wd in zip(s, ws):
                ctx.move_to(xx + 3, y + 5)
                ctx.show_text(ch)
                xx += wd
        ctx.set_source_rgba(*rgb, a)
        for ch, wd in zip(s, ws):
            ctx.move_to(x0, y)
            ctx.show_text(ch)
            x0 += wd
        return tw

    def fitsize(self, ctx, s, fam, size, maxw, italic=False):
        self.font(ctx, fam, size, italic)
        return size * min(1.0, maxw / max(ctx.text_extents(s).x_advance, 1))

    def face(self, key):
        ph = self.ph[key]
        return self.faces.get(key, (ph.w / 2, ph.h * 0.4, ph.w * 0.3))

    def lock_cam(self, key, fwt, fx_t=W / 2, fy_t=820):
        """Camera that puts this photo's face at (fx_t, fy_t) at face-width fwt px — clamped to keep the frame covered."""
        ph = self.ph[key]
        fx, fy, fw = self.face(key)
        s = max(fwt / fw, cover_scale(ph.w, ph.h))
        cx = fx - (fx_t - W / 2) / s
        cy = fy - (fy_t - H / 2) / s
        cx = min(max(cx, W / 2 / s), ph.w - W / 2 / s)
        cy = min(max(cy, H / 2 / s), ph.h - H / 2 / s)
        return cx, cy, s

    def paint_locked(self, ctx, key, fwt, alpha=1.0, fx_t=W / 2, fy_t=820):
        """Exact face lock: same face size and spot for every photo; blurred copy fills any gap."""
        ph = self.ph[key]
        fx, fy, fw = self.face(key)
        paint_cam(ctx, ph.bg, ph.w, ph.h, *self.cam(key, 1.08), alpha=alpha)
        s = fwt / fw
        cx, cy = fx - (fx_t - W / 2) / s, fy - (fy_t - H / 2) / s
        x0, y0 = W / 2 - cx * s, H / 2 - cy * s
        ctx.set_source_rgba(*BONE, 0.9 * alpha)
        ctx.rectangle(x0 - 8, y0 - 8, ph.w * s + 16, ph.h * s + 16)
        ctx.fill()
        paint_cam(ctx, ph.full, ph.w, ph.h, cx, cy, s, alpha=alpha)

    def paint(self, ctx, key, c, alpha=1.0):
        ph = self.ph[key]
        paint_cam(ctx, ph.full, ph.w, ph.h, *c, alpha=alpha)

    def reticle(self, ctx, x, y, r, a, label=None):
        """Registration brackets around a face."""
        if a <= 0:
            return
        ctx.set_source_rgba(*MINT, a)
        ctx.set_line_width(4)
        L = r * 0.32
        for sx in (-1, 1):
            for sy in (-1, 1):
                ctx.move_to(x + sx * r, y + sy * (r - L))
                ctx.line_to(x + sx * r, y + sy * r)
                ctx.line_to(x + sx * (r - L), y + sy * r)
        ctx.stroke()
        ctx.set_line_width(2)
        for d in (-1, 1):
            ctx.move_to(x + d * 18, y)
            ctx.line_to(x + d * 44, y)
            ctx.move_to(x, y + d * 18)
            ctx.line_to(x, y + d * 44)
        ctx.stroke()
        if label:
            self.say(ctx, label, x - r, y + r + 44, 26, META, MINT, a, align="l", track=3)

    def callout(self, ctx, txt, px, py, side, k):
        """Dossier tag: mint dot on the feature, a leader line, the label in a bone chip."""
        p = e_out(prog(k, 0.12, 0.3))
        if p <= 0:
            return
        ctx.arc(px, py, 11, 0, 2 * math.pi)
        ctx.set_source_rgba(*MINT, p)
        ctx.fill()
        ctx.arc(px, py, 11 + 26 * p, 0, 2 * math.pi)
        ctx.set_source_rgba(*MINT, 0.6 * (1 - p) + 0.2)
        ctx.set_line_width(3)
        ctx.stroke()
        ex = px + side * 150 * e_out(prog(k, 0.2, 0.3))
        ey = py - 110 * e_out(prog(k, 0.2, 0.3))
        ctx.move_to(px, py)
        ctx.line_to(ex, ey)
        ln = 210 * e_out(prog(k, 0.3, 0.25))
        ctx.line_to(ex + side * ln, ey)
        ctx.set_source_rgba(*MINT, p)
        ctx.set_line_width(3)
        ctx.stroke()
        a = e_out(prog(k, 0.42, 0.25))
        if a > 0:
            self.font(ctx, HEAD, 40)
            tw = ctx.text_extents(txt).x_advance + 6 * len(txt)
            bx = ex + side * 18 if side > 0 else ex - 18 - tw - 36
            bx = min(max(bx, 30), W - tw - 66)
            ctx.set_source_rgba(*BONE, 0.95 * a)
            ctx.rectangle(bx, ey - 34, tw + 36, 66)
            ctx.fill()
            self.say(ctx, txt, bx + 18, ey + 15, 40, HEAD, INK, a, align="l", track=6)

    # ------------------------------------------------------------ shots
    def draw_shot(self, ctx, i, t):
        s = self.S[i]
        k = t - s["t"]
        u = clamp(k / max(s["d"], 0.1))
        kind = s["kind"]
        if kind in ("full", "card"):
            key = s["key"]
            z = lerp(*s["z"], e_io(u) * 0.4 + u * 0.6)
            c = self.cam(key, z, oy=0.05)
            if s.get("shake"):
                c = (c[0] + 6 * math.sin(k * 61) / c[2], c[1] + 5 * math.cos(k * 47) / c[2], c[2])
            self.paint(ctx, key, c)
            if kind == "card":
                self.card(ctx, s, k)
            for txt, fx, fy, side in s.get("tags", []):
                ph = self.ph[key]
                x, y = self.img_to_canvas(key, c, ph.w * fx, ph.h * fy)
                self.callout(ctx, txt, min(max(x, 120), W - 120), min(max(y, 380), 1450), side, k)
            if s.get("offscreen"):
                self.offscreen(ctx, k)
            if s.get("choc"):
                self.choc(ctx, k)
        elif kind == "clip":
            f, src = self.clip_frame(s, k)
            fh, fw = f.shape[:2]
            if s.get("fit"):
                small = cv2.resize(f, (fw // 8, fh // 8), interpolation=cv2.INTER_AREA)
                bgi = cv2.GaussianBlur(small, (0, 0), 5)
                bh = H
                bw = int(fw * bh / fh)
                bx = int(min(max(A.interp(A.TRACK[s["clip"]], src) * bw - W / 2, 0), bw - W))
                bgi = cv2.resize(bgi, (bw, bh))[:, bx:bx + W]
                bgi = (bgi * 0.55).astype(np.uint8)
                sc = s["fit"] * H / fh * (1 + 0.04 * u)
                nw, nh = int(fw * sc), int(fh * sc)
                fr = cv2.resize(f, (nw, nh), interpolation=cv2.INTER_AREA)
                cx = A.interp(A.TRACK[s["clip"]], src) * nw
                x0 = int(min(max(cx - W / 2, 0), nw - W))
                y0 = (H - nh) // 2 - 60
                canvas = bgi.copy()
                canvas[y0:y0 + nh] = fr[:, x0:x0 + W]
                surf = base.to_surface(cv2.cvtColor(np.ascontiguousarray(canvas), cv2.COLOR_BGR2BGRA))
                ctx.set_source_surface(surf, 0, 0)
                ctx.paint()
                ctx.set_source_rgba(*BONE, 0.9)
                ctx.rectangle(0, y0 - 3, W, 3)
                ctx.rectangle(0, y0 + nh, W, 3)
                ctx.fill()
                if s.get("quote"):
                    self.quote(ctx, k)
                return
            z = 1.05 + 0.05 * u
            cw, ch = W / z, H / z
            cx = A.interp(A.TRACK[s["clip"]], src) * fw
            x0 = int(min(max(cx - cw / 2, 0), fw - cw))
            y0 = int((fh - ch) * 0.4)
            crop = cv2.resize(f[y0:y0 + int(ch), x0:x0 + int(cw)], (W, H), interpolation=cv2.INTER_LINEAR)
            surf = base.to_surface(cv2.cvtColor(np.ascontiguousarray(crop), cv2.COLOR_BGR2BGRA))
            ctx.set_source_surface(surf, 0, 0)
            ctx.paint()
            if s.get("quote"):
                self.quote(ctx, k)
        elif kind == "lock":
            self.lock(ctx, k)
        elif kind == "quad":
            self.quad(ctx, k)
        elif kind == "morph":
            self.morph(ctx, k, s["d"])
        elif kind == "wall":
            self.wall(ctx, k)
        elif kind == "end":
            self.end(ctx, k)
        if s.get("snow"):
            self.snowfall(ctx, t)

    def card(self, ctx, s, k):
        num, name, meta = s["role"]
        # ink fade at the bottom for legibility
        g = cairo.LinearGradient(0, H * 0.45, 0, H)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.78)
        ctx.set_source(g)
        ctx.paint()
        a = e_out(prog(k, 0.05, 0.35))
        # giant roman numeral, slides up
        self.font(ctx, SER, 560, True)
        ctx.save()
        ctx.translate(0, 60 * (1 - a))
        self.say(ctx, num, 64, 610, 560, SER, BONE, 0.92 * a, align="l", italic=True, shadow=0.35)
        ctx.restore()
        self.say(ctx, f"ROLE {num} / IV", 74, 170, 28, META, BONE, 0.85 * a, align="l", track=4)
        sz = self.fitsize(ctx, name, HEAD, 150, W - 140)
        b = e_out(prog(k, 0.25, 0.3))
        ctx.save()
        ctx.rectangle(0, 1280, W, 200)
        ctx.clip()
        self.say(ctx, name, 70, 1430 + 160 * (1 - b), sz, HEAD, WHITE, b, align="l", track=2)
        ctx.restore()
        bar = e_io(prog(k, 0.45, 0.35))
        ctx.set_source_rgb(*CRIM)
        ctx.rectangle(70, 1462, (W - 140) * bar, 12)
        ctx.fill()
        self.say(ctx, meta, 70, 1530, 32, META, MINT, e_out(prog(k, 0.6, 0.3)), align="l", track=4)

    def lock(self, ctx, k):
        """Opener: every era face-locked to the same spot, flicker slowing as it settles."""
        ctx.set_source_rgb(*INK)
        ctx.paint()
        n = len(LOCK)
        t_end = max(self.Ls[0] - 0.1, 1.5)
        # accelerate -> decelerate: frame times bunch in the middle
        times = [t_end * (j / n) ** 1.25 for j in range(n)]
        idx = max(j for j in range(n) if k >= times[j]) if k >= 0 else 0
        idx = min(idx, n - 1)
        key = LOCK[idx]
        self.paint_locked(ctx, key, 560 + 40 * clamp(k / 6), alpha=e_out(prog(k, 0, 0.25)))
        r = 300
        self.reticle(ctx, W / 2, 820, r, e_out(prog(k, 0.3, 0.3)), f"MATCH  {idx + 1:02d}/{n:02d}")
        self.say(ctx, "FORMA  —  CASTING FILE  —  S. KAPOOR", W / 2, 150, 26, META, BONE, 0.85, track=3)
        a = e_out(prog(k, self.w("Same", 0, self.Ls[0]) - 0.05, 0.25))
        if a > 0:
            ctx.set_source_rgba(0, 0, 0, 0.35 * a)
            ctx.paint()
            sz = self.fitsize(ctx, "Same face.", SER, 260, W - 100, True)
            self.say(ctx, "Same face.", W / 2, 1460, sz, SER, BONE, a, italic=True, shadow=0.5)

    def quad(self, ctx, k):
        ctx.set_source_rgb(*INK)
        ctx.paint()
        keys = ["jwm", "snow", "scream", "redtint"]
        nums = ["I", "II", "III", "IV"]
        names = ["ADITYA", "HAIDER", "TOMMY", "KABIR"]
        ws = [x for x in self.ws if self.Ls[0] <= x["s"] <= self.Le[0] + 0.2]
        starts = [0.0, 0.18, 0.36, 0.54]
        sw = W / 4
        for j, key in enumerate(keys):
            e = e_out(prog(k, starts[j], 0.4))
            if e <= 0:
                continue
            ph = self.ph[key]
            fx, fy, fw = self.face(key)
            s = max(sw * 1.25 / fw * 0.55, H * 0.8 / ph.h, sw / ph.w)
            s = max(s, (H * 0.75) / ph.h)
            x = j * sw
            ctx.save()
            ctx.rectangle(x + 3, 0, sw - 6, H)
            ctx.clip()
            dy = (1 - e) * (H if j % 2 else -H)
            ctx.translate(x + sw / 2, H * 0.44 + dy)
            zz = 1 + 0.05 * clamp(k / 3)
            ctx.scale(s * zz, s * zz)
            ctx.translate(-fx, -fy)
            ctx.set_source_surface(ph.full, 0, 0)
            ctx.get_source().set_filter(cairo.FILTER_GOOD)
            ctx.paint()
            ctx.restore()
            a = e_out(prog(k, starts[j] + 0.25, 0.3))
            self.say(ctx, nums[j], x + sw / 2, 1560, 150, SER, BONE, a, italic=True, shadow=0.5)
            self.say(ctx, names[j], x + sw / 2, 1640, 34, HEAD, MINT, a, track=3)
        ctx.set_source_rgba(*INK, 1)
        g = cairo.LinearGradient(0, 0, 0, 420)
        g.add_color_stop_rgba(0, *INK, 0.85)
        g.add_color_stop_rgba(1, *INK, 0)
        ctx.set_source(g)
        ctx.rectangle(0, 0, W, 420)
        ctx.fill()
        a = e_out(prog(k, 0.1, 0.3))
        sz = self.fitsize(ctx, "FOUR MEN.", HEAD, 200, W - 100)
        self.say(ctx, "FOUR MEN.", W / 2, 300, sz, HEAD, BONE, a, track=lerp(30, 4, a))

    def quote(self, ctx, k):
        """Haider's question, set in serif over the close-up."""
        a = e_out(prog(k, 0.35, 0.4))
        if a <= 0:
            return
        ctx.set_source_rgba(0, 0, 0, 0.35 * a)
        ctx.paint()
        self.say(ctx, "hum hain", W / 2, 520, 150, SER, BONE, a, italic=True, shadow=0.5)
        self.say(ctx, "ki hum nahin?", W / 2, 670, 150, SER, BONE, e_out(prog(k, 0.6, 0.4)), italic=True, shadow=0.5)
        self.say(ctx, "TO BE, OR NOT TO BE", W / 2, 750, 30, META, MINT, e_out(prog(k, 0.8, 0.4)), track=5)

    def offscreen(self, ctx, k):
        a = e_out(prog(k, 0.1, 0.3))
        ctx.set_source_rgba(*BONE, 0.95 * a)
        ctx.rectangle(70, 300, 430, 70)
        ctx.fill()
        self.say(ctx, "OFF SCREEN", 90, 354, 46, HEAD, INK, a, align="l", track=4)
        self.say(ctx, "ROLE: HIMSELF", 72, 420, 28, META, MINT, e_out(prog(k, 0.3, 0.3)), align="l", track=4)

    def choc(self, ctx, k):
        a = e_out(prog(k, 0.25, 0.35))
        g = cairo.LinearGradient(0, H * 0.5, 0, H)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.7 * a)
        ctx.set_source(g)
        ctx.paint()
        self.say(ctx, "still the", W / 2, 1290, 120, SER, BONE, a, italic=True, shadow=0.5)
        sz = self.fitsize(ctx, "CHOCOLATE BOY", HEAD, 140, W - 90)
        self.say(ctx, "CHOCOLATE BOY", W / 2, 1440, sz, HEAD, MINT, e_out(prog(k, 0.45, 0.3)), track=2)

    def morph(self, ctx, k, d):
        """Twenty years in one spot: face-matched dissolves through every era, year counter climbing."""
        ctx.set_source_rgb(*INK)
        ctx.paint()
        n = len(MORPH)
        step = d / n
        j = min(int(k / step), n - 1)
        f = clamp((k - j * step) / (step * 0.45))
        fwt = 560
        if j > 0 and f < 1:
            self.paint_locked(ctx, MORPH[j - 1], fwt)
            self.paint_locked(ctx, MORPH[j], fwt, alpha=e_io(f))
        else:
            self.paint_locked(ctx, MORPH[j], fwt)
        self.reticle(ctx, W / 2, 820, 320, 0.9)
        yr = YEARS[j]
        ctx.set_source_rgba(0, 0, 0, 0.45)
        ctx.rectangle(0, 1180, W, 300)
        ctx.fill()
        self.say(ctx, str(yr), W / 2, 1420, 240, HEAD, BONE, 1.0, track=6)
        self.say(ctx, f"ROLE {j + 1:02d}", W / 2, 1210 + 0, 28, META, MINT, 0.9, track=6)

    def wall(self, ctx, k):
        """Every face, same framing, tiles stamping in; then one stays lit."""
        ctx.set_source_rgb(*INK)
        ctx.paint()
        cols, rows = 3, 6
        tw, th = W / cols, (H - 360) / rows
        for j, key in enumerate(WALL):
            r, c = divmod(j, cols)
            t0 = 0.035 * j
            e = e_out(prog(k, t0, 0.25))
            if e <= 0:
                continue
            ph = self.ph[key]
            fx, fy, fw = self.face(key)
            s = max(th * 0.62 / fw, tw / ph.w, th / ph.h)
            x, y = c * tw, 360 + r * th
            ctx.save()
            ctx.rectangle(x + 4, y + 4, tw - 8, th - 8)
            ctx.clip()
            ctx.translate(x + tw / 2, y + th / 2)
            sc = s * lerp(1.3, 1.0, e)
            ctx.scale(sc, sc)
            cx = min(max(fx, tw / 2 / sc), ph.w - tw / 2 / sc)
            cy = min(max(fy, th / 2 / sc), ph.h - th / 2 / sc)
            ctx.translate(-cx, -cy)
            ctx.set_source_surface(ph.grey if k < 1.0 or key != "young" else ph.full, 0, 0)
            ctx.get_source().set_filter(cairo.FILTER_GOOD)
            ctx.paint_with_alpha(e)
            ctx.restore()
        a = e_out(prog(k, 0.3, 0.3))
        self.say(ctx, "ONLY THE FACE", W / 2, 200, self.fitsize(ctx, "ONLY THE FACE", HEAD, 120, W - 100), HEAD, BONE, a, track=3)
        self.say(ctx, "stayed the same.", W / 2, 310, 96, SER, MINT, e_out(prog(k, 0.5, 0.3)), italic=True)

    def end(self, ctx, k):
        ctx.set_source_rgb(*BONE)
        ctx.paint()
        ph = self.ph["holi"]
        a = e_out(prog(k, 0.0, 0.4))
        # tall framed portrait
        fw_, fh_ = 640, 860
        x, y = (W - fw_) / 2, 330
        ctx.save()
        ctx.rectangle(x, y, fw_, fh_)
        ctx.clip()
        fx, fy, fwf = self.face("holi")
        s = max(fw_ / ph.w, fh_ / ph.h) * lerp(1.15, 1.08, clamp(k / 3))
        ctx.translate(x + fw_ / 2, y + fh_ / 2)
        ctx.scale(s, s)
        ctx.translate(-min(max(fx, fw_ / 2 / s), ph.w - fw_ / 2 / s), -min(max(fy + 0.12 * fh_ / s, fh_ / 2 / s), ph.h - fh_ / 2 / s))
        ctx.set_source_surface(ph.full, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(a)
        ctx.restore()
        ctx.set_source_rgba(*INK, a)
        ctx.set_line_width(3)
        ctx.rectangle(x - 14, y - 14, fw_ + 28, fh_ + 28)
        ctx.stroke()
        self.say(ctx, "four men, one face.", W / 2, 250, 64, SER, INK, e_out(prog(k, 0.2, 0.4)), italic=True)
        b = e_out(prog(k, 0.15, 0.35))
        sz = self.fitsize(ctx, "SHAHID", HEAD, 330, W - 80)
        self.say(ctx, "SHAHID", W / 2, 1420 + 40 * (1 - b), sz, HEAD, INK, b, track=4)
        b2 = e_out(prog(k, 0.3, 0.35))
        self.say(ctx, "KAPOOR", W / 2, 1620 + 40 * (1 - b2), self.fitsize(ctx, "KAPOOR", HEAD, 200, W - 260), HEAD, CRIM, b2, track=lerp(40, 14, b2))
        self.say(ctx, "A FORMA EDIT", W / 2, 1880, 28, META, INK, 0.8 * e_out(prog(k, 1.1, 0.4)), track=8)
        u1, u2, u3 = (e_out(prog(k, 1.0 + d, 0.35)) for d in (0.0, 0.1, 0.2))
        ms = 0.13
        ctx.save()
        ctx.translate(W / 2 - 352 * ms / 2, 1825)
        ctx.scale(ms, ms)
        ctx.translate(0, -463)
        ctx.set_source_rgb(*INK)
        if u1 > 0:
            ctx.rectangle(0, 463 - 463 * u1, 109, 463 * u1)
        if u2 > 0:
            ctx.rectangle(0, 0, 109 + 243 * u2, 93)
        if u3 > 0:
            ctx.rectangle(0, 182, 109 + 197 * u3, 93)
        ctx.fill()
        d = e_out(prog(k, 1.45, 0.3))
        if d > 0:
            ctx.set_source_rgb(*CRIM)
            ctx.arc(281, 414, 50 * d, 0, 2 * math.pi)
            ctx.fill()
        ctx.restore()

    def snowfall(self, ctx, t):
        rng = np.random.default_rng(4)
        xs, ys, rs, vs = rng.uniform(0, W, 120), rng.uniform(0, H, 120), rng.uniform(2, 7, 120), rng.uniform(60, 180, 120)
        for x, y, r, v in zip(xs, ys, rs, vs):
            yy = (y + v * t) % H
            xx = x + 20 * math.sin(t * 0.8 + y)
            ctx.arc(xx, yy, r, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.25 + r / 14)
            ctx.fill()

    # ------------------------------------------------------------ transitions + overlays
    def frame(self, ctx, t):
        i = self.shot_index(t)
        s = self.S[i]
        k = t - s["t"]
        TR = {"shutter": 0.3, "match": 0.32, "flash": 0.28, "cut": 0.0}[s["tr"]]
        if i > 0 and k < TR:
            u = k / TR
            if s["tr"] == "shutter":
                # blades close on the old shot, open on the new one
                if u < 0.5:
                    self.draw_shot(ctx, i - 1, t)
                    c = e_in(u * 2)
                else:
                    self.draw_shot(ctx, i, t)
                    c = 1 - e_out((u - 0.5) * 2)
                ctx.set_source_rgb(*INK)
                ctx.rectangle(0, 0, W, H / 2 * c)
                ctx.rectangle(0, H - H / 2 * c, W, H / 2 * c)
                ctx.fill()
                ctx.set_source_rgba(*CRIM, 0.9 * c)
                ctx.rectangle(0, H / 2 * c - 6, W, 6)
                ctx.rectangle(0, H - H / 2 * c, W, 6)
                ctx.fill()
            elif s["tr"] == "match":
                self.draw_shot(ctx, i - 1, t)
                ctx.push_group()
                self.draw_shot(ctx, i, t)
                ctx.pop_group_to_source()
                ctx.paint_with_alpha(e_io(u))
            else:   # crimson flash
                self.draw_shot(ctx, i, t)
                ctx.set_source_rgba(*CRIM, 0.85 * (1 - e_out(u)))
                ctx.paint()
        else:
            self.draw_shot(ctx, i, t)
        self.overlays(ctx, t, i, k)

    def overlays(self, ctx, t, i, k):
        s = self.S[i]
        if s["kind"] in ("lock", "end", "wall", "quad", "morph"):
            if s["kind"] in ("lock",):
                return
            if s["kind"] != "quad":
                return
        if s.get("slam"):
            a = e_out(prog(k, 0.05, 0.1)) * (1 - prog(k, s["d"] - 0.1, 0.1))
            if a > 0:
                sc = lerp(1.7, 1.0, e_out(prog(k, 0.05, 0.16)))
                sz = self.fitsize(ctx, s["slam"], HEAD, 360, W - 80)
                ctx.save()
                ctx.translate(W / 2, 1000)
                ctx.scale(sc, sc)
                self.say(ctx, s["slam"], 0, sz * 0.36, sz, HEAD, CRIM, a, track=4, shadow=0.6)
                ctx.restore()
        if s["kind"] not in ("card", "quad"):
            self.say(ctx, "FORMA / CASTING FILE", 60, 120, 22, META, BONE, 0.7, align="l", track=3)
        self.caption(ctx, t, s)

    def caption(self, ctx, t, s):
        if s["kind"] in ("card", "quad", "lock", "morph", "wall", "end") or s.get("quote") or s.get("choc") or s.get("slam"):
            return
        cur = None
        for c in self.chunks:
            if c[0]["s"] - 0.05 <= t < c[-1]["n"]:
                cur = c
        if not cur:
            return
        y = 1630
        size = 104
        words = [w_["w"] for w_ in cur]
        self.font(ctx, SER, size, True)
        sp = ctx.text_extents(" ").x_advance + 10
        ws = [ctx.text_extents(x).x_advance for x in words]
        tot = sum(ws) + sp * (len(cur) - 1)
        if tot > W - 110:
            size *= (W - 110) / tot
            self.font(ctx, SER, size, True)
            sp = ctx.text_extents(" ").x_advance + 10
            ws = [ctx.text_extents(x).x_advance for x in words]
            tot = sum(ws) + sp * (len(cur) - 1)
        x = W / 2 - tot / 2
        fade = clamp((t - cur[0]["s"] + 0.05) / 0.1) * (1 - clamp((t - cur[-1]["n"] + 0.08) / 0.08))
        for w_, wd, txt in zip(cur, ws, words):
            if t < w_["s"]:
                x += wd + sp
                continue
            act = w_["s"] <= t < w_["e"] + 0.1
            pop = e_out(prog(t, w_["s"], 0.18))
            if act:
                ctx.set_source_rgba(*CRIM, 0.95 * fade)
                ctx.rectangle(x - 4, y + 14, (wd + 8) * pop, 10)
                ctx.fill()
            ctx.save()
            ctx.translate(0, 14 * (1 - pop))
            self.font(ctx, SER, size, True)
            ctx.move_to(x + 3, y + 5)
            ctx.text_path(txt)
            ctx.set_source_rgba(0, 0, 0, 0.55 * fade * pop)
            ctx.fill()
            ctx.move_to(x, y)
            ctx.text_path(txt)
            ctx.set_source_rgba(*(MINT if act else WHITE), fade * pop)
            ctx.fill()
            ctx.restore()
            x += wd + sp

    # ------------------------------------------------------------ post
    def post(self, surf, t):
        buf = np.ndarray((H, W, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
        img = np.ascontiguousarray(buf[..., :3])
        st = self.S[self.shot_index(t)]
        gr = st.get("grade")
        f = img.astype(np.float32) / 255.0
        if gr == "warm":
            f = f * np.array([0.92, 1.0, 1.07], np.float32)
        elif gr == "cold":
            g = f.mean(axis=2, keepdims=True)
            f = (f * 0.45 + g * 0.55) * np.array([1.1, 1.02, 0.92], np.float32)
        elif gr == "stage":
            f = f * np.array([1.08, 0.94, 1.05], np.float32)
        elif gr == "rage":
            g = f.mean(axis=2, keepdims=True)
            f = (f * 0.7 + g * 0.3) * np.array([0.88, 0.92, 1.12], np.float32)
            f = np.clip((f - 0.5) * 1.12 + 0.5, 0, 1)
        elif gr == "mono":
            g = f.mean(axis=2, keepdims=True)
            f = np.repeat(g, 3, axis=2)
        elif gr == "clean":
            f = f * np.array([0.98, 1.0, 1.02], np.float32)
        # bloom
        hi = np.clip(f - 0.72, 0, 1)
        small = cv2.resize(hi, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        f = f + 0.55 * cv2.resize(cv2.GaussianBlur(small, (0, 0), 6), (W, H))
        img = np.clip(f * 255, 0, 255).astype(np.uint8)
        hk = min([t - h for h in self.hits if 0 <= t - h < 0.2], default=None)
        if hk is not None:
            amt = 1 - hk / 0.2
            z = 1 + 0.03 * amt
            M = np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H / 2]])
            img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            sh = int(8 * amt)
            if sh:
                img[..., 2] = np.roll(img[..., 2], sh, axis=1)
                img[..., 1] = np.roll(img[..., 1], -sh // 2, axis=1)
        if st.get("slam"):
            kk = t - st["t"]
            if 0 <= kk < 0.3:
                a = (1 - kk / 0.3) * 16
                M = np.float32([[1, 0, a * math.sin(kk * 90)], [0, 1, a * math.cos(kk * 70)]])
                img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        f = img.astype(np.float32)
        gn = cv2.resize(self.grain[int(t * FPS) % len(self.grain)], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        f = f * self.vig + gn * 4.5
        buf[..., :3] = np.clip(f, 0, 255).astype(np.uint8)
        surf.mark_dirty()

    def compose(self, t):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(s)
        ctx.set_source_rgb(*INK)
        ctx.paint()
        self.frame(ctx, t)
        s.flush()
        self.post(s, t)
        base._KEEP.clear()
        return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--stills", nargs="*", type=float)
    a = ap.parse_args()
    ed = Edit(a.work)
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
    out = R / "shahid_edit.mp4"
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
