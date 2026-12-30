"""Timeline for ANDAR KYA HAI? Every spoken word is Ranbir's own voice; every shot starts where his mouth fits it."""
FPS, DUR = 30, 29.5
DROP = 8.0                                             # the song comes in here: "tum saath ho", 2:21 in the song
# phrase: (start in the recording, end, start in the reel)
VOICE = dict(kise=(1.33, 2.40, .30), sona=(2.42, 4.50, 1.55), padi=(4.94, 5.56, 4.53), andar=(6.97, 7.60, 6.60), again=(6.97, 7.60, 26.85))
def at(ph, s): return VOICE[ph][2] + s - VOICE[ph][0]
W = {"KISE": at("kise", 1.39), "CHAHIYE": at("kise", 1.66), "MAN": at("sona", 2.46), "KA": at("sona", 2.74), "SONA": at("sona", 2.89), "AANKH": at("sona", 3.42), "KI": at("sona", 3.76), "MOTI": at("sona", 3.88), "TI": at("sona", 4.14),
     "KISE2": at("padi", 5.02), "PADI": at("padi", 5.28), "ANDAR": at("andar", 7.03), "KYA": at("andar", 7.32), "HAI": at("andar", 7.42)}
# shot, film frame at the start of the phrase, speed: found by matching his mouth to the sound
LIPS = dict(kise=("stern2", 48.5, 1.0, 1.30), sona=("grin", 30.5, 1.25, 2.40), aankh=("tears", 593.0, 1.25, 3.36), padi=("stern2", 115.0, 1.0, 4.90), andar=("whisper", 34.5, 1.25, 6.90))
def lips(k, t):
    """Film frame of phrase k at reel time t."""
    n, i, sp, s = LIPS[k]; ph = "sona" if k == "aankh" else k; return n, i + (t - at(ph, s)) * 24 * sp
FALL, LAND = 3.60, 4.15                                # the pearl leaves the word, the pearl lands
CUT = dict(sona=1.50, aankh=2.50, dark=5.34, dive=7.52); WALK = 5.45       # the screen goes dark, then we walk up to the pearl
# the song, seconds after 2:21.0 (three timed lyric sheets, half lines estimated from the 7.5 s phrase)
SONG = {k: DROP + v for k, v in dict(tum=.35, yana=2.25, kya=4.15, farq=4.80, hai1=5.65, bedard=8.18, zindagi=9.95, hai=11.85, agar=15.35, saath=16.25).items()}
CUT.update(farq=DROP + 3.95, burst=DROP + 8.10, still=DROP + 11.67, end=DROP + 15.20)
