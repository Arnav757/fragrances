"""The veins of the stone and the pieces it breaks into. Both come from the same web of
lines, so the stone breaks along its own veins. Writes work/feroza/tex/web.npz.

    ~/.venvs/blender/bin/python reels/feroza/veins.py work/feroza/tex/web.npz [seed]"""
import sys
import numpy as np, cv2
from scipy.spatial import Voronoi, Delaunay
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import gaussian_filter

A, B = 1.35, .92
out, seed = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 11
rng = np.random.default_rng(seed)

# points, spread evenly but not in rows
pts = []
while len(pts) < 64:
    p = rng.uniform((-A * 1.25, -B * 1.3), (A * 1.25, B * 1.3))
    if all(np.hypot(*(p - q)) > .25 for q in pts):
        pts.append(p)
pts = np.array(pts)
ring = np.array([(3.4 * np.cos(a), 3.0 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 30, endpoint=False)])
V = Voronoi(np.vstack([pts, ring]))
N = len(pts)


def wander(p, q, k):
    """A line from p to q that does not run straight; always the same for the same k."""
    r = np.random.default_rng(seed * 1000 + k)
    L = [np.array(p), np.array(q)]
    amp = .17 * np.hypot(*(np.array(q) - p))
    for _ in range(6):
        M = []
        for a, b in zip(L[:-1], L[1:]):
            d = b - a
            M += [a, (a + b) / 2 + np.array([-d[1], d[0]]) / (np.hypot(*d) + 1e-9) * r.normal(0, amp)]
        L = M + [L[-1]]
        amp *= .52
    return np.array(L)


edges = []                      # (cell a, cell b, polyline, vertex ids)
for k, ((a, b), rv) in enumerate(zip(V.ridge_points, V.ridge_vertices)):
    if -1 in rv or (a >= N and b >= N):
        continue
    edges.append((a, b, wander(V.vertices[rv[0]], V.vertices[rv[1]], k), tuple(rv)))

# ---- cells join into pieces
target = 15
group = np.arange(N + len(ring))
size = np.array([1.0] * N + [1e9] * len(ring))


def find(i):
    while group[i] != i:
        i = group[i]
    return i


order = rng.permutation(len(edges))
while len({find(i) for i in range(N)}) > target:
    best = None
    for e in order:
        a, b = find(edges[e][0]), find(edges[e][1])
        if a == b or a >= N or b >= N:
            continue
        s = size[a] + size[b] + rng.uniform(0, 2.2)
        if best is None or s < best[0]:
            best = (s, a, b)
    if best is None:
        break
    _, a, b = best
    group[b] = a
    size[a] += size[b]
main = [find(e[0]) != find(e[1]) for e in edges]            # lines the stone breaks along

# ---- growth: time along the web from the places that were hit
hits = np.array([(-.52, .30), (.62, -.28), (.10, .56), (-.78, -.30), (.88, .30)])
start = np.array([0, .10, .22, .30, .38])
nv = len(V.vertices)
I, J, W = [], [], []
for (a, b, pl, rv), mn in zip(edges, main):
    l = np.hypot(*np.diff(pl, axis=0).T).sum() * (1 if mn else 1.7) * rng.uniform(.7, 1.4)
    I += [rv[0], rv[1]]; J += [rv[1], rv[0]]; W += [l, l]
G = coo_matrix((W, (I, J)), (nv, nv)).tocsr()
T = np.full(nv, 9.0)
for h, s in zip(hits, start):
    i = np.argmin(np.hypot(*(V.vertices - h).T))
    T = np.minimum(T, s + dijkstra(G, indices=i) * .36)
inside = (V.vertices[:, 0] / A) ** 2 + (V.vertices[:, 1] / B) ** 2 < 1
T = T / np.percentile(T[inside & (T < 9)], 97) * .93

H_, W_ = 1636, 2400
R = np.zeros((H_, W_), np.float32)
Tm = np.full((H_, W_), 2.0, np.float32)


def px(p):
    return ((p[0] / (2 * A) + .5) * W_, (.5 - p[1] / (2 * B)) * H_)


