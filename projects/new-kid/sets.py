"""The three small sets this story needs beyond the school and the university, in the same 3D look (lib/kit3d):
- CELL: a Utah prison cell, 1988 (x 0..3, y 0..3.2): concrete, a steel bunk, a high barred window; the front is a
  wall of bars the camera looks through.
- MUSEUM: the Harvard Mineralogical Museum, 1993 (x 20..30, y 0..8): pale walls, a wood floor, glass cases of gems and
  crystals (collection MuseumGems, hidden for the shot after they go missing), a sign on the back wall.
- APARTMENT: his room, 1993 (x 40..45, y 0..4.5): a lamp on a table with an open box of the stolen gems, a window
  onto the night.
- FIELD: the outdoors, around (150, 0): a 400 m running track with six lanes and bleachers (Princeton's track team),
  and north of it a cross-country course on the grass between rope lines, with a red FINISH banner and trees (the
  Stanford race, 1985).
The front walls (y = 0) are left open for the cameras. Saves sets.blend and sets_marks.json (cameras).
Usage: blender --background --python sets.py -- sets.blend"""
import json
import math
import os
import random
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
    concrete=K.pbr('concrete', 'concrete_pavement', tile=1.6, bright=0.8, sat=0.4),
    planks=K.pbr('planks', 'wood_floor', tile=2.0, bright=0.7, sat=0.85, coat=0.25),
    plaster_pale=K.pbr('plaster_pale', 'painted_plaster_wall', tile=3.0, tint=(0.86, 0.86, 0.82), tint_amt=0.85),
    plaster_warm=K.pbr('plaster_warm', 'painted_plaster_wall', tile=3.0, tint=(0.62, 0.5, 0.38), tint_amt=0.85),
    steel=K.paint('steel', (0.42, 0.44, 0.46), rough=0.35, metal=0.9),
    dark_steel=K.paint('dark_steel', (0.16, 0.17, 0.18), rough=0.4, metal=0.8),
    mattress=K.paint('mattress', (0.42, 0.45, 0.36), rough=0.9, var=0.05),
    blanket=K.paint('blanket', (0.36, 0.38, 0.42), rough=0.95, var=0.06),
    wood=K.pbr('wood', 'oak_wood_planks', tile=1.2, bright=0.6, coat=0.2),
    case_wood=K.paint('case_wood', (0.1, 0.06, 0.035), rough=0.35, var=0.05, coat=0.3),
    felt=K.paint('felt', (0.025, 0.04, 0.1), rough=1.0),
    brass=K.paint('brass', (0.86, 0.64, 0.28), rough=0.3, metal=1.0),
    paper=K.paint('paper', (0.93, 0.89, 0.77), rough=0.85, var=0.03),
    lampshade=K.glow_mat('lampshade', (1.0, 0.78, 0.48), glow=3.0, rough=0.6),
    night=K.glow_mat('night_window', (0.08, 0.12, 0.3), glow=1.2, rough=0.5),
    glass=K.glass('glass'),
    sign=K.paint('sign', (0.92, 0.88, 0.78), rough=0.5),
    label=K.paint('label', (0.95, 0.93, 0.88), rough=0.6),
    grass=K.pbr('grass', 'leafy_grass', tile=3.5, tint=(0.2, 0.42, 0.1), tint_amt=0.8, rough=1.0),
    track=K.pbr('track', 'rubberized_track', tile=2.0, tint=(0.62, 0.2, 0.12), tint_amt=0.55, rough=0.9),
    lane=K.paint('lane', (0.93, 0.93, 0.9), rough=0.7, var=0.02),
    bark=K.pbr('bark', 'oak_wood_planks', tile=0.8, bright=0.5, sat=0.7, rot=90),
    leaves=K.paint('leaves', (0.18, 0.42, 0.12), rough=0.75, var=0.25, var_scale=1.5, bump=0.8, bump_scale=10, sheen=0.4),
    leaves2=K.paint('leaves2', (0.26, 0.5, 0.14), rough=0.75, var=0.25, var_scale=1.5, bump=0.8, bump_scale=10, sheen=0.4),
    alu=K.paint('alu', (0.7, 0.72, 0.74), rough=0.35, metal=0.85),
    rope=K.paint('rope', (0.9, 0.88, 0.8), rough=0.8),
    post=K.paint('post', (0.85, 0.85, 0.82), rough=0.5),
    banner=K.paint('banner', (0.6, 0.07, 0.1), rough=0.7, var=0.03),
    banner_text=K.paint('banner_text', (0.97, 0.96, 0.92), rough=0.6),
)
GEMS = [K.paint(f'gem{i}', c, rough=0.08, coat=1.0) for i, c in enumerate(
    [(0.75, 0.08, 0.12), (0.1, 0.35, 0.8), (0.12, 0.6, 0.3), (0.55, 0.2, 0.7), (0.9, 0.75, 0.2), (0.85, 0.88, 0.92)])]


