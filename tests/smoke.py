#!/usr/bin/env python3
"""Smoke test: every effect renders on a 3-second made-up clip without crashing, plus one real render with captions,
sound effects, the brand kit and check frames. Run: .venv/bin/python tests/smoke.py   (takes about a minute)"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out'); FX = os.path.join(HERE, '..', 'scripts', 'fx.py')
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
os.makedirs(OUT, exist_ok=True)
clip = os.path.join(OUT, 'clip.mp4')
run = lambda *a: subprocess.run([sys.executable, FX, *a], check=True)

# a vertical test clip with a tone, so the audio path is tested too
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=size=360x640:rate=30:duration=3', '-f', 'lavfi', '-i', 'sine=frequency=220:duration=3',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', clip], check=True)
json.dump([{'w': w, 's': 0.3 + k * 0.4, 'e': 0.6 + k * 0.4} for k, w in enumerate('this is a smoke test'.split())], open(os.path.join(OUT, 'clip.words.json'), 'w'))
json.dump({'defaults': {'color': '#ff3b30', 'handle': '@smoke'}}, open(os.path.join(OUT, 'brand.json'), 'w'))

# 1. every effect, one frame each: --sheet exits non-zero if any effect crashed
run('--sheet', clip, os.path.join(OUT, 'sheet.png'), '--at', '1.5', '--width', '540')

# 2. a real render: captions + sound effects + brand kit, then the same plan again from the tracking cache
plan = os.path.join(OUT, 'plan.json')
json.dump({'effects': [{'fx': 'reject-stamp', 'start': 0.5, 'end': 2}, {'fx': 'captions', 'start': 0, 'end': 3}, {'fx': 'apple-toggles', 'start': 1, 'end': 2.5}]}, open(plan, 'w'))
run('--plan', plan, clip, os.path.join(OUT, 'render.mp4'), '--width', '360', '--sfx')
run('--plan', plan, clip, os.path.join(OUT, 'check.png'), '--still', '1.2', '--width', '360')
assert os.path.exists(os.path.join(OUT, 'check.png'))
probe = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type:format=duration', '-of', 'json', os.path.join(OUT, 'render.mp4')],
                                  capture_output=True, text=True, check=True).stdout)
assert {s['codec_type'] for s in probe['streams']} == {'video', 'audio'}, probe
assert abs(float(probe['format']['duration']) - 3) < 0.3, probe

# 3. the pieces with their own logic
from headroom.effects.text import caption_chunks
assert [len(x) for x in caption_chunks([{'w': 'a', 's': 0, 'e': .2}, {'w': 'b', 's': .3, 'e': .5}, {'w': 'c', 's': 2, 'e': 2.2}])] == [2, 1]
from headroom import sfx
assert abs(sfx.track([(0.1, 'pop')], 1).max()) > 0.05
import suggest
p = suggest.suggest([{'w': 'we', 's': 0, 'e': .2}, {'w': 'hit', 's': .3, 'e': .5}, {'w': '197K', 's': .6, 'e': 1}, {'w': 'rejected', 's': 6, 'e': 6.5}], 10)
assert [e['fx'] for e in p['effects']] == ['liquid-glass-graph', 'reject-stamp'], p
print('\nSMOKE TEST PASSED. Look at', os.path.join(OUT, 'sheet.png'))
