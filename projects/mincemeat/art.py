"""Paints the sets and props for "A dead man fooled Hitler" (Operation Mincemeat, Zaxfacts) with lib/handpaint.py, in
the painted-stickman style (projects/plant-fact/STYLE.md): a London intelligence office in 1943, a map room, the
night sea off Spain, the coast at Huelva in the morning and the cemetery there; and the props: a Mediterranean map,
a submarine, a tank (no insignia), an identity card, a portrait and a small photo, a love letter, a jeweller's
receipt, the secret letter, a briefcase, a headstone, a lightbulb, a camera, a rowboat and the operation's folder.
The TOP SECRET stamp and the envelope come from projects/eiffel-con.

Sets are 1296x2304 and saved ungraded (edit.py composites the characters and grades every frame). Backgrounds are
16-bit RGB PNGs; layers in front of the characters and the props are 16-bit RGBA PNGs (straight alpha). Props are
saved at twice their design size.

Usage: python art.py [office] [warroom] [sea] [coast] [cemetery] [shared] [props] [props=name,name]   (none: all)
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


# ---------- helpers (as in projects/emu-war/art.py) ----------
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
    box = d0.multiline_textbbox((0, 0), text, font=f, stroke_width=int(stroke * SS), spacing=spacing, align=align)
    w, h = int(math.ceil(box[2] - box[0])) + 8, int(math.ceil(box[3] - box[1])) + 8
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).multiline_text((4 - box[0], 4 - box[1]), text, font=f, fill=color, stroke_width=int(stroke * SS),
                                       stroke_fill=stroke_color, spacing=spacing, align=align)
    if rot:
        img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
    return np.asarray(img).astype(np.float32) / 255


def put_text(L, text, name, size, color, cx, cy, opacity=1.0, **kw):
    img = text_img(text, name, size, color, **kw)
    hp.image(L, img, cx - img.shape[1] / SS / 2, cy - img.shape[0] / SS / 2, opacity)


def put_text_left(L, text, name, size, color, x, cy, opacity=1.0, **kw):
    img = text_img(text, name, size, color, align='left', **kw)
    hp.image(L, img, x, cy - img.shape[0] / SS / 2, opacity)


def glow(L, x, y, rx, ry, col, blur, opacity=1.0):
    hp.soft(L, hp.ellipse(x, y, rx, ry, 48), rgb(col) if isinstance(col, str) else col, blur, opacity)


def box(L, x0, y0, x1, y1, base, r=6, ink_w=3.0, **kw):
    base = rgb(base) if isinstance(base, str) else base
    hp.paint(L, hp.rrect(x0, y0, x1, y1, r), base, hp.darker(base, 0.7, 0.08), hp.lighter(base, 0.25), ink=INK, ink_w=ink_w, **kw)


def lines(L, x0, x1, y0, n, gap, width=2.5, col='#55504a', seed=0, opacity=0.7):
    """Rows of handwriting or typing: wavy grey strokes of varying length."""
    rng = np.random.default_rng(seed)
    for k in range(n):
        xe = x1 - rng.uniform(0, 0.35) * (x1 - x0) if k < n - 1 else x0 + 0.5 * (x1 - x0)
        xs = np.linspace(x0, xe, 24)
        ys = y0 + k * gap + 2 * np.sin(xs / 9 + k)
        hp.stroke(L, np.stack((xs, ys), 1), width, rgb(col), opacity=opacity)


# ---------- the Mediterranean (lon, lat), drawn as a simple old chart ----------
MAP_W, MAP_H = 1200, 900
LON0, LON1, LAT0, LAT1 = -6.0, 28.0, 30.0, 46.0


def lonlat(lon, lat, w=MAP_W, h=MAP_H):
    """Map design pixels for a longitude and latitude."""
    return ((lon - LON0) / (LON1 - LON0) * w, (LAT1 - lat) / (LAT1 - LAT0) * h)


EUROPE = [(-6, 46), (-6, 36.6), (-5.4, 36.1), (-4.4, 36.7), (-2.1, 36.7), (-1.6, 37.4), (-0.7, 37.6), (0.2, 38.7), (-0.3, 39.4), (0.9, 40.8),
          (3.2, 41.9), (3.1, 42.5), (3.9, 43.5), (4.8, 43.4), (6.2, 43.1), (7.5, 43.8), (8.5, 44.4), (9.8, 44.1), (10.5, 42.9), (11.2, 42.4),
          (12.5, 41.4), (13.9, 40.9), (14.4, 40.6), (15.6, 40.0), (15.9, 39.0), (15.7, 38.0), (16.1, 38.0), (16.6, 38.5), (17.1, 39.0),
          (16.6, 39.7), (17.2, 40.4), (18.5, 40.1), (18.0, 40.7), (16.9, 41.2), (15.9, 41.6), (14.2, 42.4), (13.6, 43.6), (12.3, 44.3),
          (12.5, 45.4), (13.6, 45.7), (14.5, 45.2), (15.2, 44.2), (16.4, 43.5), (18.0, 42.6), (19.0, 42.0), (19.4, 41.0), (19.3, 40.4),
          (20.2, 39.6), (20.7, 38.8), (21.1, 38.3), (21.3, 37.6), (21.7, 36.8), (22.4, 36.4), (23.2, 36.4), (23.0, 37.5), (23.9, 37.9),
          (24.0, 38.3), (22.9, 38.9), (23.3, 39.4), (22.6, 40.4), (23.7, 40.2), (24.4, 40.9), (26.0, 40.8), (26.6, 41.0), (28, 41.0), (28, 46)]
AFRICA = [(-6, 30), (-6, 35.8), (-5.3, 35.9), (-2.0, 35.1), (1.0, 36.5), (3.0, 36.8), (6.0, 37.0), (8.6, 36.9), (9.8, 37.3), (11.1, 37.1),
          (10.6, 36.4), (11.1, 35.2), (10.1, 34.2), (11.2, 33.3), (12.5, 32.8), (15.2, 32.4), (17.5, 31.0), (19.9, 30.9), (20.1, 32.1),
          (22.5, 32.8), (25.0, 31.7), (28, 31.2), (28, 30)]
ISLANDS = {
    'sicily': [(12.4, 38.1), (13.4, 38.2), (15.6, 38.3), (15.1, 37.1), (15.1, 36.7), (14.4, 36.8), (12.6, 37.6)],
    'sardinia': [(8.4, 41.2), (9.6, 41.1), (9.8, 40.0), (9.6, 39.1), (8.9, 38.9), (8.4, 39.1), (8.4, 40.4)],
    'corsica': [(9.4, 43.0), (9.6, 42.2), (9.2, 41.4), (8.6, 41.7), (8.6, 42.6)],
    'crete': [(23.5, 35.6), (25.0, 35.4), (26.3, 35.3), (26.2, 35.0), (24.5, 34.95), (23.5, 35.3)],
}


def paint_map(L, x0, y0, w, h, ink_w=3.0, sea=('#7fb0b8', '#5c8f9c'), land='#e6d6ad'):
    """The Mediterranean from Spain to Greece in the box (x0, y0, w, h)."""
    def P(pts):
        return np.array([(x0 + px, y0 + py) for px, py in (lonlat(lon, lat, w, h) for lon, lat in pts)], float)
    gradient(L, x0, y0, x0 + w, y0 + h, [(0, sea[0]), (1, sea[1])])
    hp.brush_over(L, hp.rrect(x0, y0, x0 + w, y0 + h, 0), 0.3, 60, angle=0.3, seed=3, warm="#e8f4f0", cool="#2a5a6a")
    landc = rgb(land)
    for poly in [EUROPE, AFRICA] + list(ISLANDS.values()):
        q = P(poly)
        hp.paint(L, q, landc, hp.darker(landc, 0.82), hp.lighter(landc, 0.2), shade_amt=0.08, light_amt=0.05, tex=0.05, brush=0.35,
                 ink=INK, ink_w=ink_w)
    # A faint old-chart grid
    for lon in range(-5, 28, 5):
        x = x0 + lonlat(lon, 0, w, h)[0]
        hp.stroke(L, [(x, y0), (x, y0 + h)], 1.2, rgb('#3a4a50'), opacity=0.18)
    for lat in range(32, 46, 4):
        y = y0 + lonlat(0, lat, w, h)[1]
        hp.stroke(L, [(x0, y), (x0 + w, y)], 1.2, rgb('#3a4a50'), opacity=0.18)


# ---------- the London office (1943) ----------
# Two intelligence officers stand behind the desk; office_fg is the desk's front. The desk top is at OFFICE_DESK.
OFFICE_DESK = 1480


def office():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=301, light=LIGHT)
    L = cv.layer(blur=1.0, brush=0.3)
    gradient(L, 0, 0, PW, PH, [(0, '#5d6a5c'), (0.6, '#4c574b'), (1, '#3c443a')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1500, 0), 0.35, 90, angle=math.pi / 2, seed=4, warm="#9aa88a", cool="#232b22")
    box(L, -10, 1180, PW + 10, 1230, '#6b5236', r=2)                                     # dado rail
    gradient(L, 0, 1230, PW, PH, [(0, '#5a4430'), (1, '#3e2e20')])                       # panelling
    for x in np.arange(40, PW, 300):
        box(L, x, 1270, x + 240, 1440, '#634a33', r=4, ink_w=2.0)
    # The window: blackout curtains drawn back on a London night, rooftops and two searchlights
    wx0, wy0, wx1, wy1 = 760, 300, 1180, 900
    gradient(L, wx0, wy0, wx1, wy1, [(0, '#0b1230'), (1, '#24305a')])
    La = cv.layer(mode="add")
    for (bx, ang) in ((860, -0.35), (1080, 0.25)):
        beam = np.array([(bx - 8, wy1), (bx + 8, wy1), (bx + 8 + 700 * math.sin(ang) + 60, wy0 - 200), (bx - 8 + 700 * math.sin(ang) - 60, wy0 - 200)])
        hp.soft(La, beam, (0.35, 0.38, 0.45), 18, 0.8)
    L2 = cv.layer(blur=0.6, brush=0.3)
    roofs = [(wx0, wy1), (wx0, 760), (820, 760), (820, 720), (880, 720), (880, 780), (960, 780), (960, 700), (1000, 680), (1040, 700),
             (1040, 770), (1110, 770), (1110, 730), (wx1, 730), (wx1, wy1)]
    hp.paint(L2, np.array(roofs, float), rgb('#090c18'), tex=0.0, brush=0.0)
    hp.paint(L2, hp.rrect(990, 560, 1010, 700, 2), rgb('#090c18'), tex=0.0, brush=0.0)   # a chimney stack
    for k, (x0_, x1_) in enumerate(((wx0 - 90, wx0 + 20), (wx1 - 20, wx1 + 90))):   # blackout curtains, drawn back
        c = rgb('#33402e')
        drape = np.array([(x0_, wy0 - 50), (x1_, wy0 - 50), (x1_, wy1 + 90), (x0_, wy1 + 90)], float)
        hp.paint(L2, drape, c, hp.darker(c, 0.55), hp.lighter(c, 0.25), shade_amt=0.25, tex=0.05, brush=0.4, brush_dir=math.pi / 2, ink=INK, ink_w=3)
        for x in np.linspace(x0_ + 22, x1_ - 22, 4):
            hp.stroke(L2, [(x, wy0 - 40), (x + 4, wy1 + 80)], 5, hp.darker(c, 0.55), opacity=0.7)
        hp.stroke(L2, [(x0_ - 4, wy1 - 60), (x1_ + 4, wy1 - 50)], 12, rgb('#b8954a'))   # tie-back
    hp.stroke(L2, [(wx0 - 110, wy0 - 52), (wx1 + 110, wy0 - 52)], 12, rgb('#b8954a'))     # curtain rod
    box(L2, wx0, wy0, wx1, wy1, '#4a3a2a', r=2, ink_w=4, tex=0.0, opacity=0.0)
    hp.stroke(L2, hp.rrect(wx0, wy0, wx1, wy1, 2), 12, rgb('#4a3a2a'), closed=True)
    hp.stroke(L2, [((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], 8, rgb('#4a3a2a'))
    hp.stroke(L2, [(wx0, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)], 8, rgb('#4a3a2a'))
    # The wall map of the Mediterranean in a frame, with pins
    mx, my, mw, mh = 70, 330, 600, 450
    box(L2, mx - 22, my - 22, mx + mw + 22, my + mh + 22, '#6b4a2e', r=4, ink_w=4)
    paint_map(L2, mx, my, mw, mh, ink_w=2.0)
    for lon, lat, col in ((14.0, 37.6, '#c0392b'), (22.0, 38.0, '#2a5aa8'), (9.0, 40.0, '#2a5aa8')):
        px, py = lonlat(lon, lat, mw, mh)
        hp.paint(L2, hp.ellipse(mx + px, my + py, 9, 9, 16), rgb(col), ink=INK, ink_w=2)
    # A filing cabinet and a clock
    box(L2, 1060, 1000, 1240, 1480, '#6e7468', r=6, ink_w=3.5)
    for y in (1040, 1190, 1340):
        box(L2, 1080, y, 1220, y + 120, '#7c8276', r=4, ink_w=2.5)
        box(L2, 1130, y + 50, 1170, y + 64, '#c8b070', r=3, ink_w=2)
    hp.paint(L2, hp.ellipse(420, 1000, 70, 70, 40), rgb('#f2ead6'), ink=INK, ink_w=4)
    hp.stroke(L2, [(420, 1000), (420, 950)], 6, INK)
    hp.stroke(L2, [(420, 1000), (455, 1012)], 6, INK)
    La2 = cv.layer(mode="add")
    glow(La2, 640, 1500, 600, 360, (0.16, 0.12, 0.05), 160)
    bg = hp.finish(cv, bg="#4c574b", grade=False, as_float=True, bloom=0.12)
    save_rgb('office_bg.png', bg)
    # The desk in front: a wide wooden desk with a typewriter, a lamp, a telephone and papers
    cf = hp.Canvas(PW, PH, seed=302, light=LIGHT)
    Ld = cf.layer(brush=0.35)
    wood = rgb('#6e4a2c')
    hp.paint(Ld, hp.rrect(-20, OFFICE_DESK, PW + 20, OFFICE_DESK + 60, 6), hp.lighter(wood, 0.15), hp.darker(wood, 0.6), shade_amt=0.15,
             tex=0.05, brush=0.4, brush_dir=0.0, ink=INK, ink_w=4)
    hp.paint(Ld, np.array([(-20, OFFICE_DESK + 60), (PW + 20, OFFICE_DESK + 60), (PW + 20, PH + 10), (-20, PH + 10)], float), wood,
             hp.darker(wood, 0.55), shade_amt=0.2, tex=0.05, brush=0.45, brush_dir=0.0, ink=INK, ink_w=4)
    for (x0_, x1_) in ((60, 560), (740, 1240)):
        box(Ld, x0_, OFFICE_DESK + 130, x1_, OFFICE_DESK + 420, '#5e3e24', r=6, ink_w=3)
        box(Ld, (x0_ + x1_) / 2 - 60, OFFICE_DESK + 260, (x0_ + x1_) / 2 + 60, OFFICE_DESK + 285, '#c8a860', r=4, ink_w=2.5)
    # Typewriter (left)
    box(Ld, 90, OFFICE_DESK - 120, 330, OFFICE_DESK + 4, '#2e2e34', r=12, ink_w=4)
    for k in range(3):
        for j in range(8):
            hp.paint(Ld, hp.ellipse(115 + 28 * j + 8 * k, OFFICE_DESK - 70 + 26 * k, 10, 9, 12), rgb('#e8e2d2'), ink=INK, ink_w=1.5)
    box(Ld, 120, OFFICE_DESK - 230, 300, OFFICE_DESK - 116, '#f4efe2', r=3, ink_w=3)
    lines(Ld, 135, 285, OFFICE_DESK - 205, 4, 22, width=2, col='#6a6458', seed=3)
    # Lamp (right) with a green shade, and a candlestick telephone
    hp.stroke(Ld, [(1080, OFFICE_DESK), (1080, OFFICE_DESK - 200)], 10, rgb('#b8954a'))
    hp.paint(Ld, hp.ellipse(1080, OFFICE_DESK - 6, 70, 16, 24), rgb('#b8954a'), ink=INK, ink_w=3)
    shade = np.array([(990, OFFICE_DESK - 200), (1170, OFFICE_DESK - 200), (1140, OFFICE_DESK - 270), (1020, OFFICE_DESK - 270)], float)
    hp.paint(Ld, shade, rgb('#2e6a46'), hp.darker(rgb('#2e6a46'), 0.6), rgb('#6ab08a'), shade_amt=0.2, light_amt=0.2, ink=INK, ink_w=3.5)
    hp.stroke(Ld, [(880, OFFICE_DESK), (880, OFFICE_DESK - 150)], 9, INK)
    hp.paint(Ld, hp.ellipse(880, OFFICE_DESK - 6, 50, 12, 20), rgb('#1e1e22'), ink=INK, ink_w=2.5)
    hp.paint(Ld, hp.ellipse(880, OFFICE_DESK - 160, 26, 30, 20), rgb('#1e1e22'), ink=INK, ink_w=2.5)
    hp.stroke(Ld, [(860, OFFICE_DESK - 120), (820, OFFICE_DESK - 90)], 6, INK)
    hp.paint(Ld, hp.ellipse(812, OFFICE_DESK - 84, 18, 26, 16, rot=0.6), rgb('#1e1e22'), ink=INK, ink_w=2.5)
    for k, (x, ang) in enumerate(((520, -0.08), (600, 0.06))):
        page = hp.rot(hp.rrect(x - 90, OFFICE_DESK - 14, x + 90, OFFICE_DESK + 6, 2), ang, (x, OFFICE_DESK))
        hp.paint(Ld, page, rgb('#f2ecdc'), ink=INK, ink_w=2)
    La3 = cf.layer(mode="add")
    glow(La3, 1080, OFFICE_DESK - 120, 260, 180, (0.22, 0.18, 0.08), 70)
    save_rgba('office_fg.png', layers_rgba(cf))
    print(f'office {time.time() - t0:.0f}s', flush=True)


# ---------- the map room ----------
# A big map of the Mediterranean on the wall and the edge of a map table in front (warroom_fg); the table top is at
# WAR_TABLE.
WAR_TABLE = 1560


def warroom():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=311, light=LIGHT)
    L = cv.layer(blur=1.0, brush=0.3)
    gradient(L, 0, 0, PW, PH, [(0, '#58585c'), (0.55, '#48484c'), (1, '#2e2e32')])
    hp.brush_over(L, hp.rrect(0, 0, PW, PH, 0), 0.32, 100, angle=0.0, seed=7, warm="#8a8a86", cool="#1c1c22")
    for y in np.arange(120, 1500, 150):   # big stone blocks
        off = 0 if (y // 150) % 2 else 160
        hp.stroke(L, [(0, y), (PW, y)], 3, rgb('#2a2a2e'), opacity=0.5)
        for x in np.arange(off, PW, 320):
            hp.stroke(L, [(x, y), (x, y + 150)], 3, rgb('#2a2a2e'), opacity=0.5)
    L2 = cv.layer(blur=0.6, brush=0.3)
    mx, my, mw, mh = 100, 300, 1096, 822
    box(L2, mx - 30, my - 30, mx + mw + 30, my + mh + 30, '#3a2a1e', r=4, ink_w=4)
    paint_map(L2, mx, my, mw, mh, ink_w=2.5, sea=('#6f9aa2', '#4f7a86'), land='#d8c79c')
    # Two heavy curtains at the sides
    for k, (x0_, x1_) in enumerate(((-30, 110), (PW - 110, PW + 30))):
        c = rgb('#6a1f22')
        hp.paint(L2, np.array([(x0_, -10), (x1_, -10), (x1_, 1620), (x0_, 1620)], float), c, hp.darker(c, 0.5), hp.lighter(c, 0.25), shade_amt=0.3,
                 light_amt=0.1, tex=0.05, brush=0.45, brush_dir=math.pi / 2, ink=INK, ink_w=3)
        for x in np.linspace(x0_ + 25, x1_ - 25, 3):
            hp.stroke(L2, [(x, 0), (x + 6, 1600)], 6, hp.darker(c, 0.6), opacity=0.6)
    gradient(L2, 0, 1520, PW, PH, [(0, '#3a3430'), (1, '#24201c')])
    La = cv.layer(mode="add")
    glow(La, 648, 700, 700, 520, (0.14, 0.12, 0.08), 200)
    bg = hp.finish(cv, bg="#48484c", grade=False, as_float=True, bloom=0.1)
    save_rgb('warroom_bg.png', bg)
    cf = hp.Canvas(PW, PH, seed=312, light=LIGHT)
    Lt = cf.layer(brush=0.35)
    wood = rgb('#4e3624')
    hp.paint(Lt, np.array([(-20, WAR_TABLE), (PW + 20, WAR_TABLE), (PW + 20, WAR_TABLE + 70), (-20, WAR_TABLE + 70)], float),
             hp.lighter(wood, 0.2), hp.darker(wood, 0.6), shade_amt=0.15, tex=0.05, brush=0.4, brush_dir=0.0, ink=INK, ink_w=4)
    hp.paint(Lt, np.array([(-20, WAR_TABLE + 70), (PW + 20, WAR_TABLE + 70), (PW + 20, PH + 10), (-20, PH + 10)], float), wood,
             hp.darker(wood, 0.55), shade_amt=0.2, tex=0.05, brush=0.45, brush_dir=0.0, ink=INK, ink_w=4)
    # A map spread on the table, seen at a low angle
    tm = np.array([(120, WAR_TABLE - 10), (1176, WAR_TABLE - 10), (1230, WAR_TABLE + 40), (66, WAR_TABLE + 40)], float)
    hp.paint(Lt, tm, rgb('#e6d6ad'), hp.darker(rgb('#e6d6ad'), 0.8), shade_amt=0.1, tex=0.05, ink=INK, ink_w=2.5)
    save_rgba('warroom_fg.png', layers_rgba(cf))
    print(f'warroom {time.time() - t0:.0f}s', flush=True)


# ---------- the night sea off Huelva ----------
SEA_HORIZON = 1180


def sea():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=321, light=(0.4, -0.9))
    L = cv.layer(blur=1.2, brush=0.25)
    gradient(L, 0, 0, PW, SEA_HORIZON + 20, [(0, '#060a1c'), (0.7, '#13204a'), (1, '#24346a')])
    rng = np.random.default_rng(5)
    for _ in range(90):
        x, y = rng.uniform(0, PW), rng.uniform(0, SEA_HORIZON - 150)
        r = rng.uniform(1.2, 3.2)
        hp.paint(L, hp.ellipse(x, y, r, r, 8), rgb('#f4f2e6'), tex=0.0, form=0.0, brush=0.0, opacity=rng.uniform(0.4, 0.95))
    La = cv.layer(mode="add")
    glow(La, 980, 420, 220, 220, (0.3, 0.3, 0.26), 90)
    L1 = cv.layer(blur=0.4, brush=0.2)
    hp.paint(L1, hp.ellipse(980, 420, 70, 70, 48), rgb('#f6f0d6'), rgb('#cfc4a0'), shade_amt=0.15, tex=0.03, brush=0.1)
    # The Spanish coast, low and dark, with a few lights
    Lc = cv.layer(blur=1.4, brush=0.2)
    xs = np.linspace(0, PW, 40)
    coast = np.vstack((np.stack((xs, SEA_HORIZON - 30 - 18 * np.sin(xs / 140) - 30 * (xs > 700) * np.sin((xs - 700) / 300)), 1),
                       [(PW, SEA_HORIZON + 10), (0, SEA_HORIZON + 10)]))
    hp.paint(Lc, coast, rgb('#0d1226'), tex=0.0, brush=0.0)
    for x in (220, 260, 420, 790, 820, 1040, 1100):
        hp.paint(Lc, hp.ellipse(x, SEA_HORIZON - 22 + (x % 7), 3, 3, 8), rgb('#ffd88a'), tex=0.0, form=0.0, brush=0.0)
    # The sea: dark water, the moon's path and wave lines
    Ls = cv.layer(brush=0.3)
    gradient(Ls, 0, SEA_HORIZON, PW, PH, [(0, '#1a2c50'), (0.5, '#132240'), (1, '#0a1428')])
    hp.brush_over(Ls, np.array([(0, SEA_HORIZON), (PW, SEA_HORIZON), (PW, PH), (0, PH)], float), 0.3, 80, angle=0.0, seed=8,
                  warm="#40608a", cool="#04081a")
    for k in range(70):
        y = SEA_HORIZON + 12 + (k / 70) ** 1.6 * (PH - SEA_HORIZON)
        w = 20 + 120 * (y - SEA_HORIZON) / (PH - SEA_HORIZON)
        x = 980 + rng.normal(0, 40 + 120 * (y - SEA_HORIZON) / (PH - SEA_HORIZON))
        hp.stroke(Ls, [(x - w, y), (x + w, y)], 2 + 4 * (y - SEA_HORIZON) / (PH - SEA_HORIZON), rgb('#d8d6c0'), opacity=0.5, taper=0.4)
    for k in range(60):
        y = SEA_HORIZON + 20 + rng.uniform(0, 1) ** 1.4 * (PH - SEA_HORIZON - 20)
        s = 0.3 + 1.5 * (y - SEA_HORIZON) / (PH - SEA_HORIZON)
        x = rng.uniform(0, PW)
        hp.stroke(Ls, hp.quad((x - 40 * s, y), (x, y - 10 * s), (x + 40 * s, y), 12), 2.5 * s, rgb('#6a8ab0'), opacity=0.45)
    bg = hp.finish(cv, bg="#13204a", grade=False, as_float=True, bloom=0.2)
    save_rgb('sea_bg.png', bg)
    print(f'sea {time.time() - t0:.0f}s', flush=True)


# ---------- the coast at Huelva in the morning ----------
COAST_HORIZON, BEACH_Y = 1100, 1720   # the sea meets the sand at BEACH_Y


def coast():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=331, light=LIGHT)
    L = cv.layer(blur=1.2, brush=0.3)
    gradient(L, 0, 0, PW, COAST_HORIZON + 20, [(0, '#8ab8d8'), (0.6, '#c6dce6'), (1, '#f6dcb0')])
    hp.brush_over(L, hp.rrect(0, 0, PW, COAST_HORIZON, 0), 0.3, 120, angle=0.05, seed=3, warm="#fff1d2", cool="#4a6a8a")
    La = cv.layer(mode="add")
    glow(La, 300, COAST_HORIZON - 80, 380, 200, (0.3, 0.2, 0.08), 120)
    for (x, y, rx) in ((900, 380, 200), (300, 520, 160)):
        hp.soft(L, hp.ellipse(x, y, rx, 40, 40), rgb('#fff6e6'), 18, 0.7)
    Ls = cv.layer(brush=0.3)
    gradient(Ls, 0, COAST_HORIZON, PW, BEACH_Y + 40, [(0, '#5d8ea0'), (1, '#7ab0b4')])
    hp.brush_over(Ls, np.array([(0, COAST_HORIZON), (PW, COAST_HORIZON), (PW, BEACH_Y), (0, BEACH_Y)], float), 0.3, 80, angle=0.0, seed=9,
                  warm="#d8f0f0", cool="#2a5060")
    rng = np.random.default_rng(6)
    for k in range(40):
        y = COAST_HORIZON + 15 + rng.uniform(0, 1) ** 1.3 * (BEACH_Y - COAST_HORIZON - 30)
        s = 0.3 + 1.2 * (y - COAST_HORIZON) / (BEACH_Y - COAST_HORIZON)
        x = rng.uniform(0, PW)
        hp.stroke(Ls, hp.quad((x - 40 * s, y), (x, y - 8 * s), (x + 40 * s, y), 12), 2.5 * s, rgb('#e8f6f4'), opacity=0.5)
    # Two distant fishing boats
    for (x, sc) in ((200, 0.5), (1050, 0.4)):
        y = COAST_HORIZON + 12
        hull = np.array([(x - 60 * sc, y - 10 * sc), (x + 60 * sc, y - 10 * sc), (x + 40 * sc, y + 12 * sc), (x - 40 * sc, y + 12 * sc)], float)
        hp.paint(Ls, hull, rgb('#6a4a32'), ink=INK, ink_w=1.5)
        hp.stroke(Ls, [(x, y - 10 * sc), (x, y - 90 * sc)], 3, INK)
        hp.paint(Ls, np.array([(x + 2, y - 88 * sc), (x + 2, y - 20 * sc), (x + 50 * sc, y - 24 * sc)], float), rgb('#f2ead6'), ink=INK, ink_w=1.5)
    # The beach: wet sand at the waterline, dry sand below
    Lb = cv.layer(brush=0.35)
    xs = np.linspace(0, PW, 40)
    edge = BEACH_Y + 14 * np.sin(xs / 110)
    sand = np.vstack((np.stack((xs, edge), 1), [(PW, PH), (0, PH)]))
    gradient(Lb, 0, BEACH_Y - 20, PW, PH, [(0, '#c9a77a'), (0.2, '#e2c898'), (1, '#d6b480')], poly=sand)
    hp.brush_over(Lb, sand, 0.3, 70, angle=0.0, seed=12, warm="#fff0d0", cool="#7a5a30")
    hp.stroke(Lb, np.stack((xs, edge + 4), 1), 10, rgb('#f6f2e6'), opacity=0.75)
    for k in range(40):   # pebbles and shells
        x, y = rng.uniform(0, PW), rng.uniform(BEACH_Y + 60, PH)
        hp.paint(Lb, hp.ellipse(x, y, rng.uniform(4, 9), rng.uniform(3, 6), 10), rgb(['#a88a66', '#f0e6d6', '#8a7a6a'][k % 3]), tex=0.0, brush=0.0,
                 ink=INK, ink_w=1.2)
    bg = hp.finish(cv, bg="#c6dce6", grade=False, as_float=True, bloom=0.12)
    save_rgb('coast_bg.png', bg)
    print(f'coast {time.time() - t0:.0f}s', flush=True)


# ---------- the cemetery at Huelva ----------
CEM_GROUND = 1700


def cemetery():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=341, light=LIGHT)
    L = cv.layer(blur=1.2, brush=0.3)
    gradient(L, 0, 0, PW, 1100, [(0, '#7aa8d0'), (1, '#d8e6ea')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1100, 0), 0.3, 120, angle=0.05, seed=4, warm="#fff1d2", cool="#4a6a8a")
    # A whitewashed wall of niches, with a tiled cap
    Lw = cv.layer(blur=0.6, brush=0.3)
    wall = rgb('#efe8da')
    hp.paint(Lw, np.array([(-20, 760), (PW + 20, 760), (PW + 20, 1480), (-20, 1480)], float), wall, hp.darker(wall, 0.8), hp.lighter(wall, 0.1),
             shade_amt=0.12, tex=0.05, brush=0.35, brush_dir=0.0, ink=INK, ink_w=3)
    hp.paint(Lw, np.array([(-30, 720), (PW + 30, 720), (PW + 30, 772), (-30, 772)], float), rgb('#b8643a'), hp.darker(rgb('#b8643a'), 0.6),
             shade_amt=0.2, tex=0.05, ink=INK, ink_w=3)
    for row in range(3):
        for col in range(6):
            x0_, y0_ = 40 + col * 210, 820 + row * 210
            box(Lw, x0_, y0_, x0_ + 170, y0_ + 170, '#e2dccc', r=4, ink_w=2.5)
            hp.stroke(Lw, [(x0_ + 60, y0_ + 60), (x0_ + 110, y0_ + 60)], 3, rgb('#8a8478'), opacity=0.6)
            hp.stroke(Lw, [(x0_ + 50, y0_ + 90), (x0_ + 120, y0_ + 90)], 3, rgb('#8a8478'), opacity=0.5)
    # Cypress trees
    for k, (x, h) in enumerate(((120, 980), (1180, 1040), (980, 760))):
        c = rgb('#3c5a3a')
        tree = hp.catmull([(x, 1500 - h), (x + 0.1 * h, 1500 - 0.6 * h), (x + 0.09 * h, 1460), (x - 0.09 * h, 1460), (x - 0.1 * h, 1500 - 0.6 * h)], n=8)
        hp.paint(Lw, tree, c, hp.darker(c, 0.55), hp.lighter(c, 0.3), shade_amt=0.25, light_amt=0.1, tex=0.06, brush=0.55, brush_dir=math.pi / 2,
                 ink=INK, ink_w=3)
    # The ground: gravel path and a little grass
    Lg = cv.layer(brush=0.35)
    gradient(Lg, 0, 1480, PW, PH, [(0, '#c8b48e'), (1, '#a8916a')])
    hp.brush_over(Lg, np.array([(0, 1480), (PW, 1480), (PW, PH), (0, PH)], float), 0.3, 60, angle=0.0, seed=13, warm="#f0e2c0", cool="#5a4a30")
    rng = np.random.default_rng(14)
    for _ in range(140):
        x, y = rng.uniform(0, PW), rng.uniform(1500, PH)
        hp.paint(Lg, hp.ellipse(x, y, rng.uniform(3, 7), rng.uniform(2, 5), 8), rgb(['#d8c8a8', '#9a8a6a', '#efe6d0'][rng.integers(3)]), tex=0.0,
                 brush=0.0, ink=INK, ink_w=1.0)
    La = cv.layer(mode="add")
    glow(La, 800, 400, 600, 400, (0.16, 0.13, 0.06), 200)
    bg = hp.finish(cv, bg="#d8e6ea", grade=False, as_float=True, bloom=0.12)
    save_rgb('cemetery_bg.png', bg)
    print(f'cemetery {time.time() - t0:.0f}s', flush=True)


def shared():
    """The TOP SECRET stamp mark and the envelope, from projects/eiffel-con."""
    src = os.path.join(ROOT, 'projects', 'eiffel-con', 'art')
    os.makedirs(ART, exist_ok=True)
    for n in ('topsecret.png', 'envelope.png'):
        shutil.copyfile(os.path.join(src, n), os.path.join(ART, n))
    print('shared props copied', flush=True)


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

    # The map, full size, on old paper with a border and a compass rose
    def mapprop(L):
        box(L, 4, 4, MAP_W + 76, MAP_H + 76, '#d8c49a', r=6, ink_w=5)
        paint_map(L, 40, 40, MAP_W, MAP_H, ink_w=3.5)
        hp.stroke(L, hp.rrect(40, 40, 40 + MAP_W, 40 + MAP_H, 2), 5, INK, closed=True)
        cx, cy, r = 40 + 110, 40 + MAP_H - 120, 70
        for a in range(4):
            ang = a * math.pi / 2
            tip = (cx + r * math.cos(ang - math.pi / 2), cy + r * math.sin(ang - math.pi / 2))
            hp.paint(L, np.array([(cx, cy), (cx + 14 * math.cos(ang), cy + 14 * math.sin(ang)), tip], float), rgb('#3a2a1e'), tex=0.0, brush=0.0)
        put_text(L, "N", SERIF, 34, '#3a2a1e', cx, cy - r - 26)
    sprite('map', MAP_W + 80, MAP_H + 80, mapprop)

    # A WWII submarine, side on, facing right; the waterline is at y 190
    def submarine(L):
        steel = rgb('#4a5058')
        hull = hp.catmull([(20, 190), (120, 150), (500, 140), (880, 150), (980, 186), (960, 210), (860, 232), (500, 240), (140, 232), (40, 214)], n=8)
        hp.paint(L, hull, steel, hp.darker(steel, 0.55), rgb('#8a96a2'), shade_amt=0.25, light_amt=0.18, tex=0.04, form=0.4, brush=0.3, ink=INK,
                 ink_w=4)
        tower = np.array([(400, 146), (430, 70), (560, 64), (590, 146)], float)
        hp.paint(L, tower, steel, hp.darker(steel, 0.55), rgb('#8a96a2'), shade_amt=0.2, light_amt=0.2, tex=0.04, ink=INK, ink_w=4)
        hp.stroke(L, [(470, 64), (470, 14)], 6, INK)
        hp.stroke(L, [(470, 14), (494, 14)], 6, INK)
        hp.stroke(L, [(530, 64), (530, 30)], 5, INK)
        hp.stroke(L, [(140, 168), (860, 168)], 3, hp.darker(steel, 0.5), opacity=0.7)
        put_text(L, "P219", OSWALD, 30, '#d8d8d0', 495, 110)
    sprite('submarine', 1000, 260, submarine)

    # A 1940s tank, facing right, plain grey (no insignia)
    def tank(L):
        g = rgb('#6a6e66')
        track = hp.rrect(20, 120, 340, 190, 34)
        hp.paint(L, track, rgb('#2e2e30'), ink=INK, ink_w=3)
        for x in np.arange(60, 320, 45):
            hp.paint(L, hp.ellipse(x, 156, 22, 22, 20), rgb('#5a5a5c'), ink=INK, ink_w=2.5)
        hull = np.array([(30, 124), (60, 86), (310, 86), (340, 124)], float)
        hp.paint(L, hull, g, hp.darker(g, 0.6), hp.lighter(g, 0.3), shade_amt=0.2, light_amt=0.15, tex=0.04, ink=INK, ink_w=3.5)
        turret = np.array([(120, 86), (140, 44), (250, 44), (270, 86)], float)
        hp.paint(L, turret, g, hp.darker(g, 0.6), hp.lighter(g, 0.3), shade_amt=0.2, light_amt=0.15, tex=0.04, ink=INK, ink_w=3.5)
        hp.paint(L, hp.rrect(250, 56, 400, 70, 5), g, hp.darker(g, 0.6), ink=INK, ink_w=3)
    sprite('tank', 410, 200, tank)

    # The naval identity card; the photo window is (36, 96)-(196, 296)
    def id_card(L):
        box(L, 6, 6, 554, 344, '#e8dcc0', r=10, ink_w=4)
        put_text(L, "ADMIRALTY", SERIF, 30, '#2a2018', 280, 40)
        put_text(L, "NAVAL IDENTITY CARD", SERIF, 26, '#2a2018', 280, 74)
        box(L, 36, 96, 196, 296, '#cfc4a8', r=2, ink_w=3)
        put_text_left(L, "Name:  Major W. MARTIN", TYPE, 24, '#2a2018', 220, 140)
        put_text_left(L, "Corps:  Royal Marines", TYPE, 24, '#2a2018', 220, 186)
        put_text_left(L, "Signature:", TYPE, 20, '#2a2018', 220, 238)
        hp.stroke(L, hp.catmull([(330, 248), (350, 226), (372, 250), (396, 228), (420, 252), (450, 230)], closed=False, n=6), 3, rgb('#2a3a6a'))
    sprite('id_card', 560, 350, id_card)

    # A vintage photograph with a white border; the picture area is (30, 30)-(470, 560)
    def portrait(L):
        box(L, 6, 6, 494, 614, '#f2ece0', r=6, ink_w=4)
        gradient(L, 30, 30, 470, 560, [(0, '#5a4a3a'), (1, '#2e2620')])
        hp.stroke(L, hp.rrect(30, 30, 470, 560, 2), 3, INK, closed=True)
    sprite('portrait', 500, 620, portrait)

    # A small photo of "Pam"; the picture area is (20, 20)-(280, 320)
    def photo(L):
        box(L, 6, 6, 294, 374, '#f6f2e8', r=6, ink_w=3.5)
        gradient(L, 20, 20, 280, 320, [(0, '#a89880'), (1, '#6a5a48')])
        hp.stroke(L, hp.rrect(20, 20, 280, 320, 2), 2.5, INK, closed=True)
    sprite('photo', 300, 380, photo)

    # A love letter: a pink envelope sealed with a red heart
    def love_letter(L):
        pink = rgb('#f2c6cc')
        hp.paint(L, hp.rrect(10, 20, 350, 230, 8), pink, hp.darker(pink, 0.8), hp.lighter(pink, 0.2), shade_amt=0.12, light_amt=0.1, tex=0.04,
                 ink=INK, ink_w=3.5)
        hp.stroke(L, [(14, 26), (180, 140), (346, 26)], 3, hp.darker(pink, 0.6))
        heart = np.array([(180 + 34 * (16 * math.sin(u) ** 3) / 16,
                           150 - 34 * (13 * math.cos(u) - 5 * math.cos(2 * u) - 2 * math.cos(3 * u) - math.cos(4 * u) - 2.5) / 16)
                          for u in np.linspace(0, 2 * math.pi, 60, endpoint=False)])
        hp.paint(L, heart, rgb('#c0283a'), rgb('#8a1424'), rgb('#ff7a8a'), shade_amt=0.2, light_amt=0.2, tex=0.0, ink=INK, ink_w=2.5)
    sprite('love_letter', 360, 240, love_letter)

    # The jeweller's receipt
    def receipt(L):
        box(L, 8, 8, 312, 452, '#f6f2e6', r=4, ink_w=3)
        put_text(L, "BOND STREET\nJEWELLERS", SERIF, 26, '#2a2018', 160, 62, spacing=4)
        hp.stroke(L, [(30, 110), (290, 110)], 2, INK, opacity=0.6)
        put_text(L, "1 Diamond\nengagement ring", TYPE, 22, '#2a2018', 160, 170, spacing=6)
        put_text(L, "\u00a353 10s 6d", TYPE, 34, '#8a1a1a', 160, 260)
        lines(L, 40, 280, 320, 4, 26, width=2, col='#8a8478', seed=5)
    sprite('receipt', 320, 460, receipt)

    # The secret letter (its key words are the real ones)
    def secret_letter(L):
        box(L, 8, 8, 552, 732, '#f4efe2', r=3, ink_w=3.5)
        put_text(L, "WAR OFFICE, WHITEHALL", SERIF, 24, '#2a2018', 280, 50)
        put_text(L, "MOST SECRET", OSWALD, 30, '#9a1a1a', 280, 96)
        lines(L, 50, 510, 150, 5, 30, width=2.2, col='#6a6458', seed=7)
        put_text(L, "...the assault on the beach\nsouth of CAPE ARAXOS...", TYPE, 24, '#2a2018', 280, 350, spacing=8)
        lines(L, 50, 510, 420, 3, 30, width=2.2, col='#6a6458', seed=8)
        put_text(L, "...the 56th Division\nat KALAMATA.", TYPE, 24, '#2a2018', 280, 540, spacing=8)
        lines(L, 50, 510, 610, 2, 30, width=2.2, col='#6a6458', seed=9)
        hp.stroke(L, hp.catmull([(330, 700), (350, 676), (380, 702), (410, 674), (440, 700), (480, 680)], closed=False, n=6), 3, rgb('#2a3a6a'))
    sprite('secret_letter', 560, 740, secret_letter)

    # A black leather briefcase with a brass clasp; the chain hooks on at (60, 110)
    def briefcase(L):
        leather = rgb('#2a2422')
        hp.stroke(L, hp.quad((170, 92), (230, 24), (290, 92), 16), 16, INK)
        hp.stroke(L, hp.quad((170, 92), (230, 24), (290, 92), 16), 8, rgb('#3a3230'))
        hp.paint(L, hp.rrect(20, 90, 440, 350, 22), leather, hp.darker(leather, 0.6), rgb('#6a5e58'), shade_amt=0.2, light_amt=0.25, tex=0.05,
                 form=0.3, ink=INK, ink_w=4.5)
        hp.stroke(L, [(30, 150), (430, 150)], 3, rgb('#4a403c'), opacity=0.8)
        hp.paint(L, hp.rrect(200, 130, 260, 176, 6), rgb('#c8a050'), rgb('#8a6a2a'), rgb('#f2d890'), shade_amt=0.2, light_amt=0.3, ink=INK, ink_w=2.5)
        hp.paint(L, hp.ellipse(60, 110, 12, 12, 16), rgb('#9a9aa0'), ink=INK, ink_w=2.5)
    sprite('briefcase', 460, 360, briefcase)

    # The headstone: white stone, a cross and his name; edit.py carves the added line in below
    def headstone(L):
        stone = rgb('#f0ece4')
        shape = np.vstack((hp.ellipse(300, 170, 250, 130, 40, math.pi, 2 * math.pi), [(550, 900), (50, 900)]))
        hp.paint(L, shape, stone, hp.darker(stone, 0.78), rgb('#ffffff'), shade_amt=0.15, light_amt=0.12, tex=0.05, form=0.25, brush=0.3,
                 ink=INK, ink_w=4)
        carve = rgb('#8a8478')
        hp.stroke(L, [(300, 90), (300, 260)], 14, carve)
        hp.stroke(L, [(240, 140), (360, 140)], 14, carve)
        put_text(L, "WILLIAM MARTIN", SERIF, 44, '#6a6458', 300, 340)
        put_text(L, "ROYAL MARINES", SERIF, 30, '#6a6458', 300, 400)
        put_text(L, "R.I.P.", SERIF, 30, '#6a6458', 300, 820)
    sprite('headstone', 600, 920, headstone)

    # An idea: a glowing lightbulb
    def lightbulb(L):
        hp.soft(L, hp.ellipse(100, 100, 90, 90, 40), rgb('#fff2a0'), 20, 0.7)
        hp.paint(L, hp.ellipse(100, 100, 66, 70, 48), rgb('#fff6b8'), rgb('#f0c84a'), rgb('#ffffff'), shade_amt=0.2, light_amt=0.3, tex=0.0, ink=INK,
                 ink_w=4)
        hp.paint(L, hp.rrect(70, 162, 130, 220, 8), rgb('#a8a8b0'), rgb('#6a6a72'), rgb('#e0e0e6'), shade_amt=0.2, light_amt=0.2, ink=INK, ink_w=3.5)
        for y in (180, 198):
            hp.stroke(L, [(72, y), (128, y)], 3, INK, opacity=0.7)
        hp.stroke(L, hp.quad((84, 150), (100, 110), (116, 150), 12), 4, rgb('#e09a2a'))
    sprite('lightbulb', 200, 240, lightbulb)

    # A 1940s press camera with a flash reflector
    def camera(L):
        body = rgb('#2c2c30')
        hp.paint(L, hp.rrect(40, 90, 280, 270, 14), body, hp.darker(body, 0.6), rgb('#6a6a72'), shade_amt=0.2, light_amt=0.2, ink=INK, ink_w=4)
        hp.paint(L, hp.ellipse(160, 180, 62, 62, 40), rgb('#4a4a52'), ink=INK, ink_w=4)
        hp.paint(L, hp.ellipse(160, 180, 36, 36, 30), rgb('#1a1a3a'), light=rgb('#8a9ad0'), light_amt=0.4, ink=INK, ink_w=3)
        hp.stroke(L, [(260, 100), (300, 40)], 8, INK)
        hp.paint(L, hp.ellipse(310, 36, 44, 30, 30, rot=0.4), rgb('#d8d8dc'), rgb('#8a8a92'), rgb('#ffffff'), shade_amt=0.2, light_amt=0.3, ink=INK,
                 ink_w=3)
    sprite('camera', 360, 290, camera)

    # A small wooden rowboat, side on, facing left; the waterline is at y 170
    def rowboat(L):
        wood = rgb('#8a5a34')
        hull = hp.catmull([(20, 90), (680, 90), (620, 200), (100, 200)], n=6)
        hp.paint(L, hull, wood, hp.darker(wood, 0.55), hp.lighter(wood, 0.3), shade_amt=0.2, light_amt=0.15, tex=0.05, brush=0.4, brush_dir=0.0,
                 ink=INK, ink_w=4)
        for y in (120, 150):
            hp.stroke(L, [(50, y), (650, y)], 3, hp.darker(wood, 0.55), opacity=0.8)
        hp.paint(L, hp.rrect(10, 84, 690, 100, 6), hp.darker(wood, 0.8), ink=INK, ink_w=3)
        hp.stroke(L, [(500, 60), (640, 230)], 9, rgb('#6a4a2a'))   # an oar
    sprite('rowboat', 700, 250, rowboat)

    # The operation's folder
    def folder(L):
        manila = rgb('#d8b878')
        hp.paint(L, hp.rrect(20, 60, 580, 430, 10), hp.darker(manila, 0.9), ink=INK, ink_w=3.5)
        hp.paint(L, np.array([(20, 60), (200, 60), (230, 30), (420, 30), (450, 60)], float), hp.darker(manila, 0.85), ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(30, 80, 570, 420, 8), manila, hp.darker(manila, 0.75), hp.lighter(manila, 0.2), shade_amt=0.12, light_amt=0.08, tex=0.05,
                 ink=INK, ink_w=3.5)
        box(L, 120, 150, 480, 240, '#f4efe2', r=3, ink_w=2.5)
        put_text(L, "OPERATION\nMINCEMEAT", TYPE, 34, '#2a2018', 300, 196, spacing=4)
    sprite('folder', 600, 440, folder)
    print(f'props {time.time() - t0:.0f}s', flush=True)


MARKER_FONT = 'PermanentMarker.ttf'

if __name__ == '__main__':
    which = sys.argv[1:] or ['office', 'warroom', 'sea', 'coast', 'cemetery', 'shared', 'props']
    for name in which:
        if name.startswith("props="):
            props(set(name[6:].split(",")))
        else:
            globals()[name]()