def coll(name):
    return K.collection(name)


def cam(name, pos, tgt, lens):
    CAMS[name] = dict(pos=[round(v, 3) for v in pos], tgt=[round(v, 3) for v in tgt], lens=lens)


def crystal(P, x, y, z, s, k):
    """A small crystal: a tapered hexagonal prism standing on its base, tilted a little."""
    P.cyl((x, y, z + s * 0.5), s * 0.28, s, GEMS[k % len(GEMS)], n=6, r2=s * 0.12)


# ================================================================= the cell, Utah, 1988
def cell():
    cl = coll('Cell')
    P = K.Prop('cell')
    W, D, H = 3.0, 3.2, 2.8
    P.box((W / 2, D / 2, -0.05), (W + 0.6, D + 0.6, 0.1), M['concrete'])
    P.box((-0.15, D / 2, H / 2), (0.3, D + 0.3, H), M['concrete'])
    P.box((W + 0.15, D / 2, H / 2), (0.3, D + 0.3, H), M['concrete'])
    P.box((W / 2, D + 0.15, H / 2), (W + 0.6, 0.3, H), M['concrete'])
    P.box((W / 2, D / 2, H + 0.05), (W + 0.6, D + 0.6, 0.1), M['concrete'])
    for i in range(11):   # the front: a wall of bars, with cross bars
        P.cyl((0.12 + i * 0.276, -0.02, H / 2), 0.022, H, M['dark_steel'], n=10)
    for z in (0.1, 1.15, H - 0.1):
        P.box((W / 2, -0.02, z), (W, 0.06, 0.06), M['dark_steel'])
    # the steel bunk against the east wall, a thin mattress and a folded blanket
    bx, by = W - 0.45, D / 2 + 0.3
    P.box((bx, by, 0.45), (0.8, 1.95, 0.05), M['steel'])
    for dy in (-0.9, 0.9):
        P.box((bx - 0.35, by + dy, 0.22), (0.05, 0.05, 0.45), M['steel'])
    P.box((bx, by, 0.53), (0.76, 1.9, 0.1), M['mattress'])
    P.box((bx, by + 0.7, 0.62), (0.6, 0.4, 0.08), M['blanket'])
    # a high barred window in the back wall, lit cold blue
    P.box((W / 2, D + 0.02, 2.15), (0.7, 0.04, 0.4), M['night'])
    for i in range(5):
        P.cyl((W / 2 - 0.28 + i * 0.14, D - 0.0, 2.15), 0.012, 0.42, M['dark_steel'], n=8)
    P.build(cl, bevel=0.01)
    fl = K.area_light(cl, 'cell_fill', (W / 2, D / 2, H - 0.2), 90, 1.2, (0.8, 0.88, 1.0), size_y=1.2, shadow=True)
    fl['base'] = 90
    cam('cell_front', (1.2, -1.6, 1.5), (1.5, 2.0, 1.15), 32)
    cam('cell_close', (1.35, -0.75, 1.6), (1.4, 1.2, 1.5), 45)


