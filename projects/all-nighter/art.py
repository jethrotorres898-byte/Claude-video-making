"""Paints the sets and props for "Studying can make you dumber" with lib/handpaint.py, in the painted-stickman
style (projects/plant-fact/STYLE.md): Jax's bedroom at 3 a.m., the chalkboard wall, the classroom, and the props.

Sets are 1296x2304 (1.2x the 1080x1920 video, so the camera can push in without blur) and are saved ungraded:
edit.py composites the characters and grades every finished frame, as handpaint.finish would. Backgrounds are 16-bit
RGB PNGs; the layers that sit in front of the characters and the props are 16-bit RGBA PNGs (straight alpha).

Usage: python art.py [bedroom] [board] [classroom] [props]      (no arguments: everything)
"""
import math
import os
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
    return os.path.join(ROOT, 'assets', 'fonts', name)


# ---------- helpers ----------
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
    """All of a canvas's layers merged (no blur, no finish) as premultiplied RGBA at output size, or at the
    canvas's own 2x resolution with full=True (props shown big stay sharp)."""
    col = np.zeros((cv.H, cv.W, 3), np.float32)
    a = np.zeros((cv.H, cv.W), np.float32)
    for L in cv.layers:
        if L.mode == "add":
            col += L.rgb * np.clip(a, 0, 1)[..., None]
            continue
        col = col * (1 - L.a[..., None]) + L.rgb
        a = a * (1 - L.a) + L.a
    out = np.dstack((col, a))
    if not full:
        out = cv2.resize(out, (cv.w, cv.h), interpolation=cv2.INTER_AREA)
    return out.astype(np.float32)


def gradient(L, x0, y0, x1, y1, stops, poly=None, horizontal=False):
    """Fills a rectangle (or the polygon inside it) with a smooth gradient: stops = [(t, colour), ...]."""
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
    """Text as a straight-alpha float RGBA image at canvas resolution (for hp.image)."""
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


def put_text(L, text, name, size, color, cx, cy, **kw):
    img = text_img(text, name, size, color, **kw)
    hp.image(L, img, cx - img.shape[1] / SS / 2, cy - img.shape[0] / SS / 2)


def glow(L, x, y, rx, ry, col, blur, opacity=1.0):
    hp.soft(L, hp.ellipse(x, y, rx, ry, 48), rgb(col) if isinstance(col, str) else col, blur, opacity)


def box(L, x0, y0, x1, y1, base, r=6, ink_w=3.0, **kw):
    base = rgb(base) if isinstance(base, str) else base
    hp.paint(L, hp.rrect(x0, y0, x1, y1, r), base, hp.darker(base, 0.7, 0.08), hp.lighter(base, 0.25), ink=INK, ink_w=ink_w, **kw)


# ---------- Jax's bedroom, 3 a.m. ----------
# Jax sits behind the desk with his head at about (560, 1010) and D = 380; the desk top runs across at y 1440-1535.
CLOCK = (1040, 900, 96)  # the bedroom wall clock: centre and radius; edit.py draws its hands


