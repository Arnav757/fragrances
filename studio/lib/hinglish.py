"""Assemble a Hinglish narration and time every word to a romanised script (for captions).

    python studio/lib/hinglish.py voice_dir roman.txt [--gap 0.35] [--pause 0.4]

voice_dir holds r1.mp3, r2.mp3 ... (one per line). Writes narration.wav, lines.json and words.json.
Uses torchaudio's MMS_FA aligner, which works on romanised text, so Hindi and English mix freely.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio

ap = argparse.ArgumentParser()
ap.add_argument("vd", type=Path)
ap.add_argument("roman", type=Path)
ap.add_argument("--gap", type=float, default=0.35)
ap.add_argument("--pause", type=float, default=0, help="shorten silences inside a line to at most this many seconds")
a = ap.parse_args()
SR = 44100
torch.set_num_threads(2)
bundle = torchaudio.pipelines.MMS_FA
model, tok, align = bundle.get_model(), bundle.get_tokenizer(), bundle.get_aligner()
parts, lines, words, t = [], [], [], 0.0
for i, text in enumerate([x.strip() for x in a.roman.read_text().splitlines() if x.strip()], 1):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(a.vd / f"r{i}.mp3"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).copy()
    env = np.convolve(np.abs(x), np.ones(441) / 441, "same")
    on = np.where(env > 0.012)[0]
    x = x[max(on[0] - 1300, 0): on[-1] + 4400]
    if a.pause:
        quiet = np.convolve(np.abs(x), np.ones(881) / 881, "same") < 0.010
        edge = np.flatnonzero(np.diff(np.r_[0, quiet.astype(np.int8), 0]))
        cap, fade, y, prev = int(a.pause * SR), np.linspace(1, 0, 600), [], 0
        for b, e in zip(edge[::2], edge[1::2]):
            if e - b > cap and b and e < len(x):              # keep both ends of the silence, cross-fade over the cut
                h = cap // 2
                l, r = x[prev:b + h].copy(), x[e - h:]
                l[-600:] = l[-600:] * fade + r[:600] * fade[::-1]
                y.append(l)
                prev = e - h + 600
        x = np.concatenate(y + [x[prev:]]).astype(np.float32)
    n = min(400, len(x))
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    w16 = torchaudio.functional.resample(torch.from_numpy(x)[None], SR, bundle.sample_rate)
    toks = text.split()
    with torch.inference_mode():
        em, _ = model(w16)
        spans = align(em[0], tok([re.sub(r"[^a-z']", "", s.lower()) for s in toks]))
    r = w16.shape[1] / em.shape[1] / bundle.sample_rate
    score = []
    for s, sp in zip(toks, spans):
        words.append({"word": s, "start": round(t + sp[0].start * r, 3), "end": round(t + sp[-1].end * r, 3)})
        score.append(float(np.mean([p.score for p in sp])))
    lines.append({"line": i, "text": text, "start": round(t, 3), "end": round(t + len(x) / SR, 3)})
    print(f"line {i}: {len(x) / SR:.2f}s  align {np.mean(score):.2f} (min {min(score):.2f} {toks[int(np.argmin(score))]})  {text}")
    parts += [x, np.zeros(int(a.gap * SR), np.float32)]
    t += len(x) / SR + a.gap
sf.write(a.vd / "narration.wav", np.concatenate(parts[:-1]), SR)
(a.vd / "lines.json").write_text(json.dumps(lines, indent=1))
(a.vd / "words.json").write_text(json.dumps(words, indent=0))
print(f"narration {t - a.gap:.2f}s, {len(words)} words")
