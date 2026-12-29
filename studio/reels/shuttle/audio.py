"""Sound for SHUTTLE: the voice, a badminton hall, no music (the song goes on top in Instagram)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, fftconvolve, resample_poly
SR = 48000; T = dict(five=2.33, boxes=3.75, father=7.15, national=10.05, fall=11.95, money=13.95, girl=17.05, bloom=20.21, lucky=23.95, world=28.40, near=32.23, dur=35.6)
VO = [('l1', .35), ('l2', 7.25), ('l3', 14.0)]; V = Path('/home/user/fragrances/studio/work/deepika/voice')
N = round(T['dur'] * SR); g = np.random.default_rng(3); db = lambda d: 10 ** (d / 20); tm = lambda d: np.arange(int(d * SR)) / SR
D, X = np.zeros((2, N)), np.zeros((2, N))


def filt(x, lo=None, hi=None, o=2):
    return sosfiltfilt(butter(o, [lo, hi] if lo and hi else (lo or hi), 'band' if lo and hi else 'high' if lo else 'low', fs=SR, output='sos'), x)


def fx(x, t, d, pan=0.0, send=0.0):
    x = x / (np.abs(x).max() + 1e-9) * db(d); i = int(t * SR); j = max(0, -i); i = max(0, i); n = min(len(x) - j, N - i)
    for c, q in enumerate((np.cos((pan + 1) * np.pi / 4) * 1.41, np.sin((pan + 1) * np.pi / 4) * 1.41)):
        if n > 0: D[c, i:i + n] += x[j:j + n] * q; X[c, i:i + n] += x[j:j + n] * q * send


def smash(t, d, pan=0.0):
    """Strings on cork: a dry pock, a short ring of the frame."""
    u = tm(.35); fx(1.0 * np.sin(2 * np.pi * (430 * u + 9 * (1 - np.exp(-u / .008)))) * np.exp(-u / .016) + .8 * filt(g.normal(0, 1, len(u)), 900, 7000) * np.exp(-u / .005) + .16 * np.sin(2 * np.pi * 1180 * u) * np.exp(-u / .05), t, d, pan, .5)


def boom(t, d, f=44, dec=.35):
    u = tm(dec * 5); fx(np.sin(2 * np.pi * np.cumsum(f + f * 1.6 * np.exp(-u / .02)) / SR) * np.exp(-u / dec), t, d, 0, .1)


def swish(t, dur, d, f0=500, f1=4500, p0=0.0, p1=0.0, peak=.6):
    n = int(dur * SR); u = np.linspace(0, 1, n); o = np.zeros(n + 4096); w = np.hanning(2048)
    for i in range(0, n, 1024):
        c = f0 * (f1 / f0) ** (i / n); o[i:i + 2048] += filt(g.normal(0, 1, 2648), max(40, c * .55), min(18000, c * 1.6), 1)[300:2348] * w
    fx(o[:n] * np.where(u < peak, (u / peak) ** 2, ((1 - u) / (1 - peak)) ** 1.6), t, d, (p0 + p1) / 2, .3)


def bell(t, d, f, dec=.6):
    u = tm(dec * 4); fx((np.sin(2 * np.pi * f * u) + .4 * np.sin(2 * np.pi * f * 2.76 * u) * np.exp(-u * 7)) * np.exp(-u / dec) * np.minimum(1, u / .003), t, d, 0, .8)


def slap(t, d, pan=0.0):
    u = tm(.3); fx(filt(g.normal(0, 1, len(u)), 260, 5200, 1) * np.exp(-u / .011) + .8 * np.sin(2 * np.pi * 92 * u) * np.exp(-u / .05), t, d, pan, .15)


def shutter(t, d, pan=0.0):
    for a, e in ((0, 0), (.055, -4)):
        u = tm(.05); fx(filt(g.normal(0, 1, len(u)), 1500, 9000) * np.exp(-u / .004), t + a, d + e, pan, .15)


smash(0.02, -7); swish(.1, 1.85, -13, 250, 5200, 0, 0, .95); smash(1.93, -3); boom(1.93, -8)
bell(2.36, -22, 880, .5); boom(2.36, -12, 50, .2); swish(2.9, .8, -28, 900, 300)
for t, p in ((3.76, -.4), (4.38, .4), (5.36, -.3)): swish(t - .1, .26, -20, 600, 3200, p, 0, .8); smash(t + .05, -10, p)
smash(6.0, -6); boom(6.0, -10, 48, .25)
for k in range(4): slap(8.15 + .13 * k, -20 + k * 2.2)                                                       # the scoreboard
bell(8.56, -22, 1175); swish(9.85, .4, -19, 500, 3800); smash(10.05, -10, .3); slap(10.82, -17); slap(11.08, -19)
smash(11.14, -13, .2); swish(11.14, .6, -21, 3200, 500, .2, -.9, .2); swish(12.0, 1.0, -20, 2600, 350, 0, 0, .8); smash(12.98, -9); boom(12.98, -7, 40, .4); swish(13.05, .6, -22, 1800, 250)
for k in range(12): slap(14.42 + .75 * (k / 12) ** 1.7, -27 + .6 * k, (-1) ** k * .3)                        # notes being counted
for k in range(4): slap(15.10 + .22 * k, -21, (-1) ** k * .3)
swish(23.4, .58, -17, 300, 5000, 0, 0, .95)
bell(15.16, -21, 1318)
for k in range(4): slap(16.43 + .15 * k, -14, (-1) ** k * .3); shutter(16.45 + .15 * k, -17, (-1) ** k * .4)
bell(18.98, -26, 988, .8); swish(19.35, .9, -14, 200, 6000, 0, 0, .95)
smash(20.21, -4); boom(20.21, -5, 40, .5); bell(20.24, -20, 1046, 1.0); swish(20.3, 1.2, -21, 5000, 500, 0, 0, .1)
for k, t in enumerate((23.95, 25.10, 26.20, 27.30)): swish(t - .16, .3, -20, 600, 4000, (-1) ** k * .5, 0, .6); smash(t, -11, (-1) ** k * .3)
for t in (28.40, 30.30): boom(t, -10, 46, .3); swish(t - .2, .5, -18, 500, 4200); smash(t, -12)
for v in g.uniform(28.6, 31.9, 14): shutter(v, g.uniform(-30, -22), g.uniform(-.8, .8))
swish(32.0, .5, -20, 3500, 400); bell(33.35, -24, 1318, 1.0); bell(33.75, -26, 1568, 1.0); swish(35.0, .6, -24, 300, 3600, 0, 0, .96)
VOX = np.zeros(N)
for n, at in VO:
    x, _ = sf.read(V / f'{n}.wav'); x = filt(x, 70); e = np.sqrt(filt(x ** 2, hi=9).clip(1e-12)); on = e > np.percentile(e, 97) * db(-16); x *= db(-13.2) / np.sqrt(np.mean(x[on] ** 2))
    e = np.sqrt(filt(x ** 2, hi=14).clip(1e-12)); x = x * np.minimum(1, db(-13) / np.maximum(e, 1e-6)) ** .38; k = int(.01 * SR); x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k)
    i = int(at * SR); VOX[i:i + len(x)] += x[:N - i]


def hall(rt, dur):
    n = int(dur * SR); r = g.normal(0, 1, (2, n)) * np.exp(-np.arange(n) / SR * 6.9 / rt); r = np.stack([filt(c, 220, 5200) for c in r]); return r / np.sqrt((r ** 2).sum(1).mean())


R = hall(1.6, 2.0); e = np.sqrt(filt(VOX ** 2, hi=6).clip(0)); duck = 1 - .5 * np.clip(e / np.percentile(e[e > .01], 80), 0, 1)
mix = np.stack([VOX, VOX]) + .05 * np.stack([fftconvolve(VOX, c)[:N] for c in hall(.3, .4)]) + (D + .28 * np.stack([fftconvolve(X[c], R[c])[:N] for c in (0, 1)])) * duck
mix = np.stack([filt(c, 24) for c in mix]) * db(float(sys.argv[1]) if len(sys.argv) > 1 else 0)
up = resample_poly(mix, 4, 1, axis=1); w = 768; m = np.maximum.reduceat(np.abs(up).max(0), np.arange(0, up.shape[1], w)); G = np.minimum(1, db(-1.3) / np.maximum(m, 1e-9)); G = np.minimum.reduce([G, np.r_[G[1:], 1], np.r_[1, G[:-1]]])
for i in range(1, len(G)): G[i] = min(G[i], G[i - 1] + .06)
G = np.minimum(G, np.r_[G[1:], 1]); mix = resample_poly(up * np.interp(np.arange(up.shape[1]), np.arange(len(G)) * w + w / 2, G), 1, 4, axis=1)
sf.write(V / 'final.wav', mix.T.astype(np.float32), SR, subtype='PCM_24'); print(mix.shape[1] / SR, 'limiter', round(20 * np.log10(G.min()), 1))
