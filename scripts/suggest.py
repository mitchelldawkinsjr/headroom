#!/usr/bin/env python3
"""Draft an effects plan from what you say. A starting point to review, not a final edit.

usage: python suggest.py input.mp4     (needs input.words.json from words.py)
Writes input_suggested.json and prints it. Rename it to input_effects.json once it looks right.
"""
import json, os, re, sys

NUMBER = re.compile(r'^\$?\d[\d,.]*(k|m|b|%|x)?$', re.I)
KEYWORDS = {  # word -> (effect, extra options); the word itself becomes the effect's text
    'reject-stamp': {'no', 'never', 'wrong', 'rejected', 'stop', 'fake', 'nope', 'denied'},
    'fire-word': {'fire', 'hot', 'insane', 'crazy', 'wild', 'viral'},
    'confetti-slam': {'finally', 'launched', 'won', 'celebrate', 'done', 'shipped'},
    'lean-in': {'secret', 'truth', 'actually', 'important', 'listen', 'honestly'},
    'tap': {'follow', 'subscribe'},
}
WORD_FX = {w: fx for fx, ws in KEYWORDS.items() for w in ws}
NO_TEXT = {'lean-in', 'tap'}


def suggest(words, dur, gap=4.0, length=2.5):
    """One effect at most every `gap` seconds, on the first number or keyword in each stretch."""
    out, last = [], -1e9
    for k, w in enumerate(words):
        raw = w['w'].strip(); word = re.sub(r"[^\w%$.,']", '', raw).strip('.,').lower()
        if not word or w['s'] - last < gap: continue
        start, end = round(max(0.0, w['s'] - 0.2), 2), round(min(dur, w['s'] + length), 2)
        if NUMBER.match(word):
            label = ' '.join(x['w'].strip(',.') for x in words[max(0, k - 2):k])
            e = {'fx': 'select-resize', 'text': word.upper()} if word.endswith('x') else {'fx': 'liquid-glass-graph', 'to': word.upper(), 'text': label}
        elif word in WORD_FX:
            fx = WORD_FX[word]; e = {'fx': fx} if fx in NO_TEXT else {'fx': fx, 'text': word.upper()}
        else: continue
        out.append({**e, 'start': start, 'end': end}); last = w['s']
    return {'effects': out}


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
    print(json.dumps(plan, indent=1)); print(f"\n{len(plan['effects'])} effects suggested, saved to {out}")


if __name__ == '__main__':
    main()
