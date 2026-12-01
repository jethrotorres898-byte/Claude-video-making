"""The man who sold the Eiffel Tower: the true-story short, rendered frame by frame (1080x1920, 30 fps).

Every frame is composited from the painted sets and props (art.py) and the painted cast (lib/cast.py with
lib/paintman.py faces, fedoras, bowlers and a kepi), posed for that instant: breathing, blinks, a SOLD banner slapped
on a FOR SALE sign, a spinning 1925 newspaper, a rubber stamp, a cartoon weight, envelopes changing hands, a night
train, a steamship and a typed death certificate. Shots, actions and captions are tied to the narration's word timings
(words.json from voice.py, via cues.py). Each finished frame gets handpaint's grade and a warm old-film tint (sepia,
vignette, grain), then the captions and on-screen graphics go on top.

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
from art import CELL_SEAT, OFFICE_DESK, SALON_FLOOR, SALON_TABLE, STREET_FLOOR, TRAIN_SEAT, TRAIN_WIN, font  # noqa: E402
from livepic import FPS, OUT_H, OUT_W, TextSprite, back, camera, ease, ease_in, ease_out, glow, keys, ramp, sparkle, to_u8  # noqa: E402
from cues import CUTS, END, START, T, WORDS, norm  # noqa: E402

P = lambda *a: os.path.join(HERE, *a)  # noqa: E731
NUNITO = os.path.join(ROOT, 'assets', 'fonts', 'Nunito-Black.ttf')
SERIF_B, TYPE_F = font('georgiab.ttf'), font('courbd.ttf')
INK = cast.INK
D, D_M, D_BIG = 380, 300, 560
NTH = np.array(cast.Character.NECK_TO_HEAD)
LUSTIG = dict(hat="fedora", hat_col="#5b5762", outfit="suit", top_col="#2f3440", tie="#a8322c", stripes=True, mustache="pencil")
POISSON = dict(hat="bowler", hat_col="#2c2729", outfit="suit", top_col="#7a5a3c", tie="#2e5a8c", specs=True, hair_col="#6b4a2e")
DEALER1 = dict(hat="bowler", hat_col="#3a3a40", outfit="suit", top_col="#5d6b5a", tie="#6b2d4a", mustache="brush", hair_col="#8a8a8a")
DEALER2 = dict(hat="bowler", hat_col="#5a4636", outfit="suit", top_col="#48506a", tie="#c9a24e", hair_col="#3a2a20")
BUYER = dict(hat="bowler", hat_col="#2c2729", outfit="suit", top_col="#3f6b45", tie="#c9a24e", mustache="brush", hair_col="#a0522d")
COP = dict(hat="kepi", hat_col="#2a3352", outfit="tunic", top_col="#2a3352", mustache="brush")
PRISONER = dict(hat="hair", hat_col="#2a2420", outfit="prison", top_col="#8a97ab", mustache="pencil")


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


STREET = load16('street_bg.png')
OFFICE, OFFICE_FG = load16('office_bg.png'), load16('office_fg.png', True)
SALON, SALON_FG = load16('salon_bg.png'), load16('salon_fg.png', True)
TRAIN, TRAIN_FRAME = load16('train_bg.png'), load16('train_win.png', True)
CELL, SEA = load16('cell_bg.png'), load16('sea_bg.png')
PROP = {n: load16(n + '.png', True) for n in ('sign', 'sold', 'newspaper', 'rust', 'letter', 'stamp', 'stampmark', 'topsecret', 'easel',
                                             'envelope', 'cash', 'suitcase', 'banknote', 'coin', 'moth0', 'moth1', 'certificate', 'ship',
                                             'whistle', 'weight', 'nightstrip', 'pocket')}
SH, SW = STREET.shape[:2]
STREET_SOFT = cv2.GaussianBlur(STREET, (0, 0), 12) * 0.9
SALON_SOFT = cv2.GaussianBlur(SALON, (0, 0), 14) * 0.82
OFFICE_SOFT = cv2.GaussianBlur(over(OFFICE.copy(), OFFICE_FG), (0, 0), 16) * 0.72


def prop(F, name, pos, scale=1.0, ang=0.0, anchor=None, opacity=1.0, tint=None, sx=1.0, sy=1.0):
    """Places a prop (saved at 2x) with its anchor (in the prop's 2x pixels, default its centre) at pos."""
    spr = PROP[name]
    a = (spr.shape[1] / 2, spr.shape[0] / 2) if anchor is None else anchor
    cast.put(F, spr, cast.affine(a, pos, ang, 0.5 * scale * sx, 0.5 * scale * sy), opacity=opacity, tint=tint)


# =============== cast ===============
def build_cast():
    path = P('art', 'cast.pkl')
    if os.path.exists(path):
        with open(path, 'rb') as f:
            return pickle.load(f)
    c = {
        'lustig': cast.Character(D, LUSTIG, ['sly', 'smug', 'wink', 'pout', 'shock'], turn=0.55),
        'lustig_big': cast.Character(D_BIG, LUSTIG, ['sly', 'wink'], turn=-0.35),
        'lustig_small': cast.Character(150, LUSTIG, ['sly'], turn=0.5),
        'lustig_cell': cast.Character(D, PRISONER, ['grumpy'], turn=0.4),
        'poisson': cast.Character(D, POISSON, ['focused', 'shock', 'wink', 'fresh'], turn=-0.5),
        'poisson_big': cast.Character(D_BIG, POISSON, ['neutral', 'starry', 'blush'], turn=-0.35),
        'poisson_m': cast.Character(D_M, POISSON, ['focused', 'shock'], turn=-0.45),
        'd1': cast.Character(D_M, DEALER1, ['focused', 'shock'], turn=0.45),
        'd2': cast.Character(D_M, DEALER2, ['focused', 'shock'], turn=0.3),
        'aud1': cast.Character(520, DEALER1, ['back'], turn=0.4),
        'aud2': cast.Character(520, DEALER2, ['back'], turn=-0.4),
        'buyer': cast.Character(340, BUYER, ['panic'], turn=0.5),
        'cop': cast.Character(340, COP, ['focused', 'whistle'], turn=-0.5),
    }
    with open(path, 'wb') as f:
        pickle.dump(c, f)
    return c


CAST = build_cast()
AUDIENCE = {k: cv2.GaussianBlur(CAST[k].heads['back'], (0, 0), 6) for k in ('aud1', 'aud2')}


def breath(t, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.3 + phase)


def blinking(t, times):
    return any(0 <= t - b < 0.11 for b in times)


def floor_base(x, floor, d):
    return np.array((float(x), floor - 1.55 * d))


def base_from_head(head, d):
    """The hip point for a character whose head centre should sit at `head`."""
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
    """A walk (or, with a long stride, a run) to the right: the feet swing about the hips, lifting on the way forward."""
    b = np.asarray(base, float)
    legs = {}
    for side, off in (('l', 0.0), ('r', math.pi)):
        s = math.sin(phase + off)
        lift = max(0.0, math.cos(phase + off)) * 0.12 * d
        ankle = (b[0] + stride * d * s, floor - 0.07 * d - lift)
        knee = (b[0] + 0.5 * stride * d * s + 0.07 * d, b[1] + 0.74 * d - 0.6 * lift)
        legs[side] = (b + ((-0.05 if side == 'l' else 0.05) * d, 0), knee, ankle)
    return legs


def seated_legs(base, d, floor, spread=0.17):
    """Sitting and facing us: thighs come toward the camera, so the knees show just under the jacket."""
    b = np.asarray(base, float)
    return {'l': (b + (-0.08 * d, 0), b + (-(spread + 0.04) * d, 0.2 * d), (b[0] - spread * d, floor - 0.07 * d)),
            'r': (b + (0.08 * d, 0), b + ((spread + 0.04) * d, 0.2 * d), (b[0] + spread * d, floor - 0.07 * d))}


def hanging_arms(ch, base, lean=0.0, sway=0.0, kind="fist"):
    neck = ch.place(base, lean)
    d = ch.D
    return {'l': dict(to=neck + (-0.4 * d + sway, 0.95 * d), bend=(-1, 0.2), hand=kind),
            'r': dict(to=neck + (0.4 * d + sway, 0.95 * d), bend=(1, 0.2), hand=kind, side=-1)}


def hip_hand(neck, d, side='l'):
    """A fist on the hip, elbow out."""
    k = -1 if side == 'l' else 1
    return dict(to=neck + (k * 0.3 * d, 0.82 * d), bend=(k, -0.4), hand="fist", ang=math.pi / 2 - k * 1.2, side=-k)


def thump(t, tk):
    """A stamp's stroke: 0 up, 1 down on the paper at tk."""
    if t < tk - 0.08 or t > tk + 0.3:
        return 0.0
    if t < tk:
        return ease_in((t - tk + 0.08) / 0.08)
    if t < tk + 0.06:
        return 1.0
    return 1 - ease_out((t - tk - 0.06) / 0.24)


def spark(F, pts, t, **kw):
    """livepic.sparkle needs whole-pixel positions."""
    sparkle(F, [(int(round(x)), int(round(y))) for x, y in pts], t, **kw)


def to_out(p, view):
    """Stage point -> output point for camera(F, cx, cy, z) (no rotation)."""
    cx, cy, z = view
    s = z * OUT_W / SW
    hw, hh = OUT_W / 2 / s, OUT_H / 2 / s
    cx = min(max(cx, hw), SW - hw)
    cy = min(max(cy, hh), SH - hh)
    return np.array(((p[0] - cx) * s + OUT_W / 2, (p[1] - cy) * s + OUT_H / 2))


def view(t, t0, ks, punch=0.04):
    """Camera keys plus a small zoom punch that settles just after the cut."""
    cx, cy, z = keys(t, ks)
    z *= 1 + punch * (1 - ease_out(ramp(t, t0, t0 + 0.35)))
    return cx, cy, z


def burst(F, c, t, t0, r0=60, r1=150, n=8, width=7, color=INK, ang0=0.2):
    """Short ink impact lines flying out from c just after t0."""
    u = ramp(t, t0, t0 + 0.22)
    if u <= 0 or u >= 1:
        return
    ink = cast.Ink()
    for k in range(n):
        a = ang0 + 2 * math.pi * k / n
        ra, rb = r0 + (r1 - r0) * u, r0 + (r1 - r0) * min(1.0, u + 0.35)
        ink.line([(c[0] + ra * math.cos(a), c[1] + ra * math.sin(a)), (c[0] + rb * math.cos(a), c[1] + rb * math.sin(a))], width * (1 - 0.6 * u))
    ink.draw(F, color=color)


PUFF = np.zeros((96, 96, 4), np.float32)
cv2.circle(PUFF, (48, 48), 34, (1, 1, 1, 1), -1, cv2.LINE_AA)
PUFF = cv2.GaussianBlur(PUFF, (0, 0), 8)


def puff(F, c, r, color, opacity):
    spr = PUFF * np.array([*color, 1.0], np.float32)
    cast.put(F, spr, cast.affine((48, 48), c, 0.0, r / 34.0), opacity=opacity)


# =============== on-screen graphics (drawn after the grade) ===============
YELLOW, GREEN, RED, WHITE, CREAM = (255, 214, 72), (140, 226, 92), (255, 98, 80), (255, 255, 255), (246, 236, 210)


def pill(text, bg, fg=WHITE, size=58):
    return TextSprite.pill(text, NUNITO, size, bg=bg, fg=fg)


def check_badge():
    s = 2
    im = Image.new('RGBA', (180 * s, 180 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((10 * s, 10 * s, 170 * s, 170 * s), fill=(58, 168, 82, 255), outline=(30, 22, 17, 255), width=7 * s)
    d.line([(50 * s, 92 * s), (78 * s, 122 * s), (132 * s, 60 * s)], fill=(255, 255, 255, 255), width=18 * s, joint="curve")
    im = im.resize((180, 180), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def intertitle(text):
    """A silent-film title card: cream lettering in an ornate double border on black."""
    im = Image.new('RGB', (OUT_W, OUT_H), (22, 18, 16))
    d = ImageDraw.Draw(im)
    c = (236, 224, 196)
    for inset, w in ((70, 6), (92, 2)):
        d.rectangle((inset, inset + 300, OUT_W - inset, OUT_H - inset - 300), outline=c, width=w)
    for (x, y) in ((70, 370), (OUT_W - 70, 370), (70, OUT_H - 370), (OUT_W - 70, OUT_H - 370)):
        d.regular_polygon((x, y, 22), 4, fill=c)
    d.text((OUT_W / 2, OUT_H / 2), text, font=ImageFont.truetype(SERIF_B, 104), fill=c, anchor="mm")
    d.line([(OUT_W / 2 - 180, OUT_H / 2 + 110), (OUT_W / 2 + 180, OUT_H / 2 + 110)], fill=c, width=4)
    return np.asarray(im).astype(np.float32) / 255


UI = {
    'title': TextSprite("Paris, 1925", SERIF_B, 96, fill=CREAM, stroke=(40, 30, 24), stroke_w=6),
    'conman': TextSprite("CON MAN", NUNITO, 66, fill=YELLOW, stroke_w=8),
    'victor': pill("VICTOR LUSTIG", (178, 40, 40)), 'dealers': pill("SCRAP METAL DEALERS", (62, 62, 72), size=50),
    'andre': pill("ANDRÉ POISSON", (46, 90, 160)), 'austria': pill("OFF TO AUSTRIA", (178, 40, 40)),
    'america': pill("OFF TO AMERICA", (40, 80, 160)), 'alcatraz': pill("ALCATRAZ", (58, 58, 66)), 'tag': pill("TAG A FRIEND", (229, 57, 53), size=64),
    'check': check_badge(), 'months': intertitle("Months later..."),
}


def put_rgba(O, rgba, pos, scale=1.0, ang=0.0, opacity=1.0):
    h, w = rgba.shape[:2]
    cast.put(O, rgba, cast.affine((w / 2, h / 2), pos, ang, scale), opacity=opacity)


# =============== shots ===============
LX = 300.0   # Lustig's spot on the pavement


def sign_props(scale=0.85):
    """The FOR SALE sign held by its stick in Lustig's right hand (the stick passes through his fist)."""
    return [dict(sprite=PROP['sign'], at='r', off=(0.15, 0.0), anchor=(360, 1040), scale=0.5 * scale)]


def lustig_with_sign(t, x, face, up=0.0, legs=None, base_dy=0.0, lean=0.0, pop=0.0, tilt=0.0, blink_at=(), floor=STREET_FLOOR):
    """Lustig on the pavement holding the FOR SALE sign up beside his head; `up` lifts it a little higher."""
    ch = CAST['lustig']
    base = floor_base(x, floor, D) + (0, base_dy)
    neck = ch.place(base, lean)
    arms = {'l': hip_hand(neck, D, 'l'),
            'r': dict(to=neck + (0.66 * D, (-0.7 - 0.12 * up) * D), bend=(1, 0.5), hand="hold", ang=0.0, side=-1)}
    pose = {'base': base, 'lean': lean, 'breath': breath(t), 'face': face, 'blink': blinking(t, blink_at), 'tilt': tilt, 'pop': pop,
            'legs': legs if legs is not None else standing_legs(base, D, floor), 'arms': arms, 'props': sign_props()}
    return ch, pose


def board_centre(info, scale=0.85):
    """The middle of the sign's board, from the hand that holds it."""
    hand = info['hands']['r']
    return np.array((hand[0] + 0.15 * D, hand[1] - 388 * scale))


def shot_street(t):
    t0, ts = START['street'], T['sold']
    F = STREET.copy()
    slap = t >= ts - 0.02
    ch, pose = lustig_with_sign(t, LX, 'sly', blink_at=[0.9], pop=0.07 * (1 - ease_out(ramp(t, ts, ts + 0.3))) * slap,
                                tilt=2 * math.sin(2 * math.pi * 0.4 * t))
    info = ch.draw(F, pose)
    bc = board_centre(info)
    if slap:
        k = ease_out(ramp(t, ts - 0.02, ts + 0.1))
        prop(F, 'sold', bc + (0, 6), 0.78 * (1.7 - 0.7 * k), -9 - 6 * (1 - k))
        burst(F, bc, t, ts + 0.04, r0=150, r1=230, n=10, width=6)
    v = view(t, t0, [(0.0, (648.0, 1152.0, 1.0)), (START['street2'], (610.0, 1150.0, 1.06))], punch=0.0)

    def ui(O):
        k = ramp(t, 0.05, 0.35) * (1 - ramp(t, 1.9, 2.15))
        if k > 0:
            UI['title'].draw(O, 330, 210, scale=0.92 + 0.08 * ease_out(ramp(t, 0.05, 0.4)), opacity=k)
    return camera(F, *v), [ui]


def shot_street2(t):
    t0 = START['street2']
    F = STREET.copy()
    tb, tt, ta = T['back1'], T['tried1'], T['again1']
    pump = math.sin(math.pi * ramp(t, tt, tt + 0.35))
    wink = t >= ta - 0.03
    ch, pose = lustig_with_sign(t, LX, 'wink' if wink else 'sly', up=pump, blink_at=[t0 + 0.4],
                                pop=0.08 * (1 - ease_out(ramp(t, ta, ta + 0.3))) * wink, tilt=3 * math.sin(2 * math.pi * 0.4 * t) + 4 * wink)
    info = ch.draw(F, pose)
    bc = board_centre(info)
    if t < tb + 0.7:
        u = ease_in(ramp(t, tb, tb + 0.6))
        prop(F, 'sold', bc + (6, 6) + np.array((-520 * u, -760 * u + 300 * u * u)), 0.78, -9 - 420 * u, opacity=1 - ramp(t, tb + 0.45, tb + 0.6))
    if wink:
        hd = head_at(ch, pose['base'])
        spark(F, [(hd[0] + 210, hd[1] - 120), (hd[0] + 260, hd[1] + 40)], t, size=28, k=ramp(t, ta, ta + 0.2), seed=3)
    v = view(t, t0, [(t0, (470.0, 1020.0, 1.45)), (START['paper'], (470.0, 1000.0, 1.52))])
    return camera(F, *v), []


_yy, _xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
_SUN_A, _SUN_R = np.arctan2(_yy - 900, _xx - 540), np.hypot(_xx - 540, _yy - 900)


def sunburst(t, c1=(0.94, 0.8, 0.52), c2=(0.86, 0.63, 0.37)):
    m = (0.5 + 0.5 * np.tanh(4 * np.sin(18 * _SUN_A + 0.5 * t)))[..., None]
    O = np.asarray(c1, np.float32) * (1 - m) + np.asarray(c2, np.float32) * m
    O *= (1 - 0.4 * np.clip(_SUN_R / 1300, 0, 1) ** 2)[..., None]
    return O.astype(np.float32)


COINS = [(T['paying'] - 0.05 + 0.07 * k, 140 + (k * 397) % 820, 700 + (k * 131) % 500, (k * 53) % 360) for k in range(26)]


def shot_paper(t):
    t0 = START['paper']
    O = sunburst(t)
    u = ramp(t, t0, t0 + 0.55)
    push = 1 + 0.07 * ease(ramp(t, t0 + 0.6, START['desk']))
    sc = (0.05 + 0.95 * ease_out(u)) * 1.06 * push
    ang = 720 * (1 - ease_out(u)) - 4
    c = (540.0, 930.0)
    prop(O, 'newspaper', c, sc, ang)
    prop(O, 'rust', c, sc, ang, opacity=ease(ramp(t, T['rusting'], T['rusting'] + 0.9)))
    for ts, x, speed, rot in COINS:
        if t >= ts:
            dt = t - ts
            y = -60 + speed * dt + 900 * dt * dt
            if y < OUT_H + 80:
                flip = abs(math.cos(dt * 9 + rot))
                prop(O, 'coin', (x + 30 * math.sin(dt * 3 + rot), y), 0.9, rot + 200 * dt, sx=max(0.15, flip))
    return O, []


STAMP_TIMES = (T['faked'] + 0.05, T['letters'] - 0.33, T['letters'] + 0.08)
STAMP_SPOTS = ((700, 1478), (790, 1486), (640, 1494))
OFFICE_HEAD = np.array((560.0, 1010.0))


def shot_desk(t):
    t0 = START['desk']
    F = OFFICE.copy()
    ch = CAST['lustig']
    base = base_from_head(OFFICE_HEAD, D)
    neck = ch.place(base)
    down = max(thump(t, tk) for tk in STAMP_TIMES)
    hand_r = np.array((770.0, 1300.0 + 72 * down))
    hit = any(0 <= t - tk < 0.3 for tk in STAMP_TIMES)
    pose = {'base': base, 'breath': breath(t), 'face': 'smug' if hit else 'sly', 'blink': blinking(t, [t0 + 0.6, t0 + 2.2]),
            'tilt': 2 * math.sin(2 * math.pi * 0.5 * t) - 3 * down, 'lean': 2 * down,
            'arms': {'l': dict(to=neck + (-0.22 * D, 0.76 * D), bend=(-0.45, 1), hand="flat", ang=math.radians(-160), side=1),
                     'r': dict(to=hand_r, bend=(1, 0.2), hand="fist", ang=math.radians(95), side=-1)},
            'props': [dict(sprite=PROP['stamp'], at='r', off=(0.13, 0.0), anchor=(140, 190), scale=0.5)]}
    ch.draw(F, pose, phase='back')
    over(F, OFFICE_FG)
    for tk, (x, y) in zip(STAMP_TIMES, STAMP_SPOTS):
        if t >= tk:
            cast.put(F, PROP['stampmark'], cast.affine((300, 150), (x, y), -6, 0.5 * 0.36, 0.5 * 0.36 * 0.42), opacity=0.92)
    ch.draw(F, dict(pose, desk_y=OFFICE_DESK), phase='front')
    for tk, (x, y) in zip(STAMP_TIMES, STAMP_SPOTS):
        burst(F, (x, y - 6), t, tk, r0=70, r1=130, n=7, width=6, ang0=-0.3)
    v = view(t, t0, [(t0, (600.0, 1110.0, 1.42)), (START['meeting'], (590.0, 1090.0, 1.5))])

    def ui(O):
        if t >= T['con'] - 0.05:
            k = back(ramp(t, T['con'] - 0.05, T['con'] + 0.2))
            p = to_out((900, 640), v)
            hp_ = to_out(OFFICE_HEAD + (150, -230), v)
            ink = cast.Ink()
            ink.line([(p[0] - 40, p[1] + 40), (hp_[0], hp_[1])], 9)
            ink.poly(np.array([hp_ + (0, 0), hp_ + (34, -6), hp_ + (8, -30)]))
            ink.draw(O, color=(1.0, 0.84, 0.28), opacity=k)
            UI['conman'].draw(O, p[0], p[1], scale=k, rot=-6)
        if t >= T['victor'] - 0.05:
            UI['victor'].draw(O, 540, 230, scale=back(ramp(t, T['victor'] - 0.05, T['victor'] + 0.2)))
    return camera(F, *v), [ui]


MEET = [('d1', (262.0, 1110.0), 0.0), ('d2', (652.0, 1110.0), 1.3), ('poisson_m', (1042.0, 1110.0), 2.6)]


def shot_meeting(t):
    t0 = START['meeting']
    F = SALON.copy()
    huddle = ease(ramp(t, T['secret3'] - 0.1, T['secret3'] + 0.3))
    poses = []
    for name, head, ph in MEET:
        ch = CAST[name]
        lean = (6 if ch.s > 0 else -6) * huddle
        base = base_from_head(head, D_M)
        neck = ch.place(base, lean)
        bob = 6 * math.sin(2 * math.pi * 0.6 * t + ph)
        read = 1 - huddle
        hl = neck + (-0.2 * D_M, (0.5 + 0.18 * huddle) * D_M + bob * read)
        hr = neck + (0.22 * D_M, (0.46 + 0.18 * huddle) * D_M + bob * read)
        mid = (hl + hr) / 2 + (0, -0.12 * D_M)
        pose = {'base': base, 'lean': lean, 'breath': breath(t, ph), 'face': 'shock' if huddle > 0.5 else 'focused',
                'blink': blinking(t, [t0 + 0.5 + ph * 0.4]), 'tilt': (4 * math.sin(2 * math.pi * 0.4 * t + ph)) * read,
                'arms': {'l': dict(to=hl, bend=(-0.6, 1), hand="hold", ang=math.radians(-20), side=1, front=True),
                         'r': dict(to=hr, bend=(0.6, 1), hand="hold", ang=math.radians(200), side=-1, front=True)},
                'props': [dict(sprite=PROP['letter'], at=tuple(mid), anchor=(320, 420), scale=0.5 * 0.42, ang=-4 * ch.s)]}
        poses.append((ch, pose))
    for ch, pose in poses:
        ch.draw(F, pose, phase='back')
    over(F, SALON_FG)
    for ch, pose in poses:
        ch.draw(F, dict(pose, desk_y=SALON_TABLE + 8), phase='front')
    if t >= T['fancy'] - 0.05:
        spark(F, [(470, 330), (830, 340), (648, 250), (560, 400), (760, 420), (480, 700)], t, size=34, k=ramp(t, T['fancy'] - 0.05, T['fancy'] + 0.25), seed=6)
    v = view(t, t0, [(t0, (648.0, 1170.0, 1.15)), (T['fancy'] - 0.25, (648.0, 1150.0, 1.18)), (T['hotel'] + 0.25, (648.0, 860.0, 1.18)),
                     (START['pitch'], (648.0, 840.0, 1.2))])

    def ui(O):
        k = back(ramp(t, T['scrap'] - 0.05, T['scrap'] + 0.2)) if t >= T['scrap'] - 0.05 else 0.0
        if k > 0:
            UI['dealers'].draw(O, 540, 240, scale=k, opacity=1 - ramp(t, T['fancy'] - 0.2, T['fancy']))
    return camera(F, *v), [ui]


EASEL_AT, EASEL_SC = np.array((900.0, SALON_FLOOR)), 0.85
LX_PITCH = 380.0


def easel_pt(x, y):
    """A point on the easel drawing (in the easel prop's design pixels) on the stage."""
    return EASEL_AT + (np.array((x, y)) - (350, 1500)) * EASEL_SC


def shot_pitch(t):
    t0 = START['pitch']
    F = SALON.copy()
    prop(F, 'easel', EASEL_AT, EASEL_SC, anchor=(700, 3000))
    # The red X slashed across the tower on "scrapping"
    ink = cast.Ink()
    for k, (a, b) in enumerate(((easel_pt(240, 400), easel_pt(470, 920)), (easel_pt(470, 400), easel_pt(240, 920)))):
        u = ease_out(ramp(t, T['scrapping'] + 0.18 * k, T['scrapping'] + 0.18 * k + 0.16))
        if u > 0:
            ink.line([a, a + (b - a) * u], 24)
    ink.draw(F, color=(0.82, 0.16, 0.13))
    # The 7,000-ton weight drops on the floor
    tl = T['seven'] + 0.2
    if t >= T['seven'] - 0.25:
        u = ramp(t, T['seven'] - 0.25, tl)
        y = -500 + (SALON_FLOOR + 10 + 500) * ease_in(u)
        land = ramp(t, tl, tl + 0.3)
        sq = 0.16 * math.sin(math.pi * land) * (1 - land) if t >= tl else 0.0
        prop(F, 'weight', (650, y), 0.8, 0.0, anchor=(520, 920), sx=1 + sq, sy=1 - sq)
        if t >= tl:
            dl = t - tl
            for k in range(6):
                a = math.pi * (0.05 + 0.18 * k)
                r = 60 + 260 * ease_out(min(1.0, dl / 0.6))
                puff(F, (650 + (r if k % 2 else -r) * math.cos(a) * 0.9, SALON_FLOOR - 20 - 40 * math.sin(a) * ease_out(min(1, dl / 0.6))),
                     30 + 40 * dl, (0.86, 0.78, 0.66), 0.7 * (1 - ramp(t, tl + 0.2, tl + 0.8)))
    # Lustig points at the plan, then hushes them
    ch = CAST['lustig']
    base = floor_base(LX_PITCH, SALON_FLOOR, D)
    neck = ch.place(base)
    hd = head_at(ch, base)
    hush = ease(ramp(t, T['stay'] - 0.25, T['stay'] + 0.05))
    aim = neck + (0.88 * D, 0.12 * D + 14 * math.sin(2 * math.pi * 0.8 * t))
    lips = hd + (0.1 * D, 0.38 * D)
    arm_r = dict(to=aim + (lips - aim) * hush, bend=(1, 0.6 if hush > 0.5 else 0.2), hand="point", side=-1, front=hush > 0.3,
                 ang=None if hush < 0.5 else -math.pi / 2)
    pose = {'base': base, 'breath': breath(t), 'face': 'smug' if hush > 0.5 else 'sly', 'blink': blinking(t, [t0 + 1.2, t0 + 4.4]),
            'tilt': 3 * math.sin(2 * math.pi * 0.4 * t), 'lean': 3 * (1 - hush),
            'legs': standing_legs(base, D, SALON_FLOOR), 'arms': {'l': hip_hand(neck, D, 'l'), 'r': arm_r}}
    ch.draw(F, pose)
    if t >= T['secret4'] - 0.02:
        k = ease_out(ramp(t, T['secret4'] - 0.02, T['secret4'] + 0.1))
        prop(F, 'topsecret', easel_pt(350, 640), 0.72 * (1.6 - 0.6 * k), -12)
        burst(F, easel_pt(350, 640), t, T['secret4'] + 0.05, r0=260, r1=340, n=10, width=7)
    # The dealers listening: the backs of two bowler hats, close to the camera and out of focus
    for name, (x, y), a in (('aud1', (150, 2250), -4), ('aud2', (1150, 2270), 5)):
        bob = 4 * math.sin(2 * math.pi * 0.5 * t + x)
        cast.put(F, AUDIENCE[name], cast.affine(CAST[name].head_anchor, (x, y + bob), a), tint=(0.55, 0.5, 0.52))
    v = view(t, t0, [(t0, (640.0, 1470.0, 1.05)), (T['seven'] - 0.3, (640.0, 1470.0, 1.08)), (T['stay'] - 0.3, (600.0, 1400.0, 1.16)),
                     (START['poisson'], (620.0, 1400.0, 1.18))])
    return camera(F, *v), []


def poisson_close(t, face, arms, tilt=0.0, pop=0.0, lean=0.0, props=(), head=(560.0, 860.0), blink_at=()):
    ch = CAST['poisson_big']
    base = base_from_head(head, D_BIG)
    return ch, {'base': base, 'breath': breath(t), 'face': face, 'blink': blinking(t, blink_at), 'tilt': tilt, 'pop': pop, 'lean': lean,
                'arms': arms, 'props': list(props)}


def shot_poisson(t):
    t0, tw = START['poisson'], T['wanted']
    O = camera(SALON_SOFT, 900, 1100, 1.5)
    ch = CAST['poisson_big']
    head = np.array((560.0, 860.0))
    neck = head - NTH * D_BIG
    want = ease_out(ramp(t, tw - 0.05, tw + 0.25))
    starry = t >= tw - 0.05
    sway = 3 * math.sin(2 * math.pi * 1.4 * t) * want
    hl = neck + (-0.26 * D_BIG, (0.62 - 0.14 * want) * D_BIG)
    hr = neck + (0.22 * D_BIG, (0.58 - 0.14 * want) * D_BIG)
    mid = (hl + hr) / 2 + (0, -0.1 * D_BIG)
    arms = {'l': dict(to=hl, bend=(-0.6, 1), hand="hold", ang=math.radians(-25), side=1, front=True),
            'r': dict(to=hr, bend=(0.6, 1), hand="hold", ang=math.radians(205), side=-1, front=True)}
    ch, pose = poisson_close(t, 'starry' if starry else 'neutral', arms, tilt=2 * math.sin(2 * math.pi * 0.5 * t) + sway, lean=sway * 0.6,
                             pop=0.08 * (1 - ease_out(ramp(t, tw, tw + 0.3))) * starry, blink_at=[t0 + 0.8, t0 + 2.0],
                             props=[dict(sprite=PROP['letter'], at=tuple(mid), anchor=(320, 420), scale=0.5 * 0.82, ang=4 - 6 * want)])
    ch.draw(O, pose)
    if starry:
        spark(O, [(220, 520), (900, 600), (840, 380), (260, 900), (880, 1100), (180, 1250)], t, size=40, k=0.95 * want, seed=8)

    def ui(O):
        if t >= T['andre'] - 0.05:
            UI['andre'].draw(O, 540, 250, scale=back(ramp(t, T['andre'] - 0.05, T['andre'] + 0.2)))
    return O, [ui]


TWO_L, TWO_R = 330.0, 975.0   # Lustig and Poisson standing in the salon


def two_shot_poses(t, lustig_face, poisson_face, arm_l_lustig=None, arm_r_lustig=None, arm_l_poisson=None, arm_r_poisson=None,
                   lean_l=0.0, lean_p=0.0, props_l=(), props_p=(), blink_l=(), blink_p=(), pop_l=0.0, pop_p=0.0, nod_p=0.0):
    lu, po = CAST['lustig'], CAST['poisson']
    bl, bp = floor_base(TWO_L, SALON_FLOOR, D), floor_base(TWO_R, SALON_FLOOR, D)
    nl, np_ = lu.place(bl, lean_l), po.place(bp, lean_p)
    al = hanging_arms(lu, bl, lean_l)
    ap = hanging_arms(po, bp, lean_p)
    if arm_l_lustig:
        al['l'] = arm_l_lustig(nl)
    if arm_r_lustig:
        al['r'] = arm_r_lustig(nl)
    if arm_l_poisson:
        ap['l'] = arm_l_poisson(np_)
    if arm_r_poisson:
        ap['r'] = arm_r_poisson(np_)
    pl = {'base': bl, 'lean': lean_l, 'breath': breath(t), 'face': lustig_face, 'blink': blinking(t, blink_l), 'pop': pop_l,
          'tilt': 2 * math.sin(2 * math.pi * 0.45 * t), 'legs': standing_legs(bl, D, SALON_FLOOR), 'arms': al, 'props': list(props_l)}
    pp = {'base': bp, 'lean': lean_p, 'breath': breath(t, 1.7), 'face': poisson_face, 'blink': blinking(t, blink_p), 'pop': pop_p, 'nod': nod_p,
          'tilt': 2 * math.sin(2 * math.pi * 0.4 * t + 1), 'legs': standing_legs(bp, D, SALON_FLOOR), 'arms': ap, 'props': list(props_p),
          'toe': -1}
    return (lu, pl), (po, pp)


def shot_hint(t):
    t0, tb = START['hint'], T['barely']
    F = SALON.copy()
    whisper = ease(ramp(t, t0, t0 + 0.3)) * (1 - ease(ramp(t, tb - 0.25, tb + 0.1)))
    pocket = ease_out(ramp(t, tb + 0.1, tb + 0.4))
    realise = t >= T['paid6'] + 0.15
    hd = head_at(CAST['lustig'], floor_base(TWO_L, SALON_FLOOR, D), 7 * whisper)

    def arm_r(n):
        # Whispering behind his hand, then pulling his (empty) trouser pocket inside out on "barely got paid"
        rest = n + (0.4 * D, 0.95 * D)
        cup = hd + (0.4 * D, 0.32 * D)
        pull = n + (0.52 * D, 0.96 * D)
        if pocket > 0.0:
            return dict(to=rest + (pull - rest) * pocket, bend=(1, 0.2), hand="hold", ang=math.radians(80), side=-1)
        return dict(to=rest + (cup - rest) * whisper, bend=(1, 0.4), hand="open" if whisper > 0.4 else "fist",
                    ang=math.radians(-120) if whisper > 0.4 else None, side=-1, front=whisper > 0.4)

    props_l = [dict(sprite=PROP['pocket'], at='r', off=(0.1, -0.02), anchor=(130, 30), scale=0.5 * 1.35 * pocket)] if pocket > 0.05 else []
    (lu, pl), (po, pp) = two_shot_poses(t, 'pout' if pocket > 0.3 else 'sly', 'shock' if realise else 'focused',
                                        arm_r_lustig=arm_r, lean_l=7 * whisper, lean_p=-4 * whisper, props_l=props_l,
                                        blink_l=[t0 + 1.4], blink_p=[t0 + 0.9, t0 + 2.6],
                                        pop_p=0.08 * (1 - ease_out(ramp(t, T['paid6'] + 0.15, T['paid6'] + 0.45))) * realise)
    il = lu.draw(F, pl)
    po.draw(F, pp)
    # A moth flutters out of the empty pocket
    tm = T['paid6'] - 0.1
    if t >= tm and t < tm + 1.4:
        u = (t - tm) / 1.4
        p0 = il['hands']['r'] + (0.02 * D, 0.4 * D)
        p = p0 + (160 * u + 30 * math.sin(u * 14), -640 * u + 40 * math.sin(u * 9))
        prop(F, f'moth{int((t - tm) / 0.06) % 2}', p, 1.3, 10 * math.sin(u * 20), opacity=1 - ramp(t, tm + 1.0, tm + 1.4))
    v = view(t, t0, [(t0, (650.0, 1330.0, 1.12)), (START['bribe'], (650.0, 1300.0, 1.18))])
    return camera(F, *v), []


def shot_bribe(t):
    t0 = START['bribe']
    F = SALON.copy()
    tp, tplus, ta = T['paid7'], T['plus'], T['and7']
    # Poisson's reach toward Lustig (his left arm): envelope 1 on "paid", envelope 2 on "plus a bribe"
    reach = max(ease(ramp(t, tp - 0.05, tp + 0.3)) * (1 - ease(ramp(t, tp + 0.75, tp + 1.05))),
                ease(ramp(t, tplus + 0.15, tplus + 0.5)) * (1 - ease(ramp(t, tplus + 0.95, tplus + 1.25))))
    take1, take2 = tp + 0.6, tplus + 0.8
    m1, m2 = np.array((650.0, 1450.0)), np.array((640.0, 1380.0))
    env1_poisson = t < take1
    env2_poisson = tplus + 0.12 <= t < take2
    lustig_has1 = take1 <= t < take1 + 0.42
    lustig_has2 = take2 <= t < ta + 0.32
    nl = CAST['lustig'].place(floor_base(TWO_L, SALON_FLOOR, D))
    rest, chest, up = nl + (0.4 * D, 0.95 * D), nl + (0.12 * D, 0.5 * D), nl + (0.55 * D, -0.12 * D)
    # Lustig's right hand: takes envelope 1 and tucks it in his jacket; takes envelope 2, shows it off by his face, then
    # pockets it too
    hand_l = keys(t, [(take1 - 0.3, tuple(rest)), (take1, tuple(m1 - (40, 0))), (take1 + 0.08, tuple(m1 - (40, 0))), (take1 + 0.42, tuple(chest)),
                      (take1 + 0.8, tuple(rest)), (take2 - 0.3, tuple(rest)), (take2, tuple(m2 - (40, 0))), (take2 + 0.08, tuple(m2 - (40, 0))),
                      (take2 + 0.45, tuple(up)), (ta, tuple(up)), (ta + 0.32, tuple(chest)), (ta + 0.7, tuple(rest))])
    showing = take2 + 0.3 <= t < ta + 0.1
    reaching = (take1 - 0.3 <= t < take1 + 0.45) or (take2 - 0.3 <= t < take2 + 0.2)

    def arm_l_p(n):
        rest_p = n + (-0.2 * D, 0.62 * D)
        target = m1 if t < tplus else m2
        return dict(to=rest_p + (target + (40, 0) - rest_p) * reach, bend=(-0.6, 1), hand="hold", ang=math.radians(190), side=1, front=True)

    def arm_r_l(n):
        return dict(to=np.array(hand_l), bend=(1, 0.5), hand="hold", ang=math.radians(-60) if showing else 0.0, side=-1, front=True)

    env = dict(sprite=PROP['envelope'], off=(0.16, 0.0), anchor=(320, 220), scale=0.5 * 0.48)
    props_p = [dict(env, at='l', ang=-6)] if env1_poisson or env2_poisson else []
    props_l = [dict(env, at='r', ang=-14 if showing else 8)] if lustig_has1 or lustig_has2 else []
    face_p = 'wink' if tplus - 0.05 <= t < ta else ('fresh' if t >= ta else 'focused')
    face_l = 'sly' if showing or t >= ta else 'smug'
    nod = 0.025 * max(0.0, math.sin(2 * math.pi * 2.0 * (t - ta))) if t >= ta else 0.0
    (lu, pl), (po, pp) = two_shot_poses(t, face_l, face_p, arm_r_lustig=arm_r_l, arm_l_poisson=arm_l_p, lean_l=3 * reaching, lean_p=-5 * reach,
                                        props_l=props_l, props_p=props_p, blink_l=[t0 + 0.6], nod_p=nod,
                                        pop_l=0.07 * (1 - ease_out(ramp(t, take2, take2 + 0.3))) * (t >= take2))
    lu.draw(F, pl)
    po.draw(F, pp)
    if t >= T['believe'] - 0.05:
        hp_ = head_at(po, pp['base'], pp['lean']) + (0, -0.95 * D)
        spark(F, [(hp_[0] - 150, hp_[1] + 20), (hp_[0] + 150, hp_[1] - 30)], t, size=30, k=ramp(t, T['believe'], T['believe'] + 0.2), seed=2)
    v = view(t, t0, [(t0, (650.0, 1300.0, 1.18)), (START['train'], (650.0, 1270.0, 1.24))])

    def ui(O):
        if t >= T['believe'] - 0.05:
            hp_ = to_out(head_at(po, pp['base'], pp['lean']) + (0, -0.95 * D), v)
            put_rgba(O, UI['check'], hp_, scale=1.1 * back(ramp(t, T['believe'] - 0.05, T['believe'] + 0.22)))
    return camera(F, *v), [ui]


POLES = [START['train'] - 0.2 + 0.42 * k for k in range(8)]


def shot_train(t):
    t0 = START['train']
    F = TRAIN.copy()
    x0, y0, x1, y1 = TRAIN_WIN
    # The night landscape rushing past the window, then telegraph poles whipping by
    strip = PROP['nightstrip']
    sw = strip.shape[1] / 2
    off = (t * 820) % sw
    win = np.zeros_like(F)
    for k in range(3):
        cast.put(win, strip, cast.affine((0, 0), (x0 - off + k * sw, y0), 0.0, 0.5))
    glow(win, 900, 520, 26, (1.0, 0.97, 0.85), 0.9)
    cv2.circle(win, (900, 520), 30, (0.96, 0.93, 0.8), -1, cv2.LINE_AA)
    ink = cast.Ink()
    for tk in POLES:
        px = x1 + 80 - (t - tk) * 2600
        if x0 - 60 < px < x1 + 60:
            ink.line([(px, y0 - 10), (px, y1 + 10)], 16)
            ink.line([(px - 46, y0 + 70), (px + 46, y0 + 70)], 9)
    ink.draw(win, color=(0.04, 0.05, 0.1))
    m = np.zeros(F.shape[:2], np.float32)
    cv2.rectangle(m, (x0, y0), (x1, y1), 1.0, -1)
    F[:] = F * (1 - m[..., None]) + win * m[..., None]
    over(F, TRAIN_FRAME)
    # The suitcase of cash on the seat, and Lustig fanning himself with a bundle of it
    prop(F, 'suitcase', (930, TRAIN_SEAT + 30), 0.68, anchor=(720, 1000))
    ch = CAST['lustig']
    base = np.array((520.0, TRAIN_SEAT))
    neck = ch.place(base)
    hd = head_at(ch, base)
    fan = math.sin(2 * math.pi * 2.6 * t)
    pose = {'base': base, 'breath': breath(t), 'face': 'smug', 'blink': blinking(t, [t0 + 1.0]), 'tilt': -3 + 2 * fan * 0.3,
            'legs': seated_legs(base, D, 1960),
            'arms': {'l': dict(to=hd + (-0.62 * D, 0.32 * D + 10 * fan), bend=(-1, 0.6), hand="hold", ang=math.radians(-80 + 22 * fan), side=1,
                               front=True),
                     'r': dict(to=neck + (0.62 * D, 0.82 * D), bend=(1, 0.3), hand="flat", ang=math.radians(-15), side=-1)},
            'props': [dict(sprite=PROP['cash'], at='l', off=(0.16, 0.0), anchor=(200, 110), scale=0.5 * 0.85, follow=True)]}
    ch.draw(F, pose)
    v = view(t, t0, [(t0, (630.0, 1290.0, 1.3)), (START['shame'], (640.0, 1270.0, 1.36))])

    def ui(O):
        if t >= T['austria'] - 0.05:
            UI['austria'].draw(O, 540, 240, scale=back(ramp(t, T['austria'] - 0.05, T['austria'] + 0.2)))
    return camera(F, *v), [ui]


def shot_shame(t):
    t0 = START['shame']
    O = camera(SALON_SOFT, 900, 1100, 1.5) * 0.8
    ch = CAST['poisson_big']
    head = np.array((540.0, 880.0))
    neck = head - NTH * D_BIG
    up = ease_out(ramp(t, t0 + 0.05, t0 + 0.4))
    rest = neck + (0.42 * D_BIG, 0.95 * D_BIG)
    palm = neck + (0.17 * D_BIG, -0.4 * D_BIG)   # the palm lands over his eyes
    shake = 4 * math.sin(2 * math.pi * 1.1 * (t - t0)) * up
    arms = {'l': dict(to=neck + (-0.4 * D_BIG, 0.95 * D_BIG), bend=(-1, 0.2), hand="fist"),
            'r': dict(to=rest + (palm - rest) * up, bend=(1, 0.3), hand="open", ang=math.radians(-150), side=1, front=True,
                      hand_scale=0.85 + 0.65 * up)}
    ch, pose = poisson_close(t, 'blush', arms, tilt=shake + 4 * up, head=tuple(head), lean=-2 * up)
    ch.draw(O, pose)
    return O, []


def walk_to(t, ta, tb, xa, xb):
    """Position and leg phase for a walk from xa to xb between ta and tb (stopped outside)."""
    u = ramp(t, ta, tb)
    x = xa + (xb - xa) * u
    return x, (x - xa) / 52.0, 0.0 < u < 1.0


def shot_again(t):
    t0 = START['again']
    tc = T['came9'] - 0.45
    if t < tc + 0.12:
        k = ramp(t, t0, t0 + 0.12) * (1 - ramp(t, tc - 0.02, tc + 0.12))
        O = camera(STREET, 520, 1100, 1.3) * (1 - k) + UI['months'] * k
        return O, []
    F = STREET.copy()
    x, ph, moving = walk_to(t, tc, tc + 0.9, -160.0, LX)
    base_dy = -abs(math.sin(ph)) * 0.03 * D if moving else 0.0
    legs = walking_legs(floor_base(x, STREET_FLOOR, D) + (0, base_dy), D, STREET_FLOOR, ph) if moving else None
    tt, ta = T['tried9'], T['again9']
    pump = math.sin(math.pi * ramp(t, tt, tt + 0.35))
    wink = t >= ta - 0.03
    ch, pose = lustig_with_sign(t, x, 'wink' if wink else 'sly', up=pump, legs=legs, base_dy=base_dy, lean=4 if moving else 0,
                                pop=0.08 * (1 - ease_out(ramp(t, ta, ta + 0.3))) * wink, tilt=2 * math.sin(2 * math.pi * 0.4 * t) + 4 * wink)
    ch.draw(F, pose)
    if wink:
        hd = head_at(ch, pose['base'])
        spark(F, [(hd[0] + 210, hd[1] - 120), (hd[0] + 260, hd[1] + 40)], t, size=28, k=ramp(t, ta, ta + 0.2), seed=4)
    v = view(t, tc, [(tc, (520.0, 1100.0, 1.3)), (START['police'], (520.0, 1080.0, 1.36))])
    return camera(F, *v), []


def shot_police(t):
    t0, tpol = START['police'], T['police']
    F = STREET.copy()
    # The gendarme, who blows his whistle on "police"
    cop = CAST['cop']
    dc = cop.D
    bc = floor_base(1070, STREET_FLOOR, dc)
    nc = cop.place(bc)
    blow = t >= tpol - 0.08
    hc = head_at(cop, bc)
    pose_c = {'base': bc, 'breath': breath(t), 'face': 'whistle' if blow else 'focused', 'blink': blinking(t, [t0 + 0.7]), 'toe': -1,
              'legs': standing_legs(bc, dc, STREET_FLOOR),
              'arms': {'l': dict(to=nc + ((-0.62 if blow else -0.4) * dc, (-0.45 if blow else 0.95) * dc), bend=(-1, 0.3 if blow else 0.2),
                                 hand="open" if blow else "fist", ang=math.radians(-100) if blow else None, side=1),
                       'r': dict(to=nc + (0.3 * dc, 0.82 * dc), bend=(1, -0.4), hand="fist", ang=math.radians(100), side=-1)},
              'pop': 0.07 * (1 - ease_out(ramp(t, tpol, tpol + 0.3))) * blow}
    cop.draw(F, pose_c)
    if blow:
        mouth = hc + (-0.2 * dc, 0.16 * dc)
        prop(F, 'whistle', mouth + (-0.13 * dc, 0.0), 0.75, 8, sx=-1.0)
        flick = int(t * 12) % 2
        ink = cast.Ink()
        for k, a in enumerate((-2.5, -3.0, 2.8)):
            r0, r1 = 90 + 12 * flick, 140 + 12 * flick
            w = mouth + (-0.2 * dc, 0.0)
            ink.line([(w[0] + r0 * math.cos(a), w[1] + r0 * math.sin(a)), (w[0] + r1 * math.cos(a), w[1] + r1 * math.sin(a))], 7)
        ink.draw(F)
    # The buyer runs to him and points back the way he came
    by = CAST['buyer']
    db = by.D
    x, ph, moving = walk_to(t, t0, tpol - 0.2, 200.0, 610.0)
    ph *= 1.7
    bdy = -abs(math.sin(ph)) * 0.05 * db if moving else 0.0
    bb = floor_base(x, STREET_FLOOR, db) + (0, bdy)
    nb = by.place(bb, 9 if moving else 0)
    swing = math.sin(ph)
    if moving:
        arms_b = {'l': dict(to=nb + (-0.3 * db - 0.25 * db * swing, 0.7 * db), bend=(-1, 0.4), hand="fist"),
                  'r': dict(to=nb + (0.3 * db + 0.25 * db * swing, 0.7 * db), bend=(1, 0.4), hand="fist", side=-1)}
    else:
        arms_b = {'l': dict(to=nb + (-0.9 * db, 0.1 * db), bend=(-0.2, 1), hand="point", side=1),
                  'r': dict(to=nb + (0.4 * db, 0.95 * db), bend=(1, 0.2), hand="fist", side=-1)}
    pose_b = {'base': bb, 'lean': 9 if moving else 0, 'breath': breath(t, 1), 'face': 'panic', 'tilt': 3 * math.sin(2 * math.pi * 3 * t),
              'legs': walking_legs(bb, db, STREET_FLOOR, ph, stride=0.42) if moving else standing_legs(bb, db, STREET_FLOOR), 'arms': arms_b}
    by.draw(F, pose_b)
    v = view(t, t0, [(t0, (760.0, 1360.0, 1.2)), (START['ship'], (780.0, 1340.0, 1.26))])
    return camera(F, *v), []


SMOKE = [START['ship'] - 1.2 + 0.11 * k for k in range(32)]


def shot_ship(t):
    t0 = START['ship']
    F = SEA.copy()
    # A big liner steaming in from the left, with Lustig leaning on the rail at the bow (his legs hidden by the hull)
    u = ease_out(ramp(t, t0 - 0.2, START['cell'] + 0.5))
    sx_ = -560 + 900 * u
    bob = math.sin(2 * math.pi * 0.7 * t)
    sang = 1.0 * bob
    wl = np.array((sx_, 1800.0 + 6 * math.sin(2 * math.pi * 0.7 * t + 1)))
    sc = 1.3
    c, s = math.cos(math.radians(sang)), math.sin(math.radians(sang))

    def on_ship(x, y):
        d = (np.array((x, y)) - (600, 440)) * sc
        return wl + (c * d[0] - s * d[1], s * d[0] + c * d[1])

    for tk in SMOKE:
        if 0 <= t - tk < 1.3:
            dt = t - tk
            for fx in (430, 630):
                p = on_ship(fx, 50) + (-220 * dt - 80 * dt * dt, -190 * dt)
                puff(F, p, 26 + 48 * dt, (0.86, 0.85, 0.83), 0.75 * (1 - dt / 1.3))
    lc = CAST['lustig_small']
    deck = on_ship(1010, 284)
    base = deck + (0, 0.1 * lc.D)
    neck = lc.place(base)
    wave = math.sin(2 * math.pi * 3.0 * t)
    pose = {'base': base, 'breath': breath(t), 'face': 'sly', 'tilt': 4 * wave,
            'arms': {'l': dict(to=neck + (-0.45 * lc.D, 0.8 * lc.D), bend=(-1, 0.2), hand="fist"),
                     'r': dict(to=neck + (0.8 * lc.D + 0.1 * lc.D * wave, -0.72 * lc.D), bend=(1, 0.3), hand="open", ang=math.radians(-70 + 25 * wave),
                               side=-1)}}
    lc.draw(F, pose)
    prop(F, 'ship', wl, sc, sang, anchor=(1200, 880))
    v = view(t, t0, [(t0, (648.0, 1500.0, 1.08)), (START['cell'], (680.0, 1500.0, 1.12))])

    def ui(O):
        if t >= T['america'] - 0.05:
            UI['america'].draw(O, 540, 240, scale=back(ramp(t, T['america'] - 0.05, T['america'] + 0.2)))
    return camera(F, *v), [ui]


BILLS = [(T['printing'] - 0.3 + 0.11 * k, 160 + (k * 271) % 900, (k * 67) % 360) for k in range(10)]


def shot_cell(t):
    t0 = START['cell']
    F = CELL.copy()
    ch = CAST['lustig_cell']
    base = np.array((430.0, CELL_SEAT - 100))
    neck = ch.place(base)
    pose = {'base': base, 'breath': breath(t), 'face': 'grumpy', 'blink': blinking(t, [t0 + 1.2]), 'tilt': -3 + 2 * math.sin(2 * math.pi * 0.3 * t),
            'legs': seated_legs(base, D, 1860),
            'arms': {'l': dict(to=neck + (-0.3 * D, 1.1 * D), bend=(-1, 0.2), hand="fist", ang=math.radians(80), side=1),
                     'r': dict(to=neck + (0.3 * D, 1.1 * D), bend=(1, 0.2), hand="fist", ang=math.radians(100), side=-1)}}
    ch.draw(F, pose)
    for ts, x, rot in BILLS:
        if t >= ts:
            dt = t - ts
            y = 220 + 820 * dt
            prop(F, 'banknote', (x + 60 * math.sin(dt * 4 + rot), y), 0.75, rot * 0.2 - 20 + 30 * math.sin(dt * 3 + rot))
    v = view(t, t0, [(t0, (560.0, 1300.0, 1.15)), (START['cert'], (560.0, 1280.0, 1.2))])

    def ui(O):
        if t >= T['alcatraz'] - 0.05:
            UI['alcatraz'].draw(O, 540, 240, scale=back(ramp(t, T['alcatraz'] - 0.05, T['alcatraz'] + 0.2)))
    return camera(F, *v), [ui]


OCC = "Apprentice salesman"
_occ_font = ImageFont.truetype(TYPE_F, 64)   # 32 px on the certificate, so the words fit the line


def _typed(n):
    im = Image.new('RGBA', (1100, 120), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4, 60), OCC[:n], font=_occ_font, fill=(30, 26, 23, 255), anchor="lm")
    a = np.asarray(im).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


TYPED = [_typed(n) for n in range(len(OCC) + 1)]


def shot_cert(t):
    t0 = START['cert']
    O = camera(OFFICE_SOFT, 700, 1300, 1.3)
    slide = ease_out(ramp(t, t0, t0 + 0.45))
    z = keys(t, [(t0, 1.0), (T['listed'] - 0.1, 1.0), (T['job'] + 0.3, 1.42)])
    sc = 1.04 * z
    c = np.array((540.0, 960.0 + 1700 * (1 - slide)))
    ang = -3 + 1.5 * slide
    M = cast.affine((840, 1120), c, ang, 0.5 * sc)
    cast.put(O, PROP['certificate'], M)
    n = int(round(len(OCC) * ramp(t, T['apprentice'] - 0.02, T['salesman_e'] - 0.3)))
    if n > 0:
        p = M @ np.array((380 * 2, 564 * 2, 1.0))
        cast.put(O, TYPED[n], cast.affine((4, 60), p, ang, 0.5 * sc))
    tp = T['salesman_e'] + 0.02
    if t >= tp:
        k = back(ramp(t, tp, tp + 0.3))
        spr = CAST['lustig'].heads['wink']
        cast.put(O, spr, cast.affine(CAST['lustig'].head_anchor, (860, 1720 + 380 * (1 - k)), -10 + 4 * math.sin(2 * math.pi * 0.8 * t), 1.05))
        spark(O, [(700, 1420), (1010, 1500)], t, size=30, k=ramp(t, tp, tp + 0.2), seed=5)
    return O, []


def shot_cta(t):
    t0 = START['cta']
    # The whole street, softened, so the tower stands behind him
    O = camera(STREET_SOFT, 648, 1152, 1.0)
    ch = CAST['lustig_big']
    head = np.array((760.0, 1110.0 + 6 * math.sin(2 * math.pi * 0.45 * t)))
    neck = head - NTH * D_BIG
    rise = ease_out(ramp(t, t0, t0 + 0.35))
    wink = t >= T['bought'] - 0.05
    arms = {'l': dict(to=neck + (-0.8 * D_BIG, (0.15 - 0.45 * rise) * D_BIG), bend=(-1, 0.5), hand="point", side=1),
            'r': hip_hand(neck, D_BIG, 'r')}
    pose = {'base': base_from_head(head, D_BIG), 'breath': breath(t), 'face': 'wink' if wink else 'sly', 'blink': blinking(t, [t0 + 0.8]),
            'lean': -2 * math.sin(2 * math.pi * 0.45 * t), 'tilt': -4 + 3 * math.sin(2 * math.pi * 0.45 * t + 1), 'arms': arms,
            'pop': 0.07 * (1 - ease_out(ramp(t, T['bought'], T['bought'] + 0.3))) * wink}
    ch.draw(O, pose)
    spark(O, [(940, 560), (200, 1100), (980, 1250)], t, size=34, k=0.9, seed=9)

    def ui(O):
        k = back(ramp(t, T['tag'] - 0.05, T['tag'] + 0.25))
        UI['tag'].draw(O, 540, 200, scale=k)
        if t >= T['tag']:
            b = back(ramp(t, T['tag'] + 0.1, T['tag'] + 0.4))
            bob = 10 * math.sin(2 * math.pi * 1.1 * t)
            img = Image.new('RGBA', (440, 200), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            d.rounded_rectangle((10, 10, 430, 150), radius=60, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=6)
            d.polygon([(330, 146), (390, 196), (360, 146)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
            d.ellipse((34, 30, 134, 130), fill=(36, 132, 246, 255))
            d.text((84, 80), "@", font=ImageFont.truetype(NUNITO, 74), fill=(255, 255, 255, 255), anchor="mm")
            d.text((280, 80), "your friend", font=ImageFont.truetype(NUNITO, 46), fill=(30, 22, 17, 255), anchor="mm")
            a = np.asarray(img).astype(np.float32) / 255
            put_rgba(O, np.dstack((a[..., :3] * a[..., 3:], a[..., 3:])), (270, 520 + bob), b, -4)
    return O, [ui]


SHOTS = {'street': shot_street, 'street2': shot_street2, 'paper': shot_paper, 'desk': shot_desk, 'meeting': shot_meeting, 'pitch': shot_pitch,
         'poisson': shot_poisson, 'hint': shot_hint, 'bribe': shot_bribe, 'train': shot_train, 'shame': shot_shame, 'again': shot_again,
         'police': shot_police, 'ship': shot_ship, 'cell': shot_cell, 'cert': shot_cert, 'cta': shot_cta}


# =============== captions ===============
MERGE = {('seven', 'thousand'): "7,000", ('apprentice', 'salesman'): "APPRENTICE SALESMAN"}
HOT = {'1925', 'sold', 'eiffel', 'tower', 'again', 'rusting', 'fortune', 'con', 'victor', 'lustig', 'faked', 'secret', 'scrapping', '7,000',
       'iron', 'andré', 'poisson', 'badly', 'barely', 'paid', 'bribe', 'believe', 'austria', 'cash', 'embarrassed', 'police', 'america',
       'alcatraz', 'fake', 'money', 'tag'}
BIG = {"APPRENTICE SALESMAN"}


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
        disp = disp.replace('...', '').rstrip('.,')
        big = disp in BIG
        # The punchline's big caption waits until the typewriter has finished typing it on the certificate
        caps.append({'text': disp, 's': grp[-1]['e'] - 0.3 if big else grp[0]['s'] - 0.03, 'e': grp[-1]['e'],
                     'hot': any(norm(g['w']) in HOT for g in grp) or disp in HOT, 'big': big})
        i += len(grp)
    for a, b in zip(caps, caps[1:]):
        a['end'] = b['s'] if b['s'] - a['e'] < 0.6 else a['e'] + 0.25
    caps[-1]['end'] = caps[-1]['e'] + 0.8
    for c in caps:
        if c['big']:
            c['end'] = max(c['end'], c['e'] + 1.15)
            c['spr'] = TextSprite(c['text'], NUNITO, 150, fill=YELLOW, stroke_w=10, max_w=1000)
        else:
            c['spr'] = TextSprite(c['text'], NUNITO, 96, fill=YELLOW if c['hot'] else WHITE, stroke_w=8, max_w=960)
    return caps


CAPS = build_captions()


def captions(O, t):
    for c in CAPS:
        if c['s'] <= t < c['end']:
            if c['big']:
                c['spr'].draw(O, OUT_W / 2, 1360, scale=0.7 + 0.3 * back(ramp(t, c['s'], c['s'] + 0.14), 2.4), rot=-4)
            else:
                c['spr'].draw(O, OUT_W / 2, 1344, scale=0.84 + 0.16 * back(ramp(t, c['s'], c['s'] + 0.1)))
            break


# =============== the old-film finish ===============
_r2 = ((_xx - OUT_W / 2) / (OUT_W * 0.62)) ** 2 + ((_yy - OUT_H / 2) / (OUT_H * 0.62)) ** 2
VIGNETTE = (1 - 0.2 * np.clip(_r2, 0, 1.6) ** 1.5)[..., None].astype(np.float32)
_grng = np.random.default_rng(5)
GRAIN = [cv2.GaussianBlur(_grng.standard_normal((OUT_H, OUT_W)).astype(np.float32), (0, 0), 0.8)[..., None] for _ in range(6)]
SEPIA = np.array([1.06, 0.97, 0.8], np.float32)
WARM = np.array([1.03, 1.0, 0.95], np.float32)


def film(O, t):
    """A warm 1920s look: a little sepia, a soft vignette and fine moving grain (no gate weave or flicker)."""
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
