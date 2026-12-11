# Headroom

57 face-tracked video effects for talking-head videos, plus captions and sound effects. Effects follow your face and can sit **behind your head**: orbits, giant backdrop words, glass widgets, checklists, stamps, speed ramps and more.

Made to be driven by Claude as a skill (`/effects`), but it is a plain command-line tool too.

![every effect on one frame](docs/sheet.jpg)

## Set up
```bash
bash scripts/setup.sh          # needs ffmpeg and Python 3.10+; prints READY
```

## Use
```bash
PY=.venv/bin/python
$PY scripts/fx.py --list                                      # all effects, by category
$PY scripts/fx.py lean-in me.mp4 out.mp4 --start 3 --end 5     # one effect
$PY scripts/fx.py --plan me_effects.json me.mp4 out.mp4 --sfx  # a whole plan, with sound effects
$PY scripts/fx.py --plan me_effects.json me.mp4 check.png --still 4.5   # check frames, in seconds
$PY scripts/fx.py --sheet me.mp4 sheet.png                     # every effect on one frame of your video
$PY scripts/words.py me.mp4                                    # word timings (for captions and timing)
$PY scripts/suggest.py me.mp4                                  # draft a plan from what you say
```
Render options: `--width 2160` (4K), `--fps 60`, `--fast` (Mac hardware encoder), `--sfx`, `--brand brand.json`.

A plan is a list of effects with start and end times:
```json
{"effects": [
  {"fx": "orbit", "start": 3.2, "end": 6.0},
  {"fx": "reject-stamp", "start": 8, "end": 10, "text": "NOPE", "sfx": "thud"},
  {"fx": "captions", "start": 0, "end": 999}
]}
```
Every effect and its options are in [SKILL.md](SKILL.md).

**Brand kit:** copy `brand.example.json` to `brand.json` next to your video (or in this folder). Its `defaults` fill any option an effect leaves unset (colour, name, handle), and `fonts` swaps the font files.

**Speed:** face tracking is saved as `<video>.track.npz`, so re-renders after changing text skip the tracking pass. Delete it, or pass `--no-cache`, to track again.

## Layout
```
scripts/fx.py              entry point
scripts/headroom/core.py   helpers, fonts, the @effect registry, brand kit
scripts/headroom/render.py the two-pass pipeline: track, then draw and encode
scripts/headroom/effects/  one module per category: camera, looks, backdrop, cards, widgets, stickers, text
scripts/headroom/sfx.py    sound effects, generated (no sound files)
scripts/words.py           word timings (Whisper)
scripts/suggest.py         draft a plan from the transcript
tests/smoke.py             renders every effect; run it after any change
```
Add an effect: write a function in the right `effects/` module with `@effect('name', 'what it does')`, then run `.venv/bin/python tests/smoke.py`.

## Credits and licences
- Started from the "45 starter video effects for Claude" pack credited to @vibha.in.progress, then extended with help from Grok, Sol and Claude. **No licence has been chosen for the code yet**, so check with the original author before redistributing.
- Fonts: SIL Open Font License 1.1 (Permanent Marker: Apache 2.0); licence files are in `fonts/`.
- Models: YuNet (MIT) and MediaPipe Selfie Segmenter (Apache 2.0); see `models/NOTICE.md`.
