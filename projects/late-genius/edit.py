"""Late to class, he solved the unsolvable: the Jaxvu true-story short, rendered frame by frame (1080x1920, 30 fps).

Every frame is composited from the painted sets and props (art.py) and the painted cast (lib/cast.py with
lib/paintman.py): George Dantzig in a 1939 sweater vest, his professor, and Jax for the call to action. Shots,
actions and captions are tied to the narration's word timings (words.json from voice.py, via cues.py). The 1939 story
gets a light old-film finish (a touch of sepia, vignette, grain); Jax's classroom today is in full colour.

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
from art import BOARD as BOARD_RECT, DESK_Y, DOOR, LECTURE_FLOOR, PILLOW, ROOM_CLOCK, ROOM_DOOR, font  # noqa: E402
from livepic import FPS, OUT_H, OUT_W, TextSprite, back, camera, ease, ease_in, ease_out, glow, keys, ramp, sparkle, to_u8  # noqa: E402
from cues import CUTS, END, START, T, WORDS, norm  # noqa: E402

P = lambda *a: os.path.join(HERE, *a)  # noqa: E731
NUNITO = os.path.join(ROOT, 'assets', 'fonts', 'Nunito-Black.ttf')
HAND_F, MATH_F, SERIF_B = font('PatrickHand.ttf'), font('segoepr.ttf'), font('georgiab.ttf')
INK = cast.INK
D, D_BIG = 380, 560
NTH = np.array(cast.Character.NECK_TO_HEAD)
GEORGE = dict(hat="hair", hat_col="#2b2018", outfit="vest", top_col="#34508a", tie="#c9a24e")
PROF = dict(hat=None, specs=True, mustache="brush", outfit="suit", top_col="#3a3a42", tie="#7a1f2b")
JAX = dict(hat="hair", top_col="#3f6b45")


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


LECTURE = load16('lecture_bg.png')
NIGHT, DAY = load16('room_night_bg.png'), load16('room_day_bg.png')
ROOM_DESK, ROOM_BED = load16('room_desk.png', True), load16('room_bed.png', True)
CLASS, CLASS_FG = load16('classroom_bg.png'), load16('classroom_fg.png', True)
PROP = {n: load16(n + '.png', True) for n in ('door_lecture', 'door_room', 'student_desk', 'prof_desk', 'sheet', 'paper_ball', 'notebook',
                                             'pencil', 'binder', 'mortarboard', 'unsolved')}
SH, SW = LECTURE.shape[:2]


def prop(F, name, pos, scale=1.0, ang=0.0, anchor=None, opacity=1.0, tint=None, sx=1.0, sy=1.0):
    """Places a prop (saved at 2x) with its anchor (in the prop's 2x pixels, default its centre) at pos."""
    spr = PROP[name]
    a = (spr.shape[1] / 2, spr.shape[0] / 2) if anchor is None else anchor
    cast.put(F, spr, cast.affine(a, pos, ang, 0.5 * scale * sx, 0.5 * scale * sy), opacity=opacity, tint=tint)


# =============== chalk (as in projects/all-nighter/edit.py) ===============
_rng = np.random.default_rng(12)
CHALK_WHITE, CHALK_YELLOW, CHALK_GREEN = (0.95, 0.96, 0.92), (1.0, 0.9, 0.5), (0.62, 0.92, 0.66)


def _chalky(mask, color):
    a = mask.astype(np.float32) / 255
    grain = _rng.random(a.shape).astype(np.float32)
    a *= np.clip(0.55 + 0.65 * cv2.GaussianBlur(grain, (0, 0), 0.8) * 1.6 - 0.3, 0, 1) * 0.92
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    return np.dstack((a[..., None] * np.asarray(color, np.float32), a)).astype(np.float32)


def chalk_text(text, size, color=CHALK_WHITE, fnt=HAND_F):
    f = ImageFont.truetype(fnt, size)
    box = f.getbbox(text)
    w, h = int(box[2] - box[0]) + 16, int(box[3] - box[1]) + 16
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).text((8 - box[0], 8 - box[1]), text, font=f, fill=255)
    return _chalky(np.asarray(im), color)


def chalk_lines(polys, w, h, width, color=CHALK_WHITE):
    m = np.zeros((h, w), np.uint8)
    for p in polys:
        cv2.polylines(m, [np.round(np.asarray(p) * 8).astype(np.int32).reshape(-1, 1, 2)], False, 255, int(width), cv2.LINE_AA, 3)
    return _chalky(m, color)


def chalk_at(F, spr, cx, cy, u=1.0, opacity=1.0):
    """Draws a chalk sprite centred at (cx, cy), written on from left to right as u goes 0 -> 1."""
    if u <= 0:
        return
    h, w = spr.shape[:2]
    s = spr
    if u < 1:
        s = spr * np.clip((u * (w + 30) - np.arange(w)) / 30, 0, 1)[None, :, None]
    cast.put(F, s, cast.affine((w / 2, h / 2), (cx, cy)), opacity=opacity)


BX0, BY0, BX1, BY1 = BOARD_RECT
CH = {'p1': chalk_text("PROBLEM 1", 52), 'f1': chalk_text("Student's t:  power free of σ ?", 44, fnt=MATH_F),
      'p2': chalk_text("PROBLEM 2", 52), 'f2': chalk_text("max ∫ φ g dx   with   ∫ φ f dx = α", 44, fnt=MATH_F),
      'tick': chalk_lines([np.array([(10, 70), (44, 104), (120, 14)], float)], 132, 118, 12, CHALK_GREEN)}
PROBLEMS = [('p1', (BX0 + 230, BY0 + 110)), ('f1', ((BX0 + BX1) / 2, BY0 + 200)), ('p2', (BX0 + 230, BY0 + 370)),
            ('f2', ((BX0 + BX1) / 2, BY0 + 460))]
LECTURE_CHALK = LECTURE.copy()
for _k, _p in PROBLEMS:
    chalk_at(LECTURE_CHALK, CH[_k], *_p)
