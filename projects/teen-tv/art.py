"""Paints the sets and props for "A 14-year-old invented electronic TV while plowing a field" (Philo Farnsworth,
Zaxschool) with lib/handpaint.py, in the painted-stickman style (projects/plant-fact/STYLE.md): the farm in 1921 (from
the side, and the field from above, where edit.py ploughs the rows), a blueprint for the idea, Philo's 1927 lab, a
1930s street with the RCA skyscraper and a courtroom; and the props: the plough horse (body, head, mane and tail;
edit.py draws its walking legs), the plough, the TV receiver and camera, the 1922 sketch, a money bag, a gavel and
Jax's notebook. Jax's classroom and the chalkboard come from projects/all-nighter.

Sets are 1296x2304 and saved ungraded (edit.py composites the characters and grades every frame). Backgrounds are
16-bit RGB PNGs; layers in front of the characters and the props are 16-bit RGBA PNGs (straight alpha). Props are
saved at twice their design size.

Usage: python art.py [shared] [field] [fieldtop] [blueprint] [lab] [city] [court] [props] [props=name,name]   (none: all)
"""
import math
import os
import shutil
import subprocess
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


ANTON, OSWALD, SERIF, CHALKF, HAND = 'Anton-Regular.ttf', 'Oswald-Bold.ttf', 'georgiab.ttf', 'PatrickHand.ttf', 'PatrickHand.ttf'


# ---------- helpers (as in projects/cottingley/art.py) ----------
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


def blob(L, x, y, rx, ry, col, ink_w=0.0, rot=0.0, **kw):
    col = rgb(col) if isinstance(col, str) else col
    hp.paint(L, hp.ellipse(x, y, rx, ry, 40, rot=rot), col, hp.darker(col, 0.68, 0.1), hp.lighter(col, 0.25), shade_amt=0.18, light_amt=0.08,
             ink=INK if ink_w else None, ink_w=ink_w, **kw)


def leaves(L, cx, cy, rx, ry, cols, n, seed, size=(26, 48), ink=0.0):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0, 1))
        x, y = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
        s = rng.uniform(*size)
        blob(L, x, y, s, s * rng.uniform(0.55, 0.8), cols[int(rng.integers(len(cols)))], ink_w=ink, rot=rng.uniform(0, math.pi), tex=0.03,
             brush=0.0)


def shared():
    """Jax's classroom and the chalkboard, from projects/all-nighter (painted there first if needed)."""
    src = os.path.join(ROOT, 'projects', 'all-nighter', 'art')
    names = ('classroom_bg.png', 'classroom_fg.png', 'board_bg.png')
    if not all(os.path.exists(os.path.join(src, n)) for n in names):
        subprocess.run([sys.executable, os.path.join(ROOT, 'projects', 'all-nighter', 'art.py'), 'classroom'], check=True)
    os.makedirs(ART, exist_ok=True)
    for n in names:
        shutil.copyfile(os.path.join(src, n), os.path.join(ART, n))
    print('classroom and board copied', flush=True)


# ---------- the farm, 1921, from the side ----------
# Big sky, mountains, the farmhouse and barn far off, the ploughed field in perspective. Philo, the plough and the
# horse walk with their feet at FIELD_GROUND.
FIELD_GROUND, HORIZON = 1800, 1180