def bedroom():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=31, light=LIGHT)
    # Wall: deep indigo night, with painted strokes
    L = cv.layer(blur=0.8, brush=0.3)
    gradient(L, 0, 0, PW, PH, [(0, '#1a1d44'), (0.4, '#272b5c'), (0.62, '#2d2d58'), (1, '#1b1a35')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1460, 0), 0.38, 110, angle=1.52, seed=4, warm="#c9b8ff", cool="#0b0b22")
    # The window: night sky, moon, stars and rooftops with a few lit windows
    WX0, WY0, WX1, WY1 = 92, 372, 560, 1074
    Lw = cv.layer(blur=1.4, brush=0.2)
    gradient(Lw, WX0, WY0, WX1, WY1, [(0, '#0b1334'), (0.55, '#1b2a5c'), (1, '#34477f')])
    rng = np.random.default_rng(5)
    for _ in range(46):
        x, y = rng.uniform(WX0 + 10, WX1 - 10), rng.uniform(WY0 + 10, WY0 + 430)
        r = rng.uniform(1.2, 2.8)
        glow(Lw, x, y, r, r, '#fff4d6', 0.6, rng.uniform(0.5, 1.0))
    hp.paint(Lw, hp.ellipse(236, 528, 64, 64, 64), rgb('#f6ecca'), rgb('#cfc29c'), rgb('#ffffff'), shade_amt=0.14, light_amt=0.05, tex=0.02, brush=0.15)
    for (dx, dy, r) in ((-18, -12, 13), (16, 20, 9), (22, -22, 7)):
        hp.paint(Lw, hp.ellipse(236 + dx, 528 + dy, r, r * 0.85, 20), rgb('#ddd0aa'), tex=0.0, form=0.0, brush=0.0, opacity=0.8)
    roof = [(WX0, 905), (150, 905), (150, 860), (210, 860), (210, 930), (262, 930), (262, 880), (300, 845), (338, 880), (338, 960),
            (392, 960), (392, 900), (452, 900), (452, 870), (470, 870), (470, 900), (WX1, 900), (WX1, WY1), (WX0, WY1)]
    hp.paint(Lw, np.array(roof, float), rgb('#0d1232'), tex=0.02, brush=0.1, form=0.0)
    for (x, y) in ((168, 890), (182, 935), (226, 960), (312, 905), (352, 985), (408, 930), (430, 990), (500, 935), (520, 985)):
        hp.paint(Lw, hp.rrect(x, y, x + 13, y + 17, 2), rgb('#ffcf7a'), tex=0.0, form=0.0, brush=0.0)
    La = cv.layer(mode="add")
    glow(La, 236, 528, 150, 150, (0.2, 0.21, 0.27), 50)
    for (x, y) in ((174, 898), (232, 968), (358, 993), (414, 938), (506, 943)):
        glow(La, x, y, 22, 22, (0.35, 0.22, 0.06), 10)
    # Window frame and sill: painted wood in cool night light
    Lf = cv.layer(blur=0.5, brush=0.35)
    wood = rgb('#4b3f61')
    for (x0, y0, x1, y1) in ((WX0 - 26, WY0 - 26, WX1 + 26, WY0), (WX0 - 26, WY0, WX0, WY1), (WX1, WY0, WX1 + 26, WY1),
                             ((WX0 + WX1) / 2 - 9, WY0, (WX0 + WX1) / 2 + 9, WY1), (WX0, 700, WX1, 716)):
        box(Lf, x0, y0, x1, y1, wood, r=3, ink_w=2.6)
    box(Lf, WX0 - 46, WY1, WX1 + 46, WY1 + 34, '#5a4c72', r=5, ink_w=3)
    # A little cactus on the sill
    hp.paint(Lf, hp.rrect(470, WY1 - 52, 520, WY1, 8), rgb('#b5653f'), rgb('#7a3f26'), shade_amt=0.15, ink=INK, ink_w=2.5)
    hp.paint(Lf, hp.rrect(480, WY1 - 120, 510, WY1 - 46, 15), rgb('#4f8a4a'), rgb('#2e5a33'), rgb('#86c070'), shade_amt=0.2, ink=INK, ink_w=2.5)
    # Curtains, with folds and a warm edge from the lamp
    Lc = cv.layer(blur=0.6, brush=0.4)
    hp.paint(Lc, hp.rrect(8, 300, 700, 316, 7), rgb('#2b2438'), ink=INK, ink_w=2.5)
    cur = rgb('#4d3c7f')
    for x0, x1, hem in ((18, 150, 1188), (502, 650, 1196)):
        pts = [(x0, 306), (x1, 306)] + [(x1 - 6 + 8 * math.sin(k), y) for k, y in enumerate(np.linspace(380, hem, 6))] + \
              [(x1 - 4, hem + 10), ((x0 + x1) / 2, hem - 6), (x0 + 4, hem + 8)] + [(x0 + 6 * math.sin(k + 1), y) for k, y in enumerate(np.linspace(hem, 380, 6))]
        hp.paint(Lc, hp.catmull(pts, n=5), cur, hp.darker(cur, 0.6, 0.12), hp.lighter(cur, 0.3), shade_amt=0.18, light_amt=0.06, tex=0.05,
                 ink=INK, ink_w=3, brush_dir=math.pi / 2)
        for f in np.linspace(0.2, 0.8, 4):
            x = x0 + (x1 - x0) * f
            hp.stroke(Lc, hp.quad((x, 330), (x + 6, 760), (x - 4, hem - 10)), 7, hp.darker(cur, 0.62), taper=0.3, opacity=0.8)
    # Fairy lights strung along the top of the wall
    Lb = cv.layer(blur=0.4, brush=0.0)
    xs = np.linspace(-30, PW + 30, 60)
    ys = 214 + 70 * (1 - ((xs - PW / 2) / (PW / 2 + 30)) ** 2)
    hp.stroke(Lb, np.stack((xs, ys), 1), 3, rgb('#151226'))
    bulbs = [(x, 214 + 70 * (1 - ((x - PW / 2) / (PW / 2 + 30)) ** 2) + 12) for x in np.arange(40, PW, 74)]
    cols = ['#ffd27a', '#ffb3c1', '#b3e0ff', '#c6ffb3']
    for k, (x, y) in enumerate(bulbs):
        hp.paint(Lb, hp.ellipse(x, y, 8, 11, 16), rgb(cols[k % 4]), tex=0, form=0.2, brush=0.0, ink=rgb('#3a2f3f'), ink_w=1.6)
    for k, (x, y) in enumerate(bulbs):
        glow(La, x, y + 4, 34, 34, tuple(0.3 * v for v in rgb(cols[k % 4])), 16)
    # The poster: "SLEEP IS FOR THE WEAK"
    Lp = cv.layer(blur=0.4, brush=0.25)
    poster = hp.rot(hp.rrect(822, 252, 1188, 716, 6), math.radians(-2.2), (1005, 484))
    hp.paint(Lp, poster, rgb('#22305e'), rgb('#141c3e'), rgb('#3a4c86'), shade_amt=0.1, tex=0.04, ink=INK, ink_w=3)
    put_text(Lp, "SLEEP", 'Anton-Regular.ttf', 112, '#ffd34d', 1000, 352, rot=2.2)
    put_text(Lp, "IS FOR THE", 'Anton-Regular.ttf', 56, '#f3eee2', 1003, 472, rot=2.2)
    put_text(Lp, "WEAK", 'Anton-Regular.ttf', 118, '#ff5a4f', 1006, 592, rot=2.2)
    for (x, y) in ((832, 262), (1176, 248), (842, 706), (1182, 694)):
        hp.paint(Lp, hp.rot(hp.rrect(x - 26, y - 11, x + 26, y + 11, 2), math.radians(28 if x < 1000 else -28), (x, y)), rgb('#e9dcb8'),
                 tex=0, form=0, brush=0.0, opacity=0.75)
    # The wall clock (its hands are animated in edit.py)
    cx, cy, r = CLOCK
    hp.paint(Lp, hp.ellipse(cx, cy, r + 14, r + 14, 80), rgb('#8a3b30'), rgb('#4e1d18'), rgb('#c46b55'), shade_amt=0.15, light_amt=0.08,
             tex=0.03, ink=INK, ink_w=4)
    hp.paint(Lp, hp.ellipse(cx, cy, r, r, 80), rgb('#f2ead8'), rgb('#c9bda4'), shade_amt=0.1, tex=0.02, brush=0.1, ink=INK, ink_w=2.5)
    for k in range(12):
        a = k * math.pi / 6
        r0 = r * (0.78 if k % 3 else 0.7)
        hp.stroke(Lp, [(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + r * 0.9 * math.sin(a), cy - r * 0.9 * math.cos(a))],
                  5 if k % 3 == 0 else 3, INK)
    # The lamp's warm light on the wall
    glow(La, 1000, 1330, 560, 470, (0.4, 0.22, 0.06), 160)
    glow(La, 700, 1300, 420, 260, (0.18, 0.1, 0.03), 140)
    bg = hp.finish(cv, bg="#1b1a35", grade=False, as_float=True, bloom=0.12)
    save_rgb('bedroom_bg.png', bg)
    print(f'bedroom background {time.time() - t0:.0f}s', flush=True)

    # ---- in front of Jax: the desk, books, cans, notes and the lamp ----
    cf = hp.Canvas(PW, PH, seed=32, light=LIGHT)
    Ld = cf.layer(brush=0.4)
    top = np.array([(-20, 1446), (PW + 20, 1436), (PW + 20, 1534), (-20, 1542)], float)
    hp.paint(Ld, top, rgb('#8c5a3a'), rgb('#5a3826'), rgb('#cf9460'), shade_amt=0.08, light_amt=0.05, tex=0.05, form=0.3, ink=INK, ink_w=4,
             brush_dir=0.0)
    for k, y in enumerate((1462, 1483, 1506, 1522)):
        hp.stroke(Ld, [(-10, y + 3), (PW * 0.45, y + 1 + 2 * math.sin(k)), (PW + 10, y - 2)], 2.2, rgb('#6d4228'), opacity=0.55, taper=0.2)
    front = np.array([(-20, 1542), (PW + 20, 1534), (PW + 20, PH + 20), (-20, PH + 20)], float)
    hp.paint(Ld, front, rgb('#5b3a28'), rgb('#341f15'), rgb('#7d5236'), shade_amt=0.1, tex=0.05, form=0.25, ink=INK, ink_w=4, brush_dir=0.0)
    for (x0, x1) in ((60, 600), (700, 1240)):
        box(Ld, x0, 1600, x1, 1900, '#654130', r=10, ink_w=3.5, shade_amt=0.12, brush_dir=0.0)
        hp.paint(Ld, hp.rrect((x0 + x1) / 2 - 70, 1690, (x0 + x1) / 2 + 70, 1716, 12), rgb('#c9a46e'), rgb('#7a5a34'), rgb('#f3d9a3'),
                 shade_amt=0.2, light_amt=0.15, ink=INK, ink_w=2.5)
    # Notes scattered under his hands
    for (x0, y0, ang, w, h) in ((380, 1452, -4, 250, 70), (600, 1458, 3, 230, 64), (230, 1478, 6, 180, 52)):
        sheet = hp.rot(np.array([(x0, y0), (x0 + w, y0), (x0 + w + 16, y0 + h), (x0 + 12, y0 + h)], float), math.radians(ang), (x0 + w / 2, y0 + h / 2))
        hp.paint(Ld, sheet, rgb('#f3eee2'), rgb('#cfc5ad'), shade_amt=0.12, tex=0.02, brush=0.15, ink=INK, ink_w=2)
        for j in range(3):
            yy = y0 + 16 + j * 15
            hp.stroke(Ld, hp.rot(np.array([(x0 + 22, yy), (x0 + w * 0.8, yy + 2)], float), math.radians(ang), (x0 + w / 2, y0 + h / 2)),
                      2, rgb('#5d7bb0'), opacity=0.6)
    # The tall stack of books on the left
    y = 1490
    for k, (w, h, c) in enumerate(((290, 60, '#c0392b'), (270, 52, '#2e86ab'), (300, 66, '#f2c14e'), (260, 50, '#3f6b45'),
                                   (282, 58, '#8e44ad'), (250, 48, '#e67e22'), (268, 56, '#2c3e70'))):
        x0 = 40 + (12 if k % 2 else -4) + 6 * math.sin(k * 1.7)
        box(Ld, x0, y - h, x0 + w, y, c, r=7, ink_w=3, shade_amt=0.14, light_amt=0.08, brush_dir=0.0)
        hp.paint(Ld, hp.rrect(x0 + w - 26, y - h + 6, x0 + w - 8, y - 6, 3), rgb('#efe8d6'), tex=0.0, form=0.0, brush=0.0)
        hp.stroke(Ld, [(x0 + 26, y - h / 2), (x0 + w * 0.55, y - h / 2)], 4, hp.lighter(rgb(c), 0.45), opacity=0.8)
        y -= h
    # Energy-drink cans: two standing, one crushed on its side
    def can(x, yb, w=64, h=124, crushed=False):
        body = hp.rrect(x - w / 2, yb - h, x + w / 2, yb, 10)
        hp.paint(Ld, body, rgb('#17b3a3'), rgb('#0b5f62'), rgb('#9ff0de'), shade_amt=0.3, light_amt=0.14, tex=0.02, form=0.35, brush=0.1,
                 ink=INK, ink_w=3, light_dir=(1, -0.2))
        hp.paint(Ld, hp.rrect(x - w / 2 + 2, yb - h, x + w / 2 - 2, yb - h + 14, 5), rgb('#c9d1d6'), rgb('#7d8790'), shade_amt=0.25,
                 ink=INK, ink_w=2.5)
        bolt = np.array([(x + 4, yb - h + 30), (x - 14, yb - h + 70), (x, yb - h + 68), (x - 6, yb - 18), (x + 16, yb - h + 58), (x + 2, yb - h + 60)], float)
        hp.paint(Ld, bolt, rgb('#ffe24d'), tex=0, form=0, brush=0.0, ink=INK, ink_w=2)
    can(400, 1486)
    can(478, 1494, 60, 116)
    crushed = hp.rot(hp.catmull([(150, 1500), (240, 1488), (262, 1506), (250, 1532), (190, 1528), (156, 1532)], n=5), math.radians(-6), (205, 1510))
    hp.paint(Ld, crushed, rgb('#17b3a3'), rgb('#0b5f62'), rgb('#9ff0de'), shade_amt=0.3, light_amt=0.1, tex=0.02, brush=0.1, ink=INK, ink_w=3)
    # The desk lamp on the right: base, arm, shade and the glowing bulb
    hp.paint(Ld, hp.ellipse(1150, 1478, 92, 22, 40), rgb('#3a3f4e'), rgb('#1d2029'), rgb('#7a8296'), shade_amt=0.2, light_amt=0.1, ink=INK, ink_w=3)
    for (a, b) in (((1150, 1470), (1196, 1240)), ((1196, 1240), (1072, 1170))):
        hp.stroke(Ld, [a, b], 16, INK)
        hp.stroke(Ld, [a, b], 9, rgb('#4b5263'))
    hp.paint(Ld, hp.ellipse(1196, 1240, 15, 15, 20), rgb('#4b5263'), ink=INK, ink_w=3)
    shade = np.array([(1030, 1128), (1120, 1150), (1094, 1200), (982, 1248), (950, 1230)], float)
    hp.paint(Ld, hp.catmull(shade.tolist(), n=5), rgb('#e0a63e'), rgb('#9c6820'), rgb('#ffe08a'), shade_amt=0.25, light_amt=0.1, ink=INK, ink_w=3.5)
    hp.paint(Ld, hp.ellipse(985, 1240, 44, 15, 30, rot=math.radians(-24)), rgb('#fff6d2'), tex=0, form=0, brush=0.0, ink=INK, ink_w=2.5)
    Lg = cf.layer(mode="add")
    glow(Lg, 980, 1250, 70, 40, (0.6, 0.5, 0.25), 18)
    glow(Lg, 880, 1490, 330, 70, (0.35, 0.2, 0.05), 50)
    glow(Lg, 960, 1470, 520, 120, (0.16, 0.09, 0.02), 90)
    save_rgba('bedroom_fg.png', layers_rgba(cf))
    print(f'bedroom foreground {time.time() - t0:.0f}s', flush=True)


