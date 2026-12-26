"""Still plates for BAAHAR NIKAL, drawn once: a plaster wall with words scratched into it, and the wasteland.

    python studio/reels/nikal/plates.py work/ved wall|waste      writes work/nikal/plates/*.npy
"""
import sys
from look import *
from PIL import Image, ImageDraw, ImageFont
PF = Path.home() / ".local/share/fonts/nikal"; O = ND / "plates"; r = np.random.default_rng(41)
PW, PH = 840, 1230                                                                                              # half size; the canvas is 540 x 960 of it, the rest is room to sway
def fbm(w, h, cell, seed=0, o=5, gain=.52):
    """Cloud noise, 0..1. Enlarged with resize: warpAffine rounds positions to 1/32 of a cell, which shows up as stairs once light rakes over it."""
    q = np.random.default_rng(seed + 1000); v = np.zeros((h, w), np.float32); a = 1.0; s = 0.0
    for k in range(o): c = max(2.0, cell / 2 ** k); gh, gw = int(h / c) + 5, int(w / c) + 5; G = cv2.resize(q.normal(0, 1, (gh, gw)).astype(np.float32), (round(gw * c), round(gh * c)), interpolation=cv2.INTER_CUBIC); y, x = int(q.uniform(1, 2.5) * c), int(q.uniform(1, 2.5) * c); v += a * G[y:y + h, x:x + w]; s += a * a; a *= gain
    v /= np.sqrt(s); return np.clip(.5 + v * .28, 0, 1)
