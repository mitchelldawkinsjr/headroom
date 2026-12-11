---
name: effects
description: Headroom. Add any of 64 video effects to a talking-head video, short or long, vertical or landscape (reel orbit, spotlight, big word behind, glass dashboard, task progress, growth graph, red stamp, quick zoom, speed zoom, message pops, toggle card, chapter cards, lower-third name bars, screen share bubble, key points, word-by-word captions and more), with optional sound effects. Effects track the speaker's face and can sit behind their head. Use when the user types /effects, names one of the effects, or asks to add an effect, captions, zoom, grade, sticker, sound effect or animation to their video.
---

# Headroom: 64 face-tracked video effects

The user is usually not technical. Keep replies short and friendly, do the work for them, and never ask them to run commands themselves.

All paths below are relative to this skill's folder (the folder this SKILL.md is in). Use its absolute path in commands. `PY` below means `.venv/bin/python` (on Windows `.venv\Scripts\python.exe`).

## 1. First run: set up (once)
Run `bash scripts/setup.sh`. It prints `READY` when done (the first time takes 1 to 3 minutes).
- `NEED_FFMPEG`: install it for them. On a Mac: `brew install ffmpeg` (if `brew` is missing, tell them to install Homebrew from brew.sh first). On Windows: `winget install ffmpeg`.
- `NEED_PYTHON`: install Python 3.12 (Mac: `brew install python@3.12`, Windows: `winget install Python.Python.3.12`), then run setup again.

## 2. Get the video and the effect
- Video: the user drags the file into the chat, or gives a path. A vertical phone video works best.
- Effect: from `/effects <name>`, or from what they describe. Match their words to the tables below. Unsure? Make a preview sheet (step 5) and let them pick by eye, or show `PY scripts/fx.py --list`.
- Brand kit: if they have a look (colours, handle, fonts), write `brand.json` next to their video once, copied from `brand.example.json`. Every effect then uses it, so you don't repeat `color`/`handle` per effect.

## 3. Find the timing
- If they say "on the word X" or "when I say ...", run `PY scripts/words.py <video>` and use those times.
- If they want ideas, run `PY scripts/words.py <video>` then `PY scripts/suggest.py <video>`: it drafts `<video-name>_suggested.json` from numbers and strong words in the transcript. Review it with them, then use it as the plan.
- If they give no timing, apply the effect for the whole clip, or ask which part (one short question).
- Short windows look best: 1.5 to 4 seconds per effect.

## 4. Draft, check, render
1. Write the plan next to their video as `<video-name>_effects.json`:
   ```json
   {"effects": [
     {"fx": "reel-orbit", "start": 3.2, "end": 6.0},
     {"fx": "big-word-behind", "start": 14.0, "end": 16.3, "text": "CLAUDE", "sfx": "thud"},
     {"fx": "captions", "start": 0, "end": 999}
   ]}
   ```
2. Check frames first (takes seconds): `PY scripts/fx.py --plan <plan.json> <video> <folder>/check.png --still 4.5,15.2`, using the middle of each effect. Look at the PNGs yourself. Fix the text, timing or options if something looks off (covers the face, cut off by the edge, unreadable). Face tracking is saved as `<video-name>.track.npz`, so checks and renders after the first one skip the tracking pass.
3. Render: `PY scripts/fx.py --plan <plan.json> <video> <video-name>_effects.mp4`. The output keeps their original audio. Options:
   - `--sfx` adds a sound at the start of every effect (whoosh for camera moves, thud for slams, pop for cards, click for widgets), mixed under their voice. `--sfx-volume 0.3` for quieter. Any effect can pick its own with `"sfx": "whoosh|pop|thud|click|ding|none"`; that one plays even without `--sfx`.
   - `--width 2160` for 4K (slower). `--fps 60` keeps a 60 fps video smooth (2x slower; default caps at 30). `--fast` uses the Mac's hardware encoder (much faster, slightly bigger file).
4. Tell them where the file is. Remind them in one line to watch it before posting: it drafts, they approve.

A single effect needs no plan: `PY scripts/fx.py reel-orbit <video> <out.mp4> --start 3 --end 6 --text "..." --opt key=value`.