LECTURE_SOFT = cv2.GaussianBlur(LECTURE_CHALK, (0, 0), 12) * 0.9


# =============== cast ===============
def build_cast():
    path = P('art', 'cast.pkl')
    if os.path.exists(path):
        with open(path, 'rb') as f:
            return pickle.load(f)
    c = {
        'george': cast.Character(D, GEORGE, ['focused', 'panic', 'shock', 'pout', 'tired', 'derp', 'fresh', 'sleep'], turn=0.5),
        'george_big': cast.Character(D_BIG, GEORGE, ['smug', 'fresh'], turn=0.3),
        'prof': cast.Character(D, PROF, ['neutral', 'focused', 'shock', 'fresh'], turn=-0.5),
        'jax': cast.Character(D, JAX, ['sly', 'wink'], turn=0.55),
    }
    with open(path, 'wb') as f:
        pickle.dump(c, f)
    return c


CAST = build_cast()


def breath(t, phase=0.0, rate=3.3):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / rate + phase)


def blinking(t, times):
    return any(0 <= t - b < 0.11 for b in times)


def floor_base(x, floor, d):
    return np.array((float(x), floor - 1.55 * d))


def base_from_head(head, d):
    return np.asarray(head, float) - NTH * d + (0, d)


def head_at(ch, base, lean=0.0):
    neck = ch.place(base, lean)
    c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
    v = NTH * ch.D
    return neck + (c * v[0] - s * v[1], s * v[0] + c * v[1])


def standing_legs(base, d, floor, spread=0.1):
    b = np.asarray(base, float)
    ank = floor - 0.07 * d
    return {'l': (b + (-spread * d, 0), b + (-0.13 * d, 0.78 * d), (b[0] - 0.13 * d, ank)),
            'r': (b + (spread * d, 0), b + (0.13 * d, 0.78 * d), (b[0] + 0.13 * d, ank))}


def walking_legs(base, d, floor, phase, stride=0.3):
    b = np.asarray(base, float)
    legs = {}
    for side, off in (('l', 0.0), ('r', math.pi)):
        s = math.sin(phase + off)
        lift = max(0.0, math.cos(phase + off)) * 0.12 * d
        ankle = (b[0] + stride * d * s, floor - 0.07 * d - lift)
        knee = (b[0] + 0.5 * stride * d * s + 0.07 * d, b[1] + 0.74 * d - 0.6 * lift)
        legs[side] = (b + ((-0.05 if side == 'l' else 0.05) * d, 0), knee, ankle)
    return legs


def hanging_arms(ch, base, lean=0.0, sway=0.0, kind="fist"):
    neck = ch.place(base, lean)
    d = ch.D
    return {'l': dict(to=neck + (-0.4 * d + sway, 0.95 * d), bend=(-1, 0.2), hand=kind),
            'r': dict(to=neck + (0.4 * d + sway, 0.95 * d), bend=(1, 0.2), hand=kind, side=-1)}


def spark(F, pts, t, **kw):
    sparkle(F, [(int(round(x)), int(round(y))) for x, y in pts], t, **kw)


def to_out(p, view):
    cx, cy, z = view
    s = z * OUT_W / SW
    hw, hh = OUT_W / 2 / s, OUT_H / 2 / s
    cx = min(max(cx, hw), SW - hw)
    cy = min(max(cy, hh), SH - hh)
    return np.array(((p[0] - cx) * s + OUT_W / 2, (p[1] - cy) * s + OUT_H / 2))


def view(t, t0, ks, punch=0.04):
    cx, cy, z = keys(t, ks)
    z *= 1 + punch * (1 - ease_out(ramp(t, t0, t0 + 0.35)))
    return cx, cy, z


def burst(F, c, t, t0, r0=60, r1=150, n=8, width=7, color=INK, ang0=0.2, dur=0.22):
    u = ramp(t, t0, t0 + dur)
    if u <= 0 or u >= 1:
        return
    ink = cast.Ink()
    for k in range(n):
        a = ang0 + 2 * math.pi * k / n
        ra, rb = r0 + (r1 - r0) * u, r0 + (r1 - r0) * min(1.0, u + 0.35)
        ink.line([(c[0] + ra * math.cos(a), c[1] + ra * math.sin(a)), (c[0] + rb * math.cos(a), c[1] + rb * math.sin(a))], width * (1 - 0.6 * u))
    ink.draw(F, color=color)


def clock_hands(O, c, r, hours):
    ink = cast.Ink()
    for frac, ln, w in ((hours / 12.0, 0.5, 0.075), ((hours % 1.0), 0.76, 0.045)):
        a = math.radians(frac * 360)
        ink.line([c, (c[0] + ln * r * math.sin(a), c[1] - ln * r * math.cos(a))], w * r)
    ink.poly(np.array([(c[0] + 0.07 * r * math.cos(a), c[1] + 0.07 * r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20)]))
    ink.draw(O)


def door(F, name, rect, open_=0.0, shake=0.0, tint=None):
    """A door prop over its doorway: `open_` 0..1 swings it open on its left hinge (squashed toward the hinge),
    `shake` rattles it in its frame."""
    x0, y0, x1, y1 = rect
    w = x1 - x0
    sx = 1.0 - 0.82 * open_
    dx = shake * 5 * math.sin(77 * shake + 1)
    prop(F, name, (x0 + dx, y0), w / (PROP[name].shape[1] / 2), shake * 0.6 * math.sin(53 * shake), anchor=(0, 0), sx=sx, tint=tint)
    if open_ > 0:   # the edge of the door shows as a dark band when it swings toward us
        ink = cast.Ink()
        ex = x0 + w * sx
        ink.poly(np.array([(ex, y0), (ex + 18 * open_, y0 - 6), (ex + 18 * open_, y1 + 6), (ex, y1)], float))
        ink.draw(F, color=(0.3, 0.19, 0.11))


