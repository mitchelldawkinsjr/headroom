"""Headroom: video effects that track your face and can sit behind your head.

One effect:    python fx.py orbit in.mp4 out.mp4 --start 3.2 --end 6
Many effects:  python fx.py --plan plan.json in.mp4 out.mp4
Quick check:   python fx.py --plan plan.json in.mp4 check.png --still 4.5
Preview all:   python fx.py --sheet in.mp4 sheet.png --at 4.5
List them:     python fx.py --list
"""
import tempfile, time
from .core import *
from . import effects, sfx  # noqa: F401  (importing effects registers them)


# ---------- video in/out + tracking ----------
def probe(path, max_fps=30):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,r_frame_rate:format=duration',
                                   '-of', 'json', path], capture_output=True, text=True, check=True).stdout)
    vs = next(s for s in j['streams'] if s['codec_type'] == 'video')
    num, den = vs['r_frame_rate'].split('/'); fps = float(num) / float(den or 1)
    png = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True, check=True).stdout
    h, w = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR).shape[:2]
    has_audio = any(s['codec_type'] == 'audio' for s in j['streams'])
    fr = vs['r_frame_rate'] if fps <= max_fps + 0.5 else str(max_fps)
    return fr, min(fps, float(max_fps)), float(j['format']['duration']), w, h, has_audio


def read_frames(path, W, H, fr, ss=0.0, t=None):
    seek = (['-ss', f'{ss:.4f}'] if ss > 0 else []) + (['-t', f'{t:.4f}'] if t else [])
    p = subprocess.Popen(['ffmpeg', '-v', 'error', *seek, '-i', path, '-vf', f'fps={fr},scale={W}:{H}:flags=bicubic,format=rgb24', '-f', 'rawvideo', '-'],
                         stdout=subprocess.PIPE, bufsize=10 ** 8)
    n = W * H * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    finally:
        if p.poll() is None: p.kill(); p.wait()  # wait before closing the pipe, or ffmpeg logs a broken pipe
        p.stdout.close(); p.wait()


def grab(path, at, W, H):
    """One frame at a time, by seeking (fast)."""
    return next(read_frames(path, W, H, '30', ss=at, t=0.2), None)


def guided(I, p, r=8, eps=2e-3):
    box = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1))
    mI, mp_ = box(I), box(p); a = (box(I * p) - mI * mp_) / (box(I * I) - mI * mI + eps); b = mp_ - a * mI
    return np.clip(box(a) * I + box(b), 0, 1)


class Tracker:
    def __init__(self, aw, ah):
        import mediapipe as mp
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.core.base_options import BaseOptions
        self.mp = mp
        self.seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(ROOT, 'models', 'selfie_segmenter.tflite')),
            running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True, output_category_mask=False))
        self.fd = cv2.FaceDetectorYN.create(os.path.join(ROOT, 'models', 'yunet.onnx'), '', (aw, ah), 0.6, 0.3, 20)
        self.prev = None

    def __call__(self, rgb, ms):
        img = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        ms_ = self.seg.segment_for_video(img, ms).confidence_masks
        m = ms_[-1].numpy_view().astype(np.float32); m = m.reshape(m.shape[0], m.shape[1])
        if m.shape[:2] != rgb.shape[:2]: m = cv2.resize(m, (rgb.shape[1], rgb.shape[0]))
        m = guided(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255, m)
        m = np.clip((m - 0.5) * 1.6 + 0.5, 0, 1)
        if self.prev is not None: m = 0.65 * m + 0.35 * self.prev
        self.prev = m
        _, f = self.fd.detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
        face = None
        if f is not None and len(f):
            r = max(f, key=lambda r: r[2] * r[3] * r[-1]); face = (r[0] + r[2] / 2, r[1] + r[3] / 2, r[2])
        else:
            rows = np.where((m > 0.5).sum(1) > m.shape[1] * 0.01)[0]
            if len(rows):
                top = rows[0]; band = m[top:top + max(4, int(m.shape[0] * 0.06))] > 0.5; xs = np.where(band.any(0))[0]
                fw = max(8.0, (xs.max() - xs.min()) * 0.8); face = (float(xs.mean()), top + fw * 0.7, fw)
        return (m * 255).astype(np.uint8), face


