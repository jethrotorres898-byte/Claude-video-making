# Jax's head drawn as clean vector shapes: a white face circle with a bold outline, his spiky hair (silhouette taken
# from the sheet by hairshape.py, drawn flat with dark strands and an ink outline), and expressions built from
# simple drawn parts (eyes, lids, brows, mouths, teeth, tears, sweat, blush, tint). Head units are sheet pixels,
# relative to the chin pivot; y is negative upward.
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
HAIR_DATA = json.loads((HERE / "hair.json").read_text())
HAIR_POLYS = [np.array(p, float) for p in HAIR_DATA["hair"]]
TIPS = np.array(HAIR_DATA["tips"], float)
FC = np.array(HAIR_DATA["face"][:2], float)  # face centre
FR = HAIR_DATA["face"][2]

INK = (20, 24, 30)
WHITE = (244, 251, 253)
HAIR = (26, 44, 66)
HAIR_DK = (16, 27, 42)
MOUTH = (30, 32, 112)
TONGUE = (128, 120, 226)
TOOTH = (246, 250, 252)
RED_FACE = (80, 96, 214)
RED_HAIR = (28, 44, 122)
TEAR = (240, 206, 150)
BLUSH = (176, 168, 244)
SHADE = (196, 190, 202)


def ell(cx, cy, rx, ry, n=48, a0=0.0, a1=2 * math.pi):
    t = np.linspace(a0, a1, n, endpoint=(a1 - a0) < 2 * math.pi - 1e-6)
    return np.stack((cx + rx * np.cos(t), cy + ry * np.sin(t)), 1)


def quad(p0, p1, p2, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = (np.array(p, float) for p in (p0, p1, p2))
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2


class Head:
    """Draws into a rig Canvas through the head's pivot, rotation and scale."""

    def __init__(self, cv, at, angle, sx, sy):
        self.cv, self.at = cv, np.asarray(at, float)
        self.c, self.s, self.sx, self.sy = math.cos(angle), math.sin(angle), sx, sy
        self.k = math.sqrt(abs(sx * sy))

    def tf(self, pts):
        q = np.asarray(pts, float) * (self.sx, self.sy)
        return np.stack((q[:, 0] * self.c - q[:, 1] * self.s, q[:, 0] * self.s + q[:, 1] * self.c), 1) + self.at

    def fill(self, pts, col):
        self.cv.polys([self.tf(pts)], col)

    def line(self, pts, w, col=INK, closed=False):
        self.cv.stroke(self.tf(pts), w * self.k, col, closed=closed)

    def taper(self, pts, w0, w1, col=INK):
        """A stroke that thins from w0 to w1, like a brush line."""
        pts = self.tf(pts)
        n = len(pts)
        for i in range(n - 1):
            w = (w0 + (w1 - w0) * (i + 0.5) / (n - 1)) * self.k
            self.cv.stroke(pts[i : i + 2], max(w, 0.6), col)

    def shape(self, pts, col, w=3.6):
        self.fill(pts, col)
        self.line(pts, w, closed=True)


# ---------- parts ----------
def eye_dot(h, x, y, rx, ry, blink=0.0, look=(0, 0)):
    x, y = x + look[0] * 3, y + look[1] * 2
    if blink > 0.6:
        h.line(quad((x - rx * 1.3, y + 1), (x, y + ry * 0.45), (x + rx * 1.3, y + 1)), 3.6)
    else:
        h.fill(ell(x, y, rx, max(ry * (1 - blink), 1.5)), INK)


def eye_happy(h, x, y, w):
    h.line(quad((x - w, y + 4), (x, y - w * 0.9), (x + w, y + 4)), 4.4)


def eye_wide(h, x, y, r, pr=3.6, look=(0, 0)):
    h.shape(ell(x, y, r, r * 1.05), WHITE, 3.6)
    h.fill(ell(x + look[0] * r * 0.4, y + look[1] * r * 0.4, pr, pr), INK)


def eye_lidded(h, x, y, w, side, look=0.5):
    """Half-closed: a heavy lid line over the lower half of an eye, pupil pushed to one side."""
    h.shape(ell(x, y + 2, w, 6.5, a0=0, a1=math.pi), WHITE, 3.0)
    h.fill(ell(x + look * w * 0.45, y + 4, 5.2, 4.6, a0=0, a1=math.pi), INK)
    h.taper([(x - w - 2, y + 1.5), (x, y - 1.5), (x + w + 2, y + 0.5 - side)], 5.2, 3.4)


def eye_almond_angry(h, x, y, side):
    """Furious eyes: white almonds squeezed by brows that cut down toward the nose."""
    pts = [(x - 11, y), (x - 3, y - 6 + 3 * side), (x + 11, y - 4 * side), (x + 4, y + 6), (x - 6, y + 5)]
    h.shape(np.array(pts, float), WHITE, 3.2)
    h.fill(ell(x + side * 1.5, y, 3.4, 3.4), INK)


def spiral(h, x, y, r):
    t = np.linspace(0, 5.2 * math.pi, 80)
    rr = r * t / t[-1]
    h.line(np.stack((x + rr * np.cos(t), y + rr * np.sin(t)), 1), 2.6)


def heart(h, x, y, r):
    t = np.linspace(0, 2 * math.pi, 60)
    hx = 16 * np.sin(t) ** 3
    hy = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t))
    pts = np.stack((x + hx * r / 16, y + hy * r / 16), 1)
    h.shape(pts, (168, 92, 236), 2.8)
    h.fill(ell(x - r * 0.35, y - r * 0.3, r * 0.22, r * 0.16), (226, 210, 252))


