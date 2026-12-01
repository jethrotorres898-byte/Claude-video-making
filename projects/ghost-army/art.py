"""Paints the sets and props for "America fooled the Germans with tanks full of air" (the Ghost Army, Zaxfacts) with
lib/handpaint.py, in the painted-stickman style (projects/plant-fact/STYLE.md): the Normandy countryside by day (with
a hedge to hide behind) and by night, the unit's camp, a map on the war-room table, the countryside seen from a spotter
plane, a radio tent above a German bunker, a veteran's living room in the 1990s and the Capitol in Washington; and the
props: a Sherman-style tank (full, sagging and flat, and seen from above), a truck, a little spotter plane, a
loudspeaker half-track, an air compressor, a field radio, a platform scale, a bicycle, binoculars, an easel, a
palette, a gold medal, a wall calendar, a picture frame and the unit's folder. The American vehicles carry the US white star; the German
side gets no symbols at all. The TOP SECRET stamp comes from projects/mincemeat; the unit's folder is painted here.

Sets are 1296x2304 and saved ungraded (edit.py composites the characters and grades every frame). Backgrounds are
16-bit RGB PNGs; layers in front of the characters and the props are 16-bit RGBA PNGs (straight alpha). Props are
saved at twice their design size.

Usage: python art.py [field] [night] [camp] [warmap] [aerial] [radio] [home] [capitol] [shared] [props] [props=name,name]
       (none: all)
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


ANTON, OSWALD, SERIF, TYPE = 'Anton-Regular.ttf', 'Oswald-Bold.ttf', 'georgiab.ttf', 'courbd.ttf'
OD = '#6a6a3c'          # olive drab
STAR_WHITE = '#f2efe4'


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
    bx = d0.multiline_textbbox((0, 0), text, font=f, stroke_width=int(stroke * SS), spacing=spacing, align=align)
    w, h = int(math.ceil(bx[2] - bx[0])) + 8, int(math.ceil(bx[3] - bx[1])) + 8
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).multiline_text((4 - bx[0], 4 - bx[1]), text, font=f, fill=color, stroke_width=int(stroke * SS),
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


def metal(L, poly, col, ink_w=3.0, tex=0.06, **kw):
    """Painted steel: darker in the shade, a warm edge toward the light, a little grit."""
    col = rgb(col) if isinstance(col, str) else col
    hp.paint(L, poly, col, hp.darker(col, 0.58, 0.1), hp.lighter(col, 0.3), shade_amt=0.2, light_amt=0.12, tex=tex, form=0.2, brush=0.3,
             ink=INK, ink_w=ink_w, **kw)


def star_pts(cx, cy, r, rot=-math.pi / 2, inner=0.39):
    """A five-pointed star (the US white star)."""
    return np.array([(cx + (r if k % 2 == 0 else r * inner) * math.cos(rot + k * math.pi / 5),
                      cy + (r if k % 2 == 0 else r * inner) * math.sin(rot + k * math.pi / 5)) for k in range(10)])


def blob_cluster(L, cx, cy, w, h, col, n=9, seed=0, ink_w=2.5, rmin=0.22, rmax=0.36):
    """A bush or a tree crown: overlapping round blobs, lighter toward the top."""
    rng = np.random.default_rng(seed)
    c = rgb(col) if isinstance(col, str) else col
    for k in range(n):
        x = cx + rng.uniform(-0.38, 0.38) * w
        y = cy + rng.uniform(-0.32, 0.36) * h
        r = rng.uniform(rmin, rmax) * min(w, h) * 1.2
        lift = (cy + 0.4 * h - y) / max(h, 1)
        cc = hp.lighter(c, 0.1 + 0.25 * lift) if lift > 0.3 else c
        hp.paint(L, hp.ellipse(x, y, r, r * 0.9, 32), cc, hp.darker(c, 0.55), hp.lighter(c, 0.3), shade_amt=0.25, light_amt=0.12, tex=0.06,
                 form=0.2, brush=0.45, ink=INK, ink_w=ink_w)


# ---------- the Normandy countryside (by day and by night) ----------
# The meadow meets the sky at HORIZON; tanks, soldiers and the hedge stand on FIELD_GROUND; the country road's middle
# is at ROAD_Y.
HORIZON, FIELD_GROUND, ROAD_Y = 1180, 1800, 1990
DAY = dict(sky=('#7fb0d6', '#c4dce4', '#f4e2bc'), hill=('#8fa676', '#7c9764'), poplar='#5f7a46', meadow=('#a6bb72', '#86a356', '#678a42'),
           hedge='#4f6b38', road=('#ccb48e', '#b89c74'), wall='#ddd0b6', roof='#a05c3e', window='#5a6a7a')
NIGHT = dict(sky=('#0b1230', '#1b2850', '#33406a'), hill=('#24323a', '#1e2a30'), poplar='#16221e', meadow=('#2a3a34', '#22302a', '#1a2620'),
             hedge='#16241c', road=('#3f4452', '#353a46'), wall='#4a5060', roof='#2e2a34', window='#f2c66a')


def paint_land(cv, pal, night=False, farm=True, road=True, hedges=True, seed=0):
    """Sky, hills, poplars, a farmhouse, the meadow with its hedgerows and the road, on new layers of cv."""
    L = cv.layer(blur=1.2, brush=0.3)
    gradient(L, 0, 0, PW, HORIZON + 60, [(0, pal['sky'][0]), (0.6, pal['sky'][1]), (1, pal['sky'][2])])
    hp.brush_over(L, hp.rrect(0, 0, PW, HORIZON, 0), 0.3, 120, angle=0.05, seed=3 + seed, warm="#fff1d2" if not night else "#5a6aa0",
                  cool="#4a6a8a" if not night else "#05081a")
    rng = np.random.default_rng(5 + seed)
    if night:
        for _ in range(120):   # stars
            x, y = rng.uniform(0, PW), rng.uniform(0, HORIZON - 260)
            r = rng.uniform(1.5, 4.0)
            hp.soft(L, hp.ellipse(x, y, r, r, 8), rgb('#fff6dc'), 0.8, rng.uniform(0.5, 1.0))
        La = cv.layer(mode="add")
        glow(La, 960, 380, 300, 300, (0.22, 0.22, 0.28), 140)
        moon = rgb('#f6f0d8')
        hp.paint(L, hp.ellipse(960, 380, 78, 78, 48), moon, rgb('#c8c2a8'), rgb('#ffffff'), shade_amt=0.15, light_amt=0.1, tex=0.03, ink=INK,
                 ink_w=2.5)
        for (x, y, r) in ((938, 360, 14), (985, 405, 10), (970, 350, 7)):
            hp.paint(L, hp.ellipse(x, y, r, r, 16), rgb('#ddd6bc'), tex=0.0, brush=0.0)
    else:
        for (x, y, rx, ry) in ((280, 420, 230, 62), (880, 300, 270, 70), (1120, 640, 190, 52), (520, 780, 170, 42)):
            hp.soft(L, hp.ellipse(x, y, rx, ry, 40), rgb('#fff8ec'), 18, 0.85)
            hp.soft(L, hp.ellipse(x + 40, y - 26, rx * 0.6, ry * 0.9, 40), rgb('#ffffff'), 14, 0.8)
    # Hills and a row of poplars on the horizon
    Lh = cv.layer(blur=0.8, brush=0.3)
    xs = np.linspace(-20, PW + 20, 30)
    far = np.vstack((np.stack((xs, HORIZON - 70 + 26 * np.sin(xs / 170 + 1.0)), 1), [(PW + 20, HORIZON + 80), (-20, HORIZON + 80)]))
    hp.paint(Lh, far, rgb(pal['hill'][0]), hp.darker(rgb(pal['hill'][0]), 0.8), shade_amt=0.1, tex=0.04, brush=0.4, ink=INK, ink_w=2)
    near = np.vstack((np.stack((xs, HORIZON - 20 + 18 * np.sin(xs / 120 + 2.0)), 1), [(PW + 20, HORIZON + 80), (-20, HORIZON + 80)]))
    hp.paint(Lh, near, rgb(pal['hill'][1]), hp.darker(rgb(pal['hill'][1]), 0.8), shade_amt=0.1, tex=0.04, brush=0.4, ink=INK, ink_w=2)
    for k, x in enumerate(range(60, 420, 52)):
        h = 230 + 50 * math.sin(k * 1.7)
        hp.paint(Lh, hp.ellipse(x, HORIZON - 30 - h / 2, 26, h / 2, 24), rgb(pal['poplar']), hp.darker(rgb(pal['poplar']), 0.6),
                 hp.lighter(rgb(pal['poplar']), 0.25), shade_amt=0.2, light_amt=0.1, tex=0.05, brush=0.5, brush_dir=math.pi / 2, ink=INK, ink_w=2)
    if farm:   # a stone farmhouse with a tiled roof
        wall, roof = rgb(pal['wall']), rgb(pal['roof'])
        hp.paint(Lh, np.array([(900, HORIZON - 80), (1120, HORIZON - 80), (1120, HORIZON + 10), (900, HORIZON + 10)], float), wall,
                 hp.darker(wall, 0.75), shade_amt=0.12, tex=0.06, brush=0.3, ink=INK, ink_w=2.5)
        hp.paint(Lh, np.array([(884, HORIZON - 78), (960, HORIZON - 160), (1060, HORIZON - 160), (1136, HORIZON - 78)], float), roof,
                 hp.darker(roof, 0.6), hp.lighter(roof, 0.25), shade_amt=0.2, light_amt=0.1, tex=0.06, brush=0.4, ink=INK, ink_w=2.5)
        for wx in (930, 1050):
            box(Lh, wx, HORIZON - 56, wx + 40, HORIZON - 20, pal['window'], r=3, ink_w=2)
        if night:
            La2 = cv.layer(mode="add")
            for wx in (930, 1050):
                glow(La2, wx + 20, HORIZON - 38, 50, 40, (0.35, 0.25, 0.08), 20)
    # The meadow
    Lm = cv.layer(brush=0.35)
    gradient(Lm, 0, HORIZON, PW, PH, [(0, pal['meadow'][0]), (0.35, pal['meadow'][1]), (1, pal['meadow'][2])])
    hp.brush_over(Lm, hp.rrect(0, HORIZON, PW, PH, 0), 0.3, 70, angle=0.0, seed=11 + seed, warm="#f0f4c0" if not night else "#3a4a4a",
                  cool="#2a4a20" if not night else "#05100a")
    if hedges:   # hedgerows across the fields: the bocage
        for (y, x0, x1, sd) in ((HORIZON + 70, -40, 760, 1), (HORIZON + 150, 560, PW + 40, 2), (HORIZON + 300, -40, 520, 3)):
            n = int((x1 - x0) / 46)
            for k in range(n):
                x = x0 + (k + 0.5) * (x1 - x0) / n
                blob_cluster(Lm, x, y, 70, 46 + (y - HORIZON) * 0.08, pal['hedge'], n=2, seed=sd * 100 + k, ink_w=1.8)
    if road:   # the country road, a gentle curve across the foreground
        xs2 = np.linspace(-40, PW + 40, 40)
        top = ROAD_Y - 70 + 22 * np.sin(xs2 / 260)
        bot = ROAD_Y + 80 + 22 * np.sin(xs2 / 260)
        poly = np.vstack((np.stack((xs2, top), 1), np.stack((xs2, bot), 1)[::-1]))
        gradient(Lm, -40, ROAD_Y - 100, PW + 40, ROAD_Y + 110, [(0, pal['road'][0]), (1, pal['road'][1])], poly=poly)
        hp.brush_over(Lm, poly, 0.3, 50, angle=0.0, seed=21 + seed, warm="#fff0d0" if not night else "#4a5060", cool="#6a5030" if not night else "#10121a")
        hp.stroke(Lm, np.stack((xs2, top), 1), 3, INK, opacity=0.6)
        hp.stroke(Lm, np.stack((xs2, bot), 1), 3, INK, opacity=0.6)
        for k in range(26):   # ruts and pebbles
            x = rng.uniform(0, PW)
            y = ROAD_Y + rng.uniform(-40, 50) + 22 * math.sin(x / 260)
            hp.stroke(Lm, [(x, y), (x + rng.uniform(30, 80), y + rng.uniform(-3, 3))], 2.5, hp.darker(rgb(pal['road'][1]), 0.7), opacity=0.5)
    # Grass tufts (and wild flowers by day)
    for _ in range(170):
        x, y = rng.uniform(0, PW), HORIZON + 40 + rng.uniform(0, 1) ** 0.8 * (PH - HORIZON - 40)
        if road and abs(y - (ROAD_Y + 5 + 22 * math.sin(x / 260))) < 100:
            continue
        s = 0.5 + 1.2 * (y - HORIZON) / (PH - HORIZON)
        gc = hp.darker(rgb(pal['meadow'][1]), 0.7)
        for a in (-0.5, 0.0, 0.45):
            hp.stroke(Lm, [(x, y), (x + 14 * s * math.sin(a), y - 26 * s * math.cos(a))], 2.2 * s, gc, taper=0.6, opacity=0.8)
        if not night and rng.random() < 0.25:
            hp.paint(Lm, hp.ellipse(x + 6 * s, y - 24 * s, 5 * s, 5 * s, 10), rgb(['#f4e6a0', '#f2f0ea', '#d86a5a'][rng.integers(3)]),
                     tex=0.0, brush=0.0)
    return L


def field():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=411, light=LIGHT)
    paint_land(cv, DAY)
    bg = hp.finish(cv, bg="#c4dce4", grade=False, as_float=True, bloom=0.12)
    save_rgb('field_bg.png', bg)
    # The hedge on the right, in front of whoever hides behind it (its top is at about y 1500)
    cv = hp.Canvas(PW, PH, seed=412, light=LIGHT)
    L = cv.layer(brush=0.4)
    rng = np.random.default_rng(7)
    for k in range(26):
        x = 900 + rng.uniform(-40, 460)
        y = 1560 + rng.uniform(0, 1) * 760
        r = rng.uniform(90, 170)
        c = rgb(DAY['hedge'])
        cc = hp.lighter(c, 0.25) if y < 1700 else c
        hp.paint(L, hp.ellipse(x, y, r, r * 0.86, 32), cc, hp.darker(c, 0.5), hp.lighter(c, 0.3), shade_amt=0.25, light_amt=0.12, tex=0.06,
                 form=0.2, brush=0.5, ink=INK, ink_w=3)
    for k in range(40):   # leaves catching the light along the top
        x, y = 860 + rng.uniform(0, 440), 1500 + rng.uniform(0, 220)
        hp.paint(L, hp.ellipse(x, y, 16, 9, 12, rot=rng.uniform(0, math.pi)), hp.lighter(rgb(DAY['hedge']), 0.4), tex=0.0, brush=0.0,
                 ink=INK, ink_w=1.2)
    save_rgba('hedge_fg.png', layers_rgba(cv))
    print(f'field {time.time() - t0:.0f}s', flush=True)


def night():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=421, light=LIGHT)
    paint_land(cv, NIGHT, night=True, seed=1)
    bg = hp.finish(cv, bg="#1b2850", grade=False, as_float=True, bloom=0.2)
    save_rgb('night_bg.png', bg)
    print(f'night {time.time() - t0:.0f}s', flush=True)


# ---------- the Ghost Army's camp ----------
CAMP_GROUND = 1820


def tent(L, cx, base, w, h, col='#9a9468', flap_open=True):
    """A canvas wall tent, front on: walls, a pitched roof, a door flap tied back, guy ropes."""
    c = rgb(col)
    wall_h = 0.5 * h
    body = np.array([(cx - w / 2, base), (cx - w / 2, base - wall_h), (cx, base - h), (cx + w / 2, base - wall_h), (cx + w / 2, base)], float)
    hp.paint(L, body, c, hp.darker(c, 0.6), hp.lighter(c, 0.25), shade_amt=0.2, light_amt=0.08, tex=0.08, brush=0.45, brush_dir=math.pi / 2,
             ink=INK, ink_w=3)
    for f in (-0.25, 0.25):   # seams
        hp.stroke(L, [(cx + f * w, base), (cx + f * w, base - wall_h - (0.5 - abs(f)) * (h - wall_h) * 2 * 0.5)], 2, hp.darker(c, 0.6), opacity=0.6)
    if flap_open:
        door = np.array([(cx - 0.17 * w, base), (cx, base - 0.62 * h), (cx + 0.17 * w, base)], float)
        hp.paint(L, door, rgb('#2a2618'), tex=0.02, brush=0.0, ink=INK, ink_w=2.5)
        for side in (-1, 1):
            flap = np.array([(cx + side * 0.17 * w, base), (cx, base - 0.62 * h), (cx + side * 0.22 * w, base - 0.3 * h)], float)
            hp.paint(L, flap, hp.darker(c, 0.85), tex=0.06, brush=0.3, ink=INK, ink_w=2.5)
    for side in (-1, 1):   # guy ropes and pegs
        a = (cx + side * w / 2, base - wall_h)
        b = (cx + side * (w / 2 + 0.28 * w), base + 10)
        hp.stroke(L, [a, b], 2.2, rgb('#d8ccb0'), opacity=0.9)
        hp.stroke(L, [(b[0], b[1] - 4), (b[0], b[1] + 18)], 5, rgb('#6a4a2a'))


def camp():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=431, light=LIGHT)
    paint_land(cv, DAY, farm=False, road=False, seed=3)
    L = cv.layer(blur=0.4, brush=0.35)
    tent(L, 300, 1540, 440, 380)
    tent(L, 1010, 1500, 380, 320, col='#8e8a62')
    # Camouflage netting strung over the gap between the tents, with leaf scraps
    hp.stroke(L, [(470, 1540), (470, 1150)], 9, rgb('#6a4a2a'))
    hp.stroke(L, [(840, 1500), (840, 1170)], 9, rgb('#6a4a2a'))
    net = hp.catmull([(440, 1150), (650, 1220), (870, 1170), (880, 1240), (650, 1300), (430, 1230)], n=8)
    hp.paint(L, net, rgb('#6f7448'), tex=0.05, brush=0.3, opacity=0.85, ink=INK, ink_w=2.5)
    rng = np.random.default_rng(31)
    for _ in range(60):
        x, y = rng.uniform(450, 870), rng.uniform(1170, 1280)
        hp.paint(L, hp.ellipse(x, y, rng.uniform(10, 20), rng.uniform(6, 11), 12, rot=rng.uniform(0, math.pi)),
                 rgb(['#4f5a32', '#7a6a40', '#5a6e3a', '#3e4628'][rng.integers(4)]), tex=0.0, brush=0.0)
    for k in range(12):
        x = 450 + k * 36
        hp.stroke(L, [(x, 1160), (x + 60, 1290)], 1.4, INK, opacity=0.35)
        hp.stroke(L, [(x + 60, 1160), (x, 1290)], 1.4, INK, opacity=0.35)
    # Crates and a jerrycan by the right-hand tent
    for (x0, y0, w, h) in ((1150, 1560, 130, 100), (1180, 1470, 100, 90)):
        box(L, x0, y0, x0 + w, y0 + h, '#8a6a42', r=4)
        hp.stroke(L, [(x0 + 8, y0 + h / 2), (x0 + w - 8, y0 + h / 2)], 2.5, hp.darker(rgb('#8a6a42'), 0.5))
    box(L, 120, 1580, 190, 1680, '#5a5c3a', r=8)
    bg = hp.finish(cv, bg="#c4dce4", grade=False, as_float=True, bloom=0.12)
    save_rgb('camp_bg.png', bg)
    print(f'camp {time.time() - t0:.0f}s', flush=True)


# ---------- the map on the war-room table (from above) ----------
MAP_BOX = (90, 330, 1206, 1990)


def warmap():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=441, light=LIGHT)
    L = cv.layer(blur=0.6, brush=0.3)
    wood = rgb('#6e4a30')
    gradient(L, 0, 0, PW, PH, [(0, '#7a5236'), (1, '#5a3a24')])
    hp.brush_over(L, hp.rrect(0, 0, PW, PH, 0), 0.35, 90, angle=0.0, seed=4, warm="#c89a6a", cool="#2a1a10")
    for y in range(140, PH, 280):
        hp.stroke(L, [(0, y), (PW, y + 6)], 3, hp.darker(wood, 0.5), opacity=0.7)
    x0, y0, x1, y1 = MAP_BOX
    hp.soft(L, hp.rrect(x0 + 16, y0 + 22, x1 + 16, y1 + 22, 8), rgb('#1a1008'), 14, 0.55)
    Lm = cv.layer(brush=0.3)
    paper = rgb('#e6d6ac')
    hp.paint(Lm, hp.rrect(x0, y0, x1, y1, 6), paper, hp.darker(paper, 0.82), hp.lighter(paper, 0.15), shade_amt=0.1, tex=0.05, brush=0.3,
             ink=INK, ink_w=4)
    m = 34
    land = rgb('#cdd6a2')
    inner = np.array([(x0 + m, y0 + m), (x1 - m, y0 + m), (x1 - m, y1 - m), (x0 + m, y1 - m)], float)
    hp.paint(Lm, inner, land, hp.darker(land, 0.85), shade_amt=0.06, tex=0.05, brush=0.35)
    # The sea in the top-left corner
    sea = hp.catmull([(x0 + m, y0 + m), (x0 + 520, y0 + m), (x0 + 470, y0 + 160), (x0 + 330, y0 + 230), (x0 + 180, y0 + 300), (x0 + m, y0 + 330)],
                     n=8)
    hp.paint(Lm, sea, rgb('#9cc0c4'), rgb('#7aa4ac'), shade_amt=0.1, tex=0.04, brush=0.3, ink=INK, ink_w=2.5)
    for k in range(5):   # coastal hatching
        hp.stroke(Lm, hp.catmull([(x0 + m, y0 + 290 - 40 * k), (x0 + 160 - 10 * k, y0 + 250 - 46 * k), (x0 + 420 - 30 * k, y0 + 120 - 20 * k)],
                                 closed=False, n=8), 1.5, rgb('#5a8a94'), opacity=0.5)
    # Forests, contour lines, a river, roads and villages
    rng = np.random.default_rng(44)
    for (fx, fy, fw, fh) in ((340, 760, 260, 180), (930, 620, 240, 200), (300, 1500, 300, 220), (980, 1600, 220, 260), (700, 1150, 160, 120)):
        for k in range(14):
            x, y = fx + rng.uniform(-0.5, 0.5) * fw, fy + rng.uniform(-0.5, 0.5) * fh
            r = rng.uniform(18, 30)
            hp.paint(Lm, hp.ellipse(x, y, r, r, 16), rgb('#8ea66a'), rgb('#6a8a4a'), shade_amt=0.15, tex=0.03, brush=0.2, ink=INK, ink_w=1.4)
    for k in range(6):
        cx, cy, r = 760 + 30 * k, 1650 - 10 * k, 120 + 40 * k
        hp.stroke(Lm, hp.ellipse(cx, cy, r, r * 0.6, 48, rot=0.3), 1.6, rgb('#a08a5a'), closed=True, opacity=0.35)
    river = hp.catmull([(760, y0 + m), (700, 620), (790, 860), (640, 1120), (720, 1380), (560, 1640), (600, y1 - m)], closed=False, n=10)
    hp.stroke(Lm, river, 18, rgb('#7aa8b8'))
    hp.stroke(Lm, river, 4, rgb('#4a7a8c'), opacity=0.6)
    roads = [[(x0 + m, 1000), (400, 980), (680, 1040), (900, 960), (x1 - m, 1010)],
             [(420, y0 + m + 300), (460, 900), (430, 1300), (480, y1 - m)],
             [(860, 520), (900, 960), (960, 1400), (1100, y1 - m)]]
    for rd in roads:
        pts = hp.catmull(rd, closed=False, n=8)
        hp.stroke(Lm, pts, 9, rgb('#f2e6c6'))
        hp.stroke(Lm, pts, 2, rgb('#8a7050'), opacity=0.6)
    for (vx, vy) in ((440, 990), (900, 960), (470, 1360), (960, 1420), (690, 1040), (1100, 1880), (420, 640)):
        for k in range(5):
            bx, by = vx + rng.uniform(-30, 30), vy + rng.uniform(-24, 24)
            hp.paint(Lm, hp.rrect(bx - 9, by - 7, bx + 9, by + 7, 2), rgb('#b0603e'), tex=0.0, brush=0.0, ink=INK, ink_w=1.2)
    # A faint grid and a compass rose
    for gx in np.arange(x0 + m + 140, x1 - m, 160):
        hp.stroke(Lm, [(gx, y0 + m), (gx, y1 - m)], 1.2, rgb('#5a4a30'), opacity=0.18)
    for gy in np.arange(y0 + m + 140, y1 - m, 160):
        hp.stroke(Lm, [(x0 + m, gy), (x1 - m, gy)], 1.2, rgb('#5a4a30'), opacity=0.18)
    cx, cy, r = x1 - 150, y1 - 170, 80
    for a in range(4):
        ang = a * math.pi / 2
        tip = (cx + r * math.cos(ang - math.pi / 2), cy + r * math.sin(ang - math.pi / 2))
        hp.paint(Lm, np.array([(cx, cy), (cx + 16 * math.cos(ang), cy + 16 * math.sin(ang)), tip], float), rgb('#3a2a1e'), tex=0.0, brush=0.0)
    put_text(Lm, "N", SERIF, 38, '#3a2a1e', cx, cy - r - 30)
    hp.stroke(Lm, inner, 4, INK, closed=True)
    bg = hp.finish(cv, bg="#6e4a30", grade=False, as_float=True, bloom=0.1)
    save_rgb('map_bg.png', bg)
    print(f'warmap {time.time() - t0:.0f}s', flush=True)


# ---------- the countryside from a spotter plane ----------
FAKE_FIELD = (380, 1000, 940, 1480)   # the field where the inflatable tanks are parked (edit.py puts them there)


def aerial():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=451, light=LIGHT)
    L = cv.layer(blur=0.6, brush=0.35)
    gradient(L, 0, 0, PW, PH, [(0, '#8aa25e'), (1, '#7a9450')])
    rng = np.random.default_rng(45)
    # A patchwork of fields on a jittered grid
    xs, ys = np.linspace(-120, PW + 120, 6), np.linspace(-120, PH + 120, 9)
    grid = np.array([[(x + rng.uniform(-60, 60), y + rng.uniform(-60, 60)) for x in xs] for y in ys])
    fx0, fy0, fx1, fy1 = FAKE_FIELD
    cols = ['#9cb466', '#b8c070', '#c9b878', '#8aa858', '#a8b878', '#d0c084', '#7e9c50']
    for i in range(len(ys) - 1):
        for j in range(len(xs) - 1):
            q = np.array([grid[i, j], grid[i, j + 1], grid[i + 1, j + 1], grid[i + 1, j]])
            c = rgb(cols[rng.integers(len(cols))])
            hp.paint(L, q, c, hp.darker(c, 0.85), shade_amt=0.06, tex=0.06, brush=0.4, brush_dir=rng.uniform(0, math.pi))
            if rng.random() < 0.4:   # plough lines
                ang = rng.uniform(0, math.pi)
                cx, cy = q.mean(axis=0)
                for k in range(-6, 7):
                    off = np.array((math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2))) * k * 22
                    d = np.array((math.cos(ang), math.sin(ang))) * 160
                    hp.stroke(L, [(cx + off[0] - d[0], cy + off[1] - d[1]), (cx + off[0] + d[0], cy + off[1] + d[1])], 2, hp.darker(c, 0.75),
                              opacity=0.4)
    # The field with the decoys: plain grass, edit.py parks the tanks on it
    hp.paint(L, np.array([(fx0, fy0), (fx1, fy0 + 20), (fx1 - 10, fy1), (fx0 + 20, fy1 - 10)], float), rgb('#94ae60'), hp.darker(rgb('#94ae60'), 0.85),
             shade_amt=0.05, tex=0.06, brush=0.4)
    # Hedgerows along the field edges, with trees
    Lh = cv.layer(brush=0.4)
    for i in range(len(ys)):
        for j in range(len(xs) - 1):
            for (a, b) in ((grid[i, j], grid[i, j + 1]),) + (((grid[i, j], grid[i + 1, j]),) if i < len(ys) - 1 else ()):
                hp.stroke(Lh, [a, b], 16, rgb('#4f6b38'), opacity=0.95)
                for f in np.linspace(0.1, 0.9, 4):
                    if rng.random() < 0.5:
                        p = a + (b - a) * f
                        hp.soft(Lh, hp.ellipse(p[0] + 10, p[1] + 12, 26, 22, 16), rgb('#1a2a10'), 6, 0.35)
                        hp.paint(Lh, hp.ellipse(p[0], p[1], 24, 22, 16), rgb('#55733c'), rgb('#3a5228'), shade_amt=0.25, tex=0.04, brush=0.3,
                                 ink=INK, ink_w=1.5)
    # A road and a farm
    road = hp.catmull([(-60, 560), (300, 760), (560, 900), (980, 1600), (1360, 1780)], closed=False, n=10)
    hp.stroke(Lh, road, 30, rgb('#d8c49a'))
    hp.stroke(Lh, road, 2, rgb('#8a7050'), opacity=0.5)
    for (bx, by, bw, bh) in ((150, 700, 120, 70), (180, 790, 70, 90), (1040, 1700, 140, 80)):
        hp.soft(Lh, hp.rrect(bx + 12, by + 14, bx + bw + 12, by + bh + 14, 4), rgb('#1a2a10'), 6, 0.4)
        box(Lh, bx, by, bx + bw, by + bh, '#a85c3c', r=3, ink_w=2)
        hp.stroke(Lh, [(bx, by + bh / 2), (bx + bw, by + bh / 2)], 2, hp.darker(rgb('#a85c3c'), 0.6))
    bg = hp.finish(cv, bg="#8aa25e", grade=False, as_float=True, bloom=0.08)
    save_rgb('aerial_bg.png', bg)
    print(f'aerial {time.time() - t0:.0f}s', flush=True)


# ---------- the radio tent (top half) and the German bunker (bottom half) ----------
SPLIT, TENT_TABLE, BUNKER_TABLE = 1152, 840, 1990


def radio():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=461, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.35)
    # Top: inside a canvas tent at night, lit by a lantern
    gradient(L, 0, 0, PW, SPLIT, [(0, '#6a6446'), (0.5, '#8a8258'), (1, '#5a5438')])
    hp.brush_over(L, hp.rrect(0, 0, PW, SPLIT, 0), 0.35, 90, angle=math.pi / 2, seed=6, warm="#e8d8a0", cool="#2a2818")
    for side in (-1, 1):   # the sloping roof panels
        x_edge = 0 if side < 0 else PW
        roof = np.array([(x_edge, 0), (648, 0), (648, 60), (x_edge, 420)], float)
        hp.paint(L, roof, rgb('#5e5a3e'), tex=0.06, brush=0.4, opacity=0.9, ink=INK, ink_w=3)
    door = np.array([(60, 360), (300, 300), (300, SPLIT), (60, SPLIT)], float)   # the tent flap, open on the night
    hp.paint(L, door, rgb('#141c34'), tex=0.02, brush=0.0, ink=INK, ink_w=3)
    rng = np.random.default_rng(46)
    for _ in range(14):
        hp.soft(L, hp.ellipse(rng.uniform(80, 280), rng.uniform(360, 700), 2.5, 2.5, 8), rgb('#fff6dc'), 0.8, 0.9)
    hp.paint(L, np.array([(300, 300), (360, 290), (330, SPLIT), (300, SPLIT)], float), rgb('#7a7450'), tex=0.06, brush=0.3, ink=INK, ink_w=2.5)
    hp.stroke(L, [(1080, 0), (1080, TENT_TABLE)], 14, rgb('#6a4a2a'))   # the tent pole
    # The lantern hanging from the pole, and its warm light
    lx, ly = 1040, 260
    hp.stroke(L, [(1080, 200), (lx, ly - 40)], 3, INK)
    box(L, lx - 30, ly - 40, lx + 30, ly + 40, '#3a3a30', r=8, ink_w=2.5)
    hp.paint(L, hp.rrect(lx - 20, ly - 28, lx + 20, ly + 28, 6), rgb('#ffd27a'), tex=0.0, brush=0.0)
    La = cv.layer(mode="add")
    glow(La, lx, ly, 520, 460, (0.32, 0.24, 0.1), 200)
    glow(La, lx, ly, 90, 90, (0.5, 0.36, 0.12), 40)
    # The folding table
    Lt = cv.layer(brush=0.3)
    box(Lt, 220, TENT_TABLE - 14, 1180, TENT_TABLE + 26, '#7a5a3a', r=4)
    # Bottom: the German bunker, concrete, cold light
    Lb = cv.layer(blur=0.8, brush=0.35)
    gradient(Lb, 0, SPLIT, PW, PH, [(0, '#5c605e'), (0.6, '#6e7270'), (1, '#4a4e4c')])
    hp.brush_over(Lb, hp.rrect(0, SPLIT, PW, PH, 0), 0.35, 80, angle=0.0, seed=8, warm="#c8ccc0", cool="#1a1e22")
    for y in range(SPLIT + 120, PH, 140):   # the poured-concrete lines
        hp.stroke(Lb, [(0, y), (PW, y + 4)], 2.2, rgb('#3a3e3c'), opacity=0.5)
    for (cx, cy) in ((240, 1700), (1080, 1520)):   # cracks
        pts = [(cx, cy)]
        for k in range(5):
            pts.append((pts[-1][0] + rng.uniform(-30, 30), pts[-1][1] + rng.uniform(20, 50)))
        hp.stroke(Lb, pts, 2.5, rgb('#2a2e2c'), opacity=0.7)
    slit = np.array([(300, 1300), (1000, 1300), (980, 1370), (320, 1370)], float)   # the observation slit, night outside
    hp.paint(Lb, slit, rgb('#0e1428'), tex=0.02, brush=0.0, ink=INK, ink_w=3)
    for _ in range(8):
        hp.soft(Lb, hp.ellipse(rng.uniform(340, 960), rng.uniform(1310, 1356), 2.2, 2.2, 8), rgb('#fff6dc'), 0.8, 0.8)
    for k in range(6):   # sandbags under the slit
        bx = 300 + k * 118
        hp.paint(Lb, hp.ellipse(bx + 59, 1410, 62, 30, 24), rgb('#a8987a'), rgb('#7a6a50'), shade_amt=0.25, tex=0.08, brush=0.3, ink=INK, ink_w=2.5)
    for k in range(5):
        bx = 360 + k * 118
        hp.paint(Lb, hp.ellipse(bx + 59, 1462, 62, 30, 24), rgb('#9a8a6c'), rgb('#6e5e46'), shade_amt=0.25, tex=0.08, brush=0.3, ink=INK, ink_w=2.5)
    # A bare bulb on a wire
    hp.stroke(Lb, [(200, SPLIT + 20), (200, 1500)], 3, INK)
    hp.paint(Lb, hp.ellipse(200, 1530, 26, 32, 20), rgb('#f4f6e0'), tex=0.0, brush=0.0, ink=INK, ink_w=2)
    La2 = cv.layer(mode="add")
    glow(La2, 200, 1530, 520, 420, (0.2, 0.24, 0.22), 200)
    glow(La2, 200, 1530, 70, 70, (0.4, 0.45, 0.4), 30)
    Lt2 = cv.layer(brush=0.3)
    box(Lt2, 160, BUNKER_TABLE - 14, 1120, BUNKER_TABLE + 26, '#4e4a44', r=4)
    # The divide: a dark band with a torn edge
    Ld = cv.layer(brush=0.0)
    xs = np.linspace(-10, PW + 10, 60)
    edge_top = SPLIT - 16 + 10 * np.sin(xs / 23) * np.cos(xs / 61)
    edge_bot = SPLIT + 16 + 10 * np.sin(xs / 19 + 1) * np.cos(xs / 47)
    band = np.vstack((np.stack((xs, edge_top), 1), np.stack((xs, edge_bot), 1)[::-1]))
    hp.paint(Ld, band, rgb('#1a1412'), tex=0.0, brush=0.0)
    bg = hp.finish(cv, bg="#5c605e", grade=False, as_float=True, bloom=0.15)
    save_rgb('radio_bg.png', bg)
    # The table fronts, in front of the two radio operators
    cv = hp.Canvas(PW, PH, seed=462, light=LIGHT)
    Lf = cv.layer(brush=0.3)
    wood, steel = rgb('#7a5a3a'), rgb('#4e4a44')
    hp.paint(Lf, hp.rrect(220, TENT_TABLE + 20, 1180, TENT_TABLE + 90, 4), wood, hp.darker(wood, 0.6), shade_amt=0.2, tex=0.05, brush=0.3, ink=INK,
             ink_w=3)
    for x in (260, 1140):
        box(Lf, x - 14, TENT_TABLE + 80, x + 14, SPLIT - 18, '#5a3e26', r=3)
    hp.paint(Lf, hp.rrect(160, BUNKER_TABLE + 20, 1120, BUNKER_TABLE + 110, 4), steel, hp.darker(steel, 0.6), shade_amt=0.2, tex=0.05, brush=0.3,
             ink=INK, ink_w=3)
    for x in (200, 1080):
        box(Lf, x - 16, BUNKER_TABLE + 100, x + 16, PH + 10, '#3a3632', r=3)
    save_rgba('radio_fg.png', layers_rgba(cv))
    print(f'radio {time.time() - t0:.0f}s', flush=True)


# ---------- the veteran's living room (the 1990s) ----------
HOME_FLOOR, HOME_SEAT = 2020, 1640
FRAME_AT, CAL_AT = (950.0, 660.0), (560.0, 720.0)   # where edit.py hangs the photo and the calendar


def home():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=471, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.3)
    gradient(L, 0, 0, PW, 1500, [(0, '#d8cfa8'), (1, '#c8bf98')])
    for x in range(0, PW, 64):   # wallpaper stripes
        hp.stroke(L, [(x, 0), (x, 1500)], 18, rgb('#b8b48a'), opacity=0.45)
    hp.brush_over(L, hp.rrect(0, 0, PW, 1500, 0), 0.3, 90, angle=math.pi / 2, seed=4, warm="#fff1d2", cool="#5a5030")
    box(L, -10, 1480, PW + 10, 1520, '#8a6a46', r=2)          # dado rail
    gradient(L, 0, 1520, PW, HOME_FLOOR, [(0, '#9a7a52'), (1, '#7e6040')])
    for x in range(40, PW, 150):
        hp.stroke(L, hp.rrect(x, 1560, x + 110, HOME_FLOOR - 40, 6), 2.5, rgb('#6a5034'), closed=True, opacity=0.6)
    # A window with curtains, daylight outside
    box(L, 70, 440, 420, 1220, '#f2ece0', r=4, ink_w=4)
    gradient(L, 92, 462, 398, 1198, [(0, '#9cc4e0'), (1, '#d8e8ec')])
    blob_cluster(L, 300, 1000, 200, 260, '#6a8a4a', n=7, seed=9)
    hp.stroke(L, [(245, 462), (245, 1198)], 8, rgb('#f2ece0'))
    hp.stroke(L, [(92, 830), (398, 830)], 8, rgb('#f2ece0'))
    for (cx, sgn) in ((70, 1), (420, -1)):
        cur = hp.catmull([(cx - 50 * sgn, 400), (cx + 60 * sgn, 410), (cx + 50 * sgn, 800), (cx + 70 * sgn, 1260), (cx - 40 * sgn, 1270)], n=8)
        hp.paint(L, cur, rgb('#a8443a'), rgb('#6a2420'), rgb('#d86a5a'), shade_amt=0.25, light_amt=0.1, tex=0.05, brush=0.45, brush_dir=math.pi / 2,
                 ink=INK, ink_w=3)
    hp.stroke(L, [(0, 400), (520, 400)], 9, rgb('#5a3a22'))
    # A side table with a lamp
    box(L, 1060, 1500, 1260, 1540, '#6a4a2a', r=4)
    for x in (1080, 1240):
        box(L, x - 10, 1540, x + 10, HOME_FLOOR - 10, '#5a3a22', r=3)
    hp.paint(L, np.array([(1110, 1500), (1210, 1500), (1180, 1380), (1140, 1380)], float), rgb('#8a7a5a'), tex=0.03, brush=0.2, ink=INK, ink_w=2.5)
    shade = np.array([(1080, 1380), (1240, 1380), (1200, 1250), (1120, 1250)], float)
    hp.paint(L, shade, rgb('#f2e2b0'), rgb('#c8b080'), shade_amt=0.15, tex=0.03, brush=0.2, ink=INK, ink_w=2.5)
    La = cv.layer(mode="add")
    glow(La, 1160, 1330, 300, 260, (0.2, 0.16, 0.06), 120)
    # The floor and a rug
    Lf = cv.layer(brush=0.35)
    gradient(Lf, 0, HOME_FLOOR, PW, PH, [(0, '#8a6040'), (1, '#6a4428')])
    for y in range(HOME_FLOOR + 50, PH, 70):
        hp.stroke(Lf, [(0, y), (PW, y)], 2, rgb('#4a2e18'), opacity=0.5)
    rug = np.array([(160, HOME_FLOOR + 60), (1140, HOME_FLOOR + 60), (1240, PH - 40), (60, PH - 40)], float)
    hp.paint(Lf, rug, rgb('#7a3a34'), rgb('#4a2020'), shade_amt=0.15, tex=0.06, brush=0.3, ink=INK, ink_w=3)
    hp.stroke(Lf, np.array([(220, HOME_FLOOR + 100), (1090, HOME_FLOOR + 100), (1170, PH - 80), (120, PH - 80)], float), 6, rgb('#d8b070'),
              closed=True, opacity=0.8)
    # The armchair's back (the veteran sits in front of it)
    Lc = cv.layer(brush=0.4)
    chair = rgb('#7a4a3a')
    back = hp.catmull([(400, HOME_SEAT + 60), (380, 1260), (470, 1150), (640, 1120), (810, 1150), (900, 1260), (880, HOME_SEAT + 60)], n=8)
    hp.paint(Lc, back, chair, hp.darker(chair, 0.55), hp.lighter(chair, 0.3), shade_amt=0.25, light_amt=0.1, tex=0.08, form=0.25, brush=0.45,
             ink=INK, ink_w=4)
    for x in (520, 640, 760):   # buttons on the upholstery
        hp.paint(Lc, hp.ellipse(x, 1300, 8, 8, 12), hp.darker(chair, 0.5), tex=0.0, brush=0.0)
    bg = hp.finish(cv, bg="#d8cfa8", grade=False, as_float=True, bloom=0.15)
    save_rgb('home_bg.png', bg)
    # The armchair's arms and seat front, over the veteran's legs
    cv = hp.Canvas(PW, PH, seed=472, light=LIGHT)
    Lc = cv.layer(brush=0.4)
    seat = hp.catmull([(380, HOME_SEAT), (900, HOME_SEAT), (920, HOME_SEAT + 260), (360, HOME_SEAT + 260)], n=6)
    hp.paint(Lc, seat, chair, hp.darker(chair, 0.55), hp.lighter(chair, 0.3), shade_amt=0.25, light_amt=0.1, tex=0.08, form=0.2, brush=0.45,
             ink=INK, ink_w=4)
    for (x0, sgn) in ((300, -1), (900, 1)):
        arm = hp.catmull([(x0 + 10, HOME_SEAT - 160), (x0 + 110, HOME_SEAT - 170), (x0 + 120, HOME_SEAT + 280), (x0, HOME_SEAT + 280)], n=6)
        hp.paint(Lc, arm, chair, hp.darker(chair, 0.55), hp.lighter(chair, 0.3), shade_amt=0.25, light_amt=0.1, tex=0.08, form=0.25, brush=0.45,
                 ink=INK, ink_w=4)
        hp.paint(Lc, hp.ellipse(x0 + 60, HOME_SEAT - 160, 66, 40, 24), hp.lighter(chair, 0.1), hp.darker(chair, 0.6), shade_amt=0.2, tex=0.06,
                 brush=0.3, ink=INK, ink_w=3.5)
    for x in (420, 860):
        box(Lc, x - 20, HOME_SEAT + 270, x + 20, HOME_FLOOR + 30, '#4a2a1a', r=6)
    save_rgba('home_fg.png', layers_rgba(cv))
    print(f'home {time.time() - t0:.0f}s', flush=True)


# ---------- the Capitol in Washington ----------
CAP_GROUND = 2010


def capitol():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=481, light=LIGHT)
    L = cv.layer(blur=1.0, brush=0.3)
    gradient(L, 0, 0, PW, 1500, [(0, '#5e9ad0'), (0.6, '#a8cce4'), (1, '#e8eef0')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1500, 0), 0.3, 120, angle=0.05, seed=3, warm="#fff1d2", cool="#3a5a8a")
    for (x, y, rx, ry) in ((240, 360, 200, 54), (1060, 520, 220, 60)):
        hp.soft(L, hp.ellipse(x, y, rx, ry, 40), rgb('#ffffff'), 16, 0.85)
    Lb = cv.layer(blur=0.5, brush=0.3)
    stone, shade = rgb('#f0ece0'), rgb('#c8c2b0')
    base_y = 1420
    # The wings
    for (x0, x1) in ((-40, 420), (876, PW + 40)):
        hp.paint(Lb, np.array([(x0, base_y), (x0, 1150), (x1, 1150), (x1, base_y)], float), stone, shade, shade_amt=0.15, tex=0.04, brush=0.2,
                 ink=INK, ink_w=3)
        for x in np.arange(x0 + 30, x1 - 10, 46):
            hp.stroke(Lb, [(x, 1180), (x, base_y - 30)], 7, hp.darker(stone, 0.85))
        hp.stroke(Lb, [(x0, 1170), (x1, 1170)], 4, INK, opacity=0.7)
    # The central block with its columns and pediment
    hp.paint(Lb, np.array([(420, base_y), (420, 1080), (876, 1080), (876, base_y)], float), stone, shade, shade_amt=0.15, tex=0.04, brush=0.2,
             ink=INK, ink_w=3)
    for x in np.arange(450, 860, 46):
        hp.stroke(Lb, [(x, 1120), (x, base_y - 20)], 12, hp.lighter(stone, 0.2))
        hp.stroke(Lb, [(x + 6, 1120), (x + 6, base_y - 20)], 3, hp.darker(stone, 0.75), opacity=0.7)
    hp.paint(Lb, np.array([(410, 1090), (648, 990), (886, 1090)], float), stone, shade, shade_amt=0.15, tex=0.04, brush=0.2, ink=INK, ink_w=3)
    # The drum with its columns, the dome and the lantern on top
    hp.paint(Lb, hp.rrect(470, 820, 826, 1000, 6), stone, shade, shade_amt=0.18, tex=0.04, brush=0.2, ink=INK, ink_w=3)
    for x in np.arange(490, 820, 30):
        hp.stroke(Lb, [(x, 840), (x, 990)], 8, hp.lighter(stone, 0.2))
        hp.stroke(Lb, [(x + 5, 840), (x + 5, 990)], 2, hp.darker(stone, 0.7), opacity=0.7)
    hp.paint(Lb, hp.rrect(500, 760, 796, 830, 6), stone, shade, shade_amt=0.15, tex=0.04, brush=0.2, ink=INK, ink_w=3)
    dome = hp.ellipse(648, 770, 150, 230, 64, math.pi, 2 * math.pi)
    hp.paint(Lb, dome, stone, rgb('#b0aa98'), rgb('#ffffff'), shade_amt=0.25, light_amt=0.12, tex=0.04, form=0.3, brush=0.2, ink=INK, ink_w=3)
    for a in np.linspace(math.pi * 1.12, math.pi * 1.88, 7):   # the dome's ribs, converging on the lantern
        hp.stroke(Lb, hp.quad((648 + 150 * math.cos(a), 766), (648 + 120 * math.cos(a), 640), (648 + 30 * math.cos(a), 560), 16), 2.5,
                  hp.darker(stone, 0.7), opacity=0.5)
    hp.paint(Lb, hp.rrect(624, 480, 672, 560, 8), stone, shade, shade_amt=0.2, tex=0.03, brush=0.0, ink=INK, ink_w=2.5)
    hp.stroke(Lb, [(648, 480), (648, 430)], 8, rgb('#5a5a50'))
    # Lawn, a path, trees and the flag
    Lg = cv.layer(brush=0.35)
    gradient(Lg, 0, base_y, PW, PH, [(0, '#7aa04e'), (1, '#5a8236')])
    hp.brush_over(Lg, hp.rrect(0, base_y, PW, PH, 0), 0.3, 70, angle=0.0, seed=12, warm="#f0f4c0", cool="#2a4a20")
    path = np.array([(560, base_y), (736, base_y), (900, PH), (396, PH)], float)
    hp.paint(Lg, path, rgb('#e8dcc0'), rgb('#c8b898'), shade_amt=0.1, tex=0.05, brush=0.3, ink=INK, ink_w=2.5)
    for (x, y, w, h, sd) in ((120, 1360, 260, 300, 1), (1180, 1340, 260, 320, 2)):
        hp.stroke(Lg, [(x, y + h * 0.3), (x, y + h * 0.75)], 22, rgb('#5a3e26'))
        blob_cluster(Lg, x, y, w, h, '#5f8a3e', n=10, seed=sd)
    fx = 1060
    hp.stroke(Lg, [(fx, 1700), (fx, 980)], 9, rgb('#d8d8d0'))
    flag_w, flag_h = 260, 160
    for k in range(7):   # stripes, with a gentle wave
        y = 1000 + k * flag_h / 7
        pts = [(fx + 4 + u * flag_w, y + 10 * math.sin(u * 5)) for u in np.linspace(0, 1, 16)]
        pts += [(fx + 4 + u * flag_w, y + flag_h / 7 + 10 * math.sin(u * 5)) for u in np.linspace(1, 0, 16)]
        hp.paint(Lg, np.array(pts), rgb('#c0392f' if k % 2 == 0 else '#f4f0e8'), tex=0.02, brush=0.0)
    canton = [(fx + 4 + u * 110, 1000 + 10 * math.sin(u * 5)) for u in np.linspace(0, 1, 8)]
    canton += [(fx + 4 + u * 110, 1000 + 86 + 10 * math.sin(u * 5)) for u in np.linspace(1, 0, 8)]
    hp.paint(Lg, np.array(canton), rgb('#2a3a7a'), tex=0.02, brush=0.0)
    for i in range(4):
        for j in range(3):
            u = (i + 0.5) / 4
            hp.paint(Lg, hp.ellipse(fx + 4 + u * 110, 1000 + (j + 0.5) * 86 / 3 + 10 * math.sin(u * 5 * 110 / flag_w), 5, 5, 8), rgb('#ffffff'),
                     tex=0.0, brush=0.0)
    flag_outline = [(fx + 4 + u * flag_w, 1000 + 10 * math.sin(u * 5)) for u in np.linspace(0, 1, 16)]
    flag_outline += [(fx + 4 + u * flag_w, 1000 + flag_h + 10 * math.sin(u * 5)) for u in np.linspace(1, 0, 16)]
    hp.stroke(Lg, np.array(flag_outline), 3, INK, closed=True)
    bg = hp.finish(cv, bg="#a8cce4", grade=False, as_float=True, bloom=0.12)
    save_rgb('capitol_bg.png', bg)
    print(f'capitol {time.time() - t0:.0f}s', flush=True)


def shared():
    """The TOP SECRET stamp mark, from projects/mincemeat."""
    src = os.path.join(ROOT, 'projects', 'mincemeat', 'art')
    os.makedirs(ART, exist_ok=True)
    for n in ('topsecret.png',):
        shutil.copyfile(os.path.join(src, n), os.path.join(ART, n))
    print('shared props copied', flush=True)


# ---------- the tank, side on, facing right (920 x 470 design px); `sag` lets the air out ----------
TANK_GROUND = 452


def paint_tank(L, sag=0.0):
    def W(pts):
        p = np.asarray(pts, float).copy()
        h = np.maximum(0.0, TANK_GROUND - p[:, 1])
        k = 1 - 0.74 * sag
        p[:, 1] = TANK_GROUND - h * k + sag * 9 * np.sin(p[:, 0] / 31.0) * (h / 260)
        p[:, 0] = p[:, 0] + sag * 0.09 * (p[:, 0] - 460) * (h / 260)
        return p

    od = rgb(OD)
    track = rgb('#3a3834')
    metal(L, W(hp.rrect(28, 342, 862, TANK_GROUND, 52)), track, ink_w=4)
    for x in np.arange(60, 840, 22):   # track links
        hp.stroke(L, W([(x, 344), (x, 356)]), 3, hp.lighter(track, 0.2), opacity=0.7)
    for x in (150, 248, 392, 490, 636, 734):
        c = W(hp.ellipse(x, 400, 42, 42 * (1 - 0.3 * sag), 28))
        metal(L, c, '#57574a', ink_w=3)
        hub = W(hp.ellipse(x, 400, 14, 14, 16))
        metal(L, hub, '#3e3e34', ink_w=2)
    metal(L, W(hp.ellipse(812, 384, 40, 40, 28)), '#4a4a40', ink_w=3)
    metal(L, W(hp.ellipse(62, 386, 32, 32, 24)), '#4a4a40', ink_w=3)
    hull = W([(36, 344), (70, 254), (190, 236), (740, 236), (842, 292), (884, 344)])
    hp.paint(L, hull, od, hp.darker(od, 0.58, 0.1), hp.lighter(od, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.07, form=0.18, brush=0.35,
             brush_dir=0.0, ink=INK, ink_w=4.5)
    hp.stroke(L, W([(40, 330), (880, 330)]), 3, hp.darker(od, 0.5), opacity=0.7)
    for x in np.arange(220, 720, 60):   # rivets along the deck
        hp.paint(L, W(hp.ellipse(x, 252, 5, 5, 10)), hp.darker(od, 0.6), tex=0.0, brush=0.0)
    hp.paint(L, W(star_pts(320, 292, 40)), rgb(STAR_WHITE), tex=0.02, brush=0.0, ink=INK, ink_w=2)
    # The turret, the hatch on top and the gun (it droops as the air goes out)
    turret = W(hp.catmull([(296, 240), (306, 156), (378, 108), (520, 102), (602, 134), (644, 194), (640, 240)], n=8))
    hp.paint(L, turret, od, hp.darker(od, 0.55, 0.1), hp.lighter(od, 0.35), shade_amt=0.22, light_amt=0.12, tex=0.07, form=0.25, brush=0.35,
             brush_radial=W([(470, 170)])[0], ink=INK, ink_w=4.5)
    metal(L, W(hp.rrect(430, 76, 522, 110, 14)), OD, ink_w=3.5)
    droop = math.radians(38 * sag)
    pivot = np.array((632.0, 162.0))
    barrel = np.array([(632, 152), (918, 152), (918, 172), (632, 172)], float) - pivot
    rot = np.array([[math.cos(droop), -math.sin(droop)], [math.sin(droop), math.cos(droop)]])
    barrel = barrel @ rot.T + pivot
    if sag > 0.2:   # a limp, bent barrel: bend its far half further down
        far = barrel[1:3].copy()
        barrel[1:3] = far + (0, 60 * (sag - 0.2))
    hp.paint(L, W(barrel), od, hp.darker(od, 0.55), hp.lighter(od, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.05, brush=0.2, ink=INK, ink_w=3.5)
    metal(L, W(hp.rrect(600, 124, 664, 200, 16)), OD, ink_w=3.5)
    if sag > 0.05:   # wrinkles in the rubber
        rng = np.random.default_rng(int(sag * 100))
        for _ in range(int(14 * sag) + 2):
            x, y = rng.uniform(120, 780), rng.uniform(150, 330)
            hp.stroke(L, W(hp.quad((x - 40, y), (x, y + rng.uniform(-18, 18)), (x + 40, y + rng.uniform(-10, 10)), 12)), 3,
                      hp.darker(od, 0.45), taper=0.5, opacity=0.8)


# ---------- props ----------
def props(only=None):
    t0 = time.time()

    def sprite(name, w, h, draw, light=LIGHT, brush=0.3):
        if only and name not in only:
            return
        cv = hp.Canvas(w, h, seed=sum(map(ord, name)) % 1000, light=light)
        L = cv.layer(brush=brush)
        draw(L)
        save_rgba(name + '.png', layers_rgba(cv, full=True))

    sprite('tank', 940, 480, lambda L: paint_tank(L, 0.0))
    sprite('tank_sag', 940, 480, lambda L: paint_tank(L, 0.55))
    sprite('tank_flat', 940, 480, lambda L: paint_tank(L, 1.0))

    def tank_top(L):   # from above, the gun pointing up
        od = rgb(OD)
        for x in (60, 300):
            metal(L, hp.rrect(x, 150, x + 60, 690, 20), '#3a3834', ink_w=3.5)
            for y in np.arange(170, 680, 20):
                hp.stroke(L, [(x + 4, y), (x + 56, y)], 2.5, rgb('#57554e'), opacity=0.7)
        hp.paint(L, hp.rrect(100, 140, 320, 700, 26), od, hp.darker(od, 0.58), hp.lighter(od, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.07,
                 form=0.2, brush=0.3, ink=INK, ink_w=4)
        for y in (560, 610, 655):   # engine deck grilles
            hp.stroke(L, [(130, y), (290, y)], 5, hp.darker(od, 0.5))
        hp.paint(L, hp.rrect(200, 30, 220, 330, 6), od, hp.darker(od, 0.55), shade_amt=0.2, tex=0.04, brush=0.0, ink=INK, ink_w=3)
        hp.paint(L, hp.ellipse(210, 400, 104, 110, 40), od, hp.darker(od, 0.55), hp.lighter(od, 0.35), shade_amt=0.25, light_amt=0.12, tex=0.07,
                 form=0.3, brush=0.3, ink=INK, ink_w=4)
        hp.paint(L, star_pts(210, 410, 58), rgb(STAR_WHITE), tex=0.02, brush=0.0, ink=INK, ink_w=2)
        metal(L, hp.ellipse(250, 350, 26, 26, 20), OD, ink_w=2.5)
    sprite('tank_top', 420, 720, tank_top)

    def truck(L):   # a 2.5-ton army truck, side on, facing right
        od = rgb(OD)
        for x in (210, 330, 680):
            metal(L, hp.ellipse(x, 380, 64, 64, 32), '#2e2c2a', ink_w=3.5)
            metal(L, hp.ellipse(x, 380, 28, 28, 20), '#57574a', ink_w=2.5)
        hp.paint(L, hp.rrect(70, 300, 780, 336, 6), hp.darker(od, 0.7), tex=0.04, brush=0.0, ink=INK, ink_w=3)
        bed = hp.rrect(60, 236, 560, 316, 6)
        hp.paint(L, bed, od, hp.darker(od, 0.58), hp.lighter(od, 0.3), shade_amt=0.2, tex=0.06, brush=0.3, ink=INK, ink_w=3.5)
        for x in np.arange(100, 560, 60):
            hp.stroke(L, [(x, 244), (x, 310)], 3, hp.darker(od, 0.5), opacity=0.7)
        canvas = hp.catmull([(60, 240), (70, 120), (200, 92), (420, 92), (548, 120), (560, 240)], n=8)
        cc = rgb('#8a8458')
        hp.paint(L, canvas, cc, hp.darker(cc, 0.6), hp.lighter(cc, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.07, form=0.2, brush=0.4,
                 brush_dir=math.pi / 2, ink=INK, ink_w=3.5)
        for x in (180, 310, 440):
            hp.stroke(L, hp.quad((x, 100), (x - 6, 170), (x, 240), 12), 2.5, hp.darker(cc, 0.6), opacity=0.7)
        cab = np.array([(568, 316), (568, 168), (644, 146), (712, 156), (712, 316)], float)
        hp.paint(L, cab, od, hp.darker(od, 0.58), hp.lighter(od, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.06, form=0.15, brush=0.3, ink=INK,
                 ink_w=3.5)
        hp.paint(L, np.array([(600, 176), (700, 170), (700, 236), (600, 236)], float), rgb('#a8c0c8'), rgb('#6a8088'), shade_amt=0.2, tex=0.02,
                 brush=0.0, ink=INK, ink_w=3)
        hood = np.array([(712, 214), (800, 224), (812, 316), (712, 316)], float)
        hp.paint(L, hood, od, hp.darker(od, 0.58), hp.lighter(od, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.06, brush=0.3, ink=INK, ink_w=3.5)
        for y in np.arange(236, 306, 14):
            hp.stroke(L, [(790, y), (806, y)], 3, hp.darker(od, 0.45))
        hp.paint(L, hp.ellipse(680, 312, 90, 40, 24, math.pi, 2 * math.pi), hp.darker(od, 0.8), tex=0.04, brush=0.0, ink=INK, ink_w=3)
        hp.paint(L, star_pts(640, 268, 28), rgb(STAR_WHITE), tex=0.02, brush=0.0, ink=INK, ink_w=1.8)
    sprite('truck', 840, 460, truck)

    def plane(L):   # a little high-wing spotter plane, side on, facing right
        od = rgb(OD)
        for x in (640,):
            hp.stroke(L, [(x - 10, 268), (x - 30, 350)], 6, INK)
            hp.stroke(L, [(x + 30, 268), (x + 30, 350)], 6, INK)
            metal(L, hp.ellipse(x, 360, 32, 32, 24), '#2e2c2a', ink_w=3)
        body = hp.catmull([(70, 232), (300, 206), (560, 172), (770, 166), (836, 188), (842, 232), (770, 270), (560, 276), (300, 256)], n=8)
        hp.paint(L, body, od, hp.darker(od, 0.58), hp.lighter(od, 0.3), shade_amt=0.22, light_amt=0.1, tex=0.06, form=0.25, brush=0.3, ink=INK,
                 ink_w=3.5)
        fin = np.array([(56, 232), (84, 108), (150, 112), (210, 214)], float)
        hp.paint(L, fin, od, hp.darker(od, 0.58), hp.lighter(od, 0.3), shade_amt=0.2, tex=0.06, brush=0.3, ink=INK, ink_w=3.5)
        hp.paint(L, hp.ellipse(130, 236, 86, 12, 24), hp.darker(od, 0.8), tex=0.03, brush=0.0, ink=INK, ink_w=2.5)
        hp.paint(L, np.array([(600, 178), (764, 172), (772, 222), (600, 228)], float), rgb('#b8ccd4'), rgb('#7a9098'), shade_amt=0.2, tex=0.02,
                 brush=0.0, ink=INK, ink_w=3)
        wing = np.array([(420, 128), (840, 112), (858, 140), (440, 156)], float)
        hp.paint(L, wing, od, hp.darker(od, 0.55), hp.lighter(od, 0.35), shade_amt=0.2, light_amt=0.12, tex=0.06, brush=0.3, ink=INK, ink_w=3.5)
        for (a, b) in (((560, 272), (520, 152)), ((660, 268), (720, 148))):
            hp.stroke(L, [a, b], 5, INK)
        hp.paint(L, star_pts(420, 228, 32), rgb(STAR_WHITE), tex=0.02, brush=0.0, ink=INK, ink_w=1.8)
        hp.soft(L, hp.ellipse(852, 212, 8, 108, 24), rgb('#d8d4c8'), 4, 0.55)   # the spinning propeller
        metal(L, hp.ellipse(850, 212, 14, 22, 16), '#3a3a34', ink_w=2.5)
    sprite('plane', 900, 420, plane)

    def halftrack(L):   # a half-track with a loudspeaker on a mast
        od = rgb(OD)
        metal(L, hp.rrect(70, 470, 540, 580, 52), '#3a3834', ink_w=4)
        for x in (150, 260, 370, 470):
            metal(L, hp.ellipse(x, 528, 40, 40, 24), '#57574a', ink_w=3)
        metal(L, hp.ellipse(820, 520, 62, 62, 32), '#2e2c2a', ink_w=3.5)
        metal(L, hp.ellipse(820, 520, 26, 26, 20), '#57574a', ink_w=2.5)
        body = np.array([(60, 476), (60, 312), (610, 312), (650, 350), (780, 360), (912, 392), (912, 476)], float)
        hp.paint(L, body, od, hp.darker(od, 0.58), hp.lighter(od, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.07, form=0.15, brush=0.35, ink=INK,
                 ink_w=4)
        hp.paint(L, hp.ellipse(820, 470, 96, 46, 24, math.pi, 2 * math.pi), hp.darker(od, 0.8), tex=0.04, brush=0.0, ink=INK, ink_w=3)
        for y in np.arange(410, 470, 14):
            hp.stroke(L, [(890, y), (908, y)], 3, hp.darker(od, 0.45))
        hp.paint(L, star_pts(300, 396, 40), rgb(STAR_WHITE), tex=0.02, brush=0.0, ink=INK, ink_w=2)
        # The loudspeaker: a big cabinet on a mast, its round grille facing us
        hp.stroke(L, [(300, 312), (300, 210)], 16, rgb('#4a4a40'))
        cab = hp.rrect(130, 30, 470, 220, 18)
        metal(L, cab, '#5a5a44', ink_w=4)
        hp.paint(L, hp.ellipse(300, 124, 76, 76, 40), rgb('#2a2a26'), tex=0.05, brush=0.0, ink=INK, ink_w=3.5)
        for r in (60, 44, 28):
            hp.stroke(L, hp.ellipse(300, 124, r, r, 32), 2.5, rgb('#6a6a5a'), closed=True, opacity=0.8)
        metal(L, hp.ellipse(300, 124, 14, 14, 16), '#8a8a7a', ink_w=2)
    sprite('halftrack', 940, 600, halftrack)

    def compressor(L):   # an air compressor on two wheels, with its hose coiled on the side
        od = rgb(OD)
        metal(L, hp.ellipse(90, 252, 40, 40, 24), '#2e2c2a', ink_w=3)
        metal(L, hp.ellipse(270, 252, 40, 40, 24), '#2e2c2a', ink_w=3)
        metal(L, hp.rrect(40, 104, 320, 230, 12), OD, ink_w=3.5)
        metal(L, hp.rrect(60, 40, 300, 110, 34), '#7a7a5a', ink_w=3.5)
        hp.paint(L, hp.ellipse(240, 160, 26, 26, 20), rgb('#f2ece0'), tex=0.0, brush=0.0, ink=INK, ink_w=2.5)
        hp.stroke(L, [(240, 160), (252, 146)], 3, rgb('#c0392f'))
        for k in range(4):
            hp.stroke(L, [(70 + 28 * k, 130), (70 + 28 * k, 210)], 4, hp.darker(od, 0.5))
        for r in (34, 26, 18):
            hp.stroke(L, hp.ellipse(330, 180, r, r * 0.8, 24), 6, rgb('#2a2a26'), closed=True)
    sprite('compressor', 380, 300, compressor)

    def radio_set(L):   # a field radio, front on
        od = rgb('#5e6446')
        metal(L, hp.rrect(20, 50, 420, 316, 12), od, ink_w=4)
        hp.paint(L, hp.rrect(40, 70, 400, 296, 8), hp.darker(od, 0.8), tex=0.04, brush=0.0, ink=INK, ink_w=2.5)
        for (cx, cy) in ((120, 160), (280, 160)):
            hp.paint(L, hp.ellipse(cx, cy, 52, 52, 32), rgb('#efe6c8'), rgb('#c8bc98'), shade_amt=0.15, tex=0.0, brush=0.0, ink=INK, ink_w=3)
            for a in np.linspace(-2.4, -0.7, 9):
                hp.stroke(L, [(cx + 40 * math.cos(a), cy + 40 * math.sin(a)), (cx + 48 * math.cos(a), cy + 48 * math.sin(a))], 2, INK)
            hp.stroke(L, [(cx, cy), (cx + 34 * math.cos(-1.2), cy + 34 * math.sin(-1.2))], 3, rgb('#c0392f'))
        hp.paint(L, hp.rrect(340, 92, 390, 130, 4), rgb('#f2e6a0'), tex=0.0, brush=0.0, ink=INK, ink_w=2)
        for k, x in enumerate((80, 150, 220, 290, 360)):
            metal(L, hp.ellipse(x, 252, 18, 18, 16), '#2e2e2a', ink_w=2)
            hp.stroke(L, [(x, 252), (x + 8, 240 + 3 * k)], 3, rgb('#d8d0b8'))
    sprite('radio', 440, 340, radio_set)

    def scale_prop(L):   # a platform scale with a big round dial (the needle is drawn in edit.py)
        iron = rgb('#4a4c50')
        metal(L, hp.rrect(30, 890, 730, 968, 10), iron, ink_w=4)
        hp.paint(L, hp.rrect(50, 880, 710, 900, 4), hp.lighter(iron, 0.3), tex=0.04, brush=0.0, ink=INK, ink_w=2.5)
        for x in (60, 700):
            metal(L, hp.rrect(x - 26, 960, x + 26, 994, 6), '#2e2e30', ink_w=3)
        metal(L, hp.rrect(340, 340, 420, 892, 12), iron, ink_w=4)
        metal(L, hp.ellipse(380, 230, 196, 196, 64), '#5a1e1a', ink_w=4.5)
        face = rgb('#f4eedc')
        hp.paint(L, hp.ellipse(380, 230, 164, 164, 64), face, rgb('#d8ceb2'), shade_amt=0.12, tex=0.02, brush=0.0, ink=INK, ink_w=3)
        for v in range(0, 301, 10):   # 0-300 lb over three quarters of a turn
            a = math.radians(135 + 270 * v / 300)
            r0 = 128 if v % 50 else 116
            hp.stroke(L, [(380 + r0 * math.cos(a), 230 + r0 * math.sin(a)), (380 + 150 * math.cos(a), 230 + 150 * math.sin(a))],
                      2.5 if v % 50 else 4, INK)
            if v % 50 == 0:
                put_text(L, str(v), OSWALD, 30, '#241a19', 380 + 92 * math.cos(a), 230 + 92 * math.sin(a))
        put_text(L, "LB", OSWALD, 30, '#5a1e1a', 380, 300)
    sprite('scale', 760, 1000, scale_prop)

    def bike(L):   # a black bicycle, side on, facing right
        frame = rgb('#2a2a2c')
        for cx in (110, 420):
            hp.stroke(L, hp.ellipse(cx, 236, 92, 92, 48), 12, rgb('#1a1a1a'), closed=True)
            hp.stroke(L, hp.ellipse(cx, 236, 84, 84, 48), 3, rgb('#8a8a86'), closed=True)
            for a in np.linspace(0, math.pi, 7)[:-1]:
                hp.stroke(L, [(cx + 82 * math.cos(a), 236 + 82 * math.sin(a)), (cx - 82 * math.cos(a), 236 - 82 * math.sin(a))], 1.6,
                          rgb('#a8a8a4'), opacity=0.9)
            metal(L, hp.ellipse(cx, 236, 10, 10, 16), '#8a8a86', ink_w=2)
        rear, bb, seat, head, front = (110, 236), (250, 240), (210, 112), (380, 112), (420, 236)
        for (a, b) in ((rear, bb), (rear, seat), (seat, bb), (seat, head), (bb, head), (head, front)):
            hp.stroke(L, [a, b], 11, INK)
            hp.stroke(L, [a, b], 6, frame)
        hp.paint(L, hp.catmull([(176, 100), (236, 92), (250, 104), (186, 114)], n=6), rgb('#4a3428'), tex=0.03, brush=0.0, ink=INK, ink_w=2.5)
        hp.stroke(L, [(210, 112), (206, 100)], 6, INK)
        hp.stroke(L, hp.quad((380, 112), (372, 70), (330, 74), 10), 8, INK)
        hp.stroke(L, [(320, 72), (342, 74)], 10, rgb('#4a3428'))
        hp.stroke(L, hp.ellipse(250, 240, 24, 24, 24), 4, INK, closed=True)
    sprite('bike', 520, 340, bike)

    def binoculars(L):
        od = rgb('#2e2e2c')
        for cx in (70, 170):
            metal(L, hp.rrect(cx - 44, 22, cx + 44, 118, 18), od, ink_w=3)
            hp.paint(L, hp.ellipse(cx, 70, 30, 30, 24), rgb('#4a6a8a'), rgb('#1a2a3a'), shade_amt=0.3, tex=0.0, brush=0.0, ink=INK, ink_w=2.5)
            hp.stroke(L, hp.quad((cx - 14, 58), (cx - 6, 52), (cx + 4, 54), 8), 4, rgb('#e8f0f8'), opacity=0.8)
        metal(L, hp.rrect(108, 46, 132, 96, 6), '#4a4a46', ink_w=2.5)
    sprite('binoculars', 240, 140, binoculars)

    def easel(L):   # a wooden easel with a blank canvas (edit.py paints a tank on it)
        wood = rgb('#8a5a34')
        for (a, b) in (((90, 980), (230, 60)), ((430, 980), (290, 60)), ((260, 990), (260, 120))):
            d = np.array(b, float) - a
            n = np.array((-d[1], d[0])) / np.linalg.norm(d) * 14
            hp.paint(L, np.array([np.array(a) + n, np.array(a) - n, np.array(b) - n, np.array(b) + n]), wood, hp.darker(wood, 0.6),
                     hp.lighter(wood, 0.35), shade_amt=0.25, light_amt=0.15, tex=0.04, ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(50, 640, 470, 672, 6), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.35), shade_amt=0.25, light_amt=0.15, ink=INK,
                 ink_w=3)
        sheet = rgb('#f6f1e3')
        hp.paint(L, hp.rrect(70, 250, 450, 640, 4), sheet, rgb('#d6ccb2'), rgb('#ffffff'), shade_amt=0.06, light_amt=0.04, tex=0.03, brush=0.15,
                 ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(220, 226, 300, 262, 6), rgb('#8a8f96'), rgb('#4a4f56'), shade_amt=0.25, ink=INK, ink_w=2.5)
    sprite('easel', 520, 1000, easel)

    def palette(L):
        wood = rgb('#c8a070')
        pal = hp.catmull([(30, 120), (60, 40), (170, 20), (260, 70), (250, 160), (170, 190), (110, 150), (60, 180)], n=8)
        hp.paint(L, pal, wood, hp.darker(wood, 0.7), hp.lighter(wood, 0.3), shade_amt=0.2, light_amt=0.1, tex=0.04, brush=0.3, ink=INK, ink_w=3)
        hp.paint(L, hp.ellipse(100, 112, 18, 14, 16), rgb('#2a1a10'), tex=0.0, brush=0.0, ink=INK, ink_w=2)
        for (x, y, c) in ((90, 60, '#6a6a3c'), (150, 48, '#f2efe4'), (205, 75, '#8a5a34'), (225, 125, '#2e2e2c'), (175, 150, '#5f8a3e')):
            hp.paint(L, hp.ellipse(x, y, 20, 15, 16), rgb(c), hp.darker(rgb(c), 0.7), shade_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=2)
    sprite('palette', 280, 210, palette)

    def medal(L):   # a gold medal: a star in a laurel wreath, no lettering
        gold = rgb('#d8ae48')
        hp.paint(L, hp.ellipse(220, 220, 196, 196, 72), hp.darker(gold, 0.8), hp.darker(gold, 0.5), hp.lighter(gold, 0.4), shade_amt=0.25,
                 light_amt=0.2, tex=0.03, form=0.3, brush=0.2, ink=INK, ink_w=4.5)
        hp.paint(L, hp.ellipse(220, 220, 168, 168, 72), gold, hp.darker(gold, 0.6), hp.lighter(gold, 0.5), shade_amt=0.2, light_amt=0.2, tex=0.03,
                 form=0.3, brush=0.2, ink=INK, ink_w=3)
        for side in (-1, 1):
            for k in range(9):
                a = math.pi / 2 + side * (0.35 + k * 0.26)
                x, y = 220 + 130 * math.cos(a), 220 + 130 * math.sin(a)
                hp.paint(L, hp.ellipse(x, y, 22, 10, 16, rot=a + math.pi / 2 + side * 0.5), hp.lighter(gold, 0.15), hp.darker(gold, 0.55),
                         shade_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=1.8)
        hp.paint(L, star_pts(220, 214, 92), hp.lighter(gold, 0.2), hp.darker(gold, 0.55), hp.lighter(gold, 0.6), shade_amt=0.25, light_amt=0.2,
                 tex=0.0, form=0.3, brush=0.0, ink=INK, ink_w=3)
        hp.stroke(L, hp.quad((110, 120), (160, 70), (230, 60), 16), 10, rgb('#fff6d0'), taper=0.5, opacity=0.6)
    sprite('medal', 440, 440, medal)

    def calendar(L):   # a wall calendar; edit.py writes the year in the space at the top
        paper = rgb('#f6f2e6')
        hp.paint(L, hp.rrect(20, 40, 400, 540, 6), paper, rgb('#d6cdb6'), shade_amt=0.08, tex=0.03, brush=0.15, ink=INK, ink_w=3.5)
        hp.paint(L, hp.rrect(20, 40, 400, 100, 6), rgb('#b8342c'), tex=0.03, brush=0.0, ink=INK, ink_w=3)
        for x in np.arange(60, 380, 40):
            hp.stroke(L, hp.ellipse(x, 40, 9, 14, 16), 4, rgb('#4a4a4a'), closed=True)
        for i in range(5):
            for j in range(7):
                x0, y0 = 46 + j * 48, 330 + i * 40
                hp.stroke(L, hp.rrect(x0, y0, x0 + 40, y0 + 32, 2), 1.6, rgb('#8a8070'), closed=True, opacity=0.7)
    sprite('calendar', 420, 560, calendar)

    def frame(L):   # a picture frame; edit.py puts the young soldier's photo inside
        wood = rgb('#6a4a2a')
        hp.paint(L, hp.rrect(10, 10, 350, 430, 8), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.35), shade_amt=0.25, light_amt=0.15, tex=0.05,
                 brush=0.3, ink=INK, ink_w=4)
        hp.paint(L, hp.rrect(46, 46, 314, 394, 4), rgb('#cdb48a'), rgb('#9a8058'), shade_amt=0.25, tex=0.05, brush=0.3, ink=INK, ink_w=3)
    sprite('frame', 360, 440, frame)

    def folder(L):   # the unit's file (as in projects/mincemeat, with its own label)
        manila = rgb('#d8b878')
        hp.paint(L, hp.rrect(20, 60, 580, 430, 10), hp.darker(manila, 0.9), ink=INK, ink_w=3.5)
        hp.paint(L, np.array([(20, 60), (200, 60), (230, 30), (420, 30), (450, 60)], float), hp.darker(manila, 0.85), ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(30, 80, 570, 420, 8), manila, hp.darker(manila, 0.75), hp.lighter(manila, 0.2), shade_amt=0.12, light_amt=0.08, tex=0.05,
                 ink=INK, ink_w=3.5)
        box(L, 120, 150, 480, 240, '#f4efe2', r=3, ink_w=2.5)
        put_text(L, "23RD HQ\nSPECIAL TROOPS", TYPE, 32, '#2a2018', 300, 196, spacing=4)
    sprite('folder', 600, 440, folder)
    print(f'props {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    which = sys.argv[1:] or ['shared', 'field', 'night', 'camp', 'warmap', 'aerial', 'radio', 'home', 'capitol', 'props']
    for name in which:
        if name.startswith("props="):
            props(set(name[6:].split(",")))
        else:
            globals()[name]()
