"""Paints the sets and props for "Late to class, he solved the unsolvable" (Jaxvu) with lib/handpaint.py, in the
painted-stickman style (projects/plant-fact/STYLE.md): a 1939 Berkeley lecture room, George's room at night and on a
Sunday morning (the Campanile in the window), and the props. Jax's present-day classroom comes from
projects/all-nighter (its art.py paints it; it is copied here).

Sets are 1296x2304 (1.2x the 1080x1920 video, so the camera can push in without blur) and saved ungraded: edit.py
composites the characters and grades every finished frame. Backgrounds are 16-bit RGB PNGs; layers in front of the
characters and the props are 16-bit RGBA PNGs (straight alpha). Props are saved at twice their design size.

Usage: python art.py [lecture] [room] [classroom] [props] [props=name,name]   (no arguments: everything)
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
    """A font from assets/fonts, or a Windows system font, with Oswald as the fallback."""
    p = os.path.join(ROOT, 'assets', 'fonts', name)
    if os.path.exists(p):
        return p
    p = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', name)
    return p if os.path.exists(p) else os.path.join(ROOT, 'assets', 'fonts', 'Oswald-Bold.ttf')


ANTON, OSWALD, SERIF_B, HAND = 'Anton-Regular.ttf', 'Oswald-Bold.ttf', 'georgiab.ttf', 'PatrickHand.ttf'


# ---------- helpers (as in projects/eiffel-con/art.py) ----------
def save_rgb(name, img):
    os.makedirs(ART, exist_ok=True)
    cv2.imwrite(os.path.join(ART, name), cv2.cvtColor((np.clip(img, 0, 1) * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGB2BGR))


def save_rgba(name, rgba):
    """Premultiplied float RGBA -> straight-alpha 16-bit PNG."""
    os.makedirs(ART, exist_ok=True)
    a = rgba[..., 3:]
    col = np.where(a > 1e-4, rgba[..., :3] / np.maximum(a, 1e-4), 0)
    out = np.dstack((np.clip(col, 0, 1), np.clip(a, 0, 1)))
    cv2.imwrite(os.path.join(ART, name), cv2.cvtColor((out * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGBA2BGRA))


def layers_rgba(cv, full=False):
    """All of a canvas's layers merged (no finish) as premultiplied RGBA at output size, or at 2x with full=True."""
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


def text_img(text, name, size, color, stroke=0, stroke_color="#000000", rot=0.0, spacing=0):
    f = ImageFont.truetype(font(name), int(size * SS))
    d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    box = d0.multiline_textbbox((0, 0), text, font=f, stroke_width=int(stroke * SS), spacing=spacing, align='center')
    w, h = int(math.ceil(box[2] - box[0])) + 8, int(math.ceil(box[3] - box[1])) + 8
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).multiline_text((4 - box[0], 4 - box[1]), text, font=f, fill=color, stroke_width=int(stroke * SS),
                                       stroke_fill=stroke_color, spacing=spacing, align='center')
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


def text_lines(L, x0, x1, y0, n, gap, width=2.5, col='#55504a', seed=0, opacity=0.7):
    rng = np.random.default_rng(seed)
    for j in range(n):
        y = y0 + j * gap
        xe = x1 - (rng.uniform(0, 0.4) * (x1 - x0) if j % 5 == 4 else rng.uniform(0, 0.06) * (x1 - x0))
        hp.stroke(L, [(x0, y), (xe, y + rng.uniform(-0.6, 0.6))], width, rgb(col), opacity=opacity, var=0.3)


def scribble(L, x0, x1, y, h, seed=0, col='#3a3f5c', width=2.5, opacity=0.8):
    """A line of hand-written maths: little loops and squiggles."""
    rng = np.random.default_rng(seed)
    x = x0
    while x < x1:
        w = rng.uniform(10, 26)
        pts = [(x + w * u, y + h * 0.5 * math.sin(u * rng.uniform(4, 9) + rng.uniform(0, 3))) for u in np.linspace(0, 1, 8)]
        hp.stroke(L, pts, width, rgb(col), opacity=opacity, var=0.3)
        x += w + rng.uniform(6, 16)


def ink_stamp(w, h, draw, color, seed=0):
    """A rubber-stamp mark at 2x: `draw(d, s)` draws in white on a PIL 'L' image; the ink is broken up by noise."""
    im = Image.new('L', (w * SS, h * SS), 0)
    draw(ImageDraw.Draw(im), SS)
    a = np.asarray(im).astype(np.float32) / 255
    rng = np.random.default_rng(seed)
    n = cv2.GaussianBlur(rng.random(a.shape).astype(np.float32), (0, 0), 1.6)
    n = (n - n.mean()) / (n.std() + 1e-6)
    big = cv2.GaussianBlur(rng.random(a.shape).astype(np.float32), (0, 0), 16)
    big = (big - big.mean()) / (big.std() + 1e-6)
    a = a * np.clip(0.9 + 0.3 * n, 0, 1) * np.clip(0.88 + 0.22 * big, 0.5, 1)
    a = cv2.GaussianBlur(a, (0, 0), 0.7) * 0.92
    return np.dstack((a[..., None] * rgb(color), a)).astype(np.float32)


# ---------- the 1939 lecture room ----------
# The chalkboard (BOARD) fills the middle of the front wall; the door (DOOR, a separate prop over a doorway into the
# lit corridor) is on the left; the floor starts at y 1760 and people stand with their feet at about y 2180.
BOARD = (360, 520, 1180, 1240)
DOOR = (40, 760, 320, 1760)
LECTURE_FLOOR = 2180


