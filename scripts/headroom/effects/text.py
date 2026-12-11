"""text effects."""
from ..core import *


def caption_chunks(words, n=3, gap=0.6):
    """Group word timings into short lines: at most n words, and a pause longer than gap starts a new line."""
    out = []
    for w in words:
        if out and len(out[-1]) < n and w['s'] - out[-1][-1]['e'] <= gap: out[-1].append(w)
        else: out.append([w])
    return out


@effect('captions', 'word-by-word captions under your chin: the word you are saying pops in your colour')
def fx_captions(c, e):
    words = cached(e, 'w', lambda: json.load(open(e.o['words'])))
    chunks = cached(e, 'c', lambda: caption_chunks(words, int(e.o.get('words_per_line', 3))))
    line = next((ch for ch in chunks if ch[0]['s'] - 0.05 <= c.t < ch[-1]['e'] + 0.25), None)
    if not line: return
    up = str(e.o.get('upper', 'true')).lower() != 'false'
    size = c.W * float(e.o.get('size', 0.075)); kind = e.o.get('font', 'bold'); hi = rgb(e.o.get('color'), YELLOW)
    ims = []
    for w in line:
        s = w['w'].upper() if up else w['w']; on = w['s'] <= c.t < w['e'] + 0.05
        ims.append((text_img(s, size, kind, fill=hi if on else (255, 255, 255), stroke=max(2, int(size * 0.09)), shadow=int(size * 0.12)),
                    1.0 + 0.12 * (1 - ease_out((c.t - w['s']) / 0.15)) if on else 1.0, font(kind, size).getlength(s)))
    gap = font(kind, size).getlength(' '); total = sum(a for _, _, a in ims) + gap * (len(ims) - 1)  # space by the letters, not the padded images
    k = min(1.0, c.W * 0.9 / total)  # shrink a long line to fit the width
    y = float(e.o['y']) * c.H if 'y' in e.o else min(max(c.fy + c.fw * 1.9, c.H * 0.66), c.H * 0.84)
    x = (c.W - total * k) / 2
    for im, s, adv in ims:
        place(c, im, x + adv * k / 2, y, k * s); x += (adv + gap) * k

