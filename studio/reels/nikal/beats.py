"""Timeline for BAAHAR NIKAL: the storyteller scene from Tamasha in his own voice (phone recording), then "Tu Koi Aur Hai" added in Instagram.

VOICE: name -> (from, to, where): seconds in the recording, and the reel second where `from` lands. Lips stay in sync because the picture uses the same numbers:
film frame = (phone second + SYNC - start of the shot in the film recording) * 24.
"""
FPS, DUR, SYNC = 30, 37.3, 17.09
VOICE = dict(dar=(11.34, 11.82, .40), lagta=(12.34, 13.27, .98), apni=(13.82, 15.96, 2.02), kaayar=(15.98, 16.64, 4.16), kisse=(18.66, 20.02, 5.22), kaun=(20.40, 21.86, 6.74), bata=(26.70, 27.27, 8.48), bol=(28.00, 28.86, 9.06),
             andar=(29.79, 32.02, 9.99), tu=(33.23, 35.04, 12.57), main=(39.05, 40.52, 15.09), heer=(45.98, 49.88, 16.76), farebi=(51.65, 52.56, 20.83), dhoke=(53.86, 54.68, 21.92), nikal=(57.92, 60.76, 22.92))
START = dict(group2=26.75, listen=33.62, faces=40.0, tears=46.1, bow=73.38, rise=77.0)            # where each shot begins in the film recording
def frame(shot, line, t):
    """The film frame that was on screen when this moment of the line was said."""
    a, _, at = VOICE[line]; return (t - at + a + SYNC - START[shot]) * 24
CUT = dict(ask=0.0, kahani=2.0, kaayar=4.14, crowd=5.10, bata=8.40, andar=9.90, dead=14.42, main=15.02, heer=16.70, waste=18.52, farebi=20.80, dhoke=21.90, nikal=22.90, drop=25.86, koi=28.22, aur=30.09, hai=32.53, black=34.90)
SUNG = dict(tu=25.86, koi=28.22, aur=30.09, hai=32.53)                                            # reel seconds when the words are sung if the song starts with the reel at 2:59
# subtitles: (line number, reel second, word)
_L = dict(dar=[(11.41, "dar")], lagta=[(12.41, "lagta"), (12.76, "hai?")], apni=[(13.88, "apni"), (14.24, "kahani"), (14.79, "mujhse"), (15.03, "pooch"), (15.26, "raha"), (15.55, "hai?")], kaayar=[(16.03, "kaayar.")], kisse=[(18.74, "kisse"), (19.40, "darta"), (19.63, "hai?")],
          kaun=[(20.47, "hai"), (20.88, "kaun"), (21.12, "yahaan?")], bata=[(26.75, "bata.")], bol=[(28.06, "bol,"), (28.20, "apni"), (28.48, "kahani.")], andar=[(29.85, "kya"), (30.05, "hai"), (30.64, "tere"), (31.13, "dil"), (31.40, "ke"), (31.50, "andar?")],
          tu=[(33.29, "chahta"), (33.95, "kya"), (34.09, "hai"), (34.33, "tu?")], main=[(39.11, "main..."), (39.42, "main"), (39.86, "kya"), (40.02, "chahta"), (40.18, "hoon?")], heer=[(46.08, "dil"), (46.26, "mein"), (46.81, "heer"), (47.10, "liye,"), (47.88, "aur"), (47.98, "heer"), (48.40, "khoje"), (49.02, "veeraane"), (49.52, "mein.")],
          farebi=[(51.72, "farebi.")], dhoke=[(53.93, "dhokebaaz.")], nikal=[(57.97, "baahar"), (58.10, "nikal."), (58.65, "baahar"), (58.88, "nikal."), (60.02, "baahar"), (60.24, "nikal.")])
W = {k: [(p - VOICE[k][0] + VOICE[k][2], w) for p, w in v] for k, v in _L.items()}