## 5. Long videos (3–5 minutes) and landscape
- Landscape (16:9) works: effects built for a vertical frame move into the free space beside the speaker, so nothing covers the face. Add `"layout": "full"` to an effect to force the vertical layout.
- Use effects sparingly in long videos: one every 20–30 seconds, on key moments. For videos over 90 s, `suggest.py` does this by itself and adds a `lower-third` at the start, a `subscribe-button` near the end and draft chapters.
- Chapters: list them once in the plan and a `chapter-card` at each one plus a `progress-bar` with marks are made for you:
  ```json
  {"chapters": [{"title": "Why this matters", "start": 0}, {"title": "Pricing", "start": 62.5}], "effects": [ ... ]}
  ```
- Long renders print an estimate up front and the time left as they go.

## 6. Preview every effect on their video
`PY scripts/fx.py --sheet <video> <folder>/sheet.png --at 4.5` puts all 64 effects on the same frame of their video, in one image with names under each. Great for "which one should I use?".

## The 64 effects

### Camera moves (8)
| `fx` name | What it does | Options (all optional) |
|---|---|---|
| `face-lock` | Corner brackets snap onto your face, the camera follows you | `zoom` (default 1.35), `text` (tag) |
| `quick-zoom` | A fast punch-in on one word | `zoom` (default 1.45, max 2), `speed` |
| `freeze-arrow` | Freezes the frame and points at you with a hand-drawn arrow | `text` (label), `color`, `label_x` |
| `phone-shrink` | Your video shrinks into an Instagram reel card | `text` (handle) |
| `tunnel-spin` | The frame tunnels into itself, spinning | `ratio`, `speed`, `spin` |
| `slow-zoom` | A slow cinematic push-in to your face while the room melts out of focus | `zoom` (default 1.6), `blur` |
| `corner-zoom` | The camera pushes into one top corner and a see-through liquid glass graph pops beside your head (line climbs, number counts up), pulls back, then the other corner with a second, related bar graph. Your head stays in front | `text` (two labels with `\|`), `to` (two numbers with `\|`, e.g. `197K\|672K`), `zoom` (default 2.0) |
| `speed-zoom` | The camera surges in with motion blur while a speed-curve panel above your head ramps 1x to 4x and back | `to` (top speed, default 4), `zoom` (default 1.35) |

### Looks and grades (6)
| `fx` name | What it does | Options (all optional) |
|---|---|---|
| `spotlight` | Kills the lights, keeps you lit | `text` (glowing word behind you), `color`, `push` |
| `moody-grade` | A moody colour grade | `grade` (`moody-grade`, `bw`, `warm`, `cool`, `pop`) |
| `before-after` | A before and after slider sweeps across you | `grade` (the "after" look) |
| `glitch-bar` | A glitchy uninstall bar breaks the frame apart | `text` |
| `dot-build` | Your shot builds out of glowing dots, then snaps to the full picture | `color`, `cell` |
| `edit-timeline` | A dark red film grade with an editing timeline, a REC timecode and a glowing playhead | `text` (title), `sub`, `tc` |

### Behind your head (13)
| `fx` name | What it does | Options (all optional) |
|---|---|---|
| `big-word-behind` | A giant word drops in behind you | `text`, `color` (hex), `font` (`bold` or `serif`) |
| `receipt-print` | Prints your instructions like a receipt into the wall above your head | `text` (lines joined with `\|`) |
| `key-rain` | Keyboard keys rain down behind you | `text` (keys with `\|`), `count` |
| `magazine-cover` | You become a magazine cover, title behind your head | `text` (title), `lines` (with `\|`), `issue`, `color` |
| `red-poster` | Black and white you, a giant red word behind, three lines slam in | `text` (red word), `lines` (with `\|`), `tag` |
| `pastel-profile` | Lavender room, giant word behind you, a profile card gets followed | `text`, `name`, `handle` |
| `headline-pile` | Your own headlines pile up behind your head, then a total pops in front | `text` (`headline::meta\|...`), `total`, `label` |
| `news-cut` | News pages cut on one word, locked in a red box behind your head | `text` (the word, default Claude), `color` |
| `led-sign` | The lights drop and a glowing LED sign types itself out behind you | `text` (lines with `\|`), `color`, `push` |
| `cross-out-word` | One huge serif word wipes in behind your head, then a red line crosses it out | `text`, `at` (seconds into the effect when the strike lands, default 0.6) |
| `crayon-word` | A red crayon writes your word behind your head, then underlines it and flies off | `text` |
| `flame-word` | A huge white word slams in behind your head with a flickering flame beside it | `text`, `emoji` (default 🔥) |
| `confetti-word` | A word slams in above your head and confetti bursts out, some behind you, some in front | `text`, `count` (default 140) |

