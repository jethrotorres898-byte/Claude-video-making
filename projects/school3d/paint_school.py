"""Paints the school's printed things (whiteboard writing, posters, the periodic table, the lunch menu, banners, signs,
the bulletin board, a clock face, the gym's court lines, the scoreboard) into art/ for build_school.py.
Usage: python paint_school.py"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'art')
F = os.path.join(ROOT, 'assets', 'fonts')
NUNITO, ANTON, HAND, MARKER = (os.path.join(F, n) for n in ('Nunito-Black.ttf', 'Anton-Regular.ttf', 'PatrickHand.ttf', 'PermanentMarker.ttf'))
INK = (34, 30, 30)
R = random.Random(7)


def font(path, size):
    return ImageFont.truetype(path, size)


def save(name, im):
    im.save(os.path.join(OUT, name + '.png'))


def paper_grain(im, k=6):
    """Faint print grain so flat colours don't look digital."""
    w, h = im.size
    n = Image.effect_noise((w // 2, h // 2), 18).resize((w, h)).convert('L')
    g = Image.merge('RGB', (n, n, n))
    return Image.blend(im.convert('RGB'), Image.composite(im.convert('RGB'), g, Image.new('L', (w, h), 255 - k)), 1.0)


def whiteboard_math():
    w, h = 2400, 1100
    im = Image.new('RGB', (w, h), (246, 247, 245))
    d = ImageDraw.Draw(im)
    blue, red, green, black = (36, 70, 170), (190, 40, 40), (30, 120, 60), (40, 40, 44)
    d.text((80, 50), 'Pythagorean Theorem', font=font(MARKER, 96), fill=blue)
    d.text((110, 200), 'a² + b² = c²', font=font(MARKER, 150), fill=black)
    d.polygon([(150, 820), (650, 820), (150, 470)], outline=red, width=12)
    d.rectangle((150, 770, 200, 820), outline=red, width=8)
    for t, xy in (('a', (90, 620)), ('b', (380, 840)), ('c', (420, 590))):
        d.text(xy, t, font=font(MARKER, 80), fill=red)
    d.text((1000, 300), 'Example:', font=font(MARKER, 80), fill=green)
    d.text((1000, 410), '3² + 4² = 5²', font=font(MARKER, 110), fill=black)
    d.text((1000, 560), '9 + 16 = 25', font=font(MARKER, 110), fill=black)
    d.line([(1800, 570), (1860, 630), (1980, 480)], fill=green, width=16)
    d.text((1000, 800), 'HW: p. 42  #1-10', font=font(MARKER, 90), fill=blue)
    d.text((1800, 60), 'Mon', font=font(MARKER, 80), fill=red)
    # faint ghosts of erased writing
    gh = Image.new('L', (w, h), 0)
    ImageDraw.Draw(gh).text((1500, 700), 'x + 5 = 12', font=font(MARKER, 110), fill=40)
    im = Image.composite(Image.new('RGB', (w, h), (205, 210, 214)), im, gh.filter(ImageFilter.GaussianBlur(6)))
    save('whiteboard_math', im)


def whiteboard_science():
    w, h = 2400, 1100
    im = Image.new('RGB', (w, h), (246, 247, 245))
    d = ImageDraw.Draw(im)
    blue, red, green, black = (36, 70, 170), (190, 40, 40), (30, 120, 60), (40, 40, 44)
    d.text((80, 50), 'States of Matter', font=font(MARKER, 100), fill=green)
    for i, (t, col) in enumerate((('SOLID', blue), ('LIQUID', red), ('GAS', black))):
        x = 120 + i * 720
        d.text((x, 260), t, font=font(MARKER, 90), fill=col)
        cx, cy = x + 220, 620
        for k in range(14):
            if t == 'SOLID':
                px, py = cx - 150 + (k % 5) * 75, cy - 110 + (k // 5) * 75
            elif t == 'LIQUID':
                px, py = cx - 180 + R.uniform(0, 360), cy - 60 + R.uniform(0, 160)
            else:
                px, py = cx - 260 + R.uniform(0, 520), cy - 200 + R.uniform(0, 400)
            d.ellipse((px - 26, py - 26, px + 26, py + 26), outline=col, width=9)
    d.text((120, 900), 'H₂O: ice → water → steam', font=font(MARKER, 90), fill=blue)
    save('whiteboard_science', im)


def poster(name, bg, title, sub, art=None, fg=(255, 255, 255)):
    w, h = 900, 1200
    im = Image.new('RGB', (w, h), bg)
    d = ImageDraw.Draw(im)
    if art:
        art(d, w, h)
    tf = font(ANTON, 200)
    d.text((w / 2, 230), title, font=tf, fill=fg, anchor='mm', stroke_width=8, stroke_fill=INK)
    d.text((w / 2, h - 140), sub, font=font(NUNITO, 62), fill=fg, anchor='mm', stroke_width=4, stroke_fill=INK)
    d.rectangle((0, 0, w - 1, h - 1), outline=(250, 250, 245), width=26)
    save(name, paper_grain(im))


def art_books(d, w, h):
    cols = [(230, 80, 60), (60, 140, 220), (250, 200, 60), (90, 180, 110), (180, 90, 200)]
    x = 170
    for i, c in enumerate(cols):
        bw, bh = 100 + (i % 2) * 30, 380 + (i * 37) % 120
        d.rectangle((x, 900 - bh, x + bw, 900), fill=c, outline=INK, width=8)
        d.line((x + 20, 900 - bh + 60, x + bw - 20, 900 - bh + 60), fill=INK, width=6)
        x += bw + 16
    d.rectangle((120, 900, w - 120, 940), fill=(140, 90, 50), outline=INK, width=8)


def art_heart(d, w, h):
    cx, cy, s = w / 2, 640, 230
    pts = [(cx + s * 16 * math.sin(t) ** 3 / 16, cy - s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16)
           for t in [i / 100 * 2 * math.pi for i in range(101)]]
    d.polygon(pts, fill=(235, 70, 90), outline=INK, width=10)


def art_atom(d, w, h):
    cx, cy = w / 2, 640
    for a in (0, 60, 120):
        pts = []
        for i in range(101):
            t = i / 100 * 2 * math.pi
            x, y = 300 * math.cos(t), 105 * math.sin(t)
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        d.line(pts, fill=(250, 250, 240), width=14)
    d.ellipse((cx - 60, cy - 60, cx + 60, cy + 60), fill=(250, 200, 60), outline=INK, width=8)


def art_pi(d, w, h):
    d.text((w / 2, 640), 'π', font=font(NUNITO, 520), fill=(250, 220, 90), anchor='mm', stroke_width=10, stroke_fill=INK)
    d.text((w / 2, 900), '3.14159265...', font=font(NUNITO, 70), fill=(255, 255, 255), anchor='mm')


ELEMENTS = [('H', 1, 1), ('He', 1, 18), ('Li', 2, 1), ('Be', 2, 2), ('B', 2, 13), ('C', 2, 14), ('N', 2, 15), ('O', 2, 16), ('F', 2, 17),
            ('Ne', 2, 18), ('Na', 3, 1), ('Mg', 3, 2), ('Al', 3, 13), ('Si', 3, 14), ('P', 3, 15), ('S', 3, 16), ('Cl', 3, 17), ('Ar', 3, 18)]
ROW4 = ['K', 'Ca', 'Sc', 'Ti', 'V', 'Cr', 'Mn', 'Fe', 'Co', 'Ni', 'Cu', 'Zn', 'Ga', 'Ge', 'As', 'Se', 'Br', 'Kr']
ROW5 = ['Rb', 'Sr', 'Y', 'Zr', 'Nb', 'Mo', 'Tc', 'Ru', 'Rh', 'Pd', 'Ag', 'Cd', 'In', 'Sn', 'Sb', 'Te', 'I', 'Xe']
ROW6 = ['Cs', 'Ba', 'La', 'Hf', 'Ta', 'W', 'Re', 'Os', 'Ir', 'Pt', 'Au', 'Hg', 'Tl', 'Pb', 'Bi', 'Po', 'At', 'Rn']
ROW7 = ['Fr', 'Ra', 'Ac', 'Rf', 'Db', 'Sg', 'Bh', 'Hs', 'Mt', 'Ds', 'Rg', 'Cn', 'Nh', 'Fl', 'Mc', 'Lv', 'Ts', 'Og']


def periodic_table():
    cw, chh, m = 120, 120, 60
    w, h = m * 2 + cw * 18, m * 2 + 180 + chh * 7
    im = Image.new('RGB', (w, h), (250, 248, 240))
    d = ImageDraw.Draw(im)
    d.text((w / 2, 80), 'PERIODIC TABLE OF THE ELEMENTS', font=font(ANTON, 90), fill=INK, anchor='mm')
    cells = list(ELEMENTS)
    for row, names in ((4, ROW4), (5, ROW5), (6, ROW6), (7, ROW7)):
        cells += [(s, row, g + 1) for g, s in enumerate(names)]
    groups = {1: (240, 120, 100), 2: (250, 180, 100), 13: (170, 200, 120), 14: (150, 200, 170), 15: (130, 190, 220), 16: (150, 170, 230),
              17: (200, 160, 230), 18: (230, 150, 200)}
    for s, row, g in cells:
        col = groups.get(g, (190, 200, 210))
        if s == 'H':
            col = (200, 220, 240)
        x0, y0 = m + (g - 1) * cw, m + 160 + (row - 1) * chh
        d.rectangle((x0 + 4, y0 + 4, x0 + cw - 4, y0 + chh - 4), fill=col, outline=INK, width=4)
        d.text((x0 + cw / 2, y0 + chh / 2 + 4), s, font=font(NUNITO, 52), fill=INK, anchor='mm')
    save('periodic_table', paper_grain(im))


def menu_board():
    w, h = 1600, 1000
    im = Image.new('RGB', (w, h), (38, 52, 44))
    d = ImageDraw.Draw(im)
    chalk = (238, 236, 226)
    d.text((w / 2, 110), "TODAY'S LUNCH", font=font(MARKER, 120), fill=(250, 220, 110), anchor='mm')
    items = [('Pizza slice', '$2.50'), ('Chicken tacos', '$3.00'), ('Mac & cheese', '$2.25'), ('Garden salad', '$2.00'), ('Milk', '$0.50'),
             ('Apple or banana', '$0.75')]
    for i, (a, b) in enumerate(items):
        y = 270 + i * 112
        d.text((140, y), a, font=font(HAND, 92), fill=chalk, anchor='lm')
        d.text((w - 140, y), b, font=font(HAND, 92), fill=chalk, anchor='rm')
        d.line((560, y + 10, w - 360, y + 10), fill=(120, 130, 120), width=3)
    d.rectangle((14, 14, w - 14, h - 14), outline=(150, 100, 60), width=28)
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    save('menu_board', im)


def banner(name, text, bg, fg, w=3000, h=600, sub=None):
    im = Image.new('RGB', (w, h), bg)
    d = ImageDraw.Draw(im)
    fs = int(h * 0.55)
    while font(ANTON, fs).getlength(text) > w * 0.86:
        fs -= 8
    d.text((w / 2, h / 2 - (40 if sub else 0)), text, font=font(ANTON, fs), fill=fg, anchor='mm', stroke_width=10, stroke_fill=INK)
    if sub:
        d.text((w / 2, h - 90), sub, font=font(NUNITO, 70), fill=fg, anchor='mm')
    for x in range(0, w, 120):   # zebra stripes along the edges
        d.polygon([(x, 0), (x + 60, 0), (x + 30, 40)], fill=INK)
        d.polygon([(x, h), (x + 60, h), (x + 30, h - 40)], fill=INK)
    save(name, paper_grain(im, 4))


def sign(name, text, bg=(30, 60, 120), fg=(255, 255, 255), w=1200, h=300, f=None, size=None):
    im = Image.new('RGB', (w, h), bg)
    d = ImageDraw.Draw(im)
    d.text((w / 2, h / 2), text, font=font(f or NUNITO, size or int(h * 0.52)), fill=fg, anchor='mm')
    d.rectangle((10, 10, w - 10, h - 10), outline=fg, width=10)
    save(name, im)


def exit_sign():
    im = Image.new('RGB', (600, 260), (250, 250, 245))
    d = ImageDraw.Draw(im)
    d.text((300, 132), 'EXIT', font=font(ANTON, 190), fill=(225, 30, 30), anchor='mm')
    save('exit', im)


def bulletin():
    w, h = 2000, 1100
    im = Image.new('RGB', (w, h), (176, 126, 78))
    d = ImageDraw.Draw(im)
    for _ in range(5000):   # cork
        x, y = R.uniform(0, w), R.uniform(0, h)
        c = R.choice([(150, 104, 62), (196, 146, 96), (160, 112, 70)])
        d.ellipse((x, y, x + R.uniform(2, 6), y + R.uniform(2, 6)), fill=c)
    notes = [('SCIENCE FAIR\nFriday!', (255, 245, 150)), ('CHESS CLUB\nRoom 104\n3:30 pm', (180, 230, 255)), ('BAKE SALE\ncookies $1', (255, 200, 210)),
             ('LOST:\nblue backpack', (255, 255, 255)), ('Spirit Week\nNEXT MONDAY', (200, 255, 190)), ('Try-outs:\nBASKETBALL', (255, 220, 170))]
    for i, (t, c) in enumerate(notes):
        x, y = 70 + (i % 3) * 640 + R.uniform(-20, 20), 60 + (i // 3) * 520 + R.uniform(-10, 30)
        pw, ph = 520, 420
        note = Image.new('RGBA', (pw, ph), c + (255,))
        nd = ImageDraw.Draw(note)
        nd.multiline_text((pw / 2, ph / 2), t, font=font(MARKER if i % 2 else HAND, 64 if i % 2 else 76), fill=INK, anchor='mm', align='center',
                          spacing=10)
        note = note.rotate(R.uniform(-6, 6), expand=True, resample=Image.BICUBIC)
        sh = Image.new('RGBA', note.size, (0, 0, 0, 0))
        sh.putalpha(note.split()[3].point(lambda a: a * 0.35))
        im.paste((60, 40, 20), (int(x) + 12, int(y) + 14), sh.split()[3])
        im.paste(note, (int(x), int(y)), note)
        d.ellipse((x + pw / 2 - 18, y + 10, x + pw / 2 + 18, y + 46), fill=R.choice([(220, 40, 40), (40, 90, 220), (40, 160, 60)]), outline=INK, width=3)
    d.rectangle((0, 0, w - 1, h - 1), outline=(120, 80, 45), width=40)
    save('bulletin', im)


def clock_face():
    s = 800
    im = Image.new('RGB', (s, s), (250, 250, 246))
    d = ImageDraw.Draw(im)
    c = s / 2
    d.ellipse((10, 10, s - 10, s - 10), outline=INK, width=30)
    for i in range(60):
        a = math.radians(i * 6)
        r0 = c - 50 if i % 5 else c - 80
        d.line((c + r0 * math.sin(a), c - r0 * math.cos(a), c + (c - 40) * math.sin(a), c - (c - 40) * math.cos(a)), fill=INK, width=10 if i % 5 == 0 else 4)
    for i in range(1, 13):
        a = math.radians(i * 30)
        d.text((c + (c - 140) * math.sin(a), c - (c - 140) * math.cos(a)), str(i), font=font(NUNITO, 70), fill=INK, anchor='mm')
    save('clock_face', im)


def court():
    """Basketball court lines for the gym floor (18 x 13 m gym; a school court of 15 x 9 m, its lines scaled from a
    full court), white with a red key and a zebra Z in the centre circle."""
    W, H = 3600, 2600     # 0.5 cm per pixel across the 18 x 13 m floor
    px = lambda x, y: (W / 2 + x * 200, H / 2 - y * 200)  # noqa: E731
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    wl = (250, 250, 248, 255)
    lw = 10
    sc = 15 / 28
    d.rectangle((*px(-7.5, 4.5), *px(7.5, -4.5)), outline=wl, width=lw)
    d.line((*px(0, 4.5), *px(0, -4.5)), fill=wl, width=lw)
    cx, cy = px(0, 0)
    r = 1.8 * sc * 200
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(200, 40, 40, 200), outline=wl, width=lw)
    d.text((cx, cy + 10), 'Z', font=font(ANTON, int(r * 1.3)), fill=(250, 250, 248, 255), anchor='mm', stroke_width=10, stroke_fill=(30, 30, 30, 255))
    kl, kw = 5.8 * sc, 4.9 * sc / 2
    for side in (-1, 1):
        x0 = 7.5 * side
        a, b = px(x0, kw), px(x0 - side * kl, -kw)
        d.rectangle((min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]), fill=(200, 40, 40, 170), outline=wl, width=lw)
        fx, fy = px(x0 - side * kl, 0)
        d.ellipse((fx - r, fy - r, fx + r, fy + r), outline=wl, width=lw)
        bx, by = px(x0 - side * 1.575 * sc, 0)
        r3 = 6.75 * sc * 200
        if side > 0:
            d.arc((bx - r3, by - r3, bx + r3, by + r3), 90 + 12, 270 - 12, fill=wl, width=lw)
        else:
            d.arc((bx - r3, by - r3, bx + r3, by + r3), -90 + 12, 90 - 12, fill=wl, width=lw)
    save('court', im)


def scoreboard():
    im = Image.new('RGB', (1400, 600), (20, 20, 24))
    d = ImageDraw.Draw(im)
    d.text((350, 90), 'HOME', font=font(ANTON, 90), fill=(250, 250, 250), anchor='mm')
    d.text((1050, 90), 'GUEST', font=font(ANTON, 90), fill=(250, 250, 250), anchor='mm')
    d.text((350, 330), '42', font=font(ANTON, 300), fill=(255, 70, 50), anchor='mm')
    d.text((1050, 330), '38', font=font(ANTON, 300), fill=(255, 70, 50), anchor='mm')
    d.text((700, 330), '4:12', font=font(ANTON, 130), fill=(255, 210, 60), anchor='mm')
    d.text((700, 520), 'ZAXSCHOOL ZEBRAS', font=font(NUNITO, 60), fill=(250, 250, 250), anchor='mm')
    save('scoreboard', im)


def certificate(name, title):
    im = Image.new('RGB', (1000, 760), (252, 248, 232))
    d = ImageDraw.Draw(im)
    d.rectangle((30, 30, 970, 730), outline=(170, 130, 50), width=14)
    d.text((500, 170), 'CERTIFICATE', font=font(ANTON, 110), fill=(120, 90, 30), anchor='mm')
    d.text((500, 330), title, font=font(HAND, 80), fill=INK, anchor='mm')
    d.line((260, 560, 740, 560), fill=INK, width=4)
    d.ellipse((440, 590, 560, 710), fill=(200, 60, 60))
    save(name, im)


def painting(name, seed):
    r = random.Random(seed)
    im = Image.new('RGB', (900, 700), tuple(r.randint(160, 250) for _ in range(3)))
    d = ImageDraw.Draw(im)
    for _ in range(14):
        c = tuple(r.randint(30, 250) for _ in range(3))
        x, y, s = r.uniform(0, 900), r.uniform(0, 700), r.uniform(60, 260)
        if r.random() < 0.5:
            d.ellipse((x - s, y - s, x + s, y + s), fill=c)
        else:
            d.rectangle((x - s, y - s / 2, x + s, y + s / 2), fill=c)
    save(name, im.filter(ImageFilter.GaussianBlur(2)))


def facade(name, kind='siding', curtain=(200, 80, 70)):
    """One 3 x 3 m bay of a house wall with a window, plus a mask of its glass (for windows that glow at night).
    Light neutral colours: the town's materials tint them per house."""
    S = 600   # px per 3 m
    im = Image.new('RGB', (S, S), (236, 234, 228))
    d = ImageDraw.Draw(im)
    if kind == 'siding':
        for y in range(0, S, 22):
            d.line((0, y, S, y), fill=(205, 203, 197), width=3)
            d.line((0, y + 3, S, y + 3), fill=(246, 245, 241), width=1)
    else:   # brick
        for row, y in enumerate(range(0, S, 26)):
            d.line((0, y, S, y), fill=(190, 186, 180), width=3)
            for x in range((row % 2) * 30, S, 60):
                d.line((x, y, x, y + 26), fill=(190, 186, 180), width=3)
    wx0, wx1, wy0, wy1 = int(S * 0.3), int(S * 0.7), int(S * 0.22), int(S * 0.67)
    mask = Image.new('L', (S, S), 0)
    md = ImageDraw.Draw(mask)
    d.rectangle((wx0 - 14, wy0 - 14, wx1 + 14, wy1 + 14), fill=(250, 250, 248))           # the frame
    for y in range(wy0, wy1):   # glass: sky reflected at the top, darker below
        t = (y - wy0) / (wy1 - wy0)
        d.line((wx0, y, wx1, y), fill=(int(120 + 60 * (1 - t)), int(150 + 55 * (1 - t)), int(175 + 50 * (1 - t))))
    md.rectangle((wx0, wy0, wx1, wy1), fill=255)
    cw = int((wx1 - wx0) * 0.22)   # curtains
    for x0, x1 in ((wx0, wx0 + cw), (wx1 - cw, wx1)):
        d.rectangle((x0, wy0, x1, wy1), fill=curtain)
        md.rectangle((x0, wy0, x1, wy1), fill=150)
    d.line(((wx0 + wx1) // 2, wy0, (wx0 + wx1) // 2, wy1), fill=(250, 250, 248), width=10)
    d.line((wx0, (wy0 + wy1) // 2, wx1, (wy0 + wy1) // 2), fill=(250, 250, 248), width=10)
    d.rectangle((wx0 - 24, wy1 + 14, wx1 + 24, wy1 + 34), fill=(225, 223, 218))           # the sill
    d.rectangle((wx0 - 14, wy0 - 14, wx1 + 14, wy1 + 14), outline=(60, 50, 45), width=4)
    # alpha marks the bare wall (each house paints it its own colour); the window, its frame and the sill keep theirs
    wall = Image.new('L', (S, S), 255)
    wd = ImageDraw.Draw(wall)
    wd.rectangle((wx0 - 16, wy0 - 16, wx1 + 16, wy1 + 16), fill=0)
    wd.rectangle((wx0 - 24, wy1 + 14, wx1 + 24, wy1 + 34), fill=0)
    im.putalpha(wall)
    save(name, im)
    mask.save(os.path.join(OUT, name + '_glow.png'))


def office_facade(name):
    """One 3.5 x 3.5 m bay of a downtown building: a concrete band and a wide window, plus its glow mask."""
    S = 700
    im = Image.new('RGB', (S, S), (214, 212, 206))
    d = ImageDraw.Draw(im)
    mask = Image.new('L', (S, S), 0)
    md = ImageDraw.Draw(mask)
    y0, y1 = int(S * 0.18), int(S * 0.78)
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0)
        d.line((30, y, S - 30, y), fill=(int(95 + 70 * (1 - t)), int(125 + 60 * (1 - t)), int(150 + 55 * (1 - t))))
    md.rectangle((30, y0, S - 30, y1), fill=255)
    for x in (S // 3, 2 * S // 3):
        d.line((x, y0, x, y1), fill=(70, 74, 80), width=10)
    d.rectangle((30, y0, S - 30, y1), outline=(60, 62, 66), width=8)
    wall = Image.new('L', (S, S), 255)   # alpha: the concrete bands take each building's colour
    ImageDraw.Draw(wall).rectangle((26, y0 - 4, S - 26, y1 + 4), fill=0)
    im.putalpha(wall)
    save(name, im)
    mask.save(os.path.join(OUT, name + '_glow.png'))


def main():
    os.makedirs(OUT, exist_ok=True)
    facade('facade_siding', 'siding', (200, 80, 70))
    facade('facade_siding2', 'siding', (90, 120, 180))
    facade('facade_brick', 'brick', (230, 200, 120))
    office_facade('facade_office')
    whiteboard_math()
    whiteboard_science()
    poster('poster_read', (60, 120, 200), 'READ!', 'Books take you anywhere', art_books)
    poster('poster_kind', (250, 190, 70), 'BE KIND', 'It costs nothing', art_heart, fg=(255, 255, 255))
    poster('poster_science', (40, 40, 90), 'SCIENCE', 'Ask why. Then find out.', art_atom)
    poster('poster_pi', (40, 130, 110), 'MATH', 'Keep calm and do math', art_pi)
    periodic_table()
    menu_board()
    banner('banner_welcome', 'WELCOME TO ZAXSCHOOL', (30, 70, 150), (255, 255, 255))
    banner('banner_zebras', 'GO ZEBRAS!', (200, 40, 40), (255, 255, 255))
    banner('banner_champs', 'CHAMPIONS', (30, 70, 150), (255, 220, 80), w=2400, h=700, sub='2024  •  2025  •  2026')
    for n, t in (('sign_library', 'LIBRARY'), ('sign_cafeteria', 'CAFETERIA'), ('sign_gym', 'GYMNASIUM'), ('sign_office', 'MAIN OFFICE'),
                 ('sign_lab', 'SCIENCE LAB'), ('sign_restroom_g', 'GIRLS'), ('sign_restroom_b', 'BOYS'), ('sign_principal', 'PRINCIPAL'),
                 ('sign_stairs', 'STAIRS')):
        sign(n, t)
    sign('sign_norun', 'NO RUNNING IN THE HALLS', bg=(250, 250, 245), fg=(190, 30, 30), w=1600, h=300)
    sign('sign_wetfloor', 'CAUTION  WET FLOOR', bg=(250, 210, 40), fg=(20, 20, 20), w=900, h=300, size=90)
    exit_sign()
    bulletin()
    clock_face()
    court()
    scoreboard()
    certificate('cert1', 'Principal of the Year')
    certificate('cert2', 'Best School Spirit')
    for i in range(4):
        painting(f'painting{i}', 11 + i)
    print('painted', len(os.listdir(OUT)), 'pictures into', OUT)


if __name__ == '__main__':
    main()
