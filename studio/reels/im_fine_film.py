"""I'M FINE, the film cut: Ranbir as Ved, on real footage. 9:16, one English voice, no music.

    python studio/reels/im_fine_film.py work/ved [--stills t t ...] [--from s --to s] [--join]
Scenes live in fine_film/. Clips are screen recordings supplied by the owner, turned into plates by lib/filmplates.py.
"""
import subprocess, sys
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "fine_film"))
from base import *
SC = []
def scene(a, b, f): SC.append((a, b, f))
import s1_wall as s1
scene(0, 1.36, s1.hook); scene(1.36, 5.62, s1.wall); scene(5.62, 7.25, s1.eyes)
for m in ("s2_mirror", "s3_teller", "s4_burst", "s5_run"):
    if (Path(__file__).parent / f"fine_film/{m}.py").exists(): [scene(*q) for q in __import__(m).SCENES]

def frame(i):
    t = i / FPS; c = np.zeros((H, W, 3), np.float32)
    for a, b, f in SC:
        if a <= t + 1e-6 < b: f(c, t)
    return (np.clip(grain(c, i), 0, 1) * 255 + .5).astype(np.uint8)
R = WD / "render"; R.mkdir(exist_ok=True)
def still(s): cv2.imwrite(str(R / f"st_{float(s):06.2f}.jpg"), frame(int(round(float(s) * FPS))), [cv2.IMWRITE_JPEG_QUALITY, 92])
def seg(j):
    a, b = j; f = R / f"s{a:05d}.mp4"; tmp = R / f"tmp_s{a:05d}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-threads", "1", str(tmp)], stdin=subprocess.PIPE)
    for i in range(a, b): p.stdin.write(frame(i).tobytes())
    p.stdin.close()
    if p.wait() == 0: tmp.rename(f)
    print("seg", a, flush=True); return f
if __name__ == "__main__":
    A = sys.argv; opt = lambda k, d: A[A.index(k) + 1] if k in A else d
    if "--stills" in A:
        ts = [x for x in A[A.index("--stills") + 1:]]
        with Pool(min(4, len(ts))) as p: p.map(still, ts, chunksize=1)
        sys.exit()
    if "--join" in A:                                                                                       # every segment, then the voice at reel loudness
        L = sorted(R.glob("s[0-9]*.mp4")); need = [x for x in range(0, int(round(DUR * FPS)), 15) if not (R / f"s{x:05d}.mp4").exists()]
        if need: sys.exit(f"missing segments: {need}")
        (R / "list.txt").write_text("".join(f"file '{x.name}'\n" for x in L)); out_, tmp = R / "im_fine_film.mp4", R / "tmp_final.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(R / "list.txt"), "-i", str(WD / "voice/final.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "aresample=192000,volume=6.7dB,alimiter=limit=0.70:attack=3:release=60:level=disabled,aresample=48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(tmp)], check=True); tmp.rename(out_); print(out_); sys.exit()
    a, b = int(float(opt("--from", 0)) * FPS), int(round(float(opt("--to", DUR)) * FPS)); STEP = 15
    with Pool(4) as p: p.map(seg, [(x, min(x + STEP, b)) for x in range(a // STEP * STEP, b, STEP)], chunksize=1)
