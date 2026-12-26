"""Screen recording of a film -> the film's own frames, repeats dropped, ready for filmplates.py.

    python lib/filmframes.py <recording> <shot dir> <start s> <end s> [x y w h]
A screen recording runs at 60 fps or an uneven rate, so every film frame is captured two or three times. This keeps one of each.
Crop (x y w h) to the picture, inside any player buttons, logo or black bars. Writes <shot dir>/f%04d.jpg and t.json (capture times).
"""
import json, os, subprocess, sys
import cv2, numpy as np
src, out, t0, t1 = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
pr = lambda *a: subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", *a, "-of", "csv=p=0", src], capture_output=True, text=True, check=True).stdout
W, H = [int(v) for v in pr("-show_entries", "stream=width,height").strip().split(",")[:2]]; x, y, w, h = map(int, sys.argv[5:9]) if len(sys.argv) > 8 else (0, 0, W, H)
pts = np.array(sorted(float(l.split(",")[0]) for l in pr("-read_intervals", f"{max(0, t0 - 1)}%{t1 + .5}", "-show_entries", "packet=pts_time").split() if l[:1].isdigit())); pts = pts[(pts >= t0) & (pts <= t1)]
p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{pts[0] - .002:.4f}", "-i", src, "-vf", f"crop={w}:{h}:{x}:{y}", "-fps_mode", "passthrough", "-frames:v", str(len(pts)), "-f", "rawvideo", "-pix_fmt", "bgr24", "-threads", "1", "-"], stdout=subprocess.PIPE)
os.makedirs(out, exist_ok=True); T, prev = [], None
for t in pts:
    b = p.stdout.read(w * h * 3)
    if len(b) < w * h * 3: break
    f = np.frombuffer(b, np.uint8).reshape(h, w, 3); s = cv2.resize(f, (232, int(232 * h / w)), interpolation=cv2.INTER_AREA).astype(np.float32); d = 9. if prev is None else float(np.abs(s - prev).mean())
    if d > .03 and (not T or t - T[-1] > .02): cv2.imwrite(f"{out}/f{len(T):04d}.jpg", f, [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); T.append(float(t)); prev = s
json.dump(T, open(f"{out}/t.json", "w")); print(out, len(T), "frames,", round((len(T) - 1) / max(1e-6, T[-1] - T[0]), 2), "fps (a film should read about 24)")