def field():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=601, light=LIGHT)
    L = cv.layer(blur=1.2, brush=0.3)
    gradient(L, 0, 0, PW, HORIZON, [(0, '#8ab4d8'), (0.6, '#c4dcea'), (1, '#efe8d0')])
    La = cv.layer(mode="add")
    for (x, y, rx, ry) in ((260, 300, 220, 70), (380, 260, 160, 60), (960, 460, 260, 80), (1080, 420, 170, 60), (640, 720, 200, 50)):
        glow(La, x, y, rx, ry, (0.32, 0.32, 0.3), 30)
    L2 = cv.layer(blur=0.8, brush=0.3)
    far = np.array([(0, HORIZON - 120), (180, HORIZON - 230), (360, HORIZON - 150), (560, HORIZON - 280), (760, HORIZON - 170), (980, HORIZON - 250),
                    (1180, HORIZON - 160), (PW, HORIZON - 210), (PW, HORIZON), (0, HORIZON)], float)
    hp.paint(L2, far, rgb('#8a9ab0'), rgb('#6a7a92'), rgb('#b8c4d4'), shade_amt=0.15, tex=0.03, brush=0.3)
    near = np.array([(0, HORIZON - 40), (300, HORIZON - 90), (640, HORIZON - 50), (1000, HORIZON - 100), (PW, HORIZON - 60), (PW, HORIZON),
                     (0, HORIZON)], float)
    hp.paint(L2, near, rgb('#7a9a6a'), rgb('#5a7a4a'), rgb('#a0b88a'), shade_amt=0.15, tex=0.04, brush=0.3)
    L3 = cv.layer(blur=0.4, brush=0.3)
    # The farmhouse and the barn, far off on the right
    box(L3, 900, HORIZON - 110, 1010, HORIZON - 30, '#e8e0cc', r=2, ink_w=2.5)
    hp.paint(L3, np.array([(890, HORIZON - 108), (955, HORIZON - 160), (1020, HORIZON - 108)], float), rgb('#6a4a3a'), ink=INK, ink_w=2.5)
    box(L3, 940, HORIZON - 90, 962, HORIZON - 30, '#5a3a2a', r=1, ink_w=1.5)
    box(L3, 1060, HORIZON - 130, 1210, HORIZON - 30, '#a83a2a', r=2, ink_w=2.5)
    hp.paint(L3, np.array([(1050, HORIZON - 128), (1080, HORIZON - 170), (1190, HORIZON - 170), (1220, HORIZON - 128)], float), rgb('#5a3a2a'),
             ink=INK, ink_w=2.5)
    box(L3, 1110, HORIZON - 90, 1160, HORIZON - 30, '#7a2a1e', r=1, ink_w=2)
    for x in np.arange(20, 820, 70):   # a fence along the far edge of the field
        hp.stroke(L3, [(x, HORIZON - 6), (x, HORIZON - 54)], 6, rgb('#6a5440'))
    hp.stroke(L3, [(20, HORIZON - 44), (800, HORIZON - 44)], 4, rgb('#6a5440'))
    hp.stroke(L3, [(20, HORIZON - 24), (800, HORIZON - 24)], 4, rgb('#6a5440'))
    # The field: ploughed furrows running toward the horizon
    gradient(L3, 0, HORIZON, PW, PH, [(0, '#9a7650'), (0.5, '#7e5c3a'), (1, '#6a4a2e')])
    vx = 648
    for k in range(-14, 15):
        xb = vx + k * 150
        hp.stroke(L3, [(vx + k * 18, HORIZON), (xb, PH)], 7 + abs(k) * 0.2, rgb('#5a3e24'), opacity=0.55)
        hp.stroke(L3, [(vx + k * 18 + 6, HORIZON), (xb + 50, PH)], 4, rgb('#b08a5e'), opacity=0.35)
    rng = np.random.default_rng(3)
    for _ in range(120):   # clods
        y = rng.uniform(HORIZON + 30, PH)
        x = rng.uniform(0, PW)
        s = 3 + (y - HORIZON) / 140
        blob(L3, x, y, s * 1.4, s, '#6a4a2e', tex=0.0, brush=0.0)
    for x in np.arange(-20, PW + 40, 46):   # grass along the bottom edge
        hp.stroke(L3, [(x, PH + 4), (x + rng.uniform(-14, 14), PH - rng.uniform(60, 120))], 7, rgb('#6a8a3a'), taper=0.6)
    La2 = cv.layer(mode="add")
    glow(La2, 1000, 260, 360, 300, (0.18, 0.16, 0.08), 140)
    bg = hp.finish(cv, bg="#c4dcea", grade=False, as_float=True, bloom=0.15)
    save_rgb('field_bg.png', bg)
    print(f'field {time.time() - t0:.0f}s', flush=True)


# ---------- the field from above ----------
# Unploughed stubble; edit.py ploughs rows across it, back and forth, between FIELD_TOP_X0 and FIELD_TOP_X1, from
# FIELD_TOP_Y0 down in rows FIELD_TOP_ROW apart.
FIELD_TOP_X0, FIELD_TOP_X1, FIELD_TOP_Y0, FIELD_TOP_ROW = 140, 1156, 420, 120


def fieldtop():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=611, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.4)
    gradient(L, 0, 0, PW, PH, [(0, '#b8b06a'), (0.5, '#a8a45a'), (1, '#9a9a52')])
    hp.brush_over(L, hp.rrect(0, 0, PW, PH, 0), 0.4, 70, angle=0.3, seed=5, warm="#e8e0a0", cool="#5a6a2a")
    rng = np.random.default_rng(8)
    L2 = cv.layer(blur=0.3, brush=0.3)
    for _ in range(1400):   # stubble
        x, y = rng.uniform(0, PW), rng.uniform(0, PH)
        a = rng.uniform(-0.4, 0.4)
        hp.stroke(L2, [(x, y), (x + 14 * math.sin(a), y - 14 * math.cos(a))], 3, rgb('#d8cc84') if rng.random() < 0.5 else rgb('#7a7a3a'),
                  opacity=0.6)
    for x in (60, PW - 60):   # fences down the sides
        for y in np.arange(40, PH, 110):
            hp.paint(L2, hp.ellipse(x, y, 12, 12, 16), rgb('#6a5440'), ink=INK, ink_w=2)
        hp.stroke(L2, [(x, 0), (x, PH)], 5, rgb('#7a6450'), opacity=0.8)
    bg = hp.finish(cv, bg="#a8a45a", grade=False, as_float=True, bloom=0.1)
    save_rgb('fieldtop_bg.png', bg)
    print(f'fieldtop {time.time() - t0:.0f}s', flush=True)


