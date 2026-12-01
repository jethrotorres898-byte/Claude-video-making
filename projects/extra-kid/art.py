"""Paints the set and props for "The extra kid in every class photo" (Zaxschool, a scary story) with lib/handpaint.py,
in the painted-stickman style (projects/plant-fact/STYLE.md), and copies Jax's classroom and chalkboard from
projects/all-nighter.

New: the school hallway after hours, a wall for the old class photos under a fluorescent tube and an "OUR CLASSES"
banner, and the picture frame they hang in, with a brass year plate. The class photos themselves are put together by
photos.py from the painted cast, and edit.py hangs them. The set is 1296x2304 and saved ungraded as a 16-bit RGB PNG;
the frame is a 16-bit RGBA PNG (straight alpha) saved at twice its design size.

Usage: python art.py [shared] [hallway] [props] [props=name,name]   (no arguments: everything)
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

PW, PH = 1296, 2304
ART = os.path.join(HERE, 'art')
LIGHT = (0.3, -0.95)
INK = pm.INK
SS = hp.SS
rgb = hp.rgb


def save_rgb(name, img):
    os.makedirs(ART, exist_ok=True)
    cv2.imwrite(os.path.join(ART, name), cv2.cvtColor((np.clip(img, 0, 1) * 65535 + 0.5).astype(np.uint16), cv2.COLOR_RGB2BGR))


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
        col = col * (1 - L.a[..., None]) + L.rgb
        a = a * (1 - L.a) + L.a
    return np.dstack((col, a)).astype(np.float32)


def gradient(L, x0, y0, x1, y1, stops):
    X0, Y0, X1, Y1 = (int(round(v * SS)) for v in (x0, y0, x1, y1))
    h, w = Y1 - Y0, X1 - X0
    t = (np.arange(h) / max(h - 1, 1))[:, None].repeat(w, 1)
    ts = [s for s, _ in stops]
    col = np.stack([np.interp(t, ts, [rgb(c)[k] for _, c in stops]) for k in range(3)], -1).astype(np.float32)
    L.put(X0, Y0, col, np.ones((h, w), np.float32))


def box(L, x0, y0, x1, y1, base, r=6, ink_w=3.0, **kw):
    base = rgb(base) if isinstance(base, str) else base
    hp.paint(L, hp.rrect(x0, y0, x1, y1, r), base, hp.darker(base, 0.7, 0.08), hp.lighter(base, 0.25), ink=INK, ink_w=ink_w, **kw)


def glow(L, x, y, rx, ry, col, blur, opacity=1.0):
    hp.soft(L, hp.ellipse(x, y, rx, ry, 48), rgb(col) if isinstance(col, str) else col, blur, opacity)


def shared():
    """Jax's classroom and its chalkboard, from projects/all-nighter (painted there first if needed)."""
    src = os.path.join(ROOT, 'projects', 'all-nighter', 'art')
    names = ('classroom_bg.png', 'classroom_fg.png', 'board_bg.png')
    if not all(os.path.exists(os.path.join(src, n)) for n in names):
        subprocess.run([sys.executable, os.path.join(ROOT, 'projects', 'all-nighter', 'art.py'), 'classroom'], check=True)
    os.makedirs(ART, exist_ok=True)
    for n in names:
        shutil.copyfile(os.path.join(src, n), os.path.join(ART, n))
    print('classroom copied', flush=True)


# ---------- the hallway ----------
# The wall of class photos: edit.py hangs the frames at FRAMES (centres, in set pixels). People stand with their feet
# at HALL_FLOOR; the fluorescent tube is at LIGHT_Y.
HALL_FLOOR, LIGHT_Y = 2150, 230
FRAMES = [(250, 760), (650, 760), (1050, 760), (450, 1180), (850, 1180)]


