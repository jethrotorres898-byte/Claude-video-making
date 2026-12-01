"""Studying can make you dumber: the all-nighter short, rendered frame by frame (1080x1920, 30 fps).

Every frame is composited from the painted sets and props (art.py) and the painted cast (lib/cast.py with
lib/paintman.py faces), posed for that instant: breathing, nods, blinks, a writing hand, chalk being written, a
projector slideshow, brain scans, a laptop falling asleep and sticky notes falling off. Shots, actions and captions
are tied to the narration's word timings (words.json from voice.py). Each finished frame gets the same grade as
handpaint.finish, then the captions and on-screen graphics go on top.

Usage: python edit.py out.mp4 [--workers 4]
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
from art import BOARD as BOARD_RECT, CLOCK, DESK_Y, SCREEN_CASE  # noqa: E402
from livepic import FPS, OUT_H, OUT_W, TextSprite, back, camera, ease, ease_in, ease_out, glow, keys, ramp, sparkle, to_u8  # noqa: E402

P = lambda *a: os.path.join(HERE, *a)  # noqa: E731
FONTS = os.path.join(ROOT, 'assets', 'fonts')
NUNITO, CHALK_FONT = (os.path.join(FONTS, f) for f in ('Nunito-Black.ttf', 'PatrickHand.ttf'))
INK = cast.INK
D, D_LAB, D_BIG = 380, 300, 560
JAX_LOOK = dict(hat="hair", top_col="#3f6b45")
FRIEND_LOOK = dict(hat="beanie", hat_col="#c23b30", top_col="#a8322c")

# =============== narration (cues.py: word times, key moments, cuts) ===============
from cues import CUTS, END, START, T, WORDS, norm  # noqa: E402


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


BED, BED_FG = load16('bedroom_bg.png'), load16('bedroom_fg.png', True)
BOARD = load16('board_bg.png')
ROOM, ROOM_FG = load16('classroom_bg.png'), load16('classroom_fg.png', True)
PROP = {n: load16(n + '.png', True) for n in ('aplus', 'bigclock', 'brain_on', 'brain_off', 'can', 'clipboard', 'laptop', 'pencil',
                                             'sticky0', 'sticky1', 'sticky2') + tuple(f'slide{k}' for k in range(8))}
SH, SW = BED.shape[:2]
# The board at night: dark and blue, with a warm lamp somewhere above
BOARD_NIGHT = BOARD * np.array([0.3, 0.34, 0.52], np.float32)
glow(BOARD_NIGHT, 980, 140, 520, (0.55, 0.42, 0.25), 0.55)
# Soft, darker versions for inserts and the close-up
BED_SOFT = cv2.GaussianBlur(over(BED.copy(), BED_FG), (0, 0), 16) * 0.72
ROOM_SOFT = cv2.GaussianBlur(over(ROOM.copy(), ROOM_FG), (0, 0), 12)


def prop(F, name, pos, scale=1.0, ang=0.0, anchor=None, opacity=1.0, tint=None):
    """Places a prop (saved at 2x) with its anchor (in the prop's 2x pixels, default its centre) at pos."""
    spr = PROP[name]
    a = (spr.shape[1] / 2, spr.shape[0] / 2) if anchor is None else anchor
    cast.put(F, spr, cast.affine(a, pos, ang, 0.5 * scale), opacity=opacity, tint=tint)


# =============== cast ===============
def build_cast():
    path = P('art', 'cast.pkl')
    if os.path.exists(path):
        with open(path, 'rb') as f:
            return pickle.load(f)
    c = {
        'jax': cast.Character(D, JAX_LOOK, ['wired', 'derp', 'blank', 'panic', 'cry', 'shock', 'neutral'], turn=0.55),
        'friend': cast.Character(D, FRIEND_LOOK, ['sleep', 'fresh', 'smug', 'neutral'], turn=-0.45),
        'friend_big': cast.Character(D_BIG, FRIEND_LOOK, ['smug'], turn=-0.3),
        'jax_lab': cast.Character(D_LAB, JAX_LOOK, ['tired', 'sleep'], turn=0.25),
        's1': cast.Character(D_LAB, dict(hat="hair", hat_col="#2a2622", top_col="#3d5a8c"), ['tired', 'sleep'], turn=0.3),
        's2': cast.Character(D_LAB, dict(hat="hair", hat_col="#c99a4a", top_col="#a8456a"), ['tired', 'sleep'], turn=-0.3),
        'sci': cast.Character(D_LAB, dict(hat=None, specs=True, outfit="labcoat"), ['focused'], turn=-0.45),
    }
    with open(path, 'wb') as f:
        pickle.dump(c, f)
    return c


CAST = build_cast()


def base_from_head(head, d):
    """The hip point for a character whose head centre should sit at `head`."""
    return np.asarray(head, float) - np.array(cast.Character.NECK_TO_HEAD) * d + (0, d)


def breath(t, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.3 + phase)


def blinking(t, times):
    return any(0 <= t - b < 0.11 for b in times)


def standing_legs(base, d, floor, spread=0.1):
    b = np.asarray(base, float)
    ank = floor - 0.07 * d
    return {'l': (b + (-spread * d, 0), b + (-0.13 * d, 0.78 * d), (b[0] - 0.13 * d, ank)),
            'r': (b + (spread * d, 0), b + (0.13 * d, 0.78 * d), (b[0] + 0.13 * d, ank))}


def hanging_arms(ch, base, lean=0.0, sway=0.0, kind="fist"):
    neck = ch.place(base, lean)
    d = ch.D
    return {'l': dict(to=neck + (-0.4 * d + sway, 0.95 * d), bend=(-1, 0.2), hand=kind),
            'r': dict(to=neck + (0.4 * d + sway, 0.95 * d), bend=(1, 0.2), hand=kind, side=-1)}


def spark(F, pts, t, **kw):
    """livepic.sparkle needs whole-pixel positions."""
    sparkle(F, [(int(round(x)), int(round(y))) for x, y in pts], t, **kw)


# =============== chalk ===============
CHALK_WHITE, CHALK_GREEN, CHALK_PINK, CHALK_RED, CHALK_YELLOW = (0.95, 0.96, 0.92), (0.62, 0.92, 0.66), (1.0, 0.72, 0.78), (1.0, 0.42, 0.4), (1.0, 0.9, 0.5)
_rng = np.random.default_rng(12)


def _chalky(mask, color):
    """Coverage mask (uint8) -> premultiplied chalk RGBA: grainy, slightly broken, a touch soft."""
    a = mask.astype(np.float32) / 255
    grain = _rng.random(a.shape).astype(np.float32)
    a *= np.clip(0.55 + 0.65 * cv2.GaussianBlur(grain, (0, 0), 0.8) * 1.6 - 0.3, 0, 1) * 0.92
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    return np.dstack((a[..., None] * np.asarray(color, np.float32), a)).astype(np.float32)


def chalk_text(text, size, color=CHALK_WHITE, font=CHALK_FONT):
    f = ImageFont.truetype(font, size)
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


def reveal(F, spr, x, y, u, axis=0, dim=1.0, opacity=1.0):
    """Draws a chalk sprite with its top-left at (x, y), written on left to right (axis 0) or bottom up (axis 1)."""
    if u <= 0:
        return
    h, w = spr.shape[:2]
    s = spr.copy()
    if u < 1:
        if axis == 0:
            ramp_ = np.clip((u * (w + 30) - np.arange(w)) / 30, 0, 1)[None, :, None]
        else:
            ramp_ = np.clip((u * (h + 20) - (h - np.arange(h))) / 20, 0, 1)[:, None, None]
        s *= ramp_
    cast.put(F, s * dim, cast.affine((0, 0), (x, y)), opacity=opacity)


def chalk_at(F, spr, cx, cy, u, **kw):
    reveal(F, spr, cx - spr.shape[1] / 2, cy - spr.shape[0] / 2, u, **kw)


BX0, BY0, BX1, BY1 = BOARD_RECT
CH = {
    'harvard': chalk_text("HARVARD", 120), 'study': chalk_text("SLEEP STUDY", 100), 'nosleep': chalk_text("NO SLEEP!", 92, CHALK_YELLOW),
    'moon': chalk_lines([np.array([(60 + 50 * math.cos(a), 60 + 50 * math.sin(a)) for a in np.linspace(0.7, 5.6, 30)]),
                         np.array([(60 + 50 * math.cos(a) * 0.7 + 18, 60 + 50 * math.sin(a) * 0.85) for a in np.linspace(5.4, 0.9, 30)])], 130, 130, 7),
    'title': chalk_text("MEMORY TEST", 92), 'slept': chalk_text("SLEPT", 64, CHALK_GREEN), 'nighter': chalk_text("ALL-NIGHTER", 58, CHALK_PINK),
    'm19': chalk_text("-19%", 120, CHALK_RED), 'm40': chalk_text("-40%!", 130, CHALK_RED), 'some': chalk_text("for some:", 56, CHALK_YELLOW),
}
AX0, AYB, AYT = 220, 1150, 640           # chart: axis x, base y, top y
BAR1, BAR2, BAR_H = (300, 480), (590, 770), 460
CH['axes'] = chalk_lines([np.array([(16, 10), (16, AYB - AYT + 16), (760, AYB - AYT + 16)], float)], 790, AYB - AYT + 40, 8)


def bar_sprite(w, h, color):
    pts = [np.array([(6, 6), (6, h - 4)], float), np.array([(w - 6, 6), (w - 6, h - 4)], float)]
    for k in range(-h, w, 26):
        pts.append(np.array([(max(6, k), max(6, -k + 6) if k < 6 else 6), (min(w - 6, k + h), min(h - 4, h - 4 - (k + h - (w - 6)) if k + h > w - 6 else h - 4))], float))
    return chalk_lines(pts, w, h, 6, color)


CH['bar1'] = bar_sprite(BAR1[1] - BAR1[0], BAR_H, CHALK_GREEN)
CH['bar2'] = bar_sprite(BAR2[1] - BAR2[0], BAR_H, CHALK_PINK)


def chalk_bar(F, spr, x0, height, color):
    """A chalk bar standing on the axis, cropped to its current height, with its top edge drawn at that height."""
    h = int(max(0, height))
    if h < 4:
        return
    cast.put(F, spr[-h:], cast.affine((0, 0), (x0, AYB - h)))
    top = chalk_lines([np.array([(4, 6), (spr.shape[1] - 4, 6)], float)], spr.shape[1], 14, 7, color)
    cast.put(F, top, cast.affine((0, 0), (x0, AYB - h - 6)))


# =============== on-screen graphics (drawn after the grade) ===============
YELLOW, GREEN, RED, WHITE = (255, 214, 72), (140, 226, 92), (255, 98, 80), (255, 255, 255)


def pill(text, bg, fg=WHITE, size=58):
    return TextSprite.pill(text, NUNITO, size, bg=bg, fg=fg)


UI = {
    'slept8': pill("8 HOURS OF SLEEP", (46, 160, 90)), 'nine': pill("9 HOURS OF SLEEP", (70, 90, 170)),
    'tagpill': pill("TAG A FRIEND", (229, 57, 53), size=64),
    'lbl_slept': pill("SLEPT", (46, 160, 90), size=50), 'lbl_nighter': pill("ALL-NIGHTER", (200, 60, 60), size=50),
    'hippo': TextSprite("HIPPOCAMPUS", NUNITO, 60, fill=YELLOW, stroke_w=7), 'low': TextSprite("barely active", NUNITO, 52, fill=RED, stroke_w=6),
    'cite': TextSprite("Yoo et al., Nature Neuroscience (2007)", NUNITO, 30, fill=(235, 235, 235), stroke_w=4, shadow=0.4),
    'zzz': [TextSprite(z, NUNITO, s, fill=(225, 235, 255), stroke_w=6) for z, s in (("z", 56), ("z", 72), ("Z", 92))],
}


def zzz(O, x, y, t, k=1.0):
    """Three Z's drifting up and fading, on a loop."""
    for j, spr in enumerate(UI['zzz']):
        u = ((t * 0.7 + j / 3) % 1.0)
        spr.draw(O, x + 40 * j + 18 * math.sin(u * 6), y - 160 * u - 40 * j, scale=0.6 + 0.4 * u, opacity=k * min(1, 4 * u) * (1 - u))


def to_out(p, view):
    """Stage point -> output point for camera(F, cx, cy, z) (no rotation)."""
    cx, cy, z = view
    s = z * OUT_W / SW
    return np.array(((p[0] - cx) * s + OUT_W / 2, (p[1] - cy) * s + OUT_H / 2))


def view(t, t0, ks, punch=0.04):
    """Camera keys plus a small zoom punch that settles just after the cut."""
    cx, cy, z = keys(t, ks)
    z *= 1 + punch * (1 - ease_out(ramp(t, t0, t0 + 0.35)))
    return cx, cy, z


# =============== shots ===============
BED_HEAD = np.array((560.0, 1010.0))
BED_DESK = 1452
JAX_HEAD, FRIEND_HEAD = np.array((392.0, 1030.0)), np.array((930.0, 1030.0))
ROOM_DESK = DESK_Y + 8


def clock_hands(O, c, r, hours, ang0=0.0, width=1.0):
    """Ink hour and minute hands on a clock face centred at c with face radius r (hours: 0-12, any float)."""
    ink = cast.Ink()
    for frac, ln, w in ((hours / 12.0, 0.5, 0.075), ((hours % 1.0), 0.76, 0.045)):
        a = math.radians(frac * 360 + ang0)
        ink.line([c, (c[0] + ln * r * math.sin(a), c[1] - ln * r * math.cos(a))], w * r * width)
    ink.poly(np.array([(c[0] + 0.07 * r * math.cos(a), c[1] + 0.07 * r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 20)]))
    ink.draw(O)


def shot_hook(t):
    t0, td = START['hook'], T['dumber']
    F = BED.copy()
    clock_hands(F, CLOCK[:2], CLOCK[2], 3.0)
    jax = CAST['jax']
    derp = t >= td - 0.03
    writing = 1 - ramp(t, td - 0.1, td + 0.05)
    wl = np.array((462 + 24 * math.sin(2 * math.pi * 2.4 * t), 1458 + 4 * math.sin(2 * math.pi * 4.8 * t)))
    wl = wl * writing + np.array((470.0, 1462.0)) * (1 - writing)
    pose = {'base': base_from_head(BED_HEAD, D), 'lean': 1.5 + 1.2 * math.sin(2 * math.pi * 1.2 * t) * writing,
            'breath': breath(t), 'face': 'derp' if derp else 'wired', 'blink': blinking(t, [0.55]) and not derp,
            'tilt': (10 * ease_out(ramp(t, td - 0.03, td + 0.2))) if derp else 2 * math.sin(2 * math.pi * 1.2 * t),
            'pop': 0.09 * (1 - ease_out(ramp(t, td - 0.03, td + 0.3))) if derp else 0.0,
            'arms': {'l': dict(to=wl, bend=(-1, 0.4), hand="hold", side=1),
                     'r': dict(to=(770, 1420), bend=(1, 0.6), hand="hold", side=-1)},
            'props': [dict(sprite=PROP['pencil'], anchor=(34, 300), at='l', off=(0.1, 0.0), ang=-28, scale=0.5),
                      dict(sprite=PROP['can'], at='r', off=(0.13, 0.0), scale=0.5, anchor=(80, 150))]}
    jax.draw(F, pose, phase='back')
    over(F, BED_FG)
    jax.draw(F, dict(pose, desk_y=BED_DESK), phase='front')
    v = view(t, t0, [(0.0, (600.0, 1200.0, 1.18)), (START['clock'], (585.0, 1075.0, 1.42))])
    if derp:
        v = (v[0], v[1], v[2] * (1 + 0.06 * (1 - ease_out(ramp(t, td, td + 0.35)))))
    return camera(F, *v), []


def shot_clock(t):
    t0 = START['clock']
    O = camera(BED_SOFT, 1040, 900, 1.25)
    ang = keys(t, [(t0, 3.0), (START['lab'], -3.0)])
    sc = keys(t, [(t0, 1.04), (START['lab'], 1.12)])
    c = np.array((540.0, 880.0))
    glow(O, c[0], c[1], 420, (0.35, 0.3, 0.45), 0.5)
    prop(O, 'bigclock', c, sc * 1.05, ang)
    u = ease(ramp(t, T['well'] + 0.05, T['night1'] + 0.12))
    hours = 11.0 + 4.0 * u + 0.04 * math.sin(min(1.0, max(0.0, t - T['night1'] - 0.12)) * 25) * math.exp(-max(0.0, t - T['night1'] - 0.12) * 6) * (t > T['night1'] + 0.12)
    clock_hands(O, c, 344 * sc * 1.05, hours, ang)
    return O, []


LAB_FLOOR = 2110
LAB = [('s1', 175.0, 0.3), ('jax_lab', 425.0, 1.7), ('s2', 675.0, 3.1)]
NIGHT_TINT = (0.74, 0.8, 0.98)   # characters take the cool night light, as in RicksClips


def nod(t, phase):
    """Nodding off: the head sinks slowly over ~1.1 s, then snaps back up; returns 0..1."""
    u = ((t + phase) % 1.6) / 1.6
    return ease_in(u / 0.85) if u < 0.85 else 1 - ease_out((u - 0.85) / 0.15)


def shot_lab(t):
    t0 = START['lab']
    F = BOARD_NIGHT.copy()
    chalk_at(F, CH['harvard'], 648, 600, ramp(t, T['harvard'] - 0.05, T['harvard'] + 0.4), dim=0.8)
    chalk_at(F, CH['study'], 648, 740, ramp(t, T['scientists'], T['scientists'] + 0.5), dim=0.8)
    chalk_at(F, CH['nosleep'], 560, 930, ramp(t, T['awake'], T['awake'] + 0.45), dim=0.85)
    chalk_at(F, CH['moon'], 900, 930, ramp(t, T['awake'] + 0.2, T['awake'] + 0.6), dim=0.8)
    for name, x, ph in LAB:
        ch = CAST[name]
        n = nod(t, ph)
        base = np.array((x, LAB_FLOOR - 1.55 * D_LAB))
        sway = 4 * math.sin(2 * math.pi * 0.35 * t + ph)
        pose = {'base': base, 'lean': sway * 0.4, 'breath': breath(t, ph), 'face': 'sleep' if n > 0.65 else 'tired',
                'nod': 0.05 * n, 'tilt': (14 if ch.s < 0 else -14) * n + sway * 0.3,
                'legs': standing_legs(base, D_LAB, LAB_FLOOR), 'arms': hanging_arms(ch, base, sway * 0.4, sway * 0.6)}
        ch.draw(F, pose, tint=NIGHT_TINT)
    sci = CAST['sci']
    base = np.array((1125.0, LAB_FLOOR - 1.55 * D_LAB))
    neck = sci.place(base)
    pt = ease_out(ramp(t, T['kept'] - 0.1, T['kept'] + 0.25)) * (1 - ease(ramp(t, T['awake'] + 0.5, T['awake'] + 0.9)))
    rest_l, aim_l = neck + (-0.36 * D_LAB, 0.9 * D_LAB), neck + (-0.6 * D_LAB, -0.12 * D_LAB)
    pose = {'base': base, 'breath': breath(t, 2.0), 'face': 'focused', 'blink': blinking(t, [t0 + 1.1, t0 + 2.9]),
            'legs': standing_legs(base, D_LAB, LAB_FLOOR), 'toe': -1,
            'arms': {'l': dict(to=rest_l + (aim_l - rest_l) * pt, bend=(-0.3, 1), hand="point" if pt > 0.5 else "fist", side=-1, front=pt > 0.05),
                     'r': dict(to=neck + (0.2 * D_LAB, 0.62 * D_LAB), bend=(1, 0.3), hand="hold", ang=math.radians(170), side=1, front=True)},
            # The clipboard is held by its right edge, so it sits across his chest
            'props': [dict(sprite=PROP['clipboard'], at='r', off=(0.0, 0.0), scale=0.5 * 0.85, anchor=(370, 290), ang=-6)]}
    sci.draw(F, pose, tint=NIGHT_TINT)
    v = view(t, t0, [(t0, (648.0, 1230.0, 1.0)), (START['slides'], (660.0, 1180.0, 1.08))])
    return camera(F, *v), []


SLIDE_TITLE = TextSprite("DAY 2: MEMORY TEST", NUNITO, 64, fill=(40, 44, 60), stroke=(244, 244, 238), stroke_w=2, shadow=0.0)


def shot_slides(t):
    t0 = START['slides']
    F = BOARD.copy()
    sx0, sy0, sx1, sy1 = SCREEN_CASE
    yb = keys(t, [(t0, sy1 + 4), (t0 + 0.1, sy1 + 4), (t0 + 0.5, 1262.0, 'back')])
    x0, x1 = sx0 + 24, sx1 - 24
    scr = np.array([(x0, sy1), (x1, sy1), (x1, yb), (x0, yb)], float)
    ink = cast.Ink()
    ink.poly(scr + [(-3, 0), (3, 0), (3, 3), (-3, 3)])
    ink.draw(F, color=(0.55, 0.55, 0.57))
    m = np.zeros(F.shape[:2], np.float32)
    cv2.fillPoly(m, [np.round(scr * 8).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 3)
    shade = np.linspace(0.97, 0.88, F.shape[0], dtype=np.float32)[:, None, None]
    F[:] = F * (1 - m[..., None]) + (np.array([0.95, 0.95, 0.93], np.float32) * shade) * m[..., None]
    ink = cast.Ink()
    ink.poly(np.array([(x0 - 10, yb - 4), (x1 + 10, yb - 4), (x1 + 10, yb + 16), (x0 - 10, yb + 16)], float))
    ink.draw(F, color=(0.18, 0.19, 0.22))
    cx, cy = (x0 + x1) / 2, (sy1 + yb) / 2
    if yb > 1200:
        if t < T['learn'] - 0.05:
            SLIDE_TITLE.draw(F, cx, cy - 20, scale=1.0, opacity=ramp(t, t0 + 0.5, t0 + 0.7))
        else:
            k = int((t - T['learn']) / 0.11)
            prop(F, f'slide{k % 8}', (cx, cy - 30), 1.95)
            n = min(150, int(1 + 149 * ease_in(ramp(t, T['learn'], T['pictures_e']))))
            TextSprite(f"{n} / 150", NUNITO, 44, fill=(40, 44, 60), stroke=(244, 244, 238), stroke_w=2, shadow=0.0).draw(F, cx, yb - 70)
    v = view(t, t0, [(t0, (648.0, 1000.0, 1.03)), (START['rested'], (648.0, 930.0, 1.16))])
    return camera(F, *v), []


def seated(ch, head, t, face, arms, phase=0.0, **kw):
    return dict({'base': base_from_head(head, ch.D), 'breath': breath(t, phase), 'face': face, 'arms': arms}, **kw)


def desk_arms(head, d, side_l=(-0.2, 0.78), side_r=(0.2, 0.78), kinds=("flat", "flat")):
    """Forearms resting on the desk: hands a little in front of the body, elbows pointing down and slightly out."""
    neck = np.asarray(head) - np.array(cast.Character.NECK_TO_HEAD) * d
    return {'l': dict(to=neck + (side_l[0] * d, side_l[1] * d), bend=(-0.45, 1), hand=kinds[0], ang=math.radians(-160), side=1),
            'r': dict(to=neck + (side_r[0] * d, side_r[1] * d), bend=(0.45, 1), hand=kinds[1], ang=math.radians(-20), side=-1)}


def shot_rested(t):
    t0 = START['rested']
    F = ROOM.copy()
    fr = CAST['friend']
    up = ease_out(ramp(t, t0, t0 + 0.4)) * (1 - ease(ramp(t, T['normal'] - 0.4, T['normal'] + 0.1)))
    neck = FRIEND_HEAD - np.array(cast.Character.NECK_TO_HEAD) * D
    rest = desk_arms(FRIEND_HEAD, D)
    arms = {}
    for side, sx in (('l', -1), ('r', 1)):
        lo = np.asarray(rest[side]['to'])
        hi = neck + (sx * 0.62 * D, -0.95 * D)
        arms[side] = dict(rest[side], to=lo + (hi - lo) * up, hand="open" if up > 0.3 else "flat",
                          ang=None if up > 0.3 else rest[side]['ang'], bend=(sx, -0.2 if up > 0.3 else 0.3))
    pose = seated(fr, FRIEND_HEAD, t, 'fresh', arms, 1.0, tilt=-6 * up + 3 * math.sin(2 * math.pi * 0.4 * t), lean=-2 * up)
    fr.draw(F, pose, phase='back')
    over(F, ROOM_FG)
    fr.draw(F, dict(pose, desk_y=ROOM_DESK), phase='front')
    if t > T['normal']:
        spark(F, [(FRIEND_HEAD[0] - 230, FRIEND_HEAD[1] - 170), (FRIEND_HEAD[0] + 210, FRIEND_HEAD[1] - 230), (FRIEND_HEAD[0] + 250, FRIEND_HEAD[1] + 60)],
                t, size=26, k=0.9 * ramp(t, T['normal'], T['normal'] + 0.3), seed=4)
    v = view(t, t0, [(t0, (925.0, 1150.0, 1.3)), (START['chart'], (930.0, 1110.0, 1.4))])
    ui = []
    if t >= T['sleep4'] - 0.1:
        ui.append(lambda O: UI['slept8'].draw(O, 540, 300, scale=back(ramp(t, T['sleep4'] - 0.1, T['sleep4'] + 0.15))))
    return camera(F, *v), ui


def shot_chart(t):
    t0 = START['chart']
    F = BOARD.copy()
    chalk_at(F, CH['title'], 648, 548, ramp(t, t0 + 0.05, t0 + 0.5))
    reveal(F, CH['axes'], AX0 - 16, AYT - 10, ramp(t, T['later'] + 0.1, T['even'] + 0.1))
    h1 = BAR_H * ease_out(ramp(t, T['even'], T['even'] + 0.6))
    sink = ease(ramp(t, T['forty'] - 0.05, T['forty'] + 0.55))
    h2 = BAR_H * (0.81 - 0.21 * sink) * ease_out(ramp(t, T['nighter6'] - 0.1, T['nighter6'] + 0.55))
    chalk_bar(F, CH['bar1'], BAR1[0], h1, CHALK_GREEN)
    chalk_bar(F, CH['bar2'], BAR2[0], h2, CHALK_PINK)
    chalk_at(F, CH['slept'], (BAR1[0] + BAR1[1]) / 2, AYB + 52, ramp(t, T['even'] + 0.1, T['even'] + 0.5))
    chalk_at(F, CH['nighter'], (BAR2[0] + BAR2[1]) / 2, AYB + 52, ramp(t, T['nighter6'], T['nighter6'] + 0.45))
    # The gap: a red bracket and the percentage
    if t >= T['nineteen'] - 0.05:
        y1, y2 = AYB - BAR_H, AYB - h2
        br = chalk_lines([np.array([(10, 6), (36, 6), (36, y2 - y1 + 6), (10, y2 - y1 + 6)], float)], 60, int(y2 - y1) + 14, 7, CHALK_RED)
        reveal(F, br, BAR2[1] + 14, y1 - 6, ramp(t, T['nineteen'] - 0.05, T['nineteen'] + 0.3), axis=1)
        swap = ramp(t, T['forty'] - 0.1, T['forty'] + 0.15)
        chalk_at(F, CH['m19'], 985, (y1 + y2) / 2, ramp(t, T['nineteen'], T['nineteen'] + 0.5), opacity=1 - swap)
        if t >= T['forty'] - 0.1:
            chalk_at(F, CH['m40'], 990, (y1 + y2) / 2 + 20, ramp(t, T['forty'], T['forty'] + 0.5))
    chalk_at(F, CH['some'], 975, AYB - BAR_H - 40, ramp(t, T['some'], T['some'] + 0.4))
    # Jax pops up at the bottom corner when he hears "less"
    if t >= T['less6']:
        k = back(ramp(t, T['less6'], T['less6'] + 0.3))
        face = 'panic' if t >= T['worse'] else 'shock'
        jx, jy = 1040, 1560 + 520 * (1 - k)
        spr = CAST['jax'].heads[face]
        cast.put(F, spr, cast.affine(CAST['jax'].head_anchor, (jx, jy), -8 + 4 * math.sin(2 * math.pi * 0.7 * t), 0.9))
    v = view(t, t0, [(t0, (648.0, 900.0, 1.02)), (T['forty'] - 0.2, (660.0, 880.0, 1.12)), (START['scan'], (700.0, 880.0, 1.2))])
    return camera(F, *v), [lambda O: UI['cite'].draw(O, 540, 1860, opacity=0.85)]


SCAN_BG = np.empty((OUT_H, OUT_W, 3), np.float32)
_yy, _xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
SCAN_BG[:] = (np.array([0.04, 0.07, 0.16], np.float32) + np.array([0.05, 0.08, 0.14], np.float32) *
              np.exp(-(((_xx - 540) / 700) ** 2 + ((_yy - 900) / 900) ** 2))[..., None])
SCAN_BG[(_yy.astype(int) % 60 == 0) | (_xx.astype(int) % 60 == 0)] += np.array([0.03, 0.05, 0.08], np.float32)
BRAIN_TOP, BRAIN_BOT = np.array((540.0, 560.0)), np.array((540.0, 1110.0))
HIPPO_OFF = np.array((-42.0, 60.0))


def shot_scan(t):
    t0 = START['scan']
    O = SCAN_BG.copy()
    prop(O, 'brain_on', BRAIN_TOP, 1.0)
    prop(O, 'brain_off', BRAIN_BOT, 1.0)
    hot = BRAIN_TOP + HIPPO_OFF
    glow(O, hot[0], hot[1], 38, (1.0, 0.62, 0.2), 0.75 + 0.2 * math.sin(2 * math.pi * 1.6 * t))
    dim = BRAIN_BOT + HIPPO_OFF
    fade = 1 - ramp(t, T['lit'], T['lit'] + 0.5)
    flick = 0.5 + 0.5 * math.sin(t * 37) * math.sin(t * 23)
    glow(O, dim[0], dim[1], 34, (1.0, 0.62, 0.2), 0.28 * (fade if t < T['lit'] else fade * flick))
    # Memories flying into the rested brain's hippocampus
    for j in range(3):
        ts = T['saves'] + 0.16 * j
        u = ramp(t, ts, ts + 0.45)
        if 0 < u < 1:
            p0 = np.array((1100.0 + 40 * j, 240.0 + 260 * j))
            p = p0 + (hot - p0) * ease_in(u)
            prop(O, f'slide{(j * 3) % 8}', p, 0.28 * (1 - 0.7 * u), -10 + 20 * j)
        if 0.95 <= u and t < ts + 0.7:
            glow(O, hot[0], hot[1], 70, (1.0, 0.85, 0.5), 0.6 * (1 - ramp(t, ts + 0.45, ts + 0.7)))
    # Scanner sweep
    y = (t - t0) * 700 % 2200 - 140
    band = np.exp(-((np.arange(OUT_H, dtype=np.float32) - y) / 26) ** 2)[:, None, None] * np.array([0.05, 0.16, 0.22], np.float32)
    O[:] = 1 - (1 - O) * (1 - band)
    z = keys(t, [(t0, 1.0), (START['laptop'], 1.05)])
    M = cv2.getRotationMatrix2D((540, 900), 0, z)
    O = cv2.warpAffine(O, M, (OUT_W, OUT_H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    def ui(O):
        UI['lbl_slept'].draw(O, 540, 262, scale=back(ramp(t, t0 + 0.05, t0 + 0.3)))
        UI['lbl_nighter'].draw(O, 540, 832, scale=back(ramp(t, t0 + 0.2, t0 + 0.45)))
        if t >= T['hippocampus'] - 0.05:
            k = back(ramp(t, T['hippocampus'] - 0.05, T['hippocampus'] + 0.25))
            hz = (hot - (540, 900)) * z + (540, 900)
            ink = cast.Ink()
            ink.line([(820, 420), (hz[0] + 60, hz[1] - 30)], 9)
            ink.draw(O, color=(1.0, 0.85, 0.3), opacity=k)
            UI['hippo'].draw(O, 820, 380, scale=k)
        if t >= T['lit']:
            UI['low'].draw(O, 760, 1230, scale=back(ramp(t, T['lit'], T['lit'] + 0.3)))
        UI['cite'].draw(O, 540, 1860, opacity=0.85)
    return O, [ui]


def screen_ui(w, h, t):
    """What is on the laptop: a "Saving memories" dialog that stalls, then the laptop itself dozes off."""
    S = np.empty((h, w, 3), np.float32)
    S[:] = (0.07, 0.1, 0.2)
    img = Image.fromarray(to_u8(S))
    d = ImageDraw.Draw(img)
    f_title = ImageFont.truetype(NUNITO, int(h * 0.075))
    f_body = ImageFont.truetype(NUNITO, int(h * 0.085))
    asleep = ramp(t, T['half'], T['half'] + 0.35)
    if asleep < 1:
        bx0, by0, bx1, by1 = int(w * 0.1), int(h * 0.22), int(w * 0.9), int(h * 0.72)
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=int(h * 0.04), fill=(236, 239, 245))
        d.rounded_rectangle((bx0, by0, bx1, by0 + int(h * 0.11)), radius=int(h * 0.04), fill=(70, 110, 200))
        d.rectangle((bx0, by0 + int(h * 0.06), bx1, by0 + int(h * 0.11)), fill=(70, 110, 200))
        d.text((bx0 + int(w * 0.04), by0 + int(h * 0.018)), "brain.exe", font=f_title, fill=(255, 255, 255))
        d.text((bx0 + int(w * 0.06), by0 + int(h * 0.16)), "Saving new memories...", font=f_body, fill=(40, 44, 60))
        p = 0.19 * ease_out(ramp(t, T['save'], T['laptop'])) + 0.03 * ramp(t, T['laptop'], T['half'])
        px0, py0, px1, py1 = bx0 + int(w * 0.06), by0 + int(h * 0.31), bx1 - int(w * 0.06), by0 + int(h * 0.39)
        d.rounded_rectangle((px0, py0, px1, py1), radius=int(h * 0.02), fill=(205, 210, 220))
        d.rounded_rectangle((px0, py0, px0 + max(int(h * 0.04), int((px1 - px0) * p)), py1), radius=int(h * 0.02), fill=(60, 190, 95))
        d.text((px1 - int(w * 0.14), py1 + int(h * 0.02)), f"{int(round(p * 100))}%", font=f_title, fill=(40, 44, 60))
    out = np.asarray(img).astype(np.float32) / 255
    if asleep > 0:
        face = np.empty_like(out)
        face[:] = (0.07, 0.1, 0.2)
        im2 = Image.fromarray(to_u8(face))
        d2 = ImageDraw.Draw(im2)
        lw = int(h * 0.035)
        for ex in (0.36, 0.64):
            d2.arc((int(w * ex - w * 0.08), int(h * 0.3), int(w * ex + w * 0.08), int(h * 0.48)), 20, 160, fill=(150, 200, 255), width=lw)
        d2.ellipse((int(w * 0.47), int(h * 0.58), int(w * 0.53), int(h * 0.66)), outline=(150, 200, 255), width=lw)
        face = np.asarray(im2).astype(np.float32) / 255
        out = out * (1 - asleep) + face * asleep
    return out


LAPTOP_SCREEN = (96, 56, 804, 484)   # in the prop's design pixels (its PNG is 2x)


def shot_laptop(t):
    t0 = START['laptop']
    O = camera(BED_SOFT, 760, 1300, 1.3)
    sc = keys(t, [(t0, 1.08), (START['exam'], 1.16)])
    droop = ease(ramp(t, T['half'], T['half'] + 0.5))
    c = np.array((540.0, 980.0 + 10 * droop))
    glow(O, c[0], c[1] - 60, 520, (0.25, 0.35, 0.6), 0.55 * (1 - 0.6 * droop))
    prop(O, 'laptop', c, sc, 1.5 * droop)
    k = 0.5 * sc
    x0, y0 = c[0] + (LAPTOP_SCREEN[0] * 2 - 900) * k, c[1] + (LAPTOP_SCREEN[1] * 2 - 640) * k
    w, h = int((LAPTOP_SCREEN[2] - LAPTOP_SCREEN[0]) * 2 * k), int((LAPTOP_SCREEN[3] - LAPTOP_SCREEN[1]) * 2 * k)
    S = screen_ui(w, h, t)
    rgba = np.dstack((S, np.ones((h, w, 1), np.float32)))
    cast.put(O, rgba, cast.affine((w / 2, h / 2), (x0 + w / 2, y0 + h / 2), 1.5 * droop))
    ui = []
    if t > T['half'] + 0.2:
        ui.append(lambda O: zzz(O, 700, 600, t, ramp(t, T['half'] + 0.2, T['half'] + 0.5)))
    return O, ui


NOTES = [(-0.5, -0.5, -14, 0), (0.08, -0.72, 9, 1), (0.52, -0.3, 20, 2)]   # head-local spot, angle, colour


def draw_notes(F, head, t, falls, d=D):
    R = d / 2
    for (hx, hy, ang, k), tf in zip(NOTES, falls):
        p = np.array((head[0] + hx * R, head[1] + hy * R))
        a = ang
        if t >= tf:
            dt = t - tf
            peel = ease_out(min(1.0, dt / 0.12))
            fall = max(0.0, dt - 0.1)
            p = p + (40 * (1 if k % 2 else -1) * fall + 12 * peel, 0.5 * 4200 * fall * fall + 10 * peel)
            a = ang + 25 * peel + 260 * fall * (1 if k % 2 else -1)
        if p[1] < SH + 200:
            prop(F, f'sticky{k}', p, 0.95, a)


def shot_exam(t):
    t0 = START['exam']
    F = ROOM.copy()
    jax, fr = CAST['jax'], CAST['friend']
    face = 'panic' if t >= T['harder'] else 'blank'
    ja = desk_arms(JAX_HEAD, D, side_l=(-0.18, 0.78), kinds=("hold", "flat"))
    ja['l']['ang'] = math.radians(-120)
    jpose = seated(jax, JAX_HEAD, t, face, ja, 0.0, blink=blinking(t, [t0 + 0.7, t0 + 2.4]) and face == 'blank',
                   tilt=2 * math.sin(2 * math.pi * 0.5 * t), pop=0.07 * (1 - ease_out(ramp(t, T['harder'], T['harder'] + 0.25))) * (t >= T['harder']),
                   props=[dict(sprite=PROP['pencil'], anchor=(34, 300), at='l', off=(0.1, 0.0), ang=-20, scale=0.5)])
    fpose = seated(fr, FRIEND_HEAD, t, 'sleep', desk_arms(FRIEND_HEAD, D), 1.0, tilt=-12 - 3 * math.sin(2 * math.pi * 0.3 * t), nod=0.03)
    for ch, pose in ((jax, jpose), (fr, fpose)):
        ch.draw(F, pose, phase='back')
    over(F, ROOM_FG)
    for ch, pose in ((jax, jpose), (fr, fpose)):
        ch.draw(F, dict(pose, desk_y=ROOM_DESK), phase='front')
    draw_notes(F, JAX_HEAD + (0, 0), t, [T['harder'] + 0.08, T['anything'] + 0.02, T['stick'] - 0.04])
    v = view(t, t0, [(t0, (440.0, 1160.0, 1.3)), (T['harder'] - 0.1, (430.0, 1120.0, 1.38)), (START['friend'], (430.0, 1100.0, 1.42))])
    return camera(F, *v), []


def shot_friend(t):
    t0 = START['friend']
    F = ROOM.copy()
    jax, fr = CAST['jax'], CAST['friend']
    awake = t >= T['still'] - 0.02
    lift = ease_out(ramp(t, T['still'], T['still'] + 0.3)) if awake else 0.0
    fa = desk_arms(FRIEND_HEAD, D)
    neck = FRIEND_HEAD - np.array(cast.Character.NECK_TO_HEAD) * D
    lo, hi = np.asarray(fa['l']['to']), neck + (-0.62 * D, -0.25 * D)
    fa['l'] = dict(to=lo + (hi - lo) * back(min(1.0, lift * 1.0)), bend=(-1, 0.6), hand="hold" if lift > 0.2 else "flat",
                   ang=math.radians(-100) if lift > 0.2 else fa['l']['ang'], side=-1)
    props = [dict(sprite=PROP['aplus'], at='l', off=(0.05, 0.02), scale=0.5 * 0.82, anchor=(280, 690), ang=8)] if lift > 0.2 else []
    fpose = seated(fr, FRIEND_HEAD, t, 'fresh' if awake else 'sleep', fa, 1.0,
                   tilt=(-12 - 3 * math.sin(2 * math.pi * 0.3 * t)) * (1 - lift) + 4 * lift, nod=0.03 * (1 - lift),
                   pop=0.08 * (1 - ease_out(ramp(t, T['still'], T['still'] + 0.3))) * awake, props=props)
    jpose = seated(jax, JAX_HEAD, t, 'blank', desk_arms(JAX_HEAD, D), 0.0)
    for ch, pose in ((jax, jpose), (fr, fpose)):
        ch.draw(F, pose, phase='back')
    over(F, ROOM_FG)
    for ch, pose in ((jax, jpose), (fr, fpose)):
        ch.draw(F, dict(pose, desk_y=ROOM_DESK), phase='front')
    if awake:
        spark(F, [(FRIEND_HEAD[0] - 380, FRIEND_HEAD[1] - 260), (FRIEND_HEAD[0] - 150, FRIEND_HEAD[1] - 330), (FRIEND_HEAD[0] - 420, FRIEND_HEAD[1] + 10)],
                t, size=30, k=ramp(t, T['still'] + 0.1, T['still'] + 0.4), seed=7)
    vv = (930.0, 1140.0, 1.32)
    v = view(t, t0, [(t0, vv), (START['twoshot'], (900.0, 1110.0, 1.42))])
    ui = []
    if not awake:
        hz = to_out(FRIEND_HEAD + (120, -200), v)
        ui.append(lambda O: zzz(O, hz[0], hz[1], t, ramp(t, t0, t0 + 0.3)))
    if t >= T['sleeps'] - 0.1:
        ui.append(lambda O: UI['nine'].draw(O, 540, 300, scale=back(ramp(t, T['sleeps'] - 0.1, T['sleeps'] + 0.15)),
                                            opacity=1 - ramp(t, T['still'] + 0.3, T['still'] + 0.5)))
    return camera(F, *v), ui


def shot_twoshot(t):
    t0 = START['twoshot']
    F = ROOM.copy()
    jax, fr = CAST['jax'], CAST['friend']
    sob = 0.5 + 0.5 * math.sin(2 * math.pi * 2.2 * t)
    jpose = seated(jax, JAX_HEAD, t, 'cry', desk_arms(JAX_HEAD, D), 0.0, tilt=4 + 2 * sob, nod=0.012 * sob,
                   pop=0.06 * (1 - ease_out(ramp(t, t0, t0 + 0.3))))
    fa = desk_arms(FRIEND_HEAD, D)
    neck = FRIEND_HEAD - np.array(cast.Character.NECK_TO_HEAD) * D
    fa['l'] = dict(to=neck + (-0.62 * D, -0.25 * D), bend=(-1, 0.6), hand="hold", ang=math.radians(-100), side=-1)
    fpose = seated(fr, FRIEND_HEAD, t, 'smug', fa, 1.0, tilt=4 + 2 * math.sin(2 * math.pi * 0.5 * t), blink=blinking(t, [t0 + 0.9]),
                   props=[dict(sprite=PROP['aplus'], at='l', off=(0.05, 0.02), scale=0.5 * 0.82, anchor=(280, 690), ang=8)])
    for ch, pose in ((jax, jpose), (fr, fpose)):
        ch.draw(F, pose, phase='back')
    over(F, ROOM_FG)
    for ch, pose in ((jax, jpose), (fr, fpose)):
        ch.draw(F, dict(pose, desk_y=ROOM_DESK), phase='front')
    v = view(t, t0, [(t0, (660.0, 1170.0, 1.12)), (START['cta'], (660.0, 1150.0, 1.18))])
    return camera(F, *v), []


def shot_cta(t):
    t0 = START['cta']
    O = camera(ROOM_SOFT, 930, 1200, 1.5)
    fb = CAST['friend_big']
    head = np.array((520.0, 860.0 + 8 * math.sin(2 * math.pi * 0.45 * t)))
    neck = head - np.array(cast.Character.NECK_TO_HEAD) * D_BIG
    rise = ease_out(ramp(t, t0, t0 + 0.35))
    arms = {'l': dict(to=neck + (-0.34 * D_BIG, 0.8 * D_BIG), bend=(-1, -0.5), hand="fist", ang=0.2, side=1),  # hand on hip
            'r': dict(to=neck + (0.62 * D_BIG, (0.35 - 0.25 * rise) * D_BIG), bend=(1, 0.6), hand="hold", ang=math.radians(-80), side=1)}
    pose = {'base': base_from_head(head, D_BIG), 'breath': breath(t), 'face': 'smug', 'blink': blinking(t, [t0 + 1.2, t0 + 3.1]),
            'lean': 2 * math.sin(2 * math.pi * 0.45 * t), 'tilt': 5 + 3 * math.sin(2 * math.pi * 0.45 * t + 1), 'arms': arms,
            'props': [dict(sprite=PROP['aplus'], at='r', off=(0.04, 0.0), scale=0.5 * 1.25, anchor=(280, 690), ang=-6)]}
    fb.draw(O, pose)
    spark(O, [(860, 520), (980, 760), (700, 640)], t, size=34, k=0.9, seed=9)

    def ui(O):
        k = back(ramp(t, T['tag'] - 0.05, T['tag'] + 0.25))
        UI['tagpill'].draw(O, 540, 200, scale=k)
        if t >= T['tag']:
            b = back(ramp(t, T['tag'] + 0.1, T['tag'] + 0.4))
            bob = 10 * math.sin(2 * math.pi * 1.1 * t)
            x, y = 250, 520 + bob
            img = Image.new('RGBA', (440, 200), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((10, 10, 430, 150), radius=60, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=6)
            d.polygon([(300, 146), (360, 196), (330, 146)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
            d.ellipse((34, 30, 134, 130), fill=(36, 132, 246, 255))
            d.text((84, 80), "@", font=ImageFont.truetype(NUNITO, 74), fill=(255, 255, 255, 255), anchor="mm")
            d.text((280, 80), "your friend", font=ImageFont.truetype(NUNITO, 46), fill=(30, 22, 17, 255), anchor="mm")
            a = np.asarray(img).astype(np.float32) / 255
            rgba = np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))
            cast.put(O, rgba, cast.affine((220, 100), (x, y), -4, b))
    return O, [ui]


SHOTS = {'hook': shot_hook, 'clock': shot_clock, 'lab': shot_lab, 'slides': shot_slides, 'rested': shot_rested, 'chart': shot_chart,
         'scan': shot_scan, 'laptop': shot_laptop, 'exam': shot_exam, 'friend': shot_friend, 'twoshot': shot_twoshot, 'cta': shot_cta}


# =============== captions ===============
MERGE = {('a', 'hundred', 'and', 'fifty'): "150", ('nineteen', 'percent'): "19%", ('forty', 'percent'): "40%"}
HOT = {'dumber', 'night', 'harvard', 'awake', '150', '19%', '40%', 'hippocampus', 'asleep', 'stick', 'passes', 'tag', 'allnighter', 'sleep', 'nine'}


def build_captions():
    caps, i = [], 0
    while i < len(WORDS):
        for key, text in MERGE.items():
            if tuple(norm(w['w']) for w in WORDS[i:i + len(key)]) == key:
                grp, disp = WORDS[i:i + len(key)], text
                break
        else:
            w = WORDS[i]
            grp, disp = [w], w['w']
            if i + 1 < len(WORDS):
                v = WORDS[i + 1]
                short = len(norm(w['w'])) + len(norm(v['w'])) <= 8
                if short and w['w'][-1].isalnum() and v['line'] == w['line'] and norm(w['w']) not in HOT and norm(v['w']) not in HOT:
                    grp, disp = [w, v], w['w'] + ' ' + v['w']
        caps.append({'text': disp, 's': grp[0]['s'] - 0.03, 'e': grp[-1]['e'], 'hot': any(norm(g['w']) in HOT for g in grp) or disp in HOT,
                     'big': norm(grp[0]['w']) == 'dumber'})
        i += len(grp)
    for a, b in zip(caps, caps[1:]):
        a['end'] = b['s'] if b['s'] - a['e'] < 0.6 else a['e'] + 0.25
    caps[-1]['end'] = caps[-1]['e'] + 0.8
    for c in caps:
        if c['big']:
            c['spr'] = TextSprite(c['text'].upper(), NUNITO, 170, fill=YELLOW, stroke_w=10, max_w=980)
        else:
            c['spr'] = TextSprite(c['text'], NUNITO, 96, fill=YELLOW if c['hot'] else WHITE, stroke_w=8, max_w=960)
    return caps


CAPS = build_captions()


def captions(O, t):
    for c in CAPS:
        if c['s'] <= t < c['end']:
            if c['big']:
                c['spr'].draw(O, OUT_W / 2, 1250, scale=0.7 + 0.3 * back(ramp(t, c['s'], c['s'] + 0.14), 2.4), rot=-4)
            else:
                c['spr'].draw(O, OUT_W / 2, 1344, scale=0.84 + 0.16 * back(ramp(t, c['s'], c['s'] + 0.1)))
            break


# =============== frames ===============
def frame(t):
    name = max((c for c in CUTS if c[1] <= t), key=lambda c: c[1])[0]
    O, ui = SHOTS[name](t)
    O = cast.grade(O)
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
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 4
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