def lecture():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=121, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.32)
    gradient(L, 0, 0, PW, 1760, [(0, '#c9cfae'), (0.55, '#d6d9b8'), (1, '#c3c8a3')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1760, 0), 0.38, 110, angle=1.5, seed=3, warm="#fff4d6", cool="#4a5a3a")
    wood = rgb('#7a4b2c')
    hp.paint(L, np.array([(0, 1480), (PW, 1480), (PW, 1762), (0, 1762)], float), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.3),
             shade_amt=0.06, tex=0.05, form=0.15, brush_dir=math.pi / 2)
    for x in np.arange(10, PW, 214):
        hp.stroke(L, hp.rrect(x + 16, 1516, x + 196, 1730, 6), 3, hp.darker(wood, 0.6), closed=True, opacity=0.85)
    box(L, -10, 1462, PW + 10, 1496, '#6a3f24', r=4, ink_w=3)
    floor = np.array([(0, 1760), (PW, 1760), (PW, PH), (0, PH)], float)
    hp.paint(L, floor, rgb('#a8733f'), rgb('#6e4527'), rgb('#d39b62'), shade_amt=0.05, tex=0.05, form=0.2, brush_dir=0.0)
    for k, y in enumerate((1810, 1880, 1980, 2120, 2290)):
        hp.stroke(L, [(0, y), (PW, y + 4)], 3, rgb('#5d3a24'), opacity=0.7)
        for x in np.arange(60 + 150 * (k % 2), PW, 300):
            hp.stroke(L, [(x, y), (x - 6, y + 70 + 30 * k)], 2.5, rgb('#5d3a24'), opacity=0.55)
    hp.stroke(L, [(0, 1760), (PW, 1760)], 4, INK)
    # Ceiling cornice and two globe lamps
    hp.paint(L, hp.rrect(-10, -10, PW + 10, 90, 0), rgb('#e6e2cc'), rgb('#b8b49a'), shade_amt=0.3, tex=0.02, ink=INK, ink_w=3)
    for lx in (330, 1010):
        hp.stroke(L, [(lx, 90), (lx, 210)], 5, INK)
        hp.paint(L, hp.rrect(lx - 22, 200, lx + 22, 226, 6), rgb('#8a6a3a'), ink=INK, ink_w=2.5)
        hp.paint(L, hp.ellipse(lx, 272, 58, 54, 40), rgb('#fff1c8'), rgb('#e6c88a'), rgb('#ffffff'), shade_amt=0.15, light_amt=0.1, tex=0.0,
                 brush=0.0, ink=INK, ink_w=3)
    # The chalkboard with its tray, chalk and an eraser
    Lb = cv.layer(blur=0.3, brush=0.3)
    x0, y0, x1, y1 = BOARD
    box(Lb, x0 - 30, y0 - 30, x1 + 30, y1 + 30, '#6a3f24', r=8, ink_w=4, shade_amt=0.1, light_amt=0.08, brush_dir=0.0)
    hp.paint(Lb, hp.rrect(x0, y0, x1, y1, 4), rgb('#2f3b33'), rgb('#232d27'), rgb('#3f4f44'), shade_amt=0.06, light_amt=0.05, tex=0.06,
             form=0.18, brush_dir=0.2, brush_size=120, ink=INK, ink_w=3)
    rng = np.random.default_rng(9)
    for _ in range(14):
        cxs, cys = rng.uniform(x0 + 80, x1 - 80), rng.uniform(y0 + 60, y1 - 60)
        hp.soft(Lb, hp.rot(hp.ellipse(cxs, cys, rng.uniform(60, 180), rng.uniform(14, 40), 30), rng.uniform(-0.4, 0.4), (cxs, cys)),
                rgb('#cfe0d6'), 18, rng.uniform(0.04, 0.09))
    box(Lb, x0 - 46, y1 + 26, x1 + 46, y1 + 56, '#5a3420', r=5, ink_w=3)
    for (cx, c) in ((520, '#f4f1e8'), (580, '#f4f1e8'), (1010, '#ffe58a')):
        hp.paint(Lb, hp.rrect(cx - 24, y1 + 14, cx + 24, y1 + 28, 6), rgb(c), tex=0.0, form=0.1, brush=0.0, ink=INK, ink_w=2)
    box(Lb, 1060, y1 + 2, 1150, y1 + 28, '#6b4a2e', r=5, ink_w=2.5)
    hp.paint(Lb, hp.rrect(1060, y1 + 20, 1150, y1 + 29, 3), rgb('#e9e4d8'), tex=0, form=0, brush=0.0, ink=INK, ink_w=2)
    # The clock above the board, showing a few minutes past nine
    cx, cy, r = 770, 330, 82
    hp.paint(Lb, hp.ellipse(cx, cy, r + 12, r + 12, 70), rgb('#5a3420'), rgb('#3a2214'), rgb('#8a5a34'), shade_amt=0.15, ink=INK, ink_w=4)
    hp.paint(Lb, hp.ellipse(cx, cy, r, r, 70), rgb('#f4efe2'), rgb('#cfc6b0'), shade_amt=0.1, tex=0.02, brush=0.1, ink=INK, ink_w=2.5)
    for k in range(12):
        a = k * math.pi / 6
        hp.stroke(Lb, [(cx + r * 0.74 * math.sin(a), cy - r * 0.74 * math.cos(a)), (cx + r * 0.9 * math.sin(a), cy - r * 0.9 * math.cos(a))],
                  4 if k % 3 == 0 else 2.5, INK)
    hp.stroke(Lb, [(cx, cy), (cx - r * 0.45, cy + r * 0.02)], 7, INK)
    hp.stroke(Lb, [(cx, cy), (cx + r * 0.2, cy - r * 0.6)], 5, INK)
    # A Cal pennant on the right wall
    pen = np.array([(1192, 640), (1192, 800), (1296, 720)], float)
    hp.paint(Lb, pen, rgb('#2c4a8a'), rgb('#1c3060'), shade_amt=0.15, tex=0.03, ink=INK, ink_w=3)
    put_text(Lb, "CAL", ANTON, 40, '#e8c35a', 1230, 720, rot=-0.0)
    # The doorway into the corridor (the door itself is the 'door_lecture' prop)
    dx0, dy0, dx1, dy1 = DOOR
    box(Lb, dx0 - 26, dy0 - 30, dx1 + 26, dy1 + 2, '#5a3420', r=4, ink_w=3.5)
    gradient(Lb, dx0, dy0, dx1, dy1, [(0, '#e9dcb6'), (1, '#c9b78e')])
    hp.paint(Lb, np.array([(dx0, dy1 - 120), (dx1, dy1 - 120), (dx1, dy1), (dx0, dy1)], float), rgb('#9a7b56'), tex=0.03, brush=0.2)
    hp.stroke(Lb, hp.rrect(dx0, dy0, dx1, dy1, 2), 3, INK, closed=True)
    La = cv.layer(mode="add")
    for lx in (330, 1010):
        glow(La, lx, 272, 160, 150, (0.3, 0.24, 0.12), 50)
    glow(La, 760, 900, 720, 700, (0.08, 0.06, 0.02), 220)
    bg = hp.finish(cv, bg="#c9cfae", grade=False, as_float=True, bloom=0.1)
    save_rgb('lecture_bg.png', bg)
    print(f'lecture {time.time() - t0:.0f}s', flush=True)


