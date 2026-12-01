"""Painted plants and pots for lib/handpaint.py, in the style of the creator's plant references.

Leaves are pointed ovals, hearts, lances, rounds or split monstera leaves. Each is outlined in dark green, painted
with a lit side and a shaded side, a pale midrib and a few veins, and can carry saw-tooth edges and fine stinging
hairs (the gympie-gympie). Pots are terracotta with a rim band, a painted shade side and a rim highlight.
"""
import math

import numpy as np

import handpaint as hp

GREEN = {"base": hp.rgb("#5c9440"), "light": hp.rgb("#a8cc60"), "shade": hp.rgb("#2f5a33"), "ink": hp.rgb("#1d3a21"), "vein": hp.rgb("#b9d68a")}
TERRACOTTA = hp.rgb("#c8703c")
POT_INK = hp.rgb("#3e2216")
SOIL = hp.rgb("#4a3022")


def _profile(kind, u):
    """Half-width (as a fraction of the leaf's width) at position u (0 = base, 1 = tip)."""
    u = np.clip(u, 0, 1)
    if kind == "oval":
        return 0.5 * np.sin(np.pi * u) ** 0.8 * (1 - 0.25 * u)
    if kind == "lance":
        return 0.5 * np.sin(np.pi * u) ** 0.6 * (1 - u) ** 0.35
    if kind == "round":
        return 0.5 * np.sin(np.pi * u) ** 0.55
    if kind == "sword":
        return 0.5 * np.clip(1 - u ** 3, 0, 1) ** 0.5 * (0.85 + 0.15 * np.sin(u * 3))
    return 0.5 * np.sin(np.pi * u) ** 0.8


