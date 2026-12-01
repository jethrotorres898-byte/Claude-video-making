"""Builds Zaxschool, the whole school in 3D, once, for every Zaxschool video: a two-storey brick school on a street,
with the front lawn, the flagpole and the school sign, a school bus, the parking lot, a basketball court and the sports
field with its running track; inside, the lobby with the trophy case, the main office, five classrooms, the long locker
hallway, the cafeteria, the library, the science lab, the restrooms and the gym. Real scale (metres), photo-scanned
textures (tex/, from fetch_assets.py) and our printed signs and posters (art/, from paint_school.py).

Each area is its own collection with its own lights, and has named marks (where characters stand or sit) and suggested
cameras, saved next to the .blend as school_marks.json, so a video only has to add the cast.

Usage: blender --background --python build_school.py -- school.blend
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

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else os.path.join(HERE, 'school.blend')
ART = os.path.join(HERE, 'art')
FONTS = os.path.join(HERE, '..', '..', 'assets', 'fonts')
rng = random.Random(42)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
K.setup_render(scene)
K.sky(scene, os.path.join(HERE, 'tex', 'kloofendal_48d_partly_cloudy_puresky_2k.hdr'), strength=0.75, rot=140, haze=0.0)
MARKS, CAMS = {}, {}
K.use_ink()   # every bevelled edge in the school is drawn as an ink line (Ricks Clips' inked 3D world)

# ================================================================= materials
M = dict(
    brick=K.pbr('brick', 'brick_4', tile=2.2, sat=1.08),
    hall_floor=K.pbr('hall_floor', 'floor_tiles_06', tile=2.4, rough=0.7, coat=0.35),
    class_floor=K.pbr('class_floor', 'floor_tiles_02', tile=2.4, rough=0.8, coat=0.25, bright=1.05),
    wc_floor=K.pbr('wc_floor', 'large_floor_tiles_02', tile=1.6, coat=0.2),
    plaster=K.pbr('plaster', 'painted_plaster_wall', tile=3.0, tint=(0.94, 0.9, 0.8), tint_amt=0.85),
    plaster_blue=K.pbr('plaster_blue', 'painted_plaster_wall', tile=3.0, tint=(0.62, 0.74, 0.86), tint_amt=0.9),
    plaster_green=K.pbr('plaster_green', 'painted_plaster_wall', tile=3.0, tint=(0.66, 0.8, 0.62), tint_amt=0.9),
    plaster_peach=K.pbr('plaster_peach', 'painted_plaster_wall', tile=3.0, tint=(0.95, 0.78, 0.62), tint_amt=0.9),
    block_cream=K.pbr('block_cream', 'concrete_block_wall', tile=2.4, tint=(0.93, 0.89, 0.78), tint_amt=0.97, normal=0.5, rough=0.9),
    block_teal=K.pbr('block_teal', 'concrete_block_wall', tile=2.4, tint=(0.16, 0.45, 0.5), tint_amt=0.97, normal=0.5, rough=0.9),
    block_navy=K.pbr('block_navy', 'concrete_block_wall', tile=2.4, tint=(0.14, 0.22, 0.42), tint_amt=0.97, normal=0.5, rough=0.9),
    gym_floor=K.pbr('gym_floor', 'laminate_floor', tile=2.4, rough=0.6, coat=0.7, bright=1.08),
    wood_floor=K.pbr('wood_floor', 'wood_floor', tile=2.0, coat=0.3),
    plywood=K.pbr('plywood', 'plywood', tile=1.0, coat=0.25),
    oak=K.pbr('oak', 'oak_wood_planks', tile=1.6, coat=0.2),
    wc_tiles=K.pbr('wc_tiles', 'long_white_tiles', tile=1.2, coat=0.4),
    pavement=K.pbr('pavement', 'concrete_pavement', tile=3.0),
    asphalt=K.pbr('asphalt', 'clean_asphalt', tile=4.0, bright=0.9),
    grass=K.pbr('grass', 'leafy_grass', tile=3.5, tint=(0.2, 0.42, 0.1), tint_amt=0.8, rough=1.0),
    track=K.pbr('track', 'rubberized_track', tile=2.0, sat=1.1),
    roof=K.pbr('roof', 'tarred_gravel', tile=3.0),
    concrete=K.pbr('concrete', 'concrete_pavement', tile=2.0, bright=1.15),
    ceiling=K.paint('ceiling', (0.88, 0.87, 0.84), rough=0.9, bump=0.25, bump_scale=200, emit=1.0, var=0.0),
    grid=K.paint('grid', (0.8, 0.8, 0.78), rough=0.4, metal=0.3),
    locker_blue=K.paint('locker_blue', (0.1, 0.28, 0.62), rough=0.35, metal=0.45, coat=0.3, var=0.03),
    locker_red=K.paint('locker_red', (0.62, 0.1, 0.1), rough=0.35, metal=0.45, coat=0.3, var=0.03),
    metal=K.paint('metal', (0.62, 0.63, 0.65), rough=0.3, metal=0.9),
    chrome=K.paint('chrome', (0.9, 0.9, 0.92), rough=0.08, metal=1.0),
    dark=K.paint('dark', (0.06, 0.06, 0.07), rough=0.5),
    black_top=K.paint('black_top', (0.03, 0.03, 0.035), rough=0.25, coat=0.6),
    white=K.paint('white', (0.9, 0.9, 0.88), rough=0.45),
    board=K.paint('board', (0.95, 0.96, 0.95), rough=0.12, coat=0.8),
    chair_blue=K.paint('chair_blue', (0.12, 0.34, 0.66), rough=0.4, coat=0.2),
    chair_orange=K.paint('chair_orange', (0.85, 0.42, 0.12), rough=0.4, coat=0.2),
    table_top=K.paint('table_top', (0.82, 0.8, 0.74), rough=0.35, coat=0.3, var=0.02),
    trim=K.paint('trim', (0.32, 0.22, 0.14), rough=0.5),
    door=K.pbr('door', 'oak_wood_planks', tile=1.2, coat=0.35, bright=0.85, rot=90),
    frame=K.paint('frame', (0.2, 0.2, 0.22), rough=0.4, metal=0.6),
    glass=K.glass('glass'),
    light=K.paint('light', (0.92, 0.96, 1.0), rough=0.5, emit=4.0, var=0.0),
    exit_glow=K.paint('exit_glow', (1.0, 0.95, 0.9), emit=3.0, var=0.0),
    lamp=K.glow_mat('lamp_head', (1.0, 0.82, 0.55), glow=12.0),
    stair=K.paint('stair', (0.6, 0.58, 0.55), rough=0.55, var=0.05, bump=0.2, bump_scale=150),
    cork=K.paint('cork', (0.62, 0.43, 0.26), rough=0.95, bump=0.6, bump_scale=120),
    rubber=K.paint('rubber', (0.05, 0.05, 0.05), rough=0.7),
    bus_yellow=K.paint('bus_yellow', (0.95, 0.66, 0.05), rough=0.3, coat=0.8, var=0.01),
    leaves=K.paint('leaves', (0.18, 0.42, 0.12), rough=0.75, var=0.25, var_scale=1.5, bump=0.8, bump_scale=10, sheen=0.4),
    leaves2=K.paint('leaves2', (0.26, 0.5, 0.14), rough=0.75, var=0.25, var_scale=1.5, bump=0.8, bump_scale=10, sheen=0.4),
    bark=K.pbr('bark', 'oak_wood_planks', tile=0.8, bright=0.5, sat=0.7, rot=90),
    pad_blue=K.paint('pad_blue', (0.1, 0.25, 0.6), rough=0.6, sheen=0.3),
    mat_red=K.paint('mat_red', (0.7, 0.12, 0.12), rough=0.6, sheen=0.3),
    plant=K.paint('plant', (0.2, 0.5, 0.18), rough=0.6, var=0.2, var_scale=8),
    pot=K.paint('pot', (0.7, 0.36, 0.22), rough=0.7),
    book=K.random_color('book', [(0.62, 0.12, 0.1), (0.1, 0.24, 0.55), (0.12, 0.42, 0.2), (0.85, 0.66, 0.15), (0.5, 0.2, 0.5), (0.85, 0.85, 0.8),
                                 (0.2, 0.2, 0.22), (0.85, 0.4, 0.1), (0.3, 0.55, 0.7)], rough=0.6),
    tray=K.random_color('tray', [(0.72, 0.18, 0.15), (0.15, 0.4, 0.7), (0.2, 0.55, 0.3), (0.9, 0.7, 0.2)], rough=0.35),
    stool=K.random_color('stool', [(0.85, 0.42, 0.12), (0.12, 0.34, 0.66), (0.2, 0.55, 0.35)], rough=0.4),
    water=K.paint('water', (0.5, 0.75, 0.9), rough=0.05, var=0.0),
    trophy=K.paint('trophy', (0.95, 0.7, 0.25), rough=0.18, metal=1.0),
    fabric=K.paint('fabric', (0.2, 0.2, 0.25), rough=0.95, bump=0.4, bump_scale=300),
    carpet=K.paint('carpet', (0.18, 0.32, 0.5), rough=1.0, bump=0.5, bump_scale=400, var=0.08),
    paper=K.paint('paper', (0.95, 0.94, 0.9), rough=0.8),
    line_white=K.paint('line_white', (0.95, 0.95, 0.93), rough=0.6, var=0.0),
)


def art(name, emit=0.0, rough=0.55, alpha=False):
    return K.image_mat(f'art_{name}', os.path.join(ART, name + '.png'), rough=rough, emit=emit, alpha=alpha)


# ================================================================= layout (metres)
X0, X1 = -32.0, 32.0          # the building's length
Y0, Y1 = 0.0, 26.0            # front wall .. back wall
HALL = (9.0, 12.0)            # the long hallway, front rooms before it, back rooms after
H1 = 3.4                      # a storey's ceiling height
SLAB = 0.4
STOREY = H1 + SLAB            # floor to floor
NFLOORS = 3                   # the ground floor and two upstairs
H2 = STOREY + H1              # the gym's ceiling (it is two storeys tall)
HTOP = (NFLOORS - 1) * STOREY + H1   # the roof
GYM = (14.0, 32.0)            # the gym, two storeys tall
T = 0.3                       # outer wall thickness
TI = 0.16                     # inner walls
WC_Y = 19.0                   # the restrooms end here; behind them is the stairwell
STAIR = (-1.9, 1.9)           # the stairwell (inside faces, x), from WC_Y to the back wall, open from bottom to top
LAND_Y = 20.32                # its flights start here; each floor's landing is in front of that
FRONT_ROOMS = [('class101', -32, -22, 'Classroom 101'), ('class102', -22, -12, 'Classroom 102'), ('class103', -12, -4, 'Classroom 103'),
               ('lobby', -4, 4, 'Lobby'), ('office', 4, 12, 'Main Office'), ('class104', 12, 22, 'Classroom 104'), ('class105', 22, 32, 'Classroom 105')]
BACK_ROOMS = [('cafeteria', -32, -14), ('library', -14, -4), ('restroom_g', -4, -1), ('corridor', -1, 1), ('restroom_b', 1, 4), ('lab', 4, 14),
              ('gym', 14, 32)]


def upstairs(k):
    """Storey k's rooms (k = 1, 2): classrooms along the front and the back, restrooms and the corridor to the stairs in
    the middle; on the first upstairs storey the gym's top half takes the back east end."""
    n = k + 1   # the storey's number: rooms 201-213, 301-313
    front = [(f'class{n}{i + 1:02d}', x0, x1, f'Classroom {n}{i + 1:02d}') for i, (_, x0, x1, _) in enumerate(FRONT_ROOMS)]
    back = [(f'class{n}08', -32, -23), (f'class{n}09', -23, -14), (f'class{n}10', -14, -4), (f'restroom_g{n}', -4, -1), (f'corridor{n}', -1, 1),
            (f'restroom_b{n}', 1, 4), (f'class{n}11', 4, 14)]
    back += [('gym_air', 14, 32)] if k == 1 else [(f'class{n}12', 14, 23), (f'class{n}13', 23, 32)]
    return front, back


FLOORS = [(FRONT_ROOMS, BACK_ROOMS)] + [upstairs(k) for k in range(1, NFLOORS)]


def shell_regions():
    """Every area's box, for splitting the brick shell: (area, low corner, high corner). A room's floor plan from its
    floor up to the next floor (the top storey up to the roof), reaching 5 cm into the brick of the outer walls, so the
    trims outside the brick (bands, base course) and the roof touch no room. The stairwell (with the closets beside it)
    runs through every storey, the gym through two."""
    e = 0.05

    def cx(x):
        return min(max(x, X0 + e), X1 - e)
    out = []
    for k, (front, back) in enumerate(FLOORS):
        z0, z1 = k * STOREY, (HTOP if k == NFLOORS - 1 else (k + 1) * STOREY)
        for (n, x0, x1, _) in front:
            out.append((n, (cx(x0), Y0 + e, z0), (cx(x1), HALL[0], z1)))
        out.append(('hallway' if k == 0 else f'hallway{k + 1}', (X0 + e, HALL[0], z0), (X1 - e, HALL[1], z1)))
        for (n, x0, x1) in back:
            if n.startswith('corridor') or n in ('gym', 'gym_air'):
                continue
            out.append((n, (cx(x0), HALL[1], z0), (cx(x1), WC_Y if n.startswith('restroom') else Y1 - e, z1)))
    out.append(('stairs', (-4.0, WC_Y, 0.0), (4.0, Y1 - e, HTOP)))
    out.append(('gym', (GYM[0], HALL[1], 0.0), (X1 - e, Y1 - e, 2 * STOREY)))
    return out


REGIONS = shell_regions()


class Split:
    """Stands in for one Prop while the brick shell is built, and sends each part (a box, a cylinder) to a Prop of its
    own for the set of areas it touches (REGIONS): each area then loads only the walls, windows and doors around it.
    Freestyle traces every object that is on, and its longest edges, running past an indoor camera, came out as stray
    lines on the walls; the parts themselves are unchanged (no new joints). A part that touches no area goes to `rest`,
    which only the outside loads."""

    def __init__(self, name, rest):
        self.name, self.rest, self.parts = name, rest, {}

    def _to(self, lo, hi):
        # it touches an area when it reaches 2 cm into its box along every axis (a thin part, like a 1.2 cm pane of glass,
        # 40 % of its own thickness)
        need = [min(0.02, 0.4 * (hi[i] - lo[i])) for i in range(3)]
        key = tuple(sorted({a for (a, rlo, rhi) in REGIONS if all(min(hi[i], rhi[i]) - max(lo[i], rlo[i]) > need[i] for i in range(3))}))
        if not key:
            return self.rest
        if key not in self.parts:
            self.parts[key] = K.Prop(f'{self.name}_{len(self.parts):02d}')
        return self.parts[key]

    def box(self, c, s, mat, rot=0.0, taper=None):
        a = math.radians(rot)
        ca, sa = abs(math.cos(a)), abs(math.sin(a))
        e = (ca * s[0] / 2 + sa * s[1] / 2, sa * s[0] / 2 + ca * s[1] / 2, s[2] / 2)
        return self._to([c[i] - e[i] for i in range(3)], [c[i] + e[i] for i in range(3)]).box(c, s, mat, rot=rot, taper=taper)

    def cyl(self, c, r, h, mat, axis='z', n=20, r2=None, caps=True):
        rr = max(r, r2 or 0.0)
        e = {'x': (h / 2, rr, rr), 'y': (rr, h / 2, rr)}.get(axis, (rr, rr, h / 2))
        return self._to([c[i] - e[i] for i in range(3)], [c[i] + e[i] for i in range(3)]).cyl(c, r, h, mat, axis=axis, n=n, r2=r2, caps=caps)

    def build(self, bevel):
        """`rest` into the Building collection; each part into Shell_<area> for every area it touches (an object in
        several collections renders when any one of them is on)."""
        self.rest.build(coll('Building'), bevel=bevel)
        for key, P in self.parts.items():
            cols = [coll(f'Shell_{a}') for a in key]
            ob = P.build(cols[0], bevel=bevel)
            glass = bpy.data.objects.get(P.name + '_glass')
            for c in cols[1:]:
                c.objects.link(ob)
                if glass is not None:
                    c.objects.link(glass)

C = {}


def coll(name):
    if name not in C:
        C[name] = K.collection(name)
    return C[name]


def wall(P, a, b, z0, z1, th, mat, holes=()):
    """A straight wall from a to b (x, y) between heights z0 and z1, th thick, with rectangular holes (s0, s1, h0, h1):
    s along the wall from a, h heights."""
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    rot = math.degrees(math.atan2(uy, ux))
    # holes clipped to this wall; between every two hole edges, the wall is solid wherever no hole covers it (so holes
    # may overlap, stack one above another, or reach past the wall's top and bottom)
    cuts = [(max(0.0, h0), min(L, h1), max(z0, hz0), min(z1, hz1)) for (h0, h1, hz0, hz1) in holes if h1 > 0 and h0 < L and hz1 > z0 and hz0 < z1]
    xs = sorted({0.0, L} | {c[0] for c in cuts} | {c[1] for c in cuts})
    spans, run = [], None   # solid pieces (s0, s1, h0, h1); runs of equal columns merge into one piece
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
        P.box((ax + ux * sm, ay + uy * sm, (zz0 + zz1) / 2), (s1 - s0, th, zz1 - zz0), mat, rot=rot)