# ---------- George's room ----------
# The window (with Berkeley's Campanile) is on the left of the back wall over the desk, the door (the 'door_room' prop
# over a doorway into the lit hallway) on the right; the wall clock hangs at CLOCK (hands drawn in edit.py). room_desk
# is the desk in front of George at night (top at DESK_Y); room_bed is the bed in front of the door.
ROOM_WIN = (150, 420, 640, 1080)
ROOM_DOOR = (840, 600, 1170, 1760)
ROOM_CLOCK = (1005, 330, 64)
DESK_Y = 1450
PILLOW = (1135.0, 1500.0)   # where George's head lies in bed


def campanile(L, cx, base, h, col, lit=False):
    """Berkeley's Sather Tower: a tall square shaft, the open belfry with a clock face, and a pointed roof."""
    w = h * 0.12
    shaft = np.array([(cx - w / 2, base), (cx + w / 2, base), (cx + w / 2 * 0.92, base - h * 0.72), (cx - w / 2 * 0.92, base - h * 0.72)])
    hp.paint(L, shaft, col, hp.darker(col, 0.75), hp.lighter(col, 0.2), shade_amt=0.12, light_amt=0.06, tex=0.02, brush=0.15, ink=INK, ink_w=2)
    bel = hp.rrect(cx - w * 0.52, base - h * 0.84, cx + w * 0.52, base - h * 0.72, 2)
    hp.paint(L, bel, col, hp.darker(col, 0.75), shade_amt=0.12, tex=0.02, brush=0.0, ink=INK, ink_w=2)
    for k in range(3):
        xx = cx - w * 0.3 + k * w * 0.3
        hp.paint(L, hp.rrect(xx - w * 0.08, base - h * 0.82, xx + w * 0.08, base - h * 0.75, 3), rgb('#2a2a36'), tex=0, brush=0.0)
    roof = np.array([(cx - w * 0.56, base - h * 0.84), (cx + w * 0.56, base - h * 0.84), (cx, base - h)], float)
    hp.paint(L, roof, hp.darker(col, 0.85), hp.darker(col, 0.6), shade_amt=0.15, tex=0.02, brush=0.0, ink=INK, ink_w=2)
    face = (cx, base - h * 0.66)
    hp.paint(L, hp.ellipse(face[0], face[1], w * 0.28, w * 0.28, 24), rgb('#fff1b8') if lit else rgb('#f2ecdc'), tex=0, brush=0.0,
             ink=INK, ink_w=1.6)
    return face