def brow(h, p0, p1, bend=0.0, w0=4.6, w1=2.6):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    m = (p0 + p1) / 2 + np.array([0, -bend])
    h.taper(quad(p0, m, p1), w0, w1)


def mouth_smile(h, a, b, sag, w=4.4):
    a, b = np.array(a, float), np.array(b, float)
    h.taper(quad(a, (a + b) / 2 + (0, sag), b), w * 0.75, w * 0.85)


def mouth_open(h, top_l, top_r, depth, tongue=True, teeth=False):
    """An open D-shaped mouth: straight-ish top, round bottom, tongue and optional upper teeth."""
    l, r = np.array(top_l, float), np.array(top_r, float)
    mid = (l + r) / 2
    top = quad(l, mid + (0, 3), r, 12)
    bottom = quad(r, mid + (0, depth * 2), l, 24)
    pts = np.vstack((top, bottom))
    h.fill(pts, MOUTH)
    if tongue:
        tw = np.linalg.norm(r - l) * 0.28
        ty = mid[1] + depth * 0.82
        tng = np.vstack((quad((mid[0] - tw, ty + 2), (mid[0], ty - depth * 0.35), (mid[0] + tw, ty + 2), 14), quad((mid[0] + tw, ty + 2), (mid[0], ty + depth * 0.32), (mid[0] - tw, ty + 2), 14)))
        h.fill(tng, TONGUE)
    if teeth:
        tt = np.vstack((quad(l, mid + (0, 3), r, 12), quad(r + (-2, 6), mid + (0, 9), l + (2, 6), 12)))
        h.fill(tt, TOOTH)
    h.line(pts, 3.8, closed=True)


def mouth_teeth_grit(h, cx, cy, w, hgt):
    """Clenched teeth: a wide mouth with a zigzag of teeth (furious)."""
    l, r = cx - w / 2, cx + w / 2
    outline = np.vstack((quad((l, cy), (cx, cy - hgt * 0.7), (r, cy), 14), quad((r, cy), (cx, cy + hgt * 1.2), (l, cy), 18)))
    h.fill(outline, MOUTH)
    zig = [(l + 2, cy - 1)]
    n = 5
    for i in range(1, n * 2):
        zig.append((l + 2 + (w - 4) * i / (n * 2), cy - hgt * 0.35 if i % 2 else cy + hgt * 0.5))
    zig.append((r - 2, cy - 1))
    teeth = np.vstack((quad((l + 2, cy - 1), (cx, cy - hgt * 0.62), (r - 2, cy - 1), 12), np.array(zig[::-1])))
    h.fill(teeth, TOOTH)
    h.line(np.array(zig), 2.4)
    h.line(outline, 3.8, closed=True)


def mouth_wavy(h, cx, cy, w, amp=3.0):
    t = np.linspace(0, 1, 40)
    h.line(np.stack((cx - w / 2 + w * t, cy + amp * np.sin(t * 4 * math.pi)), 1), 3.4)