def window(P, a, b, s0, s1, z0, z1, th, frame=None, sill=True, mullions=1):
    """Glass, a metal frame and a sill in a wall hole (same a..b line as wall())."""
    frame = frame or M['frame']
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    rot = math.degrees(math.atan2(uy, ux))
    at = lambda s, z, o=0.0: (ax + ux * s - uy * o, ay + uy * s + ux * o, z)  # noqa: E731
    w, h = s1 - s0, z1 - z0
    f = 0.06
    P.box(at(s0 + w / 2, z0 + h / 2), (w - 0.02, 0.012, h - 0.02), M['glass'], rot=rot)
    for z in (z0 + f / 2, z1 - f / 2):
        P.box(at(s0 + w / 2, z), (w, f * 1.3, f), frame, rot=rot)
    for s in [s0 + f / 2, s1 - f / 2] + [s0 + w * (i + 1) / (mullions + 1) for i in range(mullions)]:
        P.box(at(s, z0 + h / 2), (f, f * 1.3, h), frame, rot=rot)
    P.box(at(s0 + w / 2, z0 + h * 0.52), (w, f * 1.2, f * 0.8), frame, rot=rot)
    if sill:
        P.box(at(s0 + w / 2, z0 - 0.03, 0), (w + 0.1, th + 0.08, 0.06), M['concrete'], rot=rot)


def door(P, a, b, s0, w, h, mat=None, glass_strip=True, double=False, big_glass=False, z0=0.0):
    """A door (or double door) standing in a wall hole that starts s0 along a..b, on the floor at height z0."""
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / L, (by - ay) / L
    rot = math.degrees(math.atan2(uy, ux))
    at = lambda s, z, o=0.0: (ax + ux * s - uy * o, ay + uy * s + ux * o, z0 + z)  # noqa: E731
    mat = mat or M['door']
    leaves = [(s0, w / 2), (s0 + w / 2, w / 2)] if double else [(s0, w)]
    for (ls, lw) in leaves:
        if big_glass:   # a glass door: a frame around a big pane
            P.box(at(ls + lw / 2, h / 2), (lw - 0.04, 0.02, h - 0.2), M['glass'], rot=rot)
            for (cs, cz, sw, sz) in ((ls + 0.05, h / 2, 0.1, h), (ls + lw - 0.05, h / 2, 0.1, h), (ls + lw / 2, h - 0.06, lw, 0.12),
                                     (ls + lw / 2, 0.12, lw, 0.24), (ls + lw / 2, h * 0.45, lw, 0.06)):
                P.box(at(cs, cz), (sw, 0.05, sz), mat, rot=rot)
            hx = ls + (lw - 0.14 if ls == s0 else 0.14)
            P.box(at(hx, 1.05, 0.06), (0.03, 0.03, 0.5), M['chrome'], rot=rot)
            continue
        P.box(at(ls + lw / 2, h / 2), (lw - 0.02, 0.045, h - 0.02), mat, rot=rot)
        if glass_strip:
            P.box(at(ls + lw / 2, h * 0.68), (lw * 0.32 if not double else lw * 0.6, 0.05, h * 0.36), M['glass'], rot=rot)
        hx = ls + (lw - 0.1 if not double or ls > s0 else 0.1)
        P.cyl(at(hx, 1.0, 0.04), 0.022, 0.06, M['chrome'], axis='x' if abs(uy) > 0.5 else 'y')
        P.cyl(at(hx, 1.0, -0.04), 0.022, 0.06, M['chrome'], axis='x' if abs(uy) > 0.5 else 'y')
    for s in (s0 - 0.04, s0 + w + 0.04):
        P.box(at(s, h / 2 + 0.03), (0.08, 0.2, h + 0.06), M['frame'], rot=rot)
    P.box(at(s0 + w / 2, h + 0.04), (w + 0.16, 0.2, 0.08), M['frame'], rot=rot)


def poster(P, c, normal, w, h, name, emit=0.0):
    nrm = Vector(normal)
    P.card(Vector(c) + nrm * 0.006, normal, w, h, art(name, emit=emit))
    # a thin backing so it reads as a printed sheet
    P.card(Vector(c) + nrm * 0.003, normal, w + 0.02, h + 0.02, M['white'])


def ceiling_lights(P, x0, x1, y0, y1, z, nx, ny, cl, energy=90):
    for i in range(nx):
        for j in range(ny):
            x = x0 + (x1 - x0) * (i + 0.5) / nx
            y = y0 + (y1 - y0) * (j + 0.5) / ny
            P.box((x, y, z - 0.02), (1.2, 0.6, 0.04), M['grid'])
            P.box((x, y, z - 0.045), (1.12, 0.52, 0.01), M['light'])
            ob = K.area_light(cl, f'{cl.name}_light{i}_{j}', (x, y, z - 0.08), energy * 0.35, 1.1, (0.88, 0.94, 1.0), size_y=0.5, shadow=False)
            ob['base'] = energy * 0.35   # time_of_day() scales it (brighter than this by day, brighter still at night)


def ceiling(P, x0, x1, y0, y1, z):
    """A drop ceiling with its metal grid, 1 cm inside the outer walls (its edges never meet the brick's face)."""
    x0, x1 = inner_x(x0, x1)
    y0, y1 = max(y0, Y0 + T - 0.01), min(y1, Y1 - T + 0.01)
    P.box(((x0 + x1) / 2, (y0 + y1) / 2, z + 0.02), (x1 - x0, y1 - y0, 0.04), M['ceiling'])
    for x in range(int(math.ceil(x0 / 0.6)), int(x1 / 0.6) + 1):   # the drop-ceiling grid
        P.box((x * 0.6, (y0 + y1) / 2, z - 0.005), (0.025, y1 - y0, 0.012), M['grid'])
    for y in range(int(math.ceil(y0 / 1.2)), int(y1 / 1.2) + 1):
        P.box(((x0 + x1) / 2, y * 1.2, z - 0.005), (x1 - x0, 0.025, 0.012), M['grid'])


def mark(area, name, x, y, z=0.0, facing=0.0, sit=False):
    MARKS.setdefault(area, {})[name] = dict(at=[round(x, 3), round(y, 3), round(z, 3)], facing=facing, sit=sit)


def cam(area, name, pos, tgt, lens=28):
    CAMS.setdefault(area, {})[name] = dict(pos=[round(v, 3) for v in pos], tgt=[round(v, 3) for v in tgt], lens=lens)


# ================================================================= props (built once, placed many times)
def prop_desk():
    P = K.Prop('desk')
    P.box((0, 0, 0.74), (0.66, 0.5, 0.035), M['plywood'])
    P.box((0, 0.02, 0.62), (0.6, 0.42, 0.14), M['frame'])          # the book box under the top
    for x in (-0.29, 0.29):
        for y in (-0.2, 0.2):
            P.cyl((x, y, 0.36), 0.016, 0.72, M['metal'], n=10)
    for y in (-0.2, 0.2):
        P.cyl((0, y, 0.12), 0.012, 0.58, M['metal'], axis='x', n=8)
    return P.mesh(bevel=0.006)


def prop_chair(mat):
    P = K.Prop('chair')
    P.box((0, 0, 0.45), (0.42, 0.4, 0.03), mat)
    P.box((0, 0.21, 0.72), (0.42, 0.03, 0.3), mat, taper=(0.95, 1.0))
    for x in (-0.18, 0.18):
        for y in (-0.17, 0.17):
            P.cyl((x, y, 0.22), 0.012, 0.45, M['metal'], n=8)
        P.cyl((x, 0.19, 0.58), 0.011, 0.28, M['metal'], n=8)
    return P.mesh(bevel=0.008)


def prop_locker(mat):
    P = K.Prop('locker')
    P.box((0, 0, 0.95), (0.38, 0.45, 1.82), mat)
    for i in range(5):   # vents
        P.box((0, -0.228, 1.62 + i * 0.035), (0.2, 0.01, 0.012), M['dark'])
        P.box((0, -0.228, 0.32 + i * 0.035), (0.2, 0.01, 0.012), M['dark'])
    P.box((0.12, -0.235, 1.0), (0.03, 0.03, 0.14), M['chrome'])
    P.box((0, -0.226, 1.83), (0.36, 0.005, 0.005), M['dark'])
    P.box((0, 0, 0.03), (0.38, 0.45, 0.06), M['dark'])
    return P.mesh(bevel=0.004)


def prop_teacher_desk():
    P = K.Prop('teacher_desk')
    P.box((0, 0, 0.75), (1.5, 0.75, 0.04), M['oak'])
    P.box((-0.55, 0, 0.37), (0.38, 0.7, 0.72), M['oak'])
    P.box((0.55, 0, 0.37), (0.38, 0.7, 0.72), M['oak'])
    P.box((0, 0.3, 0.45), (0.74, 0.04, 0.5), M['oak'])
    for i in range(3):
        P.box((-0.55, -0.355, 0.15 + i * 0.22), (0.3, 0.01, 0.15), M['oak'])
        P.box((-0.55, -0.37, 0.2 + i * 0.22), (0.1, 0.02, 0.02), M['chrome'])
    P.box((0.3, 0.05, 0.795), (0.32, 0.23, 0.05), M['paper'])          # a stack of papers
    P.box((-0.25, -0.05, 0.78), (0.24, 0.3, 0.02), M['dark'])          # a laptop
    P.box((-0.25, 0.1, 0.9), (0.24, 0.02, 0.2), M['dark'])
    P.cyl((0.6, 0.15, 0.83), 0.04, 0.12, M['chair_orange'], n=14)      # a mug
    P.cyl((0.6, -0.15, 0.81), 0.045, 0.07, M['mat_red'], n=14)         # an apple
    return P.mesh(bevel=0.008)


def prop_bookshelf(w=1.8, h=2.0, d=0.35, books=True):
    P = K.Prop('bookshelf')
    for x in (-w / 2, w / 2):
        P.box((x, 0, h / 2), (0.03, d, h), M['oak'])
    for i in range(6):
        P.box((0, 0, 0.03 + i * (h - 0.06) / 5), (w, d, 0.03), M['oak'])
    P.box((0, d / 2 - 0.01, h / 2), (w, 0.01, h), M['oak'])
    me = P.mesh(bevel=0.005)
    return me


def prop_book():
    P = K.Prop('book')
    P.box((0, 0, 0.12), (0.03, 0.2, 0.24), M['book'])
    P.box((0, 0.0, 0.12), (0.032, 0.18, 0.22), M['paper'])
    return P.mesh(bevel=0.002)


def prop_cafe_table():
    P = K.Prop('cafe_table')
    P.box((0, 0, 0.74), (2.4, 0.8, 0.04), M['table_top'])
    P.box((0, 0, 0.7), (2.3, 0.08, 0.06), M['metal'])
    for x in (-0.95, 0.95):   # two legs with feet, and a rail low down along the middle that carries the stools
        P.box((x, 0, 0.38), (0.06, 0.06, 0.72), M['metal'])
        P.box((x, 0, 0.03), (0.08, 0.72, 0.05), M['metal'])
    P.box((0, 0, 0.12), (1.96, 0.06, 0.05), M['metal'])
    for x in (-0.8, -0.27, 0.27, 0.8):   # attached round stools on both sides: a seat on a post, an arm to the rail
        for y in (-0.62, 0.62):
            P.cyl((x, y, 0.465), 0.17, 0.05, M['stool'], n=20)
            P.cyl((x, y, 0.435), 0.12, 0.02, M['metal'], n=16)
            P.cyl((x, y, 0.27), 0.022, 0.33, M['metal'], n=8)
            P.cyl((x, y / 2, 0.12), 0.02, abs(y), M['metal'], axis='y', n=8)
            P.cyl((x, y, 0.105), 0.035, 0.03, M['metal'], n=10)
    return P.mesh(bevel=0.006)


def prop_lab_bench():
    P = K.Prop('lab_bench')
    P.box((0, 0, 0.88), (2.4, 0.9, 0.05), M['black_top'])
    P.box((0, 0, 0.43), (2.3, 0.82, 0.84), M['oak'])
    for i in range(4):
        P.box((-0.86 + i * 0.57, -0.415, 0.45), (0.52, 0.01, 0.7), M['oak'])
        P.box((-0.86 + i * 0.57, -0.43, 0.75), (0.12, 0.02, 0.02), M['chrome'])
    P.box((0, 0, 0.88), (0.5, 0.35, 0.06), M['metal'])                 # the sink
    P.cyl((0, 0.25, 1.05), 0.015, 0.3, M['chrome'], n=10)              # the gooseneck tap
    P.cyl((0, 0.15, 1.2), 0.013, 0.22, M['chrome'], axis='y', n=10)
    for x in (-0.8, 0.8):   # gas taps
        P.cyl((x, 0.38, 0.95), 0.012, 0.08, M['chrome'], n=8)
    return P.mesh(bevel=0.006)


def prop_stool():
    P = K.Prop('lab_stool')
    P.cyl((0, 0, 0.66), 0.17, 0.05, M['dark'], n=18)
    P.cyl((0, 0, 0.33), 0.02, 0.64, M['metal'], n=8)
    P.cyl((0, 0, 0.02), 0.2, 0.03, M['metal'], n=18, r2=0.16)
    P.cyl((0, 0, 0.25), 0.14, 0.02, M['metal'], n=18)
    return P.mesh(bevel=0.005)


def prop_tree(seed, h=6.0):
    r = random.Random(seed)
    P = K.Prop('tree')
    P.cyl((0, 0, h * 0.25), 0.16, h * 0.5, M['bark'], n=12, r2=0.11)
    for i in range(r.randint(3, 4)):
        a = r.uniform(0, 6.28)
        P.cyl((math.cos(a) * 0.4, math.sin(a) * 0.4, h * 0.52), 0.06, 1.2, M['bark'], n=8, r2=0.03)
    me = P.mesh(bevel=0.01)
    return me


def tree(cl, x, y, seed, h=6.0):
    cl = coll('Trees') if cl.name == 'Exterior' else cl
    """A tree: a trunk and a crown of overlapping leafy blobs."""
    r = random.Random(seed)
    K.place(TREE_TRUNK, cl, (x, y, 0), r.uniform(0, 360))
    for i in range(7):
        a, rr = r.uniform(0, 6.28), r.uniform(0.0, 1.3)
        z = h * 0.62 + r.uniform(-0.6, 1.2)
        s = r.uniform(1.3, 2.0) * (h / 6)
        ob = K.place(LEAF_BLOB, cl, (x + math.cos(a) * rr, y + math.sin(a) * rr, z), r.uniform(0, 360), scale=(s, s, s * 0.85))
        if i % 2:
            ob.data = LEAF_BLOB2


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


def bush(cl, x, y, s=0.9, seed=0):
    cl = coll('Trees') if cl.name == 'Exterior' else cl
    r = random.Random(seed)
    for i in range(3):
        k = s * r.uniform(0.6, 1.0)
        K.place(LEAF_BLOB2 if i % 2 else LEAF_BLOB, cl, (x + r.uniform(-0.5, 0.5) * s, y + r.uniform(-0.3, 0.3) * s, k * 0.55), r.uniform(0, 360),
                scale=(k, k, k * 0.7))


DESK = prop_desk()
CHAIR = prop_chair(M['chair_blue'])
CHAIR2 = prop_chair(M['chair_orange'])
LOCKER_B = prop_locker(M['locker_blue'])
LOCKER_R = prop_locker(M['locker_red'])
TDESK = prop_teacher_desk()
SHELF = prop_bookshelf()
BOOK = prop_book()
CAFE = prop_cafe_table()
LAB = prop_lab_bench()
STOOL = prop_stool()
TREE_TRUNK = prop_tree(1)
LEAF_BLOB = leaf_blob(M['leaves'])
LEAF_BLOB2 = leaf_blob(M['leaves2'])


def fill_shelf(cl, x, y, rot, w=1.8, h=2.0, seed=0):
    """A bookshelf full of books (each book picks its own colour)."""
    r = random.Random(seed)
    K.place(SHELF, cl, (x, y, 0), rot)
    a = math.radians(rot)
    ux, uy = math.cos(a), math.sin(a)
    for i in range(5):
        z = 0.045 + i * (h - 0.06) / 5
        s = -w / 2 + 0.05
        while s < w / 2 - 0.08:
            th = r.uniform(0.025, 0.045)
            if r.random() < 0.06:
                s += 0.12
                continue
            sc = r.uniform(0.8, 1.15)
            K.place(BOOK, cl, (x + ux * s, y + uy * s, z), rot + r.uniform(-3, 3), scale=(th / 0.03, 1, sc))
            s += th + 0.004