def room_set(variant):
    """George's room, painted for 'night' (lamp light, stars, the Campanile's clock glowing) or 'day' (Sunday morning)."""
    t0 = time.time()
    night = variant == "night"
    cv = hp.Canvas(PW, PH, seed=131, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.32)
    wall = [(0, '#d8c7a4'), (0.6, '#cdb994'), (1, '#bfa983')]
    gradient(L, 0, 0, PW, 1760, wall)
    for x in np.arange(0, PW + 60, 60):
        hp.stroke(L, [(x, 0), (x, 1760)], 10, rgb('#c4af88'), opacity=0.5)
        hp.stroke(L, [(x + 30, 0), (x + 30, 1760)], 2, rgb('#9a6a44'), opacity=0.25)
    hp.brush_over(L, hp.rrect(0, 0, PW, 1760, 0), 0.36, 110, angle=1.52, seed=4, warm="#fff1d2", cool="#5a4a3a")
    floor = np.array([(0, 1760), (PW, 1760), (PW, PH), (0, PH)], float)
    hp.paint(L, floor, rgb('#9a6a3f'), rgb('#6a4327'), rgb('#c08a5c'), shade_amt=0.05, tex=0.05, form=0.2, brush_dir=0.0)
    for k, y in enumerate((1820, 1910, 2040, 2210)):
        hp.stroke(L, [(0, y), (PW, y + 4)], 3, rgb('#5d3a24'), opacity=0.7)
    box(L, -10, 1730, PW + 10, 1766, '#6a3f24', r=3, ink_w=3)
    hp.stroke(L, [(0, 1766), (PW, 1766)], 4, INK)
    # The window: the Berkeley hills and the Campanile
    WX0, WY0, WX1, WY1 = ROOM_WIN
    Lw = cv.layer(blur=1.3, brush=0.2)
    if night:
        gradient(Lw, WX0, WY0, WX1, WY1, [(0, '#0d1638'), (0.6, '#1f2f62'), (1, '#36477e')])
        rng = np.random.default_rng(5)
        for _ in range(36):
            x, y = rng.uniform(WX0 + 10, WX1 - 10), rng.uniform(WY0 + 10, WY0 + 360)
            r = rng.uniform(1.2, 2.6)
            glow(Lw, x, y, r, r, '#fff4d6', 0.6, rng.uniform(0.5, 1.0))
        hp.paint(Lw, hp.ellipse(560, 520, 40, 40, 40), rgb('#f6ecca'), rgb('#cfc29c'), rgb('#ffffff'), shade_amt=0.14, tex=0.02, brush=0.15)
        hills, tower, roofs = '#1a2448', '#7d86a8', '#141c3c'
    else:
        gradient(Lw, WX0, WY0, WX1, WY1, [(0, '#9fc3dd'), (0.6, '#e6e6d6'), (1, '#f6d9aa')])
        hills, tower, roofs = '#8aa07a', '#efe8da', '#9a8a7a'
    xs = np.linspace(WX0, WX1, 30)
    hp.paint(Lw, np.vstack((np.stack((xs, 880 + 40 * np.sin((xs - WX0) / 90)), 1), [(WX1, WY1), (WX0, WY1)])), rgb(hills), tex=0.03, brush=0.2)
    face = campanile(Lw, 430, 1000, 430, rgb(tower), lit=night)
    roof = [(WX0, 1010), (220, 1000), (220, 975), (300, 975), (300, 1010), (380, 1004), (520, 1004), (520, 970), (600, 970), (600, 1006),
            (WX1, 1006), (WX1, WY1), (WX0, WY1)]
    hp.paint(Lw, np.array(roof, float), rgb(roofs), tex=0.02, brush=0.1, form=0.0)
    Lf = cv.layer(blur=0.5, brush=0.35)
    frame = rgb('#f2ead6')
    for (x0, y0, x1, y1) in ((WX0 - 24, WY0 - 24, WX1 + 24, WY0), (WX0 - 24, WY0, WX0, WY1), (WX1, WY0, WX1 + 24, WY1),
                             ((WX0 + WX1) / 2 - 9, WY0, (WX0 + WX1) / 2 + 9, WY1), (WX0, 740, WX1, 756)):
        box(Lf, x0, y0, x1, y1, frame, r=3, ink_w=2.6)
    box(Lf, WX0 - 44, WY1, WX1 + 44, WY1 + 32, '#e6dcc4', r=5, ink_w=3)
    cur = rgb('#7a8a5a')
    for x0, x1, hem in ((30, 150, 1190), (640, 760, 1190)):
        pts = [(x0, 396), (x1, 396)] + [(x1 - 6 + 8 * math.sin(k), y) for k, y in enumerate(np.linspace(460, hem, 6))] + \
              [(x1 - 4, hem + 10), ((x0 + x1) / 2, hem - 6), (x0 + 4, hem + 8)] + [(x0 + 6 * math.sin(k + 1), y) for k, y in enumerate(np.linspace(hem, 460, 6))]
        hp.paint(Lf, hp.catmull(pts, n=5), cur, hp.darker(cur, 0.6, 0.12), hp.lighter(cur, 0.3), shade_amt=0.18, light_amt=0.06, tex=0.05,
                 ink=INK, ink_w=3, brush_dir=math.pi / 2)
    hp.paint(Lf, hp.rrect(20, 384, 780, 400, 7), rgb('#5a3a22'), ink=INK, ink_w=2.5)
    # The doorway (the door is a prop) and the wall clock
    dx0, dy0, dx1, dy1 = ROOM_DOOR
    box(Lf, dx0 - 26, dy0 - 30, dx1 + 26, dy1 + 4, '#6a4428', r=4, ink_w=3.5)
    gradient(Lf, dx0, dy0, dx1, dy1, [(0, '#efe0b8'), (1, '#cdb88a')])
    hp.stroke(Lf, hp.rrect(dx0, dy0, dx1, dy1, 2), 3, INK, closed=True)
    cx, cy, r = ROOM_CLOCK
    hp.paint(Lf, hp.ellipse(cx, cy, r + 10, r + 10, 60), rgb('#6a4428'), rgb('#3a2414'), rgb('#9a6a44'), shade_amt=0.15, ink=INK, ink_w=3.5)
    hp.paint(Lf, hp.ellipse(cx, cy, r, r, 60), rgb('#f4efe2'), rgb('#cfc6b0'), shade_amt=0.1, tex=0.02, brush=0.1, ink=INK, ink_w=2.5)
    for k in range(12):
        a = k * math.pi / 6
        hp.stroke(Lf, [(cx + r * 0.72 * math.sin(a), cy - r * 0.72 * math.cos(a)), (cx + r * 0.9 * math.sin(a), cy - r * 0.9 * math.cos(a))],
                  3.5 if k % 3 == 0 else 2, INK)
    # A Cal pennant and a little bookshelf
    pen = np.array([(700, 1180), (700, 1300), (790, 1240)], float)
    hp.paint(Lf, pen, rgb('#2c4a8a'), rgb('#1c3060'), shade_amt=0.15, tex=0.03, ink=INK, ink_w=2.5)
    put_text(Lf, "CAL", ANTON, 30, '#e8c35a', 732, 1240)
    La = cv.layer(mode="add")
    if night:
        glow(La, 560, 520, 100, 100, (0.16, 0.16, 0.22), 30)
        glow(La, face[0], face[1], 26, 26, (0.4, 0.34, 0.12), 8)
        glow(La, 360, 1300, 520, 420, (0.42, 0.28, 0.1), 150)
    else:
        hp.soft(La, np.array([(WX0, WY1), (WX1, WY1), (WX1 + 420, 1760), (WX0 + 160, 1760)], float), (0.14, 0.11, 0.06), 50, 1.0)
        glow(La, (WX0 + WX1) / 2, 760, 420, 380, (0.1, 0.08, 0.04), 140)
    bg = hp.finish(cv, bg="#d8c7a4", grade=False, as_float=True, bloom=0.12)
    if night:  # the room at night is dim and blue outside the lamp's pool of light
        yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
        lamp = np.exp(-(((xx - 330) / 560) ** 2 + ((yy - 1320) / 520) ** 2))[..., None]
        bg = bg * (np.array([0.42, 0.46, 0.66], np.float32) * (1 - lamp) + np.array([1.0, 0.92, 0.8], np.float32) * lamp)
    save_rgb(f'room_{variant}_bg.png', bg)
    print(f'room ({variant}) {time.time() - t0:.0f}s', flush=True)


