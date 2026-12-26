"""Ranbir reel v2 — punchier cut of ranbir_ease, built to sit under a song added in Instagram.

    python studio/reels/ranbir_v2.py studio/work/ranbir                 # → render/ranbir_v2.mp4 (voice + sfx, no music)
    python studio/reels/ranbir_v2.py studio/work/ranbir --stills 1 5 ...

On top of ranbir_ease.Reel:
  * img/ holds the HQ pass (denoise → EDSR x3 → local contrast → unsharp), faces re-detected on it
  * every cut/hit gets a camera punch-in, a short shake and an RGB split (post, on the whole frame)
  * kinetic section titles (number slam + skewed bar) instead of the white wipe-up panel
  * hook opens on a face-locked flash montage before landing on the poster
  * blurred-photo backdrops for the card/strip sections, amber light leaks on section starts, a filmic grade
  * audio: voice + sound design only (no music bed), so the song added in Instagram carries the energy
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
import ranbir_ease as rb  # noqa: E402
import saif_nawab as sn  # noqa: E402
import sid_face as base  # noqa: E402
from ranbir_ease import AMBER  # noqa: E402
from sid_face import DISPLAY, FPS, H, INK, LEAD, MONO, WHITE, W, clamp, e_back, e_in, e_out, lerp, prog  # noqa: E402

HIT_PREFIX = ("wipe", "whip", "cut", "flick", "film", "style card", "zen", "gen 3", "lock", "land")
OPEN_SEQ = ["08", "05", "10", "07", "04", "06", "09", "03"]


def grade_lut():
    """Gentle S-curve + split tone: teal-ish shadows, warm highlights. Whites stay white, blacks stay black."""
    x = np.arange(256) / 255.0
    s = x + 0.2 * (x - 0.5) * (1 - np.abs(2 * x - 1))
    s = np.clip(s, 0, 1)
    sh = np.clip(1 - x / 0.45, 0, 1) ** 1.5            # shadow weight
    hi = np.clip((x - 0.55) / 0.45, 0, 1) ** 1.5      # highlight weight
    b = np.clip(s + 0.035 * sh - 0.02 * hi, 0, 1)
    g = np.clip(s + 0.012 * sh + 0.008 * hi, 0, 1)
    r = np.clip(s - 0.015 * sh + 0.03 * hi, 0, 1)
    return [(c * 255).astype(np.uint8) for c in (b, g, r)]


class Reel(rb.Reel):
    def __init__(self, work: Path):
        super().__init__(work)
        self.lut = grade_lut()
        self.hits = sorted(set([round(x, 3) for x in self.Ls[1:9]]))

    # ------------------------------------------------------------ look
    def backdrop(self, ctx, key, t):
        ph = self.ph[key]
        s = base.cover_scale(ph.w, ph.h) * (1.15 + 0.02 * math.sin(t * 0.5))
        base.paint_cam(ctx, ph.bg, ph.w, ph.h, ph.w / 2 + 40 * math.sin(t * 0.3), ph.h * 0.45, s)
        ctx.set_source_rgba(0.05, 0.03, 0.02, 0.55)
        ctx.paint()

    def haze(self, ctx, t):
        super().haze(ctx, t)
        # amber light leak sweeping across each section start
        for s0 in self.Ls[1:8]:
            k = t - s0
            if 0 <= k < 0.7:
                x = lerp(-400, W + 400, e_out(k / 0.7))
                g = cairo.RadialGradient(x, H * 0.35, 0, x, H * 0.35, 700)
                a = 0.55 * math.sin(math.pi * k / 0.7)
                g.add_color_stop_rgba(0, 1.0, 0.78, 0.45, a)
                g.add_color_stop_rgba(0.5, *AMBER, a * 0.45)
                g.add_color_stop_rgba(1, *AMBER, 0)
                ctx.save()
                ctx.set_operator(cairo.OPERATOR_SCREEN)
                ctx.set_source(g)
                ctx.paint()
                ctx.restore()

    def section_title(self, ctx, num, word, t, t0, dur=0.75, kicker=""):
        """Kinetic title over the picture: number slams in, the word rides a skewed amber bar, all slides out left."""
        k = t - t0
        if k < 0 or k > dur + 0.3:
            return
        out = e_in(prog(k, dur, 0.28))
        a = clamp(k / 0.08) * (1 - out)
        ctx.save()
        ctx.set_source_rgba(0, 0, 0, 0.42 * a)
        ctx.paint()
        ctx.translate(-W * 1.1 * out, 0)
        cy = 860
        if num:
            sc = lerp(2.8, 1.0, e_out(prog(k, 0, 0.22)))
            ctx.save()
            ctx.translate(W / 2, cy - 170)
            ctx.scale(sc, sc)
            self.text(ctx, num, 0, 90, 260, rgb=AMBER, a=a, track=-4, shadow=False)
            ctx.restore()
        if kicker:
            self.text(ctx, kicker, W / 2, cy - 40, 34, font=MONO, rgb=WHITE, a=0.85 * a, track=5, shadow=False)
        ctx.select_font_face(DISPLAY)
        size = 104 if len(word) < 12 else 84
        ctx.set_font_size(size)
        tw = ctx.text_extents(word).x_advance + 2 * len(word)
        bw = (tw + 80) * e_out(prog(k, 0.06, 0.25))
        ctx.save()
        ctx.translate(W / 2, cy + 90)
        ctx.transform(cairo.Matrix(1, 0, math.tan(math.radians(-8)), 1, 0, 0))
        ctx.set_source_rgba(*AMBER, a)
        ctx.rectangle(-(tw + 80) / 2, -size * 0.92, bw, size * 1.2)
        ctx.fill()
        ctx.restore()
        if bw > tw * 0.5:
            self.text(ctx, word, W / 2, cy + 90, size, rgb=INK, a=a * clamp((bw - tw * 0.5) / (tw * 0.4)), track=2, shadow=False)
        ctx.restore()
        if 0 <= k < 0.05:
            self.event(f"land {word}", t0)

    # HOOK — face-locked flash montage, then the poster
    def sc_hook(self, ctx, t):
        t_land = self.t_(["never"], 0, 1.3) - 0.1
        if t < t_land:
            i = int(t / 0.15)
            key = OPEN_SEQ[i % len(OPEN_SEQ)]
            self.pdraw(ctx, key, self.pcam(key, 0.5, 0.5, 1.0), "bg")
            sn.Reel.pdraw(self, ctx, key, self.facecam_free(key, 470, 0.42, 1.0 + 0.25 * (t % 0.15)))
            if (t % 0.15) < 0.035:
                ctx.set_source_rgba(1, 1, 1, 0.35)
                ctx.paint()
            self.event(f"flick {i}", i * 0.15)
            ctx.select_font_face(DISPLAY)
            self.text(ctx, "RANBIR", W / 2, 1390, 210, rgb=WHITE, a=clamp((t - 0.3) / 0.1), track=6, shadow=True)
            self.text(ctx, "KAPOOR", W / 2, 1560, 110, rgb=AMBER, a=clamp((t - 0.55) / 0.1), track=14, shadow=True)
            return
        super().sc_hook(ctx, t)
        self.flash(ctx, t - t_land, 0.12, 0.9)
        self.event("land poster", t_land)

    def caption(self, ctx, t):
        if t < self.t_(["never"], 0, 1.3) - 0.1:
            return  # the montage spells his name in big type; no caption under it
        super().caption(ctx, t)

    # ------------------------------------------------------------ post: punch, shake, RGB split, grade
    def compose(self, t):
        s = super().compose(t)
        buf = np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        img = buf[..., :3]
        if t < self.Ls[8] - 0.02:
            hits = [e["t"] for e in self.events if e["name"].startswith(HIT_PREFIX)] + self.hits
            past = [h for h in hits if h <= t]
            k = t - max(past) if past else 9.0
            if k < 0.5:
                z = 1 + 0.06 * math.exp(-k / 0.11)
                amp = 12 * math.exp(-k / 0.09)
                sx, sy = amp * math.sin(k * 95), amp * math.cos(k * 71)
                M = np.float32([[z, 0, (1 - z) * W / 2 + sx], [0, z, (1 - z) * H / 2 + sy]])
                img = cv2.warpAffine(np.ascontiguousarray(img), M, (W, H), borderMode=cv2.BORDER_REFLECT)
                d = int(round(11 * math.exp(-k / 0.07)))
                if d > 0:
                    img = img.copy()
                    img[:, d:, 0] = img[:, :-d, 0].copy()
                    img[:, :-d, 2] = img[:, d:, 2].copy()
            b, g, r = cv2.split(np.ascontiguousarray(img))
            img = cv2.merge([cv2.LUT(b, self.lut[0]), cv2.LUT(g, self.lut[1]), cv2.LUT(r, self.lut[2])])
        buf[..., :3] = img
        s.mark_dirty()
        return s


# ------------------------------------------------------------ sound: voice + design only (song goes on in Instagram)
def build_audio(reel: Reel, out: Path):
    from scipy.signal import butter, lfilter

    SR = 48000
    n = int(reel.T * SR)
    rng = np.random.default_rng(91)
    vtmp = out.parent / "voice_fx.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(reel.work / "voice" / "narration.wav"), "-af",
                    "highpass=f=75,lowpass=f=15000,equalizer=f=220:t=q:w=1.2:g=-1.5,equalizer=f=3200:t=q:w=1.1:g=2.5,"
                    "deesser=i=0.35,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,aresample=48000",
                    "-ac", "1", str(vtmp)], check=True)
    narr, _ = sf.read(str(vtmp), dtype="float64")
    voice = np.zeros(n)
    i0 = int(LEAD * SR)
    voice[i0:i0 + len(narr)] = narr[: n - i0]
    sfx = np.zeros(n)

    def place(at, seg, g=1.0):
        j = int(at * SR)
        if j >= n or j + len(seg) <= 0:
            return
        a = max(0, -j)
        m = min(len(seg), n - j)
        sfx[j + a:j + m] += g * seg[a:m]

    noise = rng.standard_normal(int(1.2 * SR))

    def whoosh(at, length=0.35, g=0.5):
        L_ = int(length * SR)
        y = lfilter(*butter(2, [500 / (SR / 2), 6000 / (SR / 2)], "band"), noise[:L_])
        y *= np.sin(np.linspace(0, np.pi, L_)) ** 1.5
        place(at - length * 0.6, y / (np.abs(y).max() + 1e-9), g)

    def thump(at, g=0.5):
        L_ = int(0.8 * SR)
        tt = np.arange(L_) / SR
        f = 42 + 60 * np.exp(-tt / 0.04)
        place(at, np.tanh(1.3 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.3)), g)

    def tick(at, g=0.25):
        L_ = int(0.03 * SR)
        place(at, lfilter(*butter(2, 3000 / (SR / 2), "high"), rng.standard_normal(L_)) * np.exp(-np.arange(L_) / SR / 0.006), g)

    def riser(at, length=0.8, g=0.25):
        L_ = int(length * SR)
        tt = np.arange(L_) / SR
        y = lfilter(*butter(2, 2500 / (SR / 2), "high"), rng.standard_normal(L_)) * (tt / length) ** 2
        place(at - length, y, g)

    def chime(at, g=0.3):
        for m, f in enumerate((1318.5, 1760.0, 2637.0)):
            L_ = int(1.4 * SR)
            tt = np.arange(L_) / SR
            place(at + 0.04 * m, np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.45) * np.minimum(1, tt / 0.003), g / (m + 1))

    for e in reel.events:
        nm, at = e["name"], e["t"]
        if nm.startswith("flick"):
            tick(at, 0.35)
        elif nm.startswith("land"):
            riser(at, 0.6, 0.25)
            thump(at, 0.7)
        elif nm.startswith(("wipe", "whip", "cut")):
            whoosh(at + 0.1, 0.32, 0.45)
            thump(at + 0.1, 0.3)
        elif nm.startswith(("film", "style card", "gen", "zen")):
            whoosh(at, 0.22, 0.25)
            tick(at, 0.3)
    whoosh(reel.Ls[8], 0.45, 0.5)
    thump(reel.Ls[8] + 0.02, 0.55)
    whoosh(reel.t_logo + 0.3, 0.6, 0.55)
    thump(reel.t_logo + 0.78, 0.8)
    chime(reel.t_logo + 1.05, 0.4)

    mix = voice + sfx * 0.32
    mix /= np.abs(mix).max() / 0.92
    d = int(0.01 * SR)
    side = np.concatenate([np.zeros(d), sfx[:-d]]) - sfx
    st = np.stack([mix + 0.06 * side, mix - 0.06 * side], 1)
    st /= np.abs(st).max() / 0.92
    sf.write(out, st, SR)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work", type=Path)
    ap.add_argument("--stills", nargs="*", type=float)
    a = ap.parse_args()
    reel = Reel(a.work)
    reel.build_chunks()
    R = a.work / "render"
    print("sections:", [round(x, 2) for x in reel.Ls], "logo", round(reel.t_logo, 2), "total", round(reel.T, 2))
    if a.stills is not None:
        for t in sorted(a.stills):
            reel.compose(t).write_to_png(str(R / f"v2_{t:05.2f}.png"))
        return
    vid = R / "video_v2.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-tune", "film", "-pix_fmt", "yuv420p", "-an", str(vid)],
                         stdin=subprocess.PIPE)
    for i in range(int(round(reel.T * FPS))):
        p.stdin.write(bytes(reel.compose(i / FPS).get_data()))
    p.stdin.close()
    assert p.wait() == 0
    (R / "events_v2.json").write_text(json.dumps(reel.events, indent=1))
    wav = R / "audio_v2.wav"
    build_audio(reel, wav)
    out = R / "ranbir_v2.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=9,alimiter=limit=0.84:level=false,aresample=48000", "-c:a", "aac", "-b:a", "256k",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print("done:", out)


if __name__ == "__main__":
    main()
