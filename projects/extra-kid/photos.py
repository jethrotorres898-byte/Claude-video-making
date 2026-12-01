"""Paints the class photos for "The extra kid in every class photo" (Zaxschool, a scary story): this year's photo
(2026) and the old ones on the hallway wall (2020, 2015, 2010, 2000, 1985). Each is a printed school photo, three rows
of painted kids (lib/cast.py) standing in front of a mottled studio backdrop, with a paper border and the class and
year printed under the picture, then aged to its year (faded colours, a warm cast, softer focus, grain).

The extra kid is in every one of them, in the same sweater, never older: this year in the back row, right behind Jax;
and the further back in time, the closer to the front (2020 back row, 2010 middle row, 1985 standing in front of
everyone), as the narration has it.

Writes (all 16-bit PNGs in art/):
  photo_2026_back.png   this year's backdrop, floor and back row (everything behind the extra kid)
  photo_2026_front.png  the middle and front rows and the border (RGBA); edit.py draws the extra kid between
  photo_2026.png        the whole photo with him, for previews
  photo_<year>.png      the old photos, aged, extra kid included
  patch_<year>_<open|blink>.png  his head in the old photos, eyes open and shut, for the blink in edit.py
  photos.json           sizes and where everyone is (photo pixels)

Usage: python photos.py [year ...]      (no arguments: all of them)
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
import cast  # noqa: E402
import handpaint as hp  # noqa: E402

ART = os.path.join(HERE, 'art')
FONT = os.path.join(ROOT, 'assets', 'fonts', 'Oswald-Medium.ttf')
NTH = np.array(cast.Character.NECK_TO_HEAD)

# The extra kid: pale, neatly combed, in an old-fashioned sweater vest over a shirt and dark tie
GHOST = dict(hat="hair", hat_col="#4a3b2e", outfit="vest", top_col="#6b2f35", tie="#2b2b33", skin="#e1e7ea")
JAX = dict(hat="hair", top_col="#3f6b45")
GIRL = dict(hat="hair:long", hat_col="#5a3524", top_col="#c8607e")   # from projects/love-focus

# The layout is drawn up for kids with D = 224 on a 2304 x 1600 print and scaled with the photo's D
BASE_D, BASE_W, BASE_H = 224, 2304, 1600
BORDER = (56, 56, 56, 200)            # left, top, right, bottom
ROWS = {  # head height and the kids' slots across the photo; the rows are far enough apart that collars show
    'back': (300, [1152 + (k - 4) * 232 for k in range(9)]),
    'middle': (590, [1152 + (k - 4) * 236 for k in range(9)]),
    'front': (850, [1152 + (k - 3) * 272 for k in range(7)]),
}
BACK8 = [1152 + (k - 3.5) * 232 for k in range(8)]   # an eight-kid back row (1985, where he stands out front)
FLOOR_TOP, FLOOR_Y = 1236, 1370   # where the backdrop meets the floor; the front row's feet

# Each photo: its kids' size, where the extra kid is, the backdrop and floor colours and how it has aged
# (saturation, colour cast, contrast, lifted blacks, blur in D/200 pixels, grain)
PHOTOS = {
    2026: dict(D=300, ghost=('back', 4), backdrop='#5d7a99', floor='#86735a', age=(1.0, (1.0, 1.0, 1.0), 1.0, 0.0, 0.0, 0.006)),
    2020: dict(D=200, ghost=('back', 1), backdrop='#4f7f86', floor='#7d6b55', age=(0.9, (1.02, 1.0, 0.97), 0.96, 0.012, 0.0, 0.01)),
    2015: dict(D=120, ghost=('back', 7), backdrop='#6a6f8a', floor='#7a6a58', age=(0.84, (1.03, 1.0, 0.94), 0.94, 0.02, 0.3, 0.012)),
    2010: dict(D=200, ghost=('middle', 6), backdrop='#4a6a9a', floor='#7a6650', age=(0.74, (1.05, 1.0, 0.88), 0.9, 0.035, 0.5, 0.016)),
    2000: dict(D=120, ghost=('middle', 2), backdrop='#7a6a5a', floor='#6e5c48', age=(0.66, (1.07, 0.99, 0.84), 0.86, 0.05, 0.6, 0.018)),
    1985: dict(D=200, ghost=('stand', 2112), backdrop='#8a6a4a', floor='#6a5440', age=(0.52, (1.1, 0.95, 0.78), 0.8, 0.075, 0.9, 0.024)),
}
THIS_YEAR = 2026

HAIR_COLS = ['#2a2226', '#3b2a22', '#4f3424', '#6b4630', '#8a5f3a', '#b98a4a', '#d2ad62', '#9a4a24', '#1f1b1d', '#5a4030']
TOPS = ['#3d5a8c', '#a8456a', '#c9873a', '#6a4c8c', '#2f7f86', '#b03a3a', '#d8b640', '#5f6f7f', '#2e3a5c', '#7d8a36', '#d07a9a',
        '#4a8ac8', '#3a3a40', '#e07a4a', '#5aa070']
SHIRTS = ['#e8e4da', '#9cc2e6', '#e0b8b8', '#c8d8a8', '#f0e0a0', '#b8b0d8']
OLD_TOPS = ['#a0522d', '#c9873a', '#7d6a36', '#8a3a3a', '#3a5a7a', '#6a7a4a', '#b8a060', '#5a4a6a', '#7a4a2a']
OLD_SHIRTS = ['#e8dcc0', '#c8b088', '#a8c0d8', '#d8a888', '#b8c898', '#e0c8a0']
SMILES = ['neutral', 'fresh', 'smile', 'neutral', 'fresh', 'smile', 'laugh', 'smug', 'shy', 'content', 'fresh']


def kid_look(rng, year):
    """A random kid for that year's class: hair, top (hoodie or collared shirt), photo smile and a slight turn."""
    old = year < 2000
    r = rng.random()
    if r < 0.56:
        hat, col = 'hair', str(rng.choice(HAIR_COLS))
    elif r < 0.94:
        hat, col = 'hair:long', str(rng.choice(HAIR_COLS))
    else:
        hat, col = 'cap', str(rng.choice(OLD_TOPS if old else TOPS))
    shirt = rng.random() < (0.55 if old else 0.3)
    tops = (OLD_SHIRTS if old else SHIRTS) if shirt else (OLD_TOPS if old else TOPS)
    look = dict(hat=hat, hat_col=col, top_col=str(rng.choice(tops)))
    if shirt:
        look['outfit'] = 'work'
    return look, str(rng.choice(SMILES)), float(rng.uniform(-0.2, 0.2))


