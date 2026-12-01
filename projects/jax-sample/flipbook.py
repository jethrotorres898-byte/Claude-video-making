# Jax flipbook test: every frame is built on its own at 12 fps. The street is redrawn in ink each frame with a new
# hand wobble, and Jax is the creator's own cutout art, warped a little differently on every page.
# Run: python flipbook.py <parts_dir> <frames_dir> <marker_font.ttf> [frame numbers to render as a test]
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

parts, frames_dir, font_path = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
only = [int(a) for a in sys.argv[4:]]
frames_dir.mkdir(parents=True, exist_ok=True)
W, H, SS, FPS = 1080, 1920, 2, 12
INK = (34, 28, 24)
BEATS = [("hook", 0, 30), ("day1", 30, 54), ("day2", 54, 90)]
TOTAL = BEATS[-1][2]
_fonts = {}


def font(size):
    size = max(8, int(size))
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(font_path, size)
    return _fonts[size]


class Pen:
    """Draws in world coordinates through the page's camera, with a fresh hand wobble each frame."""

    def __init__(self, im, seed, cam):
        self.d = ImageDraw.Draw(im, "RGBA")
        self.rng = random.Random(seed)
        self.cam = cam
        self.wobble = 1.0
        self.layer(1.0)

    def layer(self, depth):
        self.depth = depth
        self.z = 1 + (self.cam[0] - 1) * depth

    def t(self, x, y):
        z, px, py = self.cam
        return (((x - W / 2) * self.z + W / 2 + px * self.depth) * SS, ((y - 1000) * self.z + 1000 + py * self.depth) * SS)

    def fill(self, pts, col):
        self.d.polygon([self.t(*p) for p in pts], fill=col)

    def rect(self, x0, y0, x1, y1, col):
        self.fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col)

    def line(self, pts, w=3.2, col=INK, wob=1.0):
        wob *= self.wobble
        out = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            steps = max(1, int(math.hypot(bx - ax, by - ay) / 45))
            for i in range(steps):
                f = i / steps
                out.append((ax + (bx - ax) * f + self.rng.gauss(0, wob), ay + (by - ay) * f + self.rng.gauss(0, wob)))
        out.append((pts[-1][0] + self.rng.gauss(0, wob), pts[-1][1] + self.rng.gauss(0, wob)))
        n = len(out)
        for i, (a, b) in enumerate(zip(out, out[1:])):
            press = 0.7 + 0.3 * math.sin(i * 1.3 + n) if n > 2 else 1
            self.d.line([self.t(*a), self.t(*b)], fill=col, width=max(1, int(w * press * self.z * SS)))
        if w * self.z * SS > 3:
            r = w * self.z * SS / 2 * 0.8
            for p in (out[0], out[-1]):
                x, y = self.t(*p)
                self.d.ellipse((x - r, y - r, x + r, y + r), fill=col)

    def box(self, x0, y0, x1, y1, col=None, w=3.2):
        """Filled box whose ink overshoots at the corners, like a quick pen sketch."""
        if col:
            self.rect(x0, y0, x1, y1, col)
        o = 3
        self.line([(x0 - o, y0), (x1 + o, y0)], w)
        self.line([(x1, y0 - o), (x1, y1 + o)], w)
        self.line([(x1 + o, y1), (x0 - o, y1)], w)
        self.line([(x0, y1 + o), (x0, y0 - o)], w)

    def disc(self, x, y, r, col=None, w=0, ry=None):
        ry = ry or r
        a, b = self.t(x - r, y - ry), self.t(x + r, y + ry)
        if col:
            self.d.ellipse((*a, *b), fill=col)
        if w:
            pts = [(x + r * math.cos(k / 24 * math.tau), y + ry * math.sin(k / 24 * math.tau)) for k in range(25)]
            self.line(pts, w, wob=0.5)

    def text(self, x, y, s, size, col=INK):
        self.d.text(self.t(x + self.rng.gauss(0, 0.7), y + self.rng.gauss(0, 0.7)), s, font=font(size * self.z * SS), fill=col, anchor="mm")


def puff(p, x, y, w, h, seed, col=(255, 252, 244, 255), ink=True):
    r = random.Random(seed)
    bumps = [(x + w * (i / 5 - 0.5), y - h * 0.5 * math.sin((i + 0.5) / 6 * math.pi) * r.uniform(0.7, 1.1), w * r.uniform(0.15, 0.22)) for i in range(6)]
    bumps += [(x + w * (i / 3 - 0.5), y + h * 0.05, w * 0.15) for i in range(4)]
    if ink:
        for bx, by, br in bumps:
            p.disc(bx, by, br + 2.6, INK + (255,))
    for bx, by, br in bumps:
        p.disc(bx, by, br, col)
    # Pale blue shade along the underside
    for bx, by, br in bumps[-4:]:
        p.disc(bx, by + br * 0.3, br * 0.72, (214, 228, 238, 255))


