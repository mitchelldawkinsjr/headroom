"""Sound effects, made from maths (no sound files, nothing to license). One track for the whole video, mixed under your audio."""
import wave
import numpy as np

SR = 48000
# the sound each category gets when --sfx is on; any effect can override with "sfx": "<name>" or "none"
DEFAULT = {'camera': 'whoosh', 'looks': 'whoosh', 'backdrop': 'thud', 'cards': 'pop', 'widgets': 'click', 'stickers': 'thud', 'longform': 'whoosh', 'text': 'none'}


def _t(d): return np.arange(int(SR * d)) / SR


def whoosh():
    t = _t(0.55); n = np.random.default_rng(1).standard_normal(len(t))
    k = np.hanning(31); n = np.convolve(n, k / k.sum(), 'same')  # soften the hiss
    return n * np.sin(np.pi * t / t[-1]) ** 2 * 0.9


def pop():
    t = _t(0.14); f = 700 * np.exp(-t * 12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 30)


def thud():
    t = _t(0.4); n = np.random.default_rng(2).standard_normal(len(t)) * np.exp(-t * 60) * 0.4
    return (np.sin(2 * np.pi * 62 * t) * np.exp(-t * 9) + n) * 0.9


def click():
    t = _t(0.04)
    return (np.sin(2 * np.pi * 3200 * t) * 0.5 + np.random.default_rng(3).standard_normal(len(t)) * 0.3) * np.exp(-t * 160)


def ding():
    t = _t(0.7)
    return (np.sin(2 * np.pi * 880 * t) + 0.5 * np.sin(2 * np.pi * 1320 * t)) * np.exp(-t * 6) * 0.5


SOUNDS = {'whoosh': whoosh, 'pop': pop, 'thud': thud, 'click': click, 'ding': ding}


def track(hits, dur, volume=0.5):
    """hits: [(seconds, sound name)]. Returns a mono float array dur seconds long."""
    out = np.zeros(int(SR * dur) + SR, np.float32)
    for at, name in hits:
        if name not in SOUNDS: raise SystemExit(f"Unknown sfx '{name}'. Pick one of: {', '.join(SOUNDS)}, none")
        s = SOUNDS[name](); i = int(max(0.0, at) * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    return np.clip(out[:int(SR * dur)] * volume, -1, 1)


def write_wav(path, x):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())


if __name__ == '__main__':  # self-check
    x = track([(0.1, n) for n in SOUNDS], 1.5)
    assert x.shape == (SR * 3 // 2,) and np.abs(x).max() <= 1 and np.abs(x).max() > 0.05
    print('sfx ok')
