"""TU BATA, sound: one match, its fire, a fuse. No narrator and no music: "Tu Koi Aur Hai" goes on top in Instagram, from the first second.

    python studio/reels/maachis_audio.py work/maachis        writes voice/final.wav
"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, fftconvolve, resample_poly
sys.path.insert(0, str(Path(__file__).parent / "maachis")); import cues as C
V = Path(sys.argv[1]).resolve() / "voice"; V.mkdir(parents=True, exist_ok=True); SR = 48000; N = int(C.DUR * SR); g = np.random.default_rng(11); T = np.arange(N) / SR; W, K, S = C.W, C.CUT, C.SUNG
db = lambda d: 10 ** (d / 20); tm = lambda d: np.arange(int(d * SR)) / SR; noise = lambda d: g.normal(0, 1, int(d * SR))
def filt(x, lo=None, hi=None, o=2): s = butter(o, [lo, hi], "band", fs=SR, output="sos") if lo and hi else butter(o, lo or hi, "high" if lo else "low", fs=SR, output="sos"); return sosfiltfilt(s, x)
def env(n, a, r): e = np.ones(n); a, r = int(a * SR), int(r * SR); e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[n - r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2; return e
def put(b, x, t): i = int(t * SR); j = max(0, -i); i = max(i, 0); n = min(len(x) - j, N - i); n > 0 and b[i:i + n].__iadd__(x[j:j + n])
def hall(rt, lo, hi, pre, dur): n = int(dur * SR); r = g.normal(0, 1, (2, n)) * np.exp(-np.arange(n) / SR * 6.9 / rt); r[:, :int(pre * SR)] = 0; r = np.stack([filt(c, lo, hi) for c in r]); return r / np.sqrt((r ** 2).sum(1, keepdims=True))
HALL = hall(1.7, 180, 4800, .020, 2.0); wet = lambda x, r: np.stack([fftconvolve(x, c)[:N] for c in r]); D, X = np.zeros((2, N)), np.zeros((2, N))
def fx(x, t, d, pan=0.0, send=.0):
    """pan: a number, or one per sample for things that move."""
    x = x / (np.abs(x).max() + 1e-9) * db(d); l, r = np.cos((pan + 1) * np.pi / 4) * 1.41, np.sin((pan + 1) * np.pi / 4) * 1.41
    for i, q in enumerate((l, r)): put(D[i], x * q, t); send and put(X[i], x * q * send, t)
def slow(n, f, o=0): """Smooth random wobble, 0..1, about f times a second."""; k = int(n / SR * f) + 4; return np.interp(np.arange(n) / SR * f, np.arange(k), g.uniform(0, 1, k))
def sweep(d, f0, f1, p=1.0): u = np.linspace(0, 1, int(d * SR)); return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (u ** p)) / SR)
def band(d, f, k=.5):
    n = int(d * SR); o = np.zeros(n + 4096); w = np.hanning(2048)
    for i in range(0, n, 1024): c = f(i / n); o[i:i + 2048] += filt(g.normal(0, 1, 2048 + 600), max(c * (1 - k), 25), min(c * (1 + k), 20000), 1)[300:2348] * w
    return o[:n]
def boom(t, d, f=44, dec=.5, dust=.25, pan=0.0): u = tm(dec * 5); x = np.sin(2 * np.pi * np.cumsum(f + f * 1.4 * np.exp(-u / .035)) / SR) * np.exp(-u / dec) + .62 * np.sin(2 * np.pi * np.cumsum(f * 2.5 + f * 2 * np.exp(-u / .03)) / SR) * np.exp(-u / (dec * .45)) + dust * filt(noise(dec * 5), 140, 1600) * np.exp(-u / .07) * 3.2; fx(x * np.minimum(1, u / .002), t, d, pan, .35)
def click(t, d, lo=1400, hi=6500, dec=.004, pan=0.0, send=.25): u = tm(.09); x = np.r_[np.zeros(SR // 200), filt(noise(.09), lo, hi) * np.exp(-u / dec)]; fx(x, t - .005, d, pan, send)
def crackle(d, rate, lo=900, hi=7000, shape=None):
    """Dry wood and paper: short snaps of very different sizes; shape(0..1) thins them out."""
    n = int(d * SR); x = np.zeros(n + SR // 10); u = tm(.05)
    for t in g.uniform(0, 1, g.poisson(rate * d)):
        if shape and g.uniform() > shape(t): continue
        c, q = np.exp(g.uniform(np.log(lo), np.log(hi))), g.uniform(.0012, .008); s = (np.sin(2 * np.pi * c * u + g.uniform(0, 6)) + .8 * g.normal(0, 1, len(u))) * np.exp(-u / q) * min(3.0, .15 + .25 * g.pareto(1.9)); i = int(t * n); x[i:i + len(s)] += s
    return x[:n]
def roar(d, lo=45, hi=380, air=.22): n = int(d * SR); return filt(noise(d)[:n], lo, hi) * (.45 + .75 * slow(n, 9)) * 2.2 + air * filt(noise(d)[:n], 600, 3600) * (.3 + slow(n, 14))
def flame(t0, t1, d, gust=1.0): L = t1 - t0; n = int(L * SR); fx((filt(noise(L)[:n], 28, 170) * (.35 + slow(n, 10 * gust)) + .10 * filt(noise(L)[:n], 500, 2600) * slow(n, 16)) * env(n, min(.05, L / 4), min(.12, L / 3)), t0, d)          # one small flame breathing
def puff(t, d, dur=.5, f0=900, f1=160, pan=0.0): u = np.linspace(0, 1, int(dur * SR)); fx(band(dur, lambda z: f0 * (f1 / f0) ** z, .7) * np.minimum(1, u / .02) * (1 - u) ** 2.2, t, d, pan, .3)     # a flame catching: air pushed aside
def woosh(t, dur, d, f0, f1, p0, p1, peak=.6): u = np.linspace(0, 1, int(dur * SR)); e = np.where(u < peak, (u / peak) ** 2, ((1 - u) / (1 - peak)) ** 1.5); fx(band(dur, lambda z: f0 * (f1 / f0) ** z, .55) * e, t, d, p0 + (p1 - p0) * u, .35)
def tick(t, d, f=330, pan=0.0): u = tm(.16); fx((np.sin(2 * np.pi * f * u) * np.exp(-u / .018) + .5 * np.sin(2 * np.pi * f * 2.76 * u) * np.exp(-u / .008) + .25 * filt(noise(.16), 900, 4200) * np.exp(-u / .004)) * np.minimum(1, u / .001), t, d, pan, .45)        # a word set down
def heart(t, d):
    for q, e in ((0, 0), (.19, -3)): u = tm(.40); fx(np.sin(2 * np.pi * np.cumsum(46 + 44 * np.exp(-u / .02)) / SR) * np.exp(-u / .07) + .75 * np.sin(2 * np.pi * 118 * u) * np.exp(-u / .045) + .40 * np.sin(2 * np.pi * 236 * u) * np.exp(-u / .03) + .10 * filt(noise(.40), 200, 900) * np.exp(-u / .02), t + q, d + e, send=.15)
def stamp(t, d, pan=0.0): boom(t, d, 74, .075, .9, pan); click(t, d - 5, 500, 3800, .012, pan, .3); click(t + .012, d - 12, 2200, 9000, .006, pan)                  # a printing block coming down
def burning(t0, t1, d): L = t1 - t0; n = int(L * SR); u = np.linspace(0, 1, n); e = np.minimum(1, u / .5) ** 1.5 * np.minimum(1, (1 - u) / .12); fx((roar(L, 70, 520, .5)[:n] * .5 + crackle(L, 150, 1200, 9000) * 1.6) * e, t0, d, send=.15)
# 0 to 2.7: the match
n = int(.30 * SR); u = np.linspace(0, 1, n); fx(band(.30, lambda z: 2300 + 2600 * z, .6) * (.35 + .65 * slow(n, 170)) * (.25 + .75 * u) * env(n, .008, .03), .0, -15, np.linspace(-.5, 0, n), .2); fx(crackle(.36, 220, 1800, 9000), .02, -19, -.1)
puff(.27, -9, .75, 1500, 120); fx(roar(.9, 50, 300, .5) * np.exp(-tm(.9) / .22), .27, -13, send=.2); fx(crackle(1.1, 90, 1500, 8000, lambda q: 1 - q), .28, -22, .1); flame(.45, 2.72, -27)
for w, d, f in (("dar", -21, 262), ("lagta", -24, 233), ("hai", -22, 196)): tick(W[w], d, f); boom(W[w], d - 1, 62, .10, .1)
# 2.7: apni kahani mujhse
puff(2.70, -17, .5, 1100, 200); flame(2.72, 5.52, -26); tick(W["apni"], -28, 294); tick(W["kahani"], -28, 262); boom(W["mujhse"], -13, 50, .28, .4); puff(W["mujhse"], -16, .55, 1300, 150)
for w in ("pooch", "raha", "hai2"): tick(W[w], -29, 233)
# 5.55: kaayar
u = np.linspace(0, 1, int(.40 * SR)); fx(band(.40, lambda z: 240 + 2600 * z ** 2, .6) * u ** 3 * env(len(u), .01, .006), K["kaa"] - .40, -19, send=.2)
for q, d in (("kaa", -8), ("yar", -5.5)): boom(K[q], d, 40, .42, .7); puff(K[q], d - 3, .8, 1900, 90)
fx(roar(1.36, 45, 420, .35) * env(int(1.36 * SR), .02, .14), K["kaa"], -11, send=.15); fx(crackle(1.3, 110, 700, 6000), K["kaa"] + .02, -15, .1, .15); woosh(K["whip"] - .03, .30, -14, 700, 2600, .7, -.7, .45)
# 6.95: who is there?
L = K["bata"] - K["yahaan"]; n = int(L * SR); fx(filt(noise(L), 1800, 5200) * (.6 + .4 * slow(n, 24)) * env(n, .05, .10), K["yahaan"], -41, .3, .3); flame(K["yahaan"], K["bata"], -28); u = tm(L); fx((np.sin(2 * np.pi * 61.7 * u) + .4 * np.sin(2 * np.pi * 92.6 * u + 1)) * env(n, .5, .3), K["yahaan"], -31, send=.5)
for w, f in (("kisse", 175), ("darta", 165), ("kaun", 156), ("yahaan", 147)): tick(W[w], -22, f); boom(W[w], -23, 55, .12, .1)
woosh(8.00, .42, -22, 500, 1500, .5, .6)
for t, p in ((8.36, .65), (8.62, -.6), (8.88, -.7), (9.14, .7)): u = np.linspace(0, 1, int(.26 * SR)); woosh(t - .20, .34, -20, 420, 1900, -p * .3, p, .62); tick(t, -20, 520, p); fx(sweep(.6, 96, 88) * np.exp(-tm(.6) / .18), t, -23, p, .7)
# 9.75: tu bata. bol.
puff(K["bata"], -17, .5, 1200, 180); flame(K["bata"], K["dil"], -25, 1.3); tick(W["tu1"], -20, 294); boom(W["tu1"], -19, 60, .14, .1); tick(W["bata"], -21, 262)
u = np.linspace(0, 1, int(.13 * SR)); fx(band(.13, lambda z: 500 + 2500 * z, .6) * u ** 2, W["bol"] - .13, -20); boom(W["bol"], -7, 42, .45, .8); puff(W["bol"], -9, .9, 2100, 80); fx(crackle(.6, 80, 900, 6000, lambda q: 1 - q), W["bol"], -20)
# 11.15: dil; 13.15: tu?
for t, d in ((W["dil"], -9), (W["dil"] + .74, -10), (13.22, -16), (13.98, -18)): heart(t, d)
fx(roar(2.0, 50, 260, .1) * env(int(2.0 * SR), .5, .3), K["dil"], -29); puff(W["dil"], -20, .5, 700, 120); flame(K["tu"], K["dead"] - .02, -21, 1.5); tick(W["chahta"], -28, 220); tick(W["kya2"], -28, 208); tick(W["tu"], -20, 175); boom(W["tu"], -19, 52, .16, .1)
n = int(.34 * SR); fx(filt(noise(.34), 260, 1700) * slow(n, 30) * np.linspace(.2, 1, n), K["dead"] - .34, -24); puff(K["dead"] - .01, -20, .16, 900, 300); n = int(.30 * SR); fx(filt(noise(.30), 3600, 9500) * np.exp(-tm(.30) / .07) * (.4 + slow(n, 60)), K["dead"], -34, send=.4)
# 14.86: the song has it now
boom(K["drop"], -4.5, 36, .75, .6); puff(K["drop"], -9, 1.3, 2600, 70); fx(roar(2.5, 45, 360, .25) * env(int(2.5 * SR), .02, .5), K["drop"], -19); fx(crackle(2.4, 45, 900, 6000), K["drop"], -23, .1)
for a, b in ((16.12, 16.56), (18.02, 18.42), (20.15, 20.62)): boom(a, -12, 52, .16, .8); click(a, -17, 700, 5200, .010); click(b, -24, 900, 5200, .007)
burning(K["koi"] - .62, K["koi"] + .18, -17); burning(K["aur"] - .56, K["aur"] + .18, -17); burning(K["hai"] - .74, K["hai"] + .18, -17); stamp(K["koi"], -9); stamp(K["aur"], -9); boom(K["hai"], -15, 48, .35, .1); woosh(K["hai"] - .05, 1.0, -27, 2600, 5200, -.3, .3, .15)
f = np.cumsum([0, 8, 7, 6, 6, 5, 5, 4, 4, 4, 3])                                                                    # the border closes in, ten cuts
for j, k in enumerate(f): t = K["box"] + k / 30; click(t, -15 + .4 * j, 900, 5600, .007, .35 * (-1) ** j, .2); tick(t, -23 + .9 * j, 240 * 2 ** (j / 7), .35 * (-1) ** j)
# 24.66: the fuse, moving round the picture; 27.3: bang
run = lambda t: (lambda u: .62 * u + .38 * u ** 2.6)(np.clip((t - K["fuse"]) / (K["free"] - K["fuse"] - .06), 0, 1)); L = K["free"] - .06 - K["fuse"]; n = int(L * SR); tt = K["fuse"] + np.arange(n) / SR; q = run(tt) * 1640; px = np.interp(q, [0, 200, 820, 1020, 1640], [-1, -1, 1, 1, -1]) * .75; rise = np.linspace(.45, 1, n) ** 1.4
fx((filt(noise(L)[:n], 2400, 11000) * (.25 + .9 * slow(n, 55)) + 1.3 * crackle(L, 120, 2200, 11000)) * rise * env(n, .02, .004), K["fuse"], -10.5, px, .12); click(K["fuse"], -16, 1200, 8000, .02, -.7); fx(roar(L, 60, 480, .3)[:n] * rise ** 1.6 * env(n, .3, .004), K["fuse"], -15)
u = np.linspace(0, 1, int(1.1 * SR)); fx((band(1.1, lambda z: 180 + 3800 * z ** 2, .6) + .30 * sweep(1.1, 70, 300, 1.5)) * u ** 3 * env(len(u), .01, .004), K["free"] - .06 - 1.1, -17, send=.15)
boom(K["free"], -2.5, 33, .95, .9); puff(K["free"], -6, 1.2, 4200, 90); fx(filt(noise(.5), 1200, 9500) * np.exp(-tm(.5) / .05), K["free"], -8, send=.5); fx(crackle(1.7, 150, 1300, 9000, lambda q: (1 - q) ** 2), K["free"] + .05, -14, send=.4)
for t, p, d in ((.08, 0, -12), (.20, -.6, -13), (.30, .6, -13), (.42, -.6, -12), (.52, .6, -12)): stamp(K["free"] + t, d, p)
# 29.5: he leaves, the light goes with him; one small flame, blown out
E, OUT = K["end"], K["end"] + 2.62; woosh(E - .02, 1.35, -23, 1500, 300, .1, -.9, .22); puff(E + .70, -20, .5, 1300, 170); flame(E + .75, OUT - .02, -24); tick(E + .70, -22, 262); tick(E + 1.15, -30, 392)
n = int(.30 * SR); fx(filt(noise(.30), 420, 2300) * env(n, .16, .05), OUT - .25, -21, -.15, .15); puff(OUT - .02, -22, .16, 900, 260); n = int(.4 * SR); fx(filt(noise(.4), 3400, 9000) * np.exp(-tm(.4) / .09) * (.4 + slow(n, 60)), OUT, -36, send=.5)
bed = np.stack([filt(g.normal(0, 1, N), 160, 2600, 1) for _ in range(2)]); bed *= db(-57) / np.sqrt((bed ** 2).mean()); mix = D + .75 * np.stack([wet(X[i], HALL[i:i + 1])[0] for i in range(2)]) + bed; mix *= db(5.0) * np.minimum(1, np.minimum(T / .003, (C.DUR - T) / .12))
# ---------------------------------------------------------------- limiter, looking ahead 4 ms, on the true peaks
up = resample_poly(mix, 4, 1, axis=1); pk = np.abs(up).max(); lim = db(-1.4); e = np.abs(up).max(0); w = int(.004 * SR * 4); m = np.maximum.reduceat(e, np.arange(0, len(e), w)); G = np.minimum(1, lim / np.maximum(m, 1e-9)); G = np.minimum(np.minimum(G, np.r_[G[1:], 1]), np.r_[1, G[:-1]])
for i in range(1, len(G)): G[i] = min(G[i], G[i - 1] + .06)
G = np.minimum(G, np.r_[G[1:], 1]); mix = resample_poly(up * np.interp(np.arange(len(e)), np.arange(len(G)) * w + w / 2, G), 1, 4, axis=1)
sf.write(V / "final.wav", mix.T.astype(np.float32), SR, subtype="PCM_24"); print("peak before limiter %.1f dB, after %.1f dB" % (20 * np.log10(pk), 20 * np.log10(np.abs(resample_poly(mix, 4, 1, axis=1)).max())))
