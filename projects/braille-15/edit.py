"""Puts the Louis Braille video together, frame by frame (1080x1920, 30 fps).

Every shot is a still background from bg.py (the school or a period set, rendered a little larger than the frame),
pushed in slowly. The cast is painted for each frame (people.py: walking, blinking, gestures, props) and stood in the
set through the shot's camera: scaled by distance, hidden behind nearer things by the background's depth, a soft
shadow at the feet, the same depth of field. The characters stay exactly as painted (bright and flat). On top: cards,
labels, a flash or a fade where the story needs one, and word-by-word captions. The narration timings (words.json)
drive everything: every shot and every gesture starts on a word.

Usage: python edit.py <out.mp4> --renders <bg dir> [--workers 3] [--stills 1.5,7.2]   (stills: JPEGs instead of a video)"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import people as PP  # noqa: E402

FPS, W, H = 30, 1080, 1920
SHOTS = json.load(open(os.path.join(HERE, 'shots.json')))
FONT = os.path.join(HERE, '..', '..', 'assets', 'fonts', 'Nunito-Black.ttf')
ART = os.path.join(HERE, 'art')
PP.LOOKS['teacher'] = (dict(hat='hair', hat_col='#5a5048', outfit='suit', top_col='#3a3026', mustache='pencil'), 1.75)
NIGHT = (1.0, 0.86, 0.7)   # the cast by candlelight: still flat and bright, just warmer


# ---------------------------------------------------------------- the narration's timings
from cues import END, LN, WJ, WORDS, cue, cue_end, norm  # noqa: E402


# ---------------------------------------------------------------- the camera
class Cam:
    """Blender's camera for a shot: points in the world to pixels of the (oversize) background, and depth along the
    camera's axis (what bg.py's depth pass holds)."""

    def __init__(self, c, Wb, Hb):
        self.c = c
        self.pos = np.array(c['pos'], float)
        f = np.array(c['tgt'], float) - self.pos
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, (0.0, 0.0, 1.0))
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.fpx = c['lens'] / 36.0 * max(Wb, Hb)   # sensor fit: 36 mm across the long side
        self.Wb, self.Hb = Wb, Hb

    def project(self, p):
        d = np.asarray(p, float) - self.pos
        z = float(d @ self.f)
        return self.Wb / 2 + self.fpx * float(d @ self.r) / z, self.Hb / 2 - self.fpx * float(d @ self.u) / z, z

    def coc(self, z):
        """Depth-of-field blur radius in pixels for something at depth z (thin lens)."""
        if 'fstop' not in self.c:
            return 0.0
        f, s, N = self.c['lens'] / 1000.0, self.c['focus'], self.c['fstop']
        c = f * f / (N * max(s - f, 1e-3)) * abs(z - s) / max(z, 1e-3)
        return c / 0.036 * max(self.Wb, self.Hb)


_BG = {}


def background(name, renders):
    if name not in _BG:
        img = cv2.imread(os.path.join(renders, name + '.png'), cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32) / 255
        z = cv2.imread(os.path.join(renders, name + '_z.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535 * 100
        if z.shape[:2] != img.shape[:2]:
            z = cv2.resize(z, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
        _BG[name] = (img, z)
    return _BG[name]


# ---------------------------------------------------------------- props held in a hand (sprite pixels, D = 240)
def _prop(draw, w, h, anchor):
    im = Image.new('RGBA', (w * 2, h * 2), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), 2)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:4]
    return dict(sprite=a, anchor=anchor)


def _awl(d, s):
    d.rounded_rectangle((0, 8 * s, 70 * s, 32 * s), 11 * s, fill=(150, 98, 52, 255), outline=(36, 26, 25, 255), width=int(3 * s))
    d.rectangle((68 * s, 12 * s, 80 * s, 28 * s), fill=(150, 150, 156, 255), outline=(36, 26, 25, 255), width=int(2 * s))
    d.polygon([(80 * s, 15 * s), (140 * s, 20 * s), (80 * s, 25 * s)], fill=(170, 172, 180, 255), outline=(36, 26, 25, 255))


def _book(d, s):
    d.rounded_rectangle((4 * s, 4 * s, 196 * s, 146 * s), 8 * s, fill=(46, 72, 120, 255), outline=(36, 26, 25, 255), width=4 * s)
    d.rectangle((14 * s, 120 * s, 186 * s, 138 * s), fill=(236, 228, 206, 255), outline=(36, 26, 25, 255), width=2 * s)


def _bigbook(d, s):
    """One of the giant embossed books, closed, seen from the front a little from above: the page block's top edge,
    the blue cloth cover with a brass title plate and corner pieces."""
    ink = (36, 26, 25, 255)
    d.polygon([(10 * s, 40 * s), (40 * s, 6 * s), (226 * s, 6 * s), (220 * s, 40 * s)], fill=(236, 228, 206, 255), outline=ink)
    for k in range(1, 5):
        y = (40 - 7 * k) * s
        d.line([(12 * s + k * 7 * s, y), (221 * s, y)], fill=(190, 178, 150, 255), width=int(2 * s))
    d.rounded_rectangle((4 * s, 38 * s, 224 * s, 206 * s), 8 * s, fill=(46, 72, 120, 255), outline=ink, width=int(5 * s))
    d.rounded_rectangle((62 * s, 80 * s, 166 * s, 120 * s), 6 * s, fill=(214, 178, 98, 255), outline=ink, width=int(3 * s))
    for (x, y) in ((4, 38), (224, 38), (4, 206), (224, 206)):
        d.ellipse(((x - 14) * s, (y - 14) * s, (x + 14) * s, (y + 14) * s), fill=(196, 160, 84, 255), outline=ink, width=int(3 * s))


def _paper(d, s):
    d.rectangle((2 * s, 2 * s, 88 * s, 118 * s), fill=(244, 236, 214, 255), outline=(36, 26, 25, 255), width=3 * s)
    for r in range(5):
        for c in range(4):
            if (r * 3 + c) % 3:
                d.ellipse(((14 + c * 20) * s, (16 + r * 20) * s, (20 + c * 20) * s, (22 + r * 20) * s), fill=(80, 66, 58, 255))


def _dotcard(d, s):
    d.rectangle((2 * s, 2 * s, 78 * s, 118 * s), fill=(244, 236, 214, 255), outline=(36, 26, 25, 255), width=3 * s)
    for r in range(6):
        for c in range(2):
            if (r + c * 2) % 3:
                d.ellipse(((22 + c * 30) * s, (12 + r * 17) * s, (32 + c * 30) * s, (22 + r * 17) * s), fill=(80, 66, 58, 255))


PROPS = {}


def prop(name):
    if not PROPS:
        PROPS['awl'] = _prop(lambda d, s: _awl(d, s * 1.45), 203, 58, (44, 29))
        PROPS['bigbook'] = _prop(_bigbook, 230, 212, (16, 196))
        PROPS['book'] = _prop(_book, 200, 150, (100, 75))
        PROPS['paper'] = _prop(_paper, 90, 120, (45, 60))
        PROPS['dotcard'] = _prop(_dotcard, 80, 120, (40, 60))
    return PROPS[name]


# ---------------------------------------------------------------- a fingertip on the braille (the opening close-up)
FINGER_W = 0.017                          # a fingertip's width, metres
SIGN_Y, CELL0, CELL3, ROW = 9.0936, 21.6928, 21.6673, 1.4455   # room 104's sign: its face, the first and last braille cells, the lower dot row
FDIR = np.array((-0.47, 0.0, -0.88))      # from the tip toward the hand: right and down across the sign
_FINGER = {}


def finger_sprite():
    """A cartoon fingertip, nail side to us, leaning in from the lower right: premultiplied RGBA floats, the point that
    touches (pixels) and the finger's width in pixels."""
    if not _FINGER:
        w, n, pad, ss = 300, 8.0, 30, 2
        ink, skin = (36, 26, 25, 255), (243, 226, 207, 255)
        im = Image.new('RGBA', ((w + 2 * pad) * ss, (int(w * n) + 2 * pad) * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        x0, y0, F2 = pad * ss, pad * ss, w * ss
        d.rounded_rectangle((x0, y0, x0 + F2, im.height + F2), radius=F2 // 2, fill=skin, outline=ink, width=int(0.07 * F2))
        d.rounded_rectangle((x0 + 0.22 * F2, y0 + 0.1 * F2, x0 + 0.78 * F2, y0 + 0.9 * F2), radius=int(0.27 * F2), fill=(250, 238, 228, 255),
                            outline=(168, 128, 116, 255), width=int(0.03 * F2))
        for yy in (1.75, 1.93, 3.7):   # knuckle creases
            d.arc((x0 + 0.28 * F2, y0 + yy * F2, x0 + 0.72 * F2, y0 + (yy + 0.16) * F2), 200, 340, fill=(190, 150, 132, 255), width=int(0.025 * F2))
        im = im.resize((im.width // ss, im.height // ss), Image.LANCZOS)
        tip = np.array((pad + w / 2, pad + 0.42 * w)) - (im.width / 2, im.height / 2)
        ang = 28.0
        im = im.rotate(ang, resample=Image.BICUBIC, expand=True)
        a = math.radians(ang)
        tip = np.array((im.width / 2, im.height / 2)) + (math.cos(a) * tip[0] + math.sin(a) * tip[1], -math.sin(a) * tip[0] + math.cos(a) * tip[1])
        f = np.asarray(im).astype(np.float32) / 255
        f[..., :3] *= f[..., 3:4]
        _FINGER.update(img=f, tip=tip, w=w)
    return _FINGER['img'], _FINGER['tip'], _FINGER['w']


def finger_path():
    """(time, tip point): in from the lower right, onto the first cell, then along the four cells."""
    def p(x):
        return np.array((x, SIGN_Y, ROW))
    a = p(CELL0 + 0.0045)
    return [(0.0, a + FDIR * 0.13), (0.5, a), (cue(0, 'read') - 0.15, p(CELL0 - 0.002)), (cue(0, 'using') - 0.35, p(CELL3 - 0.004))]


def at_path(path, t):
    if t <= path[0][0]:
        return path[0][1]
    for (ta, a), (tb, b) in zip(path, path[1:]):
        if ta <= t <= tb:
            return a + (b - a) * ease((t - ta) / (tb - ta))
    return path[-1][1]


def paste(F, pic, x0, y0, mul=None):
    """Composites premultiplied RGBA `pic` onto F at (x0, y0) (or, with mul, darkens F by mul times the alpha map `pic`)."""
    Hb, Wb = F.shape[:2]
    X0, Y0 = int(round(x0)), int(round(y0))
    ax0, ay0, ax1, ay1 = max(0, X0), max(0, Y0), min(Wb, X0 + pic.shape[1]), min(Hb, Y0 + pic.shape[0])
    if ax1 <= ax0 or ay1 <= ay0:
        return
    p = pic[ay0 - Y0:ay1 - Y0, ax0 - X0:ax1 - X0]
    if mul is not None:
        F[ay0:ay1, ax0:ax1] *= (1 - mul * p[..., None])
    else:
        F[ay0:ay1, ax0:ax1] = F[ay0:ay1, ax0:ax1] * (1 - p[..., 3:4]) + p[..., :3]


def draw_finger(F, cam, path, t):
    img, tip, wpx = finger_sprite()
    u, v, z = cam.project(at_path(path, t))
    zf = max(z - 0.01, 0.02)   # the finger is a little nearer than the sign it touches
    k = FINGER_W * cam.fpx / zf / wpx
    pic = cv2.resize(img, (max(1, int(img.shape[1] * k)), max(1, int(img.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR)
    x0, y0 = u - tip[0] * k, v - tip[1] * k
    m = cam.fpx / z   # pixels per metre on the sign
    paste(F, cv2.GaussianBlur(pic[..., 3], (0, 0), max(0.5, 0.0035 * m)), x0 - 0.002 * m, y0 + 0.0035 * m, mul=0.32)   # its soft shadow
    paste(F, pic, x0, y0)


# ---------------------------------------------------------------- the story, shot by shot
def C(name, at, look, arms=('down', 'down'), face='neutral', legs='stand', keys=(), path=None, props=(), shake=None, punch=None):
    """A cast member in a shot: where they stand (x, y, floor z) and what they look at (a point or 'cam'). keys: (time,
    {changes}) from that moment on (face, arms, look); path: (time, (x, y)) points they walk through; props: (name,
    hand, angle, offset in head units); shake: (t0, t1) a head shake; punch: (t0, t1) the hand bobbing (punching)."""
    return dict(name=name, at=at, look=look, arms=arms, face=face, legs=legs, keys=list(keys), path=path, props=list(props), shake=shake,
                punch=punch)


def timeline():
    T = []

    def shot(t0, bg, move, cast=(), cards=(), labels=(), fx=(), bg2=None, tint=None):
        T.append(dict(t0=t0, bg=bg, bg2=bg2, move=move, cast=list(cast), cards=list(cards), labels=list(labels), fx=list(fx), tint=tint))

    board = (47.4, 7.6)
    jax_at, sign = (21.17, 9.45, 0.0), (21.68, 9.08)   # Jax at the door of room 104, his fingertip on its sign
    # 0: a fingertip reads the raised dots on a room sign
    shot(0.0, 'sign_macro', (1.0, 1.14, (0.5, 0.5), (0.47, 0.5)), fx=[('finger', finger_path())])
    # 0b: it's Jax, at a classroom door in our school; he turns around on "using"
    t = cue(0, 'using')
    shot(t, 'hook_sign', (1.0, 1.1, (0.5, 0.5), (0.57, 0.45)), [
        C('jax', jax_at, sign, ('touch_hi', 'down'), 'focused', keys=[(t + 0.15, dict(look=(20.2, 10.2))), (t + 0.3, dict(look='cam', face='shock'))])])
    # 1: Coupvray, 1812: the father at his bench, little Louis watching
    t = cue(1)
    shot(t, 'ws_wide', (1.0, 1.1, (0.5, 0.5), (0.46, 0.52)), [
        C('father', (3.85, 4.72, 0.0), (3.85, 6.2), ('desk', 'desk'), 'focused'),
        C('louis3', (2.35, 4.05, 0.0), (3.85, 4.72), ('down', 'wave'), 'fresh', keys=[(cue(1, 'playing'), dict(arms=('down', 'down')))])],
        labels=[(cue(1, 'eighteen'), 'Coupvray, France, 1812'), (cue(1, 'Louis'), 'Louis, age 3')])
    # 2: he reaches for the awl; a white flash on "eye" (the accident is never shown)
    t = cue(2)
    shot(t, 'ws_bench', (1.0, 1.18, (0.5, 0.52), (0.55, 0.55)), [
        C('louis3', (3.02, 4.78, 0.0), (3.3, 5.06), ('reach', 'down'), 'fresh', keys=[(cue(2, 'and'), dict(face='shock'))])],
        fx=[('flash', cue(2, 'eye')), ('black', cue(2, 'eye') + 0.12, cue(3) - 0.02)])
    # 3: blind by five: by the window at dusk, the light going
    t = cue(3)
    shot(t, 'ws_window', (1.0, 1.1, (0.55, 0.5), (0.62, 0.5)), [
        C('louis3', (6.3, 2.85, 0.0), (7.0, 2.85), ('down', 'down'), 'calm',
          keys=[(cue(3, 'completely'), dict(look='cam', face='sad_closed'))])],
        fx=[('fade_in', t, 0.4), ('dim', cue(3, 'by'), cue_end(3) + 0.25, 0.55)], labels=[(cue(3, 'five'), 'Age 5')])
    # 4: Paris, 1819: he walks into the school for blind children
    t = cue(4)
    shot(t, 'cl_wide', (1.0, 1.12, (0.5, 0.5), (0.46, 0.5)), [
        C('student1', (43.4, 3.98, 0.0), (43.4, 7.5), ('desk', 'desk'), 'calm', legs='sit'),
        C('student2', (44.2, 3.98, 0.0), (44.2, 7.5), ('desk', 'desk'), 'calm', legs='sit'),
        C('student3', (47.6, 3.98, 0.0), (47.6, 7.5), ('desk', 'desk'), 'calm', legs='sit'),
        C('louis', (50.2, 3.3, 0.0), (45.0, 3.3), ('swing_f', 'swing_b'), 'calm',
          path=[(t, (50.2, 3.3)), (t + 2.4, (47.2, 3.3))], keys=[(t + 2.45, dict(arms=('down', 'down'), look=(45.0, 3.3)))])],
        labels=[(cue(4, 'Paris') - 0.4, 'Royal Institute for Blind Youth, Paris, 1819')])
    # 5: giant raised letters, read with a fingertip
    t = cue(5)
    shot(t, 'cl_book', (1.0, 1.12, (0.5, 0.56), (0.5, 0.62)), [
        C('louis', (43.12, 1.78, 0.0), (43.12, 3.2), ('read', 'down'), 'concentrate', legs='sit')])
    # 5b: so heavy the kids could barely lift them
    t = cue(5, 'so')
    shot(t, 'cl_lift', (1.0, 1.1, (0.5, 0.5), (0.5, 0.47)), [
        C('student1', (41.05, 4.75, 0.0), 'cam', ('heave_lo', 'heave_lo'), 'focused', props=[('bigbook', 'l', 0.0, (0.0, 0.0), False)],
          keys=[(cue(5, 'heavy') - 0.1, dict(arms=('heave', 'heave'), face='panic'))], shake=(cue(5, 'heavy'), cue(6), 2.2, 7.0))])
    # 6: one page took forever: morning turns to evening
    t = cue(6)
    shot(t, 'cl_book', (1.08, 1.22, (0.5, 0.6), (0.5, 0.62)), [
        C('louis', (43.12, 1.78, 0.0), (43.12, 3.2), ('read', 'down'), 'concentrate', legs='sit', keys=[(cue_end(6) - 0.3, dict(face='sleep'))])],
        bg2='cl_book_sunset', fx=[('xfade', t + 0.2, cue_end(6))])
    # 7: the school tries a code of raised dots (Barbier's), presented by a teacher
    t = cue(7)
    studs = [C('student2', (46.2, 3.98, 0.0), board, ('desk', 'desk'), 'calm', legs='sit'),
             C('louis', (47.2, 3.98, 0.0), board, ('desk', 'desk'), 'calm', legs='sit'),
             C('student3', (48.2, 3.98, 0.0), board, ('desk', 'desk'), 'calm', legs='sit')]
    shot(t, 'cl_class', (1.0, 1.1, (0.5, 0.5), (0.5, 0.46)), studs + [
        C('teacher', (46.15, 7.2, 0.2), (47.3, 3.0), ('up', 'down'), 'fresh', props=[('dotcard', 'l', 0.0, (0.1, -0.05))],
          keys=[(cue(8), dict(face='pout'))])],
        cards=[('barbier.png', cue(7, 'retired') - 0.1, cue(8) - 0.05, (0.74, 0.29), 0.32, 'Charles Barbier'),
               ('cell12.png', cue(8, 'way') - 0.1, cue(9) - 0.05, (0.5, 0.42), 0.48, None)],
        labels=[(cue(7, 'code'), 'Code by Charles Barbier, 1821')])
    # 9: three years of nights punching dots with an awl
    t = cue(9)
    shot(t, 'cl_night', (1.0, 1.12, (0.5, 0.55), (0.48, 0.58)), [
        C('louis', (47.55, 1.78, 0.0), (47.55, 3.2), ('desk', 'hold'), 'concentrate', legs='sit', props=[('awl', 'r', 20.0, (0.05, 0.0))],
          punch=(cue(9, 'he'), cue(10)))],
        labels=[(cue(9, 'three'), '3 years')], tint=NIGHT)
    # 10: the same kind of tool that took his sight (push in on the awl)
    t = cue(10)
    shot(t, 'cl_night', (1.12, 1.9, (0.5, 0.55), (0.36, 0.53)), [
        C('louis', (47.55, 1.78, 0.0), (47.55, 3.2), ('desk', 'hold'), 'calm', legs='sit', props=[('awl', 'r', 20.0, (0.05, 0.0))])], tint=NIGHT)
    # 11: 1824, fifteen: six dots, shown to the headmaster
    t = cue(11)
    shot(t, 'cl_teacher', (1.0, 1.1, (0.5, 0.5), (0.53, 0.5)), [
        C('louis', (46.55, 6.3, 0.0), (47.5, 7.75), ('hold', 'down'), 'beam', props=[('paper', 'l', 0.0, (0.15, 0.0))]),
        C('pignier', (47.5, 7.75, 0.2), (46.55, 6.3), ('down', 'down'), 'neutral', keys=[(cue(11, 'six'), dict(face='fresh'))])],
        cards=[('cell6.png', cue(11, 'six') - 0.05, cue(12) - 0.05, (0.5, 0.36), 0.46, None)],
        labels=[(cue(11, 'fifteen'), '1824: six dots')])
    # 12: but his own school didn't want it
    t = cue(12)
    shot(t, 'cl_class', (1.06, 1.14, (0.5, 0.42), (0.5, 0.4)), studs + [
        C('teacher', (46.15, 7.2, 0.2), (47.3, 3.0), ('cross', 'cross'), 'grumpy', shake=(t + 0.2, cue(12, 'They') - 0.1))])
    # 12b: made official in 1854, two years after he died: his portrait at dusk
    t = cue(12, 'They')
    shot(t, 'cl_portrait', (1.0, 1.25, (0.5, 0.5), (0.5, 0.47)),
         labels=[(cue(12, 'official'), 'Made official: 1854'), (cue(12, 'two'), 'Louis Braille, 1809-1852')], fx=[('fade_in', t, 0.35)])
    # 13: today: braille everywhere
    t = cue(13)
    shot(t, 'hook_sign', (1.25, 1.3, (0.5, 0.45), (0.5, 0.45)),
         cards=[('today_elevator.png', cue(13, 'elevator') - 0.1, cue(13, 'even'), (0.28, 0.24), 0.38, None),
                ('today_sign.png', cue(13, 'signs') - 0.1, cue(13, 'even'), (0.72, 0.35), 0.42, None),
                ('today_medicine.png', cue(13, 'medicine') - 0.1, cue(13, 'even'), (0.44, 0.535), 0.38, None)],
         fx=[('blur', t, cue(13, 'even'))])
    # 13b: even on the doors of our school
    t = cue(13, 'even')
    shot(t, 'hook_sign', (1.04, 1.12, (0.5, 0.5), (0.55, 0.47)), [
        C('jax', jax_at, sign, ('touch_hi', 'down'), 'focused',
          keys=[(cue(13, 'school') - 0.4, dict(look=(20.2, 10.2))), (cue(13, 'school') - 0.25, dict(look='cam', face='fresh'))])])
    # 14: send this to a friend
    t = cue(14)
    shot(t, 'hall_cta', (1.0, 1.1, (0.5, 0.48), (0.5, 0.46)), [
        C('jax', (20.6, 9.75, 0.0), 'cam', ('wave', 'down'), 'fresh', keys=[(cue(14, 'friend'), dict(arms=('hip', 'hip'), face='smug'))])])
    return T


TL = timeline()
for i, s in enumerate(TL):
    s['t1'] = TL[i + 1]['t0'] if i + 1 < len(TL) else END


# ---------------------------------------------------------------- frame building
def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def state(c, t):
    """A cast member's state at time t: position, look, arms (and an arm change in progress), face."""
    st = dict(at=c['at'], look=c['look'], arms=c['arms'], face=c['face'])
    prev_arms, t_arms = c['arms'], -1.0
    for (tk, ch) in sorted(c['keys'], key=lambda k: k[0]):
        if t >= tk:
            if 'arms' in ch and ch['arms'] != st['arms']:
                prev_arms, t_arms = st['arms'], tk
            st.update(ch)
    walking, phase = False, 0.0
    if c['path']:
        pts = c['path']
        if t <= pts[0][0]:
            xy = pts[0][1]
        elif t >= pts[-1][0]:
            xy = pts[-1][1]
        else:
            for (ta, a), (tb, b) in zip(pts, pts[1:]):
                if ta <= t <= tb:
                    k = (t - ta) / (tb - ta)
                    xy = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
                    walking = True
                    dist = math.hypot(b[0] - a[0], b[1] - a[1]) * k
                    phase = dist / 1.1
                    break
        st['at'] = (xy[0], xy[1], c['at'][2])
        if walking and st['look'] == c['look'] and isinstance(c['look'], tuple):
            st['look'] = (xy[0] + (pts[-1][1][0] - pts[0][1][0]), xy[1] + (pts[-1][1][1] - pts[0][1][1]))
    st['walking'], st['phase'] = walking, phase
    st['prev_arms'], st['t_arms'] = prev_arms, t_arms
    return st


def cast_sprite(c, st, t, cam):
    view, turn = PP.view_for(cam.c['pos'], cam.c['tgt'], st['at'][:2], st['look'])
    turn = round(turn / 0.15) * 0.15   # a few turn steps (each one paints the character's heads once)
    al, ar = st['arms']
    mix = None
    if 0 <= t - st['t_arms'] < 0.3:   # ease the arms into a new pose
        w = ease((t - st['t_arms']) / 0.3)
        al, ar = st['prev_arms']
        mix = {'l': (st['arms'][0], w), 'r': (st['arms'][1], w)}
    if c['punch'] and c['punch'][0] <= t <= c['punch'][1]:
        w = 0.5 + 0.5 * math.sin(2 * math.pi * 2.6 * (t - c['punch'][0]))
        mix = dict(mix or {})
        mix['r'] = ('desk', 0.35 * w)
    tilt = 0.0
    if c['shake'] and c['shake'][0] <= t <= c['shake'][1]:   # a head shake (or, faster and smaller, a strained tremble)
        amp, hz = (c['shake'][2], c['shake'][3]) if len(c['shake']) > 3 else (7.0, 2.2)
        tilt = amp * math.sin(2 * math.pi * hz * (t - c['shake'][0]))
    face = st['face']
    seed = sum(map(ord, c['name'])) % 17 / 17.0
    blink = face in PP.cast.OPEN_EYES and ((t * 0.31 + seed) % 1.0) < 0.045
    props = []
    for pr in c['props']:
        p = prop(pr[0])
        props.append(dict(sprite=p['sprite'], anchor=p['anchor'], at=pr[1], ang=pr[2], off=pr[3], follow=pr[4] if len(pr) > 4 else True))
    faces = sorted({c['face']} | {k[1]['face'] for k in c['keys'] if 'face' in k[1]})
    walk = st['phase'] if st['walking'] else 0.0
    key = (c['name'], view, turn, face, al, ar, str(mix and sorted((k, v[0], round(v[1], 2)) for k, v in mix.items())), c['legs'] if not st['walking'] else 'walk',
           round(walk * 12) / 12, blink, round(tilt, 1), round(0.5 + 0.5 * math.sin(2 * math.pi * t / 3.2), 1), tuple(p[0] for p in c['props']))
    if key in SPRITES:
        return SPRITES[key]
    img, foot, height = PP.sprite(c['name'], view, turn, face, 'walk' if st['walking'] else c['legs'], al, ar, t=t, walk=walk, faces=faces,
                                  blink=blink, tilt=tilt, mix=mix, props=props)
    if len(SPRITES) > 400:
        SPRITES.clear()
    SPRITES[key] = (img, foot, height)
    return SPRITES[key]


SPRITES = {}


def stand(F, Z, cam, img, foot, height, at, tint=None):
    """Composites a character picture onto the background F (oversize pixels), its feet at world point `at`."""
    u, v, z = cam.project(at)
    if z < 0.15:
        return
    h_px = (PP.SPR_H / PP.D) * (height / 3.6) * cam.fpx / z
    k = h_px / img.shape[0]
    w_px = img.shape[1] * k
    x0, y0 = u - foot[0] * w_px, v - foot[1] * h_px
    Hb, Wb = F.shape[:2]
    # the soft contact shadow on the floor (hidden where something nearer covers that spot)
    rx = 0.3 * (height / 1.5) * cam.fpx / z
    if rx > 2:
        ry = rx * 0.26
        sx0, sx1, sy0, sy1 = int(max(0, u - rx * 1.6)), int(min(Wb, u + rx * 1.6)), int(max(0, v - ry * 1.8)), int(min(Hb, v + ry * 1.8))
        if sx1 > sx0 and sy1 > sy0:
            yy, xx = np.mgrid[sy0:sy1, sx0:sx1]
            e = ((xx - u) / rx) ** 2 + ((yy - v) / ry) ** 2
            sh = np.clip(1 - e, 0, 1) ** 1.5 * 0.38
            sh *= (Z[sy0:sy1, sx0:sx1] > z - 0.35)
            F[sy0:sy1, sx0:sx1] *= (1 - sh[..., None])
    # the picture, scaled to its distance and blurred like the set at that depth
    iw, ih = max(1, int(round(w_px))), max(1, int(round(h_px)))
    if iw > 4 * Wb or ih > 4 * Hb:
        return
    pic = cv2.resize(img, (iw, ih), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR).astype(np.float32) / 255
    if tint is not None:
        pic[..., :3] *= np.array(tint, np.float32)
    sig = cam.coc(z) / 2.5
    if sig > 0.6:
        pre = pic[..., :3] * pic[..., 3:4]
        a = cv2.GaussianBlur(pic[..., 3], (0, 0), sig)
        pre = cv2.GaussianBlur(pre, (0, 0), sig)
        pic = np.dstack((pre / np.maximum(a[..., None], 1e-4), a))
    X0, Y0 = int(round(x0)), int(round(y0))
    ax0, ay0, ax1, ay1 = max(0, X0), max(0, Y0), min(Wb, X0 + iw), min(Hb, Y0 + ih)
    if ax1 <= ax0 or ay1 <= ay0:
        return
    p = pic[ay0 - Y0:ay1 - Y0, ax0 - X0:ax1 - X0]
    a = p[..., 3] * (Z[ay0:ay1, ax0:ax1] > z - 0.08)
    F[ay0:ay1, ax0:ax1] = F[ay0:ay1, ax0:ax1] * (1 - a[..., None]) + p[..., :3] * a[..., None]


_CARDS = {}


def card_img(name):
    if name not in _CARDS:
        _CARDS[name] = Image.open(os.path.join(ART, name)).convert('RGBA')
    return _CARDS[name]


def font(size):
    return ImageFont.truetype(FONT, size)


def pop(t, t0):
    """A pop-in: 0 -> 1.08 -> 1 over 0.28 s."""
    x = (t - t0) / 0.28
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return 1.08 * math.sin(x * math.pi * 0.62) / math.sin(math.pi * 0.62) if x < 0.62 else 1.08 - 0.08 * (x - 0.62) / 0.38


def draw_label(im, text, t, t0, y=150):
    k = ease((t - t0) / 0.25)
    if k <= 0:
        return
    d = ImageDraw.Draw(im)
    f = font(46)
    tw = d.textlength(text, font=f)
    x = 40 - (1 - k) * (tw + 120)
    d.rounded_rectangle((x, y, x + tw + 56, y + 84), 22, fill=(20, 18, 24, int(225 * k)))
    d.text((x + 28, y + 14), text, font=f, fill=(255, 236, 160, int(255 * k)))


HIGHLIGHT = {'fifteen', 'blind', 'awl', 'eye', 'five', 'ten', 'paris', 'heavy', 'forever', 'dots', 'complicated', 'three', 'sight', 'six',
             'fingertip', 'eighteen', 'fiftyfour', 'died', 'world', 'school', 'friend'}


def chunks():
    out, i = [], 0
    while i < len(WORDS):
        w = WORDS[i]
        grp = [w]
        if i + 1 < len(WORDS) and WORDS[i + 1]['line'] == w['line'] and len(norm(w['w'])) <= 3 and len(norm(WORDS[i + 1]['w'])) <= 5 \
                and not w['w'].endswith((',', '.', ':')) and WORDS[i + 1]['s'] - w['e'] < 0.2:
            grp.append(WORDS[i + 1])
        out.append(dict(s=grp[0]['s'], e=grp[-1]['e'], text=' '.join(x['w'] for x in grp).replace('...', ''),
                        hi=any(norm(x['w']) in HIGHLIGHT for x in grp)))
        i += len(grp)
    for a, b in zip(out, out[1:]):
        a['e'] = b['s'] if b['s'] - a['e'] < 0.6 else a['e'] + 0.25
    out[-1]['e'] += 0.4
    return out


CHUNKS = chunks()
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)   # a soft vignette
VIGNETTE = (1 - 0.22 * (((_xx / W - 0.5) ** 2 + (_yy / H - 0.5) ** 2) * 2.2).clip(0, 1))[..., None]
del _yy, _xx


def draw_caption(im, t):
    c = next((c for c in CHUNKS if c['s'] <= t < c['e']), None)
    if c is None:
        return
    d = ImageDraw.Draw(im)
    f = font(78)
    text = c['text']
    tw = d.textlength(text, font=f)
    x, y = (W - tw) / 2, int(H * 0.70)
    d.text((x + 4, y + 6), text, font=f, fill=(0, 0, 0, 150))
    d.text((x, y), text, font=f, fill=(255, 222, 70, 255) if c['hi'] else (255, 255, 255, 255), stroke_width=7, stroke_fill=(20, 16, 18, 255))


def compose(t, renders):
    s = next(s for s in TL if s['t0'] <= t < s['t1']) if t < END else TL[-1]
    img, Z = background(s['bg'], renders)
    F = img.copy()
    for fx in s['fx']:
        if fx[0] == 'xfade' and s['bg2']:
            k = ease((t - fx[1]) / max(fx[2] - fx[1], 0.01))
            if k > 0:
                F = F * (1 - k) + background(s['bg2'], renders)[0] * k
    Hb, Wb = F.shape[:2]
    cam = Cam(SHOTS[s['bg']]['cam'], Wb, Hb)
    # the cast, farthest first
    people = []
    for c in s['cast']:
        st = state(c, t)
        people.append((cam.project(st['at'])[2], c, st))
    for _, c, st in sorted(people, key=lambda p: -p[0]):
        spr, foot, height = cast_sprite(c, st, t, cam)
        stand(F, Z, cam, spr, foot, height, st['at'], s['tint'])
    for fx in s['fx']:
        if fx[0] == 'finger':
            draw_finger(F, cam, fx[1], t)
    # the camera's slow push: zoom z (1 = the whole oversize frame) about a centre that drifts
    k = ease((t - s['t0']) / max(s['t1'] - s['t0'], 0.01))
    mv = s['move']
    z = mv[0] + (mv[1] - mv[0]) * k
    cx, cy = mv[2][0] + (mv[3][0] - mv[2][0]) * k, mv[2][1] + (mv[3][1] - mv[2][1]) * k
    cw, ch = Wb / z, Hb / z
    x0 = min(max(cx * Wb - cw / 2, 0), Wb - cw)
    y0 = min(max(cy * Hb - ch / 2, 0), Hb - ch)
    M = np.array([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]], np.float32)
    out = cv2.warpAffine(F, M, (W, H), flags=cv2.INTER_AREA if cw > W else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    for fx in s['fx']:
        if fx[0] == 'blur' and fx[1] <= t < fx[2]:
            out = cv2.GaussianBlur(out, (0, 0), 14) * 0.6
        elif fx[0] == 'dim':
            out *= 1 - (1 - fx[3]) * ease((t - fx[1]) / (fx[2] - fx[1]))
        elif fx[0] == 'fade_in' and t < fx[1] + fx[2]:
            out *= ease((t - fx[1]) / fx[2])
    out *= VIGNETTE
    for fx in s['fx']:
        if fx[0] == 'flash' and fx[1] <= t < fx[1] + 0.4:
            out = out + (1 - out) * (1 - (t - fx[1]) / 0.4)
        elif fx[0] == 'black' and fx[1] <= t < fx[2]:
            out *= 0.0
    # a soft dissolve into each new shot (except out of black)
    if s is not TL[0] and t - s['t0'] < 0.18:
        prev = TL[TL.index(s) - 1]
        if not any(f[0] == 'black' for f in prev['fx']):
            k2 = (t - s['t0']) / 0.18
            out = out * k2 + compose_prev(prev, s['t0'] - 1e-3, renders) * (1 - k2)
    im = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)).convert('RGBA')
    for (cname, ta, tb, pos, wfrac, cap) in s['cards']:
        if ta <= t < tb + 0.2:
            sc = pop(t, ta) * (1 - ease((t - tb) / 0.2) if t > tb else 1)
            if sc > 0.01:
                cimg = card_img(cname)
                cw2 = int(W * wfrac * sc)
                ch2 = int(cimg.height * cw2 / cimg.width)
                if cw2 > 4 and ch2 > 4:
                    ci = cimg.resize((cw2, ch2), Image.LANCZOS)
                    if cap:   # a portrait inset: a round frame and a name tag
                        m = Image.new('L', ci.size, 0)
                        ImageDraw.Draw(m).ellipse((0, 0, ci.width, ci.height), fill=255)
                        ci.putalpha(m)
                        ring = Image.new('RGBA', (ci.width + 16, ci.height + 16), (0, 0, 0, 0))
                        ImageDraw.Draw(ring).ellipse((0, 0, ring.width - 1, ring.height - 1), fill=(240, 228, 200, 255))
                        im.alpha_composite(ring, (int(pos[0] * W - ring.width / 2), int(pos[1] * H - ring.height / 2)))
                    im.alpha_composite(ci, (int(pos[0] * W - cw2 / 2), int(pos[1] * H - ch2 / 2)))
                    if cap and sc > 0.6:   # its name tag
                        d = ImageDraw.Draw(im)
                        f = font(int(40 * sc))
                        tw = d.textlength(cap, font=f)
                        tx, ty = pos[0] * W - tw / 2, pos[1] * H + ch2 / 2 + 14 * sc
                        d.rounded_rectangle((tx - 22 * sc, ty - 8 * sc, tx + tw + 22 * sc, ty + 58 * sc), 18 * sc, fill=(20, 18, 24, 225))
                        d.text((tx, ty), cap, font=f, fill=(255, 236, 160, 255))
    for i, (tl_, text) in enumerate(s['labels']):
        draw_label(im, text, t, tl_, 150 + 104 * i)
    draw_caption(im, t)
    return np.asarray(im.convert('RGB')).astype(np.float32) / 255


def compose_prev(s, t, renders):
    """The previous shot's last frame (without captions), for the dissolve."""
    img, Z = background(s['bg'], renders)
    F = img.copy()
    Hb, Wb = F.shape[:2]
    cam = Cam(SHOTS[s['bg']]['cam'], Wb, Hb)
    for c in sorted(s['cast'], key=lambda c: -cam.project(state(c, t)['at'])[2]):
        st = state(c, t)
        spr, foot, height = cast_sprite(c, st, t, cam)
        stand(F, Z, cam, spr, foot, height, st['at'], s['tint'])
    for fx in s['fx']:
        if fx[0] == 'finger':
            draw_finger(F, cam, fx[1], t)
    mv = s['move']
    z, (cx, cy) = mv[1], mv[3]
    cw, ch = Wb / z, Hb / z
    x0 = min(max(cx * Wb - cw / 2, 0), Wb - cw)
    y0 = min(max(cy * Hb - ch / 2, 0), Hb - ch)
    M = np.array([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]], np.float32)
    return cv2.warpAffine(F, M, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)


def render_frames(job):
    frames, renders, outdir = job
    for i in frames:
        fr = compose(i / FPS, renders)
        cv2.imwrite(os.path.join(outdir, f'{i:05d}.jpg'), (fr[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
    return len(frames)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--renders', required=True)
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--stills', default=None)
    ap.add_argument('--spots', default=None, help='write every cast spot to this JSON and stop')
    a = ap.parse_args()
    if WJ.get('estimated'):
        print('NOTE: no words.json yet: using estimated timings (preview only)')
    if a.spots:
        spots = []
        for s in TL:
            for c in s['cast']:
                pts = [c['at']] + [(p[1][0], p[1][1], c['at'][2]) for p in (c['path'] or [])]
                path = c['path'] or []
                for (_, a2), (_, b2) in zip(path, path[1:]):   # and every quarter metre of a walk
                    n = max(1, int(math.hypot(b2[0] - a2[0], b2[1] - a2[1]) / 0.25))
                    pts += [(a2[0] + (b2[0] - a2[0]) * i / n, a2[1] + (b2[1] - a2[1]) * i / n, c['at'][2]) for i in range(1, n)]
                for p in pts:
                    spots.append(dict(shot=s['bg'], blend=SHOTS[s['bg']]['blend'], name=c['name'], legs=c['legs'], at=list(p)))
        json.dump(spots, open(a.spots, 'w'), indent=1)
        print(len(spots), 'spots ->', a.spots)
        sys.exit(0)
    if a.stills:
        os.makedirs(a.out, exist_ok=True)
        for ts in a.stills.split(','):
            t = float(ts)
            fr = compose(t, a.renders)
            cv2.imwrite(os.path.join(a.out, f'still_{t:06.2f}.jpg'), (fr[..., ::-1] * 255 + 0.5).astype(np.uint8))
            print('still', t)
        sys.exit(0)
    n = int(math.ceil(END * FPS))
    tmp = tempfile.mkdtemp(prefix='braille_frames_')
    jobs = [(list(range(k, n, a.workers)), a.renders, tmp) for k in range(a.workers)]
    with Pool(a.workers) as pool:
        print('frames', sum(pool.map(render_frames, jobs)), 'of', n)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', os.path.join(tmp, '%05d.jpg'), '-c:v', 'libx264', '-crf', '17',
                    '-preset', 'medium', '-pix_fmt', 'yuv420p', a.out], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    print('video ->', a.out, f'{END:.2f}s')