# ================================================================= the museum, 1993
def museum():
    cl = coll('Museum')
    gems = coll('MuseumGems')
    P = K.Prop('museum')
    G = K.Prop('museum_gems')
    X0, X1, D, H = 20.0, 30.0, 8.0, 3.6
    P.box(((X0 + X1) / 2, D / 2, -0.05), (X1 - X0, D, 0.1), M['planks'])
    P.box((X0 - 0.15, D / 2, H / 2), (0.3, D, H), M['plaster_pale'])
    P.box((X1 + 0.15, D / 2, H / 2), (0.3, D, H), M['plaster_pale'])
    P.box(((X0 + X1) / 2, D + 0.15, H / 2), (X1 - X0 + 0.6, 0.3, H), M['plaster_pale'])
    P.box(((X0 + X1) / 2, D / 2, H + 0.05), (X1 - X0 + 0.6, D + 0.6, 0.1), M['plaster_pale'])
    for i in range(4):   # dark wood skirting and picture rail
        pass
    P.box(((X0 + X1) / 2, D - 0.02, 0.08), (X1 - X0, 0.04, 0.16), M['case_wood'])
    # glass display cases: two rows of tables, each a wooden base with a glass top case of crystals on felt
    k = 0
    for row, cy in enumerate((2.6, 5.0)):
        for col in range(3):
            cx = X0 + 2.0 + col * 3.0
            P.box((cx, cy, 0.42), (1.6, 0.8, 0.84), M['case_wood'])
            P.box((cx, cy, 0.86), (1.56, 0.76, 0.04), M['felt'])
            P.box((cx, cy, 1.05), (1.6, 0.8, 0.38), M['glass'])
            for gx in range(5):
                for gy in range(2):
                    crystal(G, cx - 0.6 + gx * 0.3, cy - 0.17 + gy * 0.34, 0.88, 0.07 + 0.03 * ((gx + gy + col) % 3), k)
                    P.box((cx - 0.6 + gx * 0.3, cy - 0.17 + gy * 0.34 - 0.11, 0.882), (0.09, 0.05, 0.004), M['label'])   # its label
                    k += 1
    # tall wall cases on the back wall
    for i in range(3):
        cx = X0 + 2.0 + i * 3.0
        P.box((cx, D - 0.3, 1.2), (1.8, 0.5, 2.4), M['case_wood'])
        P.box((cx, D - 0.56, 1.45), (1.6, 0.02, 1.6), M['glass'])
        for sh in range(3):
            P.box((cx, D - 0.32, 0.8 + sh * 0.55), (1.6, 0.4, 0.03), M['felt'])
            for gx in range(6):
                crystal(G, cx - 0.65 + gx * 0.26, D - 0.36, 0.82 + sh * 0.55, 0.08 + 0.025 * (gx % 3), k)
                k += 1
    K.text3d(cl, 'museum_sign', 'MINERALOGICAL MUSEUM', ((X0 + X1) / 2, D - 0.02, 3.0), 0.22, M['brass'], depth=0.01,
             rot=(90, 0, 0), font=os.path.join(FONTS, 'Oswald-Bold.ttf'))
    P.build(cl, bevel=0.01)
    G.build(gems, bevel=0.0)
    fl = K.area_light(cl, 'museum_fill', ((X0 + X1) / 2, D / 2, H - 0.25), 420, 6.0, (1.0, 0.95, 0.88), size_y=4.0, shadow=False)
    fl['base'] = 420
    for i in range(3):   # spot lights over the cases
        lt = K.point_light(cl, f'museum_spot{i}', (X0 + 2.0 + i * 3.0, 3.8, H - 0.3), 60.0, (1.0, 0.9, 0.75), radius=0.1)
        lt['base'] = 60.0
    cam('museum_wide', (27.5, 0.6, 1.6), (23.0, 5.5, 1.0), 24)
    cam('museum_case', (22.6, 1.2, 1.35), (22.0, 2.6, 0.95), 35)


