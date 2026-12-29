"""SHUTTLE: a birthday reel for Deepika Padukone, told by the thing she let drop. Song on top in Instagram, from 0:58.

    python reels/shuttle/film.py --stills 1.0 3.0 ...  |  --from 0 --to 36  |  --join      (same switches as reels/feroza/film.py)"""
import argparse, subprocess, sys, time
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import cv2, numpy as np
import kit as K
import importlib.util
sp = importlib.util.spec_from_file_location('ferozafilm', Path(__file__).resolve().parents[1] / 'feroza/film.py'); FF = importlib.util.module_from_spec(sp); sys.modules['ferozafilm'] = FF; sp.loader.exec_module(FF)
FF.R = Path(K.D) / 'render'; FF.N = round(K.T['dur'] * 30); FF.SEG = 15; K.B.T = K.T
import scenes as S
FF.scene = lambda t: [getattr(S, n) for n, a in [('rush', 0)] + [(k, v) for k, v in K.T.items() if k != 'dur'] if t >= a - 1e-4][-1]
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--stills', type=float, nargs='*'); p.add_argument('--from', dest='a', type=float); p.add_argument('--to', dest='b', type=float); p.add_argument('--join', action='store_true'); p.add_argument('--jobs', type=int, default=4)
    A = p.parse_args(); FF.OUT = Path(K.D) / 'stills'; FF.R.mkdir(exist_ok=True)
    if A.stills is not None:
        with Pool(min(A.jobs, len(A.stills))) as q: print(q.map(FF.still, A.stills, 1))
    elif A.a is not None:
        with Pool(A.jobs) as q:
            for k, s in q.imap_unordered(FF.seg, range(int(A.a * 30 / 15 + 1e-6), min(-(-FF.N // 15), -(-round(A.b * 30) // 15)))): print(k, s, flush=True)
        print('DONE', flush=True)
    if A.join:
        L = sorted(FF.R.glob('s[0-9]*.mp4')); assert len(L) == -(-FF.N // 15), len(L)
        (FF.R / 'list.txt').write_text(''.join(f"file '{s.name}'\n" for s in L))
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(FF.R / 'list.txt'), '-i', K.D + 'voice/final.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', str(FF.R / 'tmp_joined.mp4')], check=True)
        (FF.R / 'tmp_joined.mp4').rename(FF.R / 'shuttle.mp4'); print('joined')
