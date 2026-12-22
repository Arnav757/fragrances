"""Upscale photos and cut subjects out.  python studio/lib/photoprep.py work_dir
src/*.{jpg,png} -> img/NN.png (upscaled, ~2000 px tall or enough to cover 1080x1920) and img/NN_cut.png (alpha cut-out)."""
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import onnxruntime as ort

CACHE = Path.home() / ".cache/forma-studio"
W = Path(sys.argv[1])
torch.set_num_threads(3)


class SR(nn.Module):   # SRVGGNetCompact (Real-ESRGAN realesr-general-x4v3)
    def __init__(self, nf=64, nc=32, up=4):
        super().__init__()
        b = [nn.Conv2d(3, nf, 3, 1, 1), nn.PReLU(nf)]
        for _ in range(nc):
            b += [nn.Conv2d(nf, nf, 3, 1, 1), nn.PReLU(nf)]
        b += [nn.Conv2d(nf, 3 * up * up, 3, 1, 1)]
        self.body, self.up = nn.ModuleList(b), up

    def forward(self, x):
        o = x
        for m in self.body:
            o = m(o)
        return F.pixel_shuffle(o, self.up) + F.interpolate(x, scale_factor=self.up, mode="nearest")


net = SR()
net.load_state_dict(torch.load(CACHE / "realesr-general-x4v3.pth", map_location="cpu")["params"])
net.eval()
so = ort.SessionOptions()
so.intra_op_num_threads = 3
seg = ort.InferenceSession(str(CACHE / "isnet.onnx"), so)
for f in sorted((W / "src").glob("*.*")):
    out = W / "img" / f"{f.stem}.png"
    if out.exists():
        continue
    t0 = time.time()
    im = cv2.imread(str(f))
    h, w = im.shape[:2]
    goal = min(max(1300 / w, 2100 / h), 4)
    if goal > 1.05:
        x = torch.from_numpy(im[..., ::-1].copy()).permute(2, 0, 1)[None].float() / 255
        with torch.inference_mode():
            y = net(x)[0].permute(1, 2, 0).clamp(0, 1).numpy()[..., ::-1] * 255
        size = (round(w * goal), round(h * goal))
        a = cv2.resize(y, size, interpolation=cv2.INTER_AREA)
        b = cv2.resize(im, size, interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
        big = np.clip(0.7 * a + 0.3 * b, 0, 255).astype(np.uint8)   # keep some real texture, avoid a plastic look
    else:
        big = im
    H2, W2 = big.shape[:2]
    inp = (cv2.resize(big, (1024, 1024))[..., ::-1].astype(np.float32) / 255 - 0.5).transpose(2, 0, 1)[None]
    m = seg.run(None, {"input_image": inp})[0][0, 0]
    m = (m - m.min()) / (m.max() - m.min() + 1e-6)
    m = cv2.resize(m, (W2, H2), interpolation=cv2.INTER_CUBIC)
    m = np.clip((m - 0.15) / 0.7, 0, 1)
    cv2.imwrite(str(W / "img" / f"{f.stem}_cut.png"), np.dstack([big, (m * 255).astype(np.uint8)]))
    cv2.imwrite(str(out), big)
    print(f"{f.stem}: {w}x{h} -> {W2}x{H2}  {time.time() - t0:.0f}s", flush=True)