# =============== on-screen graphics (drawn after the grade) ===============
YELLOW, WHITE, CREAM = (255, 214, 72), (255, 255, 255), (246, 236, 210)


def pill(text, bg, fg=WHITE, size=58):
    return TextSprite.pill(text, NUNITO, size, bg=bg, fg=fg)


def put_rgba(O, rgba, pos, scale=1.0, ang=0.0, opacity=1.0):
    h, w = rgba.shape[:2]
    cast.put(O, rgba, cast.affine((w / 2, h / 2), pos, ang, scale), opacity=opacity)


def bubble(text, w=330, h=150, size=58):
    """A white speech bubble with a tail, as premultiplied RGBA."""
    img = Image.new('RGBA', (w + 20, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, w + 10, h + 10), radius=50, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=6)
    d.polygon([(70, h + 6), (40, h + 56), (120, h + 6)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.line([(74, h + 9), (116, h + 9)], fill=(255, 255, 255, 255), width=8)
    d.text((w / 2 + 10, h / 2 + 10), text, font=ImageFont.truetype(HAND_F, size), fill=(30, 22, 17, 255), anchor="mm")
    a = np.asarray(img).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


UI = {
    'year': TextSprite("Berkeley, 1939", SERIF_B, 88, fill=CREAM, stroke=(40, 30, 24), stroke_w=6),
    'george': pill("GEORGE DANTZIG", (52, 80, 138)), 'cal': pill("UC BERKELEY, 1939", (201, 162, 78), fg=(30, 26, 23), size=44),
    'homework': TextSprite("HOMEWORK?", HAND_F, 92, fill=YELLOW, stroke_w=8), 'days': pill("A FEW DAYS LATER", (60, 60, 70), size=50),
    'bang': TextSprite("BANG! BANG!", NUNITO, 96, fill=(255, 98, 80), stroke_w=9), 'sorry': bubble("sorry!"),
    'qq': TextSprite("?", NUNITO, 120, fill=YELLOW, stroke_w=9), 'tag': pill("TAG A FRIEND", (229, 57, 53), size=64),
    'cite': TextSprite("Source: G. Dantzig in More Mathematical People (1990)", NUNITO, 28, fill=(235, 235, 235), stroke_w=4, shadow=0.4),
    'zzz': [TextSprite(z, NUNITO, s, fill=(225, 235, 255), stroke_w=6) for z, s in (("z", 56), ("z", 72), ("Z", 92))],
}


def zzz(O, x, y, t, k=1.0):
    for j, spr in enumerate(UI['zzz']):
        u = ((t * 0.7 + j / 3) % 1.0)
        spr.draw(O, x + 40 * j + 18 * math.sin(u * 6), y - 160 * u - 40 * j, scale=0.6 + 0.4 * u, opacity=k * min(1, 4 * u) * (1 - u))


# =============== shots ===============
GX, PX = 430.0, 1000.0   # where George and the professor stand in the lecture room


def george_pose(t, base, face, arms=None, lean=0.0, legs=None, floor=LECTURE_FLOOR, **kw):
    ch = CAST['george']
    pose = {'base': base, 'lean': lean, 'breath': breath(t), 'face': face, 'legs': legs if legs is not None else standing_legs(base, D, floor),
            'arms': arms if arms is not None else hanging_arms(ch, base, lean)}
    pose.update(kw)
    return ch, pose


def shot_late(t):
    t0, tl = START['late'], T['late0'] - 0.12
    F = LECTURE_CHALK.copy()
    # The professor at the board turns to the door when it bangs open
    pr = CAST['prof']
    bp = floor_base(PX, LECTURE_FLOOR, D)
    npf = pr.place(bp)
    startled = t >= tl + 0.05
    pr.draw(F, {'base': bp, 'breath': breath(t, 1), 'face': 'shock' if startled and t < tl + 1.2 else 'focused', 'toe': -1,
                'blink': blinking(t, [1.0, 6.2]), 'pop': 0.07 * (1 - ease_out(ramp(t, tl, tl + 0.3))) * startled,
                'legs': standing_legs(bp, D, LECTURE_FLOOR),
                'arms': {'l': dict(to=npf + (-0.5 * D, 0.3 * D), bend=(-1, 0.6), hand="hold", ang=math.radians(-60), side=1),
                         'r': dict(to=npf + (0.4 * D, 0.95 * D), bend=(1, 0.2), hand="fist", side=-1)}})
    open_ = ease_out(ramp(t, tl, tl + 0.16)) * (1 - 0.15 * math.sin(math.pi * ramp(t, tl + 0.16, tl + 0.5)))
    door(F, 'door_lecture', DOOR, open_)
    # George bursts in and hurries to the middle of the room, out of breath
    if t >= tl + 0.02:
        u = ramp(t, tl + 0.02, tl + 0.95)
        x = 200 + (GX - 200) * ease_out(u)
        moving = u < 0.97
        ph = (x - 200) / 40.0
        bdy = -abs(math.sin(ph)) * 0.04 * D if moving else 0.0
        base = floor_base(x, LECTURE_FLOOR, D) + (0, bdy)
        neck = CAST['george'].place(base, 8 if moving else 0)
        sw = math.sin(ph)
        arms = {'l': dict(to=neck + (-0.3 * D - 0.25 * D * sw, 0.7 * D), bend=(-1, 0.4), hand="fist"),
                'r': dict(to=neck + (0.3 * D + 0.25 * D * sw, 0.7 * D), bend=(1, 0.4), hand="fist", side=-1)} if moving else None
        face = 'panic' if t < T['accidentally'] else 'focused'
        ch, pose = george_pose(t, base, face, arms=arms, lean=8 if moving else 0,
                               legs=walking_legs(base, D, LECTURE_FLOOR, ph, stride=0.4) if moving else None,
                               breath=breath(t, 0, 0.6) if t < T['accidentally'] + 0.6 else breath(t), blink=blinking(t, [6.0]),
                               tilt=-8 * ramp(t, T['two0'] - 0.3, T['two0']) + 3 * math.sin(2 * math.pi * 0.5 * t))
        ch.draw(F, pose)
    # The two problems glow on "two math problems"
    g = math.sin(math.pi * ramp(t, T['two0'] - 0.1, T['nobody0'] + 1.2))
    if g > 0:
        for _k, (x, y) in PROBLEMS[1::2]:
            glow(F, x, y, 160, (1.0, 0.95, 0.7), 0.35 * g)
    v = view(t, t0, [(0.0, (360.0, 1280.0, 1.3)), (tl + 0.3, (420.0, 1250.0, 1.22)), (T['accidentally'], (620.0, 1150.0, 1.12)),
                     (T['nobody0'], (700.0, 1050.0, 1.2)), (START['name'], (720.0, 1000.0, 1.26))], punch=0.0)

    def ui(O):
        k = ramp(t, 0.05, 0.35) * (1 - ramp(t, 2.0, 2.3))
        if k > 0:
            UI['year'].draw(O, 540, 1640, scale=0.92 + 0.08 * ease_out(ramp(t, 0.05, 0.4)), opacity=k)
        if T['nobody0'] <= t:
            hp_ = to_out(head_at(CAST['george'], floor_base(GX, LECTURE_FLOOR, D)) + (0, -0.95 * D), v)
            UI['qq'].draw(O, hp_[0] + 40, hp_[1], scale=back(ramp(t, T['nobody0'], T['nobody0'] + 0.25)), rot=8)
    return camera(F, *v), [ui]


SEAT_HEAD = np.array((560.0, 1060.0))
DESK_AT = np.array((560.0, 1440.0))


def seated_george(t, F, face, write=True, blink_at=(), ch=None, **kw):
    """George at a school desk in the lecture room, writing."""
    ch = ch or CAST['george']
    base = base_from_head(SEAT_HEAD, ch.D)
    neck = ch.place(base)
    wx = 650 + (18 * math.sin(2 * math.pi * 2.3 * t) if write else 0)
    arms = {'l': dict(to=neck + (-0.22 * D, 0.78 * D), bend=(-0.45, 1), hand="flat", ang=math.radians(-160), side=1),
            'r': dict(to=(wx, 1438 + (4 * math.sin(2 * math.pi * 4.6 * t) if write else 0)), bend=(1, 0.6), hand="hold", side=-1)}
    pose = {'base': base, 'breath': breath(t), 'face': face, 'blink': blinking(t, blink_at), 'arms': arms,
            'tilt': (3 * math.sin(2 * math.pi * 1.2 * t) if write else 0) + kw.pop('tilt', 0.0),
            'props': [dict(sprite=PROP['pencil'], anchor=(34, 300), at='r', off=(0.1, 0.0), ang=-25, scale=0.5)]}
    pose.update(kw)
    ch.draw(F, pose, phase='back')
    prop(F, 'student_desk', DESK_AT, 1.0, anchor=(560, 120))
    prop(F, 'notebook', (600, 1474), 0.8, -4, sy=0.45)
    ch.draw(F, dict(pose, desk_y=DESK_AT[1] + 4), phase='front')


def shot_name(t):
    t0 = START['name']
    F = LECTURE_CHALK.copy()
    seated_george(t, F, 'focused', blink_at=[t0 + 1.4])
    v = view(t, t0, [(t0, (600.0, 1180.0, 1.36)), (START['board'], (610.0, 1150.0, 1.44))])

    def ui(O):
        if t >= T['george1'] - 0.05:
            UI['george'].draw(O, 540, 230, scale=back(ramp(t, T['george1'] - 0.05, T['george1'] + 0.2)))
        if t >= T['berkeley'] - 0.1:
            UI['cal'].draw(O, 540, 330, scale=back(ramp(t, T['berkeley'] - 0.1, T['berkeley'] + 0.15)))
    return camera(F, *v), [ui]


def shot_board(t):
    t0 = START['board']
    F = LECTURE.copy()
    for k, (name, p) in enumerate(PROBLEMS):   # the problems, as if he is reading them off the board
        chalk_at(F, CH[name], *p)
    pulse = math.sin(math.pi * ramp(t, T['saw'] - 0.05, T['board'] + 0.6))
    if pulse > 0:
        for _k, (x, y) in PROBLEMS[1::2]:
            glow(F, x, y, 170, (1.0, 0.95, 0.7), 0.3 * pulse)
    # George's head peeks in at the bottom corner, looking up and nodding as he copies
    hd = CAST['george'].heads['focused' if t < T['homework2'] else 'fresh']
    nod = 6 * math.sin(2 * math.pi * 1.4 * t)
    rise = ease_out(ramp(t, t0 + 0.1, t0 + 0.5))
    cast.put(F, hd, cast.affine(CAST['george'].head_anchor, (1080, 1500 + 420 * (1 - rise)), -14 + nod, 1.0))
    v = view(t, t0, [(t0, (770.0, 1000.0, 1.52)), (START['days'], (770.0, 990.0, 1.6))])

    def ui(O):
        if t >= T['homework2'] - 0.1:
            k = back(ramp(t, T['homework2'] - 0.1, T['homework2'] + 0.2))
            UI['homework'].draw(O, 560, 1540, scale=k, rot=-6)
    return camera(F, *v), [ui]


BALLS = [T['harder'] - 0.6 + 0.62 * k for k in range(5)]


def shot_days(t):
    t0 = START['days']
    F = NIGHT.copy()
    spin = ramp(t, T['few'] - 0.25, START['sorry'])
    clock_hands(F, ROOM_CLOCK[:2], ROOM_CLOCK[2], 11.5 + 30 * ease_in(spin) * 2.4)
    door(F, 'door_room', ROOM_DOOR, 0.0, tint=(0.42, 0.46, 0.66))
    ch = CAST['george']
    head = np.array((370.0, 1060.0))
    base = base_from_head(head, D)
    neck = ch.place(base)
    scratch = 0.5 + 0.5 * math.sin(2 * math.pi * 3.2 * t)
    face = 'tired' if t < T['harder'] else ('panic' if spin < 0.2 else 'derp')
    arms = {'l': dict(to=head + (-0.32 * D, (-0.36 + 0.05 * scratch) * D), bend=(-1, 0.3), hand="open", ang=math.radians(-70), side=1, front=True),
            'r': dict(to=(470 + 16 * math.sin(2 * math.pi * 2.3 * t), 1436), bend=(1, 0.6), hand="hold", side=-1)}
    pose = {'base': base, 'breath': breath(t), 'face': face, 'arms': arms, 'tilt': 4 * math.sin(2 * math.pi * 0.7 * t),
            'props': [dict(sprite=PROP['pencil'], anchor=(34, 300), at='r', off=(0.1, 0.0), ang=-25, scale=0.5)]}
    ch.draw(F, pose, phase='back')
    over(F, ROOM_DESK)
    ch.draw(F, dict(pose, desk_y=DESK_Y + 4), phase='front')
    for k, tb in enumerate(BALLS):   # crumpled attempts flying over his shoulder
        if 0 <= t - tb < 0.9:
            u = (t - tb) / 0.9
            sgn = -1 if k % 2 else 1
            p = (370 + sgn * 520 * u, 1300 - 700 * u + 900 * u * u)
            prop(F, 'paper_ball', p, 0.9, 360 * u * sgn)
    v = view(t, t0, [(t0, (560.0, 1180.0, 1.2)), (START['sorry'], (560.0, 1160.0, 1.26))])

    def ui(O):
        if t >= T['few'] - 0.1:
            UI['days'].draw(O, 540, 230, scale=back(ramp(t, T['few'] - 0.1, T['few'] + 0.15)))
    return camera(F, *v), [ui]


def shot_sorry(t):
    t0 = START['sorry']
    F = LECTURE_CHALK.copy()
    pr = CAST['prof']
    bp = floor_base(PX - 60, LECTURE_FLOOR, D)
    npf = pr.place(bp)
    pr.draw(F, {'base': bp, 'breath': breath(t, 1), 'face': 'neutral', 'toe': -1, 'blink': blinking(t, [t0 + 0.8]),
                'legs': standing_legs(bp, D, LECTURE_FLOOR), 'arms': hanging_arms(pr, bp)})
    ch = CAST['george']
    base = floor_base(GX - 40, LECTURE_FLOOR, D)
    neck = ch.place(base, 6)
    reach = ease_out(ramp(t, t0 + 0.1, t0 + 0.5))
    hand = neck + (0.4 * D, 0.95 * D) + (np.array((0.35 * D, -0.5 * D)) * reach)
    ch2, pose = george_pose(t, base, 'pout', lean=6, nod=0.04 * reach, tilt=-6 * reach, blink=blinking(t, [t0 + 1.2]),
                            arms={'l': dict(to=neck + (-0.2 * D, 0.75 * D), bend=(-1, -0.3), hand="fist", ang=math.radians(80), side=1),
                                  'r': dict(to=hand, bend=(1, 0.5), hand="hold", ang=0.0, side=-1, front=True)},
                            props=[dict(sprite=PROP['sheet'], at='r', off=(0.16, 0.0), scale=0.5 * 0.8, ang=-8)])
    ch2.draw(F, pose)
    v = view(t, t0, [(t0, (700.0, 1300.0, 1.18)), (START['pile'], (700.0, 1280.0, 1.24))])

    def ui(O):
        if t >= T['sorry'] - 0.1:
            p = to_out(head_at(ch, base, 6) + (0.55 * D, -0.6 * D), v)
            put_rgba(O, UI['sorry'], p, back(ramp(t, T['sorry'] - 0.1, T['sorry'] + 0.15)), -4)
    return camera(F, *v), [ui]


PILE_AT = np.array((640.0, 2200.0))
PILE_SC = 1.25
SLIDES = [(T['pile'] + 0.1 + 0.18 * k, k) for k in range(4)]


def shot_pile(t):
    t0 = START['pile']
    F = LECTURE_CHALK.copy()
    # The professor stands behind his desk, beside the towering heap, and points at its top
    pr = CAST['prof']
    bp = floor_base(1010, LECTURE_FLOOR, D)
    npf = pr.place(bp)
    point = ease_out(ramp(t, T['throw'] - 0.2, T['throw'] + 0.15))
    pr.draw(F, {'base': bp, 'breath': breath(t, 1), 'face': 'focused' if t < T['giant'] else 'neutral', 'toe': -1, 'blink': blinking(t, [t0 + 1.6]),
                'legs': standing_legs(bp, D, LECTURE_FLOOR),
                'arms': {'l': dict(to=npf + ((-0.4 - 0.35 * point) * D, (0.95 - 1.15 * point) * D), bend=(-1, 0.3), hand="point" if point > 0.3 else "fist",
                                   side=1),
                         'r': dict(to=npf + (0.4 * D, 0.95 * D), bend=(1, 0.2), hand="fist", side=-1)}})
    prop(F, 'prof_desk', PILE_AT, PILE_SC, anchor=(640, 1800))
    top = PILE_AT + (np.array((320, 40)) - (320, 900)) * PILE_SC
    # George tosses his homework onto the top of the heap; a few sheets slide off when it lands
    ch = CAST['george']
    base = floor_base(230, LECTURE_FLOOR, D)
    neck = ch.place(base)
    toss = ramp(t, T['desk'] - 0.1, T['giant'] - 0.05)
    throw_hand = neck + (0.62 * D, (0.1 - 0.5 * math.sin(math.pi * min(1.0, toss * 1.6))) * D)
    ch.draw(F, {'base': base, 'breath': breath(t), 'face': 'pout' if t < T['giant'] else 'derp', 'blink': blinking(t, [t0 + 0.9]),
                'legs': standing_legs(base, D, LECTURE_FLOOR),
                'arms': {'l': dict(to=neck + (-0.4 * D, 0.95 * D), bend=(-1, 0.2), hand="fist"),
                         'r': dict(to=throw_hand if toss > 0 else neck + (0.4 * D, 0.95 * D), bend=(1, 0.4), hand="open" if toss > 0.6 else "hold",
                                   side=-1)}})
    if 0 < toss < 1:
        p0 = neck + (0.75 * D, 0.0)
        p = p0 + (top - (0, 30) - p0) * toss + (0, -260 * math.sin(math.pi * toss))
        prop(F, 'sheet', p, 0.7, -30 + 400 * toss)
    elif toss >= 1:
        prop(F, 'sheet', top - (0, 30), 0.7, 10)
        burst(F, top - (0, 30), t, T['giant'] - 0.05, r0=80, r1=150, n=8, width=6)
        for ts, k in SLIDES:
            if t >= ts:
                dt = t - ts
                sgn = -1 if k % 2 == 0 else 1
                p = top + (sgn * (60 + 260 * dt), 60 + 120 * dt + 1100 * dt * dt)
                if p[1] < SH:
                    prop(F, 'sheet', p, 0.65, sgn * (20 + 300 * dt))
    v = view(t, t0, [(t0, (640.0, 1450.0, 1.12)), (T['giant'] - 0.3, (640.0, 1300.0, 1.14)), (START['door'], (640.0, 1250.0, 1.18))])
    return camera(F, *v), []


def shot_door(t):
    t0, tb = START['door'], T['banging']
    F = DAY.copy()
    clock_hands(F, ROOM_CLOCK[:2], ROOM_CLOCK[2], 7.95 + 0.05 * ease_out(ramp(t, T['eight'] - 0.2, T['eight'])))
    knock = t >= tb - 0.05 and t < T['door'] + 0.9
    sh = (0.6 + 0.4 * math.sin(2 * math.pi * 7 * (t - tb))) if knock else 0.0
    door(F, 'door_room', ROOM_DOOR, 0.0, sh)
    over(F, ROOM_BED)
    awake = t >= tb + 0.15
    face = 'shock' if awake else 'sleep'
    g = CAST['george']
    pop = 0.1 * (1 - ease_out(ramp(t, tb + 0.15, tb + 0.45))) * awake
    # Lying on the pillow: the top of his head toward the headboard on the right, his body under the quilt
    cast.put(F, g.heads[face], cast.affine(g.head_anchor, PILLOW, 78 + 3 * math.sin(2 * math.pi * 0.3 * t), 0.92 + pop))
    if knock:
        burst(F, (ROOM_DOOR[0] + 120, ROOM_DOOR[1] + 520), t, tb + 0.4 * int((t - tb) / 0.4), r0=60, r1=150, n=7, width=7)
    v = view(t, t0, [(t0, (860.0, 1380.0, 1.25)), (tb - 0.4, (900.0, 1300.0, 1.3)), (START['reveal'], (920.0, 1260.0, 1.36))])

    def ui(O):
        if not awake:
            hz = to_out(PILLOW + (-120, -220), v)
            zzz(O, hz[0], hz[1], t, ramp(t, t0, t0 + 0.3))
        if knock:
            p = to_out((ROOM_DOOR[0] + 160, ROOM_DOOR[1] + 300), v)
            UI['bang'].draw(O, p[0], p[1], scale=0.9 + 0.12 * math.sin(2 * math.pi * 6 * (t - tb)), rot=-8)
    return camera(F, *v), [ui]


def shot_reveal(t):
    t0 = START['reveal']
    F = DAY.copy()
    clock_hands(F, ROOM_CLOCK[:2], ROOM_CLOCK[2], 8.0)
    door(F, 'door_room', ROOM_DOOR, ease_out(ramp(t, t0 - 0.2, t0 + 0.2)))
    # The professor bursts in, all excited, waving the homework; George, just out of bed, can't believe it
    pr = CAST['prof']
    bp = floor_base(980, 2150, D)
    npf = pr.place(bp)
    wave = math.sin(2 * math.pi * 3.2 * t)
    pr.draw(F, {'base': bp, 'breath': breath(t, 1, 1.2), 'face': 'fresh', 'toe': -1, 'tilt': 4 * wave,
                'pop': 0.06 * (1 - ease_out(ramp(t, t0, t0 + 0.3))), 'legs': standing_legs(bp, D, 2150),
                'arms': {'l': dict(to=npf + ((-0.82 + 0.08 * wave) * D, -0.78 * D), bend=(-1, 0.6), hand="hold", ang=math.radians(-100 + 15 * wave),
                                   side=1),
                         'r': dict(to=npf + (0.55 * D, -0.35 * D + 0.06 * D * wave), bend=(1, 0.3), hand="open", ang=math.radians(-60), side=-1)},
                'props': [dict(sprite=PROP['sheet'], at='l', off=(0.18, 0.0), scale=0.5 * 0.9, ang=-10 + 10 * wave)]})
    shock = t >= T['famous'] - 0.05
    ch = CAST['george']
    base = floor_base(430, 2150, D)
    neck = ch.place(base)
    ch2, pose = george_pose(t, base, 'shock' if shock else 'focused', floor=2150, blink=blinking(t, [t0 + 0.6]),
                            pop=0.09 * (1 - ease_out(ramp(t, T['famous'], T['famous'] + 0.3))) * shock, tilt=2 * math.sin(2 * math.pi * 0.5 * t),
                            arms={'l': dict(to=neck + (-0.4 * D, 0.95 * D), bend=(-1, 0.2), hand="fist"),
                                  'r': dict(to=neck + ((0.4 + 0.25 * shock) * D, (0.95 - 0.6 * shock) * D), bend=(1, 0.3),
                                            hand="open" if shock else "fist", side=-1)})
    ch2.draw(F, pose)
    v = view(t, t0, [(t0, (720.0, 1280.0, 1.16)), (START['solved'], (720.0, 1240.0, 1.24))])

    def ui(O):
        if t >= T['unsolved6'] - 0.05:
            k = ease_out(ramp(t, T['unsolved6'] - 0.05, T['unsolved6'] + 0.08))
            spr = PROP['unsolved']
            cast.put(O, spr, cast.affine((spr.shape[1] / 2, spr.shape[0] / 2), (540, 900), -10, 0.5 * 1.25 * (1.6 - 0.6 * k)))
    return camera(F, *v), [ui]


def shot_solved(t):
    t0 = START['solved']
    O = camera(LECTURE_SOFT, 770, 900, 1.5)
    # Two big green ticks go up on the board behind him on "solved them"
    for j, ts in enumerate((T['solved7'] - 0.05, T['solved7'] + 0.2)):
        if t >= ts:
            tick = CH['tick']
            k = ease_out(ramp(t, ts, ts + 0.2))
            cast.put(O, tick, cast.affine((66, 59), (300 + 480 * j, 520), -6, 1.6 * (0.6 + 0.4 * k)))
    ch = CAST['george_big']
    head = np.array((540.0, 1000.0))
    neck = head - NTH * D_BIG
    shrug = ease_out(ramp(t, T['nobody7'] + 0.2, T['nobody7'] + 0.6))
    sm = t >= T['so7'] - 0.1
    arms = {'l': dict(to=neck + ((-0.5 - 0.15 * shrug) * D_BIG, (0.95 - 0.55 * shrug) * D_BIG), bend=(-1, 0.6), hand="open",
                      ang=math.radians(-150) if shrug > 0.5 else None, side=1),
            'r': dict(to=neck + ((0.5 + 0.15 * shrug) * D_BIG, (0.95 - 0.55 * shrug) * D_BIG), bend=(1, 0.6), hand="open",
                      ang=math.radians(-30) if shrug > 0.5 else None, side=-1)}
    pose = {'base': base_from_head(head, D_BIG), 'breath': breath(t), 'face': 'fresh' if sm else 'smug', 'arms': arms,
            'tilt': 6 * shrug * math.sin(2 * math.pi * 0.8 * t), 'nod': -0.02 * shrug,
            'pop': 0.07 * (1 - ease_out(ramp(t, T['solved7'], T['solved7'] + 0.3))) * (t >= T['solved7'])}
    ch.draw(O, pose)
    if sm:
        spark(O, [(170, 640), (920, 700), (880, 400), (220, 1200), (900, 1250)], t, size=40, k=ramp(t, T['so7'], T['so7'] + 0.3), seed=5)
    return O, []


CONFETTI = [((k * 97) % 1100 - 20, (k * 53) % 360, k % 5) for k in range(40)]
CONF_COLS = [(0.95, 0.35, 0.3), (0.3, 0.6, 0.95), (0.98, 0.8, 0.25), (0.45, 0.85, 0.45), (0.85, 0.45, 0.85)]


def shot_phd(t):
    t0 = START['phd']
    F = LECTURE_CHALK.copy()
    pr = CAST['prof']
    bp = floor_base(PX - 80, LECTURE_FLOOR, D)
    npf = pr.place(bp)
    lift = ease_out(ramp(t, T['binder'] - 0.3, T['binder'] + 0.1))
    pr.draw(F, {'base': bp, 'breath': breath(t, 1), 'face': 'fresh' if t >= T['accept'] else 'neutral', 'toe': -1, 'blink': blinking(t, [t0 + 0.7]),
                'legs': standing_legs(bp, D, LECTURE_FLOOR),
                'arms': {'l': dict(to=npf + ((-0.4 - 0.2 * lift) * D, (0.95 - 0.95 * lift) * D), bend=(-1, 0.3), hand="hold", ang=math.radians(-90) if lift > 0.5 else None,
                                   side=1),
                         'r': dict(to=npf + (0.4 * D, 0.95 * D), bend=(1, 0.2), hand="fist", side=-1)},
                'props': [dict(sprite=PROP['binder'], at='l', off=(0.14, 0.0), scale=0.5 * 0.7, ang=-4)] if lift > 0.05 else []})
    ch = CAST['george']
    base = floor_base(GX - 30, LECTURE_FLOOR, D)
    capped = t >= T['phd'] - 0.15
    ch2, pose = george_pose(t, base, 'fresh' if capped else 'shock', blink=blinking(t, [t0 + 1.0]),
                            pop=0.08 * (1 - ease_out(ramp(t, T['thesis'], T['thesis'] + 0.3))) * (t >= T['thesis']))
    ch2.draw(F, pose)
    if t >= T['phd'] - 0.6:
        hd = head_at(ch, base)
        drop = ease_in(ramp(t, T['phd'] - 0.6, T['phd'] - 0.15))
        bounce = 14 * math.sin(math.pi * ramp(t, T['phd'] - 0.15, T['phd'] + 0.15))
        prop(F, 'mortarboard', hd + (0, -0.55 * D - 900 * (1 - drop) - bounce), 1.15, -8)
    if t >= T['thesis']:
        dt = t - T['thesis']
        ink_r = cast.Ink()
        for x, ph, c in CONFETTI:
            y = 300 + 520 * dt + 60 * math.sin(dt * 5 + ph)
            if y < SH:
                xx = x + 40 * math.sin(dt * 3 + ph)
                ink_r.poly(np.array([(xx, y), (xx + 16, y + 4), (xx + 13, y + 14), (xx - 3, y + 10)], float))
                ink_r.draw(F, color=CONF_COLS[c])
    v = view(t, t0, [(t0, (700.0, 1300.0, 1.16)), (START['cta'], (700.0, 1260.0, 1.24))])
    return camera(F, *v), []


JAX_HEAD = np.array((392.0, 1030.0))


def shot_cta(t):
    t0 = START['cta']
    F = CLASS.copy()
    ch = CAST['jax']
    base = base_from_head(JAX_HEAD, D)
    neck = ch.place(base)
    wink = t >= T['smart'] - 0.1
    arms = {'l': dict(to=neck + (-0.18 * D, 0.78 * D), bend=(-0.45, 1), hand="flat", ang=math.radians(-160), side=1),
            'r': dict(to=neck + (0.55 * D, -0.05 * D), bend=(1, 0.8), hand="point", ang=math.radians(-60), side=-1, front=True)}
    pose = {'base': base, 'breath': breath(t), 'face': 'wink' if wink else 'sly', 'arms': arms, 'lean': -3,
            'tilt': 4 + 3 * math.sin(2 * math.pi * 0.45 * t), 'pop': 0.07 * (1 - ease_out(ramp(t, T['smart'], T['smart'] + 0.3))) * wink}
    ch.draw(F, pose, phase='back')
    over(F, CLASS_FG)
    ch.draw(F, dict(pose, desk_y=1478), phase='front')
    spark(F, [(150, 760), (720, 820), (700, 1240)], t, size=30, k=0.85, seed=9)
    v = view(t, t0, [(t0, (470.0, 1150.0, 1.3)), (END, (460.0, 1130.0, 1.36))])

    def ui(O):
        UI['tag'].draw(O, 540, 200, scale=back(ramp(t, T['tag'] - 0.05, T['tag'] + 0.25)))
        if t >= T['tag']:
            b = back(ramp(t, T['tag'] + 0.1, T['tag'] + 0.4))
            bob = 10 * math.sin(2 * math.pi * 1.1 * t)
            img = Image.new('RGBA', (440, 200), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((10, 10, 430, 150), radius=60, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=6)
            d.polygon([(90, 146), (60, 196), (130, 146)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
            d.ellipse((34, 30, 134, 130), fill=(36, 132, 246, 255))
            d.text((84, 80), "@", font=ImageFont.truetype(NUNITO, 74), fill=(255, 255, 255, 255), anchor="mm")
            d.text((280, 80), "your friend", font=ImageFont.truetype(NUNITO, 46), fill=(30, 22, 17, 255), anchor="mm")
            a = np.asarray(img).astype(np.float32) / 255
            put_rgba(O, np.dstack((a[..., :3] * a[..., 3:], a[..., 3:])), (790, 560 + bob), b, 4)
        UI['cite'].draw(O, 540, 1860, opacity=0.85)
    return camera(F, *v), [ui]


SHOTS = {'late': shot_late, 'name': shot_name, 'board': shot_board, 'days': shot_days, 'sorry': shot_sorry, 'pile': shot_pile,
         'door': shot_door, 'reveal': shot_reveal, 'solved': shot_solved, 'phd': shot_phd, 'cta': shot_cta}


# =============== captions ===============
MERGE = {}
HOT = {'1939', 'late', 'accidentally', 'solved', 'george', 'dantzig', 'berkeley', 'homework', 'harder', 'sorry', 'pile', 'papers',
       'banging', 'unsolved', 'famous', 'statistics', 'binder', 'phd', 'thesis', 'tag', 'smart'}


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
        disp = disp.replace('...', '').rstrip('.,')
        caps.append({'text': disp, 's': grp[0]['s'] - 0.03, 'e': grp[-1]['e'], 'hot': any(norm(g['w']) in HOT for g in grp)})
        i += len(grp)
    for a, b in zip(caps, caps[1:]):
        a['end'] = b['s'] if b['s'] - a['e'] < 0.6 else a['e'] + 0.25
    caps[-1]['end'] = caps[-1]['e'] + 0.8
    for c in caps:
        c['spr'] = TextSprite(c['text'], NUNITO, 96, fill=YELLOW if c['hot'] else WHITE, stroke_w=8, max_w=960)
    return caps


CAPS = build_captions()


def captions(O, t):
    for c in CAPS:
        if c['s'] <= t < c['end']:
            c['spr'].draw(O, OUT_W / 2, 1344, scale=0.84 + 0.16 * back(ramp(t, c['s'], c['s'] + 0.1)))
            break


# =============== finishing ===============
_yy, _xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
_r2 = ((_xx - OUT_W / 2) / (OUT_W * 0.62)) ** 2 + ((_yy - OUT_H / 2) / (OUT_H * 0.62)) ** 2
VIGNETTE = (1 - 0.16 * np.clip(_r2, 0, 1.6) ** 1.5)[..., None].astype(np.float32)
_grng = np.random.default_rng(5)
GRAIN = [cv2.GaussianBlur(_grng.standard_normal((OUT_H, OUT_W)).astype(np.float32), (0, 0), 0.8)[..., None] for _ in range(4)]
SEPIA = np.array([1.06, 0.97, 0.8], np.float32)


def film(O, t):
    """A light 1939 flashback look: a touch of sepia, a soft vignette and fine grain (no shake or flicker)."""
    lum = (O * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    O = (O * 0.88 + lum * SEPIA * 0.12) * VIGNETTE
    O += GRAIN[int(t * FPS) % len(GRAIN)] * 0.01
    return np.clip(O, 0, 1)


def frame(t):
    name = max((c for c in CUTS if c[1] <= t), key=lambda c: c[1])[0]
    O, ui = SHOTS[name](t)
    O = cast.grade(O)
    if name != 'cta':
        O = film(O, t)
    for f in ui:
        f(O)
    captions(O, t)
    return to_u8(O)


if __name__ == '__main__':
    out = sys.argv[1]
    if '--stills' in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')]:
            Image.fromarray(frame(t)).save(f'{out}_t{t:05.2f}.png')
        sys.exit(0)
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 3
    n = int(END * FPS)
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OUT_W}x{OUT_H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', out], stdin=subprocess.PIPE)
    with Pool(workers) as pool:
        for i, fr in enumerate(pool.imap(frame, [i / FPS for i in range(n)], chunksize=2)):
            ff.stdin.write(fr.tobytes())
            if i % 60 == 0:
                print(f'frame {i}/{n}', flush=True)
    ff.stdin.close()
    ff.wait()
    print('wrote', out, f'({n} frames, {END:.2f}s)')
