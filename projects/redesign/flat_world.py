"""Stands each of the ten flat 2D designs (lib/flat2d.py) in the 3D school's sunset shots rendered by bg2d.py, and
lays them out on one sheet: each design full length over a close-up, plus the drawing itself on its own.

Usage: python projects/redesign/flat_world.py <bg_dir> <out_dir> <sheet.jpg>
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import flat2d  # noqa: E402

FONT = os.path.join(HERE, '..', '..', 'assets', 'fonts', 'Nunito-Black.ttf')


def load(path):
    return cv2.imread(path, cv2.IMREAD_COLOR)[..., ::-1].astype(np.float32) / 255


def save(img, path):
    cv2.imwrite(path, (np.clip(img[..., ::-1], 0, 1) * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])


def main(bgd, out, sheet):
    os.makedirs(out, exist_ok=True)
    info = json.load(open(os.path.join(bgd, 'bg2d.json')))
    bgs = {k: load(os.path.join(bgd, f'bg_{k}.png')) for k in ('full', 'close')}
    results = []
    for st in flat2d.ORDER:
        S = flat2d.STYLES[st]
        card, foot, top = flat2d.draw(st, D=260, ss=2)
        cv2.imwrite(os.path.join(out, f'{st}_card.png'), card[..., [2, 1, 0, 3]])
        shots = {}
        for k in ('full', 'close'):
            spot = dict(info[k], sun_color=info['sun_color'])
            img = flat2d.place(bgs[k], card, foot, top, spot, S['height_m'])
            save(img, os.path.join(out, f'{st}_{k}.jpg'))
            shots[k] = img
        results.append((st, S, card, shots))
        print('placed', st, flush=True)
    # the sheet: two rows of five; each column is the full shot over the close-up
    col_w, gap, pad, title_h, label_h = 400, 16, 34, 100, 74
    full_h = round(col_w * 1920 / 1080)
    row_h = label_h + full_h + gap + col_w + gap * 2
    W = pad * 2 + col_w * 5 + gap * 4
    H = title_h + row_h * 2 + pad
    img = np.zeros((H, W, 3), np.float32)
    img[:] = (0.075, 0.08, 0.095)
    for i, (st, S, card, shots) in enumerate(results):
        x = pad + (i % 5) * (col_w + gap)
        y0 = title_h + (i // 5) * row_h + label_h
        f = cv2.resize(shots['full'], (col_w, full_h), interpolation=cv2.INTER_AREA)
        img[y0:y0 + full_h, x:x + col_w] = f
        y1 = y0 + full_h + gap
        c = cv2.resize(shots['close'], (col_w, col_w), interpolation=cv2.INTER_AREA)
        img[y1:y1 + col_w, x:x + col_w] = c
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(pil)
    ft, fl, fn = ImageFont.truetype(FONT, 50), ImageFont.truetype(FONT, 31), ImageFont.truetype(FONT, 21)
    dr.text((pad, 24), 'JAX: 10 FLAT 2D DESIGNS IN THE 3D WORLD', font=ft, fill=(250, 248, 240))
    for i, (st, S, card, shots) in enumerate(results):
        x = pad + (i % 5) * (col_w + gap)
        y = title_h + (i // 5) * row_h
        dr.text((x, y + 2), f'{i + 21}  {S["name"]}', font=fl, fill=(250, 248, 240))
        dr.text((x + 2, y + 42), S['note'], font=fn, fill=(170, 176, 190))
    pil.convert('RGB').save(sheet, quality=90)
    print('sheet', sheet, pil.size)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
