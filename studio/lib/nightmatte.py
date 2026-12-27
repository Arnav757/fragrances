"""Cut-outs for very dark film shots: black hair on a black river is invisible to the matting network, so it is shown a brightened copy.

    python lib/nightmatte.py <shot dir> [--from 0] [--to 99] [--gamma .42] [--threads 2]      rewrites a%04d.png next to u%04d.jpg
"""
import argparse, os
from pathlib import Path
import cv2, numpy as np, onnxruntime as ort
A = argparse.ArgumentParser(); A.add_argument("shot"); A.add_argument("--from", dest="a", type=int, default=0); A.add_argument("--to", dest="b", type=int, default=10 ** 6); A.add_argument("--gamma", type=float, default=.42); A.add_argument("--threads", type=int, default=2); A.add_argument("--side", type=int, default=720); A = A.parse_args(); D = Path(A.shot)
o = ort.SessionOptions(); o.intra_op_num_threads = A.threads; o.inter_op_num_threads = 1; S = ort.InferenceSession(str(Path(os.path.expanduser("~/.cache/forma-studio/models/rvm_resnet50.onnx"))), o, providers=["CPUExecutionProvider"])
F = [f for f in sorted(D.glob("u*.jpg")) if A.a <= int(f.stem[1:]) <= A.b]; r = [np.zeros((1, 1, 1, 1), np.float32)] * 4
def up(f):
    im = cv2.GaussianBlur(cv2.imread(str(f)), (0, 0), 1.1).astype(np.float32) / 255; im = np.clip(im - .045, 0, 1); im = im / max(.12, float(np.percentile(im, 99.0))); return np.clip(im, 0, 1) ** A.gamma
for k, f in enumerate([F[0]] * 5 + F):
    x = up(f)[..., ::-1].transpose(2, 0, 1)[None].astype(np.float32); ds = min(1.0, A.side / max(x.shape[2:])); _, a, *r = S.run(None, dict(src=x, r1i=r[0], r2i=r[1], r3i=r[2], r4i=r[3], downsample_ratio=np.array([ds], np.float32)))
    if k >= 5: cv2.imwrite(str(D / f"a{f.stem[1:]}.png"), (np.clip(a[0, 0], 0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 2])
print(D.name, len(F), "night mattes")
