"""Australia went to war with emus... and lost: the true-story short (Zaxfacts), rendered frame by frame (1080x1920,
30 fps).

Every frame is composited from the painted sets and props (art.py), the painted cast (lib/cast.py: the major, his two
soldiers and the farmers, in slouch hats and bush hats) and the painted emus (lib/emu.py), posed for that instant: an
emu popping up beside a machine gun, a flock pouring over the horizon, emus munching the wheat and flattening a fence,
the army arriving item by item, the flock splitting up, a jammed Lewis gun at the dam, a truck that can't keep up, a
white flag, a second round that gets called off and an emu squad in slouch hats. Shots, actions and captions follow
the narration's word timings (words.json from voice.py, via cues.py). Each finished frame gets handpaint's grade and
the channel's warm old-film finish (sepia, vignette, grain), then the captions and on-screen graphics go on top.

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
import emu as emulib  # noqa: E402
from art import FLOOR, HORIZON, font  # noqa: E402
from livepic import FPS, OUT_H, OUT_W, TextSprite, back, camera, ease, ease_in, ease_out, keys, ramp, sparkle, to_u8  # noqa: E402
from cues import CUTS, END, START, T, WORDS, norm  # noqa: E402

P = lambda *a: os.path.join(HERE, *a)  # noqa: E731
NUNITO = os.path.join(ROOT, 'assets', 'fonts', 'Nunito-Black.ttf')
ANTON = os.path.join(ROOT, 'assets', 'fonts', 'Anton-Regular.ttf')
SERIF_B = font('georgiab.ttf')
SERIF_BI = font('georgiaz.ttf')
INK = cast.INK
D, D_M, D_S = 380, 300, 270
NTH = np.array(cast.Character.NECK_TO_HEAD)
KHAKI_HAT, KHAKI = "#8a7350", "#8a7a52"
MAJOR = dict(hat="slouch", hat_col=KHAKI_HAT, outfit="tunic", top_col=KHAKI, mustache="brush")
SGT = dict(hat="slouch", hat_col=KHAKI_HAT, outfit="tunic", top_col=KHAKI)
GUNNER = dict(hat="slouch", hat_col="#7a6646", outfit="tunic", top_col="#7f7350", mustache="pencil")
FARMER1 = dict(hat="bush", hat_col="#6a4a2e", outfit="work", top_col="#7d9cc0", mustache="brush")
FARMER2 = dict(hat="bush", hat_col="#8a6a3e", outfit="work", top_col="#b5655a")
FARMER3 = dict(hat="bush", hat_col="#5a4a3a", outfit="work", top_col="#8aa070", mustache="pencil")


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


PADDOCK, PADDOCK_FG = load16('paddock_bg.png'), load16('paddock_fg.png', True)
DAM, DAM_FG = load16('dam_bg.png'), load16('dam_fg.png', True)
TRACK = load16('track_bg.png')
PROP = {n: load16(n + '.png', True) for n in ('lewis_gun', 'tripod', 'crate', 'truck', 'wheel', 'sign', 'fence_panel', 'slouch_hat',
                                             'white_flag')}
STRIP = cv2.resize(load16('track_strip.png', True), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)   # at 1x: it is big
SH, SW = PADDOCK.shape[:2]
PADDOCK_SOFT = cv2.GaussianBlur(over(PADDOCK.copy(), PADDOCK_FG), (0, 0), 12) * 0.92


def prop(F, name, pos, scale=1.0, ang=0.0, anchor=None, opacity=1.0, tint=None, sx=1.0, sy=1.0):
    """Places a prop (saved at 2x) with its anchor (in the prop's 2x pixels, default its centre) at pos."""
    if abs(scale * sx) < 0.02 or abs(scale * sy) < 0.02:
        return
    spr = PROP[name]
    a = (spr.shape[1] / 2, spr.shape[0] / 2) if anchor is None else anchor
    cast.put(F, spr, cast.affine(a, pos, ang, 0.5 * scale * sx, 0.5 * scale * sy), opacity=opacity, tint=tint)


# =============== cast ===============
# name: (D, look, faces, turn) for people, ('emu', E, seed) for emus
SPECS = {
    'sgt': (D, SGT, ['focused', 'shock', 'panic'], 0.55),
    'major': (D, MAJOR, ['sly', 'shock', 'starry', 'focused'], 0.5),
    'farmer': (D, FARMER1, ['fresh', 'focused'], 0.35),
    'farmer1_m': (D_M, FARMER1, ['grumpy', 'shock'], 0.2),
    'farmer2_m': (D_M, FARMER2, ['grumpy', 'panic'], 0.45),
    'farmer3_m': (D_M, FARMER3, ['grumpy', 'panic'], -0.45),
    'major_m': (D_M, MAJOR, ['focused', 'smug', 'pout'], 0.3),
    'sgt_m': (D_S, SGT, ['focused', 'pout'], 0.45),
    'gunner_m': (D_S, GUNNER, ['focused', 'pout'], 0.45),
    'major_l': (D_M, MAJOR, ['pout', 'grumpy'], -0.5),
    'sgt_l': (D_S, SGT, ['pout'], -0.5),
    'gunner_l': (D_S, GUNNER, ['pout'], -0.5),
    'sgt_s': (100, SGT, ['focused', 'panic'], 0.55),
    'emu_big': ('emu', 420, 1),
    'emu': ('emu', 260, 2),
    'emu_s': ('emu', 110, 3),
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
        if spec[0] == 'emu':
            obj = emulib.Emu(spec[1], seed=spec[2])
        else:
            obj = cast.Character(spec[0], spec[1], spec[2], turn=spec[3])
        with open(path, 'wb') as f:
            pickle.dump((key, obj), f)
        c[name] = obj
    return c


CAST = build_cast()


def breath(t, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.3 + phase)


def blinking(t, times):
    return any(0 <= t - b < 0.11 for b in times)


def floor_base(x, floor, d):
    return np.array((float(x), floor - 1.55 * d))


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


def walking_legs(base, d, floor, phase, stride=0.3, dirn=1, lift=0.12):
    """A walk toward dirn (+1 right, -1 left); a long stride makes it a run, a big lift a march."""
    b = np.asarray(base, float)
    legs = {}
    for side, off in (('l', 0.0), ('r', math.pi)):
        s = math.sin(phase + off)
        up = max(0.0, math.cos(phase + off)) * lift * d
        ankle = (b[0] + dirn * stride * d * s, floor - 0.07 * d - up)
        knee = (b[0] + dirn * (0.5 * stride * d * s + 0.07 * d), b[1] + 0.74 * d - 0.6 * up)
        legs[side] = (b + ((-0.05 if side == 'l' else 0.05) * d, 0), knee, ankle)
    return legs


def hanging_arms(ch, base, lean=0.0, sway=0.0, kind="fist"):
    neck = ch.place(base, lean)
    d = ch.D
    return {'l': dict(to=neck + (-0.4 * d + sway, 0.95 * d), bend=(-1, 0.2), hand=kind),
            'r': dict(to=neck + (0.4 * d - sway, 0.95 * d), bend=(1, 0.2), hand=kind, side=-1)}


def hip_hand(neck, d, side='l'):
    """A fist on the hip, elbow out."""
    k = -1 if side == 'l' else 1
    return dict(to=neck + (k * 0.3 * d, 0.82 * d), bend=(k, -0.4), hand="fist", ang=math.pi / 2 - k * 1.2, side=-k)


def salute(hd, d, s=1):
    """The right hand flat at the brim of the hat (s: which way the character faces)."""
    return dict(to=hd + (s * 0.33 * d, -0.2 * d), bend=(s, 0.45), hand="flat", ang=math.radians(-172 if s > 0 else -8), side=-s, front=True)


def lerp_arm(a, b, k):
    out = dict(b if k > 0.5 else a)
    out['to'] = np.asarray(a['to'], float) + (np.asarray(b['to'], float) - np.asarray(a['to'], float)) * k
    return out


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
DUST = (0.86, 0.66, 0.48)


def puff(F, c, r, color, opacity):
    if opacity <= 0.01:
        return
    spr = PUFF * np.array([*color, 1.0], np.float32)
    cast.put(F, spr, cast.affine((48, 48), c, 0.0, r / 34.0), opacity=opacity)


def kick_dust(F, feet, t, seed, k=1.0, s=1, size=26):
    """A little trail of dust behind running feet."""
    for j in range(3):
        ph = (t * 3.2 + j / 3 + seed * 0.37) % 1.0
        puff(F, (feet[0] - s * (20 + 90 * ph) * k, feet[1] - 8 - 30 * ph * k), size * k * (0.6 + ph), DUST, 0.5 * (1 - ph))


# =============== the Lewis gun ===============
GUN_MOUNT = np.array((255.0, 168.0))   # design px of the gun prop
GUN_GRIP, GUN_BODY = np.array((128.0, 150.0)), np.array((232.0, 112.0))
GUN_BREECH, GUN_MUZZLE = np.array((300.0, 126.0)), np.array((540.0, 127.0))


def gun_pt(mount, p, ang=0.0, scale=1.0, flip=1):
    d = (np.asarray(p, float) - GUN_MOUNT) * scale * np.array((flip, 1.0))
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return np.asarray(mount, float) + (c * d[0] - s * d[1], s * d[0] + c * d[1])


def draw_gun(F, mount, ang=0.0, scale=1.0, floor=None, flip=1):
    """The gun turned by ang (deg) about its mount; with `floor`, standing on its tripod down to that y."""
    if floor is not None:
        sy = (floor - mount[1]) / 866.0
        cast.put(F, PROP['tripod'], cast.affine((400, 48), mount, 0.0, 0.5 * 0.9 * scale, 0.5 * sy))
    cast.put(F, PROP['lewis_gun'], cast.affine(GUN_MOUNT * 2, mount, ang, 0.5 * scale * flip, 0.5 * scale))


# =============== emus ===============
TINTS = [(1.0, 1.0, 1.0), (1.05, 1.0, 0.93), (0.93, 0.92, 0.9), (1.08, 1.04, 0.96), (0.97, 0.94, 0.9)]


def emu_hat(F, info, E, sc, s, lift=0.05, big=1.3):
    """The major's slouch hat on an emu's head."""
    head, ang = info['head'], info['ang']
    k = 0.15 * E * sc / 120 * big
    up = np.array((math.sin(math.radians(ang)), -math.cos(math.radians(ang)))) * lift * E * sc
    prop(F, 'slouch_hat', head + up, k, ang, anchor=(400, 520), sx=s)


def run_bob(run, E, sc):
    return -abs(math.sin(run)) * 0.07 * E * sc


# =============== on-screen graphics (drawn after the grade) ===============
YELLOW, GREEN, RED, WHITE, CREAM = (255, 214, 72), (140, 226, 92), (255, 98, 80), (255, 255, 255), (246, 236, 210)


def pill(text, bg, fg=WHITE, size=58):
    return TextSprite.pill(text, NUNITO, size, bg=bg, fg=fg)


def rgba_img(im):
    a = np.asarray(im).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def scoreboard():
    """EMUS 1 - 0 ARMY on a green board."""
    s = 2
    w, h = 820, 190
    im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8 * s, 8 * s, (w - 8) * s, (h - 8) * s), radius=34 * s, fill=(38, 70, 44, 255), outline=(30, 22, 17, 255), width=8 * s)
    d.rounded_rectangle((22 * s, 22 * s, (w - 22) * s, (h - 22) * s), radius=24 * s, outline=(232, 214, 160, 255), width=3 * s)
    f = ImageFont.truetype(NUNITO, 74 * s)
    d.text((170 * s, 95 * s), "EMUS", font=f, fill=(255, 214, 72, 255), anchor="mm")
    d.text((w / 2 * s, 95 * s), "1 - 0", font=ImageFont.truetype(NUNITO, 92 * s), fill=(255, 255, 255, 255), anchor="mm")
    d.text(((w - 170) * s, 95 * s), "ARMY", font=f, fill=(220, 220, 210, 255), anchor="mm")
    return rgba_img(im.resize((w, h), Image.LANCZOS))


