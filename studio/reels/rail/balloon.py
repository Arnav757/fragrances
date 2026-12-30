"""Prepares the red balloon: cuts it out of the frame in which he holds it up, and follows it until it has left the picture.

    python studio/reels/rail/balloon.py work/masaan <shot> <frame with the whole balloon> <first> <last>        writes clips/<shot>/balloon.png and balloon.json (dx, dy of the balloon at every frame, in pixels of the recording)
"""
import json, sys
from pathlib import Path
import cv2, numpy as np
D = Path(sys.argv[1]).resolve() / "clips" / sys.argv[2]; F0, A, Z = (int(v) for v in sys.argv[3:6]); rd = lambda i: cv2.imread(str(D / f"u{i:04d}.jpg"))
def red(im):
    f = cv2.GaussianBlur(im, (0, 0), .8).astype(np.float32); b, g, r = f[..., 0], f[..., 1], f[..., 2]; return ((r > 2.5 * np.maximum(g, b)) & (r > 30)).astype(np.uint8)
im = rd(F0); h, w = im.shape[:2]; q = w / 588; m = red(im); m[:, :int(268 * q)] = 0; m[:, int(400 * q):] = 0; m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(9 * q) | 1,) * 2)); n, L, st, ce = cv2.connectedComponentsWithStats(m); k = 1 + int(np.argmax(st[1:, 4])); m = (L == k).astype(np.uint8); cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); m = cv2.drawContours(np.zeros_like(m), [max(cs, key=cv2.contourArea)], -1, 1, -1)
m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.6 * q) > .5).astype(np.uint8); x, y, bw, bh = cv2.boundingRect(m); print("balloon", x, y, bw, bh)
T = m.astype(np.float32); O = {}
def follow(order):
    dx = dy = 0
    for i in order:
        R = cv2.GaussianBlur(red(rd(i)).astype(np.float32), (0, 0), 1.0); best = (-1, 0, 0); s = 1 if order[-1] >= order[0] else -1
        for vy in range(int(dy - (16 if s > 0 else 5) * q), int(dy + (5 if s > 0 else 16) * q)):
            for vx in range(int(dx - 5 * q), int(dx + 6 * q)):
                a0, a1, b0, b1 = y + vy, y + vy + bh, x + vx, x + vx + bw; c0 = max(0, -a0)
                if a1 <= 2 or a1 > h: continue
                t = T[y + c0:y + bh, x:x + bw]; r = R[a0 + c0:a1, b0:b1]
                if t.shape != r.shape: continue
                v = (t * r).sum() / (t.sum() + .35 * r.sum() + 1 - .35 * (t * r).sum()) - .0006 * (R[a0 + c0:a1, max(0, b0 - 4):b0].sum() + R[a0 + c0:a1, b1:b1 + 4].sum()) / q
                if v > best[0]: best = (v, vx, vy)
        v, dx, dy = best; O[i] = [dx, dy, round(float(v), 3)]
follow(list(range(F0, Z + 1))); follow(list(range(F0, A - 1, -1)))
json.dump(dict(box=[x, y, bw, bh], frame=F0, size=[w, h], track=O), open(D / "balloon.json", "w")); P = 6; a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .7 * q)[max(0, y - P):y + bh + P, x - P:x + bw + P]; g = im[max(0, y - P):y + bh + P, x - P:x + bw + P]; g = cv2.inpaint(g, ((a < .85)).astype(np.uint8), 5, cv2.INPAINT_TELEA); cv2.imwrite(str(D / "balloon.png"), np.dstack([g, (a * 255).astype(np.uint8)]))
print({i: O[i] for i in range(A, Z + 1, 3)})
