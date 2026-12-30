"""LISTEN AGAIN: Ved's reflection asks him to stay, to "Agar Tum Saath Ho". Everything is seen through steamed glass.

    python studio/reels/stay_film.py work/ved --stills 0.3 1.9 ...      full-size frames
    python studio/reels/stay_film.py work/ved --from 0 --to 9.5         pieces of 15 frames, 4 at a time
    python studio/reels/stay_film.py work/ved --join                    pieces + sound
"""
import argparse, importlib, subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--stills", type=float, nargs="*"); ap.add_argument("--from", dest="a", type=float); ap.add_argument("--to", dest="b", type=float); ap.add_argument("--join", action="store_true"); ap.add_argument("--out"); A = ap.parse_args()
sys.path.insert(0, str(Path(__file__).parent / "stay")); import cues as C
R = Path(A.work).resolve().parent / "stay/render"; R.mkdir(parents=True, exist_ok=True); N = round(C.DUR * C.FPS); SEG = 15
CUTS = [("s1_hook", "hook", 0), ("s1_hook", "she", 3.45), ("s2_boy", "boy", 9.55), ("s2_boy", "tally", 15.55), ("s3_song", "listen", 20.75), ("s3_song", "pal", 23.03), ("s3_song", "dil", 28.05), ("s3_song", "kaise", 32.28), ("s1_hook", "hook", C.DUR - .19)]; X = .15
def at(t):
    """Scenes on screen at t, with weights. The glass is steamed over at every cut, so one dissolves into the next."""
    k = max(i for i, c in enumerate(CUTS) if c[2] <= t); o = [(CUTS[k], 1.0)]
    if k + 1 < len(CUTS) and t > CUTS[k + 1][2] - X: u = (t - CUTS[k + 1][2] + X) / (2 * X); o = [(CUTS[k], 1 - u), (CUTS[k + 1], u)]
    elif k and t < CUTS[k][2] + X: u = (t - CUTS[k][2] + X) / (2 * X); o = [(CUTS[k - 1], 1 - u), (CUTS[k], u)]
    return o
def load(ts): return {n: importlib.import_module(n) for n in sorted({c[0] for t in ts for c, _ in at(t)} | {"s1_hook"})}
def draw(L, i):
    t = i / C.FPS; S = at(t); o = 0
    for (m, f, _), w in S: o = o + getattr(L[m], f)(0.0 if t > 30 and f == "hook" else t, i) * w
    return o
def ready(L):
    from glass import tex
    tex(); [m.setup() for m in L.values()]
def seg(k):
    f = R / f"s{k:05d}.mp4"; tmp = R / f"t{k:05d}.mp4"; t0 = time.time(); n = min(SEG, N - k * SEG)
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-threads", "1", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", str(tmp)], stdin=subprocess.PIPE)
    for j in range(n): p.stdin.write((draw(G, k * SEG + j) * 255 + .5).astype("uint8").tobytes())
    p.stdin.close(); assert p.wait() == 0; tmp.rename(f); return k, time.time() - t0
if __name__ == "__main__":
    if A.stills is not None:
        import cv2
        G = load(A.stills); ready(G); O = Path(A.out or R)
        def one(t): i = round(t * C.FPS); cv2.imwrite(str(O / f"f{t:06.2f}.png"), (draw(G, i) * 255 + .5).astype("uint8"))
        with Pool(4) as p: p.map(one, A.stills, 1)
    elif A.a is not None:
        ks = range(int(A.a * C.FPS / SEG + 1e-6), min(-(-N // SEG), -(-round(A.b * C.FPS) // SEG))); G = load([min(k * SEG + j, N - 1) / C.FPS for k in ks for j in (0, 14)]); ready(G)
        with Pool(4) as p:
            for k, s in p.imap_unordered(seg, ks): print(k, round(s, 1), flush=True)
        print("DONE", flush=True)
    if A.join:
        L = R / "list.txt"; S = sorted(R.glob("s[0-9]*.mp4")); assert len(S) == -(-N // SEG), len(S); L.write_text("".join(f"file '{s.name}'\n" for s in S)); V = R.parent / "voice/final.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(L), "-i", str(V), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(R / "listen_again.mp4")], check=True); print("joined")