def round_card():
    """A boxing-poster banner: ROUND 2."""
    s = 2
    w, h = 700, 230
    im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(30 * s, 14 * s), ((w - 30) * s, 14 * s), ((w - 6) * s, h / 2 * s), ((w - 30) * s, (h - 14) * s), (30 * s, (h - 14) * s), (6 * s, h / 2 * s)],
              fill=(180, 36, 36, 255), outline=(30, 22, 17, 255), width=8 * s)
    d.line([(44 * s, 34 * s), ((w - 44) * s, 34 * s)], fill=(255, 214, 72, 255), width=5 * s)
    d.line([(44 * s, (h - 34) * s), ((w - 44) * s, (h - 34) * s)], fill=(255, 214, 72, 255), width=5 * s)
    d.text((w / 2 * s, h / 2 * s + 4 * s), "ROUND 2", font=ImageFont.truetype(ANTON, 128 * s), fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=6 * s, stroke_fill=(30, 22, 17, 255))
    return rgba_img(im.resize((w, h), Image.LANCZOS))


QUOTE = ("“If we had a military division with the bullet-carrying capacity of these birds it would face any army in the "
         "world.”")


def quote_card():
    """The major's real words on a cream card."""
    s = 2
    w = 960
    f = ImageFont.truetype(SERIF_B, 44 * s)
    fa = ImageFont.truetype(SERIF_BI, 36 * s)
    words, lines, cur = QUOTE.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if f.getlength(trial) > (w - 110) * s:
            lines.append(cur)
            cur = wd
        else:
            cur = trial
    lines.append(cur)
    lh = 58
    h = 70 + lh * len(lines) + 80
    im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8 * s, 8 * s, (w - 8) * s, (h - 8) * s), radius=22 * s, fill=(246, 236, 210, 255), outline=(30, 22, 17, 255), width=7 * s)
    for k, ln in enumerate(lines):
        d.text((55 * s, (48 + lh * k) * s), ln, font=f, fill=(42, 32, 24, 255))
    d.text(((w - 50) * s, (h - 50) * s), "— Major G.P.W. Meredith, 1932", font=fa, fill=(120, 40, 36, 255), anchor="rm")
    return rgba_img(im.resize((w, h), Image.LANCZOS))


def called_stamp():
    """CALLED OFF, stamped in red ink in a double frame on a pale backing so it reads over the picture."""
    s = 2
    w, h = 760, 250
    im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    red = (200, 34, 32, 255)
    d.rounded_rectangle((6 * s, 6 * s, (w - 6) * s, (h - 6) * s), radius=14 * s, fill=(246, 236, 210, 215), outline=red, width=12 * s)
    d.rounded_rectangle((26 * s, 26 * s, (w - 26) * s, (h - 26) * s), radius=8 * s, outline=red, width=4 * s)
    d.text((w / 2 * s, h / 2 * s + 4 * s), "CALLED OFF", font=ImageFont.truetype(ANTON, 140 * s), fill=red, anchor="mm")
    rgba = np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
    rng = np.random.default_rng(3)   # worn ink
    n = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), 1.4)
    n = (n - n.mean()) / (n.std() + 1e-6)
    ink = (rgba[..., 0] > 0.6) & (rgba[..., 1] < 0.4)
    rgba[..., 3] = np.where(ink, rgba[..., 3] * np.clip(0.95 + 0.25 * n, 0.55, 1.0), rgba[..., 3])
    return np.dstack((rgba[..., :3] * rgba[..., 3:], rgba[..., 3:]))


