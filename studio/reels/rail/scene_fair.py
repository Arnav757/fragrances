"""S8: the fair. Two long windows, his below, hers above. The red balloon he lets go of leaves his picture, crosses the dark and floats up through hers."""
from coach import *
from scene_coach import Q
from scene_man import typed
import beats as B, json
SW, SH, SX, Y1, Y2, ZM, CX, CY = 1032, 566, 24, 236, 976, 1.95, 278, 158                                        # strips: size, left edge, top rows (hers, his), screen pixels per film pixel, crop centre (for a picture 588 wide)
def strip(n, x, gain, cut=0.0): q = Q(n); m = len(list((CL / n).glob("u*.jpg"))) - 1.001; g = place(slowmo(n, float(np.clip(x, 0, m))), CX * q, CY * q, ZM / q, SW / 2, SH / 2, SW, SH); return np.clip(lin(g) - cut, 0, None) * gain
def frame_in(o, g, y, k=1.0, r=20): m = rr(SW, SH, r)[..., None] * k; o[y:y + SH, SX:SX + SW] = o[y:y + SH, SX:SX + SW] * (1 - m) + g * m; return o
# ---------------------------------------------------------------- the balloon
def _w(v): return np.where(v < 0, np.sqrt(np.clip(1 - v * v, 0, 1)), np.clip(1 - np.clip(v / 1.58, 0, 1) ** 2, 0, 1) ** .92)
SPOTS = [(-.42, -.38, .055), (.30, -.62, .04), (.12, .10, .035), (-.15, .55, .045), (.48, .02, .05), (-.60, .18, .04), (.02, -.80, .03), (.28, .72, .035), (-.30, -.05, .028)]
def balloon(o, x, y, R, tilt=0.0, env=None, front=1.0, back=1.0, a=1.0, knot=1.0):
    """A rubber balloon with its middle at (x, y) and radius R, drawn on the linear canvas. env: linear picture of what surrounds it (its lights show as reflections). front, back: light on it, light through it. Returns where its knot is."""
    n = int(R * 1.9) + 4; c, s = np.cos(tilt), np.sin(tilt); X0, X1, Y0_, Y1_ = max(0, int(x - n)), min(W, int(x + n)), max(0, int(y - n)), min(H, int(y + n)); kx, ky = x - s * 1.62 * R, y + c * 1.62 * R
    if X1 <= X0 or Y1_ <= Y0_: return kx, ky
    dx, dy = (XX[Y0_:Y1_, X0:X1] - x) / R, (YY[Y0_:Y1_, X0:X1] - y) / R; u, v = dx * c + dy * s, -dx * s + dy * c; w = _w(v); m = np.clip((w - np.abs(u)) * R / 1.0 * np.clip(1.05 - np.clip(v, 0, 1.58) / 2.4, .3, 1) + .5, 0, 1) * (v > -1.02) * (v < 1.58); e = 2e-3; dw = (_w(v + e) - _w(v - e)) / (2 * e); z = np.sqrt(np.clip(w * w - u * u, 1e-5, None)); nx, ny, nz = u, -w * dw, z; L = np.sqrt(nx * nx + ny * ny + nz * nz); nx, ny, nz = nx / L, ny / L, nz / L; nx, ny = nx * c - ny * s, nx * s + ny * c
    red_ = hexc("d8141c"); deep = hexc("7a0410"); thin = np.clip(nz, .02, 1); body = red_ * (.34 * back * thin ** .7)[..., None] + deep * (.55 * back * (1 - thin) ** 1.6)[..., None]                       # light that has come through two skins: deeper red where it meets them at an angle
    dif = np.clip(nx * -.45 + ny * -.62 + nz * .64, 0, 1); body = body + red_ * (dif ** 1.3 * .55 * front)[..., None]; sp = np.zeros_like(u)
    for a_, b_, r_ in SPOTS: sp = np.maximum(sp, np.clip((r_ - np.hypot(u - a_ * _w(np.float32(b_)), (v - b_))) * R / 1.4 + .5, 0, 1))
    body = body * (1 - .82 * sp)[..., None]; fr = .04 + .96 * (1 - thin) ** 5; ref = 0
    if env is not None:
        rx, ry = 2 * nz * nx, 2 * nz * ny; mx = np.clip(x + rx * 620, 2, env.shape[1] - 3).astype(np.float32); my = np.clip(y + ry * 420, 2, env.shape[0] - 3).astype(np.float32); ref = cv2.remap(env, mx, my, cv2.INTER_LINEAR) * (.10 + fr)[..., None] * 1.25
    for hx, hy, hs, hp in ((-.46, -.50, .10, 1.7), (-.30, -.70, .045, .9), (.55, -.30, .05, .30)): d = np.hypot((nx - hx) * 1.0, (ny - hy) * .8); body = body + (hp * front * np.clip(1.15 - d / hs, 0, 1) ** .8)[..., None] * np.float32([.90, .95, 1])
    g = body + ref; k = (m * a)[..., None]; k = k * (1 if knot >= 1 else np.clip((knot * 1.62 - v) / .10, 0, 1)[..., None]); o[Y0_:Y1_, X0:X1] = o[Y0_:Y1_, X0:X1] * (1 - k) + g * k
    if knot >= 1: cv2.circle(o, (int(kx * 8), int((ky - 1) * 8)), max(8, int(R * .055 * 8)), [float(q) for q in deep * 1.2 * front], -1, cv2.LINE_AA, 3)
    return kx, ky