# ---------- a blueprint ----------
def blueprint():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=621, light=LIGHT)
    L = cv.layer(blur=0.6, brush=0.3)
    gradient(L, 0, 0, PW, PH, [(0, '#2a5a9a'), (0.5, '#24508c'), (1, '#1e4478')])
    hp.brush_over(L, hp.rrect(0, 0, PW, PH, 0), 0.25, 80, angle=0.2, seed=9, warm="#4a7ac0", cool="#102a52")
    for x in np.arange(0, PW, 54):
        hp.stroke(L, [(x, 0), (x, PH)], 1.6, rgb('#8ab0e0'), opacity=0.25)
    for y in np.arange(0, PH, 54):
        hp.stroke(L, [(0, y), (PW, y)], 1.6, rgb('#8ab0e0'), opacity=0.25)
    bg = hp.finish(cv, bg="#24508c", grade=False, as_float=True, bloom=0.1)
    save_rgb('blueprint_bg.png', bg)
    print(f'blueprint {time.time() - t0:.0f}s', flush=True)


# ---------- Philo's lab, 1927 ----------
# Brick walls, shelves of glass tubes and coils, hanging bulbs; lab_fg is the workbench (top at LAB_BENCH).
LAB_BENCH = 1520


def lab():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=631, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.3)
    gradient(L, 0, 0, PW, PH, [(0, '#8a4a34'), (0.6, '#7a3e2c'), (1, '#5a2e20')])
    rng = np.random.default_rng(4)
    for row, y in enumerate(np.arange(0, 1600, 54)):   # bricks
        off = 0 if row % 2 == 0 else 60
        hp.stroke(L, [(0, y), (PW, y)], 4, rgb('#c8b8a0'), opacity=0.55)
        for x in np.arange(-off, PW, 120):
            hp.stroke(L, [(x, y), (x, y + 54)], 4, rgb('#c8b8a0'), opacity=0.55)
            if rng.random() < 0.3:
                hp.paint(L, hp.rrect(x + 4, y + 4, x + 116, y + 50, 4), rgb('#9a5a40') if rng.random() < 0.5 else rgb('#6a3424'), tex=0.05, brush=0.2,
                         opacity=0.5)
    L2 = cv.layer(blur=0.4, brush=0.3)
    for sy in (560, 860):   # shelves with glass tubes, coils and jars
        box(L2, 80, sy, 1220, sy + 24, '#5a3a24', r=2, ink_w=3)
        x = 110
        while x < 1180:
            kind = int(rng.integers(3))
            if kind == 0:   # a glass tube on a stand
                hp.paint(L2, hp.rrect(x, sy - 150, x + 46, sy - 10, 22), rgb('#c8e0e8'), rgb('#8aa8b8'), rgb('#ffffff'), shade_amt=0.2, light_amt=0.4,
                         tex=0.0, brush=0.0, opacity=0.8, ink=INK, ink_w=2.5)
                hp.stroke(L2, [(x + 23, sy - 140), (x + 23, sy - 20)], 3, rgb('#e8a040'), opacity=0.7)
                x += 70
            elif kind == 1:   # a coil of copper wire
                for k in range(6):
                    hp.stroke(L2, hp.ellipse(x + 40, sy - 70 + 9 * k - 20, 36, 10, 24), 4, rgb('#c87a3a'), closed=True)
                x += 100
            else:   # a jar
                hp.paint(L2, hp.rrect(x, sy - 110, x + 70, sy - 4, 10), rgb('#5a7a6a'), rgb('#2a4a3a'), rgb('#a8c8b8'), shade_amt=0.2, light_amt=0.3,
                         tex=0.02, ink=INK, ink_w=2.5)
                box(L2, x + 8, sy - 80, x + 62, sy - 50, '#e8dcc0', r=2, ink_w=1.5)
                x += 96
    for bx in (300, 980):   # hanging bulbs
        hp.stroke(L2, [(bx, 0), (bx, 230)], 4, INK)
        hp.paint(L2, hp.ellipse(bx, 262, 30, 36, 24), rgb('#fff2b0'), rgb('#e8c060'), rgb('#ffffff'), shade_amt=0.2, light_amt=0.4, ink=INK, ink_w=2.5)
    for k in range(5):   # wires along the wall
        y = 1120 + 40 * k
        hp.stroke(L2, hp.quad((0, y), (650, y + 80 + 20 * k), (PW, y - 10), 30), 5, rgb(['#2a2a2e', '#7a2a1e', '#2a4a7a'][k % 3]), opacity=0.9)
    gradient(L2, 0, 1560, PW, PH, [(0, '#4a3a2e'), (1, '#2e241c')])
    La = cv.layer(mode="add")
    for bx in (300, 980):
        glow(La, bx, 270, 260, 260, (0.3, 0.24, 0.1), 100)
    bg = hp.finish(cv, bg="#7a3e2c", grade=False, as_float=True, bloom=0.2)
    save_rgb('lab_bg.png', bg)
    cf = hp.Canvas(PW, PH, seed=632, light=LIGHT)
    Ld = cf.layer(brush=0.35)
    wood = rgb('#6a4a2c')
    hp.paint(Ld, hp.rrect(-20, LAB_BENCH, PW + 20, LAB_BENCH + 56, 6), hp.lighter(wood, 0.15), hp.darker(wood, 0.6), shade_amt=0.15, tex=0.05,
             brush=0.4, brush_dir=0.0, ink=INK, ink_w=4)
    hp.paint(Ld, np.array([(-20, LAB_BENCH + 56), (PW + 20, LAB_BENCH + 56), (PW + 20, PH + 10), (-20, PH + 10)], float), wood, hp.darker(wood, 0.55),
             shade_amt=0.2, tex=0.05, brush=0.45, brush_dir=0.0, ink=INK, ink_w=4)
    for k, x in enumerate((900, 980, 1060)):   # tools on the bench
        hp.stroke(Ld, [(x, LAB_BENCH + 4), (x + 60, LAB_BENCH - 40)], 9, rgb(['#2a2a2e', '#8a6a3a', '#5a5a62'][k]))
    save_rgba('lab_fg.png', layers_rgba(cf))
    print(f'lab {time.time() - t0:.0f}s', flush=True)


