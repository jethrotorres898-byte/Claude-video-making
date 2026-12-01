"""The cast of the Louis Braille video in the painted stickman style (lib/cast.py): their looks and heights, arm and
leg poses, a walk cycle, and `sprite()`, which paints one character for one frame as a flat RGBA picture with its
feet at a known point (the 3D edit stands it in the set through the shot's camera).

Characters face where they look: view 'front' (turned toward the side they look, `turn` -1..1) or 'back'
(seen from behind). Louis has gentle closed-eye faces once he is blind (calm, concentrate, sad_closed, beam)."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import cast  # noqa: E402

D = 240                                   # head diameter in sprite pixels
SPR_W, SPR_H = int(3.6 * D), int(5.7 * D)
FEET = np.array((SPR_W / 2, SPR_H - 0.5 * D))
LOOKS = {   # look, height in metres
    'jax': (dict(hat='hair', top_col='#3f6b45'), 1.50),
    'louis3': (dict(hat='hair', hat_col='#6b4a2a', outfit='work', top_col='#8fa3b8'), 0.95),
    'louis': (dict(hat='hair', hat_col='#5a3a22', outfit='tunic', top_col='#2a3352'), 1.45),
    'father': (dict(hat='flatcap', hat_col='#4a3a2a', outfit='work', top_col='#cdb991', apron=True, apron_col='#7a5230', mustache='brush'), 1.76),
    'pignier': (dict(hat='hair', hat_col='#8a8278', outfit='suit', top_col='#2a2a30', specs=True), 1.72),
    'student1': (dict(hat='hair', hat_col='#2a1a12', outfit='tunic', top_col='#2a3352', skin='#e9c9a8'), 1.40),
    'student2': (dict(hat='hair:long', hat_col='#8a5a2a', outfit='dress', top_col='#5a6a7a', collar='#f3efe6', length=1.15), 1.38),
    'student3': (dict(hat='hair', hat_col='#c9a060', outfit='tunic', top_col='#2a3352'), 1.42),
}


def A(to, bend, hand='fist', side=1, front=False, ang=None):
    d = dict(to=to, bend=bend, hand=hand, side=side, front=front)
    if ang is not None:
        d['ang'] = ang
    return d


ARMS = {   # for the screen-left arm ('l'); mirrored for 'r'. Targets from the neck, in head units, y down
    'down': A((-0.4, 0.95), (-1, 0.2)),
    'wave': A((-0.74, -0.62), (-1, 0.45), 'open', ang=-1.75),
    'up': A((-0.32, -1.25), (-1, 0.1), 'open', ang=-1.6),
    'raise': A((-0.66, -1.22), (-1, 0.15), 'open', ang=-1.8),
    'point': A((-1.05, 0.2), (-1, -0.2), 'point', ang=3.14),
    'reach': A((-0.95, 0.38), (-1, 0.1), 'open', ang=2.9),          # reaching out for something on a bench
    'hip': A((-0.36, 0.88), (-1, -0.7), 'fist'),
    'shrug': A((-0.8, 0.1), (-1, 0.5), 'open', ang=-2.4),
    'think': A((0.08, -0.22), (-1, 0.7), 'fist', front=True),
    'cross': A((0.22, 0.5), (-1, 0.6), 'fist', front=True),
    'desk': A((-0.25, 0.62), (-0.5, 1.0), 'open', front=True, ang=-2.8),
    'read': A((-0.12, 0.66), (-0.5, 1.0), 'point', front=True, ang=1.3),   # a fingertip on the page
    'hold': A((-0.18, 0.55), (-0.6, 1.0), 'hold', front=True, ang=-0.3),
    'lift': A((-0.42, 0.42), (-1, 0.6), 'open', front=True, ang=-1.2),     # hauling something heavy up
    'heave_lo': A((-0.48, 0.95), (-1, 0.3), 'open', front=True, ang=-1.5),  # both hands under something heavy, low ...
    'heave': A((-0.46, 0.62), (-1, 0.4), 'open', front=True, ang=-1.5),     # ... and straining to lift it up to the chest
    'swing_f': A((-0.3, 0.92), (-1, 0.3)),
    'swing_b': A((-0.48, 0.9), (-1, 0.1)),
    'touch': A((-0.98, -0.05), (-1, 0.25), 'point', ang=3.0),            # a fingertip on a sign
    'touch_hi': A((-0.82, -1.0), (-1, 0.3), 'point', ang=-2.45),         # ... on a sign at head height
}


def arm(kind, side):
    a = dict(ARMS[kind])
    k = 1 if side == 'l' else -1
    a['to'] = (a['to'][0] * k, a['to'][1])
    a['bend'] = (a['bend'][0] * k, a['bend'][1])
    a['side'] = 1 if side == 'l' else -1
    if 'ang' in a and side == 'r':
        a['ang'] = math.pi - a['ang']
    return a


def legs(kind, base, d, floor, dirn, phase=0.0):
    if kind == 'sit':
        out = {}
        for side, off in (('l', -0.06), ('r', 0.06)):
            knee = base + (dirn * 0.55 * d + off * d, 0.05 * d)
            out[side] = (base + (off * d, 0), knee, (knee[0] + dirn * 0.04 * d, floor - 0.07 * d))
        return out
    if kind == 'walk':   # a stride that swings with the phase (0..1 per step pair)
        s = math.sin(2 * math.pi * phase)
        out = {}
        for side, k in (('l', 1), ('r', -1)):
            sw = k * s
            ank = (base[0] + sw * 0.36 * d, floor - 0.07 * d - max(0.0, -sw) * 0.06 * d)
            knee = base + (sw * 0.22 * d, 0.78 * d)
            out[side] = (base + (-0.1 * d * k, 0), knee, ank)
        return out
    return {'l': (base + (-0.1 * d, 0), base + (-0.13 * d, 0.78 * d), (base[0] - 0.13 * d, floor - 0.07 * d)),
            'r': (base + (0.1 * d, 0), base + (0.13 * d, 0.78 * d), (base[0] + 0.13 * d, floor - 0.07 * d))}


_CHARS = {}


def character(name, view, turn, faces):
    key = (name, view, round(turn, 2), tuple(sorted(faces)))
    if key not in _CHARS:
        look, _ = LOOKS[name]
        _CHARS[key] = cast.Character(D, look, sorted(faces), turn=turn if view == 'front' else 0.45, view=view, blinks=True)
    return _CHARS[key]


def sprite(name, view='front', turn=0.0, face='neutral', legs_kind='stand', arm_l='down', arm_r='down', t=0.0, walk=0.0,
           faces=None, blink=False, tilt=0.0, nod=0.0, lean=0.0, mix=None, props=None):
    """One frame of a character: (RGBA uint8 picture, feet point as fractions of the picture, height in metres).
    walk: the walk cycle's phase (0..1); t: seconds (breathing); mix: {'l': (kind, w), ...} blends an arm toward another
    pose by w (for gestures)."""
    look, height = LOOKS[name]
    ch = character(name, view, turn, faces or [face])
    dm = height / 3.6
    if legs_kind == 'sit':
        base = np.array((SPR_W / 2, SPR_H - 0.5 * D - 0.47 / dm * D))
    else:
        base = FEET - (0, 1.55 * D) + (0, abs(math.sin(2 * math.pi * walk)) * -0.03 * D if legs_kind == 'walk' else 0)
    neck = ch.place(base, lean)
    arms = {}
    for side, kind in (('l', arm_l), ('r', arm_r)):
        a = arm(kind, side)
        to = np.array(a['to'], float)
        if mix and side in mix:
            k2, w = mix[side]
            b = arm(k2, side)
            to = to * (1 - w) + np.array(b['to'], float) * w
            a['bend'] = tuple(np.array(a['bend']) * (1 - w) + np.array(b['bend']) * w)
            if w > 0.5:
                a.update({k: b[k] for k in ('hand', 'front') if k in b})
                if 'ang' in b:
                    a['ang'] = b['ang']
        if legs_kind == 'walk' and kind in ('swing_f', 'swing_b', 'down'):
            sw = math.sin(2 * math.pi * walk) * (1 if side == 'l' else -1)
            to = to + (sw * 0.18, 0)
        a['to'] = neck + to * D
        arms[side] = a
    dirn = 0 if view == 'back' else ch.s
    pose = dict(base=base, breath=0.5 + 0.5 * math.sin(2 * math.pi * t / 3.2), face=face, lean=lean, tilt=tilt, nod=nod, toe=ch.s,
                legs=legs(legs_kind, base, D, FEET[1], dirn, walk), arms=arms, blink=blink, props=props or [])
    outs = []
    for bg in (0.0, 1.0):
        F = np.full((SPR_H, SPR_W, 3), bg, np.float32)
        ch.draw(F, pose)
        outs.append(F)
    a = np.clip(1 - (outs[1] - outs[0]).mean(axis=2), 0, 1)
    rgb = np.where(a[..., None] > 1e-3, outs[0] / np.maximum(a[..., None], 1e-3), 0)
    img = (np.dstack((np.clip(rgb, 0, 1), a)) * 255 + 0.5).astype(np.uint8)
    return img, (FEET[0] / SPR_W, FEET[1] / SPR_H), height


def view_for(cam_pos, cam_tgt, at, look):
    """('front', turn) or ('back', 0) for a character at `at` looking at `look` (a point, or 'cam'), from the camera."""
    v = np.array((cam_tgt[0] - cam_pos[0], cam_tgt[1] - cam_pos[1]), float)
    v /= np.linalg.norm(v)
    right = np.array((v[1], -v[0]))
    to_cam = np.array((cam_pos[0] - at[0], cam_pos[1] - at[1]), float)
    to_cam /= np.linalg.norm(to_cam)
    f = to_cam if look == 'cam' else np.array((look[0] - at[0], look[1] - at[1]), float)
    f /= np.linalg.norm(f)
    phi = math.degrees(math.atan2(f @ right, f @ to_cam))
    if abs(phi) > 105:
        return 'back', 0.0
    return 'front', round(float(np.clip(math.sin(math.radians(phi)), -0.9, 0.9)), 2)