def thread(o, x, y, L, t, lag=0.0, a=1.0, vy=-1.0):
    """The string under it, trailing behind the way it moves."""
    s = np.linspace(0, 1, 40); px = x + (lag * s ** 1.6 + 16 * s * np.sin(3.6 * s - 2.2 * t) + 5 * s * np.sin(9 * s - 3.1 * t)); py = y + L * s; P = np.stack([px, py], 1); P = (P * 8).astype(np.int32); lay = np.zeros((H // 1, W), np.float32); cv2.polylines(lay, [P.reshape(-1, 1, 2)], False, 1.0, 2, cv2.LINE_AA, 3); o += (lay * .16 * a)[..., None] * np.float32([.85, .92, 1.0]); return o
@lru_cache(maxsize=1)
def track(): return json.loads((CL / "balloon/balloon.json").read_text())
FB = lambda t: 168 + (t - B.CUT["fair"]) * 24                                                                    # his picture runs at the film's own speed
FH = lambda t: 66 + (t - B.CUT["fair"]) * 13.52                                                                   # hers a little slower than life
def path(t):
    """Where the balloon is on screen: first where the film has it, later on its own way up."""
    T = track(); q = T["size"][0] / 588; x, y, w, h = (v / q for v in T["box"]); f = FB(t); R = w * ZM / 2 * 1.02; ks = sorted(int(k) for k in T["track"]); last = 231
    def at(f): f = float(np.clip(f, ks[0], last)); i = int(f); u = f - i; d = [np.mean([T["track"][str(int(np.clip(j + e, ks[0], last)))][:2] for e in (-2, -1, 0, 1, 2)], 0) for j in (i, i + 1)]; d = (d[0] * (1 - u) + d[1] * u) / q; return SX + SW / 2 + (x + w / 2 + d[0] - CX) * ZM, Y2 + SH / 2 + (y + w * .52 + d[1] - CY) * ZM
    if f <= last: return (*at(f), R)
    x0, y0 = at(last); u = (f - last) / 24; return x0 - 205 * float(sm(u / 1.7)) + 13 * np.sin(1.9 * u), y0 - 330 * u + 12 * u * u, R * (1 + .10 * float(sm(u / 2.5)))
def fair(t, i):
    T = B.CUT["fair"]; u = t - T; o = black(); inn = float(sm((u - .10) / .45)); hers = strip("sheup", FH(t), 2.3, .0012); his = strip("balloon", FB(t), 1.75, .0014); frame_in(o, hers, Y1); frame_in(o, his, Y2, inn)
    env = cv2.GaussianBlur(cv2.resize(o, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 1.0); env = cv2.resize(env, (W, H)); f = FB(t); x, y, R = path(t); k = float(sm((f - 207) / 6)); free = f > 224.5; near = float(np.clip(1 - abs(y - (Y1 + SH * .55)) / 520, 0, 1))
    if k > 0:
        vx = path(t + .05)[0] - path(t - .05)[0]; tilt = -.06 + .05 * np.sin(1.9 * u) + .010 * vx; kx, ky = balloon(o, x, y, R, tilt, env, front=.42 + .55 * near, back=.55 + .75 * near, a=k, knot=1.0 if free else .86); c = float(np.clip((f - 224.5) / 3, 0, 1)); c > 0 and thread(o, kx, ky, 250, t, lag=-3.2 * vx, a=c)
    a = B.SUNG["again"]; w = [(a, "tu"), (a + .55, "kisi"), (a + 1.05, "rail"), (a + 1.75, "si")]; o = glow(o, 24, .11, .06)
    for (at, s), xx in zip(w, _xs("tu kisi rail si")): _say(o, t, s, at, xx, 886)
    for (at, s), xx in zip([(a + 3.1, "guzarti"), (a + 4.6, "hai")], _xs("guzarti hai")): _say(o, t, s, at, xx, 942)
    return o
def _xs(s): f = font("CourierPrime-Regular.ttf", 44); return [64 + f.getlength(s[:s.index(w)] if i == 0 else " ".join(s.split(" ")[:i]) + " ") for i, w in enumerate(s.split(" "))]
def _say(o, t, s, at, x, y): u = float(sm((t - at) / .22)) * .9; u > .01 and ink(o, text(s, 44)[0], x - 24, y - text(s, 44)[1][1], np.float32((.80, .86, .84)), u)
