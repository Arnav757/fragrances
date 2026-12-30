"""7TH STONE, sound: a plain English voice, and the stone itself (cracks, a photocopier, paper, glass). No music: the song goes on top in Instagram.

    python reels/feroza/audio.py          needs work/feroza/voice/l1..l5.wav, writes work/feroza/voice/final.wav
"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, fftconvolve, resample_poly
sys.path.insert(0, str(Path(__file__).parent))
import base as B
from scenes1 import WORDS
SR = 48000
DUR = round(B.T['dur'] * B.FPS) / B.FPS
N = int(DUR * SR)
g = np.random.default_rng(7)
T, HALF, V = B.T, B.HALF, Path(B.D) / 'voice'
db = lambda d: 10 ** (d / 20)
tm = lambda d: np.arange(int(d * SR)) / SR
noise = lambda d: g.normal(0, 1, int(d * SR))
sin = lambda f, u: np.sin(2 * np.pi * f * u)


def filt(x, lo=None, hi=None, o=2):
    s = butter(o, [lo, hi], 'band', fs=SR, output='sos') if lo and hi else butter(o, lo or hi, 'high' if lo else 'low', fs=SR, output='sos')
    return sosfiltfilt(s, x)


def env(n, a, r):
    e = np.ones(n); a, r = min(n, max(1, int(a * SR))), min(n, max(1, int(r * SR)))
    e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[n - r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return e


def slow(n, f, seed):
    q = np.random.default_rng(seed); k = int(n / SR * f) + 4
    return np.interp(np.arange(n) / SR * f, np.arange(k), q.uniform(0, 1, k))


D, X = np.zeros((2, N)), np.zeros((2, N))


def put(b, x, t):
    i = int(t * SR); j = max(0, -i); i = max(i, 0); n = min(len(x) - j, N - i)
    if n > 0:
        b[i:i + n] += x[j:j + n]


def fx(x, t, d, pan=0.0, send=0.0):
    x = x / (np.abs(x).max() + 1e-9) * db(d)
    for i, q in enumerate((np.cos((pan + 1) * np.pi / 4) * 1.41, np.sin((pan + 1) * np.pi / 4) * 1.41)):
        put(D[i], x * q, t)
        if send:
            put(X[i], x * q * send, t)


def hall(rt, lo, hi, pre, dur):
    n = int(dur * SR); r = g.normal(0, 1, (2, n)) * np.exp(-np.arange(n) / SR * 6.9 / rt)
    r[:, :int(pre * SR)] = 0; r = np.stack([filt(c, lo, hi) for c in r])
    return r / np.sqrt((r ** 2).sum(1).mean())


# ---------------------------------------------------------------- things that make a noise
def knock(f, dec, u):
    return np.sin(2 * np.pi * np.cumsum(f + f * 1.6 * np.exp(-u / .018)) / SR) * np.exp(-u / dec)


def crack(t, d, size=1.0, pan=0.0, seed=0, send=.25):
    """Stone giving way: one hard snap, small ones running after it, and the knock of the setting."""
    q = np.random.default_rng(100 + seed); u = tm(.42 * size + .1); x = np.zeros(len(u))
    s = tm(.03); put_(x, filt(q.normal(0, 1, len(s)), 1200, 11000) * np.exp(-s / .0022), 0, 1.0)
    for a in np.sort(q.exponential(.055 * size, int(16 * size))):
        s = tm(.02); c = q.uniform(1600, 7500)
        put_(x, filt(q.normal(0, 1, len(s)), c * .6, min(c * 1.7, 20000), 1) * np.exp(-s / q.uniform(.0008, .0035)), a, q.uniform(.12, .6))
    x += knock(118 / size ** .5, .035 * size, u) * .75
    x += sum(sin(h * q.uniform(.97, 1.03), u) * np.exp(-u * dd) * a for h, dd, a in ((2350, 34, .10), (3920, 46, .08), (6100, 60, .05)))
    fx(x, t, d, pan, send)


def put_(b, x, t, a):
    i = int(t * SR); n = min(len(x), len(b) - i)
    if n > 0:
        b[i:i + n] += x[:n] * a


def shatter(t, d):
    u = tm(3.0); x = np.zeros(len(u)); q = np.random.default_rng(5)
    s = tm(.25); put_(x, filt(q.normal(0, 1, len(s)), 900, 12000) * np.exp(-s / .035), 0, 1.0)
    for a in q.exponential(.42, 150):
        s = tm(.30); f = q.uniform(2100, 9200)
        put_(x, (sin(f, s) + .6 * sin(f * 1.47, s) + .3 * sin(f * 2.09, s)) * np.exp(-s * q.uniform(18, 80)), a, q.uniform(.03, .28) * np.exp(-a * .9))
    fx(x, t, d, 0, .55)
    fx(knock(44, .42, tm(1.8)) + .5 * filt(noise(1.8), 40, 300) * np.exp(-tm(1.8) / .16), t, d + 1.5, 0, .2)


def ping(t, d, f=1760, pan=0.0, dec=.32):
    u = tm(dec * 5); fx((sin(f, u) + .45 * sin(f * 2.76, u) * np.exp(-u * 7) + .22 * sin(f * 5.40, u) * np.exp(-u * 16)) * np.exp(-u / dec) * np.minimum(1, u / .002), t, d, pan, .7)


def paper(t, dur, d, p0, p1):
    n = int(dur * SR); u = np.linspace(0, 1, n); fl = np.abs(np.sin(2 * np.pi * np.cumsum(np.interp(u, [0, .35, .6, 1], [19, 9, 12, 34])) / SR)) ** 1.6
    fx(filt(noise(dur)[:n], 700, 7500, 1) * (.18 + fl) * np.interp(u, [0, .12, .45, .62, 1], [.2, 1, .28, .35, 1]) * env(n, .02, .02), t, d, p0 + (p1 - p0) * u, .15)


def air(t, dur, d, f0, f1, p0=0.0, p1=0.0, peak=.55, send=.3):
    n = int(dur * SR); u = np.linspace(0, 1, n); o = np.zeros(n + 4096); w = np.hanning(2048)
    for i in range(0, n, 1024):
        c = f0 * (f1 / f0) ** (i / n); o[i:i + 2048] += filt(g.normal(0, 1, 2648), max(c * .55, 25), min(c * 1.6, 20000), 1)[300:2348] * w
    fx(o[:n] * np.where(u < peak, (u / peak) ** 1.7, ((1 - u) / (1 - peak)) ** 1.6), t, d, p0 + (p1 - p0) * u, send)


def boom(t, d, f=42, dec=.45, pan=0.0):
    u = tm(dec * 5); fx(knock(f, dec, u) + .22 * filt(noise(dec * 5)[:len(u)], 60, 900) * np.exp(-u / .05), t, d, pan, .12)


def slap(t, d, pan=0.0):
    """A photograph landing on the pile."""
    u = tm(.3); fx(filt(noise(.3), 260, 5200, 1) * np.exp(-u / .011) + .9 * knock(92, .05, u) + .25 * filt(noise(.3), 1500, 9000, 1) * np.exp(-u / .045), t, d, pan, .12)


def metal(t, d, dur=.26, pan=0.0, seed=1, rate=120):
    """Links running over each other."""
    q = np.random.default_rng(seed); x = np.zeros(int((dur + .4) * SR)); s = tm(.16)
    for a in q.uniform(0, dur, int(rate * dur)):
        h = q.choice([1510, 2240, 3130, 4380, 5650]) * q.uniform(.96, 1.04)
        put_(x, (sin(h, s) + .6 * sin(h * 1.83, s) + .35 * sin(h * 2.71, s)) * np.exp(-s * q.uniform(35, 120)), a, q.uniform(.1, 1) * np.sin(np.pi * a / dur) ** .7)
    fx(x, t, d, pan, .25)


def tick(t, d, pan=0.0, f=2600):
    u = tm(.05); fx(filt(noise(.05), 1200, 8000) * np.exp(-u / .003) + .4 * sin(f, u) * np.exp(-u / .006), t, d, pan, .15)


# ---------------------------------------------------------------- the voice
VOX = np.zeros(N)
bell = lambda x, f, gain, q=1.0: x + (db(gain) - 1) * filt(x, f / 2 ** (.5 / q), f * 2 ** (.5 / q), 1)
for name, a, b, at in B.VO:
    x, sr = sf.read(V / f'{name}.wav'); assert sr == SR
    x = x[int(a * SR):int(min(b, len(x) / SR) * SR)].copy(); x *= env(len(x), .012, .05)
    x = np.pad(x, SR // 10); x = filt(x, 70); x = bell(x, 260, -2.0); x = bell(x, 3400, 2.5, .7); x = x + .18 * filt(x, 7000, 13000, 1)
    lv = np.sqrt(filt(x ** 2, hi=9).clip(1e-12)); on = lv > np.percentile(lv, 97) * db(-16)
    x *= db(-13.2 + dict(l5=1.2).get(name, 0)) / np.sqrt(np.mean(x[on] ** 2))
    lv = np.sqrt(filt(x ** 2, hi=14).clip(1e-12)); x = x * np.minimum(1, (db(-13) / np.maximum(lv, 1e-6))) ** .38       # hold the loud syllables
    put(VOX, x, at - .1)
ROOM, FAR = hall(.28, 260, 6000, .008, .4), hall(1.9, 220, 5200, .03, 2.4)
voice = np.stack([VOX, VOX]) + .06 * np.stack([fftconvolve(VOX, c)[:N] for c in ROOM])
last = VOX * (np.arange(N) / SR > 15.0)
voice = voice + .10 * np.stack([fftconvolve(last, c)[:N] for c in FAR])
e = np.sqrt(filt(VOX ** 2, hi=6).clip(0)); duck = 1 - .50 * np.clip(e / np.percentile(e[e > .01], 80), 0, 1)

# ---------------------------------------------------------------- six stones, one crack each
for k in range(6):
    crack((k * 5 + 1) / 30, -7.5 + .5 * k, 1.0 + .05 * k, (-1) ** k * .25, k); boom((k * 5 + 1) / 30, -12, 62 - 3 * k, .09)
# the seventh: out of the stone, away, and onto his wrist
air(.96, 1.5, -15, 5200, 240, -.2, .5, .22); boom(1.0, -9, 38, .5); ping(2.38, -20, 1318, .5, .7); ping(2.40, -24, 1976, .5, .8); air(2.25, 1.5, -27, 700, 2600, .5, 0, .5)
metal(2.30, -24, .22, .5, 3, 70)
# the photocopier
for a, b, p in ((3.72, 4.42, -1), (4.93, 5.62, 1)):
    n = int((b - a) * SR); u = np.arange(n) / SR; v = u / (b - a); f = 540 + 330 * np.sin(np.pi * v) ** .6
    x = .5 * np.sin(2 * np.pi * np.cumsum(f) / SR) + .3 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR) + .55 * sin(100, u) + .4 * sin(200, u) + .9 * filt(noise(b - a)[:n], 900, 6500, 1) * .5
    fx(x * env(n, .10, .16), a, -20, -.8 + 1.6 * v, .2); tick(a, -19, -.7, 900); tick(b - .05, -20, .7, 800); boom(b - .05, -21, 90, .05, .7)
for k in range(4):
    tick(3.75 + .56 + .13 * k, -20 - 2 * k, .2 * k - .3, 1700 + 200 * k); boom(3.75 + .56 + .13 * k, -21 - k, 120, .04)
ping(5.79, -19, 1568, .4, .5); air(5.98, .42, -28, 1800, 4200, .4, -.4, .6); ping(6.30, -17, 2093, -.4, .7)
# what is thrown at him, and the stone taking it
for k, (_, t0, t1, *_r) in enumerate(WORDS):
    p = (-1) ** (k + 1) * .7
    paper(t0, t1 - t0, -20, p, 0); air(t1 - .24, .26, -20, 700, 3200, p * .4, 0, .92)
    boom(t1, -8.5, 52 + 3 * k, .16); crack(t1 + .01, -14 + k * .7, .8, 0, 20 + k); ping(t1 + .005, -17, (1318, 1480, 1568, 1760, 1976)[k], 0, .45)
air(10.18, .78, -13, 260, 5200, 0, 0, .94)
# the veins: ice under load
q = np.random.default_rng(11); n = int(2.85 * SR); u = np.arange(n) / SR
fx((filt(noise(2.85)[:n], 28, 90) * (.6 + .5 * slow(n, 7, 3)) + .25 * filt(noise(2.85)[:n], 90, 300) * slow(n, 11, 4) ** 2) * (u / 2.85) ** 1.2 * env(n, .1, .02), 10.9, -15)
boom(10.92, -11, 40, .5)
for a in 10.95 + 2.8 * np.sqrt(q.uniform(0, 1, 70)):
    s = tm(.03); c = q.uniform(1400, 7000); fx(filt(q.normal(0, 1, len(s)), c * .6, c * 1.6, 1) * np.exp(-s / q.uniform(.001, .005)), a, q.uniform(-36, -20) + 5 * (a - 10.95) / 2.8, q.uniform(-.7, .7), .3)
for a, d in ((11.42, -17), (12.02, -19), (12.50, -18), (13.14, -11), (13.40, -13), (13.58, -12), (13.68, -11)):
    crack(a, d, .9, q.uniform(-.4, .4), int(a * 10))
# it lets go
shatter(T['burst'], -5.0)
s = tm(1.15); fx(filt(noise(1.15), 90, 7000, 1) * (s / 1.15) ** 3.2 + .35 * np.sin(2 * np.pi * np.cumsum(70 + 420 * (s / 1.15) ** 2.4) / SR) * (s / 1.15) ** 2, T['drop'] - 1.15, -13.5, 0, .1)   # the pull before the drop
# ---------------------------------------------------------------- colour. from here the song carries it; these only sit on its beat
boom(T['drop'], -4.5, 40, .55); slap(T['drop'], -11); air(T['drop'], .9, -17, 6000, 300, 0, 0, .05); ping(T['drop'] + .01, -21, 1046, 0, .8)
boom(T['drop'] + HALF, -10, 50, .2); slap(T['drop'] + HALF, -14)
for k in range(5):
    t = T['drop'] + (2 + k) * HALF; slap(t, -11.5, (-1) ** k * .3); boom(t, -13, 58, .12); ping(t + .01, -23, (1318, 1480, 1568, 1760, 1976)[k], -.1, .35)
boom(T['drop'] + 5 * HALF, -10, 44, .25); air(T['strip'] - .30, .34, -17, 400, 4200, 0, 0, .9)
for k in range(4):
    t = T['strip'] + 2 * k * HALF; metal(t - .07, -18, .24, 0, 30 + k); boom(t + .10, -13, 55, .12); air(t - .12, .34, -22, 900, 2600, -.3, .3, .5)
for k in range(5):
    t = T['shades'] + 2 * k * HALF; air(t - .30, .52, -17 if k else -20, 350, 4800, (-1) ** k * .4, (-1) ** k * -.4, .60); boom(t, -12.5, 48, .16)
# the people below
n = int(3.3 * SR); roar = sum(filt(noise(3.3)[:n], c * .8, c * 1.25, 1) * (.35 + slow(n, r, i)) * a for i, (c, r, a) in enumerate(((430, 4, 1.0), (720, 5, .9), (1150, 6, .7), (1750, 5, .45), (2700, 7, .28), (560, 9, .6))))
fx(roar * np.interp(np.arange(n) / SR, [0, .25, .5, 2.6, 3.3], [.2, .8, 1, .8, 0]), T['crowd'] - .15, -21, 0, .5)
boom(T['crowd'] + HALF, -10, 46, .22); slap(T['crowd'] + HALF, -16)
air(T['crowd'] + 2 * HALF - .10, .40, -18, 500, 2200, -.6, .6, .5); air(T['crowd'] + 4 * HALF - .10, .32, -18, 700, 2600, .6, -.4, .45); air(T['crowd'] + 5 * HALF - .10, .40, -19, 500, 2200, -.6, .6, .5)
for a, d in ((0, -14), (.062, -17)):                                             # the shutter of his own phone
    tick(T['crowd'] + 6 * HALF + a, d, 0, 3300); tick(T['crowd'] + 6 * HALF + a + .012, d - 3, .1, 1500)
# man balwan, laage chattan
for a, d in ((0, -7), (HALF, -11), (4.2 * HALF, -10), (5.2 * HALF, -11)):
    boom(T['ring'] + a, d, 46, .28); slap(T['ring'] + a, d - 5)
for k in range(8):
    metal(T['ring'] + .1 + .38 * k, -30, .30, .6 * np.sin(k), 50 + k, 50)
# a new stone
boom(T['end'], -7, 36, .7); ping(T['end'] + .01, -19, 1046, 0, 1.2); ping(T['end'] + .03, -22, 1568, 0, 1.2)
for a, f in ((.32, 1318), (.94, 1568), (1.56, 2093)):
    ping(T['end'] + a, -23, f, 0, .6); tick(T['end'] + a, -25)
air(DUR - .62, .62, -24, 300, 3400, 0, 0, .96)                                    # and round again

# ---------------------------------------------------------------- mix, then a limiter that looks 4 ms ahead on the true peaks
wet = np.stack([fftconvolve(X[i], FAR[i])[:N] for i in range(2)])
bed = np.stack([filt(g.normal(0, 1, N), 140, 2400, 1) for _ in range(2)]); bed *= db(-62) / np.sqrt((bed ** 2).mean())
mix = db(float(sys.argv[1]) if len(sys.argv) > 1 else 0) * (voice + (D + .30 * wet) * duck + bed)
mix = np.stack([filt(c, 24) for c in mix])
up = resample_poly(mix, 4, 1, axis=1); lim = db(-1.3); e = np.abs(up).max(0); w = int(.004 * SR * 4)
m = np.maximum.reduceat(e, np.arange(0, len(e), w)); G = np.minimum(1, lim / np.maximum(m, 1e-9)); G = np.minimum.reduce([G, np.r_[G[1:], 1], np.r_[1, G[:-1]]])
for i in range(1, len(G)):
    G[i] = min(G[i], G[i - 1] + .06)
G = np.minimum(G, np.r_[G[1:], 1])
mix = resample_poly(up * np.interp(np.arange(len(e)), np.arange(len(G)) * w + w / 2, G), 1, 4, axis=1)
mix[:, -int(.004 * SR):] *= np.linspace(1, 0, int(.004 * SR))
sf.write(V / 'final.wav', mix.T.astype(np.float32), SR, subtype='PCM_24'); sf.write(V / 'vox.wav', voice.T.astype(np.float32), SR, subtype='PCM_24')
print('seconds', round(mix.shape[1] / SR, 3), 'limiter most', round(20 * np.log10(G.min()), 1), 'dB')
