"""TU BATA, the cover: the matchbox label with the reel's name on it.   python studio/reels/maachis_cover.py work/ved out.png"""
import sys
from pathlib import Path
out = Path(sys.argv[2]).resolve(); sys.path.insert(0, str(Path(__file__).parent / "maachis")); import cues as C, s3_free as F, cv2
im = F.free(C.CUT["free"] + 1.10, 852, "TU BATA", 985); cv2.imwrite(str(out), (im.clip(0, 1) * 255 + .5).astype("uint8")); print(out.name, im.shape)
