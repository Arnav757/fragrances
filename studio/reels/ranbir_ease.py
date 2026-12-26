"""Reaction reel: "Ranbir Kapoor — the effortless one" — 9:16, photos, generated voice, FORMA styling, amber accent.

    python studio/reels/ranbir_ease.py studio/work/ranbir            # → render/ranbir_ease.mp4
    python studio/reels/ranbir_ease.py studio/work/ranbir --stills 1 5 ...

Photos in <work>/img: 01 "See you at the movies" poster, 02 car call (shaka), 03 tree pose, 04 YJHD beach, 05 bike,
06 yellow-glow long hair, 07 Rockstar fan art, 08 black-and-white suit, 09 Wake Up Sid lift, 10 red long-hair poster.
faces.json: face centre + width per photo. Built on ranveer_same.Reel (face cams, tiles, meters, stamps, end card, logo).
New here: an effort meter that refuses to rise, a film-strip carousel for the range, a family-tree line, and an
original lo-fi score (Rhodes-style chords, soft drums, vinyl crackle) instead of the shared tabla/brass track.
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import cairo
import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import ranveer_same as rv  # noqa: E402
import sid_face as base  # noqa: E402
import srk_face as srk  # noqa: E402
from render import rounded  # noqa: E402
from sid_face import (COBALT, FPS, H, INK, LEAD, LIME, MONO, ORANGE, WHITE, W, clamp,  # noqa: E402
                      e_back, e_io, e_out, lerp, prog)

AMBER = (1.0, 0xB0 / 255, 0x2E / 255)
CREDITS = ("PHOTOS: FILM STILLS (WAKE UP SID · ROCKSTAR · YJHD · ANIMAL)",
           "PRESS ARCHIVE · MOVIETALKIES · FAN ART (@SAHILKEFILMS) · FAN EDIT")


class Reel(rv.Reel):
    # ------------------------------------------------------------ look
    def stripe_wipe(self, ctx, draw_a, draw_b, u, cols=(AMBER, COBALT, WHITE)):
        srk.Reel.stripe_wipe(self, ctx, draw_a, draw_b, u, cols=cols)

    def haze(self, ctx, t):
        x = W * (0.82 + 0.08 * math.sin(t * 0.3))
        y = H * (0.12 + 0.05 * math.cos(t * 0.25))
        g = cairo.RadialGradient(x, y, 0, x, y, 950)
        g.add_color_stop_rgba(0, *AMBER, 0.2)
        g.add_color_stop_rgba(1, *AMBER, 0)
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_SCREEN)
        ctx.set_source(g)
        ctx.paint()
        ctx.restore()

    def effort(self, ctx, t, t0, lvl_target=0.02, y=1180):
        """An 'EFFORT' meter that starts to rise, thinks better of it, and settles near zero."""
        k = t - t0
        if k < 0:
            return
        bump = 0.28 * math.sin(math.pi * clamp(k / 0.9)) if k < 0.9 else 0.0
        lvl = clamp(lvl_target + bump)
        self.meter(ctx, 140, y, 800, 56, lvl, "EFFORT", f"{round(lvl * 100)}%", col=AMBER)

    def backdrop(self, ctx, key, t):
        ctx.set_source_rgb(0.08, 0.06, 0.03)
        ctx.paint()

    def film_frame(self, ctx, key, x, y, w, h, lab=None, a=1.0):
        """One frame of a film strip: dark border, sprocket holes, a face-centred crop."""
        ctx.save()
        ctx.set_source_rgba(0.06, 0.05, 0.04, a)
        ctx.rectangle(x - 26, y - 70, w + 52, h + 140)
        ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.85 * a)
        for j in range(5):
            for yy in (y - 50, y + h + 24):
                rounded(ctx, x + 10 + j * (w - 20) / 4 - 16, yy, 32, 26, 6)
                ctx.fill()
        ctx.rectangle(x, y, w, h)
        ctx.clip()
        ctx.translate(x, y)
        ctx.scale(w / W, h / H)
        self.pdraw(ctx, key, self.facecam(key, 560, 0.42), alpha=a)
        ctx.restore()
        if lab:
            self.text(ctx, lab, x + w / 2, y + h + 120, 34, font=MONO, a=a, track=3)

    # ------------------------------------------------------------ scenes
    # HOOK — the poster, the effort meter that won't move
    def sc_hook(self, ctx, t):
        s1 = self.Ls[1]
        t_try = self.t_(["trying"], 0, 1.6)
        t_hard = self.t_(["hardest"], 0, s1 - 2.0)
        if t < t_hard - 0.08:
            k = t
            self.pdraw(ctx, "01", self.pcam("01", 0.5, 0.5, lerp(1.12, 1.0, e_out(prog(k, 0, 0.8)))))
            self.headline(ctx, [("NEVER LOOKS", self._first(["never", "Ranbir"], 0), WHITE), ("LIKE HE'S TRYING.", t_try, AMBER)],
                          t, y0=1260, size=92, step=122)
            self.effort(ctx, t, t_try + 0.1, y=1560)
            if t > 0.05:
                self.pill(ctx, "RANBIR KAPOOR", W / 2, 300, t - 0.05, rgb_bg=INK, size=34)
            self.event("effort meter", t_try + 0.1)
        else:
            k = t - t_hard + 0.08
            self.pdraw(ctx, "08", self.facecam("08", lerp(540, 440, e_out(prog(k, 0, 0.6))), 0.42))
            self.flash(ctx, k, 0.12, 0.8)
            self.stamp(ctx, "THE HARDEST LOOK", W / 2, 1300, k - 0.05, rgb=AMBER, size=70, rot=-5)
            self.event("cut → hardest", t_hard)

    # WHO — four generations draw down a line
    def sc_who(self, ctx, t):
        s0, s1 = self.Ls[1], self.Ls[2]
        t_gen = self.t_(["Fourth", "generation"], 1, s0 + 0.2)
        t_blood = self.t_(["blood", "Cinema"], 1, s0 + 2.6)
        t_never = self.t_(["never", "acts"], 1, s1 - 1.2)
        if t < t_never - 0.08:
            k = t - s0
            self.pdraw(ctx, "08", self.facecam("08", 440, 0.42, 1 + 0.02 * k), "bg")
            ctx.set_source_rgba(0, 0, 0, 0.55)
            ctx.paint()
            names = ["PRITHVIRAJ", "RAJ", "RISHI", "RANBIR"]
            x, y0, step = 230, 520, 210
            p = e_io(prog(t, t_gen - 0.1, 1.4))
            ctx.set_source_rgba(*AMBER, 0.9)
            ctx.set_line_width(6)
            ctx.move_to(x, y0)
            ctx.line_to(x, y0 + 3 * step * p)
            ctx.stroke()
            for j, nm in enumerate(names):
                age = t - (t_gen - 0.1 + 0.35 * j)
                if age <= 0:
                    continue
                cy = y0 + j * step
                last = j == 3
                self.node(ctx, x, cy, 16 * e_back(prog(age, 0, 0.3)), rgb=AMBER if last else WHITE)
                self.text(ctx, f"GEN {j + 1:02d}", x + 60, cy - 26, 24, font=MONO, align="l", a=0.7 * clamp(age / 0.2), track=2)
                self.text(ctx, nm + " KAPOOR", x + 60, cy + 30, 66 if last else 54, align="l", rgb=AMBER if last else WHITE,
                          a=clamp(age / 0.2), track=1)
                if age < 0.05:
                    self.event(f"gen {j}", t)
            if t > t_blood:
                self.stamp(ctx, "IN HIS BLOOD", W / 2, 1300, t - t_blood, rgb=WHITE, size=64, rot=-4)
        else:
            k = t - t_never + 0.08
            if k < 0.3:
                self.stripe_wipe(ctx, lambda ox: (ctx.set_source_rgb(0, 0, 0), ctx.paint()),
                                 lambda ox: self.pdraw(ctx, "02", self.facecam("02", 420, 0.38)), prog(k, 0, 0.3))
            else:
                self.pdraw(ctx, "02", self.facecam("02", 420, 0.38, 1 + 0.03 * k))
            self.headline(ctx, [("NEVER ACTS", t_never, WHITE), ("LIKE IT.", self._first(["it"], 1) or t_never + 0.5, AMBER)],
                          t, y0=1260, size=100, step=130)
            self.event("wipe → never acts", t_never)

    # 01 THE EASE — the call, the shaka
    def sc_ease(self, ctx, t):
        s0, s1 = self.Ls[2], self.Ls[3]
        t_call = self.t_(["call"], 2, s0 + 1.2)
        t_sleep = self.t_(["asleep", "half"], 2, t_call + 0.6)
        t_shaka = self.t_(["shaka", "sign"], 2, t_sleep + 0.7)
        t_nothing = self.t_(["nothing", "doing"], 2, s1 - 1.0)
        k = t - s0
        cam = self.facecam("02", 400, 0.36, 1 + 0.03 * k)
        self.pdraw(ctx, "02", cam)
        ph = self.ph["02"]
        Q = lambda fx, fy: self.to_canvas((ph.w * fx, ph.h * fy), cam)  # noqa: E731
        self.arrow_label(ctx, Q(0.22, 0.4), (110, 640), "ON A CALL", t - t_call, bg=WHITE, fg=INK, anchor="l")
        self.arrow_label(ctx, Q(0.38, 0.28), (W - 110, 420), "HALF ASLEEP", t - t_sleep, bg=COBALT, anchor="r")
        self.arrow_label(ctx, Q(0.69, 0.36), (W - 110, 860), "SHAKA", t - t_shaka, bg=AMBER, fg=INK, anchor="r")
        for nm, tt in (("call", t_call), ("sleep", t_sleep), ("shaka", t_shaka)):
            if t > tt:
                self.event(f"ease {nm}", tt)
        self.effort(ctx, t, t_call + 0.2, 0.03, y=1180)
        if t > t_nothing:
            self.stamp(ctx, "DOING NOTHING. COOL.", W / 2, 1380, t - t_nothing, rgb=AMBER, size=56, rot=-5)
        self.section_title(ctx, "01", "THE EASE", t, s0, dur=0.85)

    # 02 THE RANGE — film strip carousel, then a face-locked flicker
    def sc_range(self, ctx, t):
        s0, s1 = self.Ls[3], self.Ls[4]
        films = [("09", "WAKE UP SID", self.t_(["Wake", "Sid"], 3, s0 + 1.2)),
                 ("07", "ROCKSTAR", self.t_(["Rockstar"], 3, s0 + 2.2)),
                 ("04", "YEH JAWAANI HAI DEEWANI", self.t_(["Yeh", "Jawaani"], 3, s0 + 3.0)),
                 ("05", "ANIMAL", self.t_(["Animal"], 3, s0 + 4.6))]
        t_same = self.t_(["Same", "face"], 3, s1 - 2.2)
        t_diff = self.t_(["different", "completely"], 3, s1 - 1.3)
        if t < t_same - 0.05:
            self.backdrop(ctx, "07", t)
            g = cairo.RadialGradient(W / 2, 900, 0, W / 2, 900, 900)
            g.add_color_stop_rgba(0, *AMBER, 0.25)
            g.add_color_stop_rgba(1, *AMBER, 0)
            ctx.set_source(g)
            ctx.paint()
            cur = 0
            for j, (_, _, tt) in enumerate(films):
                if t >= tt - 0.1:
                    cur = j
            # the strip slides so the named film sits centre
            fw, fh, gap = 600, 760, 110
            pos = 0.0
            for j, (_, _, tt) in enumerate(films):
                pos += e_io(prog(t, tt - 0.2, 0.4)) if j else 0
            x0 = W / 2 - fw / 2 - pos * (fw + gap)
            for j, (key, lab, tt) in enumerate(films):
                x = x0 + j * (fw + gap)
                if x > W + 50 or x + fw < -50:
                    continue
                a = 1.0 if j == cur else 0.45
                self.film_frame(ctx, key, x, 560, fw, fh, lab, a)
            self.text(ctx, f"FILM {cur + 1:02d}/04", W - 70, 240, 28, font=MONO, align="r", track=2)
            for j, (_, lab, tt) in enumerate(films):
                if t > tt:
                    self.event(f"film {j}", tt)
            self.section_title(ctx, "02", "THE RANGE", t, s0, dur=0.85)
        else:
            # same face, different men: his face pinned to one spot while the man changes
            k = t - t_same + 0.05
            seq = ["09", "07", "06", "10", "05", "08"]
            i = int(k / 0.2)
            key = seq[i % len(seq)]
            self.pdraw(ctx, key, self.pcam(key, 0.5, 0.5, 1.0), "bg")
            base_cam = self.facecam_free(key, 440, 0.40, 1.0)
            super(rv.Reel, self).pdraw(ctx, key, base_cam)
            if (k % 0.2) < 0.03:
                ctx.set_source_rgba(1, 1, 1, 0.3)
                ctx.paint()
            cx, cy, r = W / 2, H * 0.40, 300
            ctx.set_source_rgba(*AMBER, 0.95)
            ctx.set_line_width(6)
            for a0 in (0, 0.5, 1.0, 1.5):
                ctx.arc(cx, cy, r, math.pi * (a0 + 0.1), math.pi * (a0 + 0.4))
                ctx.stroke()
            self.headline(ctx, [("SAME FACE.", t_same, WHITE), ("DIFFERENT MEN.", t_diff, AMBER)], t, y0=1240, size=96, step=128)
            if i < 12:
                self.event(f"flick {i}", t_same + i * 0.2)

    # 03 THE STYLE — three cards, nothing loud
    def sc_style(self, ctx, t):
        s0, s1 = self.Ls[4], self.Ls[5]
        t_denim = self.t_(["Denim"], 4, s0 + 1.2)
        t_suit = self.t_(["suit", "black"], 4, t_denim + 0.9)
        t_bike = self.t_(["leather", "bike"], 4, t_suit + 1.0)
        t_loud = self.t_(["fussy", "loud"], 4, s1 - 1.2)
        self.backdrop(ctx, "08", t)
        g = cairo.RadialGradient(W / 2, 850, 0, W / 2, 850, 950)
        g.add_color_stop_rgba(0, *AMBER, 0.22)
        g.add_color_stop_rgba(1, *AMBER, 0)
        ctx.set_source(g)
        ctx.paint()
        cw, chh = 318, 600
        xs = [W / 2 - cw * 1.5 - 26, W / 2 - cw / 2, W / 2 + cw / 2 + 26]
        for j, (key, lab, tt, col, rot) in enumerate((("02", "DENIM ON DENIM", t_denim, COBALT, -5),
                                                       ("08", "BLACK SUIT", t_suit, WHITE, 2),
                                                       ("05", "LEATHER + BIKE", t_bike, AMBER, 6))):
            y = 520 if j != 1 else 480
            self.tile(ctx, key, xs[j], y, cw, chh, t - tt + 0.05, rot, lab, col)
            if t > tt:
                self.event(f"style card {j}", tt)
        if t > t_loud - 0.05:
            self.stamp(ctx, "NOTHING LOUD", W / 2, 1300, t - t_loud + 0.05, rgb=AMBER, size=74, rot=-5)
        self.section_title(ctx, "03", "THE STYLE", t, s0, dur=0.85)

    # THE HUMOR — the yoga pose
    def sc_humor(self, ctx, t):
        s0, s1 = self.Ls[5], self.Ls[6]
        t_yoga = self.t_(["yoga", "pose"], 5, s0 + 1.2)
        t_eyes = self.t_(["eyes", "closed"], 5, t_yoga + 0.9)
        t_ser = self.t_(["serious", "totally"], 5, s1 - 0.7)
        k = t - s0
        cam = self.facecam("03", 300, 0.2, 1 + 0.02 * k)
        self.pdraw(ctx, "03", cam)
        if t > t_yoga - 0.05:
            self.bubble(ctx, W / 2 + 200, 300, "ZEN MODE", t - t_yoga + 0.05, AMBER, rot=4, size=52)
            self.event("zen bubble", t_yoga)
        ph = self.ph["03"]
        self.arrow_label(ctx, self.to_canvas((ph.w * 0.5, ph.h * 0.12), cam), (110, 700), "EYES CLOSED", t - t_eyes, bg=WHITE, fg=INK, anchor="l")
        self.arrow_label(ctx, self.to_canvas((ph.w * 0.62, ph.h * 0.72), cam), (W - 110, 1180), "ONE LEG", t - t_eyes - 0.25, bg=COBALT, anchor="r")
        if t > t_ser - 0.05:
            self.stamp(ctx, "TOTALLY SERIOUS", W / 2, 1380, t - t_ser + 0.05, rgb=AMBER, size=64, rot=-5)
        self.section_title(ctx, "", "THE HUMOR", t, s0 + 0.02, dur=max(0.5, min(0.8, t_yoga - s0 - 0.3)), kicker="AND")

    # THE REAL SECRET — comfort
    def sc_secret(self, ctx, t):
        s0, s1 = self.Ls[6], self.Ls[7]
        t_sec = self.t_(["secret"], 6, s0 + 0.6)
        t_comf = self.t_(["comfortable"], 6, t_sec + 0.9)
        cuts = [("10", "ANY ROLE.", self.t_(["role"], 6, s1 - 2.0)), ("05", "ANY OUTFIT.", self.t_(["outfit"], 6, s1 - 1.2)),
                ("09", "ANY ROOM.", self.t_(["room"], 6, s1 - 0.5))]
        panel_end = t_sec + 0.95
        if t < panel_end:
            self.pdraw(ctx, "06", self.facecam("06", 440, 0.42, 1 + 0.02 * (t - s0)))
            self.pill(ctx, "THE REAL SECRET", W / 2, 300, t - s0 - 0.05, rgb_bg=INK, size=40)
            self.section_title(ctx, "", "COMFORT", t, t_sec - 0.1, dur=0.85, kicker="THE REAL SECRET")
            return
        if t < cuts[0][2] - 0.08:
            k = t - panel_end
            self.pdraw(ctx, "06", self.facecam("06", 470, 0.42, 1 + 0.03 * k))
            lvl = e_out(prog(t, t_comf - 0.1, 0.8))
            self.meter(ctx, 140, 1180, 800, 56, lvl, "COMFORT", f"{round(lvl * 100)}%", col=AMBER)
            if t > t_comf + 0.6:
                self.effort(ctx, t, t_comf + 0.6, 0.02, y=1330)
            self.event("comfort meter", t_comf)
            return
        cur = max(j for j, c in enumerate(cuts) if t >= c[2] - 0.08)
        key, lab, tt = cuts[cur]
        k = t - tt + 0.08
        self.pdraw(ctx, key, self.facecam(key, 500, 0.42, 1 + 0.05 * k))
        self.flash(ctx, k, 0.1, 0.7)
        self.headline(ctx, [(lab, tt - 0.08, AMBER)], t, y0=1300, size=104)
        self.event(f"cut {lab}", tt)

    # TURN
    def sc_turn(self, ctx, t):
        s0, s1 = self.Ls[7], self.Ls[8]
        t_but = self.t_(["But", "but"], 7, (s0 + s1) / 2)
        t_ease = self.t_(["ease"], 7, s1 - 0.6)
        if t < t_but - 0.05:
            self.pdraw(ctx, "08", self.facecam("08", 440, 0.42, 1 + 0.03 * (t - s0)), "grey")
            self.pill(ctx, "RANBIR: ONE OF ONE", W / 2, 300, t - s0 - 0.15, rgb_bg=WHITE, rgb_fg=INK, size=38)
        else:
            k = t - t_but + 0.05
            self.whip(ctx, lambda ox: self.pdraw(ctx, "08", self.facecam("08", 460, 0.42), "grey", ox=ox),
                      lambda ox: self.pdraw(ctx, "02", self.facecam("02", 420, 0.38, 1 + 0.03 * k), ox=ox), prog(k, 0, 0.28))
            self.event("whip → yours", t_but)
            self.pill(ctx, "THE EASE: YOURS", W / 2, 300, k - 0.15, rgb_bg=AMBER, rgb_fg=INK, size=40)
            if t > t_ease - 0.05:
                self.stamp(ctx, "RELAX.", W / 2, 1330, t - t_ease + 0.05, rgb=WHITE, size=96, rot=-5)

    def frame(self, ctx, t):
        Ls = self.Ls
        self._in_end = Ls[8] <= t < self.t_logo
        ctx.set_source_rgb(0, 0, 0)
        ctx.paint()
        scenes = [self.sc_hook, self.sc_who, self.sc_ease, self.sc_range, self.sc_style, self.sc_humor, self.sc_secret, self.sc_turn]
        for i, fn in enumerate(scenes):
            if t < Ls[i + 1]:
                fn(ctx, t)
                return
        if t < self.t_logo:
            self.sc_end(ctx, t)
        else:
            self.sc_logo(ctx, t)

    def sc_end(self, ctx, t):
        saved = self.Ls
        self.Ls = list(saved[2:]) + [saved[-1]] * 2
        ice = base.ICE
        base.ICE = AMBER
        try:
            base.Reel.sc_end(self, ctx, t)
        finally:
            self.Ls = saved
            base.ICE = ice

    def shot_face_end(self, ctx, cam):
        self.pdraw(ctx, "02", self.facecam("02", 420, 0.38))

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


# ------------------------------------------------------------ sound: an original lo-fi score
def build_audio(reel: Reel, out: Path):
    from scipy.signal import butter, lfilter

    SR = 48000
    n = int(reel.T * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(77)

    vtmp = out.parent / "voice_fx.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(reel.work / "voice" / "narration.wav"), "-af",
                    "highpass=f=75,lowpass=f=15000,equalizer=f=220:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.1:g=2.2,"
                    "deesser=i=0.35,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,aresample=48000",
                    "-ac", "1", str(vtmp)], check=True)
    narr, _ = sf.read(str(vtmp), dtype="float64")
    voice = np.zeros(n)
    i0 = int(LEAD * SR)
    voice[i0:i0 + len(narr)] = narr[: n - i0]

    def place(buf, at, seg, g=1.0):
        j = int(at * SR)
        if j >= n or j + len(seg) <= 0:
            return
        a = max(0, -j)
        m = min(len(seg), n - j)
        buf[j + a:j + m] += g * seg[a:m]

    bpm = 82
    beat = 60 / bpm
    bar = 4 * beat
    end_music = reel.t_logo + 0.05
    # Fmaj9 – Em7 – Dm9 – Cmaj7 (warm, unresolved, a little wistful)
    chords = [(174.61, 220.0, 261.63, 329.63, 392.0), (164.81, 196.0, 246.94, 293.66),
              (146.83, 174.61, 220.0, 261.63, 329.63), (130.81, 164.81, 196.0, 246.94)]
    roots = [87.31, 82.41, 73.42, 65.41]
    music = np.zeros(n)
    drums = np.zeros(n)

    def rhodes(f, dur):
        L_ = int(dur * SR)
        tt = np.arange(L_) / SR
        trem = 1 + 0.12 * np.sin(2 * np.pi * 4.6 * tt)
        tone = np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) * np.exp(-tt / 0.25) \
            + 0.15 * np.sin(2 * np.pi * 3 * f * tt) * np.exp(-tt / 0.08)
        return tone * trem * np.exp(-tt / 1.6) * np.minimum(1, tt / 0.006)

    nb = int(end_music / bar) + 2
    for b in range(nb):
        ch = chords[b % 4]
        for off, strum in ((0.0, 0.018), (2.5 * beat, 0.012)):
            for j, f in enumerate(ch):
                g = 0.11 if off == 0 else 0.06
                place(music, b * bar + off + j * strum, rhodes(f, bar * 0.9), g)
        # bass: root, fifth
        for off, mult in ((0.0, 1.0), (1.5 * beat, 1.0), (3 * beat, 1.5)):
            L_ = int(beat * 0.9 * SR)
            tt = np.arange(L_) / SR
            seg = np.sin(2 * np.pi * roots[b % 4] * mult * tt) * np.exp(-tt / 0.35) * np.minimum(1, tt / 0.01)
            place(music, b * bar + off, seg, 0.32)

    def kick():
        L_ = int(0.45 * SR)
        tt = np.arange(L_) / SR
        f = 50 + 70 * np.exp(-tt / 0.03)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.18)

    def snare():
        L_ = int(0.3 * SR)
        tt = np.arange(L_) / SR
        nz = lfilter(*butter(2, [1200 / (SR / 2), 7000 / (SR / 2)], "band"), rng.standard_normal(L_))
        return (0.7 * nz + 0.3 * np.sin(2 * np.pi * 190 * tt)) * np.exp(-tt / 0.07)

    hl = int(0.04 * SR)
    hat = lfilter(*butter(2, 7000 / (SR / 2), "high"), rng.standard_normal(hl)) * np.exp(-np.arange(hl) / SR / 0.01)
    K, S = kick(), snare()
    t_in = reel.Ls[1] - 2 * beat   # drums arrive under "Fourth generation"; the hook is chords only
    b = 0
    while b * bar < end_music - 0.1:
        st = b * bar
        if st >= t_in:
            for off, g in ((0.0, 1.0), (1.75 * beat, 0.6), (2.5 * beat, 0.8)):
                place(drums, st + off, K, 0.55 * g)
            for off in (beat, 3 * beat):
                place(drums, st + off + 0.02, S, 0.35)       # lazy, a hair behind the beat
            for e in range(8):
                sw = 0.035 if e % 2 else 0.0                # swung hats
                place(drums, st + e * beat / 2 + sw, hat, 0.09 if e % 2 else 0.13)
        b += 1

    # vinyl crackle + tape hiss bed
    crackle = np.zeros(n)
    pops = rng.random(n) < (9 / SR)
    crackle[pops] = rng.uniform(-1, 1, pops.sum())
    crackle = lfilter(*butter(2, 2500 / (SR / 2), "high"), crackle) * 0.5
    hiss = lfilter(*butter(2, 4000 / (SR / 2), "high"), rng.standard_normal(n)) * 0.015
    bed = (crackle + hiss) * np.where(t < reel.t_logo, 1.0, 0.0)

    # lo-fi: gentle low-pass on the music bus
    music = lfilter(*butter(2, 5200 / (SR / 2)), music)

    venv = np.abs(voice)
    w = int(0.03 * SR)
    venv = np.convolve(venv, np.ones(w) / w, mode="same")
    tgt = np.clip(venv / (np.percentile(venv[venv > 1e-4], 60) + 1e-9), 0, 1)
    duck = np.empty(n)
    g = 0.0
    att, rel = 1 - np.exp(-1 / (0.02 * SR)), 1 - np.exp(-1 / (0.4 * SR))
    for ii in range(0, n, 48):
        x = tgt[ii]
        g += min(1.0, (att if x > g else rel) * 48) * (x - g)
        duck[ii:ii + 48] = g
    bus = (music + drums) * (1 - 0.55 * duck) + bed
    bus *= np.where(t < reel.t_logo, 1.0, np.clip(1 - (t - reel.t_logo) / 1.6, 0, 1))
    bus *= np.clip(t / 0.15, 0, 1)

    sfx = np.zeros(n)
    noise = rng.standard_normal(int(1.2 * SR))

    def whoosh(at, length=0.4, g=0.5):
        L_ = int(length * SR)
        y = lfilter(*butter(2, [500 / (SR / 2), 5000 / (SR / 2)], "band"), noise[:L_])
        y *= np.sin(np.linspace(0, np.pi, L_)) ** 1.5
        place(sfx, at - length * 0.6, y / (np.abs(y).max() + 1e-9), g)

    def pop(at, f=900, g=0.2):
        L_ = int(0.12 * SR)
        tt = np.arange(L_) / SR
        place(sfx, at, np.sin(2 * np.pi * (f * tt + 1400 * tt ** 2)) * np.minimum(1, tt / 0.002) * np.exp(-tt / 0.04), g)

    def thump(at, g=0.5):
        L_ = int(0.9 * SR)
        tt = np.arange(L_) / SR
        f = 40 + 45 * np.exp(-tt / 0.05)
        place(sfx, at, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.35), g)

    def chime(at, g=0.25):
        for m, f in enumerate((1318.5, 1760.0, 2637.0)):
            L_ = int(1.6 * SR)
            tt = np.arange(L_) / SR
            place(sfx, at + 0.04 * m, np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.5) * np.minimum(1, tt / 0.003), g / (m + 1))

    def shutter(at, g=0.35):
        for d in (0.0, 0.05):
            L_ = int(0.04 * SR)
            place(sfx, at + d, lfilter(*butter(2, 2000 / (SR / 2), "high"), rng.standard_normal(L_)) * np.exp(-np.arange(L_) / SR / 0.008), g)

    for i in (2, 3, 4):
        whoosh(reel.Ls[i], 0.4, 0.45)
        thump(reel.Ls[i] + 0.02, 0.45)
    for e in reel.events:
        nm, at = e["name"], e["t"]
        if at <= 0:
            continue
        if nm.startswith(("wipe", "whip", "cut")):
            whoosh(at + 0.1, 0.32, 0.38)
        elif nm.startswith("flick"):
            shutter(at, 0.22)
        elif nm.startswith(("film", "gen")):
            pop(at, 760 + 90 * int(nm[-1]), 0.16)
        elif nm.startswith(("stamp", "zen")):
            thump(at, 0.3)
        else:
            pop(at, 650 + 250 * (sum(map(ord, nm)) % 3), 0.15)
    whoosh(reel.Ls[8], 0.45, 0.45)
    thump(reel.Ls[8] + 0.02, 0.5)
    whoosh(reel.t_logo + 0.3, 0.6, 0.55)
    thump(reel.t_logo + 0.78, 0.75)
    chime(reel.t_logo + 1.05, 0.4)

    mix = voice + bus * 0.34 + sfx * 0.2
    mix = np.tanh(mix * 1.1) / 1.1
    d = int(0.012 * SR)
    wide = bus * 0.34 + sfx * 0.2
    side = np.concatenate([np.zeros(d), wide[:-d]]) - wide
    st = np.stack([mix + 0.12 * side, mix - 0.12 * side], 1)
    st /= np.abs(st).max() / 0.92
    sf.write(out, st, SR)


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
    vid = R / "video.mp4"
    if not a.audio_only:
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
    build_audio(reel, wav)
    out = R / "ranbir_ease.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.84:level=false,aresample=48000", "-c:a", "aac", "-b:a", "256k",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print("done:", out)


if __name__ == "__main__":
    main()
