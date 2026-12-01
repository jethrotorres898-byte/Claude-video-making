"""Paints the pictures the 3D sets hang up (world.py loads them as image textures): the classroom board with
a² + b² = c², the math contest poster with the $500 bonus, classroom posters, the view through the classroom windows
and the bedroom window at night, the conference banner and its projection screen with the trigonometry, a generic
math journal, an old math book, the city's banner, and a painted floor of tiles. Flat colour with a soft painted
grain, as in the cast; no real logos or covers.

Usage: python paint.py   (writes art/tex/*.png)
"""
import math
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'art', 'tex')
FONTS = os.path.join(ROOT, 'assets', 'fonts')
ANTON, NUNITO, CHALK, MARKER = (os.path.join(FONTS, f) for f in ('Anton-Regular.ttf', 'Nunito-Black.ttf', 'PatrickHand.ttf', 'PermanentMarker.ttf'))
INK = (36, 26, 25)
rng = np.random.default_rng(3)


def font(path, size):
    return ImageFont.truetype(path, size)


def grain(im, k=7, blot=8):
    """A soft painted grain: blotchy wash variation plus fine tooth, so flat colour reads as paint."""
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    lo = cv2.resize(rng.normal(0, 1, (max(2, h // 60), max(2, w // 60))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    fine = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 0.8)
    a[..., :3] += (lo * blot + fine * k * 0.5)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), im.mode)


def save(name, im):
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, name))
    print('wrote', name, im.size)


def chalk_text(d, xy, text, size, fill=(240, 240, 228), anchor='mm', f=CHALK):
    d.text(xy, text, font=font(f, size), fill=fill, anchor=anchor)


def triangle_with_squares(d, ox, oy, s, line, fill_sq=None, width=6, labels=True, f=CHALK, size=None):
    """The classic picture: a right triangle with legs 3 and 4 (units of s), and a square on each side."""
    A, B, C = np.array((ox, oy)), np.array((ox + 4 * s, oy)), np.array((ox, oy - 3 * s))   # right angle at A
    def sq(p, q):   # the square on the outside of side pq
        v = q - p
        nrm = np.array((v[1], -v[0]))
        if np.dot(nrm, (A + B + C) / 3 - p) > 0:
            nrm = -nrm
        return [tuple(p), tuple(q), tuple(q + nrm), tuple(p + nrm)]
    for (p, q), col in zip(((A, B), (A, C), (C, B)), fill_sq or (None, None, None)):
        pts = sq(p, q)
        if col:
            d.polygon(pts, fill=col)
        d.line(pts + [pts[0]], fill=line, width=width)
    d.line([tuple(A), tuple(B), tuple(C), tuple(A)], fill=line, width=width + 2)
    d.line([(ox + 0.35 * s, oy), (ox + 0.35 * s, oy - 0.35 * s), (ox, oy - 0.35 * s)], fill=line, width=max(2, width - 2))
    if labels:
        size = size or int(0.7 * s)
        d.text((ox + 2 * s, oy + 2 * s), "b²", font=font(f, size), fill=line, anchor='mm')
        d.text((ox - 1.5 * s, oy - 1.5 * s), "a²", font=font(f, size), fill=line, anchor='mm')
        d.text((ox + 3.6 * s, oy - 3.6 * s), "c²", font=font(f, size), fill=line, anchor='mm')


def board():
    w, h = 1800, 800
    im = Image.new('RGB', (w, h), (44, 86, 66))
    d = ImageDraw.Draw(im)
    for k in range(40):   # old chalk smears
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        d.ellipse((x - 120, y - 30, x + 120, y + 30), fill=(54, 98, 76))
    im = im.filter(ImageFilter.GaussianBlur(14))
    d = ImageDraw.Draw(im)
    chalk_text(d, (330, 120), "MATH CONTEST", 88)
    chalk_text(d, (330, 230), "Bonus question:", 64, (250, 226, 140))
    chalk_text(d, (330, 330), "a new proof of", 64)
    chalk_text(d, (330, 420), "a² + b² = c²", 92, (255, 240, 200))
    chalk_text(d, (330, 560), "Prize: $500!", 80, (250, 196, 150))
    triangle_with_squares(d, 1150, 560, 70, (240, 240, 228), width=7)
    chalk_text(d, (1500, 160), "?", 160, (250, 226, 140))
    save('board.png', grain(im, 8, 6))


def contest_poster():
    w, h = 900, 1200
    im = Image.new('RGB', (w, h), (252, 236, 196))
    d = ImageDraw.Draw(im)
    d.rectangle((24, 24, w - 24, h - 24), outline=INK, width=10)
    d.rectangle((24, 24, w - 24, 250), fill=(206, 56, 46))
    d.text((w / 2, 140), "MATH CONTEST", font=font(ANTON, 120), fill=(255, 250, 236), anchor='mm')
    d.text((w / 2, 330), "BONUS QUESTION", font=font(NUNITO, 64), fill=INK, anchor='mm')
    d.text((w / 2, 430), "Prove", font=font(NUNITO, 60), fill=INK, anchor='mm')
    d.text((w / 2, 530), "a² + b² = c²", font=font(ANTON, 110), fill=(40, 70, 150), anchor='mm')
    d.text((w / 2, 640), "in a NEW way!", font=font(NUNITO, 60), fill=INK, anchor='mm')
    triangle_with_squares(d, 210, 1040, 40, INK, fill_sq=((250, 200, 90), (120, 180, 230), (240, 140, 120)), width=6, labels=False)
    d.ellipse((560, 800, 840, 1080), fill=(250, 200, 60), outline=INK, width=8)
    d.text((700, 940), "$500", font=font(ANTON, 96), fill=INK, anchor='mm')
    save('poster_contest.png', grain(im))


