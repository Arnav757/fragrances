"""The picture that shines into the stone: his portrait on a softly lit backdrop, faded at the
edges, so the hair reads as hair and nothing ends in a straight cut."""
import cv2, numpy as np
W = '/home/user/fragrances/studio/work/feroza/'
a = cv2.imread(W + 'img/f1_cut.png', -1)
h, w = a.shape[:2]
g = cv2.cvtColor(a[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
al = a[..., 3].astype(np.float32) / 255
g = np.clip((g - .06) / .84, 0, 1)
g = (.55 * g * g * (3 - 2 * g) + .45 * g) ** 1.45
CW, CH = 1000, 1250
s = .80 * CH / (h * .97)
nw, nh = int(w * s), int(h * s)
g = cv2.resize(g, (nw, nh), interpolation=cv2.INTER_AREA)
al = cv2.resize(al, (nw, nh), interpolation=cv2.INTER_AREA)
G = np.zeros((CH, CW), np.float32)
A = np.zeros((CH, CW), np.float32)
ox, oy = (CW - nw) // 2, int(CH * .115)
ye = min(CH, oy + nh)
G[oy:ye, ox:ox + nw] = g[:ye - oy]
A[oy:ye, ox:ox + nw] = al[:ye - oy]
y, x = np.mgrid[0:CH, 0:CW].astype(np.float32)
cx, cy = CW * .5, CH * .46
back = .62 * np.exp(-(((x - cx) / (CW * .37)) ** 2 + ((y - cy) / (CH * .40)) ** 2) ** 1.2)
# clothes stay quieter than the face
chin = oy + .735 / .97 * nh * .97
G *= 1 - .70 * np.clip((y - chin) / 90, 0, 1)
A *= np.clip((ox + nw - 6 - x) / 90, 0, 1) ** .8
out = G * A + back * (1 - A)
d = np.sqrt(((x - cx) / (CW * .47)) ** 2 + ((y - cy) / (CH * .48)) ** 2)
m = np.clip((1.0 - d) / .34, 0, 1)
out *= m * m * (3 - 2 * m)
f = np.clip((CH * .86 - y) / (CH * .16), 0, 1)
out *= f * f * (3 - 2 * f)
cv2.imwrite(W + 'tex/card.png', np.uint8(np.clip(out, 0, 1) * 255 + .5))
print(out.shape, float(out.max()), 'chin', chin)
