"""Scenes of SHUTTLE. First half: a badminton court, jersey letters, her early life. Second half: the same shuttlecock comes back as her films."""
from kit import *


def court(z=1.0, dy=0.0, col=COURT):
    """The floor seen from above, chalk lines."""
    f = wall(col, .5, .45, .06, .55)
    X = lambda x: 540 + (x - 540) * z
    Y = lambda y: 960 + (y - 960 + dy) * z
    for x in (110, 970): f = line(f, (X(x), -50), (X(x), H + 50), 9 * z)
    for x in (190, 890): f = line(f, (X(x), -50), (X(x), H + 50), 9 * z)
    for y in (560, 1360): f = line(f, (X(110), Y(y)), (X(970), Y(y)), 9 * z)
    f = line(f, (X(540), -50), (X(540), Y(560)), 9 * z); return line(f, (X(540), Y(1360)), (X(540), H + 50), 9 * z)


# ---------------------------------------------------------------- 0.0  before the films, there was this
def rush(t, i):
    f = court(1 + .10 * t, 26 * t)
    for w, a, y, k in (('BEFORE', .16, 350, 1.15), ('THE FILMS', .62, 655, 1.15)):
        u = float(out(a - .04, a + .20, t)); p = fit(w, 900, CHALK, 4, k=k)
        f = stamp(f, p, 540, y + 60 * (1 - u), 1 + .02 * t, u, shadow=.35)
    e = float(back(-.08, .22, t, 1.4)); f = put(f, '1_000', 540, 1935 + 900 * (1 - e), .47 + .02 * t, crop=(.06, 0, .94, 1), anchor=(.5, 1), shadow=.55, soft=40)
    n = min(57, i)
    if n > 0: f = cock(f, 'rush', n, shadow=.35)
    if t > 1.93: f = f * 0 + court(1.2, 50) * (1 - float(ss(1.93, 2.33, t))) * .9
    if 1.70 < t < 2.0: f = zoomblur(f, 540, 960, .10 * float(ss(1.70, 1.93, t)))
    return f


# ---------------------------------------------------------------- 2.3  five in the morning
def five(t, i):
    u = t - T['five']; dawn = float(ss(0, 1.4, u))
    sky = lerp(hexa('071018'), hexa('10222b'), dawn); low = lerp(hexa('0a1a18'), hexa('d9774a'), dawn * .8)
    f = np.broadcast_to((sky + (low - sky) * np.clip((yy() - 700) / 1300, 0, 1)[..., None] ** 1.6), (H, W, 3)).astype(np.float32).copy()
    e = float(back(.02, .30, u, 1.2)); p = fit('5:00', 1010, CHALK, -6, k=1.5)
    f = stamp(f, p, 540, 730 + 240 * (1 - e), 1 + .02 * u, min(1, u / .08), shadow=0)
    f = stamp(f, paint('IN THE MORNING', 74, CHALK, 10, wght=600), 540, 262, 1, float(ss(.30, .5, u)), shadow=.2)
    f = put(f, '1_001', 505, 1480 + 90 * (1 - float(out(0, .5, u))), 1.10 + .03 * u, crop=(.30, .30, .82, 1.0), shadow=.6, soft=40, grade=lambda c: np.clip(c * lerp(np.array([1.0, .85, .75], np.float32) * .62, np.array([.80, .92, 1.08], np.float32), dawn), 0, 1))
    n = int(np.clip(20 + (1 - u / 1.4) * 14, 14, 40)); c, m = shot('rush', n)                                 # the shuttle, high above her
    M = pose(540, 960, 800 - 30 * u, 470 + 260 * u * u, .55); return over(f, warp(c, M), warp(m, M))


# ---------------------------------------------------------------- 3.75  training. school. badminton, again
BOX = [('TRAINING', 3.82, '1_007', .62, .30, 1.0, ROSE), ('SCHOOL', 4.44, '2_032', .55, .22, 1.35, ROYAL), ('BADMINTON', 5.42, '1_000', .5, .30, 1.0, SAFF)]


