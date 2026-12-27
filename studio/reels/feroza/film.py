"""7TH STONE: a birthday reel for Salman Khan, told by the turquoise on his wrist. The song goes on top in Instagram, from 0:07, together with the reel.

    python reels/feroza/film.py --stills 0.3 1.9 ...     full-size frames into work/feroza/stills
    python reels/feroza/film.py --from 0 --to 8          pieces of 15 frames, several at a time
    python reels/feroza/film.py --join                   pieces + sound
"""
import argparse, subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import cv2, numpy as np
import base as B
R = Path(B.D) / 'render'
N = round(B.T['dur'] * B.FPS)
SEG = 15


def scene(t):
    import scenes1 as A
    for name, fn in (('ring', 'ring'), ('crowd', 'crowd'), ('shades', 'shades'), ('strip', 'strip'), ('drop', 'drop'), ('end', 'end')):
        pass
    order = [('hero', A.hero), ('wrist', A.wrist), ('copy', A.copy), ('bad', A.bad), ('veins', A.veins)]
    late = ['burst', 'drop', 'strip', 'shades', 'crowd', 'ring', 'end']
    f = A.six
    for k, g in order:
        if t >= B.T[k] - 1e-4:
            f = g
    for k in late:
        if t >= B.T[k] - 1e-4:
            import scenes2 as C
            f = getattr(C, k)
    return f


def draw(i):
    cv2.setNumThreads(1)
    t = i / B.FPS
    f = scene(t)(t, i)
    kw = {}
    if isinstance(f, tuple):
        f, kw = f
    return B.develop(f.astype(np.float32), i, **kw)


def still(t):
    t0 = time.time()
    im = draw(round(t * B.FPS))
    cv2.imwrite(str(OUT / f'f{t:06.2f}.png'), np.uint8(im * 255 + .5))
    return t, round(time.time() - t0, 1)


def seg(k):
    f, tmp, t0, n = R / f's{k:05d}.mp4', R / f't{k:05d}.mp4', time.time(), min(SEG, N - k * SEG)
    p = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{B.W}x{B.H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16',
                          '-pix_fmt', 'yuv420p', '-threads', '1', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', str(tmp)], stdin=subprocess.PIPE)
    for j in range(n):
        p.stdin.write(np.uint8(draw(k * SEG + j) * 255 + .5).tobytes())
    p.stdin.close()
    assert p.wait() == 0
    tmp.rename(f)
    return k, round(time.time() - t0, 1)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', type=float, nargs='*'); ap.add_argument('--from', dest='a', type=float); ap.add_argument('--to', dest='b', type=float)
    ap.add_argument('--join', action='store_true'); ap.add_argument('--jobs', type=int, default=4); ap.add_argument('--out')
    A = ap.parse_args()
    R.mkdir(exist_ok=True)
    OUT = Path(A.out or B.D + 'stills'); OUT.mkdir(parents=True, exist_ok=True)
    if A.stills is not None:
        with Pool(min(A.jobs, len(A.stills))) as p:
            print(p.map(still, A.stills, 1))
    elif A.a is not None:
        with Pool(A.jobs) as p:
            for k, s in p.imap_unordered(seg, range(int(A.a * B.FPS / SEG + 1e-6), min(-(-N // SEG), -(-round(A.b * B.FPS) // SEG)))):
                print(k, s, flush=True)
        print('DONE', flush=True)
    if A.join:
        S = sorted(R.glob('s[0-9]*.mp4')); assert len(S) == -(-N // SEG), len(S)
        (R / 'list.txt').write_text(''.join(f"file '{s.name}'\n" for s in S))
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(R / 'list.txt'), '-i', B.D + 'voice/final.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', str(R / 'tmp_joined.mp4')], check=True)
        (R / 'tmp_joined.mp4').rename(R / 'seventh_stone.mp4')
        print('joined')