def window(p, x, y, w, h, shutter=None, seed=0, curtain=(240, 214, 170, 255), box=False):
    r = random.Random(seed)
    p.rect(x, y, x + w, y + h, (136, 176, 196, 255))
    p.rect(x, y, x + w, y + h * 0.45, (172, 206, 216, 255))
    p.fill([(x + w * 0.1, y + h), (x + w * 0.55, y), (x + w * 0.85, y), (x + w * 0.4, y + h)], (255, 255, 255, 62))
    p.fill([(x, y), (x + w * 0.3, y), (x + w * 0.12, y + h * 0.62), (x, y + h * 0.72)], curtain)
    p.fill([(x + w, y), (x + w * 0.7, y), (x + w * 0.88, y + h * 0.62), (x + w, y + h * 0.72)], curtain)
    p.box(x, y, x + w, y + h, None, 3)
    p.line([(x + w / 2, y), (x + w / 2, y + h)], 2.2)
    p.line([(x, y + h * 0.45), (x + w, y + h * 0.45)], 2.2)
    p.box(x - 8, y + h, x + w + 8, y + h + 10, (236, 226, 204, 255), 2.4)
    p.box(x - 7, y - 11, x + w + 7, y - 1, (236, 226, 204, 255), 2.4)
    if shutter:
        sw = w * 0.34
        for sx in (x - sw - 5, x + w + 5):
            p.box(sx, y, sx + sw, y + h, shutter, 2.6)
            for k in range(1, int(h / 13)):
                p.line([(sx + 3, y + k * 13), (sx + sw - 3, y + k * 13)], 1.3, wob=0.3)
    if box:
        p.box(x - 3, y + h + 10, x + w + 3, y + h + 32, (150, 92, 62, 255), 2.6)
        for k in range(int(w / 10) + 2):
            fx, fy = x + r.uniform(-2, w + 2), y + h + r.uniform(-8, 12)
            p.disc(fx, fy, r.uniform(5, 9), r.choice([(92, 144, 76, 255), (112, 160, 82, 255)]))
        for k in range(int(w / 16) + 2):
            fx, fy = x + r.uniform(2, w - 2), y + h + r.uniform(-12, 8)
            p.disc(fx, fy, r.uniform(4, 6.5), r.choice([(228, 86, 72, 255), (246, 196, 72, 255), (238, 128, 160, 255)]), 1.3)


def bricks(p, x0, y0, x1, y1, seed, col=(120, 62, 46, 255)):
    r = random.Random(seed)
    for _ in range(int((x1 - x0) * (y1 - y0) / 5200)):
        cx, cy = r.uniform(x0 + 30, x1 - 30), r.uniform(y0 + 16, y1 - 16)
        for row in range(r.randint(2, 3)):
            off = 24 * (row % 2)
            for k in range(r.randint(1, 3)):
                bx, by = cx + off + k * 48, cy + row * 22
                if bx + 44 < x1 and by + 18 < y1:
                    p.rect(bx, by, bx + 44, by + 18, col[:3] + (150,))
                    p.box(bx, by, bx + 44, by + 18, None, 1.2)


def awning(p, x0, x1, y, drop, a, b):
    """Striped awning with a scalloped hem."""
    n = max(4, int((x1 - x0) / 44))
    sw = (x1 - x0 + 40) / n
    for k in range(n):
        tl, tr = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        bl, br = x0 - 20 + k * sw, x0 - 20 + (k + 1) * sw
        col = a if k % 2 == 0 else b
        p.fill([(tl, y), (tr, y), (br, y + drop), (bl, y + drop)], col)
        p.disc((bl + br) / 2, y + drop, sw / 2, col, ry=15)
        p.line([(tl, y), (bl, y + drop)], 1.8, wob=0.4)
        pts = [((bl + br) / 2 + sw / 2 * math.cos(t), y + drop + 15 * math.sin(t)) for t in np.linspace(math.pi, 0, 9)]
        p.line(pts, 2.4, wob=0.3)
    p.line([(x1, y), (x1 + 20, y + drop)], 2.6)
    p.line([(x0 - 6, y), (x1 + 6, y)], 3.2)
    # Shadow thrown on the shopfront
    p.rect(x0 - 20, y + drop + 15, x1 + 20, y + drop + 52, (40, 34, 60, 48))


