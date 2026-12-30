"""Someone small in a film shot, made big enough to use: cuts a window out of every frame and doubles it (Real-ESRGAN, blended with the original so skin and cloth keep their grain).

    python lib/filmsharp.py work/ved/clips/teller work/ved/clips/teller2 480 180 1130 842 --from 10 --to 33
Out: u%04d.jpg and a%04d.png at twice the size; source point (x, y) becomes ((x - x0) * 2, (y - y0) * 2).
"""
import argparse, os
from pathlib import Path
import cv2, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
A = argparse.ArgumentParser(); A.add_argument("src"); A.add_argument("out"); [A.add_argument(k, type=int) for k in ("x0", "y0", "x1", "y1")]; A.add_argument("--from", dest="a", type=int, default=0); A.add_argument("--to", dest="b", type=int, default=10 ** 6); A.add_argument("--mix", type=float, default=.72); A.add_argument("--threads", type=int, default=3); A = A.parse_args()
torch.set_num_threads(A.threads); S, O = Path(A.src), Path(A.out); O.mkdir(parents=True, exist_ok=True)
class SR(nn.Module):                                                                                                  # SRVGGNetCompact, realesr-general-x4v3
    def __init__(s, nf=64, nc=32, up=4): super().__init__(); b = [nn.Conv2d(3, nf, 3, 1, 1), nn.PReLU(nf)]; [b.extend([nn.Conv2d(nf, nf, 3, 1, 1), nn.PReLU(nf)]) for _ in range(nc)]; s.body = nn.ModuleList(b + [nn.Conv2d(nf, 3 * up * up, 3, 1, 1)]); s.up = up
    def forward(s, x):
        o = x
        for m in s.body: o = m(o)
        return F.pixel_shuffle(o, s.up) + F.interpolate(x, scale_factor=s.up, mode="nearest")
net = SR(); net.load_state_dict(torch.load(Path(os.path.expanduser("~/.cache/forma-studio/realesr-general-x4v3.pth")), map_location="cpu", weights_only=True)["params"]); net.eval(); n = 0
for f in sorted(S.glob("u*.jpg")):
    i = int(f.stem[1:])
    if not A.a <= i <= A.b or (O / f"a{i:04d}.png").exists(): continue
    c = cv2.imread(str(f))[A.y0:A.y1, A.x0:A.x1]; h, w = c.shape[:2]
    with torch.no_grad(): q = net(torch.from_numpy(c[..., ::-1].copy()).permute(2, 0, 1)[None].float() / 255)[0].permute(1, 2, 0).clamp(0, 1).numpy()[..., ::-1] * 255
    q = cv2.resize(q, (w * 2, h * 2), interpolation=cv2.INTER_AREA); p = cv2.resize(c, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC).astype(np.float32); cv2.imwrite(str(O / f.name), np.clip(q * A.mix + p * (1 - A.mix), 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 96])
    a = S / f"a{i:04d}.png"; n += 1
    if a.exists(): cv2.imwrite(str(O / a.name), cv2.resize(cv2.imread(str(a), 0)[A.y0:A.y1, A.x0:A.x1], (w * 2, h * 2), interpolation=cv2.INTER_CUBIC))
print(O.name, n, "frames")