def boxes(t, i):
    f = court(1.05, 0)
    again = t > 6.0
    for k, (w, a, n, cx, cy, z, col) in enumerate(BOX):
        u = t - a + .06
        if u < 0: continue
        e = float(out(0, .22, u, 4)); y = 330 + k * 600; hgt = 560
        if again and k == 2:
            continue
        im = card(pic(n), 940, hgt, cx, cy, z * (1.0 + .05 * min(u, 3)))
        g = mono(im); im = lerp(g, im, float(ss(.10, .35, u))) if k != 1 else im
        f = rect(f, im, 540 + (-1) ** k * 1100 * (1 - e), y, 1, 0, 1)
        p = paint(w, 176 if k < 2 else 168, CHALK, 2)
        f = stamp(f, p, 100 if k != 1 else 980, y + hgt / 2 - 96, 1, float(ss(.04, .16, u)), anchor=(0 if k != 1 else 1, .5), shadow=.9, soft=22)
    if again:                                                                     # the third box takes the whole court
        u = t - 6.0; e = float(out(0, .26, u, 4))
        w, h = int(lerp(940, W + 12, e)), int(lerp(560, H + 12, e)); im = card(pic('1_000'), w, h, .5, .3, 1.0 + .02 * u)
        f = rect(f, im, 540, lerp(1530, 960, e), shadow=.4)
        for j, (q, y) in enumerate(((.42, 1690), (.24, 1190), (.06, 1440))): f = stamp(f, paint('AGAIN.', 330, CHALK, 0), 540 + 700 * (1 - float(out(q, q + .16, u, 4))) * (-1) ** j, y, 1, float(ss(q, q + .05, u)) * (1 if j == 2 else .38), shadow=.95 if j == 2 else .3, soft=34)
        f = fly(f, t, 5.97, (-300, 1500), (1400, 420), .26, .9)
    return f


# ---------------------------------------------------------------- 7.15  her father
def father(t, i):
    u = t - T['father']; f = wall(hexa('2a1440'), .5, .4, .25, .8)
    y = [1974, 1977, 1979, 1980][int(np.clip((t - 8.15) / .13, 0, 3))]                                       # a scoreboard that stops on his year
    if t > 8.1:
        p = fit(str(y), 860, hexa('f3c6d8'), -4, k=1.0); f = stamp(f, p, 540, 492, 1, 1, shadow=0)
    e = float(out(0, .5, u, 4)); f = rect(f, card(pic('2_020'), 700, 780, .5, .26, 1.0 + .02 * u), 540, 1010 + 1100 * (1 - e), 1, -3 + 8 * (1 - e), edge=22, shadow=.7, soft=34)
    for w, a, q, s in (('FIRST INDIAN TO WIN', 8.05, 1490, 108), ('THE ALL ENGLAND', 8.92, 1600, 132)):
        f = stamp(f, paint(w, s, CHALK, 3, wght=800), 540, q, 1, float(ss(a, a + .16, t)), wipe=float(ss(a, a + .35, t)), shadow=.6)
    return stamp(f, paint('HER FATHER, PRAKASH PADUKONE', 46, CHALK, 5, wght=600), 540, 222, 1, float(ss(7.35, 7.6, t)), shadow=.5)


# ---------------------------------------------------------------- 10.05  national level
def national(t, i):
    u = t - T['national']; im = card(pic('1_009'), W, H, .55, .5, 1.0 + .03 * u)
    f = im * .96
    e = float(out(0, .20, u, 4)); f = slide(f, 260 * (1 - e), 0) if e < .98 else f
    f = f * (1 - .72 * np.clip((yy() - 1230) / 340, 0, 1))[..., None]
    f = stamp(f, fit('NATIONAL', 940, CHALK, 0, k=1.25), 540, 1330, 1, float(ss(10.78, 10.9, t)), shadow=.7)
    f = fly(f, t, 11.14, (430, 850), (-420, 250), .62, .62, 260)
    return stamp(f, paint('LEVEL', 150, CHALK, 60), 540, 1560, 1, float(ss(11.05, 11.18, t)), shadow=.7)


# ---------------------------------------------------------------- 11.95  then she let it drop
def fall(t, i):
    u = t - T['fall']; f = wall(hexa('0c3626'), .5, .30, .05, 1.0) * float(1 - .35 * ss(.4, 1.6, u))
    n = int(np.clip(round((t - 12.0) * 30), 0, 61))
    hit = 12.98                                                                   # the cork reaches the word
    dy = 1100 * float(inn(hit, hit + .62, t, 2)); rot = 9 * float(ss(hit, hit + .5, t))
    f = stamp(f, paint('THEN SHE LET IT', 96, CHALK, 8, wght=600), 540, 940, 1, float(ss(12.10, 12.3, t) * (1 - ss(12.9, 13.1, t))), shadow=.2)
    q = .985 if hit < t < hit + .07 else 1
    f = stamp(f, fit('DROP', 960, CHALK, 0, k=1.35), 540, 1330 + dy, q, float(ss(12.55, 12.68, t)), rot, shadow=.3)
    return cock(f, 'fall', n, shadow=.3)


