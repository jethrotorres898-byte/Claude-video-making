# Draws the character as a transparent card in code: round head, dot eyes, knit turtleneck, backpack, stick limbs.
# Run: python card.py <out.png>
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 4
W, H = 900 * S, 1800 * S
INK = (59, 47, 39, 255)
im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
LINE = 7 * S


def P(pts):
    return [(x * S, y * S) for x, y in pts]


def bez(p0, p1, p2, n=30):
    return [((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]


def stroke(pts, width=LINE, fill=INK):
    pts = P(pts)
    d.line(pts, fill=fill, width=width, joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - width / 2, y - width / 2, x + width / 2, y + width / 2), fill=fill)


def shape(pts, fill):
    d.polygon(P(pts), fill=fill)
    stroke(pts + [pts[0]])


def limb(a, b, c, width, fill):
    """Tube limb: ink first, then colour on top, so the outline wraps it."""
    path = bez(a, b, c)
    stroke(path, width * S + 2 * LINE, INK)
    stroke(path, width * S, fill)


def blob(center, rx, ry, fill, line=True):
    x, y = center
    box = ((x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S)
    d.ellipse(box, fill=fill, outline=INK if line else None, width=LINE if line else 0)


SWEATER = (118, 149, 171, 255)
SWEATER_D = (88, 115, 138, 255)
PACK = (96, 139, 84, 255)
PACK_D = (68, 106, 66, 255)
PANTS = (136, 104, 75, 255)
SHOE = (246, 240, 228, 255)
HEAD = (250, 246, 236, 255)

# Backpack, behind the body
d.rounded_rectangle((590 * S, 680 * S, 760 * S, 1120 * S), radius=70 * S, fill=PACK, outline=INK, width=LINE)
d.rounded_rectangle((640 * S, 860 * S, 770 * S, 1060 * S), radius=36 * S, fill=PACK_D, outline=INK, width=LINE)
stroke(bez((610, 680), (660, 620), (720, 690)), LINE)

# Far leg, far shoe
limb((500, 1190), (560, 1420), (560, 1660), 66, PANTS)
blob((590, 1690), 78, 40, SHOE)

# Near leg, near shoe
limb((385, 1190), (350, 1420), (335, 1660), 72, PANTS)
blob((300, 1695), 84, 42, SHOE)

# Body
body = bez((340, 660), (270, 900), (305, 1235)) + bez((305, 1235), (450, 1270), (610, 1225)) + bez((610, 1225), (640, 900), (560, 660))
shape(body, SWEATER)

# Knit ribbing, drawn as short wash strokes
for y in range(730, 1190, 44):
    for x in range(330, 600, 40):
        stroke([(x + (y % 3) * 4, y), (x + (y % 3) * 4 + 3, y + 22)], 4 * S, SWEATER_D)
stroke(bez((308, 1180), (450, 1214), (612, 1172)), LINE)

# Pack strap across the shoulder
strap = [(520, 665), (575, 670), (590, 1000), (535, 1000)]
shape(strap, PACK)

# Far arm, resting on the strap
limb((555, 740), (640, 900), (560, 985), 66, SWEATER)
blob((552, 990), 34, 32, HEAD)

# Near arm, pointing down at the plant
limb((345, 740), (200, 880), (120, 1040), 68, SWEATER)
hand = (106, 1062)
blob(hand, 36, 34, HEAD)
stroke([(96, 1080), (76, 1128)], 22 * S, INK)
stroke([(96, 1080), (76, 1128)], 10 * S, HEAD)

# Turtleneck
d.rounded_rectangle((345 * S, 590 * S, 555 * S, 700 * S), radius=34 * S, fill=SWEATER, outline=INK, width=LINE)
for x in range(370, 545, 28):
    stroke([(x, 610), (x + 2, 680)], 4 * S, SWEATER_D)

# Head
HX, HY, HR = 450, 352, 262
d.ellipse(((HX - HR) * S, (HY - HR) * S, (HX + HR) * S, (HY + HR) * S), fill=HEAD, outline=INK, width=LINE)

# Face, glancing down towards the plant
for ex in (330, 468):
    blob((ex, 372), 19, 24, INK, line=False)
stroke(bez((372, 448), (402, 472), (432, 444)), 6 * S)

# Soft shading on the head: warm blush, lavender on the far side
arr = np.asarray(im.resize((W // S, H // S), Image.LANCZOS)).astype(np.float32) / 255
yy, xx = np.mgrid[0 : H // S, 0 : W // S]
dist = np.hypot(xx - HX, yy - HY) / HR
head = dist < 0.97
shade = np.clip((xx - HX + 0.25 * (yy - HY)) / HR, 0, 1) ** 1.6 * head
for c, v in enumerate((0.72, 0.7, 0.86)):
    arr[..., c] = arr[..., c] * (1 - 0.55 * shade) + v * arr[..., c] * 0.55 * shade
blush = sum(np.exp(-(((xx - bx) / 46) ** 2 + ((yy - 432) / 28) ** 2)) for bx in (290, 505)) * head
for c, v in enumerate((0.93, 0.62, 0.55)):
    arr[..., c] = arr[..., c] * (1 - 0.32 * blush) + v * 0.32 * blush

Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).transpose(Image.FLIP_LEFT_RIGHT).save(sys.argv[1])
