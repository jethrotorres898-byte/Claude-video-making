"""The finishing pass for the 3D style test, after Ricks Clips' look: near-black ink lines on the 3D world's edges
(found in the depth and normal passes; the characters keep their own outlines), a little haze with distance, depth of
field around the shot's focus, a saturated grade with warm lights and cool shadows, then Zaxfacts' old-film tone and a
caption as in the videos.

Usage: python post.py <shot_dir> <out.png> [caption] [--hot] [--no-film]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

shot = Path(sys.argv[1])
out_path = sys.argv[2]
caption = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else ''
FONT = str(Path(__file__).resolve().parents[2] / 'assets' / 'fonts' / 'Nunito-Black.ttf')
INK = np.array([0.07, 0.055, 0.05], np.float32)
FAR = 400.0


def load(name):
    img = cv2.imread(str(shot / name), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    if img.shape[2] == 3:
        img = np.dstack((img, np.ones(img.shape[:2], np.float32)))
    return img[..., [2, 1, 0, 3]]


def blur(img, s):
    return cv2.GaussianBlur(img, (0, 0), s)


def linear(img):
    """The data passes come out of Blender sRGB-encoded: undo it (alpha stays as is)."""
    c = img[..., :3]
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    return np.dstack((c, img[..., 3:]))


beauty, normal, data = load('beauty.png'), linear(load('normal.png')), linear(load('data.png'))
meta = json.load(open(shot / 'shot.json'))
H, W = beauty.shape[:2]
col = beauty[..., :3]
geo = data[..., 3]
depth = np.where(geo > 0.5, data[..., 0] / np.maximum(geo, 1e-3) * FAR, FAR).astype(np.float32)
char = np.clip(data[..., 1] / np.maximum(geo, 1e-3), 0, 1) * geo
ink_w = np.clip(data[..., 2] / np.maximum(geo, 1e-3), 0, 1) * geo
nrm = normal[..., :3]

# Ink: where depth jumps (silhouettes) or the surface turns (creases), weighted per object; never on the characters
ld = np.log(depth + 1)
sob = lambda a, dx, dy: cv2.Sobel(a, cv2.CV_32F, dx, dy, ksize=3) / 8  # noqa: E731
depth_e = np.hypot(sob(ld, 1, 0), sob(ld, 0, 1))
normal_e = np.sqrt(sum(sob(nrm[..., c], 1, 0) ** 2 + sob(nrm[..., c], 0, 1) ** 2 for c in range(3)))
# A silhouette line belongs to the nearer object: use the ink weight of the nearest pixel around each pixel
best_d, near_w = depth.copy(), ink_w.copy()
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        dd = np.roll(np.roll(depth, dy, 0), dx, 1)
        ww = np.roll(np.roll(ink_w, dy, 0), dx, 1)
        closer = dd < best_d
        best_d = np.where(closer, dd, best_d)
        near_w = np.where(closer, ww, near_w)
edge = np.clip((depth_e - 0.01) / 0.025, 0, 1) * near_w
edge = np.maximum(edge, np.clip((normal_e - 0.12) / 0.2, 0, 1) * ink_w)
edge *= 1 - cv2.dilate(char, np.ones((3, 3), np.uint8))
# About 3 px close up, thinning to about 1.5 px far away
near = np.clip(1 - np.log1p(depth) / np.log1p(60), 0, 1)
mid = cv2.dilate(edge, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
thick = cv2.dilate(edge, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
ink = np.clip(blur(mid * (1 - near) + thick * near, 0.7) * 1.6, 0, 1) * np.clip(1.1 - np.log1p(depth) / np.log1p(FAR) * 0.55, 0.5, 1)
img = col * (1 - ink[..., None]) + INK * ink[..., None]

# Haze: far things fade toward the sky's horizon colour
haze_col = np.array([0.8, 0.86, 0.9], np.float32)
haze = np.clip((depth - 40) / 320, 0, 0.26)[..., None] * (geo[..., None] > 0.5)
img = img * (1 - haze) + haze_col * haze

# Depth of field around the focus (more blur behind than in front)
focus = meta['focus']
coc = np.where(depth > focus, np.clip((depth - focus) / (focus * 2.6), 0, 1), np.clip((focus - depth) / (focus * 1.8), 0, 1))
coc = blur(coc.astype(np.float32), 2)[..., None]
b1, b2 = blur(img, 2.4), blur(img, 6.0)
img = img * (1 - np.clip(coc * 2, 0, 1)) + b1 * np.clip(coc * 2, 0, 1)
img = img * (1 - np.clip(coc * 2 - 1, 0, 1)) + b2 * np.clip(coc * 2 - 1, 0, 1)

# Grade: saturated, warm in the light, cool in the shade, no pure black
lum = (img * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
img = lum + (img - lum) * 1.18
img = img * (np.array([1.04, 1.0, 0.93], np.float32) * lum + np.array([0.9, 0.96, 1.1], np.float32) * (1 - lum))
img = np.clip((img - 0.5) * 1.06 + 0.5, 0, 1)
img = np.clip(img + 0.35 * (img - blur(img, 1.2)), 0, 1)   # a touch crisper
img = 0.03 + img * 0.97

if '--no-film' not in sys.argv:   # Zaxfacts' warm old-film tone (as in the videos' edit.py)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r2 = ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2
    vig = (1 - 0.13 * np.clip(r2, 0, 1.6) ** 1.5)[..., None]
    lum = (img * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    img = (img * 0.86 + lum * np.array([1.06, 0.97, 0.8], np.float32) * 0.14) * np.array([1.03, 1.0, 0.96], np.float32) * vig
    img += blur(np.random.default_rng(5).standard_normal((H, W)).astype(np.float32), 0.8)[..., None] * 0.009
    lum = (img * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    img = lum + (img - lum) * 1.1
img = np.clip(img, 0, 1)

out = Image.fromarray((img * 255 + 0.5).astype(np.uint8))
if caption:
    d = ImageDraw.Draw(out)
    font = ImageFont.truetype(FONT, 96)
    x0, y0, x1, y1 = d.textbbox((0, 0), caption, font=font, stroke_width=8)
    fill = (255, 214, 72) if '--hot' in sys.argv else (255, 255, 255)
    d.text(((W - (x1 - x0)) / 2 - x0, 1344 - (y1 - y0) / 2 - y0), caption, font=font, fill=fill, stroke_width=8, stroke_fill=(30, 22, 17))
out.save(out_path)
print('wrote', out_path)
