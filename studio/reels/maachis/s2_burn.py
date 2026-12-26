"""The drop: TU / KOI / AUR / HAI. Four posters of the same man, each one burning away to show the next."""
from kit import *
from words import *
from s1_ask import sparks, smoke, candle
K, S = C.CUT, C.SUNG

# ---------------------------------------------------------------- paper that burns
@lru_cache(maxsize=8)
def front(seed, x0, y0, rough=1.0):
    """When each point burns, in pixels travelled from where it caught."""
    d = np.hypot(XX - x0, (YY - y0) * .82); return d + rough * ((fbm(W, H, 420, seed) - .5) * 520 + (fbm(W, H, 120, seed + 1) - .5) * 190 + (fbm(W, H, 30, seed + 2) - .5) * 46)
def burn(top, under, T, tau, t, hot="ffe9b0", mid="ff8a1c", dark="d02a04", scorch=80, flames=1.0, seed=0):
    """Lay `top` over `under` with everything below level tau burnt away: scorched rim, a line of embers, small flames, a shadow on what is beneath."""
    d = T - tau
    if d.min() > 260: return top
    keep = np.clip(d / 1.6 + .5, 0, 1)[..., None]; e = np.clip(d, 0, None); n = fbm(W, H, 26, 31 + seed); sh = 1 - .62 * np.exp(np.clip(d, None, 0) / 46)[..., None]
    lift = np.exp(-e / 26) * (d > 0) * 15; gx, gy = cv2.Sobel(cv2.GaussianBlur(T, (0, 0), 5), cv2.CV_32F, 1, 0) / 8, cv2.Sobel(cv2.GaussianBlur(T, (0, 0), 5), cv2.CV_32F, 0, 1) / 8; nrm = np.sqrt(gx * gx + gy * gy) + .2; q = cv2.remap(top, XX + gx / nrm * lift, YY + gy / nrm * lift, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)     # the edge curls up
    char = np.clip(e / (17 + 16 * n) , 0, 1)[..., None]; br = np.exp(-e / scorch)[..., None]; q = q * (1 - br * (1 - np.array([.18, .42, .72], np.float32))) * (char ** 1.6 * .97 + .03) + (1 - char) * np.array([.010, .014, .022], np.float32) * (d > 0)[..., None]
    o = under * sh * (1 - keep) + q * keep; fl = .55 + .9 * np.clip(np.sin(n * 40 + t * 23) * .5 + .5, 0, 1); a = np.abs(d - 1); line = np.exp(-(a / 2.6) ** 2) * fl; wide = np.exp(-a / 9) * fl; o = o + line[..., None] * hexc(hot) * 1.5 + (np.exp(-(a / 5.5) ** 2) * fl)[..., None] * hexc(mid) * .9 + wide[..., None] * hexc(dark) * .55
    if flames:                                                                                                        # tongues standing on the burning edge
        E = cv2.resize(np.exp(-(a / 7) ** 2) * (d > -12), (W // 3, H // 3), interpolation=cv2.INTER_AREA); L = 64; ker = np.exp(-np.arange(L) / 17.0).astype(np.float32); kk = np.zeros((2 * L + 1, 1), np.float32); kk[L:2 * L, 0] = ker; F0 = cv2.filter2D(E, cv2.CV_32F, kk, borderType=cv2.BORDER_CONSTANT); big = _tile(seed); h3, w3 = E.shape; off = int(t * 330) % (big.shape[0] - h3); nz = big[off:off + h3, :w3]; nz2 = big[(off * 2) % (big.shape[0] - h3):][:h3, 40:40 + w3]
        Q = np.clip(F0 * .42 * flames - (.62 * nz + .38 * nz2) * 1.15 + .12, 0, 1) * np.clip(F0 * 1.3, 0, 1); Q = cv2.resize(cv2.GaussianBlur(Q, (0, 0), 1.0), (W, H), interpolation=cv2.INTER_CUBIC); f = ramp(np.clip(Q * 2.3, 0, 1), (0, "000000"), (.18, "3a0600"), (.40, "c82a04"), (.65, "ff8a1c"), (.86, "ffd070"), (1, "fff3d0")); o = o * (1 - np.clip(Q * 1.6, 0, .7))[..., None] + f
    return o
@lru_cache(maxsize=4)
def _tile(seed): return cv2.resize(fbm(W // 3 + 80, 900, 60, 50 + seed, 4), (W // 3 + 80, 1500), interpolation=cv2.INTER_CUBIC)

# ---------------------------------------------------------------- the four of him
def rimlight(a, col, k=1.0, w=16, up=.6):
    """Light from behind, catching the outline."""
    b = cv2.GaussianBlur(a, (0, 0), w); g = cv2.Sobel(cv2.GaussianBlur(a, (0, 0), w * .5), cv2.CV_32F, 0, 1, ksize=3); r = np.clip(1.25 - b * 1.45, 0, 1) * a; r = r * (1 - up + up * np.clip(g * 40, 0, 1.4)); return r[..., None] * col * k
def push(t, t0, a=.07): return a * out((t - t0) / 2.4, 2)
INS = dict(tu=(16.12, 16.56), koi=(18.02, 18.42), aur=(20.15, 20.62))                                                # the old man breaks into every poster, lit by the same fire
def in_(n, t): return INS[n][0] <= t < INS[n][1]
def p_tu(t, i):
    """TU: molten letters, and the man who was just asked."""
    e = t - K["drop"]; n = i - int(np.ceil(K["drop"] * 30)); hit = float(np.exp(-max(0, e) / .16)); M = giant("TU"); Hh = np.clip(fire.heat("tu", n) * 1.12, 0, 1) * sm((XX - 2) / 40) * sm((W - 2 - XX) / 40); fl = 1 + .10 * wob(t, 8, 4)
    F1 = ramp(Hh, (0, "000000"), (.16, "220500"), (.34, "7a2000"), (.56, "f06a0a"), (.76, "ffb030"), (.92, "ffe39a"), (1, "fff8e0")); d = cv2.distanceTransform((M > .5).astype(np.uint8), cv2.DIST_L2, 5); q = np.clip(.62 + .42 * np.exp(-d / 26) + .5 * (fbm(W, H, 150, 61) - .5) + .45 * hit - .10 * np.clip((YY - 640) / 260, 0, 1), 0, 1); body = ramp(q, (0, "3a0c00"), (.35, "b04a04"), (.6, "ff9a1e"), (.8, "ffd06a"), (1, "fffbea")) * 1.05
    o = F1 * .8; k = M[..., None]; o = o * (1 - k) + body * k + F1 * k * .22; g = cv2.resize(cv2.GaussianBlur(cv2.resize(M, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 15), (W, H)); o = o + g[..., None] * hexc("ff7a18") * (.42 + .7 * hit) * fl
    if in_("tu", t): u = t - INS["tu"][0]; s = 3.0 + .5 * u; j = 26 * np.exp(-u / .05); im, a = cut("teller2", 17 + u * 24, 590, 410, s / 2, 560, 1150 + j); top, bot, gn, gm = -900, 9999, 1.35, .95
    else: s = 1.30 + push(t, K["drop"]); oy = 1130 + 60 * hit; im, a = cut("tears", 470 + max(0, e) * 24, 985, 385, s, 540, oy); top, bot, gn, gm = oy - 385 * s, 1690, 1.55, .82
    a = a * sm((YY - top - 6 + 46 * (fbm(W, H, 60, 63) - .5)) / 120)                                                  # the film frame cuts his hair off: let it dissolve into the glare
    w_ = np.clip(lum(clean(im)) ** gm * gn, 0, 1); w_ = np.clip(w_ + (w_ - cv2.GaussianBlur(w_, (0, 0), 40)) * .35, 0, 1) * (.72 + .22 * fl * sm((YY - 700) / 900)); man = w_[..., None] * lerp(hexc("ffc894"), hexc("fff0e2"), sm((YY - 700) / 500)[..., None]); man = man + rimlight(a, hexc("ff9a34"), (1.3 + 1.6 * hit) * fl); fade = (1 - sm((YY - bot + 330) / 330))[..., None]; al = np.clip((a - .15) / .7, 0, 1)[..., None]; o = o * (1 - al * fade) + man * al * fade
    o = sparks(o, max(0, e) + .3, 46, 500, 1500, "ff8a24", 21, up=700, size=2.6); return o + hexc("fff1d0") * .9 * float(np.exp(-max(0, e) / .045))
def inks(im, n, gain, gam, stops):
    """A photograph pulled through three inks."""
    l = np.clip(cv2.GaussianBlur(lum(clean(im)), (0, 0), .8) * gain, 0, 1) ** gam; l = l + (l - cv2.GaussianBlur(l, (0, 0), 12)) * .6 + (n - .5) * .13; return ramp(np.clip(l, 0, 1), *stops)
def poster(p, t, t0, word_, bg, ink, stops, seed=0, y=268, h=560, over=None):
    """A flat screen-print: paper, one huge word, him over it. p: (shot, frame, source point, zoom, where it lands, gain, gamma[, source height]). over: columns of the word that show through his dark hair."""
    e = t - t0; name, fr, src, s, at, gain, gam, hs = p; im, a = cut(name, fr, *src, s, *at); n = fbm(W, H, 5, 71 + seed, 2); dirt = fbm(W, H, 260, 75 + seed); tex = (1 - .10 * (dirt - .5) - .06 * (n - .5))[..., None]; paper = np.ones((H, W, 3), np.float32) * hexc(bg) * tex; o = paper.copy(); hit = float(np.exp(-max(0, e) / .07)); M = np.zeros((H, W), np.float32)
    if word_: M = giant(word_, y, h); M = cv2.warpAffine(M, cv2.getRotationMatrix2D((540, y + 220), 0, 1 + .10 * hit), (W, H)) * np.clip((n - .17) * 9, 0, 1); k = M[..., None]; o = o * (1 - k) + hexc(ink) * k
    al = np.clip((a - .35) / .3, 0, 1); low = at[1] + (hs - src[1]) * s; al = al * np.clip((low - 26 - YY + (dirt - .5) * 200 + (n - .5) * 90) / 22, 0, 1) if low < H + 60 else al; al = al[..., None]; o = o * (1 - al) + inks(im, n, gain, gam, stops) * al
    if over: x0, x1 = over; dark = np.clip((.30 - cv2.GaussianBlur(lum(im), (0, 0), 6) * gain) / .10, 0, 1); k = (M * al[..., 0] * dark * ((XX > x0) & (XX < x1)))[..., None]; o = o * (1 - k) + paper * k
    return o
RED3 = ((0, "110203"), (.10, "110203"), (.20, "7a0a08"), (.36, "d5160c"), (.50, "f7b79a"), (.72, "fff0dc"), (1, "fff8ee")); GRN3 = ((0, "0b0f02"), (.14, "0b0f02"), (.24, "4a5a06"), (.36, "a8c40c"), (.50, "d8f01c"), (.68, "f6ffb0"), (1, "fdfff0"))
def p_koi(t, i):
    e = max(0, t - K["koi"])
    if in_("koi", t): u = t - INS["koi"][0]; return poster(("faces", 100 + u * 24, (1000, 330), 2.36 + .25 * u, (560, 770 + 24 * np.exp(-u / .05)), 1.25, .95, 842), t, K["koi"], None, "d5160c", "110203", RED3, 1)
    return poster(("stern1", 60 + e * 24, (598, 420), 1.72 * (1 + push(t, K["koi"], .06)), (540, 1110), 1.45, .9, 1068), t, K["koi"], "KOI", "d5160c", "110203", RED3, 1)
def p_aur(t, i):
    e = max(0, t - K["aur"])
    if in_("aur", t): u = t - INS["aur"][0]; return poster(("kneel", 104 + u * 24, (1010, 250), 1.42 + .2 * u, (540, 985 + 24 * np.exp(-u / .05)), 1.5, .85, 842), t, K["aur"], "AUR", "d8f01c", "0b0f02", GRN3, 2)
    return poster(("grin", 70 + e * 24, (250, 500), 1.62 * (1 + push(t, K["aur"], .06)), (398, 1120), 1.75, .9, 1068), t, K["aur"], "AUR", "d8f01c", "0b0f02", GRN3, 2, over=(330, 700))
def p_hai(t, i):
    """HAI: the fire is over. Daylight, his own colours."""
    e = t - K["hai"]; s = 1.10 + push(t, K["hai"], .05); im, a = cut("smile", 58 + max(0, e) * 24, 912, 420, s, 540, 1130); hit = float(np.exp(-max(0, e) / .25)); x = daylight(im); bg = np.ones((H, W, 3), np.float32) * hexc("e9dcc4") * (1.02 - .16 * np.hypot((XX - 540) / 900, (YY - 700) / 1500))[..., None]; M = giant("HAI", 268, 560); g = cv2.GaussianBlur(M, (0, 0), 16)
    o = bg * (1 - .10 * g[..., None]); k = M[..., None]; o = o * (1 - k) + hexc("fffdf6") * k; low = 1 - sm((YY - 1500) / 300); sh = cv2.GaussianBlur(np.roll(a, (16, 14), (0, 1)), (0, 0), 18) * low; o = o * (1 - .28 * sh)[..., None]; al = (np.clip((a - .12) / .76, 0, 1) * low)[..., None]; o = o * (1 - al) + x * al; return o + hit * .25 * hexc("fff3dc")
def daylight(im, gain=1.0):
    """Take the green room out of the picture and let skin be skin."""
    x = np.clip(im * np.array([2.75, 1.08, .98], np.float32), 0, None); l = lum(x)[..., None]; x = l + (x - l) * .80; x = np.clip(x, 0, None) ** .80 * 1.42 * gain; return np.clip(F.soft(np.clip((x - .40) * 1.06 + .40, 0, None), .72), 0, 1)

P = [("drop", p_tu), ("koi", p_koi), ("aur", p_aur), ("hai", p_hai)]
SEED = {"koi": (300, 1500, .62), "aur": (820, 520, .56), "hai": (520, 1080, .74)}                                     # where it catches, and how long before the word
def posters(t, i):
    k = max(j for j, (n, _) in enumerate(P) if K[n] <= t + 1e-6 or j == 0); f = P[k][1](t, i)
    for n, nxt in P[k + 1:k + 2]:
        x, y, ln = SEED[n]; u = (t - (K[n] - ln)) / (ln + .16)
        if u > 0: f = burn(f, nxt(t, i), front(3 + k, x, y), -240 + 2100 * u ** 1.7, t, seed=k)
    if k:                                                                                                             # the last corners of the old sheet are still burning when the word lands
        n = P[k][0]; x, y, ln = SEED[n]; u = (t - (K[n] - ln)) / (ln + .16)
        if u < 1: f = burn(P[k - 1][1](t, i), f, front(3 + k - 1, x, y), -240 + 2100 * u ** 1.7, t, seed=k - 1)
    hot = 0 if k in (1, 2, 3) else 1; return finish(f, i, .30 if hot else .12, 1.0 if hot else .9, th=.6 if hot else .86)
