"""Paints the props for "Falling in love makes it harder to focus" (Zaxschool) with lib/handpaint.py, in the
painted-stickman style (projects/plant-fact/STYLE.md), and copies Jax's classroom, the chalkboard and the props it
shares with projects/all-nighter (painting them there first if needed).

New props: headphones, a heart, a music note and a thought bubble (with its two little trailing puffs). Props are
16-bit RGBA PNGs (straight alpha) saved at twice their design size.

Usage: python art.py [shared] [props] [props=name,name]   (no arguments: everything)
"""
import math
import os
import shutil
import subprocess
import sys
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
import handpaint as hp  # noqa: E402
import paintman as pm  # noqa: E402

ART = os.path.join(HERE, 'art')
LIGHT = (0.6, -0.8)
INK = pm.INK
SS = hp.SS
rgb = hp.rgb
SHARED = ('classroom_bg.png', 'classroom_fg.png', 'board_bg.png', 'laptop.png', 'clipboard.png', 'pencil.png')


def save_rgba(name, rgba):
    os.makedirs(ART, exist_ok=True)
    a = rgba[..., 3:]
    col = np.where(a > 1e-4, rgba[..., :3] / np.maximum(a, 1e-4), 0)
    out = np.dstack((np.clip(col, 0, 1), np.clip(a, 0, 1)))
    cv2.imwrite(os.path.join(ART, name), cv2.cvtColor((out * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGBA2BGRA))


def layers_rgba(cv):
    col = np.zeros((cv.H, cv.W, 3), np.float32)
    a = np.zeros((cv.H, cv.W), np.float32)
    for L in cv.layers:
        c, la = L.rgb, L.a
        col = col * (1 - la[..., None]) + c
        a = a * (1 - la) + la
    return np.dstack((col, a)).astype(np.float32)


def shared():
    """Jax's classroom, the chalkboard, the laptop, the clipboard and the pencil, from projects/all-nighter."""
    src = os.path.join(ROOT, 'projects', 'all-nighter', 'art')
    if not all(os.path.exists(os.path.join(src, n)) for n in SHARED):
        subprocess.run([sys.executable, os.path.join(ROOT, 'projects', 'all-nighter', 'art.py')], check=True)
    os.makedirs(ART, exist_ok=True)
    for n in SHARED:
        shutil.copyfile(os.path.join(src, n), os.path.join(ART, n))
    print('shared art copied', flush=True)


def heart_poly(cx, cy, r, n=96):
    u = np.linspace(0, 2 * math.pi, n, endpoint=False)
    hx = 16 * np.sin(u) ** 3
    hy = -(13 * np.cos(u) - 5 * np.cos(2 * u) - 2 * np.cos(3 * u) - np.cos(4 * u)) + 2.5
    return np.stack((cx + hx / 16 * r, cy + hy / 16 * r), 1)


def props(only=None):
    t0 = time.time()

    def sprite(name, w, h, draw):
        if only and name not in only:
            return
        cv = hp.Canvas(w, h, seed=sum(map(ord, name)) % 1000, light=LIGHT)
        L = cv.layer(brush=0.3)
        draw(L)
        save_rgba(name + '.png', layers_rgba(cv))

    # Headphones for a head of radius 200 centred at (350, 330): a padded band over the crown and two big ear cups
    def headphones(L):
        R = 200.0
        cx, cy = 350.0, 330.0
        band_o = hp.ellipse(cx, cy + 0.05 * R, 1.16 * R, 1.2 * R, 60, math.radians(192), math.radians(348))
        band_i = hp.ellipse(cx, cy + 0.05 * R, 1.04 * R, 1.08 * R, 60, math.radians(192), math.radians(348))[::-1]
        band = np.vstack((band_o, band_i))
        dark, accent = rgb('#2c2a33'), rgb('#e0567a')
        hp.paint(L, band, dark, hp.darker(dark, 0.6), rgb('#6a6676'), shade_amt=0.2, light_amt=0.2, tex=0.03, form=0.3, ink=INK, ink_w=4)
        pad = np.vstack((hp.ellipse(cx, cy + 0.05 * R, 1.13 * R, 1.17 * R, 30, math.radians(240), math.radians(300)),
                         hp.ellipse(cx, cy + 0.05 * R, 1.07 * R, 1.11 * R, 30, math.radians(240), math.radians(300))[::-1]))
        hp.paint(L, pad, accent, hp.darker(accent, 0.7), hp.lighter(accent, 0.3), shade_amt=0.15, tex=0.03)
        for sx in (-1, 1):
            x = cx + sx * 1.02 * R
            cup = hp.rrect(x - 0.17 * R, cy - 0.3 * R, x + 0.17 * R, cy + 0.32 * R, 0.14 * R)
            hp.paint(L, cup, dark, hp.darker(dark, 0.6), rgb('#77738a'), shade_amt=0.2, light_amt=0.25, tex=0.03, form=0.35, ink=INK, ink_w=4)
            hp.paint(L, hp.rrect(x - 0.1 * R, cy - 0.2 * R, x + 0.1 * R, cy + 0.22 * R, 0.08 * R), accent, hp.darker(accent, 0.7),
                     hp.lighter(accent, 0.35), shade_amt=0.15, light_amt=0.2, tex=0.02, ink=INK, ink_w=2.5)
    sprite('headphones', 700, 600, headphones)

    # A red heart (centre (100, 95), about 180 wide)
    def heart(L):
        poly = heart_poly(100, 92, 88)
        hp.paint(L, poly, rgb('#e2354b'), rgb('#a8182e'), rgb('#ff9aa6'), shade_amt=0.2, light_amt=0.18, tex=0.02, form=0.35, brush=0.2,
                 ink=INK, ink_w=4.5)
        hp.paint(L, hp.ellipse(62, 58, 16, 11, 16, rot=-0.6), rgb('#fff4f4'), tex=0.0, form=0.0, brush=0.0, opacity=0.85)
    sprite('heart', 200, 190, heart)

    # An eighth note, a little tilted
    def note(L):
        c = rgb('#3b2f5c')
        hp.paint(L, hp.ellipse(52, 158, 34, 25, 30, rot=-0.45), c, hp.darker(c, 0.6), hp.lighter(c, 0.4), shade_amt=0.15, light_amt=0.2,
                 tex=0.0, ink=INK, ink_w=3)
        hp.stroke(L, [(80, 150), (84, 26)], 9, INK)
        flag = hp.catmull([(84, 26), (118, 48), (132, 92), (120, 116), (124, 86), (104, 62), (84, 58)], n=6)
        hp.paint(L, flag, c, tex=0.0, brush=0.0, ink=INK, ink_w=3)
    sprite('note', 150, 200, note)

    # A thought bubble: a white cloud (centre (350, 240)) and its two little trailing puffs
    def bubble(L):
        puffs = [hp.ellipse(350 + 250 * math.cos(a), 240 + 150 * math.sin(a), 110 if k % 2 else 95, 95 if k % 2 else 85, 40)
                 for k, a in enumerate(np.linspace(0, 2 * math.pi, 10, endpoint=False))]
        puffs.append(hp.ellipse(350, 240, 260, 160, 60))
        cloud = hp.union_outline(puffs)
        hp.paint(L, cloud, rgb('#fbf8f2'), rgb('#d8d2e4'), rgb('#ffffff'), shade_amt=0.12, light_amt=0.1, tex=0.02, form=0.25, brush=0.15,
                 ink=INK, ink_w=6)
    sprite('bubble', 700, 480, bubble)

    def bubble_dot(L):
        hp.paint(L, hp.ellipse(40, 40, 32, 28, 30), rgb('#fbf8f2'), rgb('#d8d2e4'), shade_amt=0.12, tex=0.02, brush=0.1, ink=INK, ink_w=5)
    sprite('bubble_dot', 80, 80, bubble_dot)
    print(f'props {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    which = sys.argv[1:] or ['shared', 'props']
    for name in which:
        if name.startswith("props="):
            props(set(name[6:].split(",")))
        else:
            globals()[name]()
