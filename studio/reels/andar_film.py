"""ANDAR KYA HAI?: Ranbir's own line from Tamasha, then "Agar Tum Saath Ho" (added in Instagram). No narrator.

    python studio/reels/andar_film.py work/ved --stills 0.3 1.9 ...      full-size frames
    python studio/reels/andar_film.py work/ved --from 0 --to 8           pieces of 15 frames, 4 at a time
    python studio/reels/andar_film.py work/ved --join                    pieces + sound
"""
import argparse, importlib, subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--stills", type=float, nargs="*"); ap.add_argument("--from", dest="a", type=float); ap.add_argument("--to", dest="b", type=float); ap.add_argument("--join", action="store_true"); ap.add_argument("--out"); A = ap.parse_args()
sys.path.insert(0, str(Path(__file__).parent / "andar")); import cues as C
R = Path(A.work).resolve().parent / "andar/render"; R.mkdir(parents=True, exist_ok=True); N = round(C.DUR * C.FPS); SEG = 15; K = C.CUT
CUTS = [("s1_voice", "kise", 0), ("s1_voice", "sona", K["sona"]), ("s1_voice", "moti_f", K["aankh"]), ("s2_pearl", "fall", C.FALL), ("s2_pearl", "rest", C.LAND), ("s2_pearl", "look", C.WALK), ("s3_song", "two", C.DROP), ("s3_song", "farq", K["farq"]), ("s3_song", "burst", K["burst"]), ("s3_song", "still", K["still"]), ("s3_song", "end", K["end"])]
def draw(L, i): t = i / C.FPS; m, f, _ = [c for c in CUTS if c[2] <= t + 1e-6][-1]; return getattr(L[m], f)(t, i)
def seg(k):
    f = R / f"s{k:05d}.mp4"; tmp = R / f"t{k:05d}.mp4"; t0 = time.time(); n = min(SEG, N - k * SEG)
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-threads", "1", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", str(tmp)], stdin=subprocess.PIPE)
    for j in range(n): p.stdin.write((draw(G, k * SEG + j).clip(0, 1) * 255 + .5).astype("uint8").tobytes())
    p.stdin.close(); assert p.wait() == 0; tmp.rename(f); return k, time.time() - t0
if __name__ == "__main__":
    if A.stills is not None or A.a is not None: G = {m: importlib.import_module(m) for m in ("s1_voice", "s2_pearl", "s3_song")}
    if A.stills is not None:
        import cv2; O = Path(A.out or R)
        def one(t): cv2.imwrite(str(O / f"f{t:06.2f}.png"), (draw(G, round(t * C.FPS)).clip(0, 1) * 255 + .5).astype("uint8"))
        with Pool(4) as p: p.map(one, A.stills, 1)
    elif A.a is not None:
        with Pool(4) as p:
            for k, s in p.imap_unordered(seg, range(int(A.a * C.FPS / SEG + 1e-6), min(-(-N // SEG), -(-round(A.b * C.FPS) // SEG)))): print(k, round(s, 1), flush=True)
        print("DONE", flush=True)
    if A.join:
        L = R / "list.txt"; S = sorted(R.glob("s[0-9]*.mp4")); assert len(S) == -(-N // SEG), len(S); L.write_text("".join(f"file '{s.name}'\n" for s in S)); V = R.parent / "voice/final.wav"; T = R / "andar_tmp.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(L), "-i", str(V), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(T)], check=True); T.rename(R / "andar_kya_hai.mp4"); print("joined")