# ---------- the chalkboard wall ----------
# Students stand in front of the board with their feet on the floor at about y 2110 (D = 300); the chalk overlays and
# the pull-down projector screen are drawn in edit.py inside BOARD.
BOARD = (128, 452, 1168, 1268)   # the writing surface
SCREEN_CASE = (176, 400, 1120, 436)


def board():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=41, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.32)
    gradient(L, 0, 0, PW, 1660, [(0, '#d9c493'), (0.5, '#e9d6a6'), (1, '#dcc597')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1660, 0), 0.4, 100, angle=1.5, seed=6)
    # Wainscot, chair rail and the wooden floor
    hp.paint(L, np.array([(0, 1660), (PW, 1660), (PW, 2080), (0, 2080)], float), rgb('#9a6a44'), rgb('#6a4329'), rgb('#c08a5c'),
             shade_amt=0.06, tex=0.05, form=0.15, brush_dir=math.pi / 2)
    for x in np.arange(0, PW, 216):
        box(L, x + 24, 1720, x + 192, 2030, '#94643f', r=6, ink_w=2.5, shade_amt=0.12, brush_dir=math.pi / 2)
    box(L, -10, 1632, PW + 10, 1672, '#7b4d2e', r=4, ink_w=3)
    floor = np.array([(0, 2080), (PW, 2080), (PW, PH), (0, PH)], float)
    hp.paint(L, floor, rgb('#a7703f'), rgb('#71452a'), rgb('#d39b62'), shade_amt=0.05, tex=0.05, form=0.2, brush_dir=0.0)
    for k, y in enumerate((2120, 2180, 2260)):
        hp.stroke(L, [(0, y), (PW, y + 4)], 3, rgb('#5d3a24'), opacity=0.7)
        for x in np.arange(80 + 140 * (k % 2), PW, 280):
            hp.stroke(L, [(x, y), (x - 6, y + 60 + 20 * k)], 2.5, rgb('#5d3a24'), opacity=0.6)
    hp.stroke(L, [(0, 2080), (PW, 2080)], 4, INK)
    # The chalkboard: wooden frame, green slate with old smudges, the tray with chalk and an eraser
    Lb = cv.layer(blur=0.3, brush=0.3)
    x0, y0, x1, y1 = BOARD
    box(Lb, x0 - 34, y0 - 34, x1 + 34, y1 + 34, '#8b5a34', r=8, ink_w=4, shade_amt=0.1, light_amt=0.08, brush_dir=0.0)
    hp.paint(Lb, hp.rrect(x0, y0, x1, y1, 4), rgb('#2e4a3c'), rgb('#22382d'), rgb('#3f6150'), shade_amt=0.06, light_amt=0.05, tex=0.06,
             form=0.18, brush_dir=0.2, brush_size=120, ink=INK, ink_w=3)
    rng = np.random.default_rng(9)
    for _ in range(14):
        cxs, cys = rng.uniform(x0 + 80, x1 - 80), rng.uniform(y0 + 60, y1 - 60)
        hp.soft(Lb, hp.rot(hp.ellipse(cxs, cys, rng.uniform(60, 180), rng.uniform(14, 40), 30), rng.uniform(-0.4, 0.4), (cxs, cys)),
                rgb('#cfe0d6'), 18, rng.uniform(0.04, 0.09))
    box(Lb, x0 - 50, y1 + 30, x1 + 50, y1 + 62, '#7b4d2e', r=5, ink_w=3)
    for (cx, c) in ((300, '#f4f1e8'), (360, '#ffe58a'), (408, '#f6b3c4'), (930, '#f4f1e8')):
        hp.paint(Lb, hp.rrect(cx - 26, y1 + 18, cx + 26, y1 + 32, 6), rgb(c), tex=0.0, form=0.1, brush=0.0, ink=INK, ink_w=2)
    box(Lb, 1000, y1 + 4, 1110, y1 + 32, '#3b5f8c', r=5, ink_w=2.5)
    hp.paint(Lb, hp.rrect(1000, y1 + 24, 1110, y1 + 33, 3), rgb('#e9e4d8'), tex=0, form=0, brush=0.0, ink=INK, ink_w=2)
    # The pull-down projector screen's case across the top of the board
    sx0, sy0, sx1, sy1 = SCREEN_CASE
    box(Lb, sx0, sy0, sx1, sy1, '#d9dde3', r=12, ink_w=3.5, shade_amt=0.25, light_amt=0.1)
    hp.stroke(Lb, [((sx0 + sx1) / 2, sy1), ((sx0 + sx1) / 2, sy1 + 46)], 3, rgb('#55505a'))
    hp.paint(Lb, hp.ellipse((sx0 + sx1) / 2, sy1 + 52, 9, 9, 16), rgb('#55505a'), ink=INK, ink_w=2)
    # Clock above the board
    cx, cy, r = 648, 228, 82
    hp.paint(Lb, hp.ellipse(cx, cy, r + 12, r + 12, 70), rgb('#33363f'), rgb('#1a1b20'), rgb('#6d7180'), shade_amt=0.15, ink=INK, ink_w=4)
    hp.paint(Lb, hp.ellipse(cx, cy, r, r, 70), rgb('#f4efe2'), rgb('#cfc6b0'), shade_amt=0.1, tex=0.02, brush=0.1, ink=INK, ink_w=2.5)
    for k in range(12):
        a = k * math.pi / 6
        hp.stroke(Lb, [(cx + r * 0.74 * math.sin(a), cy - r * 0.74 * math.cos(a)), (cx + r * 0.9 * math.sin(a), cy - r * 0.9 * math.cos(a))],
                  4 if k % 3 == 0 else 2.5, INK)
    hp.stroke(Lb, [(cx, cy), (cx, cy - r * 0.62)], 6, INK)
    hp.stroke(Lb, [(cx, cy), (cx + r * 0.45, cy + r * 0.05)], 7, INK)
    # Sunlight from windows off to the right: two slanted window patches on the wall and the board
    La = cv.layer(mode="add")
    for k in range(2):
        xa = 760 + 230 * k
        patch = np.array([(xa, 520), (xa + 190, 470), (xa + 150, 1180), (xa - 40, 1230)], float)
        hp.soft(La, patch, (0.22, 0.17, 0.07), 26, 1.0)
        hp.soft(La, np.array([(xa + 70, 500), (xa + 92, 494), (xa + 52, 1206), (xa + 30, 1212)], float), (-0.08, -0.06, -0.03), 6, 1.0)
    hp.soft(La, hp.ellipse(1150, 300, 480, 380, 40), (0.12, 0.09, 0.03), 160, 1.0)
    bg = hp.finish(cv, bg="#d9c493", grade=False, as_float=True, bloom=0.1)
    save_rgb('board_bg.png', bg)
    print(f'board {time.time() - t0:.0f}s', flush=True)