def rgb(c):
    return np.asarray(hp.rgb(c), np.float32)


# ---------- the parts of a photo ----------
def backdrop(h, w, col, rng):
    """A mottled studio backdrop, lit a little brighter in the middle."""
    def noise(cell, sigma):
        n = rng.standard_normal((h // cell + 2, w // cell + 2)).astype(np.float32)
        return cv2.resize(cv2.GaussianBlur(n, (0, 0), sigma), (w, h), interpolation=cv2.INTER_CUBIC)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    glow = np.exp(-(((xx - 0.5 * w) / (0.6 * w)) ** 2 + ((yy - 0.32 * h) / (0.65 * h)) ** 2))
    k = 0.7 + 0.36 * glow + 0.09 * noise(48, 2.5) + 0.035 * noise(8, 1.5)
    return (rgb(col) * k[..., None]).astype(np.float32)


def floor(F, K, col, w):
    y0 = int(FLOOR_TOP * K)
    h = F.shape[0] - y0
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    F[y0:] = rgb(col) * (0.82 + 0.25 * t)
    for x in np.arange(-w, 2 * w, 150 * K):   # boards receding to the backdrop
        cv2.line(F, (int(w / 2 + (x - w / 2) * 0.55), y0), (int(x), F.shape[0]), tuple(float(v) for v in rgb(col) * 0.72), max(1, int(3 * K)),
                 cv2.LINE_AA)
    F[y0:y0 + max(2, int(6 * K))] *= 0.55   # where the backdrop meets the floor


def border(F, K, year, w, h):
    """The paper border and the printed caption (drawn on a straight-alpha RGBA layer)."""
    paper = rgb('#f1ece0')
    l, t, r, b = (int(v * K) for v in BORDER)
    m = np.ones((h, w), np.float32)
    m[t:h - b, l:w - r] = 0
    yy, xx = np.mgrid[0:h, 0:w]
    tex = 1 - 0.025 * np.sin(xx * 0.05 + yy * 0.031) * np.sin(yy * 0.043)
    F[...] = F * (1 - m[..., None]) + (paper * tex[..., None]) * m[..., None]
    cv2.rectangle(F, (l - 1, t - 1), (w - r, h - b), (0.55, 0.53, 0.5), max(1, int(2 * K)), cv2.LINE_AA)
    im = Image.new('L', (w, b), 0)
    f = ImageFont.truetype(FONT, int(70 * K))
    ImageDraw.Draw(im).text((w / 2, b * 0.48), f"CLASS 6B   •   {year}", font=f, fill=255, anchor='mm')
    a = np.asarray(im).astype(np.float32)[..., None] / 255
    roi = F[h - b:]
    roi[...] = roi * (1 - a) + rgb('#3a3a40') * a
    return m


# ---------- poses ----------
def base_from_head(head, d):
    return np.asarray(head, float) - NTH * d + (0, d)


def standing(ch, head, face, tilt=0.0, arms=False):
    """Standing in a row; the arms only show in the front row (further back they are behind the kids in front)."""
    d = ch.D
    base = base_from_head(head, d)
    neck = ch.place(base)
    p = dict(base=base, face=face, tilt=tilt)
    if arms:
        p['arms'] = {'l': dict(to=neck + (-0.38 * d, 0.95 * d), bend=(-1, 0.2), hand="fist"),
                     'r': dict(to=neck + (0.38 * d, 0.95 * d), bend=(1, 0.2), hand="fist", side=-1)}
    return p


def standing_full(ch, head, face, floor_y, tilt=0.0, toe=-1):
    """Standing on the floor with the legs showing (the front row, and the extra kid out in front)."""
    p = standing(ch, head, face, tilt, arms=True)
    b, d = p['base'], ch.D
    ank = floor_y - 0.07 * d
    p['legs'] = {'l': (b + (-0.1 * d, 0), b + (-0.12 * d, 0.5 * (ank - b[1])), (b[0] - 0.13 * d, ank)),
                 'r': (b + (0.1 * d, 0), b + (0.12 * d, 0.5 * (ank - b[1])), (b[0] + 0.13 * d, ank))}
    p['toe'] = toe
    return p


def rgba_of(draw, h, w):
    """Draws onto black and onto white and recovers premultiplied RGBA: everything is composited 'over'."""
    k, wt = np.zeros((h, w, 3), np.float32), np.ones((h, w, 3), np.float32)
    draw(k)
    draw(wt)
    a = np.clip(1 - (wt - k).mean(axis=2, keepdims=True), 0, 1)
    return np.dstack((k, a))


# ---------- a whole photo ----------
def build(year):
    t0 = time.time()
    spec = PHOTOS[year]
    D = spec['D']
    K = D / BASE_D
    w, h = round(BASE_W * K), round(BASE_H * K)
    rng = np.random.default_rng(year)
    g_row, g_slot = spec['ghost']
    this = year == THIS_YEAR
    # Who stands where: (row, x, character, face, tilt)
    people = []
    painted = {}

    def kid(name, look, face, turn):
        painted[name] = cast.Character(D, look, [face], turn=turn, seed=int(rng.integers(1000)), blinks=False)
        return painted[name]

    rows = dict(ROWS)
    if g_row == 'stand':
        rows['back'] = (ROWS['back'][0], BACK8)
    n = 0
    for row, (hy, xs) in rows.items():
        for k, x in enumerate(xs):
            if row == g_row and k == g_slot:
                continue
            if this and row == 'middle' and k == 4:
                ch, face = kid('jax', JAX, 'fresh', 0.12), 'fresh'
            elif this and row == 'middle' and k == 5:
                ch, face = kid('girl', GIRL, 'shy', -0.18), 'shy'
            else:
                look, face, turn = kid_look(rng, year)
                ch = kid(f'k{n}', look, face, turn)
            people.append((row, x * K, ch, face, float(rng.uniform(-4, 4))))
            n += 1
    gface = ['stare', 'stare_blink']
    if g_row == 'stand':
        ghost = cast.Character(D * 1.12, GHOST, ['stare'], turn=-0.12, seed=3)
        g_head = np.array((g_slot * K, FLOOR_Y * K + 24 * K - 2.317 * ghost.D))
    else:
        ghost = cast.Character(D, GHOST, ['stare'], turn=0.08, seed=3)
        g_head = np.array((rows[g_row][1][g_slot] * K, rows[g_row][0] * K))
    print(f'{year}: painted {len(people)} kids and the extra kid in {time.time() - t0:.0f}s', flush=True)

    def head_of(row, x):
        return np.array((x, rows[row][0] * K))

    def draw_row(F, row):
        mine = [p for p in people if p[0] == row]
        mine.sort(key=lambda p: -abs(p[1] - w / 2))   # from the ends in, the middle kids on top
        for _, x, ch, face, tilt in mine:
            hd = head_of(row, x)
            if row == 'front':
                pose = standing_full(ch, hd, face, FLOOR_Y * K, tilt, 1 if x < w / 2 else -1)
            else:
                pose = standing(ch, hd, face, tilt)
            ch.draw(F, pose)

    def draw_ghost(F, face):
        if g_row == 'stand':
            ghost.draw(F, standing_full(ghost, g_head, face, FLOOR_Y * K + 24 * K))
        else:
            ghost.draw(F, standing(ghost, g_head, face))

    def compose(face, with_ghost=True):
        F = backdrop(h, w, spec['backdrop'], np.random.default_rng(year + 7))
        floor(F, K, spec['floor'], w)
        draw_row(F, 'back')
        if with_ghost and g_row == 'back':
            draw_ghost(F, face)
        draw_row(F, 'middle')
        if with_ghost and g_row == 'middle':
            draw_ghost(F, face)
        draw_row(F, 'front')
        if with_ghost and g_row == 'stand':
            draw_ghost(F, face)
        border(F, K, year, w, h)
        return F

    meta = dict(size=[w, h], D=D, area=[BORDER[0] * K, BORDER[1] * K, w - BORDER[2] * K, h - BORDER[3] * K],
                ghost=dict(head=[float(v) for v in g_head], D=float(ghost.D), row=g_row,
                           base=[float(v) for v in base_from_head(g_head, ghost.D)]))
    if this:
        # Layers: behind him (backdrop, floor, back row) and in front of him (middle and front rows, border)
        A = backdrop(h, w, spec['backdrop'], np.random.default_rng(year + 7))
        floor(A, K, spec['floor'], w)
        draw_row(A, 'back')

        def front(F):
            draw_row(F, 'middle')
            draw_row(F, 'front')
            m = border(F * 0, K, year, w, h)   # the border's coverage...
            paper = np.zeros_like(F)
            border(paper, K, year, w, h)       # ...and its colour
            F[...] = F * (1 - m[..., None]) + paper * m[..., None]
        B = rgba_of(front, h, w)
        save16('photo_2026_back.png', A)
        save16('photo_2026_front.png', B, alpha=True)
        full = A.copy()
        draw_ghost(full, 'stare')
        full = full * (1 - B[..., 3:]) + B[..., :3]
        save16('photo_2026.png', full)
        # Counting order: back row, middle row, front row, left to right; him last
        order = sorted(people, key=lambda p: ({'back': 0, 'middle': 1, 'front': 2}[p[0]], p[1]))
        meta['kids'] = [[float(p[1]), float(rows[p[0]][0] * K)] for p in order]
        jx = next(p for p in people if p[2] is painted['jax'])
        meta['jax'] = dict(head=[float(jx[1]), float(rows['middle'][0] * K)])
    else:
        full = age(compose('stare'), year, spec['age'], D)
        save16(f'photo_{year}.png', full)
        if year in (2020, 2010, 1985):
            shut = age(compose('stare_blink'), year, spec['age'], D)
            r = 0.85 * ghost.D
            x0, y0 = int(g_head[0] - r), int(g_head[1] - 1.05 * r)
            x1, y1 = int(g_head[0] + r), int(g_head[1] + 0.9 * r)
            save16(f'patch_{year}_open.png', full[y0:y1, x0:x1])
            save16(f'patch_{year}_blink.png', shut[y0:y1, x0:x1])
            meta['patch'] = [x0, y0, x1, y1]
    print(f'{year}: done in {time.time() - t0:.0f}s', flush=True)
    return year, meta


def age(F, year, params, D):
    """Fades a print to its year: less saturation, a colour cast, flatter contrast, lifted blacks, softer focus, grain."""
    sat, tint, con, lift, blur, grain = params
    lum = (F * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    F = lum + (F - lum) * sat
    F = F * np.asarray(tint, np.float32)
    F = (F - 0.5) * con + 0.5
    F = F + lift * (1 - F)
    if blur > 0:
        F = cv2.GaussianBlur(F, (0, 0), blur * D / 200)
    if grain > 0:
        n = np.random.default_rng(year).standard_normal(F.shape[:2]).astype(np.float32)
        F = F + cv2.GaussianBlur(n, (0, 0), 0.7)[..., None] * grain
    return np.clip(F, 0, 1).astype(np.float32)


def save16(name, img, alpha=False):
    os.makedirs(ART, exist_ok=True)
    if alpha:
        a = img[..., 3:]
        col = np.where(a > 1e-4, img[..., :3] / np.maximum(a, 1e-4), 0)
        out = cv2.cvtColor((np.clip(np.dstack((col, a)), 0, 1) * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGBA2BGRA)
    else:
        out = cv2.cvtColor((np.clip(img, 0, 1) * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGB2BGR)
    cv2.imwrite(os.path.join(ART, name), out)


if __name__ == '__main__':
    years = [int(y) for y in sys.argv[1:]] or list(PHOTOS)
    path = os.path.join(ART, 'photos.json')
    meta = json.load(open(path)) if os.path.exists(path) else {}
    with Pool(min(3, len(years))) as pool:
        for year, m in pool.imap_unordered(build, years):
            meta[str(year)] = m
    json.dump(meta, open(path, 'w'), indent=1)
    print('wrote', path)
