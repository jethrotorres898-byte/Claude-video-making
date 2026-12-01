# Paints a flat 2D watercolor frame in code: washes first, then thousands of brush strokes, then hand-style ink.
# The character's body follows the proportions of the creator's own picture (projects/flytrap-live/shots/09.jpg).
# Run: python paint2d.py <out.png>
import math
import random
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

W, H, S = 1125, 2000, 2
FW, FH = W * S, H * S
random.seed(5)
INK = (50, 40, 34)


def noise(scale, octaves=4, seed=0):
    r = np.random.default_rng(seed)
    total, amp, s = np.zeros((FH, FW), np.float32), 1.0, scale
    for _ in range(octaves):
        small = r.random((max(2, int(FH / s) + 2), max(2, int(FW / s) + 2)), np.float32)
        total += amp * cv2.resize(small, (FW, FH), interpolation=cv2.INTER_CUBIC)
        amp, s = amp * 0.5, max(s / 2, 1)
    return (total - total.mean()) / total.std()


BLOOM, FINE, TOOTH = noise(360, 4, 1), noise(70, 3, 2), noise(5, 2, 3)
canvas = np.full((FH, FW, 3), 0.97, np.float32) * np.array([1, 0.985, 0.94], np.float32)


def spline(pts, closed=False, n=14):
    p = [np.array(q[:2], float) for q in pts]
    p = [p[-1]] + p + [p[0], p[1]] if closed else [p[0]] + p + [p[-1]]
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-2])
    return np.array(out)


def mask_of(pts):
    im = Image.new("L", (FW, FH), 0)
    ImageDraw.Draw(im).polygon([(float(x) * S, float(y) * S) for x, y in pts], fill=255)
    return np.asarray(im, np.float32) / 255


def lay(mask, col, a=0.92, mottle=0.1, wet=0.16):
    """One transparent wash: mottled pigment, with colour gathering at its drying edge."""
    ys, xs = np.nonzero(mask > 0.002)
    if len(ys) == 0:
        return
    pad = 40
    y0, y1, x0, x1 = max(ys.min() - pad, 0), min(ys.max() + pad, FH), max(xs.min() - pad, 0), min(xs.max() + pad, FW)
    m = cv2.GaussianBlur(mask[y0:y1, x0:x1], (0, 0), 1.3)
    edge = np.clip(m - cv2.GaussianBlur(m, (0, 0), 11), 0, 1)
    tone = 1 + mottle * (BLOOM[y0:y1, x0:x1] * 0.7 + FINE[y0:y1, x0:x1] * 0.5) - wet * edge * 2
    field = np.array(col, np.float32) / 255 * tone[..., None]
    alpha = (m * a)[..., None]
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - alpha) + field * alpha


def wash(pts, col, **kw):
    lay(mask_of(pts), col, **kw)


