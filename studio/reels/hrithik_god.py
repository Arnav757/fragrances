"""Reaction reel: "Hrithik Roshan — is the Greek God real? We measured." — 9:16, photos, generated voice, FORMA styling.

    python studio/reels/hrithik_god.py studio/work/hrithik            # → render/hrithik_god.mp4
    python studio/reels/hrithik_god.py studio/work/hrithik --stills 1 5 ...

Photos in <work>/img (2x): 01 curls close-up, 02 frontal (maroon tee, the measurement photo), 03 beach, 04 Filmfare cover,
05 Kaho-era close-up, 06 tuxedo still, 07 grey-tee smile, 08 "Greek God" poster, 09 leather jacket sofa, 10 HRITHIK poster.
lm.json: Face Mesh landmarks (2x px) for 01, 02, 05, 06, 07. Measured on 02: symmetry, jaw/face width, eye gap.
New here: a live mirror fold (left/right halves reflected), emerald iris glow, an eye-gap ruler, a symmetry ring counter.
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
import saif_nawab as sn  # noqa: E402
import sanjay_baba as sb  # noqa: E402
import sid_face as base  # noqa: E402
import srk_face as srk  # noqa: E402
from sid_face import (DISPLAY, FPS, H, INK, LEAD, LIME, MONO, ORANGE, WHITE, W, clamp,  # noqa: E402
                      e_back, e_in, e_io, e_out, lerp, paint_cam, prog)

EMERALD = (0x1F / 255, 0xD6 / 255, 0x8C / 255)
GOLD = sn.GOLD
CREDITS = ("PHOTOS: FILMFARE (2010) · PRESS ARCHIVE · FILM STILLS",
           "FAN ART: GREEK GOD POSTER · HRITHIK POSTER · @AGUYWHOEDITS")
MIDLINE = (10, 151, 9, 8, 168, 6, 197, 195, 5, 4, 1, 2, 164, 0, 17, 18, 200, 199, 175, 152)


class Reel(sb.Reel):
    def __init__(self, work: Path):
        super().__init__(work)
        import mediapipe as mp

        seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        self.ph["10"] = base.Photo(work / "img" / "10.png", seg)
        self.LM = {k: np.array(v) for k, v in json.loads((work / "lm.json").read_text()).items()}
        L = self.LM["02"]
        mid = np.array([L[i] for i in MIDLINE])
        self.mid_a, self.mid_b = np.polyfit(mid[:, 1], mid[:, 0], 1)   # x = a*y + b on photo 02
        self.face_w = L[454][0] - L[234][0]
        self.eye_w = (np.linalg.norm(L[33] - L[133]) + np.linalg.norm(L[362] - L[263])) / 2
        self.gap = (L[362][0] - L[133][0]) / self.eye_w
        self.jaw_pct = round(100 * (L[397][0] - L[172][0]) / self.face_w)

    # ------------------------------------------------------------ look
    def stripe_wipe(self, ctx, draw_a, draw_b, u, cols=(EMERALD, ORANGE, WHITE)):
        srk.Reel.stripe_wipe(self, ctx, draw_a, draw_b, u, cols=cols)

    def haze(self, ctx, t):
        x = W * (0.15 + 0.1 * math.sin(t * 0.3))
        y = H * (0.1 + 0.05 * math.cos(t * 0.25))
        g = cairo.RadialGradient(x, y, 0, x, y, 850)
        g.add_color_stop_rgba(0, *EMERALD, 0.16)
        g.add_color_stop_rgba(1, *EMERALD, 0)
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_SCREEN)
        ctx.set_source(g)
        ctx.paint()
        ctx.restore()

    def pdraw(self, ctx, key, cam, layer="full", ox=0.0, alpha=1.0):
        """Keep every framing inside the photo (no black edges), however tight the zoom."""
        ph = self.ph[key]
        s = max(cam[2], base.cover_scale(ph.w, ph.h))
        cx = min(max(cam[0], W / 2 / s), ph.w - W / 2 / s)
        cy = min(max(cam[1], H / 2 / s), ph.h - H / 2 / s)
        super().pdraw(ctx, key, (cx, cy, s), layer, ox, alpha)

    def clampcam(self, key, cam):
        ph = self.ph[key]
        s = max(cam[2], base.cover_scale(ph.w, ph.h))
        return (min(max(cam[0], W / 2 / s), ph.w - W / 2 / s), min(max(cam[1], H / 2 / s), ph.h - H / 2 / s), s)

    def P(self, key, i, cam):
        return self.to_canvas(self.LM[key][i], cam)

    def iris_glow(self, ctx, key, cam, a):
        """Emerald glow + a thin ring on each iris (refined landmarks 468 / 473 are the iris centres)."""
        if a <= 0:
            return
        L = self.LM[key]
        for c, edge in ((468, 469), (473, 474)):
            x, y = self.to_canvas(L[c], cam)
            r = max(10.0, np.linalg.norm(L[edge] - L[c]) * cam[2])
            g = cairo.RadialGradient(x, y, 0, x, y, r * 3.2)
            g.add_color_stop_rgba(0, *EMERALD, 0.55 * a)
            g.add_color_stop_rgba(1, *EMERALD, 0)
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_SCREEN)
            ctx.set_source(g)
            ctx.arc(x, y, r * 3.2, 0, 2 * math.pi)
            ctx.fill()
            ctx.restore()
            ctx.set_source_rgba(*EMERALD, 0.95 * a)
            ctx.set_line_width(3)
            ctx.arc(x, y, r * lerp(2.4, 1.15, a), 0, 2 * math.pi)
            ctx.stroke()

    def mirror_draw(self, ctx, cam, side, alpha=1.0):
        """Reflect one half of photo 02 across his fitted midline. side=-1 keeps the image-left half, +1 the right."""
        ph = self.ph["02"]
        y0, y1 = self.LM["02"][10][1] - 300, self.LM["02"][152][1] + 260
        xa = self.to_canvas((self.mid_a * y0 + self.mid_b, y0), cam)
        xb = self.to_canvas((self.mid_a * y1 + self.mid_b, y1), cam)
        mx = (xa[0] + xb[0]) / 2
        ctx.save()
        if side < 0:
            ctx.rectangle(mx, 0, W - mx, H)
        else:
            ctx.rectangle(0, 0, mx, H)
        ctx.clip()
        ctx.translate(2 * mx, 0)
        ctx.scale(-1, 1)
        paint_cam(ctx, ph.full, ph.w, ph.h, cam[0], cam[1], cam[2], alpha=alpha)
        ctx.restore()
        return mx

    def ring(self, ctx, x, y, r, frac, label, sub, col=EMERALD):
        ctx.set_source_rgba(0, 0, 0, 0.55)
        ctx.arc(x, y, r + 22, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_line_width(16)
        ctx.set_source_rgba(1, 1, 1, 0.15)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.stroke()
        ctx.set_source_rgb(*col)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(x, y, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac)
        ctx.stroke()
        self.text(ctx, label, x, y + 22, 64, shadow=False)
        self.text(ctx, sub, x, y + 62, 20, font=MONO, a=0.8, track=2, shadow=False)

    # ------------------------------------------------------------ scenes (9 lines: 0 hook … 7 turn, 8 end card)
    def frame(self, ctx, t):
        Ls = self.Ls
        self._in_end = Ls[8] <= t < self.t_logo
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        scenes = [self.sc_hook, self.sc_who, self.sc_eyes, self.sc_sym, self.sc_jaw, self.sc_body, self.sc_secret, self.sc_turn]
        for i, fn in enumerate(scenes):
            if t < Ls[i + 1]:
                fn(ctx, t)
                return
        if t < self.t_logo:
            self.sc_end(ctx, t)
        else:
            self.sc_logo(ctx, t)

    # HOOK — the Greek God poster, then the measurement scan
    def sc_hook(self, ctx, t):
        s1 = self.Ls[1]
        t_meas = self.t_(["measured", "So"], 0, s1 - 2.4)
        t_math = self.t_(["math"], 0, s1 - 0.9)
        if t < t_meas - 0.05:
            self.photo(ctx, "08", t, 0.4, 0.45, 1.0, 0.02)
            self.flash(ctx, t, 0.1, 0.7)
            g = cairo.LinearGradient(0, 1050, 0, 1650)
            g.add_color_stop_rgba(0, 0, 0, 0, 0)
            g.add_color_stop_rgba(1, 0, 0, 0, 0.7)
            ctx.set_source(g)
            ctx.rectangle(0, 1050, W, 870)
            ctx.fill()
            self.headline(ctx, [("THE GREEK GOD", self._first(["Greek", "God"], 0), WHITE), ("OF BOLLYWOOD?", self._first(["Bollywood"], 0), EMERALD)],
                          t, y0=1180, size=100, step=132)
        else:
            k = t - t_meas + 0.05
            L = self.LM["02"]
            fc = ((L[234][0] + L[454][0]) / 2, (L[10][1] + L[152][1]) / 2)
            cam = self.cam_lerp((self.ph["02"].w / 2, self.ph["02"].h * 0.45, base.cover_scale(self.ph["02"].w, self.ph["02"].h)),
                                (fc[0], fc[1] + 40, 1.75), prog(k, 0, 0.9))
            cam = self.clampcam("02", cam)
            self.pdraw(ctx, "02", cam)
            self.flash(ctx, k, 0.1, 0.6)
            self.L = L
            self.mesh_scan(ctx, cam, prog(k, 0.1, 1.0), fade=1.0)
            self.headline(ctx, [("WE MEASURED", t_meas, WHITE), ("HIS FACE.", self._first(["face"], 0), EMERALD)], t, y0=330, size=104, step=136)
            if t > t_math - 0.05:
                self.pill(ctx, "DOES THE MATH AGREE?", W / 2, 1300, t - t_math + 0.05, rgb_bg=INK, size=40)
            self.event("cut → measuring", t_meas)

    # WHO — Kaho Naa Pyaar Hai, overnight
    def sc_who(self, ctx, t):
        s0, s1 = self.Ls[1], self.Ls[2]
        t_kaho = self.t_(["Kaho"], 1, s0 + 1.4)
        t_night = self.t_(["overnight", "whole"], 1, s1 - 1.6)
        if t < t_night - 0.05:
            k = t - s0
            cam = self.pcam("05", 0.5, 0.45, 1.06 + 0.03 * k)
            self.pdraw(ctx, "05", cam)
            self.text(ctx, "HRITHIK", W / 2, 520, 250, rgb=EMERALD, a=clamp(k / 0.3), track=6, shadow=False)
            self.pdraw(ctx, "05", cam, "fg")
            self.event("name behind him", s0)
            if t > t_kaho - 0.05:
                self.stamp(ctx, "KAHO NAA PYAAR HAI", W / 2, 1250, t - t_kaho + 0.05, rgb=WHITE, size=54, rot=-4)
                self.pill(ctx, "THE DEBUT · 2000", W / 2, 1390, t - t_kaho - 0.3, rgb_bg=EMERALD, rgb_fg=INK, size=34)
        else:
            k = t - t_night + 0.05
            if k < 0.3:
                self.stripe_wipe(ctx, lambda ox: self.pdraw(ctx, "05", self.pcam("05", 0.5, 0.45, 1.1)),
                                 lambda ox: self.photo(ctx, "07", k, 0.5, 0.3, 1.0, 0.03), prog(k, 0, 0.3))
            else:
                self.photo(ctx, "07", k, 0.5, 0.3, 1.0, 0.03)
            self.event("wipe → overnight", t_night)
            self.stamp(ctx, "OVERNIGHT", W / 2, 1300, k - 0.35, rgb=EMERALD, size=80, rot=-6)

    # 01 THE EYES — iris glow, then the eye-gap ruler on the frontal photo
    def sc_eyes(self, ctx, t):
        s0, s1 = self.Ls[2], self.Ls[3]
        t_green = self.t_(["green", "Light"], 2, s0 + 1.2)
        t_wide = self.t_(["wide", "apart"], 2, t_green + 1.6)
        t_space = self.t_(["space", "half"], 2, s1 - 1.0)
        if t < t_wide - 0.1:
            k = t - s0
            L = self.LM["01"]
            ec = ((L[33][0] + L[263][0]) / 2, (L[159][1] + L[386][1]) / 2)
            cam = self.clampcam("01", self.cam_lerp(self.pcam("01", 0.5, 0.45, 1.04), (ec[0], ec[1] + 60, 1.55), prog(k, 0.3, 1.2)))
            self.pdraw(ctx, "01", cam)
            self.iris_glow(ctx, "01", cam, e_out(prog(t, t_green - 0.1, 0.5)))
            if t > t_green - 0.05:
                self.pill(ctx, "LIGHT GREEN", W / 2, 1180, t - t_green + 0.05, rgb_bg=EMERALD, rgb_fg=INK, size=44)
                self.event("iris glow", t_green)
            self.section_title(ctx, "01", "THE EYES", t, s0, dur=0.85)
        else:
            k = t - t_wide + 0.1
            L = self.LM["02"]
            ec = ((L[33][0] + L[263][0]) / 2, (L[159][1] + L[386][1]) / 2)
            cam = self.clampcam("02", (ec[0], ec[1] + 80, 2.6 + 0.08 * k))
            self.pdraw(ctx, "02", cam)
            self.flash(ctx, k, 0.1, 0.5)
            # three boxes: left eye · the gap · right eye
            xs = [self.P("02", i, cam)[0] for i in (33, 133, 362, 263)]
            yc = self.to_canvas((0, ec[1]), cam)[1]
            bh = self.eye_w * cam[2] * 0.8
            for j, (xa, xb, col) in enumerate(((xs[0], xs[1], WHITE), (xs[1], xs[2], EMERALD), (xs[2], xs[3], WHITE))):
                a = e_out(prog(k, 0.15 + 0.12 * j, 0.3))
                if a <= 0:
                    continue
                ctx.set_source_rgba(*col, (0.18 if j != 1 else 0.3) * a)
                ctx.rectangle(min(xa, xb), yc - bh / 2, abs(xb - xa), bh)
                ctx.fill()
                ctx.set_source_rgba(*col, a)
                ctx.set_line_width(3)
                ctx.rectangle(min(xa, xb), yc - bh / 2, abs(xb - xa), bh)
                ctx.stroke()
            if t > t_space - 0.05:
                n = self.gap * e_out(prog(t, t_space - 0.05, 0.6))
                self.pill(ctx, f"GAP = {n:.1f} EYES", W / 2, yc + bh / 2 + 100, t - t_space + 0.05, rgb_bg=EMERALD, rgb_fg=INK, size=44)
            self.pill(ctx, "WIDE-SET", W / 2, yc - bh / 2 - 110, k - 0.2, rgb_bg=WHITE, rgb_fg=INK, size=40)
            self.event("eye ruler", t_wide)

    # 02 SYMMETRY — the mirror fold
    def sc_sym(self, ctx, t):
        s0, s1 = self.Ls[3], self.Ls[4]
        t_mirror = self.t_(["Mirror"], 3, s0 + 1.3)
        t_nothing = self.t_(["nothing", "moves"], 3, t_mirror + 1.0)
        t_match = self.t_(["match", "Left"], 3, s1 - 2.2)
        t_pct = self.t_(["ninety", "percent"], 3, s1 - 1.3)
        L = self.LM["02"]
        fc = ((L[234][0] + L[454][0]) / 2, (L[10][1] + L[152][1]) / 2)
        cam = self.clampcam("02", (fc[0], fc[1] + 30, 1.9 + 0.03 * (t - s0)))
        self.pdraw(ctx, "02", cam)
        # the axis draws down his face
        y0, y1 = L[10][1] - 300, L[152][1] + 260
        pa = self.to_canvas((self.mid_a * y0 + self.mid_b, y0), cam)
        pb = self.to_canvas((self.mid_a * y1 + self.mid_b, y1), cam)
        p = e_io(prog(t, t_mirror - 0.3, 0.5))
        if t > t_mirror - 0.3:
            # mirror fold: left half reflected, then the right half, then back to the real face
            u = t - t_mirror
            if 0 <= u < 1.1:
                side = -1 if u < 0.55 else 1
                fold = e_out(prog(u % 0.55, 0, 0.2))
                self.mirror_draw(ctx, cam, side, alpha=fold)
                self.pill(ctx, "LEFT × LEFT" if side < 0 else "RIGHT × RIGHT", W / 2, 1180, (u % 0.55) - 0.02, rgb_bg=WHITE, rgb_fg=INK, size=36)
                self.event("mirror fold", t_mirror)
            elif u >= 1.1:
                # ghost overlay: the mirrored face at half opacity on top of the real one
                ga = 0.5 * e_out(prog(u, 1.1, 0.3)) * (1 - prog(t, t_pct + 0.6, 0.4))
                ctx.save()
                mx = (pa[0] + pb[0]) / 2
                ctx.translate(2 * mx, 0)
                ctx.scale(-1, 1)
                ph = self.ph["02"]
                paint_cam(ctx, ph.full, ph.w, ph.h, cam[0], cam[1], cam[2], alpha=ga)
                ctx.restore()
                if t > t_nothing:
                    self.pill(ctx, "ALMOST NOTHING MOVES", W / 2, 300, t - t_nothing, rgb_bg=WHITE, rgb_fg=INK, size=38)
        if p > 0:
            self.dotted(ctx, [pa, pb], p, rgb=EMERALD, width=5, dash=(10, 10))
        if t > t_match - 0.1:
            frac = 0.983 * e_out(prog(t, t_match - 0.1, 1.0))
            self.ring(ctx, W / 2, 1420, 120, frac, f"{frac * 100:.0f}%", "L / R MATCH")
            self.event("symmetry ring", t_match)
        self.section_title(ctx, "02", "SYMMETRY", t, s0, dur=0.85)

    # 03 THE JAW — measured on 02, then the tuxedo still
    def sc_jaw(self, ctx, t):
        s0, s1 = self.Ls[4], self.Ls[5]
        t_sq = self.t_(["Square", "wide"], 4, s0 + 1.2)
        t_pct = self.t_(["eighty", "percent"], 4, t_sq + 0.9)
        t_sc = self.t_(["sculpted", "That's"], 4, s1 - 1.3)
        if t < t_sc - 0.1:
            L = self.LM["02"]
            fc = ((L[234][0] + L[454][0]) / 2, (L[2][1] + L[152][1]) / 2)
            cam = self.clampcam("02", (fc[0], fc[1] - 60, 1.9))
            self.pdraw(ctx, "02", cam)
            pts = [self.P("02", i, cam) for i in base.JAW]
            p = e_io(prog(t, t_sq - 0.2, 0.8))
            end = self.dotted(ctx, pts, p, rgb=WHITE, width=6)
            if end and p < 1:
                self.node(ctx, *end, 9, rgb=EMERALD)
            if t > t_pct - 0.1:
                age = t - t_pct + 0.1
                fy = self.P("02", 234, cam)[1]
                jy = self.P("02", 172, cam)[1] + 6
                for (ia, ib, y, col, lab) in ((234, 454, fy, WHITE, "FACE"), (172, 397, jy, EMERALD, "JAW")):
                    xa, xb = self.P("02", ia, cam)[0], self.P("02", ib, cam)[0]
                    pw = e_out(prog(age, 0 if lab == "FACE" else 0.2, 0.4))
                    mid = (xa + xb) / 2
                    ctx.set_source_rgb(*col)
                    ctx.rectangle(mid - (mid - xa) * pw, y - 3, (xb - xa) * pw, 6)
                    ctx.fill()
                    for xx in (mid - (mid - xa) * pw, mid + (xb - mid) * pw):
                        ctx.rectangle(xx - 2, y - 16, 4, 32)
                        ctx.fill()
                n = round(self.jaw_pct * e_out(prog(age, 0.2, 0.6)))
                self.pill(ctx, f"JAW = {n}% OF FACE", W / 2, 1320, age - 0.1, rgb_bg=EMERALD, rgb_fg=INK, size=40)
                self.event("jaw ratio", t_pct)
            self.section_title(ctx, "03", "THE JAW", t, s0, dur=0.85)
        else:
            k = t - t_sc + 0.1
            cam = self.pcam("06", 0.45, 0.4, 1.06 + 0.05 * k)
            if k < 0.3:
                self.stripe_wipe(ctx, lambda ox: self.pdraw(ctx, "02", self.pcam("02", 0.5, 0.3, 1.6)),
                                 lambda ox: self.pdraw(ctx, "06", cam), prog(k, 0, 0.3))
            else:
                self.pdraw(ctx, "06", cam)
            pts = [self.P("06", i, cam) for i in base.JAW]
            self.dotted(ctx, pts, e_io(prog(k, 0.35, 0.6)), rgb=WHITE, width=5)
            self.stamp(ctx, "SCULPTED", W / 2, 1330, k - 0.4, rgb=GOLD, size=80, rot=-6)
            self.event("wipe → sculpted", t_sc)

    # THE BODY — past fifty
    def sc_body(self, ctx, t):
        s0, s1 = self.Ls[5], self.Ls[6]
        t_fifty = self.t_(["fifty", "Past"], 5, s0 + 1.0)
        t_like = self.t_(["like", "looks"], 5, s1 - 0.8)
        if t < t_like - 0.1:
            k = t - s0
            cam = self.pcam("03", 0.5, 0.4, 1.02 + 0.03 * k)
            self.pdraw(ctx, "03", cam, "bg")
            n = round(50 * e_out(prog(t, t_fifty - 0.15, 0.8)))
            self.text(ctx, f"{n}+", W / 2, 780, 520, rgb=EMERALD, a=clamp((t - t_fifty + 0.15) / 0.2), track=-8, shadow=False)
            self.pdraw(ctx, "03", cam, "fg")
            self.pill(ctx, "AGE", W / 2, 300, t - t_fifty, rgb_bg=WHITE, rgb_fg=INK, size=36)
            self.section_title(ctx, "", "THE BODY", t, s0 + 0.02, dur=max(0.5, min(0.8, t_fifty - s0 - 0.3)), kicker="AND")
            self.event("50+ behind him", t_fifty)
        else:
            k = t - t_like + 0.1
            s = 1.0 + 0.15 * (1 - e_out(prog(k, 0, 0.4)))
            self.photo(ctx, "10", 0, 0.5, 0.4, s, 0.0)
            self.flash(ctx, k, 0.12, 0.85)
            self.headline(ctx, [("STILL.", t_like - 0.05, EMERALD)], t, y0=320, size=130)
            self.event("poster slam", t_like)

    # THE REAL SECRET — he never overdresses
    def sc_secret(self, ctx, t):
        s0, s1 = self.Ls[6], self.Ls[7]
        t_sec = self.t_(["secret"], 6, s0 + 0.6)
        t_over = self.t_(["overdresses", "never"], 6, t_sec + 1.0)
        t_white = self.t_(["white", "open"], 6, t_over + 0.8)
        t_tie = self.t_(["tie", "loose"], 6, t_white + 0.7)
        t_face = self.t_(["face", "rest"], 6, s1 - 1.0)
        panel_end = t_sec + 1.0
        if t < panel_end:
            self.photo(ctx, "09", t - s0, 0.4, 0.5, 1.05)
            self.pill(ctx, "THE REAL SECRET", W / 2, 300, t - s0 - 0.05, rgb_bg=INK, size=40)
            self.section_title(ctx, "", "LESS IS MORE", t, t_sec - 0.1, dur=0.9, kicker="THE REAL SECRET")
            return
        if t < t_face - 0.1:
            k = t - panel_end
            cam = self.pcam("04", 0.4, 0.5, 1.04 + 0.03 * k)
            self.pdraw(ctx, "04", cam)
            if t > t_over:
                self.pill(ctx, "NEVER OVERDRESSES", W / 2, 300, t - t_over, rgb_bg=WHITE, rgb_fg=INK, size=40)
            ph = self.ph["04"]
            self.arrow_label(ctx, self.to_canvas((ph.w * 0.34, ph.h * 0.55), cam), (W - 120, 900), "OPEN WHITE SHIRT", t - t_white, bg=WHITE, fg=INK, anchor="r")
            self.arrow_label(ctx, self.to_canvas((ph.w * 0.42, ph.h * 0.72), cam), (120, 1150), "LOOSE TIE", t - t_tie, bg=EMERALD, fg=INK, anchor="l")
            for nm, tt in (("shirt", t_white), ("tie", t_tie)):
                if t > tt:
                    self.event(f"secret {nm}", tt)
        else:
            k = t - t_face + 0.1
            L = self.LM["07"]
            fc = ((L[234][0] + L[454][0]) / 2, (L[10][1] + L[152][1]) / 2)
            cam = self.clampcam("07", self.cam_lerp(self.pcam("07", 0.5, 0.3, 1.0), (fc[0], fc[1] + 80, 1.5), prog(k, 0.1, 0.8)))
            self.whip(ctx, lambda ox: self.pdraw(ctx, "04", self.pcam("04", 0.4, 0.5, 1.08), ox=ox), lambda ox: self.pdraw(ctx, "07", cam, ox=ox), prog(k, 0, 0.28))
            self.brackets(ctx, 170, 420, 910, 1400, e_back(prog(k, 0.3, 0.45), 1.6), rgb=EMERALD)
            self.pill(ctx, "THE FACE DOES THE REST", W / 2, 1520 - 80, k - 0.45, rgb_bg=EMERALD, rgb_fg=INK, size=36)
            self.event("whip → face", t_face)

    # TURN
    def sc_turn(self, ctx, t):
        s0, s1 = self.Ls[7], self.Ls[8]
        t_but = self.t_(["But", "but"], 7, (s0 + s1) / 2)
        t_disc = self.t_(["discipline"], 7, s1 - 0.7)
        if t < t_but - 0.05:
            self.photo(ctx, "01", t - s0, 0.5, 0.42, 1.06, 0.03, layer="grey")
            self.pill(ctx, "THE FACE: HIS", W / 2, 300, t - s0 - 0.15, rgb_bg=WHITE, rgb_fg=INK, size=38)
        else:
            k = t - t_but + 0.05
            self.whip(ctx, lambda ox: self.photo(ctx, "01", t - s0, 0.5, 0.42, 1.1, 0.0, layer="grey", ox=ox),
                      lambda ox: self.photo(ctx, "03", k, 0.5, 0.4, 1.06, 0.03, ox=ox), prog(k, 0, 0.28))
            self.event("whip → discipline", t_but)
            self.pill(ctx, "THE DISCIPLINE: YOURS", W / 2, 300, k - 0.15, rgb_bg=EMERALD, rgb_fg=INK, size=38)
            if t > t_disc - 0.05:
                self.stamp(ctx, "DISCIPLINE", W / 2, 1320, t - t_disc + 0.05, rgb=WHITE, size=80, rot=-5)

    # END — base card, re-indexed to line 8, first card emerald
    def sc_end(self, ctx, t):
        saved = self.Ls
        self.Ls = list(saved[2:]) + [saved[-1]] * 2
        ice = base.ICE
        base.ICE = EMERALD
        try:
            base.Reel.sc_end(self, ctx, t)
        finally:
            self.Ls = saved
            base.ICE = ice

    def shot_face_end(self, ctx, cam):
        self.photo(ctx, "07", 1.0, 0.5, 0.3, 1.0)

    def caption(self, ctx, t):
        if t >= self.Ls[8] - 0.05:
            return
        srk.Reel.caption(self, ctx, t)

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

    def compose(self, t):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(s)
        self.frame(ctx, t)
        self.haze(ctx, t)
        self.credit(ctx, t)
        self.caption(ctx, t)
        s.flush()
        if t < self.Ls[8]:
            buf = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
            light = buf[96:142, 52:90, :3].mean() > 170
            self.mark(ctx, 52, 96, 46, dark=light, a=0.95)
            s.flush()
        self.finish(s, t)
        base._KEEP.clear()
        return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--stills", nargs="*", type=float)
    ap.add_argument("--audio-only", action="store_true")
    a = ap.parse_args()
    reel = Reel(a.work)
    reel.build_chunks()
    R = a.work / "render"
    R.mkdir(exist_ok=True)
    print("sections:", [round(x, 2) for x in reel.Ls], "logo", round(reel.t_logo, 2), "total", round(reel.T, 2),
          "gap", round(reel.gap, 2), "jaw", reel.jaw_pct)
    if a.stills is not None:
        for t in a.stills:
            reel.compose(t).write_to_png(str(R / f"s_{t:05.2f}.png"))
        return
    if not a.audio_only:
        vid = R / "video.mp4"
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-an", str(vid)], stdin=subprocess.PIPE)
        for i in range(int(round(reel.T * FPS))):
            p.stdin.write(bytes(reel.compose(i / FPS).get_data()))
        p.stdin.close()
        assert p.wait() == 0
        (R / "events.json").write_text(json.dumps(reel.events, indent=1))
    else:
        reel.events = json.loads((R / "events.json").read_text())
    wav = R / "audio.wav"
    sn.build_audio(reel, wav)
    out = R / "hrithik_god.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(R / "video.mp4"), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.84:level=false,aresample=48000", "-c:a", "aac", "-b:a", "256k",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print("done:", out)


if __name__ == "__main__":
    main()
