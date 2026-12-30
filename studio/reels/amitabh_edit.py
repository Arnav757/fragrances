"""FORMA edit: Amitabh Bachchan — music-video style, narrated, no music (the song goes on in Instagram).

    python studio/reels/amitabh_edit.py studio/work/amitabh                 # → render/amitabh_edit.mp4
    python studio/reels/amitabh_edit.py studio/work/amitabh --stills 1 5 ...

Built on salman_edit.Edit (photo-stack opening, framed prints, moodboard grid, strips, grain/bloom/letterbox post, F. sign-off).
New here: a film clip (clips/stare.mp4) played as a shot, and "mixed typography" captions after the user's references —
one huge heavy red keyword tucked behind him, small white connecting words, an italic serif accent word.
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
import salman_edit as se  # noqa: E402
import sid_face as base  # noqa: E402
from salman_edit import CREAM, HEAVY, MONO, SANS, SERIF  # noqa: E402
from sid_face import FPS, H, W, clamp, e_back, e_in, e_io, e_out, lerp, prog  # noqa: E402

RED = (0xC4 / 255, 0x12 / 255, 0x1F / 255)
LEAD = 1.9
se.LEAD = LEAD
STACK = ["jacket_bw", "lighter", "coolie", "suit_white", "falcon", "bowtie", "kaaliya", "car", "horse", "jacket_yellow", "deewaar", "don"]
BIG = {"one.", "stare", "angry", "fire", "deewaar,", "don,", "coolie,", "kaaliya.", "bow.", "seventies", "cooler.", "shahenshah."}
ITAL = {"baritone", "traffic.", "dock", "rope", "eyes.", "role,", "suits,", "trousers.", "eighties", "decades", "still", "superheroes,"}


class Clip:
    def __init__(self, path: Path):
        self.cap = cv2.VideoCapture(str(path))
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.last, self.frame = -1, None

    def get(self, i):
        i = int(min(max(i, 0), self.n - 1))
        if i != self.last:
            if i != self.last + 1:
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ok, f = self.cap.read()
            if ok:
                self.frame, self.last = f, i
        return self.frame


class Edit(se.Edit):
    def __init__(self, work: Path):
        super().__init__(work)
        self.clip = Clip(work / "clips" / "stare.mp4")

    # ------------------------------------------------------------ timeline
    def build_shots(self):
        Ls, Le = self.Ls, self.Le
        se.STACK = STACK
        self.t_stack_end = len(STACK) * se.STEP + 0.32
        S = [(tuple(STACK), 0.0, None, "stack", {}),
             ("don", self.t_stack_end, None, "push", dict(z=(1.08, 1.0), lb=True))]
        S.append(("jacket_bw", self.w("Six", 0, Ls[0] + 1.6) - 0.05, None, "card", dict(rot=-3)))
        S.append(("falcon", self.w("baritone", 0, Ls[0] + 2.6) - 0.05, None, "card", dict(rot=2.5, w=0.9)))
        S.append(("stare", self.w("stare", 0, Le[0] - 1.2) - 0.1, None, "clip", dict(src=(3.0, 1.0))))
        S.append(("deewaar", Ls[1], None, "card", dict(rot=-2, w=0.86)))
        S.append(("coolie", self.w("dock", 1, Ls[1] + 2.0) - 0.05, None, "card", dict(rot=2.5, w=0.92)))
        S.append(("stare", self.w("fire", 1, Le[1] - 0.9) - 0.1, None, "clip", dict(src=(12.0, 0.8))))
        S.append((("deewaar", "don", "falcon", "kaaliya"), Ls[2], None, "grid", {}))
        S.append(("kaaliya", self.w("Every", 2, Le[2] - 1.6) - 0.05, None, "push", dict(z=(1.0, 1.06))))
        S.append(("bowtie", Ls[3], None, "card", dict(rot=-2.5)))
        S.append(("suit_white", self.w("white", 3, Ls[3] + 2.2) - 0.05, None, "card", dict(rot=2.5)))
        S.append(("car", self.w("flared", 3, Ls[3] + 3.4) - 0.05, None, "card", dict(rot=-2)))
        S.append(("lighter", self.w("Nobody", 3, Le[3] - 1.6) - 0.05, None, "card", dict(rot=2, mono=True)))
        S.append(("jacket_yellow", Ls[4], None, "card", dict(rot=-2.5)))
        S.append(("horse", self.w("cooler", 4, Le[4] - 0.8) - 0.15, None, "card", dict(rot=2.5)))
        S.append((("jacket_bw", "suit_white", "bowtie"), Ls[5], None, "strips", {}))
        S.append(("stare", self.w("Shahenshah", 5, Le[5] - 0.8) - 0.12, None, "clip", dict(src=(14.0, 0.5), lb=True)))
        self.t_quote = 9e9
        self.t_bhai = 9e9
        S.append((None, Le[5] + 1.4, 3.0, "end", {}))
        out = []
        for i, sh in enumerate(S):
            nxt = S[i + 1][1] if i + 1 < len(S) else sh[1] + sh[2]
            out.append((sh[0], sh[1], nxt - sh[1], sh[3], sh[4]))
        return out

    # ------------------------------------------------------------ shots
    def frame(self, ctx, t):
        key, t0, dur, kind, o = self.shot_at(t)
        if kind != "clip":
            return super().frame(ctx, t)
        k = t - t0
        s0, sp = o["src"]
        f = self.clip.get((s0 + k * sp) * 30)
        z = 1.0 + 0.05 * clamp(k / max(dur, 0.1))
        surf = base.to_surface(cv2.cvtColor(f, cv2.COLOR_BGR2BGRA))
        ctx.save()
        ctx.translate(W / 2, H * 0.42)
        ctx.scale(z, z)
        ctx.translate(-W / 2, -H * 0.42)
        ctx.set_source_surface(surf, 0, 0)
        ctx.paint()
        ctx.restore()
        self.type_layer(ctx, t, key, kind, k)

    def backdrop(self, ctx, key, t):
        if key not in self.ph:
            key = "don"
        ph = self.ph[key]
        base.paint_cam(ctx, ph.bg, ph.w, ph.h, ph.w / 2, ph.h / 2, base.cover_scale(ph.w, ph.h) * 1.15)
        ctx.set_source_rgba(0.02, 0.015, 0.01, 0.5)
        ctx.paint()
        ctx.save()
        ctx.select_font_face(HEAVY)
        ctx.set_font_size(300)
        word = "BACHCHAN  —  "
        tw = ctx.text_extents(word).x_advance
        for y, sp in ((560, 1), (1360, -1)):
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

    def type_layer(self, ctx, t, key, kind, k):
        t_h = self.S[1][1]
        t_title_out = self.S[2][1] - 0.15
        if t < t_h:
            self.text(ctx, "FORMA PRESENTS", W / 2, 300, 22, font=MONO, a=0.75 * e_out(prog(t, 0.1, 0.3)), track=8)
        elif t < self.S[2][1]:
            self.text(ctx, "FORMA PRESENTS", W / 2, 300, 22, font=MONO, a=0.75 * (1 - prog(t, t_title_out - 0.3, 0.3)), track=8)
            self.stagger(ctx, "Amitabh", W / 2, 1220, 180, t, t_h + 0.1, t_out=t_title_out)
            self.stagger(ctx, "BACHCHAN", W / 2, 1340, 54, t, t_h + 0.45, font=SANS, italic=False, track=30, step=0.06, t_out=t_title_out)
        if self.S[2][1] <= t < self.S[-1][1]:
            self.text(ctx, f"{int(t * 24):04d}", W - 70, 238, 20, font=MONO, a=0.45, align="r", track=3)

    def sc_end(self, ctx, k):
        super().sc_end(ctx, k)
        # base writes SALMAN KHAN; paint over it and write his name
        ctx.set_source_rgb(0.02, 0.02, 0.02)
        ctx.rectangle(0, 780, W, 105)
        ctx.fill()
        self.stagger(ctx, "AMITABH BACHCHAN", W / 2, 860, 58, k, 0.1, font=SANS, italic=False, track=22, step=0.035)

    # ------------------------------------------------------------ mixed-typography captions
    def build_chunks(self):
        ws = [{"w": x["word"].strip(), "s": x["start"] + LEAD, "e": x["end"] + LEAD} for x in self.words]
        chunks, cur = [], []
        for i, w_ in enumerate(ws):
            cur.append(w_)
            nxt = ws[i + 1] if i + 1 < len(ws) else None
            big_here = w_["w"].lower() in BIG
            if big_here or w_["w"].endswith((".", "?", "!")) or len(cur) >= 5 or nxt is None or nxt["s"] - w_["e"] > 0.35:
                end = nxt["s"] if nxt and nxt["s"] - w_["e"] < 0.35 else w_["e"] + 0.4
                for c in cur:
                    c["n"] = end
                chunks.append(cur)
                cur = []
        self.chunks = chunks

    def _style(self, w):
        lw = w.lower()
        if lw in BIG:
            return "big"
        if lw in ITAL:
            return "ital"
        return "small"

    def _font(self, ctx, st, size=210):
        if st == "big":
            ctx.select_font_face(HEAVY)
            ctx.set_font_size(size)
        elif st == "ital":
            ctx.select_font_face(SERIF, cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(96)
        else:
            ctx.select_font_face(HEAVY)
            ctx.set_font_size(60)

    def _layout(self, ctx, cur):
        """Lines: small/italic words flow together; a big word takes its own line."""
        lines, line = [], []
        for w_ in cur:
            st = self._style(w_["w"])
            txt = w_["w"].rstrip(",.") if st == "big" else w_["w"]
            txt = txt.upper() if st == "big" else (txt.lower() if st == "small" else txt)
            self._font(ctx, st)
            wd = ctx.text_extents(txt).x_advance
            size = 210
            if st == "big" and wd > 960:
                size = 210 * 960 / wd
                wd = 960
            item = (w_, st, txt, wd, size)
            if st == "big":
                if line:
                    lines.append(line)
                lines.append([item])
                line = []
            else:
                if line and sum(i[3] for i in line) + wd + 18 * len(line) > 940:
                    lines.append(line)
                    line = []
                line.append(item)
        if line:
            lines.append(line)
        return lines

    def caption(self, ctx, t, layer="all"):
        cur = None
        for c in self.chunks:
            if c[0]["s"] - 0.05 <= t < c[-1]["n"]:
                cur = c
        if not cur:
            return
        lines = self._layout(ctx, cur)
        def lh_of(ln):
            return max((i[4] * 0.9 if i[1] == "big" else {"ital": 100, "small": 70}[i[1]]) for i in ln)
        tot = sum(lh_of(ln) for ln in lines)
        y = 1490 - tot / 2
        fade = 1 - clamp((t - cur[-1]["n"] + 0.12) / 0.12)
        for ln in lines:
            lh = lh_of(ln)
            y += lh
            wsum = sum(i[3] for i in ln) + 18 * (len(ln) - 1)
            x = W / 2 - wsum / 2
            for w_, st, txt, wd, size in ln:
                age = t - w_["s"]
                draw = (layer == "big") == (st == "big") or layer == "all"
                if age >= 0 and draw:
                    self._font(ctx, st, size)
                    if st == "big":
                        k = e_out(prog(age, 0, 0.28))
                        ctx.save()
                        ctx.translate(x + wd / 2, y - 70)
                        sc = lerp(1.35, 1.0, k)
                        ctx.scale(sc, sc)
                        ctx.move_to(-wd / 2, 70)
                        ctx.text_path(txt)
                        ctx.set_source_rgba(*RED, fade * clamp(age / 0.08))
                        ctx.fill()
                        ctx.restore()
                    else:
                        k = e_out(prog(age, 0, 0.22))
                        a = fade * k
                        dy = (1 - k) * 18
                        ctx.move_to(x + 2, y + dy + 3)
                        ctx.set_source_rgba(0, 0, 0, 0.5 * a)
                        ctx.show_text(txt)
                        ctx.move_to(x, y + dy)
                        ctx.set_source_rgba(*CREAM, a)
                        ctx.show_text(txt)
                x += wd + 18

    def compose(self, t):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(s)
        self.frame(ctx, t)
        key, t0, dur, kind, o = self.shot_at(t)
        if kind != "end":
            # big red words go behind him on full-frame photo shots: draw them, then his cut-out, then the small words
            if kind == "push" and key in self.ph:
                self.caption(ctx, t, "big")
                u = clamp((t - t0) / dur)
                z0, z1 = o.get("z", (1.0, 1.1))
                z = lerp(z0, z1, e_io(u) * 0.6 + u * 0.4)
                self.draw(ctx, key, self.cam(key, z), "fg")
                self.caption(ctx, t, "small")
            else:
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
    out = R / "amitabh_edit.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(vid), "-i", str(a.work / "voice" / "narration.wav"),
                    "-filter_complex", f"[1:a]adelay={int(LEAD * 1000)}|{int(LEAD * 1000)},highpass=f=75,equalizer=f=3200:t=q:w=1.1:g=2.5,"
                    "deesser=i=0.35,acompressor=threshold=-21dB:ratio=3:attack=6:release=90:makeup=2,apad,"
                    "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000,aformat=channel_layouts=stereo[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", str(out)],
                   check=True)
    print("done:", out)


if __name__ == "__main__":
    main()
