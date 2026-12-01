# "Inkwell" style test: a faceless stickman whose head is a glass bulb of ink, and the ink is his emotion.
# Everything prints like a two-ink riso poster: a coral plate and a blue plate, halftoned and slightly misregistered.
# Run: python sample.py <out_dir> <Anton-Regular.ttf>
import math
import random
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

out, font_path = Path(sys.argv[1]), sys.argv[2]
S = 2
PAPER, CORAL, BLUE = np.array([244, 236, 216], np.float32) / 255, np.array([255, 84, 62], np.float32) / 255, np.array([38, 52, 168], np.float32) / 255


class Print:
    """Two plates of solid ink plus two tone maps, which are turned into halftone dots at print time."""

    def __init__(self, w, h):
        self.w, self.h = w * S, h * S
        self.solid = {k: Image.new("L", (self.w, self.h), 0) for k in "cb"}
        self.tone = {k: np.zeros((self.h, self.w), np.float32) for k in "cb"}
        self.draw = {k: ImageDraw.Draw(v) for k, v in self.solid.items()}

    def poly(self, plate, pts, ink=255):
        self.draw[plate].polygon([(x * S, y * S) for x, y in pts], fill=ink)

    def disc(self, plate, x, y, r, ink=255):
        self.draw[plate].ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=ink)

    def line(self, plate, pts, width, ink=255):
        pts = [(x * S, y * S) for x, y in pts]
        self.draw[plate].line(pts, fill=ink, width=int(width * S), joint="curve")
        for x, y in (pts[0], pts[-1]):
            r = width * S / 2
            self.draw[plate].ellipse((x - r, y - r, x + r, y + r), fill=ink)

    def tone_shape(self, plate, pts, value):
        mask = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(mask).polygon([(x * S, y * S) for x, y in pts], fill=255)
        m = np.asarray(mask, np.float32) / 255
        self.tone[plate] = np.where(m > 0.5, value, self.tone[plate]) if np.isscalar(value) else np.where(m > 0.5, value, self.tone[plate])

    def press(self, path, final_size, shift=(9, -7)):
        yy, xx = np.mgrid[0 : self.h, 0 : self.w].astype(np.float32)
        rng = np.random.default_rng(3)
        plates = {}
        for k, angle, cell in (("c", 0.26, 15.0), ("b", 1.05, 13.0)):
            ca, sa = math.cos(angle), math.sin(angle)
            u, v = (xx * ca + yy * sa) / cell * math.tau, (-xx * sa + yy * ca) / cell * math.tau
            dots = 0.5 + 0.25 * (np.cos(u) + np.cos(v))
            ht = np.clip((self.tone[k] - (1 - dots)) * 6 + 0.5, 0, 1) * (self.tone[k] > 0.01)
            solid = np.asarray(self.solid[k], np.float32) / 255
            plate = np.maximum(ht, solid)
            # Rough ink edge
            soft = cv2.GaussianBlur(plate, (0, 0), 1.5)
            wob = cv2.resize(rng.random((self.h // 3, self.w // 3), np.float32), (self.w, self.h), interpolation=cv2.INTER_LINEAR)
            plate = np.clip((soft + (wob - 0.5) * 0.28 - 0.5) * 7 + 0.5, 0, 1)
            # Speckled dropout, where ink misses the paper's tooth
            specks = rng.random((self.h, self.w), np.float32)
            specks = cv2.GaussianBlur(specks, (0, 0), 1.1)
            plate *= np.clip((specks - np.percentile(specks[::9, ::9], 3.5)) * 90, 0.12, 1)
            plates[k] = plate
        dy, dx = shift
        move = np.float32([[1, 0, dy * S // 2], [0, 1, dx * S // 2]])
        plates["b"] = cv2.warpAffine(plates["b"], move, (self.w, self.h), borderMode=cv2.BORDER_REPLICATE)
        c, b = plates["c"][..., None], plates["b"][..., None]
        img = PAPER * (1 - c * (1 - CORAL)) * (1 - 0.96 * b * (1 - BLUE))
        grain = cv2.GaussianBlur(rng.random((self.h, self.w), np.float32), (0, 0), 0.8)[..., None]
        img = img * (0.97 + 0.06 * (grain - grain.mean()) * 8)
        img = cv2.resize(img, final_size, interpolation=cv2.INTER_AREA)
        Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)


def bez(a, b, c, n=26):
    return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * b[0] + t * t * c[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * b[1] + t * t * c[1]) for t in (i / n for i in range(n + 1))]


def head(p, x, y, r, level, mood="calm", tilt=0.0, line=11):
    """The bulb: ink first, then the glass outline on the blue plate. level is how full he is, 0 to 1."""
    surface = y + r - 2 * r * level
    pts = []
    n = 90
    for i in range(n + 1):
        px = x - r + 2 * r * i / n
        calm = {"calm": 0.022, "happy": 0.07, "sad": 0.008, "angry": 0.05, "shock": 0.13, "idea": 0.03}[mood]
        wave = math.sin(i / n * math.tau * (2.2 if mood != "angry" else 5)) * r * calm + (px - x) * math.tan(tilt)
        pts.append((px, surface + wave))
    circle = np.array([(x + (r - 2) * math.cos(a), y + (r - 2) * math.sin(a)) for a in np.linspace(0, math.tau, 180)])
    # Ink body: everything below the surface, clipped to the glass
    mask = Image.new("L", (p.w, p.h), 0)
    ImageDraw.Draw(mask).polygon([(q[0] * S, q[1] * S) for q in pts] + [((x + r) * S, (y + r + 5) * S), ((x - r) * S, (y + r + 5) * S)], fill=255)
    glass = Image.new("L", (p.w, p.h), 0)
    ImageDraw.Draw(glass).ellipse(((x - r + 2) * S, (y - r + 2) * S, (x + r - 2) * S, (y + r - 2) * S), fill=255)
    ink = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(glass)))
    p.solid["c"].paste(255, (0, 0), ink)
    # Knock the blue background out of the bulb so the coral stays pure
    p.solid["b"].paste(0, (0, 0), glass)
    p.tone["b"][np.asarray(glass) > 128] = 0
    p.tone["c"][np.asarray(glass) > 128] = 0
    # Depth in the ink: a darker blue tone at the bottom of the bulb
    yy, xx = np.mgrid[0 : p.h, 0 : p.w].astype(np.float32)
    deep = np.clip(((yy / S - surface) / max(y + r - surface, 1)) * 0.5, 0, 0.5)
    m = (np.asarray(ink) > 128) & (((xx / S - x - r * 0.25) ** 2 + (yy / S - y - r * 0.2) ** 2) > (r * 0.86) ** 2)
    p.tone["b"][m] = 0.42
    # Glass
    p.draw["b"].ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), outline=255, width=int(line * S))
    # Glass glint: two short strokes knocked out of the ink
    glint = bez((x - r * 0.72, y - r * 0.12), (x - r * 0.66, y - r * 0.55), (x - r * 0.3, y - r * 0.72))
    p.line("c", glint, r * 0.07, 0)
    p.line("b", glint, r * 0.07, 0)
    p.disc("c", x - r * 0.16, y - r * 0.78, r * 0.04, 0)
    rng = random.Random(int(x + y))
    if mood == "angry":
        for _ in range(16):
            bx, by = x + rng.uniform(-0.7, 0.7) * r, surface + rng.uniform(0.05, 0.9) * (y + r - surface)
            if math.hypot(bx - x, by - y) < r * 0.8:
                p.disc("c", bx, by, r * rng.uniform(0.03, 0.09), 0)
    if mood == "idea":
        for _ in range(9):
            bx, by = x + rng.uniform(-0.4, 0.4) * r, surface + rng.uniform(0.1, 0.8) * (y + r - surface)
            p.disc("c", bx, by, r * rng.uniform(0.03, 0.07), 0)
    if mood == "shock":
        for k in range(7):
            a = -math.pi / 2 + (k - 3) * 0.3
            p.disc("c", x + math.cos(a) * r * (0.5 + 0.1 * abs(k - 3)), surface - r * (0.28 - 0.04 * abs(k - 3)) - r * 0.1, r * (0.085 - 0.008 * abs(k - 3)))


