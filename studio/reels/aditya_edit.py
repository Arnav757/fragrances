"""FORMA edit: "The Charisma of Aditya Roy Kapur" — narrated, no music (the song goes on in Instagram).

    python studio/reels/aditya_edit.py studio/work/ark               # → render/aditya_edit.mp4
    python studio/reels/aditya_edit.py studio/work/ark --stills 1 5 ...

A deliberately different look from the other FORMA reels ("noir velvet"):
  palette  ink #0B0A0C, bone #EEE6D8, champagne #C9A46A, oxblood #6E0F1A — no orange, no cream pills
  type     Bodoni Moda (display), Italiana (spaced caps), Cormorant Garamond italic (captions), Manrope (meta)
  layout   full-bleed pushes, magazine "plates" with hairline frames and chapter numbers, diptychs,
           a giant Bodoni word set behind his cut-out, the gym clip with letterbox
  moves    contact-sheet opener with a grease-pencil circle, venetian-blind / feathered-wipe / dissolve transitions,
           tracking-in letterforms, hairlines that draw themselves, gentle gate weave
  post     crushed warm grade, red halation in highlights, fine grain, vignette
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
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import sid_face as base  # noqa: E402
from render import find_word  # noqa: E402
from sid_face import FPS, H, W, Photo, clamp, cover_scale, e_in, e_io, e_out, lerp, paint_cam, prog  # noqa: E402

INK = (0x0B / 255, 0x0A / 255, 0x0C / 255)
BONE = (0xEE / 255, 0xE6 / 255, 0xD8 / 255)
CHAMP = (0xC9 / 255, 0xA4 / 255, 0x6A / 255)
OX = (0x6E / 255, 0x0F / 255, 0x1A / 255)
DIDONE = "Bodoni Moda"
SPACED = "Italiana"
ITAL = "Cormorant Garamond"
META = "Manrope"
LEAD = 2.7
SHEET = ["plaid", "bike", "duo", "maroon", "closeup", "trip", "sequin", "chin", "elle"]   # the circled frame is "elle"
GIANT = {"drifts": "DRIFTS", "undone.": "UNDONE", "gaze.": "GAZE", "heartbreak.": "HEARTBREAK", "discipline.": "DISCIPLINE",
         "unforgettable.": "UNFORGETTABLE", "charisma.": "CHARISMA"}


class Clip:
    def __init__(self, path):
        self.cap = cv2.VideoCapture(str(path))
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.last, self.f = -1, None

    def get(self, i):
        i = int(min(max(i, 0), self.n - 1))
        if i != self.last:
            if i != self.last + 1:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, f = self.cap.read()
            if ok:
                self.f, self.last = f, i
        return self.f


class Edit:
    def __init__(self, work: Path):
        import mediapipe as mp

        seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        self.ph = {p.stem: Photo(p, seg) for p in sorted((work / "img").glob("*.png"))}
        self.faces = json.loads((work / "faces.json").read_text())
        self.clip = Clip(work / "clips" / "gym.mp4")
        self.words = json.loads((work / "voice" / "words.json").read_text())
        self.lines = json.loads((work / "voice" / "lines.json").read_text())
        self.Ls = [ln["start"] + LEAD for ln in self.lines]
        self.Le = [ln["end"] + LEAD for ln in self.lines]
        self.work = work
        self.S = self.build_shots()
        self.T = self.S[-1]["t"] + self.S[-1]["d"]
        self.build_chunks()
        rng = np.random.default_rng(5)
        self.grain = [cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 0.6) for _ in range(8)]
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        self.vig = (1 - np.clip(r - 0.5, 0, 1) ** 1.4 * 0.85)[..., None].astype(np.float32)
        x = np.arange(256) / 255.0
        s = np.clip((x - 0.04) / 0.96, 0, 1)                       # crush blacks a touch
        s = np.clip(s + 0.16 * (s - 0.5) * (1 - np.abs(2 * s - 1)), 0, 1)
        sh = np.clip(1 - x / 0.45, 0, 1) ** 1.3
        hi = np.clip((x - 0.55) / 0.45, 0, 1) ** 1.3
        self.lut = [np.clip(255 * (s - 0.01 * sh - 0.05 * hi), 0, 255).astype(np.uint8),    # B
                    np.clip(255 * (s - 0.005 * sh + 0.0 * hi), 0, 255).astype(np.uint8),    # G
                    np.clip(255 * (s + 0.012 * sh + 0.035 * hi), 0, 255).astype(np.uint8)]  # R: warm highs

    # ------------------------------------------------------------ timing
    def w(self, tok, line, default):
        try:
            return find_word(self.words, tok, 1, self.Ls[line] - LEAD - 0.05) + LEAD
        except KeyError:
            return default

    def build_shots(self):
        Ls, Le = self.Ls, self.Le
        S = []

        def add(t, kind, tr="cut", **o):
            S.append(dict(t=t, kind=kind, tr=tr, **o))

        add(0.0, "sheet")
        add(LEAD - 0.05, "full", "cut", key="elle", z=(1.18, 1.05))
        add(self.w("Aditya", 0, Ls[0] + 1.6) - 0.08, "full", "blinds", key="stair", z=(1.0, 1.08), lower="ADITYA ROY KAPUR")
        add(Ls[1] - 0.05, "plate", "wipe", key="plaid", ch="N° 01", title="THE UNDONE")
        add(self.w("beard", 1, Ls[1] + 2.0) - 0.08, "full", "dissolve", key="closeup", z=(1.05, 1.16))
        add(self.w("Nothing", 1, Le[1] - 1.5) - 0.08, "full", "blinds", key="backpack", z=(1.02, 1.1))
        add(Ls[2] - 0.05, "full", "wipe", key="red_tilt", z=(1.06, 1.14), ch="N° 02", title="THE GAZE", lb=True)
        add(self.w("Slow", 2, Ls[2] + 1.6) - 0.08, "full", "dissolve", key="chin", z=(1.12, 1.22), lb=True)
        add(Ls[3] - 0.05, "plate", "blinds", key="sepia_col", ch="N° 03", title="THE HEARTBREAK")
        add(self.w("heartbreak", 3, Ls[3] + 2.0) - 0.1, "full", "dissolve", key="duo", z=(1.0, 1.06))
        add(self.w("Off", 3, Le[3] - 2.4) - 0.08, "diptych", "wipe", keys=("trip", "bike_bw"))
        add(self.w("bike", 3, Le[3] - 1.0) - 0.08, "full", "cut", key="bike", z=(1.04, 1.12))
        add(Ls[4] - 0.05, "clip", "blinds", src=0.0, ch="N° 04", title="THE DISCIPLINE", lb=True)
        add(self.w("Just", 4, Le[4] - 1.0) - 0.08, "plate", "dissolve", key="mirror")
        add(Ls[5] - 0.05, "full", "wipe", key="maroon", z=(1.02, 1.1), ch="N° 05", title="THE EVENING")
        add(self.w("velvet", 5, Ls[5] + 2.4) - 0.08, "full", "dissolve", key="sequin", z=(1.0, 1.08))
        add(self.w("sparkle", 5, Ls[5] + 3.4) - 0.08, "full", "cut", key="profile", z=(1.0, 1.07))
        add(self.w("Always", 5, Le[5] - 1.2) - 0.08, "full", "blinds", key="elle", z=(1.0, 1.06))
        add(Ls[6] - 0.05, "full", "dissolve", key="closeup", z=(1.2, 1.32), lb=True)
        add(Le[6] + 0.6, "end", "dissolve")
        for i, s in enumerate(S):
            s["d"] = (S[i + 1]["t"] - s["t"]) if i + 1 < len(S) else 3.4
        return S

    def build_chunks(self):
        ws = [{"w": x["word"].strip(), "s": x["start"] + LEAD, "e": x["end"] + LEAD} for x in self.words]
        chunks, cur = [], []
        for i, w_ in enumerate(ws):
            cur.append(w_)
            nxt = ws[i + 1] if i + 1 < len(ws) else None
            if w_["w"].endswith((".", ",", "?", "!")) or len(cur) >= 4 or nxt is None or nxt["s"] - w_["e"] > 0.35:
                end = nxt["s"] if nxt and nxt["s"] - w_["e"] < 0.35 else w_["e"] + 0.4
                for c in cur:
                    c["n"] = end
                chunks.append(cur)
                cur = []
        self.chunks = chunks
        self.giants = [(w_["s"], GIANT[w_["w"].lower()]) for c in chunks for w_ in c if w_["w"].lower() in GIANT]

    def shot_index(self, t):
        i = 0
        for j, s in enumerate(self.S):
            if t >= s["t"]:
                i = j
        return i

    # ------------------------------------------------------------ type
    def type(self, ctx, s, x, y, size, font, rgb=BONE, a=1.0, track=0.0, align="c", italic=False):
        ctx.select_font_face(font, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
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

    def hairline(self, ctx, x0, y0, x1, y1, p, rgb=CHAMP, a=1.0, wdt=1.6):
        if p <= 0:
            return
        ctx.set_source_rgba(*rgb, a)
        ctx.set_line_width(wdt)
        ctx.move_to(x0, y0)
        ctx.line_to(lerp(x0, x1, p), lerp(y0, y1, p))
        ctx.stroke()

    def chapter(self, ctx, k, ch, title):
        """Top-left chapter mark: hairline draws, number and title track in, then settle."""
        a = e_out(prog(k, 0.05, 0.5))
        self.hairline(ctx, 80, 300, 80 + 160, 300, e_out(prog(k, 0, 0.6)))
        self.type(ctx, ch, 80, 280, 30, SPACED, CHAMP, a, track=lerp(14, 4, a), align="l")
        self.type(ctx, title, 80, 352, 34, SPACED, BONE, a, track=lerp(22, 9, a), align="l")

    # ------------------------------------------------------------ shots
    def cam(self, key, z):
        ph = self.ph[key]
        s = cover_scale(ph.w, ph.h) * z
        fx, fy = (self.faces[key][0], self.faces[key][1]) if key in self.faces else (ph.w / 2, ph.h * 0.42)
        cy = fy + 0.06 * H / s
        cx = min(max(fx, W / 2 / s), ph.w - W / 2 / s)
        cy = min(max(cy, H / 2 / s), ph.h - H / 2 / s)
        return cx, cy, s

    def draw_shot(self, ctx, i, t, behind=None):
        s = self.S[i]
        k = t - s["t"]
        u = clamp(k / max(s["d"], 0.1))
        kind = s["kind"]
        if kind == "full":
            key = s["key"]
            z = lerp(*s["z"], e_io(u) * 0.5 + u * 0.5)
            c = self.cam(key, z)
            ph = self.ph[key]
            paint_cam(ctx, ph.full, ph.w, ph.h, *c)
            if behind:   # giant word sits behind him
                behind(ctx)
                paint_cam(ctx, ph.fg, ph.w, ph.h, *c)
                return True
        elif kind == "plate":
            self.plate(ctx, s["key"], k, u)
        elif kind == "diptych":
            self.diptych(ctx, s["keys"], k, u)
        elif kind == "clip":
            f = self.clip.get((s["src"] + k * 0.85) * 30)
            surf = base.to_surface(cv2.cvtColor(f, cv2.COLOR_BGR2BGRA))
            z = 1.0 + 0.06 * u
            ctx.save()
            ctx.translate(W / 2, H * 0.4)
            ctx.scale(z, z)
            ctx.translate(-W / 2, -H * 0.4)
            ctx.set_source_surface(surf, 0, 0)
            ctx.paint()
            ctx.restore()
            base._KEEP.clear()
        elif kind == "sheet":
            self.sheet(ctx, k)
        elif kind == "end":
            self.end(ctx, k)
        return False

    def plate(self, ctx, key, k, u):
        """Magazine plate: ink page, photo inset with a champagne hairline frame drawn around it, folio at the foot."""
        ctx.set_source_rgb(*INK)
        ctx.paint()
        ph = self.ph[key]
        paint_cam(ctx, ph.bg, ph.w, ph.h, ph.w / 2, ph.h / 2, cover_scale(ph.w, ph.h) * 1.2, alpha=0.28)
        mw, mh = W - 220, H * 0.62
        sc = min(mw / ph.w, mh / ph.h) * (1 + 0.03 * u)
        w, h = ph.w * sc, ph.h * sc
        x, y = (W - w) / 2, 430 + (mh - h) / 2 + (1 - e_out(prog(k, 0, 0.6))) * 60
        ctx.save()
        ctx.rectangle(x, y, w, h)
        ctx.clip()
        ctx.translate(x, y)
        ctx.scale(sc, sc)
        ctx.set_source_surface(ph.full, 0, 0)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(e_out(prog(k, 0, 0.4)))
        ctx.restore()
        p = e_io(prog(k, 0.1, 0.9))
        g = 22
        per = [(x - g, y - g, x + w + g, y - g), (x + w + g, y - g, x + w + g, y + h + g),
               (x + w + g, y + h + g, x - g, y + h + g), (x - g, y + h + g, x - g, y - g)]
        for j, (a0, b0, a1, b1) in enumerate(per):
            self.hairline(ctx, a0, b0, a1, b1, clamp(p * 4 - j), wdt=1.4)
        self.type(ctx, f"{int(18 + k * 0):02d}", W - 110, y + h + 90, 22, META, BONE, 0.55 * p, track=4, align="r")

    def diptych(self, ctx, keys, k, u):
        ctx.set_source_rgb(*INK)
        ctx.paint()
        gap = 14
        hw = (W - gap) / 2
        for j, key in enumerate(keys):
            ph = self.ph[key]
            e = e_out(prog(k, 0.12 * j, 0.6))
            x = j * (hw + gap)
            ctx.save()
            ctx.rectangle(x, 0, hw, H)
            ctx.clip()
            sc = max(hw / ph.w, H / ph.h) * (1.04 + 0.04 * u)
            fx, fy = (self.faces[key][0], self.faces[key][1]) if key in self.faces else (ph.w / 2, ph.h * 0.42)
            cx = min(max(fx, hw / 2 / sc), ph.w - hw / 2 / sc)
            cy = min(max(fy, H / 2 / sc), ph.h - H / 2 / sc)
            ctx.translate(x + hw / 2, H / 2 + (1 - e) * (-140 if j == 0 else 140))
            ctx.scale(sc, sc)
            ctx.set_source_surface(ph.full, -cx, -cy)
            ctx.get_source().set_filter(cairo.FILTER_GOOD)
            ctx.paint_with_alpha(e)
            ctx.restore()
        self.hairline(ctx, W / 2, 0, W / 2, H, e_out(prog(k, 0.2, 0.6)), a=0.8, wdt=2)

    def sheet(self, ctx, k):
        """Contact sheet: nine frames appear, a grease-pencil circle marks one, and the camera dives into it."""
        ctx.set_source_rgb(*INK)
        ctx.paint()
        cols, rows = 3, 3
        mx, my, gap = 70, 400, 18
        cw = (W - 2 * mx - gap * (cols - 1)) / cols
        chh = cw * 1.28
        pick = SHEET.index("elle")
        dive = e_in(prog(k, 1.95, 0.7))
        tx = mx + (pick % cols) * (cw + gap) + cw / 2
        ty = my + (pick // cols) * (chh + gap) + chh / 2
        zoom = lerp(1.0, max(W / cw, H / chh) * 1.05, dive)
        ctx.save()
        ctx.translate(lerp(W / 2, W / 2, dive), lerp(H / 2, H / 2, dive))
        ctx.scale(zoom, zoom)
        ctx.translate(-lerp(W / 2, tx, dive), -lerp(H / 2, ty, dive))
        self.type(ctx, "CONTACT SHEET · ROLL 07", mx, my - 60, 24, META, BONE, 0.6 * e_out(prog(k, 0.1, 0.4)), track=5, align="l")
        for i, key in enumerate(SHEET):
            ph = self.ph[key]
            x = mx + (i % cols) * (cw + gap)
            y = my + (i // cols) * (chh + gap)
            a = e_out(prog(k, 0.12 + 0.09 * i, 0.25))
            if a <= 0:
                continue
            ctx.save()
            ctx.rectangle(x, y, cw, chh)
            ctx.clip()
            sc = max(cw / ph.w, chh / ph.h)
            fx, fy = (self.faces[key][0], self.faces[key][1]) if key in self.faces else (ph.w / 2, ph.h * 0.42)
            cx = min(max(fx, cw / 2 / sc), ph.w - cw / 2 / sc)
            cy = min(max(fy, chh / 2 / sc), ph.h - chh / 2 / sc)
            ctx.translate(x + cw / 2, y + chh / 2)
            ctx.scale(sc, sc)
            ctx.set_source_surface(ph.grey if i != pick or k < 1.5 else ph.full, -cx, -cy)
            ctx.paint_with_alpha(a * (0.55 if (k > 1.4 and i != pick) else 1.0))
            ctx.restore()
            self.type(ctx, f"{i + 12:02d}A", x + 4, y + chh + 14, 14, META, BONE, 0.5 * a, track=2, align="l")
        # grease-pencil circle around the pick
        p = e_io(prog(k, 1.45, 0.45))
        if p > 0:
            ctx.save()
            ctx.translate(tx, ty)
            ctx.scale(cw * 0.62, chh * 0.6)
            ctx.arc(0, 0, 1, -2.2, -2.2 + 2 * math.pi * 1.06 * p)
            ctx.restore()
            ctx.set_source_rgba(*OX, 0.95)
            ctx.set_line_width(9)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.stroke()
        ctx.restore()
        # the title tracks in over the dive
        a = e_out(prog(k, 0.3, 0.8)) * (1 - prog(k, 2.2, 0.3))
        if a > 0:
            self.type(ctx, "the", W / 2, 1640, 54, ITAL, BONE, a, italic=True)
            self.type(ctx, "CHARISMA", W / 2, 1760, 110, DIDONE, BONE, a, track=lerp(40, 6, e_out(prog(k, 0.3, 1.2))))

    def end(self, ctx, k):
        ctx.set_source_rgb(*INK)
        ctx.paint()
        a = e_out(prog(k, 0.1, 0.8))
        self.type(ctx, "CHARISMA", W / 2, 900, 140, DIDONE, BONE, a, track=lerp(46, 8, e_out(prog(k, 0.1, 1.4))))
        self.hairline(ctx, W / 2 - 140, 960, W / 2 + 140, 960, e_io(prog(k, 0.5, 0.7)))
        self.type(ctx, "Aditya Roy Kapur", W / 2, 1040, 56, ITAL, CHAMP, e_out(prog(k, 0.7, 0.6)), italic=True)
        self.type(ctx, "A  FORMA  EDIT", W / 2, 1600, 26, SPACED, BONE, 0.7 * e_out(prog(k, 1.2, 0.6)), track=10)
        # the F. mark in champagne + oxblood dot
        u1, u2, u3 = (e_out(prog(k, 1.4 + d, 0.35)) for d in (0.0, 0.1, 0.2))
        ms = 0.2
        ctx.save()
        ctx.translate(W / 2 - 352 * ms / 2, 1380)
        ctx.scale(ms, ms)
        ctx.set_source_rgb(*CHAMP)
        if u1 > 0:
            ctx.rectangle(0, 463 - 463 * u1, 109, 463 * u1)
        if u2 > 0:
            ctx.rectangle(0, 0, 109 + 243 * u2, 93)
        if u3 > 0:
            ctx.rectangle(0, 182, 109 + 197 * u3, 93)
        ctx.fill()
        d = e_out(prog(k, 1.8, 0.3))
        if d > 0:
            ctx.set_source_rgb(*OX)
            ctx.arc(281, 414, 50 * d, 0, 2 * math.pi)
            ctx.fill()
        ctx.restore()

    # ------------------------------------------------------------ transitions
    def frame(self, ctx, t):
        i = self.shot_index(t)
        s = self.S[i]
        k = t - s["t"]
        TR = {"blinds": 0.55, "wipe": 0.5, "dissolve": 0.45, "cut": 0.0}[s["tr"]]
        behind = self.behind_fn(t, s)
        if i > 0 and k < TR:
            u = k / TR
            self.draw_shot(ctx, i - 1, t)
            ctx.save()
            if s["tr"] == "blinds":
                n = 9
                bh = H / n
                for j in range(n):
                    p = e_io(clamp(u * 1.6 - j * 0.07))
                    ctx.rectangle(0, j * bh + bh / 2 * (1 - p), W, bh * p)
                ctx.clip()
                self.draw_shot(ctx, i, t, behind)
            elif s["tr"] == "wipe":
                x = lerp(W + 80, -80, e_io(u))
                ctx.rectangle(x, 0, W - x + 80, H)
                ctx.clip()
                self.draw_shot(ctx, i, t, behind)
                ctx.restore()
                ctx.save()
                self.hairline(ctx, x, 0, x, H, 1.0, CHAMP, 0.9, 2.5)
            else:
                ctx.push_group()
                self.draw_shot(ctx, i, t, behind)
                ctx.pop_group_to_source()
                ctx.paint_with_alpha(e_io(u))
            ctx.restore()
        else:
            self.draw_shot(ctx, i, t, behind)
        self.overlays(ctx, t, i, k)

    def behind_fn(self, t, s):
        """A giant Bodoni word, set behind him on full-bleed shots while its spoken word is live."""
        cur = None
        for ts, word in self.giants:
            if ts - 0.05 <= t < ts + 1.6:
                cur = (ts, word)
        if not cur or s["kind"] != "full":
            return None
        ts, word = cur

        def draw(ctx):
            k = t - ts + 0.05
            a = e_out(prog(k, 0, 0.35)) * (1 - prog(k, 1.25, 0.35))
            ctx.select_font_face(DIDONE)
            size = 300
            ctx.set_font_size(size)
            tw = ctx.text_extents(word).x_advance
            if tw > W - 60:
                size *= (W - 60) / tw
            track = lerp(30, 0, e_out(prog(k, 0, 0.9)))
            self.type(ctx, word, W / 2, 760, size, DIDONE, BONE, 0.92 * a, track=track)
        return draw

    def overlays(self, ctx, t, i, k):
        s = self.S[i]
        if s["kind"] in ("sheet", "end"):
            return
        # masthead meta, top right
        self.type(ctx, "ARK — CHARISMA", W - 80, 150, 20, META, BONE, 0.55, track=6, align="r")
        if s.get("ch"):
            self.chapter(ctx, k, s["ch"], s["title"])
        if s.get("lower"):
            a = e_out(prog(k, 0.3, 0.6)) * (1 - prog(k, s["d"] - 0.3, 0.3))
            self.hairline(ctx, W / 2 - 110, 1330, W / 2 + 110, 1330, e_out(prog(k, 0.3, 0.6)), a=a)
            self.type(ctx, s["lower"], W / 2, 1300, 40, SPACED, BONE, a, track=lerp(26, 12, a))
        self.caption(ctx, t)

    def caption(self, ctx, t):
        cur = None
        for c in self.chunks:
            if c[0]["s"] - 0.05 <= t < c[-1]["n"]:
                cur = c
        if not cur:
            return
        g = cairo.LinearGradient(0, 1430, 0, 1820)
        g.add_color_stop_rgba(0, *INK, 0)
        g.add_color_stop_rgba(0.55, *INK, 0.5)
        g.add_color_stop_rgba(1, *INK, 0)
        ctx.set_source(g)
        ctx.rectangle(0, 1430, W, 390)
        ctx.fill()
        ctx.select_font_face(ITAL, cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(72)
        sp = ctx.text_extents(" ").x_advance + 2
        ws = [ctx.text_extents(w_["w"]).x_advance for w_ in cur]
        x = W / 2 - (sum(ws) + sp * (len(cur) - 1)) / 2
        y = 1660
        fade = clamp((t - cur[0]["s"] + 0.05) / 0.15) * (1 - clamp((t - cur[-1]["n"] + 0.15) / 0.15))
        for w_, wd in zip(cur, ws):
            on = t >= w_["s"]
            act = w_["s"] <= t < w_["e"] + 0.1
            a = fade * (1.0 if on else 0.28)
            ctx.move_to(x, y - (6 * e_out(prog(t, w_["s"], 0.2)) if on else 0))
            ctx.set_source_rgba(*(CHAMP if act else BONE), a)
            ctx.show_text(w_["w"])
            x += wd + sp

    # ------------------------------------------------------------ post
    def post(self, s, t):
        buf = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        img = np.ascontiguousarray(buf[..., :3])
        st = self.S[self.shot_index(t)]
        if st["kind"] != "end":
            b, g, r = cv2.split(img)
            img = cv2.merge([cv2.LUT(b, self.lut[0]), cv2.LUT(g, self.lut[1]), cv2.LUT(r, self.lut[2])])
            # gate weave
            dx, dy = 0.8 * math.sin(t * 7.3) + 0.4 * math.sin(t * 13.1), 0.9 * math.cos(t * 5.9)
            M = np.float32([[1.004, 0, -2.2 + dx], [0, 1.004, -3.8 + dy]])
            img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
        f = img.astype(np.float32)
        # red halation around highlights
        small = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        lum = small.mean(axis=2, keepdims=True)
        hal = cv2.GaussianBlur(np.clip(lum - 175, 0, None), (0, 0), 7)
        hal = cv2.resize(hal, (W, H))[..., None]
        f = f + hal * np.array([0.05, 0.18, 0.65], np.float32)
        g = cv2.resize(self.grain[int(t * FPS) % len(self.grain)], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        f = f * self.vig + g * 6.5
        if st.get("lb"):
            k = t - st["t"]
            lb = e_out(prog(k, 0, 0.4)) * (1 - e_in(prog(k, st["d"] - 0.25, 0.25)))
            bh = int(150 * lb)
            if bh:
                f[:bh] = 0
                f[H - bh:] = 0
        buf[..., :3] = np.clip(f, 0, 255).astype(np.uint8)
        s.mark_dirty()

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
                          "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-tune", "film", "-pix_fmt", "yuv420p", "-an", str(vid)],
                         stdin=subprocess.PIPE)
    for i in range(int(round(ed.T * FPS))):
        p.stdin.write(bytes(ed.compose(i / FPS).get_data()))
    p.stdin.close()
    assert p.wait() == 0
    out = R / "aditya_edit.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(a.work / "voice" / "narration.wav"),
                    "-filter_complex", f"[1:a]adelay={int(LEAD * 1000)}|{int(LEAD * 1000)},highpass=f=75,equalizer=f=3200:t=q:w=1.1:g=2.5,"
                    "deesser=i=0.35,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,apad,"
                    "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,aformat=channel_layouts=stereo[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True)
    print("done:", out)


if __name__ == "__main__":
    main()