def stroke(pl, t0, t1, w, depth):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pl, axis=0).T))]
    n = max(4, int(d[-1] / .0016))
    s = np.linspace(0, d[-1], n)
    x, y = np.interp(s, d, pl[:, 0]), np.interp(s, d, pl[:, 1])
    ns = np.interp(np.arange(n), np.linspace(0, n, max(4, n // 26)), rng.uniform(.35, 1.45, max(4, n // 26)))
    for i in range(n):
        cx, cy = px((x[i], y[i]))
        r = w * ns[i]
        q = int(np.ceil(r + 2))
        x0, y0 = int(cx) - q, int(cy) - q
        if x0 < 0 or y0 < 0 or x0 + 2 * q + 1 >= W_ or y0 + 2 * q + 1 >= H_:
            continue
        yy, xx = np.mgrid[y0:y0 + 2 * q + 1, x0:x0 + 2 * q + 1]
        c = np.clip((r - np.hypot(xx - cx, yy - cy)) / 1.6 + .5, 0, 1) * depth
        sl = np.s_[y0:y0 + 2 * q + 1, x0:x0 + 2 * q + 1]
        up = c > R[sl]
        R[sl] = np.where(up, c, R[sl])
        Tm[sl] = np.where(up | ((c > .02) & (Tm[sl] > 1.5)), t0 + (t1 - t0) * i / n, Tm[sl])


for (a, b, pl, rv), mn in zip(edges, main):
    if not mn and rng.random() < .30:
        continue
    t0, t1 = T[rv[0]], T[rv[1]]
    if t0 > t1:
        pl, t0, t1 = pl[::-1], t1, t0
    stroke(pl, t0, max(t1, t0 + .05), rng.uniform(4.2, 8.5) if mn else rng.uniform(1.7, 4.0), 1.0 if mn else .86)
    for _ in range(rng.integers(0, 3)):                     # thin side roots that stop short
        i = rng.integers(5, len(pl) - 5)
        ang = rng.uniform(0, 2 * np.pi)
        q = pl[i] + np.array([np.cos(ang), np.sin(ang)]) * rng.uniform(.05, .16)
        tt = t0 + (t1 - t0) * i / len(pl)
        stroke(wander(pl[i], q, rng.integers(1e6) + 5000), tt, tt + .12, rng.uniform(.9, 1.7), .7)
# a few dark islands where veins meet, as in the real stone
for i in np.where(inside)[0]:
    if rng.random() < .22 and T[i] < 1:
        c = np.array(px(V.vertices[i]))
        poly = np.array([c + rng.uniform(5, 17) * np.array([np.cos(a), np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 11, endpoint=False)])
        m = np.zeros_like(R); cv2.fillPoly(m, [np.int32(poly * 8)], 1, cv2.LINE_AA, 3)
        m = cv2.GaussianBlur(m, (0, 0), 1.2)
        up = m > R
        R = np.where(up, m, R); Tm = np.where((m > .02) & up, T[i], Tm)
near = cv2.erode(Tm, np.ones((7, 7)))
Tm = np.where(Tm > 1.5, near, Tm)
R = cv2.GaussianBlur(R, (0, 0), .8)


def noise(s, sd):
    r = np.random.default_rng(sd)
    n = gaussian_filter(r.normal(size=(H_ // 4, W_ // 4)), s / 4)
    n = cv2.resize(n.astype(np.float32), (W_, H_), interpolation=cv2.INTER_CUBIC)
    return (n - n.mean()) / n.std()


mott = .5 + .15 * noise(170, 1) + .085 * noise(48, 2) + .05 * noise(14, 3) + .025 * noise(5, 4)
tex = np.dstack([R, np.clip(Tm, 0, 2), np.clip(mott, 0, 1)]).astype(np.float32)

# ---- the pieces as outlines
S = 1500
ml = np.zeros((int(S * 2 * B / (2 * A)) + 1, S), np.int32)
HH, WW = ml.shape


def q(p):
    return np.stack([(p[:, 0] / (2 * A) + .5) * (WW - 1), (.5 - p[:, 1] / (2 * B)) * (HH - 1)], 1)


wall = np.zeros((HH, WW), np.uint8)
for e, mn in zip(edges, main):
    if mn:
        cv2.polylines(wall, [np.int32(np.round(q(e[2]) * 16))], False, 255, 1, cv2.LINE_8, 4)
ell = np.zeros_like(wall)
cv2.ellipse(ell, ((WW - 1) // 2, (HH - 1) // 2), (WW // 2 - 1, HH // 2 - 1), 0, 0, 360, 255, -1)
free = ((ell > 0) & (wall == 0)).astype(np.uint8)
n, lab = cv2.connectedComponents(free, connectivity=4)
area = np.bincount(lab.ravel(), minlength=n)
keep = [i for i in range(1, n) if area[i] > 1400]
seedm = np.isin(lab, keep)
from scipy.ndimage import distance_transform_edt
ix = distance_transform_edt(~seedm, return_distances=False, return_indices=True)
lab = np.where(ell > 0, lab[ix[0], ix[1]], 0)
pieces = []
for i in keep:
    m = (lab == i).astype(np.uint8)
    m = (cv2.GaussianBlur(cv2.resize(m * 255, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR), (0, 0), 2.2) > 127).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0].astype(float)
    c = c[::7]
    xy = np.stack([(c[:, 0] / 2 / (WW - 1) - .5) * 2 * A, (.5 - c[:, 1] / 2 / (HH - 1)) * 2 * B], 1)
    pieces.append(xy)
np.savez_compressed(out, tex=tex, hits=hits, n=len(pieces), **{f'p{i}': p for i, p in enumerate(pieces)})
print('pieces', len(pieces), [len(p) for p in pieces], 'arrival', float(Tm[R > .3].min()), float(np.percentile(Tm[R > .3], 98)))
prev = np.dstack([.55 - .5 * R + 0 * R, .5 - .45 * R, .1 + .0 * R]) * 255
g = np.where(R[..., None] > .25, cv2.applyColorMap(np.uint8(np.clip(Tm, 0, 1) * 255), cv2.COLORMAP_JET), np.dstack([mott * 230, mott * 200, mott * 40]))
for i, p in enumerate(pieces):
    cv2.polylines(g, [np.int32(np.stack([(p[:, 0] / (2 * A) + .5) * W_, (.5 - p[:, 1] / (2 * B)) * H_], 1))], True, (255, 255, 255), 2, cv2.LINE_AA)
cv2.imwrite(out.replace('.npz', '.jpg'), cv2.resize(np.uint8(np.clip(g, 0, 255)), None, fx=.45, fy=.45, interpolation=cv2.INTER_AREA))
