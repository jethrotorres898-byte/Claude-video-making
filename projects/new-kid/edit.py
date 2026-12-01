"""Puts "The new kid was 25" together, frame by frame (1080x1920, 30 fps).

Every shot is a still background from bg.py (rendered a little larger than the frame) with the animated cast from
actors.py laid over it through the same camera, a soft contact shadow under each actor's feet, then the camera's slow
push. The grade is serious: a little colour drained, cool shadows, a vignette and a fine grain. On top: the shot's
place-and-date labels, the cards from art.py, fades, and word-by-word captions. The narration's timings
(words.json) drive everything.

Usage: python edit.py <out.mp4> --bg <bg dir> --actors <actors dir> [--audio mix.wav] [--workers 3] [--stills 1.5,7.2]"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, W, H = 30, 1080, 1920
SHOTS = json.load(open(os.path.join(HERE, 'shots.json')))
TL = sorted(SHOTS.values(), key=lambda s: s['t0'])
END = TL[-1]['t1']
WJ = json.load(open(os.path.join(HERE, 'words.json')))
WORDS = WJ['words']
FONT = os.path.join(HERE, '..', '..', 'assets', 'fonts', 'Nunito-Black.ttf')
LABEL_FONT = os.path.join(HERE, '..', '..', 'assets', 'fonts', 'Oswald-Bold.ttf')
ART = os.path.join(HERE, 'art')


def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.lower())


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


_BG, _CARDS = {}, {}


def background(name, bgdir):
    if name not in _BG:
        while len(_BG) >= 3:   # each worker walks the timeline in order: keep only the last few shots in memory
            _BG.pop(next(iter(_BG)))
        img = cv2.imread(os.path.join(bgdir, name + '.png'), cv2.IMREAD_COLOR)
        _BG[name] = img[..., ::-1].astype(np.float32) / 255
    return _BG[name]


_FEET = {}


def actor_layer(s, t, actdir, size):
    """The shot's actors at time t (RGBA float, resized to the background), and their feet (pixels, depth)."""
    d = os.path.join(actdir, s['name'])
    if not s['actors'] or not os.path.isdir(d):
        return None, []
    if s['name'] not in _FEET:
        _FEET[s['name']] = json.load(open(os.path.join(d, 'feet.json')))
    fj = _FEET[s['name']]
    n = len(fj['feet'])
    i = min(max(int(round((t - s['t0']) * FPS)), 0), n - 1)
    path = os.path.join(d, f'{i:04d}.png')
    while not os.path.exists(path) and i > 0:
        i -= 1
        path = os.path.join(d, f'{i:04d}.png')
    if not os.path.exists(path) and os.path.exists(os.path.join(d, 'mid.png')):   # a preview: one frame for the shot
        path = os.path.join(d, 'mid.png')
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        return None, []
    im = im.astype(np.float32) / 255
    rgba = np.dstack((im[..., 2::-1], im[..., 3:4]))
    k = size[0] / fj['size'][0]
    if rgba.shape[1] != size[0]:
        rgba = cv2.resize(rgba, size, interpolation=cv2.INTER_CUBIC)
    feet = [(x * k, y * k, z) for x, y, z in fj['feet'][i]]
    return rgba, feet


def contact_shadows(F, feet, s):
    """Soft dark ellipses where the actors stand (size by distance)."""
    Hb, Wb = F.shape[:2]
    m = np.zeros((Hb, Wb), np.float32)
    fpx = s['cam']['lens'] / 36.0 * max(Wb, Hb)
    for x, y, z in feet:
        if z <= 0.2:
            continue
        rx = max(4, int(fpx * 0.3 / z))
        ry = max(2, int(rx * 0.28))
        cv2.ellipse(m, (int(x), int(y)), (rx, ry), 0, 0, 360, 1.0, -1)
    if m.max() > 0:
        m = cv2.GaussianBlur(m, (0, 0), max(2.0, Wb / 260))
        F *= (1 - 0.45 * m)[..., None]
    return F


