"""Still posts: black-and-white star, one sheet of coloured glass over half the face, one line.

    python posts/blocks.py <folder with big/*.png and eyes.json> <out folder> [name ...]

big/ holds the upscaled photos, eyes.json the eye, forehead and chin points of the small ones."""
import json, os, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
CONF = json.load(open(HERE + '/blocks.json'))
EYES = json.load(open(SRC + '/eyes.json'))
FONT = os.environ.get('FONT', os.path.expanduser('~/.local/share/fonts/andar/sofia.ttf'))
AXIS = os.environ.get('AXIS', '900')
os.makedirs(OUT, exist_ok=True)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def lin(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def crop(a, e, c):
    """Put the eyes where the layout wants them; never show past the edge of the photo."""
    k = a.shape[1] / e['w']
    mid = np.array([(e['eL'][0] + e['eR'][0]) / 2, (e['eL'][1] + e['eR'][1]) / 2]) * k
    fh = np.hypot(e['chin'][0] - e['top'][0], e['chin'][1] - e['top'][1]) * k
    t_, b_ = [q * a.shape[0] for q in c.get('cut', (0, 0))]        # black bars in the photo
    s = max(c['face'] * H / fh, W / a.shape[1], H / (a.shape[0] - t_ - b_))
    x = np.clip(mid[0] * s - c['eyes'][0] * W, 0, a.shape[1] * s - W)
    y = np.clip(mid[1] * s - c['eyes'][1] * H, t_ * s, (a.shape[0] - b_) * s - H)
    M = np.float32([[s, 0, -x], [0, s, -y]])
    im = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    q = lambda p: (np.array(p) * k * s - (x, y))
    return im, {n: q(e[n]) for n in ('eL', 'eR', 'top', 'chin', 'l', 'r')}, s


def grey(im, c):
    b, g, r = [im[..., i].astype(np.float32) / 255 for i in range(3)]
    v = .50 * r + .40 * g + .10 * b
    lo, hi = np.percentile(v, (1.0, 99.4))
    v = np.clip((v - lo) / (hi - lo), 0, 1)
    v = v ** c.get('gamma', 1.0)
    v = v + .16 * (v * v * (3 - 2 * v) - v) * 2                  # contrast
    loc = cv2.GaussianBlur(v, (0, 0), 24)
    v = v + .18 * (v - loc)                                      # depth in the face
    v = v + .10 * cv2.GaussianBlur(np.clip(v - .62, 0, 1), (0, 0), 16)
    return np.clip(.028 + v * .90, 0, 1)


def text(im, lines, x, y, size, pitch, col=(1, 1, 1)):
    """x, y: left edge and base line of the last line."""
    ss = 3
    f = ImageFont.truetype(FONT, int(size * ss))
    if AXIS:
        try:
            f.set_variation_by_axes([int(AXIS)])
        except Exception:
            pass
    m = Image.new('L', (W * ss, H * ss), 0)
    d = ImageDraw.Draw(m)
    wd = []
    for i, t in enumerate(reversed(lines)):
        cx = x * ss
        for part in __import__('re').split('(J)', t):            # this font hangs its J below the line
            if part == 'J':
                fj = ImageFont.truetype(FONT, int(size * ss * .826))
                try:
                    fj.set_variation_by_axes([int(AXIS)])
                except Exception:
                    pass
                d.text((cx, (y - i * pitch - size * .115) * ss), 'J', font=fj, fill=255, anchor='ls')
                cx += d.textlength('J', font=fj) + 2 * ss
            elif part:
                d.text((cx, (y - i * pitch) * ss), part, font=f, fill=255, anchor='ls', features=['kern'])
                cx += d.textlength(part, font=f)
        wd.append(cx / ss - x)
    m = np.asarray(m.resize((W, H), Image.LANCZOS), np.float32) / 255
    sh = cv2.GaussianBlur(m, (0, 0), 14)
    im *= (1 - .55 * np.clip(sh * 1.2, 0, 1))[..., None]
    im[:] = im * (1 - m[..., None]) + np.array(col, np.float32) * m[..., None]
    return max(wd)


def make(name):
    c = CONF[name]
    a = cv2.imread(f"{SRC}/big/{c['img']}.png")
    im, p, s = crop(a, EYES[c['img']], c)
    v = grey(im, c)
    if c.get('grow'):
        pass
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # darker towards the words, and a little at the top
    n = len(c['text'])
    top = H - 70 - n * 100 - 120
    if 'x' in c:
        xx = np.abs(xx - W)                                      # words on the right: shade that side
    g = np.clip((yy - top) / 420, 0, 1)
    g = g * g * (3 - 2 * g)
    side = np.clip(1.25 - xx / (W * .95), .35, 1)
    v = v * (1 - c.get('shade', .72) * g * side) * (1 - .22 * np.clip(1 - yy / 260, 0, 1))
    rng = np.random.default_rng(7)
    grain = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .75) * 1.7
    v = np.clip(v + grain * .020 * (.5 + v), 0, 1)
    out = np.stack([v * 1.0, v * .985, v * .955], -1)
    if c.get('stone'):                                          # the one real colour in the photo: his turquoise
        hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
        m = ((hsv[..., 0] > 84) & (hsv[..., 0] < 112) & (hsv[..., 1] > 95)).astype(np.float32)
        m[:, int(W * .22):] = 0
        m[:int(H * .35)] = 0
        k_, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5))).astype(np.uint8))
        full = [st[i, 4] / (st[i, 2] * st[i, 3]) * min(st[i, 4], 3000) for i in range(1, k_)]
        m = (lab == 1 + int(np.argmax(full))).astype(np.float32)   # the stone is the one solid oval
        m = cv2.GaussianBlur(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9))), (0, 0), 1.3)[..., None]
        g3 = im[..., 1:2].astype(np.float32) / 255
        out = out * (1 - m) + m * np.clip(rgb(c['color']) * (.35 + 1.0 * g3) + .25 * np.clip(g3 - .7, 0, 1), 0, 1)
    # the glass: everything under it is a touch bigger, and dyed
    mid = (p['eL'] + p['eR']) / 2
    nose = (p['l'] + p['r']) / 2 * .25 + mid * .75
    fh = np.hypot(*(p['chin'] - p['top']))
    if c.get('block'):
        x0, y0, bw, bh = [q * k for q, k in zip(c['block'], (W, H, W, H))]
    else:
        x0 = nose[0] + c.get('dx', 0)
        y0 = mid[1] - fh * .62
        bw, bh = max(300, fh * .62), max(520, fh * 1.42)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x0 + bw), min(H, y0 + bh)
    size, pitch = c.get('size', 124), c.get('pitch', 102)
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([int(AXIS or 900)])
    tx = c.get('x', 46)
    for i, t_ in enumerate(reversed(c['text'])):                  # the glass stops before it touches a line
        if tx + f.getlength(t_) > x0 - 10 and tx < x1:
            y1 = min(y1, H - 58 - i * pitch - size * .655 - 26)
    x0, y0, x1, y1 = [int(round(q)) for q in (x0, y0, x1, y1)]
    cx, cy, z = (x0 + x1) / 2, (y0 + y1) / 2, 1.03
    M = np.float32([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]])
    q = cv2.warpAffine(v, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)[y0:y1, x0:x1]
    col = rgb(c['color'])
    t = np.clip(q, 0, 1)[..., None]
    deep, light = col * .16, 1 - (1 - col) * .52
    dye = np.where(t < .5, deep + (col * .80 - deep) * (t * 2), col * .80 + (light - col * .80) * (t * 2 - 1))
    k = c.get('dye', .80)
    pane = t * (1 - k) * np.array([1, .985, .955]) + dye * k
    if c.get('colour'):                                         # let the real colours through
        real = cv2.warpAffine(im, M, (W, H), borderMode=cv2.BORDER_REPLICATE)[y0:y1, x0:x1, ::-1].astype(np.float32) / 255
        pane = real
    pane[:3] += .10; pane[:, :3] += .07                           # light on the edge of the glass
    out[y0:y1, x0:x1] = pane
    sh = np.zeros((H, W), np.float32); sh[y0:y1, x0:x1] = 1
    ring = np.clip(cv2.GaussianBlur(np.roll(np.roll(sh, 7, 0), 5, 1), (0, 0), 11) - sh, 0, 1)
    out *= (1 - .38 * ring)[..., None]
    out = np.clip(out, 0, 1)
    wd = text(out, c['text'], c.get('x', 46), H - 58, size, pitch)
    # the signature sits on the glass
    f = ImageFont.truetype(os.path.expanduser('~/.local/share/fonts/andar/sofia.ttf'), 27)
    try:
        f.set_variation_by_axes([700])
    except Exception:
        pass
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    xx_ = x0 + 16 if c.get('sig') != 'r' else x1 - 16 + 7 - sum(d.textlength(ch, font=f) + 7 for ch in 'FORMA')
    sx = int(xx_)
    for ch in 'FORMA':
        d.text((xx_, y1 - 15), ch, font=f, fill=235, anchor='ls')
        xx_ += d.textlength(ch, font=f) + 7
    m = np.asarray(m, np.float32)[..., None] / 255
    under = out[y1 - 34:y1 - 15, sx:int(xx_)].mean()        # light glass gets a dark signature
    out = out * (1 - m) + m * (.08 if under > .55 else 1.0)
    cv2.imwrite(f'{OUT}/{name}.png', np.uint8(np.clip(out, 0, 1) * 255 + .5)[..., ::-1])
    print(name, 'scale %.2f' % s, 'block', x0, y0, x1, y1, 'text', round(wd), 'chin', round(p['chin'][1]), flush=True)


if __name__ == '__main__':
    for n in (sys.argv[3:] or [k for k in CONF if k != '_']):
        make(n)