def posters():
    # A planets poster and a "THINK!" poster for the classroom walls
    w, h = 700, 950
    im = Image.new('RGB', (w, h), (30, 40, 86))
    d = ImageDraw.Draw(im)
    for k in range(60):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(240, 240, 220))
    for (x, y, r, c) in ((180, 300, 90, (250, 200, 80)), (420, 520, 60, (220, 120, 90)), (540, 250, 40, (120, 200, 230)), (300, 760, 110, (210, 170, 120))):
        d.ellipse((x - r, y - r, x + r, y + r), fill=c, outline=INK, width=6)
    d.ellipse((190, 730, 410, 790), outline=(240, 230, 200), width=6)
    d.text((w / 2, 90), "PLANETS", font=font(ANTON, 96), fill=(250, 240, 220), anchor='mm')
    save('poster_planets.png', grain(im))
    im = Image.new('RGB', (w, h), (250, 214, 90))
    d = ImageDraw.Draw(im)
    d.text((w / 2, 300), "THINK", font=font(ANTON, 200), fill=INK, anchor='mm')
    d.text((w / 2, 520), "BIG!", font=font(ANTON, 220), fill=(206, 56, 46), anchor='mm')
    d.ellipse((260, 640, 440, 820), outline=INK, width=12)
    d.line((350, 820, 350, 880), fill=INK, width=12)
    save('poster_think.png', grain(im))


def window_day():
    w, h = 900, 1000
    im = Image.new('RGB', (w, h))
    a = np.zeros((h, w, 3), np.float32)
    for y in range(h):
        t = y / h
        a[y] = np.array((150, 196, 236)) * (1 - t) + np.array((226, 238, 240)) * t
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    for (x, y, r) in ((220, 220, 90), (640, 160, 70)):
        for dx in (-r, 0, r):
            d.ellipse((x + dx - r, y - r * 0.6, x + dx + r, y + r * 0.6), fill=(250, 250, 248))
    d.rectangle((0, 760, w, h), fill=(110, 160, 80))
    for (x, r) in ((120, 150), (420, 190), (760, 160)):   # trees
        d.rectangle((x - 18, 700, x + 18, 860), fill=(100, 70, 46))
        d.ellipse((x - r, 700 - 1.4 * r, x + r, 700 + 0.3 * r), fill=(70, 130, 60), outline=(40, 80, 40), width=6)
    save('window_day.png', grain(im.filter(ImageFilter.GaussianBlur(2)), 6))


