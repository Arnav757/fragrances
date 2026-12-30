"""TU KISI RAIL SI, sound: Vicky's own voice lifted out of the owner's phone recordings, and a river at night with a train going over it. No narrator, no music: the song goes on top in Instagram from the first second, so from 18 s on the file only whispers.

    python studio/reels/rail_audio.py work/masaan        needs voice/v1_speech.wav and voice/v2_speech.wav, writes voice/final.wav
"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, fftconvolve, resample_poly
sys.path.insert(0, str(Path(__file__).parent / "rail")); import beats as B
V = Path(sys.argv[1]).resolve() / "voice"; SR = 48000; N = int(B.DUR * SR); g = np.random.default_rng(41); K = B.CUT
db = lambda d: 10 ** (d / 20); tm = lambda d: np.arange(int(d * SR)) / SR; noise = lambda d: g.normal(0, 1, int(d * SR)).astype(np.float32)
def filt(x, lo=None, hi=None, o=2): s = butter(o, [lo, hi], "band", fs=SR, output="sos") if lo and hi else butter(o, lo or hi, "high" if lo else "low", fs=SR, output="sos"); return sosfiltfilt(s, x)
def env(n, a, r): e = np.ones(n); a, r = max(1, int(a * SR)), max(1, int(r * SR)); e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; e[n - r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2; return e
def slow(n, f, seed): q = np.random.default_rng(seed); k = int(n / SR * f) + 4; return np.interp(np.arange(n) / SR * f, np.arange(k), q.uniform(0, 1, k))
D, X = np.zeros((2, N)), np.zeros((2, N))
def put(b, x, t): i = int(t * SR); j = max(0, -i); i = max(i, 0); n = min(len(x) - j, N - i); n > 0 and b[i:i + n].__iadd__(x[j:j + n])
def fx(x, t, d, pan=0.0, send=0.0):
    x = x / (np.abs(x).max() + 1e-9) * db(d); l, r = np.cos((pan + 1) * np.pi / 4) * 1.41, np.sin((pan + 1) * np.pi / 4) * 1.41
    for i, q in enumerate((l, r)): put(D[i], x * q, t); send and put(X[i], x * q * send, t)
def hall(rt, lo, hi, pre, dur): n = int(dur * SR); r = g.normal(0, 1, (2, n)) * np.exp(-np.arange(n) / SR * 6.9 / rt); r[:, :int(pre * SR)] = 0; r = np.stack([filt(c, lo, hi) for c in r]); return r / np.sqrt((r ** 2).sum(1, keepdims=True))
OPEN = hall(2.2, 160, 3600, .045, 2.6)                                                                                  # the far bank answering
# ---------------------------------------------------------------- the train
def rumble(d, seed): n = int(d * SR); q = np.random.default_rng(seed).normal(0, 1, n); return filt(q, 28, 105) * 1.7 * (.7 + .6 * slow(n, 6, seed)) + filt(q, 105, 340) * .55 * (.6 + .8 * slow(n, 9, seed + 1)) + filt(q, 1500, 5200) * .040 * (.5 + slow(n, 4, seed + 2))
def clack(hard=1.0, f=1.0):
    """One wheel over one rail joint: a knock, the rail ringing, the deck answering."""
    t = tm(.34); x = np.sin(2 * np.pi * 74 * f * t) * np.exp(-t * 26) * 1.0 + filt(noise(.34), 380, 2400) * np.exp(-t * 95) * .85 * hard + sum(a * np.sin(2 * np.pi * h * f * t + p) * np.exp(-t * dd) for h, a, dd, p in ((612, .16, 30, .3), (1130, .10, 38, 1.1), (1874, .06, 46, 2.0))); return x * env(len(t), .001, .05)
def horn(d, f=(311.1, 370.0, 466.2), far=.5, bend=.02):
    t = tm(d); x = np.zeros(len(t)); b = 1 - bend * np.clip((t - d + .5) / .5, 0, 1) - bend * np.exp(-t * 14)
    for k, h in enumerate(f): ph = 2 * np.pi * np.cumsum(h * b * (1 + .0012 * np.sin(2 * np.pi * 5.1 * t + k))) / SR; x += sum(np.sin(m * ph + m) / m ** (1.05 + far) for m in range(1, 11)) * (1, .8, .55)[k]
    return filt(x, 180, 2600 - 1500 * far) * env(len(t), .07, .35)
# ---------------------------------------------------------------- the place
def crickets(d, f=4150, rate=2.7, seed=0):
    t = tm(d); q = np.random.default_rng(seed); x = np.zeros(len(t))
    for s in np.arange(0, d, 1 / rate): s += q.normal(0, .02); u = t - s; m = (u > 0) & (u < .16); x[m] += np.sin(2 * np.pi * f * (1 + .004 * q.normal()) * u[m]) * np.sin(np.pi * u[m] / .16) ** 2 * np.clip(np.sin(2 * np.pi * 28 * u[m]), 0, 1) * q.uniform(.6, 1)
    return x
def water(d, seed=3):
    n = int(d * SR); q = np.random.default_rng(seed).normal(0, 1, n); x = filt(q, 260, 1500) * (.25 + slow(n, 1.3, seed) ** 2) * .5
    for s in np.random.default_rng(seed + 9).uniform(0, d, int(d * 1.5)): f0 = g.uniform(380, 900); u = tm(.09); put(x, np.sin(2 * np.pi * (f0 * u + 900 * u ** 2)) * np.exp(-u * 42) * g.uniform(.1, .5), s)
    return x
def fire(d, seed=5):
    n = int(d * SR); q = np.random.default_rng(seed); x = filt(q.normal(0, 1, n), 90, 420) * .10 * (.4 + slow(n, 5, seed))
    for s in q.uniform(0, d, int(d * 11)): u = tm(.03); put(x, filt(q.normal(0, 1, len(u)), 900, 7000) * np.exp(-u * q.uniform(160, 520)) * q.uniform(.1, 1) ** 2.2, s)
    return x
# ---------------------------------------------------------------- his voice
VOX, FAR = np.zeros(N), np.zeros(N); LOUD = dict(shayari=-.5, rail=0.0, pul=.8, bhaag=0.0, dukh=.6); bell = lambda x, f, gain, q=1.0: x + (db(gain) - 1) * filt(x, f / 2 ** (.5 / q), f * 2 ** (.5 / q), 1)
raw = {}
for n in (1, 2): x, sr = sf.read(V / f"v{n}_speech.wav"); x = x.mean(1) if x.ndim > 1 else x; raw[n] = resample_poly(x, 160, 147) if sr == 44100 else x
for k, (n, a, b, at) in B.VOICE.items():
    x = raw[n][int(a * SR):int(b * SR)].copy(); x *= env(len(x), .015, .09); x = np.pad(x, SR // 10); x = filt(x, 75); x = bell(x, 280, -2.0); x = bell(x, 3200, 3.0, .7); x = x + .22 * filt(x, 6500, 12000, 1); lv = np.sqrt(filt(x ** 2, hi=12).clip(1e-9)); top = np.percentile(lv, 97); x = x * np.minimum(1, (lv / (top * db(-9))).clip(1e-6) ** -.30); lv = np.sqrt(filt(x ** 2, hi=20).clip(1e-9)); gate = np.clip(lv / (np.percentile(lv, 97) * db(-26)), 0, 1) ** 1.2; x = x * filt(gate, hi=30).clip(0, 1)
    on = lv > np.percentile(lv, 97) * db(-15); x *= db(-13.6 + LOUD[k]) / np.sqrt(np.mean(x[on] ** 2)); put(VOX, x, at - .1); put(FAR, x * dict(shayari=.35, rail=1.0, pul=1.0, bhaag=.3, dukh=.7)[k], at - .1)
wet = lambda x, r: np.stack([fftconvolve(x, c)[:N] for c in r]); NEAR = hall(.22, 300, 5200, .006, .35); voice = np.stack([VOX, VOX]) + .055 * wet(VOX, NEAR) + .085 * wet(filt(FAR, 220, 3600), OPEN)
e = np.sqrt(filt(VOX ** 2, hi=6).clip(0)); duck = 1 - .62 * np.clip(e / (np.percentile(e[e > .01], 80)), 0, 1)                         # everything else steps back while he speaks
# ---------------------------------------------------------------- the night, one bed under the whole reel
T = np.arange(N) / SR; lev = lambda *k: np.interp(T, [a for a, _ in k], [db(b) if b > -90 else 0 for _, b in k])
def layer(x, d, gain, pan=0.0, send=0.0):
    x = x[:N] if len(x) >= N else np.pad(x, (0, N - len(x))); x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * db(d) * gain; l, r = np.cos((pan + 1) * np.pi / 4) * 1.41, np.sin((pan + 1) * np.pi / 4) * 1.41; D[0] += x * l; D[1] += x * r
    if send: X[0] += x * l * send; X[1] += x * r * send
ins = lev((0, 0), (6.2, 0), (6.3, -14), (7.1, -14), (7.2, 0), (10.25, 0), (10.35, -20), (13.85, -20), (13.92, 1), (18.1, 1), (18.2, -18), (20, -16), (33.4, -14), (34.2, 0), (45, 0)); song = lev((0, 0), (18.1, 0), (18.3, -8), (33.6, -10), (34.4, -4), (45, -2))
layer(crickets(B.DUR, 4150, 2.7, 1) + .7 * crickets(B.DUR, 4720, 2.2, 2) * .8, -47, ins * song, .35, .3); layer(water(B.DUR), -41, ins * song, -.2, .1); layer(fire(B.DUR), -39.5, lev((0, 0), (3.55, 0), (3.65, -7), (6.2, -7), (6.3, -60), (7.1, -60), (7.2, -7), (10.2, -7), (10.3, -60), (13.85, -60), (13.95, 3), (18.0, 3), (18.15, -60), (33.6, -60), (34.4, -3), (43.4, -3), (44.4, -60)), .1, .1)
# ---------------------------------------------------------------- the train
def run(t0, t1, d, f=1.0, near=1.0, v0=1.0, v1=1.0, seed=1, pan=None, fin=.4, fout=.4, period=.86, soft=False):
    """A train from t0 to t1: its rumble, and pairs of wheels over the rail joints."""
    L = t1 - t0; n = int(L * SR); r = rumble(L, seed)[:n] * env(n, fin, fout); p0, p1 = pan or (0, 0); pp = np.linspace(p0, p1, n); fx(r, t0, d, pp, .15); t = .05
    while t < L - .2:
        q = t / L; g0 = np.interp(t, [0, fin, L - fout, L], [.15, 1, 1, .15]); w = lerp(v0, v1, q)
        for off, a in ((0, 1.0), (.125, .82), (.40, .55), (.525, .48)):
            x = clack(near, f * (1 + g.normal(0, .02))); x = filt(x, hi=700) if soft else x; fx(x, t0 + t + off * period / w, d + 3.5 + 20 * np.log10(max(.05, a * g0)), p0 + (p1 - p0) * q, .30)
        t += period / w
lerp = lambda a, b, u: a + (b - a) * u
def boom(t, d, f=42, dec=.45, dust=.3, pan=0.0): u = tm(dec * 5); fx((np.sin(2 * np.pi * np.cumsum(f + f * 1.4 * np.exp(-u / .035)) / SR) * np.exp(-u / dec) + .6 * np.sin(2 * np.pi * np.cumsum(f * 2.5 + f * 2 * np.exp(-u / .03)) / SR) * np.exp(-u / (dec * .45)) + dust * filt(noise(dec * 5), 140, 1600) * np.exp(-u / .07) * 3) * np.minimum(1, u / .002), t, d, pan, .3)
def air(t, dur, d, f0, f1, p0=0.0, p1=0.0, peak=.55):
    n = int(dur * SR); u = np.linspace(0, 1, n); o = np.zeros(n + 4096); w = np.hanning(2048)
    for i in range(0, n, 1024): c = f0 * (f1 / f0) ** (i / n); o[i:i + 2048] += filt(g.normal(0, 1, 2648), max(c * .55, 25), min(c * 1.6, 20000), 1)[300:2348] * w
    fx(o[:n] * np.where(u < peak, (u / peak) ** 1.7, ((1 - u) / (1 - peak)) ** 1.6), t, d, p0 + (p1 - p0) * u, .3)
def tick(t, d, pan=0.0, f=2300): u = tm(.045); fx(filt(noise(.045), 900, 7000) * np.exp(-u / .0035) + .5 * np.sin(2 * np.pi * f * u) * np.exp(-u / .006) + .8 * np.sin(2 * np.pi * 190 * u) * np.exp(-u / .010), t, d, pan, .12)
def typing(t0, s, cps, d): [tick(t0 + k / cps + g.uniform(0, .008), d + g.uniform(-3, 2) - (8 if c == " " else 0), g.uniform(-.25, .25), g.uniform(1900, 2900)) for k, c in enumerate(s) if k % (2 if cps > 25 else 1) == 0]
def rattle(t0, dur, d, rate=60, seed=4):
    q = np.random.default_rng(seed); n = int(dur * SR); x = np.zeros(n + SR); u = tm(.12)
    for s in q.uniform(0, dur, int(rate * dur)): h = q.choice([740, 1180, 1630, 2210, 2950]) * q.uniform(.97, 1.03); put(x, (np.sin(2 * np.pi * h * u) + .5 * np.sin(2 * np.pi * h * 2.76 * u)) * np.exp(-u * q.uniform(40, 110)) * q.uniform(.1, 1) ** 1.6, s)
    e = np.sin(np.pi * np.clip(np.arange(len(x)) / n, 0, 1)) ** .6; fx(x * e, t0, d, 0, .35)
def groan(t0, dur, d, f=62, seed=2): n = int(dur * SR); w = 1 + .05 * (slow(n, 3, seed) - .5) + .02 * np.sin(2 * np.pi * 2.1 * np.arange(n) / SR); ph = 2 * np.pi * np.cumsum(f * w) / SR; fx((np.sin(ph) + .6 * np.sin(2.01 * ph) + .45 * np.sin(3.4 * ph + 1) + .3 * np.sin(5.2 * ph)) * (.4 + .6 * slow(n, 7, seed + 3)) * env(n, .15, .35), t0, d, 0, .25)
run(-1.2, 3.75, -21, .92, .5, 1.0, 1.0, 1, (-.2, -.6), .2, 1.1); fx(horn(1.5, far=.95), -.15, -29, .5, 1.2)                                       # already passing when the reel begins
typing(.03, "this train wasn't in the script.", 30, -31)
air(3.55, 1.0, -30, 160, 700, .8, .4, .75); fx(horn(1.05, far=.45), 3.52, -25, .75, .9); run(3.95, 6.32, -13.5, 1.0, 1.0, 1.0, 1.05, 2, (.6, -.2), .35, .05); boom(4.14, -20, 44, .30, .3, .4)
air(6.18, 1.05, -25, 900, 260, .7, -.7, .45); fx(filt(rumble(.95, 8), hi=160) * env(int(.95 * SR), .05, .1), 6.24, -24)                                   # her window: the world goes quiet for a moment
boom(7.15, -10, 38, .50, .5); run(7.12, 10.36, -11.5, .95, 1.15, 1.15, 1.2, 3, (.2, -.2), .02, .08, .80); groan(8.50, 1.75, -17, 58); rattle(8.56, 1.55, -21, 85); boom(8.60, -14, 34, .6, .5)
for t, p in ((9.45, -.5), (9.72, .3), (9.95, -.1), (10.12, .6)): u = tm(.12); f0 = g.uniform(420, 760); fx(np.sin(2 * np.pi * (f0 * u + 1400 * u ** 2)) * np.exp(-u * 34), t, -30, p, .7)
run(10.32, 13.95, -20.5, .72, .4, 1.0, 1.0, 4, (-.1, .1), .06, .05, .94, soft=True); layer(filt(noise(B.DUR), 90, 260, 1) * (.8 + .2 * slow(N, 5, 9)), -33, lev((0, -99), (10.28, -99), (10.34, 0), (13.86, 0), (13.90, -99), (45, -99)))   # inside the coach
for k, t in enumerate((0, .066, .133, .27, .33, .47, .60)): tick(B.LIGHTS_OUT + t, -27 - k, .4, 3400); u = tm(.05); fx(np.sign(np.sin(2 * np.pi * 100 * u)) * np.sin(2 * np.pi * 2900 * u) * env(len(u), .002, .02), B.LIGHTS_OUT + t, -38, .4)
boom(B.LIGHTS_OUT + .64, -19, 50, .35, .15, .3)
n = int(1.9 * SR); fx(np.sin(2 * np.pi * 3720 * np.arange(n) / SR) * env(n, 1.1, .05), 16.24, -41); typing(16.62, "neither were the tears.", 26, -31)
# ---------------------------------------------------------------- the song comes in: one storm, then almost nothing
Ts = K["back"]; u = np.linspace(0, 1, int(.62 * SR)); fx(filt(noise(.62), 60, 900) * u ** 3, Ts - .62, -20, send=.2); boom(Ts, -3.5, 33, .75, .6); fx(horn(1.3, far=.25), Ts - .04, -15.5, -.2, .9)
n = int(2.6 * SR); tt = np.arange(n) / SR; sp = 30 * (1 - .37 * np.clip(1 - tt / 1.6, 0, 1) ** 1.5); ph = np.cumsum(sp) / SR; fl = np.clip(np.cos(2 * np.pi * ph), 0, 1) ** 2; x = (filt(noise(2.6)[:n], 50, 240) * 1.5 + filt(noise(2.6)[:n], 240, 2200) * .5) * (.30 + .9 * fl) * np.exp(-tt / .75); fx(x, Ts, -5.5, np.linspace(.5, -.5, n), .2)
layer(filt(noise(B.DUR), 40, 130), -41, lev((0, -99), (Ts, -99), (Ts + 1.5, 0), (26.2, 0), (26.7, -99), (45, -99)))
for t in np.arange(20.9, 25.6, 1.16): fx(filt(clack(.6, .8), hi=900), t, -33, -.1, .5); fx(filt(clack(.5, .8), hi=900), t + .14, -36, .1, .5)
for k in range(9): tick(B.SUNG["guzarti"] - .42 + k * .034, -34, g.uniform(-.3, .3), 1500)
air(25.45, 1.25, -33, 300, 900, 0, 0, .8); layer(filt(noise(B.DUR), 260, 900, 1) * slow(N, 3.1, 12) * slow(N, .7, 13), -46, lev((0, -99), (26.5, -99), (27.2, 0), (33.0, 0), (33.7, -99), (45, -99)), .1, .4)                                     # the fair, far off
u = tm(.10); fx(np.sin(2 * np.pi * np.cumsum(900 + 700 * np.sin(2 * np.pi * 34 * u)) / SR) * env(len(u), .01, .05), 28.93, -38, .2, .4); air(28.95, 1.6, -36, 500, 1200, .2, -.2, .35)
# ---------------------------------------------------------------- the empty bridge
Tw, th = K["water"], B.SUNG["thar"]; layer(filt(noise(B.DUR), 34, 90), -38, lev((0, -99), (Tw, -99), (Tw + .8, 0), (38.6, -4), (th, -3), (th + 1.5, -6), (42, -20), (45, -99)))
for t in (34.05, 34.95, 36.0, 37.25): fx(filt(clack(.4, .62), hi=520), t, -31, 0, 1.1); fx(filt(clack(.4, .62), hi=520), t + .15 + .02 * (t - 34), -34, 0, 1.1)                                                                                       # a train that is only in the water: far down, slowing
boom(th, -19, 34, .7, .3); groan(th, 2.1, -27, 52, 7); rattle(th + .05, 1.7, -30, 60, 9)
for k in range(12): t = th + .62 + .13 * k + g.uniform(0, .05); u = tm(.12); f0 = g.uniform(420, 900); fx(np.sin(2 * np.pi * (f0 * u + 1400 * u ** 2)) * np.exp(-u * 34), t, -33 - .5 * k, g.uniform(-.7, .7), .8)
typing(41.55, "some trains never finish passing.", 24, -33); typing(K["end"] + .42, "forma", 16, -31); u = tm(1.6); fx((np.sin(2 * np.pi * 2093 * u) + .4 * np.sin(2 * np.pi * 5020 * u) * np.exp(-u * 6)) * np.exp(-u * 4.5) * np.minimum(1, u / .002), K["end"] + .82, -35, .2, .6)
# ---------------------------------------------------------------- mix, then a limiter that looks 4 ms ahead on the true peaks
bed = np.stack([filt(g.normal(0, 1, N), 140, 2400, 1) for _ in range(2)]); bed *= db(-60) / np.sqrt((bed ** 2).mean()); W_ = np.stack([fftconvolve(X[i], OPEN[i])[:N] for i in range(2)]); mix = db(-1.4) * voice + db(1.5) * (D + .30 * W_) * duck + bed; mix *= np.minimum(1, np.minimum(T / .004, (B.DUR - T) / .25))
up = resample_poly(mix, 4, 1, axis=1); pk = np.abs(up).max(); lim = db(-1.4); e = np.abs(up).max(0); w = int(.004 * SR * 4); m = np.maximum.reduceat(e, np.arange(0, len(e), w)); G = np.minimum(1, lim / np.maximum(m, 1e-9)); G = np.minimum(np.minimum(G, np.r_[G[1:], 1]), np.r_[1, G[:-1]])
for i in range(1, len(G)): G[i] = min(G[i], G[i - 1] + .06)
G = np.minimum(G, np.r_[G[1:], 1]); mix = resample_poly(up * np.interp(np.arange(len(e)), np.arange(len(G)) * w + w / 2, G), 1, 4, axis=1); sf.write(V / "final.wav", mix.T.astype(np.float32), SR, subtype="PCM_24"); sf.write(V / "voice_only.wav", voice.T.astype(np.float32) * .8, SR, subtype="PCM_24"); print("peak before limiter %.1f dB, after %.1f dB" % (20 * np.log10(pk), 20 * np.log10(np.abs(resample_poly(mix, 4, 1, axis=1)).max())))
