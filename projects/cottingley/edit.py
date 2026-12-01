"""Two girls fooled Sherlock Holmes's creator with paper fairies: the Zaxfacts short about the Cottingley Fairies,
rendered frame by frame (1080x1920, 30 fps).

Every frame is composited from the painted sets and props (art.py: Cottingley Beck, the 1917 parlour, the red-lit
darkroom, Arthur Conan Doyle's study, a table top, the paper fairies, the camera, the magazine, the book, our own
paintings of the first and fifth photographs) and the painted cast (lib/cast.py with lib/paintman.py: the girls and
their mothers in 1910s dresses, Doyle with his walrus mustache, the cousins grown old), posed for that instant: a paper
fairy flipping to show its blank back, Frances splashing in the beck and dripping in the parlour, Elsie with her dad's
camera, the fairies appearing in the developing tray, her dad stumped, the photos reaching Doyle, the magazine, sixty
years ticking by, the drawing copied from a book, cut out and pinned up, the fifth photo and the share call to action.
Photos and props are drawn straight into the output frame from their full-size paintings, so close-ups stay sharp.
Shots and captions follow the narration's word timings (words.json from voice.py, via cues.py); each frame gets
handpaint's grade and Zaxfacts' warm old-film finish, then the captions and on-screen graphics.

Usage: python edit.py out.mp4 [--workers 3]
       python edit.py prefix --stills 1.0,3.5        (PNG stills)
"""
import math
import os
import pickle
import subprocess
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
import cast  # noqa: E402
from livepic import FPS, OUT_H, OUT_W, TextSprite, back, camera, ease, ease_out, keys, ramp, sparkle, to_u8  # noqa: E402
from cues import CUTS, END, START, T, WORDS, norm  # noqa: E402


def _render_frame(t):
    """The pool's entry point: frame() is looked up when a worker calls it, so the parent never needs it."""
    return frame(t)


