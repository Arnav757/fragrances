"""LISTEN AGAIN, sound: the narrator, a bathroom at night, a hand on glass. No music in the file; the song goes under it in Instagram.

    python studio/reels/stay_audio.py work/stay
"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
sys.path.insert(0, str(Path(__file__).parent / "stay")); import cues as C
from cues import ws
V = Path(sys.argv[1]).resolve() / "voice"; SR = 48000; N = int(C.DUR * SR); g = np.random.default_rng(3); T = np.arange(N) / SR
db = lambda d: 10 ** (d / 20)
def filt(x, lo=None, hi=None, o=2): s = butter(o, [lo, hi], "band", fs=SR, output="sos") if lo and hi else butter(o, lo or hi, "high" if lo else "low", fs=SR, output="sos"); return sosfiltfilt(s, x)
def env(n, a, r): e = np.ones(n); a, r = int(a * SR), int(r * SR); e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[n - r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2; return e
def put(b, x, t): i = int(t * SR); n = min(len(x), N - i); b[i:i + n] += x[:n]
def norm(x, r): return x * db(r) / (np.sqrt(np.mean(x ** 2)) + 1e-9)
# --- voice: each phrase where its picture is
take, sr = sf.read(V / "t1.wav"); take = take if take.ndim == 1 else take.mean(1); assert sr == SR
vo = np.zeros(N)
for k, (a, b, at, _) in C.P.items(): x = take[int(a * SR):int(b * SR)].copy(); x *= env(len(x), .012, .05); put(vo, x, at)
vo = filt(vo, 70); lvl = np.sqrt(filt(vo ** 2, hi=12).clip(1e-9)); gain = np.minimum(1, (lvl / db(-23)).clip(1e-6) ** -.38); vo = vo * gain                        # gentle levelling
vo = vo + .16 * filt(vo, 3200, 9000)                                                                                                                         # a little air
on = np.abs(vo) > db(-45); vo *= db(-15.5) / np.sqrt(np.mean(vo[on] ** 2))
n = int(.75 * SR); ir = g.normal(0, 1, (2, n)) * np.exp(-np.arange(n) / SR / .13); ir[:, :int(.011 * SR)] = 0
for d, a in ((.013, .8), (.019, .6), (.027, .5), (.036, .35)): ir[0, int(d * SR)] += a * 9; ir[1, int(d * SR * 1.07)] += a * 9
ir = np.stack([filt(c, 260, 6500) for c in ir]); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))                                                              # tiles
out = np.stack([vo, vo]) + .085 * np.stack([fftconvolve(vo, c)[:N] for c in ir])
# --- the room: rain outside, heard through glass
bed = np.stack([norm(filt(g.normal(0, 1, N), 350, 5200, 1), -51) for _ in range(2)]) * (1 + .25 * np.sin(2 * np.pi * T / 7.3)); FX = np.zeros((2, N))
def fx(x, t, d, pan=0.0): x = x / (np.abs(x).max() + 1e-9) * db(d); L, R = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4); put(FX[0], x * L * 1.41, t); put(FX[1], x * R * 1.41, t)
for _ in range(150):
    n = int(g.uniform(.012, .03) * SR); x = g.normal(0, 1, n) * np.exp(-np.arange(n) / SR / g.uniform(.002, .006)); put(FX[int(g.integers(2))], filt(np.pad(x, 400), g.uniform(700, 1800), 7000)[400:] * db(g.uniform(-49, -40)), g.uniform(0, C.DUR - .1))
def wipe(t0, t1, d=-27, a=-1, b=1):
    n = int((t1 - t0 + .10) * SR); u = np.linspace(0, 1, n); x = g.normal(0, 1, n); lo, hi = filt(x, 300, 1300), filt(x, 1100, 4200); y = (lo * (1 - u * .5) + hi * (.35 + .5 * np.sin(np.pi * u))) * np.sin(np.pi * u ** .8) ** 1.2; y *= 1 + .35 * filt(g.normal(0, 1, n), hi=40) * 8; y = y / np.abs(y).max() * db(d); p = a + (b - a) * u; put(FX[0], y * np.cos((p * .7 + 1) * np.pi / 4) * 1.41, t0); put(FX[1], y * np.sin((p * .7 + 1) * np.pi / 4) * 1.41, t0)
def rub(t0, t1, d=-35):
    n = int((t1 - t0) * SR); x = filt(g.normal(0, 1, n), 900, 3600); m = np.clip(.5 + filt(g.normal(0, 1, n), hi=9) * 45, .05, 1.6); fx(x * m * env(n, .03, .05), t0, d)
def breath(t, dur=.8, d=-33): n = int(dur * SR); x = filt(g.normal(0, 1, n), 500, 2600) + .5 * filt(g.normal(0, 1, n), 2600, 6000); fx(x * env(n, dur * .35, dur * .6), t, d)
def plink(t, d=-33, f=1100, pan=0.0): n = int(.12 * SR); u = np.arange(n) / SR; fr = f * (1 + .55 * (1 - np.exp(-u / .018))); fx(np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-u / .020) * np.minimum(1, u / .0015), t, d, pan)
def thud(t, d=-15): n = int(.40 * SR); u = np.arange(n) / SR; x = np.sin(2 * np.pi * np.cumsum(62 + 60 * np.exp(-u / .03)) / SR) * np.exp(-u / .085) + .30 * filt(g.normal(0, 1, n), 200, 1500) * np.exp(-u / .02) * 3; fx(x * np.minimum(1, u / .002), t, d)
wipe(.04, .52, -24); wipe(6.58, 6.92, -26, 1, -1); wipe(9.72, 10.10, -28); wipe(24.22, 24.57, -26, 1, -1); wipe(28.84, 29.24, -31, -.4, .4)
for a, b in ((ws("wrong", 5) - .05, 2.55), (ws("she", 1) - .02, ws("she", 1) + .44), (ws("he") - .1, ws("he") + .42), (ws("boy") - .1, ws("boy") + 1.6), (ws("tie", 2) - .12, ws("tie", 2) + .26), (ws("salary", 2) - .1, ws("salary", 2) + .5), (24.50, 25.45), (25.55, 26.42), (26.50, 27.20), (28.14, 28.80), (28.98, 29.60), (29.70, 31.0), (32.56, 33.94), (34.10, 35.62)): rub(a, b)
t0 = ws("morning") - .06
for q in (.02, .22, .42, .62, .90): rub(t0 + q, t0 + q + .16, -31)
for t, d in ((2.92, .7), (9.0, .7), (14.95, .8), (19.65, 1.0), (22.08, .7), (27.65, .6), (31.75, .7), (36.1, 1.1), (38.95, .7)): breath(t, d)
for t, f in ((1.45, 1250), (5.1, 1000), (8.0, 1150), (11.2, 980), (23.2, 860), (23.6, 1210), (26.0, 1040), (30.1, 930), (33.9, 1120), (35.9, 900), (38.4, 1010)): plink(t, -34, f, g.uniform(-.5, .5))
for i in range(16): plink(ws("one") + .25 + .08 * i + g.uniform(0, .05), -37, g.uniform(850, 1500), g.uniform(-.8, .8))
thud(22.79, -14)
FX += .30 * np.stack([fftconvolve(FX[i], ir[i])[:N] for i in range(2)])
mix = out + bed + FX; mix *= np.minimum(1, np.minimum(T / .02, (C.DUR - T) / .12)); up = resample_poly(mix, 4, 1, axis=1); pk = np.abs(up).max()
lim = db(-1.6); e = np.abs(up).max(0); w = int(.004 * SR * 4); from_ = np.maximum.reduceat(e, np.arange(0, len(e), w)); G = np.minimum(1, lim / np.maximum(from_, 1e-9)); G = np.minimum(np.minimum(G, np.r_[G[1:], 1]), np.r_[1, G[:-1]]); Gf = np.interp(np.arange(len(e)), np.arange(len(G)) * w + w / 2, G); mix = resample_poly(up * Gf, 1, 4, axis=1)
sf.write(V / "final.wav", mix.T.astype(np.float32), SR, subtype="PCM_24"); print("peak before limiter %.1f dB, after %.1f dB" % (20 * np.log10(pk), 20 * np.log10(np.abs(resample_poly(mix, 4, 1, axis=1)).max())))
