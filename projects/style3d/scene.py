# The 3D style test (Ricks Clips' method: flat characters in a real 3D world), on the Ghost Army's opening scene:
# a Normandy field with hedgerows, poplars, a farmhouse and a full-size Sherman-style tank, the GI and the German as
# flat painted cards that take the light and cast shadows, seen from three camera angles.
# Run: blender --background --python scene.py -- <cards_dir> <out_dir> [shot ...]
# Writes, per shot, beauty.png (the lit render with its sky) and the data passes post.py needs: normal.png and
# data.png (depth, character mask, ink weight).
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
cards_dir, out = Path(args[0]), Path(args[1])
only = set(args[2:])
out.mkdir(parents=True, exist_ok=True)
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

SHOTS = {
    # name: camera position, look-at point, lens (mm), focus distance for post.py's depth of field (m)
    "wide": ((-9.2, -5.6, 3.7), (0.8, 0.6, 1.0), 24, 11.5),
    "low": ((-3.6, -4.8, 0.38), (0.2, 0.3, 2.1), 16, 3.4),
    "react": ((9.9, -8.4, 1.65), (9.15, -3.75, 1.33), 42, 4.75),
}


def ground_z(x, y):
    d = math.hypot(x, y + 2)
    f = min(max((d - 12) / 14, 0), 1)
    return f * (0.35 * math.sin(x * 0.11 + y * 0.07) + 0.25 * math.sin(x * 0.05 - y * 0.13))


def road_y(x):
    return -8.2 + 1.4 * math.sin(x * 0.07 + 0.5)


class Builder:
    """One mesh with per-vertex colours; flat faces give the ink pass clean creases."""

    def __init__(self, name, ink=1.0, smooth=False):
        self.name, self.ink, self.smooth = name, ink, smooth
        self.v, self.f, self.c = [], [], []

    def face(self, pts, col):
        i = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.c += [col] * len(pts)
        self.f.append(tuple(range(i, i + len(pts))))

    def prism(self, profile, y0, y1, col, side_col=None):
        """An X-Z profile polygon extruded along Y from y0 to y1."""
        n = len(profile)
        a = [(x, y0, z) for x, z in profile]
        b = [(x, y1, z) for x, z in profile]
        self.face(a[::-1], side_col or col)
        self.face(b, side_col or col)
        for i in range(n):
            j = (i + 1) % n
            self.face([a[i], a[j], b[j], b[i]], col)

    def box(self, c, s, col, rot=0.0):
        cx, cy, cz = c
        sx, sy, sz = (v / 2 for v in s)
        cr, sr = math.cos(rot), math.sin(rot)
        p = []
        for dx, dy, dz in [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]:
            x, y = dx * sx, dy * sy
            p.append((cx + x * cr - y * sr, cy + x * sr + y * cr, cz + dz * sz))
        for q in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            self.face([p[k] for k in q], col)

    def cylinder(self, c, r, h, col, axis="z", n=24, r_top=None):
        """A capped cylinder (or frustum) along an axis, centred at c."""
        r_top = r if r_top is None else r_top
        cx, cy, cz = c

        def P(a, t, rr):
            u, v, w = rr * math.cos(a), rr * math.sin(a), (t - 0.5) * h
            if axis == "z":
                return (cx + u, cy + v, cz + w)
            if axis == "y":
                return (cx + u, cy + w, cz + v)
            return (cx + w, cy + u, cz + v)

        angs = [2 * math.pi * k / n for k in range(n)]
        bot = [P(a, 0, r) for a in angs]
        top = [P(a, 1, r_top) for a in angs]
        self.face(bot[::-1], col)
        self.face(top, col)
        for k in range(n):
            j = (k + 1) % n
            self.face([bot[k], bot[j], top[j], top[k]], col)

    def blob(self, c, r, col, sub=2, jitter=0.12):
        """A lumpy ellipsoid (icosphere), for bushes and tree crowns."""
        t = (1 + 5 ** 0.5) / 2
        verts = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1),
                 (-t, 0, 1)]
        verts = [Vector(v).normalized() for v in verts]
        faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4),
                 (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        for _ in range(sub):
            cache, nf = {}, []

            def mid(i, j):
                key = (min(i, j), max(i, j))
                if key not in cache:
                    verts.append(((verts[i] + verts[j]) / 2).normalized())
                    cache[key] = len(verts) - 1
                return cache[key]
            for a, b, cc in faces:
                ab, bc, ca = mid(a, b), mid(b, cc), mid(cc, a)
                nf += [(a, ab, ca), (b, bc, ab), (cc, ca, bc), (ab, bc, ca)]
            faces = nf
        rx, ry, rz = r
        bumps = [(Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.3, 1))).normalized(), random.uniform(0.6, 1.0))
                 for _ in range(5)]
        pts = []
        for v in verts:
            k = 1 + jitter * sum(w * max(0.0, v.dot(d)) ** 3 for d, w in bumps) - jitter * 0.5
            pts.append((c[0] + v.x * rx * k, c[1] + v.y * ry * k, c[2] + v.z * rz * k))
        i0 = len(self.v)
        self.v += pts
        for v in verts:   # lighter on top, darker underneath
            s = 0.8 + 0.3 * (v.z + 1) / 2
            self.c.append(tuple(min(1.0, ch * s) for ch in col))
        self.f += [(i0 + a, i0 + b, i0 + cc) for a, b, cc in faces]

    def build(self, material):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v, [], self.f)
        attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        for i, col in enumerate(self.c):
            attr.data[i].color = (*col, 1)
        if self.smooth:
            mesh.shade_smooth()
        ob = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(ob)
        ob["ink"] = self.ink
        ob.data.materials.append(material)
        return ob


