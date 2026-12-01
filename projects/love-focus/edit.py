"""Falling in love makes it harder to focus: the Zaxschool science short, rendered frame by frame (1080x1920, 30 fps).

Jax has just started dating the girl at the next desk, and he can't keep his eyes (now hearts) off her. Every frame is
composited from Jax's classroom and the chalkboard (shared with projects/all-nighter), the painted props (art.py) and
the painted cast (lib/cast.py with lib/paintman.py: heart eyes, a shy blush, her bob with bangs), posed for that
instant: floating hearts, a focus meter draining, the Leiden study on the board with 43 chalk hearts, headphones and
music notes, a thought bubble, a Stroop test on the laptop, a wrong answer and a buzzer, a falling chalk line, a brain
energy bar and the share call to action. Shots and captions follow the narration's word timings (words.json from
voice.py, via cues.py). Each frame gets handpaint's grade, then the captions and on-screen graphics go on top.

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
from livepic import FPS, OUT_H, OUT_W, TextSprite, back, camera, ease, ease_in, ease_out, keys, ramp, sparkle, to_u8  # noqa: E402
from cues import CUTS, END, START, T, WORDS, norm  # noqa: E402

P = lambda *a: os.path.join(HERE, *a)  # noqa: E731
FONTS = os.path.join(ROOT, 'assets', 'fonts')
NUNITO, CHALK_FONT, ANTON = (os.path.join(FONTS, f) for f in ('Nunito-Black.ttf', 'PatrickHand.ttf', 'Anton-Regular.ttf'))
INK = cast.INK
D, D_BIG, D_SCI = 380, 560, 300
JAX = dict(hat="hair", top_col="#3f6b45")
GIRL = dict(hat="hair:long", hat_col="#5a3524", top_col="#c8607e")
SCI = dict(hat=None, specs=True, outfit="labcoat")
# From projects/all-nighter/art.py: the classroom's desks and the chalkboard's writing surface
DESK_Y = 1470
BX0, BY0, BX1, BY1 = 128, 452, 1168, 1268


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


ROOM, ROOM_FG = load16('classroom_bg.png'), load16('classroom_fg.png', True)
BOARD = load16('board_bg.png')
PROP = {n: load16(n + '.png', True) for n in ('laptop', 'clipboard', 'pencil', 'headphones', 'heart', 'note', 'bubble', 'bubble_dot')}
SH, SW = ROOM.shape[:2]
# The classroom softened (and warmed toward pink) for the close-ups
ROOM_SOFT = cv2.GaussianBlur(over(ROOM.copy(), ROOM_FG), (0, 0), 14) * np.array([1.0, 0.9, 0.93], np.float32)


def prop(F, name, pos, scale=1.0, ang=0.0, anchor=None, opacity=1.0, tint=None, sx=1.0, sy=1.0):
    """Places a prop (saved at 2x) with its anchor (in the prop's 2x pixels, default its centre) at pos."""
    if abs(scale * sx) < 0.02 or abs(scale * sy) < 0.02 or opacity <= 0.01:
        return
    spr = PROP[name]
    a = (spr.shape[1] / 2, spr.shape[0] / 2) if anchor is None else anchor
    cast.put(F, spr, cast.affine(a, pos, ang, 0.5 * scale * sx, 0.5 * scale * sy), opacity=opacity, tint=tint)


# =============== cast ===============
SPECS = {
    'jax': (D, JAX, ['smitten', 'smug', 'shock', 'focused', 'neutral', 'shy'], 0.55),
    'girl': (D, GIRL, ['neutral', 'shy', 'smitten', 'fresh'], -0.45),
    'jax_big': (D_BIG, JAX, ['fresh', 'smitten'], 0.35),
    'sci': (D_SCI, SCI, ['focused'], -0.45),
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
    """The hip point for a character whose head centre should sit at `head`."""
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


def desk_arms(head, d, side_l=(-0.2, 0.78), side_r=(0.2, 0.78), kinds=("flat", "flat")):
    """Forearms resting on the desk: hands a little in front of the body, elbows pointing down and slightly out."""
    neck = np.asarray(head) - NTH * d
    return {'l': dict(to=neck + (side_l[0] * d, side_l[1] * d), bend=(-0.45, 1), hand=kinds[0], ang=math.radians(-160), side=1),
            'r': dict(to=neck + (side_r[0] * d, side_r[1] * d), bend=(0.45, 1), hand=kinds[1], ang=math.radians(-20), side=-1)}


def chin_hand(head, d, s=1):
    """Dreamy: the elbow on the desk and the chin resting on a fist."""
    return dict(to=np.asarray(head) + (s * 0.12 * d, 0.5 * d), bend=(s * 0.6, 1), hand="fist", ang=math.radians(-90), side=-s, front=True)


def wave_hand(head, d, t, s=-1, k=1.0):
    """A little wave beside the face (s: the side it's on)."""
    neck = np.asarray(head) - NTH * d
    rest = neck + (s * 0.2 * d, 0.78 * d)
    up = neck + (s * 0.55 * d, -0.35 * d)
    w = 0.25 * math.sin(2 * math.pi * 3.0 * t)
    return dict(to=rest + (up - rest) * k, bend=(s, 0.4), hand="open" if k > 0.4 else "flat",
                ang=(math.radians(-90) + w) if k > 0.4 else math.radians(-160 if s < 0 else -20), side=s, front=k > 0.4)


def spark(F, pts, t, **kw):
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


def float_hearts(F, origin, t, t0=0.0, n=4, rise=420, spread=110, size=0.42, k=1.0, seed=0):
    """Little hearts drifting up from `origin`, swaying and fading, on a loop."""
    for j in range(n):
        u = ((t - t0) * 0.55 + j / n + seed * 0.13) % 1.0
        if t - t0 < u / 0.55:   # don't show a heart before it could have left the origin
            continue
        x = origin[0] + spread * (j / max(1, n - 1) - 0.5) + 30 * math.sin(2 * math.pi * (u * 1.5 + j * 0.3))
        y = origin[1] - rise * u
        a = min(1.0, 5 * u) * (1 - u) * 1.4
        prop(F, 'heart', (x, y), size * (0.7 + 0.5 * u) * (1 + 0.08 * math.sin(2 * math.pi * 2 * t + j)), 10 * math.sin(2 * math.pi * u + j),
             opacity=min(1.0, a) * k)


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


# =============== chalk (as in projects/all-nighter) ===============
CHALK_WHITE, CHALK_PINK, CHALK_RED, CHALK_YELLOW = (0.95, 0.96, 0.92), (1.0, 0.72, 0.78), (1.0, 0.42, 0.4), (1.0, 0.9, 0.5)
_rng = np.random.default_rng(12)


def _chalky(mask, color):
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


def chalk_heart(r, color=CHALK_PINK, width=5):
    u = np.linspace(0, 2 * math.pi, 48)
    hx = 16 * np.sin(u) ** 3
    hy = -(13 * np.cos(u) - 5 * np.cos(2 * u) - 2 * np.cos(3 * u) - np.cos(4 * u)) + 2.5
    pts = np.stack((r + 6 + hx / 16 * r, r + 6 + hy / 16 * r), 1)
    return chalk_lines([pts], int(2 * r + 12), int(2 * r + 14), width, color)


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


CH = {
    'leiden': chalk_text("LEIDEN UNIVERSITY", 96), 'n43': chalk_text("43 STUDENTS", 104, CHALK_YELLOW),
    'dating': chalk_text("together < 6 months", 72, CHALK_PINK), 'heart': chalk_heart(26),
    'title': chalk_text("LOVE  vs  FOCUS", 92), 'focus': np.ascontiguousarray(np.rot90(chalk_text("FOCUS", 64, CHALK_YELLOW))),
    'love': chalk_text("HOW IN LOVE", 60, CHALK_PINK),
    'heart_s': chalk_heart(18, width=4),
}
# The 43 hearts on the board, popping in one after another (9 per row)
HEARTS43 = [(250 + 98 * (k % 9) + (49 if (k // 9) % 2 else 0), 800 + 74 * (k // 9)) for k in range(43)]
# The chart: axes and the falling line, in board coordinates
AX0, AYT, AYB, AXR = 250, 640, 1130, 1060
CH['axes'] = chalk_lines([np.array([(16, 10), (16, AYB - AYT + 16), (AXR - AX0 + 16, AYB - AYT + 16)], float)], AXR - AX0 + 40, AYB - AYT + 40, 8)
LINE_PTS = np.array([(AX0 + 40, AYT + 60), (AX0 + 220, AYT + 120), (AX0 + 420, AYT + 230), (AX0 + 600, AYT + 330), (AX0 + 760, AYB - 50)], float)


def chalk_polyline(F, pts, u, width=9, color=CHALK_RED):
    """A chalk line through pts, drawn on up to fraction u of its length."""
    if u <= 0:
        return
    seg = np.hypot(*np.diff(pts, axis=0).T)
    target = u * seg.sum()
    out, acc = [pts[0]], 0.0
    for p, q, ln in zip(pts[:-1], pts[1:], seg):
        if acc + ln <= target:
            out.append(q)
            acc += ln
        else:
            out.append(p + (q - p) * (target - acc) / ln)
            break
    out = np.array(out)
    x0, y0 = out.min(axis=0) - 20
    spr = chalk_lines([out - (x0, y0)], int(out[:, 0].max() - x0 + 20), int(out[:, 1].max() - y0 + 20), width, color)
    cast.put(F, spr, cast.affine((0, 0), (x0, y0)))


# =============== on-screen graphics (drawn after the grade) ===============
YELLOW, PINK, RED, WHITE = (255, 214, 72), (255, 120, 160), (255, 98, 80), (255, 255, 255)


def pill(text, bg, fg=WHITE, size=58):
    return TextSprite.pill(text, NUNITO, size, bg=bg, fg=fg)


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
    """The call to action: a share arrow in a blue circle and "Send this to them"."""
    img = Image.new('RGBA', (560, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, 550, 150), radius=60, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=6)
    d.polygon([(420, 146), (480, 196), (450, 146)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.ellipse((34, 30, 134, 130), fill=(36, 132, 246, 255))
    # The share arrow: a curved shaft up and to the right, with an arrowhead
    d.arc((56, 62, 124, 146), 200, 285, fill=(255, 255, 255, 255), width=11)
    d.polygon([(100, 46), (124, 66), (98, 86)], fill=(255, 255, 255, 255))
    d.text((340, 80), "Send this to them", font=ImageFont.truetype(NUNITO, 44), fill=(30, 22, 17, 255), anchor="mm")
    return rgba_img(img)


UI = {
    'science': pill("SCIENTISTS TESTED IT", (46, 98, 196)),
    'cite': TextSprite("van Steenbergen et al., Motivation and Emotion (2014)", NUNITO, 30, fill=(235, 235, 235), stroke_w=4, shadow=0.4),
    'blue': speech("BLUE!", 92, tail=-1), 'jax': speech("JAX!!", 96, tail=-1),
    'know': pill("KNOW SOMEONE LIKE THIS?", (229, 57, 53), size=58), 'share': share_bubble(),
    'think': TextSprite("thinking about her", NUNITO, 44, fill=PINK, stroke_w=6), 'else': TextSprite("everything else", NUNITO, 40, fill=(220, 220, 225), stroke_w=6),
    'energy': TextSprite("BRAIN ENERGY", NUNITO, 60, fill=WHITE, stroke_w=8),
}


def focus_meter(O, cx, cy, level, k=1.0):
    """A FOCUS bar over Jax's head; level 0..1, going from green to red as it drains."""
    if k <= 0.01:
        return
    w, h = int(380 * k), int(64 * k)
    if w < 20:
        return
    img = Image.new('RGBA', (w + 20, h + 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text(((w + 20) / 2, 26 * k), "FOCUS", font=ImageFont.truetype(NUNITO, max(10, int(40 * k))), fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=max(1, int(6 * k)), stroke_fill=(30, 22, 17, 255))
    y0 = int(52 * k)
    d.rounded_rectangle((10, y0, w + 10, y0 + h), radius=h // 2, fill=(40, 40, 46, 230), outline=(30, 22, 17, 255), width=max(2, int(6 * k)))
    col = (int(80 + 175 * (1 - level)), int(200 * level + 40), 70, 255)
    fw = int((w - 16 * k) * level)
    if fw > h // 2:
        d.rounded_rectangle((10 + 8 * k, y0 + 8 * k, 10 + 8 * k + fw, y0 + h - 8 * k), radius=max(1, h // 2 - 8), fill=col)
    put_rgba(O, rgba_img(img), (cx, cy))


def energy_bar(O, t):
    """BRAIN ENERGY: the pink share (thinking about her) grows to 90%, everything else shrinks to 10%."""
    u = ease(ramp(t, T['spends'] - 0.1, T['energy'] + 0.6))
    share = 0.5 + 0.4 * u
    x0, x1, y0, y1 = 110, 970, 1560, 1650
    img = Image.new('RGBA', (OUT_W, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0 - 8, 52, x1 + 8, 52 + (y1 - y0) + 16), radius=56, fill=(30, 22, 17, 255))
    d.rounded_rectangle((x0, 60, x1, 60 + (y1 - y0)), radius=48, fill=(190, 190, 198, 255))
    xm = x0 + int((x1 - x0) * share)
    d.rounded_rectangle((x0, 60, xm, 60 + (y1 - y0)), radius=48, fill=(236, 84, 128, 255))
    d.text(((x0 + xm) / 2, 60 + (y1 - y0) / 2), f"{int(round(share * 100))}%", font=ImageFont.truetype(NUNITO, 56), fill=(255, 255, 255, 255),
           anchor="mm", stroke_width=5, stroke_fill=(30, 22, 17, 255))
    d.text(((xm + x1) / 2, 60 + (y1 - y0) / 2), f"{int(round((1 - share) * 100))}%", font=ImageFont.truetype(NUNITO, 40), fill=(60, 60, 66, 255),
           anchor="mm")
    put_rgba(O, rgba_img(img), (OUT_W / 2, y0 + 70))
    UI['energy'].draw(O, OUT_W / 2, y0 - 30)
    UI['think'].draw(O, 330, y1 + 110, opacity=ramp(t, T['spends'], T['spends'] + 0.3))
    UI['else'].draw(O, 860, y1 + 110, opacity=ramp(t, T['spends'], T['spends'] + 0.3))


# =============== shots ===============
JAX_HEAD, GIRL_HEAD = np.array((392.0, 1030.0)), np.array((930.0, 1030.0))
ROOM_DESK = DESK_Y + 8


def seated(ch, head, t, face, arms, phase=0.0, **kw):
    return dict({'base': base_from_head(head, ch.D), 'breath': breath(t, phase), 'face': face, 'arms': arms}, **kw)


def classroom(t, jax_face, girl_face, jax_arms=None, girl_arms=None, jax_kw=None, girl_kw=None):
    """Jax and her at their desks, drawn behind the front desks with their forearms on top."""
    F = ROOM.copy()
    jax, girl = CAST['jax'], CAST['girl']
    jp = seated(jax, JAX_HEAD, t, jax_face, jax_arms or desk_arms(JAX_HEAD, D), 0.0, **(jax_kw or {}))
    gp = seated(girl, GIRL_HEAD, t, girl_face, girl_arms or desk_arms(GIRL_HEAD, D), 1.3, **(girl_kw or {}))
    for ch, pose in ((jax, jp), (girl, gp)):
        ch.draw(F, pose, phase='back')
    over(F, ROOM_FG)
    for ch, pose in ((jax, jp), (girl, gp)):
        ch.draw(F, dict(pose, desk_y=ROOM_DESK), phase='front')
    return F


def shot_hook(t):
    t0 = START['hook']
    look = ease_out(ramp(t, T['focus0'] - 0.1, T['focus0'] + 0.25))   # she notices him and waves
    wave = look * (1 - ease(ramp(t, T['scientists'] + 0.2, T['scientists'] + 0.5)))
    ja = desk_arms(JAX_HEAD, D)
    ja['r'] = chin_hand(JAX_HEAD, D)
    ga = desk_arms(GIRL_HEAD, D)
    if wave > 0:
        ga['l'] = wave_hand(GIRL_HEAD, D, t, -1, wave)
    F = classroom(t, 'smitten', 'shy' if look > 0.5 else 'neutral', ja, ga,
                  dict(tilt=8 + 3 * math.sin(2 * math.pi * 0.5 * t), lean=4, blink=False),
                  dict(tilt=-3 * look + 2 * math.sin(2 * math.pi * 0.4 * t + 1), blink=blinking(t, [1.4])))
    float_hearts(F, JAX_HEAD + (60, -200), t, t0, n=4, k=ramp(t, 0.1, 0.4))
    v = view(t, t0, [(t0, (660.0, 1150.0, 1.12)), (START['study'], (660.0, 1110.0, 1.2))], punch=0.0)

    def ui(O):
        if t >= T['harder'] - 0.3:
            k = back(ramp(t, T['harder'] - 0.3, T['harder'] - 0.05)) * (1 - ramp(t, T['scientists'] - 0.2, T['scientists']))
            level = 1 - 0.97 * ease(ramp(t, T['harder'], T['focus0'] + 0.35))
            p = to_out(JAX_HEAD + (0, -340), v)
            focus_meter(O, p[0], p[1], level, 1.45 * k)
        if t >= T['scientists'] - 0.05:
            UI['science'].draw(O, 540, 300, scale=back(ramp(t, T['scientists'] - 0.05, T['scientists'] + 0.2)))
    return camera(F, *v), [ui]


SCI_X, SCI_FLOOR = 1090.0, 2110.0


def shot_study(t):
    t0 = START['study']
    F = BOARD.copy()
    chalk_at(F, CH['leiden'], 648, 560, ramp(t, T['leiden'] - 0.05, T['leiden'] + 0.55))
    chalk_at(F, CH['n43'], 648, 690, ramp(t, T['fortythree'] - 0.05, T['fortythree'] + 0.45))
    for k, (x, y) in enumerate(HEARTS43):
        tk = T['fortythree'] + 0.1 + 0.028 * k
        if t >= tk:
            pop = 1 + 0.4 * (1 - ease_out(ramp(t, tk, tk + 0.18)))
            spr = CH['heart']
            cast.put(F, spr, cast.affine((spr.shape[1] / 2, spr.shape[0] / 2), (x, y), 0.0, pop))
    chalk_at(F, CH['dating'], 648, 1180, ramp(t, T['started1'] - 0.1, T['dating1'] + 0.35))
    # The scientist with his clipboard, pointing at the board on "studied"
    sci = CAST['sci']
    base = np.array((SCI_X, SCI_FLOOR - 1.55 * D_SCI))
    neck = sci.place(base)
    pt = ease_out(ramp(t, T['studied'] - 0.15, T['studied'] + 0.15)) * (1 - ease(ramp(t, T['dating1'], T['dating1'] + 0.3)))
    rest_l, aim_l = neck + (-0.36 * D_SCI, 0.9 * D_SCI), neck + (-0.62 * D_SCI, -0.2 * D_SCI)
    sci.draw(F, {'base': base, 'breath': breath(t, 2.0), 'face': 'focused', 'blink': blinking(t, [t0 + 1.0, t0 + 3.6]),
                 'legs': standing_legs(base, D_SCI, SCI_FLOOR), 'toe': -1,
                 'arms': {'l': dict(to=rest_l + (aim_l - rest_l) * pt, bend=(-0.3, 1), hand="point" if pt > 0.5 else "fist", side=-1, front=pt > 0.05),
                          'r': dict(to=neck + (0.2 * D_SCI, 0.62 * D_SCI), bend=(1, 0.3), hand="hold", ang=math.radians(170), side=1, front=True)},
                 'props': [dict(sprite=PROP['clipboard'], at='r', off=(0.0, 0.0), scale=0.5 * 0.85, anchor=(370, 290), ang=-6)]})
    v = view(t, t0, [(t0, (648.0, 980.0, 1.02)), (START['music'], (660.0, 960.0, 1.1))])
    return camera(F, *v), [lambda O: UI['cite'].draw(O, 540, 1860, opacity=0.85 * ramp(t, t0 + 0.2, t0 + 0.6))]


def big_jax(F, t, head, face, tilt=0.0, lean=0.0, phones=True, blink_at=()):
    ch = CAST['jax_big']
    neck = head - NTH * D_BIG
    arms = {'l': dict(to=neck + (-0.4 * D_BIG, 0.95 * D_BIG), bend=(-1, 0.2), hand="fist"),
            'r': dict(to=neck + (0.4 * D_BIG, 0.95 * D_BIG), bend=(1, 0.2), hand="fist", side=-1)}
    info = ch.draw(F, {'base': base_from_head(head, D_BIG), 'breath': breath(t), 'face': face, 'blink': blinking(t, blink_at), 'tilt': tilt,
                       'lean': lean, 'arms': arms})
    if phones:
        prop(F, 'headphones', info['head'], 1.4, lean + tilt, anchor=(700, 660))
    return info


NOTE_SPOTS = [(-1, 0.0), (1, 0.33), (-1, 0.55), (1, 0.8)]


def shot_music(t):
    t0, tr = START['music'], T['remember'] - 0.1
    F = ROOM_SOFT.copy()
    head = np.array((560.0, 1300.0))
    sway = 5 * math.sin(2 * math.pi * 0.45 * (t - t0))
    dream = t >= tr + 0.15
    info = big_jax(F, t, head + (0, 6 * math.sin(2 * math.pi * 0.9 * t)), 'smitten' if dream else 'fresh', tilt=sway, lean=sway * 0.4)
    hd = info['head']
    # Music notes drifting out of the ear cups
    for j, (side, ph) in enumerate(NOTE_SPOTS):
        u = ((t - t0) * 0.6 + ph) % 1.0
        if t - t0 < 0.15 + 0.2 * j:
            continue
        p = hd + (side * (1.45 * D_BIG / 2 + 120 * u), -60 - 420 * u + 30 * math.sin(2 * math.pi * u * 2 + j))
        prop(F, 'note', p, 0.9 + 0.3 * u, 15 * math.sin(2 * math.pi * u + j), opacity=min(1.0, 5 * u) * (1 - u))
    # The romantic memory: a thought bubble with her in it
    if t >= tr:
        k = back(ramp(t, tr, tr + 0.35))
        bc = np.array((800.0, 520.0))
        prop(F, 'bubble_dot', hd + (210, -330), 0.7 * k)
        prop(F, 'bubble_dot', hd + (290, -440), 1.0 * k)
        prop(F, 'bubble', bc, 1.05 * k)
        girl = CAST['girl']
        cast.put(F, girl.heads['shy'], cast.affine(girl.head_anchor, bc + (0, 30 * k), 3 * math.sin(2 * math.pi * 0.5 * t), 0.85 * k))
        float_hearts(F, bc + (0, -60), t, tr, n=3, rise=260, spread=360, size=0.32, k=k)
    v = view(t, t0, [(t0, (640.0, 1150.0, 1.0)), (START['test'], (650.0, 1120.0, 1.06))])
    return camera(F, *v), []


STROOP = [("BLUE", (232, 52, 52)), ("RED", (60, 170, 80)), ("GREEN", (60, 110, 230)), ("YELLOW", (232, 52, 52))]


def stroop_screen(w, h, t):
    """The laptop: FOCUS TEST, then a colour word in the wrong colour and the instruction."""
    img = Image.new('RGB', (w, h), (16, 22, 44))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w, int(h * 0.15)), fill=(70, 110, 200))
    d.text((int(w * 0.04), int(h * 0.075)), "FOCUS TEST", font=ImageFont.truetype(NUNITO, int(h * 0.1)), fill=(255, 255, 255), anchor="lm")
    if t >= T['say'] - 0.05:
        k = ramp(t, T['say'] - 0.05, T['say'] + 0.25)
        d.text((w / 2, int(h * 0.27)), "Say the COLOR, not the word", font=ImageFont.truetype(NUNITO, int(h * 0.1)),
               fill=(int(16 + 239 * k), int(22 + 233 * k), int(44 + 211 * k)), anchor="mm")
    if t >= T['like3'] - 0.05:
        # One big word; in the beat after the instruction, three more for the viewer to try
        more = ramp(t, T['word3_e'] - 0.1, T['word3_e'] + 0.2)
        if more <= 0:
            word, col = STROOP[0]
            d.text((w / 2, int(h * 0.62)), word, font=ImageFont.truetype(ANTON, int(h * 0.36)), fill=col, anchor="mm")
        else:
            for j, (word, col) in enumerate(STROOP):
                x, y = w * (0.3 if j % 2 == 0 else 0.7), h * (0.5 if j < 2 else 0.78)
                d.text((x, y), word, font=ImageFont.truetype(ANTON, int(h * 0.17)), fill=col, anchor="mm")
    return np.asarray(img).astype(np.float32) / 255


LAPTOP_SCREEN = (96, 56, 804, 484)   # in the laptop prop's design pixels (its PNG is 2x)


def shot_test(t):
    t0 = START['test']
    O = camera(ROOM_SOFT, 700, 1200, 1.25)
    sc = keys(t, [(t0, 1.1), (START['easy'], 1.18)]) * (1 + 0.05 * (1 - ease_out(ramp(t, t0, t0 + 0.4))))
    c = np.array((540.0, 960.0))
    prop(O, 'laptop', c, sc)
    k = 0.5 * sc
    x0, y0 = c[0] + (LAPTOP_SCREEN[0] * 2 - 900) * k, c[1] + (LAPTOP_SCREEN[1] * 2 - 640) * k
    w, h = int((LAPTOP_SCREEN[2] - LAPTOP_SCREEN[0]) * 2 * k), int((LAPTOP_SCREEN[3] - LAPTOP_SCREEN[1]) * 2 * k)
    S = stroop_screen(w, h, t)
    cast.put(O, np.dstack((S, np.ones((h, w, 1), np.float32))), cast.affine((0, 0), (x0, y0)))
    return O, []


def shot_easy(t):
    t0 = START['easy']
    tw = T['right_e'] + 0.02        # she waves, he looks...
    tb = tw + 0.28                  # ...and blurts the word
    tz = tb + 0.2                   # the buzzer
    glance = ease_out(ramp(t, tw, tw + 0.15))
    wrong = t >= tz
    ja = desk_arms(JAX_HEAD, D)
    neck = JAX_HEAD - NTH * D
    if t < tw:   # cracking his knuckles: fists together in front of his chest
        pump = 0.04 * D * math.sin(2 * math.pi * 3 * t)
        ja['l'] = dict(to=neck + (-0.06 * D, 0.55 * D + pump), bend=(-1, 0.6), hand="fist", ang=0.0, side=1, front=True)
        ja['r'] = dict(to=neck + (0.1 * D, 0.55 * D - pump), bend=(1, 0.6), hand="fist", ang=math.pi, side=-1, front=True)
    ga = desk_arms(GIRL_HEAD, D)
    if t >= tw - 0.2:
        ga['l'] = wave_hand(GIRL_HEAD, D, t, -1, ease_out(ramp(t, tw - 0.2, tw)))
    jface = 'shock' if wrong else ('smitten' if glance > 0.5 else 'smug')
    F = classroom(t, jface, 'shy', ja, ga, dict(tilt=-3 + 10 * glance + (4 * math.sin(2 * math.pi * 6 * t) if wrong else 0), blink=blinking(t, [t0 + 0.3]),
                                               pop=0.08 * (1 - ease_out(ramp(t, tz, tz + 0.3))) * wrong),
                  dict(tilt=-4, blink=False))
    if glance > 0.5 and not wrong:
        float_hearts(F, JAX_HEAD + (60, -200), t, tw, n=3)
    if wrong:
        burst(F, JAX_HEAD, t, tz, r0=230, r1=330, n=10, width=7)
    v = view(t, t0, [(t0, (520.0, 1080.0, 1.45)), (tw, (560.0, 1080.0, 1.42)), (START['result'], (600.0, 1080.0, 1.38))])

    def ui(O):
        if tb <= t:
            p = to_out(JAX_HEAD + (150, -330), v)
            put_rgba(O, UI['blue'], p, scale=back(ramp(t, tb, tb + 0.15)), ang=-4)
            if wrong:   # his answer, crossed out
                k = ease_out(ramp(t, tz, tz + 0.12))
                ink = cast.Ink()
                c, r = p + (0, -24), 120 * k
                ink.line([c + (-1.3 * r, -r), c + (1.3 * r, r)], 30)
                ink.line([c + (1.3 * r, -r), c + (-1.3 * r, r)], 30)
                ink.draw(O, color=(0.9, 0.16, 0.14), opacity=0.92)
    return camera(F, *v), [ui]


def shot_result(t):
    t0 = START['result']
    F = BOARD.copy()
    chalk_at(F, CH['title'], 648, 540, ramp(t, t0 + 0.05, t0 + 0.5))
    reveal(F, CH['axes'], AX0 - 16, AYT - 10, ramp(t, t0 + 0.2, t0 + 0.7))
    reveal(F, CH['focus'], AX0 - 82, (AYT + AYB) / 2 - CH['focus'].shape[0] / 2, ramp(t, t0 + 0.4, t0 + 0.8), axis=1)
    chalk_at(F, CH['love'], (AX0 + AXR) / 2 + 60, AYB + 66, ramp(t, T['love5'] - 0.1, T['love5'] + 0.4))
    for j in range(5):   # one to five hearts along the bottom
        tk = T['more'] + 0.12 * j
        if t >= tk:
            for m in range(j + 1):
                spr = CH['heart_s']
                x = AX0 + 90 + 170 * j + (m - j / 2) * 26
                cast.put(F, spr, cast.affine((spr.shape[1] / 2, spr.shape[0] / 2), (x, AYB - 30 - 22 * (m % 2)), 0.0, 0.85))
    chalk_polyline(F, LINE_PTS, ease(ramp(t, T['more'], T['distractions'] + 0.1)), width=10)
    # Jax pops up in the corner when he hears "worse"
    if t >= T['worse'] - 0.05:
        k = back(ramp(t, T['worse'] - 0.05, T['worse'] + 0.25))
        jx = CAST['jax']
        cast.put(F, jx.heads['shock'], cast.affine(jx.head_anchor, (1060, 1500 + 520 * (1 - k)), -8 + 4 * math.sin(2 * math.pi * 0.7 * t), 0.9))
    v = view(t, t0, [(t0, (648.0, 960.0, 1.04)), (T['worse'], (660.0, 940.0, 1.1)), (START['brain'], (680.0, 940.0, 1.16))])
    return camera(F, *v), [lambda O: UI['cite'].draw(O, 540, 1860, opacity=0.85)]


def shot_brain(t):
    t0 = START['brain']
    F = ROOM_SOFT.copy()
    head = np.array((420.0, 1360.0 + 8 * math.sin(2 * math.pi * 0.45 * t)))
    info = big_jax(F, t, head, 'smitten', tilt=6 + 3 * math.sin(2 * math.pi * 0.5 * t), phones=False)
    hd = info['head']
    float_hearts(F, hd + (40, -320), t, t0, n=3, size=0.5)
    tb = T['probably'] - 0.2
    if t >= tb:
        k = back(ramp(t, tb, tb + 0.35))
        grow = 1 + 0.15 * ease(ramp(t, T['thinking'] - 0.1, T['person'] + 0.3))
        bc = np.array((860.0, 650.0))
        prop(F, 'bubble_dot', hd + (250, -330), 0.7 * k)
        prop(F, 'bubble_dot', hd + (340, -450), 1.0 * k)
        prop(F, 'bubble', bc, 0.95 * k * grow)
        girl = CAST['girl']
        face = 'smitten' if t >= T['thinking'] else 'shy'
        cast.put(F, girl.heads[face], cast.affine(girl.head_anchor, bc + (0, 30 * k), 3 * math.sin(2 * math.pi * 0.5 * t), 0.8 * k * grow))
    v = view(t, t0, [(t0, (640.0, 1150.0, 1.0)), (START['class'], (650.0, 1120.0, 1.05))])

    def ui(O):
        if t >= T['brain'] - 0.1:
            energy_bar(O, t)
    return camera(F, *v), [ui]


def shot_class(t):
    t0 = START['class']
    tj = T['class'] - 0.45          # the teacher snaps "JAX!!"
    tr = T['its7'] - 0.05           # the reveal: she's been staring at him too
    snap = tj + 0.1 <= t < tr
    ja = desk_arms(JAX_HEAD, D)
    if t < tj + 0.1 or t >= tr + 0.4:
        ja['r'] = chin_hand(JAX_HEAD, D)
    ga = desk_arms(GIRL_HEAD, D)
    ga['l'] = chin_hand(GIRL_HEAD, D, -1)
    girl_face = 'smitten' if t >= tr else 'shy'
    jax_face = 'shock' if snap else 'smitten'
    F = classroom(t, jax_face, girl_face, ja, ga,
                  dict(tilt=(-2 + 3 * math.sin(2 * math.pi * 7 * t)) if snap else 8 + 3 * math.sin(2 * math.pi * 0.5 * t), lean=0 if snap else 4,
                       pop=0.08 * (1 - ease_out(ramp(t, tj + 0.1, tj + 0.4))) * snap),
                  dict(tilt=-8 - 3 * math.sin(2 * math.pi * 0.5 * t + 1), lean=-4 if t >= tr else 0,
                       pop=0.07 * (1 - ease_out(ramp(t, tr, tr + 0.3))) * (t >= tr)))
    if not snap:
        float_hearts(F, JAX_HEAD + (60, -200), t, t0, n=3)
    if t >= tr:
        float_hearts(F, GIRL_HEAD + (-60, -200), t, tr, n=3, seed=3)
        spark(F, [(660, 760), (560, 900), (760, 880)], t, size=30, k=0.9 * ramp(t, tr, tr + 0.3), seed=5)
    # His pencil rolls off the desk at the start
    if t < t0 + 0.9:
        u = ramp(t, t0 + 0.1, t0 + 0.8)
        prop(F, 'pencil', (470 + 120 * u, DESK_Y - 10 + 900 * u * u), 0.55, 90 + 300 * u, opacity=1 - ramp(t, t0 + 0.6, t0 + 0.8))
    v = view(t, t0, [(t0, (660.0, 1150.0, 1.12)), (tr - 0.2, (660.0, 1130.0, 1.16)), (START['cta'], (660.0, 1110.0, 1.22))])

    def ui(O):
        if tj <= t < tr + 0.2:
            put_rgba(O, UI['jax'], (230, 520), scale=back(ramp(t, tj, tj + 0.15)), ang=-6, opacity=1 - ramp(t, tr, tr + 0.2))
    return camera(F, *v), [ui]


def shot_cta(t):
    t0 = START['cta']
    ja, ga = desk_arms(JAX_HEAD, D), desk_arms(GIRL_HEAD, D)
    ja['r'] = chin_hand(JAX_HEAD, D)
    ga['l'] = chin_hand(GIRL_HEAD, D, -1)
    F = classroom(t, 'smitten', 'smitten', ja, ga, dict(tilt=8 + 3 * math.sin(2 * math.pi * 0.5 * t), lean=4),
                  dict(tilt=-8 - 3 * math.sin(2 * math.pi * 0.5 * t + 1), lean=-4))
    float_hearts(F, JAX_HEAD + (80, -200), t, t0 - 2, n=3)
    float_hearts(F, GIRL_HEAD + (-80, -200), t, t0 - 2, n=3, seed=3)
    float_hearts(F, (660, 700), t, t0 - 2, n=3, size=0.6, spread=200, rise=380, seed=5)
    v = view(t, t0, [(t0, (660.0, 1080.0, 1.28)), (END, (660.0, 1060.0, 1.36))])

    def ui(O):
        UI['know'].draw(O, 540, 230, scale=back(ramp(t, T['know'] - 0.05, T['know'] + 0.25)))
        if t >= T['send'] - 0.05:
            b = back(ramp(t, T['send'] - 0.05, T['send'] + 0.25))
            put_rgba(O, UI['share'], (540, 440 + 10 * math.sin(2 * math.pi * 1.1 * t)), 1.3 * b, -3)
    return camera(F, *v), [ui]


SHOTS = {'hook': shot_hook, 'study': shot_study, 'music': shot_music, 'test': shot_test, 'easy': shot_easy, 'result': shot_result,
         'brain': shot_brain, 'class': shot_class, 'cta': shot_cta}


# =============== captions ===============
MERGE = {('fortythree',): "43"}
HOT = {'love', 'focus', 'scientists', 'leiden', 'university', '43', 'dating', 'romantic', 'music', 'moment', 'color', 'word', 'easy', 'worse',
       'distractions', 'brain', 'energy', 'person', 'class', 'you', 'know', 'send'}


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
        disp = disp.replace('...', '').rstrip('.,:')
        caps.append({'text': disp, 's': grp[0]['s'] - 0.03, 'e': grp[-1]['e'], 'hot': any(norm(g['w']) in HOT for g in grp) or disp in HOT})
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