if __name__ == '__main__' and '--stills' not in sys.argv:
    # The parent process only feeds ffmpeg: every worker loads the pictures and the cast for itself
    out = sys.argv[1]
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 3
    n = int(END * FPS)
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OUT_W}x{OUT_H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', out], stdin=subprocess.PIPE)
    with Pool(workers) as pool:
        for i, fr in enumerate(pool.imap(_render_frame, [i / FPS for i in range(n)], chunksize=2)):
            ff.stdin.write(fr.tobytes())
            if i % 60 == 0:
                print(f'frame {i}/{n}', flush=True)
    ff.stdin.close()
    ff.wait()
    print('wrote', out, f'({n} frames, {END:.2f}s)')
    sys.exit(0)

P = lambda *a: os.path.join(HERE, *a)  # noqa: E731
FONTS = os.path.join(ROOT, 'assets', 'fonts')
NUNITO, ANTON, MARKER = (os.path.join(FONTS, f) for f in ('Nunito-Black.ttf', 'Anton-Regular.ttf', 'PermanentMarker.ttf'))
INK = cast.INK
# The cast's looks (Frances's matches art.py's painting of the first photo)
FRANCES = dict(hat="hair:long", hat_col="#3a2a20", outfit="dress", top_col="#f0ece2", sash="#c45a6a", length=1.25)
ELSIE = dict(hat="hair:long", hat_col="#9a6a3a", outfit="dress", top_col="#bcd0e0", length=1.35)
MUM = dict(hat="hair:long", hat_col="#4a3324", outfit="dress", top_col="#6a4a5a", apron="#efe8da", length=1.38)
DAD = dict(hat="hair", hat_col="#8a6040", mustache="brush", outfit="vest", top_col="#3a3a40", tie="#5a2a2a", specs=True)
DOYLE = dict(hat=None, mustache="walrus", outfit="suit", top_col="#5a4a3c", tie="#2a3a5a")
OLD_ELSIE = dict(hat="hair:long", hat_col="#d0ccc4", outfit="dress", top_col="#7a8a9a", specs=True, length=1.35)
OLD_FRANCES = dict(hat="hair:long", hat_col="#c4c0b8", outfit="dress", top_col="#9a6a7a", specs=True, length=1.3)
D_KID, D_TEEN, D_ADULT, D_DOYLE, D_OLD = 330, 360, 400, 440, 380
# From art.py
BECK_FEET, PARLOUR_FLOOR, DARK_BENCH, STUDY_DESK = 2060, 2140, 1560, 1520
TRAY = (500, 1600, 800, 1700)
PHOTO_FAIRIES = {'fairy1': (250, 640, 0.95, -6), 'fairy2': (470, 560, 0.9, 8), 'fairy3': (690, 640, 0.92, -4), 'fairy4': (900, 700, 0.88, 10)}
PHOTO_BORDER = 46   # the prints' paper border (art.py's bordered())
FIFTH_FAIRIES = {'fairy2': (520, 460, 0.8, 30), 'fairy1': (840, 430, 0.6, -20)}


# =============== pictures ===============
def load16(name, alpha=False):
    im = cv2.imread(P('art', name), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    if alpha:
        im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        im[..., :3] *= im[..., 3:]
        return im
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def over(F, rgba):
    F *= 1 - rgba[..., 3:]
    F += rgba[..., :3]
    return F


class Pic:
    """A picture kept as 16-bit premultiplied RGBA plus half-size copies, drawn through any affine (picture px -> target
    px): the copy closest to the drawn size is used (as in projects/extra-kid)."""

    def __init__(self, path=None, img=None, levels=6):
        if img is None:
            im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
            if im.shape[2] == 3:
                im = cv2.cvtColor(im, cv2.COLOR_BGR2RGBA)
                im[..., 3] = 65535
            else:
                im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
                a = im[..., 3:].astype(np.float32) / 65535
                im[..., :3] = (im[..., :3].astype(np.float32) * a + 0.5).astype(np.uint16)
        else:
            im = (np.clip(img, 0, 1) * 65535 + 0.5).astype(np.uint16)
        self.w, self.h = im.shape[1], im.shape[0]
        self.lv = [im]
        while len(self.lv) < levels and min(self.lv[-1].shape[:2]) > 96:
            p = self.lv[-1]
            self.lv.append(cv2.resize(p, (p.shape[1] // 2, p.shape[0] // 2), interpolation=cv2.INTER_AREA))

    def draw(self, O, M, opacity=1.0, blur=0.0, tint=None):
        M = np.asarray(M, np.float64)
        s = math.sqrt(abs(np.linalg.det(M[:, :2])))
        L = int(min(len(self.lv) - 1, max(0, math.floor(math.log2(1 / max(s, 1e-6)) + 0.15))))
        src = self.lv[L]
        Ml = M.copy()
        Ml[:, 0] *= self.w / src.shape[1]
        Ml[:, 1] *= self.h / src.shape[0]
        h, w = src.shape[:2]
        corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float64) @ Ml.T
        pad = int(3 * blur) + 2
        X0, Y0 = np.floor(corners.min(axis=0)).astype(int) - pad
        X1, Y1 = np.ceil(corners.max(axis=0)).astype(int) + pad
        X0, Y0, X1, Y1 = max(X0, 0), max(Y0, 0), min(X1, O.shape[1]), min(Y1, O.shape[0])
        if X1 <= X0 or Y1 <= Y0 or opacity <= 0.003:
            return
        Ml[:, 2] -= (X0, Y0)
        out = cv2.warpAffine(src, Ml, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        out = out.astype(np.float32) * (opacity / 65535)
        if blur > 0.3:
            out = cv2.GaussianBlur(out, (0, 0), blur)
        rgb, a = out[..., :3], out[..., 3:]
        if tint is not None:
            rgb = rgb * np.asarray(tint, np.float32)
        roi = O[Y0:Y1, X0:X1]
        roi *= 1 - a
        roi += rgb


def chain(*Ms):
    """Composes 2x3 affines: chain(A, B) applies B first, then A."""
    out = np.asarray(Ms[-1], np.float64)
    for M in reversed(Ms[:-1]):
        M = np.asarray(M, np.float64)
        out = np.hstack((M[:, :2] @ out[:, :2], (M[:, :2] @ out[:, 2] + M[:, 2])[:, None]))
    return out


def apply(M, p):
    M = np.asarray(M, np.float64)
    return M[:, :2] @ np.asarray(p, np.float64) + M[:, 2]


def scale_of(M):
    return math.sqrt(abs(np.linalg.det(np.asarray(M, np.float64)[:, :2])))


BECK, PARLOUR, DARKROOM, STUDY, TABLE = (load16(n + '_bg.png') for n in ('beck', 'parlour', 'darkroom', 'study', 'table'))
DARK_FG, STUDY_FG = load16('darkroom_fg.png', True), load16('study_fg.png', True)
SH, SW = BECK.shape[:2]
TABLE_OUT = camera(TABLE, 648, 1152, 1.0)
PHOTO1, PHOTO5 = Pic(P('art', 'photo1.png')), Pic(P('art', 'photo5.png'))
PROP = {n: load16(n + '.png', True) for n in ('fairy1', 'fairy2', 'fairy3', 'fairy4', 'fairy1_back', 'hatpin', 'camera', 'magnifier', 'magazine',
                                              'book', 'scissors', 'deerstalker', 'envelope')}
PICS = {n: Pic(P('art', n + '.png')) for n in ('magazine', 'book')}


def prop(F, name, pos, scale=1.0, ang=0.0, anchor=None, opacity=1.0, tint=None, sx=1.0, sy=1.0):
    """Places a prop (saved at 2x) with its anchor (in the prop's 2x pixels, default its centre) at pos."""
    if abs(scale * sx) < 0.02 or abs(scale * sy) < 0.02 or opacity <= 0.01:
        return
    spr = PROP[name]
    a = (spr.shape[1] / 2, spr.shape[0] / 2) if anchor is None else anchor
    cast.put(F, spr, cast.affine(a, pos, ang, 0.5 * scale * sx, 0.5 * scale * sy), opacity=opacity, tint=tint)


def magnifier(F, lens, scale=1.0, ang=0.0):
    """The magnifying glass with its lens centred on `lens`; returns the point on the handle where a hand holds it."""
    prop(F, 'magnifier', lens, scale, ang, anchor=(260, 260))
    c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    v = np.array((130.0, 165.0)) * scale   # from the lens centre to the middle of the handle (design px)
    return np.asarray(lens, float) + (c * v[0] - s_ * v[1], s_ * v[0] + c * v[1])


def photo_M(pic, center, width, ang=0.0):
    """Picture px -> target px for a print `width` px wide centred on `center`."""
    return cast.affine((pic.w / 2, pic.h / 2), center, ang, width / pic.w)


SHADOW_A = cv2.GaussianBlur(np.pad(np.ones((140, 200), np.float32), 40), (0, 0), 12)
SHADOW = Pic(img=np.dstack((np.zeros(SHADOW_A.shape + (3,), np.float32), SHADOW_A[..., None])))


def shadow(O, M, w, h, off=(12, 20), opacity=0.55):
    """A soft drop shadow under a w x h picture drawn through M."""
    S = np.array([[w / 200, 0, -40 * w / 200], [0, h / 140, -40 * h / 140]])
    SHADOW.draw(O, chain(np.array([[1.0, 0, off[0]], [0, 1.0, off[1]]]), M, S), opacity=opacity)


def print_at(O, pic, center, width, ang=0.0, opacity=1.0):
    M = photo_M(pic, center, width, ang)
    shadow(O, M, pic.w, pic.h, opacity=0.55 * opacity)
    pic.draw(O, M, opacity=opacity)
    return M


# =============== cast ===============
SPECS = {
    'frances': (D_KID, FRANCES, ['fresh', 'pout', 'sly'], 0.45),
    'elsie': (D_TEEN, ELSIE, ['sly', 'wink', 'fresh'], -0.4),
    'mum': (D_ADULT, MUM, ['grumpy'], -0.45),
    'dad': (D_ADULT, DAD, ['focused', 'shock', 'blank'], 0.3),
    'doyle': (D_DOYLE, DOYLE, ['focused', 'starry', 'smug'], -0.35),
    'old_elsie': (D_OLD, OLD_ELSIE, ['sly', 'fresh'], 0.4),
    'old_frances': (D_OLD, OLD_FRANCES, ['focused', 'sly'], -0.4),
}


def build_cast():
    """Paints each cast member once and keeps it in art/cast/<name>.pkl (repainted only when its spec changes)."""
    os.makedirs(P('art', 'cast'), exist_ok=True)
    c = {}
    for name, spec in SPECS.items():
        path, key = P('art', 'cast', name + '.pkl'), repr(spec)
        if os.path.exists(path):
            with open(path, 'rb') as f:
                k, obj = pickle.load(f)
            if k == key:
                c[name] = obj
                continue
        obj = cast.Character(spec[0], spec[1], spec[2], turn=spec[3])
        with open(path, 'wb') as f:
            pickle.dump((key, obj), f)
        c[name] = obj
    return c


CAST = build_cast()
NTH = np.array(cast.Character.NECK_TO_HEAD)


def base_from_head(head, d):
    return np.asarray(head, float) - NTH * d + (0, d)


def breath(t, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.3 + phase)


def blinking(t, times):
    return any(0 <= t - b < 0.11 for b in times)


def standing_legs(base, d, floor, spread=0.1):
    b = np.asarray(base, float)
    ank = floor - 0.07 * d
    return {'l': (b + (-spread * d, 0), b + (-0.13 * d, 0.78 * d), (b[0] - 0.13 * d, ank)),
            'r': (b + (spread * d, 0), b + (0.13 * d, 0.78 * d), (b[0] + 0.13 * d, ank))}


def hanging(neck, d, sway=0.0):
    return {'l': dict(to=neck + (-0.4 * d + sway, 0.95 * d), bend=(-1, 0.2), hand="fist"),
            'r': dict(to=neck + (0.4 * d - sway, 0.95 * d), bend=(1, 0.2), hand="fist", side=-1)}


def hips(neck, d):
    """Both fists on the hips, elbows out."""
    return {side: dict(to=neck + (k * 0.3 * d, 0.82 * d), bend=(k, -0.4), hand="fist", ang=math.pi / 2 - k * 1.2, side=-k)
            for side, k in (('l', -1), ('r', 1))}


def holding(M, w, h, inset=6):
    """Both hands on the sides of a w x h picture drawn through M."""
    return {'l': dict(to=apply(M, (0, h * 0.55)) + (inset, 0), bend=(-1, 0.7), hand="hold", ang=0.0, side=1),
            'r': dict(to=apply(M, (w, h * 0.5)) + (-inset, 0), bend=(1, 0.7), hand="hold", ang=math.pi, side=-1)}


def stand(name, x, floor, t, face, arms=None, phase=0.0, **kw):
    """A standing pose for cast member `name` with feet at (x, floor)."""
    ch = CAST[name]
    d = ch.D
    base = np.array((x, floor - 1.55 * d))
    neck = ch.place(base)
    pose = dict(base=base, breath=breath(t, phase), face=face, legs=standing_legs(base, d, floor), toe=ch.s,
                arms=arms(neck, d) if callable(arms) else (arms or hanging(neck, d)))
    pose.update(kw)
    return pose


def head_at(name, pose):
    ch = CAST[name]
    neck = ch.place(pose['base'], pose.get('lean', 0.0))
    return neck + NTH * ch.D


# =============== on-screen graphics ===============
YELLOW, WHITE, RED, SEPIA_BG = (255, 214, 72), (255, 255, 255), (230, 60, 50), (92, 64, 40)


def rgba_img(im):
    a = np.asarray(im).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def put_rgba(O, rgba, pos, scale=1.0, ang=0.0, opacity=1.0):
    if abs(scale) < 0.02 or opacity <= 0:
        return
    h, w = rgba.shape[:2]
    cast.put(O, rgba, cast.affine((w / 2, h / 2), pos, ang, scale), opacity=opacity)


def speech(text, size=86, tail=-1):
    """A speech bubble: white, ink outline, tail toward the speaker (tail -1: bottom left, +1: bottom right)."""
    f = ImageFont.truetype(NUNITO, size)
    tw = int(f.getlength(text))
    w, h = tw + 110, size + 120
    im = Image.new('RGBA', (w, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tx = w * (0.28 if tail < 0 else 0.72)
    d.polygon([(tx - 26, h - 14), (tx + 26, h - 14), (tx - 50 * tail * -1, h + 50)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.rounded_rectangle((8, 8, w - 8, h - 8), radius=48, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=7)
    d.polygon([(tx - 20, h - 18), (tx + 20, h - 18), (tx - 44 * tail * -1, h + 40)], fill=(255, 255, 255, 255))
    d.text((w / 2, h / 2), text, font=f, fill=(30, 22, 17, 255), anchor="mm")
    return rgba_img(im)


def share_bubble():
    """The call to action: a share arrow in a blue circle and "Send this to them" (never a tag)."""
    img = Image.new('RGBA', (560, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, 550, 150), radius=60, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=6)
    d.polygon([(420, 146), (480, 196), (450, 146)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.ellipse((34, 30, 134, 130), fill=(36, 132, 246, 255))
    d.arc((56, 62, 124, 146), 200, 285, fill=(255, 255, 255, 255), width=11)
    d.polygon([(100, 46), (124, 66), (98, 86)], fill=(255, 255, 255, 255))
    d.text((340, 80), "Send this to them", font=ImageFont.truetype(NUNITO, 44), fill=(30, 22, 17, 255), anchor="mm")
    return rgba_img(img)


def stamp(text, size=150, color=(200, 36, 30)):
    """A rubber stamp: a red word in a red frame, a little worn."""
    f = ImageFont.truetype(ANTON, size)
    bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + 90, bb[3] - bb[1] + 70
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, w - 8, h - 8), radius=18, outline=color + (255,), width=12)
    d.text((w / 2, h / 2), text, font=f, fill=color + (255,), anchor="mm")
    a = np.asarray(im).astype(np.float32) / 255
    worn = cv2.GaussianBlur(np.random.default_rng(4).random(a.shape[:2]).astype(np.float32), (0, 0), 1.5)
    a[..., 3] *= np.clip(0.6 + 1.4 * worn, 0, 1)
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def marker_circle(O, c, rx, ry, u, width=10, color=(0.86, 0.12, 0.1), seed=0):
    """A hand-drawn marker loop around c, drawn on up to fraction u."""
    if u <= 0:
        return
    rng = np.random.default_rng(seed)
    n = 90
    th = math.radians(-115 + rng.uniform(-20, 20)) + 2 * math.pi * 1.1 * np.linspace(0, 1, n)
    p1, p2 = rng.uniform(0, 6, 2)
    wob = 1 + 0.045 * np.sin(2 * th + p1) + 0.02 * np.sin(5 * th + p2) + 0.05 * np.linspace(0, 1, n)
    pts = np.stack((c[0] + rx * wob * np.cos(th), c[1] + ry * wob * np.sin(th)), 1)
    ink = cast.Ink()
    ink.line(pts[:max(2, int(round(n * min(1.0, u))))], width)
    ink.draw(O, color=color)


def arrow(O, a, b, width=8, color=(1.0, 1.0, 1.0), bend=0.25, u=1.0):
    """A hand-drawn curved arrow from a to b."""
    if u <= 0:
        return
    a, b = np.asarray(a, float), np.asarray(b, float)
    v = b - a
    mid = (a + b) / 2 + np.array((-v[1], v[0])) * bend
    tt = np.linspace(0, min(1.0, u), 24)[:, None]
    pts = (1 - tt) ** 2 * a + 2 * (1 - tt) * tt * mid + tt ** 2 * b
    ink = cast.Ink()
    ink.line(pts, width)
    if u >= 1:
        d = b - pts[-4]
        d /= max(1e-6, np.hypot(*d))
        n = np.array((-d[1], d[0]))
        ink.line([b - d * 30 + n * 20, b, b - d * 30 - n * 20], width)
    ink.draw(O, color=color)


def spark(F, pts, t, **kw):
    sparkle(F, [(int(round(x)), int(round(y))) for x, y in pts], t, **kw)


UI = {
    'place': TextSprite.pill("COTTINGLEY, ENGLAND  •  1917", NUNITO, 44, bg=SEPIA_BG),
    'y1920': TextSprite.pill("1920", NUNITO, 52, bg=SEPIA_BG),
    'sherlock': TextSprite("SHERLOCK HOLMES", ANTON, 96, fill=YELLOW, stroke_w=9),
    'created': TextSprite("the man who created", NUNITO, 50, fill=WHITE, stroke_w=7),
    'doyle': TextSprite("ARTHUR CONAN DOYLE", ANTON, 84, fill=YELLOW, stroke_w=9),
    'doyle_sub': TextSprite("creator of Sherlock Holmes", NUNITO, 46, fill=WHITE, stroke_w=7),
    'paper': TextSprite("PAPER!", MARKER, 110, fill=WHITE, stroke_w=9),
    'frances': TextSprite("FRANCES", NUNITO, 48, fill=WHITE, stroke_w=7),
    'elsie': TextSprite("ELSIE", NUNITO, 48, fill=WHITE, stroke_w=7),
    'dads_camera': TextSprite("dad's camera", MARKER, 60, fill=WHITE, stroke_w=7),
    'copied': TextSprite("COPIED!", MARKER, 84, fill=WHITE, stroke_w=8),
    'q': speech("?", 110, tail=-1),
    'fairies': speech("FAIRIES!", 84, tail=-1),
    'real': speech("REAL!", 92, tail=-1),
    'this_one': speech("THIS ONE IS REAL!", 62, tail=1),
    'shh': speech("Shh!", 80, tail=-1),
    'fake': stamp("FAKE"),
    'share': share_bubble(),
}
_years = {}


def year_sprite(y):
    if y not in _years:
        _years[y] = TextSprite(str(y), ANTON, 230, fill=WHITE, stroke_w=12)
    return _years[y]


# =============== shots ===============
def fairy_flip(O, pos, scale, flip, ang=0.0):
    """A paper fairy turning round: flip 0 shows the painted front, 1 the blank paper back."""
    sx = math.cos(math.pi * min(1.0, max(0.0, flip)))
    name = 'fairy1' if sx >= 0 else 'fairy1_back'
    prop(O, name, pos, scale, ang, sx=max(0.04, abs(sx)))


def shot_hook(t):
    O = TABLE_OUT.copy()
    s = keys(t, [(0.0, 960.0), (START['beck'], 1010.0)])
    M = print_at(O, PHOTO1, (540, 880), s, -3 + 1.5 * ramp(t, 0, START['beck']))
    if t >= T['man'] - 0.15:   # Doyle comes up from below, magnifying glass to his eye
        k = ease_out(ramp(t, T['man'] - 0.15, T['man'] + 0.35)) * (1 - ease(ramp(t, T['fairies0'] - 0.3, T['fairies0'])))
        if k > 0:
            dy = CAST['doyle']
            c = np.array((860.0, 1880 - 330 * k))
            cast.put(O, dy.heads['starry'], cast.affine(dy.head_anchor, c, -8 + 3 * math.sin(2 * math.pi * 0.7 * t), 0.95))
            magnifier(O, c + (-90, -30), 1.0, -20)
    if t >= T['fairies0'] - 0.1:   # a fairy comes off the photo... and turns out to be paper
        u = ease_out(ramp(t, T['fairies0'] - 0.1, T['fairies0'] + 0.5))
        fx, fy, fs, fa = PHOTO_FAIRIES['fairy1']
        src = apply(M, np.array((fx, fy)) + PHOTO_BORDER)
        pos = src + (np.array((540.0, 900.0)) - src) * u
        sc = fs * scale_of(M) / 0.5 * (1 - u) + 2.2 * u
        flip = ease(ramp(t, T['paper'] - 0.12, T['paper'] + 0.2))
        if flip > 0.5:   # the hatpin through its back
            prop(O, 'hatpin', pos + (0, 260), 2.0, 0)
        fairy_flip(O, pos, sc, flip, ang=fa * (1 - u))

    def ui(O):
        if t >= T['sherlock'] - 0.1:
            k = back(ramp(t, T['sherlock'] - 0.1, T['sherlock'] + 0.2)) * (1 - ramp(t, T['fairies0'] - 0.2, T['fairies0']))
            if k > 0:
                UI['created'].draw(O, 540, 210, scale=k)
                UI['sherlock'].draw(O, 540, 310, scale=k)
                prop(O, 'deerstalker', (115, 300), 0.6 * k, -10)
        if t >= T['paper'] + 0.05:
                UI['paper'].draw(O, 760, 560, scale=back(ramp(t, T['paper'] + 0.05, T['paper'] + 0.3)), rot=-8)
    return O, [ui]


def ripples(F, pts, t, color=(0.85, 0.94, 0.95)):
    ink = cast.Ink()
    for k, (x, y) in enumerate(pts):
        for j in range(2):
            u = ((t * 0.8 + j * 0.5 + k * 0.3) % 1.0)
            rx, ry = 40 + 90 * u, 12 + 26 * u
            th = np.linspace(0, 2 * math.pi, 40)
            ink.line(np.stack((x + rx * np.cos(th), y + ry * np.sin(th)), 1), 5 * (1 - u) + 1)
    ink.draw(F, color=color, opacity=0.7)


def drips(F, pts, t, t0, rate=1.6):
    """Water dripping off: drops falling from each point, on a loop."""
    for k, (x, y) in enumerate(pts):
        u = ((t - t0) * rate + k * 0.37) % 1.0
        if t - t0 < u / rate:
            continue
        yy = y + 260 * u * u
        cv2.ellipse(F, (int(x), int(yy)), (7, 11), 0, 0, 360, (0.62, 0.8, 0.92), -1, cv2.LINE_AA)
        cv2.ellipse(F, (int(x - 2), int(yy - 4)), (2, 3), 0, 0, 360, (0.95, 0.98, 1.0), -1, cv2.LINE_AA)


def shot_beck(t):
    t0 = START['beck']
    F = BECK.copy()
    x, floor = 600.0, BECK_FEET
    ch = CAST['frances']
    d = ch.D
    kick = math.sin(2 * math.pi * 1.6 * (t - t0)) * (1 - ramp(t, T['soaked'] - 0.4, T['soaked']))
    base = np.array((x, floor - 1.55 * d))
    legs = standing_legs(base, d, floor)
    hipp, knee, ank = legs['r']
    legs['r'] = (hipp, knee + (0.15 * d * max(0, kick), -0.12 * d * max(0, kick)), (ank[0] + 0.32 * d * max(0, kick), ank[1] - 0.25 * d * max(0, kick)))
    neck = ch.place(base)
    arms = {'l': dict(to=neck + (-0.62 * d, 0.3 * d), bend=(-1, 0.6), hand="open", ang=math.radians(-160), side=1),
            'r': dict(to=neck + (0.6 * d, 0.3 * d), bend=(1, 0.6), hand="open", ang=math.radians(-20), side=-1)}
    ch.draw(F, dict(base=base, breath=breath(t), face='fresh', legs=legs, toe=1, arms=arms, tilt=4 * math.sin(2 * math.pi * 0.8 * t)))
    # Ankle-deep: the water closes over her feet, with rings around them
    for side in ('l', 'r'):
        ax, ay = legs[side][2]
        if ay > floor - 0.2 * d:
            F[int(ay - 18):int(ay + 30), int(ax - 60):int(ax + 60)] = BECK[int(ay - 18):int(ay + 30), int(ax - 60):int(ax + 60)]
    ripples(F, [(x - 0.13 * d, floor - 10), (x + 0.13 * d, floor - 10)], t)
    if kick > 0.2:   # splashes off the kicking foot
        rng = np.random.default_rng(int(t * FPS))
        for _ in range(10):
            sx, sy = legs['r'][2][0] + rng.uniform(-30, 60), legs['r'][2][1] - rng.uniform(20, 160)
            cv2.circle(F, (int(sx), int(sy)), int(rng.uniform(5, 11)), (0.82, 0.92, 0.96), -1, cv2.LINE_AA)
    if t >= T['soaked'] - 0.1:
        drips(F, [(x - 0.4 * d, floor - 0.5 * d), (x + 0.4 * d, floor - 0.52 * d), (x, floor - 0.48 * d), (x - 0.2 * d, floor - 2.1 * d),
                  (x + 0.25 * d, floor - 2.0 * d)], t, T['soaked'] - 0.1)
    v = keys(t, [(t0, (648.0, 1450.0, 1.05)), (T['soaked'] - 0.3, (620.0, 1560.0, 1.25)), (START['home'], (620.0, 1600.0, 1.35))])

    def ui(O):
        if t >= T['y1917'] - 0.1:
            UI['place'].draw(O, 540, 230, scale=back(ramp(t, T['y1917'] - 0.1, T['y1917'] + 0.2)))
    return camera(F, *v), [ui]


def shot_home(t):
    t0 = START['home']
    F = PARLOUR.copy()
    ty = T['fairies1'] - 0.25
    cv2.ellipse(F, (430, PARLOUR_FLOOR - 4), (int(110 + 60 * ramp(t, t0, START['camera'])), 26), 0, 0, 360, (0.52, 0.62, 0.66), -1, cv2.LINE_AA)
    mum = stand('mum', 880, PARLOUR_FLOOR, t, 'grumpy', hips, 1.0, tilt=-4, blink=blinking(t, [t0 + 1.1]))
    CAST['mum'].draw(F, mum)
    excited = t >= ty
    fr_arms = None if not excited else (lambda neck, d: {'l': dict(to=neck + (-0.55 * d, -0.2 * d), bend=(-1, 0.3), hand="open", ang=-2.2, side=1, front=True),
                                                         'r': dict(to=neck + (0.6 * d, -0.25 * d), bend=(1, 0.3), hand="open", ang=-1.0, side=-1, front=True)})
    fr = stand('frances', 430, PARLOUR_FLOOR, t, 'fresh' if excited else 'pout', fr_arms, 0.0, tilt=6 if excited else -6,
               pop=0.08 * (1 - ease_out(ramp(t, ty, ty + 0.3))) * excited)
    CAST['frances'].draw(F, fr)
    d = D_KID
    drips(F, [(430 - 0.4 * d, PARLOUR_FLOOR - 0.5 * d), (430 + 0.42 * d, PARLOUR_FLOOR - 0.52 * d), (430 - 0.2 * d, PARLOUR_FLOOR - 2.1 * d)], t, t0, 1.2)
    if excited:
        spark(F, [(330, 1150), (560, 1100), (450, 1000)], t, size=26, k=0.9 * ramp(t, ty, ty + 0.3), seed=3)
    v = (650.0, 1500.0, 1.12)

    def ui(O):
        if t >= T['excuse'] - 0.05:
            k = back(ramp(t, T['excuse'] - 0.05, T['excuse'] + 0.2)) * (1 - ramp(t, ty - 0.15, ty))
            put_rgba(O, UI['q'], (780, 520), scale=k, ang=6)
        if excited:
            put_rgba(O, UI['fairies'], (420, 600), scale=back(ramp(t, ty, ty + 0.2)), ang=-5)
    return camera(F, *v), [ui]


def shot_camera(t):
    t0 = START['camera']
    F = PARLOUR.copy()
    el = CAST['elsie']
    d = el.D
    el_neck = np.array((760.0, PARLOUR_FLOOR - 1.55 * d - d))
    cam_c = el_neck + (-0.12 * d, 0.45 * d + 6 * math.sin(2 * math.pi * 0.6 * t))
    pop = 1 + 0.12 * (1 - ease_out(ramp(t, T['borrowed'], T['borrowed'] + 0.3))) * (t >= T['borrowed'])

    def el_arms(neck, d):
        return {'l': dict(to=cam_c + (-0.33 * d * pop, 0.08 * d), bend=(-1, 0.6), hand="hold", ang=0.0, side=1),
                'r': dict(to=cam_c + (0.33 * d * pop, 0.08 * d), bend=(1, 0.6), hand="hold", ang=math.pi, side=-1)}
    wink = t >= T['prove'] - 0.05
    ep = stand('elsie', 760, PARLOUR_FLOOR, t, 'wink' if wink else 'sly', el_arms, 1.0, tilt=-5 + (6 if wink else 0))
    fp = stand('frances', 380, PARLOUR_FLOOR, t, 'fresh', None, 0.4, tilt=8, blink=blinking(t, [t0 + 1.6]))
    CAST['frances'].draw(F, fp)
    el.draw(F, ep, phase='back')
    prop(F, 'camera', cam_c, 1.15 * pop, -4)
    el.draw(F, ep, phase='front')
    if t >= T['borrowed']:
        spark(F, [cam_c + (-150, -120), cam_c + (160, -90)], t, size=26, k=0.9 * ramp(t, T['borrowed'], T['borrowed'] + 0.3), seed=6)
    v = keys(t, [(t0, (580.0, 1480.0, 1.15)), (START['darkroom'], (620.0, 1440.0, 1.28))])

    def ui(O):
        hf = head_at('frances', fp)
        he = head_at('elsie', ep)
        from_v = np.array(v)

        def out(p):   # stage -> output for this camera
            s = from_v[2] * OUT_W / SW
            hw, hh = OUT_W / 2 / s, OUT_H / 2 / s
            cx = min(max(from_v[0], hw), SW - hw)
            cy = min(max(from_v[1], hh), SH - hh)
            return np.array(((p[0] - cx) * s + OUT_W / 2, (p[1] - cy) * s + OUT_H / 2))
        UI['frances'].draw(O, *out(hf + (0, -0.85 * D_KID)), scale=back(ramp(t, t0 + 0.05, t0 + 0.3)))
        if t >= T['elsie2'] - 0.1:
            UI['elsie'].draw(O, *out(he + (0, -0.85 * D_TEEN)), scale=back(ramp(t, T['elsie2'] - 0.1, T['elsie2'] + 0.15)))
        if t >= T['dads'] - 0.1:
            p = out(cam_c + (0.62 * D_TEEN, -0.42 * D_TEEN))
            UI['dads_camera'].draw(O, p[0], p[1], scale=back(ramp(t, T['dads'] - 0.1, T['dads'] + 0.2)), rot=-6)
    return camera(F, *v), [ui]


def peek(F, head_sprite, anchor, pos, edge_x, bg, scale=1.0, ang=0.0):
    """A head peeking round a door edge: drawn, then the part left of edge_x painted back over from bg."""
    y0 = int(pos[1] - 300)
    y1 = int(pos[1] + 300)
    keep = F[y0:y1, :edge_x].copy()
    cast.put(F, head_sprite, cast.affine(anchor, pos, ang, scale))
    F[y0:y1, :edge_x] = keep


def shot_darkroom(t):
    t0 = START['darkroom']
    F = DARKROOM.copy()
    dad = CAST['dad']
    d = dad.D
    head = np.array((760.0, 1040.0))
    base = base_from_head(head, d)
    neck = dad.place(base)
    shock = t >= T['there3'] - 0.05
    arms = {'l': dict(to=np.array((560.0, DARK_BENCH + 40)), bend=(-0.5, 1), hand="flat", ang=math.radians(-150), side=1),
            'r': dict(to=np.array((760.0, DARK_BENCH + 40)), bend=(0.5, 1), hand="flat", ang=math.radians(-30), side=-1)}
    pose = dict(base=base, breath=breath(t), face='shock' if shock else 'focused', arms=arms, tilt=(-4 if shock else 10), nod=0.0 if shock else 0.05,
                pop=0.08 * (1 - ease_out(ramp(t, T['there3'] - 0.05, T['there3'] + 0.3))) * shock)
    dad.draw(F, pose, phase='back')
    # The girls peeking round the door
    for name, face, pos in (('elsie', 'sly', (300.0, 980.0)), ('frances', 'fresh', (290.0, 1260.0))):
        ch = CAST[name]
        peek(F, ch.heads[face], ch.head_anchor, np.array(pos) + (8 * math.sin(2 * math.pi * 0.5 * t + pos[1]), 0), 246, DARKROOM, 0.9, -12)
    over(F, DARK_FG)
    # The picture coming up in the middle tray
    u = ease(ramp(t, T['developed'], T['there3'] + 0.2))
    x0, y0, x1, y1 = TRAY
    M = cast.affine((0, 0), (x0 + 6, y0 + 4), 0.0, (x1 - x0 - 12) / PHOTO1.w, (y1 - y0 - 8) / PHOTO1.h)
    PHOTO1.draw(F, M, opacity=0.9 * u, tint=(1.0, 0.55, 0.5))
    dad.draw(F, dict(pose, desk_y=DARK_BENCH + 8), phase='front')
    if shock:
        spark(F, [(560, 1560), (700, 1540), (820, 1580)], t, size=24, k=0.9 * ramp(t, T['there3'], T['there3'] + 0.3), seed=9)
    v = keys(t, [(t0, (640.0, 1300.0, 1.1)), (T['there3'] - 0.2, (650.0, 1500.0, 1.4)), (START['photo'], (650.0, 1640.0, 2.1))])
    return camera(F, *v), []


def shot_photo(t):
    t0 = START['photo']
    O = TABLE_OUT.copy()
    s = keys(t, [(t0, 1040.0), (START['dad'], 1140.0)])
    M = print_at(O, PHOTO1, (540, 900), s, 1.5)
    pts = [apply(M, np.array(p[:2]) + PHOTO_BORDER) for p in PHOTO_FAIRIES.values()]
    spark(O, [p + (40, -90) for p in pts], t, size=22, k=0.8 * ramp(t, T['dancing'] - 0.2, T['dancing'] + 0.2), seed=11)
    return O, []


def shot_dad(t):
    t0 = START['dad']
    F = PARLOUR.copy()
    ch = CAST['dad']
    d = ch.D
    x = 640.0
    base = np.array((x, PARLOUR_FLOOR - 1.55 * d))
    neck = ch.place(base)
    pw = 300
    Mp = photo_M(PHOTO1, neck + (-0.5 * d, 0.62 * d), pw, -8)
    look = ((t - t0) * 0.7) % 1.0
    lens = neck + (-0.45 * d + 70 * math.sin(2 * math.pi * look), 0.5 * d + 30 * math.cos(2 * math.pi * look))
    stumped = t >= T['how'] - 0.1
    grip = magnifier(np.zeros((1, 1, 3), np.float32), lens, 0.8, -30)   # (where the hand goes; drawn later)
    arms = {'l': holding(Mp, PHOTO1.w, PHOTO1.h)['l'],
            'r': dict(to=grip, bend=(1, 0.4), hand="fist", ang=math.radians(-125), side=-1, front=True)}
    if stumped:   # scratching his head
        arms['r'] = dict(to=neck + NTH * d + (0.42 * d, -0.2 * d + 0.03 * d * math.sin(2 * math.pi * 6 * t)), bend=(1, 0.5), hand="open",
                         ang=math.radians(-100), side=-1, front=True)
    pose = dict(base=base, breath=breath(t), face='blank' if stumped else 'focused', legs=standing_legs(base, d, PARLOUR_FLOOR), toe=1,
                arms=arms, tilt=-8 if stumped else 6, nod=0.0 if stumped else 0.05)
    ch.draw(F, pose, phase='back')
    shadow(F, Mp, PHOTO1.w, PHOTO1.h, off=(6, 10), opacity=0.4)
    PHOTO1.draw(F, Mp)
    if not stumped:
        magnifier(F, lens, 0.8, -30)
    ch.draw(F, pose, phase='front')
    v = keys(t, [(t0, (600.0, 1400.0, 1.3)), (START['doyle'], (600.0, 1380.0, 1.38))])

    def ui(O):
        for k, tq in enumerate((T['but4'], T['how'])):
            if t >= tq - 0.1:
                put_rgba(O, UI['q'], (300 + 470 * k, 470 - 40 * k), scale=back(ramp(t, tq - 0.1, tq + 0.15)) * (0.8 + 0.2 * k), ang=(-8, 8)[k])
    return camera(F, *v), [ui]


def shot_doyle(t):
    t0 = START['doyle']
    F = STUDY.copy()
    ch = CAST['doyle']
    d = ch.D
    head = np.array((640.0, 1010.0))
    base = base_from_head(head, d)
    neck = ch.place(base)
    has = t >= T['reached'] - 0.1
    believe = t >= T['believed'] - 0.1
    Mp = photo_M(PHOTO1, neck + (-0.15 * d, 0.55 * d), 330, -4)
    lens = apply(Mp, (PHOTO1.w * 0.42, PHOTO1.h * 0.45)) + (14 * math.sin(2 * math.pi * 0.6 * t), 0)
    grip = magnifier(np.zeros((1, 1, 3), np.float32), lens, 0.85, -40)
    if has:
        arms = {'l': holding(Mp, PHOTO1.w, PHOTO1.h)['l'],
                'r': dict(to=grip, bend=(1, 0.4), hand="fist", ang=math.radians(-130), side=-1, front=True)}
    else:
        arms = {'l': dict(to=neck + (-0.2 * d, 0.78 * d), bend=(-0.45, 1), hand="flat", ang=math.radians(-160), side=1),
                'r': dict(to=neck + (0.2 * d, 0.78 * d), bend=(0.45, 1), hand="flat", ang=math.radians(-20), side=-1)}
    face = 'starry' if believe else 'focused'
    pose = dict(base=base, breath=breath(t), face=face, arms=arms, tilt=(6 if believe else -4) + 2 * math.sin(2 * math.pi * 0.5 * t),
                pop=0.07 * (1 - ease_out(ramp(t, T['believed'] - 0.1, T['believed'] + 0.25))) * believe)
    ch.draw(F, pose, phase='back')
    over(F, STUDY_FG)
    # The envelope with the photos flies in and lands on the desk
    u = ease(ramp(t, t0 + 0.1, T['reached'] - 0.15))
    if u < 1:
        p = np.array((-200.0, 700.0)) + (np.array((520.0, STUDY_DESK - 30)) - (-200.0, 700.0)) * u + (0, -260 * math.sin(math.pi * u))
        prop(F, 'envelope', p, 0.9, 360 * (1 - u) * 0.15)
    if has:
        shadow(F, Mp, PHOTO1.w, PHOTO1.h, off=(6, 10), opacity=0.4)
        PHOTO1.draw(F, Mp)
        magnifier(F, lens, 0.85, -40)
    ch.draw(F, dict(pose, desk_y=STUDY_DESK + 8), phase='front')
    if believe:
        spark(F, [head + (-200, -160), head + (220, -140), head + (0, -280)], t, size=30, k=0.9 * ramp(t, T['believed'], T['believed'] + 0.3), seed=13)
    v = keys(t, [(t0, (640.0, 1250.0, 1.1)), (T['believed'] - 0.2, (640.0, 1180.0, 1.25)), (START['magazine'], (640.0, 1160.0, 1.32))])

    def ui(O):
        UI['y1920'].draw(O, 540, 220, scale=back(ramp(t, t0 + 0.05, t0 + 0.3)) * (1 - ramp(t, T['arthur'] - 0.3, T['arthur'] - 0.1)))
        if t >= T['arthur'] - 0.1:
            k = back(ramp(t, T['arthur'] - 0.1, T['arthur'] + 0.2))
            UI['doyle'].draw(O, 590, 230, scale=k)
            UI['doyle_sub'].draw(O, 590, 320, scale=k)
            prop(O, 'deerstalker', (130, 260), 0.55 * k, -10)
    return camera(F, *v), [ui]


def shot_magazine(t):
    t0 = START['magazine']
    O = TABLE_OUT.copy()
    u = ease_out(ramp(t, t0, t0 + 0.55))
    mag = PICS['magazine']
    M = photo_M(mag, (540, 860 + 300 * (1 - u)), 760 * (0.5 + 0.5 * u), -4 + 30 * (1 - u))
    if t >= T['evidence'] - 0.1:   # the photo slides out of the magazine
        k = ease_out(ramp(t, T['evidence'] - 0.1, T['evidence'] + 0.4))
        print_at(O, PHOTO1, (540 + 260 * k, 900 + 420 * k), 560, 8 * k, opacity=min(1.0, 3 * k))
    shadow(O, M, mag.w, mag.h, opacity=0.6 * u)
    mag.draw(O, M)
    k = ease_out(ramp(t, T['real6'] - 0.4, T['real6']))   # Doyle pops up: "REAL!"
    c = np.array((230.0, 1990 - 330 * k))
    if k > 0:
        dy = CAST['doyle']
        cast.put(O, dy.heads['smug'], cast.affine(dy.head_anchor, c, 6, 0.85))

    def ui(O):
        if t >= T['real6'] - 0.05:
            put_rgba(O, UI['real'], c + (330, -60), scale=back(ramp(t, T['real6'] - 0.05, T['real6'] + 0.2)), ang=-6)
    return O, [ui]


def shush(neck, d, s=1):
    """A finger to the lips."""
    head = neck + NTH * d
    return {'l' if s > 0 else 'r': dict(to=head + (s * 0.05 * d, 0.38 * d), bend=(-s, 0.8), hand="point", ang=math.radians(-90), side=s, front=True,
                                        hand_scale=0.55),
            'r' if s > 0 else 'l': dict(to=neck + (-s * -0.4 * d, 0.95 * d), bend=(-s * -1, 0.2), hand="fist", side=-1 if s > 0 else 1)}


def shot_secret(t):
    t0 = START['secret']
    k = ease(ramp(t, T['y1983'] - 0.7, T['y1983'] + 0.1))   # young -> old
    Fy = Fo = None
    if k < 1:
        Fy = PARLOUR.copy()
        ep = stand('elsie', 760, PARLOUR_FLOOR, t, 'wink', lambda n, d: shush(n, d, -1), 1.0, tilt=-6)
        fp = stand('frances', 470, PARLOUR_FLOOR, t, 'sly', lambda n, d: shush(n, d, 1), 0.0, tilt=6)
        CAST['frances'].draw(Fy, fp)
        CAST['elsie'].draw(Fy, ep)
    if k > 0:
        Fo = PARLOUR.copy()
        conf = t >= T['confessed'] - 0.1
        oe_arms = None if not conf else (lambda n, d: {'l': dict(to=n + (-0.62 * d, -0.4 * d), bend=(-1, 0.3), hand="open", ang=math.radians(-110), side=1,
                                                                 front=True), 'r': hanging(n, d)['r']})
        oe = stand('old_elsie', 470, PARLOUR_FLOOR, t, 'fresh' if conf else 'sly', oe_arms, 0.3, tilt=8 if conf else 3)
        of = stand('old_frances', 790, PARLOUR_FLOOR, t, 'sly', None, 1.2, tilt=-5)
        CAST['old_elsie'].draw(Fo, oe)
        CAST['old_frances'].draw(Fo, of)
    F = Fy if Fo is None else Fo if Fy is None else Fy * (1 - k) + Fo * k
    v = keys(t, [(t0, (620.0, 1460.0, 1.15)), (START['reveal'], (620.0, 1420.0, 1.25))])

    def ui(O):
        if t < T['sixty'] - 0.2:
            put_rgba(O, UI['shh'], (360, 560), scale=back(ramp(t, t0 + 0.1, t0 + 0.35)), ang=-6)
        if T['sixty'] - 0.3 <= t:
            y = int(round(1920 + 63 * ease(ramp(t, T['sixty'] - 0.2, T['y1983'] + 0.1))))
            pop = 1 + 0.15 * (1 - ease_out(ramp(t, T['y1983'], T['y1983'] + 0.3))) * (y == 1983)
            year_sprite(y).draw(O, 540, 300, scale=pop * back(ramp(t, T['sixty'] - 0.3, T['sixty'])))
    return camera(F, *v), [ui]


def shot_reveal(t):
    t0 = START['reveal']
    O = TABLE_OUT.copy()
    book = PICS['book']
    Mb = print_at(O, book, (540, 470), 960, -2)
    page_fairy = apply(Mb, (1270, 580))   # the fairy picture on the right-hand page
    drawing = np.array((560.0, 1010.0))
    cut = ease(ramp(t, T['cut'] - 0.05, T['held'] - 0.1))
    lift = ease_out(ramp(t, T['held'] - 0.1, T['hatpins'] + 0.1))
    if t >= T['drawings'] - 0.15:
        k = ease_out(ramp(t, T['drawings'] - 0.15, T['drawings'] + 0.3))
        if cut < 1:   # Elsie's drawing on a sheet of paper
            sheet = np.array([drawing + (-200, -235), drawing + (200, -235), drawing + (200, 235), drawing + (-200, 235)])
            m = np.zeros(O.shape[:2], np.float32)
            cv2.fillConvexPoly(m, np.round(sheet).astype(np.int32), 1.0, cv2.LINE_AA)
            m = cv2.GaussianBlur(m, (0, 0), 1.0)[..., None] * k * (1 - cut)
            O[:] = O * (1 - m) + np.array((0.95, 0.92, 0.85), np.float32) * m
        pos = drawing + (0, -60 * lift)
        if lift > 0:
            prop(O, 'hatpin', pos + (24, 170 - 30 * lift), 1.3, 6)
        prop(O, 'fairy1', pos, 1.2 * k * (1 + 0.1 * lift), -4 + 4 * lift)
    if T['cut'] - 0.05 <= t < T['held'] + 0.1:   # the scissors go round her
        a = 2 * math.pi * cut - math.pi / 2
        sc_pos = drawing + (185 * math.cos(a), 215 * math.sin(a))
        snip = 8 * math.sin(2 * math.pi * 7 * t)
        prop(O, 'scissors', sc_pos, 1.1, math.degrees(a) + 90 + snip, anchor=(300, 200))

    def ui(O):
        if t >= T['copied'] - 0.1:
            arrow(O, page_fairy + (-30, 150), drawing + (-150, -260), u=ramp(t, T['copied'] - 0.1, T['copied'] + 0.25), bend=0.3, color=(0.95, 0.85, 0.3))
            UI['copied'].draw(O, 210, 790, scale=back(ramp(t, T['copied'], T['copied'] + 0.25)), rot=-8)
        if t >= T['hatpins_e'] - 0.05:
            put_rgba(O, UI['fake'], (590, 1000), scale=1.1 * (1 + 0.6 * (1 - ease_out(ramp(t, T['hatpins_e'] - 0.05, T['hatpins_e'] + 0.15)))), ang=-12,
                     opacity=ramp(t, T['hatpins_e'] - 0.05, T['hatpins_e'] + 0.05))
    return O, [ui]


def shot_fifth(t):
    t0 = START['fifth']
    O = TABLE_OUT.copy()
    s = keys(t, [(t0, 940.0), (T['until'], 1000.0), (START['cta'], 1260.0)])
    c = keys(t, [(t0, (540.0, 820.0)), (T['until'], (540.0, 840.0)), (START['cta'], (560.0, 900.0))])
    M = print_at(O, PHOTO5, c, s, -2)
    # The pale shapes in the grass shimmer
    glow_k = 0.5 + 0.5 * math.sin(2 * math.pi * 0.8 * (t - t0))
    for name, (x, y, sc, ang) in FIFTH_FAIRIES.items():
        p = apply(M, np.array((x, y)) + PHOTO_BORDER)
        g = np.zeros_like(O)
        cv2.circle(g, (int(p[0]), int(p[1])), int(70 * scale_of(M) / 0.6), (0.3, 0.27, 0.2), -1, cv2.LINE_AA)
        O += cv2.GaussianBlur(g, (0, 0), 40) * glow_k * ramp(t, T['until'] - 0.3, T['day'])
    k = ease_out(ramp(t, t0 + 0.05, t0 + 0.4)) * (1 - ease(ramp(t, T['until'], T['died'])))   # old Frances: "this one is real!"
    hc = np.array((880.0, 1730 + 400 * (1 - k)))
    if k > 0:
        of = CAST['old_frances']
        cast.put(O, of.heads['focused'], cast.affine(of.head_anchor, hc, -6, 0.95), opacity=min(1.0, 1.5 * k))

    def ui(O):
        if t < T['died']:
            if T['swore'] - 0.1 <= t < T['until']:
                put_rgba(O, UI['this_one'], hc + (-390, -70), scale=back(ramp(t, T['swore'] - 0.1, T['swore'] + 0.15)), ang=4)
    return O, [ui]


def shot_cta(t):
    t0 = START['cta']
    O = TABLE_OUT.copy()
    M = print_at(O, PHOTO1, (540, 1020), keys(t, [(t0, 940.0), (END, 990.0)]), -3)
    # A paper fairy on its hatpin, swaying on the corner of the photo
    base = apply(M, (PHOTO1.w * 0.86, PHOTO1.h * 0.8))
    sway = 7 * math.sin(2 * math.pi * 0.7 * t)
    prop(O, 'hatpin', base + (10, 40), 1.6, sway * 0.3)
    prop(O, 'fairy1', base + (0, -150), 1.25, sway)

    def ui(O):
        if t >= T['send'] - 0.05:
            b = back(ramp(t, T['send'] - 0.05, T['send'] + 0.25))
            put_rgba(O, UI['share'], (540, 380 + 10 * math.sin(2 * math.pi * 1.1 * t)), 1.3 * b, -3)
    return O, [ui]


SHOTS = {'hook': shot_hook, 'beck': shot_beck, 'home': shot_home, 'camera': shot_camera, 'darkroom': shot_darkroom, 'photo': shot_photo,
         'dad': shot_dad, 'doyle': shot_doyle, 'magazine': shot_magazine, 'secret': shot_secret, 'reveal': shot_reveal, 'fifth': shot_fifth,
         'cta': shot_cta}


# =============== captions ===============
HOT = {'sherlock', 'holmes', 'paper', '1917', 'soaked', 'fairies', 'camera', 'prove', 'developed', 'dancing', 'believe', 'doyle', 'believed',
       'magazine', 'evidence', 'real', 'secret', '60', '1983', 'confessed', 'drawings', 'copied', 'book', 'hatpins', 'swore', 'died', 'send', 'friend',
       'believes'}


def build_captions():
    caps, i = [], 0
    while i < len(WORDS):
        w = WORDS[i]
        grp, disp = [w], w['w']
        if i + 1 < len(WORDS):
            v = WORDS[i + 1]
            short = len(norm(w['w'])) + len(norm(v['w'])) <= 8
            if short and w['w'][-1].isalnum() and v['line'] == w['line'] and norm(w['w']) not in HOT and norm(v['w']) not in HOT:
                grp, disp = [w, v], w['w'] + ' ' + v['w']
        disp = disp.replace('...', '').rstrip('.,:?')
        caps.append({'text': disp, 's': grp[0]['s'] - 0.03, 'e': grp[-1]['e'], 'hot': any(norm(g['w']) in HOT for g in grp)})
        i += len(grp)
    for a, b in zip(caps, caps[1:]):
        a['end'] = b['s'] if b['s'] - a['e'] < 0.6 else a['e'] + 0.25
    caps[-1]['end'] = caps[-1]['e'] + 0.8
    return caps


CAPS = build_captions()
_cap_sprites = {}


def captions(O, t):
    for i, c in enumerate(CAPS):
        if c['s'] <= t < c['end']:
            if i not in _cap_sprites:   # drawn when first needed; only the last few are kept
                if len(_cap_sprites) > 6:
                    _cap_sprites.clear()
                _cap_sprites[i] = TextSprite(c['text'], NUNITO, 96, fill=YELLOW if c['hot'] else WHITE, stroke_w=8, max_w=960)
            _cap_sprites[i].draw(O, OUT_W / 2, 1344, scale=0.84 + 0.16 * back(ramp(t, c['s'], c['s'] + 0.1)))
            break


# =============== the old-film finish (as in projects/mincemeat) ===============
_yy, _xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
_r2 = ((_xx - OUT_W / 2) / (OUT_W * 0.62)) ** 2 + ((_yy - OUT_H / 2) / (OUT_H * 0.62)) ** 2
VIGNETTE = (1 - 0.2 * np.clip(_r2, 0, 1.6) ** 1.5)[..., None].astype(np.float32)
del _yy, _xx, _r2
_grng = np.random.default_rng(5)
GRAIN = [cv2.GaussianBlur(_grng.standard_normal((OUT_H, OUT_W)).astype(np.float32), (0, 0), 0.8)[..., None] for _ in range(6)]
SEPIA = np.array([1.06, 0.97, 0.8], np.float32)
WARM = np.array([1.03, 1.0, 0.95], np.float32)


def film(O, t):
    """A warm old-film look: a little sepia, a soft vignette and fine moving grain (no gate weave or flicker)."""
    lum = (O * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    O = (O * 0.8 + lum * SEPIA * 0.2) * WARM * VIGNETTE
    O += GRAIN[int(t * FPS) % len(GRAIN)] * 0.012
    return np.clip(O, 0, 1)


# =============== frames ===============
def frame(t):
    name = max((c for c in CUTS if c[1] <= t), key=lambda c: c[1])[0]
    O, ui = SHOTS[name](t)
    O = film(cast.grade(O), t)
    for f in ui:
        f(O)
    captions(O, t)
    return to_u8(O)


if __name__ == '__main__':   # stills (the full render is handled near the top)
    out = sys.argv[1]
    for t in [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')]:
        Image.fromarray(frame(t)).save(f'{out}_t{t:05.2f}.png')