def frame_of(s, t, bgdir, actdir):
    """The shot's picture at time t, pushed in, before labels and captions."""
    F = background(s['name'], bgdir).copy()
    Hb, Wb = F.shape[:2]
    layer, feet = actor_layer(s, t, actdir, (Wb, Hb))
    if layer is not None:
        F = contact_shadows(F, feet, s)
        a = layer[..., 3:4]
        F = F * (1 - a) + layer[..., :3] * a
    if s.get('tint'):
        F = F * np.array(s['tint'], np.float32)
    k = ease((t - s['t0']) / max(s['t1'] - s['t0'], 0.01))
    z0, z1, c0, c1 = s['move']
    z = z0 + (z1 - z0) * k
    cx, cy = c0[0] + (c1[0] - c0[0]) * k, c0[1] + (c1[1] - c0[1]) * k
    over = s.get('over', 1.2)
    cw, ch = Wb / over / z, Hb / over / z
    x0 = min(max(cx * Wb - cw / 2, 0), Wb - cw)
    y0 = min(max(cy * Hb - ch / 2, 0), Hb - ch)
    M = np.array([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]], np.float32)
    return cv2.warpAffine(F, M, (W, H), flags=cv2.INTER_AREA if cw > W else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = (1 - 0.34 * (((_xx / W - 0.5) ** 2 + (_yy / H - 0.5) ** 2) * 2.2).clip(0, 1) ** 1.2)[..., None]
del _yy, _xx
GRAIN = np.random.default_rng(11).normal(0, 1, (8, H // 2, W // 2)).astype(np.float32)


def grade(out, t):
    """Serious: some colour drained, cool shadows and warm highlights, a little contrast, a vignette, grain."""
    lum = out @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    out = lum[..., None] + (out - lum[..., None]) * 0.82
    shadow = (1 - lum)[..., None] ** 2
    out = out + shadow * np.array((-0.012, 0.0, 0.03), np.float32) * 1.4
    out = (out - 0.5) * 1.06 + 0.5
    out = out * VIGNETTE
    g = cv2.resize(GRAIN[int(t * FPS) % 8], (W, H), interpolation=cv2.INTER_LINEAR)
    return np.clip(out + g[..., None] * 0.012, 0, 1)


def font(size, path=FONT):
    return ImageFont.truetype(path, size)


def card_img(name):
    if name not in _CARDS:
        _CARDS[name] = Image.open(os.path.join(ART, name)).convert('RGBA')
    return _CARDS[name]


def pop(t, t0):
    x = (t - t0) / 0.3
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return 1.06 * math.sin(x * math.pi * 0.62) / math.sin(math.pi * 0.62) if x < 0.62 else 1.06 - 0.06 * (x - 0.62) / 0.38


LABEL_DELAY, LABEL_CPS = 0.12, 26.0   # the labels type on (sound.py types them with a typewriter at the same pace)


def draw_label(im, text, t, t0, y):
    """A place-and-date label: a red bar slides in, then the words type on."""
    k = ease((t - t0) / 0.25)
    if k <= 0:
        return
    d = ImageDraw.Draw(im)
    f = font(50, LABEL_FONT)
    x = 44 - (1 - k) * 40
    a = int(255 * k)
    d.rectangle((x, y, x + 9, y + 72), fill=(196, 32, 36, a))
    n = int(max(0.0, t - t0 - LABEL_DELAY) * LABEL_CPS)
    if n > 0:
        d.text((x + 24, y + 2), text[:n], font=f, fill=(245, 242, 236, 255), stroke_width=3, stroke_fill=(14, 12, 14, 200))


HIGHLIGHT = {'sixteen', 'twentyfive', 'jay', 'huntsman', 'nevada', 'stanford', 'died', 'baby', 'disappeared', 'princeton',
             'alexi', 'santana', 'prison', 'yale', 'recognized', 'police', 'thirtyone', 'harvard', 'fifty', 'thousand',
             'dollars', 'missing', 'home', 'james', 'hogue'}


def chunks():
    out, i = [], 0
    while i < len(WORDS):
        w = WORDS[i]
        grp = [w]
        if i + 1 < len(WORDS) and WORDS[i + 1]['line'] == w['line'] and len(norm(w['w'])) <= 3 and len(norm(WORDS[i + 1]['w'])) <= 6 \
                and not w['w'].endswith((',', '.', ':')) and WORDS[i + 1]['s'] - w['e'] < 0.2:
            grp.append(WORDS[i + 1])
        out.append(dict(s=grp[0]['s'], e=grp[-1]['e'], text=' '.join(x['w'] for x in grp).replace('...', '').strip(',.'),
                        hi=any(norm(x['w']) in HIGHLIGHT for x in grp)))
        i += len(grp)
    for a, b in zip(out, out[1:]):
        a['e'] = b['s'] if b['s'] - a['e'] < 0.6 else a['e'] + 0.25
    out[-1]['e'] += 0.4
    return out


CHUNKS = chunks()
NAME_CARD = SHOTS['name']['cards'][0][1]


def draw_caption(im, t):
    c = next((c for c in CHUNKS if c['s'] <= t < c['e']), None)
    if c is None:
        return
    d = ImageDraw.Draw(im)
    f = font(76)
    text = c['text']
    tw = d.textlength(text, font=f)
    x, y = (W - tw) / 2, int(H * 0.72)
    d.text((x + 3, y + 5), text, font=f, fill=(0, 0, 0, 150))
    d.text((x, y), text, font=f, fill=(255, 214, 90, 255) if c['hi'] else (255, 255, 255, 255), stroke_width=7,
           stroke_fill=(16, 14, 16, 255))


def compose(t, bgdir, actdir):
    i = next((k for k, s in enumerate(TL) if s['t0'] <= t < s['t1']), len(TL) - 1)
    s = TL[i]
    out = frame_of(s, t, bgdir, actdir)
    # a short dissolve from the shot before (not out of a fade)
    if i > 0 and t - s['t0'] < 0.16 and not any(f[0] == 'fade_out' for f in TL[i - 1]['fx']):
        k = (t - s['t0']) / 0.16
        out = out * k + frame_of(TL[i - 1], s['t0'] - 1e-3, bgdir, actdir) * (1 - k)
    out = grade(out, t)
    for fx in s['fx']:
        if fx[0] == 'fade_in' and t < fx[1] + fx[2]:
            out *= ease((t - fx[1]) / fx[2])
        elif fx[0] == 'fade_out' and t > fx[1]:
            out *= 1 - ease((t - fx[1]) / max(fx[2] - fx[1], 0.01))
    im = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).convert('RGBA')
    for (cname, ta, tb, pos, wfrac) in s['cards']:
        if ta <= t < tb + 0.2:
            sc = pop(t, ta) * (1 - ease((t - tb) / 0.2) if t > tb else 1)
            if sc > 0.01:
                cimg = card_img(cname)
                cw2 = int(W * wfrac * sc)
                ch2 = int(cimg.height * cw2 / cimg.width)
                if cw2 > 4 and ch2 > 4:
                    im.alpha_composite(cimg.resize((cw2, ch2), Image.LANCZOS), (int(pos[0] * W - cw2 / 2), int(pos[1] * H - ch2 / 2)))
    for k, (tl_, text) in enumerate(s['labels']):
        draw_label(im, text, t, tl_, 150 + 92 * k)
    if t < NAME_CARD:   # the title card says his name; no caption under it
        draw_caption(im, t)
    return np.asarray(im.convert('RGB')).astype(np.float32) / 255


def render_frames(job):
    frames, bgdir, actdir, outdir = job
    for i in frames:
        fr = compose(i / FPS, bgdir, actdir)
        cv2.imwrite(os.path.join(outdir, f'{i:05d}.jpg'), (fr[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
    return len(frames)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--bg', required=True)
    ap.add_argument('--actors', required=True)
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--stills', default=None)
    ap.add_argument('--audio', default=None, help="the soundtrack (sound.py's wav), muxed in as AAC")
    a = ap.parse_args()
    if a.stills:
        os.makedirs(a.out, exist_ok=True)
        for ts in a.stills.split(','):
            t = float(ts)
            fr = compose(t, a.bg, a.actors)
            cv2.imwrite(os.path.join(a.out, f'still_{t:06.2f}.jpg'), (fr[..., ::-1] * 255 + 0.5).astype(np.uint8))
            print('still', t)
        sys.exit(0)
    n = int(math.ceil(END * FPS))
    tmp = tempfile.mkdtemp(prefix='newkid_frames_')
    jobs = [(list(range(k, n, a.workers)), a.bg, a.actors, tmp) for k in range(a.workers)]
    with Pool(a.workers) as pool:
        print('frames', sum(pool.map(render_frames, jobs)), 'of', n)
    audio = ['-i', a.audio, '-c:a', 'aac', '-b:a', '192k', '-shortest'] if a.audio else []
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', os.path.join(tmp, '%05d.jpg')] + audio +
                   ['-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a.out], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print('video ->', a.out, f'{END:.2f}s')
