#!/usr/bin/env python3
"""Draft an effects plan from what you say. A starting point to review, not a final edit.

usage: python suggest.py input.mp4     (needs input.words.json from words.py)
Writes input_suggested.json and prints it. Rename it to input_effects.json once it looks right.
Videos over 90 seconds get the long-form treatment: effects 25 s apart, chapters, a name card and a subscribe button.
"""
import json, os, re, sys

NUMBER = re.compile(r'^\$?\d[\d,.]*(k|m|b|%|x)?$', re.I)
KEYWORDS = {  # effect -> words that trigger it; the word itself becomes the effect's text
    'red-stamp': {'no', 'never', 'wrong', 'rejected', 'stop', 'fake', 'nope', 'denied'},
    'flame-word': {'fire', 'hot', 'insane', 'crazy', 'wild', 'viral'},
    'confetti-word': {'finally', 'launched', 'won', 'celebrate', 'done', 'shipped'},
    'quick-zoom': {'secret', 'truth', 'actually', 'important', 'listen', 'honestly'},
    'follow-button': {'follow', 'subscribe'},
}
WORD_FX = {w: fx for fx, ws in KEYWORDS.items() for w in ws}
NO_TEXT = {'quick-zoom', 'follow-button'}
CHAPTER_WORDS = {'first', 'second', 'third', 'next', 'finally', 'lastly', 'step'}
LONG = 90.0


def clean(w): return re.sub(r"[^\w%$.,']", '', w['w'].strip()).strip('.,').lower()


def chapters(words, dur, min_gap=30.0):
    """A chapter wherever a sentence starts with a signpost word ("first", "next", "finally"), at least min_gap apart."""
    out, last = [], -1e9
    for k, w in enumerate(words):
        starts_sentence = k == 0 or words[k - 1]['w'].strip().endswith(('.', '?', '!'))
        if clean(w) in CHAPTER_WORDS and starts_sentence and w['s'] - last >= min_gap and w['s'] < dur - 15:
            title = ' '.join(x['w'].strip(',.') for x in words[k + 1:k + 5]).capitalize()
            out.append({'title': title or 'Next', 'start': round(max(0.0, w['s'] - 0.3), 2)}); last = w['s']
    return out


def suggest(words, dur, gap=None, length=2.5):
    """One effect at most every `gap` seconds, on the first number or keyword in each stretch."""
    long = dur > LONG; gap = gap or (25.0 if long else 4.0)
    out, last = [], -1e9
    for k, w in enumerate(words):
        word = clean(w)
        if not word or w['s'] - last < gap: continue
        start, end = round(max(0.0, w['s'] - 0.2), 2), round(min(dur, w['s'] + length), 2)
        if NUMBER.match(word):
            label = ' '.join(x['w'].strip(',.') for x in words[max(0, k - 2):k])
            e = {'fx': 'drag-resize', 'text': word.upper()} if word.endswith('x') else {'fx': 'growth-graph', 'to': word.upper(), 'text': label}
        elif word in WORD_FX:
            fx = WORD_FX[word]; e = {'fx': fx} if fx in NO_TEXT else {'fx': fx, 'text': word.upper()}
        else: continue
        out.append({**e, 'start': start, 'end': end}); last = w['s']
    plan = {'effects': out}
    if long:
        plan['effects'] = [{'fx': 'lower-third', 'start': 1.0, 'end': 5.0}] + out + [{'fx': 'subscribe-button', 'start': round(max(0.0, dur - 20), 2), 'end': round(max(0.0, dur - 17), 2)}]
        ch = chapters(words, dur)
        if ch: plan['chapters'] = ch
    return plan


def main():
    if len(sys.argv) != 2: sys.exit(__doc__)
    base = os.path.splitext(sys.argv[1])[0].removesuffix('.words')
    wf = base + '.words.json'
    if not os.path.exists(wf): sys.exit(f'{wf} not found: run words.py on the video first')
    words = json.load(open(wf))
    if not words: sys.exit('No words found in the transcript.')
    plan = suggest(words, words[-1]['e'] + 1.0)
    out = base + '_suggested.json'
    json.dump(plan, open(out, 'w'), indent=1)
    print(json.dumps(plan, indent=1))
    print(f"\n{len(plan['effects'])} effects" + (f", {len(plan['chapters'])} chapters" if plan.get('chapters') else '') + f" suggested, saved to {out}")


if __name__ == '__main__':
    main()
