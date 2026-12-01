"""The two period sets of the Louis Braille story, in the same 3D look as the school (lib/kit3d: real-scale props with
ink edges, Poly Haven textures, Freestyle outlines, the time-of-day lighting):
- WORKSHOP: his father's harness-making workshop in Coupvray, 1812 (x 0..7, y 0..6): plank floor, timber beams, a
  window on the east wall, the workbench with leather and tools (the awl), harness straps and a horse collar on the
  wall, a saddle on its stand, a little stool, a barrel, a hanging lantern.
- CLASSROOM: a classroom of the Royal Institute for Blind Youth in Paris, 1819-1824 (x 40..52, y 0..8): tall windows
  on the east wall, oak wainscot, long tables and benches, giant embossed books (one open, with raised letters), a
  bookcase of giant books, the headmaster's desk on a platform, candles for the night, a portrait on the wall.
The front walls (y = 0) are left open for the cameras. Saves sets.blend and sets_marks.json (cameras).
Usage: blender --background --python sets.py -- sets.blend"""
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
import kit3d as K  # noqa: E402

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(HERE, 'sets.blend')
SCHOOL = os.path.join(ROOT, 'projects', 'school3d')
FONTS = os.path.join(ROOT, 'assets', 'fonts')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
K.setup_render(scene)
K.sky(scene, os.path.join(SCHOOL, 'tex', 'kloofendal_48d_partly_cloudy_puresky_2k.hdr'), strength=0.9, rot=140)
K.use_ink()
CAMS = {}

M = dict(
    planks=K.pbr('planks', 'wood_floor', tile=2.0, bright=0.78, sat=0.9, coat=0.1),
    oak=K.pbr('oak', 'oak_wood_planks', tile=1.6, bright=0.82, coat=0.15),
    beam=K.pbr('beam', 'oak_wood_planks', tile=1.0, bright=0.55, sat=0.8, rot=90),
    plaster_warm=K.pbr('plaster_warm', 'painted_plaster_wall', tile=3.0, tint=(0.93, 0.83, 0.64), tint_amt=0.85),
    plaster_pale=K.pbr('plaster_pale', 'painted_plaster_wall', tile=3.0, tint=(0.84, 0.87, 0.86), tint_amt=0.85),
    stone=K.pbr('stone', 'concrete_pavement', tile=1.4, bright=1.05, sat=0.7),
    cobbles=K.pbr('cobbles', 'brick_4', tile=1.2, sat=0.45, bright=0.75),
    grass=K.pbr('grass', 'leafy_grass', tile=3.5, tint=(0.22, 0.42, 0.1), tint_amt=0.8, rough=1.0),
    leather=K.paint('leather', (0.46, 0.24, 0.11), rough=0.5, var=0.12, bump=0.4, bump_scale=40),
    leather_dark=K.paint('leather_dark', (0.2, 0.11, 0.06), rough=0.45, var=0.1),
    iron=K.paint('iron', (0.24, 0.24, 0.26), rough=0.4, metal=0.85),
    brass=K.paint('brass', (0.86, 0.64, 0.28), rough=0.3, metal=1.0),
    paper=K.paint('paper', (0.93, 0.89, 0.77), rough=0.85, var=0.03),
    candle=K.paint('candle', (0.95, 0.92, 0.82), rough=0.6, var=0.0),
    flame=K.glow_mat('flame', (1.0, 0.72, 0.32), glow=10.0),
    lamp_glass=K.glow_mat('lamp_glass', (1.0, 0.8, 0.5), glow=4.0, rough=0.2),
    book=K.random_color('bookc', [(0.45, 0.15, 0.1), (0.15, 0.25, 0.42), (0.32, 0.22, 0.12), (0.18, 0.32, 0.18), (0.4, 0.3, 0.15)], rough=0.6),
    dark=K.paint('dark', (0.07, 0.06, 0.06), rough=0.5),
    slate=K.paint('slate', (0.13, 0.15, 0.16), rough=0.8, var=0.05),
    glass=K.glass('glass'),
    white=K.paint('white', (0.9, 0.89, 0.86), rough=0.5),
)
STREET = os.path.join(SCHOOL, 'art')
facade = K.facade_mat('paris_facade', os.path.join(STREET, 'facade_brick.png'), os.path.join(STREET, 'facade_brick_glow.png'),
                      [(0.86, 0.8, 0.68), (0.8, 0.72, 0.6)], tile=3.0, glow_col=(1.0, 0.72, 0.4), lit=0.5)


