"""Timeline for LISTEN AGAIN. Reel time = song time: the song starts at its own 0:00 on the reel's first frame.

Voice phrases: start and end inside the take, when they land in the reel, and each word (start, end inside the take).
Song lines: when she sings them, the middle of three independent timed lyric sheets for the 5:41 album track (they agree within 0.4 s).
"""
FPS, DUR = 30, 39.8
P = {
    "wrong":   (0.00, 1.66, 0.55, [("you've", .00, .26), ("been", .26, .38), ("hearing", .38, .64), ("this", .64, .88), ("song", .88, 1.12), ("wrong", 1.12, 1.52)]),
    "she":     (2.60, 4.64, 3.80, [("she", 2.66, 2.84), ("isn't", 2.84, 3.14), ("the", 3.14, 3.24), ("one", 3.24, 3.42), ("asking", 3.42, 3.74), ("him", 3.74, 3.96), ("to", 3.96, 4.10), ("stay", 4.10, 4.48)]),
    "he":      (5.62, 6.38, 6.82, [("he", 5.68, 5.86), ("is", 5.86, 6.22)]),
    "boy":     (7.52, 9.12, 10.10, [("the", 7.58, 7.66), ("boy", 7.66, 7.94), ("he", 7.94, 8.12), ("left", 8.12, 8.34), ("behind", 8.34, 8.96)]),
    "tie":     (9.50, 10.46, 12.35, [("for", 9.56, 9.68), ("a", 9.68, 9.82), ("tie", 9.82, 10.30)]),
    "salary":  (10.90, 11.80, 13.75, [("and", 10.96, 11.10), ("a", 11.10, 11.20), ("salary", 11.20, 11.66)]),
    "morning": (12.92, 13.72, 15.95, [("every", 13.00, 13.22), ("morning", 13.22, 13.58)]),
    "years":   (13.72, 14.50, 17.05, [("for", 13.78, 13.98), ("years", 13.98, 14.40)]),
    "one":     (14.58, 15.98, 18.55, [("he's", 14.66, 14.86), ("asked", 14.86, 15.08), ("for", 15.08, 15.24), ("one", 15.24, 15.46), ("thing", 15.46, 15.84)]),
    "listen":  (16.94, 17.86, 21.20, [("listen", 17.00, 17.22), ("again", 17.22, 17.72)]),
}
W_ = {k: [(w, v[2] + s - v[0], v[2] + e - v[0]) for w, s, e in v[3]] for k, v in P.items()}
def ws(k, i=0): return W_[k][i][1]
def we(k, i=-1): return W_[k][i][2]
SONG = [("pal bhar thehar jaao", 24.49), ("dil ye sambhal jaaye", 28.35), ("kaise tumhein roka karoon", 32.55), (None, 40.03)]          # next line starts after the reel ends
B = dict(hook=(0, 3.45), she=(3.45, 9.55), boy=(9.55, 15.55), tally=(15.55, 20.75), listen=(20.75, 24.20), l1=(24.20, 28.10), l2=(28.10, 32.30), l3=(32.30, 39.80))
