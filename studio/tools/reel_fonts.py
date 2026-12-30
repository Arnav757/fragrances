"""Cut the static weights hrithik_edit.py asks for by name; cairo cannot pick a weight out of a variable font."""
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

D = Path(sys.argv[1])
for src, w, name in (("Unbounded[wght].ttf", 900, "Unbounded Black"), ("Outfit[wght].ttf", 600, "Outfit SemiBold")):
    f = instantiateVariableFont(TTFont(D / src), {"wght": w})
    for r in f["name"].names:
        r.string = {1: name, 16: name, 4: name, 2: "Regular", 17: "Regular", 6: name.replace(" ", "")}.get(r.nameID, r.toUnicode())
    f["OS/2"].usWeightClass, f["head"].macStyle = 400, 0
    f["OS/2"].fsSelection = (f["OS/2"].fsSelection & ~0x21) | 0x40
    f.save(D / (name.replace(" ", "-") + "-static.ttf"))
