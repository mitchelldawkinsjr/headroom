#!/usr/bin/env python3
"""How much of the face each effect covers. usage: .venv/bin/python tests/coverage.py video.mp4 [--max 15]
Exits non-zero if an effect that should keep clear of the face covers more than --max percent of it."""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
from headroom.render import *  # noqa: F401,F403
from headroom.render import probe, track, smooth, read_frames, grab, ctx_for, Fx, load_cards

# these change the whole picture, you included, on purpose (camera moves, grades, dimming, recolouring, shrinking you)
ALLOWED = {'led-sign', 'news-cut', 'red-poster', 'you-in-grid', 'captions', 'chapter-card', 'screen-share'}


def coverage(src, length=2.4, short=360):
    fr, fps, dur, sw, sh, _ = probe(src, 12)
    if sw <= sh: W = short; H = int(round(short * sh / sw / 2)) * 2
    else: H = short; W = int(round(short * sw / sh / 2)) * 2
    t0 = max(0.0, dur / 2 - length / 2); i0 = int(round(t0 * fps)); n = max(1, int(min(length, dur) * fps))
    masks, faces = track(src, fr, fps, W, H, range(i0, i0 + n), i0, i0 + n)
    sm = smooth([faces.get(i) for i in range(i0, i0 + n)], fps)
    if sm is None: sm = np.tile([W / 2, H * 0.33, W * 0.15], (n, 1))
    frames = list(read_frames(src, W, H, fr, ss=i0 / fps, t=n / fps + 0.05))[:n]
    thumbs = [Image.fromarray(f) for f in (grab(src, dur * (j + 0.5) / 10, W, H) for j in range(10)) if f is not None]
    yy, xx = np.ogrid[:H, :W]; out = {}
    if not any(faces.get(i) for i in range(i0, i0 + n)):  # no one in the clip (a test pattern): stand in a head and shoulders
        fx, fy, fw = sm[0]; person = ((((xx - fx) / (fw * 0.9)) ** 2 + ((yy - fy) / (fw * 1.2)) ** 2 < 1) | ((abs(xx - fx) < fw * 1.6) & (yy > fy + fw)))
        masks = {i: (person * 255).astype(np.uint8) for i in range(i0, i0 + n)}
    for name in EFFECTS:
        if CATEGORY[name] in ('camera', 'looks') or name in ALLOWED: continue
        f = Fx({'fx': name, 'start': t0, 'end': t0 + length}, fps)
        if name in CARD_FX: f.cards = load_cards(None, thumbs)
        worst = 0.0
        for j in range(0, len(frames), 3):
            i = i0 + j; c = ctx_for(frames[j], i, i / fps, fps, W, H, masks, sm, i0, 1.0); c.lt = i / fps - t0
            how = WIDE.get(name, {})
            if how.get('pre') and wide(c):  # an intended zoom first: compare against the zoomed frame
                b = ctx_for(frames[j], i, i / fps, fps, W, H, masks, sm, i0, 1.0); b.lt = c.lt; how['pre'](b, f); base, fx, fy, fw = b.img, b.fx, b.fy, b.fw
            else: base = c.img.copy(); fx, fy, fw = c.fx, c.fy, c.fw
            run_effect(c, f)
            face = ((xx - fx) / (fw * 0.6)) ** 2 + ((yy - fy) / (fw * 0.8)) ** 2 < 1
            worst = max(worst, float((np.abs(c.img - base).mean(2) > 0.08)[face].mean()))
        out[name] = round(worst * 100)
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('--max', type=float, default=15)
    a = ap.parse_args(); res = coverage(a.src)
    bad = {k: v for k, v in res.items() if v > a.max}
    for k, v in sorted(res.items(), key=lambda x: -x[1])[:12]: print(f'{v:3d}%  {k}')
    print(f'\n{len(bad)} effect(s) over {a.max:.0f}%: {", ".join(bad) or "none"}')
    sys.exit(1 if bad else 0)