def room():
    room_set('night')
    room_set('day')
    t0 = time.time()
    # ---- the desk in front of George at night ----
    cf = hp.Canvas(PW, PH, seed=132, light=LIGHT)
    Ld = cf.layer(brush=0.4)
    top = np.array([(-20, DESK_Y), (780, DESK_Y - 6), (800, DESK_Y + 90), (-20, DESK_Y + 96)], float)
    hp.paint(Ld, top, rgb('#8a5a34'), rgb('#5a3a22'), rgb('#c48a56'), shade_amt=0.08, light_amt=0.05, tex=0.05, form=0.3, ink=INK, ink_w=4,
             brush_dir=0.0)
    front = np.array([(-20, DESK_Y + 96), (800, DESK_Y + 90), (790, PH + 20), (-20, PH + 20)], float)
    hp.paint(Ld, front, rgb('#6a4428'), rgb('#3e2616'), rgb('#8e5e36'), shade_amt=0.1, tex=0.05, form=0.25, ink=INK, ink_w=4, brush_dir=0.0)
    box(Ld, 60, DESK_Y + 160, 720, DESK_Y + 420, '#5e3c22', r=10, ink_w=3.5, brush_dir=0.0)
    hp.paint(Ld, hp.rrect(330, DESK_Y + 270, 450, DESK_Y + 294, 10), rgb('#c9a46e'), rgb('#7a5a34'), shade_amt=0.2, ink=INK, ink_w=2.5)
    for (x0, y0, ang) in ((300, DESK_Y + 8, -5), (360, DESK_Y + 16, 4)):
        sheet = hp.rot(np.array([(x0, y0), (x0 + 220, y0), (x0 + 236, y0 + 64), (x0 + 12, y0 + 64)], float), math.radians(ang), (x0 + 110, y0 + 32))
        hp.paint(Ld, sheet, rgb('#f6f1e3'), rgb('#cfc5ad'), shade_amt=0.12, tex=0.02, brush=0.15, ink=INK, ink_w=2)
    y = DESK_Y + 4
    for k, (w, h, c) in enumerate(((230, 44, '#8a2a2a'), (210, 38, '#2a4a7a'), (240, 46, '#3f6b45'), (200, 36, '#7a5a2a'))):
        x0 = 30 + 8 * math.sin(k * 1.7)
        box(Ld, x0, y - h, x0 + w, y, c, r=6, ink_w=3, shade_amt=0.14, light_amt=0.08, brush_dir=0.0)
        hp.stroke(Ld, [(x0 + 20, y - h / 2), (x0 + w * 0.5, y - h / 2)], 3, hp.lighter(rgb(c), 0.45), opacity=0.8)
        y -= h
    brass = rgb('#c9a24e')
    hp.paint(Ld, hp.ellipse(640, DESK_Y + 20, 70, 18, 30), brass, hp.darker(brass, 0.6), hp.lighter(brass, 0.4), shade_amt=0.2, ink=INK, ink_w=3)
    hp.stroke(Ld, hp.quad((640, DESK_Y + 14), (690, DESK_Y - 160), (590, DESK_Y - 250)), 12, INK)
    hp.stroke(Ld, hp.quad((640, DESK_Y + 14), (690, DESK_Y - 160), (590, DESK_Y - 250)), 6, brass)
    shade = hp.catmull([(520, DESK_Y - 280), (640, DESK_Y - 250), (610, DESK_Y - 196), (500, DESK_Y - 220)], n=4)
    hp.paint(Ld, shade, rgb('#3f6b45'), rgb('#20402a'), rgb('#7fb88a'), shade_amt=0.25, light_amt=0.15, ink=INK, ink_w=3)
    hp.paint(Ld, hp.ellipse(556, DESK_Y - 204, 44, 12, 20, rot=0.3), rgb('#fff1c4'), tex=0.0, brush=0.0, ink=INK, ink_w=2)
    hp.paint(Ld, hp.rrect(700, DESK_Y - 46, 740, DESK_Y + 4, 6), rgb('#2a2a36'), light=rgb('#6a6a80'), light_amt=0.2, ink=INK, ink_w=2.5)
    Lg = cf.layer(mode="add")
    glow(Lg, 560, DESK_Y - 160, 150, 120, (0.5, 0.4, 0.18), 50)
    save_rgba('room_desk.png', layers_rgba(cf))
    # ---- the bed in front of the door ----
    cb = hp.Canvas(PW, PH, seed=133, light=LIGHT)
    Lb = cb.layer(brush=0.4)
    frame = rgb('#7a4a2a')
    hp.paint(Lb, hp.rrect(1150, 1300, 1290, 1780, 16), frame, hp.darker(frame, 0.6), hp.lighter(frame, 0.3), shade_amt=0.15, light_amt=0.1,
             tex=0.05, ink=INK, ink_w=3.5, brush_dir=math.pi / 2)
    hp.paint(Lb, hp.rrect(470, 1560, 1240, 1740, 14), rgb('#e9e2cf'), rgb('#b8af98'), shade_amt=0.12, tex=0.03, ink=INK, ink_w=3)
    hp.paint(Lb, hp.catmull([(1040, 1470), (1200, 1460), (1214, 1540), (1050, 1556)], n=6), rgb('#f6f2e8'), rgb('#cdc5b2'), shade_amt=0.2,
             tex=0.02, ink=INK, ink_w=3)
    blanket = rgb('#a8322c')
    quilt = hp.catmull([(480, 1600), (620, 1530), (820, 1520), (980, 1540), (1070, 1560), (1080, 1720), (480, 1740)], n=6)
    hp.paint(Lb, quilt, blanket, hp.darker(blanket, 0.6), hp.lighter(blanket, 0.3), shade_amt=0.15, light_amt=0.08, tex=0.05, ink=INK, ink_w=3.5)
    for x in np.arange(540, 1060, 90):
        hp.stroke(Lb, [(x, 1550), (x - 6, 1730)], 3, hp.darker(blanket, 0.6), opacity=0.6)
    hp.stroke(Lb, hp.quad((480, 1650), (780, 1630), (1075, 1650)), 3, hp.darker(blanket, 0.6), opacity=0.6)
    for lx in (480, 1230):
        hp.paint(Lb, hp.rrect(lx - 14, 1730, lx + 14, 1880, 4), frame, ink=INK, ink_w=2.5)
    hp.paint(Lb, hp.rrect(440, 1520, 500, 1790, 12), frame, hp.darker(frame, 0.6), hp.lighter(frame, 0.3), shade_amt=0.15, ink=INK, ink_w=3)
    save_rgba('room_bed.png', layers_rgba(cb))
    print(f'room desk and bed {time.time() - t0:.0f}s', flush=True)