### Cards and reels (12)
| `fx` name | What it does | Options (all optional) |
|---|---|---|
| `reel-pile` | Reels pile up behind your head, one every quarter second | `images` (folder of screenshots or clips), `size` |
| `tile-arc` | Numbered tiles fan out in an arc above your head | `text` (tile names joined with `\|`) |
| `reel-orbit` | Your reels circle your head: in front at the bottom, behind at the top | `images`, `count`, `speed`, `size` |
| `pill-clicks` | Grid-paper room, reel boards behind you, a cursor clicks blue pills | `text` (pills with `\|`), `images` |
| `grid-wall` | Your reels grid fills the wall behind you while a counter ticks up | `images`, `count`, `label` |
| `tier-list` | A tier list drops in and Claude flies into S tier | `title`, `item`, `others` |
| `broll-panel` | B-roll on top with a price-tag sticker, you below | `images`, `text` (tag) |
| `phone-fan` | Your reels fan out like a hand of phones under a headline | `images`, `text` (lines with `\|`) |
| `reel-carousel` | Your reels spin around you in a 3D carousel, then slow to a stop | `images`, `count`, `size`, `turns` |
| `you-in-grid` | You shrink into the centre tile of your 3x3 profile grid on frosted glass, then 8 reels pop in around you, one per frame, with Instagram view counts on every tile | `images` (folder of your reels or covers), `views` (9 counts with `\|`, the 9th is yours) |
| `card-fan` | Your reel covers deal into a fan behind your head, one card at a time | `images` (folder of your covers), `count` (default 13) |
| `logo-orbit` | Your logos pop onto white tiles and spin round your head: in front at your chest, behind at the top | `images` (folder of logo PNGs), `count`, `size`, `speed` |

### Widgets and UI (11)
| `fx` name | What it does | Options (all optional) |
|---|---|---|
| `todo-card` | A checklist card beside your head ticks off as you talk | `text` (items with `\|`), `ticks` (video seconds with `\|`), `title` |
| `follow-button` | A Follow button pops up and flips to Following | `at` (video second of the flip), `x`, `y` (0 to 1), `color` |
| `countdown-clock` | A 3, 2, 1 flip clock above your head | `from` |
| `task-progress` | A Claude task list under your chin: each step spins, then ticks green | `text` (`step::meta\|...`), `title` |
| `glass-dashboard` | Frosted glass widgets and mini artifacts float around your head, plus an Edited by Claude pill | `text` (big number), `name`, `handle`, `look` (`simple` for the 3-widget version) |
| `comment-typing` | A comment bar types a word and posts it | `text` (default EFFECTS) |
| `growth-graph` | A liquid glass card under your chin: a green graph climbs while the number counts up | `text` (label), `from`, `to` (e.g. `197K`, `59%`), `color` |
| `toggle-card` | A phone settings card under your chin flips its switches on, one line at a time | `text` (rows with `\|`), `ticks` (seconds with `\|`), `color` |
| `message-pops` | Message notifications pop in one after another, creamy glass with a soft glow, stacking up above the bottom of the frame | `text` (messages with `\|`), `title` (default Messages), `y` |
| `drag-resize` | A blue selection box with handles grabs your number above your head and a cursor drags it bigger | `text` (default 2X) |
| `silence-trim` | A dark panel above your head shows your voice; the red dotted silence on both ends collapses until only your words are left | none |

