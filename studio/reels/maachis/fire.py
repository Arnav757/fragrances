"""Real fire for letters: a small 2D fluid, hot where the letters are, cooling as it rises.

    python studio/reels/maachis/fire.py work/ved kaayar tu        writes work/maachis/sim/<name>.npy (frames, rows, columns), 8 bit heat, 2 pixels per cell
"""
import sys, time
import numpy as np, cv2
from numba import njit, prange
from scipy.fft import dctn, idctn
CELL = 2
@njit(parallel=True, fastmath=True, cache=True)
def back(q, u, v, dt, out):
    ny, nx = q.shape
    for j in prange(ny):
        for i in range(nx):
            x = min(max(i - dt * u[j, i], 0.0), nx - 1.001); y = min(max(j - dt * v[j, i], 0.0), ny - 1.001); a = int(x); b = int(y); f = x - a; g = y - b
            out[j, i] = (q[b, a] * (1 - f) + q[b, a + 1] * f) * (1 - g) + (q[b + 1, a] * (1 - f) + q[b + 1, a + 1] * f) * g
@njit(parallel=True, fastmath=True, cache=True)
def mac(q, q1, q2, u, v, dt, out):
    """Second order: keeps the flames sharp instead of smearing them; never overshoots its neighbours."""
    ny, nx = q.shape
    for j in prange(ny):
        for i in range(nx):
            x = min(max(i - dt * u[j, i], 0.0), nx - 1.001); y = min(max(j - dt * v[j, i], 0.0), ny - 1.001); a = int(x); b = int(y); lo = min(q[b, a], q[b, a + 1], q[b + 1, a], q[b + 1, a + 1]); hi = max(q[b, a], q[b, a + 1], q[b + 1, a], q[b + 1, a + 1])
            out[j, i] = min(max(q1[j, i] + .5 * (q[j, i] - q2[j, i]), lo), hi)
def advect(q, u, v, dt): a = np.empty_like(q); b = np.empty_like(q); o = np.empty_like(q); back(q, u, v, dt, a); back(a, u, v, -dt, b); mac(q, a, b, u, v, dt, o); return o
@njit(parallel=True, fastmath=True, cache=True)
def curl_force(u, v, eps, dt):
    ny, nx = u.shape; w = np.zeros_like(u)
    for j in prange(1, ny - 1):
        for i in range(1, nx - 1): w[j, i] = .5 * (v[j, i + 1] - v[j, i - 1] - u[j + 1, i] + u[j - 1, i])
    for j in prange(2, ny - 2):
        for i in range(2, nx - 2):
            gx = .5 * (abs(w[j, i + 1]) - abs(w[j, i - 1])); gy = .5 * (abs(w[j + 1, i]) - abs(w[j - 1, i])); n = np.sqrt(gx * gx + gy * gy) + 1e-3; u[j, i] += dt * eps * gy / n * w[j, i]; v[j, i] -= dt * eps * gx / n * w[j, i]
class Fluid:
    def __init__(s, nx, ny):
        s.u, s.v, s.T = (np.zeros((ny, nx), np.float32) for _ in range(3)); kx, ky = np.cos(np.pi * np.arange(nx) / nx), np.cos(np.pi * np.arange(ny) / ny); s.L = (2 * kx[None] + 2 * ky[:, None] - 4).astype(np.float32); s.L[0, 0] = 1
    def project(s):
        d = np.zeros_like(s.u); d[:, 1:-1] = .5 * (s.u[:, 2:] - s.u[:, :-2]); d[1:-1] += .5 * (s.v[2:] - s.v[:-2]); p = dctn(d, type=2, norm="ortho", workers=2) / s.L; p[0, 0] = 0; p = idctn(p, type=2, norm="ortho", workers=2).astype(np.float32); s.u[:, 1:-1] -= .5 * (p[:, 2:] - p[:, :-2]); s.v[1:-1] -= .5 * (p[2:] - p[:-2])
    def step(s, dt, src, heat, lift=1500.0, cool=(1.7, .75), swirl=9.0, wind=0.0):
        """src: 0..1 where fuel burns; heat: how hot it is held there."""
        s.T = np.maximum(s.T, src * heat); s.v -= dt * lift * s.T; s.u += dt * wind * s.T; curl_force(s.u, s.v, swirl, dt); s.project(); k = .10 * dt; s.u *= 1 - k; s.v *= 1 - k
        u, v = s.u.copy(), s.v.copy(); s.u, s.v, T = advect(u, u, v, dt), advect(v, u, v, dt), advect(s.T, u, v, dt); T -= dt * (cool[0] * T ** 3 + cool[1] * (T > 0)); s.T = cv2.GaussianBlur(np.clip(T, 0, 1.2), (0, 0), .55); s.T[:, :10] *= .8; s.T[:, -10:] *= .8; s.u[:, :6] *= .7; s.u[:, -6:] *= .7