def at_bubble():
    img = Image.new('RGBA', (440, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, 430, 150), radius=60, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=6)
    d.polygon([(330, 146), (390, 196), (360, 146)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.ellipse((34, 30, 134, 130), fill=(36, 132, 246, 255))
    d.text((84, 80), "@", font=ImageFont.truetype(NUNITO, 74), fill=(255, 255, 255, 255), anchor="mm")
    d.text((280, 80), "your friend", font=ImageFont.truetype(NUNITO, 46), fill=(30, 22, 17, 255), anchor="mm")
    return rgba_img(img)


UI = {
    'title': TextSprite("Western Australia, 1932", SERIF_B, 80, fill=CREAM, stroke=(40, 30, 24), stroke_w=6),
    'score': scoreboard(), 'ww1': pill("AFTER WORLD WAR I", (130, 44, 40)), 'meredith': pill("MAJOR MEREDITH", (96, 84, 50)),
    'jammed': TextSprite("JAMMED!", ANTON, 130, fill=(232, 48, 40), stroke_w=10), 'emus': TextSprite("EMUS", NUNITO, 70, fill=WHITE, stroke_w=8),
    'round': round_card(), 'quote': quote_card(), 'tag': pill("TAG A FRIEND", (229, 57, 53), size=64), 'at': at_bubble(),
    'week': pill("A WEEK LATER", (70, 70, 80), size=50), 'called': called_stamp(),
}


def put_rgba(O, rgba, pos, scale=1.0, ang=0.0, opacity=1.0):
    if abs(scale) < 0.02 or opacity <= 0:
        return
    h, w = rgba.shape[:2]
    cast.put(O, rgba, cast.affine((w / 2, h / 2), pos, ang, scale), opacity=opacity)


_rng = np.random.default_rng(7)
CONFETTI = [dict(x=_rng.uniform(40, 1040), v=_rng.uniform(380, 700), sway=_rng.uniform(20, 60), ph=_rng.uniform(0, 6.3),
                 col=[(1.0, 0.84, 0.28), (0.95, 0.3, 0.3), (0.3, 0.7, 0.95), (0.5, 0.85, 0.4), (1.0, 1.0, 1.0)][k % 5],
                 w=_rng.uniform(14, 22), h=_rng.uniform(8, 12), spin=_rng.uniform(4, 9), delay=_rng.uniform(0, 0.35)) for k in range(46)]


def confetti(O, t, t0):
    if t < t0:
        return
    for c in CONFETTI:
        dt = t - t0 - c['delay']
        if dt <= 0:
            continue
        y = -30 + c['v'] * dt
        if y > OUT_H + 30:
            continue
        x = c['x'] + c['sway'] * math.sin(3 * dt + c['ph'])
        a = c['spin'] * dt + c['ph']
        sq = abs(math.cos(2.3 * dt + c['ph']))
        pts = np.array([(-c['w'] / 2, -c['h'] / 2), (c['w'] / 2, -c['h'] / 2), (c['w'] / 2, c['h'] / 2), (-c['w'] / 2, c['h'] / 2)]) * (1, max(0.2, sq))
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        q = (pts @ R.T + (x, y)) * 8
        cv2.fillPoly(O, [np.round(q).astype(np.int32)], c['col'], cv2.LINE_AA, 3)


_yy, _xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
_SUN_A, _SUN_R = np.arctan2(_yy - 900, _xx - 540), np.hypot(_xx - 540, _yy - 900)


def sunburst(t, c1=(0.9, 0.84, 0.62), c2=(0.78, 0.7, 0.46)):
    m = (0.5 + 0.5 * np.tanh(4 * np.sin(18 * _SUN_A + 0.5 * t)))[..., None]
    O = np.asarray(c1, np.float32) * (1 - m) + np.asarray(c2, np.float32) * m
    O *= (1 - 0.4 * np.clip(_SUN_R / 1300, 0, 1) ** 2)[..., None]
    return O.astype(np.float32)


# =============== shots ===============
GUN_HOOK = np.array((600.0, 1440.0))
SGT_X = 380.0


def shot_hook(t):
    t0, tw = START['hook'], T['won']
    F = PADDOCK.copy()
    ch = CAST['sgt']
    won = t >= tw - 0.05
    base = floor_base(SGT_X, FLOOR, D)
    pose = {'base': base, 'breath': breath(t), 'face': 'shock' if won else 'focused', 'blink': blinking(t, [1.3, 3.2]),
            'tilt': 2 * math.sin(2 * math.pi * 0.4 * t), 'pop': 0.07 * (1 - ease_out(ramp(t, tw, tw + 0.3))) * won,
            'legs': standing_legs(base, D, FLOOR, 0.14),
            'arms': {'l': dict(to=gun_pt(GUN_HOOK, GUN_BODY), bend=(-0.3, 1), hand="hold", ang=math.radians(15), side=1, front=True),
                     'r': dict(to=gun_pt(GUN_HOOK, GUN_GRIP), bend=(0.5, 1), hand="hold", ang=math.radians(75), side=-1, front=True)}}
    ch.draw(F, pose, phase='back')
    draw_gun(F, GUN_HOOK, floor=FLOOR + 30)
    ch.draw(F, pose, phase='front')
    # The emu springs up out of the wheat on "emus", then hops for joy on "won"
    te = T['emus0'] - 0.12
    if t >= te:
        E = 420
        rise = 1300 * (1 - back(ramp(t, te, te + 0.42)))
        hop = 80 * math.sin(math.pi * ramp(t, tw, tw + 0.38)) if won else 0.0
        ground = FLOOR + rise - hop
        CAST['emu_big'].draw(F, dict(hip=(1040, ground - 0.92 * E), ground=ground, s=-1, face='happy' if won else 'smug',
                                     blink=blinking(t, [4.7]), neck=4 * math.sin(2 * math.pi * 0.6 * t) - 6 * (hop / 80), tilt=2 * math.sin(2 * math.pi * 0.5 * t)))
    over(F, PADDOCK_FG)
    v = view(t, t0, [(0.0, (650.0, 1300.0, 1.04)), (T['emus0'] - 0.2, (660.0, 1320.0, 1.1)), (START['farm'], (680.0, 1340.0, 1.18))], punch=0.0)

    def ui(O):
        k = ramp(t, 0.05, 0.35) * (1 - ramp(t, 2.6, 2.85))
        if k > 0:
            UI['title'].draw(O, 540, 210, scale=0.92 + 0.08 * ease_out(ramp(t, 0.05, 0.4)), opacity=k)
        if won:
            put_rgba(O, UI['score'], (540, 260), scale=back(ramp(t, tw - 0.05, tw + 0.25)))
            confetti(O, t, tw - 0.05)
    return camera(F, *v), [ui]


def shot_farm(t):
    t0 = START['farm']
    F = PADDOCK.copy()
    ch = CAST['farmer']
    base = floor_base(470, FLOOR, D)
    neck = ch.place(base)
    hd = head_at(ch, base)
    sal = ease_out(ramp(t, T['veterans'] - 0.15, T['veterans'] + 0.1)) * (1 - ease(ramp(t, T['grow'] - 0.1, T['grow'] + 0.2)))
    pose = {'base': base, 'breath': breath(t), 'face': 'fresh', 'blink': blinking(t, [t0 + 1.1, t0 + 3.9]),
            'tilt': 2 * math.sin(2 * math.pi * 0.4 * t), 'legs': standing_legs(base, D, FLOOR, 0.12),
            'arms': {'l': hip_hand(neck, D, 'l'), 'r': lerp_arm(hip_hand(neck, D, 'r'), salute(hd, D), sal)}}
    ch.draw(F, pose)
    over(F, PADDOCK_FG)
    if t >= T['wheat'] - 0.1:
        spark(F, [(900, 1640), (1150, 1800), (700, 1900), (1040, 1450), (260, 1700)], t, size=30, k=0.9 * ramp(t, T['wheat'] - 0.1, T['wheat'] + 0.2), seed=4)
    v = view(t, t0, [(t0, (520.0, 1200.0, 1.5)), (T['farmland'], (530.0, 1200.0, 1.56)), (T['farmland'] + 1.0, (648.0, 1260.0, 1.08)),
                     (START['invade'], (648.0, 1250.0, 1.05))])

    def ui(O):
        if T['world1'] - 0.1 <= t < T['farmland'] + 0.1:
            k = back(ramp(t, T['world1'] - 0.1, T['world1'] + 0.15))
            UI['ww1'].draw(O, 540, 240, scale=k, opacity=1 - ramp(t, T['farmland'] - 0.1, T['farmland'] + 0.1))
    return camera(F, *v), [ui]


# The flock pouring in over the horizon (small emus), the munchers and the emu that flattens the fence
_r = np.random.default_rng(21)
HORDE = []
for _i in range(52):
    _yf = HORIZON + 14 + _r.uniform(0, 100)
    _dir = 1 if _r.random() < 0.5 else -1
    HORDE.append(dict(ts=T['twenty'] - 0.7 + 2.7 * _i / 52 + _r.uniform(0, 0.15), x=30 + (_i * 337) % 1240, yf=_yf, s=_dir,
                      dx=_dir * _r.uniform(50, 150), ph=_r.uniform(0, 6.3), tint=TINTS[_i % 5]))
HORDE.sort(key=lambda h: h['yf'])
MUNCHERS = [dict(x=150, y=1800, s=1, sc=0.62, ph=0.0, tin=T['showed'] - 0.3), dict(x=640, y=1720, s=-1, sc=0.58, ph=1.7, tin=T['showed']),
            dict(x=360, y=1930, s=-1, sc=0.7, ph=3.1, tin=T['showed'] + 0.2), dict(x=880, y=1880, s=1, sc=0.66, ph=4.4, tin=T['showed'] + 0.35)]


def horde(F, t, t_eat, only_landed=False):
    e = CAST['emu_s']
    for h in HORDE:
        if t < h['ts']:
            continue
        u = ramp(t, h['ts'], h['ts'] + 0.9)
        y = HORIZON + 4 + (h['yf'] - HORIZON - 4) * ease_out(u)
        x = h['x'] + h['dx'] * ease_out(u)
        sc = 0.2 + 0.3 * (y - HORIZON) / 114   # far off: smaller than the fence posts
        if u < 1:
            run = (t - h['ts']) * 15 + h['ph']
            e.draw(F, dict(hip=(x, y - 0.92 * 110 * sc + run_bob(run, 110, sc)), ground=y, s=h['s'], scale=sc, run=run, tilt=12, neck=15,
                           face='happy'), tint=h['tint'])
        else:
            eat = t >= t_eat + 0.3 * math.sin(h['ph'])
            peck = math.sin(2 * math.pi * 1.6 * t + h['ph'])
            e.draw(F, dict(hip=(x, y - 0.92 * 110 * sc), ground=y, s=h['s'], scale=sc, neck=(92 + 10 * peck) if eat else 4 * peck, tilt=10 if eat else 0,
                           face='munch' if eat else 'neutral'), tint=h['tint'])


def munchers(F, t):
    e = CAST['emu']
    for k, m in enumerate(sorted(MUNCHERS, key=lambda m: m['y'])):
        if t < m['tin']:
            continue
        u = ramp(t, m['tin'], m['tin'] + 0.7)
        x = m['x'] - m['s'] * 700 * (1 - ease_out(u))
        sc = m['sc']
        if u < 1:
            run = (t - m['tin']) * 14 + m['ph']
            e.draw(F, dict(hip=(x, m['y'] - 0.92 * 260 * sc + run_bob(run, 260, sc)), ground=m['y'], s=m['s'], scale=sc, run=run, tilt=12, neck=15,
                           face='happy'), tint=TINTS[k + 1])
            kick_dust(F, (x, m['y']), t, k, sc * 1.4, m['s'])
        else:
            peck = math.sin(2 * math.pi * 1.8 * t + m['ph'])
            eat = t >= T['ate'] - 0.15
            e.draw(F, dict(hip=(x, m['y'] - 0.92 * 260 * sc), ground=m['y'], s=m['s'], scale=sc, neck=(96 + 12 * peck) if eat else 6 * peck,
                           tilt=12 if eat else 0, face='munch' if eat and peck > -0.2 else 'neutral', blink=blinking(t, [T['ate'] - 0.5 + k * 0.3])),
                   tint=TINTS[k + 1])
            if eat and peck > 0.7:   # bits of wheat flying
                hd = (x + m['s'] * 0.75 * 260 * sc, m['y'] - 0.3 * 260 * sc)
                ink = cast.Ink()
                for j in range(3):
                    a = -math.pi / 2 + (j - 1) * 0.6 + 0.3 * math.sin(t * 9 + j)
                    ink.line([(hd[0] + 30 * math.cos(a), hd[1] + 30 * math.sin(a)), (hd[0] + 52 * math.cos(a), hd[1] + 52 * math.sin(a))], 5)
                ink.draw(F, color=(0.92, 0.76, 0.36))


PANEL_FOOT = np.array((540.0, 1515.0))   # the fence panel pivots on its right post's foot when it is knocked flat


def fence_panel(F, t, tk):
    fall = 0.0
    if t >= tk:
        u = ramp(t, tk, tk + 0.32)
        fall = 84 * ease_in(u) - (6 * math.sin(math.pi * ramp(t, tk + 0.32, tk + 0.55)) if u >= 1 else 0.0)
    prop(F, 'fence_panel', PANEL_FOOT, 1.0, fall, anchor=(500, 510))


def shot_invade(t):
    t0, tk = START['invade'], T['wrecked'] + 0.08
    F = PADDOCK.copy()
    fence_panel(F, t, tk)
    horde(F, t, T['ate'] - 0.4)
    # The emu that runs through the fence
    if t >= T['wrecked'] - 0.7:
        e, sc = CAST['emu'], 0.72
        x = -200 + (t - (T['wrecked'] - 0.7)) * 1050
        if x < 1500:
            run = t * 16
            e.draw(F, dict(hip=(x, PANEL_FOOT[1] + 6 - 0.92 * 260 * sc + run_bob(run, 260, sc)), ground=PANEL_FOOT[1] + 6, s=1, scale=sc, run=run, tilt=16,
                           neck=12, face='angry'), tint=TINTS[3])
            kick_dust(F, (x, PANEL_FOOT[1] + 6), t, 7, 1.2)
    if t >= tk:
        burst(F, PANEL_FOOT + (-60, -80), t, tk, r0=80, r1=170, n=9, width=7)
        for j in range(4):
            dl = t - tk
            puff(F, PANEL_FOOT + (-40 + 50 * j, -10 - 40 * min(1, dl / 0.5)), 30 + 60 * dl, DUST, 0.65 * (1 - ramp(t, tk + 0.2, tk + 0.9)))
    munchers(F, t)
    over(F, PADDOCK_FG)
    v = view(t, t0, [(t0, (648.0, 1152.0, 1.0)), (T['showed'] + 0.2, (648.0, 1152.0, 1.0)), (T['ate'] - 0.05, (470.0, 1640.0, 1.55)),
                     (T['wrecked'] - 0.3, (470.0, 1600.0, 1.6)), (START['ask'], (480.0, 1590.0, 1.66))], punch=0.0)

    def ui(O):
        tc = T['twenty'] - 0.05
        if tc <= t < T['ate'] - 0.1:
            n = int(round(20000 * ease_out(ramp(t, tc, T['emus2'] + 0.1)) / 50)) * 50
            k = back(ramp(t, tc, tc + 0.2)) * (1 - ramp(t, T['ate'] - 0.3, T['ate'] - 0.1))
            TextSprite(f"{n:,}", ANTON, 150, fill=YELLOW, stroke_w=10).draw(O, 540, 300, scale=k)
            UI['emus'].draw(O, 540, 420, scale=k)
    return camera(F, *v), [ui]


def farmer_pose(t, name, x, sal, face, ph, arm_r=None):
    ch = CAST[name]
    base = floor_base(x, FLOOR, ch.D)
    neck = ch.place(base)
    hd = head_at(ch, base)
    arms = {'l': hip_hand(neck, ch.D, 'l'), 'r': hip_hand(neck, ch.D, 'r')}
    side = 'r' if ch.s > 0 else 'l'   # the salute uses the arm on the side he faces
    arms[side] = lerp_arm(arms[side], salute(hd, ch.D, ch.s), sal)
    if arm_r is not None:
        arms['r'] = arm_r(neck, hd)
    return ch, {'base': base, 'breath': breath(t, ph), 'face': face, 'blink': blinking(t, [START['ask'] + 0.6 + ph, START['ask'] + 3.0 + ph]),
                'tilt': 2 * math.sin(2 * math.pi * 0.45 * t + ph), 'legs': standing_legs(base, ch.D, FLOOR), 'arms': arms}


BACK_EMUS = [(120, HORIZON + 40, 1, 0.55), (330, HORIZON + 70, -1, 0.7), (560, HORIZON + 30, 1, 0.5), (800, HORIZON + 80, -1, 0.75),
             (1000, HORIZON + 45, 1, 0.6), (1220, HORIZON + 60, -1, 0.68)]


def back_emus(F, t, mode='munch'):
    """The emus out in the paddock beyond the fence: munching, watching smugly or laughing."""
    e = CAST['emu_s']
    for k, (x, y, s, sc) in enumerate(BACK_EMUS):
        peck = math.sin(2 * math.pi * 1.5 * t + k)
        if mode == 'laugh':
            hop = 6 * abs(math.sin(2 * math.pi * 2.2 * t + k))
            e.draw(F, dict(hip=(x, y - 0.92 * 110 * sc - hop), ground=y - hop, s=s, scale=sc, neck=-8 + 8 * peck, tilt=-4, face='happy'), tint=TINTS[k % 5])
        elif mode == 'watch':
            e.draw(F, dict(hip=(x, y - 0.92 * 110 * sc), ground=y, s=-1 if x > 700 else 1, scale=sc, neck=3 * peck, face='smug'), tint=TINTS[k % 5])
        else:
            e.draw(F, dict(hip=(x, y - 0.92 * 110 * sc), ground=y, s=s, scale=sc, neck=92 + 10 * peck, tilt=10, face='munch'), tint=TINTS[k % 5])


def shot_ask(t):
    t0, ta = START['ask'], T['asked']
    F = PADDOCK.copy()
    back_emus(F, t)
    sal = ease_out(ramp(t, T['exsoldiers'] - 0.12, T['exsoldiers'] + 0.12)) * (1 - ease(ramp(t, ta - 0.35, ta - 0.1)))
    up = ease_out(ramp(t, ta - 0.08, ta + 0.18))
    pump = 0.5 * math.sin(math.pi * ramp(t, T['machine3'], T['machine3'] + 0.3)) + 0.5 * math.sin(math.pi * ramp(t, T['guns3'], T['guns3'] + 0.3))

    def sign_arm(neck, hd):
        rest = hip_hand(neck, D_M, 'r')
        raised = dict(to=neck + (0.42 * D_M, (-0.55 - 0.12 * pump) * D_M), bend=(1, 0.5), hand="hold", ang=0.0, side=-1, front=True)
        return lerp_arm(rest, raised, up) if up < 1 else raised

    crew = [farmer_pose(t, 'farmer2_m', 220, sal, 'grumpy', 0.4), farmer_pose(t, 'farmer3_m', 1080, sal, 'grumpy', 1.3),
            farmer_pose(t, 'farmer1_m', 600, sal if up == 0 else 0.0, 'shock' if t >= T['machine3'] - 0.05 else 'grumpy', 2.1,
                        arm_r=sign_arm if t >= ta - 0.08 else None)]
    for ch, pose in crew[:2]:
        ch.draw(F, pose)
    ch, pose = crew[2]
    if t >= ta - 0.08:
        sc = 1.15 * back(ramp(t, ta - 0.08, ta + 0.22))
        pose['props'] = [dict(sprite=PROP['sign'], at='r', off=(0.12, 0.0), anchor=(380, 1120), scale=0.5 * sc)]
        pose['pop'] = 0.06 * (1 - ease_out(ramp(t, T['machine3'], T['machine3'] + 0.3))) * (t >= T['machine3'])
    info = ch.draw(F, pose)
    if t >= T['machine3']:
        hand = info['hands']['r']
        burst(F, hand + (0.12 * D_M, -0.95 * D_M), t, T['machine3'], r0=190, r1=260, n=10, width=6)
    over(F, PADDOCK_FG)
    v = view(t, t0, [(t0, (648.0, 1300.0, 1.0)), (START['army'], (648.0, 1300.0, 1.06))])
    return camera(F, *v), []


def drop(t, tk, h=1100.0):
    """Vertical offset of something falling into place at tk (None before it appears), with a little bounce."""
    if t < tk - 0.22:
        return None
    if t < tk:
        return -h * (1 - ease_in(ramp(t, tk - 0.22, tk)))
    return -26 * math.sin(math.pi * ramp(t, tk, tk + 0.22))


def landing(O, t, tk, x, y, w):
    if tk <= t < tk + 0.8:
        dl = t - tk
        for j in range(5):
            puff(O, (x - w / 2 + w * j / 4, y - 10 - 30 * min(1, dl / 0.4)), 22 + 50 * dl, (0.95, 0.9, 0.78), 0.7 * (1 - ramp(t, tk + 0.15, tk + 0.8)))


def shot_army(t):
    t0 = START['army']
    O = sunburst(t)
    FL = 1720.0
    # Two soldiers at the back, the major in the middle, two Lewis guns sliding in, and the ammunition crate dropping
    for name, x, tk in (('sgt_m', 210.0, T['two4'] + 0.05), ('gunner_m', 870.0, T['soldiers4'] + 0.1)):
        dy = drop(t, tk)
        if dy is None:
            continue
        ch = CAST[name]
        base = floor_base(x, FL, D_S) + (0, dy)
        pose = {'base': base, 'breath': breath(t, x), 'face': 'focused', 'blink': blinking(t, [tk + 0.8]), 'tilt': 2 * math.sin(2 * math.pi * 0.4 * t + x),
                'legs': standing_legs(base, D_S, FL + dy, 0.08), 'arms': hanging_arms(ch, base)}
        ch.draw(O, pose)
        landing(O, t, tk, x, FL, 200)
    tm = T['major4'] + 0.02
    dy = drop(t, tm)
    if dy is not None:
        ch = CAST['major_m']
        base = floor_base(540, FL, D_M) + (0, dy)
        neck = ch.place(base)
        hd = head_at(ch, base)
        sal = ease_out(ramp(t, tm + 0.15, tm + 0.35)) * (1 - ease(ramp(t, T['ten'] - 0.3, T['ten'] - 0.05)))
        smug = t >= T['ten'] + 0.1
        arms = {'l': hip_hand(neck, D_M, 'l') if smug else dict(to=neck + (-0.4 * D_M, 0.95 * D_M), bend=(-1, 0.2), hand="fist"),
                'r': lerp_arm(hip_hand(neck, D_M, 'r'), salute(hd, D_M), sal)}
        ch.draw(O, {'base': base, 'breath': breath(t), 'face': 'smug' if smug else 'focused', 'blink': blinking(t, [tm + 1.5]),
                    'tilt': 2 * math.sin(2 * math.pi * 0.4 * t), 'legs': standing_legs(base, D_M, FL + dy, 0.1), 'arms': arms,
                    'pop': 0.06 * (1 - ease_out(ramp(t, T['ten'] + 0.1, T['ten'] + 0.4))) * smug})
        landing(O, t, tm, 540, FL, 240)
    for x0, x1, tk in ((-500.0, 250.0, T['two4b']), (1600.0, 830.0, T['machine4'])):
        if t >= tk - 0.25:
            x = x0 + (x1 - x0) * ease_out(ramp(t, tk - 0.25, tk + 0.08))
            draw_gun(O, np.array((x, 1500.0)), -3 * math.sin(math.pi * ramp(t, tk + 0.08, tk + 0.3)), 0.75, floor=FL + 14)
    tc = T['ten'] + 0.02
    dy = drop(t, tc, 1300)
    if dy is not None:
        prop(O, 'crate', (540, FL + 30 + dy), 0.95, 0.0, anchor=(380, 470))
        landing(O, t, tc, 540, FL + 30, 340)

    def ui(O):
        if t >= T['major4'] - 0.05:
            UI['meredith'].draw(O, 540, 300, scale=back(ramp(t, T['major4'] - 0.05, T['major4'] + 0.2)))
    return O, [ui]


# The flock on the open plain: it splits four ways on "split"
STRIP_Y = 2304 - STRIP.shape[0]   # the roadside strip sits on the bottom of the set
_r = np.random.default_rng(5)
FLOCK = []
for _i in range(14):
    _g = _i % 4
    FLOCK.append(dict(x=930 + _r.uniform(-200, 220), y=1985 + _r.uniform(-30, 90), g=_g, ph=_r.uniform(0, 6.3), sc=_r.uniform(0.56, 0.68),
                      go=_r.uniform(-0.12, 0.12), tint=TINTS[_i % 5]))
FLOCK.sort(key=lambda f: f['y'])
GROUP_DIR = [(-1, -0.3, 0.7), (1, -0.1, 1.0), (1, -0.7, 0.45), (-1, 0.35, 1.5)]   # dx sign, dy per dx, end scale factor


def place_strip(F, offset):
    """The roadside strip, tiled and scrolled `offset` px to the left."""
    w = STRIP.shape[1]
    off = offset % w
    for k in range(2):
        cast.put(F, STRIP, cast.affine((0, 0), (-off + k * w, STRIP_Y), 0.0, 1.0))


def shot_scatter(t):
    t0, ts = START['scatter'], T['split'] - 0.05
    F = TRACK.copy()
    place_strip(F, 900)
    e = CAST['emu']
    for k, f in enumerate(FLOCK):
        if t < ts + f['go']:
            peck = math.sin(2 * math.pi * 1.3 * t + f['ph'])
            alert = t >= T['emus5']
            e.draw(F, dict(hip=(f['x'], f['y'] - 0.92 * 260 * f['sc']), ground=f['y'], s=1 if k % 3 else -1, scale=f['sc'],
                           neck=(4 * peck) if alert else 88 + 10 * peck, face='shock' if alert else 'munch', blink=blinking(t, [t0 + 0.3 + k * 0.1])),
                   tint=f['tint'])
            continue
        dx, dydx, k_end = GROUP_DIR[f['g']]
        dt = t - ts - f['go']
        dist = 1400 * dt
        x = f['x'] + dx * dist
        y = f['y'] + dydx * dist
        sc = f['sc'] * (1 + (k_end - 1) * min(1.0, dt / 1.2))
        if -400 < x < 1700 and y < 2500:
            run = t * 17 + f['ph']
            e.draw(F, dict(hip=(x, y - 0.92 * 260 * sc + run_bob(run, 260, sc)), ground=y, s=dx, scale=sc, run=run, tilt=16, neck=14, face='happy'),
                   tint=f['tint'])
            kick_dust(F, (x, y), t, k, sc * 1.6, dx)
    # The soldier at the gun, swinging it from group to group
    ch = CAST['sgt']
    base = floor_base(290, 2290, D)
    aim = 0.0
    if t >= ts:
        aim = keys(t, [(ts, 0.0), (ts + 0.3, -9.0), (ts + 0.6, 6.0), (ts + 0.95, -14.0), (ts + 1.3, 10.0), (ts + 1.7, -4.0)])
    mount = np.array((520.0, 1600.0))
    pose = {'base': base, 'breath': breath(t), 'face': 'panic' if t >= ts + 0.2 else 'focused', 'blink': blinking(t, [t0 + 0.4]),
            'tilt': 3 * math.sin(2 * math.pi * 0.4 * t) + 0.4 * aim, 'legs': standing_legs(base, D, 2290, 0.14),
            'arms': {'l': dict(to=gun_pt(mount, GUN_BODY, aim), bend=(-0.3, 1), hand="hold", ang=math.radians(15 + aim), side=1, front=True),
                     'r': dict(to=gun_pt(mount, GUN_GRIP, aim), bend=(0.5, 1), hand="hold", ang=math.radians(75 + aim), side=-1, front=True)}}
    ch.draw(F, pose, phase='back')
    draw_gun(F, mount, aim, 1.0, floor=2300)
    ch.draw(F, pose, phase='front')
    v = view(t, t0, [(t0, (700.0, 1650.0, 1.2)), (START['dam'], (720.0, 1650.0, 1.26))])
    return camera(F, *v), []


# The emus drinking at the dam: (x, feet y, facing, scale)
DRINKERS = [(330, 1560, 1, 0.5), (520, 1545, -1, 0.48), (720, 1555, 1, 0.5), (1010, 1660, -1, 0.6), (1160, 1770, -1, 0.66),
            (990, 1850, 1, 0.7), (860, 1600, -1, 0.54)]
GUN_DAM = np.array((760.0, 1915.0))


def shot_dam(t):
    t0, tj = START['dam'], T['jammed']
    F = DAM.copy()
    e = CAST['emu']
    look = tj + 0.2
    flee = T['twelve'] - 0.1
    for k, (x, y, s, sc) in enumerate(sorted(DRINKERS, key=lambda d: d[1])):
        sip = math.sin(2 * math.pi * 0.9 * t + k)
        if t < look:
            e.draw(F, dict(hip=(x, y - 0.92 * 260 * sc), ground=y, s=s, scale=sc, neck=104 + 8 * sip, tilt=12, face='munch' if sip > 0.6 else 'neutral'),
                   tint=TINTS[k % 5])
        elif t < flee + 0.05 * k:
            jump = 22 * math.sin(math.pi * ramp(t, look, look + 0.25))
            e.draw(F, dict(hip=(x, y - 0.92 * 260 * sc - jump), ground=y - jump, s=s, scale=sc, neck=-6, tilt=-6, face='shock'), tint=TINTS[k % 5])
        else:
            dt = t - flee - 0.05 * k
            xx = x + 1500 * dt
            run = t * 17 + k
            e.draw(F, dict(hip=(xx, y - 0.92 * 260 * sc + run_bob(run, 260, sc)), ground=y, s=1, scale=sc, run=run, tilt=16, neck=14, face='happy'),
                   tint=TINTS[k % 5])
            kick_dust(F, (xx, y), t, k, sc * 1.6)
    # The major and the gunner hiding behind the saltbush, the gun's barrel poking over it
    ambush = ease_out(ramp(t, T['ambush'] - 0.1, T['ambush'] + 0.15))
    shock = t >= tj + 0.05
    droop = 9 * ease(ramp(t, tj + 0.05, tj + 0.4))
    kick = 2.5 * math.sin(2 * math.pi * 14 * (t - T['gun6'])) * (T['gun6'] <= t < tj)
    gang = droop + kick
    mj = CAST['major']
    bm = np.array((240.0, 2290.0 - 60 * ambush))
    mj.draw(F, {'base': bm, 'breath': breath(t), 'face': 'shock' if shock else ('sly' if ambush > 0.5 else 'focused'), 'blink': blinking(t, [t0 + 0.5]),
                'tilt': 3 * math.sin(2 * math.pi * 0.5 * t), 'pop': 0.07 * (1 - ease_out(ramp(t, tj + 0.05, tj + 0.35))) * shock,
                'arms': hanging_arms(mj, bm)})
    sg = CAST['sgt']
    bs = np.array((610.0, 2330.0))
    sg.draw(F, {'base': bs, 'breath': breath(t, 1), 'face': 'shock' if shock else 'focused', 'blink': blinking(t, [t0 + 1.2]),
                'tilt': 2 * math.sin(2 * math.pi * 0.4 * t) - 4 * shock, 'pop': 0.07 * (1 - ease_out(ramp(t, tj + 0.05, tj + 0.35))) * shock,
                'arms': {'l': dict(to=gun_pt(GUN_DAM, GUN_BODY, gang), bend=(-0.3, 1), hand="hold", side=1, front=True),
                         'r': dict(to=gun_pt(GUN_DAM, GUN_GRIP, gang), bend=(0.5, 1), hand="hold", side=-1, front=True)}})
    draw_gun(F, GUN_DAM, gang, 1.0)
    if t >= tj:
        dl = t - tj
        br = gun_pt(GUN_DAM, GUN_BREECH, gang)
        for j in range(3):
            puff(F, br + (10 * j - 40 * dl, -30 - 120 * dl - 20 * j), 22 + 40 * dl + 6 * j, (0.35, 0.33, 0.32), 0.75 * (1 - ramp(t, tj + 0.3, tj + 1.3)))
    over(F, DAM_FG)
    v = view(t, t0, [(t0, (630.0, 1300.0, 1.04)), (T['ambush'], (620.0, 1400.0, 1.08)), (START['truck'], (620.0, 1400.0, 1.11))])

    def ui(O):
        if t >= tj - 0.02:
            p = to_out(gun_pt(GUN_DAM, GUN_MUZZLE, gang), v)
            UI['jammed'].draw(O, min(max(p[0] - 60, 300), 780), p[1] - 360, scale=0.7 + 0.3 * back(ramp(t, tj - 0.02, tj + 0.16), 2.4), rot=-8)
    return camera(F, *v), [ui]


# The truck chase: the camera rides with the truck; when it can't keep up, the emus pull away
ROAD = 2200.0
TRUCK_SC = 0.72
V_FAST = 1500.0
_tt = np.linspace(START['truck'], START['retreat'] + 0.1, 800)
_tc = T['couldnt']          # the truck starts to splutter...
_tg = T['catch'] - 0.25     # ...and falls behind while "catch them" is said, so the emus pull away on screen
_v_truck = V_FAST - 900 * np.array([ease(ramp(x, _tg, _tg + 0.8)) for x in _tt])
_v_emu = V_FAST + 250 * np.array([ease(ramp(x, _tg, _tg + 0.5)) for x in _tt])
_S_TRUCK = np.concatenate(([0.0], np.cumsum((_v_truck[1:] + _v_truck[:-1]) / 2 * np.diff(_tt))))
_S_GAP = np.concatenate(([0.0], np.cumsum(((_v_emu - _v_truck)[1:] + (_v_emu - _v_truck)[:-1]) / 2 * np.diff(_tt))))
RUNNERS = [(830.0, 0.0, 0.5), (930.0, 1.9, 0.48), (1030.0, 3.7, 0.52)]


def truck_pt(anchor_pos, p, ang=0.0):
    """A point of the truck prop (design px) on the stage, for the truck placed with its anchor at anchor_pos."""
    d = (np.asarray(p, float) - (540.0, 511.0)) * TRUCK_SC
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return np.asarray(anchor_pos, float) + (c * d[0] - s * d[1], s * d[0] + c * d[1])


def shot_truck(t):
    t0 = START['truck']
    F = TRACK.copy()
    s_truck = float(np.interp(t, _tt, _S_TRUCK))
    gap = float(np.interp(t, _tt, _S_GAP))
    place_strip(F, s_truck)
    # The truck, bouncing hard, with the gunner holding on behind the gun
    xa = -700 + 1100 * ease_out(ramp(t, t0, t0 + 0.9))
    bump = -9 * abs(math.sin(2 * math.pi * 3.1 * t)) - 6 * abs(math.sin(2 * math.pi * 4.7 * t + 1))
    tang = 1.4 * math.sin(2 * math.pi * 2.3 * t)
    anchor = np.array((xa, ROAD + bump))
    rot = math.degrees(s_truck / (72 * 1.1 * TRUCK_SC))
    for wx in (220.0, 880.0):
        prop(F, 'wheel', truck_pt((xa, ROAD), (wx, 432.0)), 1.1 * TRUCK_SC, rot)
    tray = truck_pt(anchor, (300.0, 296.0), tang)
    gunner = CAST['sgt_s']
    d = gunner.D
    gb = floor_base(tray[0] - 30, tray[1] - 4, d) + (0, 3 * math.sin(2 * math.pi * 6.2 * t))
    mount = np.array((truck_pt(anchor, (330.0, 296.0), tang)[0] + 20, gb[1] - 0.05 * d))
    gang = tang + 4 * math.sin(2 * math.pi * 4.1 * t)
    pose = {'base': gb, 'breath': breath(t), 'face': 'panic' if t >= _tc else 'focused', 'tilt': 5 * math.sin(2 * math.pi * 3.1 * t), 'lean': tang,
            'legs': standing_legs(gb, d, tray[1] - 2, 0.16),
            'arms': {'l': dict(to=gun_pt(mount, GUN_BODY, gang, 0.42), bend=(-0.3, 1), hand="hold", side=1, front=True),
                     'r': dict(to=gun_pt(mount, GUN_GRIP, gang, 0.42), bend=(0.5, 1), hand="hold", side=-1, front=True)}}
    gunner.draw(F, pose, phase='back')
    draw_gun(F, mount, gang, 0.42, floor=tray[1])
    gunner.draw(F, pose, phase='front')
    prop(F, 'truck', anchor, TRUCK_SC, tang, anchor=(1080, 1022))
    if t >= _tc:   # it splutters
        for j in range(6):
            tk = _tc + 0.18 * j
            if t >= tk:
                dl = t - tk
                p = truck_pt(anchor, (900.0, 250.0), tang) + (-260 * dl, -150 * dl)
                puff(F, p, 20 + 60 * dl, (0.25, 0.24, 0.24), 0.7 * (1 - ramp(t, tk + 0.3, tk + 1.1)))
    kick_dust(F, truck_pt(anchor, (150.0, 511.0)), t, 3, 2.0)
    # The emus out in front, pulling away once the truck falls behind
    e = CAST['emu']
    for k, (x0, ph, sc) in enumerate(RUNNERS):
        x = x0 + gap * (1 + 0.15 * k) + 14 * math.sin(2 * math.pi * 0.7 * t + ph)
        if x < 1500:
            run = t * 17 + ph
            y = ROAD - 14 + 8 * k
            smug = k == 0 and T['catch'] - 0.1 <= t
            e.draw(F, dict(hip=(x, y - 0.92 * 260 * sc + run_bob(run, 260, sc)), ground=y, s=1, scale=sc, run=run, tilt=16, neck=10,
                           face='smug' if smug else 'happy'), tint=TINTS[k])
            kick_dust(F, (x, y), t, k, sc * 1.6)
    v = (700.0, 1800.0, 1.12)
    return camera(F, *v), []


def shot_retreat(t):
    t0, tg = START['retreat'], T['gave8']
    F = PADDOCK.copy()
    back_emus(F, t, 'watch')
    walkers = [('major_l', D_M, 0.0), ('sgt_l', D_S, 290.0), ('gunner_l', D_S, 560.0)]
    for name, d, gap in walkers:
        ch = CAST[name]
        x = 1050 + gap - 330 * (t - t0)
        ph = (t - t0) * 7.0 + gap
        bdy = -abs(math.sin(ph)) * 0.025 * d
        base = floor_base(x, FLOOR, d) + (0, bdy)
        neck = ch.place(base, -3)
        hd = head_at(ch, base, -3)
        sway = 0.12 * d * math.sin(ph)
        arms = {'l': dict(to=neck + (-0.32 * d + sway, 0.95 * d), bend=(-1, 0.2), hand="fist"),
                'r': dict(to=neck + (0.32 * d - sway, 0.95 * d), bend=(1, 0.2), hand="fist", side=-1)}
        props = []
        if name == 'major_l' and t >= tg - 0.15:
            k = ease_out(ramp(t, tg - 0.15, tg + 0.15))
            arms['l'] = dict(to=neck + (-0.2 * d, (0.95 - 1.75 * k) * d), bend=(-1, 0.3), hand="hold", ang=-math.pi / 2, side=1, front=True)
            props = [dict(sprite=PROP['white_flag'], at='l', off=(0.1, 0.0), anchor=(78, 860), scale=0.5 * 0.9, ang=8 * math.sin(2 * math.pi * 1.5 * t))]
        if name == 'sgt_l':   # the gun over his shoulder
            arms['r'] = dict(to=hd + (0.25 * d, 0.5 * d), bend=(1, 0.4), hand="hold", side=-1, front=True)
        pose = {'base': base, 'lean': -3, 'breath': breath(t, gap), 'face': 'grumpy' if name == 'major_l' and t < tg - 0.15 else 'pout',
                'blink': blinking(t, [t0 + 0.7 + gap / 300]), 'tilt': 4 + 2 * math.sin(ph), 'nod': 0.03,
                'legs': walking_legs(base, d, FLOOR, ph, 0.22, dirn=-1), 'arms': arms, 'props': props}
        if name == 'sgt_l':
            ch.draw(F, pose, phase='back')
            draw_gun(F, hd + (0.3 * d, 0.55 * d), -38, 0.62, flip=1)
            ch.draw(F, pose, phase='front')
        else:
            ch.draw(F, pose)
    over(F, PADDOCK_FG)
    v = view(t, t0, [(t0, (700.0, 1380.0, 1.14)), (START['round2'], (640.0, 1380.0, 1.18))])

    def ui(O):
        if t < tg:
            UI['week'].draw(O, 540, 250, scale=back(ramp(t, t0 + 0.05, t0 + 0.3)), opacity=1 - ramp(t, tg - 0.2, tg))
    return camera(F, *v), [ui]


def shot_round2(t):
    t0, tc = START['round2'], T['called'] - 0.02
    F = PADDOCK.copy()
    back_emus(F, t, 'laugh' if t >= T['again'] - 0.1 else 'watch')
    stop = tc
    deflate = ease(ramp(t, T['again'] - 0.1, T['again'] + 0.3))
    marchers = [('gunner_m', D_S, 300.0), ('sgt_m', D_S, 620.0), ('major_m', D_M, 960.0)]
    for name, d, x1 in marchers:
        ch = CAST[name]
        tt = min(t, stop)
        x = x1 - 520 * (1 - ease_out(ramp(tt, t0, stop - 0.15))) - 120 * max(0.0, stop - 0.15 - tt)
        ph = (tt - t0) * 8.0
        bdy = -abs(math.sin(ph)) * 0.03 * d
        base = floor_base(x, FLOOR, d) + (0, bdy)
        neck = ch.place(base)
        swing = 0.3 * d * math.sin(ph) * (t < stop)
        arms = {'l': dict(to=neck + (-0.15 * d + swing, 0.9 * d), bend=(-1, 0.1), hand="fist"),
                'r': dict(to=neck + (0.15 * d - swing, 0.9 * d), bend=(1, 0.1), hand="fist", side=-1, front=True)}
        frozen = t >= stop
        legs = walking_legs(base, d, FLOOR, ph, 0.2, lift=0.24) if not frozen else standing_legs(base, d, FLOOR)
        ch.draw(F, {'base': base, 'breath': breath(t, x1), 'face': 'pout' if frozen else 'focused', 'blink': blinking(t, [t0 + 0.8 + x1 / 900]),
                    'tilt': 2 * math.sin(2 * math.pi * 0.5 * t) + 6 * deflate, 'nod': 0.05 * deflate, 'lean': 3 * deflate, 'legs': legs, 'arms': arms})
    over(F, PADDOCK_FG)
    v = view(t, t0, [(t0, (648.0, 1300.0, 1.0)), (START['quote'], (648.0, 1320.0, 1.06))])

    def ui(O):
        tr = T['round'] - 0.08
        if tr <= t < tc + 0.25:
            ring_ = 3 * math.sin(2 * math.pi * 9 * (t - tr)) * (1 - ramp(t, tr, tr + 0.8))
            put_rgba(O, UI['round'], (540, 320), scale=back(ramp(t, tr, tr + 0.22)), ang=ring_, opacity=1 - ramp(t, tc + 0.05, tc + 0.25))
        if t >= tc - 0.06:
            k = ease_in(ramp(t, tc - 0.06, tc + 0.04))
            put_rgba(O, UI['called'], (540, 560), scale=1.7 - 0.7 * k, ang=-8, opacity=min(1.0, 0.2 + k))
    return camera(F, *v), [ui]


SQUAD = [(610.0, 1800.0), (790.0, 1785.0), (970.0, 1805.0), (1150.0, 1790.0)]


def shot_quote(t):
    t0 = START['quote']
    F = PADDOCK.copy()
    back_emus(F, t)
    e = CAST['emu']
    proud = ease(ramp(t, T['world10'] - 0.1, T['world10'] + 0.2))
    for k, (x, y) in enumerate(SQUAD):
        sc = 0.95 * (1 + 0.06 * proud)
        march = (t - t0) * 6.5
        step = abs(math.sin(march))
        info = e.draw(F, dict(hip=(x, y - 0.92 * 260 * sc - 10 * step), ground=y - 6 * step, s=-1, scale=sc, run=march if proud < 0.5 else None, stride=0.12,
                              neck=-4 + 3 * math.sin(march) - 6 * proud, tilt=-4 * proud, face='smug' if proud > 0.5 else 'neutral',
                              blink=blinking(t, [t0 + 1.0 + 0.2 * k, t0 + 4.2 + 0.1 * k])), tint=TINTS[k])
        emu_hat(F, info, 260, sc, -1, big=1.75)
    if proud > 0:
        spark(F, [(x - 70, y - 700) for x, y in SQUAD[::2]], t, size=30, k=0.9 * proud, seed=11)
    # The major, admiring them
    ch = CAST['major']
    base = floor_base(270, FLOOR, D)
    neck = ch.place(base)
    hd = head_at(ch, base)
    sal = ease_out(ramp(t, T['face'] - 0.15, T['face'] + 0.1))
    starry = t >= T['bullets10'] - 0.1
    pose = {'base': base, 'breath': breath(t), 'face': 'starry' if starry else 'focused', 'blink': blinking(t, [t0 + 0.8]),
            'tilt': 3 * math.sin(2 * math.pi * 0.4 * t), 'pop': 0.06 * (1 - ease_out(ramp(t, T['bullets10'] - 0.1, T['bullets10'] + 0.2))) * starry,
            'legs': standing_legs(base, D, FLOOR, 0.12),
            'arms': {'l': hip_hand(neck, D, 'l'), 'r': lerp_arm(hip_hand(neck, D, 'r'), salute(hd, D), sal)}}
    ch.draw(F, pose)
    over(F, PADDOCK_FG)
    v = view(t, t0, [(t0, (600.0, 1440.0, 1.12)), (START['cta'], (610.0, 1420.0, 1.18))])

    def ui(O):
        tq = T['said'] - 0.1
        if t >= tq:
            put_rgba(O, UI['quote'], (540, 330), scale=back(ramp(t, tq, tq + 0.25)), ang=-1.5, opacity=1 - ramp(t, START['cta'] - 0.25, START['cta']))
    return camera(F, *v), [ui]


def shot_cta(t):
    t0 = START['cta']
    O = camera(PADDOCK_SOFT, 648, 1300, 1.0)
    e = CAST['emu_big']
    E, sc = 420, 1.2
    rise = ease_out(ramp(t, t0, t0 + 0.35))
    bob = 10 * math.sin(2 * math.pi * 1.1 * t)
    ground = 1900 + 500 * (1 - rise)
    info = e.draw(O, dict(hip=(400, ground - 0.92 * E * sc + bob), ground=ground, s=1, scale=sc, face='happy' if T['lose'] <= t < T['lose'] + 0.6 else 'smug',
                          blink=blinking(t, [t0 + 0.9, t0 + 3.3]), neck=-4 + 5 * math.sin(2 * math.pi * 1.1 * t + 0.6), tilt=-2))
    emu_hat(O, info, E, sc, 1, big=1.45)
    spark(O, [(900, 640), (160, 980), (960, 1180)], t, size=34, k=0.9, seed=9)

    def ui(O):
        UI['tag'].draw(O, 540, 200, scale=back(ramp(t, T['tag'] - 0.05, T['tag'] + 0.25)))
        if t >= T['tag']:
            b = back(ramp(t, T['tag'] + 0.1, T['tag'] + 0.4))
            put_rgba(O, UI['at'], (290, 460 + 10 * math.sin(2 * math.pi * 1.1 * t)), b, -4)
    return O, [ui]


SHOTS = {'hook': shot_hook, 'farm': shot_farm, 'invade': shot_invade, 'ask': shot_ask, 'army': shot_army, 'scatter': shot_scatter, 'dam': shot_dam,
         'truck': shot_truck, 'retreat': shot_retreat, 'round2': shot_round2, 'quote': shot_quote, 'cta': shot_cta}


# =============== captions ===============
MERGE = {('twenty', 'thousand'): "20,000", ('ten', 'thousand'): "10,000", ('world', 'war', 'one'): "World War One"}
HOT = {'1932', 'army', 'emus', 'won', 'veterans', 'wheat', '20,000', 'crops', 'fences', 'exsoldiers', 'machine', 'guns', 'major', 'soldiers',
       '10,000', 'bullets', 'split', 'ran', 'ambush', 'jammed', 'twelve', 'truck', 'week', 'gave', 'round', 'called', 'birds', 'world', 'tag',
       'emu', 'World War One'}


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


# =============== the old-film finish ===============
_r2 = ((_xx - OUT_W / 2) / (OUT_W * 0.62)) ** 2 + ((_yy - OUT_H / 2) / (OUT_H * 0.62)) ** 2
VIGNETTE = (1 - 0.2 * np.clip(_r2, 0, 1.6) ** 1.5)[..., None].astype(np.float32)
_grng = np.random.default_rng(5)
GRAIN = [cv2.GaussianBlur(_grng.standard_normal((OUT_H, OUT_W)).astype(np.float32), (0, 0), 0.8)[..., None] for _ in range(6)]
SEPIA = np.array([1.06, 0.97, 0.8], np.float32)
WARM = np.array([1.03, 1.0, 0.95], np.float32)


def film(O, t):
    """A warm 1930s look: a little sepia, a soft vignette and fine moving grain (no gate weave or flicker)."""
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
