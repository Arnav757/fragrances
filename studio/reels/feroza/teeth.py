"""Old TV clips: take the interlacing teeth off moving edges, only where a row pattern shows.

    python reels/feroza/teeth.py <folder of doubled frames> [scale]      rewrites u*.jpg into the folder's _c twin
"""
import glob, os, sys
import cv2, numpy as np


def vb(x, s):
    k = cv2.getGaussianKernel(int(s * 6) | 1, s)
    return cv2.sepFilter2D(x, cv2.CV_32F, np.ones((1, 1), np.float32), np.float32(k))


def decomb(im, q=1.0, lo=1.4, hi=3.4, s=3.6):
    f = im.astype(np.float32); g = f.mean(2)
    band = vb(g, 1.0 * q) - vb(g, 3.2 * q)
    sg = np.abs(np.diff(np.sign(band) * (np.abs(band) > .8), axis=0, prepend=0)) > 1
    n = int(29 * q) | 1
    runs = cv2.blur(sg.astype(np.float32), (3, n)) * n
    e = cv2.blur(np.abs(band), (3, int(21 * q) | 1))
    m = np.clip((e - lo) / (hi - lo), 0, 1) * np.clip((runs - 2.4) / 1.6, 0, 1)
    m = cv2.GaussianBlur(cv2.dilate(m, np.ones((int(5 * q) | 1,) * 2)), (0, 0), 2.5 * q)[..., None]
    return np.uint8(np.clip(f * (1 - m) + vb(f, s * q) * m, 0, 255)), m


if __name__ == '__main__':
    a = sys.argv[1].rstrip('/'); q = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
    os.makedirs(a + '_c', exist_ok=True)
    for p in sorted(glob.glob(a + '/u*.jpg')):
        cv2.imwrite(a + '_c/' + os.path.basename(p), decomb(cv2.imread(p), q)[0], [cv2.IMWRITE_JPEG_QUALITY, 97])