def shop(p, x0, x1, y_top, wall, trim, name, sign_col, stripes, goods, seed):
    base = 1500
    p.rect(x0, y_top, x1, base, wall)
    # Soft sun falling across the wall, deeper towards the ground
    p.rect(x0, y_top, x0 + (x1 - x0) * 0.22, base, (255, 244, 208, 34))
    p.rect(x1 - (x1 - x0) * 0.18, y_top, x1, base, (46, 40, 86, 34))
    # Cornice
    p.box(x0 - 10, y_top - 26, x1 + 10, y_top, trim, 3.4)
    for k in range(int((x1 - x0) / 36)):
        cx = x0 + 10 + k * 36
        p.box(cx, y_top, cx + 15, y_top + 15, trim, 1.6)
    p.line([(x0, y_top), (x0, base)], 3.6)
    p.line([(x1, y_top), (x1, base)], 3.6)
    # Shopfront
    front = 1170
    p.rect(x0 + 6, front - 58, x1 - 6, base, trim)
    sign_w = x1 - x0 - 44
    p.box(x0 + 22, front - 52, x1 - 22, front + 2, sign_col, 3)
    p.text((x0 + x1) / 2, front - 25, name, 40, (255, 248, 230, 255))
    awning(p, x0 + 22, x1 - 22, front + 2, 60, stripes[0], stripes[1])
    door_w = 92
    door_x = x1 - 26 - door_w
    # Display window
    wx0, wx1, wy0, wy1 = x0 + 26, door_x - 16, front + 92, base - 72
    p.rect(wx0, wy0, wx1, wy1, (70, 92, 104, 255))
    p.rect(wx0, wy0, wx1, wy0 + 60, (46, 64, 78, 255))
    p.rect(wx0, wy1 - 28, wx1, wy1, (214, 186, 140, 255))
    goods(p, wx0, wy0, wx1, wy1 - 28, seed)
    p.fill([(wx0 + 20, wy1), (wx0 + 96, wy0), (wx0 + 142, wy0), (wx0 + 66, wy1)], (255, 255, 255, 50))
    p.box(wx0, wy0, wx1, wy1, None, 4)
    p.box(x0 + 18, wy1, wx1 + 8, base - 2, (0, 0, 0, 0), 2.6)
    p.rect(x0 + 18, wy1, wx1 + 8, base - 2, (0, 0, 0, 34))
    # Door
    p.box(door_x, front + 88, door_x + door_w, base - 2, stripes[0], 3.4)
    p.rect(door_x + 14, front + 104, door_x + door_w - 14, front + 230, (150, 188, 204, 255))
    p.box(door_x + 14, front + 104, door_x + door_w - 14, front + 230, None, 2.6)
    p.box(door_x + 14, front + 250, door_x + door_w - 14, base - 22, None, 2)
    p.disc(door_x + door_w - 16, front + 240, 6, (232, 192, 92, 255), 1.8)
    # Pooling shade at the foot of the wall
    p.rect(x0, base - 18, x1, base, (30, 26, 50, 60))


def bakery_goods(p, x0, y0, x1, y1, seed):
    r = random.Random(seed)
    for rowy in (y0 + 60, y1 - 4):
        p.line([(x0, rowy + 2), (x1, rowy + 2)], 3)
        for k in range(int((x1 - x0) / 44)):
            cx = x0 + 28 + k * 44
            p.disc(cx, rowy - 15, 21, r.choice([(206, 142, 74, 255), (224, 168, 92, 255), (190, 122, 66, 255)]), 2.2, ry=15)
            p.line([(cx - 8, rowy - 21), (cx - 2, rowy - 10)], 1.6)
            p.line([(cx + 3, rowy - 21), (cx + 9, rowy - 10)], 1.6)


def book_goods(p, x0, y0, x1, y1, seed):
    r = random.Random(seed)
    for rowy in (y0 + 80, y1 - 4):
        p.line([(x0, rowy + 2), (x1, rowy + 2)], 3)
        x = x0 + 8
        while x < x1 - 26:
            w, h = r.randint(14, 26), r.randint(46, 72)
            p.box(x, rowy - h, x + w, rowy, r.choice([(196, 66, 60, 255), (58, 108, 152, 255), (232, 180, 66, 255), (76, 134, 96, 255), (140, 84, 150, 255)]), 1.8)
            x += w + 1


