"""FORMA edit: "The Stylish Star" — Allu Arjun. Narrated, no music (the song goes on in Instagram).

    python studio/reels/allu_edit.py studio/work/allu               # -> render/allu_edit.mp4 (+ allu_ig.mp4)
    python studio/reels/allu_edit.py studio/work/allu --stills 1 5 ...

Look ("street poster"), deliberately unlike the other FORMA reels:
  palette  signal yellow #F5D300, jet #0E0E0E, Pushpa red #D0201E, newsprint paper #EDE8DC
  type     Anton (condensed display + captions), Space Mono (file/ticker meta), Caveat Brush (marker notes)
  moves    cut-out strobe over a warping yellow grid, torn-paper and slice-glitch transitions, masking-tape era labels,
           marker circles/arrows that draw themselves, an eye-strip crop, beat dots, word slams with shake,
           film clips with a tracked vertical crop, a widescreen strip on paper
  post     punchy warm grade, misregistration kick on hits, paper grain, light vignette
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
import sid_face as base  # noqa: E402
from render import find_word  # noqa: E402
from sid_face import FPS, H, W, Photo, clamp, cover_scale, e_in, e_io, e_out, lerp, paint_cam, prog  # noqa: E402

YEL = (0xF5 / 255, 0xD3 / 255, 0x00 / 255)
JET = (0x0E / 255, 0x0E / 255, 0x0E / 255)
RED = (0xD0 / 255, 0x20 / 255, 0x1E / 255)
PAPER = (0xED / 255, 0xE8 / 255, 0xDC / 255)
WHITE = (1, 1, 1)
DISP, MONO, HAND = "Anton", "Space Mono", "Caveat Brush"
LEAD = 2.5
STROBE = ["tank", "floral", "jockey", "cord", "headwrap", "corridor", "redpost", "perfect", "floral", "hoodie"]
# clip source-time -> subject x (fraction of the 4012-px-wide frame)
TRACK = {
    "c1": [(0, .43), (1.0, .45), (1.5, .48), (2.0, .48), (3.5, .49), (5.0, .49), (5.5, .5), (6.0, .42), (7.0, .41), (7.5, .43),
           (8.0, .37), (9.0, .27), (10.0, .28), (10.5, .33), (11.0, .39), (11.5, .46), (12.0, .49), (12.5, .57)],
    "c2": [(0, .55), (1.0, .6), (1.3, .6), (4.4, .42), (5.0, .45), (5.4, .6), (6.0, .55), (8.0, .52), (9.0, .5), (10, .47), (11, .5),
           (12, .45), (13, .5), (14, .5), (14.5, .46), (15, .47), (15.5, .52), (16, .52), (16.5, .47), (17, .47)],
}


class Clip:
    def __init__(self, path):
        self.cap = cv2.VideoCapture(str(path))
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.last, self.f = -1, None

    def get(self, i):
        i = int(min(max(i, 0), self.n - 1))
        if i != self.last:
            if not (self.last < i <= self.last + 3):
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
                self.last = i - 1
            while self.last < i:
                ok, f = self.cap.read()
                if not ok:
                    break
                self.f, self.last = f, self.last + 1
        return self.f


def interp(track, s):
    if s <= track[0][0]:
        return track[0][1]
    for (a, x0), (b, x1) in zip(track, track[1:]):
        if s <= b:
            return lerp(x0, x1, (s - a) / (b - a))
    return track[-1][1]


class Edit:
    def __init__(self, work: Path):
        import mediapipe as mp

        seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        self.ph = {p.stem: Photo(p, seg) for p in sorted((work / "img").glob("*.png"))}
        self.faces = json.loads((work / "faces.json").read_text())
        self.clips = {k: Clip(work / "clips" / f"{k}.mp4") for k in ("c1", "c2")}
        self.words = json.loads((work / "voice" / "words.json").read_text())
        self.lines = json.loads((work / "voice" / "lines.json").read_text())
        self.Ls = [ln["start"] + LEAD for ln in self.lines]
        self.Le = [ln["end"] + LEAD for ln in self.lines]
        self.work = work
        self.S = self.build_shots()
        self.T = self.S[-1]["t"] + self.S[-1]["d"]
        self.build_chunks()
        self.hits = sorted({s["t"] for s in self.S if s["tr"] in ("cut", "slice", "tear")} | set(self.slam_times()))
        rng = np.random.default_rng(11)
        self.grain = [cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 0.7) for _ in range(8)]
        paper = rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32)
        self.fiber = cv2.resize(cv2.GaussianBlur(paper, (0, 0), 1.2), (W, H))[..., None]
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        self.vig = (1 - np.clip(r - 0.62, 0, 1) ** 1.5 * 0.7)[..., None].astype(np.float32)
        x = np.arange(256) / 255.0
        s = np.clip(x + 0.22 * (x - 0.5) * (1 - np.abs(2 * x - 1)), 0, 1)      # punchy S
        self.lut = [np.clip(255 * (s * 0.97), 0, 255).astype(np.uint8),           # B: a touch less
                    np.clip(255 * s, 0, 255).astype(np.uint8),
                    np.clip(255 * (s * 1.0 + 0.02 * (1 - s) * s * 4), 0, 255).astype(np.uint8)]
        self.tear = rng.uniform(-1, 1, 64)

    # ------------------------------------------------------------ timing
    def w(self, tok, line, default, n=1):
        try:
            return find_word(self.words, tok, n, self.Ls[line] - LEAD - 0.05) + LEAD
        except KeyError:
            return default

    def build_shots(self):
        Ls, Le = self.Ls, self.Le
        S = []

        def add(t, kind, tr="cut", **o):
            S.append(dict(t=t, kind=kind, tr=tr, **o))

        add(0.0, "strobe")
        add(Ls[0] - 0.08, "full", "flash", key="corridor", z=(1.12, 1.02))
        add(self.w("And", 0, Ls[0] + 2.0) - 0.06, "plate", "slice", key="yellow", counter=True)
        # ERA 01 — the boy
        add(Ls[1] - 0.06, "full", "tear", key="hoodie", z=(1.0, 1.1), era=("01", "THE BOY"))
        add(self.w("silver", 1, Ls[1] + 2.4) - 0.06, "full", "cut", key="tank", z=(1.0, 1.06), note="chain")
        add(self.w("stare", 1, Le[1] - 1.4) - 0.06, "eyes", "slice", key="hoodie")
        # ERA 02 — the dancer
        add(Ls[2] - 0.06, "poster", "tear", key="perfect", era=("02", "THE DANCER"))
        add(self.w("Nobody", 2, Ls[2] + 1.0) - 0.06, "clip", "cut", clip="c1", src=3.4, rate=1.0)
        add(self.w("moves", 2, Ls[2] + 2.0) - 0.04, "clip", "cut", clip="c1", src=6.0, rate=1.0)
        add(self.w("Watch", 2, Ls[2] + 3.6) - 0.06, "strip", "slice", clip="c1", src=10.2, rate=0.55, note="feet")
        add(self.w("Every", 2, Le[2] - 2.0) - 0.06, "clip", "cut", clip="c2", src=9.0, rate=1.0, beats=True)
        # ERA 03 — Pushpa
        add(Ls[3] - 0.06, "clip", "tear", clip="c2", src=0.0, rate=0.8, era=("03", "PUSHPA"), slam="PUSHPA")
        add(self.w("beard", 3, Ls[3] + 1.3) - 0.06, "clip", "cut", clip="c2", src=6.0, rate=0.9)
        add(self.w("one", 3, Ls[3] + 2.6, n=1) - 0.06, "full", "cut", key="floral", z=(1.05, 1.12), note="shoulder")
        add(self.w("never", 3, Le[3] - 1.4) - 0.06, "full", "slice", key="headwrap", z=(1.08, 1.0), lift=True)
        # ERA 04 — today
        add(Ls[4] - 0.06, "full", "tear", key="cord", z=(1.0, 1.08), era=("04", "TODAY"), mono=True)
        add(self.w("calm", 4, Ls[4] + 3.0) - 0.06, "full", "cut", key="cord", z=(1.25, 1.32), mono=True, note="smile")
        add(self.w("wild", 4, Le[4] - 2.4) - 0.06, "diptych", "slice", keys=("jockey", "cord"))
        add(self.w("never", 4, Le[4] - 0.9) - 0.06, "full", "cut", key="jockey", z=(1.02, 1.1))
        # the line
        add(Ls[5] - 0.06, "full", "flash", key="redpost", z=(1.06, 1.16), slams=True)
        add(self.w("That", 5, Ls[5] + 1.8) - 0.06, "clip", "slice", clip="c2", src=13.0, rate=1.0)
        add(self.w("lives", 5, Le[5] - 0.6) - 0.3, "full", "cut", key="floral", z=(1.2, 1.3))
        add(Ls[6] - 0.06, "end", "tear")
        for i, s in enumerate(S):
            s["d"] = (S[i + 1]["t"] - s["t"]) if i + 1 < len(S) else (self.Le[6] - s["t"] + 2.6)
        return S

    def slam_times(self):
        out = []
        for tok, n in (("Main", 1), ("jhukayga", 1), ("nahi", 1)):
            try:
                out.append(find_word(self.words, tok, n, self.Ls[5] - LEAD - 0.1) + LEAD)
            except KeyError:
                pass
        return out

    def build_chunks(self):
        ws = [{"w": x["word"].strip(), "s": x["start"] + LEAD, "e": x["end"] + LEAD} for x in self.words]
        chunks, cur = [], []
        for i, w_ in enumerate(ws):
            cur.append(w_)
            nxt = ws[i + 1] if i + 1 < len(ws) else None
            if w_["w"].endswith((".", ",", "?", "!")) or len(cur) >= 3 or nxt is None or nxt["s"] - w_["e"] > 0.35:
                end = nxt["s"] if nxt and nxt["s"] - w_["e"] < 0.35 else w_["e"] + 0.35
                for c in cur:
                    c["n"] = end
                chunks.append(cur)
                cur = []
        self.chunks = chunks
        self.ws = ws

    def shot_index(self, t):
        i = 0
        for j, s in enumerate(self.S):
            if t >= s["t"]:
                i = j
        return i

    # ------------------------------------------------------------ type helpers
    def text(self, ctx, s, x, y, size, font, rgb=WHITE, a=1.0, align="c", track=0.0, bold=False):
        ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(size)
        ws = [ctx.text_extents(ch).x_advance + track for ch in s]
        tw = sum(ws) - track
        x0 = x - tw / 2 if align == "c" else (x if align == "l" else x - tw)
        ctx.set_source_rgba(*rgb, a)
        for ch, wd in zip(s, ws):
            ctx.move_to(x0, y)
            ctx.show_text(ch)
            x0 += wd
        return tw

    def fit(self, ctx, s, font, size, maxw):
        ctx.select_font_face(font)
        ctx.set_font_size(size)
        tw = ctx.text_extents(s).x_advance
        return size * min(1.0, maxw / tw)

    def tape(self, ctx, k, num, title):
        """Masking-tape era label slapped on at an angle, top-left."""
        a = e_out(prog(k, 0.0, 0.25))
        if a <= 0:
            return
        sc = lerp(1.35, 1.0, e_out(prog(k, 0, 0.22)))
        ctx.save()
        ctx.translate(250, 330)
        ctx.rotate(-0.06)
        ctx.scale(sc, sc)
        w_, h_ = 430, 122
        ctx.move_to(-w_ / 2, -h_ / 2)
        for j in range(12):   # ragged ends
            ctx.line_to(-w_ / 2 + w_ * j / 11, -h_ / 2 + (3 if j % 2 else -2))
        for j in range(8):
            ctx.line_to(w_ / 2 + (6 if j % 2 else -4), -h_ / 2 + h_ * j / 7)
        ctx.line_to(-w_ / 2, h_ / 2)
        for j in range(8):
            ctx.line_to(-w_ / 2 + (5 if j % 2 else -5), h_ / 2 - h_ * j / 7)
        ctx.close_path()
        ctx.set_source_rgba(*YEL, 0.96 * a)
        ctx.fill()
        self.text(ctx, f"ERA {num}", -w_ / 2 + 28, -12, 26, MONO, JET, a, align="l", track=3, bold=True)
        self.text(ctx, title, -w_ / 2 + 26, 44, 54, DISP, JET, a, align="l", track=1)
        ctx.restore()

    def marker_circle(self, ctx, cx, cy, rx, ry, p, rgb=YEL, wdt=10):
        if p <= 0:
            return
        ctx.new_path()
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(rx, ry)
        ctx.arc(0, 0, 1, -2.0, -2.0 + 2 * math.pi * 1.08 * p)
        ctx.restore()
        ctx.set_source_rgba(*rgb, 0.95)
        ctx.set_line_width(wdt)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()

    def marker_arrow(self, ctx, x0, y0, x1, y1, p, rgb=YEL, wdt=9, bend=60):
        if p <= 0:
            return
        mx, my = (x0 + x1) / 2 + bend, (y0 + y1) / 2 - bend
        n = 30
        pts = []
        for j in range(int(n * p) + 1):
            u = j / n
            pts.append(((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1))
        ctx.new_path()
        ctx.set_source_rgba(*rgb, 0.95)
        ctx.set_line_width(wdt)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.move_to(*pts[0])
        for q in pts[1:]:
            ctx.line_to(*q)
        ctx.stroke()
        if p >= 0.98 and len(pts) > 2:
            (ax, ay), (bx, by) = pts[-3], pts[-1]
            ang = math.atan2(by - ay, bx - ax)
            for da in (2.6, -2.6):
                ctx.move_to(bx, by)
                ctx.line_to(bx + 34 * math.cos(ang + da), by + 34 * math.sin(ang + da))
            ctx.stroke()

    def scrawl(self, ctx, s, x, y, k, size=78, rgb=YEL, rot=-0.08):
        a = e_out(prog(k, 0, 0.2))
        if a <= 0:
            return
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(rot)
        ctx.select_font_face(HAND)
        ctx.set_font_size(size)
        # reveal letter by letter like it's being written
        n = max(1, int(len(s) * clamp(k / 0.45)))
        ctx.move_to(0, 0)
        ctx.text_path(s[:n])
        ctx.set_source_rgba(*JET, 0.55 * a)
        ctx.set_line_width(8)
        ctx.stroke_preserve()
        ctx.set_source_rgba(*rgb, a)
        ctx.fill()
        ctx.restore()

    # ------------------------------------------------------------ shots
    def cam(self, key, z, oy=0.06):
        ph = self.ph[key]
        s = cover_scale(ph.w, ph.h) * z
        fx, fy = (self.faces[key][0], self.faces[key][1]) if key in self.faces else (ph.w / 2, ph.h * 0.42)
        cy = fy + oy * H / s
        cx = min(max(fx, W / 2 / s), ph.w - W / 2 / s)
        cy = min(max(cy, H / 2 / s), ph.h - H / 2 / s)
        return cx, cy, s

    def img_to_canvas(self, key, c, x, y):
        cx, cy, s = c
        return W / 2 + (x - cx) * s, H / 2 + (y - cy) * s

    def clip_frame(self, s, k):
        cl = self.clips[s["clip"]]
        src = s["src"] + k * s.get("rate", 1.0)
        f = cl.get(src * 30)
        return f, src

    def draw_clip(self, ctx, s, k, u):
        f, src = self.clip_frame(s, k)
        fw = f.shape[1]
        z = 1.0 + 0.05 * u
        cw = W / z
        cx = interp(TRACK[s["clip"]], src) * fw
        x0 = int(min(max(cx - cw / 2, 0), fw - cw))
        y0 = int((H - H / z) * 0.45)
        crop = f[y0:y0 + int(H / z), x0:x0 + int(cw)]
        if z != 1.0:
            crop = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)
        surf = base.to_surface(cv2.cvtColor(np.ascontiguousarray(crop), cv2.COLOR_BGR2BGRA))
        ctx.set_source_surface(surf, 0, 0)
        ctx.paint()

    def draw_shot(self, ctx, i, t):
        s = self.S[i]
        k = t - s["t"]
        u = clamp(k / max(s["d"], 0.1))
        kind = s["kind"]
        if kind == "full":
            key = s["key"]
            z = lerp(*s["z"], e_io(u) * 0.4 + u * 0.6)
            c = self.cam(key, z, oy=0.06 if not s.get("lift") else lerp(0.12, -0.02, e_io(u)))
            ph = self.ph[key]
            paint_cam(ctx, ph.full, ph.w, ph.h, *c)
            self.full_notes(ctx, s, key, c, k)
        elif kind == "plate":
            self.plate(ctx, s, k, u)
        elif kind == "poster":
            self.poster(ctx, s, k, u)
        elif kind == "eyes":
            self.eyes(ctx, s, k, u)
        elif kind == "clip":
            self.draw_clip(ctx, s, k, u)
        elif kind == "strip":
            self.strip(ctx, s, k, u)
        elif kind == "diptych":
            self.diptych(ctx, s, k, u)
        elif kind == "strobe":
            self.strobe(ctx, k)
        elif kind == "end":
            self.end(ctx, k)

    def full_notes(self, ctx, s, key, c, k):
        note = s.get("note")
        if note == "chain":
            ph = self.ph[key]
            x, y = self.img_to_canvas(key, c, ph.w * 0.56, ph.h * 0.86)
            self.marker_circle(ctx, x, y, 300, 120, e_io(prog(k, 0.25, 0.5)))
            self.scrawl(ctx, "the chain", x - 330, y - 210, k - 0.55)
        elif note == "shoulder":
            self.marker_arrow(ctx, 640, 1440, 300, 1150, e_io(prog(k, 0.15, 0.45)), bend=-70)
        elif note == "smile":
            ph = self.ph[key]
            fx, fy, fw = self.faces[key]
            x, y = self.img_to_canvas(key, c, fx + fw * 0.05, fy + fw * 0.21)
            self.marker_circle(ctx, x, y, 210, 95, e_io(prog(k, 0.2, 0.5)), rgb=YEL, wdt=9)

    def plate(self, ctx, s, k, u):
        """The yellow fan-poster as a print on newsprint, with a year counter ticking."""
        ctx.set_source_rgb(*PAPER)
        ctx.paint()
        ph = self.ph[s["key"]]
        sc = (W - 120) / ph.w * (1 + 0.03 * u)
        w_, h_ = ph.w * sc, ph.h * sc
        x, y = (W - w_) / 2, 470 + (1 - e_out(prog(k, 0, 0.35))) * 90
        ctx.save()
        ctx.translate(W / 2, y + h_ / 2)
        ctx.rotate(lerp(-0.05, -0.018, e_out(prog(k, 0, 0.5))))
        ctx.translate(-W / 2, -(y + h_ / 2))
        ctx.set_source_rgba(0, 0, 0, 0.3)
        ctx.rectangle(x + 14, y + 18, w_, h_)
        ctx.fill()
        ctx.translate(x, y)
        ctx.scale(sc, sc)
        ctx.set_source_surface(ph.full, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint()
        ctx.restore()
        if s.get("counter"):
            yr = int(lerp(2003, 2026, e_out(prog(k, 0.3, 1.4))))
            a = e_out(prog(k, 0.2, 0.3))
            self.text(ctx, "FILE 2003 —", 70, 330, 34, MONO, JET, a, align="l", bold=True, track=2)
            self.text(ctx, str(yr), 70 + 330, 330, 34, MONO, RED, a, align="l", bold=True, track=2)
            sz = self.fit(ctx, "20+ YEARS", DISP, 230, W - 120)
            self.text(ctx, "20+ YEARS", W / 2, y + h_ + 300, sz, DISP, JET, e_out(prog(k, 0.5, 0.35)))

    def poster(self, ctx, s, k, u):
        """Mr Perfect B&W poster: halftone print, his cut-out lifted off the page."""
        ph = self.ph[s["key"]]
        ctx.set_source_rgb(*PAPER)
        ctx.paint()
        c = (ph.w / 2, ph.h * 0.47, cover_scale(ph.w, ph.h) * lerp(1.04, 1.1, u))
        paint_cam(ctx, ph.full, ph.w, ph.h, *c, alpha=0.95)
        # yellow ghost offset of his cut-out = misprint
        off = 18 * (1 - e_out(prog(k, 0, 0.6))) + 6
        ctx.save()
        ctx.push_group()
        paint_cam(ctx, ph.fg, ph.w, ph.h, *c, ox=off, oy=off * 0.6)
        ctx.set_operator(cairo.OPERATOR_IN)
        ctx.set_source_rgb(*YEL)
        ctx.paint()
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(0.85)
        ctx.restore()
        paint_cam(ctx, ph.fg, ph.w, ph.h, *c)

    def eyes(self, ctx, s, k, u):
        """Letterbox down to a strip across his eyes."""
        key = s["key"]
        ph = self.ph[key]
        fx, fy, fw = self.faces[key]
        z = lerp(1.9, 2.05, u)
        sc = cover_scale(ph.w, ph.h) * z
        cy = fy - fw * 0.1
        ctx.set_source_rgb(*JET)
        ctx.paint()
        hh = lerp(H, 520, e_io(prog(k, 0, 0.45)))
        ctx.save()
        ctx.rectangle(0, H / 2 - hh / 2 - 80, W, hh)
        ctx.clip()
        paint_cam(ctx, ph.full, ph.w, ph.h, fx, cy, sc, oy=-80)
        ctx.restore()
        a = e_out(prog(k, 0.35, 0.3))
        self.text(ctx, "THE STARE", W / 2, H / 2 + 330, 120, DISP, WHITE, a, track=lerp(30, 6, a))
        self.text(ctx, "DID ALL THE TALKING", W / 2, H / 2 + 400, 34, MONO, YEL, a, bold=True, track=4)

    def strip(self, ctx, s, k, u):
        """Widescreen strip of the clip on newsprint; marker circle on the feet."""
        ctx.set_source_rgb(*PAPER)
        ctx.paint()
        f, src = self.clip_frame(s, k)
        fh, fw = f.shape[:2]
        z = 1.25
        sc = W / fw * z
        sw, sh = W, fh * sc
        cx = interp(TRACK[s["clip"]], src) * fw
        cx = min(max(cx, fw / z / 2), fw - fw / z / 2)
        y0 = (H - sh) / 2 - 60
        img = cv2.resize(f[:, int(cx - fw / z / 2):int(cx + fw / z / 2)], (int(sw), int(sh)), interpolation=cv2.INTER_AREA)
        surf = base.to_surface(cv2.cvtColor(np.ascontiguousarray(img), cv2.COLOR_BGR2BGRA))
        ctx.set_source_surface(surf, 0, y0)
        ctx.paint()
        ctx.set_source_rgb(*JET)
        for xx in range(0, W, 46):  # film sprockets
            ctx.rectangle(xx + 10, y0 - 40, 24, 16)
            ctx.rectangle(xx + 10, y0 + sh + 24, 24, 16)
        ctx.fill()
        a = e_out(prog(k, 0.1, 0.3))
        self.text(ctx, "WATCH", W / 2, y0 - 150, 190, DISP, JET, a, track=lerp(20, 2, a))
        self.text(ctx, "THE FEET.", W / 2, y0 + sh + 260, 190, DISP, RED, e_out(prog(k, 0.35, 0.3)), track=2)
        self.text(ctx, f"SPEED 0.55×   SRC {src:05.2f}", W / 2, y0 + sh + 330, 26, MONO, JET, 0.7 * a, bold=True, track=3)
        self.marker_circle(ctx, W / 2, y0 + sh * 0.86, 330, 80, e_io(prog(k, 0.3, 0.5)), rgb=RED, wdt=9)

    def diptych(self, ctx, s, k, u):
        ctx.set_source_rgb(*JET)
        ctx.paint()
        gap = 12
        hw = (W - gap) / 2
        labels = ("THEN", "NOW")
        for j, key in enumerate(s["keys"]):
            ph = self.ph[key]
            e = e_out(prog(k, 0.1 * j, 0.45))
            x = j * (hw + gap)
            ctx.save()
            ctx.rectangle(x, 0, hw, H)
            ctx.clip()
            sc = max(hw / ph.w, H / ph.h) * (1.06 + 0.04 * u)
            fx, fy = (self.faces[key][0], self.faces[key][1]) if key in self.faces else (ph.w / 2, ph.h * 0.42)
            cx = min(max(fx, hw / 2 / sc), ph.w - hw / 2 / sc)
            cy = min(max(fy + 0.12 * H / sc, H / 2 / sc), ph.h - H / 2 / sc)
            ctx.translate(x + hw / 2, H / 2 + (1 - e) * (-H if j == 0 else H))
            ctx.scale(sc, sc)
            ctx.set_source_surface(ph.full, -cx, -cy)
            ctx.get_source().set_filter(cairo.FILTER_GOOD)
            ctx.paint()
            ctx.restore()
            a = e_out(prog(k, 0.35 + 0.1 * j, 0.25))
            bx = x + hw / 2
            ctx.set_source_rgba(*(YEL if j == 0 else WHITE), a)
            ctx.rectangle(bx - 120, 1300, 240, 92)
            ctx.fill()
            self.text(ctx, labels[j], bx, 1374, 74, DISP, JET, a, track=4)
        self.text(ctx, "WILD BOY", W / 4, 520, 80, DISP, WHITE, e_out(prog(k, 0.6, 0.3)))
        self.text(ctx, "GREW UP", 3 * W / 4, 520, 80, DISP, WHITE, e_out(prog(k, 0.8, 0.3)))

    def grid_bg(self, ctx, k, rgb_bg=YEL, rgb_line=JET):
        ctx.set_source_rgb(*rgb_bg)
        ctx.paint()
        ctx.set_source_rgba(*rgb_line, 0.85)
        ctx.set_line_width(3)
        n = 14
        for j in range(n + 1):    # verticals, warped
            x0 = W * j / n
            ctx.move_to(x0, 0)
            for yy in range(0, H + 1, 40):
                ctx.line_to(x0 + 26 * math.sin(yy / 260 + k * 2.4 + j * 0.3), yy)
            ctx.stroke()
        for j in range(int(n * H / W) + 1):
            y0 = W / n * j
            ctx.move_to(0, y0)
            for xx in range(0, W + 1, 40):
                ctx.line_to(xx, y0 + 22 * math.sin(xx / 220 - k * 2.0 + j * 0.25))
            ctx.stroke()

    def cutout(self, ctx, key, height, cx_off=0, alpha=1.0, y_bottom=H):
        ph = self.ph[key]
        fx, fy, fw = self.faces.get(key, (ph.w / 2, ph.h * 0.4, ph.w * 0.3))
        sc = height / (ph.h - (fy - fw * 1.3)) if key not in ("tank", "headwrap", "cord", "redpost", "yellow") else height / ph.h * 1.2
        sc = max(sc, 0.1)
        ctx.save()
        ctx.translate(W / 2 + cx_off - fx * sc, y_bottom - ph.h * sc)
        ctx.scale(sc, sc)
        ctx.set_source_surface(ph.fg, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(alpha)
        ctx.restore()

    def strobe(self, ctx, k):
        """Opener: warping yellow grid, giant STYLISH / STAR, his cut-outs strobing between the words."""
        self.grid_bg(ctx, k)
        top = self.fit(ctx, "STYLISH", DISP, 420, W - 60)
        a1 = e_out(prog(k, 0.0, 0.2))
        self.text(ctx, "STYLISH", W / 2, 520, top, DISP, JET, a1, track=lerp(30, 0, a1))
        step = (LEAD - 0.55) / len(STROBE)
        idx = min(int(max(k - 0.12, 0) / step), len(STROBE) - 1)
        if k >= 0.12:
            key = STROBE[idx]
            self.cutout(ctx, key, 1350 if idx < len(STROBE) - 1 else lerp(1350, 1500, e_out(prog(k, 0.12 + step * idx, 0.5))))
        a2 = e_out(prog(k, 0.25, 0.2))
        ctx.save()
        self.text(ctx, "STAR", W / 2, 1760, self.fit(ctx, "STAR", DISP, 520, W - 60), DISP, RED, a2, track=lerp(40, 0, a2))
        ctx.restore()
        self.text(ctx, "FORMA / FILE 0011 / ALLU ARJUN", W / 2, 140, 26, MONO, JET, 0.85 * a1, bold=True, track=3)
        self.text(ctx, f"{idx + 1:02d}/{len(STROBE):02d}", W - 70, 1850, 26, MONO, JET, 0.8, align="r", bold=True, track=3)

    def end(self, ctx, k):
        self.grid_bg(ctx, k * 0.5, rgb_bg=PAPER, rgb_line=(0.8, 0.77, 0.7))
        a = e_out(prog(k, 0.05, 0.3))
        self.cutout(ctx, "hoodie", lerp(1120, 1180, clamp(k / 3)), alpha=a, y_bottom=1500)
        ctx.set_source_rgb(*PAPER)
        ctx.rectangle(0, 1500, W, H - 1500)
        ctx.fill()
        sz = self.fit(ctx, "STYLISH STAR", DISP, 300, W - 80)
        self.text(ctx, "STYLISH STAR", W / 2, 1500 + sz * 0.78 + 14, sz, DISP, JET, e_out(prog(k, 0.25, 0.3)), track=lerp(30, 2, e_out(prog(k, 0.25, 0.8))))
        self.text(ctx, "ALLU ARJUN", W / 2, 330, 120, DISP, RED, e_out(prog(k, 0.0, 0.3)), track=lerp(30, 8, a))
        self.text(ctx, "A FORMA EDIT", W / 2, 1885, 30, MONO, JET, 0.8 * e_out(prog(k, 1.1, 0.4)), bold=True, track=8)
        # F. mark builds, red dot lands
        u1, u2, u3 = (e_out(prog(k, 1.0 + d, 0.35)) for d in (0.0, 0.1, 0.2))
        ms = 0.14
        ctx.save()
        ctx.translate(W / 2 - 352 * ms / 2, 1835)
        ctx.scale(ms, ms)
        ctx.translate(0, -463)
        ctx.set_source_rgb(*JET)
        if u1 > 0:
            ctx.rectangle(0, 463 - 463 * u1, 109, 463 * u1)
        if u2 > 0:
            ctx.rectangle(0, 0, 109 + 243 * u2, 93)
        if u3 > 0:
            ctx.rectangle(0, 182, 109 + 197 * u3, 93)
        ctx.fill()
        d = e_out(prog(k, 1.45, 0.3))
        if d > 0:
            ctx.set_source_rgb(*RED)
            ctx.arc(281, 414, 50 * d, 0, 2 * math.pi)
            ctx.fill()
        ctx.restore()

    # ------------------------------------------------------------ transitions + overlays
    def frame(self, ctx, t):
        i = self.shot_index(t)
        s = self.S[i]
        k = t - s["t"]
        TR = {"tear": 0.42, "slice": 0.32, "flash": 0.3, "cut": 0.0}[s["tr"]]
        if i > 0 and k < TR:
            u = k / TR
            if s["tr"] == "tear":
                self.draw_shot(ctx, i - 1, t)
                y = lerp(H + 60, -60, e_io(u))
                ctx.save()
                path = [(W * j / 63, y + 34 * self.tear[j] + 40 * math.sin(j * 0.7)) for j in range(64)]
                ctx.move_to(0, H + 10)
                for p_ in path:
                    ctx.line_to(*p_)
                ctx.line_to(W, H + 10)
                ctx.close_path()
                ctx.clip()
                self.draw_shot(ctx, i, t)
                ctx.restore()
                # paper edge
                ctx.set_source_rgba(*PAPER, 0.95)
                ctx.set_line_width(14)
                ctx.move_to(*path[0])
                for p_ in path[1:]:
                    ctx.line_to(*p_)
                ctx.stroke()
            elif s["tr"] == "slice":
                self.draw_shot(ctx, i - 1, t)
                n = 12
                bh = H / n
                for j in range(n):
                    p = e_out(clamp(u * 1.5 - j * 0.04))
                    off = (1 - p) * W * (1 if j % 2 else -1)
                    ctx.save()
                    ctx.rectangle(0, j * bh, W, bh + 1)
                    ctx.clip()
                    ctx.translate(off, 0)
                    self.draw_shot(ctx, i, t)
                    ctx.restore()
            else:   # flash
                self.draw_shot(ctx, i, t)
                ctx.set_source_rgba(1, 1, 1, 1 - e_out(u))
                ctx.paint()
        else:
            self.draw_shot(ctx, i, t)
        self.overlays(ctx, t, i, k)

    def overlays(self, ctx, t, i, k):
        s = self.S[i]
        if s["kind"] in ("strobe", "end"):
            return
        self.text(ctx, "FORMA / FILE 0011", 60, 140, 22, MONO, WHITE if s["kind"] not in ("plate", "strip") else JET, 0.7, align="l", bold=True, track=3)
        if s.get("era"):
            self.tape(ctx, k, *s["era"])
        if s.get("slam"):
            a = e_out(prog(k, 0.15, 0.12)) * (1 - prog(k, 1.3, 0.25))
            if a > 0:
                sc = lerp(1.6, 1.0, e_out(prog(k, 0.15, 0.18)))
                sz = self.fit(ctx, s["slam"], DISP, 330, W - 70)
                ctx.save()
                ctx.translate(W / 2, 1060)
                ctx.scale(sc, sc)
                self.text(ctx, s["slam"], 0, sz * 0.36, sz, DISP, RED, a, track=2)
                ctx.restore()
        if s.get("slams"):
            ctx.set_source_rgba(*JET, 0.4 * e_out(prog(k, 0.1, 0.3)))
            ctx.paint()
            self.slams(ctx, t)
        if s.get("beats"):
            self.beats(ctx, t)
        self.caption(ctx, t, s)

    def slams(self, ctx, t):
        """MAIN / JHUKEGA / NAHI slam in one word at a time, stacked."""
        words = ["MAIN", "JHUKEGA", "NAHI."]
        ts = self.slam_times()
        if len(ts) < 3:
            ts = [self.Ls[5] + 0.05 + 0.4 * j for j in range(3)]
        for j, (wd, t0) in enumerate(zip(words, ts)):
            k = t - t0 + 0.04
            if k < 0:
                continue
            a = e_out(prog(k, 0, 0.08))
            sc = lerp(1.8, 1.0, e_out(prog(k, 0, 0.16)))
            sz = self.fit(ctx, wd, DISP, 300, W - 90)
            y = 620 + j * 330
            ctx.save()
            ctx.translate(W / 2, y)
            ctx.scale(sc, sc)
            ctx.set_source_rgba(*JET, 0.5 * a)
            self.text(ctx, wd, 8, 10, sz, DISP, JET, 0.5 * a, track=2)
            self.text(ctx, wd, 0, 0, sz, DISP, RED if j != 1 else WHITE, a, track=2)
            ctx.restore()

    def beats(self, ctx, t):
        """'Every single step lands on the beat' — a row of dots that fill on each word."""
        i0 = None
        for n, w_ in enumerate(self.ws):
            if w_["w"].lower().startswith("every") and abs(w_["s"] - self.S[self.shot_index(t)]["t"]) < 0.6:
                i0 = n
        if i0 is None:
            return
        seq = self.ws[i0:i0 + 7]
        n = len(seq)
        gap = 110
        x0 = W / 2 - gap * (n - 1) / 2
        for j, w_ in enumerate(seq):
            on = t >= w_["s"]
            pop = e_out(prog(t, w_["s"], 0.12))
            r = 22 + (14 * (1 - prog(t, w_["s"] + 0.12, 0.2)) if on else 0)
            ctx.arc(x0 + j * gap, 1380, r, 0, 2 * math.pi)
            ctx.set_source_rgba(*(YEL if on else WHITE), 1.0 if on else 0.4)
            ctx.fill() if on else (ctx.set_line_width(4), ctx.stroke())
            if pop > 0 and pop < 1:
                ctx.arc(x0 + j * gap, 1380, 22 + 50 * pop, 0, 2 * math.pi)
                ctx.set_source_rgba(*YEL, 1 - pop)
                ctx.set_line_width(5)
                ctx.stroke()

    def caption(self, ctx, t, s):
        cur = None
        for c in self.chunks:
            if c[0]["s"] - 0.05 <= t < c[-1]["n"]:
                cur = c
        if s["kind"] in ("plate", "strip"):
            return
        if not cur or s.get("slams") and any(w_["w"].lower().strip(".,") in ("main", "jhukayga", "nahi") for w_ in cur):
            return
        y = 1600 if s["kind"] != "strip" else 1745
        ctx.select_font_face(DISP)
        size = 92
        ctx.set_font_size(size)
        words = [w_["w"].upper() for w_ in cur]
        sp = ctx.text_extents(" ").x_advance + 6
        ws = [ctx.text_extents(x).x_advance for x in words]
        tot = sum(ws) + sp * (len(cur) - 1)
        if tot > W - 100:
            size *= (W - 100) / tot
            ctx.set_font_size(size)
            sp = ctx.text_extents(" ").x_advance + 6
            ws = [ctx.text_extents(x).x_advance for x in words]
            tot = sum(ws) + sp * (len(cur) - 1)
        x = W / 2 - tot / 2
        fade = clamp((t - cur[0]["s"] + 0.05) / 0.08) * (1 - clamp((t - cur[-1]["n"] + 0.08) / 0.08))
        for w_, wd, txt in zip(cur, ws, words):
            on = t >= w_["s"]
            if not on:
                x += wd + sp
                continue
            act = w_["s"] <= t < w_["e"] + 0.08
            pop = e_out(prog(t, w_["s"], 0.14))
            sc = lerp(1.25, 1.0, pop)
            ctx.save()
            ctx.translate(x + wd / 2, y)
            ctx.scale(sc, sc)
            ctx.move_to(-wd / 2, 0)
            ctx.text_path(txt)
            ctx.set_source_rgba(*JET, 0.9 * fade)
            ctx.set_line_width(10)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke_preserve()
            ctx.set_source_rgba(*(YEL if act else WHITE), fade)
            ctx.fill()
            ctx.restore()
            x += wd + sp

    # ------------------------------------------------------------ post
    def post(self, surf, t):
        buf = np.ndarray((H, W, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
        img = np.ascontiguousarray(buf[..., :3])
        st = self.S[self.shot_index(t)]
        b, g, r = cv2.split(img)
        img = cv2.merge([cv2.LUT(b, self.lut[0]), cv2.LUT(g, self.lut[1]), cv2.LUT(r, self.lut[2])])
        if st.get("mono"):
            gr = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            img = cv2.merge([gr, gr, gr])
        # punch + misregistration on hits
        hk = min([t - h for h in self.hits if 0 <= t - h < 0.2], default=None)
        if hk is not None:
            amt = 1 - hk / 0.2
            z = 1 + 0.035 * amt
            M = np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H / 2]])
            img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            sh = int(9 * amt)
            if sh:
                img[..., 2] = np.roll(img[..., 2], sh, axis=1)
                img[..., 0] = np.roll(img[..., 0], -sh, axis=1)
        if st.get("slams"):   # shake on each slam
            for t0 in self.slam_times():
                kk = t - t0
                if 0 <= kk < 0.25:
                    a = (1 - kk / 0.25) * 14
                    M = np.float32([[1, 0, a * math.sin(kk * 90)], [0, 1, a * math.cos(kk * 70)]])
                    img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        f = img.astype(np.float32)
        gn = cv2.resize(self.grain[int(t * FPS) % len(self.grain)], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        f = f * self.vig + gn * 5.5 + self.fiber * 3.0
        buf[..., :3] = np.clip(f, 0, 255).astype(np.uint8)
        surf.mark_dirty()

    def compose(self, t):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(s)
        ctx.set_source_rgb(*JET)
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
    out = R / "allu_edit.mp4"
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