# ================================================================= his room, 1993
def apartment():
    cl = coll('Apartment')
    P = K.Prop('apartment')
    X0, X1, D, H = 40.0, 45.0, 4.5, 2.7
    P.box(((X0 + X1) / 2, D / 2, -0.05), (X1 - X0, D, 0.1), M['planks'])
    P.box((X0 - 0.12, D / 2, H / 2), (0.24, D, H), M['plaster_warm'])
    P.box((X1 + 0.12, D / 2, H / 2), (0.24, D, H), M['plaster_warm'])
    P.box(((X0 + X1) / 2, D + 0.12, H / 2), (X1 - X0 + 0.48, 0.24, H), M['plaster_warm'])
    P.box(((X0 + X1) / 2, D / 2, H + 0.05), (X1 - X0 + 0.48, D + 0.48, 0.1), M['plaster_warm'])
    P.box((X0 + 3.6, D + 0.0, 1.5), (1.1, 0.04, 1.2), M['night'])                       # the window onto the night
    P.box((X0 + 3.6, D - 0.02, 1.5), (1.2, 0.06, 0.05), M['wood'])
    P.box((X0 + 3.6, D - 0.02, 1.5), (0.05, 0.06, 1.25), M['wood'])
    # the table, the lamp, the open box of gems
    tx, ty = X0 + 2.2, 2.4
    P.box((tx, ty, 0.74), (1.2, 0.75, 0.05), M['wood'])
    for dx in (-0.54, 0.54):
        for dy in (-0.32, 0.32):
            P.box((tx + dx, ty + dy, 0.36), (0.05, 0.05, 0.72), M['wood'])
    P.cyl((tx + 0.4, ty + 0.15, 0.78), 0.07, 0.02, M['brass'], n=16)
    P.cyl((tx + 0.4, ty + 0.15, 0.95), 0.012, 0.34, M['brass'], n=8)
    P.cyl((tx + 0.4, ty + 0.15, 1.17), 0.16, 0.18, M['lampshade'], n=20, r2=0.1)
    lt = K.point_light(cl, 'apt_lamp', (tx + 0.4, ty + 0.15, 1.12), 45.0, (1.0, 0.72, 0.42), radius=0.06)
    lt['base'] = 45.0
    bx, by = tx - 0.15, ty - 0.05
    P.box((bx, by, 0.84), (0.46, 0.32, 0.15), M['case_wood'])                           # the box
    P.box((bx, by + 0.17, 0.98), (0.46, 0.02, 0.3), M['case_wood'], rot=0)               # its open lid
    k = 0
    for gx in range(6):
        for gy in range(4):
            crystal(P, bx - 0.18 + gx * 0.072, by - 0.11 + gy * 0.072, 0.9, 0.05 + 0.02 * ((gx * 3 + gy) % 3), k)
            k += 1
    P.box((tx - 0.3, ty - 0.2, 0.775), (0.21, 0.28, 0.002), M['paper'], rot=12)          # a museum tag on the table
    # a chair, a bed edge in the corner
    P.box((tx - 0.9, ty - 0.1, 0.45), (0.45, 0.45, 0.05), M['wood'])
    P.box((tx - 0.9, ty + 0.12, 0.75), (0.45, 0.04, 0.6), M['wood'])
    P.box((X0 + 0.6, 3.2, 0.3), (1.0, 2.0, 0.4), M['blanket'])
    P.build(cl, bevel=0.01)
    fl = K.area_light(cl, 'apt_fill', ((X0 + X1) / 2, D / 2, H - 0.2), 25, 2.0, (0.6, 0.7, 1.0), size_y=2.0, shadow=False)
    fl['base'] = 25
    cam('apt_table', (tx - 0.6, ty - 1.6, 1.35), (tx - 0.1, ty, 0.85), 32)
    cam('apt_wide', (X0 + 4.4, 0.4, 1.6), (X0 + 1.6, 3.2, 0.9), 24)


