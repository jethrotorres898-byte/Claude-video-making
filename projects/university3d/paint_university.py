"""Paints the university's printed things into art/ for build_university.py: the lecture slide on the big screen, the
chalkboard, Zaxford's crest, the banners on the quad, the entrance sign, the notice board, and the dorm room's posters
and pennant. (The clock face and the library's paintings come from projects/school3d/art.)
Usage: python paint_university.py"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'art')
F = os.path.join(ROOT, 'assets', 'fonts')
NUNITO, ANTON, HAND, MARKER, OSWALD = (os.path.join(F, n) for n in ('Nunito-Black.ttf', 'Anton-Regular.ttf', 'PatrickHand.ttf',
                                                                    'PermanentMarker.ttf', 'Oswald-Bold.ttf'))
INK = (34, 30, 30)
NAVY, GOLD, CREAM = (24, 38, 82), (222, 176, 64), (244, 236, 214)
R = random.Random(11)


def font(path, size):
    return ImageFont.truetype(path, size)


def save(name, im):
    os.makedirs(OUT, exist_ok=True)
    im.save(os.path.join(OUT, name + '.png'))


def grain(im, k=6):
    """Faint print grain so flat colours don't look digital."""
    w, h = im.size
    n = Image.effect_noise((w // 2, h // 2), 18).resize((w, h)).convert('L')
    g = Image.merge('RGB', (n, n, n))
    return Image.composite(im.convert('RGB'), g, Image.new('L', (w, h), 255 - k))


def crest(size=900):
    """Zaxford's crest: a navy shield with a gold border, an open book and a star, on transparent."""
    s = size
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(s * 0.14, s * 0.1), (s * 0.86, s * 0.1), (s * 0.86, s * 0.5)]
    pts += [(s * 0.5 + s * 0.36 * math.cos(a), s * 0.5 + s * 0.42 * math.sin(a)) for a in [i * math.pi / 20 for i in range(1, 20)]]
    pts += [(s * 0.14, s * 0.5)]
    d.polygon(pts, fill=GOLD)
    inner = [(s * 0.5 + (x - s * 0.5) * 0.86, s * 0.47 + (y - s * 0.47) * 0.86) for (x, y) in pts]
    d.polygon(inner, fill=NAVY)
    # the open book
    bx, by, bw, bh = s * 0.5, s * 0.52, s * 0.44, s * 0.2
    for side in (-1, 1):
        page = [(bx, by - bh * 0.3), (bx + side * bw / 2, by - bh * 0.5), (bx + side * bw / 2, by + bh * 0.5), (bx, by + bh * 0.62)]
        d.polygon(page, fill=CREAM, outline=INK)
        for k in range(1, 4):
            yy = by - bh * 0.32 + k * bh * 0.22
            d.line([(bx + side * bw * 0.08, yy), (bx + side * bw * 0.42, yy - bh * 0.08)], fill=(150, 140, 120), width=max(2, s // 220))
    d.line([(bx, by - bh * 0.3), (bx, by + bh * 0.62)], fill=INK, width=max(3, s // 150))
    # the star above it
    cx, cy, r0, r1 = s * 0.5, s * 0.27, s * 0.1, s * 0.04
    star = [(cx + (r0 if i % 2 == 0 else r1) * math.sin(i * math.pi / 5), cy - (r0 if i % 2 == 0 else r1) * math.cos(i * math.pi / 5)) for i in range(10)]
    d.polygon(star, fill=GOLD, outline=INK)
    return im


def lecture_slide():
    w, h = 1920, 1080
    im = Image.new('RGB', (w, h), (250, 250, 247))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 150), fill=NAVY)
    d.text((70, 75), 'PSY 101  |  Lecture 3: How Memory Works', font=font(OSWALD, 76), fill=(255, 255, 255), anchor='lm')
    c = crest(120)
    im.paste(c, (w - 160, 15), c)
    bullets = ['We forget most new facts within days', 'Sleep locks memories in', 'Testing yourself beats re-reading', 'Spaced review > cramming']
    for i, b in enumerate(bullets):
        y = 250 + i * 120
        d.ellipse((80, y - 14, 108, y + 14), fill=GOLD)
        d.text((140, y), b, font=font(NUNITO, 54), fill=INK, anchor='lm')
    # a forgetting curve
    ox, oy, gw, gh = 1180, 820, 640, 520
    d.line([(ox, oy - gh), (ox, oy), (ox + gw, oy)], fill=INK, width=8)
    pts = [(ox + gw * t, oy - gh * (0.08 + 0.9 * math.exp(-4.2 * t))) for t in [i / 60 for i in range(61)]]
    d.line(pts, fill=(200, 60, 50), width=12, joint='curve')
    d.text((ox + gw / 2, oy + 60), 'days', font=font(NUNITO, 44), fill=INK, anchor='mm')
    d.text((ox - 30, oy - gh / 2), 'memory', font=font(NUNITO, 44), fill=INK, anchor='rm')
    d.text((70, h - 60), 'Prof. Hart', font=font(NUNITO, 40), fill=(120, 120, 130), anchor='lm')
    d.text((w - 70, h - 60), '3 / 24', font=font(NUNITO, 40), fill=(120, 120, 130), anchor='rm')
    save('slide_psych', im)


def chalkboard():
    w, h = 2400, 1100
    im = Image.new('RGB', (w, h), (36, 64, 52))
    d = ImageDraw.Draw(im)
    for _ in range(9000):   # chalk dust and smudges
        x, y = R.uniform(0, w), R.uniform(0, h)
        g = R.randint(45, 70)
        d.point((x, y), fill=(g, g + 26, g + 14))
    smear = Image.new('L', (w, h), 0)
    sd = ImageDraw.Draw(smear)
    for _ in range(14):
        x, y = R.uniform(0, w), R.uniform(0, h)
        sd.ellipse((x, y, x + R.uniform(200, 600), y + R.uniform(60, 160)), fill=R.randint(18, 40))
    im = Image.composite(Image.new('RGB', (w, h), (120, 150, 135)), im, smear.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(im)
    chalk, yellow = (236, 238, 230), (246, 226, 140)
    d.text((90, 60), 'Calculus I: integrals', font=font(HAND, 120), fill=yellow)
    # the integral sign, drawn (the chalk font has none): a tall stretched S
    sx, sy = 150, 250
    sign = [(sx + 38 + 22 * math.cos(a), sy + 22 - 22 * math.sin(a)) for a in [i * math.pi / 8 for i in range(0, 9)]]
    sign = list(reversed(sign)) + [(sx + 16 + 6 * t, sy + 22 + 150 * t) for t in [i / 10 for i in range(11)]]
    sign += [(sx - 6 + 22 * math.cos(a), sy + 172 + 22 * math.sin(a)) for a in [i * math.pi / 8 for i in range(0, 9)]]
    d.line(sign, fill=chalk, width=11, joint='curve')
    d.text((215, 260), 'x² dx  =  x³/3  +  C', font=font(HAND, 150), fill=chalk)
    d.text((110, 480), 'd/dx (x³/3) = x²', font=font(HAND, 120), fill=chalk)
    d.line([(1010, 560), (1050, 610), (1130, 500)], fill=(170, 235, 170), width=12, joint='curve')   # a tick
    ox, oy = 1500, 900   # a parabola with its area shaded
    d.line([(ox, oy), (ox + 760, oy)], fill=chalk, width=8)
    d.line([(ox, oy), (ox, oy - 700)], fill=chalk, width=8)
    pts = [(ox + t * 700, oy - 640 * t * t) for t in [i / 40 for i in range(41)]]
    for i in range(0, 41, 3):
        d.line([(pts[i][0], oy), pts[i]], fill=(150, 175, 160), width=5)
    d.line(pts, fill=chalk, width=10, joint='curve')
    d.text((110, 720), 'Quiz Friday!', font=font(HAND, 130), fill=(240, 170, 170))
    save('chalkboard_calc', grain(im, 5))


def banner():
    w, h = 700, 1700
    im = Image.new('RGB', (w, h), NAVY)
    d = ImageDraw.Draw(im)
    d.rectangle((24, 24, w - 24, h - 24), outline=GOLD, width=14)
    c = crest(520)
    im.paste(c, ((w - 520) // 2, 140), c)
    d.text((w / 2, 900), 'ZAXFORD', font=font(ANTON, 150), fill=GOLD, anchor='mm')
    d.text((w / 2, 1060), 'UNIVERSITY', font=font(OSWALD, 82), fill=CREAM, anchor='mm')
    d.text((w / 2, 1240), 'EST. 1891', font=font(OSWALD, 64), fill=CREAM, anchor='mm')
    a = Image.new('L', (w, h), 255)   # the swallowtail: a notch cut out of the bottom
    ImageDraw.Draw(a).polygon([(0, h), (w / 2, h - 140), (w, h)], fill=0)
    out = grain(im, 5).convert('RGBA')
    out.putalpha(a)
    save('banner_zaxford', out)


def entrance_sign():
    w, h = 2600, 640
    im = Image.new('RGB', (w, h), NAVY)
    d = ImageDraw.Draw(im)
    d.rectangle((18, 18, w - 18, h - 18), outline=GOLD, width=12)
    c = crest(500)
    im.paste(c, (60, 70), c)
    d.text((w / 2 + 230, 270), 'ZAXFORD UNIVERSITY', font=font(OSWALD, 210), fill=GOLD, anchor='mm')
    d.text((w / 2 + 230, 500), 'FOUNDED 1891  ·  KNOWLEDGE  ·  COURAGE', font=font(OSWALD, 74), fill=CREAM, anchor='mm')
    save('sign_zaxford', grain(im, 4))


def notice_board():
    w, h = 2000, 1100
    im = Image.new('RGB', (w, h), (176, 126, 78))
    d = ImageDraw.Draw(im)
    for _ in range(5000):   # cork
        x, y = R.uniform(0, w), R.uniform(0, h)
        c = R.choice([(150, 104, 62), (196, 146, 96), (160, 112, 70)])
        d.ellipse((x, y, x + R.uniform(2, 6), y + R.uniform(2, 6)), fill=c)
    notes = [('STUDY GROUP\nLibrary, 7 pm', (255, 245, 150)), ('ROWING CLUB\nwants YOU', (180, 230, 255)), ('FREE PIZZA\nStudent Union\nFriday', (255, 200, 210)),
             ('LOST:\nstudent ID card', (255, 255, 255)), ('EXAMS START\nMONDAY', (255, 210, 170)), ('ROOM FOR RENT\n$400 / month', (200, 255, 190))]
    for i, (t, c) in enumerate(notes):
        x, y = 70 + (i % 3) * 640 + R.uniform(-20, 20), 60 + (i // 3) * 520 + R.uniform(-10, 30)
        pw, ph = 520, 420
        note = Image.new('RGBA', (pw, ph), c + (255,))
        nd = ImageDraw.Draw(note)
        nd.multiline_text((pw / 2, ph / 2), t, font=font(MARKER if i % 2 else HAND, 62 if i % 2 else 74), fill=INK, anchor='mm', align='center', spacing=10)
        note = note.rotate(R.uniform(-6, 6), expand=True, resample=Image.BICUBIC)
        sh = Image.new('RGBA', note.size, (0, 0, 0, 0))
        sh.putalpha(note.split()[3].point(lambda a: a * 0.35))
        im.paste((60, 40, 20), (int(x) + 12, int(y) + 14), sh.split()[3])
        im.paste(note, (int(x), int(y)), note)
        d.ellipse((x + pw / 2 - 18, y + 10, x + pw / 2 + 18, y + 46), fill=R.choice([(220, 40, 40), (40, 90, 220), (40, 160, 60)]), outline=INK, width=3)
    d.rectangle((0, 0, w - 1, h - 1), outline=(120, 80, 45), width=40)
    save('notice_uni', im)


def poster_band():
    w, h = 900, 1200
    im = Image.new('RGB', (w, h), (28, 22, 48))
    d = ImageDraw.Draw(im)
    d.ellipse((w / 2 - 300, 300, w / 2 + 300, 900), fill=(250, 196, 70))   # a big moon, two owls on it
    for ox in (-110, 110):
        cx, cy = w / 2 + ox, 700
        d.ellipse((cx - 90, cy - 120, cx + 90, cy + 120), fill=(60, 44, 40))
        for ex in (-38, 38):
            d.ellipse((cx + ex - 30, cy - 70, cx + ex + 30, cy - 10), fill=(255, 255, 255))
            d.ellipse((cx + ex - 12, cy - 52, cx + ex + 12, cy - 28), fill=INK)
        d.polygon([(cx - 12, cy - 4), (cx + 12, cy - 4), (cx, cy + 22)], fill=(240, 150, 40))
    d.text((w / 2, 150), 'THE NIGHT OWLS', font=font(ANTON, 120), fill=(255, 240, 220), anchor='mm', stroke_width=6, stroke_fill=INK)
    d.text((w / 2, 1040), 'LIVE  ·  SAT 9PM  ·  STUDENT UNION', font=font(OSWALD, 52), fill=(250, 196, 70), anchor='mm')
    save('poster_band', grain(im))


def poster_space():
    w, h = 900, 1200
    im = Image.new('RGB', (w, h), (12, 14, 40))
    d = ImageDraw.Draw(im)
    for _ in range(500):
        x, y, r = R.uniform(0, w), R.uniform(0, h), R.choice([1, 1, 2, 3])
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, R.randint(200, 255)))
    glow = Image.new('L', (w, h), 0)
    ImageDraw.Draw(glow).ellipse((150, 350, 750, 750), fill=150)
    im = Image.composite(Image.new('RGB', (w, h), (130, 80, 200)), im, glow.filter(ImageFilter.GaussianBlur(90)))
    d = ImageDraw.Draw(im)
    d.ellipse((330, 470, 570, 630), outline=(255, 200, 120), width=10)
    d.ellipse((390, 500, 510, 600), fill=(255, 220, 160))
    d.text((w / 2, 1000), 'STAY CURIOUS', font=font(ANTON, 130), fill=(255, 255, 255), anchor='mm')
    save('poster_space', grain(im))


def poster_map():
    w, h = 1400, 900
    im = Image.new('RGB', (w, h), (214, 232, 240))
    d = ImageDraw.Draw(im)
    blobs = [(260, 280, 230, 170), (330, 560, 120, 190), (700, 260, 130, 110), (760, 520, 150, 200), (1060, 300, 260, 170), (1180, 640, 120, 80)]
    for (x, y, rx, ry) in blobs:   # made-up continents
        pts = []
        for i in range(24):
            a = i * math.pi / 12
            k = 1 + 0.18 * math.sin(3 * a + x) + 0.1 * math.cos(5 * a + y)
            pts.append((x + rx * k * math.cos(a), y + ry * k * math.sin(a)))
        d.polygon(pts, fill=(160, 200, 130), outline=(90, 120, 80))
    for x in range(0, w, 100):
        d.line([(x, 0), (x, h)], fill=(190, 212, 222), width=2)
    for y in range(0, h, 100):
        d.line([(0, y), (w, y)], fill=(190, 212, 222), width=2)
    for (x, y) in ((300, 300), (760, 500), (1100, 320)):   # pins
        d.ellipse((x - 16, y - 16, x + 16, y + 16), fill=(220, 50, 50), outline=INK, width=3)
    d.rectangle((0, 0, w - 1, h - 1), outline=(250, 250, 245), width=24)
    save('poster_map', grain(im))


def pennant():
    w, h = 1600, 560
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 0), (w, h / 2), (0, h)], fill=NAVY + (255,))
    d.rectangle((0, 0, 70, h), fill=GOLD + (255,))
    d.text((560, h / 2), 'ZAXFORD', font=font(ANTON, 190), fill=GOLD + (255,), anchor='mm')
    save('pennant_zaxford', im)


def spines(i):
    """A shelf's worth of book spines (1 m x 0.36 m of shelf): varied widths, heights and colours, cloth bands and
    gold title lines, a few leaning or lying flat, the dark shelf back above the shorter ones."""
    w, h = 1500, 540
    r = random.Random(100 + i)
    im = Image.new('RGB', (w, h), (58, 38, 26))
    d = ImageDraw.Draw(im)
    pal = [(150, 34, 30), (32, 62, 120), (34, 100, 58), (196, 150, 52), (110, 44, 100), (226, 218, 196), (40, 40, 46), (190, 90, 32),
           (70, 120, 160), (120, 70, 40), (160, 160, 150)]
    x = 6
    while x < w - 40:
        bw = r.randint(28, 78)
        if r.random() < 0.05:   # a short stack lying flat
            sh = r.randint(3, 5)
            for k in range(sh):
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
        for yy in (h - bh + 24, h - 36):   # cloth bands
            d.rectangle((x + 3, yy, x + bw - 3, yy + 10), fill=dark)
        if bw > 40 and r.random() < 0.7:   # a gold title
            for k in range(r.randint(1, 3)):
                ty = h - bh + 60 + k * 26
                d.line([(x + 10, ty), (x + bw - 10, ty)], fill=(220, 180, 80), width=6)
        x += bw + r.choice([0, 0, 0, 2])
    save(f'spines{i}', grain(im, 5))


def main():
    crest_im = crest(900)
    save('crest', crest_im)
    for i in range(4):
        spines(i)
    lecture_slide()
    chalkboard()
    banner()
    entrance_sign()
    notice_board()
    poster_band()
    poster_space()
    poster_map()
    pennant()
    print('painted into', OUT)


if __name__ == '__main__':
    main()