# ---------- New York, the 1930s: the RCA skyscraper ----------
CITY_FLOOR = 2150


def city():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=641, light=LIGHT)
    L = cv.layer(blur=1.0, brush=0.3)
    gradient(L, 0, 0, PW, 1900, [(0, '#9ab8d8'), (0.7, '#d8e0e4'), (1, '#e8e0d0')])
    L2 = cv.layer(blur=0.6, brush=0.3)
    rng = np.random.default_rng(6)
    for (x0, x1, top, c) in ((-20, 300, 700, '#8a8a92'), (1000, 1320, 820, '#7a7a84'), (220, 420, 1000, '#9a9298'), (880, 1080, 950, '#928a90')):
        box(L2, x0, top, x1, 1960, c, r=2, ink_w=3)
        for wy in np.arange(top + 40, 1900, 70):
            for wx in np.arange(x0 + 24, x1 - 30, 56):
                hp.paint(L2, hp.rrect(wx, wy, wx + 26, wy + 36, 2), rgb('#4a5060') if rng.random() < 0.7 else rgb('#e8d890'), tex=0.0, brush=0.0)
    # The skyscraper: stepped art deco tower
    stone = rgb('#d8cfb8')
    tiers = [(450, 846, 560, 1960), (490, 806, 330, 560), (530, 766, 170, 330), (580, 716, 60, 170)]
    for (x0, x1, y0, y1) in tiers:
        hp.paint(L2, hp.rrect(x0, y0, x1, y1, 2), stone, hp.darker(stone, 0.72), hp.lighter(stone, 0.2), shade_amt=0.2, light_amt=0.1, tex=0.04,
                 brush=0.3, brush_dir=math.pi / 2, ink=INK, ink_w=3.5)
        for x in np.arange(x0 + 26, x1 - 10, 34):
            hp.stroke(L2, [(x, y0 + 16), (x, y1 - 6)], 5, hp.darker(stone, 0.6), opacity=0.55)
    hp.stroke(L2, [(648, 60), (648, -40)], 8, INK)
    box(L2, 500, 380, 796, 500, '#2a2a30', r=6, ink_w=3)
    put_text(L2, "RCA", ANTON, 96, '#f2d870', 648, 442)
    box(L2, 560, 1760, 736, 1960, '#3a3028', r=4, ink_w=3)   # the doors
    hp.stroke(L2, [(648, 1770), (648, 1960)], 4, INK)
    gradient(L2, 0, 1960, PW, PH, [(0, '#8a8a88'), (1, '#6a6a68')])   # sidewalk and street
    hp.stroke(L2, [(0, 1962), (PW, 1962)], 6, INK)
    for x in np.arange(0, PW, 160):
        hp.stroke(L2, [(x, 1966), (x - 60, PH)], 3, rgb('#5a5a58'), opacity=0.6)
    La = cv.layer(mode="add")
    glow(La, 648, 300, 420, 500, (0.12, 0.12, 0.1), 160)
    bg = hp.finish(cv, bg="#c8d4dc", grade=False, as_float=True, bloom=0.12)
    save_rgb('city_bg.png', bg)
    print(f'city {time.time() - t0:.0f}s', flush=True)