class Strokes:
    """A batch of tapered brush strokes composited together."""

    def __init__(self):
        self.im = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def blade(self, pts, width, col, taper=(0.75, 0.0)):
        p = spline(pts, n=6) if len(pts) > 2 else np.array(pts, float)
        if len(p) < 2:
            return
        t = np.gradient(p, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
        n = np.stack((-t[:, 1], t[:, 0]), 1)
        f = np.linspace(0, 1, len(p))
        w = (np.minimum(f * 6, 1) * (taper[0] + (1 - taper[0]) * np.sin(f * np.pi)) * (1 - f) ** 0.6 + taper[1])[:, None] * width / 2
        poly = np.vstack((p + n * w, (p - n * w)[::-1])) * S
        self.d.polygon([tuple(q) for q in poly], fill=tuple(col) + (255,))

    def dab(self, x, y, r, col):
        rx, ry = r * S * random.uniform(0.8, 1.2), r * S * random.uniform(0.6, 1)
        self.d.ellipse((x * S - rx, y * S - ry, x * S + rx, y * S + ry), fill=tuple(col) + (255,))

    def commit(self, a=0.9, mottle=0.07):
        arr = np.asarray(self.im, np.float32) / 255
        alpha = arr[..., 3:] * a
        tone = 1 + mottle * FINE[..., None] + 0.04 * TOOTH[..., None]
        canvas[:] = canvas * (1 - alpha) + arr[..., :3] * tone * alpha


def jit(col, k=14):
    d = random.randint(-k, k)
    return tuple(int(np.clip(c + d + random.randint(-k // 3, k // 3), 0, 255)) for c in col)


def inkline(batch, pts, width=2.6, closed=False):
    """Ink with a gentle hand wobble and varying pressure."""
    p = spline(pts, closed)
    p = p + np.cumsum(np.random.default_rng(len(p)).normal(0, 0.05, p.shape), 0) * 0.5
    n = np.stack((-np.gradient(p[:, 1]), np.gradient(p[:, 0])), 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    press = 0.72 + 0.28 * np.sin(np.linspace(0, 7, len(p)) + len(p))
    if not closed:
        press = press * np.clip(np.minimum(np.linspace(0, 1, len(p)), np.linspace(1, 0, len(p))) * 14, 0.25, 1)
    off = (width / 2 * press)[:, None] * n
    poly = np.vstack((p + off, (p - off)[::-1])) * S
    batch.d.polygon([tuple(q) for q in poly], fill=INK + (255,))


# ---- Sky
yy = np.linspace(0, 1, FH, dtype=np.float32)
t = np.clip(yy / 0.33, 0, 1)[:, None, None]
sky = np.array([176, 208, 214], np.float32) / 255 * (1 - t) + np.array([246, 238, 214], np.float32) / 255 * t
sky = sky * np.ones((FH, FW, 1), np.float32) * (1 + 0.012 * BLOOM[..., None])
canvas[:] = sky
for cx, cy, rx, ry in [(1000, 372, 130, 22), (950, 356, 62, 22), (1050, 346, 62, 20)]:
    wash(spline([(cx - rx, cy + ry), (cx - rx * 0.5, cy - ry), (cx, cy - ry * 1.3), (cx + rx * 0.5, cy - ry * 0.8), (cx + rx, cy + ry)], True), (250, 246, 234), a=0.55, mottle=0.02, wet=0.02)

# ---- Far hill
hill = spline([(650, 560), (760, 515), (900, 472), (985, 490), (1125, 490), (1125, 700), (650, 700)], True)
wash(hill, (158, 182, 150), a=0.85)
wash(spline([(760, 580), (900, 500), (1000, 540), (960, 590), (840, 610)], True), (214, 190, 128), a=0.3, wet=0)
wash(spline([(800, 640), (880, 570), (1125, 560), (1125, 690), (800, 690)], True), (130, 170, 150), a=0.3, wet=0)
# Distant forest wash, so the trunks stand against trees rather than bare sky
wash(spline([(0, 400), (120, 330), (300, 410), (460, 400), (600, 500), (720, 590), (760, 680), (0, 680)], True), (128, 170, 150), a=0.72, wet=0.04)

# ---- Pines: feathery boughs of needle strokes hanging from a thin trunk


def pine(batch, x, base, top, spread, dark, light, trunk=(120, 70, 50), lean=0.0):
    h = base - top
    tw = max(1.5, h * 0.016)
    batch.blade([(x, base), (x + lean * h, top + h * 0.08)], tw * 2.2, trunk, taper=(1, 0.25))
    # Irregular boughs: uneven gaps and lengths, each a clump of short needles, shaded under and lit on top
    y = top + h * 0.02
    while y < top + h * 0.8:
        f = (y - top) / (h * 0.8)
        for side in (-1, 1):
            reach = spread * (0.1 + 0.9 * f ** 0.85) * random.uniform(0.55, 1.1)
            cx = x + lean * (base - y) + random.uniform(-1, 1)
            batch.blade([(cx, y), (cx + side * reach * 0.6, y + reach * 0.1), (cx + side * reach, y + reach * 0.26)], max(4, reach * 0.3), jit(dark, 8), taper=(0.9, 0.05))
            for _ in range(random.randint(7, 10)):
                u = random.uniform(0.1, 1)
                px, py = cx + side * reach * u, y + reach * 0.22 * u + random.uniform(-3, 3)
                clump = max(6, reach * 0.3) * random.uniform(0.7, 1.2)
                for _ in range(int(clump * 2.4) + 6):
                    dx, dy = random.uniform(-clump, clump), random.uniform(-clump * 0.45, clump * 0.6)
                    lit = dy < 0 and (side > 0 or random.random() < 0.35)
                    col = jit(light if lit else dark, 14)
                    ln = random.uniform(3, 8) * (0.5 + spread / 110)
                    batch.blade([(px + dx, py + dy), (px + dx + side * ln * 0.7, py + dy + ln)], random.uniform(1.5, 3.2), col)
        y += max(4, h * 0.022) * random.uniform(0.7, 1.3)


far = Strokes()
for x, base, top in [(735, 672, 540), (800, 680, 600), (905, 670, 560), (945, 668, 525), (1010, 672, 548), (1062, 674, 515), (1105, 672, 560), (760, 680, 620), (985, 680, 600)]:
    pine(far, x, base, top, (base - top) * 0.3, (92, 146, 136), (150, 186, 152), trunk=(120, 118, 100))
far.commit(0.72)

back = Strokes()
for x, base, top in [(85, 660, 250), (130, 650, 300), (250, 650, 320), (350, 650, 340), (440, 660, 330), (540, 655, 420), (585, 650, 450), (690, 660, 470), (20, 660, 300)]:
    pine(back, x, base, top, (base - top) * 0.25, (84, 140, 124), (136, 176, 132), trunk=(112, 88, 72))
back.commit(0.82)
near_pines = Strokes()
for x, base, top in [(45, 650, 195), (185, 685, 135), (300, 680, 212), (400, 680, 225), (495, 682, 310), (628, 682, 368), (560, 675, 415)]:
    pine(near_pines, x, base, top, (base - top) * 0.21, (52, 112, 96), (132, 170, 96))
near_pines.commit(0.96)

# ---- Meadow
wash([(0, 650), (1125, 672), (1125, 1400), (0, 1400)], (222, 214, 158), a=0.97, mottle=0.06)
for _ in range(34):
    cx, cy, rx, ry = random.uniform(0, W), random.uniform(680, 1260), random.uniform(40, 190), random.uniform(7, 34)
    wash(spline([(cx - rx, cy), (cx, cy - ry), (cx + rx, cy), (cx, cy + ry)], True), random.choice([(150, 170, 90), (206, 164, 92), (120, 150, 82), (228, 204, 142)]), a=0.5, mottle=0.14, wet=0.08)
shrub = Strokes()
for _ in range(1800):
    x = random.uniform(0, 760)
    y = random.gauss(672, 11)
    shrub.dab(x, y, random.uniform(2.5, 6.5), jit(random.choice([(112, 146, 94), (88, 130, 96), (150, 170, 104)]), 12))
shrub.commit(0.8)

# Pools
for pool in ([(760, 930), (880, 915), (1040, 940), (1000, 975), (850, 985)], [(0, 1290), (90, 1300), (170, 1330), (70, 1350), (0, 1345)]):
    wash(spline(pool, True), (206, 222, 214), a=0.95, mottle=0.05, wet=0.3)

# ---- Boardwalk
# Near edge and far edge, given as pairs so every plank keeps a natural perspective angle
EDGES = [((560, 712), (560, 702)), ((450, 718), (450, 706)), ((378, 735), (385, 722)), ((395, 752), (400, 738)), ((462, 770), (470, 755)), ((632, 786), (640, 768)), ((745, 800), (760, 782)), ((770, 822), (808, 800)), ((690, 850), (705, 822)), ((520, 880), (540, 838)), ((310, 890 + 25), (480, 850)), ((190, 955), (420, 905)), ((130, 1000), (375, 950)), ((97, 1035), (400, 985)), ((165, 1095), (480, 1040)), ((240, 1155), (580, 1090)), ((340, 1228), (700, 1150)), ((440, 1292), (860, 1190)), ((530, 1348), (1030, 1215)), ((670, 1442), (1125, 1290)), ((860, 1562), (1200, 1420)), ((1000, 1672), (1300, 1530)), ((1125, 1762), (1400, 1640))]
edge_a, edge_b = spline([e[0] for e in EDGES], n=30), spline([e[1] for e in EDGES], n=30)
cl = (edge_a + edge_b) / 2
wid = np.linalg.norm(edge_a - edge_b, axis=1) / 2
deck_poly = np.vstack((edge_a, edge_b[::-1]))
deck = mask_of(deck_poly)


def on_deck(x, y, pad=0):
    ix, iy = int(np.clip(x * S, 0, FW - 1)), int(np.clip(y * S, 0, FH - 1))
    return deck[iy, ix] > 0.5


# Grass behind and around the deck: tufts grow with nearness
tufts = Strokes()
for _ in range(3400):
    y = 690 + 620 * random.random() ** 1.25
    x = random.uniform(-20, W + 20)
    if on_deck(x, y) or on_deck(x, y + 12):
        continue
    near = (y - 680) / 620
    h = 10 + 95 * near ** 1.4 * random.uniform(0.6, 1.2)
    col = random.choice([(198, 150, 76), (214, 172, 96), (172, 136, 70), (136, 150, 76)])
    for _ in range(int(5 + 18 * near)):
        ang = random.gauss(0, 0.33)
        bx = x + random.uniform(-h * 0.3, h * 0.3)
        tx, ty = bx + math.sin(ang) * h, y - math.cos(ang) * h * random.uniform(0.7, 1.1)
        tufts.blade([(bx, y), ((bx + tx) / 2 - math.sin(ang) * h * 0.1, (y + ty) / 2), (tx, ty)], 1.3 + 3 * near, jit(col, 18))
tufts.commit(0.92)

# Dark water and earth under the deck in the foreground
wash(spline([(0, 1290), (240, 1270), (560, 1400), (900, 1560), (1125, 1720), (1125, 2000), (0, 2000)], True), (112, 128, 70), a=0.92, mottle=0.14, wet=0.02)
wash(spline([(560, 1480), (850, 1560), (1125, 1760), (1125, 1920), (840, 1760), (640, 1600)], True), (42, 50, 38), a=0.92, mottle=0.12)
wash(spline([(430, 2000), (560, 1860), (690, 1780), (800, 1760), (700, 1860), (640, 2000)], True), (70, 84, 96), a=0.9, mottle=0.16)
glint = Strokes()
for _ in range(50):
    x, y = random.uniform(490, 760), random.uniform(1785, 1980)
    glint.blade([(x, y), (x + random.uniform(10, 34), y - random.uniform(0, 4))], random.uniform(1.5, 3.5), random.choice([(190, 206, 216), (150, 140, 170)]))
glint.commit(0.7)

# Deck: side beam, posts, then every plank is its own wash with grain and an inked edge
below = edge_a
drop = (wid / 300 * 30 + 2)[:, None] * np.array([[0.1, 1.0]])
beam = np.vstack((below, (below + drop)[::-1]))
start = 0
wash(beam, (92, 72, 58), a=0.97, mottle=0.12)
for bx, by in [(620, 1430), (880, 1600), (1050, 1730)]:
    wash([(bx, by), (bx + 34, by + 8), (bx + 30, by + 150), (bx - 4, by + 140)], (58, 46, 38), a=0.95)

planks = []
i = 0
while i < len(cl) - 2:
    step = max(1, int(max(wid[i] * 0.24, 3) / max(np.linalg.norm(cl[min(i + 1, len(cl) - 1)] - cl[i]), 0.01)))
    j = min(i + step, len(cl) - 1)
    planks.append((i, j))
    i = j
grain, lines = Strokes(), Strokes()
PLANK = [(206, 186, 158), (222, 204, 176), (190, 170, 146), (214, 198, 172), (178, 160, 140), (230, 214, 188)]
for i, j in planks:
    ov = random.uniform(-0.05, 0.05) * wid[i]
    a0, b0, a1, b1 = edge_a[i], edge_b[i], edge_a[j], edge_b[j]
    u = (b0 - a0) / max(np.linalg.norm(b0 - a0), 1)
    quad = [a0 + u * ov, b0 + u * ov, b1 + u * ov, a1 + u * ov]
    wash(quad, random.choice(PLANK), a=0.98, mottle=0.12, wet=0.12 if wid[i] > 40 else 0.03)
    th = np.linalg.norm(a1 - a0)
    if wid[i] > 45:
        for _ in range(int(wid[i] / 22)):
            f, g, e = random.uniform(0.05, 0.95), random.random(), random.uniform(0.12, 0.45)
            p = a0 + (b0 - a0) * f + (a1 - a0) * g
            q = p + (b0 - a0) * e
            tone = jit((132, 110, 88), 16) if random.random() < 0.75 else (240, 228, 208)
            grain.blade([p, (p + q) / 2 + np.random.normal(0, 0.6, 2), q], random.uniform(0.9, 2.1), tone, taper=(0.8, 0.02))
    w_ink = np.clip(wid[i] / 110, 0.5, 2.6)
    inkline(lines, [a1 + u * ov, (a1 + b1) / 2 + np.random.normal(0, 0.7, 2), b1 + u * ov], w_ink * 1.25)
    inkline(lines, [a0 + u * ov, a1 + u * ov], w_ink)
    inkline(lines, [b0 + u * ov, b1 + u * ov], w_ink)
grain.commit(0.7, 0.02)
# Soft cast shadow where the character crouches
shadow = spline([(650, 1390), (760, 1350), (960, 1400), (1000, 1470), (900, 1500), (740, 1470)], True)
wash(shadow, (92, 84, 110), a=0.34, mottle=0.05, wet=0.02)
lines.commit(0.92, 0)

# ---- Mossy mounds: dark base, then stippled light that follows each mound
MOUNDS = [(90, 1490, 190, 90), (560, 1600, 150, 110), (690, 1660, 120, 90), (130, 1660, 190, 120), (420, 1720, 200, 110), (280, 1820, 210, 110), (610, 1720, 140, 90), (70, 1880, 180, 120), (850, 1880, 170, 100), (750, 1950, 180, 70), (470, 1950, 170, 60), (300, 1520, 160, 60)]
for cx, cy, rx, ry in MOUNDS:
    wash(spline([(cx - rx, cy + ry * 0.7), (cx - rx * 0.7, cy - ry * 0.55), (cx, cy - ry), (cx + rx * 0.75, cy - ry * 0.5), (cx + rx, cy + ry * 0.7), (cx, cy + ry)], True), (70, 90, 42), a=0.97, mottle=0.14, wet=0.3)
    moss = Strokes()
    for _ in range(int(rx * ry * 0.28)):
        a, r = random.uniform(0, math.tau), math.sqrt(random.random())
        x, y = cx + r * math.cos(a) * rx, cy + r * math.sin(a) * ry
        lit = np.clip(0.55 - (y - cy) / ry * 0.75 - (x - cx) / rx * 0.2 + random.uniform(-0.28, 0.28), 0, 1)
        if lit > 0.74:
            col = random.choice([(172, 170, 96), (150, 156, 78), (190, 180, 112)])
        elif lit > 0.42:
            col = random.choice([(114, 130, 60), (98, 120, 58), (128, 136, 64)])
        else:
            col = random.choice([(60, 78, 42), (46, 62, 40), (76, 86, 46)])
        if random.random() < 0.35:
            a2 = random.uniform(0, math.tau)
            moss.blade([(x, y), (x + math.cos(a2) * 7, y + math.sin(a2) * 7)], 2.2, jit(col, 10))
        else:
            moss.dab(x, y, random.uniform(1.0, 2.9), jit(col, 10))
    moss.commit(0.96, 0.04)
small = Strokes()
for _ in range(900):
    x, y = random.uniform(0, 860), random.uniform(1360, 2000)
    if on_deck(x, y):
        continue
    small.blade([(x, y), (x + random.uniform(-7, 7), y - random.uniform(6, 20))], random.uniform(1.4, 3.2), jit(random.choice([(110, 146, 66), (150, 170, 80), (78, 118, 62)]), 12))
small.commit(0.82)

# ---- Venus flytrap: broad petioles ending in toothed traps
ink_plant = Strokes()


def petiole(base, tip, wd, tone=(142, 172, 72)):
    bx, by = base
    tx, ty = tip
    dx, dy = tx - bx, ty - by
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln, dx / ln
    mid = (bx + dx * 0.55, by + dy * 0.55)
    leaf = [(bx, by), (mid[0] + nx * wd, mid[1] + ny * wd), (tx + nx * wd * 0.15, ty + ny * wd * 0.15), (tx - nx * wd * 0.15, ty - ny * wd * 0.15), (mid[0] - nx * wd, mid[1] - ny * wd)]
    p = spline(leaf, True)
    wash(p, tone, a=0.98, mottle=0.12, wet=0.28)
    inkline(ink_plant, leaf + [leaf[0]], 1.9)
    inkline(ink_plant, [(bx + dx * 0.08, by + dy * 0.08), (bx + dx * 0.5 + nx * 2, by + dy * 0.5 + ny * 2), (tx, ty)], 1.0)
    wash(spline([(bx, by), (bx + dx * 0.35 + nx * wd * 0.5, by + dy * 0.35 + ny * wd * 0.5), (bx + dx * 0.4 - nx * wd * 0.5, by + dy * 0.4 - ny * wd * 0.5)], True), (170, 110, 80), a=0.45)


def trap(x, y, r, ang, opening, inner=(172, 72, 58)):
    """Two lobes hinged on a midrib; inner red shows on the open side, teeth radiate from the rim."""
    c, s = math.cos(ang), math.sin(ang)

    def tr(u, v):
        return x + (u * c - v * s) * r, y + (u * s + v * c) * r

    teeth = Strokes()
    for side, op in ((-1, opening), (1, 1.0)):
        bulge = lambda u: side * (0.1 + op * 0.8 * max(0.0, math.sin((u + 1) / 2 * math.pi)) ** 0.7)
        rim = [(u, bulge(u)) for u in np.linspace(-1, 1, 9)]
        lobe = [tr(*q) for q in rim] + [tr(1, 0), tr(0, side * 0.02), tr(-1, 0)]
        wash(spline(lobe, True), (150, 176, 74) if side == 1 else (168, 186, 86), a=0.99, mottle=0.1, wet=0.25)
        if side == -1 or opening > 0.6:
            wash(spline([tr(u * 0.7, v * 0.55) for u, v in rim] + [tr(0.6, 0), tr(-0.6, 0)], True), inner, a=0.62 if side == -1 else 0.3, mottle=0.2, wet=0.04)
        for u in np.linspace(-1, 1, 25):
            v = bulge(u)
            a0 = tr(u, v)
            a1 = tr(u * 1.42, v * 1.15 + side * 0.62 + random.uniform(-0.05, 0.05))
            teeth.blade([a0, a1], max(2.2, r * 0.075), (104, 62, 36) if random.random() < 0.55 else (150, 124, 52), taper=(1, 0))
        inkline(ink_plant, lobe[:9], 1.8)
    teeth.commit(0.98, 0)
    inkline(ink_plant, [tr(-1, 0), tr(0, 0), tr(1, 0)], 1.6)


BASE = (378, 1592)
TRAPS = [(312, 1312, 62, 1.7, 0.45), (452, 1312, 64, 1.15, 1.0), (222, 1398, 54, 3.5, 0.75), (516, 1420, 52, 5.9, 0.85), (208, 1508, 46, 3.4, 0.6), (540, 1508, 50, 6.25, 0.8), (262, 1612, 42, 2.8, 0.55), (528, 1610, 46, 0.6, 0.65)]
for tx, ty, r, ang, op in sorted(TRAPS, key=lambda t: t[1]):
    dx, dy = tx - BASE[0], ty - BASE[1]
    d = math.hypot(dx, dy)
    petiole(BASE, (tx - dx / d * r * 0.72, ty - dy / d * r * 0.72), 13 + d * 0.02)
    trap(tx, ty, r, ang, op)
for tip in [(380, 1405), (352, 1450), (410, 1450)]:
    petiole(BASE, tip, 13, (168, 186, 86))
ink_plant.commit(0.92, 0)


# ---- Character, in the coordinates of a crop of the reference picture
def C(pts):
    return [((x + 438) / 1.024, (y + 819) / 1.024) for x, y in pts]


SHAPES = {
    "pack": [(342, 262), (375, 232), (432, 218), (492, 248), (528, 292), (578, 350), (574, 395), (548, 438), (514, 410), (470, 332), (402, 282), (358, 285)],
    "far_leg": [(205, 472), (228, 430), (275, 426), (302, 482), (345, 566), (322, 586), (262, 535)],
    "near_leg": [(285, 462), (344, 470), (468, 505), (514, 520), (484, 552), (420, 556), (464, 604), (416, 626), (332, 562), (280, 502)],
    "far_shoe": [(248, 606), (286, 578), (350, 586), (376, 610), (312, 626), (262, 626)],
    "near_shoe": [(344, 656), (400, 628), (462, 603), (478, 640), (442, 672), (372, 686), (346, 676)],
    "torso": [(262, 348), (345, 298), (400, 285), (472, 340), (528, 442), (532, 490), (520, 513), (470, 505), (400, 470), (330, 440), (275, 412)],
    "arm_front": [(250, 350), (210, 382), (165, 412), (130, 442), (146, 482), (202, 456), (278, 412)],
    "hand_front": [(150, 440), (124, 396), (100, 362), (86, 348), (77, 354), (84, 372), (60, 380), (55, 394), (72, 402), (68, 420), (88, 436), (118, 447), (140, 450)],
    "arm_near": [(382, 286), (440, 320), (476, 400), (472, 456), (420, 466), (344, 472), (336, 434), (392, 420), (412, 402), (372, 350)],
    "hand_near": [(342, 424), (292, 420), (272, 446), (286, 480), (344, 464)],
    "neck": [(252, 346), (300, 334), (345, 290), (353, 262), (358, 304), (340, 346), (300, 364), (264, 362)],
    "strap": [(366, 272), (352, 340), (392, 402), (520, 432), (522, 410), (408, 378), (378, 330), (392, 278)],
    "head": [(220 + 125 * math.cos(a), 222 + 127 * math.sin(a)) for a in np.linspace(0, math.tau, 24, endpoint=False)],
}
sil = np.zeros((FH, FW), np.float32)
for pts in SHAPES.values():
    sil = np.maximum(sil, mask_of(spline(C(pts), True)))
# White paper line around the figure, as if the painter left it unpainted
halo = cv2.dilate(sil, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
lay(halo, (252, 248, 238), a=0.96, mottle=0.0, wet=0.0)

FILL = {"pack": (120, 164, 86), "far_leg": (112, 80, 54), "near_leg": (138, 100, 66), "far_shoe": (244, 240, 230), "near_shoe": (248, 244, 234), "torso": (126, 164, 184), "arm_front": (132, 170, 190), "hand_front": (252, 248, 240), "arm_near": (122, 160, 182), "hand_near": (252, 248, 240), "neck": (116, 154, 176), "strap": (108, 154, 80), "head": (252, 249, 241)}
ORDER = ["pack", "far_shoe", "far_leg", "near_shoe", "near_leg", "torso", "arm_front", "hand_front", "strap", "arm_near", "hand_near", "neck", "head"]
DETAILS = {
    "pack": [[(432, 258), (500, 322), (540, 390)], [(466, 248), (524, 310), (566, 365)], [(476, 300), (510, 346)]],
    "near_leg": [[(420, 556), (390, 548), (344, 516)]],
    "torso": [[(470, 505), (480, 496), (528, 490)]],
    "arm_front": [[(130, 442), (146, 482)], [(138, 437), (154, 478)], [(150, 432), (166, 472)]],
    "hand_front": [[(84, 372), (108, 386), (124, 396)], [(72, 402), (96, 400), (114, 410)], [(68, 420), (90, 418), (106, 428)]],
    "arm_near": [[(338, 430), (356, 472)], [(345, 428), (364, 470)], [(322, 436), (338, 470)], [(444, 330), (456, 372), (470, 410)], [(376, 340), (398, 380)]],
    "hand_near": [[(292, 436), (306, 452), (302, 470)], [(312, 428), (326, 448), (322, 466)]],
    "neck": [[(290, 345), (300, 356)], [(320, 322), (336, 340)], [(275, 342), (278, 360)], [(342, 296), (352, 322)]],
}
for name in ORDER:
    pts = spline(C(SHAPES[name]), True)
    wash(pts, FILL[name], a=1.0, mottle=0.0 if name in ("head", "hand_front", "hand_near") else 0.13, wet=0.0 if name == "head" else 0.2)
    if name in ("torso", "arm_front", "arm_near", "neck"):
        knit = Strokes()
        region = mask_of(pts)
        ys, xs = np.nonzero(region)
        for _ in range(len(ys) // 900):
            k = random.randrange(len(ys))
            x, y = xs[k] / S, ys[k] / S
            knit.blade([(x, y), (x + random.uniform(-1, 1), y + random.uniform(2, 5))], 1.5, jit((74, 108, 132), 14))
        knit.im.putalpha(Image.fromarray(np.minimum(np.asarray(knit.im.getchannel("A")), (region * 255).astype(np.uint8))))
        knit.commit(0.6, 0)
    if name == "torso":
        wash(spline(C([(440, 390), (520, 450), (528, 505), (450, 498), (400, 468)]), True), (74, 104, 140), a=0.32, mottle=0.1, wet=0.02)
    if name == "pack":
        wash(spline(C([(470, 332), (548, 372), (574, 395), (548, 438), (514, 410)]), True), (66, 112, 66), a=0.5, wet=0.05)
    if name == "near_leg":
        wash(spline(C([(330, 560), (420, 556), (484, 552), (514, 520), (470, 530), (380, 530)]), True), (76, 52, 44), a=0.38, wet=0.02)
    if name in ("head",):
        shade = cv2.GaussianBlur(mask_of(spline(C([(345, 222), (330, 290), (270, 335), (205, 348), (270, 300), (305, 240)]), True)), (0, 0), 26) * mask_of(pts)
        lay(shade, (196, 192, 214), a=0.3, mottle=0.03, wet=0.0)
    # Ink each shape before the next is painted over it, so nearer shapes cover the lines behind them
    ink = Strokes()
    inkline(ink, C(SHAPES[name]) + C(SHAPES[name])[:1], 3.8 if name != "strap" else 2.8)
    for seg in DETAILS.get(name, []):
        inkline(ink, C(seg), 2.1)
    ink.commit(0.97, 0)

ink = Strokes()
# Face: small dot eyes looking down at the plant, a soft brow and mouth
for ex, ey, rx, ry in [(140, 298, 7, 9), (204, 292, 7.5, 10)]:
    (cx, cy), = C([(ex, ey)])
    ink.d.ellipse(((cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S), fill=INK + (255,))
inkline(ink, C([(113, 268), (120, 254), (131, 262)]), 2.3)
inkline(ink, C([(183, 258), (192, 249), (205, 253)]), 2.3)
inkline(ink, C([(170, 328), (180, 334), (192, 327)]), 2.2)
ink.commit(0.97, 0)

# ---- Foreground blades in front of everything
fg = Strokes()
BLADES = [(30, 2000, -30, 1560), (60, 2000, 160, 1580), (110, 2000, 40, 1640), (150, 2000, 260, 1660), (190, 2000, 370, 1740), (10, 2000, 90, 1720), (20, 1980, -70, 1690), (210, 2000, 140, 1830),
          (950, 2000, 880, 1570), (985, 2000, 1000, 1480), (1020, 2000, 1110, 1450), (1060, 2000, 960, 1640), (1100, 2000, 1125, 1630), (1085, 2000, 1040, 1540), (1000, 2000, 1110, 1680)]
for x0, y0, x1, y1 in BLADES:
    mid = ((x0 + x1) / 2 + random.uniform(-16, 16), (y0 + y1) / 2 + 40)
    wd = random.uniform(12, 20)
    col = random.choice([(186, 152, 76), (146, 150, 74), (112, 136, 66), (200, 168, 92)])
    fg.blade([(x0, y0), mid, (x1, y1)], wd, col, taper=(0.9, 0))
    inkline(fg, [(x0 - wd * 0.28, y0), (mid[0] - wd * 0.3, mid[1]), (x1, y1)], 1.5)
    inkline(fg, [(x0 + wd * 0.28, y0), (mid[0] + wd * 0.3, mid[1]), (x1, y1)], 1.5)
for x, base, n, spread in [(90, 1270, 70, 170), (40, 1290, 40, 130), (1070, 1240, 70, 140), (1120, 1260, 30, 110)]:
    for _ in range(n):
        ang = random.gauss(0, 0.32)
        h = random.uniform(120, spread * 1.5)
        bx = x + random.uniform(-65, 65)
        tx, ty = bx + math.sin(ang) * h, base - math.cos(ang) * h
        fg.blade([(bx, base), ((bx + tx) / 2 - math.sin(ang) * h * 0.12, (base + ty) / 2), (tx, ty)], random.uniform(2, 4.5), jit(random.choice([(200, 150, 76), (216, 176, 100), (166, 122, 62)]), 16))
fg.commit(0.97, 0.03)

# ---- Paper: granulation, bloom, lifted darks, faint warm pass
img = cv2.resize(canvas, (W, H), interpolation=cv2.INTER_AREA)
tooth = cv2.resize(TOOTH, (W, H), interpolation=cv2.INTER_AREA)
bloom = cv2.resize(BLOOM, (W, H), interpolation=cv2.INTER_AREA)
img = np.clip(img, 0.003, 1) ** (1 + 0.035 * tooth + 0.012 * bloom)[..., None]
img = 0.035 + img * 0.965
Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(sys.argv[1])