def limb(p, a, b, c, w=13):
    # Limbs are printed on both plates, so the misregistration gives them a coral and blue fringe
    path = bez(a, b, c)
    p.line("c", path, w)
    p.line("b", path, w)


def figure(p, x, y, h, pose, mood, level, tilt=0.0):
    """x, y = feet centre. h = total height. Long thin limbs, one huge bulb on a short neck."""
    r = h * 0.2
    hip = (x, y - h * 0.34)
    neck = (x + pose.get("lean", 0) * h, y - h * 0.62)
    hx, hy = neck[0] + pose.get("lean", 0) * h * 0.5, neck[1] - r * 0.92
    w = max(8, h * 0.019)
    limb(p, hip, ((hip[0] + neck[0]) / 2 + pose.get("bow", 0) * h, (hip[1] + neck[1]) / 2), neck, w * 1.15)
    for key in ("leg_l", "leg_r", "arm_l", "arm_r"):
        ox, oy, cx, cy = pose[key]
        base = hip if key.startswith("leg") else (neck[0], neck[1] + h * 0.03)
        end = (x + ox * h, y + oy * h)
        limb(p, base, (x + cx * h, y + cy * h), end, w)
        if key.startswith("leg"):
            sign = pose.get("toe", 1) if key == "leg_r" else -pose.get("toe", 1)
            limb(p, end, (end[0] + sign * h * 0.03, end[1] + 2), (end[0] + sign * h * 0.075, end[1] + 1), w)
    head(p, hx, hy, r, level, mood, tilt, line=max(7, h * 0.014))
    return hx, hy, r


