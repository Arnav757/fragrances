# Rebuilding "I'm Fine" (film cut)

Run everything from `studio/work/ved/`, with the studio venv. The recordings, photos and voice are not in git.

1. `lib/filmframes.py <recording> clips/<shot> <start> <end> x y w h` for each shot, then `lib/filmplates.py clips/<shot> --matte --slow`.
   Shots: whisper, smile, tears, stern1, bath, faces, kneel, plead, gasp, rise, teller.
2. `lm.py <shot> ...` marks eyes, mouth and chin; `eye.py` sharpens the close-up of his eye.
   mediapipe needs protobuf 4.25: install it to a separate folder and put that on `PYTHONPATH`, so the shared venv stays as it is.
3. `still.py <photo> ...` and `stlm.py` cut out and mark the photos used in the burst.
4. `words.py` finds the word times in the voiceover and `crowd.py` makes the other voices.
   Then `reels/im_fine_film_audio.py work/ved` mixes, and `env.py` saves loudness per frame.
5. `reels/im_fine_film.py work/ved` renders in pieces; `--from`/`--to` redo a part, `--stills` draws single frames, `--join` makes the final file.

Word times live in `reels/fine_cues.py`. Change a time there and both picture and sound follow.
