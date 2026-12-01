# Style frame for "The plant with spider venom": Jax in a warm greenhouse, proudly holding a potted gympie-gympie.
# The greenhouse is laid out in 3D (camera eye height 1, looking down the aisle) and projected, so every frame,
# shelf and floor tile converges correctly; everything is then painted with lib/handpaint.py.
# Run: python hero.py <out.png>
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "lib"))
sys.path.insert(0, str(HERE))
import handpaint as hp  # noqa: E402
import paintman as pm  # noqa: E402
import plants as pl  # noqa: E402
import pose_hero as ph  # noqa: E402

W, H = 1080, 1920
F, VPX, VPY = 1500.0, 540.0, 1000.0
WOOD = {"base": hp.rgb("#a8703f"), "shade": hp.rgb("#6d4426"), "light": hp.rgb("#d9a066"), "ink": hp.rgb("#3e2616")}
FRAME = {"base": hp.rgb("#ece0c4"), "shade": hp.rgb("#a8916f"), "light": hp.rgb("#fff8e4"), "ink": hp.rgb("#3a2a1e")}
GYMPIE = {"base": hp.rgb("#6fa048"), "light": hp.rgb("#b8d66e"), "shade": hp.rgb("#3b6a36"), "ink": hp.rgb("#1d3a21"), "vein": hp.rgb("#d3e6a0")}


def P(X, Y, Z):
    return np.array([VPX + F * X / Z, VPY + F * (1 - Y) / Z])


def PS(*pts):
    return np.array([P(*p) for p in pts])


def lw(Z, k=0.012):
    """Line weight for something at depth Z (thinner with distance)."""
    return max(1.3, F * k / Z * 0.45)


def grain(L, quad, pal, n=3, seed=0):
    """Painted wood grain: a few long, faint strokes along a board face's longest side, gently wavy."""
    q = np.asarray(quad, np.float64)
    a, b, c, d = q
    if np.linalg.norm(b - a) + np.linalg.norm(c - d) < np.linalg.norm(d - a) + np.linalg.norm(c - b):
        a, b, c, d = b, c, d, a  # make a-b / d-c the long sides
    length = (np.linalg.norm(b - a) + np.linalg.norm(c - d)) / 2
    width = (np.linalg.norm(d - a) + np.linalg.norm(c - b)) / 2
    if length < 30 or width < 5:
        return
    r = np.random.default_rng(seed)
    for k in range(n):
        f = (k + 0.5 + r.uniform(-0.25, 0.25)) / n
        p0, p1 = a + (d - a) * f, b + (c - b) * f
        nrm = (d - a) / max(np.linalg.norm(d - a), 1e-6)
        u = np.linspace(r.uniform(0.04, 0.2), r.uniform(0.6, 0.96), 12)[:, None]
        wave = np.sin(u * r.uniform(6, 11) + r.uniform(0, 6)) * width * 0.06
        pts = p0 + (p1 - p0) * u + nrm * wave
        hp.stroke(L, pts, max(0.8, width * 0.05), pal["shade"], opacity=0.32, taper=0.35)


