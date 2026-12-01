"""Character cards for the 3D style test: our painted cast (lib/cast.py) posed and saved as transparent PNGs, so the
3D scene (scene.py) can stand them in the world as flat, lit cards. Each card is cropped to the figure; cards.json
records where the feet are, so the card stands on the ground.

The colour and the transparency come from drawing each pose twice, on black and on white.
Usage: python cards.py <out_dir>
"""
import json
import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
import cast  # noqa: E402

GI = dict(hat="m1", hat_col="#5f6142", outfit="field", top_col="#77704a", belt="#a8996a", buckle="#b8a060")
GERMAN = dict(hat="stahl", hat_col="#5b6058", outfit="field", top_col="#626a5e", collar="#3f4a40", belt="#1f1c1c", buckle="#8c8c88", pockets=4)
D = 520
NTH = np.array(cast.Character.NECK_TO_HEAD)


def load_prop(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
    im[..., :3] *= im[..., 3:]
    return im


def legs(base, d, floor):
    return {'l': (base + (-0.1 * d, 0), base + (-0.13 * d, 0.78 * d), (base[0] - 0.13 * d, floor - 0.07 * d)),
            'r': (base + (0.1 * d, 0), base + (0.13 * d, 0.78 * d), (base[0] + 0.13 * d, floor - 0.07 * d))}


def card(ch, pose_fn, extra=None, w=2400, h=2600):
    """Draws a pose on black and on white; returns straight-alpha RGBA cropped to the figure, and the feet point."""
    floor, x = h - 60, w / 2
    base = np.array((x, floor - 1.55 * ch.D))
    pose = pose_fn(base, ch.place(base), floor)
    out = []
    for bg in (0.0, 1.0):
        F = np.full((h, w, 3), bg, np.float32)
        ch.draw(F, pose)
        if extra:
            extra(F, pose)
        out.append(F)
    a = np.clip(1 - (out[1] - out[0]).mean(axis=2), 0, 1)
    col = np.where(a[..., None] > 1e-3, out[0] / np.maximum(a[..., None], 1e-3), 0)
    ys, xs = np.nonzero(a > 0.02)
    y0, y1, x0, x1 = ys.min() - 8, ys.max() + 8, xs.min() - 8, xs.max() + 8
    rgba = np.dstack((np.clip(col, 0, 1), a))[y0:y1, x0:x1]
    return rgba, (float(x - x0), float(floor - y0))   # the feet's midpoint, in the crop


def save(path, rgba):
    bgra = cv2.cvtColor((rgba * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGBA2BGRA)
    cv2.imwrite(path, bgra)


if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    meta = {}
    gi = cast.Character(D, GI, ['smug', 'fresh'], turn=0.45)
    german = cast.Character(D, GERMAN, ['shock'], turn=-0.45)
    binoc = load_prop(os.path.join(ROOT, 'projects', 'ghost-army', 'art', 'binoculars.png'))

    def gi_poke(base, neck, floor):   # reaching out to poke the tank
        return dict(base=base, breath=0.5, face='smug', legs=legs(base, D, floor), toe=1,
                    arms={'l': dict(to=neck + (-0.4 * D, 0.95 * D), bend=(-1, 0.2), hand="fist"),
                          'r': dict(to=neck + (0.98 * D, 0.28 * D), bend=(0.4, 1), hand="point", ang=0.15, side=-1, front=True)})

    def gi_stand(base, neck, floor):
        return dict(base=base, breath=0.5, face='fresh', legs=legs(base, D, floor), toe=1,
                    arms={'l': dict(to=neck + (-0.4 * D, 0.95 * D), bend=(-1, 0.2), hand="fist"),
                          'r': dict(to=neck + (0.4 * D, 0.95 * D), bend=(1, 0.2), hand="fist", side=-1)})

    def german_binoc(base, neck, floor):   # binoculars up, staring
        head = neck + NTH * D
        b = head + (-0.4 * D, 0.03 * D)
        return dict(base=base, breath=0.5, face='shock', legs=legs(base, D, floor), toe=-1,
                    arms={'l': dict(to=b + (-0.08 * D, 0.16 * D), bend=(-0.3, 1), hand="fist", side=1, front=True),
                          'r': dict(to=b + (0.16 * D, 0.2 * D), bend=(0.3, 1), hand="fist", side=-1, front=True)})

    def binoculars(F, pose):
        head = german.place(pose['base']) + NTH * D
        h, w = binoc.shape[:2]
        cast.put(F, binoc, cast.affine((w / 2, h / 2), head + (-0.4 * D, 0.03 * D), -4, -0.5 * 1.05 * D / 300, 0.5 * 1.05 * D / 300))

    for name, ch, fn, extra in (('gi_poke', gi, gi_poke, None), ('gi_stand', gi, gi_stand, None), ('german', german, german_binoc, binoculars)):
        rgba, feet = card(ch, fn, extra)
        save(os.path.join(out, name + '.png'), rgba)
        # The figure's height in D (head top to soles), so every card is scaled to the same body size
        meta[name] = {'w': rgba.shape[1], 'h': rgba.shape[0], 'feet': feet, 'px_per_d': D}
        print(name, rgba.shape, feet)
    json.dump(meta, open(os.path.join(out, 'cards.json'), 'w'), indent=1)