def cafe_goods(p, x0, y0, x1, y1, seed):
    r = random.Random(seed)
    p.rect(x0, y0, x1, y1, (246, 208, 132, 90))
    for k in range(3):
        lx = x0 + (k + 0.5) * (x1 - x0) / 3
        p.line([(lx, y0), (lx, y0 + 40)], 1.8)
        p.disc(lx, y0 + 50, 13, (255, 232, 150, 255), 2)
    p.line([(x0, y1 - 4), (x1, y1 - 4)], 3)
    for k in range(int((x1 - x0) / 70)):
        cx = x0 + 36 + k * 70
        p.box(cx - 17, y1 - 44, cx + 17, y1 - 5, r.choice([(250, 244, 230, 255), (232, 120, 86, 255), (96, 164, 170, 255)]), 2.2)
        p.disc(cx + 22, y1 - 26, 9, None, 2)


def toy_goods(p, x0, y0, x1, y1, seed):
    r = random.Random(seed)
    p.line([(x0, y1 - 4), (x1, y1 - 4)], 3)
    for k in range(int((x1 - x0) / 66)):
        cx = x0 + 36 + k * 66
        col = r.choice([(232, 86, 72, 255), (70, 150, 200, 255), (246, 196, 72, 255), (112, 180, 96, 255)])
        p.disc(cx, y1 - 32, 27, col, 2.4)
        p.line([(cx - 27, y1 - 32), (cx + 27, y1 - 32)], 1.6)
        p.disc(cx, y0 + 66, 19, r.choice([(250, 244, 230, 255), (238, 128, 160, 255)]), 2.2)


