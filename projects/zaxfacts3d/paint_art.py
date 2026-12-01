"""Paints the printed things of Zaxfacts' back lot (zaxfacts.blend, built with lib/setkit.py):
- four era wallpapers, tileable, written as textures (colour, flat normal, roughness) into the shared tex folder so
  kit3d.pbr() tiles them at real scale;
- into art/: shop signs for four street styles, an era poster each, street-name signs, book spines, a wall map, a
  chalkboard, and a newspaper.
Usage: python paint_art.py"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'art')
TEX = os.path.join(ROOT, 'projects', 'school3d', 'tex')
F = os.path.join(ROOT, 'assets', 'fonts')
NUNITO, ANTON, HAND, MARKER, OSWALD = (os.path.join(F, n) for n in ('Nunito-Black.ttf', 'Anton-Regular.ttf', 'PatrickHand.ttf',
                                                                    'PermanentMarker.ttf', 'Oswald-Bold.ttf'))
INK = (34, 30, 30)
R = random.Random(23)


def font(path, size):
    return ImageFont.truetype(path, size)


def save(name, im):
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, name + '.png'))


def grain(im, k=6):
    w, h = im.size
    n = Image.effect_noise((w // 2, h // 2), 18).resize((w, h)).convert('L')
    g = Image.merge('RGB', (n, n, n))
    return Image.composite(im.convert('RGB'), g, Image.new('L', (w, h), 255 - k))


def texture(name, im, rough=200):
    """A tileable picture as a kit3d.pbr texture: colour, a flat normal map and an even roughness."""
    s = im.size
    im.convert('RGB').save(os.path.join(TEX, f'{name}_diff.jpg'), quality=92)
    Image.new('RGB', s, (128, 128, 255)).save(os.path.join(TEX, f'{name}_nor.jpg'), quality=95)
    Image.new('RGB', s, (rough, rough, rough)).save(os.path.join(TEX, f'{name}_rough.jpg'), quality=95)


def tile_draw(size, bg, motif, step):
    """A tileable pattern: motif(d, x, y) drawn on a grid, wrapped across the edges."""
    im = Image.new('RGB', (size, size), bg)
    d = ImageDraw.Draw(im)
    for gx in range(-1, size // step + 2):
        for gy in range(-1, size // step + 2):
            motif(d, gx * step, gy * step, gx, gy)
    return im


def wallpapers():
    s = 1024
    # 1800s: deep red with gold diamonds and dots (damask-like)
    def damask(d, x, y, gx, gy):
        o = 64 if gy % 2 else 0
        cx, cy = x + o, y
        d.polygon([(cx, cy - 46), (cx + 30, cy), (cx, cy + 46), (cx - 30, cy)], outline=(196, 150, 70), width=6)
        d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(196, 150, 70))
        for a in range(4):
            px, py = cx + 64 * math.cos(a * math.pi / 2 + math.pi / 4) * 0.7, cy + 64 * math.sin(a * math.pi / 2 + math.pi / 4) * 0.7
            d.ellipse((px - 4, py - 4, px + 4, py + 4), fill=(170, 120, 60))
    texture('wallpaper_damask', grain(tile_draw(s, (118, 30, 34), damask, 128), 5))

    # 1920s: cream and sage stripes with a thin gold line
    im = Image.new('RGB', (s, s), (232, 222, 196))
    d = ImageDraw.Draw(im)
    for x in range(0, s, 128):
        d.rectangle((x, 0, x + 52, s), fill=(168, 184, 150))
        d.line([(x + 76, 0), (x + 76, s)], fill=(190, 160, 90), width=4)
    texture('wallpaper_stripe', grain(im, 5))

    # 1940s: small flowers on pale green
    def floral(d, x, y, gx, gy):
        o = 48 if gy % 2 else 0
        cx, cy = x + o, y
        for a in range(5):
            px, py = cx + 14 * math.cos(a * 2 * math.pi / 5), cy + 14 * math.sin(a * 2 * math.pi / 5)
            d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=(214, 120, 120))
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(236, 200, 90))
        d.line([(cx + 10, cy + 16), (cx + 26, cy + 36)], fill=(110, 140, 90), width=4)
    texture('wallpaper_floral', grain(tile_draw(s, (204, 222, 196), floral, 96), 5))

    # 1960s: big orange and brown circles
    def geo(d, x, y, gx, gy):
        o = 64 if gy % 2 else 0
        cx, cy = x + o, y
        d.ellipse((cx - 52, cy - 52, cx + 52, cy + 52), fill=(214, 120, 40))
        d.ellipse((cx - 34, cy - 34, cx + 34, cy + 34), fill=(120, 70, 36))
        d.ellipse((cx - 16, cy - 16, cx + 16, cy + 16), fill=(236, 200, 120))
    texture('wallpaper_geo', grain(tile_draw(s, (238, 222, 186), geo, 128), 5))


SIGNS = {
    'paris': (['BOULANGERIE', 'CAFÉ', 'HÔTEL', 'PHARMACIE', 'TABAC', 'LIBRAIRIE'], (30, 70, 52), (232, 196, 110), OSWALD),
    'london': (['BAKER', 'TEA ROOM', 'TAILOR', 'GROCER', 'CHEMIST', 'BOOKSHOP'], (20, 22, 26), (226, 186, 96), OSWALD),
    'main': (['DINER', 'HARDWARE', 'BARBER', 'DRUGS', 'BANK', 'CINEMA'], (164, 34, 32), (250, 246, 236), ANTON),
    'modern': (['COFFEE', 'PIZZA', 'PHONES', 'GYM', 'BOOKS', 'SALON'], (246, 246, 242), (34, 40, 52), NUNITO),
}


def shop_signs():
    for style, (words, bg, fg, f) in SIGNS.items():
        for i, wd in enumerate(words):
            w, h = 1600, 300
            im = Image.new('RGB', (w, h), bg)
            d = ImageDraw.Draw(im)
            d.rectangle((12, 12, w - 12, h - 12), outline=fg, width=8)
            fs = 190
            while font(f, fs).getlength(wd) > w * 0.82:
                fs -= 6
            d.text((w / 2, h / 2 + 4), wd, font=font(f, fs), fill=fg, anchor='mm')
            save(f'sign_{style}_{i}', grain(im, 4))


def street_names():
    for name, txt, bg, fg in (('street_paris', 'RUE DES LILAS', (26, 52, 110), (250, 250, 250)), ('street_london', 'KING STREET', (250, 250, 246), (20, 20, 20)),
                              ('street_main', 'MAIN ST', (30, 110, 60), (250, 250, 250)), ('street_modern', 'PARK AVE', (30, 110, 60), (250, 250, 250))):
        w, h = 900, 240
        im = Image.new('RGB', (w, h), bg)
        d = ImageDraw.Draw(im)
        d.rectangle((10, 10, w - 10, h - 10), outline=fg, width=8)
        d.text((w / 2, h / 2), txt, font=font(OSWALD, 130), fill=fg, anchor='mm')
        save(name, im)


def posters():
    items = [('poster_1800s', (236, 222, 186), INK, 'GRAND\nCIRCUS', 'TONIGHT AT 8', (170, 40, 30)),
             ('poster_1920s', (26, 26, 34), (240, 200, 90), 'JAZZ\nTONIGHT', 'THE BLUE ROOM', (240, 200, 90)),
             ('poster_1940s', (40, 70, 110), (250, 240, 220), 'DANCE\nSATURDAY', 'TOWN HALL  7 PM', (240, 190, 70)),
             ('poster_1960s', (240, 120, 40), (255, 250, 230), 'ROCK\n& ROLL', 'LIVE AT THE ROXY', (40, 30, 30)),
             ('poster_modern', (250, 250, 248), (30, 30, 36), 'CITY\nMARATHON', 'SUNDAY 9 AM', (220, 50, 60))]
    for name, bg, fg, title, sub, acc in items:
        w, h = 900, 1200
        im = Image.new('RGB', (w, h), bg)
        d = ImageDraw.Draw(im)
        d.rectangle((0, h - 330, w, h - 300), fill=acc)
        fs = 230
        while max(font(ANTON, fs).getlength(line) for line in title.split('\n')) > w * 0.86:
            fs -= 8
        d.multiline_text((w / 2, 470), title, font=font(ANTON, fs), fill=fg, anchor='mm', align='center', spacing=10)
        d.text((w / 2, h - 170), sub, font=font(OSWALD, 74), fill=fg, anchor='mm')
        d.rectangle((0, 0, w - 1, h - 1), outline=acc, width=22)
        save(name, grain(im))


def spines(i):
    w, h = 1500, 540
    r = random.Random(200 + i)
    im = Image.new('RGB', (w, h), (58, 38, 26))
    d = ImageDraw.Draw(im)
    pal = [(150, 34, 30), (32, 62, 120), (34, 100, 58), (196, 150, 52), (110, 44, 100), (226, 218, 196), (40, 40, 46), (190, 90, 32),
           (70, 120, 160), (120, 70, 40), (160, 160, 150)]
    x = 6
    while x < w - 40:
        bw = r.randint(28, 78)
        if r.random() < 0.05:
            for k in range(r.randint(3, 5)):
                c = r.choice(pal)
                bh2 = r.randint(30, 44)
                y1 = h - k * bh2
                d.rectangle((x, y1 - bh2, x + 230, y1 - 2), fill=c, outline=INK, width=3)
            x += 236
            continue
        bh = int(h * r.uniform(0.62, 0.97))
        c = r.choice(pal)
        d.rectangle((x, h - bh, x + bw, h), fill=c, outline=INK, width=3)
        dark = tuple(int(v * 0.7) for v in c)
        for yy in (h - bh + 24, h - 36):
            d.rectangle((x + 3, yy, x + bw - 3, yy + 10), fill=dark)
        if bw > 40 and r.random() < 0.7:
            for k in range(r.randint(1, 3)):
                ty = h - bh + 60 + k * 26
                d.line([(x + 10, ty), (x + bw - 10, ty)], fill=(220, 180, 80), width=6)
        x += bw + r.choice([0, 0, 0, 2])
    save(f'spines{i}', grain(im, 5))


def wall_map():
    w, h = 1400, 900
    im = Image.new('RGB', (w, h), (226, 214, 180))
    d = ImageDraw.Draw(im)
    blobs = [(260, 280, 230, 170), (330, 560, 120, 190), (700, 260, 130, 110), (760, 520, 150, 200), (1060, 300, 260, 170), (1180, 640, 120, 80)]
    for (x, y, rx, ry) in blobs:   # made-up continents on an old-paper sea
        pts = []
        for i in range(24):
            a = i * math.pi / 12
            k = 1 + 0.18 * math.sin(3 * a + x) + 0.1 * math.cos(5 * a + y)
            pts.append((x + rx * k * math.cos(a), y + ry * k * math.sin(a)))
        d.polygon(pts, fill=(196, 170, 120), outline=(110, 80, 50))
    for x in range(0, w, 100):
        d.line([(x, 0), (x, h)], fill=(200, 184, 150), width=2)
    for y in range(0, h, 100):
        d.line([(0, y), (w, y)], fill=(200, 184, 150), width=2)
    d.rectangle((0, 0, w - 1, h - 1), outline=(90, 60, 40), width=24)
    save('wall_map', grain(im))


def chalkboard():
    w, h = 2400, 1100
    im = Image.new('RGB', (w, h), (36, 64, 52))
    d = ImageDraw.Draw(im)
    for _ in range(9000):
        x, y = R.uniform(0, w), R.uniform(0, h)
        g = R.randint(45, 70)
        d.point((x, y), fill=(g, g + 26, g + 14))
    chalk, yellow = (236, 238, 230), (246, 226, 140)
    d.text((90, 60), 'Lesson 4: Fractions', font=font(HAND, 120), fill=yellow)
    d.text((110, 270), '1/2 + 1/4 = 3/4', font=font(HAND, 150), fill=chalk)
    d.text((110, 480), '2/3 of 9 = 6', font=font(HAND, 150), fill=chalk)
    for i, (cx, frac) in enumerate(((1700, 0.5), (2050, 0.75))):   # two pies
        d.ellipse((cx - 150, 300, cx + 150, 600), outline=chalk, width=10)
        d.pieslice((cx - 150, 300, cx + 150, 600), -90, -90 + 360 * frac, fill=(150, 175, 160), outline=chalk, width=10)
    d.text((110, 760), 'Homework: page 12', font=font(HAND, 120), fill=(240, 170, 170))
    save('chalkboard', grain(im, 5))


def newspaper():
    w, h = 900, 1200
    im = Image.new('RGB', (w, h), (232, 226, 210))
    d = ImageDraw.Draw(im)
    d.text((w / 2, 90), 'THE DAILY NEWS', font=font(OSWALD, 96), fill=INK, anchor='mm')
    d.line([(40, 160), (w - 40, 160)], fill=INK, width=6)
    d.text((w / 2, 250), 'EXTRA! EXTRA!', font=font(ANTON, 110), fill=INK, anchor='mm')
    d.rectangle((60, 330, 480, 640), fill=(150, 146, 136))
    for k in range(30):
        y = 340 + k * 26
        if y > h - 60:
            break
        x0 = 520 if y < 650 else 60
        d.line([(x0, y), (w - 60, y)], fill=(120, 116, 110), width=8)
    save('newspaper', grain(im, 6))


def wheat_card():
    """A strip of wheat for the fields (3 m x 1 m of crop on a see-through card): golden stalks, ears and a few leaves."""
    w, h = 1800, 600
    r = random.Random(31)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(420):
        x = r.uniform(0, w)
        top = r.uniform(30, 150)
        lean = r.uniform(-30, 30)
        g = r.uniform(0.82, 1.08)
        stalk = tuple(int(c * g) for c in (196, 156, 70)) + (255,)
        d.line([(x, h), (x + lean, top + 60)], fill=stalk, width=5)
        ear = tuple(int(c * g) for c in (226, 182, 86)) + (255,)
        ex, ey = x + lean, top
        d.ellipse((ex - 11, ey - 4, ex + 11, ey + 70), fill=ear, outline=(150, 110, 40, 255), width=2)
        if r.random() < 0.25:
            d.line([(x + lean * 0.4, h * 0.6), (x + lean * 0.4 + r.uniform(-40, 40), h * 0.45)], fill=(170, 150, 70, 255), width=4)
    save('wheat_card', im)


def main():
    wheat_card()
    wallpapers()
    shop_signs()
    street_names()
    posters()
    for i in range(4):
        spines(i)
    wall_map()
    chalkboard()
    newspaper()
    print('painted into', OUT, 'and wallpapers into', TEX)


if __name__ == '__main__':
    main()