# ---------- the classroom, facing the students ----------
# Jax at the left desk (head about (390, 1040), D = 360) and his friend at the right desk (head about (918, 1040)).
DESK_Y = 1470   # the top edge of the front desks


def classroom():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=51, light=LIGHT)
    L = cv.layer(blur=1.6, brush=0.32)
    gradient(L, 0, 0, PW, PH, [(0, '#97bdb2'), (0.45, '#a9cbbf'), (0.62, '#9cc0b4'), (1, '#7ea395')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1500, 0), 0.38, 100, angle=1.5, seed=8)
    hp.paint(L, np.array([(0, 1300), (PW, 1300), (PW, 1640), (0, 1640)], float), rgb('#6f9a8d'), rgb('#4e7569'), rgb('#8fb8ab'),
             shade_amt=0.05, tex=0.04, form=0.12, brush_dir=math.pi / 2)
    hp.stroke(L, [(0, 1300), (PW, 1300)], 4, INK)
    floor = np.array([(0, 1640), (PW, 1640), (PW, PH), (0, PH)], float)
    gradient(L, 0, 1640, PW, PH, [(0, '#b9b2a2'), (1, '#8d8677')])
    for y in (1700, 1790, 1910, 2080, 2290):
        hp.stroke(L, [(0, y), (PW, y)], 2.5, rgb('#6f6a5e'), opacity=0.6)
    for x in np.linspace(-600, PW + 600, 15):
        hp.stroke(L, [(PW / 2 + (x - PW / 2) * 0.35, 1640), (x, PH)], 2.5, rgb('#6f6a5e'), opacity=0.5)
    hp.stroke(L, [(0, 1640), (PW, 1640)], 3, INK)
    # Windows on the right with a bright sky and trees
    Lw = cv.layer(blur=3.0, brush=0.2)
    WX0, WY0, WX1, WY1 = 820, 300, 1262, 1090
    gradient(Lw, WX0, WY0, WX1, WY1, [(0, '#7ec4ec'), (0.6, '#bfe3f4'), (1, '#e8f5ee')])
    for (x, y, r) in ((870, 980, 120), (990, 940, 150), (1150, 970, 130), (1240, 1000, 110)):
        hp.paint(Lw, hp.ellipse(x, y, r, r * 0.8, 40), rgb('#6bab4f'), rgb('#3f7a33'), rgb('#a8d97a'), shade_amt=0.2, light_amt=0.1, tex=0.05)
    Lf = cv.layer(blur=1.4, brush=0.25)
    for (x0, y0, x1, y1) in ((WX0 - 22, WY0 - 22, WX1 + 22, WY0), (WX0 - 22, WY0, WX0, WY1), (WX1, WY0, WX1 + 22, WY1),
                             ((WX0 + WX1) / 2 - 9, WY0, (WX0 + WX1) / 2 + 9, WY1), (WX0, 690, WX1, 706), (WX0 - 34, WY1, WX1 + 34, WY1 + 26)):
        box(Lf, x0, y0, x1, y1, '#f0ece2', r=3, ink_w=2.5)
    # Corkboard with pinned papers on the left, and a poster
    box(Lf, 70, 380, 570, 830, '#8b5a34', r=6, ink_w=3.5)
    hp.paint(Lf, hp.rrect(92, 402, 548, 808, 3), rgb('#c48a50'), rgb('#8e5c32'), rgb('#e3ad72'), shade_amt=0.06, tex=0.06, brush=0.4, ink=INK, ink_w=2)
    papers = ((120, 430, 280, 620, -4, '#f6f2e6'), (300, 440, 520, 600, 3, '#fff3b0'), (150, 640, 330, 790, 2, '#d8ecff'),
              (350, 620, 520, 785, -3, '#f6f2e6'))
    for (x0, y0, x1, y1, ang, c) in papers:
        sheet = hp.rot(hp.rrect(x0, y0, x1, y1, 2), math.radians(ang), ((x0 + x1) / 2, (y0 + y1) / 2))
        hp.paint(Lf, sheet, rgb(c), hp.darker(rgb(c), 0.85), shade_amt=0.1, tex=0.02, brush=0.1, ink=INK, ink_w=2)
        for j in range(4):
            yy = y0 + 40 + j * 28
            hp.stroke(Lf, hp.rot(np.array([(x0 + 20, yy), (x1 - 24, yy)], float), math.radians(ang), ((x0 + x1) / 2, (y0 + y1) / 2)), 3,
                      rgb('#7d8fb0'), opacity=0.6)
        hp.paint(Lf, hp.ellipse((x0 + x1) / 2, y0 + 10, 9, 9, 16), rgb('#e04b4b'), ink=INK, ink_w=1.5)
    put_text(Lf, "TEST\nFRIDAY!", 'PermanentMarker.ttf', 38, '#c0392b', 410, 520, rot=-3)
    poster = hp.rot(hp.rrect(598, 360, 790, 640, 4), math.radians(2), (694, 500))
    hp.paint(Lf, poster, rgb('#f2c14e'), rgb('#c48f25'), shade_amt=0.1, tex=0.04, ink=INK, ink_w=3)
    put_text(Lf, "KNOWLEDGE\nIS\nPOWER", 'Anton-Regular.ttf', 40, '#2c3e70', 694, 500, rot=-2, spacing=6)
    # A classmate in the back row, soft in the depth of field
    Ls = cv.layer(blur=2.2, brush=0.3)
    P = {"D": 190, "H": (652, 980), "T": (652, 1068), "turn": 0.2, "face": "neutral"}
    pm.hood(Ls, P["T"], 190, "#6a4c93", 0.2)
    pm.hoodie(Ls, P["T"], 190, "#6a4c93", 0.2)
    pm.head(Ls, P["H"], 190, 0.2, "neutral", "hair", "#c99a4a")
    box(Ls, 470, 1190, 840, 1240, '#b88552', r=5, ink_w=3)
    hp.paint(Ls, np.array([(490, 1240), (820, 1240), (812, 1420), (498, 1420)], float), rgb('#9aa3ad'), rgb('#6b737d'), shade_amt=0.1, ink=INK, ink_w=3)
    # Sunbeams from the windows
    La = cv.layer(mode="add")
    for k in range(3):
        xa = 780 - 210 * k
        beam = np.array([(WX0 + 60 - 120 * k, WY0 + 40), (WX0 + 180 - 120 * k, WY0 + 40), (xa - 120, 1640), (xa - 380, 1640)], float)
        hp.soft(La, beam, (0.07, 0.06, 0.03), 40, 1.0)
    hp.soft(La, np.array([(300, 1700), (900, 1700), (760, 2000), (60, 2000)], float), (0.12, 0.1, 0.05), 50, 1.0)
    bg = hp.finish(cv, bg="#a9cbbf", grade=False, as_float=True, bloom=0.12)
    save_rgb('classroom_bg.png', bg)
    print(f'classroom background {time.time() - t0:.0f}s', flush=True)

    # ---- in front of the two students: their desks and test papers ----
    cf = hp.Canvas(PW, PH, seed=52, light=LIGHT)
    Ld = cf.layer(brush=0.4)
    for (x0, x1) in ((96, 664), (632, 1200)):
        # Metal legs, the modesty panel, then the wooden top seen a little from above
        for lx in (x0 + 40, x1 - 40):
            hp.paint(Ld, hp.rrect(lx - 12, 1980, lx + 12, PH + 20, 6), rgb('#8d969f'), rgb('#59616a'), rgb('#c9d0d6'), shade_amt=0.2,
                     light_amt=0.1, ink=INK, ink_w=3)
        hp.paint(Ld, np.array([(x0 + 22, DESK_Y + 60), (x1 - 22, DESK_Y + 60), (x1 - 34, 1990), (x0 + 34, 1990)], float),
                 rgb('#a9b1ba'), rgb('#6f7882'), rgb('#d5dbe0'), shade_amt=0.1, light_amt=0.05, tex=0.04, form=0.2, ink=INK, ink_w=3.5, brush_dir=0.0)
        top = np.array([(x0 + 10, DESK_Y), (x1 - 10, DESK_Y), (x1 + 6, DESK_Y + 64), (x0 - 6, DESK_Y + 64)], float)
        hp.paint(Ld, top, rgb('#c48f5a'), rgb('#8a5c33'), rgb('#e9b67c'), shade_amt=0.08, light_amt=0.06, tex=0.05, form=0.25, ink=INK, ink_w=3.5,
                 brush_dir=0.0)
        hp.paint(Ld, np.array([(x0 - 6, DESK_Y + 64), (x1 + 6, DESK_Y + 64), (x1 + 6, DESK_Y + 84), (x0 - 6, DESK_Y + 84)], float),
                 rgb('#9a6b3f'), rgb('#6a4527'), shade_amt=0.15, ink=INK, ink_w=3)
        # The test paper lying on the desk, foreshortened
        mx = (x0 + x1) / 2 + 30
        sheet = np.array([(mx - 110, DESK_Y + 10), (mx + 100, DESK_Y + 8), (mx + 122, DESK_Y + 56), (mx - 124, DESK_Y + 58)], float)
        hp.paint(Ld, sheet, rgb('#f6f2e8'), rgb('#d2c9b4'), shade_amt=0.1, tex=0.02, brush=0.1, ink=INK, ink_w=2)
        for j in range(3):
            yy = DESK_Y + 22 + j * 12
            hp.stroke(Ld, [(mx - 80 - 4 * j, yy), (mx + 70 + 4 * j, yy)], 2, rgb('#7d8fb0'), opacity=0.55)
    save_rgba('classroom_fg.png', layers_rgba(cf))
    print(f'classroom foreground {time.time() - t0:.0f}s', flush=True)