def background(frame, cam):
    im = Image.new("RGB", (W * SS, H * SS), (172, 212, 226))
    p = Pen(im, frame * 7 + 1, cam)
    p.layer(0.1)
    # Sky: wash bands from clear blue to warm cream at the rooftops
    for i in range(44):
        f = i / 43
        c = (int(150 + 96 * f), int(204 + 36 * f), int(232 - 22 * f), 255)
        p.rect(-400, -300 + i * 30, W + 400, -270 + i * 30 + 3, c)
    p.disc(860, 300, 92, (255, 226, 130, 90))
    p.disc(860, 300, 62, (255, 224, 116, 255))
    p.layer(0.2)
    for x, y, w, h, s in [(190, 300, 300, 120, 1), (660, 170, 230, 90, 2), (980, 420, 320, 130, 3), (-30, 480, 240, 90, 4)]:
        puff(p, x, y, w, h, s)
    p.layer(0.4)
    # Hazy skyline behind the street
    r = random.Random(4)
    x = -300
    while x < W + 300:
        w, top = r.randint(70, 150), r.randint(470, 760)
        p.rect(x, top, x + w, 1100, (178, 200, 212, 255))
        for wy in range(top + 22, 1000, 42):
            for wx in range(x + 14, x + w - 14, 30):
                if r.random() < 0.6:
                    p.rect(wx, wy, wx + 14, wy + 20, (200, 218, 226, 255))
        p.line([(x, top), (x + w, top)], 2, (118, 142, 160, 255))
        p.line([(x, top), (x, 1100)], 2, (118, 142, 160, 255))
        x += w
    p.layer(1.0)
    # Street of shops, tallest in the middle
    shop(p, -300, 220, 560, (176, 92, 68, 255), (242, 228, 200, 255), "BAKERY", (92, 58, 44, 255), ((226, 84, 70, 255), (250, 240, 222, 255)), bakery_goods, 1)
    bricks(p, -300, 590, 220, 1080, 9)
    for wx in (-170, 40):
        window(p, wx, 650, 120, 170, (68, 112, 106, 255), 3, box=True)
        window(p, wx, 890, 120, 110, None, 4)
    shop(p, 220, 575, 330, (238, 216, 170, 255), (112, 76, 58, 255), "BOOKS", (58, 92, 112, 255), ((58, 108, 142, 255), (240, 230, 208, 255)), book_goods, 2)
    for wy in (420, 660, 890):
        window(p, 262, wy, 112, 160, None, wy, (212, 96, 84, 255), box=wy == 660)
        window(p, 422, wy, 112, 160, None, wy + 1, (212, 96, 84, 255), box=wy == 660)
    # Chimneys and rooftop pipes on the tall building
    p.box(290, 240, 350, 304, (150, 84, 66, 255), 3)
    p.box(280, 228, 360, 244, (84, 62, 56, 255), 3)
    p.box(470, 262, 500, 304, (120, 118, 118, 255), 2.6)
    shop(p, 575, 925, 470, (112, 172, 166, 255), (246, 238, 216, 255), "CAFE", (44, 92, 90, 255), ((238, 170, 70, 255), (250, 240, 216, 255)), cafe_goods, 3)
    for wx in (620, 780):
        window(p, wx, 560, 104, 150, (216, 110, 80, 255), wx, box=True)
        window(p, wx, 800, 104, 150, (216, 110, 80, 255), wx + 1)
    shop(p, 925, 1420, 610, (228, 180, 88, 255), (92, 66, 92, 255), "TOYS", (150, 62, 110, 255), ((128, 84, 164, 255), (250, 232, 150, 255)), toy_goods, 4)
    bricks(p, 925, 640, 1420, 1080, 12, (178, 118, 50, 255))
    for wx in (980, 1160):
        window(p, wx, 700, 120, 170, None, wx, (120, 180, 170, 255), box=True)
    # Wires and birds
    for a, b in [((-200, 300), (1280, 360)), ((-200, 330), (1280, 400))]:
        pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + 70 * math.sin(t * math.pi)) for t in np.linspace(0, 1, 18)]
        p.line(pts, 2.0, (70, 62, 70, 255), wob=0.3)
    # Pavement slabs, kerb and road
    p.rect(-300, 1500, 1420, 1700, (214, 206, 190, 255))
    p.rect(-300, 1500, 1420, 1524, (160, 150, 150, 255))
    for row, y in enumerate((1524, 1578, 1640)):
        p.line([(-300, y), (1420, y)], 2 + row * 0.5, (120, 110, 104, 255))
    r = random.Random(8)
    for row, (y0, y1, step) in enumerate([(1524, 1578, 130), (1578, 1640, 150), (1640, 1700, 170)]):
        for k in range(-3, 12):
            x = k * step + (row % 2) * step / 2
            p.line([(x, y0), (x - 14 * (x - 540) / 500, y1)], 2, (120, 110, 104, 255))
    for _ in range(170):
        x, y = r.uniform(-300, 1420), r.uniform(1530, 1696)
        p.rect(x, y, x + r.uniform(6, 26), y + r.uniform(1, 3), (150, 140, 130, 110))
    p.rect(-300, 1700, 1420, 1736, (240, 234, 220, 255))
    p.line([(-300, 1700), (1420, 1700)], 3.2)
    p.line([(-300, 1736), (1420, 1736)], 3.6)
    p.rect(-300, 1736, 1420, 2200, (86, 92, 108, 255))
    p.rect(-300, 1736, 1420, 1772, (50, 48, 70, 110))
    for k in range(-2, 8):
        p.box(k * 300 + 40, 1850, k * 300 + 210, 1868, (246, 236, 210, 255), 2)
    for _ in range(180):
        x, y = r.uniform(-300, 1420), r.uniform(1770, 1920)
        p.rect(x, y, x + 3, y + 3, (120, 126, 140, 180))
    # Street furniture
    p.layer(1.1)
    # Lamp post
    p.rect(978, 870, 998, 1660, (56, 72, 76, 255))
    p.box(978, 870, 998, 1660, None, 3.2)
    p.box(960, 1640, 1016, 1668, (56, 72, 76, 255), 3.2)
    p.fill([(950, 860), (1026, 860), (1012, 780), (964, 780)], (255, 236, 164, 255))
    p.line([(950, 860), (1026, 860), (1012, 780), (964, 780), (950, 860)], 3.2)
    p.line([(988, 780), (988, 860)], 2)
    p.fill([(956, 780), (1020, 780), (988, 748)], (56, 72, 76, 255))
    p.line([(956, 780), (1020, 780), (988, 748), (956, 780)], 3)
    # Tree in a planter on the left
    p.fill([(36, 1610), (70, 1610), (62, 1120), (44, 1120)], (112, 76, 56, 255))
    p.line([(36, 1610), (44, 1120)], 3.4)
    p.line([(70, 1610), (62, 1120)], 3.4)
    r = random.Random(21)
    leaves = []
    for _ in range(38):
        a, d = r.uniform(0, math.tau), r.random() ** 0.6
        leaves.append((53 + math.cos(a) * d * 190, 960 + math.sin(a) * d * 230, r.uniform(44, 76)))
    leaves.sort(key=lambda q: q[1])
    for lx, ly, lr in leaves:
        p.disc(lx, ly, lr + 3, INK + (255,))
    for lx, ly, lr in leaves:
        shade = np.clip((ly - 730) / 460, 0, 1)
        p.disc(lx, ly, lr, (int(104 - 44 * shade), int(156 - 52 * shade), int(84 - 22 * shade), 255))
    # Sunlit clusters of small leaves, each with its own short ink tick
    for _ in range(330):
        lx, ly, lr = r.choice(leaves)
        a, d = r.uniform(0, math.tau), r.random() ** 0.5 * lr * 0.9
        x, y = lx + math.cos(a) * d, ly + math.sin(a) * d
        lit = np.clip(0.75 - (y - 730) / 460 - (x - 53) / 700, 0, 1) + r.uniform(-0.2, 0.2)
        col = (150, 196, 92, 255) if lit > 0.55 else (110, 164, 84, 255) if lit > 0.2 else (66, 112, 70, 255)
        s = r.uniform(7, 15)
        p.fill([(x - s, y), (x, y - s * 0.55), (x + s, y), (x, y + s * 0.55)], col)
        if r.random() < 0.3:
            p.line([(x - s, y + 1), (x + s * 0.3, y + s * 0.45)], 1.5, (34, 54, 36, 255), wob=0.2)
    p.box(-14, 1600, 124, 1676, (168, 96, 66, 255), 3.6)
    p.rect(-14, 1600, 124, 1614, (120, 66, 50, 255))
    # Bench and hydrant
    for yb in (1490, 1530):
        p.box(760, yb, 950, yb + 22, (150, 96, 62, 255), 2.8)
    for bx in (778, 918):
        p.box(bx, 1552, bx + 14, 1630, (56, 72, 76, 255), 2.8)
    p.box(742, 1560, 968, 1578, (168, 112, 74, 255), 2.8)
    p.box(146, 1590, 188, 1678, (214, 70, 58, 255), 3)
    p.disc(167, 1590, 21, (214, 70, 58, 255), 3, ry=15)
    p.box(132, 1616, 202, 1634, (178, 52, 46, 255), 2.6)
    return im