def classroom():
    """Jax's classroom today: painted by projects/all-nighter/art.py, copied here."""
    src = os.path.join(ROOT, 'projects', 'all-nighter', 'art')
    if not all(os.path.exists(os.path.join(src, n)) for n in ('classroom_bg.png', 'classroom_fg.png')):
        subprocess.run([sys.executable, os.path.join(ROOT, 'projects', 'all-nighter', 'art.py'), 'classroom'], check=True)
    os.makedirs(ART, exist_ok=True)
    for n in ('classroom_bg.png', 'classroom_fg.png'):
        shutil.copyfile(os.path.join(src, n), os.path.join(ART, n))
    print('classroom copied', flush=True)


# ---------- props ----------
def props(only=None):
    """Paints every prop, or just the ones named in `only`."""
    t0 = time.time()

    def sprite(name, w, h, draw, light=LIGHT, brush=0.3):
        if only and name not in only:
            return
        cv = hp.Canvas(w, h, seed=sum(map(ord, name)) % 1000, light=light)
        L = cv.layer(brush=brush)
        draw(L)
        save_rgba(name + '.png', layers_rgba(cv, full=True))

    def wood_door(L, w, h, glass=None, label=None):
        wood = rgb('#8a5a34')
        hp.paint(L, hp.rrect(4, 4, w - 4, h - 4, 4), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.3), shade_amt=0.1, light_amt=0.08, tex=0.05,
                 ink=INK, ink_w=4, brush_dir=math.pi / 2)
        if glass:
            gx0, gy0, gx1, gy1 = glass
            hp.paint(L, hp.rrect(gx0, gy0, gx1, gy1, 3), rgb('#e8ecd8'), rgb('#bfc6b0'), shade_amt=0.1, tex=0.02, brush=0.0, ink=INK, ink_w=3)
            if label:
                put_text(L, label, SERIF_B, 46, '#b8862a', (gx0 + gx1) / 2, gy0 + 70)
            panels = [(30, gy1 + 40, w - 30, h - 40)]
        else:
            panels = [(30, 40, w - 30, h * 0.45), (30, h * 0.5, w - 30, h - 40)]
        for (x0, y0, x1, y1) in panels:
            hp.paint(L, hp.rrect(x0, y0, x1, y1, 6), hp.darker(wood, 0.9), hp.darker(wood, 0.6), shade_amt=0.15, tex=0.04, ink=INK, ink_w=2.5,
                     brush_dir=math.pi / 2)
        brass = rgb('#d9b04a')
        hp.paint(L, hp.ellipse(w - 46, h * 0.53, 16, 16, 20), brass, hp.darker(brass, 0.6), hp.lighter(brass, 0.4), shade_amt=0.25,
                 light_amt=0.2, ink=INK, ink_w=2.5)

    sprite('door_lecture', 280, 1000, lambda L: wood_door(L, 280, 1000, glass=(40, 50, 240, 430), label="201"))
    sprite('door_room', 330, 1160, lambda L: wood_door(L, 330, 1160))

    # A 1930s school desk seen from the front, with an inkwell (George sits behind it)
    def student_desk(L):
        wood = rgb('#9a6a3f')
        hp.paint(L, np.array([(20, 60), (540, 60), (556, 130), (4, 130)], float), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.3),
                 shade_amt=0.08, light_amt=0.06, tex=0.05, form=0.25, ink=INK, ink_w=4, brush_dir=0.0)
        hp.paint(L, hp.ellipse(470, 92, 22, 9, 20), rgb('#1d1a1f'), tex=0.0, brush=0.0, ink=INK, ink_w=2)
        hp.paint(L, np.array([(4, 130), (556, 130), (556, 154), (4, 154)], float), hp.darker(wood, 0.8), tex=0.03, ink=INK, ink_w=3)
        hp.paint(L, np.array([(60, 154), (500, 154), (490, 330), (70, 330)], float), hp.darker(wood, 0.85), hp.darker(wood, 0.55), shade_amt=0.12,
                 tex=0.05, ink=INK, ink_w=3.5, brush_dir=0.0)
        iron = rgb('#2c2f33')
        for lx in (90, 470):
            hp.paint(L, hp.rrect(lx - 12, 330, lx + 12, 510, 4), iron, light=rgb('#7a8088'), light_amt=0.2, ink=INK, ink_w=2.5)
        hp.stroke(L, hp.quad((90, 420), (280, 380), (470, 420)), 8, INK)
    sprite('student_desk', 560, 520, student_desk)

    # The professor's desk under a towering heap of papers
    def prof_desk(L):
        wood = rgb('#6a4428')
        hp.paint(L, np.array([(10, 560), (630, 560), (640, 620), (0, 620)], float), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.3),
                 shade_amt=0.08, light_amt=0.06, tex=0.05, form=0.25, ink=INK, ink_w=4, brush_dir=0.0)
        hp.paint(L, np.array([(20, 620), (620, 620), (612, 890), (28, 890)], float), hp.darker(wood, 0.85), hp.darker(wood, 0.55), shade_amt=0.12,
                 tex=0.05, ink=INK, ink_w=4, brush_dir=0.0)
        box(L, 60, 660, 300, 840, '#5a3a22', r=8, ink_w=3)
        box(L, 340, 660, 580, 840, '#5a3a22', r=8, ink_w=3)
        rng = np.random.default_rng(4)
        y = 566
        k = 0
        while y > 40:
            w = 380 - 0.12 * (566 - y) + rng.uniform(-30, 30)
            cx = 320 + 18 * math.sin(k * 0.9) + rng.uniform(-10, 10)
            h = rng.uniform(16, 26)
            ang = rng.uniform(-5, 5)
            sheet = hp.rot(hp.rrect(cx - w / 2, y - h, cx + w / 2, y, 2), math.radians(ang), (cx, y - h / 2))
            c = rgb(['#f6f1e3', '#efe8d4', '#f8f4ea', '#ece4cc'][k % 4])
            hp.paint(L, sheet, c, hp.darker(c, 0.8), shade_amt=0.15, tex=0.02, brush=0.0, ink=INK, ink_w=2)
            y -= h * 0.8
            k += 1
        for (x, yy, a) in ((150, 120, -25), (480, 200, 18), (210, 300, -12)):
            sheet = hp.rot(hp.rrect(x - 70, yy - 46, x + 70, yy + 46, 2), math.radians(a), (x, yy))
            hp.paint(L, sheet, rgb('#f8f4ea'), hp.darker(rgb('#f8f4ea'), 0.8), shade_amt=0.12, tex=0.02, brush=0.0, ink=INK, ink_w=2)
    sprite('prof_desk', 640, 900, prof_desk)

    # A sheet of homework (maths scribbles) and a crumpled paper ball
    def sheet(L):
        p = rgb('#f6f1e3')
        hp.paint(L, hp.rrect(10, 10, 210, 270, 3), p, rgb('#d6ccb2'), rgb('#ffffff'), shade_amt=0.08, light_amt=0.05, tex=0.03, brush=0.15,
                 ink=INK, ink_w=3)
        for j in range(8):
            scribble(L, 30, 190 - 20 * (j % 3), 40 + j * 28, 8, seed=j)
    sprite('sheet', 220, 280, sheet)

    def paper_ball(L):
        rng = np.random.default_rng(6)
        pts = [(60 + 46 * math.cos(a) * rng.uniform(0.8, 1.15), 55 + 42 * math.sin(a) * rng.uniform(0.8, 1.15)) for a in np.linspace(0, 6.28, 11)[:-1]]
        ball = hp.catmull(pts, n=3)
        hp.paint(L, ball, rgb('#f4efe2'), rgb('#bdb4a0'), rgb('#ffffff'), shade_amt=0.25, light_amt=0.1, tex=0.03, brush=0.0, ink=INK, ink_w=3)
        for _ in range(6):
            a, b = rng.uniform(0, 6.28, 2)
            hp.stroke(L, [(60 + 30 * math.cos(a), 55 + 28 * math.sin(a)), (60 + 12 * math.cos(b), 55 + 12 * math.sin(b))], 2.5, rgb('#a89f8c'), opacity=0.8)
    sprite('paper_ball', 120, 110, paper_ball)

    # George's notebook, open, with the problems copied out
    def notebook(L):
        hp.paint(L, hp.rrect(8, 8, 312, 212, 6), rgb('#2c4a7a'), ink=INK, ink_w=3)
        for x0 in (20, 162):
            hp.paint(L, hp.rrect(x0, 18, x0 + 138, 200, 3), rgb('#f7f3e6'), rgb('#d6ccb2'), shade_amt=0.08, tex=0.02, brush=0.1, ink=INK, ink_w=2)
            for j in range(6):
                hp.stroke(L, [(x0 + 8, 46 + j * 26), (x0 + 130, 46 + j * 26)], 1.5, rgb('#9ab4d4'), opacity=0.8)
            for j in range(4):
                scribble(L, x0 + 12, x0 + 110 - 14 * (j % 2), 40 + j * 26, 7, seed=10 + j + x0)
        hp.stroke(L, [(160, 18), (160, 200)], 4, rgb('#1c3060'))
    sprite('notebook', 320, 220, notebook)

    def pencil(L):
        hp.paint(L, np.array([(8, 20), (26, 20), (26, 150), (8, 150)], float), rgb('#f2c230'), rgb('#b8860b'), rgb('#ffe680'), shade_amt=0.25,
                 light_amt=0.1, tex=0.02, brush=0.0, ink=INK, ink_w=2)
        hp.paint(L, np.array([(8, 150), (26, 150), (17, 178)], float), rgb('#e8c99a'), tex=0, form=0, brush=0.0, ink=INK, ink_w=2)
        hp.paint(L, np.array([(14, 168), (20, 168), (17, 180)], float), INK, tex=0, form=0, brush=0.0)
        hp.paint(L, hp.rrect(7, 4, 27, 24, 5), rgb('#f28aa6'), rgb('#b9506c'), shade_amt=0.2, brush=0.0, ink=INK, ink_w=2)
        hp.paint(L, np.array([(7, 20), (27, 20), (27, 30), (7, 30)], float), rgb('#c0c6cc'), tex=0, brush=0.0, ink=INK, ink_w=2)
    sprite('pencil', 34, 186, pencil)

    # The thesis binder and a graduation cap
    def binder(L):
        cloth = rgb('#23386a')
        hp.paint(L, hp.rrect(20, 14, 350, 450, 10), cloth, hp.darker(cloth, 0.6), hp.lighter(cloth, 0.3), shade_amt=0.15, light_amt=0.08, tex=0.05,
                 ink=INK, ink_w=4, brush=0.35)
        hp.paint(L, hp.rrect(20, 14, 64, 450, 8), hp.darker(cloth, 0.8), tex=0.03, ink=INK, ink_w=3)
        gold = rgb('#d9b04a')
        hp.paint(L, hp.rrect(100, 130, 320, 300, 6), rgb('#f3ead2'), rgb('#cfc29c'), shade_amt=0.1, tex=0.02, brush=0.0, ink=gold, ink_w=5)
        put_text(L, "Ph.D.", SERIF_B, 52, '#23386a', 210, 186)
        put_text(L, "THESIS", SERIF_B, 40, '#23386a', 210, 250)
        for y in (60, 400):
            hp.stroke(L, [(90, y), (330, y)], 4, gold, opacity=0.9)
    sprite('binder', 370, 470, binder)

    def mortarboard(L):
        board = np.array([(20, 70), (150, 20), (290, 60), (160, 112)], float)
        cap = np.array([(70, 82), (240, 76), (232, 150), (78, 156)], float)
        hp.paint(L, cap, rgb('#22202a'), light=rgb('#5a5866'), light_amt=0.15, tex=0.02, brush=0.0, ink=INK, ink_w=3)
        hp.paint(L, board, rgb('#2a2832'), light=rgb('#6a6876'), light_amt=0.15, tex=0.02, brush=0.0, ink=INK, ink_w=3)
        gold = rgb('#e8c35a')
        hp.paint(L, hp.ellipse(152, 64, 9, 6, 12), gold, ink=INK, ink_w=1.6)
        hp.stroke(L, hp.quad((152, 64), (230, 70), (262, 112)), 4, gold)
        hp.paint(L, np.array([(256, 108), (270, 108), (276, 160), (250, 160)], float), gold, tex=0.0, brush=0.0, ink=INK, ink_w=1.6)
    sprite('mortarboard', 300, 180, mortarboard)

    def unsolved(d, s):
        d.rectangle((8 * s, 8 * s, 632 * s, 212 * s), outline=255, width=9 * s)
        d.rectangle((24 * s, 24 * s, 616 * s, 196 * s), outline=255, width=4 * s)
        f = ImageFont.truetype(font(ANTON), 136 * s)
        d.text((320 * s, 112 * s), "UNSOLVED", font=f, fill=255, anchor="mm")
    if not only or 'unsolved' in only:
        save_rgba('unsolved.png', ink_stamp(640, 220, unsolved, '#c0282a', seed=7))
    print(f'props {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    which = sys.argv[1:] or ['lecture', 'room', 'classroom', 'props']
    for name in which:
        if name.startswith("props="):
            props(set(name[6:].split(",")))
        else:
            globals()[name]()