def smooth(vals, fps, tau=0.18):
    idx = [i for i, v in enumerate(vals) if v is not None]
    if not idx: return None
    arr = np.array([vals[i] if vals[i] is not None else (np.nan,) * 3 for i in range(len(vals))], np.float64)
    for k in range(3):
        col = arr[:, k]; good = ~np.isnan(col); col[~good] = np.interp(np.where(~good)[0], np.where(good)[0], col[good]); arr[:, k] = col
    a = 1 - math.exp(-1 / (fps * tau))  # forward then backward pass, so the smoothing has no lag
    for i in range(1, len(arr)): arr[i] = arr[i - 1] + a * (arr[i] - arr[i - 1])
    for i in range(len(arr) - 2, -1, -1): arr[i] = arr[i + 1] + a * (arr[i] - arr[i + 1])
    return arr


class Ctx: pass


class Fx:
    def __init__(self, d, fps):
        self.name = d['fx']; self.start = float(d['start']); self.end = float(d['end']); self.d = max(0.05, self.end - self.start)
        self.o = {k: v for k, v in d.items() if k not in ('fx', 'start', 'end')}; self.state = {}; self.cards = []


def load_cards(folder, thumbs):
    out = []
    if folder and os.path.isdir(folder):
        for n in sorted(os.listdir(folder)):
            p = os.path.join(folder, n); ext = n.lower().rsplit('.', 1)[-1]
            if ext in ('jpg', 'jpeg', 'png', 'webp'): out.append(Image.open(p).convert('RGB'))
            elif ext in ('mp4', 'mov', 'm4v', 'webm'):
                cap = cv2.VideoCapture(p); cap.set(cv2.CAP_PROP_POS_MSEC, 1000); ok, fr = cap.read(); cap.release()
                if ok: out.append(Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)))
    return out or thumbs




# ---------- tracking cache: re-renders after a text tweak skip pass 1 ----------
def cache_path(src): return os.path.splitext(src)[0] + '.track.npz'


def load_cache(src, key):
    try:
        z = np.load(cache_path(src), allow_pickle=False)
        if str(z['key']) != key: return {}, {}
        idx = z['idx'].tolist()
        return dict(zip(idx, z['masks'])), {i: (None if np.isnan(f[0]) else tuple(f)) for i, f in zip(idx, z['faces'])}
    except (OSError, KeyError, ValueError):
        return {}, {}


def save_cache(src, key, masks, faces):
    idx = sorted(masks)
    faces_arr = np.array([faces[i] if faces.get(i) is not None else (np.nan,) * 3 for i in idx], np.float64).reshape(-1, 3)
    masks_arr = np.stack([masks[i] for i in idx]) if idx else np.zeros((0, 1, 1), np.uint8)
    try: np.savez_compressed(cache_path(src), key=key, idx=np.array(idx, np.int64), masks=masks_arr, faces=faces_arr)
    except OSError as err: print(f'(could not save the tracking cache: {err})')


def track(src, fr, fps, aw, ah, need, i0, i1):
    """Masks and face boxes for the frame numbers in need, from the cache where it has them."""
    st = os.stat(src); key = f'{os.path.abspath(src)}|{st.st_size}|{int(st.st_mtime)}|{aw}x{ah}|{fr}'
    masks, faces = load_cache(src, key)
    missing = sorted(set(need) - set(masks))
    if not missing:
        if need: print('Pass 1: tracking from cache', flush=True)
        return masks, faces
    print(f'Pass 1: tracking you ({len(missing)} frames)...', flush=True)
    todo = set(missing); a, b = missing[0], min(missing[-1] + 1, i1)
    trk = Tracker(aw, ah); last = None
    for k, frame in enumerate(read_frames(src, aw, ah, fr, ss=a / fps, t=(b - a) / fps + 0.05)):
        i = a + k
        if i >= b: break
        if i not in todo: continue
        if last != i - 1: trk.prev = None  # no blending across a gap
        masks[i], faces[i] = trk(frame, int(i / fps * 1000)); last = i
    save_cache(src, key, masks, faces)
    return masks, faces


def ctx_for(frame, i, t, fps, W, H, masks, sm, i0, sc):
    c = Ctx(); c.W, c.H, c.t, c.fps = W, H, t, fps
    c.img = frame.astype(np.float32) / 255.0
    m = masks.get(i)
    c.m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0 if m is not None else np.zeros((H, W), np.float32)
    fx_, fy_, fw_ = sm[min(max(i - i0, 0), len(sm) - 1)]; c.fx, c.fy, c.fw = fx_ * sc, fy_ * sc, max(fw_ * sc, W * 0.05)
    return c