def load_part(name):
    return cv2.imread(str(parts / f"{name}.png"), cv2.IMREAD_UNCHANGED)


def prep_jax():
    """Splits the shrug pose at the neck, and lifts the dirt patch away from under his feet."""
    a = load_part("shrug").copy()
    h = a.shape[0]
    ground = int(h * 0.82)
    b, g, r, al = cv2.split(a.astype(np.float32))
    tan = ((r - b) > 16) & (((r + g + b) / 3) > 62)
    al[ground:][tan[ground:]] = 0
    a[..., 3] = al.astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats((a[..., 3] > 110).astype(np.uint8), connectivity=8)
    keep = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    grow = cv2.dilate((labels == keep).astype(np.uint8), np.ones((7, 7), np.uint8))
    a[..., 3] = a[..., 3] * grow
    return a


JAX = prep_jax()
NECK = int((372 - 146) * 3)
HEADS = {k: load_part(k) for k in ("smug", "furious", "overwhelmed")}
BODY_SCALE = 0.56
NEUTRAL = JAX[: NECK + 6].copy()
BODY = JAX.copy()
BODY[: NECK - 2] = 0
bh, bw = BODY.shape[:2]
BODY = cv2.resize(BODY, (int(bw * BODY_SCALE), int(bh * BODY_SCALE)), interpolation=cv2.INTER_AREA)
NEUTRAL = cv2.resize(NEUTRAL, (int(bw * BODY_SCALE), int(NEUTRAL.shape[0] * BODY_SCALE)), interpolation=cv2.INTER_AREA)
rows = np.nonzero(BODY[..., 3].max(axis=1) > 40)[0]
BODY = BODY[: rows.max() + 1]
HEAD_FIT = {"smug": (0.84, 0.875, 0.49, 0.35), "furious": (0.86, 0.935, 0.47, 0.31)}
for key in list(HEADS):
    img = HEADS[key]
    ys, xs = np.nonzero(img[..., 3] > 20)
    img = img[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1].copy()
    if key in HEAD_FIT:
        cut, chin, cxf, rxf = HEAD_FIT[key]
        h, w = img.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, r, cy = cxf * w, rxf * w, chin * h - rxf * w
        inside = ((xx - cx) ** 2 + (yy - cy) ** 2) < r * r
        keep = (yy < cut * h) | inside
        img[..., 3] = (img[..., 3] * cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.2)).astype(np.uint8)
    HEADS[key] = img


