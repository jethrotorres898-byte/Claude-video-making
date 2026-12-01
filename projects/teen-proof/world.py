# The 3D world for "Two high school girls proved the impossible" (Zaxschool, in the 3D look): five sets in one
# Blender scene, far apart, each with its own lights: A, the classroom (the contest board, the bulletin board, the
# teacher's desk, rows of desks, windows on a sunny day); B, a bedroom at night (a desk lamp, the window, the trash
# can that fills with crumpled paper); C, the math conference hall in Atlanta (stage, podium, screen, banner, rows of
# seats); D, the giant Pythagoras diagram (a right triangle with a square on each side) on graph-paper ground; E,
# city hall's steps (columns, banner, flag) with the giant key to the city. The cast is not in here: edit.py draws
# them over the renders, placed through the same camera.
#
# Run: blender --background --python world.py -- <out_dir> <track.json> [first last]   renders the track's frames
#      blender --background --python world.py -- <out_dir> views                        renders one test view per set
import json
import os
import math
import random
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "lib"))
import blend3d as b3  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
out = Path(args[0])
out.mkdir(parents=True, exist_ok=True)
TEX = HERE / "art" / "tex"
scene = b3.reset()
rng = random.Random(5)
OX = {"A": 0.0, "B": 60.0, "C": 120.0, "D": 200.0, "E": 280.0}

paint = b3.painted_material("paint")
wood = b3.painted_material("wood", streak=1.4, scale=3.0)
soft = b3.painted_material("soft", streak=0.8, scale=0.6)
leaves = b3.painted_material("leaves", streak=0.3, scale=1.4, clumps=1.0, clump_scale=3.0)
lights = {k: [] for k in OX}


def light(set_, ob):
    ob["set"] = set_
    lights[set_].append(ob)
    return ob


def img(name, emit=0.0):
    return b3.image_material(name, str(TEX / f"{name}.png"), emit=emit)


def planks(bld, x0, x1, y0, y1, z, w=0.2, cols=((0.62, 0.42, 0.26), (0.68, 0.47, 0.29), (0.57, 0.38, 0.23)), along="y"):
    """A plank floor: strips with thin dark gaps."""
    if along == "y":
        x = x0
        k = 0
        while x < x1 - 1e-6:
            xe = min(x1, x + w)
            bld.quad((x, y0, z), (xe - 0.012, y0, z), (xe - 0.012, y1, z), (x, y1, z), b3.vary(cols[k % len(cols)], 0.06, rng))
            bld.quad((xe - 0.012, y0, z), (xe, y0, z), (xe, y1, z), (xe - 0.012, y1, z), (0.25, 0.16, 0.1))
            x, k = xe, k + 1


def wall(bld, a, b, z0, z1, col):
    """A vertical wall quad from point a to point b (x, y), between heights z0 and z1."""
    bld.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1), col)


def desk(bld, x, y, top_col=(0.66, 0.48, 0.3), leg_col=(0.32, 0.34, 0.38), w=0.66, d=0.5, h=0.74, rot=0.0):
    bld.box((x, y, h - 0.02), (w, d, 0.04), top_col, rot=rot)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bld.box((x + sx * (w / 2 - 0.04), y + sy * (d / 2 - 0.04), (h - 0.04) / 2), (0.035, 0.035, h - 0.04), leg_col, rot=rot)


def chair(bld, x, y, col=(0.24, 0.42, 0.66), leg_col=(0.3, 0.32, 0.36), face=1):
    """A school chair; face=1 means the sitter looks toward +y."""
    bld.box((x, y, 0.44), (0.42, 0.4, 0.04), col)
    bld.box((x, y - face * 0.2, 0.68), (0.42, 0.04, 0.34), col)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bld.box((x + sx * 0.18, y + sy * 0.17, 0.21), (0.03, 0.03, 0.42), leg_col)