# ================================================================= the field: a running track and a cross-country course
def tree_parts():
    """A tree's trunk (with a few branches) and two leafy blobs for its crown, as in projects/school3d."""
    r = random.Random(1)
    h = 6.0
    P = K.Prop('tree')
    P.cyl((0, 0, h * 0.25), 0.16, h * 0.5, M['bark'], n=12, r2=0.11)
    for i in range(r.randint(3, 4)):
        a = r.uniform(0, 6.28)
        P.cyl((math.cos(a) * 0.4, math.sin(a) * 0.4, h * 0.52), 0.06, 1.2, M['bark'], n=8, r2=0.03)
    trunk = P.mesh(bevel=0.01)
    blobs = []
    for mat in (M['leaves'], M['leaves2']):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
        ob = bpy.context.object
        rr = random.Random(3)
        for v in ob.data.vertices:
            v.co *= 1 + rr.uniform(-0.08, 0.08)
        ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
        ob.data.materials.append(mat)
        blobs.append(ob.data)
        bpy.data.objects.remove(ob)
    return trunk, blobs


def tree(cl, parts, x, y, seed, h=6.0):
    trunk, blobs = parts
    r = random.Random(seed)
    k = h / 6.0
    K.place(trunk, cl, (x, y, 0), r.uniform(0, 360), scale=(k, k, k))
    for i in range(7):
        a, rr = r.uniform(0, 6.28), r.uniform(0.0, 1.3) * k
        z = h * 0.62 + r.uniform(-0.6, 1.2) * k
        s = r.uniform(1.3, 2.0) * k
        K.place(blobs[i % 2], cl, (x + math.cos(a) * rr, y + math.sin(a) * rr, z), r.uniform(0, 360), scale=(s, s, s * 0.85))