# ================================================================= the building shell
# The outside walls, the slabs between storeys and the roof are 'Building' (seen from everywhere). Each storey's inside
# (its floors, the walls between rooms with their doors, its ceilings) is its own collection, Floor1..Floor3, so a shot
# on one floor hides the others: Freestyle traces every object in view, even behind walls.
def door_spans(k):
    """Every opening between storey k's hallway and its rooms: (side 'f'/'b', x0, x1, top, kind)."""
    front, back = FLOORS[k]
    out = []
    for (n, x0, x1, _) in front:
        out.append(('f', x0 + 0.6, x1 - 0.6, 3.0, 'open') if n == 'lobby' else ('f', x1 - 1.6, x1 - 0.6, 2.2, 'door'))
    for (n, x0, x1) in back:
        if n in ('cafeteria', 'gym'):
            c = (x0 + x1) / 2
            out.append(('b', c - 1.0, c + 1.0, 2.4, 'double'))
        elif n.startswith('corridor'):
            out.append(('b', x0, x1, 2.6, 'open'))
        elif n == 'gym_air':   # the upstairs hallway looks down into the gym through four windows
            for i in range(4):
                c = x0 + (x1 - x0) * (i + 0.5) / 4
                out.append(('b', c - 1.6, c + 1.6, 2.2, 'window'))
        else:
            out.append(('b', x0 + 0.6, x0 + 1.6, 2.2, 'door'))
    return out


def inner_x(x0, x1):
    """Clamps a span along the building to 1 cm inside the outer walls, so inside faces never meet the brick's face."""
    return max(x0, X0 + T - 0.01), min(x1, X1 - T + 0.01)


def side_lines(x0, x1):
    """A room's west and east wall lines, for what is fixed to those walls: measured like the inside walls (centred on
    the room's edges, TI thick). At the ends of the building the outer wall is thicker (T), so there the line moves in
    until its face is the brick's inner face. Otherwise posters, boards and pads end up inside the brick, hidden, with
    only their ink lines showing through it."""
    return (X0 + T - TI / 2 if x0 <= X0 else x0), (X1 - T + TI / 2 if x1 >= X1 else x1)


def slab(P, z0, z1, holes):
    """The floor slab between two storeys (1 cm into the outer walls) with rectangular holes (x0, x1, y0, y1)."""
    xa, xb = X0 + T - 0.01, X1 - T + 0.01
    ya, yb = Y0 + T - 0.01, Y1 - T + 0.01
    xs = sorted({xa, xb} | {min(max(v, xa), xb) for h in holes for v in h[:2]})
    for a, b in zip(xs, xs[1:]):
        if b - a < 1e-6:
            continue
        mid = (a + b) / 2
        y = ya
        for (c0, c1) in sorted((h[2], h[3]) for h in holes if h[0] <= mid <= h[1]):
            if c0 > y:
                P.box(((a + b) / 2, (y + c0) / 2, (z0 + z1) / 2), (b - a, c0 - y, z1 - z0), M['concrete'])
            y = max(y, c1)
        if y < yb:
            P.box(((a + b) / 2, (y + yb) / 2, (z0 + z1) / 2), (b - a, yb - y, z1 - z0), M['concrete'])


def band_holes(holes, z0, z1):
    """The wall holes (s0, s1, h0, h1) that reach into the band of wall between heights z0 and z1."""
    return [h for h in holes if h[2] < z1 and h[3] > z0]


