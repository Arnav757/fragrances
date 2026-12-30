"""Reaction reel: "Ranveer Singh — same man, every photo" — 9:16, photos, generated voice, FORMA styling, magenta accent.

    python studio/reels/ranveer_same.py studio/work/ranveer            # → render/ranveer_same.mp4
    python studio/reels/ranveer_same.py studio/work/ranveer --stills 1 5 ...

Photos in <work>/img: 01 side glance (long hair), 02 gym beanie, 03 Ram-Leela, 04 mud close-up, 05 car flex,
06 gym curls, 07 Lootera, 08 shirtless hand-behind-head, 09 maroon-tee stretch, 10 Bajirao.
faces.json: face centre + width per photo (Face Mesh / detection, image px). lm.json: Face Mesh landmarks.
New here: a face-locked flicker (his face pinned to the same spot while every look changes), a strip of looks that
fills tile by tile, a volume meter that pins to 100, brand callouts on the car flex.
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cairo
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import hrithik_god as hg  # noqa: E402
import saif_nawab as sn  # noqa: E402
import sanjay_baba as sb  # noqa: E402
import sid_face as base  # noqa: E402
import srk_face as srk  # noqa: E402
from render import rounded  # noqa: E402
from sid_face import (DISPLAY, FPS, H, INK, LIME, MONO, ORANGE, WHITE, W, clamp,  # noqa: E402
                      e_back, e_io, e_out, lerp, paint_cam, prog)

MAGENTA = (1.0, 0x2E / 255, 0x9A / 255)
GOLD = sn.GOLD
CREDITS = ("PHOTOS: FILM STILLS (RAM-LEELA · LOOTERA · BAJIRAO MASTANI)",
           "PRESS ARCHIVE · SOCIAL · FAN EDIT")
FLICKER = ["01", "10", "04", "05", "08", "02", "07", "03", "09"]


class Reel(hg.Reel):
    def __init__(self, work: Path):
        import mediapipe as mp

        sb.Reel.__init__(self, work)
        seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        self.ph["10"] = base.Photo(work / "img" / "10.png", seg)
        self.LM = {k: np.array(v) for k, v in json.loads((work / "lm.json").read_text()).items()}
        self.faces = {k: tuple(v) for k, v in json.loads((work / "faces.json").read_text()).items()}

    # ------------------------------------------------------------ look
    def stripe_wipe(self, ctx, draw_a, draw_b, u, cols=(MAGENTA, ORANGE, LIME)):
        srk.Reel.stripe_wipe(self, ctx, draw_a, draw_b, u, cols=cols)

    def haze(self, ctx, t):
        x = W * (0.85 + 0.1 * math.sin(t * 0.4))
        y = H * (0.88 + 0.05 * math.cos(t * 0.3))
        g = cairo.RadialGradient(x, y, 0, x, y, 900)
        g.add_color_stop_rgba(0, *MAGENTA, 0.18)
        g.add_color_stop_rgba(1, *MAGENTA, 0)
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_SCREEN)
        ctx.set_source(g)
        ctx.paint()
        ctx.restore()

    def facecam_free(self, key, face_px=430, y_at=0.40, zoom=1.0):
        fx, fy, fw = self.faces[key]
        s = face_px / fw * zoom
        return (fx, fy + (0.5 - y_at) * H / s, s)

    def facecam(self, key, face_px=430, y_at=0.42, zoom=1.0):
        """Camera that puts his face (centre) at canvas (W/2, H*y_at) with face width face_px."""
        fx, fy, fw = self.faces[key]
        s = face_px / fw * zoom
        cam = (fx, fy + (0.5 - y_at) * H / s, s)
        return self.clampcam(key, cam)

    def tile(self, ctx, key, x, y, w, h, k, rot=0.0, lab=None, col=MAGENTA):
        """A photo card that pops in; inside, a face-centred crop."""
        kk = e_back(prog(k, 0, 0.4), 1.7)
        if kk <= 0:
            return
        ctx.save()
        ctx.translate(x + w / 2, y + h / 2 + (1 - kk) * 300)
        ctx.rotate(math.radians(rot) * (2 - kk))
        ctx.scale(lerp(0.6, 1, kk), lerp(0.6, 1, kk))
        ctx.translate(-w / 2, -h / 2)
        rounded(ctx, -7, -7, w + 14, h + 14, 26)
        ctx.set_source_rgb(1, 1, 1)
        ctx.fill()
        rounded(ctx, 0, 0, w, h, 20)
        ctx.clip()
        ctx.scale(w / W, h / H)
        self.pdraw(ctx, key, self.facecam(key, 520, 0.45))
        ctx.restore()
        if lab:
            self.pill(ctx, lab, x + w / 2, y + h + 46, k - 0.15, rgb_bg=col, rgb_fg=INK if col in (LIME, WHITE, GOLD) else WHITE, size=26)

    def meter(self, ctx, x0, y0, w, h, lvl, label, right, col=MAGENTA):
        rounded(ctx, x0, y0, w, h, h / 2)
        ctx.set_source_rgba(0, 0, 0, 0.6)
        ctx.fill()
        rounded(ctx, x0 + 6, y0 + 6, max(0, (w - 12) * lvl), h - 12, (h - 12) / 2)
        g = cairo.LinearGradient(x0, 0, x0 + w, 0)
        g.add_color_stop_rgb(0, *LIME)
        g.add_color_stop_rgb(0.55, *ORANGE)
        g.add_color_stop_rgb(1, *col)
        ctx.set_source(g)
        ctx.fill()
        self.text(ctx, label, x0, y0 - 24, 30, font=MONO, align="l", track=3)
        self.text(ctx, right, x0 + w, y0 - 24, 34, align="r")

    # ------------------------------------------------------------ scenes
    def frame(self, ctx, t):
        Ls = self.Ls
        self._in_end = Ls[8] <= t < self.t_logo
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        scenes = [self.sc_hook, self.sc_who, self.sc_energy, self.sc_trans, self.sc_glare, self.sc_flex, self.sc_secret, self.sc_turn]
        for i, fn in enumerate(scenes):
            if t < Ls[i + 1]:
                fn(ctx, t)
                return
        if t < self.t_logo:
            self.sc_end(ctx, t)
        else:
            self.sc_logo(ctx, t)

    # HOOK — face-locked flicker across every look, a target reticle that never moves
    def sc_hook(self, ctx, t):
        s1 = self.Ls[1]
        t_every = self.t_(["Every", "single"], 0, 0.9)
        t_turns = self.t_(["turns", "into"], 0, s1 - 1.0)
        t_rs = self.t_(["Ranveer"], 0, t_every + 1.0)
        if t < t_turns - 0.05:
            # the cut rate speeds up: ~0.42 s per look at first, then ~0.16 s
            ramp = prog(t, t_every - 0.2, 1.4)
            period = lerp(0.42, 0.16, e_io(ramp))
            acc, i, tt = 0.0, 0, 0.0
            while tt + period <= t:
                tt += period
                i += 1
            key = FLICKER[i % len(FLICKER)]
            k = t - tt
            # blurred fill behind, then the photo placed so his face sits exactly in the reticle
            self.pdraw(ctx, key, self.pcam(key, 0.5, 0.5, 1.0), "bg")
            sn.Reel.pdraw(self, ctx, key, self.facecam_free(key, 430, 0.40, 1.0 + 0.06 * k))
            if k < 0.05 and t > 0.1:
                ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - k / 0.05))
                ctx.paint()
            self.event(f"flick {i}", tt) if i < 14 else None
            # the reticle: his face lands inside it every time
            cx, cy, r = W / 2, H * 0.40, 300
            ctx.set_source_rgba(*MAGENTA, 0.95)
            ctx.set_line_width(6)
            for a0 in (0, 0.5, 1.0, 1.5):
                ctx.arc(cx, cy, r, math.pi * (a0 + 0.08 + 0.1 * math.sin(t * 2)), math.pi * (a0 + 0.42 + 0.1 * math.sin(t * 2)))
                ctx.stroke()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ctx.move_to(cx + dx * (r + 20), cy + dy * (r + 20))
                ctx.line_to(cx + dx * (r + 70), cy + dy * (r + 70))
            ctx.stroke()
            self.text(ctx, f"LOOK {i % len(FLICKER) + 1:02d}", W - 70, 240, 26, font=MONO, align="r", track=2)
            self.headline(ctx, [("SAME MAN.", -0.08, WHITE), ("EVERY PHOTO.", t_every, MAGENTA)], t, y0=1230, size=104, step=134)
            if t > t_rs:
                self.pill(ctx, "RANVEER SINGH", W / 2, 300, t - t_rs, rgb_bg=INK, size=34)
        else:
            # land on Bajirao: freeze, flash, the reticle snaps shut into brackets
            k = t - t_turns + 0.05
            self.pdraw(ctx, "10", self.facecam("10", lerp(430, 560, e_out(prog(k, 0, 0.5))), 0.40))
            self.flash(ctx, k, 0.12, 0.85)
            self.brackets(ctx, 200, 420, 880, 1100, e_back(prog(k, 0, 0.4), 1.6), rgb=MAGENTA)
            self.headline(ctx, [("HE TURNS", t_turns, WHITE), ("INTO THEM.", self._first(["them"], 0), MAGENTA)], t, y0=1230, size=104, step=134)
            self.event("lock on Bajirao", t_turns)

    # WHO — the outsider
    def sc_who(self, ctx, t):
        s0, s1 = self.Ls[1], self.Ls[2]
        t_fam = self.t_(["family", "film"], 1, s0 + 0.4)
        t_god = self.t_(["godfather"], 1, t_fam + 0.8)
        t_out = self.t_(["outsider"], 1, t_god + 0.8)
        t_loud = self.t_(["loudest", "fearless"], 1, s1 - 1.6)
        if t < t_loud - 0.1:
            k = t - s0
            self.photo(ctx, "09", k, 0.62, 0.3, 1.04, 0.03)
            for j, (tt, txt, y) in enumerate(((t_fam, "FILM FAMILY", 880), (t_god, "GODFATHER", 1040))):
                age = t - tt + 0.05
                if age <= 0:
                    continue
                self.pill(ctx, txt, W / 2, y, age, rgb_bg=WHITE, rgb_fg=INK, size=48)
                # a magenta strike slashes through it
                p = e_out(prog(age, 0.25, 0.25))
                if p > 0:
                    ctx.set_source_rgb(*MAGENTA)
                    ctx.set_line_width(12)
                    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                    ctx.move_to(W / 2 - 260, y + 18)
                    ctx.line_to(W / 2 - 260 + 520 * p, y + 18 - 36 * p)
                    ctx.stroke()
                    self.event(f"strike {j}", tt + 0.25)
            if t > t_out - 0.05:
                self.stamp(ctx, "THE OUTSIDER", W / 2, 1300, t - t_out + 0.05, rgb=MAGENTA, size=76, rot=-5)
        else:
            k = t - t_loud + 0.1
            if k < 0.3:
                self.stripe_wipe(ctx, lambda ox: self.photo(ctx, "09", t - s0, 0.62, 0.3, 1.04, 0.03),
                                 lambda ox: self.photo(ctx, "08", k, 0.45, 0.4, 1.02, 0.03), prog(k, 0, 0.3))
            else:
                self.photo(ctx, "08", k, 0.45, 0.4, 1.02, 0.03)
            self.event("wipe → fearless", t_loud)
            self.headline(ctx, [("LOUDEST.", t_loud, WHITE), ("MOST FEARLESS.", self._first(["fearless"], 1), MAGENTA)], t, y0=1240, size=92, step=122)

    # 01 THE ENERGY — the volume meter pins to the end
    def sc_energy(self, ctx, t):
        s0, s1 = self.Ls[2], self.Ls[3]
        t_rl = self.t_(["Ram-Leela", "Ram", "Leela"], 2, s0 + 1.3)
        t_open = self.t_(["Shirt", "open"], 2, t_rl + 0.8)
        t_back = self.t_(["head", "back"], 2, t_open + 0.6)
        t_full = self.t_(["full", "volume"], 2, s1 - 0.9)
        k = t - s0
        shake = 6 * math.sin(t * 40) * prog(t, t_full - 0.1, 0.1) * (1 - prog(t, t_full + 0.6, 0.3))
        self.photo(ctx, "03", k, 0.5, 0.36, 1.03, 0.03, ox=shake)
        if t > t_rl - 0.05:
            self.pill(ctx, "RAM-LEELA", W / 2, 300, t - t_rl + 0.05, rgb_bg=MAGENTA, size=44)
        ph = self.ph["03"]
        cam = self.clampcam("03", self.pcam("03", 0.5, 0.36, 1.03 + 0.03 * k))
        self.arrow_label(ctx, self.to_canvas((ph.w * 0.73, ph.h * 0.48), cam), (W - 110, 760), "SHIRT OPEN", t - t_open, bg=WHITE, fg=INK, anchor="r")
        self.arrow_label(ctx, self.to_canvas((ph.w * 0.38, ph.h * 0.3), cam), (110, 560), "HEAD BACK", t - t_back, bg=LIME, fg=INK, anchor="l")
        for nm, tt in (("open", t_open), ("back", t_back)):
            if t > tt:
                self.event(f"energy {nm}", tt)
        if t > t_rl:
            lvl = clamp(0.35 + 0.65 * e_out(prog(t, t_full - 0.15, 0.4)) + 0.04 * math.sin(t * 13))
            self.meter(ctx, 140, 1180, 800, 56, lvl, "VOLUME", f"{round(lvl * 100)}%")
            if t > t_full + 0.2:
                self.stamp(ctx, "FULL VOLUME", W / 2, 1380, t - t_full - 0.2, rgb=MAGENTA, size=70, rot=-5)
                self.event("full volume", t_full + 0.2)
        self.section_title(ctx, "01", "THE ENERGY", t, s0, dur=0.85)

    # 02 THE TRANSFORMATIONS — four looks fill a strip, then the rebuild
    def sc_trans(self, ctx, t):
        s0, s1 = self.Ls[3], self.Ls[4]
        tk = [self.t_(["Long", "hair"], 3, s0 + 1.3), self.t_(["gym", "beard"], 3, s0 + 2.1),
              self.t_(["shaved", "Bajirao"], 3, s0 + 3.0), self.t_(["mud", "covered", "short"], 3, s0 + 4.2)]
        t_reb = self.t_(["rebuilds"], 3, s1 - 1.6)
        if t < t_reb - 0.1:
            ctx.set_source_rgb(0.1, 0.04, 0.09)
            ctx.paint()
            g = cairo.RadialGradient(W / 2, 900, 0, W / 2, 900, 1000)
            g.add_color_stop_rgba(0, *MAGENTA, 0.3)
            g.add_color_stop_rgba(1, *MAGENTA, 0)
            ctx.set_source(g)
            ctx.paint()
            looks = [("01", "LONG HAIR", WHITE, -4), ("02", "GYM BEARD", LIME, 3), ("10", "SHAVED HEAD", GOLD, -2), ("04", "MUD", MAGENTA, 4)]
            w, h = 400, 470
            pos = [(W / 2 - w - 20, 300), (W / 2 + 20, 300), (W / 2 - w - 20, 860), (W / 2 + 20, 860)]
            for j, ((key, lab, col, rot), (x, y)) in enumerate(zip(looks, pos)):
                self.tile(ctx, key, x, y, w, h, t - tk[j] + 0.05, rot, lab, col)
                if t > tk[j]:
                    self.event(f"look tile {j}", tk[j])
            n = sum(1 for x in tk if t > x - 0.05)
            self.text(ctx, f"{n}/4 LOOKS", W - 70, 240, 28, font=MONO, align="r", track=2)
            self.section_title(ctx, "02", "SHAPESHIFTER", t, s0, dur=0.85)
        else:
            k = t - t_reb + 0.1
            self.stripe_wipe(ctx, lambda ox: (ctx.set_source_rgb(0.1, 0.04, 0.09), ctx.paint()),
                             lambda ox: self.photo(ctx, "06", k, 0.4, 0.4, 1.02, 0.03), prog(k, 0, 0.3)) if k < 0.3 else self.photo(ctx, "06", k, 0.4, 0.4, 1.02, 0.03)
            self.stamp(ctx, "REBUILT. EVERY ROLE.", W / 2, 1320, k - 0.35, rgb=MAGENTA, size=56, rot=-5)
            self.event("wipe → rebuilt", t_reb)

    # 03 THE GLARE — brows traced, the stare spotlit
    def sc_glare(self, ctx, t):
        s0, s1 = self.Ls[4], self.Ls[5]
        t_brows = self.t_(["Heavy", "brows"], 4, s0 + 1.2)
        t_stare = self.t_(["stare", "steady"], 4, t_brows + 0.7)
        t_act = self.t_(["acting"], 4, s1 - 0.6)
        k = t - s0
        L = self.LM["04"]
        ec = ((L[70][0] + L[300][0]) / 2, (L[105][1] + L[145][1]) / 2)
        cam = self.clampcam("04", self.cam_lerp(self.facecam("04", 600, 0.42), (ec[0], ec[1], 1.9), prog(t, t_brows - 0.3, 1.2)))
        self.pdraw(ctx, "04", cam)
        if t > t_brows - 0.1:
            p = e_io(prog(t, t_brows - 0.1, 0.5))
            for ids in (base.BROW_L, base.BROW_R):
                pts = [self.to_canvas(L[i], cam) for i in ids]
                end = self.dotted(ctx, pts, p, rgb=WHITE, width=7, dash=(16, 9))
                if end and p < 1:
                    self.node(ctx, *end, 9, rgb=MAGENTA)
            self.pill(ctx, "HEAVY BROWS", W / 2, 300, t - t_brows, rgb_bg=WHITE, rgb_fg=INK, size=40)
            self.event("brow trace", t_brows)
        if t > t_stare - 0.1:
            age = t - t_stare + 0.1
            x0, y0 = self.to_canvas((L[70][0] - 30, L[105][1] - 40), cam)
            x1, y1 = self.to_canvas((L[300][0] + 30, L[145][1] + 40), cam)
            ap = e_out(prog(age, 0, 0.4))
            ctx.save()
            ctx.rectangle(0, 0, W, H)
            ctx.rectangle(x0, y0, x1 - x0, y1 - y0)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            ctx.set_source_rgba(0, 0, 0, 0.6 * ap)
            ctx.fill()
            ctx.restore()
            self.brackets(ctx, x0, y0, x1, y1, e_back(prog(age, 0, 0.4), 1.6), rgb=MAGENTA, cl=50, width=6)
            self.pill(ctx, "THE STARE", W / 2, y1 + 90, age - 0.15, rgb_bg=MAGENTA, size=40)
            self.event("stare spotlight", t_stare)
        if t > t_act - 0.05:
            self.stamp(ctx, "THE EYES ACT", W / 2, 1360, t - t_act + 0.05, rgb=WHITE, size=66, rot=-5)
        self.section_title(ctx, "03", "THE GLARE", t, s0, dur=0.85)

    # THE FLEX — brand callouts on the car shot
    def sc_flex(self, ctx, t):
        s0, s1 = self.Ls[5], self.Ls[6]
        t_hair = self.t_(["Slick", "hair"], 5, s0 + 1.0)
        t_sun = self.t_(["sunglasses", "tiny"], 5, t_hair + 0.7)
        t_watch = self.t_(["watch", "diamond"], 5, t_sun + 0.7)
        t_bag = self.t_(["Goyard", "bag"], 5, t_watch + 0.8)
        t_main = self.t_(["main", "character"], 5, s1 - 0.8)
        k = t - s0
        cam = self.clampcam("05", self.pcam("05", 0.55, 0.5, 1.03 + 0.03 * k))
        self.pdraw(ctx, "05", cam)
        ph = self.ph["05"]
        Q = lambda fx, fy: self.to_canvas((ph.w * fx, ph.h * fy), cam)  # noqa: E731
        self.arrow_label(ctx, Q(0.75, 0.08), (110, 360), "SLICK HAIR", t - t_hair, bg=WHITE, fg=INK, anchor="l")
        self.arrow_label(ctx, Q(0.72, 0.15), (110, 560), "TINY SUNGLASSES", t - t_sun, bg=MAGENTA, anchor="l")
        self.arrow_label(ctx, Q(0.52, 0.42), (W - 100, 1050), "DIAMOND WATCH", t - t_watch, bg=GOLD, fg=INK, anchor="r")
        self.arrow_label(ctx, Q(0.38, 0.68), (110, 1250), "GOYARD BAG", t - t_bag, bg=ORANGE, anchor="l")
        for nm, tt in (("hair", t_hair), ("sun", t_sun), ("watch", t_watch), ("bag", t_bag)):
            if t > tt:
                self.event(f"flex {nm}", tt)
        if t > t_main - 0.05:
            self.stamp(ctx, "MAIN CHARACTER", W / 2, 1450, t - t_main + 0.05, rgb=MAGENTA, size=70, rot=-5)
        self.section_title(ctx, "", "THE FLEX", t, s0 + 0.02, dur=max(0.5, min(0.8, t_hair - s0 - 0.3)), kicker="AND")

    # THE REAL SECRET — total commitment
    def sc_secret(self, ctx, t):
        s0, s1 = self.Ls[6], self.Ls[7]
        t_sec = self.t_(["secret"], 6, s0 + 0.6)
        t_tot = self.t_(["Total", "commitment"], 6, t_sec + 0.8)
        t_half = self.t_(["halfway"], 6, t_tot + 1.3)
        t_role = self.t_(["role"], 6, s1 - 1.3)
        t_outfit = self.t_(["outfit"], 6, s1 - 0.5)
        panel_end = t_sec + 0.95
        if t < panel_end:
            self.photo(ctx, "07", t - s0, 0.4, 0.3, 1.04)
            self.pill(ctx, "THE REAL SECRET", W / 2, 300, t - s0 - 0.05, rgb_bg=INK, size=40)
            self.section_title(ctx, "", "COMMITMENT", t, t_sec - 0.1, dur=0.85, kicker="THE REAL SECRET")
            return
        if t < t_role - 0.05:
            k = t - panel_end
            self.photo(ctx, "07", k + 1, 0.4, 0.3, 1.08, 0.02)
            lvl = e_out(prog(t, t_tot - 0.1, 0.8))
            self.meter(ctx, 140, 1180, 800, 56, lvl, "COMMITMENT", f"{round(lvl * 100)}%")
            if t > t_half - 0.05:
                self.stamp(ctx, "NEVER HALFWAY", W / 2, 1380, t - t_half + 0.05, rgb=MAGENTA, size=70, rot=-5)
            self.event("commitment meter", t_tot)
        else:
            # NOT A ROLE (Bajirao) / NOT AN OUTFIT (car) — hard cuts on the words
            key, lab, tt = ("10", "NOT A ROLE.", t_role) if t < t_outfit - 0.05 else ("05", "NOT AN OUTFIT.", t_outfit)
            k = t - tt + 0.05
            self.pdraw(ctx, key, self.facecam(key, 520, 0.42, 1.0 + 0.05 * k))
            self.flash(ctx, k, 0.1, 0.7)
            self.headline(ctx, [(lab, tt - 0.05, MAGENTA)], t, y0=1300, size=96)
            self.event(f"cut {lab}", tt)

    # TURN
    def sc_turn(self, ctx, t):
        s0, s1 = self.Ls[7], self.Ls[8]
        t_but = self.t_(["But", "but"], 7, (s0 + s1) / 2)
        t_com = self.t_(["commitment"], 7, s1 - 0.7)
        if t < t_but - 0.05:
            self.photo(ctx, "08", t - s0, 0.45, 0.4, 1.06, 0.03, layer="grey")
            self.pill(ctx, "RANVEER: ONE OF ONE", W / 2, 300, t - s0 - 0.15, rgb_bg=WHITE, rgb_fg=INK, size=38)
        else:
            k = t - t_but + 0.05
            self.whip(ctx, lambda ox: self.photo(ctx, "08", t - s0, 0.45, 0.4, 1.1, 0.0, layer="grey", ox=ox),
                      lambda ox: self.photo(ctx, "03", k, 0.5, 0.36, 1.06, 0.03, ox=ox), prog(k, 0, 0.28))
            self.event("whip → yours", t_but)
            self.pill(ctx, "THE COMMITMENT: YOURS", W / 2, 300, k - 0.15, rgb_bg=MAGENTA, size=38)
            if t > t_com - 0.05:
                self.stamp(ctx, "COMMIT.", W / 2, 1330, t - t_com + 0.05, rgb=WHITE, size=90, rot=-5)

    def sc_end(self, ctx, t):
        saved = self.Ls
        self.Ls = list(saved[2:]) + [saved[-1]] * 2
        ice = base.ICE
        base.ICE = MAGENTA
        try:
            base.Reel.sc_end(self, ctx, t)
        finally:
            self.Ls = saved
            base.ICE = ice

    def shot_face_end(self, ctx, cam):
        self.photo(ctx, "03", 1.0, 0.5, 0.36, 1.02)

    def credit(self, ctx, t):
        if t > self.Ls[8]:
            return
        ctx.select_font_face(MONO)
        ctx.set_font_size(15)
        for j, c in enumerate(CREDITS):
            ex = ctx.text_extents(c)
            ctx.set_source_rgba(1, 1, 1, 0.55)
            ctx.move_to(W / 2 - ex.x_advance / 2, 165 + j * 22)
            ctx.show_text(c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--stills", nargs="*", type=float)
    a = ap.parse_args()
    reel = Reel(a.work)
    reel.build_chunks()
    R = a.work / "render"
    R.mkdir(exist_ok=True)
    print("sections:", [round(x, 2) for x in reel.Ls], "logo", round(reel.t_logo, 2), "total", round(reel.T, 2))
    if a.stills is not None:
        for t in a.stills:
            reel.compose(t).write_to_png(str(R / f"s_{t:05.2f}.png"))
        return
    vid = R / "video.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-an", str(vid)], stdin=subprocess.PIPE)
    for i in range(int(round(reel.T * FPS))):
        p.stdin.write(bytes(reel.compose(i / FPS).get_data()))
    p.stdin.close()
    assert p.wait() == 0
    # the flicker fires an event per cut; keep a few for sound, not one per frame
    reel.events = [e for e in reel.events if not e["name"].startswith("flick ") or int(e["name"].split()[1]) % 2 == 0]
    (R / "events.json").write_text(json.dumps(reel.events, indent=1))
    wav = R / "audio.wav"
    sn.build_audio(reel, wav)
    out = R / "ranveer_same.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.84:level=false,aresample=48000", "-c:a", "aac", "-b:a", "256k",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print("done:", out)


if __name__ == "__main__":
    main()
