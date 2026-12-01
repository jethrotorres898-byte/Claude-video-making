"""Finishes the redesign renders (options.py) and lays them out on one comparison sheet.

The comic-noir look gets its grade here: the hallway and the figure turn to black ink and paper white, with
halftone dots in the middle tones, and only Jax's green hoodie keeps its colour.

Usage: python projects/redesign/post.py <render_dir> <sheet.jpg>
"""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', '..', 'assets', 'fonts', 'Nunito-Black.ttf')
PAPER = np.array((0.95, 0.93, 0.88), np.float32)
INK = np.array((0.05, 0.05, 0.06), np.float32)
OPTIONS = [('toon', '3D CARTOON', 'cel shading, ink outline'),
           ('clay', '3D CLAY', 'stop-motion puppet'),
           ('faceless', '3D FACELESS', 'true-crime reconstruction'),
           ('noir', '2D COMIC NOIR', 'black & white ink, green hoodie'),
           ('flat', '2D FLAT CARTOON', 'flat colours, thick outline')]


def load(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit(f'missing {path}')
    im = im.astype(np.float32) / 255.0
    if im.shape[2] == 4:
        return np.dstack((im[..., 2::-1], im[..., 3:4]))
    return im[..., ::-1]


def save(rgb, path, q=92):
    cv2.imwrite(path, (np.clip(rgb[..., ::-1], 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, q])


def halftone(lum, period, angle=45.0):
    """Ink cover (0..1) for a grey picture: black below a low level, paper above a high one, round dots between."""
    h, w = lum.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    u = (x * math.cos(a) + y * math.sin(a)) / period
    v = (-x * math.sin(a) + y * math.cos(a)) / period
    d = np.hypot(u - np.floor(u) - 0.5, v - np.floor(v) - 0.5)
    cover = np.clip(1.0 - lum, 0, 1)
    rad = np.sqrt(cover / math.pi) * 1.05
    dots = np.clip((rad - d) * period + 0.5, 0, 1)
    solid_black = np.clip((0.26 - lum) / 0.06, 0, 1)
    solid_white = np.clip((lum - 0.74) / 0.06, 0, 1)
    return np.clip(dots * (1 - solid_white) + solid_black, 0, 1)


def noir(bg, cast):
    """bg: the hallway (RGB), cast: the figure (RGBA). Returns the inked picture."""
    period = max(4.0, bg.shape[1] / 120.0)
    lum = bg @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    lum = np.clip((lum - 0.06) / 0.62, 0, 1) ** 0.9          # more contrast: the night hallway goes dark, lights white
    ink = halftone(lum, period)
    out = PAPER * (1 - ink[..., None]) + INK * ink[..., None]
    rgb, a = cast[..., :3], cast[..., 3:4]
    mx, mn = rgb.max(axis=2), rgb.min(axis=2)
    sat = np.where(mx > 1e-3, (mx - mn) / np.maximum(mx, 1e-3), 0)
    clum = rgb @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    # the figure is pure ink and paper (no dots: they read as a pattern on his clothes); only the hoodie keeps colour
    white = np.clip((clum - 0.78) / 0.05, 0, 1)[..., None]   # sRGB: lit skin and highlights white, the rest ink
    grey = PAPER * white + INK * (1 - white)
    keep = (sat > 0.3)[..., None].astype(np.float32)
    fig = rgb * keep + grey * (1 - keep)
    # a thin paper halo round him, so his black outline stays readable against the black hallway
    k = max(2, round(bg.shape[1] / 220))
    halo = cv2.dilate(a[..., 0], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1)))
    halo = cv2.GaussianBlur(halo, (0, 0), 0.6)[..., None]
    out = PAPER * halo + out * (1 - halo)
    out = fig * a + out * (1 - a)
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    vig = 1 - 0.35 * (((xx / w - 0.5) ** 2 + (yy / h - 0.5) ** 2) * 2.2) ** 1.4
    rng = np.random.default_rng(3)
    grain = rng.normal(0, 0.018, (h, w, 1)).astype(np.float32)
    return np.clip(out * vig[..., None] + grain, 0, 1)


