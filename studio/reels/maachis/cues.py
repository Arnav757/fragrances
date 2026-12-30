"""Timeline for TU BATA: the storyteller's questions by the light of one flame, then "Tu Koi Aur Hai".

Song: "Tu Koi Aur Hai" (Tamasha, 7:20), started together with the reel at 3:10. Lyric sheet: "tu koi aur hai, teri na hadein" 3:24.86, next line 3:39.50.
Words inside the line: from the captions of the official 1:48 video, where the same phrase is sung (tu 6.60, koi 8.92, aur 10.76, hai 13.16, second half 16.24 and 18.84, next line 21.0).
"""
FPS, DUR = 30, 32.8
SONG0 = 190.0
DROP = 204.86 - SONG0                                       # 14.86
_k = 14.64 / 14.40
SUNG = {k: DROP + v * _k for k, v in dict(tu=0.0, koi=2.32, aur=4.16, hai=6.56, teri=9.64, hadein=12.24, next=14.40).items()}
# his real lines: seconds in the screen recording (from his jaw and hands) -> where the reel plays them, always at natural speed, so his voice can be laid in later
# the recording starts at about 1:42.6 of the scene video (youtube qG6A1iI5vig), so his lines sit at 2:09 to 2:34 there: dar lagta hai / apni kahani 26.8 to 32, kaayar 33.1, kisse darta 34.4 to 38, tu bata 40 to 45.9, dil 45.5 to 48.5, chahta kya hai tu 49.6 to 51
REC = dict(faces=40.0, group2=26.75, listen=33.62, tears=46.1, teller=2.45, lean=3.86, bow=73.38, rise=77.0, plead=23.0, kneel=6.55)
def idx(shot, rec): return (rec - REC[shot]) * 24
CUT = dict(hook=0.0, mujhse=2.70, kaayar=5.55, whip=6.50, yahaan=6.95, bata=9.75, bol=10.50, dil=11.15, tu=13.15, dead=14.34, drop=DROP)
CUT.update(kaa=5.62, yar=5.97)
# when each word is on (reel seconds); the old man's own rhythm where his mouth shows it
W = dict(dar=.50, lagta=.86, hai=1.30, apni=3.02, kahani=3.32, mujhse=3.72, pooch=4.12, raha=4.34, hai2=4.56, kisse=7.05, darta=7.42, kaun=8.30, yahaan=8.72, tu1=9.84, bata=10.02, bol=10.66, kya=11.22, tere=11.50, dil=11.78, andar=12.40, chahta=13.22, kya2=13.52, tu=13.86)
# after the drop: one word, one face; each face burns away on the next word
S = SUNG
CUT.update(koi=S["koi"], aur=S["aur"], hai=S["hai"], box=S["hai"] + 1.15, fuse=S["teri"], free=S["hadein"], end=S["next"])
MORE = [("s2_burn", "posters", DROP), ("s3_free", "box", CUT["box"]), ("s3_free", "free", CUT["free"]), ("s3_free", "end", CUT["end"])]
