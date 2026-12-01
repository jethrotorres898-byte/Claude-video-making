"""The same sample shots as cards2d.py, painted with the old 2D cast (lib/cast.py + lib/paintman.py, the painted
stickman style of the earlier videos), for comparing the two looks in the 3D school. Writes cards.json for
sample2d.py.
Usage: python cards_old.py <out_dir>"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import cast  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
D = 300
SPR_W, SPR_H = int(3.6 * D), int(5.7 * D)
FEET = np.array((SPR_W / 2, SPR_H - 0.5 * D))
LOOKS = {
    'jax': (dict(hat="hair", top_col="#3f6b45"), 1.50),
    'maya': (dict(hat="hair:puff", hat_col="#1d1410", skin="#8a5a3c", outfit="dress", top_col="#2a9d9a", collar="#f3efe6", length=1.15), 1.47),
    'teacher': (dict(hat="hair:long", hat_col="#7a4a2a", outfit="dress", top_col="#5f8fb0", collar="#f0e6d8", length=1.3, specs=True, skin="#f2d2b8"), 1.70),
    'kid1': (dict(hat="hair", hat_col="#1a1210", top_col="#b8322e", skin="#c99068"), 1.55),
    'kid2': (dict(hat="hair:long", hat_col="#b8742e", outfit="dress", top_col="#e0a52a", collar="#f6f3ec", length=1.15, skin="#fbe2cc"), 1.45),
}


# ---- arms, in the old painter's terms (targets from the neck, in head units, y down)
def A(to, bend, hand="fist", side=1, front=False, ang=None):
    d = dict(to=to, bend=bend, hand=hand, side=side, front=front)
    if ang is not None:
        d['ang'] = ang
    return d


ARMS = {   # for the screen-left arm ('l'); mirrored for 'r'
    'down': A((-0.4, 0.95), (-1, 0.2)),
    'wave': A((-0.74, -0.62), (-1, 0.45), 'open', ang=-1.75),
    'up': A((-0.32, -1.25), (-1, 0.1), 'open', ang=-1.6),
    'raise': A((-0.66, -1.22), (-1, 0.15), 'open', ang=-1.8),   # a hand up in class, out to the side (clear of the head)
    'point': A((-1.05, 0.2), (-1, -0.2), 'point', ang=3.14),
    'hip': A((-0.36, 0.88), (-1, -0.7), 'fist'),
    'shrug': A((-0.8, 0.1), (-1, 0.5), 'open', ang=-2.4),
    'think': A((0.08, -0.22), (-1, 0.7), 'fist', front=True),
    'cross': A((0.22, 0.5), (-1, 0.6), 'fist', front=True),
    'desk': A((-0.25, 0.62), (-0.5, 1.0), 'open', front=True, ang=-2.8),
    'hold': A((-0.18, 0.55), (-0.6, 1.0), 'hold', front=True, ang=-0.3),
    'swing_f': A((-0.3, 0.92), (-1, 0.3)),
    'swing_b': A((-0.48, 0.9), (-1, 0.1)),
}


def arm(kind, side):
    a = dict(ARMS[kind])
    k = 1 if side == 'l' else -1
    a['to'] = (a['to'][0] * k, a['to'][1])
    a['bend'] = (a['bend'][0] * k, a['bend'][1])
    a['side'] = 1 if side == 'l' else -1
    if 'ang' in a and side == 'r':
        a['ang'] = 3.14159 - a['ang']
    return a


def legs(kind, base, d, floor, dirn):
    if kind == 'sit':
        out = {}
        for side, off in (('l', -0.06), ('r', 0.06)):
            knee = base + (dirn * 0.55 * d + off * d, 0.05 * d)
            out[side] = (base + (off * d, 0), knee, (knee[0] + dirn * 0.04 * d, floor - 0.07 * d))
        return out
    if kind == 'walk':
        return {'l': (base + (-0.1 * d, 0), base + (-0.26 * d, 0.76 * d), (base[0] - 0.4 * d, floor - 0.07 * d)),
                'r': (base + (0.1 * d, 0), base + (0.2 * d, 0.8 * d), (base[0] + 0.32 * d, floor - 0.07 * d))}
    return {'l': (base + (-0.1 * d, 0), base + (-0.13 * d, 0.78 * d), (base[0] - 0.13 * d, floor - 0.07 * d)),
            'r': (base + (0.1 * d, 0), base + (0.13 * d, 0.78 * d), (base[0] + 0.13 * d, floor - 0.07 * d))}


# shot: camera, areas, cast = (name, at, legs, arm_l, arm_r, face, look)
#   at: (x, y) on the ground floor, or (x, y, z) at a height (a stair step, an upper floor)
#   look: where the character faces: a point (x, y) it looks at, 'cam' (at the camera), or a number (a fixed turn, the
#   old way). From the shot's camera this picks the drawing: the face (turned toward the side it looks), or, when it
#   looks away from the camera, its back.
BOARD101, BOARD201 = (-22.2, 5.25), (-22.2, 5.25)
SHOTS = {
    '1_outside': dict(cam=((0.9, -15.4, 1.05), (-0.2, -3.0, 3.3), 26, 4.0, 5.3), areas=['Exterior'], cast=[
        ('jax', (-0.55, -10.2), 'walk', 'wave', 'swing_f', 'fresh', (0.75, -9.6)),
        ('maya', (0.75, -9.6), 'walk', 'swing_b', 'swing_f', 'shy', (-0.55, -10.2))]),
    '2_hallway': dict(cam=((-17.4, 9.55, 1.32), (-20.0, 11.15, 1.18), 30, 2.8, 3.1), areas=['hallway'], cast=[
        ('jax', (-20.6, 10.75), 'stand', 'up', 'up', 'shock', (-19.3, 11.05)),
        ('maya', (-19.3, 11.05), 'stand', 'think', 'hip', 'fresh', (-20.6, 10.75)),
        ('kid1', (-12.5, 10.3), 'walk', 'swing_f', 'swing_b', 'neutral', (-30.0, 10.3)),
        ('kid2', (-9.5, 11.2), 'stand', 'hold', 'down', 'fresh', 'cam')]),
    '3_classroom': dict(cam=((-29.5, 8.0, 1.6), (-23.5, 3.0, 1.2), 22, 4.0, 4.6), areas=['class101', 'hallway'], cast=[
        ('teacher', (-23.0, 4.4), 'stand', 'point', 'down', 'fresh', (-27.0, 4.5)),
        ('jax', (-26.15, 4.25), 'sit', 'think', 'desk', 'focused', BOARD101),
        ('maya', (-26.15, 5.6), 'sit', 'desk', 'up', 'fresh', BOARD101),
        ('kid1', (-27.4, 4.25), 'sit', 'desk', 'desk', 'neutral', BOARD101),
        ('kid2', (-26.15, 2.9), 'sit', 'desk', 'desk', 'tired', BOARD101)]),
    '4_cafeteria': dict(cam=((-28.55, 19.75, 1.32), (-28.8, 16.6, 0.95), 28, 3.2, 2.85), areas=['cafeteria', 'hallway'], cast=[
        ('jax', (-29.12, 16.98), 'sit', 'desk', 'hold', 'fresh', (-28.3, 17.6)),
        ('maya', (-28.48, 16.98), 'sit', 'shrug', 'desk', 'shy', (-29.3, 17.6)),
        ('kid1', (-24.6, 16.98), 'sit', 'desk', 'desk', 'neutral', (-24.6, 18.0)),
        ('kid2', (-25.1, 14.6), 'walk', 'hold', 'swing_b', 'neutral', (-20.0, 14.6))]),
    '5_lobby': dict(cam=((0.05, 1.35, 1.32), (0.05, 6.0, 1.08), 27, 2.8, 4.3), areas=['lobby', 'hallway'], cast=[
        ('jax', (-0.85, 5.3), 'stand', 'wave', 'down', 'fresh', 'cam'), ('maya', (0.05, 5.55), 'stand', 'hip', 'hip', 'smug', 'cam'),
        ('teacher', (0.95, 5.75), 'stand', 'cross', 'cross', 'neutral', (-0.85, 5.3))]),
    '6_stairs': dict(cam=((1.0, 19.55, 1.5), (-1.0, 24.5, 2.6), 18, 4.0, 3.2), areas=['stairs'], cast=[
        ('jax', (-0.97, 21.58, 0.864), 'walk', 'swing_f', 'swing_b', 'fresh', (-0.97, 25.0)),
        ('maya', (-0.97, 22.70, 1.555), 'stand', 'wave', 'down', 'smug', (-0.97, 21.0))]),
    '7_upstairs': dict(cam=((-29.8, 7.8, 5.3), (-26.0, 0.3, 5.35), 22, 4.0, 5.0), areas=['class201'], cast=[
        ('jax', (-27.4, 4.25, 3.8), 'sit', 'desk', 'desk', 'tired', BOARD201),
        ('maya', (-26.6, 1.3, 3.8), 'stand', 'point', 'down', 'fresh', (-26.6, -10.0))]),
    # from the back of the class: the students face the teacher, so we see their backs; the teacher faces the class
    '8_class_back': dict(cam=((-31.6, 3.58, 1.55), (-22.5, 4.65, 1.25), 24, 4.0, 5.2), areas=['class101'], cast=[
        ('teacher', (-23.1, 6.4), 'stand', 'point', 'down', 'fresh', (-28.0, 4.2)),
        ('kid1', (-29.9, 4.25), 'sit', 'desk', 'desk', 'neutral', BOARD101),
        ('jax', (-28.65, 2.9), 'sit', 'desk', 'desk', 'focused', BOARD101),
        ('maya', (-27.4, 4.25), 'sit', 'raise', 'down', 'fresh', BOARD101),
        ('kid2', (-27.4, 5.6), 'sit', 'desk', 'desk', 'tired', BOARD101)]),
}


def view_for(cam, at, look):
    """('front', turn) or ('back', 0) for a character at `at` looking at `look`, seen from the shot's camera."""
    if isinstance(look, (int, float)):
        return 'front', float(look)
    (cx, cy), (tx, ty) = cam[0][:2], cam[1][:2]
    v = np.array((tx - cx, ty - cy), float)
    v /= np.linalg.norm(v)
    right = np.array((v[1], -v[0]))                      # the camera's right, on the ground
    to_cam = np.array((cx - at[0], cy - at[1]), float)
    to_cam /= np.linalg.norm(to_cam)
    f = to_cam if look == 'cam' else np.array((look[0] - at[0], look[1] - at[1]), float)
    f /= np.linalg.norm(f)
    phi = math.degrees(math.atan2(f @ right, f @ to_cam))   # 0: faces the camera, +90: faces screen-right, 180: away
    if abs(phi) > 105:
        return 'back', 0.0
    return 'front', round(float(np.clip(math.sin(math.radians(phi)), -0.9, 0.9)), 2)


