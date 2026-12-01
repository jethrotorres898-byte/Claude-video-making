"""Paints the sets and props for "Two girls fooled Sherlock Holmes's creator with paper fairies" (the Cottingley
Fairies, Zaxfacts) with lib/handpaint.py, in the painted-stickman style (projects/plant-fact/STYLE.md): Cottingley
Beck with its little waterfall, the family's 1917 parlour, Arthur Wright's red-lit darkroom, Arthur Conan Doyle's
study and a wooden table top; and the props: the four paper fairies (each with its white paper edge, and the back of
one), a hatpin, the Midg box camera, a magnifying glass, the magazine, the children's book, scissors, a deerstalker
and a leafy bush. "photos" puts together our own paintings of the first and the fifth fairy photographs from the beck,
the bush, the fairies and Frances (lib/cast.py), aged like 1917 prints.

Sets are 1296x2304 and saved ungraded (edit.py composites the characters and grades every frame). Backgrounds are
16-bit RGB PNGs; layers in front of the characters and the props are 16-bit RGBA PNGs (straight alpha). Props are
saved at twice their design size.

Usage: python art.py [beck] [parlour] [darkroom] [study] [table] [shared] [props] [props=name,name] [photos]   (none: all)
"""
import math
import os
import shutil
import sys
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
import handpaint as hp  # noqa: E402
import paintman as pm  # noqa: E402

PW, PH = 1296, 2304
ART = os.path.join(HERE, 'art')
LIGHT = (0.6, -0.8)
INK = pm.INK
SS = hp.SS
rgb = hp.rgb


def font(name):
    p = os.path.join(ROOT, 'assets', 'fonts', name)
    if os.path.exists(p):
        return p
    p = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', name)
    return p if os.path.exists(p) else os.path.join(ROOT, 'assets', 'fonts', 'Oswald-Bold.ttf')


ANTON, OSWALD, SERIF, SERIF_I, TYPE = 'Anton-Regular.ttf', 'Oswald-Bold.ttf', 'georgiab.ttf', 'georgiai.ttf', 'courbd.ttf'


