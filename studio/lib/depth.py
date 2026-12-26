"""How far away everything is, per frame of a film shot, so a light can be moved around inside it.

    python lib/depth.py work/ved/clips/<shot> [--from 0] [--to 99] [--step 2]      writes d%04d.png (16 bit, white = near), 2 frames apart; the reader blends
"""
import argparse, os, sys
from pathlib import Path
import cv2, numpy as np, onnxruntime as ort
M = Path(os.path.expanduser("~/.cache/forma-studio/models/depth/da2s.onnx"))
def session(th=2): o = ort.SessionOptions(); o.intra_op_num_threads = th; return ort.InferenceSession(str(M), o, providers=["CPUExecutionProvider"])
def depth(s, im, side=518):
    h, w = im.shape[:2]; k = side / min(h, w); W, H = [int(round(v * k / 14)) * 14 for v in (w, h)]
    x = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 255; x = (x - (.485, .456, .406)) / (.229, .224, .225)
    return s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze()
if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("dir"); a.add_argument("--from", dest="a", type=int, default=0); a.add_argument("--to", dest="b", type=int, default=10 ** 6); a.add_argument("--step", type=int, default=2); a.add_argument("--side", type=int, default=518); A = a.parse_args(); D = Path(A.dir); S = session()
    F = [f for f in sorted(D.glob("u*.jpg")) if A.a <= int(f.stem[1:]) <= A.b][::A.step]; Z = [depth(S, cv2.imread(str(f)), A.side) for f in F]; lo, hi = np.percentile(np.stack(Z[::4]), [.5, 99.8])        # one scale for the whole shot: no flicker
    for f, z in zip(F, Z): cv2.imwrite(str(D / f"d{f.stem[1:]}.png"), (np.clip((z - lo) / (hi - lo), 0, 1) * 65535).astype(np.uint16))
    print(D.name, len(F), "depth maps", Z[0].shape, flush=True)