# ---------- a courtroom ----------
# The judge's bench at the top (the judge sits behind it, head above JUDGE_DESK); the double doors at the back left
# (DOORS); court_fg is the wooden railing in front (top at COURT_RAIL). People stand with their feet at COURT_FLOOR.
JUDGE_DESK, COURT_RAIL, COURT_FLOOR = 1080, 1700, 2150
DOORS = (40, 760, 300, 1420)


def court():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=651, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.3)
    gradient(L, 0, 0, PW, 1500, [(0, '#e2d8c4'), (1, '#cfc2a8')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1500, 0), 0.3, 90, angle=math.pi / 2, seed=12, warm="#f4ecd8", cool="#8a7a62")
    L2 = cv.layer(blur=0.4, brush=0.3)
    gradient(L2, 0, 1180, PW, PH, [(0, '#6a4428'), (1, '#4a2e1a')])   # panelling
    for x in np.arange(30, PW, 250):
        box(L2, x, 1230, x + 200, 1640, '#5e3c22', r=4, ink_w=2.2)
    box(L2, -10, 1170, PW + 10, 1200, '#4a2e1a', r=2, ink_w=3)
    for (x0, x1) in ((880, 1100),):   # a tall window with light
        gradient(L2, x0, 180, x1, 1000, [(0, '#f4f8fa'), (1, '#dce8ec')])
        hp.stroke(L2, hp.rrect(x0, 180, x1, 1000, 2), 10, rgb('#6a4428'), closed=True)
        hp.stroke(L2, [((x0 + x1) / 2, 180), ((x0 + x1) / 2, 1000)], 7, rgb('#6a4428'))
        for y in (380, 590, 800):
            hp.stroke(L2, [(x0, y), (x1, y)], 7, rgb('#6a4428'))
    # The double doors at the back left
    x0, y0, x1, y1 = DOORS
    box(L2, x0 - 30, y0 - 40, x1 + 30, y1, '#4a2e1a', r=4, ink_w=3.5)
    for (a, b) in ((x0, (x0 + x1) / 2 - 4), ((x0 + x1) / 2 + 4, x1)):
        box(L2, a, y0, b, y1, '#6a4428', r=3, ink_w=3)
        box(L2, a + 20, y0 + 40, b - 20, y0 + 300, '#5e3c22', r=3, ink_w=2)
        box(L2, a + 20, y0 + 340, b - 20, y1 - 40, '#5e3c22', r=3, ink_w=2)
    for bx in ((x0 + x1) / 2 - 24, (x0 + x1) / 2 + 24):
        hp.paint(L2, hp.ellipse(bx, (y0 + y1) / 2, 10, 10, 14), rgb('#d8b050'), ink=INK, ink_w=2)
    # The seal over the bench: the scales of justice
    hp.paint(L2, hp.ellipse(648, 420, 150, 150, 60), rgb('#c8a050'), rgb('#8a6a2a'), rgb('#f2d890'), shade_amt=0.2, light_amt=0.3, ink=INK, ink_w=4)
    hp.paint(L2, hp.ellipse(648, 420, 118, 118, 60), rgb('#e8d8b0'), ink=INK, ink_w=2.5)
    hp.stroke(L2, [(648, 340), (648, 500)], 6, INK)
    hp.stroke(L2, [(570, 370), (726, 370)], 6, INK)
    for sx in (580, 716):
        hp.stroke(L2, [(sx, 372), (sx - 24, 440)], 3, INK)
        hp.stroke(L2, [(sx, 372), (sx + 24, 440)], 3, INK)
        hp.stroke(L2, hp.quad((sx - 30, 440), (sx, 460), (sx + 30, 440), 12), 5, INK)
    # The bench
    bench = rgb('#5a3820')
    hp.paint(L2, hp.rrect(370, JUDGE_DESK, 926, 1420, 6), bench, hp.darker(bench, 0.6), hp.lighter(bench, 0.25), shade_amt=0.2, light_amt=0.1, tex=0.05,
             brush=0.4, brush_dir=0.0, ink=INK, ink_w=4)
    box(L2, 350, JUDGE_DESK - 26, 946, JUDGE_DESK + 10, '#6a4428', r=4, ink_w=3)
    for x in (460, 648, 836):
        box(L2, x - 70, JUDGE_DESK + 70, x + 70, 1370, '#4e3018', r=4, ink_w=2.2)
    gradient(L2, 0, 1420, PW, PH, [(0, '#7a5434'), (1, '#5c3c24')])   # floor
    hp.stroke(L2, [(0, 1422), (PW, 1422)], 5, INK)
    La = cv.layer(mode="add")
    glow(La, 990, 600, 300, 500, (0.14, 0.13, 0.1), 140)
    bg = hp.finish(cv, bg="#cfc2a8", grade=False, as_float=True, bloom=0.12)
    save_rgb('court_bg.png', bg)
    cf = hp.Canvas(PW, PH, seed=652, light=LIGHT)
    Lr = cf.layer(brush=0.35)
    rail = rgb('#6a4428')
    box(Lr, -20, COURT_RAIL, PW + 20, COURT_RAIL + 40, '#6a4428', r=6, ink_w=4)
    for x in np.arange(30, PW, 90):
        hp.paint(Lr, hp.rrect(x, COURT_RAIL + 40, x + 30, PH + 10, 6), rail, hp.darker(rail, 0.6), hp.lighter(rail, 0.25), shade_amt=0.2, tex=0.04,
                 brush=0.3, ink=INK, ink_w=3)
    box(Lr, -20, PH - 80, PW + 20, PH + 20, '#5a3820', r=4, ink_w=3)
    save_rgba('court_fg.png', layers_rgba(cf))
    print(f'court {time.time() - t0:.0f}s', flush=True)


