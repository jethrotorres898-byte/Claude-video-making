"""Paints the sets and props for "Australia went to war with emus... and lost" (Zaxfacts) with lib/handpaint.py, in
the painted-stickman style (projects/plant-fact/STYLE.md): a Western Australian wheat paddock in 1932 (a farmhouse,
a wire fence, gum trees), an outback dam with a windmill, the dirt track for the truck chase, and the props: a Lewis
gun and its tall tripod, the ammunition crate, a 1930s truck and its wheel, the farmers' sign, a fence panel, a white
flag, a slouch hat for the emu and the CALLED OFF stamp.

Sets are 1296x2304 (1.2x the 1080x1920 video, so the camera can push in without blur) and saved ungraded: edit.py
composites the characters and grades every finished frame. Backgrounds are 16-bit RGB PNGs; layers in front of the
characters and the props are 16-bit RGBA PNGs (straight alpha). Props are saved at twice their design size.

Usage: python art.py [paddock] [dam] [track] [props] [props=name,name]   (no arguments: everything)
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
    p = os.path.join(ROOT, 'assets', 'fonts', name)
    if os.path.exists(p):
        return p
    p = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts', name)
    return p if os.path.exists(p) else os.path.join(ROOT, 'assets', 'fonts', 'Oswald-Bold.ttf')


ANTON, OSWALD, MARKER = 'Anton-Regular.ttf', 'Oswald-Bold.ttf', 'PermanentMarker.ttf'


# ---------- helpers (as in projects/eiffel-con/art.py) ----------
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


def ink_stamp(w, h, draw, color, seed=0):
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


# ---------- the bush ----------
def gum_tree(L, x, base, h, seed=0, col='#7c8f5a'):
    """A eucalyptus: a pale, crooked trunk and a few loose, olive clumps of leaves."""
    rng = np.random.default_rng(seed)
    trunk = hp.catmull([(x - 0.05 * h, base), (x + 0.05 * h, base), (x + 0.03 * h, base - 0.45 * h), (x + 0.08 * h, base - 0.7 * h),
                        (x + 0.04 * h, base - 0.72 * h), (x - 0.02 * h, base - 0.5 * h), (x - 0.03 * h, base - 0.3 * h)], n=5)
    hp.paint(L, trunk, rgb('#e6dccb'), rgb('#a89a86'), shade_amt=0.25, tex=0.04, brush=0.3, brush_dir=math.pi / 2, ink=INK, ink_w=2.5)
    for k in range(5):
        cx = x + rng.uniform(-0.28, 0.32) * h
        cy = base - h * rng.uniform(0.62, 0.95)
        c = rgb(col)
        hp.paint(L, hp.ellipse(cx, cy, rng.uniform(0.16, 0.24) * h, rng.uniform(0.1, 0.15) * h, 30), c, hp.darker(c, 0.6), hp.lighter(c, 0.3),
                 shade_amt=0.22, light_amt=0.1, tex=0.05, brush=0.45, ink=INK, ink_w=2.5)


def bush(L, x, y, w, h, col='#8a9a72', seed=0, ink_w=2.5):
    """A dome of saltbush sitting on the ground at (x, y): overlapping leafy puffs, lit from above, with a contact
    shadow and a few dark gaps between the puffs."""
    rng = np.random.default_rng(seed)
    hp.soft(L, hp.ellipse(x, y, 0.56 * w, 0.06 * w + 3, 24), rgb('#3a2014'), max(2.0, 0.03 * w), 0.4)
    dome = [hp.rrect(x - 0.46 * w, y - 0.35 * h, x + 0.46 * w, y, 0.08 * w), hp.ellipse(x, y, 0.44 * w, 0.8 * h, 40, math.pi, 2 * math.pi)]
    puffs = []
    n = 6
    for k in range(n):
        u = (k + 0.5) / n
        r = rng.uniform(0.15, 0.2) * w
        top = h * math.sqrt(max(0.0, 1 - (2 * u - 1) ** 2))
        puffs.append(hp.ellipse(x + (u - 0.5) * 0.82 * w, y - max(0.8 * r, top - 0.85 * r), r, 0.82 * r, 24))
    puffs.append(hp.ellipse(x + rng.uniform(-0.08, 0.08) * w, y - 0.8 * h, 0.22 * w, 0.2 * w, 24))
    c = rgb(col)
    out = hp.union_outline(dome + puffs)
    hp.paint(L, out, c, hp.darker(c, 0.5), hp.lighter(c, 0.4), shade_amt=0.3, light_amt=0.16, tex=0.06, form=0.3, brush=0.55,
             ink=INK, ink_w=ink_w, light_dir=(0.25, -1.0))
    for p in puffs:   # the creases between puffs, and a few pale leaf flecks
        q = np.asarray(p)
        arc = q[len(q) // 8: len(q) * 3 // 8]
        hp.stroke(L, arc, max(1.0, 0.012 * w), hp.darker(c, 0.45), opacity=0.55, taper=0.4)
    for _ in range(int(10 + w / 12)):
        a = rng.uniform(math.pi * 1.1, math.pi * 1.9)
        rr = rng.uniform(0.2, 0.42)
        px, py = x + rr * w * math.cos(a), y - 0.35 * h + rr * h * 1.6 * math.sin(a)
        hp.stroke(L, [(px, py), (px + 0.02 * w, py - 0.015 * w)], max(1.0, 0.012 * w), hp.lighter(c, 0.5), opacity=0.6, taper=0.4)


def sky(L, y1, top='#78acd2', mid='#bcd8e4', low='#f2e3c0'):
    gradient(L, 0, 0, PW, y1, [(0, top), (0.6, mid), (1, low)])
    hp.brush_over(L, hp.rrect(0, 0, PW, y1, 0), 0.32, 120, angle=0.06, seed=3, warm="#fff1d2", cool="#4a6a8a")
    for (x, y, rx, ry) in ((240, 360, 210, 48), (380, 330, 110, 40), (1010, 560, 230, 50), (1150, 530, 120, 40)):
        hp.soft(L, hp.ellipse(x, y, rx, ry, 40), rgb('#fff8ec'), 18, 0.75)


def wheat_rows(L, y0, y1, seed=1):
    """Stalks of ripe wheat in rows that get bigger toward the front."""
    rng = np.random.default_rng(seed)
    y = y0
    k = 0
    while y < y1:
        s = 0.4 + 1.6 * (y - y0) / (y1 - y0)
        for x in np.arange(-10 + (k % 2) * 9 * s, PW + 10, 18 * s):
            xx = x + rng.uniform(-4, 4) * s
            lean = rng.uniform(-0.15, 0.15)
            top = (xx + lean * 30 * s, y - 34 * s)
            c = rgb(['#f2d27a', '#e6bf5c', '#d8aa48'][rng.integers(3)])
            hp.stroke(L, [(xx, y), top], 2.2 * s, hp.darker(c, 0.8), opacity=0.9)
            hp.paint(L, hp.ellipse(top[0], top[1] - 6 * s, 3.2 * s, 9 * s, 10, rot=lean), c, tex=0.0, form=0.0, brush=0.0, opacity=0.95)
        y += 16 * s
        k += 1


# ---------- the wheat paddock ----------
# The horizon is at y 1260; the fence runs along y 1500 with a gap (x 300-560) filled by the 'fence_panel' prop, which
# the emus knock over. People and emus stand with their feet at about y 2150; paddock_fg is the tall wheat in front.
HORIZON = 1260
FENCE_Y = 1500
FENCE_GAP = (300, 560)
FLOOR = 2150


def fence(L, y, x0, x1, gap=None):
    for x in np.arange(x0, x1 + 1, 130):
        if gap and gap[0] < x < gap[1]:
            continue
        hp.paint(L, hp.rrect(x - 9, y - 120, x + 9, y + 10, 3), rgb('#9a8a72'), rgb('#6a5a48'), shade_amt=0.25, tex=0.05, ink=INK, ink_w=2.5,
                 brush_dir=math.pi / 2)
    for k, dy in enumerate((-100, -66, -32)):
        segs = [(x0, gap[0]), (gap[1], x1)] if gap else [(x0, x1)]
        for a, b in segs:
            hp.stroke(L, [(a, y + dy), ((a + b) / 2, y + dy + 6), (b, y + dy)], 2.2, rgb('#4a4a50'), opacity=0.9)


def paddock():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=141, light=LIGHT)
    L = cv.layer(blur=1.2, brush=0.3)
    sky(L, HORIZON + 40)
    Lh = cv.layer(blur=1.6, brush=0.25)
    xs = np.linspace(0, PW, 40)
    hp.paint(Lh, np.vstack((np.stack((xs, HORIZON - 40 - 30 * np.sin(xs / 210) - 20 * np.sin(xs / 90 + 1)), 1), [(PW, HORIZON + 20), (0, HORIZON + 20)])),
             rgb('#8aa6a0'), tex=0.03, brush=0.2)
    for k, x in enumerate((90, 260, 700, 1180)):
        gum_tree(Lh, x, HORIZON + 10, 220 + 40 * (k % 2), seed=k, col='#7f9a72')
    # The farmhouse: weatherboards, a corrugated iron roof, a veranda and a water tank
    Lf = cv.layer(blur=0.6, brush=0.35)
    hx0, hx1, hb = 860, 1250, HORIZON + 60
    hp.paint(Lf, np.array([(hx0, hb), (hx1, hb), (hx1, hb - 170), (hx0, hb - 170)], float), rgb('#e9dcb8'), rgb('#bba886'), shade_amt=0.1,
             tex=0.04, form=0.15, ink=INK, ink_w=3, brush_dir=0.0)
    for y in np.arange(hb - 160, hb, 18):
        hp.stroke(Lf, [(hx0, y), (hx1, y)], 1.6, rgb('#b8a684'), opacity=0.8)
    roof = np.array([(hx0 - 40, hb - 160), (hx1 + 40, hb - 160), (hx1 - 30, hb - 290), (hx0 + 30, hb - 290)], float)
    hp.paint(Lf, roof, rgb('#a8b0b8'), rgb('#6e767e'), rgb('#e0e6ea'), shade_amt=0.15, light_amt=0.12, tex=0.03, form=0.2, ink=INK, ink_w=3)
    for x in np.arange(hx0 - 20, hx1 + 30, 22):
        hp.stroke(Lf, [(x, hb - 162), (x + (x - (hx0 + hx1) / 2) * -0.15, hb - 288)], 1.5, rgb('#7a828a'), opacity=0.7)
    for (x0, x1) in ((900, 980), (1120, 1200)):
        hp.paint(Lf, hp.rrect(x0, hb - 130, x1, hb - 60, 2), rgb('#3d4c69'), light=rgb('#8ea4c2'), light_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=2.5)
    hp.paint(Lf, hp.rrect(1010, hb - 120, 1070, hb, 2), rgb('#7a4a2a'), ink=INK, ink_w=2.5)
    tank = hp.rrect(720, hb - 150, 830, hb, 10)
    hp.paint(Lf, tank, rgb('#b8c0c6'), rgb('#7a828a'), rgb('#eef2f4'), shade_amt=0.2, light_amt=0.15, tex=0.02, form=0.3, ink=INK, ink_w=2.5)
    for y in np.arange(hb - 140, hb, 14):
        hp.stroke(Lf, [(722, y), (828, y)], 1.4, rgb('#8a9298'), opacity=0.7)
    # The paddock of ripe wheat, and the fence across it
    Lw = cv.layer(brush=0.35)
    gradient(Lw, 0, HORIZON, PW, PH, [(0, '#efd58c'), (0.35, '#e2bd62'), (1, '#c8963a')])
    hp.brush_over(Lw, np.array([(0, HORIZON), (PW, HORIZON), (PW, PH), (0, PH)], float), 0.35, 90, angle=math.pi / 2, seed=5,
                  warm="#fff0c2", cool="#7a5a20")
    wheat_rows(Lw, HORIZON + 20, PH, seed=2)
    fence(Lw, FENCE_Y, -40, PW + 40, gap=FENCE_GAP)
    La = cv.layer(mode="add")
    glow(La, 1050, 380, 520, 420, (0.12, 0.09, 0.03), 180)
    bg = hp.finish(cv, bg="#bcd8e4", grade=False, as_float=True, bloom=0.1)
    save_rgb('paddock_bg.png', bg)
    print(f'paddock {time.time() - t0:.0f}s', flush=True)
    cf = hp.Canvas(PW, PH, seed=142, light=LIGHT)
    Lt = cf.layer(brush=0.3)
    rng = np.random.default_rng(8)
    for x in np.arange(-20, PW + 20, 9):
        h = rng.uniform(150, 250)
        base = PH + 10
        lean = rng.uniform(-0.12, 0.12)
        top = (x + lean * h, base - h)
        c = rgb(['#f0cf74', '#e2b656', '#d4a144'][rng.integers(3)])
        hp.stroke(Lt, [(x, base), top], rng.uniform(3, 4.5), hp.darker(c, 0.75), opacity=0.95)
        hp.paint(Lt, hp.ellipse(top[0], top[1] - 12, 6, 18, 12, rot=lean), c, hp.darker(c, 0.7), shade_amt=0.2, tex=0.0, form=0.0, brush=0.0,
                 ink=hp.darker(c, 0.5), ink_w=1.2)
    save_rgba('paddock_fg.png', layers_rgba(cf))
    print(f'paddock wheat {time.time() - t0:.0f}s', flush=True)


# ---------- the dam ----------
# A muddy waterhole (DAM) on red dirt with a windmill; dam_fg is the saltbush the soldiers hide behind (bottom left).
DAM = (160, 1560, 960, 1860)


def dam():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=151, light=LIGHT)
    L = cv.layer(blur=1.2, brush=0.3)
    sky(L, HORIZON + 40, top='#6fa6d0', mid='#c4dce6', low='#f6dcae')
    Lh = cv.layer(blur=1.6, brush=0.25)
    xs = np.linspace(0, PW, 40)
    hp.paint(Lh, np.vstack((np.stack((xs, HORIZON - 30 - 25 * np.sin(xs / 180 + 2)), 1), [(PW, HORIZON + 20), (0, HORIZON + 20)])),
             rgb('#a68a78'), tex=0.03, brush=0.2)
    for k, x in enumerate((140, 520, 1100)):
        gum_tree(Lh, x, HORIZON + 10, 240, seed=10 + k, col='#8a9a6a')
    Lg = cv.layer(brush=0.35)
    gradient(Lg, 0, HORIZON, PW, PH, [(0, '#d99a6a'), (0.4, '#c8743e'), (1, '#a8562e')])
    hp.brush_over(Lg, np.array([(0, HORIZON), (PW, HORIZON), (PW, PH), (0, PH)], float), 0.38, 90, angle=0.0, seed=6, warm="#ffd2a0",
                  cool="#5a2a10")
    rng = np.random.default_rng(4)
    spots = sorted((rng.uniform(0, PW), rng.uniform(HORIZON + 40, PH - 100)) for _ in range(22))
    for x, y in sorted(spots, key=lambda p: p[1]):   # saltbush, far to near
        s = 0.4 + 1.4 * (y - HORIZON) / (PH - HORIZON)
        if DAM[0] - 120 < x < DAM[2] + 120 and DAM[1] - 120 < y < DAM[3] + 60:
            continue
        bush(Lg, x, y, 110 * s, 62 * s, ['#8a9a72', '#9aa680', '#7a8a62'][rng.integers(3)], seed=int(x), ink_w=1.2 + 1.2 * s)
    # The windmill: a steel lattice tower, the fan and the tail vane
    wx, wb = 1060, HORIZON + 210
    for sgn in (-1, 1):
        hp.stroke(Lg, [(wx + sgn * 60, wb), (wx + sgn * 12, wb - 560)], 7, INK)
    for k in range(6):
        y = wb - k * 92
        w = 60 - 48 * k / 6
        hp.stroke(Lg, [(wx - w, y), (wx + w * 0.8, y - 92)], 3, INK, opacity=0.8)
        hp.stroke(Lg, [(wx + w, y), (wx - w * 0.8, y - 92)], 3, INK, opacity=0.8)
    hc = (wx, wb - 600)
    for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
        tip = (hc[0] + 110 * math.cos(a), hc[1] + 110 * math.sin(a))
        hp.paint(Lg, np.array([hc, (hc[0] + 110 * math.cos(a - 0.12), hc[1] + 110 * math.sin(a - 0.12)), tip], float), rgb('#c8ccd0'), tex=0.0,
                 brush=0.0, ink=INK, ink_w=1.6)
    hp.paint(Lg, hp.ellipse(hc[0], hc[1], 16, 16, 16), rgb('#6a6e74'), ink=INK, ink_w=2.5)
    vane = np.array([(wx + 10, wb - 600), (wx + 170, wb - 640), (wx + 170, wb - 560)], float)
    hp.paint(Lg, vane, rgb('#c8ccd0'), rgb('#8a8e94'), shade_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=2.5)
    # The dam: muddy banks and still, brown-green water with the sky in it
    x0, y0, x1, y1 = DAM
    bank = hp.catmull([(x0 - 60, (y0 + y1) / 2), ((x0 + x1) / 2, y0 - 70), (x1 + 60, (y0 + y1) / 2), ((x0 + x1) / 2, y1 + 60)], n=10)
    hp.paint(Lg, bank, rgb('#8a5a3a'), rgb('#5a3a22'), rgb('#b07a52'), shade_amt=0.15, tex=0.05, brush=0.4, ink=INK, ink_w=3)
    water = hp.catmull([(x0, (y0 + y1) / 2), ((x0 + x1) / 2, y0), (x1, (y0 + y1) / 2), ((x0 + x1) / 2, y1)], n=10)
    gradient(Lg, x0, y0, x1, y1, [(0, '#9ab8b0'), (0.5, '#6f8a7a'), (1, '#55705f')], poly=water)
    for k in range(5):
        y = y0 + 50 + k * 50
        hp.stroke(Lg, [(x0 + 120 + 20 * k, y), (x1 - 160 - 10 * k, y + 4)], 3, rgb('#cfe0da'), opacity=0.4, taper=0.4)
    hp.stroke(Lg, water, 3, INK, closed=True, opacity=0.8)
    La = cv.layer(mode="add")
    glow(La, 1050, 380, 520, 420, (0.14, 0.09, 0.03), 180)
    bg = hp.finish(cv, bg="#c4dce6", grade=False, as_float=True, bloom=0.1)
    save_rgb('dam_bg.png', bg)
    cf = hp.Canvas(PW, PH, seed=152, light=LIGHT)
    Lb = cf.layer(brush=0.45)
    # The big saltbush the soldiers hide behind (its top is at about y 1900 between x 0 and 640)
    for (x, y, w, h, col) in ((90, 2380, 420, 470, '#7a8a62'), (420, 2400, 470, 500, '#7f9068'), (700, 2420, 300, 330, '#8a9a72')):
        bush(Lb, x, y, w, h, col, seed=int(x) + 3, ink_w=3.5)
    save_rgba('dam_fg.png', layers_rgba(cf))
    print(f'dam {time.time() - t0:.0f}s', flush=True)


# ---------- the dirt track for the truck chase ----------
# track_bg holds the sky and the far country (it scrolls slowly); the 'track_strip' prop (3000 x 900 design px, tiles
# left to right) is the roadside and the road itself, which scrolls fast. The road's surface is at y 1900 in the set.
ROAD_Y = 1900


def track():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=161, light=LIGHT)
    L = cv.layer(blur=1.2, brush=0.3)
    sky(L, 1500, top='#6fa6d0', mid='#c4dce6', low='#f6dcae')
    Lh = cv.layer(blur=2.0, brush=0.25)
    xs = np.linspace(0, PW, 40)
    hp.paint(Lh, np.vstack((np.stack((xs, 1380 - 40 * np.sin(xs / 160 + 1) - 25 * np.sin(xs / 70)), 1), [(PW, PH), (0, PH)])),
             rgb('#b08a6a'), tex=0.03, brush=0.2)
    gradient(Lh, 0, 1420, PW, PH, [(0, '#d39a6a'), (1, '#b8683a')])
    bg = hp.finish(cv, bg="#c4dce6", grade=False, as_float=True, bloom=0.1)
    save_rgb('track_bg.png', bg)
    print(f'track {time.time() - t0:.0f}s', flush=True)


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

    # The Lewis gun alone, barrel pointing right: it sits on the tripod (or the truck's post) by its mount at (255, 168);
    # the trigger hand goes at about (128, 150), the other hand on the body at about (250, 112)
    def lewis_gun(L):
        steel, wood = rgb('#4a4c52'), rgb('#8a5a34')
        hp.paint(L, hp.rrect(238, 150, 272, 170, 4), rgb('#2e3036'), ink=INK, ink_w=2.5)
        hp.paint(L, np.array([(30, 120), (140, 112), (150, 150), (40, 176)], float), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.35),
                 shade_amt=0.25, light_amt=0.15, tex=0.04, ink=INK, ink_w=3)
        hp.paint(L, np.array([(120, 140), (150, 140), (140, 200), (114, 196)], float), wood, hp.darker(wood, 0.6), shade_amt=0.25, ink=INK, ink_w=2.5)
        body = hp.rrect(140, 108, 300, 156, 10)
        hp.paint(L, body, steel, hp.darker(steel, 0.6), rgb('#8a8e96'), shade_amt=0.2, light_amt=0.2, tex=0.03, ink=INK, ink_w=3)
        shroud = hp.rrect(290, 104, 500, 150, 18)
        hp.paint(L, shroud, rgb('#3a3c42'), rgb('#22242a'), rgb('#7a7e86'), shade_amt=0.25, light_amt=0.2, tex=0.03, ink=INK, ink_w=3)
        for x in np.arange(305, 495, 14):
            hp.stroke(L, [(x, 108), (x, 146)], 2, rgb('#5a5e66'), opacity=0.8)
        hp.paint(L, hp.rrect(498, 118, 540, 136, 4), steel, ink=INK, ink_w=2.5)
        pan = hp.ellipse(220, 92, 92, 22, 40)
        hp.paint(L, pan, rgb('#3a3c42'), rgb('#22242a'), rgb('#7a7e86'), shade_amt=0.2, light_amt=0.25, tex=0.02, ink=INK, ink_w=3)
        hp.paint(L, hp.ellipse(220, 86, 20, 6, 16), rgb('#6a6e76'), tex=0.0, brush=0.0, ink=INK, ink_w=2)
    sprite('lewis_gun', 560, 220, lewis_gun)

    # A tall tripod for the gun: its head (200, 24) goes under the gun's mount; the feet reach down about 866 px
    def tripod(L):
        steel = rgb('#4a4c52')
        for foot in ((46, 884), (214, 892), (378, 872)):
            hp.stroke(L, [(200, 30), foot], 16, INK)
            hp.stroke(L, [(200, 30), foot], 8, steel)
        hp.paint(L, hp.rrect(178, 8, 222, 50, 8), steel, hp.darker(steel, 0.6), rgb('#8a8e96'), shade_amt=0.2, light_amt=0.2, ink=INK, ink_w=3)
    sprite('tripod', 420, 900, tripod)

    # A white flag to give up with (held at the pole, about (39, 430))
    def white_flag(L):
        hp.paint(L, hp.rrect(31, 14, 47, 530, 6), rgb('#9a6a40'), rgb('#6a4428'), rgb('#c99a68'), shade_amt=0.25, light_amt=0.15, ink=INK, ink_w=3)
        cloth = hp.catmull([(47, 30), (150, 14), (272, 40), (258, 112), (274, 196), (150, 172), (47, 190)], n=6)
        hp.paint(L, cloth, rgb('#f6f3ec'), rgb('#b9b3a8'), rgb('#ffffff'), shade_amt=0.22, light_amt=0.1, tex=0.04, form=0.25, brush=0.35,
                 ink=INK, ink_w=3.5)
        for (a, b) in (((120, 40), (110, 160)), ((200, 44), (214, 170))):
            hp.stroke(L, [a, b], 3, rgb('#c9c3b8'), opacity=0.7, taper=0.4)
    sprite('white_flag', 300, 540, white_flag)

    # The ammunition crate
    def crate(L):
        wood = rgb('#a8784a')
        hp.paint(L, hp.rrect(10, 40, 370, 230, 6), wood, hp.darker(wood, 0.6), hp.lighter(wood, 0.3), shade_amt=0.15, light_amt=0.1, tex=0.05,
                 brush=0.4, brush_dir=0.0, ink=INK, ink_w=4)
        for y in (90, 150):
            hp.stroke(L, [(14, y), (366, y)], 2.5, hp.darker(wood, 0.55), opacity=0.8)
        hp.paint(L, hp.rrect(4, 20, 376, 52, 4), hp.darker(wood, 0.85), tex=0.04, ink=INK, ink_w=3)
        put_text(L, "10,000 ROUNDS", ANTON, 46, '#2a2018', 190, 128)
        put_text(L, "AMMUNITION .303", OSWALD, 22, '#2a2018', 190, 190)
    sprite('crate', 380, 240, crate)

    # A 1930s flatbed truck, facing right: a wooden tray, a square cab, a long louvred bonnet, a radiator and round
    # mudguards. The wheels (the 'wheel' prop) turn at (220, 432) and (880, 432); the tray's floor is at y 296.
    def truck(L):
        green, tray, dark = rgb('#4f6b45'), rgb('#8a6440'), rgb('#2c3428')
        hp.paint(L, hp.rrect(40, 372, 1030, 400, 6), dark, ink=INK, ink_w=3)   # the chassis rail
        hp.paint(L, hp.rrect(36, 296, 572, 378, 4), tray, hp.darker(tray, 0.6), hp.lighter(tray, 0.3), shade_amt=0.15, tex=0.05, brush=0.4,
                 brush_dir=0.0, ink=INK, ink_w=4)
        for y in (322, 350):
            hp.stroke(L, [(40, y), (568, y)], 2.5, hp.darker(tray, 0.55), opacity=0.7)
        for x in (40, 300, 568):   # stake sides
            hp.stroke(L, [(x, 298), (x, 250)], 7, hp.darker(tray, 0.6))
        hp.stroke(L, [(40, 254), (568, 254)], 6, hp.darker(tray, 0.6))

        def fender(cx, r):
            outer = hp.ellipse(cx, 436, r, 0.92 * r, 24, math.pi, 2 * math.pi)
            inner = hp.ellipse(cx, 436, r - 22, 0.92 * (r - 22), 24, math.pi, 2 * math.pi)[::-1]
            return np.vstack((outer, inner))
        for cx in (220, 880):
            hp.paint(L, fender(cx, 112), green, hp.darker(green, 0.55), hp.lighter(green, 0.3), shade_amt=0.2, light_amt=0.12, tex=0.03,
                     ink=INK, ink_w=3.5)
        hp.paint(L, hp.rrect(332, 392, 768, 406, 4), dark, ink=INK, ink_w=2.5)   # running board
        cab = np.array([(572, 392), (572, 150), (588, 134), (772, 134), (786, 150), (786, 392)], float)
        hp.paint(L, cab, green, hp.darker(green, 0.6), hp.lighter(green, 0.3), shade_amt=0.15, light_amt=0.12, tex=0.04, brush=0.3, brush_dir=0.0,
                 ink=INK, ink_w=4)
        hp.paint(L, hp.rrect(556, 118, 802, 142, 8), hp.darker(green, 0.7), ink=INK, ink_w=3.5)   # roof
        hp.paint(L, hp.rrect(604, 166, 756, 262, 8), rgb('#c8dce6'), light=rgb('#ffffff'), light_amt=0.25, tex=0.0, brush=0.0, ink=INK, ink_w=3)
        hp.stroke(L, [(640, 176), (612, 250)], 5, rgb('#ffffff'), opacity=0.5)
        hp.stroke(L, [(700, 290), (740, 290)], 5, INK)   # door handle
        bonnet = np.array([(786, 392), (786, 256), (996, 262), (1012, 280), (1012, 392)], float)
        hp.paint(L, bonnet, green, hp.darker(green, 0.6), hp.lighter(green, 0.3), shade_amt=0.15, light_amt=0.15, tex=0.04, brush=0.3, brush_dir=0.0,
                 ink=INK, ink_w=4)
        for x in np.arange(830, 975, 24):   # louvres
            hp.stroke(L, [(x, 292), (x, 350)], 4, hp.darker(green, 0.45))
        hp.paint(L, hp.rrect(1008, 240, 1048, 394, 8), rgb('#9a9ea6'), rgb('#5a5e66'), rgb('#e6e8ec'), shade_amt=0.2, light_amt=0.25, ink=INK, ink_w=3.5)
        for x in np.arange(1016, 1044, 7):
            hp.stroke(L, [(x, 252), (x, 384)], 2, INK, opacity=0.75)
        hp.stroke(L, [(990, 300), (1000, 252)], 6, INK)   # the headlamp on its stalk
        hp.paint(L, hp.ellipse(1004, 236, 22, 20, 20), rgb('#f6ecc8'), rgb('#c8b080'), rgb('#ffffff'), shade_amt=0.2, light_amt=0.3, tex=0.0, brush=0.0,
                 ink=INK, ink_w=3)
    sprite('truck', 1100, 520, truck)

    def wheel(L):
        hp.paint(L, hp.ellipse(80, 80, 72, 72, 48), rgb('#2a2a2e'), light=rgb('#5a5a62'), light_amt=0.15, tex=0.02, ink=INK, ink_w=4)
        hp.paint(L, hp.ellipse(80, 80, 46, 46, 40), rgb('#c8b088'), rgb('#8a7458'), shade_amt=0.2, tex=0.03, ink=INK, ink_w=3)
        for a in np.linspace(0, math.pi, 6, endpoint=False):
            hp.stroke(L, [(80 - 44 * math.cos(a), 80 - 44 * math.sin(a)), (80 + 44 * math.cos(a), 80 + 44 * math.sin(a))], 5, rgb('#6a5a44'))
        hp.paint(L, hp.ellipse(80, 80, 12, 12, 16), rgb('#4a4a50'), ink=INK, ink_w=2.5)
    sprite('wheel', 160, 160, wheel)

    # The farmers' hand-painted sign (held by its pole, about (190, 560))
    def sign(L):
        hp.paint(L, hp.rrect(176, 230, 204, 640, 8), rgb('#9a6a40'), rgb('#6a4428'), rgb('#c99a68'), shade_amt=0.25, light_amt=0.15, ink=INK, ink_w=3)
        board = rgb('#d8c49a')
        hp.paint(L, np.array([(16, 40), (366, 30), (370, 250), (12, 256)], float), board, hp.darker(board, 0.75), hp.lighter(board, 0.2),
                 shade_amt=0.12, light_amt=0.06, tex=0.06, brush=0.4, brush_dir=0.0, ink=INK, ink_w=4)
        for y in (110, 180):
            hp.stroke(L, [(16, y), (368, y - 4)], 2.5, hp.darker(board, 0.7), opacity=0.7)
        put_text(L, "SEND\nMACHINE\nGUNS!", MARKER, 50, '#b3262a', 192, 142, rot=-3, spacing=-4)
    sprite('sign', 380, 650, sign)

    # A section of wire fence that the emus knock flat (pivots at its foot, about (130, 250))
    def fence_panel(L):
        for x in (20, 250):
            hp.paint(L, hp.rrect(x - 9, 120, x + 9, 255, 3), rgb('#9a8a72'), rgb('#6a5a48'), shade_amt=0.25, tex=0.05, ink=INK, ink_w=2.5)
        for dy in (140, 174, 208):
            hp.stroke(L, [(10, dy), (135, dy + 6), (260, dy)], 2.2, rgb('#4a4a50'), opacity=0.9)
    sprite('fence_panel', 270, 260, fence_panel)

    # The major's slouch hat, for the emu in the call to action
    def hat(L):
        pm.slouch(L, 200, 260, 120, 1, "#8a7350")
    sprite('slouch_hat', 400, 300, hat)

    def called_off(d, s):
        d.rectangle((8 * s, 8 * s, 632 * s, 212 * s), outline=255, width=9 * s)
        d.rectangle((24 * s, 24 * s, 616 * s, 196 * s), outline=255, width=4 * s)
        f = ImageFont.truetype(font(ANTON), 126 * s)
        d.text((320 * s, 112 * s), "CALLED OFF", font=f, fill=255, anchor="mm")
    if not only or 'called_off' in only:
        save_rgba('called_off.png', ink_stamp(640, 220, called_off, '#c0282a', seed=9))

    # The roadside strip for the truck chase (tiles left to right)
    def track_strip(L):
        W = 3000
        rng = np.random.default_rng(12)
        gradient(L, 0, 0, W, 900, [(0, '#d39a6a'), (0.55, '#c47a44'), (1, '#a8562e')])
        road = np.array([(0, 640), (W, 640), (W, 900), (0, 900)], float)
        hp.paint(L, road, rgb('#c88a5a'), rgb('#8a5232'), shade_amt=0.06, tex=0.06, brush=0.4, brush_dir=0.0)
        for y in (700, 820):
            hp.stroke(L, [(0, y), (W, y)], 6, rgb('#9a5e36'), opacity=0.6)
        for x in np.arange(0, W, 300):   # fence posts along the roadside
            hp.paint(L, hp.rrect(x + 140, 470, x + 156, 600, 3), rgb('#9a8a72'), rgb('#6a5a48'), shade_amt=0.25, tex=0.05, ink=INK, ink_w=2.2)
        for dy in (490, 530, 570):
            hp.stroke(L, [(0, dy), (W, dy)], 2, rgb('#4a4a50'), opacity=0.7)
        spots = [(rng.uniform(60, W - 60), rng.uniform(330, 630)) for _ in range(22)]
        for x, y in sorted(spots, key=lambda p: p[1]):   # saltbush, far to near
            s = 0.6 + (y - 330) / 300
            bush(L, x, y, 130 * s, 74 * s, ['#8a9a72', '#9aa680', '#a8a060'][rng.integers(3)], seed=int(x), ink_w=1.6 + s)
    sprite('track_strip', 3000, 900, track_strip)
    print(f'props {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    which = sys.argv[1:] or ['paddock', 'dam', 'track', 'props']
    for name in which:
        if name.startswith("props="):
            props(set(name[6:].split(",")))
        else:
            globals()[name]()