font = lambda size: ImageFont.truetype(font_path, size * S)

# ---- Scene: end of a pier at night. "Nobody noticed he was leaking."
W, H = 1080, 1920
p = Print(W, H)
yy = np.linspace(0, 1, p.h, dtype=np.float32)[:, None]
sky = np.clip(0.98 - yy / 0.62, 0.03, 1) * np.ones((p.h, p.w), np.float32)
p.tone["b"] = sky.copy()
# Moon: a huge coral disc, with a blue tone that overprints the lower part
moon = (770, 500, 340)
mm = np.mgrid[0 : p.h, 0 : p.w].astype(np.float32)
in_moon = np.hypot(mm[1] / S - moon[0], mm[0] / S - moon[1]) < moon[2]
p.tone["b"][in_moon] = np.clip((mm[0][in_moon] / S - 370) / 800, 0, 0.5)
p.disc("c", *moon)
for _ in range(90):
    x, y = random.uniform(0, W), random.uniform(0, 780)
    if math.hypot(x - moon[0], y - moon[1]) > moon[2] + 20:
        rad = random.choice((2, 2, 3, 5))
        p.tone["b"][max(int((y - rad) * S), 0) : int((y + rad) * S), max(int((x - rad) * S), 0) : int((x + rad) * S)] = 0
# Sea: solid blue bands broken by paper-coloured swells, with the moon's coral streak
SEA = 1050
p.poly("b", [(0, SEA), (W, SEA), (W, H), (0, H)])
for i in range(24):
    y = SEA + 14 + (i / 24) ** 1.6 * 870
    for _ in range(int(14 - i * 0.25)):
        x = random.uniform(-40, W)
        ln, th = random.uniform(50, 110) + i * 7, 2.5 + i * 0.42
        p.line("b", bez((x, y), (x + ln / 2, y - th * 1.4), (x + ln, y)), th, 0)
for i in range(30):
    y = SEA + (i / 30) ** 1.25 * 600
    spread = 40 + i * 14
    x = moon[0] - 120 + random.uniform(-spread, spread) * 0.8
    p.line("c", [(x, y), (x + random.uniform(60, 190), y)], 5 + i * 0.5)

# Pier in perspective, running from the viewer to its end under the character
near_l, near_r, far_l, far_r = (-90, H), (720, H), (230, 1120), (460, 1120)
p.poly("b", [far_l, far_r, near_r, near_l], 0)
p.tone_shape("b", [far_l, far_r, near_r, near_l], 0.13)
for i in range(22):
    f = (i / 22) ** 2.1
    yl = 1120 + (H - 1120) * f
    xa = far_l[0] + (near_l[0] - far_l[0]) * f
    xb = far_r[0] + (near_r[0] - far_r[0]) * f
    p.line("b", [(xa, yl), (xb, yl)], 2 + 12 * f)
p.line("b", [far_l, near_l], 13)
p.line("b", [far_r, near_r], 13)
# Posts
for f in (0.12, 0.34, 0.68):
    xb = far_r[0] + (near_r[0] - far_r[0]) * f
    yl = 1120 + (H - 1120) * f
    p.poly("b", [(xb - 4, yl), (xb + 14 + f * 34, yl), (xb + 14 + f * 34, yl + 70 + f * 300), (xb - 4, yl + 70 + f * 300)])

