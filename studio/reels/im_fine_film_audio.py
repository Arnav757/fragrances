"""Sound for I'M FINE, the film cut: one voice, its whisper, its echo, and a crowd of people saying they are fine. No music.

    python studio/reels/im_fine_film_audio.py work/ved
"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve, stft, istft
sys.path.insert(0, str(Path(__file__).parent)); from fine_cues import *
V = Path(sys.argv[1]) / "voice"; SR = 48000; N = int(DUR * SR); rng = np.random.default_rng(7)
def filt(x, kind, f, n=2): return sosfilt(butter(n, f, kind, fs=SR, output="sos"), x, axis=0)
def load(f, sr=SR):
    x, s = sf.read(f); x = x if x.ndim == 1 else x.mean(1)
    return resample_poly(x, sr // np.gcd(sr, s), s // np.gcd(sr, s))
def fade(x, a=.012, b=.03):
    x = x.copy(); n, m = int(a * SR), int(b * SR); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x
def ir(rt, bright=6000, pre=.012):
    n = int(rt * 1.2 * SR); t = np.arange(n) / SR; x = rng.normal(0, 1, (n, 2)) * np.exp(-6.9 * t / rt)[:, None]
    x = filt(filt(x, "low", bright), "high", 180); return np.concatenate([np.zeros((int(pre * SR), 2)), x]) / np.sqrt((x ** 2).sum(0)).mean()
ROOM, HALL = ir(.5, 5000), ir(2.6, 4200, .03)
def wet(x, h): return np.stack([fftconvolve(x, h[:, i]) for i in (0, 1)], 1)
def pitch(x, st): r = 2 ** (st / 12); i = np.arange(0, len(x) - 1, r); return np.interp(i, np.arange(len(x)), x)
def whisper(x):
    """Keep the shape of the mouth, swap the vocal cords for breath."""
    n, h = 1024, 256; _, _, X = stft(x, SR, nperseg=n, noverlap=n - h); L = np.log(np.abs(X) + 1e-6); c = np.fft.irfft(L, axis=0); c[46:-45] = 0
    E = np.exp(np.fft.rfft(c, axis=0).real); g = np.abs(X).max(0); E *= (g > .012 * g.max())[None]
    _, y = istft(E * np.exp(2j * np.pi * rng.random(E.shape)), SR, nperseg=n, noverlap=n - h); y = filt(filt(y, "high", 700, 4), "low", 9500)
    return y / (np.abs(y).max() + 1e-9)

mix = np.zeros((N + 4 * SR, 2)); T = {i: filt(load(V / f"v{i}.wav"), "high", 75) for i in range(1, 6)}; lead = np.zeros(N + 4 * SR)
def add(x, at, g=1.0, pan=0.0):
    x = x if x.ndim == 2 else np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * 1.414
    i = int(at * SR); mix[i:i + len(x)] += x[:len(mix) - i] * g
def cut(k): i, a, b = P[k][:3]; x = fade(T[i][int(a * SR):int(b * SR)]); return x / np.abs(x).max() * .62
for k in P:
    x = cut(k); at = AT[k]; lead[int(at * SR):int(at * SR) + len(x)] += np.abs(x)
    if k == "how1":                                                                   # the mirror leans in: breath first, voice under it
        w = whisper(x) * .34; add(x, at, .74); add(w, at, 1, -.35); add(np.roll(w, 500), at, .8, .4); add(wet(w, ROOM), at, .10); continue
    if k in ("how", "are", "you"):
        w = whisper(x) * .30; add(x, at, .92); add(w, at, 1, -.7); add(w, at + .014, .9, .7); add(pitch(x, -5), at, .22); add(wet(x, HALL), at, .16 if k != "you" else .30); continue
    if k == "loud":
        x = np.tanh(x * 3.2) * .62; add(x, at, 1.12)
        for j in range(1, 5): add(filt(x, "low", 5200 - 900 * j), at + .115 * j, .42 * .62 ** j, (-1) ** j * .6)
        continue
    add(x, at, 1.0); add(wet(x, ROOM), at, .035)
    if k == "mirror":                                                                 # again, again, again: one per mirror
        i, a, b = P[k][:3]; g = fade(T[i][int(1.90 * SR):int(2.58 * SR)], .02, .12); g = g / np.abs(g).max() * .62
        for j, tt in enumerate((9.52, 9.86, 10.14)): add(filt(pitch(g, -1.6 * (j + 1)), "low", 3800 - 800 * j), tt, .40 * .8 ** j, (-1) ** j * .55)
    if k == "run": add(wet(x, HALL), at, .34)
    if k == "never": add(wet(x, HALL), at, .07)

crowd = np.zeros((N + 4 * SR, 2)); C = [load(f) for f in sorted((V / "crowd").glob("*.wav"))]; C = [filt(c / np.abs(c).max(), "high", 160) for c in C]
def person(at, g, far):
    x = C[rng.integers(len(C))]; x = pitch(x, rng.uniform(-2.2, 2.2)); x = filt(x, "low", 7000 - 4600 * far); pan = rng.uniform(-.95, .95); i = int(at * SR)
    y = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1); crowd[i:i + len(y)] += y[:len(crowd) - i] * g
t = WALL0 + .12
while t < 5.55: u = (t - WALL0) / 3.4; person(t, .30 * (1 - .45 * u), .15 + .75 * u); t += .30 * max(0, 1 - u) ** 1.6 + .016      # one, then a street full
end = we("eyes") + .02; i = int(end * SR); crowd[i:i + int(.05 * SR)] *= np.linspace(1, 0, int(.05 * SR))[:, None]; crowd[i + int(.05 * SR):] = 0     # nobody. nothing.
t = OFF - .55
while t < 35.0: u = max(0, (t - OFF) / 1.95); person(t, .20, .55 - .4 * u); t += .03 + .20 * u ** 1.3                      # and one by one they stop
i = int(35.32 * SR); crowd[i - int(.12 * SR):i] *= np.linspace(1, 0, int(.12 * SR))[:, None]; crowd[i:] = 0
env = np.convolve(lead, np.ones(int(.09 * SR)) / int(.09 * SR), "same"); duck = 1 / (1 + 14 * env); mix += crowd * duck[:, None] * .95 + wet(crowd[:, 0], ROOM)[:len(mix)] * .04 * duck[:, None]
mix = mix[:N]; mix[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR))[:, None]
sf.write(V / "final.wav", np.clip(mix * .8, -1, 1), SR); print("sound", N / SR, "peak", round(float(np.abs(mix).max()), 2))
