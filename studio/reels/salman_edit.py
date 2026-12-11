"""FORMA edit: Salman Khan — a music-video style fan edit (no voiceover). The song goes on in Instagram.

    python studio/reels/salman_edit.py studio/work/salman_edit            # → render/salman_edit.mp4 (silent track)
    python studio/reels/salman_edit.py studio/work/salman_edit --stills 0.5 3 ...

Inputs: <work>/img/*.png (crops of the supplied photos and collages, denoised + EDSR x3) and faces.json.
Look: speed-ramped pushes on his face, flash-cut montage, zoom-blur transitions, bloom, chromatic fringing, heavy grain,
animated letterbox, a warm film grade, Playfair italic + spaced sans type, text tucked behind him, his own tweets
popping in, and a quiet FORMA sign-off at the end. No FORMA template parts (panels, pills, captions).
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
import soundfile as sf  # noqa: E402
from render import find_word  # noqa: E402
from sid_face import FPS, H, W, Photo, clamp, cover_scale, e_back, e_in, e_io, e_out, lerp, paint_cam, prog  # noqa: E402

SERIF = "Playfair Display"
SANS = "Inter Tight"
HEAVY = "Inter Tight Heavy"
MONO = "IBM Plex Mono"
ORANGE = (1.0, 0x4F / 255, 0x2A / 255)
CREAM = (1.0, 0.95, 0.86)
BW = {"hands": False, "duality": False}  # photos to keep in their own colour (others graded)
LEAD = 1.9
STACK = ["bw_eyes", "rayban", "c_maroon", "sepia", "bw_tee", "ash", "c_red", "gym", "duality", "sanju_paisley", "c_cheek", "prem", "hands"]
STEP = 0.12
MONTAGE = ["bw_eyes", "c_maroon", "bw_tee", "c_denim", "c_red", "bw_varsity", "c_vest", "bw_call"]


class Edit:
    def __init__(self, work: Path):
        import mediapipe as mp

        seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        self.ph = {p.stem: Photo(p, seg) for p in sorted((work / "img").glob("*.png")) if not p.stem.startswith("t_")}
        self.tw = {}
        for p in sorted((work / "img").glob("t_*.png")):
            im = cv2.imread(str(p))
            self.tw[p.stem] = base.to_surface(cv2.cvtColor(im, cv2.COLOR_BGR2BGRA))
            self.tw[p.stem + "_wh"] = im.shape[1::-1]
        self.faces = json.loads((work / "faces.json").read_text())
        self.words = json.loads((work / "voice" / "words.json").read_text())
        self.lines = json.loads((work / "voice" / "lines.json").read_text())
        self.narr = sf.info(str(work / "voice" / "narration.wav")).duration
        self.work = work
        self.Ls = [ln["start"] + LEAD for ln in self.lines]
        self.Le = [ln["end"] + LEAD for ln in self.lines]
        self.S = self.build_shots()
        self.build_chunks()
        self.T = self.S[-1][1] + self.S[-1][2]
        self.cuts = [s[1] for s in self.S[1:]]
        rng = np.random.default_rng(3)
        self.grain = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(8)]
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        self.vig = (1 - np.clip(r - 0.55, 0, 1) ** 1.5 * 0.75)[..., None].astype(np.float32)
        x = np.arange(256) / 255.0
        s = np.clip(x + 0.18 * (x - 0.5) * (1 - np.abs(2 * x - 1)), 0, 1)
        sh = np.clip(1 - x / 0.5, 0, 1) ** 1.4
        hi = np.clip((x - 0.5) / 0.5, 0, 1) ** 1.4
        self.lut = [np.clip(255 * (s + 0.03 * sh - 0.04 * hi), 0, 255).astype(np.uint8),   # B: teal shadows, warm highs
                    np.clip(255 * (s + 0.01 * sh + 0.005 * hi), 0, 255).astype(np.uint8),
                    np.clip(255 * (s - 0.02 * sh + 0.05 * hi), 0, 255).astype(np.uint8)]

    def w(self, tok, line, default):
        try:
            return find_word(self.words, tok, 1, self.Ls[line] - LEAD - 0.05) + LEAD
        except KeyError:
            return default

    def build_shots(self):
        Ls, Le = self.Ls, self.Le
        self.t_stack_end = len(STACK) * STEP + 0.32
        S = [(tuple(STACK), 0.0, None, "stack", {}),
             ("hands", self.t_stack_end, None, "push", dict(z=(1.1, 1.0), lb=True))]
        t_there = self.w("there", 0, Ls[0] + 1.6) - 0.05
        S.append(("rayban", t_there, None, "card", dict(rot=-3)))
        half = (Ls[2] - Ls[1]) / 2
        S.append((tuple(MONTAGE[:4]), Ls[1], None, "grid", {}))
        S.append((tuple(MONTAGE[4:]), Ls[1] + half, None, "grid", dict(alt=True)))
        S.append(("ash", Ls[2], None, "card", dict(rot=2.5, w=0.9)))
        S.append(("sanju_smoke", self.w("dangerous", 2, Ls[2] + 1.3) - 0.05, None, "card", dict(rot=-2, w=0.9)))
        S.append(("duality", self.w("never", 2, Ls[3] - 1.2) - 0.05, None, "card", dict(rot=3, w=0.9)))
        S.append(("gym", Ls[3], None, "card", dict(rot=-2.5)))
        S.append(("prem", self.w("shirtless", 3, Ls[3] + 2.2) - 0.05, None, "push", dict(z=(1.0, 1.04))))
        S.append(("sanju_paisley", Ls[4], None, "card", dict(rot=-2.5, w=0.9)))
        S.append(("wanted", self.w("They", 4, Ls[4] + 1.8) - 0.05, None, "behind", dict(z=(1.0, 1.05), lb=True)))
        S.append(("phone", Ls[5], None, "tweets", dict(z=(1.0, 1.04))))
        t6 = Ls[6] + 0.6
        S.append((("bw_sax", "c_purple", "c_lying"), t6, None, "strips", {}))
        S.append(("rayban", t6 + 1.5, None, "card", dict(rot=0, mono=True, lb=True)))
        self.t_quote = max(Le[6] + 0.1, t6 + 1.8)
        S.append((None, self.t_quote + 2.0, 3.0, "end", {}))
        bh = [x["start"] + LEAD for x in self.words if x["word"].strip(" .,").lower() == "bhai" and x["start"] + LEAD >= Ls[4] - 0.05]
        self.t_bhai = bh[0] if bh else Le[4] - 0.5
        out = []
        for i, sh in enumerate(S):
            nxt = S[i + 1][1] if i + 1 < len(S) else sh[1] + sh[2]
            out.append((sh[0], sh[1], nxt - sh[1], sh[3], sh[4]))
        return out

    def build_chunks(self):
        ws = [{"w": x["word"].strip(), "s": x["start"] + LEAD, "e": x["end"] + LEAD} for x in self.words]
        chunks, cur = [], []
        for i, w_ in enumerate(ws):
            cur.append(w_)
            nxt = ws[i + 1] if i + 1 < len(ws) else None
            if w_["w"].endswith((".", ",", "?", "!")) or len(cur) >= 4 or nxt is None or nxt["s"] - w_["e"] > 0.35:
                end = nxt["s"] if nxt and nxt["s"] - w_["e"] < 0.35 else w_["e"] + 0.35
                for c in cur:
                    c["n"] = end
                chunks.append(cur)
                cur = []
        self.chunks = chunks

    def caption(self, ctx, t):
        """Lower-third italic captions: the line fades in, the spoken word brightens and lifts."""
        cur = None
        for c in self.chunks:
            if c[0]["s"] - 0.05 <= t < c[-1]["n"]:
                cur = c
        if not cur:
            return
        ctx.select_font_face(SERIF, cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(66)
        sp = ctx.text_extents(" ").x_advance + 4
        ws = [ctx.text_extents(w_["w"]).x_advance for w_ in cur]
        x = W / 2 - (sum(ws) + sp * (len(cur) - 1)) / 2
        y = 1655
        g = cairo.LinearGradient(0, 1420, 0, 1800)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(0.6, 0, 0, 0, 0.55)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.0)
        ctx.set_source(g)
        ctx.rectangle(0, 1420, W, 380)
        ctx.fill()
        ctx.select_font_face(SERIF, cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(66)
        fade = clamp((t - cur[0]["s"] + 0.05) / 0.12) * (1 - clamp((t - cur[-1]["n"] + 0.12) / 0.12))
        for w_, wd in zip(cur, ws):
            on = t >= w_["s"]
            act = w_["s"] <= t < w_["e"] + 0.08
            a = fade * (1.0 if on else 0.35)
            lift = -6 * e_out(prog(t, w_["s"], 0.15)) if on else 0
            ctx.move_to(x + 2, y + lift + 3)
            ctx.set_source_rgba(0, 0, 0, 0.55 * a)
            ctx.show_text(w_["w"])
            ctx.move_to(x, y + lift)
            ctx.set_source_rgba(*(ORANGE if act else CREAM), a)
            ctx.show_text(w_["w"])
            x += wd + sp

    # ------------------------------------------------------------ helpers
    def cam(self, key, z, fy_bias=0.0):
        ph = self.ph[key]
        s = cover_scale(ph.w, ph.h) * z
        fx, fy = (self.faces[key][0], self.faces[key][1]) if key in self.faces else (ph.w / 2, ph.h * 0.4)
        cx = fx
        cy = fy + (0.5 - 0.42 + fy_bias) * H / s
        cx = min(max(cx, W / 2 / s), ph.w - W / 2 / s)
        cy = min(max(cy, H / 2 / s), ph.h - H / 2 / s)
        return cx, cy, s

    def draw(self, ctx, key, cam, layer="full", rot=0.0, alpha=1.0):
        ph = self.ph[key]
        ctx.save()
        if rot:
            ctx.translate(W / 2, H / 2)
            ctx.rotate(math.radians(rot))
            ctx.translate(-W / 2, -H / 2)
        paint_cam(ctx, getattr(ph, layer), ph.w, ph.h, cam[0], cam[1], cam[2], alpha=alpha)
        ctx.restore()

    def text(self, ctx, s, x, y, size, font=SERIF, italic=False, rgb=CREAM, a=1.0, track=0.0, align="c"):
        ctx.select_font_face(font, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(size)
        ws = [ctx.text_extents(ch).x_advance + track for ch in s]
        tw = sum(ws) - track
        x0 = x - tw / 2 if align == "c" else (x if align == "l" else x - tw)
        ctx.set_source_rgba(*rgb, a)
        for ch, w in zip(s, ws):
            ctx.move_to(x0, y)
            ctx.show_text(ch)
            x0 += w
        return tw

    def stagger(self, ctx, s, x, y, size, t, t0, font=SERIF, italic=True, rgb=CREAM, track=0.0, step=0.045, rise=26, t_out=None):
        """Letters fade + rise in one by one (and drift out together)."""
        ctx.select_font_face(font, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(size)
        ws = [ctx.text_extents(ch).x_advance + track for ch in s]
        x0 = x - (sum(ws) - track) / 2
        out = e_in(prog(t, t_out, 0.3)) if t_out is not None else 0.0
        for i, (ch, w) in enumerate(zip(s, ws)):
            k = e_out(prog(t, t0 + i * step, 0.45))
            if k > 0:
                ctx.set_source_rgba(*rgb, k * (1 - out))
                ctx.move_to(x0, y + (1 - k) * rise - out * 20)
                ctx.show_text(ch)
            x0 += w

    # ------------------------------------------------------------ frame
    def shot_at(self, t):
        cur = self.S[0]
        for s in self.S:
            if t >= s[1]:
                cur = s
        return cur

    def frame(self, ctx, t):
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        key, t0, dur, kind, o = self.shot_at(t)
        k = t - t0
        u = clamp(k / dur)
        if kind == "push":
            z0, z1 = o.get("z", (1.0, 1.1))
            z = lerp(z0, z1, e_io(u) * 0.6 + u * 0.4)            # speed ramp: fast in, glide
            r0, r1 = o.get("rot", (0.0, 0.0))
            self.draw(ctx, key, self.cam(key, z), "grey" if o.get("mono") else "full", rot=lerp(r0, r1, u))
            if o.get("fade"):
                ctx.set_source_rgba(0, 0, 0, 1 - e_out(prog(k, 0, o["fade"])))
                ctx.paint()
        elif kind == "stack":
            self.stack(ctx, key, k)
        elif kind == "card":
            self.backdrop(ctx, key, t)
            self.print_card(ctx, key, k, u, o)
        elif kind == "grid":
            self.backdrop(ctx, key[0], t)
            self.grid(ctx, key, k, o.get("alt", False))
        elif kind == "strips":
            self.strips(ctx, key, k)
        elif kind == "punch":
            z = lerp(1.32, 1.06, e_out(prog(k, 0, 0.3))) + 0.04 * u
            self.draw(ctx, key, self.cam(key, z))
        elif kind == "behind":
            z = lerp(*o["z"], e_io(u))
            c = self.cam(key, z)
            self.draw(ctx, key, c, "full")
            kb = max(0.35 * e_out(prog(t, self.Ls[4] + 0.3, 1.2)), e_out(prog(t, self.t_bhai - 0.08, 0.3)))
            ctx.save()
            ctx.translate(W / 2, 1230)
            ctx.scale(lerp(1.25, 1.0, kb), lerp(1.25, 1.0, kb))
            ctx.select_font_face(HEAVY)
            ctx.set_font_size(360)
            tw = ctx.text_extents("BHAI").x_advance + 30
            ctx.move_to(-tw / 2, 0)
            ctx.text_path("BHAI")
            ctx.set_source_rgba(*CREAM, 0.92 * kb)
            ctx.fill()
            ctx.restore()
            self.draw(ctx, key, c, "fg")
            # the same word as a thin outline in front: depth without hiding him
            ctx.save()
            ctx.translate(W / 2, 1230)
            ctx.scale(lerp(1.25, 1.0, kb), lerp(1.25, 1.0, kb))
            ctx.select_font_face(HEAVY)
            ctx.set_font_size(360)
            ctx.move_to(-tw / 2, 0)
            ctx.text_path("BHAI")
            ctx.set_source_rgba(*ORANGE, 0.22 * kb)
            ctx.fill_preserve()
            ctx.set_source_rgba(*CREAM, 0.95 * kb)
            ctx.set_line_width(6)
            ctx.stroke()
            ctx.restore()
        elif kind == "tweets":
            z = lerp(*o["z"], e_io(u))
            c = self.cam(key, z, fy_bias=0.06)
            self.draw(ctx, key, c, "bg")
            self.draw(ctx, key, c, "full", alpha=1 - e_out(prog(k, 0.15, 0.4)))
            ctx.set_source_rgba(0, 0, 0, 0.4 * e_out(prog(k, 0.2, 0.4)))
            ctx.paint()
            gap = min(1.05, (dur - 0.9) / 3)
            seq = (("t_aisa", -3), ("t_letgo", 2.5), ("t_lena", -2))
            shown = [j for j in range(3) if k - 0.25 - gap * j >= 0]
            for j, (tk, rot) in enumerate(seq):
                age = k - 0.25 - gap * j
                kk = e_back(prog(age, 0, 0.42), 2.0)
                if kk <= 0:
                    continue
                later = len([x for x in shown if x > j])
                slide = sum(e_io(prog(k - 0.25 - gap * x, 0, 0.35)) for x in shown if x > j)
                y = 900 - 330 * slide
                alpha = 1.0 if later == 0 else max(0.0, 1 - 0.75 * slide)
                if alpha <= 0.02:
                    continue
                sw, shh = self.tw[tk + "_wh"]
                sc = 780 / sw * kk * (1 - 0.12 * min(1, slide))
                ctx.save()
                ctx.translate(W / 2, y)
                ctx.rotate(math.radians(rot) * (2 - kk))
                ctx.scale(sc, sc)
                ctx.push_group()
                ctx.set_source_rgba(0, 0, 0, 0.35)
                base.rounded(ctx, -sw / 2 + 10, -shh / 2 + 18, sw, shh, 14)
                ctx.fill()
                base.rounded(ctx, -sw / 2, -shh / 2, sw, shh, 14)
                ctx.clip()
                ctx.set_source_surface(self.tw[tk], -sw / 2, -shh / 2)
                ctx.paint()
                ctx.pop_group_to_source()
                ctx.paint_with_alpha(alpha)
                ctx.restore()
        elif kind == "end":
            self.sc_end(ctx, k)
        self.type_layer(ctx, t, key, kind, k)

    def backdrop(self, ctx, key, t):
        """The photo itself, blurred and dark, filling the frame; a giant outline name scrolls across it."""
        ph = self.ph[key]
        paint_cam(ctx, ph.bg, ph.w, ph.h, ph.w / 2, ph.h / 2, cover_scale(ph.w, ph.h) * 1.15)
        ctx.set_source_rgba(0.02, 0.015, 0.01, 0.5)
        ctx.paint()
        ctx.save()
        ctx.select_font_face(HEAVY)
        ctx.set_font_size(300)
        word = "SALMAN KHAN  \u2014  "
        tw = ctx.text_extents(word).x_advance
        for row, (y, sp) in enumerate(((560, 1), (1360, -1))):
            off = (t * 140 * sp) % tw
            x = -off if sp > 0 else off - tw
            while x < W:
                ctx.move_to(x, y)
                ctx.text_path(word)
                x += tw
            ctx.set_source_rgba(*CREAM, 0.16)
            ctx.set_line_width(2.5)
            ctx.stroke()
        ctx.restore()

    def print_card(self, ctx, key, k, u, o):
        """The whole photo as a print: cream border, soft shadow, settles in with a tilt and drifts."""
        ph = self.ph[key]
        maxw, maxh = W * o.get("w", 0.82), H * 0.6
        sc = min(maxw / ph.w, maxh / ph.h) * (1 + 0.035 * u)
        w, h = ph.w * sc, ph.h * sc
        e = e_out(prog(k, 0, 0.5))
        cx, cy = W / 2, H * 0.45 + (1 - e) * 220
        rot = math.radians(o.get("rot", 0) * lerp(2.6, 1.0, e_back(prog(k, 0, 0.6), 1.4)))
        border = 18
        ctx.save()
        ctx.translate(cx, cy)
        ctx.rotate(rot)
        ctx.push_group()
        for i, (d, a) in enumerate(((34, 0.12), (22, 0.18), (12, 0.25))):
            ctx.set_source_rgba(0, 0, 0, a)
            ctx.rectangle(-w / 2 - border + d * 0.3, -h / 2 - border + d, w + 2 * border, h + 2 * border)
            ctx.fill()
        ctx.set_source_rgb(*CREAM)
        ctx.rectangle(-w / 2 - border, -h / 2 - border, w + 2 * border, h + 2 * border)
        ctx.fill()
        ctx.rectangle(-w / 2, -h / 2, w, h)
        ctx.clip()
        ctx.scale(sc, sc)
        ctx.set_source_surface(ph.grey if o.get("mono") else ph.full, -ph.w / 2, -ph.h / 2)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint()
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(clamp(k / 0.12))
        ctx.restore()

    def stack(self, ctx, keys, k):
        """Fast-forward: prints land one on top of another; the last (hands) lands centred and blows up to full frame."""
        self.backdrop(ctx, "hands", k)
        rng = np.random.default_rng(11)
        n = len(keys)
        for i, key in enumerate(keys):
            t_i = i * STEP
            if k < t_i:
                break
            last = i == n - 1
            dx, dy, rot = (0, 0, 0) if last else (rng.uniform(-150, 150), rng.uniform(-200, 160), rng.uniform(-13, 13))
            land = e_out(prog(k, t_i, 0.11))
            sc = lerp(1.55, 1.0, land)
            grow = e_io(prog(k, n * STEP + 0.05, 0.27)) if last else 0.0
            ph = self.ph[key]
            maxw, maxh = W * 0.72, H * 0.5
            fit = min(maxw / ph.w, maxh / ph.h)
            cover = max(W / ph.w, H / ph.h)
            s_img = lerp(fit, cover, grow) * sc
            w, h = ph.w * s_img, ph.h * s_img
            border = 16 * (1 - grow)
            ctx.save()
            ctx.translate(W / 2 + dx, H * 0.46 + dy + grow * H * 0.04)
            ctx.rotate(math.radians(rot * (2 - land)))
            ctx.push_group()
            ctx.set_source_rgba(0, 0, 0, 0.35 * (1 - grow))
            ctx.rectangle(-w / 2 - border + 10, -h / 2 - border + 22, w + 2 * border, h + 2 * border)
            ctx.fill()
            ctx.set_source_rgb(*CREAM)
            ctx.rectangle(-w / 2 - border, -h / 2 - border, w + 2 * border, h + 2 * border)
            ctx.fill()
            ctx.rectangle(-w / 2, -h / 2, w, h)
            ctx.clip()
            ctx.scale(s_img, s_img)
            ctx.set_source_surface(ph.full, -ph.w / 2, -ph.h / 2)
            ctx.get_source().set_filter(cairo.FILTER_GOOD)
            ctx.paint()
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(clamp(land * 2.5))
            ctx.restore()
            if 0 <= k - t_i < 0.04:
                ctx.set_source_rgba(1, 1, 1, 0.08)
                ctx.paint()
        # a tiny counter, like a camera roll flicking past
        if k < n * STEP:
            self.text(ctx, f"{min(n, int(k / STEP) + 1):02d} / {n:02d}", W - 70, 238, 22, font=MONO, a=0.6, align="r", track=3)

    def cell(self, ctx, key, x, y, w, h, kk, rot=0.0):
        ph = self.ph[key]
        if kk <= 0:
            return
        ctx.save()
        ctx.translate(x + w / 2, y + h / 2)
        ctx.rotate(math.radians(rot) * (1 - kk))
        ctx.scale(lerp(0.7, 1.0, kk), lerp(0.7, 1.0, kk))
        ctx.set_source_rgba(0, 0, 0, 0.3 * kk)
        ctx.rectangle(-w / 2 + 8, -h / 2 + 14, w, h)
        ctx.fill()
        ctx.set_source_rgba(*CREAM, kk)
        ctx.rectangle(-w / 2 - 8, -h / 2 - 8, w + 16, h + 16)
        ctx.fill()
        ctx.rectangle(-w / 2, -h / 2, w, h)
        ctx.clip()
        fx, fy = (self.faces[key][0], self.faces[key][1]) if key in self.faces else (ph.w / 2, ph.h * 0.42)
        sc = max(w / ph.w, h / ph.h)
        cx = min(max(fx, w / 2 / sc), ph.w - w / 2 / sc)
        cy = min(max(fy + 0.06 * h / sc, h / 2 / sc), ph.h - h / 2 / sc)
        ctx.scale(sc, sc)
        ctx.set_source_surface(ph.full, -cx, -cy)
        ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(kk)
        ctx.restore()

    def grid(self, ctx, keys, k, alt):
        """A 2x2 moodboard: the four prints drop in one after another."""
        mx, top, gap = 70, 250, 34
        cw = (W - 2 * mx - gap) / 2
        ch = 640
        pos = [(mx, top), (mx + cw + gap, top + 60), (mx, top + ch + gap + 20), (mx + cw + gap, top + ch + gap + 80)]
        if alt:
            pos = [(px, py + (40 if i % 2 == 0 else -40)) for i, (px, py) in enumerate(pos)]
        for i, key in enumerate(keys):
            kk = e_back(prog(k, 0.12 * i, 0.4), 1.6)
            self.cell(ctx, key, pos[i][0], pos[i][1], cw, ch, clamp(kk), rot=(-6, 5, 4, -5)[i])

    def strips(self, ctx, keys, k):
        """Three tall strips slide in from alternate ends."""
        ctx.set_source_rgb(0.02, 0.02, 0.02)
        ctx.paint()
        gap = 14
        sw = (W - 2 * gap) / 3
        for i, key in enumerate(keys):
            ph = self.ph[key]
            e = e_out(prog(k, 0.1 * i, 0.5))
            dy = (1 - e) * H * (1 if i % 2 == 0 else -1)
            x = i * (sw + gap)
            ctx.save()
            ctx.rectangle(x, 0, sw, H)
            ctx.clip()
            fx, fy = (self.faces[key][0], self.faces[key][1]) if key in self.faces else (ph.w / 2, ph.h * 0.42)
            sc = max(sw / ph.w, H / ph.h) * (1 + 0.04 * k)
            cx = min(max(fx, sw / 2 / sc), ph.w - sw / 2 / sc)
            cy = min(max(fy, H / 2 / sc), ph.h - H / 2 / sc)
            ctx.translate(x + sw / 2, H / 2 + dy)
            ctx.scale(sc, sc)
            ctx.set_source_surface(ph.full, -cx, -cy)
            ctx.get_source().set_filter(cairo.FILTER_GOOD)
            ctx.paint()
            ctx.restore()

    def type_layer(self, ctx, t, key, kind, k):
        t_h = self.S[1][1]
        t_title_out = self.S[2][1] - 0.15
        if t < t_h:
            self.text(ctx, "FORMA PRESENTS", W / 2, 300, 22, font=MONO, a=0.75 * e_out(prog(t, 0.1, 0.3)), track=8)
        elif t < self.S[2][1]:
            self.text(ctx, "FORMA PRESENTS", W / 2, 300, 22, font=MONO, a=0.75 * (1 - prog(t, t_title_out - 0.3, 0.3)), track=8)
            self.stagger(ctx, "Salman", W / 2, 1220, 190, t, t_h + 0.1, t_out=t_title_out)
            self.stagger(ctx, "KHAN", W / 2, 1340, 54, t, t_h + 0.45, font=SANS, italic=False, track=34, step=0.06, t_out=t_title_out)
        if t >= self.t_quote and kind != "end":
            self.stagger(ctx, "mein toh aisa hi hoon.", W / 2, 1420, 76, t, self.t_quote, step=0.04)
        if self.S[2][1] <= t < self.S[-1][1]:
            self.text(ctx, f"{int(t * 24):04d}", W - 70, 238, 20, font=MONO, a=0.45, align="r", track=3)

    def sc_end(self, ctx, k):
        ctx.set_source_rgb(0.02, 0.02, 0.02)
        ctx.paint()
        self.stagger(ctx, "SALMAN KHAN", W / 2, 860, 64, k, 0.1, font=SANS, italic=False, track=26, step=0.04)
        a = e_out(prog(k, 0.5, 0.5))
        ctx.set_source_rgba(*CREAM, 0.6 * a)
        ctx.rectangle(W / 2 - 60 * a, 910, 120 * a, 2)
        ctx.fill()
        self.text(ctx, "a FORMA edit", W / 2, 980, 40, italic=True, a=0.85 * a)
        # the F. mark builds: stem, top bar, middle bar, then the orange dot drops in
        ms, mx, my = 0.36, W / 2 - 352 * 0.36 / 2, 1180
        u1, u2, u3 = (e_out(prog(k, 0.9 + d, 0.35)) for d in (0.0, 0.1, 0.2))
        ctx.save()
        ctx.translate(mx, my)
        ctx.scale(ms, ms)
        ctx.set_source_rgb(*CREAM)
        if u1 > 0:
            ctx.rectangle(0, 463 - 463 * u1, 109, 463 * u1)
        if u2 > 0:
            ctx.rectangle(0, 0, 109 + 243 * u2, 93)
        if u3 > 0:
            ctx.rectangle(0, 182, 109 + 197 * u3, 93)
        ctx.fill()
        d = e_back(prog(k, 1.35, 0.35), 2.2)
        if d > 0:
            ctx.set_source_rgb(*ORANGE)
            ctx.arc(281, 414 - (1 - d) * 300, 50 * min(1.0, d), 0, 2 * math.pi)
            ctx.fill()
        ctx.restore()

    # ------------------------------------------------------------ post
    def post(self, s, t):
        buf = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        img = np.ascontiguousarray(buf[..., :3])
        key, t0, dur, kind, o = self.shot_at(t)
        past = [c for c in self.cuts if c <= t]
        kc = t - past[-1] if past else 9.0
        if kind != "end":
            # zoom-blur + punch on the first frames after a cut
            if kc < 0.16:
                z = 1 + 0.02 * math.exp(-kc / 0.07)
                M = np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H / 2]])
                img = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
                acc = img.astype(np.float32)
                for i in range(1, 5):
                    zz = 1 + 0.008 * i * (1 - kc / 0.16)
                    M = np.float32([[zz, 0, (1 - zz) * W / 2], [0, zz, (1 - zz) * H / 2]])
                    acc += cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REFLECT)
                img = (acc / 5).astype(np.uint8)
            if not isinstance(key, tuple) and key not in BW:
                b, g, r = cv2.split(img)
                img = cv2.merge([cv2.LUT(b, self.lut[0]), cv2.LUT(g, self.lut[1]), cv2.LUT(r, self.lut[2])])
        f = img.astype(np.float32)
        # bloom / halation
        small = cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        bright = np.clip(small - 165, 0, None)
        bright = cv2.GaussianBlur(bright, (0, 0), 9)
        bloom = cv2.resize(bright, (W, H), interpolation=cv2.INTER_LINEAR)
        bloom[..., 2] *= 1.15
        bloom[..., 0] *= 0.85
        f = f + bloom * 0.55
        # white flash on cuts (montage + punches) and a soft warm leak on the big ones
        if kind in ("punch",) and kc < 0.07:
            f = f + 140 * (1 - kc / 0.07)
        if kc < 0.35 and kind in ("push", "behind", "tweets", "card", "grid"):
            x = lerp(-300, W + 300, kc / 0.35)
            yy, xx = np.ogrid[0:H:8, 0:W:8]
            leak = np.exp(-(((xx - x) / 260.0) ** 2 + ((yy - H * 0.3) / 700.0) ** 2))
            leak = cv2.resize(leak.astype(np.float32), (W, H))[..., None] * math.sin(math.pi * kc / 0.35)
            f = f + leak * np.array([40, 110, 200], np.float32)
        # chromatic fringing: always a little, a lot on cuts
        d = int(round(1 + 5 * math.exp(-kc / 0.07))) if kind != "end" else 1
        if d > 0:
            f[:, d:, 2] = f[:, :-d, 2].copy()
            f[:, :-d, 0] = f[:, d:, 0].copy()
        # grain + vignette
        g = cv2.resize(self.grain[int(t * FPS) % len(self.grain)], (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        f = f * self.vig + g * 9.0
        # animated letterbox
        lb = 0.0
        if o.get("lb"):
            lb = e_out(prog(t - t0, 0, 0.35)) * (1 - e_in(prog(t - t0, dur - 0.2, 0.2)))
        if lb > 0:
            bh = int(170 * lb)
            f[:bh] = 0
            f[H - bh:] = 0
        buf[..., :3] = np.clip(f, 0, 255).astype(np.uint8)
        s.mark_dirty()

    def compose(self, t):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(s)
        self.frame(ctx, t)
        if self.shot_at(t)[3] != "end":
            self.caption(ctx, t)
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
    print("total", round(ed.T, 2))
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
    out = R / "salman_edit.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(a.work / "voice" / "narration.wav"),
                    "-filter_complex", f"[1:a]adelay={int(LEAD * 1000)}|{int(LEAD * 1000)},highpass=f=75,equalizer=f=3200:t=q:w=1.1:g=2.5,"
                    "deesser=i=0.35,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,apad,"
                    "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,aformat=channel_layouts=stereo[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True)
    print("done:", out)


if __name__ == "__main__":
    main()
