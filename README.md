# Headroom

64 face-tracked video effects for talking-head videos, short or long, vertical or landscape, plus captions and sound effects. Effects follow your face and can sit **behind your head**: reel orbits, giant words behind you, glass dashboards, task lists, stamps, speed zooms, chapter cards, name bars and more.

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
$PY scripts/fx.py quick-zoom me.mp4 out.mp4 --start 3 --end 5  # one effect
$PY scripts/fx.py --plan me_effects.json me.mp4 out.mp4 --sfx  # a whole plan, with sound effects
$PY scripts/fx.py --plan me_effects.json me.mp4 check.png --still 4.5   # check frames, in seconds
$PY scripts/fx.py --sheet me.mp4 sheet.png                     # every effect on one frame of your video
$PY scripts/words.py me.mp4                                    # word timings (for captions and timing)
$PY scripts/suggest.py me.mp4                                  # draft a plan from what you say
$PY scripts/previews.py me.mp4                                 # a GIF + still of every effect, plus a gallery page
```
Render options: `--width 2160` (4K), `--fps 60`, `--fast` (Mac hardware encoder), `--sfx`, `--brand brand.json`.

A plan is a list of effects with start and end times:
```json
{"effects": [
  {"fx": "reel-orbit", "start": 3.2, "end": 6.0},
  {"fx": "red-stamp", "start": 8, "end": 10, "text": "NOPE", "sfx": "thud"},
  {"fx": "captions", "start": 0, "end": 999}
]}
```
Every effect and its options are in [SKILL.md](SKILL.md). Effects were renamed to plainer names in December 2026; the old names still work.

**Long videos and landscape:** in a 16:9 frame, effects move into the free space beside you instead of covering your face. Add `"chapters": [{"title": "Pricing", "start": 62}]` to a plan for chapter cards and a progress bar, and use the long-form effects: `chapter-card`, `lower-third`, `screen-share`, `key-points`, `subscribe-button`, `progress-bar`, `quote-card`.

**Brand kit:** copy `brand.example.json` to `brand.json` next to your video (or in this folder). Its `defaults` fill any option an effect leaves unset (colour, name, handle), and `fonts` swaps the font files.

**Speed:** face tracking is saved as `<video>.track.npz`, so re-renders after changing text skip the tracking pass. Delete it, or pass `--no-cache`, to track again.

## Layout
```
scripts/fx.py              entry point
scripts/headroom/core.py   helpers, fonts, the @effect registry, brand kit
scripts/headroom/render.py the two-pass pipeline: track, then draw and encode
scripts/headroom/effects/  one module per category: camera, looks, backdrop, cards, widgets, stickers, longform, text
scripts/headroom/sfx.py    sound effects, generated (no sound files)
scripts/words.py           word timings (Whisper)
scripts/suggest.py         draft a plan from the transcript
scripts/previews.py        GIF + still of every effect on your clip, and a gallery page
tests/smoke.py             renders every effect, vertical and landscape; run it after any change
tests/coverage.py          how much of the face each effect covers, on any clip
```
Add an effect: write a function in the right `effects/` module with `@effect('name', 'what it does')`, then run `.venv/bin/python tests/smoke.py`.

## Credits and licences
- Code: MIT licence, see [LICENSE](LICENSE). The fonts and models below keep their own licences.
- Fonts: SIL Open Font License 1.1 (Permanent Marker: Apache 2.0); licence files are in `fonts/`.
- Models: YuNet (MIT) and MediaPipe Selfie Segmenter (Apache 2.0); see `models/NOTICE.md`.