# =============== A: the classroom ===============
def classroom():
    ox = OX["A"]
    W0, W1, D0, D1, H = -4.5, 4.5, -2.6, 6.0, 3.1
    f = b3.Builder("A_floor", ink=0.25)
    planks(f, ox + W0, ox + W1, D0, D1, 0.0, cols=((0.55, 0.35, 0.19), (0.6, 0.39, 0.21), (0.5, 0.31, 0.17)))
    f.build(wood)
    r = b3.Builder("A_room", ink=0.9)
    cream, wains, rail = (0.92, 0.78, 0.5), (0.2, 0.5, 0.55), (0.95, 0.93, 0.86)
    for (a, b) in (((ox + W1, D1), (ox + W0, D1)), ((ox + W0, D0), (ox + W1, D0))):   # front and back walls
        wall(r, a, b, 0, 1.0, wains)
        wall(r, a, b, 1.0, 1.06, rail)
        wall(r, a, b, 1.06, H, cream)
    # the right wall, with a door
    wall(r, (ox + W1, D0), (ox + W1, D1), 0, 1.0, wains)
    wall(r, (ox + W1, D0), (ox + W1, D1), 1.0, 1.06, rail)
    wall(r, (ox + W1, D0), (ox + W1, D1), 1.06, H, cream)
    # the left wall, with three windows (sill 1.0, top 2.5)
    wins = [(-0.0, 1.3), (2.2, 1.3), (4.4, 1.3)]
    wall(r, (ox + W0, D1), (ox + W0, D0), 0, 1.0, wains)
    wall(r, (ox + W0, D1), (ox + W0, D0), 2.5, H, cream)
    ys = [D0] + sum([[c - w / 2, c + w / 2] for c, w in wins], []) + [D1]
    for k in range(0, len(ys), 2):
        wall(r, (ox + W0, ys[k + 1]), (ox + W0, ys[k]), 1.0, 2.5, cream)
    r.quad((ox + W0, D0, H), (ox + W1, D0, H), (ox + W1, D1, H), (ox + W0, D1, H), (0.93, 0.93, 0.9))   # ceiling
    for (c, w) in wins:   # window frames and sills
        for z in (1.0, 2.5):
            r.box((ox + W0, c, z), (0.14, w + 0.1, 0.07), (0.97, 0.97, 0.95))
        for dy in (-w / 2, 0, w / 2):
            r.box((ox + W0, c + dy, 1.75), (0.12, 0.06, 1.5), (0.97, 0.97, 0.95))
        r.box((ox + W0 + 0.08, c, 0.98), (0.2, w + 0.2, 0.05), (0.97, 0.97, 0.95))
    for x in (-2.2, 2.2):   # ceiling light panels
        for y in (0.4, 3.6):
            r.box((ox + x, y, H - 0.03), (1.2, 0.6, 0.04), (1.0, 1.0, 0.97))
    # the door on the right wall, near the front
    r.box((ox + W1 - 0.03, 4.9, 1.05), (0.06, 1.0, 2.1), (0.55, 0.36, 0.22))
    r.box((ox + W1 - 0.07, 4.55, 1.0), (0.06, 0.08, 0.08), (0.85, 0.75, 0.4))
    # the board's frame and chalk tray (the board picture is a card)
    r.box((ox, D1 - 0.03, 1.75), (3.8, 0.05, 1.8), (0.62, 0.64, 0.66))
    r.box((ox, D1 - 0.08, 0.92), (3.6, 0.12, 0.04), (0.62, 0.64, 0.66))
    # the clock
    r.cylinder((ox + 2.9, D1 - 0.03, 2.62), 0.24, 0.05, (0.16, 0.16, 0.18), axis="y", n=28)
    r.cylinder((ox + 2.9, D1 - 0.06, 2.62), 0.2, 0.02, (0.98, 0.98, 0.95), axis="y", n=28)
    r.box((ox + 2.9, D1 - 0.08, 2.68), (0.025, 0.01, 0.13), (0.1, 0.1, 0.1))
    r.box((ox + 2.95, D1 - 0.08, 2.62), (0.1, 0.01, 0.022), (0.1, 0.1, 0.1))
    # the bulletin board (cork) on the right wall
    r.box((ox + W1 - 0.02, 1.9, 1.65), (0.04, 2.6, 1.3), (0.7, 0.53, 0.34))
    # a bookshelf at the back
    r.box((ox - 2.6, D0 + 0.2, 0.9), (1.6, 0.36, 1.8), (0.5, 0.33, 0.2))
    for k in range(18):
        r.box((ox - 3.3 + 0.09 * (k % 9) * 1.8, D0 + 0.24, 0.55 + 0.6 * (k // 9)), (0.07, 0.24, 0.32 + 0.05 * (k % 3)),
              b3.vary(rng.choice([(0.7, 0.2, 0.2), (0.2, 0.4, 0.7), (0.9, 0.7, 0.2), (0.3, 0.6, 0.3)]), 0.1, rng))
    r.build(paint)
    fur = b3.Builder("A_furniture", ink=1.0)
    for row, y in enumerate((0.0, 1.35, 2.7)):   # the students' desks, facing the board
        for x in (-2.6, -0.8, 1.0):
            desk(fur, ox + x, y)
            chair(fur, ox + x, y - 0.42)
    desk(fur, ox + 2.75, 4.35, top_col=(0.55, 0.36, 0.22), leg_col=(0.45, 0.3, 0.18), w=1.5, d=0.75, h=0.76)   # the teacher's
    fur.box((ox + 2.75, 4.7, 0.38), (1.4, 0.04, 0.6), (0.5, 0.33, 0.2))
    chair(fur, ox + 2.75, 4.95, col=(0.3, 0.3, 0.34), face=-1)
    fur.box((ox + 2.35, 4.3, 0.8), (0.32, 0.24, 0.05), (0.97, 0.96, 0.92))    # a stack of papers
    fur.blob((ox + 3.25, 4.25, 0.83), (0.05, 0.05, 0.05), (0.8, 0.12, 0.1), sub=1, jitter=0.05, rng=rng)   # an apple
    fur.cylinder((ox + 3.4, 4.45, 0.82), 0.045, 0.1, (0.95, 0.95, 0.92), n=14)   # a mug
    fur.cylinder((ox + 3.7, 4.2, 0.2), 0.16, 0.4, (0.3, 0.32, 0.36), n=18, r_top=0.18)   # a bin
    fur.build(paint)
    b3.wall_card("A_board", (ox, D1 - 0.06, 1.75), (0, -1), 3.6, 1.6, img("board"))
    b3.wall_card("A_contest", (ox + W1 - 0.05, 1.3, 1.62), (-1, 0), 0.72, 0.96, img("poster_contest"))
    b3.wall_card("A_planets", (ox + W1 - 0.05, 2.35, 1.65), (-1, 0), 0.52, 0.7, img("poster_planets"))
    b3.wall_card("A_think", (ox + W1 - 0.05, 2.95, 1.65), (-1, 0), 0.5, 0.68, img("poster_think"))
    b3.wall_card("A_journal", (ox + 2.95, 4.35, 0.79), (0, -1), 0.3, 0.41, img("journal"), lift=0.0).rotation_euler = (0, 0, 0)
    jr = bpy.data.objects["A_journal"]   # lay the journal flat on the teacher's desk
    jr.data.vertices[0].co = (ox + 2.8, 4.15, 0.785)
    jr.data.vertices[1].co = (ox + 3.1, 4.15, 0.785)
    jr.data.vertices[2].co = (ox + 3.1, 4.56, 0.785)
    jr.data.vertices[3].co = (ox + 2.8, 4.56, 0.785)
    for (c, w) in wins:   # the view outside, glowing
        b3.wall_card(f"A_view{c}", (ox + W0 - 0.7, c, 1.75), (1, 0), w * 1.9, 2.0, img("window_day", emit=1.0), ink=0.0)
    for x in (-2.2, 2.2):
        for y in (0.4, 3.6):
            light("A", b3.area_light(f"A_ceil{x}{y}", (ox + x, y, H - 0.1), (ox + x, y, 0), 1.2, 75, (1.0, 0.96, 0.88), size_y=0.6, cutoff=20))
    for (c, w) in wins:
        light("A", b3.area_light(f"A_win{c}", (ox + W0 - 0.3, c, 1.9), (ox + 1.0, c + 0.8, 0.6), 1.4, 150, (1.0, 0.92, 0.78), cutoff=20))


# =============== B: the bedroom at night ===============
PAPER_N = 24


def bedroom():
    ox = OX["B"]
    W0, W1, D0, D1, H = -2.2, 2.2, -2.2, 2.0, 2.8
    f = b3.Builder("B_floor", ink=0.25)
    planks(f, ox + W0, ox + W1, D0, D1, 0.0, cols=((0.5, 0.34, 0.24), (0.55, 0.38, 0.27), (0.46, 0.31, 0.22)))
    f.build(wood)
    r = b3.Builder("B_room", ink=0.9)
    wcol = (0.58, 0.6, 0.8)
    wall(r, (ox + W0, D0), (ox + W0, D1), 0, H, wcol)
    wall(r, (ox + W1, D1), (ox + W1, D0), 0, H, wcol)
    wall(r, (ox + W0, D0), (ox + W1, D0), 0, H, wcol)
    # the back wall with a window above the desk (1.2 x 0.9, from z 1.2 to 2.1)
    wall(r, (ox + W1, D1), (ox + W0, D1), 0, 1.2, wcol)
    wall(r, (ox + W1, D1), (ox + W0, D1), 2.1, H, wcol)
    wall(r, (ox + W1, D1), (ox + 0.6, D1), 1.2, 2.1, wcol)
    wall(r, (ox - 0.6, D1), (ox + W0, D1), 1.2, 2.1, wcol)
    r.quad((ox + W0, D0, H), (ox + W1, D0, H), (ox + W1, D1, H), (ox + W0, D1, H), (0.62, 0.62, 0.74))
    for z in (1.2, 2.1):
        r.box((ox, D1, z), (1.3, 0.12, 0.06), (0.96, 0.96, 0.94))
    for x in (-0.6, 0.0, 0.6):
        r.box((ox + x, D1, 1.65), (0.06, 0.1, 0.9), (0.96, 0.96, 0.94))
    # the desk, the chair, the lamp, papers
    r.box((ox, D1 - 0.35, 0.73), (1.4, 0.62, 0.04), (0.78, 0.6, 0.42))
    for sx in (-1, 1):
        r.box((ox + sx * 0.66, D1 - 0.35, 0.36), (0.05, 0.56, 0.72), (0.7, 0.52, 0.36))
    r.box((ox - 0.15, D1 - 0.9, 0.46), (0.44, 0.42, 0.05), (0.3, 0.5, 0.7))
    r.box((ox - 0.15, D1 - 0.7, 0.72), (0.44, 0.05, 0.5), (0.3, 0.5, 0.7))   # turned round: she sits facing the room
    for sx in (-1, 1):
        for sy in (-1, 1):
            r.box((ox - 0.15 + sx * 0.18, D1 - 0.9 + sy * 0.17, 0.22), (0.03, 0.03, 0.44), (0.25, 0.25, 0.28))
    r.cylinder((ox + 0.5, D1 - 0.2, 0.77), 0.09, 0.04, (0.2, 0.22, 0.3), n=16)
    r.box((ox + 0.5, D1 - 0.2, 0.98), (0.025, 0.025, 0.42), (0.2, 0.22, 0.3))
    r.cylinder((ox + 0.4, D1 - 0.24, 1.17), 0.06, 0.16, (0.95, 0.6, 0.3), n=16, r_top=0.13)
    for k in range(6):
        r.box((ox - 0.35 + 0.12 * k, D1 - 0.38 + 0.03 * (k % 2), 0.755 + 0.002 * k), (0.21, 0.29, 0.004), (0.97, 0.96, 0.93), rot=rng.uniform(-0.4, 0.4))
    # the bed
    r.box((ox - 1.5, 0.0, 0.22), (1.1, 2.0, 0.44), (0.5, 0.34, 0.24))
    r.box((ox - 1.5, 0.05, 0.5), (1.06, 1.9, 0.14), (0.42, 0.52, 0.78))
    r.blob((ox - 1.5, 0.75, 0.62), (0.4, 0.2, 0.09), (0.95, 0.95, 0.92), sub=2, jitter=0.05, rng=rng)
    # the bin (open at the top)
    r.cylinder((ox + 0.95, D1 - 0.55, 0.19), 0.17, 0.38, (0.3, 0.55, 0.45), n=22, r_top=0.19, caps=False)
    r.cylinder((ox + 0.95, D1 - 0.55, 0.005), 0.17, 0.01, (0.3, 0.55, 0.45), n=22)
    r.build(paint)
    for k in range(PAPER_N):   # crumpled paper: in the bin first, then heaped over and spilling onto the floor
        pb = b3.Builder(f"B_paper{k:02d}", ink=0.7)
        if k < 9:
            a = k * 2.4
            c = (ox + 0.95 + 0.08 * math.cos(a), D1 - 0.55 + 0.08 * math.sin(a), 0.12 + 0.06 * (k // 3))
        elif k < 16:
            a = k * 1.9
            c = (ox + 0.95 + 0.06 * math.cos(a), D1 - 0.55 + 0.06 * math.sin(a), 0.36 + 0.06 * ((k - 9) // 3))
        else:
            a = k * 2.3
            c = (ox + 0.95 + (0.3 + 0.12 * (k % 3)) * math.cos(a), D1 - 0.55 + (0.3 + 0.12 * (k % 3)) * math.sin(a) * 0.6, 0.055)
        rr = rng.uniform(0.05, 0.065)
        pb.blob(c, (rr, rr, rr * 0.9), (0.96, 0.95, 0.92), sub=1, jitter=0.45, rng=rng, shade=False)
        ob = pb.build(paint)
        ob["paper"] = k
    b3.wall_card("B_view", (ox, D1 + 0.6, 1.65), (0, -1), 1.9, 1.5, img("window_night", emit=0.9), ink=0.0)
    b3.wall_card("B_poster", (ox + W1 - 0.03, 0.2, 1.6), (-1, 0), 0.6, 0.82, img("poster_planets"))
    b3.wall_card("B_calendar", (ox + 1.15, D1 - 0.03, 1.6), (0, -1), 0.34, 0.44, img("calendar"), ink=1.0)
    light("B", b3.point_light("B_lamp", (ox + 0.4, D1 - 0.26, 1.08), 55, (1.0, 0.72, 0.42), radius=0.05, cutoff=12))
    light("B", b3.area_light("B_moon", (ox, D1 + 0.4, 2.0), (ox - 0.3, 0.0, 0.3), 1.0, 30, (0.6, 0.7, 1.0), cutoff=12))
    light("B", b3.area_light("B_fill", (ox - 1.0, D0 + 0.4, 2.4), (ox, 0.8, 0.5), 2.0, 25, (0.55, 0.6, 0.95), cutoff=12))


# =============== C: the conference hall ===============
def hall():
    ox = OX["C"]
    W0, W1, D0, D1, H = -7.0, 7.0, -2.0, 14.0, 6.0
    f = b3.Builder("C_floor", ink=0.2)
    f.quad((ox + W0, D0, 0), (ox + W1, D0, 0), (ox + W1, D1, 0), (ox + W0, D1, 0), (0.5, 0.14, 0.16))
    f.build(soft)
    r = b3.Builder("C_room", ink=0.9)
    wcol = (0.26, 0.3, 0.42)
    wall(r, (ox + W1, D1), (ox + W0, D1), 0, H, (0.2, 0.22, 0.32))
    wall(r, (ox + W0, D0), (ox + W0, D1), 0, H, wcol)
    wall(r, (ox + W1, D1), (ox + W1, D0), 0, H, wcol)
    wall(r, (ox + W0, D0), (ox + W1, D0), 0, H, wcol)
    r.quad((ox + W0, D0, H), (ox + W1, D0, H), (ox + W1, D1, H), (ox + W0, D1, H), (0.2, 0.22, 0.28))
    r.box((ox, 12.0, 0.3), (12.0, 4.0, 0.6), (0.55, 0.38, 0.24), top=(0.62, 0.43, 0.27))    # the stage
    for k in range(3):
        r.box((ox - 4.5, 9.75 - 0.3 * k, 0.1 + 0.2 * (2 - k) / 2), (1.6, 0.3, 0.2 * (3 - k)), (0.5, 0.34, 0.22))
    # the podium with its microphone
    r.box((ox + 2.6, 11.2, 1.18), (0.8, 0.55, 1.15), (0.36, 0.24, 0.16))
    r.box((ox + 2.6, 11.1, 1.79), (0.9, 0.65, 0.08), (0.42, 0.28, 0.18), rot=0.0)
    r.box((ox + 2.6, 10.92, 1.25), (0.5, 0.02, 0.4), (0.85, 0.7, 0.3))
    r.cylinder((ox + 2.45, 10.95, 2.0), 0.012, 0.36, (0.15, 0.15, 0.16), n=8)
    r.blob((ox + 2.45, 10.9, 2.2), (0.035, 0.035, 0.045), (0.12, 0.12, 0.13), sub=1, jitter=0.02, rng=rng)
    r.box((ox, D1 - 0.08, 3.4), (5.9, 0.08, 3.45), (0.12, 0.12, 0.14))    # the screen's border
    for x in (-6.2, 6.2):   # wall lamps
        r.box((ox + x, 6.0, 3.4), (0.3, 0.1, 0.4), (1.0, 0.92, 0.7))
    r.build(paint)
    seats = b3.Builder("C_seats", ink=0.9)
    for row in range(6):
        y = 1.0 + row * 1.15
        for k in range(10):
            x = -5.4 + k * 1.2
            if abs(x) < 0.7:
                continue   # the aisle
            seats.box((ox + x, y, 0.44), (0.56, 0.5, 0.1), (0.2, 0.36, 0.66))
            seats.box((ox + x, y - 0.24, 0.78), (0.56, 0.08, 0.62), (0.2, 0.36, 0.66))
            seats.box((ox + x, y, 0.2), (0.06, 0.4, 0.4), (0.2, 0.2, 0.22))
    seats.build(soft)
    b3.wall_card("C_screen", (ox, D1 - 0.13, 3.4), (0, -1), 5.6, 3.15, img("screen_proof", emit=0.55))
    b3.wall_card("C_banner", (ox, D1 - 0.13, 5.45), (0, -1), 5.2, 1.04, img("banner_conf"))
    light("C", b3.area_light("C_stage1", (ox - 2.0, 7.0, 5.6), (ox - 1.0, 11.5, 1.4), 1.5, 900, (1.0, 0.93, 0.8), cutoff=40))
    light("C", b3.area_light("C_stage2", (ox + 3.0, 7.5, 5.6), (ox + 2.0, 11.5, 1.4), 1.5, 900, (1.0, 0.93, 0.8), cutoff=40))
    light("C", b3.area_light("C_house", (ox, 3.0, 5.8), (ox, 3.0, 0), 6.0, 700, (0.9, 0.9, 1.0), size_y=6.0, cutoff=40))


# =============== D: the giant Pythagoras diagram ===============
def diagram():
    ox = OX["D"]
    g = b3.Builder("D_ground", ink=0.0)
    for i in range(-30, 30):
        for j in range(-20, 40):
            c = (0.8, 0.88, 0.92) if (i + j) % 2 else (0.75, 0.84, 0.9)
            g.quad((ox + i, j, 0), (ox + i + 1, j, 0), (ox + i + 1, j + 1, 0), (ox + i, j + 1, 0), c)
            g.quad((ox + i, j, 0.002), (ox + i + 0.03, j, 0.002), (ox + i + 0.03, j + 1, 0.002), (ox + i, j + 1, 0.002), (0.42, 0.58, 0.78))
            g.quad((ox + i, j, 0.002), (ox + i + 1, j, 0.002), (ox + i + 1, j + 0.03, 0.002), (ox + i, j + 0.03, 0.002), (0.42, 0.58, 0.78))
    g.build(soft)
    # The triangle stands up in the x-z plane: right angle at A, legs a = 3 (up) and b = 4 (along), hypotenuse c = 5,
    # lifted so the square on b clears the ground
    t = b3.Builder("D_diagram", ink=1.0)
    lift = 4.6
    A = (ox - 2.0, lift)
    B = (ox + 2.0, lift)
    C = (ox - 2.0, lift + 3.0)

    def slab(pts, col, y0=-0.18, y1=0.18):
        t.prism([(x, z) for x, z in pts], y0, y1, col, side_col=tuple(c * 0.8 for c in col))
    slab([A, B, C], (0.97, 0.96, 0.92), -0.24, 0.24)
    slab([(A[0], A[1] - 4.0), (B[0], B[1] - 4.0), B, A], (0.2, 0.5, 0.88))         # b² below
    slab([(A[0] - 3.0, A[1]), A, C, (C[0] - 3.0, C[1])], (0.98, 0.7, 0.12))      # a² to the left
    # c² on the hypotenuse, outward (up and right)
    vx, vz = B[0] - C[0], B[1] - C[1]
    L = 5.0
    ux, uz = vx / L, vz / L
    px, pz = -uz, ux
    if (px * (A[0] - C[0]) + pz * (A[1] - C[1])) > 0:
        px, pz = -px, -pz
    slab([C, B, (B[0] + px * L, B[1] + pz * L), (C[0] + px * L, C[1] + pz * L)], (0.92, 0.33, 0.28))
    t.build(paint)
    # the old book on a pedestal, in front
    pd = b3.Builder("D_pedestal", ink=1.0)
    pd.box((ox + 3.6, -3.4, 0.5), (0.9, 0.9, 1.0), (0.92, 0.9, 0.86))
    pd.box((ox + 3.6, -3.4, 1.06), (0.5, 0.68, 0.12), (0.42, 0.25, 0.15))
    pd.build(paint)
    bk = b3.card_plane("D_book", [(ox + 3.36, -3.72, 1.121), (ox + 3.84, -3.72, 1.121), (ox + 3.84, -3.08, 1.121), (ox + 3.36, -3.08, 1.121)],
                       img("old_book"))
    sd = bpy.data.lights.new("D_sun", "SUN")
    sd.energy = 2.4
    sd.color = (1.0, 0.92, 0.8)
    sd.angle = math.radians(3)
    sun = bpy.data.objects.new("D_sun", sd)
    scene.collection.objects.link(sun)
    from mathutils import Vector
    sun.rotation_euler = Vector((0.5, 0.75, -0.6)).to_track_quat("-Z", "Y").to_euler()
    light("D", sun)


# =============== E: city hall's steps, and the key to the city ===============
def city():
    ox = OX["E"]
    g = b3.Builder("E_plaza", ink=0.15)
    for i in range(-20, 20):
        for j in range(-20, 10):
            g.quad((ox + i, j, 0), (ox + i + 1, j, 0), (ox + i + 1, j + 1, 0), (ox + i, j + 1, 0), b3.vary((0.7, 0.64, 0.56), 0.05, rng))
    g.build(soft)
    h = b3.Builder("E_hall", ink=1.0)
    stone = (0.92, 0.9, 0.84)
    for k in range(5):   # the steps up to the doors
        h.box((ox, 2.0 + 0.4 * k, 0.09 * (k + 1)), (12.0, 0.4, 0.18 * (k + 1)), stone, top=(0.95, 0.93, 0.88))
    h.box((ox, 6.0, 0.45), (12.0, 4.0, 0.9), stone, top=(0.95, 0.93, 0.88))
    h.box((ox, 9.0, 4.5), (14.0, 2.0, 9.0), (0.88, 0.85, 0.78))           # the building
    for k in range(6):
        x = -5.0 + 2.0 * k
        h.cylinder((ox + x, 7.6, 3.6), 0.34, 5.4, (0.97, 0.96, 0.92), n=20)
        h.box((ox + x, 7.6, 6.36), (0.9, 0.9, 0.16), stone)
        h.box((ox + x, 7.6, 0.98), (0.9, 0.9, 0.16), stone)
    h.box((ox, 7.6, 6.75), (12.6, 1.2, 0.62), stone)
    h.prism([(-6.4, 7.06), (6.4, 7.06), (0.0, 8.9)], 7.0, 8.2, (0.95, 0.93, 0.88), offset=(ox, 0, 0))
    h.box((ox, 8.02, 2.4), (2.4, 0.06, 3.0), (0.4, 0.26, 0.16))           # the doors
    h.build(paint)
    for side, x in ((-1, -7.4), (1, 7.4)):   # flagpoles, the US flag on the right
        p = b3.Builder(f"E_pole{side}", ink=1.0)
        p.cylinder((ox + x, 5.2, 4.0), 0.06, 8.0, (0.85, 0.85, 0.82), n=10)
        if side > 0:
            for k in range(7):
                z = 7.7 - k * 0.18
                p.box((ox + x - 0.9, 5.2, z), (1.7, 0.03, 0.18), (0.75, 0.15, 0.15) if k % 2 == 0 else (0.96, 0.95, 0.92))
            p.box((ox + x - 1.35, 5.18, 7.4), (0.78, 0.04, 0.72), (0.2, 0.26, 0.5))
        p.build(paint)
    b3.wall_card("E_banner", (ox, 7.12, 5.2), (0, -1), 7.0, 1.47, img("banner_city"))
    # the giant key to the city (gold), held at the top of the steps
    k = b3.Builder("E_key", ink=1.0)
    gold = (0.92, 0.72, 0.25)
    ky, kz = 4.45, 1.95   # held between the girls on the top step
    for a in range(16):   # the bow: a ring of little boxes
        ang = 2 * math.pi * a / 16
        k.box((ox - 0.95 + 0.32 * math.cos(ang), ky, kz + 0.32 * math.sin(ang)), (0.16, 0.09, 0.16), gold, rot=0.0)
    k.cylinder((ox - 0.0, ky, kz), 0.07, 1.3, gold, axis="x", n=14)
    k.box((ox + 0.45, ky, kz - 0.13), (0.12, 0.09, 0.2), gold)
    k.box((ox + 0.6, ky, kz - 0.11), (0.1, 0.09, 0.16), gold)
    k.build(b3.painted_material("gold", streak=0.4, scale=3.0, rough=0.4, spec=0.6))
    sd = bpy.data.lights.new("E_sun", "SUN")
    sd.energy = 2.5
    sd.color = (1.0, 0.92, 0.78)
    sd.angle = math.radians(3)
    sun = bpy.data.objects.new("E_sun", sd)
    scene.collection.objects.link(sun)
    from mathutils import Vector
    sun.rotation_euler = Vector((0.45, 0.7, -0.62)).to_track_quat("-Z", "Y").to_euler()
    light("E", sun)


classroom()
bedroom()
hall()
diagram()
city()

# ---------- sky (for the outdoor sets) ----------
world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
bg = wn["Background"]
tc = wn.new("ShaderNodeTexCoord")
sep = wn.new("ShaderNodeSeparateXYZ")
wl.new(tc.outputs["Generated"], sep.inputs[0])
up = wn.new("ShaderNodeMapRange")
up.inputs["From Min"].default_value = -0.05
up.inputs["From Max"].default_value = 0.6
wl.new(sep.outputs["Z"], up.inputs["Value"])
sky = wn.new("ShaderNodeValToRGB")
sky.color_ramp.elements[0].color = (0.85, 0.9, 0.93, 1)
sky.color_ramp.elements[1].color = (0.3, 0.55, 0.88, 1)
wl.new(up.outputs["Result"], sky.inputs["Fac"])
wl.new(sky.outputs["Color"], bg.inputs["Color"])
WORLD_STRENGTH = {"A": 0.22, "B": 0.06, "C": 0.12, "D": 0.6, "E": 0.65}

SAMPLES = int(os.environ.get("TP_SAMPLES", "16"))
b3.setup_render(scene, samples=SAMPLES)
if os.environ.get("TP_RT") == "0":
    scene.eevee.use_raytracing = False
R = b3.Renderer(scene, world, samples=SAMPLES, data_samples=3)
papers = [ob for ob in scene.objects if "paper" in ob.keys()]


def set_state(fr):
    s = fr["set"]
    for k, lst in lights.items():
        for lt in lst:
            lt.hide_render = k != s
    bg.inputs["Strength"].default_value = WORLD_STRENGTH[s]
    n = fr.get("papers", PAPER_N)
    for ob in papers:
        ob.hide_render = ob["paper"] >= n
    ox = OX[s]
    pos = (fr["pos"][0] + ox, fr["pos"][1], fr["pos"][2])
    tgt = (fr["tgt"][0] + ox, fr["tgt"][1], fr["tgt"][2])
    R.place(pos, tgt, fr["lens"], fr.get("roll", 0.0))


def render_frame(fr, name):
    set_state(fr)
    # Lights are only on for the current set: the renderer turns them all on for the lit pass, so patch that
    sc = scene
    for ob in R.meshes:
        for i, m in enumerate(R.beauty[ob.name]):
            ob.data.materials[i] = m
    sc.world = world
    sc.render.film_transparent = False
    sc.eevee.taa_render_samples = R.samples
    sc.render.filepath = str(out / "beauty" / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    sc.world = None
    for lst in lights.values():
        for lt in lst:
            lt.hide_render = True
    sc.render.film_transparent = True
    sc.eevee.taa_render_samples = R.data_samples
    for ob in R.meshes:
        for i in range(len(ob.data.materials)):
            ob.data.materials[i] = R.data[ob.name]
    sc.render.filepath = str(out / "data" / f"{name}.png")
    bpy.ops.render.render(write_still=True)


if args[1] == "views":
    VIEWS = {
        "A": dict(set="A", pos=(-1.6, -1.8, 1.7), tgt=(0.4, 5.6, 1.4), lens=20),
        "B": dict(set="B", pos=(-1.2, -1.6, 1.5), tgt=(0.5, 1.6, 0.8), lens=20),
        "C": dict(set="C", pos=(-3.0, -0.5, 2.2), tgt=(0.8, 12.0, 2.4), lens=20),
        "D": dict(set="D", pos=(-7.5, -14.0, 3.5), tgt=(0.4, 0.0, 5.6), lens=22),
        "E": dict(set="E", pos=(-3.5, -6.0, 1.7), tgt=(0.0, 6.0, 3.0), lens=22),
    }
    for k, fr in VIEWS.items():
        render_frame(fr, f"view_{k}")
else:
    track = json.load(open(args[1]))
    if len(args) > 2 and args[2] == "list":   # just these frames (stills to check before a full render)
        frames = [int(x) for x in args[3].split(",")]
    else:
        first = int(args[2]) if len(args) > 2 else 0
        last = int(args[3]) if len(args) > 3 else len(track) - 1
        frames = range(first, last + 1)
    for i in frames:
        if (out / "data" / f"{i:05d}.png").exists():
            continue   # already rendered (renders can be resumed)
        render_frame(track[i], f"{i:05d}")
print("done")
