"""BAAHAR NIKAL, sound: the old man's own voice (lifted out of a phone recording), and a room that answers him. No narrator, no music: "Tu Koi Aur Hai" goes on top in Instagram, from the first second.

    python studio/reels/nikal_audio.py work/nikal        needs voice/teller.wav, writes voice/final.wav and voice/env.npy (his loudness, 120 values a second: it drives the lamp)
"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, fftconvolve, resample_poly
sys.path.insert(0, str(Path(__file__).parent / "nikal")); import beats as C
V = Path(sys.argv[1]).resolve() / "voice"; SR = 48000; N = int(C.DUR * SR); g = np.random.default_rng(23); T = np.arange(N) / SR; W, K, S = C.W, C.CUT, C.SUNG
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
ROOM = hall(.42, 220, 5600, .009, .6); bell = lambda x, f, gain, q=1.0: x + (db(gain) - 1) * filt(x, f / 2 ** (.5 / q), f * 2 ** (.5 / q), 1)
# ---------------------------------------------------------------- the voices
raw, sr = sf.read(V / "teller.wav"); raw = raw.mean(1) if raw.ndim > 1 else raw; raw = resample_poly(raw, 160, 147) if sr == 44100 else raw; VOX, near, far = np.zeros(N), np.zeros(N), np.zeros(N)
LOUD = dict(dar=-1.5, lagta=-1.5, apni=-.5, kaayar=1.5, kisse=-.5, kaun=-.5, bata=1.0, bol=.5, andar=-1.0, tu=.3, main=-.5, heer=-.8, farebi=1.2, dhoke=1.2, nikal=1.5)
for k, (a, b, at) in C.VOICE.items():
    x = raw[int(a * SR):int(b * SR)].copy(); x *= env(len(x), .012, .06); x = np.pad(x, SR // 10); x = filt(x, 70); x = bell(x, 260, -2.0); x = bell(x, 3000, 3.0, .7); x = x + .25 * filt(x, 6500, 12000, 1)
    lv = np.sqrt(filt(x ** 2, hi=12).clip(1e-9)); top = np.percentile(lv, 97); x = x * np.minimum(1, (lv / (top * db(-9))).clip(1e-6) ** -.30); lv = np.sqrt(filt(x ** 2, hi=20).clip(1e-9)); gate = np.clip(lv / (np.percentile(lv, 97) * db(-27)), 0, 1) ** 1.2; x = x * filt(gate, hi=30).clip(0, 1)          # even his words out, let the room between them go quiet
    on = lv > np.percentile(lv, 97) * db(-15); x *= db(-14.2 + LOUD[k]) / np.sqrt(np.mean(x[on] ** 2)); put(VOX, x, at - .1); put(far if k in ("kaayar", "bata", "farebi", "dhoke", "nikal", "tu") else near, x, at - .1)
voice = np.stack([VOX, VOX]) + .10 * wet(near, ROOM) + .085 * wet(far, ROOM) + .20 * wet(filt(far, 200, 4200), HALL)
e = np.sqrt(filt(VOX ** 2, hi=25).clip(0)); q = e[::SR // 120][:int(C.DUR * 120)]; q = np.clip(q / np.percentile(q[q > .01], 92), 0, 1.25); r = 0.0; o = []
for v in q: r = v if v > r else r * .905; o.append(r)                                                      # up at once, down slowly
np.save(V / "env.npy", np.array(o, np.float32))
# ---------------------------------------------------------------- the room
def heart(t, d):
    for q, e in ((0, 0), (.19, -3)): u = tm(.40); fx(np.sin(2 * np.pi * np.cumsum(46 + 44 * np.exp(-u / .02)) / SR) * np.exp(-u / .07) + .75 * np.sin(2 * np.pi * 118 * u) * np.exp(-u / .045) + .40 * np.sin(2 * np.pi * 236 * u) * np.exp(-u / .03) + .10 * filt(noise(.40), 200, 900) * np.exp(-u / .02), t + q, d + e, send=.15)
def relay(t, d): click(t, d, 1100, 5200, .006); click(t + .031, d - 7, 700, 3800, .009); boom(t, d - 3, 70, .05, .4)                    # a breaker thrown
def slam(t, d, f=40): boom(t, d, f, .42, .7); click(t, d - 6, 500, 3600, .014, send=.5); fx(filt(noise(.5), 180, 1500) * np.exp(-tm(.5) / .09), t, d - 8, send=.6)
def air(t, dur, d, f0, f1, p0=0.0, p1=0.0, peak=.55): u = np.linspace(0, 1, int(dur * SR)); e = np.where(u < peak, (u / peak) ** 1.7, ((1 - u) / (1 - peak)) ** 1.6); fx(band(dur, lambda z: f0 * (f1 / f0) ** z, .55) * e, t, d, p0 + (p1 - p0) * u, .35)
def breathv(t0, t1, d, seed, pan):                                                                          # voices without words: noise shaped like talking
    L = t1 - t0; n = int(L * SR); syl = np.interp(np.arange(n) / SR * 5.2, np.arange(int(L * 5.2) + 3), np.random.default_rng(seed).uniform(0, 1, int(L * 5.2) + 3) ** 2.2); r = np.random.default_rng(seed + 50); x = sum(filt(r.normal(0, 1, n), c * .86, c * 1.16) * (.4 + .6 * np.interp(np.arange(n) / SR * 4, np.arange(int(L * 4) + 3), r.uniform(0, 1, int(L * 4) + 3))) for c in (650, 1250, 2500, 3900)); fx(x * syl * env(n, .5, .01), t0, d, pan, .5)
relay(.0, -24); boom(0, -19, 46, .30, .2); air(.10, 1.2, -36, 500, 1500, -.5, .6)
relay(K["kahani"], -27); slam(W["kaayar"][0][0], -9, 42); slam(W["kaayar"][0][0] + .21, -7, 38); relay(4.98, -26)
for j, p in enumerate((-.8, .7, -.35, .85, -.6, .3)): breathv(K["crowd"], 7.02 + .20 * j, -31, 300 + j, p)
for j in range(5): t = 7.06 + .22 * j; click(t, -27, 500, 2600, .010, -.7 + .35 * j, .5); boom(t, -25, 66, .07, .3, -.7 + .35 * j)
slam(W["bata"][0][0], -11, 46); boom(W["bol"][0][0], -15, 50, .22, .4)
n = int(4.5 * SR); u = np.linspace(0, 1, n); fx((filt(noise(4.5)[:n], 40, 150) + .10 * filt(noise(4.5)[:n], 300, 900) * u) * (.35 + .65 * u ** 1.6) * env(n, .5, .012), K["andar"], -21); boom(K["andar"], -17, 40, .5, .1); boom(W["tu"][3][0], -15, 44, .30, .2)
relay(K["dead"], -20); heart(14.56, -17); heart(17.02, -21); heart(17.86, -20)
n = int(1.9 * SR); fx((filt(noise(1.9), 45, 190)) * np.linspace(.2, 1, n) * env(n, .3, .25), K["heer"], -25)
L = K["farebi"] - K["waste"] + .02; n = int(L * SR); u = np.linspace(0, 1, n); fx((band(L, lambda z: 420 + 260 * np.sin(5 * z), .5)[:n] * (.4 + .6 * slow(n, 1.6)) + .5 * filt(noise(L)[:n], 60, 240)) * env(n, .10, .02), K["waste"], -21, .35 * np.sin(3 * u), .4); boom(K["waste"], -17, 38, .5, .1)
slam(W["farebi"][0][0], -8, 40); slam(W["dhoke"][0][0], -8, 38); slam(W["dhoke"][0][0] + .28, -11, 44)
for t, d in ((W["nikal"][0][0], -10), (W["nikal"][2][0], -8), (W["nikal"][4][0], -6.5)): slam(t, d, 38)
u = np.linspace(0, 1, int(1.15 * SR)); fx((band(1.15, lambda z: 200 + 3200 * z ** 2, .6) + .25 * filt(noise(1.15), 40, 160)) * u ** 2.6 * env(len(u), .01, .004), K["drop"] - .06 - 1.15, -17, send=.2)
boom(K["drop"], -7, 34, .80, .35); fx(filt(noise(1.2), 300, 3000) * np.exp(-tm(1.2) / .30), K["drop"], -27, send=.6)                       # from here the song has it
air(K["koi"] - .30, 1.5, -31, 260, 700, -.7, .7, .4); air(K["aur"] - .25, 1.2, -33, 300, 800, .6, -.5, .4)
air(K["hai"] - .35, .9, -30, 900, 2400, 0, -.3, .5)
for j in range(4): t = K["hai"] + .32 + .33 * j; boom(t, -24 - 2.5 * j, 74, .05, .7, -.15 - .2 * j); click(t + .012, -35 - 2.5 * j, 700, 3000, .010, -.15 - .2 * j, .6)          # he walks
relay(K["black"], -19)
bed = np.stack([filt(g.normal(0, 1, N), 140, 2400, 1) for _ in range(2)]); bed *= db(-55) / np.sqrt((bed ** 2).mean()); mix = db(-1.8) * voice + db(1.2) * (D + .75 * np.stack([wet(X[i], HALL[i:i + 1])[0] for i in range(2)])) + bed; mix *= np.minimum(1, np.minimum(T / .003, (C.DUR - T) / .15))
# ---------------------------------------------------------------- limiter, looking ahead 4 ms, on the true peaks
up = resample_poly(mix, 4, 1, axis=1); pk = np.abs(up).max(); lim = db(-1.4); e = np.abs(up).max(0); w = int(.004 * SR * 4); m = np.maximum.reduceat(e, np.arange(0, len(e), w)); G = np.minimum(1, lim / np.maximum(m, 1e-9)); G = np.minimum(np.minimum(G, np.r_[G[1:], 1]), np.r_[1, G[:-1]])
for i in range(1, len(G)): G[i] = min(G[i], G[i - 1] + .06)
G = np.minimum(G, np.r_[G[1:], 1]); mix = resample_poly(up * np.interp(np.arange(len(e)), np.arange(len(G)) * w + w / 2, G), 1, 4, axis=1)
sf.write(V / "final.wav", mix.T.astype(np.float32), SR, subtype="PCM_24"); print("peak before limiter %.1f dB, after %.1f dB" % (20 * np.log10(pk), 20 * np.log10(np.abs(resample_poly(mix, 4, 1, axis=1)).max())))