def coll(name):
    return K.collection(name)


def cam(name, pos, tgt, lens):
    CAMS[name] = dict(pos=[round(v, 3) for v in pos], tgt=[round(v, 3) for v in tgt], lens=lens)


def wall(P, a, b, z0, z1, th, mat, holes=()):
    """A straight wall a..b with rectangular holes (s0, s1, h0, h1) along it (same as the school's wall())."""
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    rot = math.degrees(math.atan2(uy, ux))
    cuts = [(max(0.0, h0), min(L, h1), max(z0, hz0), min(z1, hz1)) for (h0, h1, hz0, hz1) in holes]
    xs = sorted({0.0, L} | {c[0] for c in cuts} | {c[1] for c in cuts})
    for s0, s1 in zip(xs, xs[1:]):
        if s1 - s0 < 1e-4:
            continue
        mid = (s0 + s1) / 2
        z = z0
        for (c0, c1) in sorted((c[2], c[3]) for c in cuts if c[0] <= mid <= c[1]):
            if c0 > z:
                P.box((ax + ux * mid, ay + uy * mid, (z + c0) / 2), (s1 - s0, th, c0 - z), mat, rot=rot)
            z = max(z, c1)
        if z < z1:
            P.box((ax + ux * mid, ay + uy * mid, (z + z1) / 2), (s1 - s0, th, z1 - z), mat, rot=rot)


def window(P, x, y0, y1, z0, z1, cols=3, rows=4):
    """A small-paned window in the east wall at x (the wall runs along y): glass, an oak frame and muntins, a sill."""
    w, h = y1 - y0, z1 - z0
    P.box((x, (y0 + y1) / 2, (z0 + z1) / 2), (0.012, w - 0.02, h - 0.02), M['glass'])
    for i in range(cols + 1):
        P.box((x, y0 + w * i / cols, (z0 + z1) / 2), (0.08, 0.05, h), M['oak'])
    for j in range(rows + 1):
        P.box((x, (y0 + y1) / 2, z0 + h * j / rows), (0.08, w, 0.05), M['oak'])
    P.box((x - 0.12, (y0 + y1) / 2, z0 - 0.04), (0.3, w + 0.16, 0.06), M['oak'])


def candle(P, cl, x, y, z, name):
    """A candle in a brass holder; its flame and its little light come on after dark."""
    P.cyl((x, y, z + 0.01), 0.06, 0.02, M['brass'], n=16)
    P.cyl((x, y, z + 0.06), 0.012, 0.09, M['brass'], n=10)
    P.cyl((x, y, z + 0.16), 0.022, 0.13, M['candle'], n=12)
    P.cyl((x, y, z + 0.245), 0.008, 0.035, M['flame'], n=8, r2=0.001)
    lt = K.point_light(cl, f'candle_{name}', (x, y, z + 0.3), 0.0, (1.0, 0.66, 0.32), radius=0.04)
    lt.data.use_shadow = True
    lt['street'] = 18.0   # on only after dark (time_of_day's street lights)