def encoder_args(fast):
    if fast:
        encs = subprocess.run(['ffmpeg', '-hide_banner', '-encoders'], capture_output=True, text=True).stdout
        if 'h264_videotoolbox' in encs: return ['-c:v', 'h264_videotoolbox', '-b:v', '20M']
        print('(no hardware encoder found, using fast software encoding)')
        return ['-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast']
    return ['-c:v', 'libx264', '-crf', '17', '-preset', 'medium']


def chapter_effects(chapters, card=2.5):
    """Plan "chapters": [{"title": "Pricing", "start": 62.0}, ...] becomes a chapter card at each start and one progress bar with marks."""
    out = []
    for k, ch in enumerate(chapters):
        st = float(ch['start'])
        out.append({'fx': 'chapter-card', 'start': st, 'end': st + float(ch.get('length', card)), 'text': ch['title'], 'sub': ch.get('sub', f'Chapter {k + 1:02d}')})
    marks = '|'.join(str(float(ch['start'])) for ch in chapters if float(ch['start']) > 0)
    out.append({'fx': 'progress-bar', 'start': 0, 'end': 1e9, 'marks': marks, 'sfx': 'none'})
    return out


def normalise(d):
    d['fx'] = ALIASES.get(d['fx'].lower().lstrip('/'), d['fx'].lower().lstrip('/'))
    if d['fx'] in LOOK_NAMES: d['fx'], look = LOOK_NAMES[d['fx']]; d.setdefault('look', look)
    if d['fx'] not in EFFECTS: sys.exit(f"Unknown effect '{d['fx']}'. Run --list to see all {len(EFFECTS)}.")
    return d


def print_list():
    by = {}
    for k, (_, d) in EFFECTS.items(): by.setdefault(CATEGORY[k], []).append((k, d))
    for cat, items in by.items():
        print(f'\n{cat.upper()} ({len(items)})')
        for k, d in items: print(f'  {k:24s} {d}')
    print(f'\n{len(EFFECTS)} effects. Old names from before the rename still work (e.g. lean-in = quick-zoom, orbit = reel-orbit).')