# ---------------------------------------------------------------- 13.95  ten thousand rupees, for photographs
SHOTS = [('5_091', .5, .35), ('5_085', .5, .32), ('5_094', .5, .35), ('5_107', .5, .35)]


def money(t, i):
    u = t - T['money']; f = wall(hexa('e9dfc6'), .5, .4, .04, .35)
    a = 14.40; v = int(10000 * float(out(a, a + .75, t, 4)) + .5)
    if t > a:
        p = fit('₹10,000', 960, INK, 0, k=1.7) if v >= 10000 else paint(f'{v:,}', 330, INK, 0)
        k = 1 + .06 * math.exp(-max(0, t - 15.15) * 14) * (t > 15.15); f = stamp(f, p, 540, 500, k, float(ss(a, a + .1, t)), shadow=0)
    f = stamp(f, paint('SHE BORROWED', 120, hexa('9a1c3c'), 3, wght=800), 540, 500, 1 + .05 * u, float(ss(14.12, 14.22, t) * (1 - ss(14.38, 14.42, t))), shadow=0)
    f = stamp(f, paint('BORROWED FROM HER MOTHER', 82, hexa('9a1c3c'), 3, wght=700), 540, 825, 1, float(ss(15.75, 15.95, t)), shadow=0)
    for k in range(4):                                                            # empty prints first; at the word they become her
        v = t - (14.95 + .22 * k)
        if v > 0:
            e = float(out(0, .18, v, 3)); g = np.full((700, 560, 3), .30 + .05 * k, np.float32) * np.array([.92, .97, 1.0], np.float32)
            f = rect(f, g, 540 + (60, -50, 40, -20)[k], 1285 + 900 * (1 - e) + (15, -15, 0, 10)[k], 1, (9, -6, 4, -9)[k] + 14 * (1 - e) - 1.5 * v * (-1) ** k, shadow=.4, edge=20)
    if t > 16.42:                                                                 # the photographs land on the money
        for k, (n, cx, cy) in enumerate(SHOTS):
            v = t - (16.42 + .15 * k)
            if v <= 0: continue
            e = float(out(0, .16, v, 3)); im = card(pic(n), 560, 700, cx, cy, 1.0); im = mono(im)
            f = rect(f, im, 540 + (-70, 60, -30, 20)[k], 1285 + (20, -20, 25, 0)[k], lerp(1.4, 1.0, e) * (1 + .03 * v), (-8, 6, -3, 2)[k] - 3 * v * (-1) ** k + 10 * (1 - e) * (-1) ** k, min(1, v / .05), shadow=.45, edge=20)
    return f


# ---------------------------------------------------------------- 17.05  one day, i'll make you proud
def girl(t, i):
    u = t - T['girl']; rushin = float(inn(19.55, T['bloom'], t, 3)); f = wall(hexa('0b2a5c'), .5, .38, .20, .8)
    z = lerp(.64, .75, u / 3.2) * (1 + 2.0 * rushin)
    f = feathers(f, t, 4, 7, .55, .8)
    f = put(f, '2_031', 540, lerp(1960, 1500, rushin), z, anchor=(.5, lerp(1.0, .62, rushin)), shadow=.5, soft=50)
    k = (1 - rushin) ** 3
    f = f * (1 - .78 * k * np.clip((yy() - 1230) / 360, 0, 1))[..., None]
    f = stamp(f, paint('“ONE DAY,', 150, CHALK, 2, wght=700), 540, 330, 1, float(ss(18.20, 18.4, t)) * k, shadow=.4)
    for w, a, y in (('I’LL MAKE', 18.72, 1370), ('YOU PROUD.”', 19.02, 1530)):
        f = stamp(f, paint(w, 190, CHALK, 0), 540, y, 1, float(ss(a, a + .12, t)) * k, shadow=.6)
    return zoomblur(f, 540, 860, .22 * rushin) if rushin > .02 else f


# ================================================================ 20.21  the night of her first film
def lyric(f, words, t, y, size, col=CREAM, x=540, lead=1.02, sh=.75):
    """[(text, second it is sung)], one under the other."""
    for k, (w, a) in enumerate(words):
        u = float(back(a - .04, a + .22, t, 1.6)); f = stamp(f, paint(w, size, col, 0, ROZHA), x, y + k * size * lead, max(.01, .7 + .3 * u), float(ss(a - .04, a + .08, t)), shadow=sh, soft=22)
    return f


