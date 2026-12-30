"""Timeline of TU KISI RAIL SI (Masaan, the night by the river). His own voice, then "Tu Kisi Rail Si" added in Instagram from its first second: the song's opening is only music for 18 seconds, then it sings the line he has just said."""
FPS, DUR = 30, 45.0
CUT = dict(hook=0.0, rail=3.60, her=6.25, pul=7.15, bhaag=10.30, dukh=13.90, back=18.15, fair=26.60, water=33.70, end=43.60)
# name -> (recording, second it starts there, ends there, reel second at which it starts)
VOICE = dict(shayari=(1, .62, 2.30, 1.23), rail=(1, 10.62, 12.85, 4.13), pul=(1, 15.68, 18.0, 7.33), bhaag=(2, 6.02, 8.60, 10.63), dukh=(2, 28.32, 30.45, 14.08))
_W = dict(shayari=[(.74, "humko"), (1.12, "shayari"), (1.59, "pasand"), (1.95, "hai.")], rail=[(10.74, "tu"), (10.88, "kisi"), (11.23, "rail"), (11.69, "si"), (11.87, "guzarti"), (12.44, "hai")], pul=[(15.80, "main"), (16.02, "kisi"), (16.41, "pul"), (16.75, "sa"), (16.95, "thartharata"), (17.66, "hoon")],
          bhaag=[(6.14, "bhaag"), (6.46, "ke"), (6.62, "jaana"), (6.99, "hoga"), (7.23, "na,"), (7.39, "toh"), (7.55, "bhaag"), (7.89, "bhi"), (8.08, "lenge.")], dukh=[(28.44, "saala"), (28.77, "ye"), (28.89, "dukh"), (29.09, "kaahe"), (29.31, "khatam"), (29.65, "nahi"), (29.77, "hota"), (30.04, "be?")])
WORDS = {k: [(round(p - VOICE[k][1] + VOICE[k][3], 3), w) for p, w in v] for k, v in _W.items()}          # reel second, word
LAG = {1: .165, 2: 0.0}                                                                                     # in the first phone recording the sound comes this much after the lips (measured on the closed lips of humko and pasand)
def rec(line, t): return t - VOICE[line][3] + VOICE[line][1] - LAG[VOICE[line][0]]                                               # second in the recording that belongs to this moment of the reel
SUNG = dict(tu=18.2, guzarti=22.0, again=26.9, main=34.0, thar=39.4)                                         # when the song is started together with the reel
# the train: front of the train on screen, px, and its speed
def train_x(t):
    v = 610.0; t0 = 4.12; return 1080 - v * (t - t0), v
def train2_x(t): v = 1080.0; return -1700 - v * (t - 7.15), v
LIGHTS_OUT = 13.16                                                                                          # her window goes dark, just after "lenge"
