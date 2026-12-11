#!/usr/bin/env python3
"""A preview of every effect on your own clip: a looping GIF and a still PNG per effect.

usage: python previews.py input.mp4 [out_folder] [--at SECONDS] [--width 540] [--only name,name]
       python previews.py --gallery [out_folder]      (just rewrite index.html from the previews already there)
Tracks one short stretch of the clip once, then draws each effect over it. Effects that crash are listed, not fatal.
Also writes index.html: a page of every preview, by category, to open in a browser or share on your network.
"""
import argparse, html, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from headroom.render import *  # noqa: F401,F403  (probe, track, smooth, grab, ctx_for, Fx, ...)
from headroom.render import probe, track, smooth, read_frames, grab, ctx_for, Fx, load_cards

GIF_FPS, LENGTH = 12, 2.4


TITLE = {'camera': 'Camera moves', 'looks': 'Looks and grades', 'backdrop': 'Behind your head', 'cards': 'Cards and reels',
         'widgets': 'Widgets and UI', 'stickers': 'Stickers and text on top', 'longform': 'Long-form videos', 'text': 'Captions'}


def write_gallery(out):
    by = {}
    for n, (_, d) in EFFECTS.items():
        if os.path.exists(os.path.join(out, f'{n}.gif')): by.setdefault(CATEGORY[n], []).append((n, d))
    body = ''
    for cat, items in by.items():
        body += f'<h2>{TITLE.get(cat, cat)} <small>{len(items)}</small></h2><div class="grid">'
        for n, d in items:
            body += f'<figure><a href="{n}.gif"><img loading="lazy" src="{n}.png" data-gif="{n}.gif" alt="{n}"></a><figcaption><b>{n}</b>{html.escape(d)}</figcaption></figure>'
        body += '</div>'
    total = sum(len(v) for v in by.values())
    page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Headroom effects</title>
<style>
:root{{color-scheme:light dark;--bg:#fff;--fg:#1a1a1a;--mute:#666;--line:#e5e5e5;--card:#fafafa}}
@media (prefers-color-scheme:dark){{:root{{--bg:#121212;--fg:#eee;--mute:#999;--line:#2a2a2a;--card:#1b1b1b}}}}
body{{font:16px/1.5 system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--fg);margin:0 auto;padding:28px 20px;max-width:1240px}}
h1{{font-size:28px;margin:0}} p{{color:var(--mute);margin:4px 0 0}}
h2{{font-size:14px;text-transform:uppercase;letter-spacing:.07em;color:var(--mute);margin:36px 0 12px}} h2 small{{font-weight:400}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:16px}}
figure{{margin:0;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--card)}}
figure img{{width:100%;aspect-ratio:16/9;object-fit:cover;display:block;background:#000}}
figcaption{{padding:10px 14px 14px;font-size:14px;color:var(--mute)}} figcaption b{{display:block;color:var(--fg);font-size:15px}}
</style></head><body>
<h1>Headroom: {total} video effects</h1>
<p>Each one plays as you scroll to it. Tap one to open it full size.</p>
{body}
<script>
// swap each still for its GIF when it scrolls into view, so the page loads fast
const io=new IntersectionObserver(es=>es.forEach(e=>{{if(e.isIntersecting){{e.target.src=e.target.dataset.gif;io.unobserve(e.target)}}}}),{{rootMargin:'200px'}});
document.querySelectorAll('img[data-gif]').forEach(i=>io.observe(i));
</script></body></html>'''
    open(os.path.join(out, 'index.html'), 'w').write(page)
    return total


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == '--gallery':
        out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'previews')
        print(f'index.html: {write_gallery(out)} effects'); return 0
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src'); ap.add_argument('out', nargs='?', default=None)
    ap.add_argument('--at', type=float, help='where the 2.4 s preview starts (default: the middle)')
    ap.add_argument('--width', type=int, default=540, help='short side of the previews')
    ap.add_argument('--only', help='comma-separated effect names')
    a = ap.parse_args()
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'previews')
    os.makedirs(out, exist_ok=True)
    fr, fps, dur, sw, sh, _ = probe(a.src, GIF_FPS)
    t0 = a.at if a.at is not None else max(0.0, dur / 2 - LENGTH / 2)
    t0 = min(t0, max(0.0, dur - LENGTH))
    if sw <= sh: W = a.width; H = int(round(a.width * sh / sw / 2)) * 2
    else: H = a.width; W = int(round(a.width * sw / sh / 2)) * 2
    aw = 540 if sw <= sh else int(round(540 * sw / sh / 2)) * 2; ah = int(round(aw * sh / sw / 2)) * 2
    i0 = int(round(t0 * fps)); n = int(LENGTH * fps)
    masks, faces = track(a.src, fr, fps, aw, ah, range(i0, i0 + n), i0, i0 + n)
    sm = smooth([faces.get(i) for i in range(i0, i0 + n)], fps)
    if sm is None: sm = np.tile([aw / 2, ah * 0.33, aw * 0.15], (n, 1))
    frames = list(read_frames(a.src, W, H, fr, ss=i0 / fps, t=n / fps + 0.05))[:n]
    thumbs = [Image.fromarray(f) for f in (grab(a.src, dur * (j + 0.5) / 10, aw, ah) for j in range(10)) if f is not None]
    words = os.path.splitext(a.src)[0] + '.words.json'
    names = a.only.split(',') if a.only else list(EFFECTS)
    failed = []
    for k, name in enumerate(names):
        if name == 'captions' and not os.path.exists(words): print(f'[{k + 1}/{len(names)}] captions: skipped (run words.py first)'); continue
        f = Fx({'fx': name, 'start': t0, 'end': t0 + LENGTH}, fps)
        if name in CARD_FX: f.cards = load_cards(None, thumbs)
        if name == 'captions': f.o['words'] = words
        try:
            pics = []
            for j, frame in enumerate(frames):
                i = i0 + j; t = i / fps
                c = ctx_for(frame, i, t, fps, W, H, masks, sm, i0, W / aw); c.lt = t - t0
                run_effect(c, f)
                pics.append(Image.fromarray((np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)))
        except Exception as err:
            failed.append(name); print(f'[{k + 1}/{len(names)}] {name}: FAILED {type(err).__name__}: {err}'); continue
        pics[len(pics) * 3 // 5].save(os.path.join(out, f'{name}.png'))
        small = [p.resize((p.width * 360 // p.height, 360) if p.width > p.height else (360, p.height * 360 // p.width), Image.BILINEAR) for p in pics]
        small[0].save(os.path.join(out, f'{name}.gif'), save_all=True, append_images=small[1:], duration=int(1000 / fps), loop=0, optimize=True)
        print(f'[{k + 1}/{len(names)}] {name}', flush=True)
    write_gallery(out)
    print(f'\nSaved to {os.path.abspath(out)}' + (f'  ({len(failed)} failed: {", ".join(failed)})' if failed else ''))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
