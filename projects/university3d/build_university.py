"""Builds Zaxford University in 3D, once, for any Zaxschool story set at a university: a campus quad with a fountain,
lamp posts, benches and trees, framed by the sandstone Main Hall and its clock tower (north), the brick library (west),
the lecture building (east) and a dorm block (south-west), with the entrance gate and its sign to the south and a street
beyond. Inside: a big tiered lecture hall, the library's double-height reading room, and a two-person dorm room. Real
scale (metres), photo-scanned textures (projects/school3d/tex, plus fetch_assets.py) and our own printed things (art/,
from paint_university.py).

It follows the school's conventions (projects/school3d), so the same tools work on it: every area is a collection with
its own lights, named marks (where characters stand or sit) and suggested cameras (university_marks.json), and the .blend
carries the visibility map kit3d.show_areas() reads, so a shot only loads what it can see. Each building comes in four
collections: its walls, its windows and doors (seen from both sides), the lit or dark room cards behind its windows
(shown from outside, instead of the real rooms), and its trim and roof (outside only). A room's shots leave out its own
building's cards and roof; the grounds and the street are not inked indoors (kit3d.show_areas).

Usage: blender --background --python build_university.py -- university.blend
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import kit3d as K  # noqa: E402

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(HERE, 'university.blend')
ART = os.path.join(HERE, 'art')
SCHOOL_ART = os.path.join(HERE, '..', 'school3d', 'art')
FONTS = os.path.join(HERE, '..', '..', 'assets', 'fonts')
rng = random.Random(1891)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
K.setup_render(scene)
K.sky(scene, os.path.join(K.TEX, 'kloofendal_48d_partly_cloudy_puresky_2k.hdr'), strength=0.75, rot=140, haze=0.0)
K.use_ink()   # bevelled edges are drawn as ink, like the school
MARKS, CAMS, C = {}, {}, {}
WT = 0.4      # outer walls
BUILDINGS = ('MainHall', 'Library', 'Lecture', 'Dorm')

# ================================================================= materials
M = dict(
    sandstone=K.pbr('sandstone', 'large_sandstone_blocks', tile=2.4, sat=0.95),
    brick=K.pbr('uni_brick', 'large_red_bricks', tile=1.8, sat=1.05),
    stone=K.paint('stone', (0.86, 0.8, 0.66), rough=0.85, bump=0.35, bump_scale=60, var=0.05),
    parquet=K.pbr('parquet', 'herringbone_parquet', tile=1.4, coat=0.1),
    carpet=K.pbr('carpet', 'dirty_carpet', tile=1.6, tint=(0.13, 0.17, 0.36), tint_amt=0.85),
    paving=K.pbr('paving', 'herringbone_pavement', tile=2.2),
    pavement=K.pbr('pavement', 'concrete_pavement', tile=3.0),
    asphalt=K.pbr('asphalt', 'clean_asphalt', tile=4.0, bright=0.9),
    grass=K.pbr('grass', 'leafy_grass', tile=3.5, tint=(0.2, 0.42, 0.1), tint_amt=0.8, rough=1.0),
    roof=K.pbr('roof', 'tarred_gravel', tile=3.0),
    oak=K.pbr('oak', 'oak_wood_planks', tile=1.6, coat=0.2),
    dark_wood=K.pbr('dark_wood', 'oak_wood_planks', tile=1.4, bright=0.5, sat=0.9, coat=0.3),
    floor_wood=K.pbr('floor_wood', 'wood_floor', tile=2.0, coat=0.3),
    plaster=K.pbr('uni_plaster', 'painted_plaster_wall', tile=3.0, tint=(0.95, 0.91, 0.82), tint_amt=0.85),
    plaster_dorm=K.pbr('plaster_dorm', 'painted_plaster_wall', tile=3.0, tint=(0.74, 0.82, 0.9), tint_amt=0.85),
    copper=K.paint('copper', (0.32, 0.56, 0.48), rough=0.55, var=0.1, var_scale=2.0),
    frame=K.paint('win_frame', (0.13, 0.16, 0.15), rough=0.4, metal=0.5),
    door_wood=K.pbr('door_wood', 'oak_wood_planks', tile=1.2, bright=0.62, coat=0.4, rot=90),
    glass=K.glass('glass'),
    iron=K.paint('iron', (0.06, 0.06, 0.065), rough=0.45, metal=0.6),
    metal=K.paint('metal', (0.62, 0.63, 0.65), rough=0.3, metal=0.9),
    brass=K.paint('brass', (0.82, 0.62, 0.3), rough=0.25, metal=1.0),
    dark=K.paint('dark', (0.06, 0.06, 0.07), rough=0.5),
    white=K.paint('white', (0.9, 0.9, 0.88), rough=0.45),
    ceiling=K.paint('uni_ceiling', (0.9, 0.89, 0.86), rough=0.9, bump=0.2, bump_scale=200),
    seat=K.paint('seat', (0.55, 0.1, 0.13), rough=0.85, bump=0.3, bump_scale=300),
    fabric=K.paint('fabric', (0.22, 0.23, 0.27), rough=0.95, bump=0.4, bump_scale=300),
    light=K.paint('light', (0.95, 0.96, 1.0), rough=0.5, emit=4.0, var=0.0),
    warm_glow=K.paint('warm_glow', (1.0, 0.86, 0.62), rough=0.5, emit=3.0, var=0.0),
    lamp_green=K.paint('lamp_green', (0.08, 0.42, 0.2), rough=0.15, coat=0.8, emit=0.5, var=0.0),
    lamp=K.glow_mat('lamp_head', (1.0, 0.82, 0.55), glow=12.0),
    water=K.paint('water', (0.42, 0.66, 0.82), rough=0.04, coat=1.0, var=0.0),
    leaves=K.paint('leaves', (0.18, 0.42, 0.12), rough=0.75, var=0.25, var_scale=1.5, bump=0.8, bump_scale=10, sheen=0.4),
    leaves2=K.paint('leaves2', (0.26, 0.5, 0.14), rough=0.75, var=0.25, var_scale=1.5, bump=0.8, bump_scale=10, sheen=0.4),
    bark=K.pbr('bark', 'oak_wood_planks', tile=0.8, bright=0.5, sat=0.7, rot=90),
    duvet1=K.paint('duvet1', (0.86, 0.64, 0.18), rough=0.9, bump=0.3, bump_scale=200),
    duvet2=K.paint('duvet2', (0.14, 0.5, 0.55), rough=0.9, bump=0.3, bump_scale=200),
    pillow=K.paint('pillow', (0.95, 0.95, 0.93), rough=0.9),
    rug=K.paint('rug', (0.62, 0.22, 0.22), rough=1.0, bump=0.6, bump_scale=400, var=0.08),
    curtain=K.paint('curtain', (0.2, 0.3, 0.55), rough=0.95, bump=0.3, bump_scale=150),
    paper=K.paint('paper', (0.95, 0.94, 0.9), rough=0.8),
    screen=K.paint('black_screen', (0.02, 0.02, 0.025), rough=0.2),
    laptop=K.paint('laptop', (0.55, 0.57, 0.6), rough=0.3, metal=0.7),
    fridge=K.paint('fridge', (0.92, 0.92, 0.9), rough=0.3, coat=0.5),
    mug=K.paint('mug', (0.85, 0.3, 0.2), rough=0.3, coat=0.6),
    plant=K.paint('plant', (0.2, 0.5, 0.18), rough=0.6, var=0.2, var_scale=8),
    pot=K.paint('pot', (0.7, 0.36, 0.22), rough=0.7),
    book=K.random_color('uni_book', [(0.62, 0.12, 0.1), (0.1, 0.24, 0.55), (0.12, 0.42, 0.2), (0.85, 0.66, 0.15), (0.5, 0.2, 0.5),
                                     (0.85, 0.85, 0.8), (0.2, 0.2, 0.22), (0.85, 0.4, 0.1)], rough=0.6),
    win_lit=K.glow_mat('win_lit', (0.36, 0.31, 0.26), glow=2.0, rough=0.8, glow_col=(1.0, 0.74, 0.44)),
    win_dark=K.paint('win_dark', (0.1, 0.11, 0.13), rough=0.8, var=0.0),
)


def art(name, emit=0.0, rough=0.55, alpha=False):
    """A printed picture from art/ (or the school's art/) as a card material."""
    p = os.path.join(ART, name + '.png')
    if not os.path.exists(p):
        p = os.path.join(SCHOOL_ART, name + '.png')
    return K.image_mat(name, p, rough=rough, emit=emit, alpha=alpha)


def coll(name):
    if name not in C:
        C[name] = K.collection(name)
    return C[name]


def mark(area, name, x, y, z=0.0, facing=0.0, sit=False):
    MARKS.setdefault(area, {})[name] = dict(at=[round(x, 3), round(y, 3), round(z, 3)], facing=facing, sit=sit)


def cam(area, name, pos, tgt, lens=28):
    CAMS.setdefault(area, {})[name] = dict(pos=[round(v, 3) for v in pos], tgt=[round(v, 3) for v in tgt], lens=lens)


# ================================================================= walls, windows, doors
def seg(a, b):
    """Length, direction and turn (degrees) of the line a -> b."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    return L, u, math.degrees(math.atan2(u[1], u[0]))


def on_wall(a, u, nrm, s, z, o=0.0):
    """The point s along the wall line from a, at height z, o out from the line (along the wall's outward normal)."""
    return (a[0] + u[0] * s + nrm[0] * o, a[1] + u[1] * s + nrm[1] * o, z)


def wall(P, a, b, z0, z1, th, mat, holes=()):
    """A straight wall from a to b (x, y) between heights z0 and z1, th thick, with rectangular holes (s0, s1, h0, h1):
    s along the wall from a, h heights. (The school's wall(): solid pieces between the holes' edges.)"""
    L, u, rot = seg(a, b)
    cuts = [(max(0.0, h0), min(L, h1), max(z0, hz0), min(z1, hz1)) for (h0, h1, hz0, hz1) in holes if h1 > 0 and h0 < L and hz1 > z0 and hz0 < z1]
    xs = sorted({0.0, L} | {c[0] for c in cuts} | {c[1] for c in cuts})
    spans, run = [], None
    for s0, s1 in zip(xs, xs[1:]):
        if s1 - s0 < 1e-4:
            continue
        mid = (s0 + s1) / 2
        pieces, z = [], z0
        for (c0, c1) in sorted((c[2], c[3]) for c in cuts if c[0] <= mid <= c[1]):
            if c0 > z:
                pieces.append((z, c0))
            z = max(z, c1)
        if z < z1:
            pieces.append((z, z1))
        if run is not None and run[2] == pieces and abs(run[1] - s0) < 1e-6:
            run[1] = s1
        else:
            if run is not None:
                spans += [(run[0], run[1], p0, p1) for (p0, p1) in run[2]]
            run = [s0, s1, pieces]
    if run is not None:
        spans += [(run[0], run[1], p0, p1) for (p0, p1) in run[2]]
    for (s0, s1, zz0, zz1) in spans:
        if s1 - s0 < 1e-3 or zz1 - zz0 < 1e-3:
            continue
        sm = (s0 + s1) / 2
        P.box((a[0] + u[0] * sm, a[1] + u[1] * sm, (zz0 + zz1) / 2), (s1 - s0, th, zz1 - zz0), mat, rot=rot)


def window(T, W, B, a, b, nrm, s0, s1, z0, z1, cols=2, rows=3, lintel=True):
    """A window in the hole s0..s1, z0..z1 of the outer wall a..b (nrm: its outward normal): the glass and a framed grid
    of panes 0.1 m into the wall from outside (W, seen from both sides), a stone sill and lintel outside (T), and a lit
    or dark room card behind it for shots from outside (B)."""
    L, u, rot = seg(a, b)
    w, h = s1 - s0, z1 - z0
    sm = (s0 + s1) / 2
    og = WT / 2 - 0.1
    W.box(on_wall(a, u, nrm, sm, z0 + h / 2, og), (w - 0.02, 0.012, h - 0.02), M['glass'], rot=rot)
    f = 0.07
    for z in (z0 + 0.004 + f / 2, z1 - 0.004 - f / 2):
        W.box(on_wall(a, u, nrm, sm, z, og), (w - 0.008, 0.09, f), M['frame'], rot=rot)
    for s in (s0 + 0.004 + f / 2, s1 - 0.004 - f / 2):
        W.box(on_wall(a, u, nrm, s, z0 + h / 2, og), (f, 0.09, h - 0.008), M['frame'], rot=rot)
    for i in range(1, cols):
        W.box(on_wall(a, u, nrm, s0 + w * i / cols, z0 + h / 2, og), (0.035, 0.06, h - 0.1), M['frame'], rot=rot)
    for j in range(1, rows):
        W.box(on_wall(a, u, nrm, sm, z0 + h * j / rows, og), (w - 0.1, 0.06, 0.035), M['frame'], rot=rot)
    T.box(on_wall(a, u, nrm, sm, z0 - 0.04, WT / 2 + 0.04), (w + 0.24, 0.16, 0.1), M['stone'], rot=rot)   # sill
    if lintel:
        T.box(on_wall(a, u, nrm, sm, z1 + 0.14, WT / 2 + 0.02), (w + 0.3, 0.1, 0.3), M['stone'], rot=rot)
    if B is not None:
        B.card(on_wall(a, u, nrm, sm, z0 + h / 2, -WT / 2 - 0.3), (nrm[0], nrm[1], 0), w + 0.4, h + 0.4, M['win_lit'] if rng.random() < 0.55 else M['win_dark'])


def door(W, B, a, b, nrm, s0, w, h, glass=True, double=True):
    """A (double) door standing in the hole s0..s0+w, h tall, of the outer wall a..b, set a little into the wall."""
    L, u, rot = seg(a, b)
    o = WT / 2 - 0.12
    mat = M['door_wood']
    leaves = [(s0, w / 2), (s0 + w / 2, w / 2)] if double else [(s0, w)]
    for (ls, lw) in leaves:
        cs = ls + lw / 2
        if glass:
            W.box(on_wall(a, u, nrm, cs, h / 2, o), (lw - 0.04, 0.02, h - 0.1), M['glass'], rot=rot)
            for (sc, zc, sw, sz) in ((ls + 0.07, h / 2, 0.12, h - 0.01), (ls + lw - 0.07, h / 2, 0.12, h - 0.01), (cs, h - 0.085, lw - 0.02, 0.15),
                                     (cs, 0.16, lw - 0.02, 0.3), (cs, h * 0.48, lw - 0.02, 0.08)):
                W.box(on_wall(a, u, nrm, sc, zc, o), (sw, 0.06, sz), mat, rot=rot)
        else:
            W.box(on_wall(a, u, nrm, cs, h / 2, o), (lw - 0.008, 0.07, h - 0.01), mat, rot=rot)
            for side in (1, -1):
                for zc, zh in ((h * 0.27, h * 0.36), (h * 0.7, h * 0.4)):
                    W.box(on_wall(a, u, nrm, cs, zc, o + side * 0.04), (lw * 0.62, 0.02, zh), mat, rot=rot)
        hx = ls + (lw - 0.16 if ls == s0 else 0.16)
        for side in (1, -1):
            W.box(on_wall(a, u, nrm, hx, 1.05, o + side * 0.07), (0.035, 0.035, 0.42), M['brass'], rot=rot)
    if B is not None and glass:
        B.card(on_wall(a, u, nrm, s0 + w / 2, h / 2, -WT / 2 - 0.3), (nrm[0], nrm[1], 0), w + 0.4, h + 0.3, M['win_lit'])


def band(T, x0, x1, y0, y1, z0, z1, out, inn, mat, cuts):
    """A horizontal band around a building's outside (plinth, string course, cornice) from z0 to z1, sticking out `out`
    and reaching `inn` into the wall, broken where a hole crosses it (cuts: {side: [(a, b, hz0, hz1)]}, world
    coordinates along that side). The south and north bands run the whole length; the west and east ones fit between."""
    for side in 'SNWE':
        if side in 'SN':
            line, sgn, a0, a1 = (y0 if side == 'S' else y1), (-1 if side == 'S' else 1), x0 - out, x1 + out
        else:
            line, sgn, a0, a1 = (x0 if side == 'W' else x1), (-1 if side == 'W' else 1), y0 + inn, y1 - inn
        spans, s = [], a0
        for (a, b) in sorted((c[0], c[1]) for c in cuts.get(side, ()) if c[2] < z1 and c[3] > z0):
            if a > s:
                spans.append((s, a))
            s = max(s, b)
        if s < a1:
            spans.append((s, a1))
        mid = line + sgn * (out - inn) / 2
        for (s0, s1) in spans:
            if s1 - s0 < 0.01:
                continue
            if side in 'SN':
                T.box(((s0 + s1) / 2, mid, (z0 + z1) / 2), (s1 - s0, out + inn, z1 - z0), mat)
            else:
                T.box((mid, (s0 + s1) / 2, (z0 + z1) / 2), (out + inn, s1 - s0, z1 - z0), mat)


class Building:
    """A building's outer walls (WT thick, mat) with window and door holes, its windows and doors, stone sills, lintels and
    bands, a flat roof behind a parapet, and room cards behind its windows. wins: {side: [(c, w, z0, z1, opts)]} with c
    the window's centre along that side (x on 'S' and 'N', y on 'W' and 'E'); doors: [(side, c, w, h, glass)]."""

    def __init__(self, n, x0, x1, y0, y1, h, mat, wins, doors=(), strings=(), parapet=0.9, balustrade=None):
        self.n, self.box = n, (x0, x1, y0, y1, h)
        self.P, self.W, self.B, self.T = K.Prop(n), K.Prop(n + '_win'), K.Prop(n + '_back'), K.Prop(n + '_trim')
        sides = {'S': ((x0, y0 + WT / 2), (x1, y0 + WT / 2), (0, -1), x0), 'N': ((x0, y1 - WT / 2), (x1, y1 - WT / 2), (0, 1), x0),
                 'W': ((x0 + WT / 2, y0 + WT), (x0 + WT / 2, y1 - WT), (-1, 0), y0 + WT),
                 'E': ((x1 - WT / 2, y0 + WT), (x1 - WT / 2, y1 - WT), (1, 0), y0 + WT)}
        self.sides = sides
        cuts = {}
        for side, (a, b, nrm, st) in sides.items():
            holes = []
            for (c, w, z0, z1, opts) in wins.get(side, ()):
                holes.append((c - w / 2 - st, c + w / 2 - st, z0, z1))
                cuts.setdefault(side, []).append((c - w / 2 - 0.15, c + w / 2 + 0.15, z0 - 0.1, z1 + 0.3))
            for (ds, c, w, dh, gl) in doors:
                if ds == side:
                    holes.append((c - w / 2 - st, c + w / 2 - st, 0.0, dh))
                    cuts.setdefault(side, []).append((c - w / 2 - 0.05, c + w / 2 + 0.05, -1.0, dh))
            wall(self.P, a, b, 0.0, h, WT, mat, holes)
            for (c, w, z0, z1, opts) in wins.get(side, ()):
                window(self.T, self.W, self.B, a, b, nrm, c - w / 2 - st, c + w / 2 - st, z0, z1, cols=opts.get('cols', 2), rows=opts.get('rows', 3),
                       lintel=opts.get('lintel', True))
            for (ds, c, w, dh, gl) in doors:
                if ds == side:
                    door(self.W, self.B, a, b, nrm, c - w / 2 - st, w, dh, glass=gl)
        # plinth, string courses, cornice (broken at holes), the roof behind a parapet with its stone coping
        band(self.T, x0, x1, y0, y1, -0.05, 0.6, 0.05, 0.05, M['stone'], cuts)
        for z in strings:
            band(self.T, x0, x1, y0, y1, z - 0.1, z + 0.1, 0.06, 0.05, M['stone'], cuts)
        band(self.T, x0, x1, y0, y1, h - 0.5, h + 0.05, 0.22, 0.05, M['stone'], cuts)
        self.T.box(((x0 + x1) / 2, (y0 + y1) / 2, h + 0.15), (x1 - x0, y1 - y0, 0.3), M['roof'])
        top = h + 0.3
        for (a, b) in (((x0, y0 + 0.15), (x1, y0 + 0.15)), ((x0, y1 - 0.15), (x1, y1 - 0.15)), ((x0 + 0.15, y0 + 0.3), (x0 + 0.15, y1 - 0.3)),
                       ((x1 - 0.15, y0 + 0.3), (x1 - 0.15, y1 - 0.3))):
            if balustrade and a[1] == b[1] and abs(a[1] - (y0 + 0.15)) < 1e-6:
                continue   # the front gets a balustrade instead
            wall(self.T, a, b, top, top + parapet, 0.3, mat)
        band(self.T, x0, x1, y0, y1, top + parapet, top + parapet + 0.12, 0.06, 0.36, M['stone'], {})   # the coping
        if balustrade:   # stone posts between a base and a rail along the front
            self.T.box(((x0 + x1) / 2, y0 + 0.15, top + 0.1), (x1 - x0, 0.36, 0.2), M['stone'])
            self.T.box(((x0 + x1) / 2, y0 + 0.15, top + parapet - 0.06), (x1 - x0, 0.4, 0.12), M['stone'])
            x = x0 + 0.3
            while x < x1 - 0.2:
                self.T.cyl((x, y0 + 0.15, top + 0.2 + (parapet - 0.32) / 2), 0.07, parapet - 0.32, M['stone'], n=10, r2=0.05)
                x += 0.32

    def finish(self):
        n = self.n
        self.P.build(coll(n), bevel=0.012)
        self.W.build(coll(n + 'Win'), bevel=0.004)
        self.B.build(coll(n + 'Back'), bevel=0.0)
        self.T.build(coll(n + 'Trim'), bevel=0.012)


def win(c, w, z0, z1, **opts):
    return (c, w, z0, z1, opts)


# ================================================================= props (built once, placed many times)
def prop_bench():
    """A park bench, facing +y: oak slats on two iron side frames."""
    P = K.Prop('bench')
    for y in (-0.14, 0.0, 0.14):
        P.box((0, y, 0.45), (1.8, 0.11, 0.04), M['oak'])
    for z in (0.62, 0.78):
        P.box((0, -0.24, z), (1.8, 0.035, 0.11), M['oak'])
    for x in (-0.8, 0.8):
        P.box((x, 0.15, 0.22), (0.05, 0.05, 0.44), M['iron'])
        P.box((x, -0.22, 0.43), (0.05, 0.05, 0.86), M['iron'])
        P.box((x, -0.03, 0.42), (0.05, 0.42, 0.04), M['iron'])
        P.box((x, -0.01, 0.66), (0.05, 0.46, 0.04), M['iron'])
    return P.mesh(bevel=0.008)


def prop_lamppost():
    P = K.Prop('lamppost')
    P.cyl((0, 0, 0.25), 0.17, 0.5, M['iron'], n=16, r2=0.12)
    P.cyl((0, 0, 2.1), 0.065, 3.2, M['iron'], n=12, r2=0.05)
    P.cyl((0, 0, 3.72), 0.12, 0.08, M['iron'], n=12)
    P.box((0, 0, 3.98), (0.3, 0.3, 0.44), M['lamp'])
    for (dx, dy) in ((-0.16, -0.16), (0.16, -0.16), (0.16, 0.16), (-0.16, 0.16)):
        P.box((dx, dy, 3.98), (0.035, 0.035, 0.48), M['iron'])
    P.box((0, 0, 4.29), (0.44, 0.44, 0.18), M['iron'], taper=(0.25, 0.25))
    P.cyl((0, 0, 4.45), 0.03, 0.18, M['iron'], n=8)
    return P.mesh(bevel=0.006)


def prop_chair():
    """A wooden library chair facing +y (its back at -y)."""
    P = K.Prop('chair')
    P.box((0, 0, 0.455), (0.44, 0.42, 0.05), M['dark_wood'])
    for (x, y) in ((-0.19, 0.18), (0.19, 0.18), (-0.19, -0.18), (0.19, -0.18)):
        P.box((x, y, 0.215), (0.04, 0.04, 0.43), M['dark_wood'])
    for x in (-0.19, 0.19):
        P.box((x, -0.19, 0.72), (0.045, 0.04, 0.5), M['dark_wood'])
    P.box((0, -0.19, 0.94), (0.44, 0.045, 0.08), M['dark_wood'])
    for x in (-0.09, 0.0, 0.09):
        P.box((x, -0.19, 0.7), (0.025, 0.025, 0.4), M['dark_wood'])
    return P.mesh(bevel=0.006)


def prop_office_chair():
    """A desk chair on five feet, facing +y."""
    P = K.Prop('office_chair')
    P.box((0, 0.02, 0.47), (0.46, 0.44, 0.07), M['fabric'])
    P.box((0, -0.21, 0.78), (0.42, 0.06, 0.5), M['fabric'])
    P.box((0, -0.19, 0.55), (0.06, 0.04, 0.2), M['iron'])
    P.cyl((0, 0, 0.27), 0.03, 0.34, M['metal'], n=10)
    for i in range(5):
        a = i * 2 * math.pi / 5
        P.beam((0, 0, 0.1), (0.28 * math.cos(a), 0.28 * math.sin(a), 0.05), 0.04, 0.03, M['iron'])
        P.cyl((0.28 * math.cos(a), 0.28 * math.sin(a), 0.03), 0.025, 0.05, M['dark'], n=8)
    return P.mesh(bevel=0.005)


def prop_tree(seed, h=7.0):
    r = random.Random(seed)
    P = K.Prop('tree')
    P.cyl((0, 0, h * 0.25), 0.18, h * 0.5, M['bark'], n=12, r2=0.12)
    for i in range(r.randint(3, 4)):
        a = r.uniform(0, 6.28)
        P.cyl((math.cos(a) * 0.4, math.sin(a) * 0.4, h * 0.52), 0.06, 1.2, M['bark'], n=8, r2=0.03)
    return P.mesh(bevel=0.01)


def leaf_blob(mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
    ob = bpy.context.object
    r = random.Random(3)
    for v in ob.data.vertices:
        v.co *= 1 + r.uniform(-0.08, 0.08)
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
    ob.data.materials.append(mat)
    me = ob.data
    bpy.data.objects.remove(ob)
    return me


BENCH, LAMPPOST, CHAIR, OFFICE_CHAIR = prop_bench(), prop_lamppost(), prop_chair(), prop_office_chair()
TRUNK = prop_tree(1)
LEAF, LEAF2 = leaf_blob(M['leaves']), leaf_blob(M['leaves2'])


def tree(cl, x, y, seed, h=7.0):
    """A tree: a trunk and a crown of overlapping leafy blobs."""
    r = random.Random(seed)
    K.place(TRUNK, cl, (x, y, 0), r.uniform(0, 360), scale=(h / 7.0,) * 3)
    for i in range(7):
        a, rr = r.uniform(0, 6.28), r.uniform(0.0, 1.4) * h / 7
        z = h * 0.62 + r.uniform(-0.6, 1.2)
        s = r.uniform(1.4, 2.1) * (h / 6.5)
        K.place(LEAF2 if i % 2 else LEAF, cl, (x + math.cos(a) * rr, y + math.sin(a) * rr, z), r.uniform(0, 360), scale=(s, s, s * 0.85))


def face_to(x, y, tx, ty):
    """The turn (degrees) that makes a prop built facing +y face the point (tx, ty)."""
    return math.degrees(math.atan2(ty - y, tx - x)) - 90.0


def shelf_books(P, x0, x1, y, z0, z1, nrm, rot):
    """One shelf's painted book spines across x0..x1 (along the shelf) at depth y, between heights z0 and z1."""
    P.card(((x0 + x1) / 2, y, (z0 + z1) / 2) if rot == 0 else (y, (x0 + x1) / 2, (z0 + z1) / 2), nrm, abs(x1 - x0), z1 - z0,
           art(f'spines{rng.randrange(4)}'))


# ================================================================= the buildings
def main_hall():
    """The Main Hall (north side of the quad): three storeys of sandstone, a columned portico with a pediment, and the
    clock tower rising behind it (its belfry with a bell, a copper spire); banners beside the portico."""
    x0, x1, y0, y1 = -22.0, 22.0, 16.0, 30.0
    bays = [-19.0, -15.5, -12.0, -8.5, 8.5, 12.0, 15.5, 19.0]
    front = [win(c, 1.6, k * 4.2 + 1.0, k * 4.2 + 3.4) for k in range(3) for c in bays] + [win(0.0, 1.8, 5.4, 7.8, rows=3)]
    back = [win(c, 1.6, k * 4.2 + 1.0, k * 4.2 + 3.4) for k in range(3) for c in bays + [-5.0, 0.0, 5.0]]
    ends = [win(c, 1.6, k * 4.2 + 1.0, k * 4.2 + 3.4) for k in range(3) for c in (19.5, 23.0, 26.5)]
    b = Building('MainHall', x0, x1, y0, y1, 13.0, M['sandstone'], {'S': front, 'N': back, 'W': ends, 'E': ends},
                 doors=[('S', 0.0, 2.8, 4.4, False)], strings=(4.2, 8.4), parapet=0.9, balustrade=True)
    T = b.T
    # the portico: three steps, four columns, an entablature and a pediment with the crest
    for k in range(3):
        T.box((0, 12.4 + 0.35 * k + (16.0 - 12.4 - 0.35 * k) / 2, 0.09 + 0.18 * k), (13.2 - 0.6 * k, 16.0 - 12.4 - 0.35 * k, 0.18 + 0.002 * k), M['stone'])
    for x in (-4.8, -1.6, 1.6, 4.8):
        T.box((x, 13.95, 0.74), (0.95, 0.95, 0.4), M['stone'])
        T.cyl((x, 13.95, 0.94 + 3.65), 0.38, 7.3, M['stone'], n=24, r2=0.34)
        T.box((x, 13.95, 8.39), (0.95, 0.95, 0.3), M['stone'])
    T.box((0, 14.62, 9.02), (11.4, 2.76, 0.96), M['stone'])
    T.box((0, 14.62, 10.4), (11.4, 2.7, 1.8), M['stone'], taper=(0.02, 1.0))
    T.card((0, 13.255, 10.0), (0, -1, 0), 1.3, 1.3, art('crest', alpha=True))
    for x in (-6.6, 6.6):   # Zaxford banners hanging on the facade
        T.card((x, 15.93, 7.0), (0, -1, 0), 1.3, 3.16, art('banner_zaxford', alpha=True))
        T.box((x, 15.95, 8.66), (1.5, 0.08, 0.06), M['iron'])
    # the clock tower: a solid shaft, a belfry with a bell, a cornice, a copper spire, four clock faces
    tx0, tx1, ty0, ty1 = -3.2, 3.2, 17.0, 23.4
    T.box((0, (ty0 + ty1) / 2, 12.9 + 5.55), (6.4, 6.4, 11.1), M['sandstone'])
    band(T, tx0, tx1, ty0, ty1, 15.9, 16.2, 0.08, 0.05, M['stone'], {})
    band(T, tx0, tx1, ty0, ty1, 23.6, 24.1, 0.16, 0.05, M['stone'], {})
    T.box((0, (ty0 + ty1) / 2, 24.05), (6.1, 6.1, 0.1), M['stone'])
    for (a, bb) in (((tx0, ty0 + 0.3), (tx1, ty0 + 0.3)), ((tx0, ty1 - 0.3), (tx1, ty1 - 0.3)), ((tx0 + 0.3, ty0 + 0.6), (tx0 + 0.3, ty1 - 0.6)),
                    ((tx1 - 0.3, ty0 + 0.6), (tx1 - 0.3, ty1 - 0.6))):
        L = math.hypot(bb[0] - a[0], bb[1] - a[1])
        wall(T, a, bb, 24.1, 28.0, 0.6, M['sandstone'], [(L / 2 - 1.75, L / 2 - 0.45, 24.8, 27.4), (L / 2 + 0.45, L / 2 + 1.75, 24.8, 27.4)])
    T.cyl((0, (ty0 + ty1) / 2, 25.6), 0.95, 1.3, M['brass'], n=24, r2=0.55)
    T.box((0, (ty0 + ty1) / 2, 26.6), (2.4, 0.2, 0.2), M['dark_wood'])
    band(T, tx0, tx1, ty0, ty1, 28.0, 28.45, 0.25, 0.05, M['stone'], {})
    T.box((0, (ty0 + ty1) / 2, 28.5), (6.9, 6.9, 0.1), M['stone'])
    T.box((0, (ty0 + ty1) / 2, 28.55 + 2.6), (6.6, 6.6, 5.2), M['copper'], taper=(0.03, 0.03))
    T.cyl((0, (ty0 + ty1) / 2, 34.1), 0.06, 1.4, M['brass'], n=8)
    T.cyl((0, (ty0 + ty1) / 2, 33.85), 0.16, 0.3, M['brass'], n=12)
    cy = (ty0 + ty1) / 2
    for (c, nrm, axis) in (((0, ty0, 20.0), (0, -1, 0), 'y'), ((0, ty1, 20.0), (0, 1, 0), 'y'), ((tx0, cy, 20.0), (-1, 0, 0), 'x'),
                           ((tx1, cy, 20.0), (1, 0, 0), 'x')):
        n_ = Vector(nrm)
        T.cyl(tuple(Vector(c) + n_ * 0.05), 1.85, 0.14, M['stone'], axis=axis, n=40)
        T.card(tuple(Vector(c) + n_ * 0.125), nrm, 3.1, 3.1, art('clock_face', rough=0.3))
    b.finish()
    cam('exterior', 'tower', (2.0, 6.0, 1.6), (0.0, 20.0, 17.0), 18)
    mark('exterior', 'hall_steps', 0.0, 13.0, 0.54, 180)
    mark('exterior', 'hall_steps_sit', -2.6, 12.75, 0.36, 180, sit=True)


def library():
    """The library (west side of the quad) and its reading room: one double-height room inside red brick, tall windows
    on the quad and at both ends, a wall of bookcases six metres high with a ladder, stacks of free-standing bookcases,
    long reading tables with green lamps, globe pendants, the circulation desk by the doors."""
    x0, x1, y0, y1, h = -34.0, -20.0, -14.0, 14.0, 10.0
    tall = dict(cols=3, rows=6)
    b = Building('Library', x0, x1, y0, y1, h, M['brick'],
                 {'E': [win(c, 2.2, 1.2, 7.6, **tall) for c in (-11.0, -6.5, 6.5, 11.0)] + [win(0.0, 2.6, 4.6, 7.6, cols=3, rows=3)],
                  'N': [win(c, 2.0, 1.2, 7.6, **tall) for c in (-30.5, -23.5)], 'S': [win(c, 2.0, 1.2, 7.6, **tall) for c in (-30.5, -23.5)]},
                 doors=[('E', 0.0, 2.6, 3.6, True)])
    T = b.T
    for dy in (-1.65, 1.65):   # a stone surround at the doors and the name above them
        T.box((x1 + 0.1, dy, 1.95), (0.2, 0.5, 3.9), M['stone'])
    T.box((x1 + 0.12, 0.0, 4.1), (0.24, 3.9, 0.55), M['stone'])
    K.text3d(coll('LibraryTrim'), 'library_name', 'LIBRARY', (x1 + 0.245, 0.0, 4.1), 0.46, M['brass'], depth=0.05, rot=(90, 0, 90),
             font=os.path.join(FONTS, 'Oswald-Bold.ttf'))
    b.finish()

    n = 'library'
    cl = coll(n)
    P = K.Prop(n)
    ix0, ix1, iy0, iy1, H = x0 + WT, x1 - WT, y0 + WT, y1 - WT, 9.4
    P.box(((ix0 + ix1) / 2, (iy0 + iy1) / 2, -0.05), (ix1 - ix0 + 0.02, iy1 - iy0 + 0.02, 0.1), M['parquet'])
    P.box(((ix0 + ix1) / 2, (iy0 + iy1) / 2, H + 0.05), (ix1 - ix0 + 0.02, iy1 - iy0 + 0.02, 0.1), M['ceiling'])
    y = iy0 + 1.2
    while y < iy1 - 0.5:   # dark beams across the ceiling
        P.box(((ix0 + ix1) / 2, y, H - 0.17), (ix1 - ix0, 0.28, 0.34), M['dark_wood'])
        y += 3.0
    # dark wood wainscot under the windows (not across the doors)
    for (a, bb, gap) in (((ix1 - 0.02, iy0), (ix1 - 0.02, iy1), [(13.6 - 1.4, 13.6 + 1.4, 0, 2)]), ((ix0, iy1 - 0.02), (ix1, iy1 - 0.02), []),
                         ((ix0, iy0 + 0.02), (ix1, iy0 + 0.02), [])):
        wall(P, a, bb, 0.0, 1.1, 0.04, M['dark_wood'], gap)
    # the great bookcase along the west wall: uprights, shelves, a cornice, painted spines, a ladder on a rail
    bx = ix0 + 0.24
    P.box((bx, 0.0, 6.35), (0.5, iy1 - iy0 - 1.2, 0.3), M['dark_wood'])
    y = iy0 + 0.6
    while y < iy1 - 0.55:
        P.box((bx, y, 3.1), (0.46, 0.05, 6.2), M['dark_wood'])
        y += 1.0
    yb = y - 1.0
    for k in range(15):
        z = 0.12 + k * 0.41
        P.box((bx, 0.0, z), (0.46, iy1 - iy0 - 1.2, 0.03), M['dark_wood'])
        if k < 14:
            yy = iy0 + 0.6
            while yy < yb - 0.01:
                shelf_books(P, yy + 0.03, yy + 0.97, bx + 0.08, z + 0.016, z + 0.39, (1, 0, 0), 90)
                yy += 1.0
    P.box((bx + 0.3, 0.0, 6.05), (0.03, iy1 - iy0 - 1.4, 0.03), M['brass'])
    for dy in (-0.25, 0.25):
        P.beam((bx + 0.95, 3.0 + dy, 0.0), (bx + 0.36, 3.0 + dy, 6.0), 0.05, 0.07, M['oak'])
    for k in range(1, 19):
        f = k / 19
        P.box((bx + 0.95 - 0.59 * f, 3.0, 6.0 * f), (0.04, 0.5, 0.04), M['oak'])
    # free-standing stacks, north and south of the reading area (double-sided)
    for sy in (8.4, 11.2, -8.4, -11.2):
        sx0, sx1 = ix0 + 1.6, ix0 + 8.6
        P.box(((sx0 + sx1) / 2, sy, 2.35), (sx1 - sx0 + 0.1, 0.62, 0.1), M['dark_wood'])
        for xx in (sx0, sx1):
            P.box((xx, sy, 1.15), (0.06, 0.62, 2.3), M['dark_wood'])
        P.box(((sx0 + sx1) / 2, sy, 1.15), (sx1 - sx0, 0.03, 2.3), M['dark_wood'])
        for k in range(5):
            z = 0.1 + k * 0.45
            P.box(((sx0 + sx1) / 2, sy, z), (sx1 - sx0, 0.6, 0.03), M['dark_wood'])
            bw = (sx1 - sx0 - 0.07) / 7
            for i in range(7):
                xa = sx0 + 0.035 + i * bw
                for side in (-1, 1):
                    shelf_books(P, xa + 0.004, xa + bw - 0.004, sy + side * 0.2, z + 0.016, z + 0.43, (0, side, 0), 0)
        mark(n, f'stack_{sy:+.1f}', (sx0 + sx1) / 2, sy + (0.95 if sy > 0 else -0.95), 0.0, 0)
    # reading tables with green banker's lamps and chairs
    for t, ty in enumerate((-4.0, 0.0, 4.0)):
        tx = ix0 + 5.1
        P.box((tx, ty, 0.765), (5.0, 1.3, 0.06), M['dark_wood'])
        for (lx, ly) in ((-2.3, -0.5), (2.3, -0.5), (-2.3, 0.5), (2.3, 0.5)):
            P.box((tx + lx, ty + ly, 0.37), (0.09, 0.09, 0.74), M['dark_wood'])
        P.box((tx, ty, 0.12), (4.6, 0.06, 0.06), M['dark_wood'])
        for lx in (-1.6, 0.0, 1.6):
            P.cyl((tx + lx, ty, 0.81), 0.08, 0.03, M['brass'], n=16)
            P.cyl((tx + lx, ty, 0.98), 0.012, 0.34, M['brass'], n=8)
            P.cyl((tx + lx, ty, 1.16), 0.075, 0.34, M['lamp_green'], axis='x', n=16)
            lt = K.point_light(cl, f'banker_{t}_{lx:+.0f}', (tx + lx, ty, 1.05), 12.0, (1.0, 0.82, 0.55), radius=0.05)
            lt['base'] = 6.0
        for i, cx in enumerate((-2.0, -1.0, 0.0, 1.0, 2.0)):
            for side in (-1, 1):
                cyy = ty + side * 0.95
                K.place(CHAIR, cl, (tx + cx, cyy, 0.0), face_to(tx + cx, cyy, tx + cx, ty))
                mark(n, f'chair_{t}_{"n" if side > 0 else "s"}{i}', tx + cx, cyy, 0.0, 180 if side > 0 else 0, sit=True)
    # the circulation desk by the doors, a computer, a stack of returns
    P.box((ix1 - 2.0, -2.7, 0.52), (2.6, 0.7, 1.04), M['oak'])
    P.box((ix1 - 2.0, -2.7, 1.065), (2.75, 0.85, 0.05), M['dark_wood'])
    P.box((ix1 - 2.5, -2.85, 1.3), (0.5, 0.04, 0.32), M['screen'])
    P.box((ix1 - 2.5, -2.82, 1.12), (0.08, 0.08, 0.1), M['dark'])
    for k in range(5):
        P.box((ix1 - 1.3, -2.6, 1.11 + k * 0.05), (0.32 - k * 0.02, 0.24, 0.045), M['book'], rot=rng.uniform(-8, 8))
    mark(n, 'librarian', ix1 - 2.0, -3.5, 0.0, 0)
    mark(n, 'entrance', ix1 - 1.4, 0.0, 0.0, 90)
    # a clock between the north windows, paintings on the south wall
    P.cyl((-27.0, iy1 - 0.04, 6.0), 0.75, 0.06, M['dark_wood'], axis='y', n=40)
    P.card((-27.0, iy1 - 0.075, 6.0), (0, -1, 0), 1.3, 1.3, art('clock_face', rough=0.3))
    for (px, pic) in ((-27.0, 'painting0'),):
        P.box((px, iy0 + 0.04, 4.8), (1.6, 0.06, 2.0), M['brass'])
        P.card((px, iy0 + 0.075, 4.8), (0, 1, 0), 1.4, 1.8, art(pic, rough=0.6))
    # globe pendants over the tables, soft fill from above
    for ty in (-4.0, 0.0, 4.0):
        for lx in (-1.6, 1.6):
            P.cyl((ix0 + 5.1 + lx, ty, (H + 6.0) / 2), 0.012, H - 6.0, M['brass'], n=6)
            P.cyl((ix0 + 5.1 + lx, ty, 5.85), 0.3, 0.42, M['warm_glow'], n=20, r2=0.22)
    for lx in (-30.0, -24.5):
        for ly in (-10.5, -3.5, 3.5, 10.5):
            lt = K.area_light(cl, f'lib_fill_{lx:+.0f}_{ly:+.0f}', (lx, ly, H - 0.6), 160.0, 3.0, (1.0, 0.93, 0.82), size_y=2.0, shadow=False)
            lt['base'] = 160.0
    P.build(cl, bevel=0.008)
    cam(n, 'wide', (-21.2, -12.8, 3.6), (-29.5, 3.0, 2.0), 18)
    cam(n, 'table', (-25.4, -1.5, 1.4), (-29.5, 0.5, 1.0), 24)
    cam(n, 'stacks', (-24.4, 9.8, 1.6), (-32.0, 9.8, 1.4), 22)
    cam(n, 'windows', (-32.6, -12.6, 2.2), (-21.0, 2.0, 4.2), 18)
    cam(n, 'entrance', (-29.8, 1.6, 1.7), (-20.4, -0.6, 2.2), 22)


def lecture_hall():
    """The lecture building (east side of the quad) and its big tiered lecture hall: 12 rows of desks and red seats
    rising to a back landing, a stage with a long bench and a lectern, a projection screen between two boards, wood
    panelling, high windows on both sides, acoustic panels, light strips."""
    x0, x1, y0, y1, h = 20.0, 34.0, -14.0, 14.0, 10.0
    high = dict(cols=2, rows=4)
    b = Building('Lecture', x0, x1, y0, y1, h, M['brick'],
                 {'W': [win(c, 2.2, 4.6, 8.6, **high) for c in (-8.0, -4.0, 0.0, 4.0, 8.0)] + [win(12.0, 1.8, 1.0, 3.4), win(12.0, 1.8, 5.6, 8.0),
                                                                                             win(-12.0, 1.8, 5.6, 8.0)],
                  'E': [win(c, 2.2, 4.6, 8.6, **high) for c in (-4.0, 4.0)] + [win(c, 1.8, z, z + 2.4) for c in (-12.0, 12.0) for z in (1.0, 5.6)],
                  'N': [win(c, 1.8, z, z + 2.4) for c in (24.0, 30.0) for z in (1.0, 5.6)],
                  'S': [win(c, 1.8, z, z + 2.4) for c in (24.0, 30.0) for z in (1.0, 5.6)]},
                 doors=[('W', -12.0, 2.4, 3.0, True)])
    T = b.T
    T.box((x0 - 0.12, -12.0, 3.45), (0.24, 3.3, 0.5), M['stone'])
    K.text3d(coll('LectureTrim'), 'lecture_name', 'LECTURE HALLS', (x0 - 0.245, -12.0, 3.45), 0.36, M['brass'], depth=0.05, rot=(90, 0, -90),
             font=os.path.join(FONTS, 'Oswald-Bold.ttf'))
    T.card((x0 - 0.03, 10.2, 6.4), (-1, 0, 0), 1.2, 2.92, art('banner_zaxford', alpha=True))
    b.finish()

    n = 'lecture'
    cl = coll(n)
    P = K.Prop(n)
    ix0, ix1, ry0, ry1, H = x0 + WT, x1 - WT, -10.0, 10.0, 9.4
    P.box(((ix0 + ix1) / 2, 0.0, -0.05), (ix1 - ix0 + 0.02, ry1 - ry0, 0.1), M['carpet'])
    P.box(((ix0 + ix1) / 2, 0.0, H + 0.05), (ix1 - ix0 + 0.02, ry1 - ry0 + 0.3, 0.1), M['ceiling'])
    for yy, s in ((ry0, -1), (ry1, 1)):   # the end walls inside the building
        P.box(((ix0 + ix1) / 2, yy + s * 0.075, H / 2), (ix1 - ix0 + 0.02, 0.15, H + 0.1), M['plaster'])
    # the stage, the floor before it, the tiers and the back landing
    P.box(((ix0 + ix1) / 2, ry0 + 1.7, 0.2), (ix1 - ix0 + 0.02, 3.4, 0.4), M['parquet'])
    rows = 12
    for r in range(rows + 1):
        ya = -5.6 + r * 0.95
        yb = ry1 if r == rows else ya + 0.95
        zt = 0.3 + 0.3 * r
        P.box(((ix0 + ix1) / 2, (ya + yb) / 2, zt / 2), (ix1 - ix0 + 0.02, yb - ya, zt), M['carpet'])
    # desks and seats on every row (two blocks between three aisles)
    blocks = ((ix0 + 1.2, ix0 + 5.6), (ix1 - 5.6, ix1 - 1.2))
    for r in range(rows):
        ya, zr = -5.6 + r * 0.95, 0.3 + 0.3 * r
        for bi, (bx0, bx1) in enumerate(blocks):
            P.box(((bx0 + bx1) / 2, ya + 0.255, zr + 0.74), (bx1 - bx0, 0.35, 0.04), M['oak'])
            P.box(((bx0 + bx1) / 2, ya + 0.1, zr + 0.36), (bx1 - bx0, 0.03, 0.72), M['dark_wood'])
            for i in range(8):
                x = bx0 + 0.275 + i * 0.55
                P.box((x, ya + 0.69, zr + 0.44), (0.46, 0.42, 0.08), M['seat'])
                P.box((x, ya + 0.9, zr + 0.74), (0.46, 0.06, 0.52), M['seat'])
                P.cyl((x, ya + 0.69, zr + 0.2), 0.035, 0.4, M['iron'], n=8)
                mark(n, f'seat_{r}_{bi}{i}', x, ya + 0.69, zr, 180, sit=True)
    # the stage: a long bench with a laptop, a lectern with a microphone
    P.box((27.0, -8.3, 0.9), (5.0, 0.8, 1.0), M['oak'])
    P.box((27.0, -8.3, 1.425), (5.1, 0.9, 0.05), M['dark_wood'])
    P.box((26.2, -8.2, 1.46), (0.36, 0.25, 0.02), M['laptop'])
    P.box((26.2, -8.33, 1.6), (0.36, 0.02, 0.24), M['laptop'])
    P.box((31.0, -7.8, 1.0), (0.62, 0.5, 1.2), M['oak'])
    P.box((31.0, -7.8, 1.63), (0.7, 0.58, 0.05), M['dark_wood'])
    P.beam((31.1, -7.7, 1.66), (31.0, -7.45, 1.95), 0.015, 0.015, M['iron'])
    P.cyl((31.0, -7.43, 1.97), 0.02, 0.06, M['dark'], n=8)
    mark(n, 'lecturer', 30.95, -7.15, 0.4, 0)
    mark(n, 'bench', 27.6, -7.5, 0.4, 0)
    # the screen between two boards, a black border; a clock and exit signs at the back
    P.box((27.0, ry0 + 0.016, 4.15), (7.2, 0.03, 4.14), M['screen'])
    P.card((27.0, ry0 + 0.034, 4.15), (0, 1, 0), 7.0, 3.94, art('slide_psych', emit=0.9, rough=0.4))
    for (bxc, pic) in ((22.1, 'chalkboard_calc'), (31.9, 'whiteboard_math')):
        P.box((bxc, ry0 + 0.025, 2.4), (2.56, 0.05, 2.36), M['dark_wood'])
        P.card((bxc, ry0 + 0.052, 2.4), (0, 1, 0), 2.4, 2.2, art(pic, rough=0.25))
    P.cyl((27.0, ry1 - 0.04, 7.6), 0.55, 0.06, M['dark'], axis='y', n=40)
    P.card((27.0, ry1 - 0.075, 7.6), (0, -1, 0), 1.0, 1.0, art('clock_face', rough=0.3))
    for dx in (22.6, 31.4):   # doors out of the back landing
        P.box((dx, ry1 - 0.03, 3.9 + 1.15), (1.6, 0.06, 2.3), M['door_wood'])
        P.box((dx, ry1 - 0.02, 3.9 + 1.2), (1.8, 0.03, 2.45), M['dark'])
        P.box((dx, ry1 - 0.05, 6.55), (0.5, 0.04, 0.2), M['white'])
        P.card((dx, ry1 - 0.075, 6.55), (0, -1, 0), 0.46, 0.18, art('exit', emit=2.0, rough=0.4))
    # wood panelling on the long walls, acoustic panels on the east wall
    for (xx, s) in ((ix0 + 0.02, 1), (ix1 - 0.02, -1)):
        P.box((xx, 0.0, 2.15), (0.04, ry1 - ry0, 4.3), M['dark_wood'])
    for cy in (-8.0, 0.0, 8.0):
        P.box((ix1 - 0.06, cy, 6.6), (0.08, 2.4, 3.2), M['fabric'])
    # light strips and soft light from above
    for lx in (22.5, 25.5, 28.5, 31.5):
        P.box((lx, 0.0, H - 0.03), (0.16, ry1 - ry0 - 1.0, 0.05), M['light'])
    for lx in (22.6, 27.0, 31.4):
        for ly in (-6.0, 0.0, 6.0):
            lt = K.area_light(cl, f'lec_fill_{lx:.0f}_{ly:+.0f}', (lx, ly, H - 0.4), 120.0, 3.0, (1.0, 0.96, 0.9), size_y=4.0, shadow=False)
            lt['base'] = 120.0
    P.build(cl, bevel=0.006)
    cam(n, 'from_back', (27.0, 9.4, 6.0), (27.0, -8.0, 2.4), 22)
    cam(n, 'stage', (24.6, -8.9, 1.95), (27.8, 4.0, 3.2), 20)
    cam(n, 'aisle', (32.0, 8.5, 5.6), (25.5, -7.0, 2.2), 20)
    cam(n, 'center_aisle', (27.0, 1.4, 4.0), (27.0, -9.0, 2.6), 22)   # (keep cameras half a metre from things: see README)
    cam(n, 'screen', (27.0, -2.0, 2.6), (27.0, -10.0, 4.0), 24)


def dorm():
    """The dorm block (south-west corner of the quad), four storeys of brick, and one two-person room on the third
    floor whose window looks out over the quad: two beds, two desks under the window, wardrobes, posters, a pennant,
    fairy lights, a rug, a mini fridge."""
    x0, x1, y0, y1 = -22.0, -4.0, -30.0, -18.0
    bays = (-20.2, -16.6, -13.0, -9.4, -5.8)
    front = [win(c, 1.4, 3.1 * k + 0.8, 3.1 * k + 2.3, rows=2) for k in range(4) for c in bays if not (k == 0 and c == -13.0)]
    ends = [win(c, 1.4, 3.1 * k + 0.8, 3.1 * k + 2.3, rows=2) for k in range(4) for c in (-27.5, -24.0, -20.5)]
    b = Building('Dorm', x0, x1, y0, y1, 12.4, M['brick'], {'N': front, 'S': [win(c, 1.4, 3.1 * k + 0.8, 3.1 * k + 2.3, rows=2) for k in range(4) for c in bays],
                                                          'W': ends, 'E': ends},
                 doors=[('N', -13.0, 1.6, 2.4, True)], strings=(3.1, 6.2, 9.3))
    T = b.T
    T.box((-13.0, y1 + 0.75, 2.75), (2.4, 1.5, 0.12), M['stone'])   # a canopy over the door
    K.text3d(coll('DormTrim'), 'dorm_name', 'HALL C', (-13.0, y1 + 0.045, 2.55), 0.22, M['dark'], depth=0.03, rot=(90, 0, 180),
             font=os.path.join(FONTS, 'Oswald-Bold.ttf'))
    b.finish()

    n = 'dorm'
    cl = coll(n)
    P = K.Prop(n)
    rx0, rx1, ry0, ry1, z0, H = -14.75, -11.25, -22.9, y1 - WT, 6.2, 2.7
    zt = z0 + H
    P.box(((rx0 + rx1) / 2, (ry0 + ry1) / 2, z0 - 0.05), (rx1 - rx0 + 0.2, ry1 - ry0 + 0.02, 0.1), M['floor_wood'])
    P.box(((rx0 + rx1) / 2, (ry0 + ry1) / 2, zt + 0.05), (rx1 - rx0 + 0.2, ry1 - ry0 + 0.02, 0.1), M['ceiling'])
    P.box((rx0 - 0.05, (ry0 + ry1) / 2, z0 + H / 2), (0.1, ry1 - ry0 + 0.02, H + 0.2), M['plaster_dorm'])
    P.box((rx1 + 0.05, (ry0 + ry1) / 2, z0 + H / 2), (0.1, ry1 - ry0 + 0.02, H + 0.2), M['plaster_dorm'])
    P.box(((rx0 + rx1) / 2, ry0 - 0.05, z0 + H / 2), (rx1 - rx0 + 0.2, 0.1, H + 0.2), M['plaster_dorm'])
    wall(P, (rx0, ry1 - 0.02), (rx1, ry1 - 0.02), z0, zt, 0.04, M['plaster_dorm'], [(1.05, 2.45, 7.0, 8.5)])   # a painted coat on the window wall
    # the door in the south wall
    P.box((-13.0, ry0 + 0.03, z0 + 1.05), (0.9, 0.05, 2.1), M['door_wood'])
    P.box((-13.0, ry0 + 0.015, z0 + 1.1), (1.06, 0.03, 2.22), M['white'])
    P.cyl((-12.65, ry0 + 0.07, z0 + 1.0), 0.03, 0.05, M['brass'], axis='y', n=10)
    # two beds along the side walls, heads to the south
    for (bx0, bx1, duvet) in ((rx0 + 0.02, rx0 + 0.97, M['duvet1']), (rx1 - 0.97, rx1 - 0.02, M['duvet2'])):
        cx = (bx0 + bx1) / 2
        P.box((cx, -20.9, z0 + 0.18), (bx1 - bx0, 2.0, 0.36), M['oak'])
        P.box((cx, -20.9, z0 + 0.46), (bx1 - bx0 - 0.04, 1.96, 0.2), M['pillow'])
        P.box((cx, -20.7, z0 + 0.59), (bx1 - bx0 + 0.02, 1.56, 0.08), duvet)
        P.box((cx, -21.65, z0 + 0.63), (bx1 - bx0 - 0.2, 0.36, 0.14), M['pillow'])
        P.box((cx, -21.94, z0 + 0.5), (bx1 - bx0, 0.06, 1.0), M['oak'])
    mark(n, 'bed_a', rx0 + 0.5, -20.6, z0 + 0.12, 90, sit=True)
    mark(n, 'bed_b', rx1 - 0.5, -20.6, z0 + 0.12, -90, sit=True)
    # wardrobes in the south corners
    for wx in (rx0 + 0.46, rx1 - 0.46):
        P.box((wx, ry0 + 0.3, z0 + 1.0), (0.88, 0.58, 2.0), M['oak'])
        P.box((wx, ry0 + 0.6, z0 + 1.0), (0.02, 0.02, 1.9), M['dark'])
        for dx in (-0.06, 0.06):
            P.box((wx + dx, ry0 + 0.61, z0 + 1.05), (0.02, 0.03, 0.18), M['brass'])
    # desks under the window, chairs, a laptop, a lamp, books, a mug, a plant on the sill
    for (dx0, dx1) in ((rx0 + 0.02, rx0 + 1.25), (rx1 - 1.25, rx1 - 0.02)):
        cx = (dx0 + dx1) / 2
        P.box((cx, ry1 - 0.33, z0 + 0.74), (dx1 - dx0, 0.62, 0.04), M['oak'])
        for lx in (dx0 + 0.04, dx1 - 0.04):
            P.box((lx, ry1 - 0.33, z0 + 0.36), (0.04, 0.58, 0.72), M['oak'])
        K.place(OFFICE_CHAIR, cl, (cx, ry1 - 0.95, z0), 0.0)
    P.box((rx0 + 0.6, ry1 - 0.3, z0 + 0.77), (0.34, 0.24, 0.02), M['laptop'])
    P.box((rx0 + 0.6, ry1 - 0.18, z0 + 0.9), (0.34, 0.02, 0.24), M['laptop'])
    P.cyl((rx1 - 0.35, ry1 - 0.18, z0 + 0.77), 0.07, 0.02, M['dark'], n=12)
    P.beam((rx1 - 0.35, ry1 - 0.18, z0 + 0.78), (rx1 - 0.42, ry1 - 0.25, z0 + 1.15), 0.02, 0.02, M['dark'])
    P.cyl((rx1 - 0.48, ry1 - 0.32, z0 + 1.12), 0.07, 0.1, M['warm_glow'], n=12, r2=0.04)
    for k in range(4):
        P.box((rx1 - 0.9, ry1 - 0.2, z0 + 0.79 + k * 0.045), (0.26, 0.2, 0.04), M['book'], rot=rng.uniform(-10, 10))
    P.cyl((rx0 + 1.05, ry1 - 0.45, z0 + 0.82), 0.045, 0.1, M['mug'], n=14)
    P.cyl((-13.0, ry1 + 0.05, 7.08), 0.09, 0.14, M['pot'], n=12, r2=0.07)
    P.cyl((-13.0, ry1 + 0.05, 7.24), 0.14, 0.2, M['plant'], n=10, r2=0.05)
    mark(n, 'desk_a', rx0 + 0.63, ry1 - 0.95, z0, 0, sit=True)
    mark(n, 'desk_b', rx1 - 0.63, ry1 - 0.95, z0, 0, sit=True)
    # curtains, a rug, a mini fridge
    for cxx in (-13.85, -12.15):
        P.box((cxx, ry1 - 0.08, z0 + 1.6), (0.36, 0.06, 2.0), M['curtain'])
    P.box((-13.0, ry1 - 0.05, z0 + 2.6), (2.0, 0.03, 0.03), M['iron'])
    P.box((-13.0, -20.7, z0 + 0.006), (1.1, 1.9, 0.012), M['rug'])
    P.box((rx1 - 1.5, ry1 - 0.3, z0 + 0.3), (0.46, 0.5, 0.6), M['fridge'])
    # posters, a pennant and a map; fairy lights along the walls
    P.card((rx0 + 0.005, -21.0, 7.75), (1, 0, 0), 0.6, 0.8, art('poster_band'))
    P.card((rx1 - 0.005, -21.0, 7.75), (-1, 0, 0), 0.6, 0.8, art('poster_space'))
    P.card((rx0 + 0.005, -19.5, 8.15), (1, 0, 0), 1.0, 0.35, art('pennant_zaxford', alpha=True))
    P.card((rx1 - 0.005, -19.6, 7.85), (-1, 0, 0), 0.9, 0.58, art('poster_map'))
    for xx in (rx0 + 0.05, rx1 - 0.05):   # a wire in three swags along each long wall, a warm bulb every 20 cm
        pts = []
        for k in range(19):
            yy = ry0 + 0.6 + k * (ry1 - ry0 - 1.0) / 18
            sag = 0.1 * math.sin(math.pi * ((k % 6) / 6.0))
            pts.append((xx, yy, zt - 0.12 - sag))
        for a2, b2 in zip(pts, pts[1:]):
            P.beam(a2, b2, 0.008, 0.008, M['dark'])
        for (px, py, pz) in pts:
            P.cyl((px, py, pz - 0.04), 0.035, 0.06, M['warm_glow'], n=10)
    # the ceiling lamp and the room's light
    P.cyl((-13.0, -20.6, zt - 0.04), 0.25, 0.06, M['light'], n=24)
    for ly in (-21.6, -19.6):
        lt = K.area_light(cl, f'dorm_light_{ly:+.0f}', (-13.0, ly, zt - 0.15), 28.0, 1.2, (1.0, 0.9, 0.78), size_y=1.2, shadow=False)
        lt['base'] = 28.0
    P.build(cl, bevel=0.006)
    cam(n, 'wide', (-12.45, -21.95, 8.35), (-13.4, -18.6, 6.95), 17)
    cam(n, 'bed', (-12.3, -20.0, 7.35), (-14.4, -21.3, 6.85), 24)
    cam(n, 'desk', (-12.6, -20.6, 7.5), (-13.4, -18.4, 7.15), 24)
    cam(n, 'window', (-13.0, -20.4, 7.65), (-12.0, -8.0, 7.2), 26)
    mark(n, 'door', -13.0, ry0 + 0.6, z0, 0)
    mark(n, 'middle', -13.0, -20.6, z0, 0)


# ================================================================= the quad, the gate, the street
def grounds():
    cl = coll('Exterior')
    P = K.Prop('grounds')
    P.box((0, 0, -0.07), (600.0, 600.0, 0.1), M['grass'])
    for (cx, cy, sx, sy) in ((0, 14.0, 40.0, 4.0), (0, -15.0, 40.0, 6.0), (-18.0, 0, 4.0, 24.0), (18.0, 0, 4.0, 24.0)):
        P.box((cx, cy, -0.025), (sx, sy, 0.05), M['pavement'])
    P.box((0, 0, -0.025), (3.0, 24.0, 0.05), M['paving'])
    P.box((0, 0, -0.025), (32.0, 3.0, 0.05), M['paving'])
    P.cyl((0, 0, -0.036), 5.6, 0.08, M['paving'], n=48)
    P.box((0, -25.0, -0.025), (4.0, 14.0, 0.05), M['pavement'])
    # the fountain: a stone basin with a rim, water, a pedestal and an upper bowl
    P.cyl((0, 0, 0.15), 3.4, 0.3, M['stone'], n=48)
    for i in range(28):
        a = 2 * math.pi * (i + 0.5) / 28
        P.box((3.27 * math.cos(a), 3.27 * math.sin(a), 0.3), (0.76, 0.28, 0.6), M['stone'], rot=math.degrees(a) + 90)
    P.cyl((0, 0, 0.47), 3.16, 0.04, M['water'], n=48)
    P.cyl((0, 0, 0.95), 0.45, 1.3, M['stone'], n=24, r2=0.32)
    P.cyl((0, 0, 1.65), 1.05, 0.3, M['stone'], n=32, r2=1.4)
    P.cyl((0, 0, 1.815), 1.3, 0.03, M['water'], n=32)
    P.cyl((0, 0, 2.1), 0.16, 0.6, M['stone'], n=16, r2=0.1)
    P.cyl((0, 0, 2.46), 0.25, 0.12, M['stone'], n=16)
    P.build(cl, bevel=0.01)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        x, y = 4.7 * math.cos(a), 4.7 * math.sin(a)
        K.place(BENCH, cl, (x, y, 0.0), face_to(x, y, 0, 0))
        mark('exterior', f'bench_fountain{i}', x * 0.97, y * 0.97, 0.0, 0, sit=True)
    for (x, y, tx, ty) in ((2.6, 8.0, 0, 8.0), (-2.6, 8.0, 0, 8.0), (2.6, -8.0, 0, -8.0), (-2.6, -8.0, 0, -8.0), (10.0, 2.6, 10.0, 0),
                           (-10.0, 2.6, -10.0, 0), (10.0, -2.6, 10.0, 0), (-10.0, -2.6, -10.0, 0)):
        K.place(BENCH, cl, (x, y, 0.0), face_to(x, y, tx, ty))
        mark('exterior', f'bench_{x:+.0f}_{y:+.0f}', x, y, 0.0, 0, sit=True)
    mark('exterior', 'fountain_rim', 0.0, -3.45, 0.0, 180, sit=True)
    # lamp posts (the ones along the main path carry Zaxford banners)
    posts = [(sx * 2.3, sy * y) for sx in (-1, 1) for sy in (-1, 1) for y in (5.5, 10.5)]
    posts += [(sx * x, sy * 2.3) for sx in (-1, 1) for sy in (-1, 1) for x in (8.0, 13.5)]
    posts += [(sx * 18.0, sy * 13.6) for sx in (-1, 1) for sy in (-1, 1)]
    D = K.Prop('banners')
    for i, (x, y) in enumerate(posts):
        K.place(LAMPPOST, cl, (x, y, 0.0), 0.0)
        lt = K.point_light(cl, f'post_{i}', (x, y, 3.98), 0.0, (1.0, 0.78, 0.5), radius=0.15)
        lt['street'] = 60.0
        if abs(x) < 3 and abs(y) > 4:
            s = 1 if x > 0 else -1
            D.box((x + s * 0.35, y, 3.45), (0.7, 0.04, 0.04), M['iron'])
            D.card((x + s * 0.55, y + 0.025, 2.72), (0, 1, 0), 0.6, 1.46, art('banner_zaxford', alpha=True))
            D.card((x + s * 0.55, y - 0.025, 2.72), (0, -1, 0), 0.6, 1.46, art('banner_zaxford', alpha=True))
    D.build(cl, bevel=0.0)
    for (x, y, h, s) in ((-9.0, 7.5, 8.0, 11), (9.0, 7.5, 7.5, 12), (-9.0, -7.5, 7.0, 13), (9.0, -7.5, 8.5, 14), (-13.5, -9.5, 6.5, 15),
                         (13.5, 9.5, 6.5, 16), (13.5, -9.5, 7.0, 17), (-13.5, 9.5, 7.5, 18)):
        tree(cl, x, y, s, h)
    K.sun(cl, 'sun', (-0.5, 0.72, -0.42), energy=8.5)
    cam('exterior', 'quad_wide', (8.0, -15.2, 2.0), (-4.0, 14.0, 7.0), 18)
    cam('exterior', 'fountain', (4.2, -5.4, 1.5), (0.0, 1.0, 1.4), 26)
    cam('exterior', 'path', (0.0, -11.0, 1.6), (0.0, 12.0, 4.0), 24)
    cam('exterior', 'library_door', (-12.0, 4.0, 1.7), (-20.0, -1.0, 2.6), 24)
    cam('exterior', 'lecture_door', (12.0, -8.0, 1.7), (20.0, -12.0, 2.4), 24)
    cam('exterior', 'dorm_front', (-7.0, -9.0, 1.7), (-13.0, -18.0, 5.0), 22)
    mark('exterior', 'path_north', 0.0, 9.0, 0.0, 0)
    mark('exterior', 'path_south', 0.0, -9.0, 0.0, 180)
    mark('exterior', 'library_door', -17.5, -1.0, 0.0, -90)
    mark('exterior', 'lecture_door', 17.5, -11.0, 0.0, 90)


def gate_and_street():
    """The entrance: brick pillars with lamps and an iron arch carrying the ZAXFORD UNIVERSITY sign (both sides), low
    walls; south of it the street with its sidewalks."""
    cl = coll('Exterior')
    P = K.Prop('gate')
    gy = -18.3
    for x in (-2.55, 2.55):
        P.box((x, gy, 1.6), (0.9, 0.9, 3.2), M['brick'])
        P.box((x, gy, 3.32), (1.1, 1.1, 0.25), M['stone'])
        P.cyl((x, gy, 3.62), 0.24, 0.36, M['lamp'], n=20, r2=0.18)
        lt = K.point_light(cl, f'gate_lamp_{x:+.0f}', (x, gy, 3.7), 0.0, (1.0, 0.78, 0.5), radius=0.2)
        lt['street'] = 50.0
    P.box((0, gy, 4.05), (4.2, 0.12, 0.14), M['iron'])
    P.box((0, gy, 4.69), (4.6, 0.04, 1.2), M['iron'])
    P.card((0, gy - 0.025, 4.69), (0, -1, 0), 4.4, 1.08, art('sign_zaxford', rough=0.4))
    P.card((0, gy + 0.025, 4.69), (0, 1, 0), 4.4, 1.08, art('sign_zaxford', rough=0.4))
    for x in (-1.0, 1.0):
        P.beam((x * 2.0, gy, 3.45), (x * 1.0, gy, 4.0), 0.06, 0.06, M['iron'])
    P.box((9.5, gy, 0.6), (13.0, 0.3, 1.2), M['brick'])
    P.box((9.5, gy, 1.25), (13.2, 0.42, 0.1), M['stone'])
    P.build(cl, bevel=0.01)
    S = K.Prop('street')
    S.box((0, -38.0, -0.03), (600.0, 8.0, 0.06), M['asphalt'])
    for y in (-33.0, -43.0):
        S.box((0, y, 0.04), (600.0, 2.0, 0.16), M['pavement'])
    x = -60.0
    while x < 60.0:   # the centre line
        S.box((x, -38.0, 0.003), (2.5, 0.12, 0.012), M['white'])
        x += 5.0
    S.build(coll('Streets'), bevel=0.0)
    cam('exterior', 'gate', (0.6, -31.0, 1.7), (0.0, -10.0, 4.5), 22)
    mark('exterior', 'gate', 0.0, -20.0, 0.0, 180)


def surroundings():
    """Trees around the campus (no ink: far away, and cheap for the line tracing)."""
    cl = coll('Surroundings')
    r = random.Random(5)
    for i in range(26):
        a = 2 * math.pi * i / 26 + r.uniform(-0.08, 0.08)
        d = r.uniform(46, 62)
        x, y = d * math.cos(a), 6.0 + d * math.sin(a) * 0.8
        if -48 < y < -28:
            continue   # keep the street clear
        tree(cl, x, y, 100 + i, r.uniform(7.0, 10.0))
    K.exclude_from_lines(scene, cl)


def visibility():
    """What each area can see (kit3d.show_areas shows only that): a room sees its own walls and windows (not its own
    room cards or roof) and everything outside; outside sees every building with its room cards."""
    def others(skip):
        return [f'{b}{s}' for b in BUILDINGS if b != skip for s in ('', 'Win', 'Back', 'Trim')]
    near = {'exterior': ['Exterior', 'Streets'] + others(None),
            'library': ['library', 'Library', 'LibraryWin', 'Exterior', 'Streets'] + others('Library'),
            'lecture': ['lecture', 'Lecture', 'LectureWin', 'Exterior', 'Streets'] + others('Lecture'),
            'dorm': ['dorm', 'Dorm', 'DormWin', 'Exterior', 'Streets'] + others('Dorm')}
    scene['near'], scene['town_seen'] = json.dumps(near), json.dumps({})
    scene['floors'] = [0.0, 6.2]


main_hall()
library()
lecture_hall()
dorm()
grounds()
gate_and_street()
surroundings()
visibility()
K.time_of_day(scene, 'morning')
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
json.dump(dict(marks=MARKS, cams=CAMS, areas=list(C.keys())), open(os.path.splitext(os.path.abspath(OUT))[0] + '_marks.json', 'w'), indent=1)
print('saved', OUT, 'objects', len(bpy.data.objects), 'lights', len([o for o in bpy.data.objects if o.type == 'LIGHT']))