def lattice(shape, cell, r): g = r.normal(0, 1, (int(shape[0] / cell) + 3, int(shape[1] / cell) + 3)).astype(np.float32); return cv2.resize(g, shape[::-1], interpolation=cv2.INTER_CUBIC)
def burn(mask, frames, on, name, out, lift=1500.0, cool=(1.7, .75), swirl=9.0, warm=0, sub=4, seed=1, wind=None, power=None, kick=0.0):
    """mask: canvas-sized 0..1 letters; on(frame, x01 grid) -> 0..1 how lit each column is; saves the heat per video frame."""
    r = np.random.default_rng(seed); low = None; m = cv2.GaussianBlur(cv2.resize(mask, None, fx=1 / CELL, fy=1 / CELL, interpolation=cv2.INTER_AREA), (0, 0), 1.1); was = np.zeros_like(m); ny, nx = m.shape; f = Fluid(nx, ny); low = np.where(m.max(1) > .3)[0].max() + 8; e = np.clip(m - cv2.erode(m, np.ones((9, 9))), 0, 1); x01 = np.linspace(0, 1, nx, dtype=np.float32)[None].repeat(ny, 0); A, B = lattice(m.shape, 26, r), lattice(m.shape, 26, r); Z = np.lib.format.open_memmap(out / f"{name}.npy", "w+", np.uint8, (frames, ny, nx)); T0 = time.time()
    for k in range(-warm, frames):
        if k % 5 == 0: A, B = B, lattice(m.shape, 26, r)
        q = (k % 5) / 5; n = A * np.cos(q * np.pi / 2) + B * np.sin(q * np.pi / 2); fuel = np.clip(e * .9 + m * .5, 0, 1) * np.clip(.72 + .55 * n, 0, 1) * on(k, x01)
        if kick: now = on(k, x01) * m; f.v -= kick / CELL * np.clip(now - was, 0, 1) * (.7 + .6 * np.clip(n, -1, 1.5)); was = np.maximum(was, now)                       # letters flare up as they catch
        for _ in range(sub): f.step(1 / 30 / sub, fuel, 1.0 if power is None else power(k), lift, cool, swirl, 0.0 if wind is None else wind(k))
        f.T[low:] *= .5
        if k >= 0: Z[k] = (np.clip(f.T, 0, 1) * 255).astype(np.uint8)
    Z.flush(); print(name, Z.shape, "%.0f s" % (time.time() - T0), "speed", round(float(np.abs(f.v).max() * CELL)), flush=True)
def heat(name, i):
    """Heat of simulation `name` at frame i, blown up to the canvas."""
    from kit import SIM, W, H
    global _M; _M = globals().get("_M", {}); Z = _M.setdefault(name, np.load(SIM / f"{name}.npy", mmap_mode="r")); return cv2.resize(np.asarray(Z[int(np.clip(i, 0, len(Z) - 1))]), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
if __name__ == "__main__":
    import words
    for n in sys.argv[2:]: words.SIMS[n]()