def window_night():
    w, h = 900, 1000
    a = np.zeros((h, w, 3), np.float32)
    for y in range(h):
        t = y / h
        a[y] = np.array((14, 20, 52)) * (1 - t) + np.array((44, 52, 96)) * t
    im = Image.fromarray(a.astype(np.uint8))
    d = ImageDraw.Draw(im)
    for k in range(70):
        x, y = rng.uniform(0, w), rng.uniform(0, 600)
        r = rng.uniform(1.5, 3.5)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(250, 246, 220))
    d.ellipse((620, 120, 760, 260), fill=(250, 244, 214))
    for k in range(9):   # houses with lit windows
        x0 = k * 110 - 20
        hh = rng.uniform(150, 260)
        d.rectangle((x0, h - hh, x0 + 100, h), fill=(22, 26, 44))
        for j in range(3):
            if rng.random() < 0.6:
                wx, wy = x0 + 20 + 28 * (j % 2), h - hh + 30 + 60 * (j // 2)
                d.rectangle((wx, wy, wx + 18, wy + 24), fill=(250, 210, 120))
    save('window_night.png', grain(im.filter(ImageFilter.GaussianBlur(1.5)), 5))


def banner():
    w, h = 2400, 480
    im = Image.new('RGB', (w, h), (36, 52, 104))
    d = ImageDraw.Draw(im)
    d.rectangle((14, 14, w - 14, h - 14), outline=(250, 210, 90), width=12)
    d.text((w / 2, 190), "MATH CONFERENCE", font=font(ANTON, 200), fill=(255, 250, 236), anchor='mm')
    d.text((w / 2, 380), "ATLANTA  •  2023", font=font(NUNITO, 100), fill=(250, 210, 90), anchor='mm')
    save('banner_conf.png', grain(im, 6, 8))


def screen_proof():
    w, h = 1600, 900
    im = Image.new('RGB', (w, h), (250, 250, 246))
    d = ImageDraw.Draw(im)
    d.text((w / 2, 90), "A New Proof with Trigonometry", font=font(NUNITO, 72), fill=(30, 40, 90), anchor='mm')
    A, B, C = (220, 760), (760, 760), (220, 330)
    d.polygon([A, B, C], outline=(30, 40, 90), width=8)
    d.line([(260, 760), (260, 720), (220, 720)], fill=(30, 40, 90), width=5)
    d.arc((660, 660, 860, 860), 180, 218, fill=(206, 56, 46), width=8)
    d.text((630, 712), "B", font=font(NUNITO, 52), fill=(206, 56, 46), anchor='mm')
    d.text((490, 810), "b", font=font(NUNITO, 64), fill=(30, 40, 90), anchor='mm')
    d.text((170, 545), "a", font=font(NUNITO, 64), fill=(30, 40, 90), anchor='mm')
    d.text((530, 500), "c", font=font(NUNITO, 64), fill=(30, 40, 90), anchor='mm')
    for k, line in enumerate(("a / sin A = b / sin B", "(law of sines)", "...", "a² + b² = c²")):
        d.text((1150, 330 + 120 * k), line, font=font(NUNITO if k != 1 else CHALK, 60 if k != 3 else 76),
               fill=(30, 40, 90) if k != 3 else (30, 140, 70), anchor='mm')
    d.line([(1400, 690), (1430, 725), (1490, 645)], fill=(30, 140, 70), width=14)   # a tick
    save('screen_proof.png', grain(im, 4, 3))


def journal():
    w, h = 800, 1100
    im = Image.new('RGB', (w, h), (236, 228, 208))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 300), fill=(150, 34, 40))
    d.text((w / 2, 110), "THE MATH", font=font(ANTON, 110), fill=(255, 248, 236), anchor='mm')
    d.text((w / 2, 225), "JOURNAL", font=font(ANTON, 110), fill=(255, 248, 236), anchor='mm')
    d.text((w / 2, 360), "Volume 131", font=font(NUNITO, 44), fill=INK, anchor='mm')
    triangle_with_squares(d, 270, 800, 46, INK, fill_sq=((250, 200, 90), (120, 180, 230), (240, 140, 120)), width=6, labels=False)
    d.text((w / 2, 1030), "New Proofs of the Pythagorean Theorem", font=font(NUNITO, 34), fill=INK, anchor='mm')
    save('journal.png', grain(im))


def old_book():
    w, h = 700, 1000
    im = Image.new('RGB', (w, h), (110, 66, 40))
    d = ImageDraw.Draw(im)
    d.rectangle((40, 40, w - 40, h - 40), outline=(214, 176, 100), width=8)
    d.text((w / 2, 300), "PROOFS", font=font(ANTON, 110), fill=(226, 190, 110), anchor='mm')
    d.text((w / 2, 420), "of", font=font(NUNITO, 60), fill=(226, 190, 110), anchor='mm')
    d.text((w / 2, 540), "a² + b² = c²", font=font(ANTON, 96), fill=(226, 190, 110), anchor='mm')
    d.text((w / 2, 820), "1927", font=font(NUNITO, 56), fill=(226, 190, 110), anchor='mm')
    save('old_book.png', grain(im, 14, 20))


def city_banner():
    w, h = 2000, 420
    im = Image.new('RGB', (w, h), (240, 236, 224))
    d = ImageDraw.Draw(im)
    d.rectangle((10, 10, w - 10, h - 10), outline=(150, 34, 40), width=14)
    d.text((w / 2, 150), "CONGRATULATIONS!", font=font(ANTON, 170), fill=(150, 34, 40), anchor='mm')
    d.text((w / 2, 320), "CITY OF NEW ORLEANS", font=font(NUNITO, 90), fill=(36, 52, 104), anchor='mm')
    save('banner_city.png', grain(im, 5, 6))


def tiles():
    n, s = 8, 128
    im = Image.new('RGB', (n * s, n * s))
    d = ImageDraw.Draw(im)
    for i in range(n):
        for j in range(n):
            c = (214, 206, 186) if (i + j) % 2 == 0 else (150, 160, 170)
            d.rectangle((i * s, j * s, i * s + s - 1, j * s + s - 1), fill=c)
            d.rectangle((i * s, j * s, i * s + s - 1, j * s + s - 1), outline=(110, 104, 96), width=2)
    save('tiles.png', grain(im, 8, 8))


def calendar():
    """A wall calendar page (edit.py writes the month in the red band)."""
    w, h = 340, 440
    im = Image.new('RGB', (w, h), (248, 246, 240))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 110), fill=(196, 50, 44))
    for i in range(5):
        for j in range(7):
            x0, y0 = 18 + j * 44, 140 + i * 56
            d.rectangle((x0, y0, x0 + 38, y0 + 48), outline=(150, 144, 134), width=2)
    d.rectangle((0, 0, w - 1, h - 1), outline=INK, width=4)
    save('calendar.png', grain(im, 5, 4))


if __name__ == '__main__':
    for fn in (board, contest_poster, posters, window_day, window_night, banner, screen_proof, journal, old_book, city_banner, tiles, calendar):
        fn()
