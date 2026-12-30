"""Reaction reel: "Sanjay Dutt — Baba" — 9:16, photos only, generated voice, FORMA styling with a poster-red accent.

    python studio/reels/sanjay_baba.py studio/work/sanjay            # → render/sanjay_baba.mp4
    python studio/reels/sanjay_baba.py studio/work/sanjay --stills 1 5 ...

Photos in <work>/img (2x upscales): 01 candid vest + tattoos, 02 Vaastav poster, 03 "Sanju" newspaper art, 04 red pop-art,
05 Vaastav close-up, 06 90s shirtless, 07 "BABA" poster, 08 90s suit headshot, 09 temple.
Built on saif_nawab.Reel (headlines, stamps, bubbles, arrow labels, stripe wipes, end card, logo, score).
New here: a live voice waveform drawn from his narration, a "volume" meter that never peaks, poster-red haze.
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
import saif_nawab as sn  # noqa: E402
import sid_face as base  # noqa: E402
import srk_face as srk  # noqa: E402
from render import rounded  # noqa: E402
from sid_face import (DISPLAY, FPS, H, INK, LEAD, LIME, MONO, ORANGE, WHITE, W, Photo, clamp,  # noqa: E402
                      e_back, e_io, e_out, lerp, prog)

RED = (0xD7 / 255, 0x1E / 255, 0x28 / 255)
GOLD = sn.GOLD
TAIL = 5.4
CREDITS = ("PHOTOS: PRESS ARCHIVE · VAASTAV (1999) · CINEMAAJAKAL",
           "FAN ART: SANJU NEWSPRINT · BABA POSTER (SAK) · FAN EDIT")


class Reel(sn.Reel):
    def __init__(self, work: Path):  # noqa: C901
        import mediapipe as mp

        self.work = work
        seg = mp.solutions.selfie_segmentation.SelfieSegmentation(model_selection=1)
        self.ph = {p.stem: Photo(p, seg) for p in sorted((work / "img").glob("0*.png"))}
        self.v = {}
        self.words = json.loads((work / "voice" / "words.json").read_text())
        self.lines = json.loads((work / "voice" / "lines.json").read_text())
        self.narr = sf.info(str(work / "voice" / "narration.wav")).duration
        self.T = LEAD + self.narr + TAIL
        self.Ls = [ln["start"] + LEAD for ln in self.lines]
        self.t_logo = LEAD + self.narr + 1.9
        rng = np.random.default_rng(4)
        self.grain = [cv2.GaussianBlur(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (0, 0), 0.7) for _ in range(6)]
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        self.vig = np.clip(r - 0.6, 0, 1) ** 1.6 * 0.5
        self.events = []
        self._in_end = False
        self._mask_cache = {}
        self.cam_wide = (0.0, 0.0, 1.0)
        # voice envelope for the waveform (100 values / s)
        a, sr = sf.read(str(work / "voice" / "narration.wav"), dtype="float32")
        hop = sr // 100
        env = np.array([np.sqrt(np.mean(a[i:i + hop] ** 2)) for i in range(0, len(a) - hop, hop)])
        self.env = env / (np.percentile(env, 98) + 1e-9)

    # ------------------------------------------------------------ look
    def stripe_wipe(self, ctx, draw_a, draw_b, u, cols=(RED, ORANGE, GOLD)):
        srk.Reel.stripe_wipe(self, ctx, draw_a, draw_b, u, cols=cols)

    def haze(self, ctx, t):
        x = W * (0.85 + 0.1 * math.sin(t * 0.35))
        y = H * (0.12 + 0.06 * math.cos(t * 0.27))
        g = cairo.RadialGradient(x, y, 0, x, y, 850)
        g.add_color_stop_rgba(0, *RED, 0.2)
        g.add_color_stop_rgba(1, *RED, 0)
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_SCREEN)
        ctx.set_source(g)
        ctx.paint()
        ctx.restore()

    def photo(self, ctx, key, k, fx=0.5, fy=0.42, mult=1.04, push=0.035, layer="full", ox=0.0):
        cam = self.pcam(key, fx, fy, mult + push * k)
        self.pdraw(ctx, key, cam, layer, ox=ox)
        return cam

    def wave(self, ctx, t, y, h, a=1.0, col=WHITE, n=46):
        """Live waveform of his voice around time t (bars mirrored about y)."""
        if a <= 0:
            return
        bw = (W - 160) / n
        for i in range(n):
            tt = t - LEAD + (i - n / 2) * 0.03
            j = int(tt * 100)
            v = self.env[j] if 0 <= j < len(self.env) else 0.0
            v = clamp(v) * (1 - 0.5 * abs(i - n / 2) / (n / 2))
            hh = 8 + h * v
            rounded(ctx, 80 + i * bw + 2, y - hh / 2, bw - 4, hh, (bw - 4) / 2)
            ctx.set_source_rgba(*col, a * (0.55 + 0.45 * (i == n // 2)))
            ctx.fill()

    def lineage_card(self, ctx, x, y, cw, chh, rot, kk, top, word, col):
        ctx.save()
        ctx.translate(x + cw / 2, y + chh / 2)
        ctx.rotate(math.radians(rot) * (2 - kk))
        ctx.translate(-cw / 2, -chh / 2)
        rounded(ctx, 0, 0, cw, chh, 30)
        ctx.set_source_rgb(*col)
        ctx.fill()
        fg = INK if col in (GOLD, WHITE) else WHITE
        self.text(ctx, top, cw / 2, 90, 30, font=MONO, rgb=fg, a=0.8, track=3, shadow=False)
        for j, ln in enumerate(word.split("\n")):
            self.text(ctx, ln, cw / 2, 250 + j * 80, 72, rgb=fg, shadow=False)
        ctx.restore()

    # ------------------------------------------------------------ scenes
    def frame(self, ctx, t):
        Ls = self.Ls
        self._in_end = Ls[7] <= t < self.t_logo
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        scenes = [self.sc_hook, self.sc_who, self.sc_voice, self.sc_swagger, self.sc_heart, self.sc_today, self.sc_turn]
        for i, fn in enumerate(scenes):
            if t < Ls[i + 1]:
                fn(ctx, t)
                return
        if t < self.t_logo:
            self.sc_end(ctx, t)
        else:
            self.sc_logo(ctx, t)

    # HOOK — Vaastav close-up, the room changes, then the BABA poster slams in
    def sc_hook(self, ctx, t):
        s1 = self.Ls[1]
        t_changes = self.t_(["changes"], 0, 2.0)
        t_not = self.t_(["not", "acting"], 0, s1 - 2.2)
        t_baba = self.t_(["Baba"], 0, s1 - 0.8)
        if t < t_changes - 0.05:
            self.photo(ctx, "05", t, 0.5, 0.36, 1.25, -0.06)
            self.grad_top(ctx, 900, 0.6)
            self.headline(ctx, [("HE WALKS IN.", -0.08, WHITE), ("THE ROOM", self._first(["room"], 0), WHITE)], t, y0=330, size=112, step=140)
        elif t < t_baba - 0.08:
            k = t - t_changes + 0.05
            # "the room changes": colour drains to black-and-white with a red flash, then the shirtless 90s shot
            if t < t_not - 0.05:
                self.photo(ctx, "05", t, 0.5, 0.36, 1.19, 0.0, layer="grey")
                self.flash(ctx, k, 0.12, 0.8)
                ctx.set_source_rgba(*RED, 0.25 * (1 - prog(k, 0, 0.5)))
                ctx.paint()
                self.headline(ctx, [("THE ROOM", -1, WHITE), ("CHANGES.", t_changes, RED)], t, y0=330, size=112, step=140)
            else:
                kk = t - t_not + 0.05
                self.stripe_wipe(ctx, lambda ox: self.photo(ctx, "05", t, 0.5, 0.36, 1.2, 0.0, layer="grey"),
                                 lambda ox: self.photo(ctx, "06", kk, 0.5, 0.32, 1.05), prog(kk, 0, 0.3)) if kk < 0.3 else self.photo(ctx, "06", kk, 0.5, 0.32, 1.05)
                self.grad_top(ctx, 700, 0.5)
                self.headline(ctx, [("THAT'S NOT", t_not + 0.05, WHITE), ("ACTING.", self._first(["acting"], 0), WHITE)], t, y0=1180, size=104, step=136)
                self.event("wipe → 90s", t_not)
        else:
            k = t - t_baba + 0.08
            s = 1.0 + 0.12 * (1 - e_out(prog(k, 0, 0.35)))
            self.photo(ctx, "07", 0, 0.5, 0.5, s, 0.0)
            self.flash(ctx, k, 0.12, 0.9)
            self.headline(ctx, [("THAT'S BABA.", t_baba - 0.05, RED)], t, y0=1330, size=110)
            self.event("BABA poster slam", t_baba)

    # WHO — newsprint, family cards, then the 90s shirtless shot
    def sc_who(self, ctx, t):
        s0, s1 = self.Ls[1], self.Ls[2]
        t_sunil = self.t_(["Sunil"], 1, s0 + 0.3)
        t_nargis = self.t_(["Nargis"], 1, t_sunil + 0.8)
        t_roy = self.t_(["royalty", "film"], 1, t_nargis + 1.2)
        t_built = self.t_(["built", "presence"], 1, s1 - 2.0)
        if t < t_built - 0.05:
            k = t - s0
            self.photo(ctx, "03", k, 0.5, 0.45, 1.0)
            ctx.set_source_rgba(0, 0, 0, 0.45 * e_out(prog(t, t_sunil - 0.1, 0.4)))
            ctx.paint()
            for i, (tt, top, word, col, rot) in enumerate(((t_sunil, "SON OF", "SUNIL\nDUTT", GOLD, -4), (t_nargis, "AND", "NARGIS", RED, 4))):
                kk = e_back(prog(t - tt + 0.1, 0, 0.45), 1.8)
                if kk <= 0:
                    continue
                cw, chh = 420, 420
                x = W / 2 - cw - 30 if i == 0 else W / 2 + 30
                self.lineage_card(ctx, x, 640 + (1 - kk) * 500, cw, chh, rot, kk, top, word, col)
                self.event(f"family card {i}", tt)
            if t > t_roy - 0.05:
                self.stamp(ctx, "FILM ROYALTY", W / 2, 1250, t - t_roy + 0.05, rgb=GOLD, size=70, rot=-5)
                self.crown(ctx, W / 2, 1100 - lerp(160, 0, e_back(prog(t, t_roy + 0.1, 0.4), 2.4)), 90, a=clamp((t - t_roy - 0.1) / 0.1), rgb=GOLD)
        else:
            k = t - t_built + 0.05
            self.stripe_wipe(ctx, lambda ox: self.photo(ctx, "03", t - s0, 0.5, 0.45, 1.0),
                             lambda ox: self.photo(ctx, "02", k, 0.5, 0.45, 1.04), prog(k, 0, 0.3)) if k < 0.3 else self.photo(ctx, "02", k, 0.5, 0.45, 1.04)
            self.pill(ctx, "NOBODY COULD COPY IT", W / 2, 1300, k - 0.3, rgb_bg=RED, size=40)
            self.event("wipe → presence", t_built)

    # 01 THE VOICE — live waveform, three words, a meter that never peaks
    def sc_voice(self, ctx, t):
        s0, s1 = self.Ls[2], self.Ls[3]
        tw = {w: self.t_([w], 2, s0 + 1.2 + 0.5 * i) for i, w in enumerate(("Deep", "slow", "rough"))}
        t_never = self.t_(["never", "raises"], 2, s1 - 2.4)
        t_hear = self.t_(["hear", "every"], 2, s1 - 0.9)
        k = t - s0
        self.photo(ctx, "08", k, 0.5, 0.4, 1.05, 0.03)
        g = cairo.LinearGradient(0, 1000, 0, 1600)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.6)
        ctx.set_source(g)
        ctx.rectangle(0, 1000, W, 920)
        ctx.fill()
        if t < t_never - 0.05:
            self.wave(ctx, t, 1180, 230, a=e_out(prog(k, 0.5, 0.4)))
            for i, (w, col) in enumerate((("Deep", RED), ("slow", GOLD), ("rough", WHITE))):
                self.pill(ctx, w.upper(), W / 2 + (i - 1) * 300, 360, t - tw[w], rgb_bg=col, rgb_fg=INK if col != RED else WHITE, size=44)
                if t > tw[w]:
                    self.event(f"voice word {w}", tw[w])
        else:
            # the volume meter: it rises... and stops well short of the red zone
            kk = t - t_never + 0.05
            x0, y0, w, h = 140, 1150, 800, 56
            rounded(ctx, x0, y0, w, h, h / 2)
            ctx.set_source_rgba(0, 0, 0, 0.6)
            ctx.fill()
            ctx.set_source_rgba(*RED, 0.35)
            rounded(ctx, x0 + w * 0.75, y0, w * 0.25, h, h / 2)
            ctx.fill()
            lvl = 0.42 * e_out(prog(kk, 0.05, 0.6)) + 0.03 * math.sin(kk * 9)
            rounded(ctx, x0 + 6, y0 + 6, (w - 12) * lvl, h - 12, (h - 12) / 2)
            ctx.set_source_rgb(*LIME)
            ctx.fill()
            self.text(ctx, "VOLUME", x0, y0 - 24, 30, font=MONO, align="l", track=3)
            self.text(ctx, "NEVER RAISED", x0 + w, y0 - 24, 30, font=MONO, align="r", track=2, rgb=RED)
            self.event("volume meter", t_never)
            if t > t_hear - 0.05:
                self.stamp(ctx, "EVERY WORD LANDS", W / 2, 1380, t - t_hear + 0.05, rgb=WHITE, size=58, rot=-4)
        self.section_title(ctx, "01", "THE VOICE", t, s0, dur=0.85)

    # 02 THE SWAGGER — pop-art shoulders, the eyes, Vaastav
    def sc_swagger(self, ctx, t):
        s0, s1 = self.Ls[3], self.Ls[4]
        t_sh = self.t_(["shoulders"], 3, s0 + 1.3)
        t_eyes = self.t_(["half-closed", "half", "eyes"], 3, t_sh + 0.8)
        t_vaas = self.t_(["Vaastav"], 3, t_eyes + 1.0)
        t_dang = self.t_(["dangerous"], 3, s1 - 0.6)
        if t < t_eyes - 0.05:
            cam = self.photo(ctx, "04", t - s0, 0.55, 0.42, 1.04)
            ph = self.ph["04"]
            if t > t_sh - 0.05:
                pt = self.to_canvas((ph.w * 0.83, ph.h * 0.46), cam)
                self.arrow_label(ctx, pt, (W - 120, pt[1] + 330), "THE SHOULDERS", t - t_sh + 0.05, bg=WHITE, fg=INK, anchor="r")
                self.event("shoulders", t_sh)
            self.section_title(ctx, "02", "THE SWAGGER", t, s0, dur=0.85)
        elif t < t_vaas - 0.08:
            k = t - t_eyes + 0.05
            cam = self.pcam("08", 0.5, 0.33, 1.55 + 0.04 * k)
            self.pdraw(ctx, "08", cam)
            ph = self.ph["08"]
            # a letterbox slit closes over the eye line: "half-closed"
            ey = self.to_canvas((0, ph.h * 0.32), cam)[1]
            gap = lerp(H, 260, e_io(prog(k, 0.05, 0.5)))
            ctx.set_source_rgba(0, 0, 0, 0.82)
            ctx.rectangle(0, 0, W, ey - gap / 2)
            ctx.rectangle(0, ey + gap / 2, W, H)
            ctx.fill()
            self.pill(ctx, "HALF-CLOSED EYES", W / 2, ey + gap / 2 + 90, k - 0.3, rgb_bg=RED, size=40)
            self.event("eye slit", t_eyes)
        else:
            k = t - t_vaas + 0.08
            if k < 0.3:
                self.stripe_wipe(ctx, lambda ox: self.pdraw(ctx, "08", self.pcam("08", 0.5, 0.33, 1.6)),
                                 lambda ox: self.photo(ctx, "02", k, 0.5, 0.5, 1.0), prog(k, 0, 0.3))
            else:
                self.photo(ctx, "02", k, 0.5, 0.5, 1.0)
            self.event("wipe → Vaastav", t_vaas)
            self.pill(ctx, "EVEN SITTING STILL", W / 2, 300, k - 0.3, rgb_bg=WHITE, rgb_fg=INK, size=40)
            if t > t_dang - 0.05:
                self.stamp(ctx, "DANGEROUS", W / 2, 1330, t - t_dang + 0.05, rgb=RED, size=80, rot=-6)

    # 03 THE HEART — the smile, Munna Bhai
    def sc_heart(self, ctx, t):
        s0, s1 = self.Ls[4], self.Ls[5]
        t_munna = self.t_(["Munna"], 4, s0 + 1.3)
        t_other = self.t_(["other", "side"], 4, t_munna + 0.9)
        t_bro = self.t_(["brother", "big"], 4, s1 - 1.6)
        k = t - s0
        cam = self.photo(ctx, "01", k, 0.45, 0.3, 1.0, 0.03)
        if t > t_munna - 0.05:
            self.pill(ctx, "MUNNA BHAI", W / 2, 1180, t - t_munna + 0.05, rgb_bg=GOLD, rgb_fg=INK, size=44)
        if t > t_other:
            self.bubble(ctx, W / 2 - 170, 330, "JADOO KI JHAPPI", t - t_other, RED, rot=-4, size=46)
            self.event("jhappi bubble", t_other)
        if t > t_bro - 0.05:
            self.stamp(ctx, "BIG BROTHER ENERGY", W / 2, 1340, t - t_bro + 0.05, rgb=GOLD, size=56, rot=-4)
        self.section_title(ctx, "03", "THE HEART", t, s0, dur=0.85)

    # THE LOOK TODAY — beard, tattoos, vest + denim; then the temple
    def sc_today(self, ctx, t):
        s0, s1 = self.Ls[5], self.Ls[6]
        t_beard = self.t_(["Silver", "beard"], 5, s0 + 1.2)
        t_tat = self.t_(["tattoos"], 5, t_beard + 0.8)
        t_vest = self.t_(["vest", "white"], 5, t_tat + 0.8)
        t_fade = self.t_(["didn't", "fade"], 5, s1 - 1.5)
        t_heavy = self.t_(["heavier"], 5, s1 - 0.6)
        if t < t_fade - 0.05:
            k = t - s0
            cam = self.photo(ctx, "01", k, 0.5, 0.45, 1.02, 0.02)
            ph = self.ph["01"]
            P = lambda fx, fy: self.to_canvas((ph.w * fx, ph.h * fy), cam)  # noqa: E731
            self.arrow_label(ctx, P(0.45, 0.24), (110, 520), "SILVER BEARD", t - t_beard, bg=WHITE, fg=INK, anchor="l")
            self.arrow_label(ctx, P(0.72, 0.42), (W - 100, 760), "THE INK", t - t_tat, bg=RED, anchor="r")
            self.arrow_label(ctx, P(0.21, 0.72), (110, 1080), "THE INK", t - t_tat - 0.15, bg=RED, anchor="l")
            self.arrow_label(ctx, P(0.5, 0.6), (W - 100, 1220), "WHITE VEST + DENIM", t - t_vest, bg=GOLD, fg=INK, anchor="r", size=30)
            for nm, tt in (("beard", t_beard), ("tattoos", t_tat), ("vest", t_vest)):
                if t > tt:
                    self.event(f"today {nm}", tt)
            self.section_title(ctx, "", "THE LOOK TODAY", t, s0 + 0.05, dur=0.8, kicker="AND")
        else:
            k = t - t_fade + 0.05
            if k < 0.3:
                self.stripe_wipe(ctx, lambda ox: self.photo(ctx, "01", t - s0, 0.5, 0.45, 1.02, 0.02),
                                 lambda ox: self.photo(ctx, "09", k, 0.55, 0.4, 1.02), prog(k, 0, 0.3))
            else:
                self.photo(ctx, "09", k, 0.55, 0.4, 1.02)
            self.event("wipe → temple", t_fade)
            self.pill(ctx, "DIDN'T FADE", W / 2, 300, k - 0.3, rgb_bg=WHITE, rgb_fg=INK, size=40)
            if t > t_heavy - 0.05:
                self.stamp(ctx, "GOT HEAVIER", W / 2, 1330, t - t_heavy + 0.05, rgb=GOLD, size=76, rot=-5)

    # TURN — you can't copy Baba / the calm
    def sc_turn(self, ctx, t):
        s0, s1 = self.Ls[6], self.Ls[7]
        t_but = self.t_(["But", "but"], 6, (s0 + s1) / 2)
        t_calm = self.t_(["calm"], 6, s1 - 1.0)
        if t < t_but - 0.05:
            self.photo(ctx, "07", t - s0, 0.5, 0.5, 1.02, 0.03, layer="grey")
            self.pill(ctx, "BABA: ONE OF ONE", W / 2, 300, t - s0 - 0.15, rgb_bg=WHITE, rgb_fg=INK, size=38)
        else:
            k = t - t_but + 0.05
            self.whip(ctx, lambda ox: self.photo(ctx, "07", t - s0, 0.5, 0.5, 1.05, 0.0, layer="grey", ox=ox),
                      lambda ox: self.photo(ctx, "08", k, 0.5, 0.4, 1.08, 0.03, ox=ox), prog(k, 0, 0.28))
            self.event("whip → calm", t_but)
            age = t - t_calm
            if age > -0.4:
                self.brackets(ctx, 150, 360, 930, 1560, e_back(prog(age + 0.4, 0, 0.45), 1.6), rgb=RED)
                self.event("calm brackets", t_calm)
            self.wave(ctx, t, 1640, 120, a=0.7 * e_out(prog(k, 0.3, 0.4)), col=WHITE, n=36)
            self.pill(ctx, "THE CALM BEFORE HE SPEAKS", W / 2, 300, k - 0.15, rgb_bg=RED, size=36)

    def shot_face_end(self, ctx, cam):
        self.photo(ctx, "01", 1.0, 0.5, 0.4, 1.05)

    def crown(self, ctx, x, y, s, a=1.0, rgb=GOLD):
        srk.Reel.crown(self, ctx, x, y, s, a=a, rgb=rgb)

    def credit(self, ctx, t):
        if t > self.Ls[7]:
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
    ap.add_argument("--audio-only", action="store_true")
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
    out = R / "sanjay_baba.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(R / "video.mp4"), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.84:level=false,aresample=48000", "-c:a", "aac", "-b:a", "256k",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print("done:", out)


if __name__ == "__main__":
    main()