# ================================================================= the workshop, 1812
def workshop():
    cl = coll('Workshop')
    P = K.Prop('workshop')
    W, D, H = 7.0, 6.0, 3.2
    P.box((W / 2, D / 2, -0.05), (W, D, 0.1), M['planks'])
    wall(P, (-0.12, 0), (-0.12, D), 0, H, 0.24, M['plaster_warm'])                                   # west
    wall(P, (W + 0.12, 0), (W + 0.12, D), 0, H, 0.24, M['plaster_warm'], [(2.0, 3.6, 0.95, 2.45)])  # east, the window
    wall(P, (-0.24, D + 0.12), (W + 0.24, D + 0.12), 0, H, 0.24, M['plaster_warm'], [(5.1, 6.2, 0.0, 2.2)])   # back, the door
    wall(P, (-0.24, -0.12), (W + 0.24, -0.12), 0, H, 0.24, M['plaster_warm'], [(1.24, 2.64, 0.95, 2.45)])     # front, a window
    window(P, W + 0.1, 2.0, 3.6, 0.95, 2.45)
    for i in range(4):   # the front window (its frame runs along x)
        P.box((1.0 + 1.4 * i / 3, -0.1, 1.7), (0.05, 0.08, 1.5), M['oak'])
    for j in range(5):
        P.box((1.7, -0.1, 0.95 + 1.5 * j / 4), (1.4, 0.08, 0.05), M['oak'])
    P.box((1.7, -0.11, 1.7), (1.38, 0.012, 1.48), M['glass'])
    P.box((-0.24 + 5.65, D + 0.1, 1.1), (1.06, 0.06, 2.18), M['beam'])                              # the door
    P.box((W / 2, D / 2, H + 0.05), (W + 0.48, D + 0.48, 0.1), M['planks'])                         # ceiling boards
    for i in range(6):                                                                              # beams
        P.box((0.6 + i * 1.16, D / 2, H - 0.11), (0.18, D, 0.22), M['beam'])
    for x in (0.12, W - 0.12):                                                                      # corner posts
        P.box((x, D - 0.12, H / 2), (0.2, 0.2, H), M['beam'])
    # the workbench against the back wall, with leather, tools and the awl
    bx, by = 3.4, D - 0.55
    P.box((bx, by, 0.84), (2.4, 0.8, 0.08), M['oak'])
    for dx in (-1.1, 1.1):
        for dy in (-0.32, 0.32):
            P.box((bx + dx, by + dy, 0.4), (0.09, 0.09, 0.8), M['beam'])
    P.box((bx, by, 0.25), (2.3, 0.7, 0.04), M['oak'])
    P.box((bx - 0.55, by + 0.05, 0.885), (0.7, 0.45, 0.01), M['leather'], rot=8)                     # leather on the bench
    P.box((bx + 0.45, by - 0.05, 0.884), (0.9, 0.09, 0.008), M['leather_dark'], rot=-4)             # a strap
    P.cyl((bx + 0.75, by + 0.18, 0.92), 0.06, 0.07, M['paper'], n=16)                               # a spool of thread
    ax_, ay_ = bx - 0.12, by - 0.24   # the awl, at the front of the bench: a round wooden handle and an iron spike
    P.cyl((ax_, ay_, 0.904), 0.024, 0.13, M['oak'], axis='x', n=12)
    P.cyl((ax_ + 0.065 + 0.012, ay_, 0.904), 0.027, 0.024, M['iron'], axis='x', n=12)
    P.cyl((ax_ + 0.089 + 0.055, ay_, 0.904), 0.0055, 0.11, M['iron'], axis='x', n=10, r2=0.0008)
    P.cyl((bx + 0.15, by + 0.2, 0.92), 0.04, 0.12, M['beam'], axis='y', n=12)                       # a mallet's head
    P.cyl((bx + 0.15, by + 0.06, 0.905), 0.012, 0.22, M['oak'], axis='y', n=8)
    P.box((bx + 0.45, by + 0.15, 0.883), (0.16, 0.025, 0.006), M['iron'], rot=30)                   # a knife
    # tools and straps on the back wall, a horse collar
    P.box((bx, D - 0.02, 1.75), (2.2, 0.04, 0.08), M['beam'])
    for i in range(7):
        x = bx - 1.0 + i * 0.33
        P.cyl((x, D - 0.08, 1.75), 0.015, 0.1, M['oak'], axis='y', n=8)
        P.box((x, D - 0.06, 1.35), (0.05, 0.01, 0.75 + 0.1 * (i % 3)), M['leather_dark'] if i % 2 else M['leather'])
    for k in range(18):   # the collar: a padded oval ring
        a = 2 * math.pi * k / 18
        P.cyl((5.6 + 0.32 * math.cos(a), D - 0.12, 1.7 + 0.42 * math.sin(a)), 0.07, 0.17, M['leather'], axis='y', n=10)
    # a saddle on its stand, a little stool, a barrel, a shelf with jars
    sx, sy = 1.3, 4.6
    for dx in (-0.35, 0.35):
        P.box((sx + dx, sy, 0.38), (0.06, 0.5, 0.76), M['beam'])
    P.box((sx, sy, 0.78), (0.8, 0.12, 0.08), M['beam'])
    P.box((sx, sy, 0.92), (0.5, 0.62, 0.2), M['leather'], taper=(0.85, 0.7))
    P.box((sx, sy, 1.05), (0.12, 0.2, 0.1), M['leather_dark'])
    P.cyl((2.55, 4.55, 0.24), 0.17, 0.04, M['oak'], n=16)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.3
        P.cyl((2.55 + 0.11 * math.cos(a), 4.55 + 0.11 * math.sin(a), 0.11), 0.018, 0.22, M['oak'], n=8)
    P.cyl((0.55, 5.4, 0.45), 0.3, 0.9, M['oak'], n=20, r2=0.27)
    for z in (0.15, 0.75):
        P.cyl((0.55, 5.4, z), 0.305, 0.04, M['iron'], n=20)
    P.box((W - 0.2, 4.6, 1.5), (0.3, 1.4, 0.04), M['oak'])
    for k in range(4):
        P.cyl((W - 0.2, 4.1 + k * 0.32, 1.62), 0.07, 0.2, M['paper'] if k % 2 else M['leather'], n=12)
    # a lantern hanging from a beam (lit after dark)
    P.cyl((2.92, 3.0, 2.77), 0.004, 0.42, M['iron'], n=6)   # from the beam above
    P.box((2.92, 3.0, 2.42), (0.18, 0.18, 0.24), M['lamp_glass'])
    P.box((2.92, 3.0, 2.56), (0.22, 0.22, 0.04), M['iron'])
    lt = K.point_light(cl, 'lantern', (2.92, 3.0, 2.38), 0.0, (1.0, 0.68, 0.36), radius=0.06)
    lt['street'] = 60.0
    # outside the window: a garden, a fence, a tree line
    O = K.Prop('workshop_outside')
    O.box((30, 3, -0.08), (60, 60, 0.1), M['grass'])
    for i in range(12):
        O.box((9.5, -2 + i * 1.0, 0.5), (0.08, 0.08, 1.0), M['beam'])
    O.box((9.5, 3.5, 0.8), (0.05, 12, 0.08), M['beam'])
    O.box((15, 3, 2.5), (0.5, 40, 5.0), M['leather_dark'])   # a dark tree line far behind
    O.build(cl, bevel=0.01)
    # a warm room light that never casts a shadow: the workshop is lit by its window and this soft fill
    fl = K.area_light(cl, 'workshop_fill', (3.5, 2.6, H - 0.3), 120 * 0.35, 4.0, (1.0, 0.86, 0.7), size_y=3.0, shadow=False)
    fl['base'] = 120 * 0.35
    P.build(cl, bevel=0.012)
    cam('ws_wide', (5.9, 0.7, 1.5), (2.6, 5.3, 0.95), 22)
    cam('ws_bench', (3.18, 4.55, 1.12), (3.36, 5.05, 0.9), 40)
    cam('ws_window', (2.2, 1.6, 1.25), (6.4, 3.0, 1.05), 24)
    return K.sun(cl, 'sun', (-0.5, 0.72, -0.42), energy=8.0)   # the one sun, for both sets (time_of_day turns it)


