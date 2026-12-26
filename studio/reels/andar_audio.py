"""ANDAR KYA HAI?, sound: Ranbir's own voice (lifted out of a phone recording), a pearl, a dark room. No narrator, no music: the song goes in at 8 s in Instagram.

    python studio/reels/andar_audio.py work/andar        needs voice/ranbir.wav, writes voice/final.wav
"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, fftconvolve, resample_poly
sys.path.insert(0, str(Path(__file__).parent / "andar")); import cues as C
V = Path(sys.argv[1]).resolve() / "voice"; SR = 48000; N = int(C.DUR * SR); g = np.random.default_rng(5); T = np.arange(N) / SR; W, K, S = C.W, C.CUT, C.SONG
db = lambda d: 10 ** (d / 20); tm = lambda d: np.arange(int(d * SR)) / SR; noise = lambda d: g.normal(0, 1, int(d * SR))
def filt(x, lo=None, hi=None, o=2): s = butter(o, [lo, hi], "band", fs=SR, output="sos") if lo and hi else butter(o, lo or hi, "high" if lo else "low", fs=SR, output="sos"); return sosfiltfilt(s, x)
def env(n, a, r): e = np.ones(n); a, r = int(a * SR), int(r * SR); e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[n - r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2; return e
def put(b, x, t): i = int(t * SR); j = max(0, -i); i = max(i, 0); n = min(len(x) - j, N - i); b[i:i + n] += x[j:j + n]
def bell(x, f, gain, q=1.0): return x + (db(gain) - 1) * filt(x, f / 2 ** (.5 / q), f * 2 ** (.5 / q), 1)
def hall(rt, lo, hi, pre, dur): n = int(dur * SR); r = g.normal(0, 1, (2, n)) * np.exp(-np.arange(n) / SR * 6.9 / rt); r[:, :int(pre * SR)] = 0; r = np.stack([filt(c, lo, hi) for c in r]); return r / np.sqrt((r ** 2).sum(1, keepdims=True))
ROOM, HALL = hall(.35, 250, 6500, .008, .5), hall(1.9, 220, 5200, .022, 2.2)
wet = lambda x, r: np.stack([fftconvolve(x, c)[:N] for c in r])
# ---------------------------------------------------------------- his voice
raw, sr = sf.read(V / "ranbir.wav"); raw = resample_poly(raw.mean(1), 160, 147); assert sr == 44100
dry, near, far = np.zeros(N), np.zeros(N), np.zeros(N)
for k, (a, b, at) in C.VOICE.items():
    x = raw[int(a * SR):int(b * SR)].copy() * 1.0; x *= env(len(x), .012, .05); x = np.pad(x, SR // 10); x = filt(x, 75); x = bell(x, 300, -2.0); x = bell(x, 3200, 4.0, .7); x = x + .35 * filt(x, 7000, 13000, 1)
    lv = np.sqrt(filt(x ** 2, hi=14).clip(1e-9)); x = x * np.minimum(1, (lv / db(-20)).clip(1e-6) ** -.35); on = np.abs(x) > db(-38); x *= db(-13.6 + dict(again=1.0, padi=-.6).get(k, 0)) / np.sqrt(np.mean(x[on] ** 2)); put(dry, x, at - .1); put(far if k in ("padi", "andar", "again") else near, x * (1.25 if k == "again" else 1.0), at - .1)
voice = np.stack([dry, dry]) + .11 * wet(near, ROOM) + .15 * wet(far, HALL)
# ---------------------------------------------------------------- everything else
D, X = np.zeros((2, N)), np.zeros((2, N))                                                                                    # dry effects, effects that ring in the hall
def fx(x, t, d, pan=0.0, send=.0):
    x = x / (np.abs(x).max() + 1e-9) * db(d); l, r = np.cos((pan + 1) * np.pi / 4) * 1.41, np.sin((pan + 1) * np.pi / 4) * 1.41
    for i, q in enumerate((l, r)): put(D[i], x * q, t); send and put(X[i], x * q * send, t)
def sweep(d, f0, f1, p=1.0): u = np.linspace(0, 1, int(d * SR)); return np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (u ** p)) / SR)
def band(d, f, k=.5):
    """Noise whose colour follows f (a function of 0..1), built from overlapping grains."""
    n = int(d * SR); o = np.zeros(n + 4096); w = np.hanning(2048)
    for i in range(0, n, 1024): c = f(i / n); o[i:i + 2048] += filt(g.normal(0, 1, 2048 + 600), c * (1 - k), min(c * (1 + k), 20000), 1)[300:2348] * w
    return o[:n]
def boom(t, d, f=44, dec=.5, dust=.25): u = tm(dec * 5); x = np.sin(2 * np.pi * np.cumsum(f + f * 1.4 * np.exp(-u / .035)) / SR) * np.exp(-u / dec) + .40 * np.sin(2 * np.pi * np.cumsum(f * 2.5 + f * 2 * np.exp(-u / .03)) / SR) * np.exp(-u / (dec * .45)) + dust * filt(noise(dec * 5), 150, 1400) * np.exp(-u / .06) * 2; fx(x * np.minimum(1, u / .002), t, d, send=.35)
def click(t, d, lo=1400, hi=6500, dec=.004, pan=0.0, send=.25): u = tm(.09); x = np.r_[np.zeros(SR // 200), filt(noise(.09), lo, hi) * np.exp(-u / dec)]; fx(x, t - .005, d, pan, send)
def relay(t, d): click(t, d); click(t + .028, d - 7, 900, 4200, .007)
def pearl(t, d, f=1.0, send=.8):
    u = tm(.5); x = sum(a * np.sin(2 * np.pi * f * h * u + p) * np.exp(-u / q) for h, a, q, p in ((2870, 1, .034, 0), (4630, .62, .020, 1), (6950, .40, .012, 2), (9300, .22, .008, 0), (980, .5, .010, 0), (410, .55, .016, 0))); fx(x * np.minimum(1, u / .0006), t, d, send=send)
def heart(t, d):
    for q, e in ((0, 0), (.17, -3)): u = tm(.35); fx(np.sin(2 * np.pi * np.cumsum(46 + 40 * np.exp(-u / .02)) / SR) * np.exp(-u / .055) + .30 * np.sin(2 * np.pi * 118 * u) * np.exp(-u / .03), t + q, d + e, send=.10)
def breath(t, dur, d, up=True): n = int(dur * SR); x = filt(noise(dur), 450, 2400)[:n] + .45 * filt(noise(dur), 2400, 6000)[:n]; fx(x * (env(n, dur * .55, dur * .35) if up else env(n, dur * .18, dur * .75)), t, d, send=.12)
# 0 to 8: the line
boom(0, -17, 46, .32); relay(.03, -27); boom(W["KISE"], -21, 58, .16); boom(W["CHAHIYE"], -24, 64, .13); click(K["sona"], -27)
u = tm(1.15); gold = sum(np.sin(2 * np.pi * f * u + g.uniform(0, 6)) * (.25 + .75 * np.clip(np.sin(2 * np.pi * r * u + g.uniform(0, 6)), 0, 1) ** 6) * a for f, r, a in zip(g.uniform(2300, 7600, 26), g.uniform(1.5, 6, 26), g.uniform(.3, 1, 26))); fx(gold * env(len(u), .34, .62), W["SONA"] - .16, -29, .25, .6)
fx(band(.70, lambda q: 260 + 900 * q) * np.linspace(0, 1, int(.70 * SR)) ** 2 * env(int(.70 * SR), .02, .16), K["sona"] + .28, -28, send=.3); boom(W["SONA"] + .02, -20, 52, .26)
click(K["aankh"], -25, 700, 3800, .008); boom(K["aankh"], -21, 40, .30); fx(filt(noise(1.2), 380, 1500) * (1 + .6 * np.sin(2 * np.pi * 1.7 * tm(1.2))) * env(int(1.2 * SR), .15, .30), K["aankh"], -37, -.2, .5); pearl(W["MOTI"] + .03, -27, .66)
for j in range(6): click(3.37 + j * .0425, -39 + 1.6 * j, 2400, 8000, .003, .1 * (-1) ** j)
L = C.LAND - C.FALL; e = np.linspace(0, 1, int(L * SR)) ** 2.2; fx((band(L, lambda q: 420 + 2300 * q ** 1.6, .45) * .9 + .22 * sweep(L, 1500, 520)) * e * env(len(e), .01, .012), C.FALL, -21, send=.25)
for a, d, f in ((C.LAND, -11, 1.0), (C.LAND + .27, -18, 1.03), (C.LAND + .41, -24, 1.05), (C.LAND + .48, -29, 1.06)): pearl(a, d, f)
boom(C.LAND, -23, 60, .10, 0); on, off = C.VOICE["padi"][2] - .07, K["dark"]; relay(on, -26); d = off + .08 - on; u = tm(d); fx(sum(np.sin(2 * np.pi * 100 * h * u) / h for h in (1, 2, 3, 5, 7)) * env(len(u), .01, .03), on, -41); relay(off, -25); click(off + .066, -30)
u = tm(2.75); fx((np.sin(2 * np.pi * 55 * u) + .5 * np.sin(2 * np.pi * 82.6 * u + .4) + .25 * np.sin(2 * np.pi * 165.3 * u) + .5 * filt(noise(2.75), 60, 260) * 3) * np.linspace(0, 1, len(u)) ** 1.6 * env(len(u), .3, .02), C.WALK - .2, -25); heart(5.78, -20); heart(7.28, -18)
q = C.DROP - K["dive"]; u = np.linspace(0, 1, int(q * SR)); fx((band(q, lambda z: 300 + 5200 * z ** 2, .6) + .30 * sweep(q, 90, 420, 1.5)) * u ** 2.4 * env(len(u), .01, .006), K["dive"], -15, send=.2)
# 8 to the end: the song is on top now, these only touch the cuts
boom(C.DROP, -8, 38, .62, .5); fx(filt(noise(.9), 900, 7000) * np.exp(-tm(.9) / .16), C.DROP, -24, send=.4)
for k, on in enumerate((0, 0, 1, 1, 0, 1, 1, 1)):
    if on: u = tm(1 / 30); fx(filt(np.sign(np.sin(2 * np.pi * 120 * u)) + .4 * noise(1 / 30), 900, 6000) * env(len(u), .001, .001), S["yana"] + k / 30, -33, .5)
relay(S["yana"], -27); relay(S["yana"] + 8 / 30, -26); boom(S["yana"] + 8 / 30, -24, 50, .20, 0)
q = K["farq"]; click(q, -28); fx(band(.62, lambda z: 2200 - 1300 * z, .5) * np.sin(np.linspace(0, np.pi, int(.62 * SR))) ** 1.5, q + .06, -32, .4, .2); boom(S["farq"], -21, 56, .20)
boom(K["burst"], -11, 42, .40, .5)
for j in range(16): t = K["burst"] + j * 7 / 30; click(t, -23 - 2 * (j % 2), 800, 5200, .009, .35 * (-1) ** j, .15); boom(t, -25, 84, .05, .2)
q = K["still"]; boom(q, -16, 34, .55, 0); breath(q + .55, 1.0, -34); breath(q + 1.85, 1.35, -33, False); heart(q + 1.55, -30)
q = K["end"]; pl = lambda t, d, f, p: (lambda u: fx(np.sin(2 * np.pi * np.cumsum(f * (1 + .55 * (1 - np.exp(-u / .018)))) / SR) * np.exp(-u / .022) * np.minimum(1, u / .0015), t, d, p, .9))(tm(.12)); pl(q + .55, -33, 1080, -.4); pl(q + 1.65, -36, 860, .3)
fold, rest = q + 2.05, q + 3.45; L = rest - fold; u = np.linspace(0, 1, int(L * SR)); fx(band(L, lambda z: 1900 * (1 - z) ** 1.5 + 240, .5) * np.sin(np.pi * u ** .8) ** 1.4, fold, -30, send=.4); pearl(rest - .02, -19, .72); pearl(rest + .14, -29, .75)
r0 = C.VOICE["again"][2] + .82; L = .72; u = tm(L); fx(filt(noise(L), 160, 720) * (.65 + .35 * np.sin(2 * np.pi * 9 * u)) * env(len(u), .15, .25), r0, -34, -.2, .25); pearl(r0 + .70, -25, .92)
bed = np.stack([filt(g.normal(0, 1, N), 180, 3200, 1) for _ in range(2)]); bed *= db(-55) / np.sqrt((bed ** 2).mean()); low = filt(g.normal(0, 1, N), 32, 110); low *= db(-36) / np.sqrt((low ** 2).mean()); low *= np.interp(T, [0, .6, 7.9, 8.3, K["still"], K["end"], C.DUR], [.6, 1, 1.2, .5, .8, .5, .4])
mix = voice + D + .75 * np.stack([wet(X[i], HALL[i:i + 1])[0] for i in range(2)]) + bed + low; mix *= np.minimum(1, np.minimum(T / .004, (C.DUR - T) / .10))
# ---------------------------------------------------------------- limiter, looking ahead 4 ms, on the true peaks
up = resample_poly(mix, 4, 1, axis=1); pk = np.abs(up).max(); lim = db(-1.4); e = np.abs(up).max(0); w = int(.004 * SR * 4); m = np.maximum.reduceat(e, np.arange(0, len(e), w)); G = np.minimum(1, lim / np.maximum(m, 1e-9)); G = np.minimum(np.minimum(G, np.r_[G[1:], 1]), np.r_[1, G[:-1]])
for i in range(1, len(G)): G[i] = min(G[i], G[i - 1] + .06)                                                                  # let go slowly
G = np.minimum(G, np.r_[G[1:], 1]); mix = resample_poly(up * np.interp(np.arange(len(e)), np.arange(len(G)) * w + w / 2, G), 1, 4, axis=1)
sf.write(V / "final.wav", mix.T.astype(np.float32), SR, subtype="PCM_24"); print("peak before limiter %.1f dB, after %.1f dB" % (20 * np.log10(pk), 20 * np.log10(np.abs(resample_poly(mix, 4, 1, axis=1)).max())))
