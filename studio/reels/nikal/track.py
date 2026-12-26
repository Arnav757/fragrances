"""Where the heads are, per film frame, so a face can be nailed to one spot of the picture while the room moves.

    python studio/reels/nikal/track.py work/ved work/nikal/plates/track.json
Faces: both eyes and the nose (MediaPipe). The old man has no findable face from the side: his turban is followed instead (optical flow on corner points).
"""
import json, sys
from pathlib import Path
import cv2, numpy as np, mediapipe as mp
D = Path(sys.argv[1]) / "clips"; cv2.setNumThreads(2); R = {}
FACE = dict(listen=(1, 151), plead=(0, 88), tears=(14, 639), smile=(0, 177), grin=(0, 115), stern1=(0, 144), stern2=(0, 168), weary=(40, 146), lookup=(0, 140), plea=(56, 169))
HEAD = dict(group2=(80, 163, 800, 215, 200, 170), faces=(36, 142, 1180, 0, 380, 330), bow=(30, 86, 880, 0, 330, 190), rise=(0, 71, 880, 0, 380, 200))              # first, last, box x y w h round the turban on the middle frame
ld = lambda n, i: cv2.imread(str(D / f"{n}/u{i:04d}.jpg"))
only = sys.argv[3].split(",") if len(sys.argv) > 3 else [*FACE, *HEAD]
for n in only:
    if n in FACE:
        a, b = FACE[n]; o = {}
        with mp.solutions.face_mesh.FaceMesh(static_image_mode=False, max_num_faces=2, refine_landmarks=True, min_detection_confidence=.3, min_tracking_confidence=.3) as M:
            for i in range(a, b + 1):
                im = ld(n, i)
                if im is None: continue
                r = M.process(im[..., ::-1])
                if not r.multi_face_landmarks: continue
                P = [np.array([(p.x * im.shape[1], p.y * im.shape[0], p.z * im.shape[1]) for p in f.landmark]) for f in r.multi_face_landmarks]; P = max(P, key=lambda p: np.ptp(p[:, 0]) * np.ptp(p[:, 1])); g = lambda *k: P[list(k)].mean(0)
                o[i] = [round(float(v), 2) for v in (*g(33, 133, 159, 145)[:2], *g(362, 263, 386, 374)[:2], *g(1)[:2], *g(152)[:2], *g(10)[:2], *g(13)[:2], *g(14)[:2])]
        R[n] = o; print(n, len(o), "of", b - a + 1, flush=True)
    else:
        a, b, x, y, w, h = HEAD[n]; m = (a + b) // 2; T = {m: np.eye(3)}
        for step in (1, -1):
            g0 = cv2.cvtColor(ld(n, m), cv2.COLOR_BGR2GRAY); A = np.eye(3); box = np.array([[x, y], [x + w, y + h]], float); k = m
            while a <= k + step <= b:
                q = np.zeros_like(g0); c = (A @ np.array([[box[0, 0], box[1, 0]], [box[0, 1], box[1, 1]], [1, 1]]))[:2]; x0, y0 = np.maximum(c.min(1), 0).astype(int); x1, y1 = c.max(1).astype(int); q[y0:y1, x0:x1] = 255
                p = cv2.goodFeaturesToTrack(g0, 160, .01, 7, mask=q); g1 = cv2.cvtColor(ld(n, k + step), cv2.COLOR_BGR2GRAY); r, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p, None, winSize=(31, 31), maxLevel=4); ok = st[:, 0] > 0
                E, _ = cv2.estimateAffinePartial2D(p[ok], r[ok], ransacReprojThreshold=2.0); A = np.vstack([E, [0, 0, 1]]) @ A if E is not None else A; k += step; T[k] = A.copy(); g0 = g1
        cx, cy = x + w / 2, y + h / 2; R[n] = {i: [round(float(v), 3) for v in (*(T[i] @ [cx, cy, 1])[:2], np.hypot(T[i][0, 0], T[i][1, 0]), np.degrees(np.arctan2(T[i][1, 0], T[i][0, 0])))] for i in sorted(T)}; print(n, len(R[n]), R[n][a], R[n][b], flush=True)
f = Path(sys.argv[2]); old = json.loads(f.read_text()) if f.exists() else {}; old.update(R); f.write_text(json.dumps(old))