def contact_sheet(src, dst, at, fps, fr, dur, W, H, aw, ah, brand, cols=8):
    """Every effect on the same frame of your video, in one PNG. Returns the effects that crashed."""
    at = min(max(at, 1.0), max(dur - 0.2, 0.0)); i = int(round(at * fps)); i0 = max(0, i - int(fps))
    masks, faces = track(src, fr, fps, aw, ah, range(i0, i + 1), i0, i + 1)
    sm = smooth([faces.get(k) for k in range(i0, i + 1)], fps)
    if sm is None: sm = np.tile([aw / 2, ah * 0.33, aw * 0.15], (i + 1 - i0, 1))
    frame = grab(src, i / fps, W, H)
    if frame is None: sys.exit(f'Could not read a frame at {at:.2f}s')
    thumbs = [Image.fromarray(f) for f in (grab(src, dur * (j + 0.5) / 10, aw, ah) for j in range(10)) if f is not None]
    tw = 240; th = int(tw * H / W); lab = 34; tiles, failed = [], []
    for name in EFFECTS:
        f = Fx({'fx': name, 'start': at - 1.0, 'end': at + 1.5, **brand}, fps)
        if name in CARD_FX: f.cards = thumbs
        if name == 'captions': f.o['words'] = os.path.splitext(src)[0] + '.words.json'
        c = ctx_for(frame, i, at, fps, W, H, masks, sm, i0, W / aw); c.lt = 1.0
        try:
            if name == 'captions' and not os.path.exists(f.o['words']): raise FileNotFoundError('run words.py first')
            run_effect(c, f); im = Image.fromarray((np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)); bad = None
        except Exception as err:
            im = Image.new('RGB', (W, H), (90, 20, 24)); bad = f'{type(err).__name__}: {err}'
            if name != 'captions': failed.append((name, bad))
        tile = Image.new('RGB', (tw, th + lab), (18, 18, 20)); tile.paste(im.resize((tw, th), Image.BILINEAR), (0, 0))
        ImageDraw.Draw(tile).text((8, th + 8), name if not bad else f'{name} (failed)', font=font('uim', 15), fill=(255, 120, 120) if bad else (235, 235, 235))
        tiles.append(tile)
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * tw, rows * (th + lab)), (10, 10, 12))
    for k, t in enumerate(tiles): sheet.paste(t, ((k % cols) * tw, (k // cols) * (th + lab)))
    sheet.save(dst); print(f'saved {dst} ({len(tiles)} effects at {at:.2f}s)')
    for name, why in failed: print(f'  FAILED {name}: {why}')
    return failed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('args', nargs='*', help='[effect] input.mp4 output.mp4')
    ap.add_argument('--plan'); ap.add_argument('--start', type=float); ap.add_argument('--end', type=float)
    ap.add_argument('--text'); ap.add_argument('--images'); ap.add_argument('--opt', action='append', default=[], help='key=value')
    ap.add_argument('--still', help='comma-separated seconds: save PNG check frames instead of a video')
    ap.add_argument('--sheet', action='store_true', help='input.mp4 sheet.png: every effect on one frame, in one image')
    ap.add_argument('--at', type=float, help='the second --sheet uses (default: the middle)')
    ap.add_argument('--width', type=int, default=1080, help='short side of the output (1080 default, 2160 for 4K)')
    ap.add_argument('--fps', type=int, default=30, choices=(24, 25, 30, 50, 60), help='top frame rate (default 30; 60 keeps a 60 fps video smooth, renders 2x slower)')
    ap.add_argument('--fast', action='store_true', help='hardware encoding on a Mac (much faster, slightly bigger file)')
    ap.add_argument('--sfx', action='store_true', help='add a sound at the start of every effect, mixed under your audio')
    ap.add_argument('--sfx-volume', type=float, default=0.5)
    ap.add_argument('--brand', help='brand.json with your colours, handle and fonts (default: brand.json next to the video, then in the skill folder)')
    ap.add_argument('--no-cache', action='store_true', help='track again instead of using the saved tracking')
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args(argv)
    if a.list: return print_list()
    if a.sheet: src, dst = a.args[0], a.args[1]; plan = []
    elif a.plan:
        src, dst = a.args[0], a.args[1]; doc = json.load(open(a.plan))
        plan = doc.get('effects', []) if isinstance(doc, dict) else doc
        if isinstance(doc, dict) and doc.get('chapters'): plan = plan + chapter_effects(doc['chapters'])
    else:
        if len(a.args) != 3: ap.error('give an effect, an input video and an output file (or use --plan / --sheet / --list)')
        name, src, dst = a.args
        d = {'fx': name, 'start': a.start or 0.0, 'end': a.end if a.end is not None else 1e9}
        if a.text: d['text'] = a.text
        if a.images: d['images'] = a.images
        for kv in a.opt: k, v = kv.split('=', 1); d[k] = v
        plan = [d]
    if not os.path.exists(src): sys.exit(f'Video not found: {src}')
    brand_file = a.brand or next((p for p in (os.path.join(os.path.dirname(os.path.abspath(src)), 'brand.json'), os.path.join(ROOT, 'brand.json')) if os.path.exists(p)), None)
    if a.brand and not os.path.exists(a.brand): sys.exit(f'Brand file not found: {a.brand}')
    brand = load_brand(brand_file)
    if brand_file: print(f'Using brand kit {brand_file}')
    plan = sorted((normalise(d) for d in plan), key=lambda d: d['fx'] == 'captions')  # captions always on top
    for d in plan:
        for k, v in brand.items(): d.setdefault(k, v)
        if d['fx'] == 'captions':
            d.setdefault('words', os.path.splitext(src)[0] + '.words.json')
            if not os.path.exists(d['words']): sys.exit(f"Captions need word timings: run words.py on the video first ({d['words']} is missing)")
    fr, fps, dur, sw, sh, has_audio = probe(src, a.fps)
    for d in plan: d['end'] = min(float(d['end']), dur)
    if sw <= sh: W = a.width; H = int(round(a.width * sh / sw / 2)) * 2
    else: H = a.width; W = int(round(a.width * sw / sh / 2)) * 2
    aw = 540 if sw <= sh else int(round(540 * sw / sh / 2)) * 2; ah = int(round(aw * sh / sw / 2)) * 2
    if a.no_cache and os.path.exists(cache_path(src)): os.remove(cache_path(src))
    if a.sheet:
        return 1 if contact_sheet(src, dst, a.at if a.at is not None else dur / 2, fps, fr, dur, W, H, aw, ah, brand) else 0

    fxs = [Fx(d, fps) for d in plan]
    total = int(dur * fps)
    stills = sorted({min(int(round(float(s) * fps)), total - 1) for s in a.still.split(',')}) if a.still else None
    # check frames only need a short stretch of video around them, not the whole clip
    i0, i1 = (max(0, stills[0] - int(fps * 1.5)), stills[-1] + 1) if stills else (0, total)
    inwin = lambda t: any(f.start - 0.5 <= t < f.end + 0.5 for f in fxs)
    need = [i for i in range(i0, i1) if inwin(i / fps)]
    masks, faces = track(src, fr, fps, aw, ah, need, i0, i1)
    sm = smooth([faces.get(i) for i in range(i0, i1)], fps)
    if sm is None: sm = np.tile([aw / 2, ah * 0.33, aw * 0.15], (max(1, i1 - i0), 1))
    if any(f.name in CARD_FX and not f.o.get('images') for f in fxs):
        thumbs = [Image.fromarray(f) for f in (grab(src, dur * (j + 0.5) / 10, aw, ah) for j in range(10)) if f is not None]
    else: thumbs = []
    for f in fxs:
        if f.name in CARD_FX: f.cards = load_cards(f.o.get('images'), thumbs)

    enc = tmp = None
    if not stills:
        hits = [(f.start, f.o.get('sfx') or sfx.DEFAULT.get(CATEGORY[f.name], 'none')) for f in fxs if a.sfx or f.o.get('sfx')]
        hits = [h for h in hits if h[1] != 'none']
        audio = ['-map', '1:a:0?']
        if hits:
            tmp = tempfile.NamedTemporaryFile(suffix='.wav', delete=False).name
            sfx.write_wav(tmp, sfx.track(hits, dur, a.sfx_volume))
            audio = (['-filter_complex', '[1:a:0][2:a]amix=inputs=2:duration=first:normalize=0[a]', '-map', '[a]'] if has_audio else ['-map', '2:a'])
            print(f'Adding {len(hits)} sound effect{"s" * (len(hits) > 1)}', flush=True)
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fr), '-i', '-',
                                '-i', src, *(['-i', tmp] if tmp else []), '-map', '0:v', *audio, *encoder_args(a.fast), '-pix_fmt', 'yuv420p',
                                '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', dst], stdin=subprocess.PIPE)
    print('Pass 2: adding the effects...', flush=True)
    sc = W / aw; n_out = len(stills) if stills else total
    if not stills:
        busy = sum(1 for i in range(total) if any(f.start <= i / fps < f.end for f in fxs))
        est = busy * W * H * 8e-8 + (total - busy) * W * H * 4e-9  # seconds; rough (M-series Mac, typical effects)
        if est > 30: print(f'  about {est / 60:.0f} min to go (estimate)' if est >= 90 else f'  about {est:.0f} s to go (estimate)', flush=True)
    t_start = time.time()
    try:
        for k, frame in enumerate(read_frames(src, W, H, fr, ss=i0 / fps, t=(i1 - i0) / fps + 0.05 if stills else None)):
            i = i0 + k; t = i / fps
            if stills is not None and i not in stills:
                if i > stills[-1]: break
                continue
            act = [f for f in fxs if f.start <= t < f.end]
            if act:
                c = ctx_for(frame, i, t, fps, W, H, masks, sm, i0, sc)
                for f in act:
                    c.lt = t - f.start; run_effect(c, f)
                frame = (np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)
            if stills is not None:
                out = dst if len(stills) == 1 else dst.replace('.png', f'_{t:.2f}.png')
                cv2.imwrite(out, cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)); print('saved', out)
            else:
                enc.stdin.write(frame.tobytes())
                if k % int(fps * 5) == 0:
                    left = (time.time() - t_start) / max(1, k) * (n_out - k)
                    print(f'  {t:5.1f}s / {dur:.1f}s' + (f'   ~{int(left // 60)}:{int(left % 60):02d} left' if k else ''), flush=True)
        if enc:
            enc.stdin.close()
            if enc.wait(): sys.exit('ffmpeg could not write the video (see the error above)')
            print('Done:', dst)
    finally:
        if tmp and os.path.exists(tmp): os.remove(tmp)
