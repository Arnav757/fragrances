"""BAAHAR NIKAL: the storyteller scene from Tamasha in his own voice, one moving lamp and a black-and-white world, then "Tu Koi Aur Hai" (added in Instagram). No narrator.

    python studio/reels/nikal_film.py work/ved --stills 0.3 1.9 ...      full-size frames
    python studio/reels/nikal_film.py work/ved --from 0 --to 8           pieces of 15 frames, 4 at a time
    python studio/reels/nikal_film.py work/ved --join                    pieces + sound
    upload file: ffmpeg -i baahar_nikal.mp4 -vf eq=gamma=1.10 -c:v libx264 -crf 18.5 -maxrate 15M -bufsize 24M -c:a copy   (a touch brighter, for phones in daylight)
"""
import argparse, subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--stills", type=float, nargs="*"); ap.add_argument("--from", dest="a", type=float); ap.add_argument("--to", dest="b", type=float); ap.add_argument("--join", action="store_true"); ap.add_argument("--out"); A = ap.parse_args()
sys.path.insert(0, str(Path(__file__).parent / "nikal")); import beats as C
R = Path(A.work).resolve().parent / "nikal/render"; R.mkdir(parents=True, exist_ok=True); N = round(C.DUR * C.FPS); SEG = 15; K = C.CUT
CUTS = [("ask", 0), ("kahani", K["kahani"]), ("kaayar", K["kaayar"]), ("crowd", K["crowd"]), ("bata", K["bata"]), ("andar", K["andar"]), ("main", K["main"]), ("heer", K["heer"]), ("waste", K["waste"]), ("farebi", K["farebi"]), ("dhoke", K["dhoke"]), ("nikal", K["nikal"]), ("drop", K["drop"]), ("hai", K["hai"]), ("black", K["black"])]
def draw(S, i): t = i / C.FPS; f = [c for c in CUTS if c[1] <= t + 1e-6][-1][0]; return S.film(getattr(S, f)(t, i), i, g=.45 if f == "black" else .74)
def seg(k):
    f = R / f"s{k:05d}.mp4"; tmp = R / f"t{k:05d}.mp4"; t0 = time.time(); n = min(SEG, N - k * SEG)
    p = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-threads", "1", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(tmp)], stdin=subprocess.PIPE)
    for j in range(n): p.stdin.write((draw(G, k * SEG + j).clip(0, 1) * 255 + .5).astype("uint8").tobytes())
    p.stdin.close(); assert p.wait() == 0; tmp.rename(f); return k, time.time() - t0
if __name__ == "__main__":
    if A.stills is not None or A.a is not None: import cv2, scenes as G; cv2.setNumThreads(1)
    if A.stills is not None:
        O = Path(A.out or R)
        def one(t): t0 = time.time(); im = draw(G, round(t * C.FPS)); cv2.imwrite(str(O / f"f{t:06.2f}.png"), (im.clip(0, 1) * 255 + .5).astype("uint8")); return t, round(time.time() - t0, 1)
        with Pool(min(4, len(A.stills))) as p: print(p.map(one, A.stills, 1))
    elif A.a is not None:
        with Pool(4) as p:
            for k, s in p.imap_unordered(seg, range(int(A.a * C.FPS / SEG + 1e-6), min(-(-N // SEG), -(-round(A.b * C.FPS) // SEG)))): print(k, round(s, 1), flush=True)
        print("DONE", flush=True)
    if A.join:
        L = R / "list.txt"; S = sorted(R.glob("s[0-9]*.mp4")); assert len(S) == -(-N // SEG), len(S); L.write_text("".join(f"file '{s.name}'\n" for s in S)); V = R.parent / "voice/final.wav"; T = R / "nikal_tmp.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(L), "-i", str(V), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(T)], check=True); T.rename(R / "baahar_nikal.mp4"); print("joined")