# ---------- props ----------
# The horse faces right; the legs hang from HORSE_LEGS (front pair, back pair) and reach the ground HORSE_LEG below
# them (design px); the traces hook on at HORSE_COLLAR.
HORSE_LEGS = {'fl': (470, 330), 'fr': (440, 335), 'bl': (200, 330), 'br': (230, 335)}
HORSE_LEG, HORSE_COLLAR = 190, (455, 245)
PLOUGH_HANDLES, PLOUGH_HITCH = (40, 70), (500, 205)   # where Philo holds it, where the traces tie on (design px)
SCREEN = (210, 190, 118)   # the receiver's round screen: centre x, y, radius (design px)


def props(only=None):
    t0 = time.time()

    def sprite(name, w, h, draw, light=LIGHT, brush=0.3):
        if only and name not in only:
            return
        cv = hp.Canvas(w, h, seed=sum(map(ord, name)) % 1000, light=light)
        L = cv.layer(brush=brush)
        draw(L)
        save_rgba(name + '.png', layers_rgba(cv, full=True))

    # The plough horse, side on, facing right (legs drawn by edit.py)
    def horse(L):
        coat, dark = rgb('#8a5a34'), rgb('#4a2e1a')
        tail = hp.catmull([(110, 230), (60, 270), (50, 360), (80, 430), (100, 360), (120, 280)], n=8)
        hp.paint(L, tail, dark, hp.darker(dark, 0.6), hp.lighter(dark, 0.3), shade_amt=0.2, tex=0.04, brush=0.5, brush_dir=math.pi / 2, ink=INK, ink_w=3)
        body = hp.catmull([(110, 250), (150, 180), (300, 160), (440, 170), (500, 220), (500, 300), (440, 350), (300, 360), (150, 350), (110, 300)], n=8)
        hp.paint(L, body, coat, hp.darker(coat, 0.62), hp.lighter(coat, 0.3), shade_amt=0.22, light_amt=0.1, tex=0.05, form=0.35, brush=0.4, ink=INK,
                 ink_w=4)
        neck = np.array([(420, 190), (520, 80), (590, 70), (560, 150), (500, 260)], float)
        neck = hp.catmull(list(map(tuple, neck)), n=8)
        hp.paint(L, neck, coat, hp.darker(coat, 0.62), hp.lighter(coat, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.05, brush=0.4, ink=INK, ink_w=4)
        head = hp.ellipse(615, 120, 80, 42, 40, rot=0.5)
        hp.paint(L, head, coat, hp.darker(coat, 0.62), hp.lighter(coat, 0.3), shade_amt=0.2, light_amt=0.12, tex=0.04, ink=INK, ink_w=4)
        hp.paint(L, hp.ellipse(660, 150, 30, 24, 24), rgb('#c8a888'), ink=INK, ink_w=2.5)   # muzzle
        hp.paint(L, hp.ellipse(664, 148, 5, 4, 10), INK, tex=0.0, brush=0.0)
        hp.paint(L, hp.ellipse(600, 98, 9, 10, 14), INK, tex=0.0, brush=0.0)                 # eye
        hp.paint(L, hp.ellipse(603, 95, 3, 3, 8), rgb('#ffffff'), tex=0.0, brush=0.0)
        for ex in (548, 568):                                                                  # ears
            hp.paint(L, np.array([(ex, 72), (ex + 8, 30), (ex + 22, 74)], float), coat, ink=INK, ink_w=3)
        mane = hp.catmull([(540, 60), (500, 90), (450, 150), (420, 200), (440, 210), (480, 150), (520, 100), (560, 72)], n=8)
        hp.paint(L, mane, dark, hp.darker(dark, 0.6), hp.lighter(dark, 0.3), shade_amt=0.2, tex=0.04, brush=0.5, ink=INK, ink_w=3)
        collar = hp.ellipse(*HORSE_COLLAR, 30, 64, 30, rot=-0.5)   # the collar: a padded leather ring round the neck
        hp.stroke(L, collar, 22, INK, closed=True)
        hp.stroke(L, collar, 15, rgb('#6a4a2a'), closed=True)
        hp.stroke(L, collar, 5, rgb('#9a7a4a'), closed=True, opacity=0.8)
        hp.stroke(L, [(HORSE_COLLAR[0], HORSE_COLLAR[1] + 40), (300, 250), (130, 260)], 7, rgb('#2a1e14'))   # harness strap
    sprite('horse', 720, 460, horse)

    # A wooden plough, side on, facing right: handles up at the back, the blade at the front bottom
    def plough(L):
        wood, iron = rgb('#8a6a3a'), rgb('#5a5a62')
        hp.stroke(L, [(40, 70), (220, 230)], 14, INK)
        hp.stroke(L, [(40, 70), (220, 230)], 9, wood)
        hp.stroke(L, [(80, 50), (250, 220)], 14, INK)
        hp.stroke(L, [(80, 50), (250, 220)], 9, wood)
        beam = np.array([(180, 200), (500, 190), (504, 214), (190, 236)], float)
        hp.paint(L, beam, wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.3), shade_amt=0.2, tex=0.05, brush=0.4, brush_dir=0.0, ink=INK, ink_w=3)
        blade = np.array([(300, 230), (400, 236), (440, 290), (330, 296)], float)
        hp.paint(L, blade, iron, hp.darker(iron, 0.6), rgb('#b8b8c2'), shade_amt=0.25, light_amt=0.3, ink=INK, ink_w=3)
    sprite('plough', 540, 320, plough)

    # The 1927 receiver: a wooden cabinet with a round glass screen and two dials
    def receiver(L):
        wood = rgb('#5a3a22')
        hp.paint(L, hp.rrect(14, 30, 406, 400, 24), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.3), shade_amt=0.2, light_amt=0.12, tex=0.05,
                 brush=0.4, ink=INK, ink_w=4)
        cx, cy, r = SCREEN
        hp.paint(L, hp.ellipse(cx, cy, r + 18, r + 18, 60), rgb('#2a2a2e'), ink=INK, ink_w=3)
        hp.paint(L, hp.ellipse(cx, cy, r, r, 60), rgb('#1e2a24'), rgb('#0e1410'), rgb('#3a5a48'), shade_amt=0.3, light_amt=0.3, tex=0.0, brush=0.0)
        hp.stroke(L, hp.quad((cx - 70, cy - 70), (cx - 40, cy - 92), (cx, cy - 98), 12), 7, rgb('#ffffff'), opacity=0.35)
        for dx in (130, 290):
            hp.paint(L, hp.ellipse(dx, 350, 26, 26, 24), rgb('#c8a050'), rgb('#8a6a2a'), rgb('#f2d890'), shade_amt=0.2, light_amt=0.3, ink=INK, ink_w=2.5)
            hp.stroke(L, [(dx, 350), (dx + 14, 336)], 4, INK)
    sprite('receiver', 420, 420, receiver)

    # The camera: a metal box with a long glass tube and a lens at the front (facing right)
    def tvcamera(L):
        steel = rgb('#5a5a62')
        hp.paint(L, hp.rrect(30, 80, 330, 250, 14), steel, hp.darker(steel, 0.6), rgb('#9a9aa4'), shade_amt=0.2, light_amt=0.2, tex=0.04, ink=INK, ink_w=4)
        hp.paint(L, hp.rrect(320, 120, 470, 210, 40), rgb('#c8e0e8'), rgb('#8aa8b8'), rgb('#ffffff'), shade_amt=0.2, light_amt=0.4, tex=0.0, brush=0.0,
                 opacity=0.85, ink=INK, ink_w=3)
        hp.paint(L, hp.ellipse(470, 165, 22, 48, 30), rgb('#2a3a5a'), light=rgb('#8aa8d8'), light_amt=0.4, ink=INK, ink_w=3)
        for k in range(5):
            hp.stroke(L, hp.ellipse(250 - 20 * k, 165, 12, 60, 20), 4, rgb('#c87a3a'), closed=True)
        hp.stroke(L, [(180, 250), (180, 300)], 12, INK)
        hp.stroke(L, [(110, 300), (250, 300)], 10, INK)
    sprite('tvcamera', 500, 310, tvcamera)

    # The 1922 sketch: Philo's camera tube in pencil on old paper
    def sketch(L):
        paper = rgb('#efe2c2')
        hp.paint(L, hp.rrect(8, 8, 592, 432, 6), paper, hp.darker(paper, 0.86), rgb('#fbf4e2'), shade_amt=0.05, light_amt=0.04, tex=0.08, brush=0.2,
                 form=0.0, ink=INK, ink_w=3)
        pencil = rgb('#3a3a46')
        hp.stroke(L, hp.rrect(140, 150, 460, 290, 60), 4, pencil, closed=True)
        hp.stroke(L, hp.ellipse(140, 220, 30, 70, 30), 4, pencil, closed=True)
        hp.stroke(L, [(60, 220), (110, 220)], 4, pencil)
        hp.stroke(L, [(98, 210), (110, 220), (98, 230)], 4, pencil)
        for k in range(5):
            hp.stroke(L, hp.ellipse(250 + 36 * k, 220, 14, 86, 20), 3, pencil, closed=True)
        hp.stroke(L, [(460, 220), (540, 220)], 4, pencil)
        hp.stroke(L, hp.quad((470, 330), (520, 360), (560, 330), 12), 3, pencil)
        put_text(L, "1922", HAND, 40, '#3a3a46', 520, 64)
        put_text(L, "image dissector", HAND, 30, '#3a3a46', 300, 360)
    sprite('sketch', 600, 440, sketch)

    # A money bag with a dollar sign
    def money_bag(L):
        sack = rgb('#c8a874')
        bag = hp.catmull([(150, 70), (110, 120), (60, 220), (50, 300), (150, 330), (250, 300), (240, 220), (190, 120)], n=8)
        hp.paint(L, bag, sack, hp.darker(sack, 0.62), hp.lighter(sack, 0.3), shade_amt=0.25, light_amt=0.1, tex=0.07, form=0.35, brush=0.5, ink=INK,
                 ink_w=4)
        hp.stroke(L, hp.quad((105, 100), (150, 120), (195, 100), 12), 10, rgb('#6a4a2a'))
        put_text(L, "$", ANTON, 120, '#3a6a3a', 150, 230)
    sprite('money_bag', 300, 350, money_bag)

    # A gavel: the head is centred at (90, 60), the handle runs down-right
    def gavel(L):
        wood = rgb('#6a3a1e')
        hp.stroke(L, [(110, 80), (240, 150)], 16, INK)
        hp.stroke(L, [(110, 80), (240, 150)], 10, wood)
        head = hp.rot(hp.rrect(30, 34, 150, 86, 14), 0.5, (90, 60))
        hp.paint(L, head, wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.3), shade_amt=0.2, light_amt=0.2, tex=0.04, ink=INK, ink_w=3.5)
    sprite('gavel', 260, 170, gavel)

    # Jax's notebook, open, with a doodled TV
    def notebook(L):
        for x0_, x1_ in ((20, 300), (306, 586)):
            hp.paint(L, hp.rrect(x0_, 20, x1_, 420, 6), rgb('#f6f4ee'), rgb('#d8d4c8'), shade_amt=0.04, tex=0.02, brush=0.1, form=0.0, ink=INK, ink_w=2.5)
            for y in np.arange(70, 410, 30):
                hp.stroke(L, [(x0_ + 10, y), (x1_ - 10, y)], 1.5, rgb('#9ab8d8'), opacity=0.8)
        for y in np.arange(40, 410, 30):
            hp.stroke(L, hp.ellipse(303, y, 8, 6, 12), 3, rgb('#5a5a62'), closed=True)
        pencil = rgb('#3a3a46')
        hp.stroke(L, hp.rrect(360, 120, 540, 280, 18), 4, pencil, closed=True)
        hp.stroke(L, hp.ellipse(430, 200, 52, 52, 30), 4, pencil, closed=True)
        hp.stroke(L, [(400, 120), (380, 70)], 4, pencil)
        hp.stroke(L, [(480, 120), (500, 70)], 4, pencil)
        for dy in (170, 230):
            hp.paint(L, hp.ellipse(510, dy, 9, 9, 12), pencil, tex=0.0, brush=0.0)
        hp.stroke(L, hp.quad((80, 160), (150, 120), (220, 170), 12), 3, pencil)
        hp.stroke(L, hp.quad((80, 220), (150, 180), (220, 230), 12), 3, pencil)
    sprite('notebook', 610, 440, notebook)
    print(f'props {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    which = sys.argv[1:] or ['shared', 'field', 'fieldtop', 'blueprint', 'lab', 'city', 'court', 'props']
    for name in which:
        if name.startswith("props="):
            props(set(name[6:].split(",")))
        else:
            globals()[name]()
