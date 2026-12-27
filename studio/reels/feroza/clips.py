"""Four moments from the owner's video, cut to a tall window that follows his face and doubled in size.

    PYTHONPATH=<old protobuf> python reels/feroza/clips.py        writes work/feroza/clips/<name>/u%03d.jpg
"""
import os, subprocess, sys
import cv2, numpy as np
import mediapipe as mp
W = '/home/user/fragrances/studio/work/'
V = W + 'salman_film/in/video.bin'
SHOTS = dict(grin=(27.05, 1.35, .62), tee=(140.95, 1.30, .60), wave=(73.65, 1.35, .60), phone=(51.45, 1.35, .60))
H, WW = 740, 560
fm = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=4, min_detection_confidence=.3)
for name, (t0, dur, _) in SHOTS.items():
    n = int(round(dur * 30))
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(t0), '-i', V, '-t', str(dur + .1), '-vf', f'fps=30,crop=1920:{H}:0:170', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8).reshape(-1, H, 1920, 3)[:n]
    hint = dict(grin=1000, tee=1130, wave=850, phone=380)[name]
    X, Y, S = [], [], []
    for f in F:
        r = fm.process(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
        best = None
        for q in (r.multi_face_landmarks or []):
            p = np.array([(a.x * 1920, a.y * H) for a in q.landmark])
            c = p.mean(0)
            if best is None or abs(c[0] - hint) < abs(best[0] - hint):
                best = (c[0], c[1], np.ptp(p[:, 1]))
        if best is not None and abs(best[0] - hint) < 330:
            hint = .6 * hint + .4 * best[0]
            X.append(best[0]); Y.append(best[1]); S.append(best[2])
        else:
            X.append(np.nan); Y.append(np.nan); S.append(np.nan)
    X = np.array(X); ok = ~np.isnan(X)
    i = np.arange(len(X))
    X = np.interp(i, i[ok], X[ok]); Y = np.interp(i, i[ok], np.array(Y)[ok]); S = np.interp(i, i[ok], np.array(S)[ok])
    k = np.hanning(17); k /= k.sum()
    sm = lambda v: np.convolve(np.pad(v, 8, mode='edge'), k, 'valid')
    X, Y, S = sm(X), sm(Y), sm(S)
    print(name, len(F), 'found', int(ok.sum()), 'x %.0f-%.0f y %.0f face %.0f' % (X.min(), X.max(), Y.mean(), S.mean()), flush=True)
    os.makedirs(W + f'feroza/clips/{name}_s', exist_ok=True)
    for j, f in enumerate(F):
        x0 = int(np.clip(X[j] - WW / 2, 0, 1920 - WW))
        cv2.imwrite(W + f'feroza/clips/{name}_s/u{j:04d}.jpg', f[:, x0:x0 + WW], [cv2.IMWRITE_JPEG_QUALITY, 97])
