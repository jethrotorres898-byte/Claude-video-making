"""Pictures for the Louis Braille video, into art/:
- portrait.png: the painted portrait of the grown-up Louis on the classroom wall (the 1854 shot);
- cell12.png: Barbier's code, twelve dot places in a tall cell (too big for one fingertip);
- cell6.png: Louis's cell, six dot places, small enough to sit under one fingertip;
- today_elevator.png, today_sign.png, today_medicine.png: braille in everyday life.
Usage: python art.py"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import people  # noqa: E402

OUT = os.path.join(HERE, 'art')
FONT = os.path.join(HERE, '..', '..', 'assets', 'fonts', 'Nunito-Black.ttf')
INK = (36, 26, 25)
PAPER = (244, 236, 214)
os.makedirs(OUT, exist_ok=True)


def grain(im, k=7, seed=3):
    rng = np.random.default_rng(seed)
    a = np.asarray(im).astype(np.int16)
    n = rng.normal(0, k, a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), im.mode)


def portrait(name='louis_adult', look=None, face='calm', out='portrait.png', bg_col=(58, 46, 36), glow=(128, 104, 74)):
    people.LOOKS[name] = (look or dict(hat='hair', hat_col='#4a2e1a', outfit='suit', top_col='#24242c', tie='#ece4d2'), 1.72)
    img, _, _ = people.sprite(name, 'front', 0.3, face)
    pic = Image.fromarray(img)
    W, D = pic.width, people.D
    top = pic.getchannel('A').getbbox()[1]
    cw = int(1.7 * D)   # head and shoulders
    crop = pic.crop(((W - cw) // 2, top - int(0.2 * D), (W + cw) // 2, top - int(0.2 * D) + int(cw * 1.26)))
    bg = Image.new('RGB', crop.size, bg_col)
    g = Image.new('L', crop.size, 0)
    ImageDraw.Draw(g).ellipse((-crop.width * 0.2, -crop.height * 0.1, crop.width * 1.2, crop.height * 1.0), fill=255)
    g = g.filter(ImageFilter.GaussianBlur(crop.width * 0.12))
    bg = Image.composite(Image.new('RGB', crop.size, glow), bg, g)
    bg.paste(crop, mask=crop.getchannel('A'))
    pic = grain(bg.resize((760, 960), Image.LANCZOS), 6)
    pic.save(os.path.join(OUT, out))


def card(w, h, label, draw_inside, out, scale=2):
    """A cream paper card with rounded corners, an ink border, a soft shadow and a label underneath."""
    W, H = w * scale, h * scale
    im = Image.new('RGBA', (W + 60 * scale, H + 140 * scale), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((36 * scale, 40 * scale, 36 * scale + W, 40 * scale + H), 40 * scale, fill=(0, 0, 0, 110))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14 * scale)))
    d = ImageDraw.Draw(im)
    x0, y0 = 30 * scale, 30 * scale
    d.rounded_rectangle((x0, y0, x0 + W, y0 + H), 40 * scale, fill=PAPER + (255,), outline=INK + (255,), width=7 * scale)
    draw_inside(d, x0, y0, W, H, scale)
    f = ImageFont.truetype(FONT, 64 * scale)
    tw = d.textlength(label, font=f)
    cx = x0 + W / 2
    d.text((cx - tw / 2 + 4 * scale, y0 + H + 34 * scale), label, font=f, fill=(0, 0, 0, 160))
    d.text((cx - tw / 2, y0 + H + 30 * scale), label, font=f, fill=(255, 255, 255, 255), stroke_width=6 * scale, stroke_fill=INK + (255,))
    im = im.resize((im.width // scale, im.height // scale), Image.LANCZOS)
    im.save(os.path.join(OUT, out))


def dot(d, x, y, r, on):
    if on:   # a raised dot: shaded, with a highlight
        d.ellipse((x - r, y - r, x + r, y + r), fill=(70, 58, 52, 255))
        d.ellipse((x - r * 0.55, y - r * 0.7, x + r * 0.1, y - r * 0.05), fill=(150, 136, 124, 255))
    else:
        d.ellipse((x - r, y - r, x + r, y + r), outline=(190, 176, 150, 255), width=max(2, int(r * 0.18)))


def cell12(d, x0, y0, W, H, s):
    on = [(0, 0), (0, 2), (1, 1), (1, 3), (0, 4), (1, 5), (0, 5)]
    for c in range(2):
        for r in range(6):
            dot(d, x0 + W * (0.32 + 0.36 * c), y0 + H * (0.1 + 0.16 * r), 34 * s, (c, r) in on)


def cell6(d, x0, y0, W, H, s):
    on = [(0, 0), (0, 1), (1, 0)]   # dots 1, 2 and 4 (a letter)
    for c in range(2):
        for r in range(3):
            dot(d, x0 + W * (0.36 + 0.28 * c), y0 + H * (0.24 + 0.24 * r), 40 * s, (c, r) in on)
    # a see-through fingertip resting on the whole cell: the six dots fit under it
    im = d._image
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    fx, fy, fw = x0 + W * 0.5, y0 + H * 0.5, W * 0.5
    ld.rounded_rectangle((fx - fw / 2, y0 - H * 0.6, fx + fw / 2, fy + fw * 0.5), int(fw / 2), fill=(236, 196, 166, 120),
                         outline=INK + (255,), width=6 * s)
    ld.rounded_rectangle((fx - fw * 0.26, fy - fw * 0.5, fx + fw * 0.26, fy + fw * 0.18), int(fw * 0.24), fill=(250, 232, 216, 90),
                         outline=(150, 110, 90, 200), width=4 * s)
    im.alpha_composite(layer)


def elevator(d, x0, y0, W, H, s):
    d.rounded_rectangle((x0 + W * 0.12, y0 + H * 0.06, x0 + W * 0.88, y0 + H * 0.94), 24 * s, fill=(176, 180, 186, 255), outline=INK + (255,), width=5 * s)
    f = ImageFont.truetype(FONT, 70 * s)
    for i, n in enumerate(('3', '2', '1')):
        cy = y0 + H * (0.22 + 0.28 * i)
        cx = x0 + W * 0.38
        d.ellipse((cx - 62 * s, cy - 62 * s, cx + 62 * s, cy + 62 * s), fill=(232, 232, 228, 255), outline=INK + (255,), width=5 * s)
        d.text((cx - d.textlength(n, font=f) / 2, cy - 48 * s), n, font=f, fill=INK + (255,))
        for k, (dx, dy) in enumerate(((0, 0), (0, 1), (1, 0))[:i + 1]):
            dot(d, x0 + W * 0.66 + dx * 26 * s, cy - 26 * s + dy * 26 * s, 10 * s, True)


def sign(d, x0, y0, W, H, s):
    d.rounded_rectangle((x0 + W * 0.1, y0 + H * 0.2, x0 + W * 0.9, y0 + H * 0.8), 20 * s, fill=(40, 70, 130, 255), outline=INK + (255,), width=5 * s)
    f = ImageFont.truetype(FONT, 110 * s)
    t = 'EXIT'
    d.text((x0 + W / 2 - d.textlength(t, font=f) / 2, y0 + H * 0.26), t, font=f, fill=(255, 255, 255, 255))
    for i in range(10):
        dot(d, x0 + W * (0.25 + 0.055 * i), y0 + H * (0.66 + 0.04 * (i % 2)), 9 * s, True)


def medicine(d, x0, y0, W, H, s):
    d.polygon([(x0 + W * 0.15, y0 + H * 0.3), (x0 + W * 0.55, y0 + H * 0.12), (x0 + W * 0.88, y0 + H * 0.24), (x0 + W * 0.48, y0 + H * 0.42)],
              fill=(250, 250, 248, 255), outline=INK + (255,))
    d.polygon([(x0 + W * 0.15, y0 + H * 0.3), (x0 + W * 0.48, y0 + H * 0.42), (x0 + W * 0.48, y0 + H * 0.88), (x0 + W * 0.15, y0 + H * 0.74)],
              fill=(226, 232, 240, 255), outline=INK + (255,))
    d.polygon([(x0 + W * 0.48, y0 + H * 0.42), (x0 + W * 0.88, y0 + H * 0.24), (x0 + W * 0.88, y0 + H * 0.7), (x0 + W * 0.48, y0 + H * 0.88)],
              fill=(240, 244, 248, 255), outline=INK + (255,))
    d.line([(x0 + W * 0.52, y0 + H * 0.5), (x0 + W * 0.84, y0 + H * 0.36)], fill=(200, 60, 60, 255), width=14 * s)
    for i in range(8):
        dot(d, x0 + W * (0.54 + 0.04 * i), y0 + H * (0.62 - 0.018 * i + 0.02 * (i % 2)), 8 * s, True)


portrait()
portrait('barbier', dict(hat='kepi', hat_col='#2a3352', outfit='tunic', top_col='#3a4a6a', mustache='brush'), 'neutral', 'barbier.png',
         (44, 50, 62), (96, 108, 128))
card(520, 860, 'TOO BIG', cell12, 'cell12.png')
card(560, 640, '6 DOTS', cell6, 'cell6.png')
card(520, 640, 'ELEVATORS', elevator, 'today_elevator.png')
card(560, 420, 'SIGNS', sign, 'today_sign.png')
card(560, 520, 'MEDICINE', medicine, 'today_medicine.png')
print('art ->', OUT)