# The character, walking away from the shore, holding a cup under the drip
pose = {
    "lean": 0.015,
    "bow": 0.02,
    "leg_l": (-0.13, 0.0, -0.11, -0.2),
    "leg_r": (0.11, 0.0, 0.14, -0.19),
    "arm_l": (-0.2, -0.27, -0.2, -0.5),
    "arm_r": (0.1, -0.25, 0.12, -0.45),
    "toe": 1,
}
FX, FY, FH = 345, 1530, 920
hx, hy, r = figure(p, FX, FY, FH, pose, "sad", 0.3, 0.0)
# Crack at the bulb's base, drip line, and the cup he is too late with
for k, (dy, rad) in enumerate([(0.98, 0.05), (1.5, 0.075), (2.15, 0.065), (2.9, 0.08)]):
    dx, dyy = hx + r * 0.68, hy + r * dy
    p.disc("c", dx, dyy, r * rad)
    p.poly("c", [(dx - r * rad * 0.72, dyy - r * rad * 0.6), (dx, dyy - r * rad * 2.2), (dx + r * rad * 0.72, dyy - r * rad * 0.6)])
# His trail back along the pier, plus the fresh puddle under the drip
for x, y, rad in [(hx + r * 0.68, FY - 20, 34), (FX + 40, FY + 70, 24), (FX - 30, FY + 150, 30), (FX + 70, FY + 245, 22), (FX - 10, FY + 325, 36)]:
    p.draw["c"].ellipse(((x - rad * 1.8) * S, (y - rad * 0.62) * S, (x + rad * 1.8) * S, (y + rad * 0.62) * S), fill=255)

# Caption, knocked out of both plates with a coral drop
caption = "LEAKING"
f = font(170)
box = p.draw["c"].textbbox((0, 0), caption, font=f)
tx, ty = (p.w - (box[2] - box[0])) / 2 + 180 * S, 1590 * S
p.draw["b"].text((tx + 10 * S, ty + 10 * S), caption, font=f, fill=255)
p.draw["b"].text((tx, ty), caption, font=f, fill=0)
p.draw["c"].text((tx, ty), caption, font=f, fill=255)
p.press(out / "scene.png", (W, H))

# ---- Emotion sheet: no face, the ink does the acting
W2, H2 = 1500, 1190
s = Print(W2, H2)
standing = {"lean": 0.0, "bow": 0.01, "leg_l": (-0.09, 0, -0.08, -0.18), "leg_r": (0.09, 0, 0.08, -0.18), "arm_l": (-0.2, -0.27, -0.2, -0.5), "arm_r": (0.2, -0.27, 0.2, -0.5), "toe": 1}
cheer = dict(standing, arm_l=(-0.26, -0.9, -0.3, -0.62), arm_r=(0.26, -0.9, 0.3, -0.62))
slump = dict(standing, lean=0.05, bow=0.05, arm_l=(-0.08, -0.16, -0.14, -0.4), arm_r=(0.17, -0.15, 0.2, -0.38), leg_l=(-0.05, 0, -0.1, -0.18), leg_r=(0.07, 0, 0.1, -0.18))
fists = dict(standing, arm_l=(-0.17, -0.34, -0.33, -0.44), arm_r=(0.17, -0.34, 0.33, -0.44), leg_l=(-0.15, 0, -0.12, -0.18), leg_r=(0.15, 0, 0.12, -0.18))
jump = dict(standing, arm_l=(-0.31, -0.72, -0.2, -0.55), arm_r=(0.31, -0.72, 0.2, -0.55), leg_l=(-0.17, -0.02, -0.2, -0.16), leg_r=(0.17, -0.02, 0.2, -0.16))
point = dict(standing, arm_r=(0.2, -0.96, 0.24, -0.68), arm_l=(-0.13, -0.3, -0.2, -0.47))
MOODS = [("CALM", standing, "calm", 0.52), ("JOY", cheer, "happy", 0.86), ("DRAINED", slump, "sad", 0.14), ("RAGE", fists, "angry", 0.92), ("SHOCK", jump, "shock", 0.6), ("IDEA", point, "idea", 0.68)]
f2 = font(58)
for i, (name, pose2, mood, level) in enumerate(MOODS):
    cx, cy = 250 + (i % 3) * 500, 505 + (i // 3) * 545
    figure(s, cx, cy, 430, pose2, mood, level, -0.14 if mood == "shock" else 0.0)
    d = s.draw["c"]
    box = d.textbbox((0, 0), name, font=f2)
    d.text((cx * S - (box[2] - box[0]) / 2, (cy + 12) * S), name, font=f2, fill=255)
s.press(out / "emotions.png", (W2, H2), shift=(6, -5))
