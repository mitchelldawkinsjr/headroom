#!/usr/bin/env python3
"""A preview of every effect on your own clip: a looping GIF and a still PNG per effect.

usage: python previews.py input.mp4 [out_folder] [--at SECONDS] [--width 540] [--only name,name]
Tracks one short stretch of the clip once, then draws each effect over it. Effects that crash are listed, not fatal.
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from headroom.render import *  # noqa: F401,F403  (probe, track, smooth, grab, ctx_for, Fx, ...)
from headroom.render import probe, track, smooth, read_frames, grab, ctx_for, Fx, load_cards

GIF_FPS, LENGTH = 12, 2.4


def main():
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
                EFFECTS[name][0](c, f)
                pics.append(Image.fromarray((np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)))
        except Exception as err:
            failed.append(name); print(f'[{k + 1}/{len(names)}] {name}: FAILED {type(err).__name__}: {err}'); continue
        pics[len(pics) * 3 // 5].save(os.path.join(out, f'{name}.png'))
        small = [p.resize((p.width * 360 // p.height, 360) if p.width > p.height else (360, p.height * 360 // p.width), Image.BILINEAR) for p in pics]
        small[0].save(os.path.join(out, f'{name}.gif'), save_all=True, append_images=small[1:], duration=int(1000 / fps), loop=0, optimize=True)
        print(f'[{k + 1}/{len(names)}] {name}', flush=True)
    print(f'\nSaved to {os.path.abspath(out)}' + (f'  ({len(failed)} failed: {", ".join(failed)})' if failed else ''))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