def bloom(t, i):
    u = t - T['bloom']; n = int(np.clip(round(u * 30), 0, 83)); f = wall(ROSE, .5, .5, .20, .9)
    r = (np.arctan2(yy() - 960, xx() - 540) / (2 * np.pi) * 16 + u * .5) % 1                                    # rays behind the feathers, like a film poster of the 70s
    f = f * (1 - .16 * ss(.48, .52, r) * (1 - ss(.96, 1.0, r)))[..., None]
    dive = float(inn(23.45, T['lucky'], t, 2.6)); Z = (1 + .025 * math.sin(u * 6.6) * (u > .8)) * (1 + 3.4 * dive); M = pose(540, 960, 540, 960, Z, -13 * u)
    c, m = shot('bloom', n); c, m = warp(c * m[..., None], M), warp(m, M); sh = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (W // 4, H // 4)), (0, 0), 9), (W, H)); f = f * (1 - .4 * np.roll(sh, 30, 0))[..., None]; f = f * (1 - m)[..., None] + c
    f = feathers(f, t, 8, 6, .8, .7); e = float(back(.30, .75, u, 1.3))
    if u > .30:
        R = 206 * e * Z; m = ellipse(540, 960, R, R, 0, (W, H), 1.2); rim = ellipse(540, 960, R + 12, R + 12, 0, (W, H), 1.2)
        im = pic('3_053'); s = lerp(1.0, .94, min(1, u / 3)) * 560 / im.shape[0] * Z
        p = warp(im, pose(.50 * im.shape[1], .42 * im.shape[0], 540, 960, s), border=cv2.BORDER_REPLICATE); f = over(f, np.broadcast_to(CREAM, f.shape), rim); f = over(f, p, m)
    f = f + (blob(540, 960, 1000, p=1.2) * .9 * math.exp(-u * 9))[..., None] * CREAM
    f = lyric(f, [('aayi aisi raat', 20.30)], t, 300, 150) if dive < .02 else f; f = lyric(f, [('hai jo', 21.6)], t, 1560, 150) if dive < .02 else f
    return zoomblur(f, 540, 960, .16 * dive) if dive > .02 else f


# ---------------------------------------------------------------- 23.95  bahut khushnaseeb hai: one film per beat, one colour per film
FILMS = [(23.95, '3_048', TEAL, 'OM SHANTI OM', '2007'), (25.10, '7_131', SAFF, 'YEH JAWAANI HAI DEEWANI', '2013'), (26.20, '7_145', hexa('1d6b3a'), 'CHENNAI EXPRESS', '2013'), (27.30, '4_079', hexa('d8a13a'), 'BAJIRAO MASTANI', '2015')]


def fan(f, x, y, r, rot, col, a=.9):
    """The skirt of the shuttlecock as a flat fan behind her."""
    m = np.zeros((H, W), np.uint8)
    for k in range(16):
        q = math.radians(rot + 22.5 * k); c, s = math.cos(q), math.sin(q); w = r * .165
        P = [(r * .30, 0), (r * .55, -w * .7), (r * .92, -w), (r, 0), (r * .92, w), (r * .55, w * .7)]
        cv2.fillPoly(m, [np.int32([[(x + (p * c - v * s)) * 8, (y + (p * s + v * c)) * 8] for p, v in P])], 255, cv2.LINE_AA, 3)
    return over(f, np.broadcast_to(col, f.shape), m.astype(np.float32) / 255 * a)


def lucky(t, i):
    k = max(j for j, q in enumerate(FILMS) if t >= q[0] - 1e-4); a, n, col, name, year = FILMS[k]; u = t - a
    f = wall(col, .5, .45, .22, .85); e = float(back(0, .28, u, 1.3))
    f = fan(f, 540, 900, 760 * (.6 + .4 * e), -14 * u + 50 * (1 - e), np.clip(col * 1.0 + .20, 0, 1))
    y = dict(zip(('3_048', '7_131', '7_145', '4_079'), ((1935, .72, (0, 0, 1, 1)), (1960, .92, (0, 0, 1, 1)), (1960, .935, (0, 0, 1, 1)), (1085, .60, (0, 0, 1, 1)))))[n]
    bottom = y[0] > 1500
    f = feathers(f, t, 11, 9, .95)
    X, Y, Z, Q = 540 + 14 * math.sin(2.2 * u), y[0] + 160 * (1 - e), y[1] * (.90 + .10 * e) * (1 + .055 * u + .022 * math.exp(-max(0, u - .55) * 9) * (u > .55)), (-1) ** k * (4 * (1 - e) - 1.2 * u)
    f = echo(f, n, X, Y, Z, Q, (.5, 1 if bottom else .5), [CREAM, np.clip(col * .55, 0, 1)], float(back(.04, .34, u, 1.5)) * (1 - .25 * u))
    f = put(f, n, X, Y, Z, rot=Q, crop=y[2], anchor=(.5, 1 if bottom else .5), shadow=.55, soft=34)
    f = f * (1 - .70 * np.clip((yy() - 1330) / 300, 0, 1))[..., None]
    f = lyric(f, [(('bahut', 'khush', 'naseeb', 'hai')[k], a)], t, 1440, 260)
    for j in range(1, 4): f = fly(f, t, FILMS[j][0] - .13, *(((-350, 1250), (1430, 500)), ((1430, 1300), (-350, 420)), ((-350, 480), (1430, 1350)))[j - 1], .27, 1.15)
    f = fly(f, t, 28.27, (1430, 1500), (-350, 500), .27, 1.15)
    return stamp(f, paint(f'{name}  {year}', 54, CREAM, 6, wght=700), 540, 1600, 1, float(ss(.05, .2, u)), shadow=.6)


# ---------------------------------------------------------------- 28.40  chaahe jise door se duniya: the world, from far away
def world(t, i):
    u = t - T['world']; f = wall(RED, .5, .55, .10, .8); k = t >= 30.30
    n, cx, cy = (('6_113', .5, .5), ('6_121', .47, .5))[k]; v = u if not k else t - 30.30; e = float(out(0, .45, v, 4))
    im = card(pic(n), W, H, cx, cy, lerp(1.30, 1.0, e) * (1 + .045 * v)); g = mono(im, hexa('f0b0a8') * .72, 1.15)
    m = card(np.repeat(cut(n)[1][..., None], 3, 2), W, H, cx, cy, lerp(1.30, 1.0, e) * (1 + .045 * v))[..., :1]                    # the world loses its colour, she keeps hers
    g = feathers(g, t, 21, 8, .9, .9); f = g * (1 - m) + im * m; q = np.random.default_rng(5 + k)
    for j in range(20):                                                            # photographers, small lights, never the whole frame
        a = q.uniform(.05, 1.85); x = q.choice([q.uniform(40, 250), q.uniform(830, 1040)]); f = star(f, x, q.uniform(330, 900), q.uniform(90, 190), .9 * math.exp(-max(0, v - a) * 9) * (v > a), CREAM, 20)
    f = f * (1 - .62 * np.clip((yy() - 1300) / 300, 0, 1))[..., None] * (1 - .50 * np.clip((420 - yy()) / 300, 0, 1))[..., None]
    f = fly(f, t, 28.27, (1430, 1500), (-350, 500), .27, 1.15); f = fly(f, t, 30.17, (-350, 1300), (1430, 420), .27, 1.15)
    if not k: return lyric(f, [('chaahe jise', 28.45)], t, 1470, 180)
    return lyric(f, [('door se', 30.30), ('duniya', 30.75)], t, 1390, 180)


# ---------------------------------------------------------------- 32.23  woh mere kareeb hai
def near(t, i):
    u = t - T['near']; im = mono(pic('5_088'), None, 1.05); back_ = float(ss(35.05, 35.6, t))
    f = card(im, W, H, .5, .45, 1.10 - .03 * u) * .95
    f = f * (1 - .85 * np.clip((yy() - 1180) / 420, 0, 1))[..., None]
    f = feathers(f, t, 33, 8, .85, .8, (600, 620, 430))
    f = lyric(f, [('woh mere kareeb hai', 32.25)], t, 1300, 96, sh=.6)
    f = stamp(f, paint('HAPPY BIRTHDAY, DEEPIKA', 78, CHALK, 5, wght=700), 540, 1450, 1, float(ss(33.3, 33.6, t)), wipe=float(ss(33.3, 33.8, t)), shadow=.5)
    f = stamp(f, paint('5 JANUARY', 50, CHALK, 14, wght=500), 540, 1535, 1, float(ss(33.7, 34.0, t)), shadow=.4)
    f = stamp(f, paint('FORMA', 44, CHALK, 26, wght=600), 540, 1640, 1, float(ss(34.1, 34.5, t)), shadow=.3)
    return f * (1 - back_) + court(1, 0) * back_