def stadium(cx, cy, L, r, n_str=36, n_arc=48):
    """Points round a running track at radius r from its two bend centres (cx -+ L, cy): the south straight west to
    east, the east bend, the north straight east to west, the west bend."""
    pts = []
    for i in range(n_str):
        pts.append((cx - L + 2 * L * i / n_str, cy - r))
    for i in range(n_arc):
        a = -math.pi / 2 + math.pi * i / n_arc
        pts.append((cx + L + r * math.cos(a), cy + r * math.sin(a)))
    for i in range(n_str):
        pts.append((cx + L - 2 * L * i / n_str, cy + r))
    for i in range(n_arc):
        a = math.pi / 2 + math.pi * i / n_arc
        pts.append((cx - L + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def ring(P, inner, outer, z, mat):
    """A flat band between two closed outlines with the same number of points."""
    bm = P.bm
    mi = P._mi(mat)
    vi = [bm.verts.new((x, y, z)) for x, y in inner]
    vo = [bm.verts.new((x, y, z)) for x, y in outer]
    faces = []
    for i in range(len(vi)):
        j = (i + 1) % len(vi)
        f = bm.faces.new((vi[i], vi[j], vo[j], vo[i]))
        f.material_index = mi
        faces.append(f)
    bm.normal_update()
    for f in faces:
        if f.normal.z < 0:
            f.normal_flip()
    P._uv_box(faces)


def field():
    cl = coll('Field')
    nl = K.no_lines(scene)
    flat = K.collection('FieldGround', parent=nl)   # the grass, the track and its lines: no ink
    CX, CY, L, R, LANE = 150.0, 0.0, 42.2, 36.5, 1.22
    G = K.Prop('field_ground')
    G.box((CX, 30.0, -0.1), (900, 900, 0.2), M['grass'])
    ring(G, stadium(CX, CY, L, R), stadium(CX, CY, L, R + 6 * LANE), 0.012, M['track'])
    for k in range(7):   # the lane lines
        rr = R + k * LANE
        ring(G, stadium(CX, CY, L, rr - 0.025), stadium(CX, CY, L, rr + 0.025), 0.016, M['lane'])
    G.build(flat)
    # bleachers along the south straight
    B = K.Prop('bleachers')
    y0, x0, x1 = CY - R - 6 * LANE - 2.2, CX - 22.0, CX + 22.0
    for t in range(6):
        y, z = y0 - 0.8 * t, 0.45 * (t + 1)
        B.box(((x0 + x1) / 2, y, z), (x1 - x0, 0.32, 0.05), M['alu'])                  # the seat plank
        B.box(((x0 + x1) / 2, y - 0.35, z / 2 + 0.02), (x1 - x0, 0.03, z), M['alu'])   # the riser
    for xx in [x0 + 5.5 * i for i in range(9)]:
        B.beam((xx, y0 + 0.1, 0.0), (xx, y0 - 0.8 * 5 - 0.2, 0.45 * 6), 0.08, 0.08, M['alu'])
        B.box((xx, y0 - 4.2, 0.45 * 6 + 0.5), (0.05, 0.05, 1.0), M['alu'])
    B.box(((x0 + x1) / 2, y0 - 4.2, 0.45 * 6 + 1.0), (x1 - x0, 0.05, 0.05), M['alu'])  # the back rail
    B.build(cl, bevel=0.01)
    parts = tree_parts()
    rnd = random.Random(5)
    for i in range(26):   # trees round the outside of the track
        a = 2 * math.pi * i / 26 + rnd.uniform(-0.05, 0.05)
        d = rnd.uniform(14, 22)
        x = CX + (L + R + d) * math.cos(a) * 1.02
        y = CY + (R + d) * math.sin(a) * 1.5
        if y < CY - R - 10 and abs(x - CX) < 26:
            continue   # not on the bleachers
        tree(cl, parts, x, y, 100 + i, h=rnd.uniform(6.5, 9.5))
    # the cross-country course: a strip of grass between rope lines, running east to west at y = 62, the finish at x = 147
    YC, YS, YN = 62.2, 60.0, 64.4
    C = K.Prop('xc_course')
    for y in (YS, YN):
        C.cyl((152.0, y, 0.9), 0.012, 44.0, M['rope'], axis='x', n=6)
        for xx in range(130, 175, 4):
            C.cyl((xx, y, 0.5), 0.03, 1.0, M['post'], n=8)
    for y in (YS - 0.1, YN + 0.1):   # the finish banner's poles
        C.cyl((147.0, y, 1.7), 0.06, 3.4, M['dark_steel'], n=12)
    C.box((147.0, YC, 2.95), (0.06, YN - YS + 0.4, 0.75), M['banner'])
    C.build(cl, bevel=0.01)
    for side, xo, rz in ((-1, -0.032, -90), (1, 0.032, 90)):   # flush with the banner (its faces are at +-0.03)
        K.text3d(cl, f'finish_{side}', 'FINISH', (147.0 + xo, YC, 2.68), 0.55, M['banner_text'], depth=0.005,
                 rot=(90, 0, rz), font=os.path.join(FONTS, 'Oswald-Bold.ttf'))
    for i in range(30):   # trees along the course and behind it
        x = 118 + i * 3.1 + rnd.uniform(-1, 1)
        tree(cl, parts, x, YN + 7.0 + rnd.uniform(0, 6), 300 + i, h=rnd.uniform(6.0, 9.0))
        if i % 2 == 0:
            tree(cl, parts, x + 1.5, YS - 7.0 - rnd.uniform(0, 5), 400 + i, h=rnd.uniform(6.0, 8.5))
    for i in range(8):    # and far down the course
        tree(cl, parts, 190 + rnd.uniform(0, 10), YC - 9 + i * 2.6, 500 + i, h=rnd.uniform(7, 10))
    cam('xc_finish', (140.0, 62.3, 1.0), (160.0, 62.2, 1.1), 40)
    cam('track_straight', (180.0, CY - R - 3.0, 0.8), (150.0, CY - R - 3.4, 1.0), 30)


cell()
museum()
apartment()
field()
K.sun(coll('Sun'), 'sun', (-0.5, 0.72, -0.42), energy=4.0)
K.time_of_day(scene, 'morning', inside=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT))
json.dump(dict(cams=CAMS), open(os.path.splitext(os.path.abspath(OUT))[0] + '_marks.json', 'w'), indent=1)
print('saved', OUT, 'objects', len(bpy.data.objects))
