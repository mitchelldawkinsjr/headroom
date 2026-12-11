"""longform effects: for 3-5 minute videos. Each works in a vertical or a wide (16:9) frame."""
from ..core import *

ACCENT = (91, 91, 214)


def spot(c, e, frac=0.86):
    """Where a side panel goes: (centre x, centre y, width). Wide: the free column beside you. Vertical: under your chin."""
    if wide(c):
        if 'col' not in e.state: e.state['col'] = side_column(c, 0.9)
        x0, x1 = e.state['col']; return (x0 + x1) / 2, c.H * 0.5, (x1 - x0) * frac
    return c.W / 2, min(c.H * 0.78, c.fy + c.fw * 2.6), c.W * frac


def blur_all(c, amount, dim=0.35):
    if amount <= 0.01: return
    b = cv2.GaussianBlur(c.img, (0, 0), max(1.0, c.H / 60 * amount)) * (1 - dim * amount)
    c.img = c.img * (1 - amount) + b * amount


@effect('chapter-card', 'the frame softens and a chapter title card rises in the middle, then clears')
def fx_chapter_card(c, e):
    k = ease_out(c.lt / 0.35) * clamp((e.d - c.lt) / 0.3); col = rgb(e.o.get('color'), ACCENT)
    blur_all(c, k)
    title = e.o.get('text', 'Chapter title'); sub = e.o.get('sub', 'CHAPTER 01').upper()
    side = min(c.W, c.H * 1.2)
    t = cached(e, 't', lambda: fit_text(title, side * 0.84, 'uib', int(side * 0.12), shadow=10))
    s = cached(e, 's', lambda: text_img(sub, side * 0.035, 'uib', col))
    lift = (1 - ease_out(clamp((c.lt - 0.08) / 0.35))) * c.H * 0.05
    place(c, s, c.W / 2, c.H * 0.5 - t.height * 0.55 + lift, 1, 0, k)
    place(c, t, c.W / 2, c.H * 0.5 + lift * 1.3, 1, 0, k)
    lw = int(t.width * 0.55 * ease_out(clamp((c.lt - 0.3) / 0.35)))
    if lw > 2: place(c, rrect(lw, max(4, side // 120), side // 240, col + (255,)), c.W / 2, c.H * 0.5 + t.height * 0.5 + lift, 1, 0, k)


@effect('lower-third', 'your name and title slide in on a bar at the bottom corner')
def fx_lower_third(c, e):
    col = rgb(e.o.get('color'), ACCENT); out = fade(c, e, 0.3)
    name = e.o.get('text') or e.o.get('name', 'Your Name'); sub = e.o.get('sub') or e.o.get('handle', '@yourhandle')
    side = min(c.W, c.H * 1.2); u = side / 1080
    nt = cached(e, 'n', lambda: text_img(name, 56 * u, 'uib', (20, 20, 22))); st = cached(e, 's', lambda: text_img(sub, 34 * u, 'uim', (90, 90, 96)))
    w = max(nt.width, st.width) + 40 * u; h = nt.height + st.height * 0.9 + 10 * u
    left = (c.fx > c.W / 2) if wide(c) else True  # the corner away from your face
    x0 = c.W * 0.05 if left else c.W * 0.95 - w - 14 * u; y0 = c.H * (0.86 if wide(c) else 0.8) - h
    bar = ease_out(c.lt / 0.25); card = ease_out((c.lt - 0.12) / 0.3)
    if h * bar >= 2: comp(c, rrect(14 * u, h * bar, 4 * u, col + (255,)), x0, y0 + h * (1 - bar), out)
    cw = int(w * card)
    if cw > 2:
        im = rrect(w, h, 10 * u, (255, 255, 255, 245)); im.alpha_composite(nt, (int(18 * u), int(4 * u))); im.alpha_composite(st, (int(20 * u), int(nt.height * 0.95)))
        comp(c, shadowed(im.crop((0, 0, cw, int(h))), 14, 6, 90), x0 + 14 * u - 34, y0 - 34, out)


@effect('screen-share', 'your screen recording or picture fills the frame and you shrink into a round bubble in the corner')
def fx_screen_pip(c, e):
    k = ease_inout(c.lt / 0.4) * clamp((e.d - c.lt) / 0.35)
    if k <= 0.001: return
    me = c.img.copy(); fx, fy, fw = c.fx, c.fy, c.fw
    src = e.o.get('src')
    if src and os.path.splitext(src)[1].lower() in ('.mp4', '.mov', '.m4v', '.webm'):
        cap = cached(e, 'cap', lambda: cv2.VideoCapture(src)); cap.set(cv2.CAP_PROP_POS_MSEC, c.lt * 1000); ok, fr = cap.read()
        shot = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)) if ok else e.cards[0]
    else: shot = cached(e, 'img', lambda: Image.open(src).convert('RGB') if src else e.cards[0])
    m = int(min(c.W, c.H) * 0.05); bw, bh = c.W - 2 * m, c.H - 2 * m
    s = min(bw / shot.width, bh / shot.height); sw, sh = int(shot.width * s), int(shot.height * s)
    panel = shot.convert('RGBA').resize((sw, sh), Image.BILINEAR)
    mk = Image.new('L', (sw, sh), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, sw - 1, sh - 1], m // 2, fill=255); panel.putalpha(mk)
    bg = cv2.GaussianBlur(c.img, (0, 0), c.H / 40) * 0.55
    c.img = c.img * (1 - k) + bg * k
    place(c, shadowed(panel, 20, 8, 140), c.W / 2, c.H / 2, 0.9 + 0.1 * k, 0, k)
    # you, cut from the original frame into a circle in the bottom corner
    d = int(min(c.W, c.H) * float(e.o.get('size', 0.3))); r = int(fw * 1.3)
    x0, y0 = int(clamp(fx - r, 0, c.W - 2 * r)), int(clamp(fy - r * 0.8, 0, c.H - 2 * r))
    face = Image.fromarray((np.clip(me[y0:y0 + 2 * r, x0:x0 + 2 * r], 0, 1) * 255).astype(np.uint8)).resize((d, d), Image.BILINEAR).convert('RGBA')
    cm = Image.new('L', (d, d), 0); ImageDraw.Draw(cm).ellipse([0, 0, d - 1, d - 1], fill=255); face.putalpha(cm)
    ImageDraw.Draw(face).ellipse([1, 1, d - 2, d - 2], outline=(255, 255, 255, 255), width=max(3, d // 40))
    corner = e.o.get('corner', 'right')
    cx = c.W - m * 1.6 - d / 2 if corner == 'right' else m * 1.6 + d / 2
    place(c, shadowed(face, 16, 6, 130), cx, c.H - m * 1.6 - d / 2, 0.4 + 0.6 * ease_back(c.lt / 0.45), 0, k)


@effect('key-points', 'a glass card beside you builds a bullet list, one point at a time')
def fx_key_points(c, e):
    items = e.o.get('text', 'One clip in|Effects added for you|Ready to post').split('|')
    ts = [float(x) for x in e.o['ticks'].split('|')] if e.o.get('ticks') else [0.35 + i * max(0.35, (e.d - 1.0) / max(1, len(items))) for i in range(len(items))]
    col = rgb(e.o.get('color'), ACCENT); out = fade(c, e, 0.25); cx, cy, w = spot(c, e)
    u = w / 640; title = e.o.get('title', 'Key points')
    S = cached(e, 'S', lambda: lines_fit(items, w * 0.76, 'uim', int(46 * u)))
    rh = S * 1.6; th = 64 * u if title else 0; h = th + rh * len(items) + 50 * u
    k = ease_back(c.lt / 0.35)
    g = glass(c, w, h, 30 * u, cx, cy, amt=0.62, tint=(16, 16, 20), liquid=False)
    d = ImageDraw.Draw(g)
    if title: d.text((40 * u, 30 * u), title.upper(), font=font('uib', 26 * u), fill=col + (255,))
    for i, s in enumerate(items):
        a = clamp((c.lt - ts[i]) / 0.22) if i < len(ts) else 0
        if a <= 0: continue
        y = th + 30 * u + i * rh + rh / 2; x = 44 * u + (1 - ease_out(a)) * 40 * u
        d.ellipse([x, y - 9 * u, x + 18 * u, y + 9 * u], fill=col + (int(255 * a),))
        d.text((x + 40 * u, y), s, font=font('uim', S), fill=(255, 255, 255, int(255 * a)), anchor='lm')
    place(c, g, cx, cy, 0.85 + 0.15 * k, 0, out * clamp(c.lt / 0.12), guard=True)


@effect('subscribe-button', 'a subscribe button and bell pop up beside you; a cursor clicks and the bell rings')
def fx_subscribe_nudge(c, e):
    col = rgb(e.o.get('color'), (204, 32, 32)); out = fade(c, e, 0.25); cx, cy, w = spot(c, e, 0.9)
    if not wide(c): cy = min(c.H * 0.84, cy)
    u = w / 560; at = float(e.o.get('at', min(1.1, e.d * 0.5))); done = c.lt >= at
    label = e.o.get('text', 'Subscribe'); bh = int(110 * u)
    t = text_img('Subscribed' if done else label, 46 * u, 'uib', (60, 60, 64) if done else (255, 255, 255))
    bw = int(t.width + 70 * u); btn = rrect(bw, bh, bh // 2, (232, 232, 236, 255) if done else col + (255,))
    btn.alpha_composite(t, ((bw - t.width) // 2, (bh - t.height) // 2))
    bell = Image.new('RGBA', (bh, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(bell); b = bh
    d.ellipse([0, 0, b - 1, b - 1], fill=(255, 255, 255, 240))
    d.chord([b * 0.28, b * 0.22, b * 0.72, b * 0.78], 180, 360, fill=(30, 30, 34, 255)); d.rectangle([b * 0.28, b * 0.5, b * 0.72, b * 0.66], fill=(30, 30, 34, 255))
    d.rectangle([b * 0.22, b * 0.64, b * 0.78, b * 0.7], fill=(30, 30, 34, 255)); d.ellipse([b * 0.44, b * 0.7, b * 0.56, b * 0.8], fill=(30, 30, 34, 255))
    ring = math.sin((c.lt - at) * 40) * 18 * clamp(1 - (c.lt - at) / 0.6) if done else 0
    k = ease_back(c.lt / 0.35); tot = bw + bh + 24 * u
    press = 0.94 if at <= c.lt < at + 0.1 else 1.0
    place(c, shadowed(btn, 14, 6, 110), cx - tot / 2 + bw / 2, cy, (0.6 + 0.4 * k) * press, 0, out * clamp(c.lt / 0.1))
    place(c, shadowed(bell, 12, 5, 100), cx + tot / 2 - bh / 2, cy, 0.6 + 0.4 * k, ring, out * clamp(c.lt / 0.1))
    mv = ease_inout((c.lt - 0.3) / max(0.2, at - 0.3)); cur = cached(e, 'cur', lambda: cursor(60 * u))
    tx, ty = cx - tot / 2 + bw * 0.6, cy + bh * 0.15
    place(c, cur, tx + (1 - mv) * w * 0.5 + cur.width * 0.4, ty + (1 - mv) * bh * 2 + cur.height * 0.4, press, 0, out * clamp((c.lt - 0.25) / 0.1))


@effect('progress-bar', 'a thin bar along the bottom shows how far through the video you are, with chapter marks')
def fx_progress_bar(c, e):
    col = rgb(e.o.get('color'), ACCENT); h = max(4, int(min(c.W, c.H) * 0.008)); y = c.H - h
    total = float(e.o.get('total', e.end)); p = clamp(c.t / total) if total > 0 else 0
    lay = np.zeros((h, c.W, 4), np.float32); lay[..., :3] = 1.0; lay[..., 3] = 0.28
    w = int(c.W * p); lay[:, :w, :3] = np.float32(col) / 255; lay[:, :w, 3] = 0.95
    for s in str(e.o.get('marks', '')).split('|'):
        try: x = int(c.W * float(s) / total)
        except ValueError: continue
        lay[:, max(0, x - 1):x + 2, :3] = 0.08; lay[:, max(0, x - 1):x + 2, 3] = 1.0
    comp(c, lay, 0, y, clamp(c.lt / 0.3))


@effect('quote-card', 'a line you said, in big serif type with a quote mark, set beside you')
def fx_quote_card(c, e):
    col = rgb(e.o.get('color'), ACCENT); out = fade(c, e, 0.3); cx, cy, w = spot(c, e, 0.9)
    if not wide(c): cy = above_head(c, c.H * 0.25)
    words = e.o.get('text', 'The best edit is the one you never had to make.').split()
    S = cached(e, 'S', lambda: max(14, int(w * 0.085)))
    f = font('didonei', S); lines, cur = [], ''
    for wd in words:
        nxt = (cur + ' ' + wd).strip()
        if f.getlength(nxt) > w * 0.92 and cur: lines.append(cur); cur = wd
        else: cur = nxt
    lines.append(cur)
    q = text_img('“', S * 2.4, 'didone', col); place(c, q, cx - w / 2 + q.width * 0.3, cy - len(lines) * S * 0.59 - S * 0.75, 1, 0, out * clamp(c.lt / 0.2), behind=not wide(c))
    n = 0
    for j, ln in enumerate(lines):
        t = cached(e, ('l', j), lambda: text_img(ln, S, 'didonei', (255, 255, 255), shadow=10))
        a = clamp((c.lt - 0.15 - n * 0.06) / 0.25); n += len(ln.split())
        place(c, t, cx - w / 2 + t.width / 2, cy - (len(lines) / 2 - j - 0.5) * S * 1.18, 1, 0, out * a, behind=not wide(c), guard=wide(c))
    by = e.o.get('by')
    if by:
        b = text_img('— ' + by, S * 0.42, 'uim', (225, 225, 230), shadow=6)
        place(c, b, cx - w / 2 + b.width / 2, cy + len(lines) / 2 * S * 1.18 + S * 0.35, 1, 0, out * clamp((c.lt - 0.6) / 0.25))