# ---------- helpers (as in projects/mincemeat/art.py) ----------
def save_rgb(name, img):
    os.makedirs(ART, exist_ok=True)
    cv2.imwrite(os.path.join(ART, name), cv2.cvtColor((np.clip(img, 0, 1) * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGB2BGR))


def save_rgba(name, rgba):
    os.makedirs(ART, exist_ok=True)
    a = rgba[..., 3:]
    col = np.where(a > 1e-4, rgba[..., :3] / np.maximum(a, 1e-4), 0)
    out = np.dstack((np.clip(col, 0, 1), np.clip(a, 0, 1)))
    cv2.imwrite(os.path.join(ART, name), cv2.cvtColor((out * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGBA2BGRA))


def layers_rgba(cv, full=False):
    col = np.zeros((cv.H, cv.W, 3), np.float32)
    a = np.zeros((cv.H, cv.W), np.float32)
    for L in cv.layers:
        c, la = L.rgb, L.a
        if L.blur > 0:
            c = cv2.GaussianBlur(c, (0, 0), L.blur * SS)
            la = cv2.GaussianBlur(la, (0, 0), L.blur * SS)
        if L.mode == "add":
            col += c * np.clip(a, 0, 1)[..., None]
            continue
        col = col * (1 - la[..., None]) + c
        a = a * (1 - la) + la
    out = np.dstack((col, a))
    if not full:
        out = cv2.resize(out, (cv.w, cv.h), interpolation=cv2.INTER_AREA)
    return out.astype(np.float32)


def gradient(L, x0, y0, x1, y1, stops, poly=None, horizontal=False):
    X0, Y0, X1, Y1 = (int(round(v * SS)) for v in (x0, y0, x1, y1))
    h, w = Y1 - Y0, X1 - X0
    t = (np.arange(w) / max(w - 1, 1))[None, :].repeat(h, 0) if horizontal else (np.arange(h) / max(h - 1, 1))[:, None].repeat(w, 1)
    ts = [s for s, _ in stops]
    col = np.stack([np.interp(t, ts, [rgb(c)[k] for _, c in stops]) for k in range(3)], -1).astype(np.float32)
    if poly is None:
        m = np.ones((h, w), np.float32)
    else:
        m = np.zeros((h, w), np.uint8)
        q = np.round((np.asarray(poly, np.float64) * SS - (X0, Y0)) * 16).astype(np.int32).reshape(-1, 1, 2)
        cv2.fillPoly(m, [q], 255, cv2.LINE_AA, 4)
        m = m.astype(np.float32) / 255
    L.put(X0, Y0, col, m)


def text_img(text, name, size, color, stroke=0, stroke_color="#000000", rot=0.0, spacing=0, align='center'):
    f = ImageFont.truetype(font(name), int(size * SS))
    d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    box_ = d0.multiline_textbbox((0, 0), text, font=f, stroke_width=int(stroke * SS), spacing=spacing, align=align)
    w, h = int(math.ceil(box_[2] - box_[0])) + 8, int(math.ceil(box_[3] - box_[1])) + 8
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).multiline_text((4 - box_[0], 4 - box_[1]), text, font=f, fill=color, stroke_width=int(stroke * SS),
                                       stroke_fill=stroke_color, spacing=spacing, align=align)
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
    return np.asarray(img).astype(np.float32) / 255


def put_text(L, text, name, size, color, cx, cy, opacity=1.0, **kw):
    img = text_img(text, name, size, color, **kw)
    hp.image(L, img, cx - img.shape[1] / SS / 2, cy - img.shape[0] / SS / 2, opacity)


def glow(L, x, y, rx, ry, col, blur, opacity=1.0):
    hp.soft(L, hp.ellipse(x, y, rx, ry, 48), rgb(col) if isinstance(col, str) else col, blur, opacity)


def box(L, x0, y0, x1, y1, base, r=6, ink_w=3.0, **kw):
    base = rgb(base) if isinstance(base, str) else base
    hp.paint(L, hp.rrect(x0, y0, x1, y1, r), base, hp.darker(base, 0.7, 0.08), hp.lighter(base, 0.25), ink=INK, ink_w=ink_w, **kw)


def lines(L, x0, x1, y0, n, gap, width=2.5, col='#55504a', seed=0, opacity=0.7):
    """Rows of print or handwriting: wavy grey strokes of varying length."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        xe = x1 - rng.uniform(0, 0.35) * (x1 - x0) if k < n - 1 else x0 + 0.5 * (x1 - x0)
        xs = np.linspace(x0, xe, 24)
        ys = y0 + k * gap + 1.5 * np.sin(xs / 9 + k)
        hp.stroke(L, np.stack((xs, ys), 1), width, rgb(col), opacity=opacity)


def blob(L, x, y, rx, ry, col, ink_w=0.0, rot=0.0, **kw):
    col = rgb(col) if isinstance(col, str) else col
    hp.paint(L, hp.ellipse(x, y, rx, ry, 40, rot=rot), col, hp.darker(col, 0.68, 0.1), hp.lighter(col, 0.25), shade_amt=0.18, light_amt=0.08,
             ink=INK if ink_w else None, ink_w=ink_w, **kw)


def leaves(L, cx, cy, rx, ry, cols, n, seed, size=(26, 48), ink=0.0):
    """A clump of foliage: many small leaf blobs in a few greens."""
    rng = np.random.default_rng(seed)
    for _ in range(n):
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0, 1))
        x, y = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
        s = rng.uniform(*size)
        blob(L, x, y, s, s * rng.uniform(0.55, 0.8), cols[int(rng.integers(len(cols)))], ink_w=ink, rot=rng.uniform(0, math.pi), tex=0.03,
             brush=0.0)


def fern(L, x, y, length, ang, col='#4a7a3a', width=4.0, seed=0):
    """A fern frond: a curved stem with pairs of leaflets that shrink toward the tip."""
    rng = np.random.default_rng(seed)
    c = rgb(col)
    tip = (x + length * math.cos(ang), y + length * math.sin(ang))
    mid = (x + 0.5 * length * math.cos(ang) - 0.12 * length * math.sin(ang), y + 0.5 * length * math.sin(ang) + 0.12 * length * math.cos(ang))
    stem = hp.quad((x, y), mid, tip, 20)
    hp.stroke(L, stem, width, hp.darker(c, 0.7))
    for k in range(2, len(stem) - 1, 2):
        p, q = np.asarray(stem[k]), np.asarray(stem[k + 1])
        d = (q - p) / (np.hypot(*(q - p)) + 1e-9)
        n = np.array((-d[1], d[0]))
        ln = (1 - k / len(stem)) * 0.3 * length * rng.uniform(0.8, 1.1)
        for side in (-1, 1):
            hp.stroke(L, [p, p + side * n * ln + d * ln * 0.4], width * 1.6, hp.lighter(c, rng.uniform(0, 0.2)), taper=0.6)


# ---------- Cottingley Beck ----------
# The stream at the bottom of the garden: woods behind, a little waterfall into a pool, the beck running down toward
# the camera between grassy banks. Frances stands in it with her feet at BECK_FEET.
BECK_FEET = 2060
FALL = (470, 905, 830, 1270)      # the waterfall: x0, top, x1, bottom


def beck():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=501, light=LIGHT)
    L = cv.layer(blur=1.6, brush=0.3)
    gradient(L, 0, 0, PW, 1300, [(0, '#d6e2b4'), (0.3, '#97b46e'), (0.7, '#5f7f44'), (1, '#46643a')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1300, 0), 0.4, 120, angle=math.pi / 2, seed=3, warm="#f0f2c8", cool="#24381e")
    for x, w in ((90, 70), (330, 50), (1010, 64), (1210, 80)):   # tree trunks far back
        trunk = np.array([(x - w / 2, 1150), (x - w * 0.35, 300), (x - w * 0.2, -20), (x + w * 0.2, -20), (x + w * 0.35, 300), (x + w / 2, 1150)])
        hp.paint(L, trunk, rgb('#5a5a48'), rgb('#3a3a2e'), rgb('#8a8a70'), shade_amt=0.2, light_amt=0.1, tex=0.05, brush=0.4, brush_dir=math.pi / 2)
    L2 = cv.layer(blur=0.8, brush=0.3)
    for k, (cx, cy) in enumerate(((140, 260), (420, 160), (700, 220), (980, 150), (1220, 300), (260, 560), (1100, 600))):
        leaves(L2, cx, cy, 260, 190, ['#4e7a3c', '#5f8c48', '#3e6432', '#78a052'], 70, seed=10 + k, size=(30, 60))
    # The rocks around the fall, with moss
    L3 = cv.layer(blur=0.3, brush=0.3)
    stone = rgb('#7a7468')
    for (x, y, rx, ry) in ((360, 1000, 170, 130), (940, 990, 180, 140), (400, 1200, 150, 110), (900, 1210, 160, 110), (560, 900, 120, 60),
                           (760, 895, 130, 60)):
        hp.paint(L3, hp.ellipse(x, y, rx, ry, 40), stone, hp.darker(stone, 0.55), hp.lighter(stone, 0.35), shade_amt=0.3, light_amt=0.2, tex=0.06,
                 form=0.4, brush=0.4, ink=INK, ink_w=3.5)
        hp.paint(L3, hp.ellipse(x - rx * 0.2, y - ry * 0.55, rx * 0.7, ry * 0.3, 30), rgb('#6a8a3a'), tex=0.05, brush=0.3, opacity=0.8)
    # The waterfall and the pool
    x0, ty, x1, by = FALL
    sheet = np.array([(x0 + 20, ty), (x1 - 20, ty), (x1 + 10, by), (x0 - 10, by)], float)
    gradient(L3, x0 - 10, ty, x1 + 10, by, [(0, '#b8d0d4'), (1, '#e8f2f2')], poly=sheet)
    rng = np.random.default_rng(5)
    for x in np.linspace(x0 + 10, x1 - 10, 26):
        hp.stroke(L3, [(x + rng.uniform(-4, 4), ty + rng.uniform(0, 40)), (x + rng.uniform(-8, 8), by - rng.uniform(0, 30))], rng.uniform(3, 7),
                  rgb('#ffffff'), opacity=rng.uniform(0.35, 0.8))
    gradient(L3, 0, 1260, PW, 1420, [(0, '#5a8088'), (1, '#46686e')], poly=hp.ellipse(648, 1330, 560, 95, 60))
    glow(L3, 648, 1285, 260, 50, '#ffffff', 18, 0.9)   # foam where the water lands
    # The beck, running toward the camera, between grassy banks
    water = np.array([(380, 1360), (920, 1360), (1080, 1700), (1250, 2304), (40, 2304), (220, 1700)], float)
    gradient(L3, 40, 1360, 1250, PH, [(0, '#5e868c'), (0.5, '#4e7a80'), (1, '#3a6066')], poly=water)
    for k in range(40):
        y = rng.uniform(1400, 2290)
        half = 140 + (y - 1360) * 0.45
        cx = 648 + rng.uniform(-0.6, 0.6) * half
        w = rng.uniform(30, 110)
        hp.stroke(L3, hp.quad((cx - w, y), (cx, y - 6), (cx + w, y), 10), rng.uniform(2, 4), rgb('#d8eef0'), opacity=rng.uniform(0.3, 0.7))
    for (x, y, rx, ry) in ((420, 1560, 50, 26), (840, 1640, 60, 30), (300, 1900, 80, 36), (1000, 1980, 90, 40), (640, 2200, 110, 44)):
        hp.paint(L3, hp.ellipse(x, y, rx, ry, 30), stone, hp.darker(stone, 0.6), hp.lighter(stone, 0.4), shade_amt=0.3, light_amt=0.25, tex=0.05,
                 form=0.4, ink=INK, ink_w=3)
    for side in (-1, 1):
        bank = np.array([(648 + side * 270, 1360), (648 + side * 900, 1250), (648 + side * 900, PH + 10), (648 + side * 610, PH + 10),
                         (648 + side * 430, 1700)], float)
        g = rgb('#6a9446')
        hp.paint(L3, bank, g, hp.darker(g, 0.6), hp.lighter(g, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.06, brush=0.5, brush_dir=-math.pi / 2,
                 ink=INK, ink_w=3)
        for k in range(16):
            fx = 648 + side * rng.uniform(330, 640)
            fy = rng.uniform(1300, 2300)
            if side * (fx - 648) < 270 + (fy - 1360) * 0.3:
                continue
            fern(L3, fx, fy, rng.uniform(110, 200), -math.pi / 2 + side * rng.uniform(0.2, 0.9), seed=int(rng.integers(1000)))
        for k in range(40):   # wildflowers: harebells, buttercups, daisies
            fx = 648 + side * rng.uniform(360, 640)
            fy = rng.uniform(1320, 2280)
            c = ['#8a7ad0', '#f2d24a', '#ffffff'][k % 3]
            hp.paint(L3, hp.ellipse(fx, fy, 9, 8, 12), rgb(c), tex=0.0, brush=0.0, ink=INK, ink_w=1.5)
    La = cv.layer(mode="add")   # dappled sunlight
    for k in range(14):
        glow(La, rng.uniform(0, PW), rng.uniform(200, 2200), rng.uniform(60, 160), rng.uniform(30, 80), (0.12, 0.11, 0.06), 40)
    bg = hp.finish(cv, bg="#6a8a4a", grade=False, as_float=True, bloom=0.15)
    save_rgb('beck_bg.png', bg)
    print(f'beck {time.time() - t0:.0f}s', flush=True)


# ---------- the parlour, 1917 ----------
# A Yorkshire family's front room: sprigged wallpaper, a black kitchen range with a mantel clock, a lace-curtained
# window, floorboards and a rag rug. People stand with their feet at PARLOUR_FLOOR.
PARLOUR_FLOOR = 2140


def parlour():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=511, light=LIGHT)
    L = cv.layer(blur=1.0, brush=0.3)
    gradient(L, 0, 0, PW, 1560, [(0, '#e2d6b4'), (1, '#cbbd98')])
    rng = np.random.default_rng(7)
    for gy in np.arange(60, 1520, 120):   # wallpaper sprigs
        for gx in np.arange(40 + (60 if int(gy / 120) % 2 else 0), PW, 120):
            x, y = gx + rng.uniform(-6, 6), gy + rng.uniform(-6, 6)
            hp.stroke(L, hp.quad((x, y + 16), (x + 6, y + 4), (x + 2, y - 10), 8), 3, rgb('#7a9a68'), opacity=0.7)
            for a in (-0.6, 0.6):
                hp.stroke(L, [(x + 3, y + 2), (x + 3 + 12 * math.sin(a), y + 2 - 8)], 4, rgb('#8aa874'), opacity=0.6)
            hp.paint(L, hp.ellipse(x + 2, y - 12, 7, 6, 12), rgb('#c8707a'), tex=0.0, brush=0.0, opacity=0.8)
    L2 = cv.layer(blur=0.5, brush=0.3)
    box(L2, -10, 1540, PW + 10, 1580, '#6b4a2e', r=2, ink_w=3)    # dado rail
    gradient(L2, 0, 1580, PW, 1900, [(0, '#6e5038'), (1, '#5a3e2a')])
    for x in np.arange(30, PW, 260):
        box(L2, x, 1610, x + 210, 1860, '#664830', r=4, ink_w=2.0)
    gradient(L2, 0, 1900, PW, PH, [(0, '#7a5434'), (1, '#5c3c24')])   # floorboards
    for k, y in enumerate(np.cumsum([0, 40, 48, 58, 70, 84, 100])):
        hp.stroke(L2, [(0, 1900 + y), (PW, 1900 + y)], 2.5, rgb('#4a3020'), opacity=0.5)
    hp.stroke(L2, [(0, 1902), (PW, 1902)], 6, INK)
    rug = hp.ellipse(700, 2150, 420, 110, 60)
    hp.paint(L2, rug, rgb('#9a4a3a'), rgb('#6a2a22'), rgb('#c87a5a'), shade_amt=0.2, tex=0.08, brush=0.5, ink=INK, ink_w=3)
    for r in (0.75, 0.5):
        hp.stroke(L2, hp.ellipse(700, 2150, 420 * r, 110 * r, 60), 6, rgb('#d8a860'), closed=True, opacity=0.7)
    # The black range with a fire, and the mantel above it
    box(L2, 50, 1080, 520, 1902, '#2a2a2e', r=6, ink_w=4)
    box(L2, 90, 1300, 300, 1560, '#3a3a40', r=8, ink_w=3)            # oven door
    box(L2, 330, 1360, 480, 1560, '#1a1a1e', r=6, ink_w=3)            # the fire
    hp.paint(L2, hp.ellipse(405, 1500, 55, 45, 24), rgb('#f08a2a'), rgb('#c0401a'), rgb('#ffd27a'), shade_amt=0.2, light_amt=0.3, tex=0.03)
    for x in np.arange(345, 470, 22):
        hp.stroke(L2, [(x, 1370), (x, 1555)], 5, rgb('#101012'))
    box(L2, 20, 1040, 560, 1090, '#6b4a2e', r=4, ink_w=3.5)          # mantel shelf
    hp.paint(L2, hp.rrect(220, 860, 340, 1040, 30), rgb('#5a3a22'), ink=INK, ink_w=3)   # mantel clock
    hp.paint(L2, hp.ellipse(280, 930, 44, 44, 30), rgb('#f2ead6'), ink=INK, ink_w=3)
    hp.stroke(L2, [(280, 930), (280, 900)], 4, INK)
    hp.stroke(L2, [(280, 930), (302, 940)], 4, INK)
    for x in (90, 480):                                              # brass candlesticks
        hp.paint(L2, hp.rrect(x - 12, 940, x + 12, 1040, 4), rgb('#c8a050'), ink=INK, ink_w=2.5)
        hp.paint(L2, hp.rrect(x - 8, 890, x + 8, 945, 3), rgb('#f4efe2'), ink=INK, ink_w=2)
    box(L2, 380, 900, 460, 1040, '#4a3a2a', r=3, ink_w=3)            # a framed photo
    gradient(L2, 392, 912, 448, 1028, [(0, '#b8a888'), (1, '#7a6a52')])
    # The window with lace curtains, the garden outside
    wx0, wy0, wx1, wy1 = 760, 420, 1180, 1100
    gradient(L2, wx0, wy0, wx1, wy1, [(0, '#dceaf0'), (0.6, '#b8d4a0'), (1, '#7aa060')])
    leaves(L2, 900, 1000, 160, 80, ['#5f8c48', '#78a052'], 30, seed=21, size=(20, 40))
    hp.stroke(L2, hp.rrect(wx0, wy0, wx1, wy1, 2), 14, rgb('#f0ece0'), closed=True)
    hp.stroke(L2, [((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], 10, rgb('#f0ece0'))
    hp.stroke(L2, [(wx0, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)], 10, rgb('#f0ece0'))
    for (a, b) in ((wx0 - 70, wx0 + 60), (wx1 - 60, wx1 + 70)):
        lace = np.array([(a, wy0 - 40), (b, wy0 - 40), (b - 10, wy1 + 60), (a + 10, wy1 + 60)], float)
        hp.paint(L2, lace, rgb('#f6f4ec'), rgb('#d8d2c2'), shade_amt=0.15, tex=0.05, brush=0.3, brush_dir=math.pi / 2, opacity=0.85, ink=INK, ink_w=2.5)
        for y in np.arange(wy0, wy1 + 40, 34):
            hp.stroke(L2, [(a + 14, y), (b - 14, y + 6)], 2, rgb('#c8c0ae'), opacity=0.5)
    hp.stroke(L2, [(wx0 - 90, wy0 - 42), (wx1 + 90, wy0 - 42)], 10, rgb('#6b4a2e'))
    La = cv.layer(mode="add")
    glow(La, 970, 760, 420, 520, (0.12, 0.12, 0.09), 160)
    glow(La, 405, 1500, 180, 160, (0.18, 0.08, 0.02), 60)
    bg = hp.finish(cv, bg="#cbbd98", grade=False, as_float=True, bloom=0.12)
    save_rgb('parlour_bg.png', bg)
    print(f'parlour {time.time() - t0:.0f}s', flush=True)


# ---------- the darkroom ----------
# Lit only by a red safelight: shelves of bottles, the door ajar on the left (a crack of daylight). darkroom_fg is the
# bench with the three developing trays; its top is at DARK_BENCH, and the middle tray's liquid is TRAY (x0, y0, x1, y1).
DARK_BENCH = 1560
TRAY = (500, 1600, 800, 1700)


def darkroom():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=521, light=(0.0, -1.0))
    L = cv.layer(blur=1.0, brush=0.3)
    gradient(L, 0, 0, PW, PH, [(0, '#3e1a14'), (0.5, '#2e120e'), (1, '#1a0a08')])
    hp.brush_over(L, hp.rrect(0, 0, PW, PH, 0), 0.3, 90, angle=math.pi / 2, seed=6, warm="#6a2a1a", cool="#0a0404")
    L2 = cv.layer(blur=0.5, brush=0.3)
    rng = np.random.default_rng(9)
    for sy in (640, 940):
        box(L2, 300, sy, 1250, sy + 26, '#4a2418', r=2, ink_w=3)
        x = 330
        while x < 1210:
            w, h = rng.uniform(40, 80), rng.uniform(90, 170)
            c = ['#5a2a10', '#3a4a2a', '#6a3a1a', '#4a2a2a'][int(rng.integers(4))]
            hp.paint(L2, hp.rrect(x, sy - h, x + w, sy, 8), rgb(c), rgb('#1a0a06'), rgb('#c84a2a'), shade_amt=0.3, light_amt=0.25, tex=0.03,
                     ink=INK, ink_w=2.5)
            hp.paint(L2, hp.rrect(x + w * 0.3, sy - h - 24, x + w * 0.7, sy - h + 2, 3), rgb('#2a1a14'), ink=INK, ink_w=2)
            box(L2, x + 6, sy - h * 0.6, x + w - 6, sy - h * 0.3, '#c8b090', r=2, ink_w=1.5)
            x += w + rng.uniform(10, 30)
    # The door, ajar, with a crack of daylight
    box(L2, -20, 560, 230, 1900, '#3a1c12', r=4, ink_w=4)
    hp.paint(L2, np.array([(230, 560), (246, 560), (246, 1900), (230, 1900)], float), rgb('#fff2d0'), tex=0.0, brush=0.0)
    # The safelight
    hp.stroke(L2, [(760, 0), (760, 220)], 6, INK)
    box(L2, 660, 220, 860, 380, '#2a1a16', r=10, ink_w=4)
    box(L2, 690, 250, 830, 350, '#ff3a1e', r=6, ink_w=3, light_amt=0.3)
    La = cv.layer(mode="add")
    glow(La, 760, 300, 520, 420, (0.5, 0.06, 0.03), 140)
    glow(La, 760, 1500, 700, 500, (0.22, 0.03, 0.02), 220)
    glow(La, 300, 1500, 160, 700, (0.18, 0.15, 0.1), 80)
    bg = hp.finish(cv, bg="#2e120e", grade=False, as_float=True, bloom=0.2)
    save_rgb('darkroom_bg.png', bg)
    # The bench with the trays
    cf = hp.Canvas(PW, PH, seed=522, light=(0.0, -1.0))
    Ld = cf.layer(brush=0.35)
    wood = rgb('#4a2418')
    hp.paint(Ld, hp.rrect(-20, DARK_BENCH, PW + 20, DARK_BENCH + 50, 6), hp.lighter(wood, 0.15), hp.darker(wood, 0.6), shade_amt=0.15, tex=0.05,
             brush=0.4, brush_dir=0.0, ink=INK, ink_w=4)
    hp.paint(Ld, np.array([(-20, DARK_BENCH + 50), (PW + 20, DARK_BENCH + 50), (PW + 20, PH + 10), (-20, PH + 10)], float), wood, hp.darker(wood, 0.5),
             shade_amt=0.2, tex=0.05, brush=0.45, brush_dir=0.0, ink=INK, ink_w=4)
    for k, x0 in enumerate((130, 480, 830)):
        rim = np.array([(x0, DARK_BENCH + 20), (x0 + 340, DARK_BENCH + 20), (x0 + 360, DARK_BENCH + 160), (x0 - 20, DARK_BENCH + 160)], float)
        hp.paint(Ld, rim, rgb('#e8e2d8'), rgb('#9a8a80'), rgb('#ffffff'), shade_amt=0.2, light_amt=0.15, tex=0.02, ink=INK, ink_w=4)
        liquid = np.array([(x0 + 20, DARK_BENCH + 40), (x0 + 320, DARK_BENCH + 40), (x0 + 336, DARK_BENCH + 140), (x0 + 4, DARK_BENCH + 140)], float)
        hp.paint(Ld, liquid, rgb('#5a3a2e'), rgb('#3a2018'), rgb('#9a5a3a'), shade_amt=0.15, light_amt=0.2, tex=0.02, brush=0.0)
    La2 = cf.layer(mode="add")
    glow(La2, 650, DARK_BENCH + 80, 600, 160, (0.25, 0.03, 0.02), 90)
    save_rgba('darkroom_fg.png', layers_rgba(cf))
    print(f'darkroom {time.time() - t0:.0f}s', flush=True)


# ---------- Arthur Conan Doyle's study ----------
# Bookshelves either side of a curtained window; study_fg is his desk (top at STUDY_DESK) with a green lamp, an
# inkwell, papers and a pipe.
STUDY_DESK = 1520


def study():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=531, light=LIGHT)
    L = cv.layer(blur=1.0, brush=0.3)
    gradient(L, 0, 0, PW, PH, [(0, '#3e4e3a'), (0.6, '#33402f'), (1, '#262f22')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1500, 0), 0.35, 90, angle=math.pi / 2, seed=8, warm="#7a8a5a", cool="#141a10")
    L2 = cv.layer(blur=0.5, brush=0.3)
    rng = np.random.default_rng(12)
    for (sx0, sx1) in ((0, 380), (916, PW)):   # bookshelves
        box(L2, sx0 - 10, 240, sx1 + 10, 1560, '#4a2e1a', r=4, ink_w=4)
        for sy in np.arange(470, 1500, 240):
            box(L2, sx0, sy, sx1, sy + 22, '#5e3c24', r=2, ink_w=2.5)
            x = sx0 + 20
            while x < sx1 - 30:
                w, h = rng.uniform(22, 44), rng.uniform(150, 205)
                c = ['#7a2a24', '#2a4a6a', '#3a5a32', '#8a6a2a', '#5a2a4a', '#6a4a2a'][int(rng.integers(6))]
                tilt = rng.uniform(-0.06, 0.06) if rng.random() < 0.15 else 0.0
                spine = hp.rot(hp.rrect(x, sy - h, x + w, sy, 3), tilt, (x, sy))
                hp.paint(L2, spine, rgb(c), hp.darker(rgb(c), 0.6), hp.lighter(rgb(c), 0.3), shade_amt=0.2, light_amt=0.15, tex=0.03, ink=INK, ink_w=2)
                hp.stroke(L2, [(x + 4, sy - h * 0.8), (x + w - 4, sy - h * 0.8)], 3, rgb('#d8b860'), opacity=0.8)
                x += w + rng.uniform(1, 5)
    # The window with heavy red curtains
    wx0, wy0, wx1, wy1 = 470, 360, 826, 1040
    gradient(L2, wx0, wy0, wx1, wy1, [(0, '#e0ecf0'), (0.7, '#b0c8a8'), (1, '#88a878')])
    hp.stroke(L2, hp.rrect(wx0, wy0, wx1, wy1, 2), 12, rgb('#4a2e1a'), closed=True)
    hp.stroke(L2, [((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], 8, rgb('#4a2e1a'))
    hp.stroke(L2, [(wx0, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)], 8, rgb('#4a2e1a'))
    for (a, b) in ((wx0 - 60, wx0 + 40), (wx1 - 40, wx1 + 60)):
        c = rgb('#7a2a2a')
        drape = np.array([(a, wy0 - 50), (b, wy0 - 50), (b - 6, wy1 + 120), (a + 6, wy1 + 120)], float)
        hp.paint(L2, drape, c, hp.darker(c, 0.55), hp.lighter(c, 0.25), shade_amt=0.25, tex=0.05, brush=0.4, brush_dir=math.pi / 2, ink=INK, ink_w=3)
        for x in np.linspace(a + 18, b - 18, 3):
            hp.stroke(L2, [(x, wy0 - 40), (x + 3, wy1 + 110)], 5, hp.darker(c, 0.55), opacity=0.7)
    hp.stroke(L2, [(wx0 - 80, wy0 - 52), (wx1 + 80, wy0 - 52)], 12, rgb('#b8954a'))
    La = cv.layer(mode="add")
    glow(La, 648, 700, 340, 460, (0.12, 0.13, 0.12), 140)
    glow(La, 1000, 1450, 420, 300, (0.2, 0.15, 0.06), 160)
    bg = hp.finish(cv, bg="#33402f", grade=False, as_float=True, bloom=0.12)
    save_rgb('study_bg.png', bg)
    # The desk
    cf = hp.Canvas(PW, PH, seed=532, light=LIGHT)
    Ld = cf.layer(brush=0.35)
    wood = rgb('#5a3420')
    hp.paint(Ld, hp.rrect(-20, STUDY_DESK, PW + 20, STUDY_DESK + 60, 6), hp.lighter(wood, 0.15), hp.darker(wood, 0.6), shade_amt=0.15, tex=0.05,
             brush=0.4, brush_dir=0.0, ink=INK, ink_w=4)
    hp.paint(Ld, np.array([(-20, STUDY_DESK + 60), (PW + 20, STUDY_DESK + 60), (PW + 20, PH + 10), (-20, PH + 10)], float), wood,
             hp.darker(wood, 0.55), shade_amt=0.2, tex=0.05, brush=0.45, brush_dir=0.0, ink=INK, ink_w=4)
    for (x0_, x1_) in ((60, 560), (740, 1240)):
        box(Ld, x0_, STUDY_DESK + 130, x1_, STUDY_DESK + 420, '#4a2a18', r=6, ink_w=3)
        box(Ld, (x0_ + x1_) / 2 - 60, STUDY_DESK + 260, (x0_ + x1_) / 2 + 60, STUDY_DESK + 285, '#c8a860', r=4, ink_w=2.5)
    hp.paint(Ld, np.array([(0, STUDY_DESK + 4), (PW, STUDY_DESK + 4), (PW, STUDY_DESK + 30), (0, STUDY_DESK + 30)], float), rgb('#2e5a3a'),
             tex=0.04, brush=0.3, opacity=0.9)   # the green leather top's edge
    hp.stroke(Ld, [(1080, STUDY_DESK), (1080, STUDY_DESK - 200)], 10, rgb('#b8954a'))   # banker's lamp
    hp.paint(Ld, hp.ellipse(1080, STUDY_DESK - 6, 70, 16, 24), rgb('#b8954a'), ink=INK, ink_w=3)
    hp.paint(Ld, hp.ellipse(1080, STUDY_DESK - 226, 120, 40, 40), rgb('#2e6a46'), hp.darker(rgb('#2e6a46'), 0.6), rgb('#6ab08a'), shade_amt=0.2,
             light_amt=0.2, ink=INK, ink_w=3.5)
    hp.paint(Ld, hp.rrect(160, STUDY_DESK - 70, 230, STUDY_DESK + 2, 10), rgb('#1e1e26'), ink=INK, ink_w=3)   # inkwell and pen
    hp.stroke(Ld, [(195, STUDY_DESK - 60), (250, STUDY_DESK - 190)], 5, rgb('#e8e2d2'))
    for k, (x, ang) in enumerate(((430, -0.06), (520, 0.05), (610, -0.02))):
        page = hp.rot(hp.rrect(x - 90, STUDY_DESK - 14, x + 90, STUDY_DESK + 6, 2), ang, (x, STUDY_DESK))
        hp.paint(Ld, page, rgb('#f2ecdc'), ink=INK, ink_w=2)
    hp.paint(Ld, hp.ellipse(880, STUDY_DESK - 20, 40, 22, 20), rgb('#3a2418'), ink=INK, ink_w=3)   # a pipe
    hp.stroke(Ld, hp.quad((880, STUDY_DESK - 30), (830, STUDY_DESK - 40), (790, STUDY_DESK - 20)), 8, rgb('#2a1a12'))
    La3 = cf.layer(mode="add")
    glow(La3, 1080, STUDY_DESK - 120, 280, 200, (0.22, 0.18, 0.08), 70)
    save_rgba('study_fg.png', layers_rgba(cf))
    print(f'study {time.time() - t0:.0f}s', flush=True)


# ---------- a wooden table top (for the photos, the book and the scissors) ----------
def table():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=541, light=LIGHT)
    L = cv.layer(blur=0.6, brush=0.4)
    gradient(L, 0, 0, PW, PH, [(0, '#7a5232'), (0.5, '#6a4428'), (1, '#55361e')])
    rng = np.random.default_rng(14)
    for y in np.arange(0, PH, 260):   # planks
        hp.stroke(L, [(0, y), (PW, y + rng.uniform(-4, 4))], 4, rgb('#3e2614'), opacity=0.8)
        for k in range(10):   # grain
            yy = y + rng.uniform(15, 245)
            xs = np.linspace(0, PW, 30)
            ys = yy + 6 * np.sin(xs / rng.uniform(80, 200) + rng.uniform(0, 6))
            hp.stroke(L, np.stack((xs, ys), 1), rng.uniform(1.5, 3.5), rgb('#4e3018'), opacity=rng.uniform(0.2, 0.5))
    La = cv.layer(mode="add")
    glow(La, 648, 900, 700, 900, (0.12, 0.09, 0.05), 300)
    bg = hp.finish(cv, bg="#6a4428", grade=False, as_float=True, bloom=0.1)
    save_rgb('table_bg.png', bg)
    print(f'table {time.time() - t0:.0f}s', flush=True)


def shared():
    """The envelope, from projects/eiffel-con."""
    os.makedirs(ART, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, 'projects', 'eiffel-con', 'art', 'envelope.png'), os.path.join(ART, 'envelope.png'))
    print('shared props copied', flush=True)


# ---------- props ----------
PAPER = '#f4efe2'
# The four fairies: dress colour, wing tint, hair colour, pose; the fairy's head is FAIRY_D across, centred on
# FAIRY_HEAD in its 240 x 300 design
FAIRY_D, FAIRY_HEAD = 64, (120, 92)
FAIRIES = {
    'fairy1': ('#f2b8c8', '#f4d8f0', '#c8904a', 'arms_up'),
    'fairy2': ('#b8d4f2', '#d8f0f4', '#3a2a20', 'leap'),
    'fairy3': ('#f2e2a0', '#f0f4d8', '#8a4a2a', 'pipe'),
    'fairy4': ('#c8eab8', '#e0f4e8', '#d8b060', 'twirl'),
}


def paper_edge(rgba, margin, col=PAPER, back=False):
    """Adds the white edge a pair of scissors leaves around a paper cutout (back: just the paper, seen from behind)."""
    a = rgba[..., 3]
    k = 2 * int(margin) + 1
    m = cv2.dilate((a > 0.04).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    m = cv2.GaussianBlur(m, (0, 0), 0.8)
    pc = np.asarray(rgb(col), np.float32)
    if back:
        edge = np.clip(m - cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))), 0, 1)
        col_ = pc[None, None, :] * m[..., None] * 0.96
        col_ = col_ * (1 - edge[..., None] * 0.5)
        return np.dstack((col_, m)).astype(np.float32)
    col_ = rgba[..., :3] + pc * m[..., None] * (1 - a[..., None])
    return np.dstack((col_, a + m * (1 - a))).astype(np.float32)


def props(only=None):
    t0 = time.time()

    def sprite(name, w, h, draw, light=LIGHT, brush=0.3, post=None):
        if only and name not in only:
            return
        cv = hp.Canvas(w, h, seed=sum(map(ord, name)) % 1000, light=light)
        L = cv.layer(brush=brush)
        draw(L)
        img = layers_rgba(cv, full=True)
        if post:
            for suffix, f in post.items():
                save_rgba(name + suffix + '.png', f(img))
        else:
            save_rgba(name + '.png', img)

    def fairy(dress_c, wing_c, hair_c, pose):
        def draw(L):
            hx, hy = FAIRY_HEAD
            R = FAIRY_D / 2
            wc = rgb(wing_c)
            for side in (-1, 1):   # wings: two big upper ones, two small lower ones
                for (dx, dy, rx, ry, rot) in ((0.62, -0.05, 0.62, 0.4, -0.5), (0.5, 0.75, 0.38, 0.26, 0.5)):
                    c = (hx + side * dx * FAIRY_D, hy + 1.0 * FAIRY_D + dy * FAIRY_D)
                    wing = hp.ellipse(c[0], c[1], rx * FAIRY_D, ry * FAIRY_D, 40, rot=side * rot)
                    hp.paint(L, wing, wc, hp.darker(wc, 0.85), rgb('#ffffff'), shade_amt=0.1, light_amt=0.3, tex=0.0, brush=0.0, opacity=0.75,
                             ink=INK, ink_w=1.8)
                    for v in (-0.4, 0.0, 0.4):
                        tip = (c[0] + side * rx * FAIRY_D * math.cos(v - side * rot) * 0.8, c[1] + ry * FAIRY_D * math.sin(v - side * rot) * 0.8)
                        hp.stroke(L, [(hx + side * 0.12 * FAIRY_D, hy + 1.05 * FAIRY_D), tip], 1.2, hp.darker(wc, 0.6), opacity=0.6)
            neck = (hx, hy + 0.55 * FAIRY_D)
            hip = (hx, hy + 1.35 * FAIRY_D)
            # limbs, as stick lines (the paintman way)
            lw = pm.LIMB_W * FAIRY_D * 1.3
            if pose == 'arms_up':
                arms = [((hx - 0.2 * FAIRY_D, hy + 0.7 * FAIRY_D), (hx - 0.6 * FAIRY_D, hy + 0.2 * FAIRY_D), (hx - 0.5 * FAIRY_D, hy - 0.3 * FAIRY_D)),
                        ((hx + 0.2 * FAIRY_D, hy + 0.7 * FAIRY_D), (hx + 0.6 * FAIRY_D, hy + 0.2 * FAIRY_D), (hx + 0.55 * FAIRY_D, hy - 0.3 * FAIRY_D))]
                legs = [(hip, (hx - 0.15 * FAIRY_D, hy + 2.0 * FAIRY_D), (hx - 0.2 * FAIRY_D, hy + 2.6 * FAIRY_D)),
                        (hip, (hx + 0.35 * FAIRY_D, hy + 1.9 * FAIRY_D), (hx + 0.75 * FAIRY_D, hy + 2.2 * FAIRY_D))]
            elif pose == 'leap':
                arms = [((hx - 0.2 * FAIRY_D, hy + 0.7 * FAIRY_D), (hx - 0.7 * FAIRY_D, hy + 0.5 * FAIRY_D), (hx - 1.1 * FAIRY_D, hy + 0.3 * FAIRY_D)),
                        ((hx + 0.2 * FAIRY_D, hy + 0.7 * FAIRY_D), (hx + 0.65 * FAIRY_D, hy + 0.35 * FAIRY_D), (hx + 1.0 * FAIRY_D, hy + 0.0 * FAIRY_D))]
                legs = [(hip, (hx - 0.5 * FAIRY_D, hy + 1.8 * FAIRY_D), (hx - 1.0 * FAIRY_D, hy + 1.9 * FAIRY_D)),
                        (hip, (hx + 0.45 * FAIRY_D, hy + 1.85 * FAIRY_D), (hx + 0.9 * FAIRY_D, hy + 2.3 * FAIRY_D))]
            elif pose == 'pipe':
                arms = [((hx - 0.2 * FAIRY_D, hy + 0.7 * FAIRY_D), (hx - 0.4 * FAIRY_D, hy + 0.85 * FAIRY_D), (hx + 0.05 * FAIRY_D, hy + 0.45 * FAIRY_D)),
                        ((hx + 0.2 * FAIRY_D, hy + 0.7 * FAIRY_D), (hx + 0.55 * FAIRY_D, hy + 0.75 * FAIRY_D), (hx + 0.45 * FAIRY_D, hy + 0.45 * FAIRY_D))]
                legs = [(hip, (hx - 0.12 * FAIRY_D, hy + 2.0 * FAIRY_D), (hx - 0.15 * FAIRY_D, hy + 2.6 * FAIRY_D)),
                        (hip, (hx + 0.2 * FAIRY_D, hy + 1.95 * FAIRY_D), (hx + 0.1 * FAIRY_D, hy + 2.6 * FAIRY_D))]
            else:   # twirl
                arms = [((hx - 0.2 * FAIRY_D, hy + 0.7 * FAIRY_D), (hx - 0.65 * FAIRY_D, hy + 0.7 * FAIRY_D), (hx - 0.9 * FAIRY_D, hy + 0.45 * FAIRY_D)),
                        ((hx + 0.2 * FAIRY_D, hy + 0.7 * FAIRY_D), (hx + 0.45 * FAIRY_D, hy + 0.25 * FAIRY_D), (hx + 0.2 * FAIRY_D, hy - 0.25 * FAIRY_D))]
                legs = [(hip, (hx - 0.05 * FAIRY_D, hy + 2.0 * FAIRY_D), (hx - 0.05 * FAIRY_D, hy + 2.65 * FAIRY_D)),
                        (hip, (hx + 0.4 * FAIRY_D, hy + 1.85 * FAIRY_D), (hx + 0.15 * FAIRY_D, hy + 2.15 * FAIRY_D))]
            for leg in legs:
                hp.stroke(L, hp.catmull(list(leg), closed=False, n=8), lw, INK)
                f = leg[2]
                hp.paint(L, hp.ellipse(f[0], f[1], 0.12 * FAIRY_D, 0.07 * FAIRY_D, 16), INK, tex=0.0, brush=0.0)
            for arm in arms:
                hp.stroke(L, hp.catmull(list(arm), closed=False, n=8), lw, INK)
                hp.paint(L, hp.ellipse(arm[2][0], arm[2][1], 0.08 * FAIRY_D, 0.08 * FAIRY_D, 14), INK, tex=0.0, brush=0.0)
            # the dress: a little bell-shaped frock
            dc = rgb(dress_c)
            frock = hp.catmull([(hx - 0.2 * FAIRY_D, neck[1]), (hx + 0.2 * FAIRY_D, neck[1]), (hx + 0.32 * FAIRY_D, hy + 1.1 * FAIRY_D),
                                (hx + 0.62 * FAIRY_D, hy + 1.6 * FAIRY_D), (hx, hy + 1.7 * FAIRY_D), (hx - 0.62 * FAIRY_D, hy + 1.6 * FAIRY_D),
                                (hx - 0.32 * FAIRY_D, hy + 1.1 * FAIRY_D)], n=8)
            hp.paint(L, frock, dc, hp.darker(dc, 0.72), hp.lighter(dc, 0.3), shade_amt=0.18, light_amt=0.08, tex=0.03, brush=0.3,
                     brush_dir=math.pi / 2, ink=INK, ink_w=2.2)
            for f_ in (-0.3, 0.0, 0.3):
                hp.stroke(L, [(hx + f_ * 0.4 * FAIRY_D, hy + 1.15 * FAIRY_D), (hx + f_ * FAIRY_D, hy + 1.62 * FAIRY_D)], 1.4, hp.darker(dc, 0.6), opacity=0.6)
            pm.head(L, (hx, hy), FAIRY_D, 0.15, 'smile', 'hair:long', hair_col=None, hat_col=hair_c)
            if pose == 'pipe':
                hp.stroke(L, [(hx + 0.12 * FAIRY_D, hy + 0.22 * FAIRY_D), (hx + 0.85 * FAIRY_D, hy + 0.5 * FAIRY_D)], 4.5, rgb('#8a6a3a'))
                hp.stroke(L, [(hx + 0.12 * FAIRY_D, hy + 0.22 * FAIRY_D), (hx + 0.85 * FAIRY_D, hy + 0.5 * FAIRY_D)], 1.2, INK, opacity=0.6)
            # a flower crown
            for k, ang in enumerate(np.linspace(-2.6, -0.5, 4)):
                fx, fy = hx + 0.5 * FAIRY_D * math.cos(ang), hy + 0.5 * FAIRY_D * math.sin(ang)
                hp.paint(L, hp.ellipse(fx, fy, 5, 5, 10), rgb(['#ffffff', '#f2c84a', '#e86a8a', '#ffffff'][k]), tex=0.0, brush=0.0, ink=INK, ink_w=1)
        return draw

    for name, (dc, wc, hc, pose) in FAIRIES.items():
        sprite(name, 240, 300, fairy(dc, wc, hc, pose),
               post={'': lambda im: paper_edge(im, 4 * SS), '_back': lambda im: paper_edge(im, 4 * SS, back=True)})

    # A hatpin: a long steel pin with a pearl head; the point is at the bottom
    def hatpin(L):
        hp.stroke(L, [(20, 34), (20, 580)], 5, rgb('#b8bcc4'), taper=0.0)
        hp.stroke(L, [(18, 40), (18, 570)], 1.6, rgb('#ffffff'), opacity=0.7)
        hp.paint(L, hp.ellipse(20, 26, 16, 16, 24), rgb('#f2ecf0'), rgb('#b8a8b8'), rgb('#ffffff'), shade_amt=0.3, light_amt=0.4, tex=0.0, ink=INK, ink_w=2)
    sprite('hatpin', 40, 600, hatpin)

    # The Midg quarter-plate box camera: a leather-covered box with a brass lens and a small finder on top
    def camera(L):
        body = rgb('#3a2a22')
        hp.paint(L, hp.rrect(30, 90, 330, 290, 12), body, hp.darker(body, 0.6), rgb('#7a6a5a'), shade_amt=0.2, light_amt=0.2, tex=0.08, brush=0.5,
                 ink=INK, ink_w=4)
        for y in (120, 260):
            hp.stroke(L, [(40, y), (320, y)], 2, hp.darker(body, 0.5), opacity=0.6)
        hp.paint(L, hp.ellipse(120, 190, 62, 62, 40), rgb('#c8a050'), rgb('#8a6a2a'), rgb('#f2d890'), shade_amt=0.2, light_amt=0.3, ink=INK, ink_w=3.5)
        hp.paint(L, hp.ellipse(120, 190, 38, 38, 30), rgb('#1a1a2a'), light=rgb('#8a9ad0'), light_amt=0.4, ink=INK, ink_w=3)
        box(L, 230, 50, 300, 96, '#2a1e18', r=4, ink_w=3)
        hp.paint(L, hp.ellipse(265, 73, 14, 12, 16), rgb('#6a8aa0'), ink=INK, ink_w=2)
        hp.stroke(L, hp.quad((110, 92), (180, 30), (250, 92)), 10, INK)
    sprite('camera', 360, 310, camera)

    # A magnifying glass: brass rim, glass and a wooden handle; the lens centre is at (130, 130)
    def magnifier(L):
        hp.stroke(L, [(205, 205), (320, 380)], 30, INK)
        hp.stroke(L, [(205, 205), (320, 380)], 22, rgb('#6a3a1a'))
        hp.paint(L, hp.ellipse(130, 130, 105, 105, 48), rgb('#d8eef4'), rgb('#a8c8d4'), rgb('#ffffff'), shade_amt=0.2, light_amt=0.4, tex=0.0, brush=0.0,
                 opacity=0.35)
        hp.stroke(L, hp.ellipse(130, 130, 105, 105, 48), 16, rgb('#c8a050'), closed=True)
        hp.stroke(L, hp.ellipse(130, 130, 113, 113, 48), 4, INK, closed=True)
        hp.stroke(L, hp.ellipse(130, 130, 97, 97, 48), 3, INK, closed=True)
        hp.stroke(L, hp.quad((70, 90), (90, 60), (125, 52)), 8, rgb('#ffffff'), opacity=0.7)
    sprite('magnifier', 340, 400, magnifier)

    def fairy_img(name, scale, tone=None):
        """A painted fairy (straight RGBA at canvas resolution), scaled and optionally toned to one colour."""
        im = cv2.imread(os.path.join(ART, name + '.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
        im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        im = cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        if tone is not None:
            lum = (im[..., :3] * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
            im[..., :3] = np.clip(lum * np.asarray(tone, np.float32), 0, 1)
        return im

    # The magazine, Christmas 1920 (our own cover, with the article's real headline)
    def magazine(L):
        box(L, 6, 6, 514, 714, '#ece2c8', r=4, ink_w=4, shade_amt=0.04, form=0.0)
        box(L, 20, 20, 500, 120, '#9a2a24', r=2, ink_w=3)
        put_text(L, "THE STRAND", SERIF, 50, '#f4ead0', 260, 58)
        put_text(L, "MAGAZINE", SERIF, 22, '#f4ead0', 260, 100)
        put_text(L, "CHRISTMAS 1920", SERIF, 22, '#3a2a1e', 260, 150)
        gradient(L, 90, 180, 430, 470, [(0, '#2e5a3a'), (1, '#1e3a26')], poly=hp.ellipse(260, 325, 170, 145, 60))
        im = fairy_img('fairy2', 0.74, tone=(1.15, 1.12, 1.02))
        hp.image(L, im, 260 - im.shape[1] / SS / 2, 325 - im.shape[0] / SS / 2)
        hp.stroke(L, hp.ellipse(260, 325, 170, 145, 60), 4, INK, closed=True)
        put_text(L, "FAIRIES\nPHOTOGRAPHED", SERIF, 50, '#2a1e16', 260, 560, spacing=6)
        put_text(L, "An Epoch-Making Event", SERIF_I, 26, '#6a2a20', 260, 660)
    sprite('magazine', 520, 720, magazine)

    # The children's book, open: print on the left, a fairy picture on the right (our own drawing)
    def book(L):
        cover = rgb('#6a2a3a')
        hp.paint(L, hp.rrect(4, 14, 856, 576, 14), cover, hp.darker(cover, 0.6), ink=INK, ink_w=4)
        for x0_, x1_ in ((24, 424), (436, 836)):
            page = hp.rrect(x0_, 24, x1_, 560, 6)
            hp.paint(L, page, rgb('#f2ead6'), rgb('#cfc2a2'), rgb('#ffffff'), shade_amt=0.04, light_amt=0.03, tex=0.04, brush=0.2, form=0.0, ink=INK, ink_w=2.5)
        put_text(L, "PRINCESS MARY'S\nGIFT BOOK", SERIF, 26, '#4a2a1e', 224, 80, spacing=4)
        lines(L, 60, 390, 160, 12, 30, width=2.2, col='#8a7a62', seed=21)
        hp.stroke(L, [(430, 24), (430, 560)], 5, rgb('#b8a888'))
        box(L, 470, 60, 800, 520, '#efe4c8', r=3, ink_w=2, shade_amt=0.03, form=0.0)
        im = fairy_img('fairy1', 1.0, tone=(0.92, 0.78, 0.6))   # the book's fairy picture, printed in one ink
        hp.image(L, im, 635 - im.shape[1] / SS / 2, 290 - im.shape[0] / SS / 2)
    sprite('book', 860, 590, book)

    # Scissors, open, pointing right; the pivot is at (150, 100)
    def scissors(L):
        steel = rgb('#c8ccd4')
        for ang in (-0.22, 0.22):
            blade = hp.rot(np.array([(150, 92), (320, 96), (330, 100), (320, 104), (150, 108)], float), ang, (150, 100))
            hp.paint(L, blade, steel, hp.darker(steel, 0.6), rgb('#ffffff'), shade_amt=0.25, light_amt=0.35, tex=0.0, ink=INK, ink_w=2.5)
            for c in ((70, 100 + 70 * math.copysign(1, ang)),):
                hp.stroke(L, hp.ellipse(c[0], c[1] - 20 * math.copysign(1, ang), 46, 30, 30), 12, rgb('#1e1e24'), closed=True)
            hp.stroke(L, hp.rot(np.array([(100, 100 + 34 * math.copysign(1, ang)), (150, 100)], float), 0.0, (150, 100)), 12, rgb('#1e1e24'))
        hp.paint(L, hp.ellipse(150, 100, 8, 8, 12), rgb('#8a8a92'), ink=INK, ink_w=2)
    sprite('scissors', 340, 220, scissors)

    # A deerstalker hat and a curved pipe: Sherlock Holmes
    def deerstalker(L):
        tweed = rgb('#8a7a5a')
        crown = hp.catmull([(60, 170), (70, 90), (150, 50), (230, 90), (240, 170)], n=8)
        hp.paint(L, np.vstack((crown, [(240, 170), (60, 170)])), tweed, hp.darker(tweed, 0.6), hp.lighter(tweed, 0.3), shade_amt=0.25, light_amt=0.15,
                 tex=0.08, brush=0.4, ink=INK, ink_w=4)
        for side in (-1, 1):
            peak = np.array([(150 + side * 80, 160), (150 + side * 140, 180), (150 + side * 90, 196)], float)
            hp.paint(L, peak, tweed, hp.darker(tweed, 0.6), ink=INK, ink_w=3.5)
        for x in (110, 150, 190):
            hp.stroke(L, [(x, 70), (x, 168)], 2, hp.darker(tweed, 0.55), opacity=0.6)
        hp.paint(L, hp.ellipse(150, 50, 12, 10, 12), hp.darker(tweed, 0.8), ink=INK, ink_w=2.5)
        hp.stroke(L, hp.quad((180, 220), (230, 250), (270, 232)), 9, rgb('#3a2418'))
        hp.paint(L, hp.rrect(258, 196, 292, 240, 8), rgb('#4a2a1a'), ink=INK, ink_w=3)
    sprite('deerstalker', 310, 270, deerstalker)

    # A leafy bush (the photo's foreground, where the fairies dance)
    def bush(L):
        leaves(L, 450, 230, 430, 170, ['#4e7a3c', '#5f8c48', '#3e6432', '#78a052', '#8ab060'], 260, seed=31, size=(22, 44), ink=1.5)
    sprite('bush', 900, 400, bush)
    print(f'props {time.time() - t0:.0f}s', flush=True)


# ---------- the fairy photographs (our own paintings of them) ----------
PHOTO_W, PHOTO_H = 1500, 1120
FRANCES_PH = dict(hat="hair:long", hat_col="#3a2a20", outfit="dress", top_col="#f0ece2", sash="#c45a6a", length=1.25)


def sepia(img, k=1.0, fade=0.12, grain=0.03, seed=0):
    """An old print: brown monochrome, lifted blacks, a soft vignette and grain."""
    lum = (img * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    tone = lum * np.array([1.08, 0.94, 0.74], np.float32)
    out = img * (1 - k) + tone * k
    out = out * (1 - fade) + fade * np.array([0.86, 0.8, 0.68], np.float32)
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vig = 1 - 0.35 * np.clip(((xx - w / 2) / (0.62 * w)) ** 2 + ((yy - h / 2) / (0.62 * h)) ** 2, 0, 1)
    out = out * vig[..., None]
    n = np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32)
    out = out + cv2.GaussianBlur(n, (0, 0), 0.9)[..., None] * grain
    return np.clip(out, 0, 1).astype(np.float32)


def bordered(img, b=46, bottom=60):
    h, w = img.shape[:2]
    out = np.ones((h + b + bottom, w + 2 * b, 3), np.float32) * np.array([0.93, 0.9, 0.82], np.float32)
    out[b:b + h, b:b + w] = img
    return out


def load_rgba(name):
    im = cv2.imread(os.path.join(ART, name), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
    im[..., :3] *= im[..., 3:]
    return im


def photos():
    """Our paintings of the first photograph (Frances behind a bush with four dancing fairies, the waterfall behind)
    and the fifth (fairies in the grass, hazy), as 1917 prints with a paper border."""
    t0 = time.time()
    import cast  # noqa: E402  (only needed here)
    bg = cv2.imread(os.path.join(ART, 'beck_bg.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    bg = cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)
    # The first photograph: the waterfall and woods behind, softly out of focus
    crop = bg[620:620 + 1300, 0:PW]
    F = cv2.resize(cv2.GaussianBlur(crop, (0, 0), 5), (PHOTO_W, PHOTO_H), interpolation=cv2.INTER_AREA)
    d = 560
    fr = cast.Character(d, FRANCES_PH, ['neutral'], turn=0.25, seed=5, blinks=False)
    head = np.array((1120.0, 470.0))
    NTH = np.array(cast.Character.NECK_TO_HEAD)
    base = head - NTH * d + (0, d)
    neck = fr.place(base)
    fr.draw(F, dict(base=base, face='neutral', tilt=-8,
                    arms={'r': dict(to=head + (0.25 * d, 0.55 * d), bend=(1, 0.6), hand="fist", ang=math.radians(-80), side=-1, front=True)}))
    bush = load_rgba('bush.png')
    M = cv2.getRotationMatrix2D((0, 0), 0, 1.15)
    M[:, 2] = (-60, 610)
    over = cv2.warpAffine(bush, M, (PHOTO_W, PHOTO_H), flags=cv2.INTER_LINEAR, borderValue=0)
    F = F * (1 - over[..., 3:]) + over[..., :3]
    for name, (x, y, s, ang) in (('fairy1', (250, 640, 0.95, -6)), ('fairy2', (470, 560, 0.9, 8)), ('fairy3', (690, 640, 0.92, -4)),
                                 ('fairy4', (900, 700, 0.88, 10))):
        spr = load_rgba(name + '.png')
        h, w = spr.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), -ang, s)
        M[:, 2] += (x - w / 2, y - h / 2)
        o = cv2.warpAffine(spr, M, (PHOTO_W, PHOTO_H), flags=cv2.INTER_LINEAR, borderValue=0)
        F = F * (1 - o[..., 3:]) + o[..., :3]
    F = cv2.GaussianBlur(F, (0, 0), 1.2)
    save_rgb('photo1.png', bordered(sepia(F, seed=1)))
    # The fifth photograph: grass and stalks, and pale shapes that might be fairies in a cocoon of mist
    rng = np.random.default_rng(55)
    G = np.zeros((PHOTO_H, PHOTO_W, 3), np.float32) + np.array([0.42, 0.46, 0.34], np.float32)
    for k in range(700):
        x = rng.uniform(0, PHOTO_W)
        y0 = rng.uniform(PHOTO_H * 0.1, PHOTO_H * 1.1)
        ln = rng.uniform(120, 420)
        c = tuple(float(v) for v in np.array([0.3, 0.38, 0.22]) * rng.uniform(0.6, 1.5))
        cv2.line(G, (int(x), int(y0)), (int(x + rng.uniform(-60, 60)), int(y0 - ln)), c, int(rng.uniform(2, 7)), cv2.LINE_AA)
    G = cv2.GaussianBlur(G, (0, 0), 2.5)
    mist = np.zeros((PHOTO_H, PHOTO_W), np.float32)
    for (x, y, rx, ry, ang) in ((520, 470, 120, 210, 20), (820, 430, 90, 150, -15), (700, 760, 260, 120, 5), (1060, 600, 70, 120, 30)):
        cv2.ellipse(mist, (x, y), (rx, ry), ang, 0, 360, 1.0, -1, cv2.LINE_AA)
    mist = cv2.GaussianBlur(mist, (0, 0), 30)
    G = G * (1 - 0.7 * mist[..., None]) + np.array([0.92, 0.9, 0.84], np.float32) * 0.7 * mist[..., None]
    for name, (x, y, s, ang) in (('fairy2', (520, 460, 0.8, 30)), ('fairy1', (840, 430, 0.6, -20))):
        spr = load_rgba(name + '.png')
        h, w = spr.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), -ang, s)
        M[:, 2] += (x - w / 2, y - h / 2)
        o = cv2.warpAffine(spr, M, (PHOTO_W, PHOTO_H), flags=cv2.INTER_LINEAR, borderValue=0)
        o = cv2.GaussianBlur(o, (0, 0), 9) * 0.45   # barely there
        G = G * (1 - o[..., 3:]) + o[..., :3]
    save_rgb('photo5.png', bordered(sepia(cv2.GaussianBlur(G, (0, 0), 1.6), fade=0.2, seed=5)))
    print(f'photos {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    which = sys.argv[1:] or ['beck', 'parlour', 'darkroom', 'study', 'table', 'shared', 'props', 'photos']
    for name in which:
        if name.startswith("props="):
            props(set(name[6:].split(",")))
        else:
            globals()[name]()