_wash = np.random.default_rng(31)
WASH = sum(a * cv2.resize(_wash.normal(0, 1, (H // c + 2, W // c + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) for c, a in ((240, 0.03), (60, 0.018), (14, 0.01)))
WASH = (1 + WASH)[..., None]


def over(dst, src, x, y):
    """Alpha-composites src (BGRA, uint8) on dst (float BGR) with its top-left at x, y."""
    h, w = src.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    s = src[y0 - y : y1 - y, x0 - x : x1 - x].astype(np.float32)
    al = s[..., 3:] / 255
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - al) + s[..., :3] * al


def boil(img, seed, amp=1.5, cell=46):
    """A new hand-drawn wiggle for this page: nudges the whole drawing by a soft random field."""
    h, w = img.shape[:2]
    r = np.random.default_rng(seed)
    gw, gh = max(2, w // cell + 2), max(2, h // cell + 2)
    dx = cv2.resize(r.normal(0, amp, (gh, gw)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    dy = cv2.resize(r.normal(0, amp, (gh, gw)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return cv2.remap(img, xx + dx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def lift_hands(body, amount):
    """Raises both hands by bending the arms, a soft warp centred on each hand."""
    if abs(amount) < 0.01:
        return body
    h, w = body.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dy = np.zeros((h, w), np.float32)
    for sx, sy in [(118, 437), (362, 415)]:
        cx, cy = (sx - 75) * 3 * BODY_SCALE, (sy - 146) * 3 * BODY_SCALE
        s = 74
        dy += amount * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * s * s))
    return cv2.remap(body, xx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def pose(frame):
    """Per-page acting: which head, how it squashes, and how the hands and body move."""
    beat = next(b for b in BEATS if b[1] <= frame < b[2])
    name, start = beat[0], beat[1]
    t = frame - start
    r = random.Random(frame * 13)
    state = {"name": name, "t": t, "sx": 1.0, "sy": 1.0, "rot": 0.0, "lift": 0.0, "dx": 0.0, "dy": 0.0, "body_dy": 0.0}
    if name == "hook":
        state["lift"] = 30 * max(0.0, math.sin(t / 30 * math.tau * 2)) ** 2
        state["rot"] = 3.5 * math.sin(t / 30 * math.tau)
        state["sy"] = 1 + 0.018 * math.sin(t * 0.8)
    else:
        squash = [(1.2, 0.76), (0.86, 1.2), (1.1, 0.92), (0.97, 1.04)]
        if t < len(squash):
            state["sx"], state["sy"] = squash[t]
            state["body_dy"] = (0, -46, -18, 6)[t]
        if name == "day1":
            state["lift"] = 24 + 10 * math.sin(t * 0.7)
            state["rot"] = -5 + 3 * math.sin(t * 0.55)
            state["sy"] *= 1 + 0.018 * math.sin(t * 0.9)
        if name == "day2":
            k = min(1.0, 0.45 + t / 36)
            state["dx"], state["dy"] = r.uniform(-15, 15) * k, r.uniform(-9, 9) * k
            state["rot"] = r.uniform(-4, 4) * k
            state["lift"] = -30 + r.uniform(-6, 6)
            state["sy"] *= 1 + 0.03 * math.sin(t * 1.9)
    return state


def camera(frame, st):
    if st["name"] == "hook":
        return (1 + 0.002 * frame, -frame * 0.5, 0)
    if st["name"] == "day1":
        return (1.06 + 0.003 * st["t"], -15 - st["t"] * 0.6, -6)
    r = random.Random(frame * 5)
    k = max(0.3, 1 - st["t"] / 24)
    return (1.12 + 0.0025 * st["t"], r.uniform(-11, 11) * k, r.uniform(-11, 11) * k - 24)


def bills(p, frame, st, front):
    """Money rains during Day 1; every note is flipped and placed anew each page."""
    p.layer(1.0)
    for i in range(30):
        r = random.Random(i * 97)
        x0, speed, phase = r.uniform(30, W - 30), r.uniform(26, 44), r.uniform(0, 1700)
        y = (phase + st["t"] * speed) % 1700 + 280 - 240
        # Notes in front of Jax keep to the sides, so none ever crosses his face
        if (i % 3 == 0 and abs(x0 - W / 2 - 70) > 330) != front:
            continue
        x = x0 + 34 * math.sin(st["t"] * 0.5 + i)
        a = st["t"] * 0.42 + i
        cw, sw, flip = math.cos(a), math.sin(a), 0.45 + 0.55 * abs(math.cos(st["t"] * 0.6 + i))
        pts = [(x + (u * 46 * cw - v * 25 * flip * sw), y + (u * 46 * sw + v * 25 * flip * cw)) for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
        p.fill(pts, (146, 198, 122, 255))
        p.line(pts + [pts[0]], 2.8, wob=0.5)
        p.disc(x, y, 10, (206, 232, 176, 255), 1.7, ry=10 * flip)


def composite(frame):
    st = pose(frame)
    cam = camera(frame, st)
    bg = background(frame, cam)
    if st["name"] == "day1":
        bills(Pen(bg, frame * 3 + 2, cam), frame, st, False)
    im = cv2.resize(cv2.cvtColor(np.asarray(bg), cv2.COLOR_RGB2BGR), (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
    if st["name"] == "day2":
        # The whole street burns with him, more and more
        k = min(1.0, 0.55 + st["t"] / 26)
        tint = np.array([62, 72, 214], np.float32) / 255
        im = im * (1 - 0.7 * k) + im * tint * 0.7 * k
    im *= WASH
    # Soft depth so Jax stands clear of the busy street
    im = cv2.GaussianBlur(im, (0, 0), 1.0)
    z = cam[0]
    feet_x, feet_y = W / 2 + 70 + cam[1], 1000 + (1668 - 1000) * z + cam[2]
    scale = z
    # Contact shadow
    layer = np.zeros((H, W), np.float32)
    cv2.ellipse(layer, (int(feet_x), int(feet_y - 8 * scale)), (int(240 * scale), int(26 * scale)), 0, 0, 360, 1.0, -1)
    layer = cv2.GaussianBlur(layer, (0, 0), 9)[..., None] * 0.55
    im = im * (1 - layer) + np.array([58, 30, 30], np.float32) * layer

    body = lift_hands(BODY, st["lift"])
    body = cv2.resize(body, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    body = boil(body, frame, 1.2)
    bh, bw = body.shape[:2]
    bx, by = feet_x - bw / 2, feet_y - bh + st["body_dy"]
    over(im, body, bx, by)

    neck_x, neck_y = feet_x + 0.0, by + (NECK * BODY_SCALE) * scale
    if st["name"] == "hook":
        head = NEUTRAL
        target = head.shape[1] * scale
        pivot_y = head.shape[0] * scale
    else:
        key = "smug" if st["name"] == "day1" else "furious"
        head = HEADS[key]
        target = (610 if key == "smug" else 740) * scale
        pivot_y = None
    f = target / head.shape[1]
    hw, hh = int(target * st["sx"]), int(head.shape[0] * f * st["sy"])
    h2 = cv2.resize(head, (max(hw, 2), max(hh, 2)), interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)
    pad = int(max(hw, hh) * 0.2)
    h2 = cv2.copyMakeBorder(h2, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    M = cv2.getRotationMatrix2D((pad + hw / 2, pad + hh), st["rot"], 1.0)
    h2 = cv2.warpAffine(h2, M, (h2.shape[1], h2.shape[0]), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    h2 = boil(h2, frame + 5000, 1.4)
    drop = 8 * scale if st["name"] == "hook" else 26 * scale
    cxf = HEAD_FIT[key][2] if st["name"] != "hook" else 0.5
    chin = HEAD_FIT[key][1] if st["name"] != "hook" else 1.0
    over(im, h2, neck_x - pad - cxf * hw + st["dx"], neck_y - pad - chin * hh + drop + st["dy"])

    im = np.clip(im, 0, 255).astype(np.uint8)
    # Foreground drawing and lettering go on a fresh page layer
    page = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).resize((W * SS, H * SS), Image.BICUBIC)
    p = Pen(page, frame * 11 + 3, (1, 0, 0))
    if st["name"] == "day1":
        bills(p, frame, st, True)
    p.layer(0)
    captions = {"hook": [("WHAT IF", 150, 118), ("you could read minds?", 70, 250)], "day1": [("DAY 1:", 116, 1330), ("easy money.", 92, 1450)], "day2": [("DAY 2:", 116, 1240), ("you hear what your", 68, 1355), ("friends really think", 68, 1435), ("of you.", 68, 1515)]}[st["name"]]
    for text, size, y in captions:
        x = W / 2 + p.rng.gauss(0, 1.1)
        yy = y + p.rng.gauss(0, 1.1)
        p.d.text((x * SS, yy * SS), text.upper(), font=font(size * SS), fill=(255, 250, 238, 255) if st["name"] != "x" else INK, anchor="mm", stroke_width=int(10 * SS), stroke_fill=INK)
    final = page.resize((W, H), Image.LANCZOS)
    # A new sheet of paper under every page
    arr = np.asarray(final).astype(np.float32)
    r = np.random.default_rng(frame)
    grain = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8)
    arr *= (1 + 0.035 * grain)[..., None]
    fx, fy = random.Random(frame).uniform(-1.6, 1.6), random.Random(frame + 1).uniform(-1.6, 1.6)
    M = np.float32([[1, 0, fx], [0, 1, fy]])
    arr = cv2.warpAffine(arr, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(frames_dir / f"{frame:04d}.png")


if __name__ == "__main__":
    for frame in only or range(TOTAL):
        composite(frame)
        print("page", frame, flush=True)
