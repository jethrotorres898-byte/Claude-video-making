"""Paints the sets and props for "The man who sold the Eiffel Tower" with lib/handpaint.py, in the painted-stickman
style (projects/plant-fact/STYLE.md): a Paris street in 1925 with the tower, Lustig's office at night, a grand hotel
salon, a night train, the prison cell, the sea off New York, and the props.

Sets are 1296x2304 (1.2x the 1080x1920 video, so the camera can push in without blur) and saved ungraded: edit.py
composites the characters, grades every finished frame and gives it a warm old-film tint. Backgrounds are 16-bit RGB
PNGs; layers that sit in front of the characters and the props are 16-bit RGBA PNGs (straight alpha). Props are saved
at twice their design size.

Usage: python art.py [street] [office] [salon] [salon_table] [train] [cell] [sea] [props] [props=name,name]   (no arguments: everything)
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
    """A font from assets/fonts, or a Windows system font (Georgia, Times, Courier) with Oswald as the fallback."""
    p = os.path.join(ROOT, 'assets', 'fonts', name)
    if os.path.exists(p):
        return p
    p = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', name)
    return p if os.path.exists(p) else os.path.join(ROOT, 'assets', 'fonts', 'Oswald-Bold.ttf')


ANTON, OSWALD, SERIF_B, SERIF, TIMES_B, TYPE = 'Anton-Regular.ttf', 'Oswald-Bold.ttf', 'georgiab.ttf', 'georgia.ttf', 'timesbd.ttf', 'courbd.ttf'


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
    """All of a canvas's layers merged (no blur, no finish) as premultiplied RGBA at output size, or at the canvas's
    own 2x resolution with full=True (props shown big stay sharp)."""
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


def put_text(L, text, name, size, color, cx, cy, opacity=1.0, **kw):
    img = text_img(text, name, size, color, **kw)
    hp.image(L, img, cx - img.shape[1] / SS / 2, cy - img.shape[0] / SS / 2, opacity)


def glow(L, x, y, rx, ry, col, blur, opacity=1.0):
    hp.soft(L, hp.ellipse(x, y, rx, ry, 48), rgb(col) if isinstance(col, str) else col, blur, opacity)


def box(L, x0, y0, x1, y1, base, r=6, ink_w=3.0, **kw):
    base = rgb(base) if isinstance(base, str) else base
    hp.paint(L, hp.rrect(x0, y0, x1, y1, r), base, hp.darker(base, 0.7, 0.08), hp.lighter(base, 0.25), ink=INK, ink_w=ink_w, **kw)


def text_lines(L, x0, x1, y0, n, gap, width=2.5, col='#55504a', seed=0, opacity=0.7):
    """Rows of grey strokes standing in for small print."""
    rng = np.random.default_rng(seed)
    for j in range(n):
        y = y0 + j * gap
        xe = x1 - (rng.uniform(0, 0.4) * (x1 - x0) if j % 5 == 4 else rng.uniform(0, 0.06) * (x1 - x0))
        hp.stroke(L, [(x0, y), (xe, y + rng.uniform(-0.6, 0.6))], width, rgb(col), opacity=opacity, var=0.3)


def ink_stamp(w, h, draw, color, seed=0):
    """A rubber-stamp mark at 2x: `draw(d, s)` draws in white on a PIL 'L' image (s = scale), then the ink is broken up
    by noise like a real stamp. Returns premultiplied RGBA."""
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


# ---------- the Eiffel Tower ----------
# Half-width of the tower's side view (fraction of its height) at height fractions from the ground to the top
# platform: the legs' outer edges at the ground, the first platform (0.19), the second (0.39) and the top (0.92).
TOWER_HS = [0.0, 0.05, 0.1, 0.15, 0.19, 0.215, 0.3, 0.39, 0.405, 0.5, 0.6, 0.7, 0.8, 0.9, 0.92]
TOWER_WS = [0.205, 0.178, 0.152, 0.13, 0.115, 0.108, 0.085, 0.066, 0.063, 0.05, 0.04, 0.032, 0.026, 0.02, 0.019]


def tower_geometry(cx, by, H):
    """The tower seen from the side, standing at (cx, by) and H tall: outline polygons (the outline, then the arch and
    the gap between the legs as holes), the three platforms, the lantern, the antenna and the lattice lines."""
    def Y(h):
        return by - h * H

    def w(h):
        return float(np.interp(h, TOWER_HS, TOWER_WS)) * H

    hs = np.linspace(0, 0.92, 70)
    body = np.array([(cx - w(h), Y(h)) for h in hs] + [(cx + w(h), Y(h)) for h in hs[::-1]])
    t = np.linspace(math.pi, 0, 40)
    arch = np.vstack((np.stack((cx + 0.125 * H * np.cos(t), Y(0.02) - 0.115 * H * np.sin(t)), 1),
                      [(cx + 0.125 * H, by + 6), (cx - 0.125 * H, by + 6)]))
    slot = np.array([(cx - 0.072 * H, Y(0.215)), (cx + 0.072 * H, Y(0.215)), (cx + 0.016 * H, Y(0.385)), (cx - 0.016 * H, Y(0.385))])
    plats = [hp.rrect(cx - 0.128 * H, Y(0.219), cx + 0.128 * H, Y(0.188), 2), hp.rrect(cx - 0.075 * H, Y(0.408), cx + 0.075 * H, Y(0.387), 2),
             hp.rrect(cx - 0.027 * H, Y(0.927), cx + 0.027 * H, Y(0.913), 1.5)]
    lantern = np.array([(cx - 0.013 * H, Y(0.927)), (cx - 0.008 * H, Y(0.958)), (cx + 0.008 * H, Y(0.958)), (cx + 0.013 * H, Y(0.927))])
    dome = hp.ellipse(cx, Y(0.958), 0.009 * H, 0.006 * H, 20)
    antenna = [(cx, Y(0.962)), (cx, Y(1.0))]
    segs = []

    def arch_inner(h):
        if h <= 0.02:
            return 0.125 * H
        st = min(1.0, (h - 0.02) / 0.115)
        return 0.125 * H * math.sqrt(max(0.0, 1 - st * st))

    lv = np.linspace(0.0, 0.135, 5)
    for sg in (-1, 1):
        for a, b in zip(lv[:-1], lv[1:]):
            ia, ib = max(arch_inner(a), 0.05 * H), max(arch_inner(b), 0.05 * H)
            segs += [[(cx + sg * w(a), Y(a)), (cx + sg * ib, Y(b))], [(cx + sg * ia, Y(a)), (cx + sg * w(b), Y(b))]]
    for h in (0.145, 0.175):
        segs.append([(cx - w(h), Y(h)), (cx + w(h), Y(h))])
    lv = np.linspace(0.219, 0.387, 6)
    for sg in (-1, 1):
        for a, b in zip(lv[:-1], lv[1:]):
            sa = (0.072 + (0.016 - 0.072) * (a - 0.219) / 0.168) * H
            sb = (0.072 + (0.016 - 0.072) * (b - 0.219) / 0.168) * H
            segs += [[(cx + sg * w(a), Y(a)), (cx + sg * sb, Y(b))], [(cx + sg * sa, Y(a)), (cx + sg * w(b), Y(b))]]
    lv = [0.408 + (0.913 - 0.408) * u for u in np.linspace(0, 1, 15) ** 0.85]
    for a, b in zip(lv[:-1], lv[1:]):
        segs += [[(cx - w(a), Y(a)), (cx + w(b), Y(b))], [(cx + w(a), Y(a)), (cx - w(b), Y(b))]]
    for sg in (-1, 1):
        segs.append([(cx + sg * 0.5 * w(h), Y(h)) for h in np.linspace(0.408, 0.913, 24)])
    return dict(body=[body, arch, slot], plats=plats, lantern=lantern, dome=dome, antenna=antenna, lattice=segs)


def paint_tower(L, g, base='#8a5a3a', ink_w=3.0, lattice='#4a2e1f', lattice_w=2.0, lattice_op=0.75, fill=1.0, shade=None, light=None,
                form=0.25):
    col = rgb(base) if isinstance(base, str) else base
    if fill > 0:
        hp.paint(L, g['body'], col, hp.darker(col, 0.6, 0.1) if shade is None else shade, hp.lighter(col, 0.35) if light is None else light,
                 shade_amt=0.05, light_amt=0.04, tex=0.03, form=form, opacity=fill, brush=0.15, brush_dir=math.pi / 2)
    lc = rgb(lattice) if isinstance(lattice, str) else lattice
    for seg in g['lattice']:
        hp.stroke(L, seg, lattice_w, lc, opacity=lattice_op, var=0.2)
    for p in g['plats']:
        hp.paint(L, p, hp.darker(col, 0.8) if fill > 0 else rgb('#f4efe2'), tex=0.0, form=0.0, brush=0.0, ink=INK, ink_w=ink_w * 0.8)
    hp.paint(L, g['lantern'], hp.darker(col, 0.85) if fill > 0 else rgb('#f4efe2'), tex=0.0, brush=0.0, ink=INK, ink_w=ink_w * 0.7)
    hp.paint(L, g['dome'], hp.darker(col, 0.85) if fill > 0 else rgb('#f4efe2'), tex=0.0, brush=0.0, ink=INK, ink_w=ink_w * 0.6)
    hp.stroke(L, g['antenna'], ink_w * 0.8, INK)
    for poly in g['body']:
        hp.stroke(L, poly, ink_w, INK, closed=True, var=0.05)


# ---------- a Paris street, 1925 ----------
# Low camera: the horizon sits at about y 1610, where the tower's feet hide behind the trees of the Champ de Mars.
# The buildings face us across the street (their base at y 1740); characters stand on the near pavement with their
# feet at about y 2200 (D = 380 for Lustig).
TOWER = (780.0, 1600.0, 1460.0)   # the tower's centre x, ground y and height in the street set
STREET_FLOOR = 2200


def haussmann(L, x0, x1, roof_y, ground_y, shop, seed=0):
    """A cream-stone Paris apartment building seen from the front: zinc mansard roof with dormers and chimneys, a
    cornice, tall windows with iron balconies, and a shop on the ground floor ("cafe" or "tabac")."""
    stone, slate = rgb('#e6d1aa'), rgb('#6c7a90')
    cornice = roof_y + 190
    off_left = x0 < 0
    for k, cx_ in enumerate(np.arange(x0 + 110, x1 - 50, 240)):
        hp.paint(L, hp.rrect(cx_ - 28, roof_y - 74, cx_ + 28, roof_y + 20, 3), rgb('#b0624a'), rgb('#7a3a2a'), rgb('#d98a6a'),
                 shade_amt=0.2, light_amt=0.1, ink=INK, ink_w=2.5)
        for j in range(3):
            hp.paint(L, hp.rrect(cx_ - 22 + j * 16, roof_y - 96, cx_ - 12 + j * 16, roof_y - 72, 2), rgb('#c27a55'), tex=0.0, brush=0.0,
                     ink=INK, ink_w=2)
    if off_left:
        roof = np.array([(x0 - 30, cornice + 6), (x1 + 16, cornice + 6), (x1 - 36, roof_y + 24), (x1 - 56, roof_y), (x0 - 30, roof_y)], float)
    else:
        roof = np.array([(x0 - 16, cornice + 6), (x1 + 30, cornice + 6), (x1 + 30, roof_y), (x0 + 56, roof_y), (x0 + 36, roof_y + 24)], float)
    hp.paint(L, roof, slate, hp.darker(slate, 0.65), hp.lighter(slate, 0.3), shade_amt=0.1, light_amt=0.06, tex=0.05, form=0.2,
             brush_dir=math.pi / 2, ink=INK, ink_w=3)
    for x in np.arange(x0 + 50, x1 - 20, 34):
        hp.stroke(L, [(x, roof_y + 10), (x, cornice)], 2, hp.darker(slate, 0.72), opacity=0.55)
    for x in np.arange(x0 + 120 if not off_left else x1 - 120, x0 + 40 if off_left else x1 - 40, -200 if off_left else 200):
        if x < 30 or x > PW - 30:
            continue
        dormer = np.vstack((hp.ellipse(x, roof_y + 70, 40, 34, 20, math.pi, 2 * math.pi), [(x + 40, roof_y + 168), (x - 40, roof_y + 168)]))
        hp.paint(L, dormer, hp.lighter(stone, 0.1), hp.darker(stone, 0.75), shade_amt=0.12, tex=0.03, ink=INK, ink_w=2.5)
        glass = np.vstack((hp.ellipse(x, roof_y + 78, 26, 22, 16, math.pi, 2 * math.pi), [(x + 26, roof_y + 160), (x - 26, roof_y + 160)]))
        hp.paint(L, glass, rgb('#41506b'), light=rgb('#8ea4c2'), light_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=2)
        hp.stroke(L, [(x, roof_y + 60), (x, roof_y + 160)], 2.5, hp.lighter(stone, 0.1))
    face = np.array([(x0, cornice), (x1, cornice), (x1, ground_y), (x0, ground_y)], float)
    hp.paint(L, face, stone, hp.darker(stone, 0.8), hp.lighter(stone, 0.25), shade_amt=0.05, light_amt=0.04, tex=0.05, form=0.18, brush_dir=0.0)
    shop_top = ground_y - 330
    for y in np.arange(shop_top - 250, shop_top, 36):
        hp.stroke(L, [(x0, y), (x1, y)], 2, hp.darker(stone, 0.78), opacity=0.55)
    hp.paint(L, hp.rrect(x0 - 18, cornice - 16, x1 + 18, cornice + 14, 3), hp.lighter(stone, 0.12), hp.darker(stone, 0.7), shade_amt=0.25,
             tex=0.03, ink=INK, ink_w=3)
    hp.soft(L, np.array([(x0, cornice + 14), (x1, cornice + 14), (x1, cornice + 44), (x0, cornice + 44)], float), hp.darker(stone, 0.55), 9, 0.45)
    top = cornice + 40
    n = max(1, int((shop_top - 40 - top) / 245))
    rh = (shop_top - 40 - top) / n
    first = x1 - 150 if off_left else x0 + 70
    cols = [x for x in np.arange(first, x0 + 20 if off_left else x1 - 60, -205 if off_left else 205) if 20 < x + 55 < PW - 10]
    for j in range(n):
        wy0 = top + j * rh + 34
        wy1 = wy0 + rh * 0.66
        for x in cols:
            hp.paint(L, hp.rrect(x - 8, wy0 - 22, x + 118, wy0 - 4, 2), hp.lighter(stone, 0.12), hp.darker(stone, 0.72), shade_amt=0.2,
                     tex=0.02, brush=0.0, ink=INK, ink_w=2)
            hp.paint(L, hp.rrect(x, wy0, x + 110, wy1, 2), hp.lighter(stone, 0.18), tex=0.0, brush=0.0, ink=INK, ink_w=2.5)
            gx0, gy0, gx1, gy1 = x + 9, wy0 + 9, x + 101, wy1 - 6
            gradient(L, gx0, gy0, gx1, gy1, [(0, '#3d4c69'), (1, '#5d7090')])
            hp.stroke(L, [(gx0 + 12, gy1 - 20), (gx1 - 30, gy0 + 16)], 7, rgb('#c6d4e4'), opacity=0.35, taper=0.4)
            hp.stroke(L, [((gx0 + gx1) / 2, gy0), ((gx0 + gx1) / 2, gy1)], 3.5, hp.lighter(stone, 0.18))
            hp.stroke(L, [(gx0, gy0 + (gy1 - gy0) * 0.3), (gx1, gy0 + (gy1 - gy0) * 0.3)], 3, hp.lighter(stone, 0.18))
            hp.stroke(L, hp.rrect(gx0, gy0, gx1, gy1, 1), 1.6, INK, closed=True, opacity=0.8)
            if j not in (0, 3):  # a small iron balconette at each window
                for xx in np.linspace(x - 4, x + 114, 8):
                    hp.stroke(L, [(xx, wy1 - 40), (xx, wy1 + 6)], 2.2, INK)
                hp.stroke(L, [(x - 8, wy1 - 42), (x + 118, wy1 - 42)], 3.5, INK)
                hp.stroke(L, [(x - 8, wy1 + 6), (x + 118, wy1 + 6)], 3, INK)
        if j in (0, 3):  # a long stone balcony with a wrought-iron rail along the whole floor
            by = wy1 + 6
            hp.paint(L, hp.rrect(x0 - 6, by, x1 + 6, by + 18, 2), hp.lighter(stone, 0.1), hp.darker(stone, 0.7), shade_amt=0.3, tex=0.02,
                     ink=INK, ink_w=2.5)
            hp.soft(L, np.array([(x0, by + 18), (x1, by + 18), (x1, by + 40), (x0, by + 40)], float), hp.darker(stone, 0.55), 7, 0.4)
            hp.stroke(L, [(x0, by - 52), (x1, by - 52)], 4, INK)
            hp.stroke(L, [(x0, by - 6), (x1, by - 6)], 3, INK)
            for xx in np.arange(x0 + 6, x1, 14):
                hp.stroke(L, [(xx, by - 52), (xx, by - 6)], 2, INK, opacity=0.9)
            for xx in np.arange(x0 + 20, x1, 56):
                hp.stroke(L, hp.ellipse(xx, by - 29, 10, 13, 16), 2, INK, closed=True)
    # The shop
    vis0, vis1 = max(x0, 0), min(x1, PW)
    mid = (vis0 + vis1) / 2
    if shop == "cafe":
        frame_col, sign_col, sign_txt, txt_col = rgb('#21423a'), rgb('#21423a'), "CAFÉ", '#f3e6c8'
    else:
        frame_col, sign_col, sign_txt, txt_col = rgb('#3a2a24'), rgb('#a8322c'), "TABAC", '#f6e7c4'
    hp.paint(L, np.array([(x0, shop_top), (x1, shop_top), (x1, ground_y), (x0, ground_y)], float), frame_col, hp.darker(frame_col, 0.6),
             hp.lighter(frame_col, 0.25), shade_amt=0.08, tex=0.05, ink=INK, ink_w=3)
    box(L, vis0 + 18, shop_top + 12, vis1 - 18, shop_top + 82, sign_col, r=6, ink_w=3)
    put_text(L, sign_txt, ANTON, 50, txt_col, mid, shop_top + 46)
    aw0, aw1 = shop_top + 92, shop_top + 190
    stripes = np.arange(x0 - 40, x1 + 40, 44)
    for k, sx in enumerate(stripes):
        col = rgb('#c0392b') if (k % 2 == 0) == (shop == "cafe") else rgb('#f1e4c6')
        if shop != "cafe":
            col = rgb('#2c4a7c') if k % 2 == 0 else rgb('#f1e4c6')
        poly = np.array([(sx, aw0), (sx + 44, aw0), (sx + 44 + (sx + 22 - mid) * 0.06, aw1), (sx + (sx + 22 - mid) * 0.06, aw1)], float)
        hp.paint(L, poly, col, hp.darker(col, 0.8), shade_amt=0.12, tex=0.03, brush=0.2, brush_dir=math.pi / 2)
    hem = [(x0 - 40, aw1)]
    for sx in stripes:
        hem += [(sx + 6, aw1 + 18), (sx + 22, aw1 + 24), (sx + 38, aw1 + 18), (sx + 44, aw1)]
    hem_poly = np.array(hem + [(x1 + 40, aw1 - 6), (x0 - 40, aw1 - 6)], float)
    hp.paint(L, hem_poly, rgb('#c0392b') if shop == "cafe" else rgb('#2c4a7c'), tex=0.02, brush=0.0)
    hp.stroke(L, [(x0 - 40, aw0), (x1 + 40, aw0)], 3, INK)
    hp.stroke(L, np.array(hem[1:], float), 2.5, INK)
    hp.soft(L, np.array([(x0, aw1 + 20), (x1, aw1 + 20), (x1, aw1 + 70), (x0, aw1 + 70)], float), rgb('#140c08'), 12, 0.45)
    for k, wx in enumerate(np.arange(vis0 + 26, vis1 - 120, 140)):
        gx0, gx1 = wx, wx + 120
        gradient(L, gx0, aw1 + 30, gx1, ground_y - 30, [(0, '#f6c77e'), (1, '#c4823e')])
        hp.stroke(L, hp.rrect(gx0, aw1 + 30, gx1, ground_y - 30, 2), 3, INK, closed=True)
        hp.stroke(L, [((gx0 + gx1) / 2, aw1 + 30), ((gx0 + gx1) / 2, ground_y - 30)], 4, frame_col)
        hp.stroke(L, [(gx0 + 14, ground_y - 50), (gx0 + 50, aw1 + 50)], 6, rgb('#fff3d6'), opacity=0.35, taper=0.4)


def street():
    t0 = time.time()
    cx, by, H = TOWER
    cv = hp.Canvas(PW, PH, seed=61, light=LIGHT)
    L = cv.layer(blur=1.2, brush=0.3)
    gradient(L, 0, 0, PW, 1700, [(0, '#86b3cc'), (0.45, '#bcd6d6'), (0.78, '#efdcb3'), (1, '#f4cf98')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1700, 0), 0.35, 120, angle=0.08, seed=3, warm="#fff1d2", cool="#5a7a9a")
    for (x, y, rx, ry) in ((210, 330, 190, 60), (340, 296, 120, 50), (1060, 520, 220, 60), (1170, 488, 120, 46), (600, 790, 150, 40)):
        hp.soft(L, hp.ellipse(x, y, rx, ry, 40), rgb('#fff6e6'), 18, 0.75)
    # The tower, softened a little by distance
    Lt = cv.layer(blur=0.7, brush=0.25)
    paint_tower(Lt, tower_geometry(cx, by, H), base='#8a5a3a', ink_w=3.2, lattice='#4f3122', lattice_w=2.0)
    # The avenue running toward the tower, and the trees hiding its feet
    Lg = cv.layer(blur=1.0, brush=0.3)
    gradient(Lg, 400, 1600, 1100, 1745, [(0, '#d9c49a'), (1, '#c8b086')])
    Ltr = cv.layer(blur=1.4, brush=0.35)
    rng = np.random.default_rng(4)
    for k, x in enumerate(np.arange(380, 1180, 64)):
        y = 1585 + 18 * math.sin(k * 1.3)
        r = rng.uniform(58, 80)
        hp.paint(Ltr, hp.ellipse(x, y, r, r * 0.8, 30), rgb('#7d9a70'), rgb('#4f6e52'), rgb('#b4c98f'), shade_amt=0.16, light_amt=0.1, tex=0.04)
    # The buildings across the street
    Lb = cv.layer(blur=0.25, brush=0.35)
    haussmann(Lb, -30, 440, 360, 1740, "cafe", seed=1)
    haussmann(Lb, 1090, 1330, 640, 1740, "tabac", seed=2)
    # The street: far pavement, cobbles, curb and the near pavement
    Ls = cv.layer(brush=0.3)
    hp.paint(Ls, np.array([(0, 1736), (PW, 1736), (PW, 1776), (0, 1776)], float), rgb('#cbb894'), rgb('#9f8c6c'), shade_amt=0.1, tex=0.04,
             ink=INK, ink_w=2.5, brush_dir=0.0)
    hp.paint(Ls, np.array([(0, 1776), (PW, 1776), (PW, 1990), (0, 1990)], float), rgb('#8b7b68'), tex=0.05, form=0.1, brush_dir=0.0)
    y, k = 1784, 0
    while y < 1984:
        rx, ry = 13 + 2.8 * k, 6 + 1.4 * k
        off = (k % 2) * rx * 1.15
        for x in np.arange(-rx + off, PW + rx, rx * 2.3):
            c = rgb(['#a39581', '#958775', '#b0a28b', '#9c8e7a'][int(x * 7 + k) % 4])
            hp.paint(Ls, hp.ellipse(x + rng.uniform(-2, 2), y + ry, rx, ry, 18), c, hp.darker(c, 0.72), hp.lighter(c, 0.25), shade_amt=0.18,
                     light_amt=0.1, tex=0.02, brush=0.0, ink=rgb('#4e4438'), ink_w=1.3)
        y += ry * 2 + 2
        k += 1
    hp.paint(Ls, hp.rrect(-10, 1984, PW + 10, 2012, 3), rgb('#c2b190'), rgb('#8f7f62'), rgb('#e8dcbf'), shade_amt=0.25, light_amt=0.15, tex=0.03,
             ink=INK, ink_w=3, brush_dir=0.0)
    hp.paint(Ls, np.array([(0, 2012), (PW, 2012), (PW, PH), (0, PH)], float), rgb('#d8c8a5'), rgb('#ad9b78'), rgb('#f2e6c8'), shade_amt=0.04,
             tex=0.05, form=0.15, brush_dir=0.0)
    for yy in (2090, 2200):
        hp.stroke(Ls, [(0, yy), (PW, yy)], 2.5, rgb('#9c8a6a'), opacity=0.7)
    for row, (ya, yb) in enumerate(((2012, 2090), (2090, 2200), (2200, PH))):
        for x in np.arange(-200 + 130 * row, PW + 300, 300):
            vx = 760
            hp.stroke(Ls, [(x + (x - vx) * (ya - 2012) / 600, ya), (x + (x - vx) * (yb - 2012) / 600, yb)], 2.5, rgb('#9c8a6a'), opacity=0.7)
    # A Paris street lamp on the near pavement
    Lp = cv.layer(brush=0.25)
    green = rgb('#2e4636')
    lx = 1222
    hp.paint(Lp, np.array([(lx - 40, 2250), (lx + 40, 2250), (lx + 26, 2150), (lx + 14, 2100), (lx - 14, 2100), (lx - 26, 2150)], float), green,
             hp.darker(green, 0.6), hp.lighter(green, 0.35), shade_amt=0.2, light_amt=0.12, ink=INK, ink_w=3)
    hp.paint(Lp, hp.rrect(lx - 11, 1250, lx + 11, 2104, 4), green, hp.darker(green, 0.6), hp.lighter(green, 0.4), shade_amt=0.3, light_amt=0.2,
             tex=0.02, ink=INK, ink_w=2.5)
    for yy in (1900, 1560):
        hp.paint(Lp, hp.rrect(lx - 17, yy, lx + 17, yy + 18, 4), green, light=hp.lighter(green, 0.4), light_amt=0.2, ink=INK, ink_w=2.5)
    hp.paint(Lp, hp.rrect(lx - 70, 1318, lx + 70, 1330, 3), green, ink=INK, ink_w=2.5)
    lan = np.array([(lx - 46, 1140), (lx + 46, 1140), (lx + 30, 1238), (lx - 30, 1238)], float)
    hp.paint(Lp, lan, rgb('#f3e6b8'), light=rgb('#ffffff'), light_amt=0.15, tex=0.0, brush=0.0, ink=INK, ink_w=3)
    hp.stroke(Lp, [(lx, 1140), (lx, 1238)], 2.5, INK)
    hp.paint(Lp, np.vstack((hp.ellipse(lx, 1138, 54, 26, 24, math.pi, 2 * math.pi), [(lx + 54, 1140), (lx - 54, 1140)])), green,
             light=hp.lighter(green, 0.4), light_amt=0.2, ink=INK, ink_w=3)
    hp.paint(Lp, hp.ellipse(lx, 1104, 9, 12, 12), green, ink=INK, ink_w=2)
    hp.paint(Lp, hp.rrect(lx - 30, 1236, lx + 30, 1252, 3), green, ink=INK, ink_w=2.5)
    # Warm afternoon sun from the right
    La = cv.layer(mode="add")
    glow(La, 1100, 500, 520, 620, (0.14, 0.1, 0.04), 200)
    glow(La, 780, 1500, 520, 220, (0.1, 0.07, 0.02), 120)
    bg = hp.finish(cv, bg="#bcd6d6", grade=False, as_float=True, bloom=0.1)
    save_rgb('street_bg.png', bg)
    print(f'street {time.time() - t0:.0f}s', flush=True)


# ---------- Lustig's office at night ----------
# Lustig sits behind the desk with his head at about (560, 1010) and D = 380; the desk top runs across at y 1446-1535.
OFFICE_DESK = 1452


def office():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=71, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.3)
    gradient(L, 0, 0, PW, PH, [(0, '#1d3029'), (0.45, '#28423a'), (1, '#17251f')])
    for x in np.arange(0, PW + 64, 64):
        hp.stroke(L, [(x, 0), (x, 1500)], 12, rgb('#2f4b41'), opacity=0.5)
        hp.stroke(L, [(x + 32, 0), (x + 32, 1500)], 2, rgb('#c9a75a'), opacity=0.18)
    hp.brush_over(L, hp.rrect(0, 0, PW, 1500, 0), 0.35, 110, angle=1.52, seed=4, warm="#e8d9a8", cool="#08120e")
    # The window: Paris at night with the tower
    WX0, WY0, WX1, WY1 = 92, 340, 560, 1060
    Lw = cv.layer(blur=1.4, brush=0.2)
    gradient(Lw, WX0, WY0, WX1, WY1, [(0, '#0b1334'), (0.6, '#1d2c5e'), (1, '#3a4a80')])
    rng = np.random.default_rng(5)
    for _ in range(40):
        x, y = rng.uniform(WX0 + 10, WX1 - 10), rng.uniform(WY0 + 10, WY0 + 380)
        r = rng.uniform(1.2, 2.6)
        glow(Lw, x, y, r, r, '#fff4d6', 0.6, rng.uniform(0.5, 1.0))
    hp.paint(Lw, hp.ellipse(470, 470, 50, 50, 50), rgb('#f6ecca'), rgb('#cfc29c'), rgb('#ffffff'), shade_amt=0.14, tex=0.02, brush=0.15)
    paint_tower(Lw, tower_geometry(300, 1010, 620), base='#18203d', ink_w=2.2, lattice='#3a4a7a', lattice_w=1.4, lattice_op=0.8, form=0.1)
    roof = [(WX0, 940), (160, 940), (160, 905), (230, 905), (230, 960), (300, 960), (300, 920), (360, 890), (420, 920), (420, 975),
            (480, 975), (480, 935), (WX1, 935), (WX1, WY1), (WX0, WY1)]
    hp.paint(Lw, np.array(roof, float), rgb('#0d1232'), tex=0.02, brush=0.1, form=0.0)
    for (x, y) in ((180, 930), (250, 985), (330, 945), (440, 1000), (500, 960)):
        hp.paint(Lw, hp.rrect(x, y, x + 12, y + 16, 2), rgb('#ffcf7a'), tex=0.0, form=0.0, brush=0.0)
    La = cv.layer(mode="add")
    glow(La, 470, 470, 120, 120, (0.18, 0.18, 0.24), 40)
    Lf = cv.layer(blur=0.5, brush=0.35)
    wood = rgb('#4a3428')
    for (x0, y0, x1, y1) in ((WX0 - 26, WY0 - 26, WX1 + 26, WY0), (WX0 - 26, WY0, WX0, WY1), (WX1, WY0, WX1 + 26, WY1),
                             ((WX0 + WX1) / 2 - 9, WY0, (WX0 + WX1) / 2 + 9, WY1), (WX0, 690, WX1, 706)):
        box(Lf, x0, y0, x1, y1, wood, r=3, ink_w=2.6)
    box(Lf, WX0 - 46, WY1, WX1 + 46, WY1 + 34, '#5a4030', r=5, ink_w=3)
    cur = rgb('#6e2230')
    hp.paint(Lf, hp.rrect(8, 300, 700, 316, 7), rgb('#2b2420'), ink=INK, ink_w=2.5)
    for x0, x1, hem in ((14, 140, 1180), (512, 650, 1190)):
        pts = [(x0, 306), (x1, 306)] + [(x1 - 6 + 8 * math.sin(k), y) for k, y in enumerate(np.linspace(380, hem, 6))] + \
              [(x1 - 4, hem + 10), ((x0 + x1) / 2, hem - 6), (x0 + 4, hem + 8)] + [(x0 + 6 * math.sin(k + 1), y) for k, y in enumerate(np.linspace(hem, 380, 6))]
        hp.paint(Lf, hp.catmull(pts, n=5), cur, hp.darker(cur, 0.6, 0.12), hp.lighter(cur, 0.3), shade_amt=0.18, light_amt=0.06, tex=0.05,
                 ink=INK, ink_w=3, brush_dir=math.pi / 2)
        for f in np.linspace(0.2, 0.8, 4):
            x = x0 + (x1 - x0) * f
            hp.stroke(Lf, hp.quad((x, 330), (x + 6, 760), (x - 4, hem - 10)), 7, hp.darker(cur, 0.62), taper=0.3, opacity=0.8)
    # A framed French flag on the wall
    Lp = cv.layer(blur=0.4, brush=0.25)
    box(Lp, 820, 300, 1180, 700, '#b8893a', r=6, ink_w=3.5, shade_amt=0.2, light_amt=0.12)
    for k, c in enumerate(('#2b4a9a', '#f2efe6', '#c0392b')):
        hp.paint(Lp, np.array([(848 + k * 101.3, 328), (848 + (k + 1) * 101.3, 328), (848 + (k + 1) * 101.3, 600), (848 + k * 101.3, 600)], float),
                 rgb(c), hp.darker(rgb(c), 0.8), shade_amt=0.1, tex=0.04, brush=0.3, brush_dir=math.pi / 2)
    hp.stroke(Lp, hp.rrect(848, 328, 1152, 600, 1), 2.5, INK, closed=True)
    hp.paint(Lp, hp.rrect(848, 616, 1152, 676, 3), rgb('#f2e8cf'), rgb('#cdbf9d'), shade_amt=0.1, tex=0.02, ink=INK, ink_w=2)
    put_text(Lp, "RÉPUBLIQUE FRANÇAISE", OSWALD, 26, '#2a2420', 1000, 646)
    glow(La, 1060, 1290, 520, 420, (0.4, 0.26, 0.08), 150)
    glow(La, 700, 1300, 420, 240, (0.16, 0.1, 0.03), 130)
    bg = hp.finish(cv, bg="#1d3029", grade=False, as_float=True, bloom=0.12)
    save_rgb('office_bg.png', bg)
    print(f'office background {time.time() - t0:.0f}s', flush=True)

    # ---- in front of Lustig: the desk, typewriter, letters, ink pad and the lamp ----
    cf = hp.Canvas(PW, PH, seed=72, light=LIGHT)
    Ld = cf.layer(brush=0.4)
    top = np.array([(-20, 1446), (PW + 20, 1436), (PW + 20, 1534), (-20, 1542)], float)
    hp.paint(Ld, top, rgb('#7a4a30'), rgb('#4e2e1f'), rgb('#bf8558'), shade_amt=0.08, light_amt=0.05, tex=0.05, form=0.3, ink=INK, ink_w=4,
             brush_dir=0.0)
    for k, y in enumerate((1462, 1483, 1506, 1522)):
        hp.stroke(Ld, [(-10, y + 3), (PW * 0.45, y + 1 + 2 * math.sin(k)), (PW + 10, y - 2)], 2.2, rgb('#5d3622'), opacity=0.55, taper=0.2)
    front = np.array([(-20, 1542), (PW + 20, 1534), (PW + 20, PH + 20), (-20, PH + 20)], float)
    hp.paint(Ld, front, rgb('#4f3222'), rgb('#2c1b12'), rgb('#714a30'), shade_amt=0.1, tex=0.05, form=0.25, ink=INK, ink_w=4, brush_dir=0.0)
    for (x0, x1) in ((60, 600), (700, 1240)):
        box(Ld, x0, 1600, x1, 1900, '#5a3a2a', r=10, ink_w=3.5, shade_amt=0.12, brush_dir=0.0)
        hp.paint(Ld, hp.rrect((x0 + x1) / 2 - 70, 1690, (x0 + x1) / 2 + 70, 1716, 12), rgb('#c9a46e'), rgb('#7a5a34'), rgb('#f3d9a3'),
                 shade_amt=0.2, light_amt=0.15, ink=INK, ink_w=2.5)
    # The typewriter on the left
    tw = rgb('#26262c')
    hp.paint(Ld, np.array([(70, 1500), (400, 1500), (380, 1380), (90, 1380)], float), tw, hp.darker(tw, 0.6), rgb('#6a6a78'), shade_amt=0.15,
             light_amt=0.12, tex=0.02, ink=INK, ink_w=3)
    hp.paint(Ld, hp.rrect(60, 1336, 410, 1384, 18), tw, light=rgb('#6a6a78'), light_amt=0.2, ink=INK, ink_w=3)
    hp.paint(Ld, np.array([(130, 1240), (340, 1232), (346, 1340), (124, 1344)], float), rgb('#f3eee2'), rgb('#cfc5ad'), shade_amt=0.1, tex=0.02,
             brush=0.1, ink=INK, ink_w=2)
    text_lines(Ld, 150, 320, 1262, 4, 16, 2, seed=3)
    for row in range(3):
        for k in range(9):
            x = 112 + k * 31 + row * 8
            y = 1404 + row * 28
            hp.paint(Ld, hp.ellipse(x, y, 11, 9, 12), rgb('#e9e4d8'), tex=0.0, form=0.0, brush=0.0, ink=INK, ink_w=2)
    # Letters and the red ink pad
    for (x0, y0, ang) in ((560, 1452, -4), (600, 1458, 3), (640, 1450, -1)):
        sheet = hp.rot(np.array([(x0, y0), (x0 + 230, y0), (x0 + 246, y0 + 66), (x0 + 12, y0 + 66)], float), math.radians(ang), (x0 + 120, y0 + 33))
        hp.paint(Ld, sheet, rgb('#f6f1e3'), rgb('#cfc5ad'), shade_amt=0.12, tex=0.02, brush=0.15, ink=INK, ink_w=2)
    hp.paint(Ld, np.array([(920, 1462), (1020, 1460), (1028, 1500), (914, 1502)], float), rgb('#3a2a24'), ink=INK, ink_w=2.5)
    hp.paint(Ld, np.array([(928, 1466), (1012, 1464), (1018, 1494), (922, 1496)], float), rgb('#b3262a'), rgb('#7a1517'), shade_amt=0.2, tex=0.02)
    # The green banker's lamp
    brass = rgb('#c9a24e')
    hp.paint(Ld, hp.ellipse(1130, 1478, 80, 20, 40), brass, hp.darker(brass, 0.6), hp.lighter(brass, 0.4), shade_amt=0.2, light_amt=0.15,
             ink=INK, ink_w=3)
    hp.stroke(Ld, [(1130, 1470), (1130, 1300)], 14, INK)
    hp.stroke(Ld, [(1130, 1470), (1130, 1300)], 8, brass)
    shade = np.array([(990, 1310), (1270, 1310), (1240, 1236), (1020, 1236)], float)
    hp.paint(Ld, hp.catmull(shade.tolist(), n=4), rgb('#2f7a4f'), rgb('#164029'), rgb('#7fd19a'), shade_amt=0.25, light_amt=0.15, ink=INK,
             ink_w=3.5)
    hp.paint(Ld, hp.ellipse(1130, 1312, 140, 12, 30), rgb('#fff1c4'), tex=0.0, form=0.0, brush=0.0, ink=INK, ink_w=2)
    Lg = cf.layer(mode="add")
    glow(Lg, 1130, 1330, 150, 40, (0.6, 0.5, 0.25), 18)
    glow(Lg, 900, 1490, 380, 70, (0.35, 0.22, 0.06), 50)
    save_rgba('office_fg.png', layers_rgba(cf))
    print(f'office foreground {time.time() - t0:.0f}s', flush=True)


# ---------- the grand hotel salon ----------
# The dealers sit behind a long table whose top edge runs across at y 1470 (salon_fg); without it, people stand on
# the carpet with their feet at about y 2180.
SALON_TABLE = 1470
SALON_FLOOR = 2180


def salon():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=81, light=LIGHT)
    L = cv.layer(blur=1.0, brush=0.3)
    gradient(L, 0, 0, PW, 1750, [(0, '#5a1822'), (0.4, '#7a2430'), (1, '#621b26')])
    for k in range(-30, 40):
        x = k * 70
        hp.stroke(L, [(x, 0), (x + 1750, 1750)], 2, rgb('#d6a84e'), opacity=0.16)
        hp.stroke(L, [(x, 0), (x - 1750, 1750)], 2, rgb('#d6a84e'), opacity=0.16)
    for i in range(0, 25):
        for j in range(0, 26):
            x, y = i * 70 + (35 if j % 2 else 0), j * 70
            if y < 1480:
                hp.paint(L, hp.ellipse(x, y, 7, 9, 10), rgb('#d9ad55'), tex=0.0, form=0.0, brush=0.0, opacity=0.55)
    hp.brush_over(L, hp.rrect(0, 0, PW, 1750, 0), 0.32, 110, angle=1.5, seed=5, warm="#ffd9a0", cool="#200508")
    gold, cream = rgb('#c99a3a'), rgb('#eadcbc')
    hp.paint(L, hp.rrect(-10, -10, PW + 10, 104, 0), cream, hp.darker(cream, 0.7), shade_amt=0.25, tex=0.03, ink=INK, ink_w=3)
    for x in np.arange(10, PW, 34):
        hp.paint(L, hp.rrect(x, 104, x + 18, 128, 1), cream, tex=0.0, brush=0.0, ink=INK, ink_w=1.8)
    hp.stroke(L, [(0, 132), (PW, 132)], 6, gold)
    # Wainscot and the carpet
    hp.paint(L, np.array([(0, 1480), (PW, 1480), (PW, 1745), (0, 1745)], float), cream, hp.darker(cream, 0.75), shade_amt=0.06, tex=0.04,
             form=0.15, brush_dir=0.0)
    for x in np.arange(30, PW, 250):
        hp.stroke(L, hp.rrect(x, 1520, x + 210, 1710, 6), 3, gold, closed=True, opacity=0.9)
    hp.paint(L, hp.rrect(-10, 1468, PW + 10, 1492, 3), gold, hp.darker(gold, 0.6), hp.lighter(gold, 0.4), shade_amt=0.25, light_amt=0.2, ink=INK, ink_w=2.5)
    floor = np.array([(0, 1745), (PW, 1745), (PW, PH), (0, PH)], float)
    gradient(L, 0, 1745, PW, PH, [(0, '#5e1620'), (1, '#7c2330')])
    hp.brush_over(L, floor, 0.3, 90, angle=0.0, seed=7, warm="#ffcf9a", cool="#1a0306")
    hp.paint(L, np.array([(0, 1790), (PW, 1790), (PW, 1822), (0, 1822)], float), gold, hp.darker(gold, 0.65), shade_amt=0.1, tex=0.04, brush=0.2)
    for x in np.arange(0, PW, 60):
        hp.paint(L, hp.ellipse(x + 30, 1806, 10, 7, 12), rgb('#7c2330'), tex=0.0, brush=0.0)
    for (x, y) in ((300, 2050), (980, 2050), (640, 2230)):
        hp.paint(L, hp.ellipse(x, y, 190, 60, 40), rgb('#9a3a3c'), tex=0.03, brush=0.2, opacity=0.6)
        hp.stroke(L, hp.ellipse(x, y, 190, 60, 40), 4, gold, closed=True, opacity=0.6)
    hp.stroke(L, [(0, 1745), (PW, 1745)], 4, INK)
    # Tall windows with gold drapes
    Lw = cv.layer(blur=1.6, brush=0.25)
    for (x0, x1) in ((40, 290), (1006, 1256)):
        win = np.vstack((hp.ellipse((x0 + x1) / 2, 420, (x1 - x0) / 2, 120, 30, math.pi, 2 * math.pi), [(x1, 1400), (x0, 1400)]))
        gradient(Lw, x0, 300, x1, 1400, [(0, '#7fa6bf'), (0.6, '#b4c9cc'), (1, '#d9cba6')], poly=win)
        for xx in np.linspace(x0, x1, 4)[1:-1]:
            hp.stroke(Lw, [(xx, 330), (xx, 1400)], 5, rgb('#f2ead6'))
        for yy in np.arange(560, 1400, 210):
            hp.stroke(Lw, [(x0, yy), (x1, yy)], 5, rgb('#f2ead6'))
        hp.stroke(Lw, win, 6, rgb('#f2ead6'), closed=True)
    Ld = cv.layer(blur=0.6, brush=0.4)
    drape = rgb('#c9973a')
    for (x0, x1) in ((40, 290), (1006, 1256)):
        for side in (0, 1):
            ex = x0 - 50 if side == 0 else x1 + 50
            ix = x0 + 40 if side == 0 else x1 - 40
            pts = [(ex, 250), (ix, 250), (ix + (30 if side == 0 else -30), 700), (ex + (60 if side == 0 else -60), 980),
                   (ix, 1250), (ix - (10 if side == 0 else -10), 1480), (ex, 1480)]
            hp.paint(Ld, hp.catmull(pts, n=6), drape, hp.darker(drape, 0.55, 0.1), hp.lighter(drape, 0.35), shade_amt=0.16, light_amt=0.08,
                     tex=0.05, ink=INK, ink_w=3, brush_dir=math.pi / 2)
            for f in np.linspace(0.2, 0.8, 4):
                xx = ex + (ix - ex) * f
                hp.stroke(Ld, hp.quad((xx, 270), (xx + (20 if side == 0 else -20), 900), (xx, 1460)), 6, hp.darker(drape, 0.55), taper=0.3, opacity=0.7)
            ty = 980
            hp.paint(Ld, hp.ellipse(ex + (60 if side == 0 else -60), ty, 22, 16, 16), rgb('#7a1f2b'), ink=INK, ink_w=2.5)
        hp.paint(Ld, hp.rrect(x0 - 80, 226, x1 + 80, 262, 10), gold, hp.darker(gold, 0.6), hp.lighter(gold, 0.4), shade_amt=0.2, light_amt=0.15,
                 ink=INK, ink_w=3)
    # The gilded mirror between the windows
    Lm = cv.layer(blur=0.6, brush=0.3)
    mx0, my0, mx1, my1 = 420, 330, 876, 1090
    hp.paint(Lm, hp.rrect(mx0, my0, mx1, my1, 30), gold, hp.darker(gold, 0.55, 0.1), hp.lighter(gold, 0.45), shade_amt=0.15, light_amt=0.15,
             tex=0.05, ink=INK, ink_w=4)
    gradient(Lm, mx0 + 34, my0 + 34, mx1 - 34, my1 - 34, [(0, '#a7b4bb'), (0.5, '#c9d2d0'), (1, '#9aa3a6')], poly=hp.rrect(mx0 + 34, my0 + 34, mx1 - 34, my1 - 34, 18))
    for k in range(3):
        hp.stroke(Lm, [(mx0 + 80 + 90 * k, my1 - 80), (mx0 + 260 + 90 * k, my0 + 90)], 18 - 4 * k, rgb('#f4f6f2'), opacity=0.32, taper=0.3)
    hp.stroke(Lm, hp.rrect(mx0 + 34, my0 + 34, mx1 - 34, my1 - 34, 18), 3, INK, closed=True)
    for (cx_, cy_) in ((mx0 + 20, my0 + 20), (mx1 - 20, my0 + 20), (mx0 + 20, my1 - 20), (mx1 - 20, my1 - 20), ((mx0 + mx1) / 2, my0 + 6)):
        hp.paint(Lm, hp.ellipse(cx_, cy_, 30, 26, 20), gold, hp.darker(gold, 0.55), hp.lighter(gold, 0.5), shade_amt=0.25, light_amt=0.2, ink=INK, ink_w=3)
    # Wall sconces
    for sx in (380, 916):
        hp.stroke(Lm, hp.quad((sx, 960), (sx - 30, 900), (sx, 850)), 8, INK)
        hp.stroke(Lm, hp.quad((sx, 960), (sx - 30, 900), (sx, 850)), 4, gold)
        hp.paint(Lm, hp.ellipse(sx, 966, 26, 12, 16), gold, ink=INK, ink_w=2.5)
        for dx in (-34, 0, 34):
            hp.paint(Lm, hp.rrect(sx + dx - 7, 790, sx + dx + 7, 846, 3), rgb('#f6f0de'), tex=0.0, brush=0.0, ink=INK, ink_w=2)
            hp.paint(Lm, hp.ellipse(sx + dx, 778, 8, 13, 12), rgb('#ffe9a8'), tex=0.0, form=0.0, brush=0.0)
        hp.stroke(Lm, [(sx - 34, 850), (sx + 34, 850)], 6, gold)
    # The chandelier
    Lc = cv.layer(blur=0.3, brush=0.25)
    hp.stroke(Lc, [(648, 120), (648, 230)], 6, INK)
    for k in range(6):
        hp.paint(Lc, hp.ellipse(648, 140 + k * 16, 7, 9, 10), gold, ink=INK, ink_w=1.5)
    hp.paint(Lc, hp.ellipse(648, 300, 190, 36, 50), gold, hp.darker(gold, 0.55), hp.lighter(gold, 0.45), shade_amt=0.2, light_amt=0.2, ink=INK, ink_w=3.5)
    hp.paint(Lc, hp.ellipse(648, 250, 40, 40, 30), gold, hp.darker(gold, 0.55), hp.lighter(gold, 0.45), shade_amt=0.2, light_amt=0.2, ink=INK, ink_w=3)
    for k in range(9):
        a = math.pi * k / 8
        x = 648 + 200 * math.cos(a)
        y = 300 - 30 * math.sin(a) * 0.3
        hp.paint(Lc, hp.rrect(x - 7, y - 58, x + 7, y - 6, 3), rgb('#f6f0de'), tex=0.0, brush=0.0, ink=INK, ink_w=2)
        hp.paint(Lc, hp.ellipse(x, y - 68, 8, 13, 12), rgb('#ffe9a8'), tex=0.0, form=0.0, brush=0.0)
    for k in range(13):
        x = 648 + 170 * math.cos(math.pi * k / 12)
        for j in range(3):
            hp.paint(Lc, hp.ellipse(x, 344 + j * 22, 6, 9, 10), rgb('#dff3ff'), tex=0.0, form=0.0, brush=0.0, ink=rgb('#6a8aa0'), ink_w=1.2)
    La = cv.layer(mode="add")
    glow(La, 648, 280, 330, 200, (0.45, 0.34, 0.16), 80)
    glow(La, 648, 700, 620, 620, (0.14, 0.08, 0.03), 200)
    for sx in (380, 916):
        glow(La, sx, 790, 110, 110, (0.35, 0.24, 0.1), 40)
    for (x0, x1) in ((40, 290), (1006, 1256)):
        glow(La, (x0 + x1) / 2, 900, 200, 500, (0.03, 0.03, 0.025), 90)
    bg = hp.finish(cv, bg="#7a2430", grade=False, as_float=True, bloom=0.14)
    save_rgb('salon_bg.png', bg)
    print(f'salon background {time.time() - t0:.0f}s', flush=True)


def salon_table():
    """The long meeting table with its white cloth, letters, a carafe and glasses, in front of the seated dealers."""
    t0 = time.time()
    cf = hp.Canvas(PW, PH, seed=82, light=LIGHT)
    Lt = cf.layer(brush=0.35)
    cloth = rgb('#f2eee4')
    top = np.array([(-20, SALON_TABLE), (PW + 20, SALON_TABLE), (PW + 20, SALON_TABLE + 70), (-20, SALON_TABLE + 70)], float)
    hp.paint(Lt, top, cloth, hp.darker(cloth, 0.82), shade_amt=0.06, tex=0.03, form=0.2, ink=INK, ink_w=3.5, brush_dir=0.0)
    hem = [(PW + 20, SALON_TABLE + 70)] + [(x, SALON_TABLE + 420 + 14 * math.sin(x / 40)) for x in np.linspace(PW + 20, -20, 40)] + [(-20, SALON_TABLE + 70)]
    hp.paint(Lt, np.array(hem, float), hp.darker(cloth, 0.95), hp.darker(cloth, 0.72), shade_amt=0.08, tex=0.04, form=0.25, ink=INK, ink_w=3.5,
             brush_dir=math.pi / 2)
    for x in np.arange(40, PW, 110):
        hp.stroke(Lt, hp.quad((x, SALON_TABLE + 80), (x + 8, SALON_TABLE + 260), (x - 4, SALON_TABLE + 410)), 5, hp.darker(cloth, 0.75),
                  taper=0.35, opacity=0.7)
    hp.stroke(Lt, [(-20, SALON_TABLE + 70), (PW + 20, SALON_TABLE + 70)], 3, hp.darker(cloth, 0.6))
    for mx in (262, 652, 1042):
        sheet = np.array([(mx - 100, SALON_TABLE + 12), (mx + 90, SALON_TABLE + 10), (mx + 110, SALON_TABLE + 56), (mx - 114, SALON_TABLE + 58)], float)
        hp.paint(Lt, sheet, rgb('#f6f1e3'), rgb('#d2c9b4'), shade_amt=0.1, tex=0.02, brush=0.1, ink=INK, ink_w=2)
        for j in range(3):
            yy = SALON_TABLE + 24 + j * 10
            hp.stroke(Lt, [(mx - 70 - 4 * j, yy), (mx + 60 + 4 * j, yy)], 2, rgb('#6b6560'), opacity=0.55)
        hp.paint(Lt, np.array([(mx - 100, SALON_TABLE + 14), (mx - 60, SALON_TABLE + 13), (mx - 62, SALON_TABLE + 20), (mx - 101, SALON_TABLE + 21)], float),
                 rgb('#2b4a9a'), tex=0.0, brush=0.0)
    glass = rgb('#dfeefa')
    for gx in (456, 846):
        hp.paint(Lt, np.array([(gx - 22, SALON_TABLE - 70), (gx + 22, SALON_TABLE - 70), (gx + 16, SALON_TABLE + 20), (gx - 16, SALON_TABLE + 20)], float),
                 glass, hp.rgb('#9fb6c8'), shade_amt=0.25, tex=0.0, brush=0.0, opacity=0.75, ink=INK, ink_w=2.5)
        hp.stroke(Lt, [(gx - 10, SALON_TABLE - 56), (gx - 8, SALON_TABLE + 6)], 4, rgb('#ffffff'), opacity=0.7)
    cx_ = 1180
    carafe = hp.catmull([(cx_ - 14, SALON_TABLE - 150), (cx_ + 14, SALON_TABLE - 150), (cx_ + 16, SALON_TABLE - 90), (cx_ + 52, SALON_TABLE - 30),
                         (cx_ + 46, SALON_TABLE + 20), (cx_ - 46, SALON_TABLE + 20), (cx_ - 52, SALON_TABLE - 30), (cx_ - 16, SALON_TABLE - 90)], n=6)
    hp.paint(Lt, carafe, glass, rgb('#9fb6c8'), shade_amt=0.25, tex=0.0, brush=0.0, opacity=0.8, ink=INK, ink_w=2.5)
    hp.stroke(Lt, [(cx_ - 26, SALON_TABLE - 30), (cx_ - 20, SALON_TABLE + 6)], 5, rgb('#ffffff'), opacity=0.7)
    save_rgba('salon_fg.png', layers_rgba(cf))
    print(f'salon table {time.time() - t0:.0f}s', flush=True)


# ---------- the night train ----------
# Lustig sits on the bench with his hips at about (520, 1560); the window (TRAIN_WIN) shows the landscape rushing by,
# drawn by edit.py between train_bg and the window frame (train_win).
TRAIN_WIN = (230, 400, 1066, 980)
TRAIN_SEAT = 1560


def train():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=91, light=LIGHT)
    L = cv.layer(blur=0.8, brush=0.35)
    wood = rgb('#6a3a24')
    gradient(L, 0, 0, PW, 1760, [(0, '#4a2818'), (0.5, '#6a3a24'), (1, '#4f2a1a')])
    for x0 in np.arange(-60, PW, 330):
        hp.paint(L, hp.rrect(x0 + 20, 60, x0 + 300, 360, 10), hp.lighter(wood, 0.08), hp.darker(wood, 0.6), shade_amt=0.12, tex=0.05,
                 brush_dir=math.pi / 2, ink=INK, ink_w=2.5)
        hp.paint(L, hp.rrect(x0 + 20, 1030, x0 + 300, 1080, 6), hp.lighter(wood, 0.05), tex=0.04, ink=INK, ink_w=2)
    hp.brush_over(L, hp.rrect(0, 0, PW, 1760, 0), 0.32, 100, angle=1.5, seed=9, warm="#ffcf9a", cool="#1a0a04")
    brass = rgb('#c9a24e')
    for y in (288, 330):
        hp.stroke(L, [(60, y), (1236, y)], 10, INK)
        hp.stroke(L, [(60, y), (1236, y)], 5, brass)
    for x in (90, 648, 1206):
        hp.stroke(L, [(x, 250), (x, 340)], 8, INK)
        hp.stroke(L, [(x, 250), (x, 340)], 4, brass)
    x0, y0, x1, y1 = TRAIN_WIN
    hp.paint(L, hp.rrect(x0, y0, x1, y1, 40), rgb('#101830'), tex=0.0, brush=0.0)
    # The wall lamp
    hp.paint(L, hp.rrect(1150, 640, 1176, 700, 6), brass, ink=INK, ink_w=2.5)
    hp.paint(L, hp.catmull([(1124, 600), (1202, 600), (1190, 650), (1136, 650)], n=4), rgb('#f6e2b0'), rgb('#d8b27a'), shade_amt=0.2, tex=0.0,
             brush=0.0, ink=INK, ink_w=2.5)
    # The green velvet bench, tufted, and the floor
    velvet = rgb('#2f5a45')
    back = np.array([(-20, 1070), (PW + 20, 1070), (PW + 20, 1530), (-20, 1530)], float)
    hp.paint(L, back, velvet, hp.darker(velvet, 0.55, 0.1), hp.lighter(velvet, 0.3), shade_amt=0.1, light_amt=0.06, tex=0.05, form=0.2,
             ink=INK, ink_w=3.5, brush_dir=0.0)
    for k, y in enumerate(np.arange(1130, 1500, 110)):
        for x in np.arange(40 + 60 * (k % 2), PW, 120):
            hp.paint(L, hp.ellipse(x, y, 8, 8, 12), hp.darker(velvet, 0.5), tex=0.0, brush=0.0)
            for a in (0.6, 2.2, 3.8, 5.4):
                hp.stroke(L, [(x, y), (x + 34 * math.cos(a), y + 34 * math.sin(a))], 2.5, hp.darker(velvet, 0.55), opacity=0.6, taper=0.4)
    cushion = np.array([(-20, 1520), (PW + 20, 1520), (PW + 20, 1660), (-20, 1660)], float)
    hp.paint(L, cushion, hp.lighter(velvet, 0.06), hp.darker(velvet, 0.5, 0.1), hp.lighter(velvet, 0.3), shade_amt=0.15, light_amt=0.1, tex=0.05,
             form=0.3, ink=INK, ink_w=3.5, brush_dir=0.0)
    hp.paint(L, np.array([(-20, 1660), (PW + 20, 1660), (PW + 20, 1770), (-20, 1770)], float), rgb('#3a2014'), tex=0.04, ink=INK, ink_w=3)
    gradient(L, 0, 1770, PW, PH, [(0, '#3b2a2a'), (1, '#4c3432')])
    hp.brush_over(L, np.array([(0, 1770), (PW, 1770), (PW, PH), (0, PH)], float), 0.3, 90, angle=0.0, seed=2)
    La = cv.layer(mode="add")
    glow(La, 1163, 625, 120, 120, (0.45, 0.32, 0.12), 40)
    glow(La, 900, 900, 600, 700, (0.12, 0.07, 0.02), 220)
    glow(La, 648, 1100, 520, 300, (0.05, 0.07, 0.14), 160)
    bg = hp.finish(cv, bg="#4a2818", grade=False, as_float=True, bloom=0.12)
    save_rgb('train_bg.png', bg)
    # ---- the window frame and curtains, laid over the landscape ----
    cf = hp.Canvas(PW, PH, seed=92, light=LIGHT)
    Lf = cf.layer(brush=0.35)
    ring = [hp.rrect(x0 - 40, y0 - 40, x1 + 40, y1 + 40, 60), hp.rrect(x0, y0, x1, y1, 40)]
    hp.paint(Lf, ring, wood, hp.darker(wood, 0.55), hp.lighter(wood, 0.3), shade_amt=0.12, light_amt=0.08, tex=0.05, ink=INK, ink_w=3.5)
    hp.stroke(Lf, hp.rrect(x0 - 8, y0 - 8, x1 + 8, y1 + 8, 46), 7, brass, closed=True)
    hp.stroke(Lf, hp.rrect(x0, y0, x1, y1, 40), 3, INK, closed=True)
    for k in range(3):
        hp.stroke(Lf, [(x0 + 90 + 120 * k, y1 - 60), (x0 + 260 + 120 * k, y0 + 70)], 22 - 6 * k, rgb('#dfe8ff'), opacity=0.08, taper=0.3)
    cur = rgb('#7a1f2b')
    for side in (0, 1):
        ex = x0 - 70 if side == 0 else x1 + 70
        ix = x0 + 60 if side == 0 else x1 - 60
        pts = [(ex, y0 - 70), (ix, y0 - 70), (ix + (20 if side == 0 else -20), y0 + 200), (ex + (50 if side == 0 else -50), y0 + 420),
               (ix - (20 if side == 0 else -20), y1 + 30), (ex, y1 + 60)]
        hp.paint(Lf, hp.catmull(pts, n=6), cur, hp.darker(cur, 0.55, 0.1), hp.lighter(cur, 0.3), shade_amt=0.16, light_amt=0.08, tex=0.05,
                 ink=INK, ink_w=3, brush_dir=math.pi / 2)
        hp.paint(Lf, hp.ellipse(ex + (50 if side == 0 else -50), y0 + 420, 20, 14, 16), brass, ink=INK, ink_w=2.5)
    hp.paint(Lf, hp.rrect(x0 - 100, y0 - 92, x1 + 100, y0 - 60, 10), brass, hp.darker(brass, 0.6), hp.lighter(brass, 0.4), shade_amt=0.2,
             light_amt=0.15, ink=INK, ink_w=3)
    save_rgba('train_win.png', layers_rgba(cf))
    print(f'train {time.time() - t0:.0f}s', flush=True)


# ---------- the prison cell ----------
# Lustig sits on the cot with his hips at about (430, 1600); the cell door's bars fill the right of the frame.
CELL_SEAT = 1600


def cell():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=101, light=LIGHT)
    L = cv.layer(blur=0.9, brush=0.35)
    gradient(L, 0, 0, PW, 1790, [(0, '#7f8783'), (0.5, '#949b96'), (1, '#7a817c')])
    for y in np.arange(120, 1790, 130):
        hp.stroke(L, [(0, y), (PW, y + 4)], 2.5, rgb('#6c736f'), opacity=0.5)
        for x in np.arange(80 + 140 * ((y // 130) % 2), PW, 280):
            hp.stroke(L, [(x, y), (x, y + 130)], 2.5, rgb('#6c736f'), opacity=0.45)
    hp.brush_over(L, hp.rrect(0, 0, PW, 1790, 0), 0.4, 110, angle=1.4, seed=3, warm="#e8eadf", cool="#2a3230")
    gradient(L, 0, 1790, PW, PH, [(0, '#6c716d'), (1, '#5a5f5c')])
    hp.brush_over(L, np.array([(0, 1790), (PW, 1790), (PW, PH), (0, PH)], float), 0.3, 90, angle=0.0, seed=4)
    hp.stroke(L, [(0, 1790), (PW, 1790)], 4, INK)
    for (pts) in (((140, 1900), (220, 1960), (260, 2100)), ((900, 2000), (980, 2060), (1000, 2200))):
        hp.stroke(L, list(pts), 3, rgb('#3e4240'), opacity=0.6, taper=0.3)
    # The high barred window and its beam of light
    wx0, wy0, wx1, wy1 = 420, 330, 700, 560
    gradient(L, wx0, wy0, wx1, wy1, [(0, '#cfe6f5'), (1, '#f4f2e6')])
    hp.stroke(L, hp.rrect(wx0, wy0, wx1, wy1, 4), 6, INK, closed=True)
    for x in np.linspace(wx0, wx1, 6)[1:-1]:
        hp.stroke(L, [(x, wy0), (x, wy1)], 12, INK)
        hp.stroke(L, [(x - 2, wy0), (x - 2, wy1)], 4, rgb('#6a6f74'))
    hp.paint(L, hp.rrect(wx0 - 20, wy1, wx1 + 20, wy1 + 26, 3), rgb('#a3aaa5'), rgb('#6c736f'), shade_amt=0.3, ink=INK, ink_w=2.5)
    # Tally marks scratched into the wall
    for g in range(4):
        gx, gy = 650 + (g % 2) * 120, 740 + (g // 2) * 150
        for k in range(4):
            hp.stroke(L, [(gx + k * 22, gy), (gx + k * 22 + 4, gy + 90)], 5, rgb('#e6e8e0'), opacity=0.85, taper=0.2)
        hp.stroke(L, [(gx - 12, gy + 70), (gx + 86, gy + 18)], 5, rgb('#e6e8e0'), opacity=0.85, taper=0.2)
    # The cot along the back wall
    Lc = cv.layer(brush=0.35)
    metal = rgb('#4a5052')
    for lx in (90, 780):
        hp.paint(Lc, hp.rrect(lx - 10, 1560, lx + 10, 1830, 3), metal, light=hp.lighter(metal, 0.4), light_amt=0.2, ink=INK, ink_w=2.5)
    hp.paint(Lc, hp.rrect(60, 1540, 820, 1580, 6), metal, hp.darker(metal, 0.6), hp.lighter(metal, 0.4), shade_amt=0.2, light_amt=0.15, ink=INK, ink_w=3)
    mat = rgb('#d6d0bf')
    hp.paint(Lc, hp.rrect(70, 1468, 812, 1548, 22), mat, hp.darker(mat, 0.72), hp.lighter(mat, 0.2), shade_amt=0.15, light_amt=0.08, tex=0.04,
             ink=INK, ink_w=3, brush_dir=0.0)
    for x in np.arange(110, 800, 60):
        hp.stroke(Lc, [(x, 1476), (x, 1544)], 3, rgb('#a9b4c2'), opacity=0.6)
    hp.paint(Lc, hp.catmull([(90, 1460), (250, 1440), (270, 1490), (100, 1510)], n=6), rgb('#eeeadf'), rgb('#bdb6a3'), shade_amt=0.2, tex=0.03,
             ink=INK, ink_w=3)
    blanket = rgb('#5d6650')
    hp.paint(Lc, hp.catmull([(600, 1462), (800, 1452), (820, 1540), (800, 1590), (600, 1600), (590, 1530)], n=6), blanket, hp.darker(blanket, 0.6),
             hp.lighter(blanket, 0.3), shade_amt=0.18, light_amt=0.08, tex=0.05, ink=INK, ink_w=3)
    for y in (1500, 1560):
        hp.stroke(Lc, [(606, y), (812, y - 8)], 3, hp.darker(blanket, 0.6), opacity=0.8)
    # The cell door's bars on the right
    Lb = cv.layer(brush=0.2)
    iron = rgb('#2c2f33')
    for x in np.arange(900, PW + 40, 96):
        hp.paint(Lb, hp.rrect(x - 13, 200, x + 13, 2304, 6), iron, hp.darker(iron, 0.6), rgb('#8a9096'), shade_amt=0.2, light_amt=0.25, tex=0.02,
                 ink=INK, ink_w=3)
    for y in (380, 1240, 2000):
        hp.paint(Lb, hp.rrect(870, y, PW + 20, y + 40, 6), iron, hp.darker(iron, 0.6), rgb('#8a9096'), shade_amt=0.2, light_amt=0.25,
                 ink=INK, ink_w=3)
    hp.paint(Lb, hp.rrect(880, 1180, 1010, 1330, 8), rgb('#3d4146'), light=rgb('#8a9096'), light_amt=0.2, ink=INK, ink_w=3)
    hp.paint(Lb, hp.ellipse(945, 1255, 16, 22, 16), INK, tex=0.0, brush=0.0)
    La = cv.layer(mode="add")
    beam = np.array([(wx0, wy1), (wx1, wy0 + 40), (wx1 + 380, 1790), (wx0 - 120, 1790)], float)
    hp.soft(La, beam, (0.1, 0.1, 0.08), 50, 1.0)
    hp.soft(La, hp.ellipse(560, 1900, 420, 120, 40), (0.1, 0.1, 0.08), 60, 1.0)
    bg = hp.finish(cv, bg="#8a918d", grade=False, as_float=True, bloom=0.1)
    save_rgb('cell_bg.png', bg)
    print(f'cell {time.time() - t0:.0f}s', flush=True)


# ---------- the sea off New York ----------
SEA_HORIZON = 1250


def sea():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=111, light=LIGHT)
    L = cv.layer(blur=1.2, brush=0.3)
    gradient(L, 0, 0, PW, SEA_HORIZON, [(0, '#87b2cf'), (0.6, '#cfdcd6'), (1, '#f2d3a6')])
    hp.brush_over(L, hp.rrect(0, 0, PW, SEA_HORIZON, 0), 0.3, 120, angle=0.05, seed=3, warm="#fff1d2", cool="#5a7a9a")
    for (x, y, rx, ry) in ((260, 420, 200, 56), (380, 390, 110, 44), (1000, 640, 230, 60)):
        hp.soft(L, hp.ellipse(x, y, rx, ry, 40), rgb('#fff6e6'), 18, 0.75)
    Lc = cv.layer(blur=2.2, brush=0.2)
    rng = np.random.default_rng(8)
    x = 0.0
    while x < 760:
        w = rng.uniform(30, 70)
        h = rng.uniform(40, 160) * (1.6 if 280 < x < 420 else 1.0)
        hp.paint(Lc, hp.rrect(x, SEA_HORIZON - h, x + w, SEA_HORIZON + 4, 2), rgb('#9fb1c0'), light=rgb('#d6dee2'), light_amt=0.15, tex=0.0, brush=0.0)
        x += w + rng.uniform(-6, 10)
    # The Statue of Liberty on her island
    Ls = cv.layer(blur=1.0, brush=0.2)
    sx, sb = 1010, SEA_HORIZON - 6
    green = rgb('#8fb3a6')
    hp.paint(Ls, hp.ellipse(sx, sb + 4, 150, 18, 30), rgb('#7d8f7a'), tex=0.0, brush=0.0)
    hp.paint(Ls, np.array([(sx - 50, sb), (sx + 50, sb), (sx + 34, sb - 90), (sx - 34, sb - 90)], float), rgb('#c9bfa9'), rgb('#9a8f78'),
             shade_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=1.6)
    body = hp.catmull([(sx - 26, sb - 90), (sx + 26, sb - 90), (sx + 20, sb - 170), (sx + 12, sb - 200), (sx - 12, sb - 200), (sx - 22, sb - 170)], n=5)
    hp.paint(Ls, body, green, hp.darker(green, 0.7), shade_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=1.6)
    hp.paint(Ls, hp.ellipse(sx, sb - 212, 13, 14, 16), green, ink=INK, ink_w=1.6)
    hp.stroke(Ls, [(sx + 10, sb - 196), (sx + 22, sb - 250), (sx + 26, sb - 286)], 9, green)
    hp.stroke(Ls, [(sx + 10, sb - 196), (sx + 22, sb - 250), (sx + 26, sb - 286)], 1.6, INK)
    hp.paint(Ls, hp.ellipse(sx + 27, sb - 296, 9, 12, 12), rgb('#f2c46a'), tex=0.0, brush=0.0, ink=INK, ink_w=1.4)
    for a in np.linspace(-2.6, -0.5, 5):
        hp.stroke(Ls, [(sx + 13 * math.cos(a), sb - 212 + 14 * math.sin(a)), (sx + 26 * math.cos(a), sb - 212 + 26 * math.sin(a))], 3, green)
    hp.stroke(Ls, [(sx - 14, sb - 170), (sx - 24, sb - 150)], 7, green)
    # The sea
    Lw = cv.layer(brush=0.3)
    gradient(Lw, 0, SEA_HORIZON, PW, PH, [(0, '#5f9cb0'), (0.3, '#3f8098'), (1, '#1f4f66')])
    hp.brush_over(Lw, np.array([(0, SEA_HORIZON), (PW, SEA_HORIZON), (PW, PH), (0, PH)], float), 0.35, 100, angle=0.0, seed=5,
                  warm="#e6f4f6", cool="#0a2230")
    y, k = SEA_HORIZON + 14, 0
    while y < PH:
        s = 1 + (y - SEA_HORIZON) / 260
        for x in np.arange(-40 + (k % 2) * 60 * s, PW + 40, 140 * s):
            xx = x + rng.uniform(-20, 20) * s
            hp.stroke(Lw, hp.quad((xx - 26 * s, y + 6 * s), (xx, y - 4 * s), (xx + 26 * s, y + 6 * s), 10), 2.2 * s, rgb('#d9eef2'),
                      opacity=0.55, taper=0.4)
        y += 22 * s
        k += 1
    hp.stroke(Lw, [(0, SEA_HORIZON), (PW, SEA_HORIZON)], 2, rgb('#e9f2ee'), opacity=0.8)
    for (gx, gy, gs) in ((300, 700, 1.0), (380, 640, 0.8), (820, 820, 0.7)):
        hp.stroke(Lw, [(gx - 22 * gs, gy - 6 * gs), (gx, gy + 6 * gs), (gx + 22 * gs, gy - 6 * gs)], 4 * gs, INK, taper=0.2)
    La = cv.layer(mode="add")
    glow(La, 320, SEA_HORIZON - 40, 420, 200, (0.22, 0.14, 0.05), 120)
    bg = hp.finish(cv, bg="#87b2cf", grade=False, as_float=True, bloom=0.12)
    save_rgb('sea_bg.png', bg)
    print(f'sea {time.time() - t0:.0f}s', flush=True)


# ---------- props ----------
# Props are saved at twice their design size (the painter's own resolution); edit.py places them at half scale.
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

    # The empty pocket lining Lustig pulls out (held at its top, about (65, 15))
    def pocket(L):
        lining = rgb('#f2efe6')
        shape = hp.catmull([(18, 14), (112, 10), (120, 58), (96, 104), (42, 110), (10, 62)], n=6)
        hp.paint(L, shape, lining, rgb('#c9c2b0'), shade_amt=0.15, tex=0.02, brush=0.0, ink=INK, ink_w=3)
        hp.stroke(L, hp.quad((40, 34), (60, 64), (52, 92)), 2.5, rgb('#b0a890'), opacity=0.8)
    sprite('pocket', 130, 120, pocket)

    # The FOR SALE placard on a stick (held at the stick, about (180, 520))
    def sign(L):
        hp.paint(L, hp.rrect(166, 220, 194, 632, 8), rgb('#9a6a40'), rgb('#6a4428'), rgb('#c99a68'), shade_amt=0.25, light_amt=0.15, ink=INK, ink_w=3)
        board = rgb('#f3e6c8')
        hp.paint(L, hp.rrect(18, 20, 342, 244, 10), board, hp.darker(board, 0.8), hp.lighter(board, 0.2), shade_amt=0.1, light_amt=0.06, tex=0.04,
                 brush=0.2, ink=INK, ink_w=4)
        hp.stroke(L, hp.rrect(34, 36, 326, 228, 6), 5, rgb('#b3262a'), closed=True)
        put_text(L, "EIFFEL TOWER", OSWALD, 30, '#2a2420', 180, 72)
        put_text(L, "FOR SALE", ANTON, 76, '#b3262a', 180, 158)
        for (x, y) in ((40, 40), (320, 40)):
            hp.paint(L, hp.ellipse(x, y, 7, 7, 10), rgb('#8a8f96'), ink=INK, ink_w=1.5)
    sprite('sign', 360, 640, sign)

    def sold(L):
        band = hp.catmull([(10, 30), (200, 18), (410, 24), (404, 70), (412, 124), (210, 132), (14, 128), (8, 76)], n=4)
        hp.paint(L, band, rgb('#d23a2f'), rgb('#9c2420'), rgb('#ff7a5c'), shade_amt=0.12, light_amt=0.1, tex=0.03, brush=0.25, ink=INK, ink_w=4)
        put_text(L, "SOLD!", ANTON, 92, '#fffaf0', 210, 76, stroke=2, stroke_color='#5a1010')
    sprite('sold', 420, 150, sold)

    # The 1925 newspaper; its tower picture gets the rust overlay ('rust') in edit.py
    paper = rgb('#efe6cf')

    def newspaper(L):
        rng = np.random.default_rng(2)
        edge = [(20 + rng.uniform(-3, 3), y) for y in np.linspace(20, 1100, 14)] + [(x, 1100 + rng.uniform(-3, 3)) for x in np.linspace(20, 820, 14)] + \
               [(820 + rng.uniform(-3, 3), y) for y in np.linspace(1100, 20, 14)] + [(x, 20 + rng.uniform(-3, 3)) for x in np.linspace(820, 20, 14)]
        hp.paint(L, np.array(edge), paper, rgb('#d4c39c'), rgb('#fbf4e0'), shade_amt=0.06, light_amt=0.04, tex=0.08, form=0.15, brush=0.25, ink=INK, ink_w=4)
        put_text(L, "NOUVELLES DE PARIS", TIMES_B, 64, '#1d1a17', 420, 92)
        hp.stroke(L, [(50, 140), (790, 140)], 5, INK)
        hp.stroke(L, [(50, 150), (790, 150)], 2, INK)
        put_text(L, "PARIS  —  1925", TIMES_B, 26, '#2a2622', 420, 172)
        hp.stroke(L, [(50, 194), (790, 194)], 2, INK)
        put_text(L, "LA TOUR EIFFEL", ANTON, 108, '#1d1a17', 420, 278)
        put_text(L, "TROP CHÈRE ?", ANTON, 92, '#1d1a17', 420, 398)
        hp.stroke(L, [(50, 462), (790, 462)], 3, INK)
        hp.paint(L, hp.rrect(60, 486, 470, 1040, 2), rgb('#f6efdc'), tex=0.02, brush=0.0, ink=INK, ink_w=3)
        g = tower_geometry(265, 1010, 480)
        paint_tower(L, g, base='#f6efdc', ink_w=2.6, lattice='#2a2420', lattice_w=1.6, lattice_op=0.8, fill=0.0)
        for k in range(14):
            hp.stroke(L, [(70, 1012 + k * 2), (460, 1012 + k * 2)], 1.2, rgb('#2a2420'), opacity=0.25)
        put_text(L, "LA ROUILLE GAGNE", OSWALD, 34, '#1d1a17', 640, 512)
        text_lines(L, 500, 780, 560, 16, 24, 3, col='#3a3530', seed=4, opacity=0.6)
        text_lines(L, 60, 780, 1062, 2, 22, 3, col='#3a3530', seed=5, opacity=0.6)
        hp.stroke(L, [(486, 486), (486, 1040)], 2, INK, opacity=0.7)
    sprite('newspaper', 840, 1120, newspaper)

    def rust(L):
        rng = np.random.default_rng(9)
        g = tower_geometry(265, 1010, 480)

        for _ in range(48):
            h = rng.uniform(0.02, 0.8)
            y = 1010 - h * 480
            wv = float(np.interp(h, TOWER_HS, TOWER_WS)) * 480
            x = 265 + rng.uniform(-1.0, 1.0) * wv
            r = rng.uniform(9, 19) * (1.25 - h)
            blob = hp.catmull([(x + r * math.cos(a) * rng.uniform(0.7, 1.3), y + r * math.sin(a) * rng.uniform(0.7, 1.3)) for a in np.linspace(0, 6.28, 7)[:-1]], n=4)
            hp.paint(L, blob, rgb('#b5562a'), rgb('#7a2f14'), shade_amt=0.25, tex=0.0, brush=0.0, opacity=0.9)
            if rng.random() < 0.4:
                hp.stroke(L, [(x, y + r * 0.6), (x + rng.uniform(-2, 2), y + r * 0.6 + rng.uniform(10, 26))], 3, rgb('#9a4220'), taper=0.4, opacity=0.8)

    sprite('rust', 840, 1120, rust, brush=0.0)

    # A faked government letter
    def letter(L):
        p = rgb('#f6f1e3')
        hp.paint(L, hp.rrect(12, 12, 308, 408, 3), p, rgb('#d6ccb2'), rgb('#ffffff'), shade_amt=0.08, light_amt=0.05, tex=0.03, brush=0.15, ink=INK, ink_w=3)
        put_text(L, "RÉPUBLIQUE FRANÇAISE", SERIF_B, 17, '#1d2a4a', 160, 44)
        for k, c in enumerate(('#2b4a9a', '#f2efe6', '#c0392b')):
            hp.paint(L, np.array([(96 + k * 43, 62), (96 + (k + 1) * 43, 62), (96 + (k + 1) * 43, 70), (96 + k * 43, 70)], float), rgb(c), tex=0.0, brush=0.0)
        text_lines(L, 40, 280, 104, 9, 22, 2.5, col='#4a4540', seed=6, opacity=0.65)
        hp.stroke(L, hp.catmull([(176, 350), (196, 330), (206, 352), (222, 334), (240, 356), (262, 338), (284, 344)], closed=False, n=6), 3, rgb('#1d2a4a'))
    sprite('letter', 320, 420, letter)

    # The rubber stamp (held at its neck, about (70, 95))
    def stamp(L):
        wood = rgb('#8a5a34')
        hp.paint(L, hp.rrect(56, 64, 84, 124, 6), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.35), shade_amt=0.25, light_amt=0.2, ink=INK, ink_w=2.5)
        hp.paint(L, hp.ellipse(70, 46, 40, 32, 30), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.4), shade_amt=0.22, light_amt=0.2, ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(18, 118, 122, 168, 6), rgb('#5a3a22'), rgb('#3a2414'), rgb('#8a5a34'), shade_amt=0.2, light_amt=0.15, ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(22, 166, 118, 184, 3), rgb('#b8322c'), rgb('#7a1a16'), shade_amt=0.2, ink=INK, ink_w=2.5)
    sprite('stamp', 140, 200, stamp)

    def stampmark(d, s):
        d.ellipse((10 * s, 10 * s, 290 * s, 140 * s), outline=255, width=7 * s)
        d.ellipse((22 * s, 22 * s, 278 * s, 128 * s), outline=255, width=3 * s)
        f = ImageFont.truetype(font(OSWALD), 50 * s)
        d.text((150 * s, 76 * s), "OFFICIEL", font=f, fill=255, anchor="mm")
        for x in (48, 252):
            d.regular_polygon((x * s, 75 * s, 10 * s), 5, fill=255)
    if not only or 'stampmark' in only:
        save_rgba('stampmark.png', ink_stamp(300, 150, stampmark, '#c0282a', seed=3))

    def topsecret(d, s):
        d.rectangle((8 * s, 8 * s, 632 * s, 212 * s), outline=255, width=9 * s)
        d.rectangle((24 * s, 24 * s, 616 * s, 196 * s), outline=255, width=4 * s)
        f = ImageFont.truetype(font(ANTON), 132 * s)
        d.text((320 * s, 112 * s), "TOP SECRET", font=f, fill=255, anchor="mm")
    if not only or 'topsecret' in only:
        save_rgba('topsecret.png', ink_stamp(640, 220, topsecret, '#c0282a', seed=4))

    # The easel with a drawing of the tower (the red X is drawn in edit.py)
    def easel(L):
        wood = rgb('#8a5a34')
        hp.paint(L, hp.rrect(336, 120, 364, 1480, 6), hp.darker(wood, 0.75), ink=INK, ink_w=3)
        for (a, b) in (((120, 1480), (300, 70)), ((580, 1480), (400, 70))):
            d = np.array(b, float) - a
            n = np.array((-d[1], d[0])) / np.linalg.norm(d) * 16
            hp.paint(L, np.array([np.array(a) + n, np.array(a) - n, np.array(b) - n, np.array(b) + n]), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.35),
                     shade_amt=0.25, light_amt=0.15, tex=0.04, ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(70, 1000, 630, 1032, 6), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.35), shade_amt=0.25, light_amt=0.15, ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(84, 240, 616, 1004, 6), rgb('#5a3a22'), ink=INK, ink_w=3)
        sheet = rgb('#f6f1e3')
        hp.paint(L, hp.rrect(100, 254, 600, 992, 3), sheet, rgb('#d6ccb2'), rgb('#ffffff'), shade_amt=0.06, light_amt=0.04, tex=0.03, brush=0.15,
                 ink=INK, ink_w=2.5)
        hp.paint(L, hp.rrect(310, 236, 390, 272, 6), rgb('#8a8f96'), rgb('#4a4f56'), shade_amt=0.25, ink=INK, ink_w=2.5)
        put_text(L, "TOUR EIFFEL", OSWALD, 44, '#1d2a4a', 350, 318)
        g = tower_geometry(350, 950, 580)
        paint_tower(L, g, base='#f6f1e3', ink_w=3, lattice='#1d2a4a', lattice_w=1.8, lattice_op=0.85, fill=0.0)
        put_text(L, "FER", OSWALD, 30, '#1d2a4a', 520, 640)
        hp.stroke(L, [(500, 660), (400, 720)], 2.5, rgb('#1d2a4a'))
    sprite('easel', 700, 1500, easel)

    # A fat envelope of cash
    def envelope(L):
        for k, (dx, c) in enumerate(((70, '#b9d8a6'), (130, '#f2c9d4'), (190, '#b9d8a6'))):
            hp.paint(L, hp.rot(hp.rrect(dx - 40, 10, dx + 40, 90, 3), math.radians(-8 + 8 * k), (dx, 50)), rgb(c), hp.darker(rgb(c), 0.75),
                     shade_amt=0.15, tex=0.02, brush=0.0, ink=INK, ink_w=2)
        kraft = rgb('#c9a46e')
        body = hp.catmull([(16, 50), (160, 44), (304, 50), (308, 128), (300, 202), (160, 208), (20, 202), (12, 128)], n=6)
        hp.paint(L, body, kraft, hp.darker(kraft, 0.7), hp.lighter(kraft, 0.3), shade_amt=0.15, light_amt=0.1, tex=0.05, form=0.25, brush=0.25,
                 ink=INK, ink_w=3.5)
        hp.stroke(L, [(18, 52), (160, 128), (302, 52)], 3, hp.darker(kraft, 0.55))
    sprite('envelope', 320, 220, envelope)

    # A bundle of banknotes with a paper band
    def cash(L):
        for k in range(4):
            c = rgb('#b9d8a6') if k % 2 == 0 else rgb('#a9cf96')
            hp.paint(L, hp.rrect(12 + k * 2, 16 + k * 10, 188 - k * 2, 64 + k * 10, 4), c, hp.darker(c, 0.75), shade_amt=0.15, tex=0.02, brush=0.0,
                     ink=INK, ink_w=2.2)
        hp.paint(L, hp.rrect(80, 12, 120, 98, 2), rgb('#efe2bc'), rgb('#c9b78a'), shade_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=2)
    sprite('cash', 200, 110, cash)

    # The suitcase stuffed with cash (open toward us)
    def suitcase(L):
        leather = rgb('#7a4a2a')
        hp.paint(L, hp.rrect(60, 20, 660, 250, 22), leather, hp.darker(leather, 0.6), hp.lighter(leather, 0.35), shade_amt=0.15, light_amt=0.1,
                 tex=0.05, ink=INK, ink_w=4)
        hp.paint(L, hp.rrect(84, 44, 636, 236, 14), rgb('#7a1f2b'), rgb('#4a0f18'), shade_amt=0.15, tex=0.04, ink=INK, ink_w=3)
        for row in range(3):
            for k in range(5):
                x = 110 + k * 104 + (row % 2) * 30
                y = 190 + row * 34
                c = rgb(['#b9d8a6', '#a9cf96', '#c4e0b0'][(k + row) % 3])
                hp.paint(L, hp.rrect(x, y, x + 96, y + 52, 4), c, hp.darker(c, 0.7), shade_amt=0.15, tex=0.02, brush=0.0, ink=INK, ink_w=2.2)
                hp.paint(L, hp.rrect(x + 38, y - 2, x + 58, y + 54, 2), rgb('#efe2bc'), tex=0.0, brush=0.0, ink=INK, ink_w=1.6)
        hp.paint(L, hp.rrect(30, 280, 690, 500, 20), leather, hp.darker(leather, 0.6), hp.lighter(leather, 0.35), shade_amt=0.15, light_amt=0.1,
                 tex=0.05, ink=INK, ink_w=4)
        hp.stroke(L, [(40, 330), (680, 330)], 3, hp.darker(leather, 0.5))
        brass = rgb('#d9b04a')
        for x in (180, 540):
            hp.paint(L, hp.rrect(x - 24, 270, x + 24, 312, 5), brass, hp.darker(brass, 0.6), hp.lighter(brass, 0.4), shade_amt=0.25, light_amt=0.2, ink=INK, ink_w=2.5)
        for (x, y) in ((30, 280), (690, 280), (30, 500), (690, 500)):
            hp.paint(L, hp.ellipse(x, y, 22, 22, 16), brass, hp.darker(brass, 0.6), shade_amt=0.25, ink=INK, ink_w=2.5)
    sprite('suitcase', 720, 520, suitcase)

    # A counterfeit dollar bill
    def banknote(L):
        g = rgb('#bcd9a8')
        hp.paint(L, hp.rrect(10, 10, 370, 160, 6), g, hp.darker(g, 0.75), shade_amt=0.1, tex=0.03, brush=0.15, ink=INK, ink_w=3)
        hp.stroke(L, hp.rrect(24, 24, 356, 146, 4), 3, rgb('#4f7a45'), closed=True)
        hp.paint(L, hp.ellipse(190, 85, 46, 52, 30), rgb('#d9ebcb'), tex=0.0, brush=0.0, ink=rgb('#4f7a45'), ink_w=3)
        hp.stroke(L, hp.ellipse(190, 76, 16, 18, 20), 3, rgb('#4f7a45'), closed=True)
        hp.stroke(L, hp.quad((166, 120), (190, 100), (214, 120)), 3, rgb('#4f7a45'))
        for (x, y) in ((52, 50), (328, 50), (52, 122), (328, 122)):
            put_text(L, "$", OSWALD, 34, '#3f6a38', x, y)
        put_text(L, "FAKE", ANTON, 58, '#d23a2f', 190, 88, rot=-14, opacity=0.85)
    sprite('banknote', 380, 170, banknote)

    def coin(L):
        gold = rgb('#e8b84a')
        hp.paint(L, hp.ellipse(55, 55, 46, 46, 40), gold, hp.darker(gold, 0.6), hp.lighter(gold, 0.45), shade_amt=0.2, light_amt=0.2, tex=0.02, ink=INK, ink_w=3)
        hp.stroke(L, hp.ellipse(55, 55, 34, 34, 40), 3, hp.darker(gold, 0.6), closed=True)
        put_text(L, "F", ANTON, 44, '#8a5a14', 55, 55)
    sprite('coin', 110, 110, coin)

    # A moth (two wing positions) flying out of an empty pocket
    for k in range(2):
        def moth(L, k=k):
            wing = rgb('#b8a88a')
            for side in (-1, 1):
                if k == 0:
                    pts = [(85, 64), (85 + side * 70, 14), (85 + side * 78, 50), (85 + side * 40, 76)]
                else:
                    pts = [(85, 64), (85 + side * 74, 84), (85 + side * 60, 108), (85 + side * 26, 84)]
                hp.paint(L, hp.catmull(pts, n=5), wing, hp.darker(wing, 0.7), shade_amt=0.15, tex=0.03, brush=0.0, ink=INK, ink_w=2.5)
                hp.paint(L, hp.ellipse(85 + side * 40, 52 if k == 0 else 88, 7, 7, 10), hp.darker(wing, 0.6), tex=0.0, brush=0.0)
            hp.paint(L, hp.ellipse(85, 66, 9, 22, 16), rgb('#6a5a48'), ink=INK, ink_w=2)
            for side in (-1, 1):
                hp.stroke(L, hp.quad((85 + side * 3, 46), (85 + side * 10, 30), (85 + side * 20, 24)), 2, INK)
        sprite(f'moth{k}', 170, 120, moth, brush=0.0)

    # The death certificate (the occupation is typed in edit.py at CERT_OCC)
    def certificate(L):
        p = rgb('#f4efe2')
        hp.paint(L, hp.rrect(20, 20, 820, 1100, 4), p, rgb('#d6ccb2'), rgb('#ffffff'), shade_amt=0.06, light_amt=0.04, tex=0.05, brush=0.2, ink=INK, ink_w=4)
        hp.stroke(L, hp.rrect(44, 44, 796, 1076, 3), 3, rgb('#5a4a3a'), closed=True)
        hp.stroke(L, hp.rrect(54, 54, 786, 1066, 3), 1.5, rgb('#5a4a3a'), closed=True)
        put_text(L, "CERTIFICATE OF DEATH", TIMES_B, 58, '#1d1a17', 420, 132)
        hp.stroke(L, [(110, 182), (730, 182)], 3, INK)
        fields = (("NAME", 300, "Victor Lustig"), ("YEAR OF DEATH", 420, "1947"), ("OCCUPATION", 560, ""), ("PLACE", 700, None), ("CAUSE", 800, None))
        for label, y, val in fields:
            put_text(L, label + ":", TIMES_B, 34, '#2a2622', 100 + len(label) * 11.5, y)
            x0 = 120 + len(label) * 23
            hp.stroke(L, [(x0, y + 26), (760, y + 26)], 2, rgb('#5a4a3a'), opacity=0.8)
            if val:
                put_text(L, val, TYPE, 40, '#1d1a17', x0 + 30 + len(val) * 12, y + 2)
            elif val is None:
                hp.stroke(L, hp.catmull([(x0 + 20, y + 10), (x0 + 60, y - 6), (x0 + 110, y + 12), (x0 + 170, y - 4), (x0 + 230, y + 8)], closed=False, n=6),
                          3, rgb('#3a3a5a'), opacity=0.7)
        hp.paint(L, hp.ellipse(640, 960, 80, 80, 40), rgb('#e9e2cf'), rgb('#bdb08e'), shade_amt=0.2, tex=0.02, brush=0.0, ink=rgb('#8a7a5a'), ink_w=3)
        hp.stroke(L, hp.ellipse(640, 960, 62, 62, 40), 2, rgb('#8a7a5a'), closed=True)
        hp.stroke(L, hp.catmull([(150, 980), (190, 950), (210, 990), (250, 955), (290, 985), (340, 960)], closed=False, n=6), 3, rgb('#2a2a4a'))
        hp.stroke(L, [(130, 1006), (380, 1006)], 2, rgb('#5a4a3a'), opacity=0.8)
    sprite('certificate', 840, 1120, certificate)

    # The steamship to America, seen from the side, sailing right
    def ship(L):
        hull_c = rgb('#25222a')
        hull = hp.catmull([(40, 300), (600, 312), (1150, 270), (1100, 440), (600, 470), (130, 450)], n=8)
        hp.paint(L, hull, hull_c, hp.darker(hull_c, 0.6), rgb('#5a5866'), shade_amt=0.1, light_amt=0.12, tex=0.03,
                 ink=INK, ink_w=4)
        hp.stroke(L, hp.catmull([(120, 430), (600, 450), (1110, 420)], closed=False, n=8), 10, rgb('#a8322c'))
        for x in np.arange(200, 1060, 60):
            hp.paint(L, hp.ellipse(x, 360 - (x - 600) * 0.03 * (x > 600), 9, 9, 12), rgb('#f2e6c4'), tex=0.0, brush=0.0, ink=INK, ink_w=2)
        white = rgb('#f2efe6')
        hp.paint(L, hp.rrect(260, 214, 900, 306, 6), white, hp.darker(white, 0.75), shade_amt=0.15, tex=0.03, ink=INK, ink_w=3)
        hp.paint(L, hp.rrect(360, 160, 780, 218, 6), white, hp.darker(white, 0.75), shade_amt=0.15, tex=0.03, ink=INK, ink_w=3)
        for x in np.arange(290, 880, 46):
            hp.paint(L, hp.rrect(x, 236, x + 26, 262, 3), rgb('#4a5a78'), tex=0.0, brush=0.0)
        for fx in (450, 650):
            hp.paint(L, np.array([(fx - 38, 160), (fx + 38, 160), (fx + 26, 40), (fx - 46, 40)], float), rgb('#c0392b'), rgb('#7a1f17'), rgb('#ff7a5c'),
                     shade_amt=0.15, light_amt=0.1, tex=0.03, ink=INK, ink_w=3)
            hp.paint(L, np.array([(fx - 44, 70), (fx + 30, 70), (fx + 26, 40), (fx - 46, 40)], float), INK, tex=0.0, brush=0.0)
        for mx in (180, 1000):
            hp.stroke(L, [(mx, 300), (mx + 10, 30)], 6, INK)
        hp.stroke(L, [(190, 40), (40, 300)], 2, INK, opacity=0.7)
        hp.stroke(L, [(1010, 40), (1150, 272)], 2, INK, opacity=0.7)
        hp.stroke(L, [(190, 40), (1010, 40)], 2, INK, opacity=0.6)
        hp.stroke(L, hp.catmull([(40, 288), (600, 300), (1150, 258)], closed=False, n=8), 3, INK)
        for x in np.arange(60, 1140, 30):
            hp.stroke(L, [(x, 300 - (x - 600) * 0.06 * (x > 600) - 4), (x, 284 - (x - 600) * 0.06 * (x > 600) - 4)], 2, INK)
    sprite('ship', 1200, 520, ship)

    def whistle(L):
        brass = rgb('#d9b04a')
        hp.paint(L, hp.rrect(10, 26, 70, 46, 6), brass, hp.darker(brass, 0.6), hp.lighter(brass, 0.4), shade_amt=0.25, light_amt=0.2, ink=INK, ink_w=2.5)
        hp.paint(L, hp.ellipse(84, 38, 26, 22, 20), brass, hp.darker(brass, 0.6), hp.lighter(brass, 0.4), shade_amt=0.25, light_amt=0.2, ink=INK, ink_w=2.5)
        hp.paint(L, hp.ellipse(80, 30, 7, 5, 10), INK, tex=0.0, brush=0.0)
    sprite('whistle', 120, 70, whistle)

    # A cartoon weight for "seven thousand tons"
    def weight(L):
        iron = rgb('#3a3a42')
        hp.stroke(L, hp.ellipse(260, 96, 78, 66, 40, math.pi, 2 * math.pi), 30, INK)
        hp.stroke(L, hp.ellipse(260, 96, 78, 66, 40, math.pi, 2 * math.pi), 18, rgb('#5a5a64'))
        hp.paint(L, np.array([(90, 130), (430, 130), (500, 460), (20, 460)], float), iron, hp.darker(iron, 0.6), rgb('#8a8a96'), shade_amt=0.15,
                 light_amt=0.15, tex=0.04, ink=INK, ink_w=5)
        put_text(L, "7,000", ANTON, 110, '#f6f1e3', 260, 250)
        put_text(L, "TONS", ANTON, 84, '#f6f1e3', 260, 372)
    sprite('weight', 520, 480, weight)

    # The night landscape strip for the train window (tiles left to right)
    def nightstrip(L):
        W = 1800
        gradient(L, 0, 0, W, 580, [(0, '#0b1430'), (0.6, '#1f2f5c'), (1, '#2c3f70')])
        rng = np.random.default_rng(11)
        for _ in range(70):
            x, y = rng.uniform(0, W), rng.uniform(0, 300)
            r = rng.uniform(1.0, 2.4)
            glow(L, x, y, r, r, '#fff4d6', 0.5, rng.uniform(0.4, 1.0))
        xs = np.linspace(0, W, 90)
        far = 380 + 30 * np.sin(xs / W * 2 * math.pi * 3) + 18 * np.sin(xs / W * 2 * math.pi * 7 + 1)
        hp.paint(L, np.vstack((np.stack((xs, far), 1), [(W, 580), (0, 580)])), rgb('#1b2650'), tex=0.02, brush=0.2, form=0.0)
        near = 470 + 22 * np.sin(xs / W * 2 * math.pi * 5 + 2) + 10 * np.sin(xs / W * 2 * math.pi * 11)
        hp.paint(L, np.vstack((np.stack((xs, near), 1), [(W, 580), (0, 580)])), rgb('#111a38'), tex=0.02, brush=0.2, form=0.0)
        for x in (260, 900, 1460):
            yb = 470 + 22 * math.sin(x / W * 2 * math.pi * 5 + 2) + 10 * math.sin(x / W * 2 * math.pi * 11)
            hp.paint(L, np.array([(x - 40, yb + 4), (x + 40, yb + 4), (x + 40, yb - 46), (x, yb - 76), (x - 40, yb - 46)], float), rgb('#0c1229'),
                     tex=0.0, brush=0.0)
            hp.paint(L, hp.rrect(x - 12, yb - 34, x + 6, yb - 16, 2), rgb('#ffcf7a'), tex=0.0, form=0.0, brush=0.0)
        for x in np.arange(60, W, 150):
            yb = 470 + 22 * math.sin(x / W * 2 * math.pi * 5 + 2) + 10 * math.sin(x / W * 2 * math.pi * 11)
            r = rng.uniform(26, 40)
            hp.paint(L, hp.ellipse(x, yb - r * 0.7, r * 0.75, r, 20), rgb('#0e1631'), tex=0.0, brush=0.0)
    sprite('nightstrip', 1800, 580, nightstrip, brush=0.0)
    print(f'props {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    which = sys.argv[1:] or ['street', 'office', 'salon', 'salon_table', 'train', 'cell', 'sea', 'props']
    for name in which:
        if name.startswith("props="):
            props(set(name[6:].split(",")))
        else:
            globals()[name]()