def leaf_outline(kind, length, width, serrate=0, teeth=14, seed=0):
    """Closed outline in local coordinates: base at (0, 0), tip at (length, 0)."""
    if kind == "heart":
        ctrl = [(0.0, 0.0), (-0.07, 0.15), (-0.06, 0.33), (0.06, 0.46), (0.24, 0.5), (0.46, 0.42), (0.68, 0.26), (0.86, 0.1), (1.0, 0.0)]
        right = hp.catmull(ctrl, closed=False, n=10)
        right = right[:-1]
        pts = np.vstack((right, (right[::-1] * (1, -1))[:-1]))
        pts[:, 0] *= length
        pts[:, 1] *= width
    else:
        u = np.linspace(0, 1, 60)
        w = _profile(kind, u) * width
        right = np.stack((u * length, w), 1)
        left = right[::-1] * (1, -1)
        pts = np.vstack((right[1:-1], left[1:-1]))
    if serrate > 0:
        p = hp.resample(pts, max(length, width) / 160, closed=True)[:-1]
        t = np.gradient(p, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
        n = np.stack((t[:, 1], -t[:, 0]), 1)
        # Normals point outward for both sides (outline runs base -> tip -> base)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        period = s[-1] / (2 * teeth)
        saw = (s / period) % 1.0
        amp = serrate * width * (saw ** 1.6) * np.clip(p[:, 0] / (0.12 * length), 0, 1)
        pts = p + n * amp[:, None]
    return pts


def place(local, base, ang, curl=0.0, length=1.0):
    """Bends a local outline along a curving midrib, rotates it and moves it to `base`."""
    q = np.asarray(local, np.float64).copy()
    if curl:
        u = q[:, 0] / max(length, 1e-6)
        q[:, 1] += curl * length * u ** 2
    return hp.rot(q, ang) + base


def leaf(L, base, ang, length, width, kind="oval", pal=None, curl=0.0, serrate=0.0, teeth=14, veins=3, ink_w=3.0,
         hairs=0.0, jitter=0.0, seed=0, shade_amt=0.22):
    pal = dict(GREEN if pal is None else pal)
    if jitter:
        r = np.random.default_rng(seed)
        k = 1 + r.uniform(-jitter, jitter)
        pal = {key: np.clip(v * k, 0, 1) for key, v in pal.items()}
    local = leaf_outline(kind, length, width, serrate, teeth, seed)
    poly = place(local, base, ang, curl, length)
    hp.paint(L, poly, pal["base"], pal["shade"], pal["light"], shade_amt=shade_amt, light_amt=0.07, tex=0.06, ink=pal["ink"], ink_w=ink_w, ink_var=0.2)
    # Midrib and veins
    mid_local = np.stack((np.linspace(0.02, 0.9, 30) * length, np.zeros(30)), 1)
    mid = place(mid_local, base, ang, curl, length)
    hp.stroke(L, mid, max(ink_w * 0.55, 0.8), pal["vein"], taper=0.3, opacity=0.85)
    prof = (lambda u: 0.47 if kind == "heart" else _profile(kind, u))
    for i in range(veins):
        u0 = 0.18 + 0.62 * (i + 0.5) / max(veins, 1)
        for side in (-1, 1):
            hw = (0.5 * math.sin(math.pi * min(u0 + 0.08, 1.0)) ** 0.8 if kind == "heart" else prof(u0 + 0.12)) * width
            v = np.array([(u0 * length, 0), ((u0 + 0.08) * length, side * hw * 0.45), ((u0 + 0.14) * length, side * hw * 0.82)])
            hp.stroke(L, place(hp.quad(*v, 10), base, ang, curl, length), max(ink_w * 0.32, 0.6), pal["vein"], taper=0.35, opacity=0.7)
    if hairs > 0:
        stinging_hairs(L, local, base, ang, curl, length, width, hairs, seed)
    return poly


def stinging_hairs(L, local, base, ang, curl, length, width, density, seed):
    """Fine pale hairs: a fuzz along the edge and short bristles scattered over the blade."""
    r = np.random.default_rng(seed + 101)
    edge = hp.resample(local, max(length, width) / 70, closed=True)
    t = np.gradient(edge, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    n = np.stack((t[:, 1], -t[:, 0]), 1)
    hair = hp.rgb("#f1f5e2")
    hl = 0.035 * max(length, width)
    for p, nv in zip(edge[:: max(1, int(2 / density))], n[:: max(1, int(2 / density))]):
        tip = p + nv * hl * r.uniform(0.5, 1.2) + r.normal(0, 0.15, 2) * hl
        seg = place(np.array([p, tip]), base, ang, curl, length)
        hp.stroke(L, seg, 0.9, hair, opacity=0.85, step=1.0)
    for _ in range(int(60 * density)):
        u = r.uniform(0.08, 0.9)
        hw = 0.42 * width * math.sin(math.pi * u) ** 0.7
        v = r.uniform(-hw, hw)
        p = np.array([u * length, v])
        d = np.array([math.cos(r.uniform(-0.6, 0.6)), math.sin(r.uniform(-0.6, 0.6))]) * hl * 0.6
        seg = place(np.array([p, p + d]), base, ang, curl, length)
        hp.stroke(L, seg, 0.8, hair, opacity=0.55, step=1.0)


def stem(L, pts, width=4.0, col="#4f7a34", ink=None, opacity=1.0):
    col = hp.rgb(col) if isinstance(col, str) else col
    path = hp.catmull(pts, closed=False, n=10) if len(pts) > 2 else np.asarray(pts, float)
    hp.stroke(L, path, width + 2.2, GREEN["ink"] if ink is None else ink, opacity=opacity)
    hp.stroke(L, path, width, col, opacity=opacity)


def pot(L, cx, top, bottom, w_top, w_bot, col=None, ink_w=4.0, rim=0.25, soil=True, shade_amt=0.22):
    """A terracotta pot; returns the soil centre (where stems go)."""
    col = TERRACOTTA if col is None else col
    rim_h = (bottom - top) * rim
    body = hp.catmull([(cx - w_top / 2 * 0.96, top + rim_h * 0.7), (cx + w_top / 2 * 0.96, top + rim_h * 0.7), (cx + w_bot / 2 * 1.02, bottom - (bottom - top) * 0.06),
                       (cx + w_bot / 2 * 0.9, bottom), (cx - w_bot / 2 * 0.9, bottom), (cx - w_bot / 2 * 1.02, bottom - (bottom - top) * 0.06)], n=5)
    hp.paint(L, body, col, hp.darker(col, 0.66, 0.1), hp.lighter(col, 0.38), shade_amt=shade_amt, light_amt=0.07, tex=0.08, ink=POT_INK, ink_w=ink_w)
    if soil:
        so = hp.ellipse(cx, top + rim_h * 0.2, w_top / 2 * 0.92, rim_h * 0.42, 40)
        hp.paint(L, so, SOIL, tex=0.12)
    band = hp.rrect(cx - w_top / 2 * 1.06, top, cx + w_top / 2 * 1.06, top + rim_h, rim_h * 0.3)
    hp.paint(L, band, hp.lighter(col, 0.08), hp.darker(col, 0.7, 0.1), hp.lighter(col, 0.45), shade_amt=0.25, light_amt=0.12, tex=0.08, ink=POT_INK, ink_w=ink_w)
    return (cx, top + rim_h * 0.15)


def bush(L, origin, size, n=7, kind="oval", seed=0, pal=None, ink_w=2.6, spread=1.0, up=-math.pi / 2, curl=0.15, hairs=0.0, serrate=0.0, aspect=0.5):
    """A clump of leaves on short stems radiating from `origin`."""
    r = np.random.default_rng(seed)
    angs = np.linspace(up - 1.25 * spread, up + 1.25 * spread, n) + r.normal(0, 0.12, n)
    order = np.argsort(-np.abs(angs - up))  # outer leaves first, centre leaves on top
    for i in order:
        a = angs[i]
        ln = size * r.uniform(0.75, 1.05) * (1 - 0.15 * abs(a - up))
        st = origin + np.array([math.cos(a), math.sin(a)]) * ln * 0.18
        stem(L, [origin, st], max(ink_w * 0.9, 1.5))
        leaf(L, st, a, ln, ln * aspect * r.uniform(0.85, 1.1), kind, pal, curl=curl * (1 if a > up else -1), ink_w=ink_w, jitter=0.12, seed=seed * 31 + i, hairs=hairs, serrate=serrate)


def trailing(L, start, path, leaf_size, pal=None, ink_w=2.2, seed=0, every=0.55):
    """A trailing vine (pothos): a thin stem along `path` with heart leaves alternating along it."""
    r = np.random.default_rng(seed)
    p = hp.catmull(path, closed=False, n=12)
    stem(L, p, max(ink_w * 0.7, 1.2), "#5d7f36")
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    k = 0
    pos = leaf_size * 0.4
    while pos < s[-1]:
        i = int(np.searchsorted(s, pos))
        i = min(i, len(p) - 2)
        d = p[i + 1] - p[i]
        a = math.atan2(d[1], d[0]) + (0.9 if k % 2 else -0.9) + r.normal(0, 0.2)
        ln = leaf_size * r.uniform(0.75, 1.1)
        leaf(L, p[i], a, ln, ln * 0.72, "heart", pal, curl=0.08 * (1 if k % 2 else -1), veins=1, ink_w=ink_w, jitter=0.1, seed=seed * 17 + k)
        pos += leaf_size * every * r.uniform(0.8, 1.2)
        k += 1


def fern(L, origin, size, n=7, seed=0, ink_w=2.0, up=-math.pi / 2, spread=1.2):
    """Arching fronds of small pinnae."""
    r = np.random.default_rng(seed)
    pal = {"base": hp.rgb("#5f9a3e"), "light": hp.rgb("#a9d061"), "shade": hp.rgb("#2f5c2f"), "ink": hp.rgb("#1d3a21"), "vein": hp.rgb("#9cc463")}
    for j, a in enumerate(np.linspace(up - spread, up + spread, n) + r.normal(0, 0.1, n)):
        ln = size * r.uniform(0.8, 1.1)
        bend = 0.55 * (1 if a > up else -1)
        rach = place(np.stack((np.linspace(0, ln, 20), bend * ln * np.linspace(0, 1, 20) ** 2 * 0.5), 1), np.asarray(origin, float), a)
        stem(L, rach, max(ink_w * 0.6, 1.0), "#4f7f33")
        for i in range(2, 18):
            p = rach[i]
            d = rach[min(i + 1, 19)] - rach[i - 1]
            base_a = math.atan2(d[1], d[0])
            pl = ln * 0.22 * (1 - i / 22)
            for side in (-1, 1):
                leaf(L, p, base_a + side * 1.0, pl, pl * 0.42, "lance", pal, veins=0, ink_w=max(ink_w * 0.6, 0.9), jitter=0.08, seed=seed + i * 3 + side)


# ---------- Venus flytrap ----------
TRAP = {"base": hp.rgb("#7cb24a"), "shade": hp.rgb("#41733a"), "light": hp.rgb("#c6de78"), "ink": hp.rgb("#1f3a1f")}
TRAP_RED = {"base": hp.rgb("#d23a3e"), "shade": hp.rgb("#8c1d2b"), "light": hp.rgb("#f48466")}
TOOTH = hp.rgb("#d6e48e")
TOOTH_INK = hp.rgb("#2c4a24")
# One lobe of an open trap, in trap units (base of the trap at the origin, trap height 1, opening upward, left lobe).
# The lobes splay outward, so their inner rims open into a V between them, as in the creator's flytrap picture.
# The lobes are rounded cupped shells, widest low down, that touch along the lower half; their toothed rims run
# from the outer top corners down into a V in the middle, like the creator's flytrap picture.
_LOBE = [(0.0, 0.0), (-0.2, -0.03), (-0.42, -0.14), (-0.58, -0.32), (-0.64, -0.55), (-0.6, -0.76), (-0.5, -0.92), (-0.4, -0.97),
         (-0.3, -0.9), (-0.18, -0.75), (-0.08, -0.6), (-0.02, -0.5), (-0.005, -0.3), (0.0, -0.12)]
_FACE = [(-0.05, -0.12), (-0.2, -0.12), (-0.4, -0.24), (-0.52, -0.42), (-0.55, -0.6), (-0.5, -0.77), (-0.42, -0.86), (-0.32, -0.83),
         (-0.2, -0.69), (-0.1, -0.56), (-0.05, -0.42)]
_LOBE_C = np.array([-0.3, -0.5])


def _frame(pts, base, ang, scale):
    """Trap units -> screen: scale, then turn local 'up' toward direction `ang`, then move to `base`."""
    return hp.rot(np.asarray(pts, np.float64) * scale, ang + math.pi / 2) + np.asarray(base, np.float64)


def _tooth(L, root, direction, length, width, ink_w, curve=0.0):
    d = np.asarray(direction, np.float64)
    d /= max(np.linalg.norm(d), 1e-6)
    n = np.array([-d[1], d[0]])
    root = np.asarray(root, np.float64)
    tip = root + d * length + n * curve * length
    mid = root + d * length * 0.55 + n * curve * length * 0.3
    poly = np.array([root + n * width / 2, mid + n * width * 0.22, tip, mid - n * width * 0.22, root - n * width / 2])
    hp.paint(L, poly, TOOTH, light=hp.rgb("#f2f6c0"), light_amt=0.1, tex=0.03, ink=TOOTH_INK, ink_w=ink_w, ink_var=0.1)


def trap_open(L, base, ang, size, ink_w=3.0, seed=0, teeth=12, spread=1.0):
    """An open trap seen from the front, as in the creator's flytrap picture: two splayed shells with a fleshy light
    green rim, insides that glow pink-red in the middle and fade to green at the rim, many long slender pale teeth all
    along the free rims (interleaving across the V between the lobes) and three trigger hairs on each lobe."""
    r = np.random.default_rng(seed)
    for side in (-1, 1):
        flip = np.array([-side * spread, 1.0])  # side -1 = left lobe (as defined), +1 = mirrored right lobe
        lobe = np.array(_LOBE) * flip
        face = np.array(_FACE) * flip
        centre = _LOBE_C * flip
        # Teeth along the whole free rim (outer side, over the top, down the inner rim), drawn behind the shell;
        # each one curves a little toward the trap's centre line, like eyelashes
        rim = hp.resample(hp.catmull(lobe.tolist(), closed=True, n=12), 0.01, closed=True)
        free = [p for p in rim if p[1] < -0.54 and abs(p[0]) > 0.04]
        idx = np.linspace(0, len(free) - 1, teeth + 2).astype(int)[1:-1]
        for k, i in enumerate(idx):
            p = free[i]
            out = (p - centre) / max(np.linalg.norm(p - centre), 1e-6)
            out = out * 0.62 + np.array([0, -1.0]) * 0.38
            up = min(1.0, max(0.6, -p[1] * 1.05))
            ln = 0.33 * size * up * r.uniform(0.9, 1.08)
            root = _frame([p - out * 0.03], base, ang, size)[0]
            dirv = _frame([out], (0, 0), ang, 1.0)[0]
            bend = 0.12 if p[0] * flip[0] < 0 else -0.12
            _tooth(L, root, dirv, ln, 0.05 * size, max(ink_w * 0.32, 0.6), curve=bend * side)
        shell = _frame(hp.catmull(lobe.tolist(), closed=True, n=10), base, ang, size)
        hp.paint(L, shell, hp.rgb("#a9cf6c"), hp.rgb("#5f8f42"), hp.rgb("#dcee9e"), shade_amt=0.14, light_amt=0.1, tex=0.05, ink=TRAP["ink"], ink_w=ink_w)
        # The fleshy back of the shell shows as a darker band along its outer side
        outer = [q for q in hp.catmull(lobe.tolist(), closed=True, n=10) if q[1] > -0.8 and q[0] * flip[0] < -0.14]
        if len(outer) > 3:
            band = _frame(np.array(outer) * 0.94 + centre * 0.06, base, ang, size)
            hp.stroke(L, band, 0.07 * size, hp.rgb("#7aab4c"), opacity=0.55, taper=0.3)
        # The inside: pale pink-green at the rim, glowing pink-red toward the middle, deep red down by the crease
        inner = _frame(hp.catmull(face.tolist(), closed=True, n=10), base, ang, size)
        hp.paint(L, inner, hp.rgb("#e8b49a"), tex=0.04, rag=0.4)
        mid = _frame(hp.catmull((centre + (face - centre) * 0.74 + np.array([0.07, 0.06]) * flip).tolist(), closed=True, n=10), base, ang, size)
        hp.soft(L, mid, hp.rgb("#e2646a"), 0.07 * size, 0.92)
        deep = _frame(hp.catmull([(-0.05, -0.15) * flip, (-0.22, -0.18) * flip, (-0.32, -0.36) * flip, (-0.2, -0.56) * flip, (-0.08, -0.48) * flip], closed=True, n=8), base, ang, size)
        hp.soft(L, deep, hp.rgb("#b42c3e"), 0.06 * size, 0.7)
        for v in range(7):
            a = v / 6
            p0 = _frame([np.array([-0.08 - 0.06 * a, -0.18 - 0.3 * a]) * flip], base, ang, size)[0]
            p1 = _frame([np.array([-0.4 - 0.16 * math.sin(a * 2.4), -0.3 - 0.56 * a]) * flip], base, ang, size)[0]
            hp.stroke(L, [p0, p1], max(ink_w * 0.18, 0.5), hp.rgb("#b8384a"), opacity=0.3, taper=0.4)
        for (hx, hy) in ((-0.24, -0.36), (-0.38, -0.56), (-0.26, -0.7)):
            a = _frame([np.array([hx, hy]) * flip], base, ang, size)[0]
            b = _frame([np.array([hx * 1.12, hy - 0.08]) * flip], base, ang, size)[0]
            hp.stroke(L, [a, b], max(ink_w * 0.22, 0.6), hp.rgb("#6a1a26"), opacity=0.8)
    # The midrib where the two lobes join
    hp.stroke(L, _frame([(0, -0.02), (0, -0.3)], base, ang, size), max(ink_w * 0.45, 0.8), hp.rgb("#5f8f42"), taper=0.35)


def trap_closed(L, base, ang, size, ink_w=3.0, seed=0, teeth=11, side=1, fed=0.0):
    """A shut trap from the side: a clam shape with its teeth interlocked along the seam."""
    r = np.random.default_rng(seed)
    bulge = 0.34 + 0.08 * fed
    clam = [(0.0, 0.0), (side * 0.22, -0.14), (side * bulge, -0.46), (side * 0.25, -0.84), (0.0, -1.0), (-side * 0.07, -0.55)]
    seam = hp.catmull([(side * 0.18, -0.12), (side * bulge, -0.46), (side * 0.25, -0.84), (side * 0.04, -0.99)], closed=False, n=10)
    centre = np.array([side * 0.12, -0.5])
    idx = np.linspace(1, len(seam) - 2, teeth).astype(int)
    for k, i in enumerate(idx):
        p = seam[i]
        n = (p - centre) / max(np.linalg.norm(p - centre), 1e-6)
        # Interlocked teeth: alternate ones lean up and down along the seam, like laced fingers
        d = seam[min(i + 1, len(seam) - 1)] - seam[max(i - 1, 0)]
        d /= max(np.linalg.norm(d), 1e-6)
        dirv = _frame([n + d * (0.5 if k % 2 else -0.5)], (0, 0), ang, 1.0)[0]
        _tooth(L, _frame([p - n * 0.02], base, ang, size)[0], dirv, 0.22 * size * r.uniform(0.85, 1.1), 0.05 * size, max(ink_w * 0.45, 0.8), curve=0.08 * (1 if k % 2 else -1))
    shell = _frame(hp.catmull(clam, closed=True, n=10), base, ang, size)
    hp.paint(L, shell, TRAP["base"], TRAP["shade"], TRAP["light"], shade_amt=0.2, light_amt=0.09, tex=0.05, ink=TRAP["ink"], ink_w=ink_w)
    # A blush of red showing through near the seam, the seam line, and the midrib
    blush = _frame(hp.catmull([(side * 0.1, -0.2), (side * (bulge - 0.04), -0.48), (side * 0.18, -0.82), (side * 0.06, -0.5)], closed=True, n=8), base, ang, size)
    hp.soft(L, blush, TRAP_RED["base"], 0.03 * size, 0.55)
    hp.stroke(L, _frame(seam, base, ang, size), max(ink_w * 0.7, 1.0), TRAP["ink"])
    hp.stroke(L, _frame([(-side * 0.02, -0.05), (-side * 0.04, -0.6), (0.0, -0.95)], base, ang, size), max(ink_w * 0.45, 0.8), TRAP["shade"], taper=0.3)


def petiole(L, origin, ang, length, ink_w=3.0, curl=0.0):
    """The winged leaf stalk: narrow at the base, a broad paddle, then a pinched neck under the trap. Returns
    (tip, tip direction)."""
    u = np.linspace(0, 1, 40)
    cl = np.stack((curl * u ** 2, -u), 1)
    hw = np.where(u < 0.86, 0.035 + 0.12 * np.sin(np.pi * np.clip(u / 0.86, 0, 1)) ** 1.1 * (0.6 + 0.4 * u), 0.03)
    t = np.gradient(cl, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    n = np.stack((-t[:, 1], t[:, 0]), 1)
    poly = np.vstack((cl + n * hw[:, None], (cl - n * hw[:, None])[::-1]))
    shape = _frame(poly, origin, ang, length)
    hp.paint(L, shape, TRAP["base"], TRAP["shade"], TRAP["light"], shade_amt=0.22, light_amt=0.08, tex=0.05, ink=TRAP["ink"], ink_w=ink_w)
    hp.stroke(L, _frame(cl[2:34], origin, ang, length), max(ink_w * 0.5, 0.8), TRAP["light"], taper=0.3, opacity=0.8)
    tip = _frame(cl[-1:], origin, ang, length)[0]
    d = t[-1]
    tip_ang = math.atan2(*(_frame([d], (0, 0), ang, 1.0)[0][::-1]))
    return tip, tip_ang


def moss(L, cx, cy, rx, ry, seed=0, ink_w=2.0):
    """Sphagnum moss topping a pot: a lumpy pale-green mound of tiny strokes."""
    r = np.random.default_rng(seed)
    base = hp.rgb("#8fae5a")
    mound = hp.catmull([(cx + rx * math.cos(a) * (1 + 0.06 * math.sin(5 * a + seed)), cy + ry * math.sin(a) * (1.0 if math.sin(a) > 0 else 1.6)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], n=4)
    hp.paint(L, mound, base, hp.darker(base, 0.7), hp.lighter(base, 0.4), shade_amt=0.25, tex=0.12, ink=hp.rgb("#3e5226"), ink_w=ink_w)
    for _ in range(int(rx * ry * 0.12)):
        a, d = r.uniform(0, 2 * math.pi), math.sqrt(r.uniform(0, 1))
        x, y = cx + math.cos(a) * d * rx * 0.92, cy + math.sin(a) * d * ry * (0.9 if math.sin(a) > 0 else 1.4)
        c = hp.rgb(r.choice(["#c9dc8a", "#a9c46c", "#6f8f45", "#d8d49a"]))
        ang = r.uniform(0, math.pi)
        ln = r.uniform(0.04, 0.1) * rx
        hp.stroke(L, [(x, y), (x + math.cos(ang) * ln, y + math.sin(ang) * ln * 0.5)], max(ink_w * 0.7, 1.0), c, opacity=0.9, step=1.0)


def flytrap(L, soil, size, leaves=None, seed=0, ink_w=3.0):
    """A potted Venus flytrap rosette. `leaves`: (angle, stalk length, trap size, kind 'open'|'closed', curl), all
    lengths as fractions of `size`, drawn in the listed order (later = in front)."""
    soil = np.asarray(soil, np.float64)
    leaves = leaves or [(-2.55, 0.42, 0.36, "closed", -0.12), (-0.55, 0.38, 0.34, "open", 0.1), (-1.92, 0.55, 0.5, "open", -0.1),
                        (-1.18, 0.52, 0.48, "open", 0.1), (-1.55, 0.36, 0.42, "open", 0.0)]
    for i, (a, ln, ts, kind, curl) in enumerate(leaves):
        tip, tip_ang = petiole(L, soil, a, ln * size, ink_w=ink_w * 0.9, curl=curl)
        if kind == "open":
            trap_open(L, tip, tip_ang, ts * size, ink_w=ink_w, seed=seed + i)
        else:
            trap_closed(L, tip, tip_ang, ts * size, ink_w=ink_w, seed=seed + i, side=1 if a > -1.57 else -1)


def monstera(L, origin, size, ang, seed=0, ink_w=3.0, pal=None):
    """One big split monstera leaf on its stalk."""
    pal = pal or {"base": hp.rgb("#3f7d3a"), "light": hp.rgb("#7fb04c"), "shade": hp.rgb("#22472a"), "ink": hp.rgb("#16301b"), "vein": hp.rgb("#86b45a")}
    st = np.asarray(origin, float) + np.array([math.cos(ang), math.sin(ang)]) * size * 0.6
    stem(L, [origin, (origin[0] + (st[0] - origin[0]) * 0.5 + 8, origin[1] + (st[1] - origin[1]) * 0.5), st], max(ink_w * 1.3, 2.5), "#4a7a33")
    # Outline with deep, narrow, uneven slits running from the edge toward the midrib
    r = np.random.default_rng(seed)
    right = hp.catmull([(0.0, 0.0), (-0.07, 0.15), (-0.06, 0.33), (0.06, 0.46), (0.24, 0.5), (0.46, 0.42), (0.68, 0.26), (0.86, 0.1), (1.0, 0.0)], closed=False, n=14)
    right[:, 0] *= size
    right[:, 1] *= size * 0.95
    sides = []
    for sgn in (1, -1):
        side = right * (1, sgn)
        slits = sorted(r.uniform(0.18, 0.8, 4))
        pts = []
        for p in side:
            u = p[0] / size
            pts.append(p)
            for s_u in list(slits):
                if u >= s_u:
                    depth = r.uniform(0.45, 0.7)
                    gap = 0.012 * size
                    inner = np.array([p[0] + 0.1 * size, p[1] * (1 - depth)])
                    pts.append(inner)
                    pts.append(inner + (gap, 0))
                    pts.append(p + (gap * 2.5, -sgn * 0.01 * size))
                    slits.remove(s_u)
        sides.append(np.array(pts))
    local = np.vstack((sides[0][:-1], sides[1][::-1][1:-1]))
    poly = place(local, st, ang + 0.2, 0.1, size)
    hp.paint(L, poly, pal["base"], pal["shade"], pal["light"], shade_amt=0.24, light_amt=0.07, tex=0.06, ink=pal["ink"], ink_w=ink_w)
    mid = place(np.stack((np.linspace(0.02, 0.9, 30) * size, np.zeros(30)), 1), st, ang + 0.2, 0.1, size)
    hp.stroke(L, mid, ink_w * 0.6, pal["vein"], taper=0.3)