### Stickers and text on top (6)
| `fx` name | What it does | Options (all optional) |
|---|---|---|
| `red-stamp` | A big red stamp slams onto the screen | `text`, `color`, `angle`, `y` |
| `marker-doodles` | Marker doodles draw themselves around you | `text` (label), `color` |
| `headline-slide` | A headline card slides down and pushes you to the bottom half | `text` (lines with `\|`), `hl` (highlighted word), `pill` |
| `headline-zoom` | A punch-in with a two-line headline, the second line in a white box | `text` (lines with `\|`), `zoom` |
| `tape-strip` | A level strip of yellow tape with your line lands on your chest, kept off your face | `text` |
| `cutout-word` | A big word over a colour block with your next word cut out of it, so the video shows through the letters | `text` (two words with `\|`), `color` |

### Long-form videos (3–5 min) (7)
| `fx` name | What it does | Options (all optional) |
|---|---|---|
| `chapter-card` | The frame softens and a chapter title rises in the middle, then clears. Usually made for you from `chapters` in the plan | `text` (title), `sub` (e.g. `Chapter 02`), `color` |
| `lower-third` | Your name and title slide in on a bar at the bottom corner, on the side away from your face | `text` (name; default from brand kit), `sub` (title or handle), `color` |
| `screen-share` | Your screen recording or a picture fills the frame and you shrink into a round bubble in the corner | `src` (a video or image file), `corner` (`right` or `left`), `size` (default 0.3) |
| `key-points` | A dark glass card beside you builds a bullet list one point at a time | `text` (points with `\|`), `ticks` (seconds into the effect with `\|`), `title`, `color` |
| `subscribe-button` | A subscribe button and bell pop up beside you; a cursor clicks it and the bell rings. No platform logos | `text` (button label), `at` (seconds in when it clicks), `color` |
| `progress-bar` | A thin bar along the bottom fills as the video plays, with chapter marks. Usually made for you from `chapters` | `marks` (seconds with `\|`), `color`. Use `start` 0 and `end` 999 |
| `quote-card` | A line you said in big italic serif type with a quote mark, beside you (above your head in vertical video) | `text`, `by` (who said it), `color` |

### Captions (1)
| `fx` name | What it does | Options (all optional) |
|---|---|---|
| `captions` | Word-by-word captions under your chin; the word being said pops in your colour. Needs `words.py` first. Use one for the whole clip | `color` (highlight), `size`, `font`, `upper` (`false` for normal case), `words_per_line`, `y` |

**Named looks** (same effect, a fancier look; they don't add to the count):
- `glitter-spotlight` = `spotlight` with `look=sparkle`: the room goes dark, golden rays burst from behind your head, a big gold word with a shine sweep, twinkling sparkles and a glow around you. `text` (the word), `color`, `push`.
- `magazine-cover` with `look=editorial`: a soft warm film look, a classic serif masthead behind your head, an issue line and elegant cover lines. `text` (masthead), `issue`, `lines` (3 lines with `\|`), `right` (lines with `\|`), `color`, `accent`, `lines_y`, `right_y`.
- `growth-graph` with `look=bento`: the climbing graph moves to a smoked glass screen behind your head, with glass bento tiles in front of you (a donut, a KPI, bars). `text`, `from`, `to`, `donut` (`29%::label`), `kpi` (`672K::label`), `bars` (`197\|140\|124::label`).
- `toggle-card` sits above you, tucked behind your head, with a gentle zoom (`pos=below` for the old under-the-chin card; `overlap`, `zoom`).


Names from before the 11 Dec 2026 rename still work, so old plans keep rendering: e.g. `orbit` = `reel-orbit`, `lean-in` = `quick-zoom`, `reject-stamp` = `red-stamp`, `apple-toggles` = `toggle-card`. Short aliases work too: `fire`, `stamp`, `confetti`, `ramp`, `follow`, `countdown`, `cover`, `rain`, `toggles`, `notifications`.

## Rules
- Never cover the face. Everything either goes behind the person or avoids the face by itself; if a check frame still shows text over the face, move it (`x`, `y`) or shorten the text.
- Effects run in the order listed. Put camera effects (`face-lock`, `quick-zoom`, `spotlight`) first when they overlap others. `captions` always goes on top by itself.
- Zoom never goes past 2x, so the video stays sharp.
- Sound effects are simple built-in starter sounds. For music, use their editor (CapCut works well).
- These are starter versions. Be honest about that if the user compares them to a reel they saw.