def mouth_grin_teeth(h, cx, cy, w, hgt):
    l, r = cx - w / 2, cx + w / 2
    pts = np.vstack((quad((l, cy), (cx, cy + 4), (r, cy), 14), quad((r, cy), (cx, cy + hgt * 2), (l, cy), 22)))
    h.fill(pts, TOOTH)
    h.line(quad((l + 3, cy + hgt * 0.55), (cx, cy + hgt * 1.0), (r - 3, cy + hgt * 0.55)), 2.4)
    for i in range(1, 6):
        x = l + w * i / 6
        h.line([(x, cy + 2), (x, cy + hgt * 1.25 - abs(x - cx) * 0.25)], 2.0)
    h.line(pts, 3.8, closed=True)


def sweat(h, x, y, s=1.0):
    pts = np.vstack((quad((x, y - 9 * s), (x + 7 * s, y + 2 * s), (x + 4 * s, y + 6 * s), 10), quad((x + 4 * s, y + 6 * s), (x - 3 * s, y + 9 * s), (x - 4 * s, y + 3 * s), 8), quad((x - 4 * s, y + 3 * s), (x - 3 * s, y - 3 * s), (x, y - 9 * s), 8)))
    h.shape(pts, TEAR, 2.4)


def tear_stream(h, x, y0, y1, w=5.0):
    pts = np.vstack((quad((x - w / 2, y0), (x - w, (y0 + y1) / 2), (x - w * 0.4, y1), 10), quad((x + w * 0.6, y1), (x + w, (y0 + y1) / 2), (x + w / 2, y0), 10)))
    h.shape(pts, TEAR, 2.2)


# ---------- expressions ----------
L, R = (-22.0, -85.0), (32.0, -89.0)  # eye centres measured on the neutral sheet face


def expr_neutral(h, b, look):
    eye_dot(h, -22, -85, 7, 13.5, b, look)
    eye_dot(h, 34, -91, 6.5, 13, b, look)
    mouth_smile(h, (-30, -58), (35, -57), 14)
    brow(h, (-47, -96), (-22, -116), 6, 3.8, 2.6)


def expr_smug(h, b, look):
    eye_lidded(h, -22, -86, 12, 1, 0.55)
    eye_lidded(h, 31, -88, 12, -1, 0.55)
    brow(h, (-37, -102), (-10, -100), -1)
    brow(h, (15, -106), (45, -108), 9)
    mouth_smile(h, (-26, -58), (28, -64), 9, 4.6)
    h.taper([(28, -64), (31, -67), (34, -66)], 3.4, 2)


def expr_shocked(h, b, look):
    eye_wide(h, -24, -88, 13)
    eye_wide(h, 27, -90, 13)
    brow(h, (-38, -110), (-12, -112), 6)
    brow(h, (13, -113), (40, -112), 6)
    mouth_open(h, (-17, -64), (19, -64), 27, tongue=True)


def expr_excited(h, b, look):
    eye_dot(h, -22, -87, 7.5, 12, b, look)
    eye_dot(h, 31, -89, 7, 11.5, b, look)
    brow(h, (-36, -106), (-12, -110), 5)
    brow(h, (17, -111), (42, -108), 5)
    mouth_open(h, (-27, -64), (28, -64), 17, tongue=True)


def expr_furious(h, b, look):
    eye_almond_angry(h, -21, -86, 1)
    eye_almond_angry(h, 29, -87, -1)
    h.fill(np.array([(-42, -104), (-6, -92), (-8, -86), (-44, -97)], float), INK)
    h.fill(np.array([(48, -105), (12, -93), (14, -87), (50, -98)], float), INK)
    mouth_teeth_grit(h, 3, -55, 60, 19)
    for dx, dy in ((-44, -72), (44, -70)):
        h.line([(dx - 5, dy - 4), (dx + 5, dy + 4)], 2.2, (40, 40, 150))
        h.line([(dx - 5, dy + 4), (dx + 5, dy - 4)], 2.2, (40, 40, 150))


def expr_sad(h, b, look):
    eye_dot(h, -22, -85, 6.5, 11, b, look)
    eye_dot(h, 31, -87, 6, 10.5, b, look)
    brow(h, (-38, -98), (-14, -106), -3)
    brow(h, (17, -107), (42, -99), -3)
    mouth_smile(h, (-14, -50), (16, -51), -7, 3.8)


