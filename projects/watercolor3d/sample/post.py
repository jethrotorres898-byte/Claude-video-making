# Paints the Blender renders: sky, wobbly warm ink on the 3D edges, background blur, then the watercolor pass.
# Run: python post.py <render_dir> <out.png> <font.ttf> [caption]
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

rd, out_path, font_path = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
caption = sys.argv[4] if len(sys.argv) > 4 else ""
rng = np.random.default_rng(7)
INK = np.array([59, 47, 39], np.float32) / 255


def load(name):
    img = cv2.imread(str(rd / name), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    if img.shape[2] == 3:
        img = np.dstack((img, np.ones(img.shape[:2], np.float32)))
    return img[..., [2, 1, 0, 3]]


def noise(shape, scale, octaves=4, seed=0):
    r = np.random.default_rng(seed)
    h, w = shape
    total, amp = np.zeros(shape, np.float32), 1.0
    for _ in range(octaves):
        sw, sh = max(2, int(w / scale) + 2), max(2, int(h / scale) + 2)
        total += amp * cv2.resize(r.random((sh, sw), np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        amp *= 0.5
        scale = max(scale / 2, 1.0)
    return (total - total.mean()) / (total.std() + 1e-6)


def blur(img, s):
    return cv2.GaussianBlur(img, (0, 0), s)


beauty, normal, data = load("beauty.png"), load("normal.png"), load("data.png")
H, W = beauty.shape[:2]
alpha = beauty[..., 3:]
scene_col = beauty[..., :3] / np.maximum(alpha, 1e-3)
scene_col = np.clip(scene_col, 0, 1)

# Painted sky: wash from soft blue to warm cream, with clouds, behind the 3D world
yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
top, low = np.array([0.56, 0.74, 0.86], np.float32), np.array([0.98, 0.91, 0.76], np.float32)
sky = (top * (1 - np.clip(yy / 0.42, 0, 1)[..., None]) + low * np.clip(yy / 0.42, 0, 1)[..., None]) * np.ones((H, W, 1), np.float32)
stretch = cv2.resize(noise((H, W // 4), 130, 5, 3), (W, H), interpolation=cv2.INTER_CUBIC)
cloud = np.clip((stretch - 0.2) * 1.6, 0, 1)[..., None] * np.clip(1 - yy / 0.5, 0, 1)[..., None]
sky = sky * (1 - cloud) + np.array([1.0, 0.97, 0.9], np.float32) * cloud
sky += 0.018 * noise((H, W), 90, 4, 5)[..., None]
col = scene_col * alpha + sky * (1 - alpha)

# Depth: sky counts as very far away
geo = data[..., 3:]
depth = np.where(geo[..., 0] > 0.5, data[..., 0] / np.maximum(geo[..., 0], 1e-3) * 120, 120.0).astype(np.float32)
char = np.clip(data[..., 1] / np.maximum(geo[..., 0], 1e-3), 0, 1) * geo[..., 0]
ink_w = np.clip(data[..., 2] / np.maximum(geo[..., 0], 1e-3), 0, 1) * geo[..., 0]
nrm = normal[..., :3]

# Wobble the lookups so the lines look hand drawn
gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
wx, wy = noise((H, W), 130, 2, 11) * 1.1, noise((H, W), 130, 2, 12) * 1.1
remap = lambda a: cv2.remap(a, gx + wx, gy + wy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
ld = np.log(depth + 1)
sob = lambda a, dx, dy: cv2.Sobel(a, cv2.CV_32F, dx, dy, ksize=3) / 8
depth_e = np.hypot(sob(remap(ld), 1, 0), sob(remap(ld), 0, 1))
n_w = remap(nrm)
normal_e = np.sqrt(sum(sob(n_w[..., c], 1, 0) ** 2 + sob(n_w[..., c], 0, 1) ** 2 for c in range(3)))
edge = np.clip((depth_e - 0.012) / 0.03, 0, 1)
edge = edge * (0.28 + 0.72 * remap(ink_w))
edge = np.maximum(edge, np.clip((normal_e - 0.1) / 0.18, 0, 1) * remap(ink_w))
edge = edge * (1 - cv2.dilate(char, np.ones((5, 5), np.uint8)))

# Thinner and paler with distance, with small breaks like a dry pen
fade = np.clip(1.0 - np.log1p(depth) / np.log(121) * 0.72, 0.28, 1)
breaks = np.clip(noise((H, W), 26, 2, 14) * 1.3 + 1.4, 0, 1)
ink = np.clip(blur(edge, 0.75) * 1.4, 0, 1) * fade * breaks * 0.86

# Background blur grows behind the character's plane
coc = np.clip((depth - 7.0) / 26.0, 0, 1)
inked = col * (1 - ink[..., None]) + INK * ink[..., None]
b1, b2 = blur(inked, 2.2), blur(inked, 5.5)
coc3 = coc[..., None]
dof = inked * (1 - np.clip(coc3 * 2, 0, 1)) + b1 * np.clip(coc3 * 2, 0, 1)
dof = dof * (1 - np.clip(coc3 * 2 - 1, 0, 1)) + b2 * np.clip(coc3 * 2 - 1, 0, 1)
near = np.clip((2.0 - depth) / 1.2, 0, 1)[..., None] * 0.0
img = dof

# Watercolor pass
sat = img.mean(axis=2, keepdims=True)
img = sat + (img - sat) * 0.92
# Wet edges: pigment gathers where colour changes
low_c = blur(img, 7)
wet = np.clip(np.abs(img - low_c).sum(axis=2) * 2.4, 0, 1)
density = 0.2 * wet
# Pigment turbulence (large blooms) and granulation (fine paper tooth)
density += (0.1 * noise((H, W), 170, 4, 21) + 0.05 * noise((H, W), 38, 3, 22)) * (0.35 + 0.65 * alpha[..., 0])
paper = noise((H, W), 2.2, 2, 23)
density += 0.05 * paper
density = density[..., None]
img = np.clip(img, 0.002, 1) ** (1 + density)
# Colour bleeds a little, following the paper
pwx, pwy = noise((H, W), 16, 2, 24) * 0.45, noise((H, W), 16, 2, 25) * 0.45
img = cv2.remap(img, gx + pwx, gy + pwy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
# Lift the darks, since paper never goes black, and warm the whole page
img = 0.075 + img * 0.925
img *= np.array([1.015, 0.998, 0.965], np.float32)
# Paper shows through as a soft pale vignette
page = np.clip(1 - (np.minimum.reduce([gx, W - gx, gy, H - gy]) + 5 * noise((H, W), 60, 3, 27)) / 20, 0, 1)
frame = page[..., None]
img = img * (1 - frame) + np.array([0.98, 0.96, 0.9], np.float32) * frame

out = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
if caption:
    d = ImageDraw.Draw(out)
    font = ImageFont.truetype(font_path, 92)
    x0, y0, x1, y1 = d.textbbox((0, 0), caption, font=font)
    d.text(((W - (x1 - x0)) / 2, H * 0.68), caption, font=font, fill=(255, 251, 240), stroke_width=9, stroke_fill=(59, 47, 39))
out.save(out_path)