# ---------- props ----------
# Props are saved at twice their design size (the painter's own resolution); edit.py places them at half scale.
def props():
    t0 = time.time()

    def sprite(name, w, h, draw, light=LIGHT, brush=0.3):
        cv = hp.Canvas(w, h, seed=sum(map(ord, name)) % 1000, light=light)
        L = cv.layer(brush=brush)
        draw(L)
        save_rgba(name + '.png', layers_rgba(cv, full=True))

    # Energy-drink can for Jax's hand (D = 380)
    def can(L):
        hp.paint(L, hp.rrect(8, 10, 72, 132, 10), rgb('#17b3a3'), rgb('#0b5f62'), rgb('#9ff0de'), shade_amt=0.3, light_amt=0.14, tex=0.02,
                 form=0.35, brush=0.1, ink=INK, ink_w=3, light_dir=(1, -0.2))
        hp.paint(L, hp.rrect(10, 10, 70, 24, 5), rgb('#c9d1d6'), rgb('#7d8790'), shade_amt=0.25, ink=INK, ink_w=2.5)
        bolt = np.array([(44, 40), (26, 80), (40, 78), (34, 116), (56, 68), (42, 70)], float)
        hp.paint(L, bolt, rgb('#ffe24d'), tex=0, form=0, brush=0.0, ink=INK, ink_w=2)
    sprite('can', 80, 142, can)

    def pencil(L):
        hp.paint(L, np.array([(8, 20), (26, 20), (26, 150), (8, 150)], float), rgb('#f2c230'), rgb('#b8860b'), rgb('#ffe680'), shade_amt=0.25,
                 light_amt=0.1, tex=0.02, brush=0.0, ink=INK, ink_w=2)
        hp.paint(L, np.array([(8, 150), (26, 150), (17, 178)], float), rgb('#e8c99a'), tex=0, form=0, brush=0.0, ink=INK, ink_w=2)
        hp.paint(L, np.array([(14, 168), (20, 168), (17, 180)], float), INK, tex=0, form=0, brush=0.0)
        hp.paint(L, hp.rrect(7, 4, 27, 24, 5), rgb('#f28aa6'), rgb('#b9506c'), shade_amt=0.2, brush=0.0, ink=INK, ink_w=2)
        hp.paint(L, np.array([(7, 20), (27, 20), (27, 30), (7, 30)], float), rgb('#c0c6cc'), tex=0, brush=0.0, ink=INK, ink_w=2)
    sprite('pencil', 34, 186, pencil)

    # The friend's test, held up: a big red A+ (D = 360)
    def aplus(L):
        hp.paint(L, hp.rrect(10, 10, 270, 350, 4), rgb('#f7f3ea'), rgb('#d6ccb6'), rgb('#ffffff'), shade_amt=0.08, light_amt=0.05, tex=0.02,
                 brush=0.12, ink=INK, ink_w=3)
        put_text(L, "FINAL EXAM", 'Anton-Regular.ttf', 30, '#2b2f3a', 140, 44)
        for j in range(5):
            y = 120 + j * 40
            hp.stroke(L, [(36, y), (150 + 30 * (j % 2), y)], 3, rgb('#5d7bb0'), opacity=0.8)
            hp.stroke(L, [(196, y - 4), (206, y + 6), (226, y - 14)], 4, rgb('#d23b2f'))
        put_text(L, "A+", 'PermanentMarker.ttf', 92, '#d23b2f', 170, 272, rot=-8)
        hp.stroke(L, hp.ellipse(172, 272, 84, 58, 48, rot=-0.15), 5, rgb('#d23b2f'), closed=True, opacity=0.9)
    sprite('aplus', 280, 360, aplus)

    # Sticky notes for Jax's forehead
    for k, c in enumerate(('#ffe66d', '#ff9fb2', '#9be7a0')):
        def note(L, c=c, k=k):
            sq = np.array([(6, 6), (94, 8), (92, 86), (78, 96), (8, 94)], float)
            hp.paint(L, sq, rgb(c), hp.darker(rgb(c), 0.8), shade_amt=0.12, tex=0.02, brush=0.15, ink=INK, ink_w=2.5)
            hp.paint(L, np.array([(78, 96), (92, 86), (80, 84)], float), hp.darker(rgb(c), 0.75), tex=0, form=0, brush=0.0, ink=INK, ink_w=2)
            for j in range(3):
                y = 28 + j * 20
                hp.stroke(L, [(20, y), (36 + 10 * ((j + k) % 3), y + 3), (70 - 6 * j, y - 2)], 3, rgb('#3a3f5c'), opacity=0.8)
        sprite(f'sticky{k}', 100, 102, note)

    # The scientist's clipboard (D = 300)
    def clipboard(L):
        hp.paint(L, hp.rrect(10, 16, 190, 258, 10), rgb('#a8784a'), rgb('#6e4a2a'), rgb('#d9a46e'), shade_amt=0.12, light_amt=0.06, tex=0.05,
                 ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(26, 40, 174, 244, 3), rgb('#f7f3ea'), rgb('#d6ccb6'), shade_amt=0.08, tex=0.02, brush=0.1, ink=INK, ink_w=2)
        for j in range(5):
            hp.stroke(L, [(42, 72 + j * 30), (150 - 12 * (j % 3), 72 + j * 30)], 3, rgb('#5d7bb0'), opacity=0.7)
        hp.paint(L, hp.rrect(70, 6, 130, 40, 8), rgb('#c9d1d6'), rgb('#7d8790'), rgb('#ffffff'), shade_amt=0.25, light_amt=0.15, ink=INK, ink_w=2.5)
    sprite('clipboard', 200, 268, clipboard)

    # A big clock face for the close-up (hands drawn in edit.py)
    def bigclock(L):
        cx = cy = 400
        hp.paint(L, hp.ellipse(cx, cy, 390, 390, 160), rgb('#8a3b30'), rgb('#4e1d18'), rgb('#c46b55'), shade_amt=0.15, light_amt=0.08, tex=0.03,
                 ink=INK, ink_w=8)
        hp.paint(L, hp.ellipse(cx, cy, 344, 344, 160), rgb('#f2ead8'), rgb('#c9bda4'), shade_amt=0.1, tex=0.02, brush=0.12, ink=INK, ink_w=5)
        for k in range(60):
            a = k * math.pi / 30
            r0 = 300 if k % 5 else 270
            hp.stroke(L, [(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + 326 * math.sin(a), cy - 326 * math.cos(a))],
                      12 if k % 15 == 0 else (7 if k % 5 == 0 else 3), INK)
        for k, txt in ((0, "12"), (3, "3"), (6, "6"), (9, "9")):
            a = k * math.pi / 6
            put_text(L, txt, 'Anton-Regular.ttf', 74, '#241a19', cx + 214 * math.sin(a), cy - 214 * math.cos(a))
    sprite('bigclock', 800, 800, bigclock)

    # Jax's laptop, front view; edit.py draws what is on its screen inside LAPTOP_SCREEN
    def laptop(L):
        hp.paint(L, hp.rrect(60, 20, 840, 520, 26), rgb('#3a3f4b'), rgb('#1f222a'), rgb('#6b7282'), shade_amt=0.12, light_amt=0.08, tex=0.03,
                 ink=INK, ink_w=6)
        hp.paint(L, hp.rrect(96, 56, 804, 484, 8), rgb('#0e1320'), tex=0.0, form=0.0, brush=0.0, ink=INK, ink_w=3)
        hp.paint(L, hp.ellipse(450, 38, 7, 7, 16), rgb('#11141b'), tex=0, form=0, brush=0.0)
        deck = np.array([(20, 530), (880, 530), (850, 620), (50, 620)], float)
        hp.paint(L, deck, rgb('#9aa1ad'), rgb('#5f6672'), rgb('#d3d8df'), shade_amt=0.12, light_amt=0.06, tex=0.03, form=0.2, ink=INK, ink_w=5,
                 brush_dir=0.0)
        for row in range(3):
            y = 546 + row * 22
            for k in range(14):
                x = 110 + k * 49 + row * 6
                hp.paint(L, hp.rrect(x, y, x + 40, y + 15, 4), rgb('#3a3f4b'), tex=0, form=0, brush=0.0)
        hp.paint(L, hp.rrect(370, 604, 530, 616, 4), rgb('#7d8490'), tex=0, form=0, brush=0.0)
    sprite('laptop', 900, 640, laptop)

    # Two brain scans: a cool grey-blue brain seen from the side, with the hippocampus tucked inside
    def brain(L, on):
        rng = np.random.default_rng(3)
        outline = hp.catmull([(60, 250), (70, 160), (130, 90), (230, 52), (340, 56), (440, 92), (510, 170), (522, 250), (500, 300),
                              (430, 320), (360, 318), (300, 338), (230, 352), (150, 334), (90, 300)], n=10)
        cereb = hp.catmull([(380, 316), (470, 300), (520, 330), (500, 380), (420, 392), (370, 360)], n=8)
        stem = np.array([(330, 330), (372, 330), (360, 430), (330, 436)], float)
        base = rgb('#9fb4cf')
        hp.paint(L, stem, hp.darker(base, 0.85), hp.darker(base, 0.6), shade_amt=0.15, ink=INK, ink_w=4)
        hp.paint(L, cereb, hp.darker(base, 0.9), hp.darker(base, 0.65), shade_amt=0.15, tex=0.03, ink=INK, ink_w=4)
        for j in range(4):
            hp.stroke(L, hp.quad((385, 330 + j * 16), (445, 318 + j * 18), (505, 340 + j * 12), 12), 3, hp.darker(base, 0.55), opacity=0.8)
        hp.paint(L, outline, base, hp.darker(base, 0.7, 0.1), rgb('#e1ecf8'), shade_amt=0.12, light_amt=0.08, tex=0.04, brush=0.35, ink=INK, ink_w=5)
        # Folds: meandering curves, plus the big lateral fold
        hp.stroke(L, hp.catmull([(150, 250), (220, 225), (300, 236), (370, 210), (430, 225)], closed=False, n=8), 6, hp.darker(base, 0.5))
        for _ in range(16):
            x, y = rng.uniform(110, 470), rng.uniform(100, 300)
            pts = [(x, y)]
            ang = rng.uniform(0, 2 * math.pi)
            for _ in range(5):
                ang += rng.normal(0, 0.9)
                x, y = x + 22 * math.cos(ang), y + 22 * math.sin(ang)
                pts.append((x, y))
            hp.stroke(L, hp.catmull(pts, closed=False, n=6), 3.5, hp.darker(base, 0.55), taper=0.3, opacity=0.85)
        # The hippocampus: a curled, seahorse-like shape deep in the temporal lobe
        hip = hp.catmull([(196, 288), (232, 270), (276, 274), (300, 290), (288, 304), (256, 296), (226, 300), (208, 312)], n=8)
        hp.paint(L, hip, rgb('#ffb340') if on else rgb('#6c7f99'), rgb('#e0702a') if on else rgb('#4b5a70'), shade_amt=0.2, tex=0.0, brush=0.0,
                 ink=INK, ink_w=3)
    sprite('brain_on', 580, 460, lambda L: brain(L, True))
    sprite('brain_off', 580, 460, lambda L: brain(L, False))

    # Eight little pictures for the projector slideshow: landscapes, objects and (non-famous) people
    def slide(L, k):
        hp.paint(L, hp.rrect(0, 0, 300, 210, 0), rgb(['#bfe0f5', '#f3e7cf', '#e8f1e0', '#f6e1d7', '#dfe8f5', '#cfe6f7', '#f4edd7', '#e3f2e9'][k]),
                 tex=0.02, form=0.15, brush=0.2)
        if k == 0:   # mountains
            for (x, h, c) in ((80, 150, '#6d7fa3'), (190, 120, '#5a6c90'), (250, 90, '#7d8fb3')):
                hp.paint(L, np.array([(x - 110, 210), (x, 210 - h), (x + 110, 210)], float), rgb(c), hp.darker(rgb(c), 0.7), shade_amt=0.2, ink=INK, ink_w=2)
                hp.paint(L, np.array([(x - 22, 210 - h + 40), (x, 210 - h), (x + 22, 210 - h + 40)], float), rgb('#ffffff'), tex=0, brush=0.0)
        elif k == 1:  # an apple
            hp.paint(L, hp.ellipse(150, 120, 62, 58, 40), rgb('#d9412f'), rgb('#8e1f17'), rgb('#ff8a6a'), shade_amt=0.2, light_amt=0.15, ink=INK, ink_w=3)
            hp.stroke(L, [(150, 66), (156, 44)], 5, rgb('#5a3a22'))
            hp.paint(L, hp.ellipse(176, 52, 20, 9, 16, rot=-0.4), rgb('#5aa44a'), ink=INK, ink_w=2)
        elif k == 2:  # a tree
            hp.paint(L, hp.rrect(140, 120, 160, 200, 4), rgb('#7a5232'), ink=INK, ink_w=2)
            hp.paint(L, hp.ellipse(150, 96, 70, 62, 40), rgb('#5aa44a'), rgb('#2f6b2c'), rgb('#9fd77a'), shade_amt=0.2, light_amt=0.1, ink=INK, ink_w=3)
        elif k == 3:  # a stranger
            hp.paint(L, hp.rrect(100, 140, 200, 230, 30), rgb('#4f7cc4'), ink=INK, ink_w=3)
            pm.head(L, (150, 92), 110, 0.0, "neutral", "hair", "#3a2a22")
        elif k == 4:  # a bicycle
            for x in (90, 210):
                hp.stroke(L, hp.ellipse(x, 140, 42, 42, 40), 6, INK, closed=True)
            hp.stroke(L, [(90, 140), (140, 90), (210, 140), (160, 140), (140, 90), (196, 86)], 6, rgb('#d9412f'))
        elif k == 5:  # a house
            hp.paint(L, hp.rrect(80, 100, 220, 200, 2), rgb('#f2c14e'), rgb('#b88a2a'), shade_amt=0.15, ink=INK, ink_w=3)
            hp.paint(L, np.array([(66, 104), (150, 40), (234, 104)], float), rgb('#c0392b'), rgb('#7d241b'), shade_amt=0.2, ink=INK, ink_w=3)
            hp.paint(L, hp.rrect(132, 140, 168, 200, 2), rgb('#7a5232'), ink=INK, ink_w=2)
        elif k == 6:  # a cat
            hp.paint(L, hp.ellipse(150, 124, 60, 52, 40), rgb('#e39a4f'), rgb('#a8642a'), shade_amt=0.2, ink=INK, ink_w=3)
            for s in (-1, 1):
                hp.paint(L, np.array([(150 + s * 50, 100), (150 + s * 44, 52), (150 + s * 16, 80)], float), rgb('#e39a4f'), ink=INK, ink_w=3)
                hp.paint(L, hp.ellipse(150 + s * 22, 118, 7, 9, 12), INK, tex=0, brush=0.0)
        else:  # a car
            hp.paint(L, hp.catmull([(50, 160), (70, 120), (120, 110), (150, 80), (220, 84), (250, 120), (262, 160)], n=6), rgb('#2e86ab'),
                     rgb('#1c5470'), shade_amt=0.15, ink=INK, ink_w=3)
            for x in (95, 215):
                hp.paint(L, hp.ellipse(x, 165, 24, 24, 24), rgb('#2b2b30'), ink=INK, ink_w=2)
    for k in range(8):
        sprite(f'slide{k}', 300, 210, lambda L, k=k: slide(L, k), brush=0.2)
    print(f'props {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    which = sys.argv[1:] or ['bedroom', 'board', 'classroom', 'props']
    for name in which:
        globals()[name]()