faces = {}
for sd in SHOTS.values():
    for name, at, lg, al, ar, face, look in sd['cast']:
        faces.setdefault((name,) + view_for(sd['cam'], at, look), set()).add(face)
CHARS = {}
for (name, view, turn), fs in faces.items():
    look_, _ = LOOKS[name]
    CHARS[(name, view, turn)] = cast.Character(D, look_, sorted(fs), turn=turn if view == 'front' else 0.45, view=view)
    print('built', name, view, turn, sorted(fs))

cards = {}
for shot, sd in SHOTS.items():
    cards[shot] = dict(cam=sd['cam'], areas=sd['areas'], cards=[])
    for name, at, lg, al, ar, face, look in sd['cast']:
        x, y, z = (tuple(at) + (0.0,))[:3]
        look_, height = LOOKS[name]
        view, turn = view_for(sd['cam'], at, look)
        ch = CHARS[(name, view, turn)]
        dm = height / 3.6
        if lg == 'sit':
            floor_px = 0.47 / dm * ch.D
            base = np.array((SPR_W / 2, SPR_H - 0.5 * D - floor_px))
        else:
            base = FEET - (0, 1.55 * ch.D)
        neck = ch.place(base, 0.0)
        arms = {}
        for side, kind in (('l', al), ('r', ar)):
            a = arm(kind, side)
            a['to'] = neck + np.array(a['to']) * ch.D
            arms[side] = a
        dirn = 0 if view == 'back' else ch.s   # seen from behind, a sitter's legs hang straight down
        pose = dict(base=base, breath=0.5, face=face, lean=0.0, tilt=0.0, toe=ch.s, legs=legs(lg, base, ch.D, FEET[1], dirn), arms=arms, blink=False)
        outs = []
        for bg in (0.0, 1.0):
            F = np.full((SPR_H, SPR_W, 3), bg, np.float32)
            ch.draw(F, pose)
            outs.append(F)
        a = np.clip(1 - (outs[1] - outs[0]).mean(axis=2), 0, 1)
        rgb = np.where(a[..., None] > 1e-3, outs[0] / np.maximum(a[..., None], 1e-3), 0)
        img = (np.dstack((np.clip(rgb, 0, 1), a)) * 255 + 0.5).astype(np.uint8)
        path = os.path.join(out, f'{shot}_{name}.png')
        Image.fromarray(img).save(path)
        cards[shot]['cards'].append(dict(name=name, image=path, at=[x, y, z], w=SPR_W / D * dm, h=SPR_H / D * dm,
                                         foot=[FEET[0] / SPR_W, FEET[1] / SPR_H], view=view, turn=turn))
        print('painted', shot, name, view, turn)
json.dump(cards, open(os.path.join(out, 'cards.json'), 'w'), indent=1)
print('cards ->', os.path.join(out, 'cards.json'))