def fit(img, w):
    h = round(img.shape[0] * w / img.shape[1])
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)


def main(rd, sheet):
    for shot in ('wide', 'close'):
        bg, cast = os.path.join(rd, f'noir_{shot}_bg.png'), os.path.join(rd, f'noir_{shot}_cast.png')
        if os.path.exists(bg) and os.path.exists(cast):
            img = noir(load(bg), load(cast))
            save(img, os.path.join(rd, f'noir_{shot}_ink.jpg'), 95)
    col_w, gap, pad = 420, 18, 34
    title_h, label_h = 104, 92
    wide_h = round(col_w * 1920 / 1080)
    W = pad * 2 + col_w * len(OPTIONS) + gap * (len(OPTIONS) - 1)
    H = title_h + label_h + wide_h + gap + col_w + pad
    sheet_img = np.zeros((H, W, 3), np.float32)
    sheet_img[:] = np.array((0.075, 0.08, 0.095), np.float32)
    for i, (look, name, note) in enumerate(OPTIONS):
        x = pad + i * (col_w + gap)
        sfx = '_ink.jpg' if look == 'noir' else '.png'
        wide = fit(load(os.path.join(rd, f'{look}_wide{sfx}'))[..., :3], col_w)
        close = fit(load(os.path.join(rd, f'{look}_close{sfx}'))[..., :3], col_w)
        y0 = title_h + label_h
        sheet_img[y0:y0 + wide.shape[0], x:x + col_w] = wide[:wide_h]
        y1 = y0 + wide_h + gap
        sheet_img[y1:y1 + close.shape[0], x:x + col_w] = close[:col_w]
    pil = Image.fromarray((np.clip(sheet_img, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(pil)
    ft = ImageFont.truetype(FONT, 52)
    fl = ImageFont.truetype(FONT, 34)
    fn = ImageFont.truetype(FONT, 22)
    dr.text((pad, 26), 'JAX REDESIGN: 5 OPTIONS', font=ft, fill=(250, 248, 240))
    for i, (look, name, note) in enumerate(OPTIONS):
        x = pad + i * (col_w + gap)
        dr.text((x, title_h + 4), f'{i + 1}  {name}', font=fl, fill=(250, 248, 240))
        dr.text((x + 2, title_h + 50), note, font=fn, fill=(170, 176, 190))
    pil.convert('RGB').save(sheet, quality=92)
    print('sheet', sheet, pil.size)


def fit_sheet(fd, od, sheet):
    """The 'fit' look (fit.py renders in fd) in three lights, and a before/after of the night close-up against the
    flat look (options.py renders in od), which glows in its own colours whatever the room's light."""
    col_w, gap, pad, title_h, label_h = 420, 18, 34, 104, 56
    wide_h = round(col_w * 1920 / 1080)
    W = pad * 2 + col_w * 3 + gap * 2
    H = title_h + label_h + wide_h + gap + label_h + col_w + pad
    img = np.zeros((H, W, 3), np.float32)
    img[:] = np.array((0.075, 0.08, 0.095), np.float32)
    tops = [('fit_night_hall', 'NIGHT HALLWAY, ONE WARM LAMP'), ('fit_class_morning', 'CLASSROOM, MORNING SUN'),
            ('fit_front_sunset', 'OUTSIDE, SUNSET')]
    for i, (name, _) in enumerate(tops):
        x = pad + i * (col_w + gap)
        y0 = title_h + label_h
        im = fit(load(os.path.join(fd, name + '.png'))[..., :3], col_w)
        img[y0:y0 + wide_h, x:x + col_w] = im[:wide_h]
    y1 = title_h + label_h + wide_h + gap + label_h
    xs = [W // 2 - col_w - gap // 2, W // 2 + gap // 2]
    for x, path in zip(xs, (os.path.join(od, 'flat_close.png'), os.path.join(fd, 'fit_night_close.png'))):
        im = fit(load(path)[..., :3], col_w)
        img[y1:y1 + col_w, x:x + col_w] = im[:col_w]
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(pil)
    ft, fl = ImageFont.truetype(FONT, 50), ImageFont.truetype(FONT, 26)
    dr.text((pad, 26), 'JAX: DRAWN FLAT, LIT BY THE WORLD', font=ft, fill=(250, 248, 240))
    for i, (_, label) in enumerate(tops):
        dr.text((pad + i * (col_w + gap), title_h + 10), label, font=fl, fill=(250, 248, 240))
    ly = title_h + label_h + wide_h + gap + 12
    dr.text((xs[0], ly), 'BEFORE: GLOWS ITS OWN COLOURS', font=fl, fill=(170, 176, 190))
    dr.text((xs[1], ly), 'NOW: TAKES THE ROOM\'S LIGHT', font=fl, fill=(250, 248, 240))
    pil.convert('RGB').save(sheet, quality=92)
    print('sheet', sheet, pil.size)


DESIGNS10 = [('round', 'ROUND CLASSIC', 'round head, stick limbs'), ('fit', 'FIT CARTOON', 'full body, bean eyes'),
             ('chibi', 'CHIBI', 'giant head, big eyes'), ('lanky', 'LANKY', 'tall, small head'),
             ('anime', 'BIG EYES', 'anime eyes, pointed chin'), ('blocky', 'BLOCKY', 'square head, boxy body'),
             ('paper', 'PAPER CUTOUT', 'white sticker border'), ('ink', 'HEAVY INK', 'brushy line, hatching'),
             ('soft', 'SOFT PASTEL', 'no outline, soft colours'), ('minimal', 'MINIMAL', 'dot eyes, simplest face')]


DESIGNS20 = [('hose', 'RUBBER HOSE', '1930s: pie eyes, gloves'), ('noir2', 'COMIC NOIR', 'black & white ink, green hoodie'),
             ('neon', 'NEON', 'dark body, glowing outline'), ('story', 'STORYBOOK', 'watercolour, brown brush line'),
             ('retro', 'RETRO 50s', 'flat graphic, wide shoulders'), ('vinyl', 'VINYL TOY', 'glossy collectible'),
             ('crayon', 'CRAYON', 'streaky crayon, rough line'), ('shadow', 'SHADOW', 'silhouette, glowing eyes'),
             ('pop', 'POP ART', 'bold colour, halftone dots'), ('pencil', 'PENCIL SKETCH', 'notebook doodle, hatching')]


def designs_sheet(rd, sheet, which='1'):
    """Ten designs (designs10.py renders in rd): two rows of five, each a full-length shot over a close-up.
    which='1' is designs 1-10, '2' the ten in other art styles (11-20)."""
    items = DESIGNS10 if which == '1' else DESIGNS20
    first = 1 if which == '1' else 11
    col_w, gap, pad, title_h, label_h = 400, 16, 34, 100, 74
    full_h = round(col_w * 1920 / 1080)
    row_h = label_h + full_h + gap + col_w + gap * 2
    W = pad * 2 + col_w * 5 + gap * 4
    H = title_h + row_h * 2 + pad
    img = np.zeros((H, W, 3), np.float32)
    img[:] = np.array((0.075, 0.08, 0.095), np.float32)
    for i, (d, _, _) in enumerate(items):
        x = pad + (i % 5) * (col_w + gap)
        y0 = title_h + (i // 5) * row_h + label_h
        full = fit(load(os.path.join(rd, f'{d}_full.png'))[..., :3], col_w)
        img[y0:y0 + full_h, x:x + col_w] = full[:full_h]
        y1 = y0 + full_h + gap
        close = fit(load(os.path.join(rd, f'{d}_close.png'))[..., :3], col_w)
        img[y1:y1 + col_w, x:x + col_w] = close[:col_w]
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(pil)
    ft, fl, fn = ImageFont.truetype(FONT, 50), ImageFont.truetype(FONT, 31), ImageFont.truetype(FONT, 21)
    dr.text((pad, 24), 'JAX: 10 DESIGNS THAT FIT THE 3D WORLD' if which == '1' else 'JAX: 10 MORE, IN OTHER ART STYLES',
            font=ft, fill=(250, 248, 240))
    for i, (d, name, note) in enumerate(items):
        x = pad + (i % 5) * (col_w + gap)
        y = title_h + (i // 5) * row_h
        dr.text((x, y + 2), f'{i + first}  {name}', font=fl, fill=(250, 248, 240))
        dr.text((x + 2, y + 42), note, font=fn, fill=(170, 176, 190))
    pil.convert('RGB').save(sheet, quality=90)
    print('sheet', sheet, pil.size)


RETRO = [('jax', 'JAX', 'the host', 'normal'), ('brock', 'BROCK', 'the bully', 'wide'),
         ('benny', 'BENNY', 'the big kid', 'round'), ('maya', 'MAYA', 'the smart girl', 'normal'),
         ('priya', 'PRIYA', 'the sporty girl', 'slim'), ('kenji', 'KENJI', 'the nerd', 'skinny'),
         ('hale', 'MR. HALE', 'the teacher', 'tall and thin'), ('moore', 'PRINCIPAL MOORE', 'the principal', 'round'),
         ('banks', 'OFFICER BANKS', 'the cop', 'broad'), ('earl', 'EARL', 'the janitor', 'chunky')]


def retro_sheet(rd, sheet):
    """The retro cast (retro_cast.py renders in rd): the group shot across the top, then everyone full length."""
    col_w, gap, pad, title_h, label_h = 400, 16, 34, 100, 78
    W = pad * 2 + col_w * 5 + gap * 4
    group_h = round((W - pad * 2) * 1080 / 1920)
    full_h = round(col_w * 1920 / 1080)
    H = title_h + group_h + gap * 2 + (label_h + full_h + gap) * 2 + pad
    img = np.zeros((H, W, 3), np.float32)
    img[:] = np.array((0.075, 0.08, 0.095), np.float32)
    g = fit(load(os.path.join(rd, 'retro_group.png'))[..., :3], W - pad * 2)
    img[title_h:title_h + group_h, pad:W - pad] = g[:group_h]
    y_rows = title_h + group_h + gap * 2
    for i, (k, _, _, _) in enumerate(RETRO):
        x = pad + (i % 5) * (col_w + gap)
        y0 = y_rows + (i // 5) * (label_h + full_h + gap) + label_h
        f = fit(load(os.path.join(rd, f'retro_{k}.png'))[..., :3], col_w)
        img[y0:y0 + full_h, x:x + col_w] = f[:full_h]
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(pil)
    ft, fl, fn = ImageFont.truetype(FONT, 50), ImageFont.truetype(FONT, 30), ImageFont.truetype(FONT, 21)
    dr.text((pad, 24), 'THE CAST, IN DESIGN 15 (RETRO)', font=ft, fill=(250, 248, 240))
    for i, (k, name, role, build) in enumerate(RETRO):
        x = pad + (i % 5) * (col_w + gap)
        y = y_rows + (i // 5) * (label_h + full_h + gap)
        dr.text((x, y + 4), name, font=fl, fill=(250, 248, 240))
        dr.text((x + 2, y + 44), f'{role}, {build} build', font=fn, fill=(170, 176, 190))
    pil.convert('RGB').save(sheet, quality=90)
    print('sheet', sheet, pil.size)


if __name__ == '__main__':
    if sys.argv[1] == 'retro':
        retro_sheet(sys.argv[2], sys.argv[3])
        sys.exit()
    if sys.argv[1] == 'fit':
        fit_sheet(sys.argv[2], sys.argv[3], sys.argv[4])
    elif sys.argv[1] == 'designs':
        designs_sheet(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else '1')
    else:
        main(sys.argv[1], sys.argv[2])