def hallway():
    t0 = time.time()
    cv = hp.Canvas(PW, PH, seed=401, light=LIGHT)
    L = cv.layer(blur=1.0, brush=0.3)
    gradient(L, 0, 0, PW, 1560, [(0, '#8e9a8a'), (0.5, '#a3ae9c'), (1, '#8a9686')])
    hp.brush_over(L, hp.rrect(0, 0, PW, 1560, 0), 0.35, 100, angle=math.pi / 2, seed=4, warm="#d8dcc8", cool="#3a4438")
    # Ceiling strip and the fluorescent light
    gradient(L, 0, 0, PW, 160, [(0, '#5a6458'), (1, '#6e786a')])
    L2 = cv.layer(blur=0.5, brush=0.3)
    box(L2, 300, 150, 996, 210, '#d8dcd4', r=8, ink_w=3)
    box(L2, 330, 206, 966, 236, '#f6f8f0', r=10, ink_w=2.5)
    # A dado rail and painted wall panels below it
    box(L2, -10, 1500, PW + 10, 1560, '#5e6a5a', r=2, ink_w=3)
    gradient(L2, 0, 1560, PW, 1980, [(0, '#6a7866'), (1, '#55624f')])
    for x in np.arange(0, PW, 216):
        hp.stroke(L2, [(x, 1570), (x, 1975)], 3, rgb('#46523f'), opacity=0.6)
    # Floor: old linoleum tiles, receding
    gradient(L2, 0, 1980, PW, PH, [(0, '#8a8676'), (1, '#6e6a5c')])
    for k, y in enumerate(np.cumsum([30, 36, 44, 54, 66, 80])):
        hp.stroke(L2, [(0, 1980 + y), (PW, 1980 + y)], 2.5, rgb('#5a5648'), opacity=0.5)
    for x in np.linspace(-600, PW + 600, 14):
        hp.stroke(L2, [(PW / 2 + (x - PW / 2) * 0.35, 1980), (x, PH)], 2.5, rgb('#5a5648'), opacity=0.4)
    hp.stroke(L2, [(0, 1982), (PW, 1982)], 6, INK)
    # A banner above the photos
    box(L2, 330, 330, 966, 450, '#7a1f22', r=6, ink_w=3.5)
    img = pm_text("OUR CLASSES", 64)
    hp.image(L2, img, 648 - img.shape[1] / SS / 2, 390 - img.shape[0] / SS / 2)
    # The light's cold glow on the wall and floor
    La = cv.layer(mode="add")
    glow(La, 648, 420, 640, 360, (0.16, 0.18, 0.16), 160)
    glow(La, 648, 2080, 520, 140, (0.06, 0.07, 0.06), 80)
    bg = hp.finish(cv, bg="#a3ae9c", grade=False, as_float=True, bloom=0.15)
    save_rgb('hallway_bg.png', bg)
    print(f'hallway {time.time() - t0:.0f}s', flush=True)


def pm_text(text, size, color='#f2e6c8'):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(ROOT, 'assets', 'fonts', 'Anton-Regular.ttf'), int(size * SS))
    box_ = ImageDraw.Draw(Image.new('RGBA', (8, 8))).textbbox((0, 0), text, font=f)
    w, h = box_[2] - box_[0] + 8, box_[3] - box_[1] + 8
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - box_[0], 4 - box_[1]), text, font=f, fill=color)
    return np.asarray(im).astype(np.float32) / 255


# ---------- props ----------
def props(only=None):
    t0 = time.time()

    def sprite(name, w, h, draw):
        if only and name not in only:
            return
        cv = hp.Canvas(w, h, seed=sum(map(ord, name)) % 1000, light=LIGHT)
        L = cv.layer(brush=0.3)
        draw(L)
        save_rgba(name + '.png', layers_rgba(cv))

    # A dark wooden frame with a brass plate; the opening is (40, 40)-(560, 400), the plate (220, 418)-(380, 452)
    def frame(L):
        wood = rgb('#4a3222')
        outer = hp.rrect(4, 4, 596, 476, 6)
        inner = hp.rrect(40, 40, 560, 400, 2)[::-1]
        hp.paint(L, [outer, inner], wood, hp.darker(wood, 0.55), hp.lighter(wood, 0.3), shade_amt=0.25, light_amt=0.18, tex=0.05, form=0.3,
                 brush=0.4, ink=INK, ink_w=4)
        hp.stroke(L, hp.rrect(40, 40, 560, 400, 2), 3, INK, closed=True)
        box(L, 220, 418, 380, 452, '#c8a050', r=4, ink_w=2.5, light_amt=0.3)
    sprite('frame', 600, 480, frame)
    print(f'props {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    which = sys.argv[1:] or ['shared', 'hallway', 'props']
    for name in which:
        if name.startswith("props="):
            props(set(name[6:].split(",")))
        else:
            globals()[name]()