def box(L, x0, x1, y0, y1, z0, z1, pal, faces=("top", "front", "near"), ink_k=1.0, tex=0.07):
    """A board or post as a 3D box; paints the faces the camera can see, with painted grain on the wide faces."""
    zc = (z0 + z1) / 2
    w = lw(zc) * ink_k
    xa = x1 if (x0 + x1) / 2 < 0 else x0  # the face toward the aisle
    seed = int(abs(x0 * 13 + y0 * 7 + z0 * 3) * 100) % 9973
    if "top" in faces and y1 < 1:
        f = PS((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1))
        hp.paint(L, f, pal["base"], pal["shade"], pal["light"], shade_amt=0.12, tex=tex, ink=pal["ink"], ink_w=w)
        grain(L, f, pal, 3, seed)
    if "bottom" in faces and y0 > 1:
        hp.paint(L, PS((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), hp.darker(pal["base"], 0.62), tex=tex, ink=pal["ink"], ink_w=w)
    if "front" in faces:
        f = PS((xa, y0, z0), (xa, y1, z0), (xa, y1, z1), (xa, y0, z1))
        hp.paint(L, f, hp.darker(pal["base"], 0.85), pal["shade"], pal["light"], shade_amt=0.1, light_amt=0.05, tex=tex, ink=pal["ink"], ink_w=w)
        grain(L, f, pal, 2, seed + 1)
    if "near" in faces:
        f = PS((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))
        hp.paint(L, f, pal["base"], pal["shade"], pal["light"], shade_amt=0.14, light_amt=0.06, tex=tex, ink=pal["ink"], ink_w=w)
        grain(L, f, pal, 2, seed + 2)


def bar(L, a, b, width, pal, ink_w):
    """A frame bar between two screen points."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
    n = np.array([-d[1], d[0]]) * width / 2
    hp.paint(L, np.array([a + n, b + n, b - n, a - n]), pal["base"], pal["shade"], pal["light"], shade_amt=0.25, light_amt=0.15, tex=0.05, ink=pal["ink"], ink_w=ink_w)


# ---------- outside, seen through the glass ----------
def outside(cv):
    L = cv.layer(blur=2.4, brush=0.5)
    sky = np.zeros((cv.H, cv.W, 3), np.float32)
    y = np.linspace(0, 1, cv.H)[:, None, None]
    top, mid, low = hp.rgb("#78b0e6"), hp.rgb("#d3e6f1"), hp.rgb("#e9dcbf")
    t1 = np.clip(y / 0.48, 0, 1)
    t2 = np.clip((y - 0.48) / 0.12, 0, 1)
    sky[:] = (top * (1 - t1) + mid * t1) * (1 - t2) + low * t2
    L.rgb[:] = sky
    L.a[:] = 1
    # Broad, slightly slanted brush strokes across the sky, as painted
    hp.brush_over(L, hp.rrect(-10, -10, W + 10, 1100, 0), 0.5, 120, angle=-0.08, seed=2)
    hp.soft(L, hp.ellipse(960, 470, 380, 340), hp.rgb("#ffe7b0"), 50, 0.9)
    hp.soft(L, hp.ellipse(960, 470, 130, 120), hp.rgb("#fffae6"), 18, 0.95)
    cloud = hp.rgb("#fffaf2")
    for cx, cy, s in ((700, 150, 1.15), (250, 70, 0.9), (60, 330, 0.75), (520, 380, 0.6)):
        # Puffy cumulus: a flat base and a row of round bumps, lit from the upper right
        bumps = [(-1.0, 0.1, 0.42), (-0.55, -0.25, 0.55), (0.0, -0.42, 0.62), (0.55, -0.22, 0.5), (0.95, 0.08, 0.38)]
        parts = [hp.ellipse(cx + bx * 160 * s, cy + by * 160 * s, br * 160 * s, br * 160 * s, 40) for bx, by, br in bumps]
        parts.append(hp.rrect(cx - 1.25 * 160 * s, cy - 0.05 * 160 * s, cx + 1.25 * 160 * s, cy + 0.34 * 160 * s, 0.17 * 160 * s))
        blob = hp.union_outline(parts, res=1.0, smooth=1.5)
        hp.paint(L, blob, cloud, hp.rgb("#d5dfea"), hp.rgb("#fff3d6"), shade_amt=0.22, light_amt=0.06, tex=0.025, ink=hp.rgb("#a9b6c4"), ink_w=2.4)
    # Trees beyond the glass: soft painted crowns, lighter and bluer with distance
    r = np.random.default_rng(4)
    for row, (y0, s, base) in enumerate(((620, 1.3, "#9fb79a"), (740, 1.3, "#86a682"), (860, 1.4, "#6f9667"), (970, 1.6, "#5b8656"))):
        for i in range(10):
            cx = -60 + i * 125 + r.uniform(-30, 30)
            cy = y0 + r.uniform(-40, 40)
            rr = 70 * s * r.uniform(0.8, 1.2)
            crown = hp.catmull([(cx + rr * math.cos(a) * (1 + 0.15 * math.sin(3 * a + i)), cy + rr * 0.8 * math.sin(a) * (1 + 0.12 * math.cos(4 * a))) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)], n=6)
            c = hp.rgb(base)
            hp.paint(L, crown, c, hp.darker(c, 0.7), hp.lighter(c, 0.35), shade_amt=0.22, light_amt=0.08, tex=0.08, ink=hp.darker(c, 0.55), ink_w=2.2)
    hedge = hp.rgb("#557a45")
    hp.paint(L, hp.catmull([(-20, 1040), (200, 1010), (420, 1030), (640, 1005), (860, 1030), (1100, 1010), (1100, 1200), (-20, 1200)], n=6), hedge, hp.darker(hedge, 0.7), hp.lighter(hedge, 0.3), tex=0.08)


# ---------- greenhouse structure ----------
def structure(cv):
    L = cv.layer(blur=1.2, brush=0.4)
    # Glass: a faint warm sheen over everything outside, with a few diagonal reflections
    hp.soft(L, hp.rrect(-10, -10, W + 10, 1240, 0), hp.rgb("#fff0d0"), 1, 0.04)
    for x0 in (330, 640, 70, 900, 480):
        hp.soft(L, np.array([(x0, 120), (x0 + 110, 120), (x0 + 10, 1060), (x0 - 100, 1060)]), hp.rgb("#fffaf0"), 8, 0.06)
    fw = FRAME
    # Roof: rafters and purlins converging down the greenhouse, and the ridge
    for Z in (4.2, 5.4, 6.8, 8.3, 10.0):
        a, b, c = P(-1.8, 3.2, Z), P(0, 4.3, Z), P(1.8, 3.2, Z)
        width = F * 0.12 / Z
        bar(L, a, b, width, fw, lw(Z) * 1.15)
        bar(L, b, c, width, fw, lw(Z) * 1.15)
    for X, Y in ((-0.9, 3.75), (0.9, 3.75)):
        bar(L, P(X, Y, 3.6), P(X, Y, 10), F * 0.09 / 6, fw, lw(6) * 1.15)
    bar(L, P(0, 4.3, 3.0), P(0, 4.3, 10), F * 0.14 / 7, fw, lw(6) * 1.15)
    # Side walls: posts, transom, eave and the plank kick wall
    for sgn in (-1, 1):
        X = 1.8 * sgn
        hp.paint(L, PS((X, 0, 3.5), (X, 0.6, 3.5), (X, 0.6, 10), (X, 0, 10)), WOOD["base"], WOOD["shade"], WOOD["light"], shade_amt=0.15, tex=0.08, ink=WOOD["ink"], ink_w=2.5)
        for Yb in (0.2, 0.4):
            hp.stroke(L, PS((X, Yb, 3.5), (X, Yb, 10)), 1.6, WOOD["ink"], opacity=0.7)
        bar(L, P(X, 2.0, 3.5), P(X, 2.0, 10), F * 0.1 / 6, fw, lw(6) * 1.15)
        bar(L, P(X, 3.2, 3.0), P(X, 3.2, 10), F * 0.14 / 6, fw, lw(6) * 1.15)
        for Z in (4.2, 5.4, 6.8, 8.3):
            bar(L, P(X, 0.6, Z), P(X, 3.2, Z), F * 0.12 / Z, fw, lw(Z) * 1.15)
    # Back wall: kick wall, posts, transom, gable
    hp.paint(L, PS((-1.8, 0, 10), (1.8, 0, 10), (1.8, 0.6, 10), (-1.8, 0.6, 10)), WOOD["base"], WOOD["shade"], WOOD["light"], shade_amt=0.1, tex=0.08, ink=WOOD["ink"], ink_w=2.2)
    for Yb in (0.2, 0.4):
        hp.stroke(L, PS((-1.8, Yb, 10), (1.8, Yb, 10)), 1.8, WOOD["ink"], opacity=0.8)
    for X in (-1.8, -0.9, 0.0, 0.9, 1.8):
        bar(L, P(X, 0.6, 10), P(X, 3.2, 10), F * 0.1 / 10, fw, lw(10) * 1.15)
    bar(L, P(-1.8, 2.0, 10), P(1.8, 2.0, 10), F * 0.09 / 10, fw, lw(10) * 1.15)
    bar(L, P(-1.8, 3.2, 10), P(1.8, 3.2, 10), F * 0.12 / 10, fw, lw(10) * 1.15)
    bar(L, P(0, 3.2, 10), P(0, 4.3, 10), F * 0.1 / 10, fw, lw(10) * 1.15)


# ---------- floor ----------
def floor(cv):
    L = cv.layer(blur=0.5, brush=0.5)
    tile, grout = hp.rgb("#a25e3c"), hp.rgb("#5a3324")
    hp.paint(L, np.array([(-10, P(0, 0, 10)[1]), (W + 10, P(0, 0, 10)[1]), (W + 10, H + 10), (-10, H + 10)]), grout, tex=0.02)
    r = np.random.default_rng(9)
    zs = [10.0]
    while zs[-1] > 1.1:
        zs.append(zs[-1] - 0.36 * zs[-1] / 4.2)
    for j in range(len(zs) - 1):
        z0, z1 = zs[j], zs[j + 1]
        for i in range(-24, 25):
            x0, x1 = i * 0.36, (i + 1) * 0.36
            q = PS((x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1))
            if q[:, 0].max() < -20 or q[:, 0].min() > W + 20:
                continue
            gap = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]]) * (0.4 + 0.8 / z1)
            c = tile * r.uniform(0.93, 1.06)
            hp.paint(L, q + gap * (1, -0.4), c, hp.darker(c, 0.86), hp.lighter(c, 0.12), tex=0.04, shade_amt=0.08, light_amt=0.05, form=0.06)
            if r.random() < 0.18 and z1 < 6:
                # A soft painted scuff or a worn, lighter patch on some tiles
                ctr = q.mean(axis=0)
                tw = abs(q[1, 0] - q[0, 0])
                hp.soft(L, hp.ellipse(ctr[0] + r.uniform(-0.2, 0.2) * tw, ctr[1], tw * r.uniform(0.12, 0.3), tw * 0.06, 16), hp.lighter(c, 0.2), 1.5, 0.25)
    # Sunlight through the side glass, cut by the shadows of the frame
    sun = hp.rgb("#ffd59c")
    for (Z0, Z1, X0, X1, k) in ((8.5, 6.8, -0.6, 0.9, 0.3), (6.2, 4.6, -1.0, 0.7, 0.34), (4.2, 3.0, -1.3, 0.5, 0.38), (2.7, 1.9, -1.5, 0.3, 0.38)):
        patch = PS((X0, 0, Z0), (X1, 0, Z0), (X1 - 0.35, 0, Z1), (X0 - 0.35, 0, Z1))
        hp.soft(L, patch, sun, 4, k)
        for f in (0.5,):
            a = PS((X0 + (X1 - X0) * f, 0, Z0), (X0 - 0.35 + (X1 - X0) * f, 0, Z1))
            hp.stroke(L, a, F * 0.05 / ((Z0 + Z1) / 2), hp.rgb("#7a4636"), opacity=0.35)
    # Shade pooled under the shelving and the bench
    hp.soft(L, PS((-1.8, 0, 9.6), (-1.05, 0, 9.6), (-1.05, 0, 4.2), (-1.8, 0, 4.2)), hp.rgb("#2e1a14"), 10, 0.55)
    hp.soft(L, PS((1.8, 0, 9.5), (1.05, 0, 9.5), (1.05, 0, 3.5), (1.8, 0, 3.5)), hp.rgb("#2e1a14"), 10, 0.55)
    # Darker toward the frame's bottom corners
    hp.soft(L, hp.ellipse(-120, 1950, 600, 420), hp.rgb("#3a2420"), 70, 0.5)
    hp.soft(L, hp.ellipse(1200, 1950, 600, 420), hp.rgb("#3a2420"), 70, 0.45)
    return L


# ---------- plants and furniture ----------
def back_plants(cv):
    L = cv.layer(blur=2.0, brush=0.5)
    box(L, -1.6, 1.6, 0.0, 0.72, 9.3, 9.8, WOOD, faces=("top", "near"))
    r = np.random.default_rng(12)
    for X in np.linspace(-1.4, 1.4, 9):
        b = P(X, 0.72, 9.5)
        s = F * 0.11 / 9.5
        soil = pl.pot(L, b[0], b[1] - 2.0 * s, b[1], 2.0 * s, 1.5 * s, ink_w=1.6)
        kind = r.choice(["oval", "round", "lance"])
        pl.bush(L, np.array(soil), 2.4 * s, n=6, kind=kind, seed=int(X * 10 + 50), ink_w=1.4)
    # Tall corner plants
    for X, seed in ((-1.45, 3), (1.5, 7)):
        base = P(X, 0.0, 9.4)
        for i, a in enumerate((-2.0, -1.65, -1.3, -1.05)):
            ang = a if X < 0 else -math.pi - a
            pl.monstera(L, base, 170 + 25 * (i % 2), ang, seed=seed + i, ink_w=2.2)
    return L


def left_shelf(cv):
    L = cv.layer(blur=1.2, brush=0.5)
    for Z in (9.5, 6.9, 4.3):
        box(L, -1.8, -1.74, 0, 1.55, Z, Z + 0.06, WOOD, faces=("near", "front"))
    for Y in (0.45, 0.95):
        box(L, -1.8, -1.2, Y - 0.05, Y, 4.3, 9.6, WOOD, faces=("top", "front", "near"))
    r = np.random.default_rng(21)
    for Y in (1.45, 0.95, 0.45):
        if Y == 0.95:
            # The top shelf is above eye level, so its board is drawn over the bases of the pots standing on it
            box(L, -1.8, -1.2, 1.40, 1.45, 4.3, 9.6, WOOD, faces=("bottom", "front", "near"))
        for k, Z in enumerate((9.0, 8.0, 7.0, 6.0, 5.0)):
            b = P(-1.5 + r.uniform(-0.05, 0.05), Y, Z)
            s = F * 0.13 / Z
            soil = pl.pot(L, b[0], b[1] - 1.7 * s, b[1], 1.9 * s, 1.4 * s, ink_w=lw(Z, 0.02))
            soil = np.array(soil)
            pick = (k + int(Y * 10)) % 4
            if Y > 1 and k % 2 == 0:
                pl.trailing(L, soil, [soil, soil + (s * 0.6, s * 1.5), soil + (s * 0.2, s * 3.5), soil + (s * 0.8, s * 5.5)], 0.9 * s, seed=k + 3, ink_w=lw(Z, 0.014))
            elif pick == 0:
                pl.fern(L, soil, 2.6 * s, n=6, seed=k + 9, ink_w=lw(Z, 0.012))
            elif pick == 1:
                pl.bush(L, soil, 2.2 * s, n=7, kind="oval", seed=k + 5, ink_w=lw(Z, 0.014))
            elif pick == 2:
                pl.bush(L, soil, 2.6 * s, n=5, kind="sword", seed=k + 7, ink_w=lw(Z, 0.014), spread=0.45, curl=0.02, aspect=0.22)
            else:
                pl.bush(L, soil, 1.9 * s, n=8, kind="round", seed=k + 11, ink_w=lw(Z, 0.014), aspect=0.85)
    for Z in (6.96, 4.36):
        box(L, -1.26, -1.2, 0, 1.55, Z - 0.06, Z, WOOD, faces=("near", "front"))
    return L


def right_bench(cv):
    L = cv.layer(blur=1.0, brush=0.5)
    # Wall shelf above the bench, seen from below: its pots first, then the board over their bases
    for k, Z in enumerate((9.0, 8.0, 7.0, 6.0, 5.2)):
        b = P(1.62, 1.6, Z)
        s = F * 0.1 / Z
        soil = np.array(pl.pot(L, b[0], b[1] - 1.7 * s, b[1], 1.8 * s, 1.35 * s, ink_w=lw(Z, 0.02)))
        if k % 2:
            pl.trailing(L, soil, [soil, soil + (-s * 0.5, s * 1.5), soil + (-s * 0.1, s * 3.2), soil + (-s * 0.6, s * 5.0)], 0.85 * s, seed=k + 31, ink_w=lw(Z, 0.014))
        else:
            pl.bush(L, soil, 2.0 * s, n=6, kind="oval", seed=k + 40, ink_w=lw(Z, 0.014))
    box(L, 1.45, 1.8, 1.55, 1.6, 4.8, 9.6, WOOD, faces=("bottom", "front", "near"))
    # The potting bench
    for Z in (9.4, 6.5):
        box(L, 1.74, 1.8, 0, 0.8, Z, Z + 0.06, WOOD, faces=("near",))
    box(L, 1.15, 1.8, 0.74, 0.8, 3.6, 9.5, WOOD, faces=("top", "front", "near"))
    for Z in (6.5, 3.66):
        box(L, 1.15, 1.21, 0, 0.74, Z - 0.06, Z, WOOD, faces=("near", "front"))
    r = np.random.default_rng(33)
    for k, Z in enumerate((8.8, 7.6, 6.4, 5.4, 4.6)):
        b = P(1.45 + r.uniform(-0.08, 0.08), 0.8, Z)
        s = F * 0.14 / Z
        soil = np.array(pl.pot(L, b[0], b[1] - 1.6 * s, b[1], 1.9 * s, 1.4 * s, ink_w=lw(Z, 0.02)))
        if k == 1:
            pl.fern(L, soil, 2.8 * s, n=6, seed=k + 60, ink_w=lw(Z, 0.012))
        elif k == 3:
            pl.bush(L, soil, 2.8 * s, n=5, kind="sword", seed=k + 61, ink_w=lw(Z, 0.014), spread=0.4, curl=0.02, aspect=0.22)
        else:
            pl.bush(L, soil, 2.3 * s, n=7, kind=r.choice(["oval", "round"]), seed=k + 62, ink_w=lw(Z, 0.014))
    # Galvanised watering can on the bench, near the camera
    b = P(1.42, 0.8, 4.1)
    s = F * 0.16 / 4.1
    can = hp.rgb("#8fa2a8")
    body = hp.catmull([(b[0] - 1.1 * s, b[1]), (b[0] - 1.0 * s, b[1] - 1.9 * s), (b[0] + 1.0 * s, b[1] - 1.9 * s), (b[0] + 1.1 * s, b[1])], n=4)
    spout = np.array([(b[0] - 0.9 * s, b[1] - 0.6 * s), (b[0] - 2.6 * s, b[1] - 2.4 * s), (b[0] - 2.75 * s, b[1] - 2.25 * s), (b[0] - 0.95 * s, b[1] - 0.25 * s)])
    hp.paint(L, spout, can, hp.darker(can, 0.65), hp.lighter(can, 0.35), ink=WOOD["ink"], ink_w=2.6)
    hp.paint(L, body, can, hp.darker(can, 0.62), hp.lighter(can, 0.4), shade_amt=0.22, light_amt=0.08, ink=WOOD["ink"], ink_w=2.8)
    hp.stroke(L, hp.quad((b[0] - 0.6 * s, b[1] - 1.9 * s), (b[0] + 0.1 * s, b[1] - 3.1 * s), (b[0] + 0.8 * s, b[1] - 1.9 * s)), 0.18 * s, hp.darker(can, 0.7))
    for yy in (0.6, 1.3):
        hp.stroke(L, [(b[0] - 1.04 * s, b[1] - yy * s), (b[0] + 1.04 * s, b[1] - yy * s)], 1.6, hp.darker(can, 0.6))
    return L


def hanging(cv):
    L = cv.layer(blur=1.2, brush=0.5)
    for (X, Ytop, Ypot, Z, seed) in ((1.42, 3.7, 2.75, 5.0, 70), (-1.0, 3.9, 2.55, 4.5, 80)):
        top = P(X, Ytop, Z)
        b = P(X, Ypot, Z)
        s = F * 0.15 / Z
        for dx in (-0.9, 0.0, 0.9):
            hp.stroke(L, [top, (b[0] + dx * s, b[1] - 1.5 * s)], 1.6, hp.rgb("#5a4a3e"))
        soil = np.array(pl.pot(L, b[0], b[1] - 1.5 * s, b[1], 2.0 * s, 1.5 * s, ink_w=lw(Z, 0.02)))
        for k, dx in enumerate((-0.8, 0.0, 0.7)):
            p0 = soil + (dx * s, 0)
            pl.trailing(L, p0, [p0, p0 + (dx * s * 0.8, 2.5 * s), p0 + (dx * s * 0.3, 5.0 * s), p0 + (dx * s, 7.5 * s - k * s)], 0.8 * s, seed=seed + k, ink_w=lw(Z, 0.014))
        pl.bush(L, soil, 1.9 * s, n=7, kind="heart", seed=seed + 9, ink_w=lw(Z, 0.014), aspect=0.75)
    return L


def floor_props(cv):
    """Hand-painted clutter on the floor beside Jax: a stack of empty pots and a slumped soil sack with a trowel."""
    L = cv.layer(blur=0.3, brush=0.5)
    # Nested empty pots (left), each a little smaller and tilted
    b = P(-0.74, 0.0, 2.65)
    s = F * 0.13 / 2.65
    hp.soft(L, hp.ellipse(b[0] + 12, b[1] + 6, 1.3 * s, 0.25 * s), hp.rgb("#3a2224"), 4, 0.45)
    for k, (dx, lift, sc) in enumerate(((0.06, 0.8, 1.0), (0.03, 0.4, 1.0), (0.0, 0.0, 1.0))):
        cx, by = b[0] + dx * s, b[1] - lift * s
        pl.pot(L, cx, by - 1.55 * s * sc, by, 1.9 * s * sc, 1.4 * s * sc, ink_w=lw(2.65, 0.02), soil=False)
        if k == 0:
            inside = hp.ellipse(cx, by - 1.55 * s * sc + 0.16 * s, 0.84 * s * sc, 0.17 * s, 30)
            hp.paint(L, inside, hp.rgb("#6e3a24"), hp.rgb("#4a2618"), shade_amt=0.3, tex=0.08)
    # Burlap soil sack (right), slumped, with soil spilling out and a trowel stuck in
    b = P(0.78, 0.0, 2.95)
    s = F * 0.1 / 2.95
    hp.soft(L, hp.ellipse(b[0] - 20, b[1] + 8, 2.2 * s, 0.4 * s), hp.rgb("#3a2224"), 5, 0.45)
    sack = hp.catmull([(b[0] - 1.7 * s, b[1]), (b[0] - 1.9 * s, b[1] - 1.4 * s), (b[0] - 1.3 * s, b[1] - 2.7 * s), (b[0] - 0.2 * s, b[1] - 3.1 * s),
                       (b[0] + 1.0 * s, b[1] - 2.8 * s), (b[0] + 1.6 * s, b[1] - 1.5 * s), (b[0] + 1.6 * s, b[1])], n=8)
    burlap = hp.rgb("#bf9a63")
    hp.paint(L, sack, burlap, hp.darker(burlap, 0.68, 0.1), hp.lighter(burlap, 0.35), shade_amt=0.2, light_amt=0.07, tex=0.12, ink=WOOD["ink"], ink_w=lw(2.95, 0.02))
    for k in range(9):
        y = b[1] - (0.3 + 0.3 * k) * s
        hp.stroke(L, [(b[0] - 1.6 * s, y), (b[0] + 1.5 * s, y - 0.1 * s)], 1.0, hp.darker(burlap, 0.75), opacity=0.5)
    fold = hp.catmull([(b[0] - 1.3 * s, b[1] - 2.7 * s), (b[0] - 0.4 * s, b[1] - 2.35 * s), (b[0] + 1.0 * s, b[1] - 2.8 * s), (b[0] - 0.1 * s, b[1] - 3.1 * s)], n=6)
    hp.paint(L, fold, hp.darker(burlap, 0.82), hp.darker(burlap, 0.6), shade_amt=0.25, tex=0.1, ink=WOOD["ink"], ink_w=lw(2.95, 0.016))
    soil = hp.catmull([(b[0] - 0.9 * s, b[1] - 2.55 * s), (b[0] - 0.2 * s, b[1] - 3.0 * s), (b[0] + 0.7 * s, b[1] - 2.65 * s), (b[0] - 0.1 * s, b[1] - 2.45 * s)], n=6)
    hp.paint(L, soil, pl.SOIL, tex=0.15)
    spill = hp.catmull([(b[0] - 2.6 * s, b[1] + 0.1 * s), (b[0] - 2.1 * s, b[1] - 0.35 * s), (b[0] - 1.6 * s, b[1] - 0.1 * s), (b[0] - 1.9 * s, b[1] + 0.2 * s)], n=6)
    hp.paint(L, spill, pl.SOIL, tex=0.15, ink=hp.rgb("#2a1a12"), ink_w=1.4)
    tip, grip = (b[0] + 0.1 * s, b[1] - 2.75 * s), (b[0] + 0.9 * s, b[1] - 4.6 * s)
    hp.stroke(L, [tip, grip], 0.55 * s + 3, WOOD["ink"])
    hp.stroke(L, [(tip[0] + (grip[0] - tip[0]) * 0.45, tip[1] + (grip[1] - tip[1]) * 0.45), grip], 0.55 * s, hp.rgb("#c9955c"))
    hp.stroke(L, [tip, (tip[0] + (grip[0] - tip[0]) * 0.45, tip[1] + (grip[1] - tip[1]) * 0.45)], 0.55 * s, hp.rgb("#aeb8bd"))
    return L


def haze(cv):
    L = cv.layer()
    hp.soft(L, hp.rrect(-10, -10, W + 10, H + 10, 0), hp.rgb("#f2c48c"), 1, 0.0)
    for (cx, cy, rx, ry, k) in ((-80, 300, 420, 700, 0.35), (1160, 300, 420, 700, 0.18), (540, -150, 900, 300, 0.25), (-60, 1300, 300, 500, 0.3)):
        hp.soft(L, hp.ellipse(cx, cy, rx, ry), hp.rgb("#3b2218"), 80, k)
    return L


def rays(cv):
    L = cv.layer(mode="add")
    warm = hp.rgb("#ffd79c")
    for (x0, x1, x2, x3, k) in ((900, 1120, 260, -20, 0.07), (760, 880, 520, 300, 0.055), (1080, 1260, 700, 520, 0.05)):
        hp.soft(L, np.array([(x0, 0), (x1, 0), (x2, 1920), (x3, 1920)]), warm, 28, k)
    r = np.random.default_rng(5)
    for _ in range(46):
        t = r.uniform(0.15, 0.85)
        x = 1000 - t * 760 + r.uniform(-140, 80)
        y = t * 1700 + r.uniform(-60, 60)
        hp.soft(L, hp.ellipse(x, y, r.uniform(1.5, 3.2), r.uniform(1.5, 3.2), 10), hp.rgb("#fff1cc"), 0.8, r.uniform(0.3, 0.7))
    return L


# ---------- Jax and the gympie-gympie ----------
def tag_image(lines, w, h, angle):
    S = hp.SS * 2
    im = Image.new("RGBA", (int(w * S) + 40, int(h * S) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x0, y0 = 20, 20
    d.rounded_rectangle((x0, y0, x0 + w * S, y0 + h * S), radius=8 * S, fill=(247, 238, 216, 255), outline=(36, 26, 25, 255), width=int(3.2 * S))
    d.rounded_rectangle((x0 + 6 * S, y0 + 6 * S, x0 + w * S - 6 * S, y0 + h * S - 6 * S), radius=5 * S, outline=(196, 48, 42, 255), width=int(2.2 * S))
    f = ImageFont.truetype(str(ROOT / "assets" / "fonts" / "Anton-Regular.ttf"), int(h * S * 0.36))
    for i, t in enumerate(lines):
        cy = y0 + h * S * (0.32 + 0.38 * i)
        d.text((x0 + w * S / 2, cy), t, font=f, fill=(196, 48, 42, 255), anchor="mm")
    im = im.rotate(-math.degrees(angle), resample=Image.BICUBIC, expand=True)
    im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def hero_plant(L):
    """The potted Venus flytrap Jax holds: big open traps facing the viewer, a shut one low on the left."""
    p = ph.POT
    soil = np.array(pl.pot(L, p["cx"], p["top"], p["bottom"], p["w_top"], p["w_bot"], ink_w=5.5))
    pl.moss(L, soil[0], soil[1] + 3, p["w_top"] * 0.45, p["w_top"] * 0.085, seed=4, ink_w=2.2)
    size = 262 * ph.K
    leaves = [(-2.45, 0.3, 0.27, "closed", -0.1), (-1.72, 0.52, 0.4, "open", -0.08), (-1.32, 0.5, 0.4, "open", 0.08), (-1.53, 0.4, 0.48, "open", 0.0)]
    pl.flytrap(L, soil + (0, -4), size, leaves, seed=7, ink_w=3.2)
    # The warning sticker on the front of the pot
    img = tag_image(["DO NOT", "TOUCH!"], 92, 52, 0.06)
    mid_y = p["top"] + (p["bottom"] - p["top"]) * 0.5
    hp.image(L, img, p["cx"] + 16 - img.shape[1] / (2 * hp.SS), mid_y - img.shape[0] / (2 * hp.SS))


def jax(cv):
    L = cv.layer(finish_tex=0.35, brush=0.4)
    # Cast shadow on the floor, long and soft toward the camera and right
    feet = np.array(ph.FEET)
    hp.soft(L, np.array([feet + (-120, -12), feet + (120, -10), feet + (-150, 120), feet + (-420, 110)]), hp.rgb("#3a2024"), 10, 0.5)
    hp.soft(L, hp.ellipse(feet[0], feet[1] + 6, 160, 24), hp.rgb("#3a2224"), 5, 0.45)
    pm.draw(L, ph.pose(), ph.LOOK, {"before_hands": hero_plant})
    return L


# ---------- foreground ----------
def foreground(cv):
    L = cv.layer(blur=3.2, brush=0.5)
    dark = {"base": hp.rgb("#2f5a33"), "light": hp.rgb("#5f8f45"), "shade": hp.rgb("#1c3a22"), "ink": hp.rgb("#11241a"), "vein": hp.rgb("#5f8f4a")}
    pl.bush(L, np.array([-30.0, 2010.0]), 330, n=6, kind="oval", seed=91, pal=dark, ink_w=6, spread=0.75, up=-1.15, curl=0.12, aspect=0.48)
    soil = np.array(pl.pot(L, 1010, 1790, 1990, 300, 230, ink_w=8))
    pl.fern(L, soil, 260, n=7, seed=93, ink_w=4.5)
    pl.trailing(L, (30, -20), [(30, -20), (90, 160), (40, 330), (110, 520)], 70, seed=94, ink_w=4, pal=dark)
    return L


def main(out):
    cv = hp.Canvas(W, H, seed=11, light=(0.55, -0.83))
    outside(cv)
    structure(cv)
    floor(cv)
    back_plants(cv)
    left_shelf(cv)
    right_bench(cv)
    hanging(cv)
    floor_props(cv)
    haze(cv)
    rays(cv)
    jax(cv)
    foreground(cv)
    hp.finish(cv, bg="#e8c99a", out_path=out, bloom=0.1, sat=1.18, gamma=1.18)


if __name__ == "__main__":
    main(sys.argv[1])