def expr_determined(h, b, look):
    eye_dot(h, -22, -86, 6.5, 10, b, look)
    eye_dot(h, 31, -88, 6, 9.5, b, look)
    brow(h, (-40, -106), (-12, -96), 2, 5.2, 3.4)
    brow(h, (44, -107), (16, -97), 2, 5.2, 3.4)
    mouth_smile(h, (-18, -56), (22, -58), 8, 4.2)


def expr_joy(h, b, look):
    eye_happy(h, -22, -84, 11)
    eye_happy(h, 30, -86, 11)
    mouth_open(h, (-31, -66), (32, -66), 22, tongue=True, teeth=True)
    tear_stream(h, -40, -80, -60)
    tear_stream(h, 48, -82, -62)


def expr_dizzy(h, b, look):
    spiral(h, -22, -86, 12)
    spiral(h, 30, -88, 12)
    mouth_wavy(h, 3, -52, 34)


def expr_nervous(h, b, look):
    eye_dot(h, -22, -85, 6.5, 11.5, b, (0.6, 0))
    eye_dot(h, 31, -87, 6, 11, b, (0.6, 0))
    brow(h, (-38, -99), (-14, -107), -3)
    brow(h, (17, -108), (42, -100), -3)
    mouth_wavy(h, 3, -53, 30, 2.4)
    sweat(h, 52, -98, 1.3)


def expr_grinning(h, b, look):
    eye_happy(h, -22, -86, 10)
    eye_happy(h, 30, -88, 10)
    mouth_grin_teeth(h, 3, -68, 82, 24)


def expr_in_love(h, b, look):
    heart(h, -22, -87, 14)
    heart(h, 30, -89, 14)
    h.fill(ell(-42, -64, 9, 5), BLUSH)
    h.fill(ell(50, -66, 9, 5), BLUSH)
    mouth_smile(h, (-16, -56), (20, -57), 9)


EXPRS = {
    "neutral": (expr_neutral, None), "smug": (expr_smug, None), "shocked": (expr_shocked, "up"),
    "excited": (expr_excited, None), "furious": (expr_furious, "red"), "sad": (expr_sad, "droop"),
    "determined": (expr_determined, None), "joy_tears": (expr_joy, None), "dizzy": (expr_dizzy, None),
    "nervous": (expr_nervous, None), "grinning": (expr_grinning, None), "in_love": (expr_in_love, None),
}


def _hair_points(poly, swing, mode):
    q = poly.copy()
    v = q - FC
    r = np.linalg.norm(v, axis=1)
    if mode == "up":   # hair stands on end: tips pushed out, more at the top
        up = np.clip(-v[:, 1] / FR, 0, 1)
        q = FC + v * (1 + 0.16 * np.clip((r - FR * 0.9) / FR, 0, 1)[:, None] * (0.5 + up[:, None]))
    if mode == "droop":
        q[:, 1] += 6 * np.clip((r - FR * 0.95) / FR, 0, 1)
    if swing:
        v = q - FC
        a = swing * np.clip((np.linalg.norm(v, axis=1) - FR * 0.6) / (FR * 0.8), 0, 1) ** 2
        ca, sa = np.cos(a), np.sin(a)
        q = FC + np.stack((v[:, 0] * ca - v[:, 1] * sa, v[:, 0] * sa + v[:, 1] * ca), 1)
    return q


def draw_head(cv, at, angle, sx, sy, expr="neutral", blink=0.0, swing=0.0, look=(0, 0)):
    fn, mode = EXPRS[expr]
    h = Head(cv, at, angle, sx, sy)
    face = ell(FC[0], FC[1], FR, FR, 72)
    h.fill(face, RED_FACE if mode == "red" else WHITE)
    h.line(face, 4.4, closed=True)
    fn(h, blink, look)
    hair_col = RED_HAIR if mode == "red" else HAIR
    polys = [_hair_points(p, swing, mode) for p in HAIR_POLYS]
    for p in polys:
        h.fill(p, hair_col)
    # Strands: dark brush lines running out toward the spike tips
    tips = _hair_points(TIPS, swing, mode)
    for tip in tips:
        v = tip - FC
        r = np.linalg.norm(v)
        a = FC + v * max(0.66, (FR + 8) / r)
        if r > FR + 20:
            h.taper([a, a + (tip - a) * 0.5, a + (tip - a) * 0.85], 2.6, 1.0, HAIR_DK)
    for p in polys:
        h.line(p, 3.6, closed=True)