# ================================================================= the classroom, Paris, 1819-1824
def classroom():
    cl = coll('Classroom')
    P = K.Prop('classroom')
    X0, X1, D, H = 40.0, 52.0, 8.0, 4.2
    P.box(((X0 + X1) / 2, D / 2, -0.05), (X1 - X0, D, 0.1), M['planks'])
    holes = [(1.0 + i * 2.2, 2.4 + i * 2.2, 1.0, 3.5) for i in range(3)]
    wall(P, (X0 - 0.15, 0), (X0 - 0.15, D), 0, H, 0.3, M['plaster_pale'])
    wall(P, (X1 + 0.15, 0), (X1 + 0.15, D), 0, H, 0.3, M['plaster_pale'], holes)
    wall(P, (X0 - 0.3, D + 0.15), (X1 + 0.3, D + 0.15), 0, H, 0.3, M['plaster_pale'], [(1.2, 2.4, 0.0, 2.6)])
    front_holes = [(3.3 + i * 5.0, 4.7 + i * 5.0, 1.0, 3.5) for i in range(2)]   # two tall windows in the front wall
    wall(P, (X0 - 0.3, -0.15), (X1 + 0.3, -0.15), 0, H, 0.3, M['plaster_pale'], front_holes)
    for (a, b, z0, z1) in front_holes:
        xa, xb = X0 - 0.3 + a, X0 - 0.3 + b
        P.box(((xa + xb) / 2, -0.13, (z0 + z1) / 2), (xb - xa - 0.02, 0.012, z1 - z0 - 0.02), M['glass'])
        for i in range(4):
            P.box((xa + (xb - xa) * i / 3, -0.13, (z0 + z1) / 2), (0.05, 0.08, z1 - z0), M['oak'])
        for j in range(6):
            P.box(((xa + xb) / 2, -0.13, z0 + (z1 - z0) * j / 5), (xb - xa, 0.08, 0.05), M['oak'])
    for (a, b, z0, z1) in holes:
        window(P, X1 + 0.12, a, b, z0, z1, cols=3, rows=5)
    P.box((X0 + 1.5, D + 0.12, 1.3), (1.18, 0.06, 2.58), M['beam'])                                 # the door
    # oak panelling to waist height on the west and back walls (the east wall has the windows)
    wall(P, (X0 + 0.02, 0.0), (X0 + 0.02, D), 0, 1.1, 0.04, M['oak'])
    wall(P, (X0, D - 0.02), (X1, D - 0.02), 0, 1.1, 0.04, M['oak'], [(0.88, 2.12, 0.0, 1.1)])
    P.box(((X0 + X1) / 2, D / 2, H + 0.05), (X1 - X0 + 0.6, D + 0.6, 0.1), M['plaster_pale'])        # ceiling
    for i in range(5):
        P.box((X0 + 1.2 + i * 2.4, D / 2, H - 0.12), (0.22, D, 0.24), M['beam'])
    # the headmaster's desk on a low platform at the back, a slate board on the wall
    P.box(((X0 + X1) / 2 + 1.5, D - 0.8, 0.1), (5.0, 1.6, 0.2), M['planks'])
    dx, dy = (X0 + X1) / 2 + 1.5, D - 0.9
    P.box((dx, dy, 0.98), (1.6, 0.75, 0.06), M['oak'])
    P.box((dx, dy + 0.3, 0.6), (1.6, 0.06, 0.76), M['oak'])
    for sx in (-0.75, 0.75):
        P.box((dx + sx, dy, 0.6), (0.06, 0.7, 0.76), M['oak'])
    P.box((dx, D - 0.03, 2.1), (2.6, 0.06, 1.2), M['slate'])
    P.box((dx, D - 0.05, 2.1), (2.75, 0.04, 1.32), M['beam'])
    candle(P, cl, dx + 0.55, dy - 0.1, 1.01, 'desk')
    # long tables and benches, facing the platform; giant embossed books on them
    for row, ty in enumerate((2.4, 4.6)):
        for col, tx in enumerate((X0 + 3.0, X0 + 7.2)):
            P.box((tx, ty, 0.74), (3.0, 0.75, 0.06), M['oak'])
            for sx in (-1.35, 1.35):
                P.box((tx + sx, ty, 0.36), (0.08, 0.6, 0.72), M['beam'])
            P.box((tx, ty, 0.2), (2.8, 0.06, 0.05), M['beam'])
            P.box((tx, ty - 0.62, 0.44), (3.0, 0.3, 0.05), M['oak'])                               # the bench
            for sx in (-1.3, 1.3):
                P.box((tx + sx, ty - 0.62, 0.21), (0.07, 0.26, 0.42), M['beam'])
            candle(P, cl, tx + 1.1, ty + 0.2, 0.77, f'{row}{col}')
    # Louis's night work on the front right table: sheets of thick paper, the top one punched with rows of dots
    for k, (px, py, rot) in enumerate(((47.62, 2.27, -8), (47.7, 2.32, 5), (47.55, 2.24, -3))):
        P.box((px, py, 0.7715 + 0.0012 * k), (0.21, 0.28, 0.0012), M['paper'], rot=rot)
    for r in range(6):
        for c in range(5):
            if (r * 5 + c) % 3:
                P.cyl((47.55 - 0.07 + c * 0.035, 2.24 - 0.09 + r * 0.035, 0.775), 0.0035, 0.002, M['beam'], n=8)
    # giant books: closed ones on the tables, one lying open with big raised letters
    for (x, y, rot) in ((X0 + 2.0, 2.55, 6), (X0 + 7.9, 4.75, -10), (X0 + 6.5, 2.5, 3)):
        P.box((x, y, 0.84), (0.48, 0.62, 0.14), M['book'], rot=rot)
        P.box((x + 0.012, y, 0.84), (0.46, 0.6, 0.12), M['paper'], rot=rot)
    ox, oy = X0 + 3.1, 2.45
    for side in (-1, 1):   # the open book: two pages, thick with embossed paper
        P.box((ox + side * 0.26, oy, 0.81), (0.5, 0.64, 0.08), M['paper'], rot=0)
        P.box((ox + side * 0.26, oy, 0.775), (0.52, 0.66, 0.02), M['book'])
    for i, ch in enumerate('ABCDEF'):   # big raised letters on the open pages, turned to read from across the table
        page = 1 if i < 3 else -1
        K.text3d(cl, f'emboss_{i}', ch, (ox + page * 0.26 + (1 - i % 3) * 0.13, oy - 0.1 + (i % 2) * 0.0, 0.853), 0.15,
                 M['paper'], depth=0.006, rot=(0, 0, 180), font=os.path.join(FONTS, 'Anton-Regular.ttf'))
    # the bookcase of giant books on the west wall
    bx, by = X0 + 0.25, 5.3
    P.box((bx, by, 1.4), (0.5, 2.6, 2.8), M['oak'])
    for k in range(5):
        z = 0.12 + k * 0.62
        P.box((bx + 0.02, by, z), (0.46, 2.5, 0.04), M['beam'])
        y = by - 1.15
        i = 0
        while y < by + 1.1:
            th = 0.12 + 0.04 * ((i * 7 + k * 3) % 3)
            P.box((bx + 0.02, y + th / 2, z + 0.3), (0.42, th - 0.01, 0.56 - 0.04 * ((i + k) % 2)), M['book'])
            y += th
            i += 1
    # the portrait on the west wall (used at the end of the story)
    P.box((X0 + 0.03, 2.4, 2.35), (0.06, 0.9, 1.1), M['brass'])
    P.card((X0 + 0.065, 2.4, 2.35), (1, 0, 0), 0.76, 0.96, K.image_mat('portrait', os.path.join(HERE, 'art', 'portrait.png'), rough=0.6))
    # outside the windows: a Paris street, a facade across it
    O = K.Prop('classroom_outside')
    O.box((X1 + 6, D / 2, -0.08), (12, 30, 0.1), M['cobbles'])
    O.box((X1 + 13, D / 2, 7.5), (0.6, 40, 15), facade)
    O.build(cl, bevel=0.0)
    fl = K.area_light(cl, 'classroom_fill', ((X0 + X1) / 2, D / 2, H - 0.3), 260 * 0.35, 8.0, (1.0, 0.92, 0.82), size_y=5.0, shadow=False)
    fl['base'] = 260 * 0.35
    P.build(cl, bevel=0.012)
    cam('cl_wide', (51.2, 0.55, 1.95), (43.5, 6.6, 0.95), 20)
    cam('cl_book', (43.5, 1.55, 1.25), (43.15, 2.45, 0.83), 34)
    cam('cl_door', (47.0, 1.1, 1.55), (41.8, 7.9, 1.35), 24)
    cam('cl_night', (47.4, 1.2, 1.3), (45.2, 2.75, 0.92), 28)
    cam('cl_teacher', (46.6, 3.4, 1.5), (47.4, 7.5, 1.3), 24)
    cam('cl_portrait', (43.8, 3.2, 1.7), (40.0, 2.4, 2.3), 30)


workshop()
classroom()
K.time_of_day(scene, 'morning', inside=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
json.dump(dict(cams=CAMS), open(os.path.splitext(os.path.abspath(OUT))[0] + '_marks.json', 'w'), indent=1)
print('saved', OUT, 'objects', len(bpy.data.objects))