def outer_shell():
    rest = K.Prop('shell')       # what only shows from outside: the slabs, the roof and parapet, the bands and base course
    P = Split('shell', rest)     # the walls, windows and doors, each with the areas it bounds
    tops = [k * STOREY for k in range(NFLOORS)] + [HTOP]   # each storey's band of outer wall
    # ---- the front: windows on every storey, the main doors on the ground floor
    holes_f = [(-2.0 - X0, 2.0 - X0, 0.0, 2.6)]
    for k in range(NFLOORS):
        z = k * STOREY
        for (n, x0, x1, _) in FLOORS[k][0]:
            if n == 'lobby':
                continue
            nwin = max(1, int((x1 - x0) // 3.2))
            for i in range(nwin):
                c = x0 + (x1 - x0) * (i + 0.5) / nwin - X0
                holes_f.append((c - 1.0, c + 1.0, z + 0.95, z + 2.75))
    # ---- the back: room windows, the gym's high windows, a tall window at every stair landing
    holes_b = [(x - 1.0 - X0, x + 1.0 - X0, 1.0, 2.7) for x in (-29, -25, -21, -17, -11, -7, 7, 11)]
    holes_b += [(x - 1.1 - X0, x + 1.1 - X0, 4.6, 6.6) for x in (17, 20, 23, 26, 29)]
    for k in range(1, NFLOORS):
        z = k * STOREY
        for (n, x0, x1) in FLOORS[k][1]:
            if n.startswith('class'):
                nwin = max(1, int((x1 - x0) // 4.0))
                for i in range(nwin):
                    c = x0 + (x1 - x0) * (i + 0.5) / nwin - X0
                    holes_b.append((c - 1.0, c + 1.0, z + 1.0, z + 2.7))
    for k in range(NFLOORS - 1):
        zl = k * STOREY + STOREY / 2
        holes_b.append((-1.2 - X0, 1.2 - X0, zl + 0.9, zl + 2.5))
    for (y, th, mat, holes, yw) in ((T * 0.3, T * 0.6, M['brick'], holes_f, T / 2), (T * 0.8, T * 0.4, M['block_cream'], holes_f, T / 2),
                                    (Y1 - T * 0.3, T * 0.6, M['brick'], holes_b, Y1 - T / 2),
                                    (Y1 - T * 0.8, T * 0.4, M['block_cream'], holes_b, Y1 - T / 2)):
        for z0, z1 in zip(tops, tops[1:]):
            wall(P, (X0, y), (X1, y), z0, z1, th, mat, band_holes(holes, z0, z1))
    for (a, b, z0, z1) in holes_f[1:]:
        window(P, (X0, T / 2), (X1, T / 2), a, b, z0, z1, T)
    for (a, b, z0, z1) in holes_b:
        window(P, (X0, Y1 - T / 2), (X1, Y1 - T / 2), a, b, z0, z1, T)
    door(P, (X0, T / 2), (X1, T / 2), -2.0 - X0, 4.0, 2.6, mat=M['frame'], double=True, big_glass=True)
    P.box((0, T / 2, 2.6 + 0.25), (4.2, T, 0.5), M['glass'])          # the transom over the doors
    # ---- the ends: the front rooms' windows on every storey, the hallway's doors (a window upstairs), the upstairs
    # back rooms' windows
    for x, sgn in ((X0, 1), (X1, -1)):
        hs = [(HALL[0] + 0.5, HALL[1] - 0.5, 0, 2.4)]
        for k in range(NFLOORS):
            z = k * STOREY
            hs += [(3.0, 5.0, z + 0.95, z + 2.75), (5.6, 7.6, z + 0.95, z + 2.75)]
            if k > 0:
                hs += [(HALL[0] + 0.6, HALL[1] - 0.6, z + 0.95, z + 2.75), (15.0, 17.0, z + 1.0, z + 2.7), (20.5, 22.5, z + 1.0, z + 2.7)]
        for (xx, th, mat) in ((x + sgn * T * 0.3, T * 0.6, M['brick']), (x + sgn * T * 0.8, T * 0.4, M['block_cream'])):
            for z0, z1 in zip(tops, tops[1:]):
                wall(P, (xx, Y0), (xx, Y1), z0, z1, th, mat, band_holes(hs, z0, z1))
        for (a, b, z0, z1) in hs[1:]:
            window(P, (x + sgn * T / 2, Y0), (x + sgn * T / 2, Y1), a, b, z0, z1, T)
        door(P, (x + sgn * T / 2, Y0), (x + sgn * T / 2, Y1), HALL[0] + 0.5, 2.0, 2.4, mat=M['frame'], double=True, big_glass=True)
    # ---- the slabs between storeys: open over the stairwell; the first one is also open over the gym (two storeys tall)
    stair_hole = (STAIR[0] - 0.05, STAIR[1] + 0.05, WC_Y, Y1 + 1)
    for k in range(1, NFLOORS):
        z = k * STOREY
        holes = [stair_hole] + ([(GYM[0], X1 + 1, HALL[1], Y1 + 1)] if k == 1 else [])
        slab(rest, z - SLAB + 0.01, z - 0.02, holes)
    # the gym's own walls rise through both storeys (west, and toward the hallway above the ground floor)
    wall(P, (GYM[0], HALL[1]), (GYM[0], Y1 - T + 0.01), 0, H2 + 0.005, TI, M['plaster'])
    wall(P, (GYM[0], HALL[1]), (X1 - T + 0.01, HALL[1]), H1 + 0.05, STOREY, TI, M['block_navy'])
    # ---- the roof (1 cm above the top ceilings, so the two never share a plane), the parapet
    rest.box((0, (Y0 + Y1) / 2, HTOP + 0.16), (X1 - X0, Y1 - Y0, 0.3), M['roof'])
    for (a, b) in (((X0, Y0), (X1, Y0)), ((X0, Y1), (X1, Y1)), ((X0, Y0), (X0, Y1)), ((X1, Y0), (X1, Y1))):
        wall(rest, a, b, HTOP, HTOP + 0.7, 0.32, M['brick'])
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        rot = 0 if a[1] == b[1] else 90
        rest.box((mid[0], mid[1], HTOP + 0.76), (L + 0.4, 0.42, 0.12), M['concrete'], rot=rot)
    # ---- a concrete band at every floor slab (broken at the stair windows), and a base course
    for (cx, cy, rot, L) in ((0, -0.03, 0, X1 - X0 + 0.2), (X0 - 0.03, Y1 / 2, 90, Y1 + 0.2), (X1 + 0.03, Y1 / 2, 90, Y1 + 0.2)):
        for k in range(1, NFLOORS):
            rest.box((cx, cy, k * STOREY - SLAB / 2), (L, 0.12, 0.3), M['concrete'], rot=rot)
        rest.box((cx, cy, 0.15), (L, 0.1, 0.3), M['concrete'], rot=rot)
    for (a, b) in ((X0 - 0.1, -1.25), (1.25, X1 + 0.1)):
        for k in range(1, NFLOORS):
            rest.box(((a + b) / 2, Y1 + 0.03, k * STOREY - SLAB / 2), (b - a, 0.12, 0.3), M['concrete'])
    rest.box((0, Y1 + 0.03, 0.15), (X1 - X0 + 0.2, 0.1, 0.3), M['concrete'])
    P.build(bevel=0.016)


def floor_box(P, x0, x1, y0, y1, z, mat, k):
    """A floor's surface with its top at z (upstairs: 1 cm inside the outer walls)."""
    if k > 0:
        x0, x1 = inner_x(x0, x1)
        y0, y1 = max(y0, Y0 + T - 0.01), min(y1, Y1 - T + 0.01)
    P.box(((x0 + x1) / 2, (y0 + y1) / 2, z - 0.05), (x1 - x0, y1 - y0, 0.1), mat)


def floor_shell(k):
    """Storey k's inside: the floors, the hallway's two walls with their doors, the walls between rooms, the restroom
    block (and the corridor through it to the stairs), and the ceilings."""
    front, back = FLOORS[k]
    z = k * STOREY
    zt = z + H1 + 0.05             # inside walls reach just above the ceilings (not up to the next floor's surface)
    cl = coll(f'Floor{k + 1}')
    P = K.Prop(f'floor{k + 1}')
    # ---- floors
    for (n, x0, x1, _) in front:
        mat = M['hall_floor'] if n == 'lobby' else (M['wood_floor'] if n == 'office' else M['class_floor'])
        floor_box(P, x0, x1, T, HALL[0], z, mat, k)
    floor_box(P, X0, X1, HALL[0], HALL[1], z, M['hall_floor'], k)
    for (n, x0, x1) in back:
        if n == 'gym_air':
            continue
        if n.startswith('corridor'):
            floor_box(P, x0, x1, HALL[1], WC_Y, z, M['hall_floor'], k)
            continue
        mat = {'cafeteria': M['hall_floor'], 'library': M['carpet'], 'gym': M['gym_floor'], 'lab': M['class_floor']}.get(n)
        if mat is None:
            mat = M['wc_floor'] if n.startswith('restroom') else M['class_floor']
        floor_box(P, x0, x1, HALL[1], WC_Y if n.startswith('restroom') else Y1, z, mat, k)
    for (a, b) in ((-4, STAIR[0] - TI), (STAIR[1] + TI, 4)):   # the closets beside the stairwell
        floor_box(P, a, b, WC_Y, Y1, z, M['wc_floor'], k)
    # ---- the hallway's walls, with doors (and on the first upstairs storey, windows down into the gym)
    spans = door_spans(k)
    xa, xb = inner_x(X0, X1)
    for side, y in (('f', HALL[0]), ('b', HALL[1])):
        holes = []
        for (s, a, b, top, kind) in spans:
            if s == side:
                holes.append((a - xa, b - xa, z + 1.0, z + top) if kind == 'window' else (a - xa, b - xa, z, z + top))
        if side == 'b' and k == 1:   # the cream wall stops at the gym; above the gym's doors it is the gym's navy
            g = GYM[0] - xa
            wall(P, (xa, y), (GYM[0], y), z, zt, TI, M['block_cream'], [h for h in holes if h[1] <= g])
            wall(P, (GYM[0], y), (xb, y), z, zt, TI, M['block_navy'], [(h[0] - g, h[1] - g, h[2], h[3]) for h in holes if h[0] >= g])
        else:
            wall(P, (xa, y), (xb, y), z, zt, TI, M['block_cream'], holes)
        for (s, a, b, top, kind) in spans:
            if s != side:
                continue
            if kind == 'door':
                door(P, (xa, y), (xb, y), a - xa, b - a, top, z0=z)
            elif kind == 'double':
                door(P, (xa, y), (xb, y), a - xa, b - a, top, double=True, z0=z)
            elif kind == 'window':
                window(P, (xa, y), (xb, y), a - xa, b - xa, z + 1.0, z + top, TI, sill=False)
    # ---- walls between rooms
    for (n, x0, x1, _) in front[1:]:
        wall(P, (x0, T - 0.01), (x0, HALL[0]), z, zt, TI, M['plaster'])
    for (n, x0, x1) in back[1:]:
        if x0 == GYM[0] and k < 2:
            continue   # the gym's west wall is the building's (it rises through both storeys)
        short = n.startswith('corridor') or (n.startswith('restroom_b'))
        mat = M['wc_tiles'] if (n.startswith('restroom') or n.startswith('corridor')) else M['plaster']
        wall(P, (x0, HALL[1]), (x0, WC_Y if short else Y1 - T + 0.01), z, zt, TI, mat)
    # the restroom block's back wall (the corridor goes through it to the stairs)
    wall(P, (-4, WC_Y), (4, WC_Y), z, zt, TI, M['wc_tiles'], [(3.0, 5.0, z, z + 2.6)])
    # ---- ceilings (the gym is two storeys tall; the stairwell is open to the top)
    for (n, x0, x1, _) in front:
        ceiling(P, x0, x1, T, HALL[0], z + H1)
    ceiling(P, X0, X1, HALL[0], HALL[1], z + H1 - 0.3)
    for (n, x0, x1) in back:
        if n == 'gym':
            continue
        if n == 'gym_air':
            P.box(((GYM[0] + X1 - T) / 2, (HALL[1] + Y1 - T) / 2, z + H1 + 0.02), (X1 - T - GYM[0], Y1 - T - HALL[1], 0.04), M['ceiling'])
            continue
        y1 = WC_Y if (n.startswith('restroom') or n.startswith('corridor')) else Y1
        ceiling(P, x0, x1, HALL[1], y1, z + H1)
    P.build(cl, bevel=0.016)


# ================================================================= rooms
def classroom(n, x0, x1, label, wall_mat, board='whiteboard_math', back=False):
    """A classroom: rows of desks facing the board on the east wall, the teacher's desk, posters, a clock, a bookshelf
    and ceiling lights. Front rooms have their windows on the street side; back rooms (back=True) are deeper, with
    their windows on the back wall, toward the sports field."""
    cl = coll(n)
    P = K.Prop(n)
    y0, y1 = (HALL[1], Y1 - T) if back else (T, HALL[0])
    cx = (x0 + x1) / 2
    wl0, wl1 = side_lines(x0, x1)
    # wainscot and walls tinted per room (a painted coat over the block)
    for (a, b) in (((wl0 + TI / 2, y0), (wl0 + TI / 2, y1)), ((wl1 - TI / 2, y0), (wl1 - TI / 2, y1))):
        wall(P, (a[0] + (0.02 if a[0] < cx else -0.02), a[1]), (b[0] + (0.02 if a[0] < cx else -0.02), b[1]), 1.0, H1, 0.02, wall_mat)
        wall(P, (a[0] + (0.025 if a[0] < cx else -0.025), a[1]), (b[0] + (0.025 if a[0] < cx else -0.025), b[1]), 0.0, 1.0, 0.025, M['block_teal'])
    # the board on the side wall (x1 side), the teacher's desk in front of it
    bx = wl1 - TI - 0.03
    P.box((bx, (y0 + y1) / 2 + 0.6, 1.55), (0.04, 3.6, 1.25), M['frame'])
    P.card((bx - 0.025, (y0 + y1) / 2 + 0.6, 1.55), (-1, 0, 0), 3.5, 1.15, art(board, rough=0.12))
    P.box((bx - 0.06, (y0 + y1) / 2 + 0.6, 0.92), (0.08, 3.5, 0.03), M['frame'])
    for i, c in enumerate((M['chair_blue'], M['mat_red'], M['dark'])):
        P.cyl((bx - 0.07, (y0 + y1) / 2 - 0.4 + i * 0.08, 0.95), 0.009, 0.12, c, axis='y', n=8)
    K.place(TDESK, cl, (x1 - 1.6, (y0 + y1) / 2 + 2.3, 0), 90)
    K.place(CHAIR2, cl, (x1 - 1.05, (y0 + y1) / 2 + 2.3, 0), -90)
    mark(n, 'teacher_desk', x1 - 1.0, (y0 + y1) / 2 + 2.3, 0, -90, sit=True)
    mark(n, 'teacher_board', x1 - 0.9, (y0 + y1) / 2 - 0.6, 0, 90)
    # rows of desks facing the board (+x)
    cols = 5 if (x1 - x0) > 9 else 4
    for i in range(cols):
        for j in range(int((y1 - y0 - 2.2) // 1.35) if back else 5):
            dx = x0 + 1.3 + i * 1.25
            dy = y0 + 1.25 + j * 1.35
            K.place(DESK, cl, (dx, dy, 0), 90)
            K.place(CHAIR, cl, (dx - 0.48, dy, 0), 90)
            mark(n, f'seat_{i}_{j}', dx - 0.45, dy, 0, 90, sit=True)
    # posters, clock, flag-free decorations
    px = wl0 + TI / 2 + 0.032   # on the painted coat's face
    poster(P, (px, y0 + 2.0, 1.9), (1, 0, 0), 0.9, 1.2, 'poster_read')
    poster(P, (px, y0 + 4.2, 1.9), (1, 0, 0), 0.9, 1.2, 'poster_kind')
    poster(P, (px, y0 + 6.4, 1.9), (1, 0, 0), 0.9, 1.2, 'poster_pi' if 'math' in board else 'poster_science')
    P.cyl((bx - 0.03, y1 - 1.2, 2.8), 0.2, 0.04, M['frame'], axis='x', n=32)
    P.card((bx - 0.055, y1 - 1.2, 2.8), (-1, 0, 0), 0.36, 0.36, art('clock_face', rough=0.3))
    seed = sum(map(ord, n)) % 100   # the same books on the shelf every build
    if back:   # against the hallway wall, clear of the door
        fill_shelf(cl, x0 + 4.0, y0 + TI / 2 + 0.2, 0, seed=seed)
    else:
        fill_shelf(cl, x0 + 1.6, y1 - TI - 0.2, 180, seed=seed)
    ceiling_lights(P, x0, x1, y0, y1, H1, 2, 3 if back else 2, cl, energy=110)
    P.build(cl, bevel=0.009)
    cam(n, 'wide_from_back', (x0 + 0.8, y0 + 1.0, 2.2), (x1 - 0.8, y1 - 2.5, 1.0), 20)
    cam(n, 'board', (x0 + 3.5, (y0 + y1) / 2 - 1.5, 1.4), (x1, (y0 + y1) / 2 + 0.5, 1.4), 24)
    cam(n, 'desks_low', (x1 - 2.0, y0 + 1.0, 1.1), (x0 + 2.0, y1 - 1.5, 0.9), 24)
    if back:   # toward the windows and the sports field
        cam(n, 'windows', (x0 + 2.2, y0 + 1.2, 1.5), (x0 + 6.0, y1, 1.55), 22)
    else:      # toward the windows and the street
        cam(n, 'windows', (x0 + 2.2, y1 - 1.2, 1.5), (x0 + 6.0, y0, 1.55), 22)


BRAILLE = {'#': (3, 4, 5, 6), '1': (1,), '2': (1, 2), '3': (1, 4), '4': (1, 4, 5), '5': (1, 5), '6': (1, 2, 4), '7': (1, 2, 4, 5),
           '8': (1, 2, 5), '9': (2, 4), '0': (2, 4, 5)}   # braille cells: dots 1-3 down the left column, 4-6 down the right


def room_sign(S, cl, rn, at, side):
    """A room sign on the hallway wall at `at` (x, the wall's face y), facing the hallway (side +1: toward +y): a dark
    plate with the room number and, under it, the same number in braille (the number sign, then a cell per digit)."""
    x, yw = at
    num = rn[-3:]
    S.box((x, yw + side * 0.006, 1.5), (0.2, 0.012, 0.24), M['locker_blue'])
    K.text3d(cl, f'sign_{rn}', num, (x, yw + side * 0.0135, 1.555), 0.075, M['white'], depth=0.003, rot=(90, 0, 180 if side > 0 else 0),
             font=os.path.join(FONTS, 'Nunito-Black.ttf'))
    right = -side                    # reading left to right, facing the sign
    cells = ['#'] + list(num)
    pitch, dot = 0.0085, 0.0029
    x0 = x - right * pitch * (len(cells) - 1) / 2
    for i, ch in enumerate(cells):
        for d in BRAILLE[ch]:
            col, row = (d - 1) // 3, (d - 1) % 3
            cx = x0 + right * (i * pitch + (col - 0.5) * dot)
            S.cyl((cx, yw + side * 0.0128, 1.452 - row * dot), 0.0012, 0.0016, M['white'], axis='y', n=10)


def hallway(k=0):
    """Storey k's hallway: lockers along both walls (not at doors, the lobby or the windows into the gym), a two-tone
    painted wall above them, bulletin boards, room numbers and signs over the doors, exit signs, water fountains, a
    clock and a row of ceiling lights. Built at ground level; upstairs ones are lifted to their storey."""
    n = 'hallway' if k == 0 else f'hallway{k + 1}'
    cl = coll(n)
    P = K.Prop(n)
    y0, y1 = HALL
    front, back = FLOORS[k]
    gaps = [(s, a - 0.3, b + 0.3) for (s, a, b, top, kind) in door_spans(k)]
    # lockers along both walls, except at doors, windows and the lobby
    for side, y, rot, loc in (('f', y0 + TI / 2 + 0.23, 180, LOCKER_B), ('b', y1 - TI / 2 - 0.23, 0, LOCKER_R)):
        x = X0 + 0.6
        while x < X1 - 0.6:
            if any(s == side and a - 0.2 < x < b + 0.2 for (s, a, b) in gaps) or (side == 'f' and k == 0 and -4.4 < x < 4.4) or \
                    (side == 'b' and any(rn == 'gym_air' and x0 - 0.5 < x for (rn, x0, x1) in back)):
                x += 0.39
                continue
            K.place(loc, cl, (x, y, 0), rot)
            x += 0.39
    # a two-tone painted wall above the lockers
    for (y, s) in ((y0 + TI / 2 + 0.012, 1), (y1 - TI / 2 - 0.012, -1)):
        wall(P, (X0 + T - 0.01, y), (X1 - T + 0.01, y), 2.0, H1 - 0.3, 0.012, M['block_teal'] if s > 0 else M['block_navy'],
             [(a - X0 - T + 0.01, b - X0 - T + 0.01, 0, 2.6) for (sd, a, b) in gaps if (sd == 'f') == (s > 0)])
    # bulletin boards, posters, room numbers and signs over the doors, exit signs, water fountains, a clock
    for x in ((-18.5, 17.5) if k == 0 else (-18.5, 8.0)):
        P.box((x, y1 - TI / 2 - 0.02, 2.45), (2.2, 0.04, 1.0), M['trim'])
        P.card((x, y1 - TI / 2 - 0.045, 2.45), (0, -1, 0), 2.1, 0.92, art('bulletin', rough=0.9))
    nunito = os.path.join(FONTS, 'Nunito-Black.ttf')
    for (rn, x0, x1, label) in front:
        if rn.startswith('class'):
            K.text3d(cl, f'num_{rn}', rn[-3:], (x1 - 1.1, y0 + TI / 2 + 0.02, 2.45), 0.22, M['white'], depth=0.02, rot=(90, 0, 180), font=nunito)
            P.box((x1 - 1.1, y0 + TI / 2 + 0.01, 2.47), (0.62, 0.02, 0.3), M['locker_blue'])
    signs = {'cafeteria': 'sign_cafeteria', 'library': 'sign_library', 'lab': 'sign_lab', 'gym': 'sign_gym'}
    for (rn, x0, x1) in back:
        if rn == 'gym_air':
            continue
        if rn.startswith('class'):   # an upstairs classroom: its number over the door
            K.text3d(cl, f'num_{rn}', rn[-3:], (x0 + 1.1, y1 - TI / 2 - 0.02, 2.45), 0.22, M['white'], depth=0.02, rot=(90, 0, 0), font=nunito)
            P.box((x0 + 1.1, y1 - TI / 2 - 0.01, 2.47), (0.62, 0.02, 0.3), M['locker_blue'])
            continue
        if rn.startswith('corridor'):
            sgn, c, z = 'sign_stairs', (x0 + x1) / 2, 2.8
        elif rn.startswith('restroom'):
            sgn, c, z = ('sign_restroom_g' if rn.startswith('restroom_g') else 'sign_restroom_b'), x0 + 1.1, 2.75
        else:
            sgn, c, z = signs[rn], ((x0 + x1) / 2 if rn in ('cafeteria', 'gym') else x0 + 1.1), 2.75
        P.box((c, y1 - TI / 2 - 0.012, z), (1.24, 0.02, 0.33), M['frame'])
        P.card((c, y1 - TI / 2 - 0.025, z), (0, -1, 0), 1.2, 0.3, art(sgn, rough=0.4))
    P.card((-8.0, y1 - TI / 2 - 0.02, 2.45), (0, -1, 0), 2.4, 0.45, art('sign_norun', rough=0.5))
    for x in (X0 + 1.2, X1 - 1.2):
        P.box((x, (y0 + y1) / 2, H1 - 0.45), (0.05, 0.36, 0.16), M['white'])
        P.card((x + (0.03 if x < 0 else -0.03), (y0 + y1) / 2, H1 - 0.45), (1 if x < 0 else -1, 0, 0), 0.34, 0.15, art('exit', emit=2.5, rough=0.4))
    for x in (-9.0, 9.5):   # water fountains
        P.box((x, y1 - TI / 2 - 0.2, 0.85), (0.5, 0.36, 0.16), M['chrome'])
        P.box((x, y1 - TI / 2 - 0.08, 0.5), (0.4, 0.12, 0.6), M['metal'])
    P.cyl((-5.5, y1 - TI / 2 - 0.04, 2.7), 0.22, 0.04, M['frame'], axis='y', n=32)
    P.card((-5.5, y1 - TI / 2 - 0.065, 2.7), (0, -1, 0), 0.4, 0.4, art('clock_face', rough=0.3))
    ceiling_lights(P, X0 + 1, X1 - 1, y0, y1, H1 - 0.3, 16, 1, cl, energy=70)
    P.build(cl, bevel=0.009)
    # accessible room signs beside every classroom door, at hand height: the number, and the number in braille
    S = K.Prop(f'{n}_signs')
    for (rn, x0, x1, label) in front:
        if rn.startswith('class'):
            room_sign(S, cl, rn, (x1 - 0.32, y0 + TI / 2), 1)
            mark(n, f'sign_{rn}', x1 - 0.32, y0 + 0.75, 0, 0)
    for (rn, x0, x1) in back:
        if rn.startswith('class'):
            room_sign(S, cl, rn, (x0 + 1.88, y1 - TI / 2), -1)
            mark(n, f'sign_{rn}', x0 + 1.88, y1 - 0.75, 0, 180)
    S.build(cl, bevel=0.0)
    for x in (-24, -10, 0, 10, 24):
        mark(n, f'hall_{x}', x, (y0 + y1) / 2, 0, 0)
    mark(n, 'at_lockers', -20.0, y1 - 0.75, 0, 0)
    mark(n, 'stairs_way', 0.0, y1 - 0.4, 0, 90)
    cam(n, 'long_west', (X1 - 3, (y0 + y1) / 2 - 0.6, 1.6), (X0 + 4, (y0 + y1) / 2 + 0.2, 1.4), 22)
    cam(n, 'lockers', (-17.5, y0 + 0.6, 1.3), (-21.0, y1 - 0.4, 1.2), 24)
    cam(n, 'to_stairs', (0.4, y0 + 0.45, 1.5), (-0.1, 21.5, 1.6), 22)
    if k == 1:   # down into the gym through the hallway's windows
        cam(n, 'gym_window', (16.25, y1 - 0.75, 1.7), (18.5, 20.5, -2.6), 20)


def lobby():
    n = 'lobby'
    cl = coll(n)
    P = K.Prop(n)
    # the trophy case on the west wall, the welcome banner over the hallway opening, benches, plants
    tx = -4 + TI / 2 + 0.25
    P.box((tx, 4.5, 1.2), (0.45, 3.0, 2.0), M['oak'])
    P.box((tx - 0.24, 4.5, 1.4), (0.02, 2.8, 1.5), M['glass'])
    for i in range(3):
        P.box((tx, 4.5, 0.75 + i * 0.5), (0.42, 2.9, 0.025), M['glass'])
        for j in range(5):
            y = 3.3 + j * 0.6
            z = 0.79 + i * 0.5
            P.cyl((tx, y, z + 0.1), 0.05, 0.2, M['trophy'], n=16, r2=0.09)
            P.cyl((tx, y, z + 0.03), 0.06, 0.06, M['dark'], n=16)
    P.card((0, HALL[0] - TI / 2 - 0.02, 3.15), (0, -1, 0), 4.6, 0.6, art('banner_welcome', rough=0.7))
    for x in (-2.4, 2.4):
        P.box((x, 6.5, 0.45), (1.6, 0.45, 0.06), M['oak'])
        for xx in (x - 0.65, x + 0.65):
            P.box((xx, 6.5, 0.21), (0.08, 0.4, 0.42), M['metal'])
        P.cyl((x + (1.3 if x > 0 else -1.3), 7.8, 0.25), 0.25, 0.5, M['pot'], n=20, r2=0.3)
        bush(cl, x + (1.3 if x > 0 else -1.3), 7.8, 0.55, seed=int(x * 10))
    # the reception window into the office (east wall)
    P.box((4 - TI / 2 - 0.3, 4.0, 0.55), (0.6, 2.4, 1.1), M['oak'])
    P.box((4 - TI / 2 - 0.3, 4.0, 1.12), (0.7, 2.5, 0.04), M['table_top'])
    ceiling_lights(P, -4, 4, T, HALL[0], H1, 2, 3, cl, energy=110)
    P.build(cl, bevel=0.009)
    mark(n, 'entrance', 0, 1.5, 0, 0)
    mark(n, 'trophies', -2.8, 4.5, 0, 90)
    cam(n, 'in_from_door', (0.5, 0.9, 1.6), (-1.0, 8.5, 1.4), 20)


def office():
    n = 'office'
    cl = coll(n)
    P = K.Prop(n)
    x0, x1, y0, y1 = 4, 12, T, HALL[0]
    wall(P, (x0, 5.2), (x1, 5.2), 0, H1, TI, M['plaster'], [(4.0, 5.0, 0, 2.2)])      # the principal's room at the back
    door(P, (x0, 5.2), (x1, 5.2), 4.0, 1.0, 2.2)
    P.card((x0 + 4.5, 5.2 - TI / 2 - 0.02, 2.45), (0, -1, 0), 0.9, 0.22, art('sign_principal', rough=0.4))
    # the principal: a big desk, a chair, two visitor chairs, cabinets, certificates, a plant
    K.place(TDESK, cl, (x0 + 4.0, 7.3, 0), 180)
    K.place(CHAIR2, cl, (x0 + 4.0, 7.95, 0), 0)
    for dx in (-0.7, 0.7):
        K.place(CHAIR, cl, (x0 + 4.0 + dx, 6.3, 0), 180)
    for i in range(3):
        P.box((x1 - 0.5, 6.0 + i * 0.55, 0.65), (0.6, 0.5, 1.3), M['metal'])
    P.card((x0 + 3.3, y1 - TI / 2 - 0.02, 2.0), (0, -1, 0), 0.7, 0.55, art('cert1', rough=0.3))
    P.card((x0 + 4.7, y1 - TI / 2 - 0.02, 2.0), (0, -1, 0), 0.7, 0.55, art('cert2', rough=0.3))
    fill_shelf(cl, x0 + 1.4, y1 - TI / 2 - 0.2, 180, seed=5)
    P.cyl((x1 - 0.6, 8.2, 0.25), 0.25, 0.5, M['pot'], n=20, r2=0.3)
    bush(cl, x1 - 0.6, 8.2, 0.6, seed=9)
    # the front office: a counter, desks, a printer
    K.place(TDESK, cl, (x0 + 2.5, 2.6, 0), 0)
    K.place(CHAIR2, cl, (x0 + 2.5, 2.0, 0), 180)
    K.place(TDESK, cl, (x0 + 5.5, 2.6, 0), 0)
    K.place(CHAIR2, cl, (x0 + 5.5, 2.0, 0), 180)
    ceiling_lights(P, x0, x1, y0, y1, H1, 2, 2, cl, energy=100)
    P.build(cl, bevel=0.009)
    mark(n, 'principal_desk', x0 + 4.0, 7.95, 0, 180, sit=True)
    mark(n, 'visitor_l', x0 + 3.3, 6.3, 0, 0, sit=True)
    mark(n, 'visitor_r', x0 + 4.7, 6.3, 0, 0, sit=True)
    cam(n, 'principal', (x0 + 4.0, 5.6, 1.3), (x0 + 4.0, 8.6, 1.1), 24)


def cafeteria():
    n = 'cafeteria'
    cl = coll(n)
    P = K.Prop(n)
    x0, x1, y0, y1 = -32, -14, HALL[1], Y1
    for i in range(3):
        for j in range(4):
            x = x0 + 3.2 + i * 4.2
            y = y0 + 3.0 + j * 2.6
            K.place(CAFE, cl, (x, y, 0), 0)
            for k, dx in enumerate((-0.8, -0.27, 0.27, 0.8)):
                mark(n, f'seat_{i}_{j}_{k}', x + dx, y - 0.62, 0.0, 0, sit=True)
    # the serving line along the east wall: a counter, a sneeze guard, trays, the menu board
    sx = x1 - 1.2
    P.box((sx, y0 + 6.5, 0.45), (0.9, 7.0, 0.9), M['metal'])
    P.box((sx, y0 + 6.5, 0.92), (1.0, 7.1, 0.04), M['chrome'])
    P.box((sx - 0.1, y0 + 6.5, 1.3), (0.02, 6.8, 0.5), M['glass'])
    for i in range(6):
        P.box((sx + 0.15, y0 + 3.8 + i * 1.1, 0.96), (0.45, 0.8, 0.06), M['water'])
    for i in range(8):
        K.place(TRAY, cl, (sx - 0.35, y0 + 3.4, 0.95 + i * 0.022), 0)
    P.box((x1 - TI / 2 - 0.03, y0 + 6.5, 2.35), (0.04, 3.3, 2.05), M['trim'])
    P.card((x1 - TI / 2 - 0.055, y0 + 6.5, 2.35), (-1, 0, 0), 3.2, 2.0, art('menu_board', rough=0.8))
    # trash and recycling bins, posters
    for i, c in enumerate((M['dark'], M['chair_blue'], M['plant'])):
        P.cyl((x0 + 0.6 + i * 0.7, y1 - 0.6, 0.45), 0.28, 0.9, c, n=20)
    px = side_lines(x0, x1)[0] + TI / 2 + 0.002   # on the brick's inner face
    poster(P, (px, y0 + 4.0, 1.9), (1, 0, 0), 0.9, 1.2, 'poster_kind')
    poster(P, (px, y0 + 8.0, 1.9), (1, 0, 0), 0.9, 1.2, 'poster_read')
    ceiling_lights(P, x0, x1, y0, y1, H1, 4, 3, cl, energy=110)
    P.build(cl, bevel=0.009)
    mark(n, 'lunch_line', sx - 0.9, y0 + 5.0, 0, 90)
    cam(n, 'wide', (x0 + 1.0, y0 + 0.8, 2.4), (x1 - 3.0, y1 - 2.5, 0.9), 20)
    cam(n, 'table', (x0 + 4.2, y0 + 1.5, 1.25), (x0 + 3.2, y0 + 3.0, 0.95), 26)


def prop_tray():
    P = K.Prop('tray')
    P.box((0, 0, 0.01), (0.45, 0.33, 0.02), M['tray'])
    return P.mesh(bevel=0.004)


def library():
    n = 'library'
    cl = coll(n)
    P = K.Prop(n)
    x0, x1, y0, y1 = -14, -4, HALL[1], Y1
    for j in range(3):   # rows of shelves
        for i in range(2):
            fill_shelf(cl, x0 + 2.2 + i * 2.0, y0 + 6.15 + j * 2.2, 0, seed=j * 10 + i)
            fill_shelf(cl, x0 + 2.2 + i * 2.0, y0 + 6.5 + j * 2.2, 180, seed=j * 10 + i + 5)
    for j in range(4):   # along the west wall
        fill_shelf(cl, x0 + TI / 2 + 0.2, y0 + 1.5 + j * 2.0, 90, seed=40 + j)
    for t in range(2):   # reading tables with chairs
        tx, ty = x1 - 2.6, y0 + 3.5 + t * 4.5
        P.box((tx, ty, 0.74), (1.8, 1.0, 0.04), M['oak'])
        for dx in (-0.8, 0.8):
            for dy in (-0.4, 0.4):
                P.cyl((tx + dx, ty + dy, 0.36), 0.03, 0.72, M['oak'], n=10)
        for dx in (-0.5, 0.5):
            K.place(CHAIR2, cl, (tx + dx, ty - 0.75, 0), 180)
            K.place(CHAIR2, cl, (tx + dx, ty + 0.75, 0), 0)
            mark(n, f'read_{t}_{dx}', tx + dx, ty - 0.72, 0, 0, sit=True)
        P.box((tx + 0.3, ty, 0.79), (0.2, 0.28, 0.05), M['book'])
    # the librarian's desk, a globe, a rug, a READ poster
    P.box((x1 - 1.4, y0 + 1.4, 0.5), (2.0, 0.7, 1.0), M['oak'])
    P.cyl((x1 - 2.1, y0 + 1.4, 1.18), 0.18, 0.001, M['dark'], n=24)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(x1 - 2.1, y0 + 1.4, 1.38))
    globe = bpy.context.object
    globe.data.materials.append(M['water'])
    globe.data.polygons.foreach_set('use_smooth', [True] * len(globe.data.polygons))
    bpy.context.scene.collection.objects.unlink(globe)
    cl.objects.link(globe)
    P.box(((x0 + x1) / 2 + 1, y0 + 2.5, 0.005), (4.0, 3.0, 0.01), M['mat_red'])
    poster(P, (x1 - TI / 2 - 0.05, y0 + 5.5, 1.9), (-1, 0, 0), 0.9, 1.2, 'poster_read')
    ceiling_lights(P, x0, x1, y0, y1, H1, 2, 4, cl, energy=100)
    P.build(cl, bevel=0.009)
    cam(n, 'aisle', (x0 + 7.2, y0 + 7.6, 1.45), (x0 + 0.4, y0 + 7.6, 1.15), 22)
    cam(n, 'tables', (x0 + 3.5, y0 + 2.0, 1.6), (x1 - 2.4, y0 + 6.0, 0.9), 24)


def lab():
    n = 'lab'
    cl = coll(n)
    P = K.Prop(n)
    x0, x1, y0, y1 = 4, 14, HALL[1], Y1
    for j in range(4):
        for i in range(2):
            bx, by = x0 + 2.6 + i * 4.2, y0 + 2.8 + j * 2.7
            K.place(LAB, cl, (bx, by, 0), 0)
            for dx in (-0.7, 0.7):
                K.place(STOOL, cl, (bx + dx, by - 0.75, 0), 0)
                mark(n, f'stool_{i}_{j}_{dx}', bx + dx, by - 0.75, 0, 0, sit=True)
            for k in range(3):   # beakers and flasks
                P.cyl((bx - 0.6 + k * 0.5, by + 0.2, 0.97), 0.04, 0.13, M['glass'], n=14)
                P.cyl((bx - 0.6 + k * 0.5, by + 0.2, 0.935), 0.036, 0.05, M['water'] if k != 1 else M['chair_orange'], n=14)
    # the board and the periodic table, a fume hood, a safety shower sign
    P.box((x1 - TI / 2 - 0.03, (y0 + y1) / 2, 1.55), (0.04, 3.6, 1.25), M['frame'])
    P.card((x1 - TI / 2 - 0.055, (y0 + y1) / 2, 1.55), (-1, 0, 0), 3.5, 1.15, art('whiteboard_science', rough=0.12))
    P.card((x0 + TI / 2 + 0.03, (y0 + y1) / 2, 1.9), (1, 0, 0), 3.0, 1.75, art('periodic_table', rough=0.5))
    P.box((x1 - 1.0, y1 - 0.6, 1.2), (1.6, 0.9, 2.4), M['white'])
    P.box((x1 - 1.0, y1 - 1.06, 1.2), (1.4, 0.02, 0.9), M['glass'])
    poster(P, (x0 + TI / 2 + 0.06, y0 + 2.0, 1.9), (1, 0, 0), 0.9, 1.2, 'poster_science')
    ceiling_lights(P, x0, x1, y0, y1, H1, 2, 4, cl, energy=110)
    P.build(cl, bevel=0.009)
    cam(n, 'benches', (x0 + 1.0, y0 + 0.8, 1.9), (x1 - 2.0, y1 - 3.0, 0.9), 22)


def restroom(n, x0, x1, label):
    cl = coll(n)
    P = K.Prop(n)
    y0, y1 = HALL[1], 19.0
    # sinks with a mirror along one wall, stalls along the other
    P.box((x0 + 0.4, y0 + 3.4, 0.82), (0.55, 3.2, 0.06), M['white'])
    for i in range(3):
        y = y0 + 2.3 + i * 1.0
        P.cyl((x0 + 0.42, y, 0.8), 0.18, 0.08, M['white'], n=20)
        P.cyl((x0 + 0.2, y, 0.95), 0.015, 0.2, M['chrome'], n=8)
    P.box((x0 + TI / 2 + 0.02, y0 + 3.4, 1.6), (0.02, 3.0, 1.0), M['chrome'])
    for i in range(3):
        y = y0 + 1.4 + i * 1.6
        P.box((x1 - 0.8, y + 0.8, 1.05), (1.5, 0.04, 1.9), M['chair_blue'])
        P.box((x1 - 1.55, y, 1.05), (0.04, 1.5, 1.7), M['chair_blue'])
        P.cyl((x1 - 0.5, y, 0.22), 0.2, 0.42, M['white'], n=20)
    ceiling_lights(P, x0, x1, y0, y1, H1, 1, 2, cl, energy=80)
    P.build(cl, bevel=0.005)
    mark(n, 'mirror', x0 + 1.0, y0 + 3.4, 0, 90)
    cam(n, 'mirror', (x0 + 1.3, y0 + 0.5, 1.6), (x0 + 0.3, y0 + 4.2, 1.3), 20)


def stairs():
    """The stairwell behind the restrooms, from the ground floor to the top: on every storey a flight up toward the back
    wall, a landing under a tall window, and a flight back to the next floor's landing (a U-shaped stair), with
    stringers, handrails, a railing at the top, floor numbers and lights. It is open from bottom to top."""
    n = 'stairs'
    cl = coll(n)
    P = K.Prop(n)
    sx0, sx1 = STAIR
    yb = Y1 - T                       # the back wall's inside face
    steps, tread = 11, 0.28
    rise = STOREY / 2 / steps
    A = (sx0 + 0.04, -0.08)           # flight A climbs toward the back
    B = (0.08, sx1 - 0.04)            # flight B climbs back toward the front
    yl = LAND_Y + steps * tread       # where the mid-landing starts
    for x in (sx0 - TI / 2, sx1 + TI / 2):   # the stairwell's walls, all the way up
        wall(P, (x, WC_Y), (x, yb + 0.01), 0, HTOP, TI, M['plaster_blue'])
    P.box((0, (WC_Y + yb) / 2, -0.05), (sx1 - sx0, yb - WC_Y, 0.1), M['hall_floor'])   # the ground floor
    for k in range(1, NFLOORS):        # each upstairs floor's landing (where the flight from below arrives): tiles on concrete
        z = k * STOREY
        P.box((0, (WC_Y + LAND_Y) / 2, z - 0.21), (sx1 - sx0, LAND_Y - WC_Y, 0.38), M['stair'])
        P.box((0, (WC_Y + LAND_Y) / 2, z - 0.01), (sx1 - sx0, LAND_Y - WC_Y, 0.02), M['hall_floor'])
    # the stairwell side of the wall toward the restrooms is painted like the rest of the stairwell (a doorway on every floor)
    wall(P, (sx0, WC_Y + TI / 2 + 0.006), (sx1, WC_Y + TI / 2 + 0.006), 0, HTOP, 0.012, M['plaster_blue'],
         [(-1.0 - sx0, 1.0 - sx0, k * STOREY, k * STOREY + 2.6) for k in range(NFLOORS)])
    for k in range(NFLOORS - 1):
        z = k * STOREY
        zl = z + STOREY / 2
        for i in range(1, steps + 1):
            P.box(((A[0] + A[1]) / 2, LAND_Y + (i - 0.5) * tread, z + i * rise - 0.15), (A[1] - A[0], tread, 0.3), M['stair'])
            P.box(((B[0] + B[1]) / 2, yl - (i - 0.5) * tread, zl + i * rise - 0.15), (B[1] - B[0], tread, 0.3), M['stair'])
        P.box((0, (yl + yb) / 2, zl - 0.15), (sx1 - sx0, yb - yl, 0.3), M['stair'])      # the mid-landing
        # stringers along the open side of each flight, hiding the steps' saw-tooth undersides
        P.beam((A[1] + 0.03, LAND_Y - 0.12, z - 0.12), (A[1] + 0.03, yl + 0.02, zl - 0.12), 0.06, 0.42, M['frame'])
        P.beam((B[0] - 0.03, yl + 0.02, zl - 0.12), (B[0] - 0.03, LAND_Y - 0.12, z + STOREY - 0.12), 0.06, 0.42, M['frame'])
        # handrails: posts on the open side, a rail along each wall
        for (xr, y_of, z_of) in ((A[1] - 0.1, lambda i: LAND_Y + (i - 0.5) * tread, lambda i: z + i * rise),
                                 (B[0] + 0.1, lambda i: yl - (i - 0.5) * tread, lambda i: zl + i * rise)):
            for i in (1, 4, 7, 10):
                P.cyl((xr, y_of(i), z_of(i) + 0.46), 0.022, 0.92, M['chrome'], n=10)
            P.beam((xr, y_of(1), z_of(1) + 0.94), (xr, y_of(steps), z_of(steps) + 0.94), 0.05, 0.05, M['chrome'])
        for (xr, y_of, z_of) in ((sx0 + 0.07, lambda i: LAND_Y + (i - 0.5) * tread, lambda i: z + i * rise),
                                 (sx1 - 0.07, lambda i: yl - (i - 0.5) * tread, lambda i: zl + i * rise)):
            P.beam((xr, y_of(1), z_of(1) + 0.9), (xr, y_of(steps), z_of(steps) + 0.9), 0.05, 0.05, M['oak'])
        # a light over each mid-landing and under each floor landing
        ob = K.area_light(cl, f'stairs_landing{k}', (0, (yl + yb) / 2, zl + 2.7), 70 * 0.35, 1.0, (0.88, 0.94, 1.0), size_y=0.5, shadow=False)
        ob['base'] = 70 * 0.35
        ob = K.area_light(cl, f'stairs_floor{k}', (0, (WC_Y + LAND_Y) / 2, z + STOREY - 0.45), 60 * 0.35, 1.0, (0.88, 0.94, 1.0), size_y=0.5,
                          shadow=False)
        ob['base'] = 60 * 0.35
        for i in (1, 4, 8, 11):
            mark(n, f'a{k + 1}_{i}', (A[0] + A[1]) / 2, LAND_Y + (i - 0.5) * tread, z + i * rise, 0)
            mark(n, f'b{k + 1}_{i}', (B[0] + B[1]) / 2, yl - (i - 0.5) * tread, zl + i * rise, 180)
        mark(n, f'landing{k + 1}', 0, (yl + yb) / 2, zl, 180)
    # the top floor: a railing where the stair ends, the ceiling, a light
    ztop = (NFLOORS - 1) * STOREY
    ra, rb = sx0 + 0.1, -0.1   # the railing over the last flight's well, on the top landing's edge
    for x in (ra, (ra + rb) / 2, rb):
        P.cyl((x, LAND_Y - 0.04, ztop + 0.47), 0.022, 0.94, M['chrome'], n=10)
    P.box(((ra + rb) / 2, LAND_Y - 0.04, ztop + 0.95), (rb - ra + 0.05, 0.05, 0.05), M['chrome'])
    P.box((0, (WC_Y + yb) / 2, HTOP + 0.02), (sx1 - sx0, yb - WC_Y, 0.04), M['ceiling'])
    ob = K.area_light(cl, 'stairs_top', (0, (LAND_Y + yb) / 2, HTOP - 0.08), 90 * 0.35, 1.1, (0.88, 0.94, 1.0), size_y=0.5, shadow=False)
    ob['base'] = 90 * 0.35
    P.box((0, (LAND_Y + yb) / 2, HTOP - 0.03), (1.12, 0.52, 0.02), M['light'])
    # the floor's number on the wall at every landing
    for k in range(NFLOORS):
        z = k * STOREY
        P.box((sx1 - 0.015, (WC_Y + LAND_Y) / 2 + 0.1, z + 1.75), (0.02, 0.62, 0.62), M['locker_blue'])
        K.text3d(cl, f'floor_num{k + 1}', str(k + 1), (sx1 - 0.03, (WC_Y + LAND_Y) / 2 + 0.1, z + 1.75), 0.42, M['white'], depth=0.02,
                 rot=(90, 0, -90), font=os.path.join(FONTS, 'Anton-Regular.ttf'))
        mark(n, f'floor{k + 1}', -0.9, (WC_Y + LAND_Y) / 2, z, 90)
    P.build(cl, bevel=0.009)
    cam(n, 'bottom', (1.0, 19.55, 1.5), (-1.0, 24.5, 2.6), 18)
    cam(n, 'well_up', (-1.0, 19.6, 1.3), (0.3, 23.0, 9.5), 16)
    cam(n, 'landing_down', (-1.0, 25.2, STOREY / 2 + 1.5), (-0.9, 19.5, 0.6), 20)
    cam(n, 'top_down', (-1.2, 19.4, ztop + 1.5), (0.0, 23.0, 1.0), 18)


def gym():
    n = 'gym'
    cl = coll(n)
    P = K.Prop(n)
    x0, x1, y0, y1 = GYM[0], X1, HALL[1], Y1
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    P.card((cx, cy, 0.004), (0, 0, 1), x1 - x0, y1 - y0, art('court', rough=0.4, alpha=True))
    # hoops at both ends
    for side in (-1, 1):
        hx = cx + side * 7.9
        P.box((hx + side * 0.6, cy, 3.2), (0.25, 0.25, 0.25), M['frame'])
        P.box((hx + side * 0.35, cy, 3.25), (0.5, 0.08, 0.08), M['frame'])
        P.box((hx, cy, 3.35), (0.03, 1.8, 1.05), M['glass'])
        P.box((hx - side * 0.01, cy, 3.2), (0.02, 0.59, 0.45), M['line_white'])
        P.box((hx - side * 0.012, cy, 3.2), (0.022, 0.5, 0.36), M['glass'])
        rim_c = (hx - side * 0.4, cy, 3.05)
        for k in range(16):
            a = 2 * math.pi * k / 16
            P.cyl((rim_c[0] + 0.23 * math.cos(a), rim_c[1] + 0.23 * math.sin(a), rim_c[2]), 0.01, 0.1, M['chair_orange'], axis='y' if abs(math.cos(a)) > 0.7 else 'x', n=6)
        for k in range(10):   # the net
            a = 2 * math.pi * k / 10
            P.cyl((rim_c[0] + 0.19 * math.cos(a), rim_c[1] + 0.19 * math.sin(a), rim_c[2] - 0.2), 0.005, 0.4, M['line_white'], n=4)
    # bleachers along the back wall, wall pads, banners, the scoreboard
    for r in range(5):
        P.box((cx, y1 - 0.6 - r * 0.0 - (4 - r) * 0.6, 0.25 + r * 0.45), (14.0, 0.6, 0.06), M['oak'])
        P.box((cx, y1 - 0.6 - (4 - r) * 0.6 + 0.28, 0.25 + r * 0.45 - 0.22), (14.0, 0.04, 0.44), M['metal'])
    wl0, wl1 = side_lines(x0, x1)
    for side in (-1, 1):
        P.box((wl0 + TI / 2 + 0.05 if side < 0 else wl1 - TI / 2 - 0.05, cy, 1.0), (0.1, 10.0, 1.8), M['pad_blue'])
    P.card((cx - 4, y0 + TI / 2 + 0.03, 5.6), (0, 1, 0), 5.0, 1.0, art('banner_zebras', rough=0.7))
    P.card((cx + 4, y0 + TI / 2 + 0.03, 5.6), (0, 1, 0), 4.0, 1.15, art('banner_champs', rough=0.7))
    P.box((cx, y0 + TI / 2 + 0.15, 3.6), (2.9, 0.3, 1.3), M['dark'])
    P.card((cx, y0 + TI / 2 + 0.31, 3.6), (0, 1, 0), 2.8, 1.2, art('scoreboard', emit=1.2, rough=0.3))
    # high bay lights
    for i in range(3):
        for j in range(2):
            x, y = x0 + 3 + i * 6, y0 + 3.5 + j * 6
            P.cyl((x, y, H2 - 0.5), 0.35, 0.3, M['metal'], n=20, r2=0.2)
            P.cyl((x, y, H2 - 0.66), 0.33, 0.02, M['light'], n=20)
            ob = K.area_light(cl, f'gym_light{i}{j}', (x, y, H2 - 0.75), 900, 1.2, (1.0, 0.97, 0.92), shadow=(i + j) % 2 == 0)
            ob['base'] = 450.0
    # basketballs
    for k in range(5):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(x0 + 1.2 + k * 0.3, y0 + 1.0, 0.12))
        ball = bpy.context.object
        ball.data.materials.append(M['chair_orange'])
        ball.data.polygons.foreach_set('use_smooth', [True] * len(ball.data.polygons))
        bpy.context.scene.collection.objects.unlink(ball)
        cl.objects.link(ball)
    P.build(cl, bevel=0.009)
    mark(n, 'center_court', cx, cy, 0, 0)
    mark(n, 'free_throw', cx + 4.5, cy, 0, -90)
    mark(n, 'bleachers', cx, y1 - 1.5, 1.7, 180, sit=True)
    cam(n, 'wide', (x0 + 1.0, y0 + 1.0, 3.0), (x1 - 4.0, y1 - 4.0, 1.0), 18)
    cam(n, 'hoop', (cx + 3.5, cy - 3.0, 1.2), (cx + 7.9, cy, 3.2), 26)


TRAY = prop_tray()


# ================================================================= outside
def outside():
    cl = coll('Exterior')
    P = K.Prop('ground')
    # the ground: lawn all around, the street in front, sidewalks, the path to the doors
    # the lawn: near the school its top is 4 cm under everything that lies on it; further out (where the depth test is
    # coarser) the ground drops to 30 cm under the streets, which reach down into it, so the two never flicker
    P.box((0, 20, -0.195), (300, 300, 0.31), M['grass'])
    P.box((0, 20, -0.4), (1600, 1600, 0.2), M['grass'])
    for k in range(8):   # the crosswalk in front of the school (the streets themselves are the town's: see town())
        P.box((-1.6 + k * 0.45, -18.5, 0.02), (0.3, 5.6, 0.02), M['line_white'])
    P.box((0, -6.9, 0.03), (4.0, 13.8, 0.06), M['pavement'])          # the path to the entrance
    P.box((0, -0.6, 0.04), (9.0, 1.4, 0.08), M['pavement'])
    P.box((X0 - 0.6, 13, 0.03), (1.2, 26, 0.06), M['pavement'])      # paths along the ends
    P.box((X1 + 0.6, 13, 0.03), (1.2, 26, 0.06), M['pavement'])
    # the entrance canopy
    P.box((0, -1.5, 3.0), (6.0, 3.2, 0.25), M['concrete'])
    for x in (-2.7, 2.7):
        P.cyl((x, -2.9, 1.5), 0.15, 3.0, M['concrete'], n=20)
    K.text3d(cl, 'school_name', 'ZAXSCHOOL', (0, -0.08, H1 + SLAB + 0.15), 0.95, M['white'], depth=0.12, rot=(90, 0, 0),
             font=os.path.join(FONTS, 'Anton-Regular.ttf'))
    # the flagpole, the school sign, benches, a bike rack, lamp posts, trash cans
    P.cyl((-7.0, -6.0, 5.0), 0.06, 10.0, M['metal'], n=14, r2=0.04)
    P.cyl((-7.0, -6.0, 10.05), 0.1, 0.1, M['trophy'], n=14)
    P.box((-6.2, -6.0, 9.2), (1.5, 0.01, 0.95), M['chair_blue'])
    P.card((-6.2, -6.006, 9.2), (0, -1, 0), 1.5, 0.95, art('banner_zebras', rough=0.8))
    P.cyl((-7.0, -6.0, 0.15), 0.6, 0.3, M['concrete'], n=24)
    P.box((7.5, -9.5, 0.6), (4.6, 0.7, 1.2), M['brick'])
    P.box((7.5, -9.5, 1.25), (4.8, 0.8, 0.1), M['concrete'])
    K.text3d(cl, 'sign_name', 'ZAXSCHOOL', (7.5, -9.87, 0.75), 0.55, M['white'], depth=0.05, rot=(90, 0, 0), font=os.path.join(FONTS, 'Anton-Regular.ttf'))
    K.text3d(cl, 'sign_sub', 'HOME OF THE ZEBRAS', (7.5, -9.87, 0.32), 0.16, M['white'], depth=0.03, rot=(90, 0, 0),
             font=os.path.join(FONTS, 'Nunito-Black.ttf'))
    for x in (-3.2, 3.2):
        P.box((x, -5.0, 0.45), (1.8, 0.45, 0.06), M['oak'])
        P.box((x, -4.8, 0.7), (1.8, 0.06, 0.4), M['oak'])
        for xx in (x - 0.75, x + 0.75):
            P.box((xx, -5.0, 0.22), (0.08, 0.45, 0.44), M['frame'])
    for k in range(6):   # the bike rack
        P.cyl((12.0 + k * 0.5, -2.5, 0.45), 0.02, 0.9, M['metal'], axis='x', n=8)
    P.box((13.25, -2.5, 0.9), (3.0, 0.04, 0.04), M['metal'])
    for x in (-14, -4.5, 4.5, 14):
        P.cyl((x, -13.0, 2.0), 0.07, 4.0, M['frame'], n=12)
        P.box((x, -13.0, 4.05), (0.5, 0.3, 0.12), M['frame'])
        P.box((x, -13.0, 3.985), (0.44, 0.24, 0.02), M['lamp'])       # the lens: lit after dark
        lt = K.point_light(cl, f'lamp_school_{x}', (x, -13.0, 3.75), 0.0, (1.0, 0.78, 0.5), radius=0.15)
        lt.data.use_shadow = False
        lt['street'] = 350.0
    # the parking lot (east), the basketball court (west), the sports field and track (behind)
    P.box((48, 8, 0.01), (22, 30, 0.02), M['asphalt'])
    for k in range(10):
        P.box((39 + k * 2.6, 2.0, 0.025), (0.12, 5.0, 0.01), M['line_white'])
        P.box((39 + k * 2.6, 14.0, 0.025), (0.12, 5.0, 0.01), M['line_white'])
    P.box((-46, 10, 0.01), (20, 15, 0.02), M['asphalt'])
    P.card((-46, 10, 0.03), (0, 0, 1), 18, 13, art('court', rough=0.5, alpha=True))
    for side in (-1, 1):
        hx = -46 + side * 7.9
        P.cyl((hx + side * 0.9, 10, 1.6), 0.07, 3.2, M['frame'], n=12)
        P.box((hx + side * 0.45, 10, 3.2), (0.9, 0.08, 0.08), M['frame'])
        P.box((hx, 10, 3.35), (0.03, 1.8, 1.05), M['white'])
        rim = (hx - side * 0.4, 10, 3.05)
        for k in range(16):
            a = 2 * math.pi * k / 16
            P.cyl((rim[0] + 0.23 * math.cos(a), rim[1] + 0.23 * math.sin(a), rim[2]), 0.01, 0.1, M['chair_orange'],
                  axis='y' if abs(math.cos(a)) > 0.7 else 'x', n=6)
    # the running track around the field (an oval), bleachers
    fx, fy = 0, 58
    for k in range(48):
        a0, a1 = 2 * math.pi * k / 48, 2 * math.pi * (k + 1) / 48
        for (r0, mat) in ((0, M['track']),):
            pass
    import bmesh
    me = bpy.data.meshes.new('track')
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    ring = []
    N = 96
    for k in range(N):
        t = 2 * math.pi * k / N
        sx, sy = math.cos(t), math.sin(t)
        ox, oy = 42 * sx, 26 * sy
        ix, iy = 35 * sx, 19 * sy
        ring.append((bm.verts.new((fx + ox, fy + oy, 0.02)), bm.verts.new((fx + ix, fy + iy, 0.02))))
    for k in range(N):
        a, b = ring[k], ring[(k + 1) % N]
        f = bm.faces.new((a[1], b[1], b[0], a[0]))
        for lp in f.loops:
            lp[uv].uv = (lp.vert.co.x, lp.vert.co.y)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M['track'])
    K.place(me, cl, (0, 0, 0), 0, 'track')
    for r in range(6):   # the bleachers on the far side of the field, rising away from it, facing the school
        P.box((fx, fy + 27.5 + r * 0.8, 0.3 + r * 0.45), (30, 0.7, 0.06), M['oak'])
        P.box((fx, fy + 27.5 + r * 0.8 - 0.3, 0.1 + r * 0.45), (30, 0.05, 0.4 + 0.45), M['metal'])
    P.build(cl, bevel=0.02)
    # the school bus at the curb: a rounded yellow body with a hood, black rub rails and window frames, a white roof,
    # mirrors, lights, a folded stop sign and SCHOOL BUS lettering
    B = K.Prop('bus')
    bx, by = -9.0, -16.6
    B.box((bx + 0.6, by, 1.75), (9.6, 2.5, 2.3), M['bus_yellow'])
    B.box((bx + 0.6, by, 2.93), (9.4, 2.3, 0.08), M['white'])
    B.box((bx - 4.85, by, 1.05), (1.5, 2.35, 1.1), M['bus_yellow'], taper=(0.82, 0.92))
    B.box((bx - 5.62, by, 0.75), (0.12, 2.45, 0.32), M['dark'])
    B.box((bx - 5.58, by, 1.1), (0.05, 0.9, 0.35), M['chrome'])
    for y in (by - 0.85, by + 0.85):
        B.cyl((bx - 5.6, y, 1.1), 0.12, 0.05, M['white'], axis='x', n=16)
        B.cyl((bx - 4.1, y, 2.86), 0.09, 0.05, M['mat_red'], axis='x', n=12)
    for k in range(8):
        x = bx - 3.3 + k * 1.16
        for side in (-1, 1):
            B.box((x, by + side * 1.255, 2.25), (1.04, 0.02, 0.78), M['dark'])
            B.box((x, by + side * 1.262, 2.25), (0.94, 0.02, 0.68), M['glass'])
    B.box((bx - 4.15, by, 2.2), (0.04, 2.3, 0.95), M['dark'])
    B.box((bx - 4.17, by, 2.2), (0.04, 2.15, 0.85), M['glass'])
    B.box((bx - 3.7, by - 1.255, 1.55), (0.85, 0.03, 2.0), M['dark'])      # the door
    B.box((bx - 3.7, by - 1.262, 1.85), (0.7, 0.03, 1.2), M['glass'])
    for zz in (1.5, 1.2, 0.9):
        for side in (-1, 1):
            B.box((bx + 1.0, by + side * 1.258, zz), (8.6, 0.025, 0.07), M['dark'])
    B.box((bx + 5.42, by, 1.6), (0.04, 2.3, 1.9), M['bus_yellow'])
    B.box((bx + 5.45, by, 2.2), (0.03, 1.6, 0.7), M['glass'])
    for y in (by - 0.9, by + 0.9):
        B.cyl((bx + 5.46, y, 0.95), 0.1, 0.04, M['mat_red'], axis='x', n=12)
    B.cyl((bx - 2.2, by - 1.34, 1.7), 0.24, 0.02, M['mat_red'], axis='y', n=8)   # the stop sign, folded
    B.box((bx - 5.5, by - 1.35, 2.3), (0.05, 0.25, 0.35), M['dark'])             # mirrors
    B.box((bx - 5.5, by + 1.35, 2.3), (0.05, 0.25, 0.35), M['dark'])
    for x in (bx - 4.0, bx + 3.4):
        for y in (by - 1.12, by + 1.12):
            B.cyl((x, y, 0.5), 0.5, 0.34, M['rubber'], axis='y', n=28)
            B.cyl((x, y + (-0.18 if y < by else 0.18), 0.5), 0.27, 0.02, M['metal'], axis='y', n=24)
        B.box((x, by, 1.02), (1.25, 2.52, 0.12), M['dark'])
    B.build(cl, bevel=0.05, segments=3)
    K.text3d(cl, 'bus_text', 'SCHOOL BUS', (bx + 0.6, by - 1.28, 2.75), 0.24, M['dark'], depth=0.02, rot=(90, 0, 0),
             font=os.path.join(FONTS, 'Anton-Regular.ttf'))
    K.text3d(cl, 'bus_text2', 'ZAXSCHOOL DISTRICT', (bx + 0.6, by - 1.28, 1.35), 0.16, M['dark'], depth=0.02, rot=(90, 0, 0),
             font=os.path.join(FONTS, 'Nunito-Black.ttf'))
    K.text3d(cl, 'bus_text3', 'SCHOOL BUS', (bx - 4.2, by, 2.83), 0.2, M['dark'], depth=0.02, rot=(90, 0, -90),
             font=os.path.join(FONTS, 'Anton-Regular.ttf'))
    # trees and bushes
    for i, (x, y) in enumerate([(-16, -8), (-24, -6), (-30, -9), (16, -7), (24, -9), (30, -6), (-38, -4), (38, -5), (-40, 24), (40, 26),
                                (-20, 34), (20, 34), (-50, 30), (55, 32), (-45, -9), (46, -10)]):
        tree(cl, x, y, seed=i, h=rng.uniform(5.5, 8.0))
    for x in [-28 + k * 3.4 for k in range(8)] + [4.5 + k * 3.4 for k in range(8)]:
        if abs(x) > 3.5:
            bush(cl, x, -0.9, 0.75, seed=int(x * 7))
    mark('exterior', 'front_path', 0, -5.0, 0, 0)
    mark('exterior', 'bus_door', bx - 4.8, by - 1.8, 0, 180)
    mark('exterior', 'flag', -6.0, -7.0, 0, 0)
    mark('exterior', 'court', -46, 10, 0, 90)
    cam('exterior', 'front_wide', (-14.0, -26.0, 4.0), (2.0, 6.0, 4.0), 20)
    cam('exterior', 'entrance', (3.5, -11.0, 1.6), (0.0, 0.0, 2.8), 24)
    cam('exterior', 'bus', (-1.0, -24.5, 1.5), (-9.0, -16.6, 1.6), 24)
    cam('exterior', 'aerial', (-40.0, -45.0, 32.0), (0.0, 18.0, 0.0), 22)
    cam('exterior', 'street_view', (2.5, -9.0, 1.6), (-9.0, -40.0, 3.2), 24)        # from the lawn, across the street
    cam('exterior', 'town_aerial', (75.0, -115.0, 60.0), (0.0, 5.0, 0.0), 24)
    # a low, warm morning sun from the front-right: it pours in through the front windows and down the hallway
    sun_ob = K.sun(cl, 'sun', (-0.5, 0.72, -0.42), energy=6.5, col=(1.0, 0.8, 0.6), angle=1.2)
    return sun_ob


# ================================================================= the town around the school
# Seen through every window: streets with sidewalks and street lamps, rows of houses with front yards, porches,
# driveways and parked cars, corner shops, brick apartment blocks, a downtown skyline and green hills on the horizon.
# The houses are low-poly boxes with painted windows (art/facade_*.png) that light up after dark.
TOWN = dict(
    siding=K.facade_mat('town_siding', os.path.join(ART, 'facade_siding.png'), os.path.join(ART, 'facade_siding_glow.png'),
                        [(0.96, 0.94, 0.88), (0.7, 0.82, 0.92), (0.96, 0.86, 0.64), (0.76, 0.87, 0.72), (0.93, 0.76, 0.72), (0.84, 0.84, 0.88)]),
    siding2=K.facade_mat('town_siding2', os.path.join(ART, 'facade_siding2.png'), os.path.join(ART, 'facade_siding2_glow.png'),
                         [(0.58, 0.7, 0.84), (0.96, 0.95, 0.92), (0.88, 0.72, 0.52), (0.68, 0.79, 0.64)]),
    brick=K.facade_mat('town_brick', os.path.join(ART, 'facade_brick.png'), os.path.join(ART, 'facade_brick_glow.png'),
                       [(0.8, 0.42, 0.32), (0.66, 0.34, 0.27), (0.86, 0.64, 0.48), (0.62, 0.56, 0.52)]),
    office=K.facade_mat('town_office', os.path.join(ART, 'facade_office.png'), os.path.join(ART, 'facade_office_glow.png'),
                        [(0.93, 0.91, 0.86), (0.74, 0.78, 0.83), (0.86, 0.76, 0.62), (0.58, 0.64, 0.72)], tile=3.5,
                        glow_col=(1.0, 0.92, 0.78), lit=0.6),
    roof=K.random_color('town_roof', [(0.2, 0.19, 0.19), (0.45, 0.17, 0.1), (0.18, 0.24, 0.32), (0.34, 0.27, 0.21), (0.13, 0.13, 0.15),
                                      (0.3, 0.32, 0.3)], rough=0.85),
    door=K.random_color('town_door', [(0.5, 0.1, 0.08), (0.1, 0.2, 0.42), (0.12, 0.32, 0.2), (0.32, 0.2, 0.12), (0.9, 0.88, 0.82)], rough=0.4,
                        coat=0.3),
    car=K.random_color('car_paint', [(0.72, 0.06, 0.05), (0.08, 0.2, 0.52), (0.9, 0.9, 0.88), (0.08, 0.08, 0.09), (0.55, 0.57, 0.6),
                                     (0.95, 0.72, 0.08), (0.1, 0.4, 0.32)], rough=0.25, coat=0.8),
    awning=K.random_color('awning', [(0.75, 0.15, 0.12), (0.12, 0.35, 0.6), (0.15, 0.45, 0.3), (0.9, 0.6, 0.1)], rough=0.8),
    shop=K.glow_mat('shop_window', (0.2, 0.25, 0.28), glow=3.0, rough=0.08, glow_col=(1.0, 0.8, 0.55)),
    hill=K.paint('hill', (0.16, 0.3, 0.11), rough=1.0, var=0.35, var_scale=2.0),
    hill_far=K.paint('hill_far', (0.3, 0.42, 0.46), rough=1.0, var=0.15, var_scale=2.0),
    pine=K.paint('pine', (0.1, 0.27, 0.13), rough=0.8, var=0.2, var_scale=1.5, sheen=0.3),
)
RX = [(-18.5, -300, 300), (-72, -300, 300), (-120, -260, 260), (104, -300, 300)]   # streets along x: (y, x0, x1)
RY = [(-76, -140, 300), (76, -140, 300)]                                          # streets along y: (x, y0, y1)
SHOT_SPOTS = [(0.9, -15.4)]   # where the sample shots' cameras stand outside (trees and cars keep clear of cameras)


def clear(x, y, r=4.5):
    spots = [tuple(c['pos'][:2]) for c in CAMS.get('exterior', {}).values()] + SHOT_SPOTS
    return all(math.hypot(x - sx, y - sy) > r for sx, sy in spots)


def zone(x, y):
    """The part of the town a spot is in. Each room of the school only shows the parts its windows face (see
    kit3d.TOWN_SEEN), so the ink lines don't trace houses hidden behind walls: TownS across the street, TownN behind
    the school, TownE and TownW to the sides."""
    if y < -14:
        return coll('TownS')
    a = math.degrees(math.atan2(y - 13, x))
    return coll('TownE') if -90 < a <= 30 else (coll('TownN') if 30 < a < 150 else coll('TownW'))


def to_world(o, rot, lx, ly):
    a = math.radians(rot)
    return o[0] + lx * math.cos(a) - ly * math.sin(a), o[1] + lx * math.sin(a) + ly * math.cos(a)


def cut(a0, a1, at, half):
    """The stretch a0..a1 without +-half around each point in at (where the cross streets run)."""
    segs, s = [], a0
    for c in sorted(at):
        if c - half > s:
            segs.append((s, c - half))
        s = max(s, c + half)
    if s < a1:
        segs.append((s, a1))
    return segs


def town_blob(mat, seed):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    ob = bpy.context.object
    r = random.Random(seed)
    for v in ob.data.vertices:
        v.co *= 1 + r.uniform(-0.1, 0.1)
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
    ob.data.materials.append(mat)
    me = ob.data
    bpy.data.objects.remove(ob)
    return me


def prop_pine():
    P = K.Prop('pine')
    P.cyl((0, 0, 1.0), 0.18, 2.0, M['bark'], n=8, r2=0.12)
    for (z, r0, hh) in ((2.6, 2.0, 3.0), (4.2, 1.55, 2.6), (5.6, 1.05, 2.2)):
        P.cyl((0, 0, z), r0, hh, TOWN['pine'], n=10, r2=0.05)
    return P.mesh(bevel=0.02)


def prop_town_trunk():
    P = K.Prop('town_trunk')
    P.cyl((0, 0, 1.8), 0.15, 3.6, M['bark'], n=8, r2=0.1)
    return P.mesh(bevel=0.01)


TOWN_BLOB = town_blob(M['leaves'], 5)
TOWN_BLOB2 = town_blob(M['leaves2'], 6)
PINE = prop_pine()
TOWN_TRUNK = prop_town_trunk()


def ground_z(x, y):
    """The lawn's height: 4 cm down near the school, 30 cm down further out (see outside())."""
    return -0.04 if (abs(x) < 150 and -130 < y < 170) else -0.3


def town_tree(x, y, seed):
    cl = zone(x, y)
    r = random.Random(seed)
    gz = ground_z(x, y)
    if r.random() < 0.35:
        s = r.uniform(0.8, 1.35)
        K.place(PINE, cl, (x, y, gz), r.uniform(0, 360), scale=(s, s, s))
        return
    h = r.uniform(0.9, 1.4)
    K.place(TOWN_TRUNK, cl, (x, y, gz), r.uniform(0, 360), scale=(1, 1, h))
    for i in range(r.randint(2, 3)):
        a = r.uniform(0, 6.28)
        s = r.uniform(1.6, 2.3) * h
        K.place(TOWN_BLOB2 if i % 2 else TOWN_BLOB, cl, (x + math.cos(a) * 0.8, y + math.sin(a) * 0.8, gz + 3.6 * h + r.uniform(0.2, 1.4)),
                r.uniform(0, 360), scale=(s, s, s * 0.85))


def house(o, rot, w, d, storeys, seed):
    """A house: painted siding (or brick) with windows, a hip roof, a front door under a little porch roof with a step
    and a path to the sidewalk, a driveway, sometimes a chimney. o is its front-left corner; it faces its local -y.
    Returns where its door is (local x)."""
    r = random.Random(seed)
    cl = zone(*to_world(o, rot, w / 2, d / 2))
    P = K.Prop(f'house{seed}')
    h = 3.0 * storeys
    fac = TOWN['siding'] if r.random() < 0.55 else (TOWN['siding2'] if r.random() < 0.6 else TOWN['brick'])
    P.box((w / 2, d / 2, -0.025), (w + 0.16, d + 0.16, 0.65), M['concrete'])        # the foundation (reaching into the ground)
    P.box((w / 2, d / 2, h / 2), (w, d, h), fac)                                     # the walls (window every 3 m)
    rh = r.uniform(2.2, 3.0) if storeys == 2 else r.uniform(1.8, 2.5)
    ridge = r.uniform(0.3, 0.6)
    P.box((w / 2, d / 2, h + rh / 2), (w + 0.7, d + 0.7, rh), TOWN['roof'], taper=(ridge, 0.03) if w >= d else (0.03, ridge))
    if r.random() < 0.45:
        P.box((r.choice((1.3, w - 1.3)), d * 0.62, h + rh * 0.55), (0.7, 0.7, rh * 1.1 + 0.4), M['brick'])
    xd = 3.0 * r.randint(1, max(1, int(w // 3) - 1))   # the door stands between two windows
    P.box((xd, -0.035, 1.35), (1.25, 0.07, 2.3), M['white'])
    P.box((xd, -0.06, 1.33), (1.0, 0.06, 2.06), TOWN['door'])
    P.cyl((xd + 0.35, -0.11, 1.3), 0.035, 0.06, M['chrome'], axis='y', n=8)
    P.box((xd, -0.65, -0.025), (1.8, 1.3, 0.65), M['concrete'])
    P.box((xd, -0.85, 2.75), (2.4, 1.7, 0.12), M['white'])
    for sx in (-1.05, 1.05):
        P.box((xd + sx, -1.55, 1.4), (0.12, 0.12, 2.6), M['white'])
    P.box((xd, -3.4, -0.155), (1.2, 4.2, 0.39), M['pavement'])
    P.box((w + 2.0, 0.5, -0.15), (3.0, 12.0, 0.4), M['pavement'])
    P.build(cl, loc=(o[0], o[1], 0), rot=rot, bevel=0.03)
    return xd


def midrise(o, rot, w, d, storeys, seed):
    """A brick apartment block, 4-6 storeys, with rooftop boxes and sometimes a water tower."""
    r = random.Random(seed)
    cl = zone(*to_world(o, rot, w / 2, d / 2))
    P = K.Prop(f'midrise{seed}')
    h = 3.0 * storeys
    P.box((w / 2, d / 2, (h - 0.35) / 2), (w, d, h + 0.35), TOWN['brick'])
    P.box((w / 2, d / 2, h + 0.4), (w + 0.2, d + 0.2, 0.8), M['concrete'])
    for i in range(r.randint(1, 3)):
        P.box((r.uniform(2, w - 2), r.uniform(2, d - 2), h + 1.3), (r.uniform(1.5, 3), r.uniform(1.5, 3), 1.0), M['metal'])
    if r.random() < 0.35:
        tx, ty = r.uniform(3, w - 3), r.uniform(3, d - 3)
        P.cyl((tx, ty, h + 3.4), 1.3, 2.4, M['oak'], n=12)
        P.cyl((tx, ty, h + 4.9), 1.4, 0.6, M['dark'], n=12, r2=0.1)
        for (dx, dy) in ((-0.8, -0.8), (0.8, -0.8), (-0.8, 0.8), (0.8, 0.8)):
            P.cyl((tx + dx, ty + dy, h + 1.6), 0.06, 1.6, M['frame'], n=6)
    P.box((w / 2, -0.06, 1.4), (4.0, 0.12, 2.8), TOWN['shop'])
    P.build(cl, loc=(o[0], o[1], 0), rot=rot, bevel=0.04)


SHOP_NAMES = ['PIZZA', 'CAFE', 'BOOKS', 'DINER', 'TOYS', 'BAKERY', 'ARCADE', 'ICE CREAM']


def shop(o, rot, w, seed):
    """A corner shop: brick, a big shop window lit after dark, a striped awning and a sign."""
    cl = zone(*to_world(o, rot, w / 2, 6.0))
    P = K.Prop(f'shop{seed}')
    d, h = 12.0, 6.0
    P.box((w / 2, d / 2, h / 2), (w, d, h), TOWN['brick'])
    P.box((w / 2, d / 2, h + 0.35), (w + 0.2, d + 0.2, 0.7), M['concrete'])
    P.box((w / 2, -0.04, 1.45), (w - 2.1, 0.08, 2.5), M['frame'])
    P.box((w / 2, -0.09, 1.45), (w - 2.4, 0.06, 2.3), TOWN['shop'])
    P.box((w / 2, -0.95, 2.95), (w - 1.2, 1.8, 0.12), TOWN['awning'])
    P.box((w / 2, -0.1, 3.85), (w * 0.62, 0.14, 0.95), M['dark'])
    P.build(cl, loc=(o[0], o[1], 0), rot=rot, bevel=0.03)
    x, y = to_world(o, rot, w / 2, -0.19)
    K.text3d(cl, f'shop{seed}_sign', SHOP_NAMES[seed % len(SHOP_NAMES)], (x, y, 3.85), 0.62, M['white'], depth=0.05, rot=(90, 0, rot),
             font=os.path.join(FONTS, 'Anton-Regular.ttf'))


def car(x, y, rot, seed):
    """A parked car: a rounded body in one of the car colours, a glass cabin with seats inside, wheels and lights."""
    cl = zone(x, y)
    P = K.Prop(f'car{seed}')
    L, W = 4.3, 1.8
    P.box((0, 0, 0.6), (L, W, 0.56), TOWN['car'])
    P.box((-0.2, 0, 1.12), (2.3, W - 0.16, 0.5), M['glass'], taper=(0.74, 0.9))
    P.box((-0.25, 0, 1.39), (1.62, W - 0.36, 0.06), TOWN['car'])
    P.box((-0.2, 0, 1.0), (2.1, W - 0.4, 0.3), M['dark'])
    for wx in (1.38, -1.38):
        for wy in (-0.8, 0.8):
            P.cyl((wx, wy, 0.34), 0.34, 0.24, M['rubber'], axis='y', n=16)
            P.cyl((wx, wy * 1.16, 0.34), 0.2, 0.02, M['metal'], axis='y', n=12)
    for wy in (-0.6, 0.6):
        P.box((L / 2 + 0.01, wy, 0.72), (0.04, 0.34, 0.13), M['white'])
        P.box((-L / 2 - 0.01, wy, 0.74), (0.04, 0.3, 0.12), M['mat_red'])
    for sx in (1, -1):
        P.box((sx * (L / 2 + 0.05), 0, 0.42), (0.12, W + 0.02, 0.16), M['dark'])
    P.build(cl, loc=(x, y, 0), rot=rot, bevel=0.06)


def tower(cl, x, y, w, d, h, seed):
    """A downtown office tower (far away: no ink lines), sometimes with a setback top and an antenna."""
    r = random.Random(seed)
    P = K.Prop(f'tower{seed}')
    P.box((w / 2, d / 2, h / 2), (w, d, h), TOWN['office'])
    P.box((w / 2, d / 2, h + 0.5), (w + 0.3, d + 0.3, 1.0), M['concrete'])
    top = h + 1.0
    if r.random() < 0.45 and w > 14 and d > 14:
        w2, d2, h2 = w - 7.0, d - 7.0, 3.5 * r.randint(2, 5)
        P.box((w / 2, d / 2, top + h2 / 2), (w2, d2, h2), TOWN['office'])
        P.box((w / 2, d / 2, top + h2 + 0.4), (w2 + 0.3, d2 + 0.3, 0.8), M['concrete'])
        top += h2 + 0.8
    if r.random() < 0.35:
        P.cyl((w / 2, d / 2, top + 5), 0.25, 10, M['metal'], n=8, r2=0.08)
    P.build(cl, loc=(x - w / 2, y - d / 2, 0), bevel=0.0)


def row(a, b, face, seed, kind='house', trees=0.55, cars=0.38):
    """Buildings side by side along a street, their fronts on the line a..b, facing `face` (toward the street)."""
    r = random.Random(seed)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    rot = math.degrees(math.atan2(face[1], face[0])) + 90
    along = math.cos(math.radians(rot)) * ux + math.sin(math.radians(rot)) * uy > 0
    s, n = r.uniform(0, 4), 0
    while True:
        if kind == 'house':
            w = r.choice((9, 12, 12, 15))
            d = 9 if w == 15 else r.choice((9, 12))
            foot = w + 4.0
        else:
            w, d = r.choice((18, 21, 24, 27, 30)), 12
            foot = w
        if s + foot > L:
            break
        start = s if along else s + foot
        o = (a[0] + ux * start, a[1] + uy * start)
        sd = seed * 100 + n
        if kind == 'house':
            xd = house(o, rot, w, d, 1 if w == 15 else r.choice((1, 2, 2)), sd)
            if r.random() < trees:
                tx = r.choice([v for v in (1.5, w / 2, w - 1.5) if abs(v - xd) > 2.0] or [1.5])
                px, py = to_world(o, rot, tx, -3.2)
                if clear(px, py):
                    town_tree(px, py, sd)
            if r.random() < cars:
                px, py = to_world(o, rot, w + 2.0, -1.0)
                if clear(px, py, 3.5):
                    car(px, py, rot + 90, sd)
        else:
            midrise(o, rot, w, d, r.randint(4, 6), sd)
        s += foot + (r.uniform(2.0, 6.0) if kind == 'house' else r.uniform(0.0, 3.0))
        n += 1


def lamp(PL, cl, x, y, ux, uy, light):
    """A street lamp on a sidewalk, its arm reaching (ux, uy) over the street; light=True gives it a real light."""
    rot = math.degrees(math.atan2(uy, ux))
    PL.cyl((x, y, 3.0), 0.08, 6.0, M['frame'], n=10, r2=0.06)
    PL.box((x + ux * 0.75, y + uy * 0.75, 5.95), (1.5, 0.08, 0.08), M['frame'], rot=rot)
    hx, hy = x + ux * 1.45, y + uy * 1.45
    PL.box((hx, hy, 5.9), (0.6, 0.32, 0.14), M['frame'], rot=rot)
    PL.box((hx, hy, 5.825), (0.52, 0.25, 0.02), M['lamp'], rot=rot)
    if light:
        ob = K.point_light(cl, f'street_{int(x)}_{int(y)}', (hx, hy, 5.6), 0.0, (1.0, 0.78, 0.5), radius=0.2)
        ob.data.use_shadow = False
        ob['street'] = 600.0


def town():
    cl = coll('Streets')   # the streets and street lamps: seen from everywhere
    far = K.collection('TownFar', K.no_lines(scene))
    rng_t = random.Random(7)
    # ---- the streets: 7 m of asphalt, sidewalks 3.2-5 m from the middle; streets along x stop where a cross street
    # runs (its asphalt fills the crossing), so no two road surfaces ever overlap
    S = K.Prop('town_streets')
    xs = [x for (x, _, _) in RY]
    ys = [y for (y, _, _) in RX]
    for (y, x0, x1) in RX:
        for (a, b) in cut(x0, x1, xs, 3.5):
            S.box(((a + b) / 2, y, -0.17), (b - a, 7.0, 0.36), M['asphalt'])
        for (a, b) in cut(x0, x1, xs, 5.0):
            for side in (-1, 1):
                S.box(((a + b) / 2, y + side * 4.1, -0.115), (b - a, 1.8, 0.47), M['pavement'])
        if y == -18.5:   # lane markings along the school's street (not on the crosswalk)
            for x in range(-108, 109, 6):
                if abs(x) > 4:
                    S.box((x, y, 0.02), (3.0, 0.15, 0.02), M['bus_yellow'])
    for (x, y0, y1) in RY:
        S.box((x, (y0 + y1) / 2, -0.17), (7.0, y1 - y0, 0.36), M['asphalt'])
        for (a, b) in cut(y0, y1, ys, 3.5):
            for side in (-1, 1):
                S.box((x + side * 4.1, (a + b) / 2, -0.115), (1.8, b - a, 0.47), M['pavement'])
    S.box((15, -208, -0.165), (320, 124, 0.37), M['pavement'])   # downtown's paved blocks
    S.build(cl, bevel=0.02)
    # ---- houses: fronts 5.5 m behind the sidewalks
    k = 1
    for (x0, x1) in ((-200, -112), (-66, 66), (112, 200)):          # across the street from the school
        row((x0, -29.0), (x1, -29.0), (0, 1), k)
        k += 1
    for (x0, x1) in cut(-200, 200, xs, 9):                          # both sides of the next street south
        row((x0, -61.5), (x1, -61.5), (0, -1), k)
        row((x0, -82.5), (x1, -82.5), (0, 1), k + 1)
        k += 2
    for (x0, x1) in cut(-160, 160, xs, 9):                          # brick apartment blocks further south
        row((x0, -109.5), (x1, -109.5), (0, -1), k, kind='midrise')
        row((x0, -130.5), (x1, -130.5), (0, 1), k + 1, kind='midrise')
        k += 2
    for (x0, x1) in cut(-160, 160, xs, 9):                          # behind the sports field, across the back street
        row((x0, 114.5), (x1, 114.5), (0, -1), k)
        k += 1
    for (x0, x1) in ((-200, -104), (-68, -46), (46, 68), (104, 200)):   # this side of the back street
        row((x0, 93.5), (x1, 93.5), (0, 1), k)
        k += 1
    for sgn in (-1, 1):                                             # along the cross streets
        row((sgn * 86.5, -2.0), (sgn * 86.5, 82.0), (-sgn, 0), k)
        row((sgn * 65.5, 30.0), (sgn * 65.5, 82.0), (sgn, 0), k + 1)
        row((sgn * 104, -8.0), (sgn * 200, -8.0), (0, -1), k + 2)
        k += 3
    for i, (x0, x1) in enumerate(((-110, -86), (86, 110))):          # corner shops across from the school
        s = x0 + 0.5
        while s + 12 <= x1:
            shop((s + 12, -29.0), 180, 12.0, i * 4 + int(s) % 4)
            s += 12.5
    # ---- trees: a park beyond the side streets, a line behind the bleachers, along the school grounds
    for i in range(60):
        x = rng_t.choice((-1, 1)) * rng_t.uniform(108, 196)
        y = rng_t.uniform(10, 78)
        town_tree(x, y, 500 + i)
    for i in range(12):
        town_tree(-40 + i * 7.3 + rng_t.uniform(-1, 1), 95.0 + rng_t.uniform(-1.5, 1.5), 600 + i)
    for sgn in (-1, 1):
        for i in range(6):
            x, y = sgn * rng_t.uniform(61, 70), -6 + i * 5.5
            if clear(x, y):
                town_tree(x, y, 700 + i + (sgn > 0) * 10)
    # ---- parked cars: the school's parking lot and along the street
    for i, k2 in enumerate((0, 1, 3, 4, 6, 8, 9)):
        car(40.3 + k2 * 2.6, 2.6, 90 if i % 2 else -90, 800 + i)
    for i, k2 in enumerate((1, 2, 5, 7)):
        car(40.3 + k2 * 2.6, 13.4, -90 if i % 2 else 90, 820 + i)
    for i, x in enumerate((-58, -41, -30, 19, 33, 56)):
        if clear(x, -20.9, 3.5):
            car(x, -20.9, 0 if i % 2 else 180, 840 + i)
    # ---- street lamps (the nearest have real lights for the night)
    PL = K.Prop('street_lamps')
    for x in range(-198, 199, 36):
        if all(abs(x - xx) > 8 for xx in xs):
            lamp(PL, cl, x + 0.5, -22.6, 0, 1, abs(x) < 100)
    for sgn in (-1, 1):
        for y in range(-60, 97, 36):
            if all(abs(y - yy) > 8 for yy in ys):
                lamp(PL, cl, sgn * 80.1, y, -sgn, 0, -40 < y < 100)
    for x in range(-150, 151, 40):
        if all(abs(x - xx) > 8 for xx in xs):
            lamp(PL, cl, x, 99.9, 0, 1, abs(x) < 60)
            lamp(PL, cl, x + 20, -67.9, 0, -1, False)
    PL.build(cl, bevel=0.01)
    # ---- downtown, to the south: offices getting taller toward the middle (far away, so no ink lines)
    for i, x in enumerate(range(-135, 166, 35)):
        for j, y in enumerate((-160, -195, -230, -262)):
            if rng_t.random() < 0.15:
                continue
            w = rng_t.choice((14.0, 17.5, 21.0, 24.5))
            d = rng_t.choice((14.0, 17.5, 21.0))
            centre = math.exp(-((x - 25) / 110) ** 2 - ((y + 215) / 70) ** 2)
            h = 3.5 * int(rng_t.uniform(5, 9) + 14 * centre * rng_t.uniform(0.6, 1.2))
            tower(far, x + rng_t.uniform(-3, 3), y + rng_t.uniform(-3, 3), w, d, h, 900 + i * 10 + j)
    # ---- green hills all around the horizon, nearer ones greener, farther ones bluer
    hill = town_blob(TOWN['hill'], 8)
    hill2 = town_blob(TOWN['hill_far'], 9)
    for i in range(18):
        a = 2 * math.pi * i / 18 + rng_t.uniform(-0.08, 0.08)
        for ring, me, rr in ((0, hill, rng_t.uniform(520, 640)), (1, hill2, rng_t.uniform(700, 760))):
            sx, sy = rng_t.uniform(150, 240), rng_t.uniform(110, 170)
            sz = rng_t.uniform(30, 60) * (1.5 if ring else 1.0)
            K.place(me, far, (rr * math.cos(a), 20 + rr * math.sin(a), -sz * 0.35), math.degrees(a) + 90, scale=(sx, sy, sz))


def lift(area, dz):
    """Moves a room built at ground level up to its storey: its objects and lights, its spots and its cameras."""
    for ob in C[area].objects:
        ob.location.z += dz
    for m in MARKS.get(area, {}).values():
        m['at'][2] = round(m['at'][2] + dz, 3)
    for c in CAMS.get(area, {}).values():
        c['pos'][2] = round(c['pos'][2] + dz, 3)
        c['tgt'][2] = round(c['tgt'][2] + dz, 3)


def visibility():
    """What each area can see (kit3d.show_areas shows only that): its storey's inside and hallway, the outside walls,
    the grounds, and the parts of the town its windows face. Saved in the .blend."""
    near, seen = {}, {}
    for k, (front, back) in enumerate(FLOORS):
        fl, hall = f'Floor{k + 1}', ('hallway' if k == 0 else f'hallway{k + 1}')
        for (n, x0, x1, _) in front:
            near[n] = [n, hall, 'Building', fl, 'Exterior']
            seen[n] = ['TownS'] + (['TownW'] if x0 == X0 else []) + (['TownE'] if x1 == X1 else [])
        for (n, x0, x1) in back:
            if n.startswith('corridor') or n == 'gym_air':
                continue
            near[n] = [n, hall, 'Building', fl, 'Exterior']
            seen[n] = ['TownN'] + (['TownW'] if x0 == X0 else []) + (['TownE'] if x1 == X1 else [])
        near[hall] = [hall, 'Building', fl, 'Exterior', 'stairs'] + (['lobby'] if k == 0 else []) + (['gym'] if k == 1 else [])
        seen[hall] = ['TownS', 'TownE', 'TownW']
    near['lobby'] = ['lobby', 'hallway', 'office', 'Building', 'Floor1', 'Exterior', 'stairs']   # the stairs: down the corridor
    near['gym'] = ['gym', 'hallway', 'hallway2', 'Building', 'Floor1', 'Floor2', 'Exterior']
    near['stairs'] = ['stairs', 'Building', 'Exterior'] + [f'Floor{k + 1}' for k in range(NFLOORS)]
    seen['stairs'] = ['TownN']
    near['exterior'] = ['Exterior', 'Building', 'lobby', 'office', 'class103', 'class104'] + [f'Floor{k + 1}' for k in range(NFLOORS)]
    seen['exterior'] = ['TownS', 'TownN', 'TownE', 'TownW']
    # the brick shell comes in pieces (Split): an area keeps the pieces around itself, around every area it can see, and
    # around everything the hallway of each storey it sees into can see (down a hallway you see into the lobby, the
    # stairwell, the gym); the Building collection (slabs, roof, parapet, trims) only shows from outside
    shell = sorted(c for c in C if c.startswith('Shell_'))
    halls = {f'Floor{k + 1}': ('hallway' if k == 0 else f'hallway{k + 1}') for k in range(NFLOORS)}
    seen_from = {a: list(keep) for a, keep in near.items()}
    for a, keep in seen_from.items():
        if a == 'exterior':
            near[a] = keep + shell
            continue
        sees = set(keep) | {a}
        for c in keep:
            if c in halls:
                sees |= {halls[c]} | set(seen_from[halls[c]])
        near[a] = [c for c in keep if c != 'Building'] + sorted({f'Shell_{b}' for b in sees if f'Shell_{b}' in C})
    scene['shell'] = json.dumps(shell)   # for an area missing from the map: show_areas keeps every piece
    scene['near'], scene['town_seen'] = json.dumps(near), json.dumps(seen)
    scene['floors'] = [k * STOREY for k in range(NFLOORS)]   # each storey's floor height (for contact shadows)


outer_shell()
for k in range(NFLOORS):
    floor_shell(k)
stairs()
WALLS = [M['plaster_blue'], M['plaster_green'], M['plaster_peach']]
for (n, x0, x1, label) in FRONT_ROOMS:
    if n.startswith('class'):
        wm = {'class101': M['plaster_blue'], 'class102': M['plaster_green'], 'class103': M['plaster_peach'], 'class104': M['plaster_blue'],
              'class105': M['plaster_green']}[n]
        classroom(n, x0, x1, label, wm, board='whiteboard_math' if n in ('class101', 'class104') else 'whiteboard_science')
lobby()
office()
hallway()
cafeteria()
library()
lab()
restroom('restroom_g', -4, -1, 'Girls')
restroom('restroom_b', 1, 4, 'Boys')
gym()
for k in range(1, NFLOORS):   # upstairs: built at ground level, then lifted to their storey
    front, back = FLOORS[k]
    rooms = [(n, x0, x1, False) for (n, x0, x1, _) in front] + [(n, x0, x1, True) for (n, x0, x1) in back if n.startswith('class')]
    for i, (n, x0, x1, is_back) in enumerate(rooms):
        classroom(n, x0, x1, f'Classroom {n[-3:]}', WALLS[(i + k) % 3], board='whiteboard_math' if (i + k) % 2 else 'whiteboard_science',
                  back=is_back)
        lift(n, k * STOREY)
    for (n, x0, x1) in back:
        if n.startswith('restroom'):
            restroom(n, x0, x1, 'Girls' if n.startswith('restroom_g') else 'Boys')
            lift(n, k * STOREY)
    hallway(k)
    lift(f'hallway{k + 1}', k * STOREY)
visibility()
outside()
town()
cm = M['ceiling'].node_tree.nodes['Principled BSDF']
cm.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1)
cm.inputs['Emission Color'].default_value = (0.86, 0.85, 0.82, 1)
cm.inputs['Emission Strength'].default_value = 0.38
cm.inputs['Specular IOR Level'].default_value = 0.0
M['ceiling']['ceiling_glow'] = True   # time_of_day() sets how bright the ceilings glow
K.time_of_day(scene, 'morning')
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
json.dump(dict(marks=MARKS, cams=CAMS, areas=list(C.keys())), open(os.path.splitext(os.path.abspath(OUT))[0] + '_marks.json', 'w'), indent=1)
print('saved', OUT, 'objects', len(bpy.data.objects), 'lights', len([o for o in bpy.data.objects if o.type == 'LIGHT']))