def ridges(w, h, cell, seed, k=26): n = fbm(w, h, cell, seed, 4) - .5; return np.exp(-np.abs(n) * k)
def scratch(lines, seed, size=300, y0=250, gap=1.0, slant=0.0):
    """Words dug into plaster with something sharp: every stroke is a bundle of thin grooves that miss each other a little."""
    f = ImageFont.truetype(str(PF / "Kalam-Bold.ttf"), size, layout_engine=ImageFont.Layout.RAQM); S = 2; m = np.zeros((PH * S, PW * S), np.uint8); y = y0
    for s, x, sz in lines: ff = f.font_variant(size=int(sz)); im = Image.new("L", (PW * S, PH * S)); d = ImageDraw.Draw(im); b = d.textbbox((0, 0), s, font=ff); d.text((x - (b[0] + b[2]) / 2, y - b[1]), s, 255, ff); m = np.maximum(m, np.asarray(im)); y += (b[3] - b[1]) * gap
    q = np.random.default_rng(seed); h, w = m.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); acc = np.zeros((h, w), np.float32)
    for k in range(9):                                                                                          # nine passes of the nail
        dx = (fbm(w, h, 150, seed * 10 + k, 3) - .5) * 46 + q.normal(0, 3.0); dy = (fbm(w, h, 130, seed * 10 + 50 + k, 3) - .5) * 46 + q.normal(0, 3.0); g = cv2.remap(m, xx + dx, yy + dy, cv2.INTER_LINEAR); e = cv2.erode(g, np.ones((int(q.integers(5, 19)),) * 2, np.uint8)).astype(np.float32) / 255; ed = np.clip(cv2.GaussianBlur(e, (0, 0), 1.6) * 1.0, 0, 1); ln = 4 * ed * (1 - ed); acc = np.maximum(acc, .85 * ln * (.35 + .65 * (fbm(w, h, 90, seed * 10 + 90 + k, 3) > .42)))
    body = m.astype(np.float32) / 255; body = cv2.remap(body, xx + (fbm(w, h, 60, seed + 7, 3) - .5) * 20, yy + (fbm(w, h, 60, seed + 8, 3) - .5) * 20, cv2.INTER_LINEAR); hatch = np.clip(fbm(w, h, 9, seed + 9, 2) * 1.9 - .55, 0, 1); a = np.float32([[1, .0, 0], [-.55, 1, .55 * w / 2]]); st = cv2.warpAffine(cv2.resize(q.normal(0, 1, (h // 3, 60)).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR), a, (w, h), borderMode=cv2.BORDER_REFLECT); hatch = np.clip(.45 + .5 * st, 0, 1) * hatch; m2 = np.maximum(acc, body * hatch * .95); return cv2.resize(m2, (PW, PH), interpolation=cv2.INTER_AREA)
def wall():
    """Height of the bare plaster and its colour; then for each word its grooves."""
    h = 7.0 * fbm(PW, PH, 330, 1, 5) + 2.0 * fbm(PW, PH, 46, 2, 4) + .55 * fbm(PW, PH, 9, 3, 3); tr = cv2.warpAffine(cv2.resize(r.normal(0, 1, (140, 26)).astype(np.float32), (PW * 2, PH * 2), interpolation=cv2.INTER_CUBIC), np.float32([[.9, -.5, 0], [.5, .9, -500]]), (PW, PH), borderMode=cv2.BORDER_REFLECT); h += .8 * tr * (fbm(PW, PH, 180, 5) > .5)
    cr = ridges(PW, PH, 420, 11, 210) * (fbm(PW, PH, 260, 12) > .46); h -= 2.6 * cr; peel = sm((fbm(PW, PH, 210, 14, 5) - .60) / .012); h -= 1.5 * peel                                     # cracks, and patches where the top coat fell off
    alb = .50 + .34 * (fbm(PW, PH, 300, 21) - .5) + .30 * (fbm(PW, PH, 40, 22) - .5) - .22 * cr - .13 * peel; drip = cv2.GaussianBlur(cv2.resize(r.uniform(0, 1, (6, 120)).astype(np.float32), (PW, PH), interpolation=cv2.INTER_CUBIC), (0, 0), 3); alb -= .16 * sm((drip - .62) / .3) * fbm(PW, PH, 200, 25)
    np.save(O / "wall_h.npy", h.astype(np.float32)); np.save(O / "wall_a.npy", alb.astype(np.float32)); C = PW                                                                             # x is in double-size plate pixels: C is the middle
    for n, (L, sd, y0) in dict(kaayar=([("कायर", C, 385)], 3, 470), farebi=([("फ़रेबी", C, 385)], 4, 430), dhoke=([("धोखेबाज़", C, 262)], 5, 500), nikal=([("बाहर", C, 400), ("निकल", C, 350)], 6, 400),
                              song=([("तू कोई", C, 325), ("और है", C - 10, 345)], 8, 760)).items():
        m = scratch(L, sd, y0=y0, gap=1.0 if n == 'song' else .86); np.save(O / f"mark_{n}.npy", m.astype(np.float32)); xs = np.where(m.max(0) > .3)[0]; ys = np.where(m.max(1) > .3)[0]; print(n, "canvas x", (xs.min() - PW // 2) * 2 + 540, (xs.max() - PW // 2) * 2 + 540, "y", (ys.min() - PH // 2) * 2 + 960, (ys.max() - PH // 2) * 2 + 960, flush=True)
def waste():
    """Dunes at night, ray-marched once: brightness under a low moon, normals, positions and fog, so that the glow in his chest can light the sand."""
    import numba as nb
    n = 2048; c = .5; y, x = np.mgrid[0:n, 0:n].astype(np.float32) * c; wx = x + 230 * (fbm(n, n, 620, 61, 4) - .5); wy = y + 230 * (fbm(n, n, 700, 62, 4) - .5); d = (wx * .46 + wy * .89) / 150; f = d - np.floor(d); du = np.where(f < .74, f / .74, (1 - f) / .26); du = du * du * (3 - 2 * du); hf = 21 * du * (.25 + 1.2 * fbm(n, n, 800, 63, 3)) + 24 * fbm(n, n, 1200, 64, 3)
    rp = (wx * .30 + wy * .95) / 4.6 + 4.0 * fbm(n, n, 200, 65, 4); hf += .34 * (.5 + .5 * np.sin(rp * 2 * np.pi)) ** 1.4 * (.25 + 1.1 * fbm(n, n, 260, 66, 3)) + .16 * fbm(n, n, 10, 67, 3); hf = cv2.GaussianBlur(hf, (0, 0), .9).astype(np.float32); cx = 512.0; FY = 60 + 205.0
    @nb.njit(fastmath=True, parallel=True)
    def march(hf, W, H, cam, pitch, foc):
        n = hf.shape[0]; P = np.zeros((H, W, 3), np.float32); D = np.full((H, W), -1.0, np.float32); cp, sp = np.cos(pitch), np.sin(pitch)
        for j in nb.prange(H):
            for i in range(W):
                u = (i + .5 - W / 2) / foc; v = -(j + .5 - H / 2) / foc; dx = u; dy = cp + v * -sp; dz = v * cp + sp; L = np.sqrt(dx * dx + dy * dy + dz * dz); dx /= L; dy /= L; dz /= L; t = 30.0; hit = False; pt = 30.0
                while t < 2200:
                    X = cam[0] + dx * t; Y = cam[1] + dy * t; Z = cam[2] + dz * t; a = (X / .5) % (2 * n); b = (Y / .5) % (2 * n); a = 2 * n - 1.001 - a if a >= n else a; b = 2 * n - 1.001 - b if b >= n else b; a = min(max(a, 0.0), n - 1.002); b = min(max(b, 0.0), n - 1.002); ia, ib = int(a), int(b); fa, fb = a - ia, b - ib; h = (hf[ib, ia] * (1 - fa) + hf[ib, ia + 1] * fa) * (1 - fb) + (hf[ib + 1, ia] * (1 - fa) + hf[ib + 1, ia + 1] * fa) * fb
                    if Z < h: hit = True; break
                    if Z > 62 and dz > 0: break
                    pt = t; t += max(.06, .42 * (Z - h), t * .0007)
                if hit:
                    lo, hi = pt, t
                    for _ in range(12):
                        m = .5 * (lo + hi); X = cam[0] + dx * m; Y = cam[1] + dy * m; Z = cam[2] + dz * m; a = (X / .5) % (2 * n); b = (Y / .5) % (2 * n); a = 2 * n - 1.001 - a if a >= n else a; b = 2 * n - 1.001 - b if b >= n else b; a = min(max(a, 0.0), n - 1.002); b = min(max(b, 0.0), n - 1.002); ia, ib = int(a), int(b); fa, fb = a - ia, b - ib; h = (hf[ib, ia] * (1 - fa) + hf[ib, ia + 1] * fa) * (1 - fb) + (hf[ib + 1, ia] * (1 - fa) + hf[ib + 1, ia + 1] * fa) * fb
                        if Z < h: hi = m
                        else: lo = m
                    P[j, i, 0] = cam[0] + dx * hi; P[j, i, 1] = cam[1] + dy * hi; P[j, i, 2] = cam[2] + dz * hi; D[j, i] = hi
        return P, D
    hs = lambda X, Y: (lambda q: cv2.remap(hf, q(X), q(Y), cv2.INTER_LINEAR))(lambda v: np.where((v / c) % (2 * n) >= n, 2 * n - 1.001 - (v / c) % (2 * n), (v / c) % (2 * n)).astype(np.float32))
    G = float(hs(np.float32([[cx]]), np.float32([[FY]]))[0, 0]); PI, FO = -.44, 1750.0; cam = np.array([cx, 60.0, G + 118.0], np.float32); P, D = march(hf, W, H, cam, np.float32(PI), np.float32(FO)); hit = D > 0
    e = np.clip(D * .0011, .5, 6); Nx = (hs(P[..., 0] - e, P[..., 1]) - hs(P[..., 0] + e, P[..., 1])) / (2 * e); Ny = (hs(P[..., 0], P[..., 1] - e) - hs(P[..., 0], P[..., 1] + e)) / (2 * e); l = 1 / np.sqrt(1 + Nx * Nx + Ny * Ny); N = np.stack([Nx * l, Ny * l, l], -1).astype(np.float32)
    s = np.array([-.86, .44, .235], np.float32); s /= np.linalg.norm(s); sh = np.ones((H, W), np.float32)                                                                         # low moon, far left, a little behind him
    for t in np.geomspace(.8, 300, 60): z = P[..., 2] + s[2] * t; sh = np.minimum(sh, np.clip((z - hs(P[..., 0] + s[0] * t, P[..., 1] + s[1] * t)) / (.035 * t + .12) + .5, 0, 1))
    key = np.clip(N @ s, 0, 1) * sh; fog = np.where(hit, 1 - np.exp(-np.clip(D - 170, 0, None) / 620), 1.0).astype(np.float32); v = np.array([0, FY - 60.0, -118.0]); cp, sp = np.cos(PI), np.sin(PI); zc = v[1] * cp + v[2] * sp; yc = -v[1] * sp + v[2] * cp; fx, fy, px = W / 2, H / 2 - FO * yc / zc, FO / zc
    np.savez(O / "waste.npz", key=(key * hit).astype(np.float32), N=N, P=P.astype(np.float32), fog=fog, hit=hit, foot=np.float32([fx, fy, px, cx, FY, G])); print("he stands at", round(fx), round(fy), "one unit is", round(px, 2), "px", flush=True)
{"wall": wall, "waste": waste}[sys.argv[-1]]()
