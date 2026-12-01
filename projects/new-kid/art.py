"""The cards laid over the shots (RGBA PNGs in art/): the "16" he claimed, the red stamp of his real age, the record
of the real Jay Huntsman's death, the acceptance letter, his alias's name tag, the letter asking to start a year
late, the flash of Palo Alto High, "31", the stolen gems' value and his real name. Serious, plain and readable.
Usage: python art.py [bg_dir]   (bg_dir: where bg.py rendered hall_newkid.png, for the flashback photo)"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'art')
FONTS = os.path.join(HERE, '..', '..', 'assets', 'fonts')
os.makedirs(OUT, exist_ok=True)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def shadowed(im, r=14, alpha=150):
    """The card with a soft drop shadow under it."""
    pad = r * 3
    out = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', out.size, (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: v * alpha // 255)
    sh.paste((0, 0, 0, 255), (pad + 6, pad + 10), a)
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(r)))
    out.alpha_composite(im, (pad, pad))
    return out


def save(im, name):
    im.save(os.path.join(OUT, name))
    print('art', name, im.size)


def big_number(text, sub, col=(255, 255, 255), subcol=(255, 236, 160)):
    im = Image.new('RGBA', (760, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font('Anton-Regular.ttf', 380)
    tw = d.textlength(text, font=f)
    d.text(((760 - tw) / 2, 40), text, font=f, fill=(*col, 255), stroke_width=12, stroke_fill=(20, 16, 18, 255))
    fs = font('Nunito-Black.ttf', 54)
    sw = d.textlength(sub, font=fs)
    d.rounded_rectangle(((760 - sw) / 2 - 28, 470, (760 + sw) / 2 + 28, 548), 22, fill=(20, 18, 24, 230))
    d.text(((760 - sw) / 2, 476), sub, font=fs, fill=(*subcol, 255))
    return shadowed(im)


def stamp(text, sub):
    """A red rubber stamp, a little crooked and worn."""
    w, h = 820, 460
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    red = (196, 32, 36, 255)
    d.rounded_rectangle((20, 20, w - 20, h - 20), 26, outline=red, width=18)
    size = 250
    f = font('Anton-Regular.ttf', size)
    while d.textlength(text, font=f) > w - 110:   # a long word ("ACCEPTED") gets smaller type
        size -= 10
        f = font('Anton-Regular.ttf', size)
    tw = d.textlength(text, font=f)
    d.text(((w - tw) / 2, 40 + (250 - size) * 0.45), text, font=f, fill=red)
    fs = font('Oswald-Bold.ttf', 60)
    sw = d.textlength(sub, font=fs)
    d.text(((w - sw) / 2, h - 118), sub, font=fs, fill=red)
    a = np.asarray(im).copy()
    rng = np.random.default_rng(4)
    worn = rng.random(a.shape[:2]) < 0.18
    a[..., 3] = np.where(worn, (a[..., 3] * 0.35).astype(np.uint8), a[..., 3])
    return Image.fromarray(a).rotate(-8, resample=Image.BICUBIC, expand=True)


def paper(w, h, col=(246, 240, 226)):
    im = Image.new('RGBA', (w, h), (*col, 255))
    a = np.asarray(im).astype(np.float32)
    rng = np.random.default_rng(7)
    a[..., :3] *= (1 - 0.035 * rng.random((h, w, 1)))
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def record():
    im = paper(900, 560)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 899, 559), outline=(120, 100, 80, 255), width=4)
    ft, fb, fv = font('Oswald-Bold.ttf', 44), font('Oswald-Medium.ttf', 34), font('Oswald-Bold.ttf', 56)
    d.text((40, 28), 'RECORD OF DEATH', font=ft, fill=(60, 44, 34, 255))
    d.line((40, 90, 860, 90), fill=(120, 100, 80, 255), width=3)
    rows = [('NAME', 'JAY MITCHELL HUNTSMAN'), ('DIED', '1969'), ('AGE', 'INFANT')]
    for i, (k, v) in enumerate(rows):
        y = 125 + i * 130
        d.text((40, y + 14), k, font=fb, fill=(110, 92, 76, 255))
        d.text((210, y), v, font=fv, fill=(30, 24, 22, 255))
        d.line((210, y + 82, 860, y + 82), fill=(190, 176, 156, 255), width=2)
    return shadowed(im.rotate(2.5, resample=Image.BICUBIC, expand=True))


def accepted():
    im = paper(880, 620, (250, 248, 242))
    d = ImageDraw.Draw(im)
    d.text((48, 40), 'OFFICE OF ADMISSION', font=font('Oswald-Medium.ttf', 34), fill=(90, 80, 70, 255))
    d.line((48, 92, 832, 92), fill=(200, 120, 40, 255), width=4)
    d.text((48, 130), 'Dear Alexi,', font=font('Oswald-Medium.ttf', 42), fill=(40, 34, 30, 255))
    body = ['We are pleased to offer you', 'admission to Princeton.']
    for i, line in enumerate(body):
        d.text((48, 205 + i * 60), line, font=font('Oswald-Medium.ttf', 40), fill=(60, 52, 46, 255))
    s = stamp('ACCEPTED', '').resize((470, 252))
    im.alpha_composite(s.rotate(6, expand=True), (190, 320))
    return shadowed(im.rotate(-2, resample=Image.BICUBIC, expand=True))


def name_tag(name, sub):
    im = Image.new('RGBA', (900, 250), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 899, 249), 30, fill=(20, 18, 24, 235))
    f = font('Nunito-Black.ttf', 76)
    tw = d.textlength(name, font=f)
    d.text(((900 - tw) / 2, 26), name, font=f, fill=(255, 236, 160, 255))
    fs = font('Nunito-Black.ttf', 40)
    sw = d.textlength(sub, font=fs)
    d.text(((900 - sw) / 2, 150), sub, font=fs, fill=(220, 220, 226, 255))
    return shadowed(im)


def letter():
    im = paper(820, 660, (247, 244, 232))
    d = ImageDraw.Draw(im)
    for y in range(110, 640, 64):   # ruled lines
        d.line((30, y, 790, y), fill=(170, 196, 220, 255), width=2)
    hand = font('PatrickHand.ttf', 56)
    lines = ['Dear Princeton,', 'My mother is dying.', 'May I start a year late', 'to care for her?', '        - Alexi']
    for i, line in enumerate(lines):
        d.text((50, 60 + i * 64 + (0 if i else 0)), line, font=hand, fill=(30, 40, 90, 255))
    return shadowed(im.rotate(3, resample=Image.BICUBIC, expand=True))


def flash(bg_dir):
    path = os.path.join(bg_dir, 'hall_newkid.png') if bg_dir else None
    if not path or not os.path.exists(path):
        pic = Image.new('RGB', (600, 600), (120, 120, 120))
    else:
        pic = Image.open(path).convert('RGB')
        w, h = pic.size
        s = min(w, h)
        pic = pic.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2)).resize((600, 600), Image.LANCZOS)
        g = np.asarray(pic).astype(np.float32).mean(axis=2, keepdims=True)
        sep = np.concatenate([g * 1.05, g * 0.95, g * 0.8], axis=2)
        pic = Image.fromarray(sep.clip(0, 255).astype(np.uint8))
    im = Image.new('RGBA', (680, 800), (248, 246, 240, 255))
    im.paste(pic, (40, 40))
    d = ImageDraw.Draw(im)
    f = font('PatrickHand.ttf', 58)
    t = 'Palo Alto High, 1985'
    d.text(((680 - d.textlength(t, font=f)) / 2, 670), t, font=f, fill=(40, 40, 60, 255))
    return shadowed(im.rotate(-4, resample=Image.BICUBIC, expand=True))


def money():
    im = Image.new('RGBA', (900, 440), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font('Anton-Regular.ttf', 240)
    t = '$50,000'
    tw = d.textlength(t, font=f)
    d.text(((900 - tw) / 2, 10), t, font=f, fill=(255, 214, 90, 255), stroke_width=12, stroke_fill=(20, 16, 18, 255))
    fs = font('Nunito-Black.ttf', 52)
    s = 'WENT MISSING'
    sw = d.textlength(s, font=fs)
    d.rounded_rectangle(((900 - sw) / 2 - 26, 340, (900 + sw) / 2 + 26, 420), 22, fill=(20, 18, 24, 230))
    d.text(((900 - sw) / 2, 346), s, font=fs, fill=(255, 255, 255, 255))
    return shadowed(im)


def title(name):
    im = Image.new('RGBA', (1300, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font('Oswald-Bold.ttf', 112)
    tw = d.textlength(name, font=f)
    d.text(((1300 - tw) / 2, 40), name, font=f, fill=(245, 242, 236, 255))
    d.line(((1300 - tw) / 2, 210, (1300 + tw) / 2, 210), fill=(196, 32, 36, 255), width=8)
    return shadowed(im, r=18, alpha=200)


save(big_number('16', 'HE SAID'), '16.png')
save(stamp('AGE 25', 'HIS REAL AGE'), 'stamp25.png')
save(record(), 'record.png')
save(accepted(), 'accepted.png')
save(name_tag('ALEXI SANTANA', 'a self-taught ranch hand from Utah'), 'alexi.png')
save(letter(), 'letter.png')
save(flash(sys.argv[1] if len(sys.argv) > 1 else None), 'flash_palo.png')
save(stamp('31', 'YEARS OLD'), 'n31.png')
save(money(), '50k.png')
save(title('JAMES ARTHUR HOGUE'), 'name.png')