def painted_material(name="painted", streak=0.5, scale=2.2, clumps=0.0, clump_scale=4.0):
    """Vertex colour with paint mottling and soft brush streaks, so surfaces read as painted rather than flat."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    bsdf = n["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.15
    col = n.new("ShaderNodeVertexColor")
    col.layer_name = "Col"
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 5
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 6.0)   # streaks: stretched noise, like strokes of a brush
    streaks = n.new("ShaderNodeTexNoise")
    streaks.inputs["Scale"].default_value = 9.0
    streaks.inputs["Detail"].default_value = 3
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    l.new(mp.outputs["Vector"], streaks.inputs["Vector"])
    ramp = n.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.3
    ramp.inputs["From Max"].default_value = 0.7
    ramp.inputs["To Min"].default_value = 0.84
    ramp.inputs["To Max"].default_value = 1.12
    ramp2 = n.new("ShaderNodeMapRange")
    ramp2.inputs["From Min"].default_value = 0.35
    ramp2.inputs["From Max"].default_value = 0.65
    ramp2.inputs["To Min"].default_value = 1 - 0.1 * streak
    ramp2.inputs["To Max"].default_value = 1 + 0.1 * streak
    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    scale = n.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    l.new(noise.outputs["Fac"], ramp.inputs["Value"])
    l.new(streaks.outputs["Fac"], ramp2.inputs["Value"])
    l.new(ramp.outputs["Result"], mul.inputs[0])
    l.new(ramp2.outputs["Result"], mul.inputs[1])
    l.new(col.outputs["Color"], scale.inputs[0])
    if clumps > 0:   # leaf clumps or grass tufts: darker between the cells of a Voronoi pattern
        vor = n.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = clump_scale
        l.new(tc.outputs["Object"], vor.inputs["Vector"])
        r3 = n.new("ShaderNodeMapRange")
        r3.inputs["From Min"].default_value = 0.0
        r3.inputs["From Max"].default_value = 0.85
        r3.inputs["To Min"].default_value = 1 + 0.12 * clumps
        r3.inputs["To Max"].default_value = 1 - 0.38 * clumps
        l.new(vor.outputs["Distance"], r3.inputs["Value"])
        vor2 = n.new("ShaderNodeTexVoronoi")   # and finer leaves inside each clump
        vor2.inputs["Scale"].default_value = clump_scale * 3.2
        l.new(tc.outputs["Object"], vor2.inputs["Vector"])
        r4 = n.new("ShaderNodeMapRange")
        r4.inputs["From Min"].default_value = 0.0
        r4.inputs["From Max"].default_value = 0.85
        r4.inputs["To Min"].default_value = 1 + 0.06 * clumps
        r4.inputs["To Max"].default_value = 1 - 0.2 * clumps
        l.new(vor2.outputs["Distance"], r4.inputs["Value"])
        mul2 = n.new("ShaderNodeMath")
        mul2.operation = "MULTIPLY"
        l.new(mul.outputs["Value"], mul2.inputs[0])
        l.new(r3.outputs["Result"], mul2.inputs[1])
        mul3 = n.new("ShaderNodeMath")
        mul3.operation = "MULTIPLY"
        l.new(mul2.outputs["Value"], mul3.inputs[0])
        l.new(r4.outputs["Result"], mul3.inputs[1])
        l.new(mul3.outputs["Value"], scale.inputs["Scale"])
    else:
        l.new(mul.outputs["Value"], scale.inputs["Scale"])
    l.new(scale.outputs["Vector"], bsdf.inputs["Base Color"])
    return m


def vary(col, k=0.1):
    d = random.uniform(-k, k)
    return tuple(max(0.0, min(1.0, c * (1 + d + random.uniform(-k / 3, k / 3)))) for c in col)


paint = painted_material()
paint_soft = painted_material("painted_soft", streak=1.2, scale=0.35, clumps=0.45, clump_scale=2.6)
foliage = painted_material("foliage", streak=0.3, scale=1.4, clumps=1.0, clump_scale=3.0)

# ---------- the ground: a gently rolling meadow, with a dirt road across the front ----------
GRASS = [(0.22, 0.48, 0.09), (0.29, 0.55, 0.11), (0.18, 0.41, 0.08)]
g = Builder("ground", ink=0.0, smooth=True)
xs = [-70 + i * 1.0 for i in range(141)]
ys = [-35 + j * 1.0 for j in range(161)]
for y in ys:
    for x in xs:
        patch = 0.5 + 0.5 * math.sin(x * 0.21 + math.sin(y * 0.17) * 2.3) * math.cos(y * 0.13 - x * 0.05)
        base = GRASS[0] if patch < 0.45 else (GRASS[1] if patch < 0.75 else GRASS[2])
        dr = abs(y - road_y(x))
        if dr < 1.8:   # the road's dirt, with darker ruts
            base = (0.6, 0.46, 0.28) if abs(dr - 0.75) > 0.2 else (0.47, 0.35, 0.21)
        elif dr < 2.3:
            base = (0.36, 0.46, 0.15)
        g.v.append((x, y, ground_z(x, y) + (0.02 if dr < 1.8 else 0.0)))
        g.c.append(vary(base, 0.06))
row = len(xs)
for j in range(len(ys) - 1):
    for i in range(row - 1):
        a = j * row + i
        g.f.append((a, a + 1, a + row + 1, a + row))
g.build(paint_soft)

# ---------- hedgerows, trees and poplars ----------
HEDGE = [(0.13, 0.36, 0.08), (0.17, 0.42, 0.09), (0.11, 0.31, 0.07)]


def hedge(builder, pts, step=1.5, h=(1.3, 1.9), jitter=0.26):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n):
            u = (k + random.uniform(-0.2, 0.2)) / n
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
            hh = random.uniform(*h)
            builder.blob((x, y, ground_z(x, y) + hh * 0.55), (random.uniform(0.9, 1.3), random.uniform(0.9, 1.3), hh * 0.62),
                         vary(random.choice(HEDGE), 0.08), jitter=jitter)


def tree(builder, trunks, x, y, s=1.0):
    z = ground_z(x, y)
    trunks.cylinder((x, y, z + 1.6 * s), 0.22 * s, 3.2 * s, (0.33, 0.24, 0.17), n=10)
    for k in range(5):
        a = k * 1.3
        builder.blob((x + 1.1 * s * math.cos(a) * (k > 0), y + 1.1 * s * math.sin(a) * (k > 0), z + (4.4 + 0.5 * (k == 0)) * s),
                     (1.8 * s, 1.8 * s, 1.6 * s), vary((0.22, 0.45, 0.15), 0.1))


bushes = Builder("hedges", ink=0.55)
trunks = Builder("trunks", ink=0.8)
crowns = Builder("crowns", ink=0.55)
hedge(bushes, [(-48, 22), (4, 22)])
hedge(bushes, [(9, 22), (52, 22)])
hedge(bushes, [(-22, -3), (-22, 22)])
hedge(bushes, [(6.2, -4.7), (14, -4.7)], h=(0.72, 0.82), jitter=0.18)
hedge(bushes, [(14, -4.7), (14, 22)], h=(1.45, 1.75))
hedge(bushes, [(-60, 46), (60, 46)], step=2.2, h=(1.6, 2.4))
hedge(bushes, [(-70, 72), (70, 72)], step=3.0, h=(2.0, 3.0))
for (x, y, s) in ((-31, 22, 1.1), (-13, 23, 1.0), (24, 22, 1.2), (14, 9, 0.9), (38, 46, 1.2), (-5, 47, 1.0), (55, 21, 1.1)):
    tree(crowns, trunks, x, y, s)
for k in range(9):   # a row of poplars
    x, y = -44 + 3.4 * k, 49
    z = ground_z(x, y)
    trunks.cylinder((x, y, z + 1.0), 0.2, 2.0, (0.33, 0.24, 0.17), n=8)
    crowns.blob((x, y, z + 6.5), (1.3, 1.3, 5.6 + 0.6 * math.sin(k * 1.7)), vary((0.2, 0.4, 0.15), 0.08), jitter=0.05)
bushes.build(foliage)

tufts = Builder("tufts", ink=0.0)
for k in range(3200):
    cx, cy, rad = random.choice([(0, -2.5, 11), (9, -6.5, 6), (-6, -4, 7), (2, 6, 12)])
    a, r = random.uniform(0, 2 * math.pi), rad * random.random() ** 0.7
    x, y = cx + r * math.cos(a), cy + r * math.sin(a)
    if abs(y - road_y(x)) < 2.0 or (abs(x) < 3.1 and abs(y) < 1.6):
        continue
    z = ground_z(x, y)
    base = random.choice(GRASS)
    for b in range(5):
        ang = random.uniform(0, 2 * math.pi)
        h, lean = random.uniform(0.16, 0.34), random.uniform(0.03, 0.12)
        dx, dy = math.cos(ang), math.sin(ang)
        bx, by = x + 0.05 * dx, y + 0.05 * dy
        i0 = len(tufts.v)
        tufts.v += [(bx - 0.025 * dy, by + 0.025 * dx, z), (bx + 0.025 * dy, by - 0.025 * dx, z), (bx + lean * dx, by + lean * dy, z + h)]
        tufts.c += [tuple(c * 0.72 for c in base), tuple(c * 0.72 for c in base), tuple(min(1.0, c * 1.25) for c in base)]
        tufts.f.append((i0, i0 + 1, i0 + 2))
tufts.build(paint)
trunks.build(paint)
crowns.build(foliage)

# ---------- a farmhouse with a tiled roof, and a barn ----------
house = Builder("house", ink=1.0)
hx, hy = 21.0, 54.0
hz = ground_z(hx, hy)
house.box((hx, hy, hz + 2.2), (10.0, 6.5, 4.4), (0.86, 0.79, 0.66))
house.prism([(-5.6, 4.3), (5.6, 4.3), (0.0, 7.2)], -3.7, 3.7, (0.66, 0.3, 0.2))
roof_start = len(house.v) - 18   # the roof is built at the origin (18 corners): move it onto the house
for i in range(roof_start, len(house.v)):
    x, y, z = house.v[i]
    house.v[i] = (x + hx, y + hy, z + hz)
for wx in (-3.0, 0.2, 3.2):
    house.box((hx + wx, hy - 3.28, hz + 2.6), (1.2, 0.12, 1.3), (0.15, 0.18, 0.24))
    house.box((hx + wx, hy - 3.3, hz + 1.9), (1.45, 0.16, 0.14), (0.92, 0.9, 0.85))
house.box((hx + 3.2, hy - 3.28, hz + 1.0), (1.1, 0.12, 2.0), (0.42, 0.26, 0.16))
house.box((hx - 2.5, hy + 1.0, hz + 7.0), (0.8, 0.8, 1.6), (0.6, 0.52, 0.44))
house.box((hx + 12.5, hy + 1.0, hz + 1.8), (7.0, 5.0, 3.6), (0.52, 0.36, 0.24))
house.build(paint)

# ---------- distant hills ----------
hills = Builder("hills", ink=0.25, smooth=True)
hxs = [-400 + i * 8 for i in range(101)]
hys = [140 + j * 12 for j in range(14)]
for y in hys:
    for x in hxs:
        h = max(0.0, 18 + 10 * math.sin(x * 0.012 + 1.0) + 7 * math.sin(x * 0.031 + 2.0)) * min(1, (y - 140) / 70)
        hills.v.append((x, y, h))
        hills.c.append(vary((0.33, 0.52, 0.3) if y < 230 else (0.38, 0.55, 0.42), 0.05))
hrow = len(hxs)
for j in range(len(hys) - 1):
    for i in range(hrow - 1):
        a = j * hrow + i
        hills.f.append((a, a + 1, a + hrow + 1, a + hrow))
hills.build(paint_soft)

# ---------- the tank: a Sherman-style decoy, full size (5.9 m long, 2.7 m high), facing +X ----------
OD, TRACK, STEEL = (0.26, 0.27, 0.11), (0.13, 0.12, 0.11), (0.24, 0.24, 0.19)
tk = Builder("tank", ink=1.0)
for side in (-1, 1):
    y = 1.08 * side
    tk.box((0, y, 0.52), (4.9, 0.56, 0.94), TRACK)
    for xe, r in ((2.45, 0.47), (-2.45, 0.47)):
        tk.cylinder((xe, y, 0.52), r, 0.56, TRACK, axis="y", n=20)
    for x in (-1.85, -1.2, -0.35, 0.3, 1.15, 1.8):
        tk.cylinder((x, 1.38 * side, 0.36), 0.31, 0.16, STEEL, axis="y", n=18)
        tk.cylinder((x, 1.47 * side, 0.36), 0.1, 0.04, (0.2, 0.2, 0.17), axis="y", n=10)
    tk.cylinder((2.55, 1.38 * side, 0.64), 0.4, 0.18, (0.24, 0.24, 0.2), axis="y", n=18)
    tk.cylinder((-2.55, 1.38 * side, 0.52), 0.34, 0.18, (0.24, 0.24, 0.2), axis="y", n=18)
    for x in (-1.5, 0.0, 1.5):   # bogie brackets
        tk.box((x, 1.3 * side, 0.55), (0.75, 0.12, 0.32), (0.28, 0.28, 0.16))
profile = [(-2.75, 1.0), (2.9, 1.0), (2.95, 1.15), (1.8, 1.95), (-2.5, 1.95), (-2.75, 1.7)]
tk.prism(profile, -1.34, 1.34, OD)
tk.box((-1.95, 0, 2.0), (1.1, 2.0, 0.12), (0.32, 0.32, 0.15))       # engine deck grille
tk.cylinder((-0.2, 0, 2.27), 1.0, 0.64, OD, n=32, r_top=0.86)          # the turret
tk.blob((-0.2, 0, 2.57), (0.86, 0.86, 0.2), OD, sub=2, jitter=0.0)
tk.box((1.0, 0, 2.27), (0.42, 0.78, 0.5), (0.33, 0.33, 0.16))           # the mantlet
tk.cylinder((2.75, 0, 2.27), 0.075, 3.1, (0.3, 0.3, 0.15), axis="x", n=14)   # the gun
tk.cylinder((-0.5, -0.36, 2.78), 0.3, 0.26, OD, n=18)                   # the commander's cupola
for x in (1.2, 1.75):   # driver's hatches on the front of the hull
    for yy in (-0.55, 0.55):
        tk.box((x - 0.35 * (x > 1.5), yy, 1.98), (0.62, 0.5, 0.08), (0.3, 0.31, 0.13))
for k in range(5):   # spare track links on the sloping front
    tk.box((2.25 + 0.12 * k, -0.62 + 0.31 * k, 1.42 - 0.08 * k), (0.32, 0.26, 0.06), TRACK, rot=0.0)
for side in (-1, 1):   # tools strapped to the sides: a shovel and an axe
    tk.box((0.9, 1.355 * side, 1.25), (1.3, 0.04, 0.07), (0.45, 0.3, 0.18))
    tk.box((1.62, 1.355 * side, 1.25), (0.2, 0.05, 0.22), (0.3, 0.3, 0.27))
    tk.box((-1.8, 1.355 * side, 1.62), (1.0, 0.04, 0.06), (0.45, 0.3, 0.18))
tk.box((2.35, -0.95, 1.3), (0.14, 0.24, 0.16), (0.82, 0.8, 0.6))       # headlights
tk.box((2.35, 0.95, 1.3), (0.14, 0.24, 0.16), (0.82, 0.8, 0.6))
for side in (-1, 1):   # the US white star on both sides
    cx, cz, r = -0.6, 1.47, 0.36
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.39
        pts.append((cx + rr * math.cos(a), 1.355 * side, cz - rr * math.sin(a)))
    tk.face(pts if side < 0 else pts[::-1], (0.92, 0.91, 0.85))
tank_ob = tk.build(paint)

# ---------- the characters: flat painted cards that take the light and cast shadows ----------
meta = json.load(open(cards_dir / "cards.json"))
HEIGHT_D = 3.76   # a card's figure, head top to soles, in head sizes (D)
HEAD_M = 0.48     # head size in metres: about 1.8 m tall


def card(name, x, y):
    m = meta[name]
    ppm = m["px_per_d"] / HEAD_M
    fx, fy = m["feet"]
    w, h = m["w"], m["h"]
    vs = [(-fx / ppm, 0, -(h - fy) / ppm), ((w - fx) / ppm, 0, -(h - fy) / ppm), ((w - fx) / ppm, 0, fy / ppm), (-fx / ppm, 0, fy / ppm)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vs, [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UV")
    for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = co
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    ob.location = (x, y, ground_z(x, y))
    ob["ink"] = 0.0
    ob["card"] = True
    img = bpy.data.images.load(str(cards_dir / f"{name}.png"))
    img.alpha_mode = "STRAIGHT"
    cm = bpy.data.materials.new(name)
    cm.use_nodes = True
    n, l = cm.node_tree.nodes, cm.node_tree.links
    n.clear()
    tex = n.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Cubic"
    diff = n.new("ShaderNodeBsdfDiffuse")
    emi = n.new("ShaderNodeEmission")
    emi.inputs["Strength"].default_value = 0.72
    add = n.new("ShaderNodeAddShader")
    trans = n.new("ShaderNodeBsdfTransparent")
    mix = n.new("ShaderNodeMixShader")
    res = n.new("ShaderNodeOutputMaterial")
    dim = n.new("ShaderNodeVectorMath")
    dim.operation = "SCALE"
    dim.inputs["Scale"].default_value = 0.42
    l.new(tex.outputs["Color"], dim.inputs[0])
    l.new(dim.outputs["Vector"], diff.inputs["Color"])
    l.new(tex.outputs["Color"], emi.inputs["Color"])
    l.new(diff.outputs[0], add.inputs[0])
    l.new(emi.outputs[0], add.inputs[1])
    l.new(tex.outputs["Alpha"], mix.inputs[0])
    l.new(trans.outputs[0], mix.inputs[1])
    l.new(add.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], res.inputs["Surface"])
    if hasattr(cm, "use_transparent_shadow"):
        cm.use_transparent_shadow = True
    mesh.materials.append(cm)
    ob["img"] = img.name
    return ob


cards = {"gi_poke": card("gi_poke", -1.45, -2.05), "german": card("german", 9.15, -3.75)}


def face_camera(ob, cam_pos):
    v = Vector(cam_pos) - ob.location
    ob.rotation_euler = (0, 0, math.atan2(v.x, -v.y))


# ---------- light and sky ----------
sd = bpy.data.lights.new("sun", "SUN")
sd.energy = 3.0
sd.color = (1.0, 0.88, 0.7)
sd.angle = math.radians(2.5)
sun = bpy.data.objects.new("sun", sd)
scene.collection.objects.link(sun)
sun.rotation_euler = Vector((0.55, 0.62, -0.56)).to_track_quat("-Z", "Y").to_euler()   # from the front-left, high

world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
bg = wn["Background"]
tc = wn.new("ShaderNodeTexCoord")
sep = wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sep.inputs[0])
up = wn.new("ShaderNodeMapRange")
up.inputs["From Min"].default_value = -0.02
up.inputs["From Max"].default_value = 0.55
wl.new(sep.outputs["Z"], up.inputs["Value"])
sky = wn.new("ShaderNodeValToRGB")
sky.color_ramp.elements[0].color = (0.86, 0.9, 0.9, 1)
sky.color_ramp.elements[1].color = (0.26, 0.5, 0.86, 1)
wl.new(up.outputs["Result"], sky.inputs["Fac"])
# Clouds: stretched noise on the view direction, only above the horizon
cmap = wn.new("ShaderNodeMapping")
cmap.inputs["Scale"].default_value = (1.6, 1.6, 5.0)
wl.new(tc.outputs["Generated"], cmap.inputs["Vector"])
cn = wn.new("ShaderNodeTexNoise")
cn.inputs["Scale"].default_value = 2.4
cn.inputs["Detail"].default_value = 6
wl.new(cmap.outputs["Vector"], cn.inputs["Vector"])
cr = wn.new("ShaderNodeMapRange")
cr.inputs["From Min"].default_value = 0.56
cr.inputs["From Max"].default_value = 0.68
wl.new(cn.outputs["Fac"], cr.inputs["Value"])
band = wn.new("ShaderNodeMapRange")
band.inputs["From Min"].default_value = 0.03
band.inputs["From Max"].default_value = 0.14
wl.new(sep.outputs["Z"], band.inputs["Value"])
cm2 = wn.new("ShaderNodeMath")
cm2.operation = "MULTIPLY"
wl.new(cr.outputs["Result"], cm2.inputs[0])
wl.new(band.outputs["Result"], cm2.inputs[1])
mixc = wn.new("ShaderNodeMix")
mixc.data_type = "RGBA"
wl.new(cm2.outputs["Value"], mixc.inputs["Factor"])
wl.new(sky.outputs["Color"], mixc.inputs[6])
mixc.inputs[7].default_value = (1.0, 0.98, 0.94, 1)
wl.new(mixc.outputs[2], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.7

# ---------- render settings ----------
cd = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cd)
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "16"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = engine
        break
    except TypeError:
        continue
print("engine:", scene.render.engine)
scene.eevee.taa_render_samples = 48
for attr, val in (("use_shadows", True), ("use_raytracing", True), ("use_gtao", True), ("gtao_distance", 1.5), ("shadow_ray_count", 2),
                  ("shadow_step_count", 8)):
    if hasattr(scene.eevee, attr):
        setattr(scene.eevee, attr, val)

beauty_mats = {}


def data_material(kind, ink, card_img=None):
    m = bpy.data.materials.new(f"{kind}_{ink}_{card_img}")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    em = n.new("ShaderNodeEmission")
    res = n.new("ShaderNodeOutputMaterial")
    if kind == "normal":
        geo = n.new("ShaderNodeNewGeometry")
        sc = n.new("ShaderNodeVectorMath")
        sc.operation = "MULTIPLY_ADD"
        sc.inputs[1].default_value = (0.5, 0.5, 0.5)
        sc.inputs[2].default_value = (0.5, 0.5, 0.5)
        l.new(geo.outputs["True Normal"], sc.inputs[0])
        l.new(sc.outputs[0], em.inputs["Color"])
    else:
        cam_data = n.new("ShaderNodeCameraData")
        div = n.new("ShaderNodeMath")
        div.operation = "DIVIDE"
        div.inputs[1].default_value = 400
        l.new(cam_data.outputs["View Z Depth"], div.inputs[0])
        comb = n.new("ShaderNodeCombineColor")
        l.new(div.outputs[0], comb.inputs[0])
        comb.inputs[1].default_value = 1.0 if card_img else 0.0
        comb.inputs[2].default_value = ink
        l.new(comb.outputs[0], em.inputs["Color"])
    if card_img:
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images[card_img]
        tr = n.new("ShaderNodeBsdfTransparent")
        mx = n.new("ShaderNodeMixShader")
        l.new(t.outputs["Alpha"], mx.inputs[0])
        l.new(tr.outputs[0], mx.inputs[1])
        l.new(em.outputs[0], mx.inputs[2])
        l.new(mx.outputs[0], res.inputs["Surface"])
    else:
        l.new(em.outputs[0], res.inputs["Surface"])
    return m


meshes = [ob for ob in scene.objects if ob.type == "MESH"]
beauty_mats = {ob.name: ob.data.materials[0] for ob in meshes}
data_mats = {kind: {ob.name: data_material(kind, float(ob["ink"]), ob.get("img")) for ob in meshes} for kind in ("normal", "data")}

def render_view(pos, tgt, lens, focus, sd_dir):
    """Renders one view: the lit picture with its sky, then the data passes (geometry only, no colour transform)."""
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.1, 2000
    for ob in cards.values():
        face_camera(ob, pos)
    sd_dir.mkdir(parents=True, exist_ok=True)
    for ob in meshes:
        ob.data.materials[0] = beauty_mats[ob.name]
    scene.world = world
    sun.hide_render = False
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.eevee.taa_render_samples = 48
    scene.render.filepath = str(sd_dir / "beauty.png")
    bpy.ops.render.render(write_still=True)
    scene.world = None
    sun.hide_render = True
    scene.render.film_transparent = True
    scene.eevee.taa_render_samples = 8
    for kind in ("normal", "data"):
        for ob in meshes:
            ob.data.materials[0] = data_mats[kind][ob.name]
        scene.render.filepath = str(sd_dir / f"{kind}.png")
        bpy.ops.render.render(write_still=True)
    json.dump({"focus": focus, "lens": lens}, open(sd_dir / "shot.json", "w"))


def ease(u):
    return 0.5 - 0.5 * math.cos(math.pi * min(max(u, 0.0), 1.0))


if "clip" in only:
    # A camera glide like Ricks Clips': an eased arc around the tank, from the wide shot down to the GI
    N = int(args[args.index("clip") + 1]) if len(args) > args.index("clip") + 1 else 90
    th0, th1 = math.atan2(-5.6, -9.2), math.radians(-121)
    for k in range(N):
        u = ease(k / (N - 1))
        th = th0 + (th1 - th0) * u
        r = 10.8 + (5.2 - 10.8) * u
        pos = (r * math.cos(th), r * math.sin(th), 3.7 + (1.15 - 3.7) * u)
        tgt = (0.8 + (-0.9 - 0.8) * u, 0.6 + (-1.3 - 0.6) * u, 1.0 + (1.3 - 1.0) * u)
        focus = (Vector(pos) - Vector((-1.45, -2.05, 1.2))).length
        render_view(pos, tgt, 24 + (20 - 24) * u, focus, out / "clip" / f"f{k:03d}")
else:
    for shot, (pos, tgt, lens, focus) in SHOTS.items():
        if not only or shot in only:
            render_view(pos, tgt, lens, focus, out / shot)
print("done")
