"""Screen-recorded film shot -> steady 24 fps frames, a cut-out for every frame, optional 2x slow motion.

    python lib/filmplates.py <shot dir> [--from i] [--to i] [--matte] [--slow]
In:  <shot>/f%04d.jpg + t.json (capture time of each frame).
Out: u%04d.jpg (even 24 fps, skipped frames rebuilt with RIFE), a%04d.png (alpha, RobustVideoMatting), h%04d.jpg (halfway frame after u%04d).
Models live in ~/.cache/forma-studio/models: rvm_resnet50.onnx, rife49.onnx (see setup.sh).
"""
import argparse, json, os
from pathlib import Path
import cv2, numpy as np, onnxruntime as ort
cv2.setNumThreads(1)
A = argparse.ArgumentParser(); A.add_argument("shot"); A.add_argument("--from", dest="a", type=int, default=0); A.add_argument("--to", dest="b", type=int, default=10**6)
A.add_argument("--matte", action="store_true"); A.add_argument("--slow", action="store_true"); A.add_argument("--threads", type=int, default=1); A = A.parse_args()
D = Path(A.shot); M = Path.home() / ".cache/forma-studio/models"; Q = [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]
o = ort.SessionOptions(); o.intra_op_num_threads = A.threads; o.inter_op_num_threads = 1; S = {}
def net(n):
    if n not in S: S[n] = ort.InferenceSession(str(M / n), o, providers=["CPUExecutionProvider"])
    return S[n]
def tens(im): return im[..., ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
def between(p, q, s):
    h, w = p.shape[:2]; ph, pw = -h % 32, -w % 32; f = lambda x: tens(cv2.copyMakeBorder(x, 0, ph, 0, pw, cv2.BORDER_REPLICATE))
    y = net("rife49.onnx").run(None, {"img0": f(p), "img1": f(q), "timestep": np.array([s], np.float32)})[0][0]
    return (np.clip(y.transpose(1, 2, 0)[:h, :w, ::-1], 0, 1) * 255 + .5).astype(np.uint8)

T = np.array(json.loads((D / "t.json").read_text())); slot = np.round((T - T[0]) * 24).astype(int); src = {}
for i, s in enumerate(slot): src.setdefault(int(s), i)
n = int(slot[-1]) + 1; lo, hi = max(0, A.a), min(n, A.b); have = sorted(src); made = 0
load = lambda s: cv2.imread(str(D / f"f{src[s]:04d}.jpg"))
for s in range(lo, hi):
    f = D / f"u{s:04d}.jpg"
    if f.exists(): continue
    if s in src: os.link(D / f"f{src[s]:04d}.jpg", f); continue
    p = max(x for x in have if x < s); q = min(x for x in have if x > s); cv2.imwrite(str(f), between(load(p), load(q), (s - p) / (q - p)), Q); made += 1
print(D.name, "frames", hi - lo, "rebuilt", made, flush=True)
if A.matte:
    r = [np.zeros((1, 1, 1, 1), np.float32)] * 4
    for s in [min(hi - 1, lo + 6 - k) for k in range(6)] + list(range(lo, hi)):          # a short run-in settles the memory
        im = cv2.imread(str(D / f"u{s:04d}.jpg")); ds = 640 / max(im.shape[:2])
        _, a, *r = net("rvm_resnet50.onnx").run(None, dict(src=tens(im), r1i=r[0], r2i=r[1], r3i=r[2], r4i=r[3], downsample_ratio=np.array([ds], np.float32)))
        cv2.imwrite(str(D / f"a{s:04d}.png"), (np.clip(a[0, 0], 0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2])
    print(D.name, "matte done", flush=True)
if A.slow:
    for s in range(lo, hi - 1):
        f = D / f"h{s:04d}.jpg"
        if not f.exists(): cv2.imwrite(str(f), between(cv2.imread(str(D / f"u{s:04d}.jpg")), cv2.imread(str(D / f"u{s + 1:04d}.jpg")), .5), Q)
    print(D.name, "slow done", flush=True)
