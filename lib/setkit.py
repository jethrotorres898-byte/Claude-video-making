"""The set kit: ready-made 3D places for history stories in any era (Zaxfacts' back lot, projects/zaxfacts3d).

A sets script asks for places by kind, era and size; the kit builds each one dressed for its era, with its lights, marks
(where the cast stands or sits) and suggested cameras:

    import setkit as S
    kit = S.Kit()
    kit.room('office', era='1920s', size=(7, 5.5, 3.3), windows={'N': 2}, door=('S', 1.5), dress='office')
    kit.street('rue', era='1920s', style='paris')
    kit.country('farm', era='1930s', crop='wheat', farm=True, camp=False)
    kit.save('zaxfacts.blend')                 # and zaxfacts_marks.json beside it

Eras (ERAS; 1900s, 1910s, 1930s, 1950s... are aliases): 1800s, 1920s, 1940s, 1960s, modern. An era sets the walls,
floors, windows, lights, furniture, phones, typewriters, radios, TVs, stoves, cars and street lamps.
Rooms: dress = office, living, bedroom, kitchen or classroom (None: an empty room); their windows look out on a street.
Streets: style = paris, london, main (an American main street) or modern. Countryside: wheat or grass, a farm, an army
camp.

Every place is one collection, SPACING (2 km) from the next and out of its sight, with its own lights; the sun is shared
and flat ground is not inked (both under NoLines). Render a place's background with projects/braille-15/bg.py (area =
the place's name) or its cameras with projects/zaxfacts3d/render_views.py. Keep cameras half a metre from geometry:
Freestyle draws edges passing right by the lens as stray lines. Pieces a new story needs belong here, so the next story
has them too.
"""
import json
import math
import os
import random

import bpy

import kit3d as K

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ART = os.path.join(ROOT, 'projects', 'zaxfacts3d', 'art')
SHARED_ART = os.path.join(ROOT, 'projects', 'school3d', 'art')   # the clock face and a few paintings
SPACING = 2000.0
WALL = 0.2

ERAS = {
    '1800s': dict(wall='wallpaper_damask', floor='old_planks', trim='dark_wood', wood='dark_wood', wainscot=True, cornice=True, light='candle',
                  win=dict(w=1.1, sill=0.85, top=2.75, cols=3, rows=4, frame='white_wood'), door='panel', door_wood='dark_wood',
                  desk='writing', desk_chair='wood', chair='wood', chair_col='dark_wood', seat='old', fab='fab_red', phone=None,
                  typewriter=False, radio=False, tv=None, lamp='candle', fire=True, stove='range', fridge=None, bed='iron', student='bench',
                  filing=None, street_lamp='gas', road='cobbles', cars=('cart', 'cart'), poster='poster_1800s', curtain='fab_red',
                  rug='rug_red', floor_lamp=None, kitchen='old', painting='painting0'),
    '1920s': dict(wall='wallpaper_stripe', floor='parquet', trim='dark_wood', wood='dark_wood', wainscot=True, cornice=True, light='bulb',
                  win=dict(w=1.3, sill=0.85, top=2.8, cols=2, rows=3, frame='white_wood'), door='panel', door_wood='dark_wood',
                  desk='pedestal', desk_chair='wood', chair='wood', chair_col='dark_wood', seat='old', fab='fab_green', phone='candlestick',
                  typewriter=True, radio=False, tv=None, lamp='bankers', fire=True, stove='range', fridge='icebox', bed='iron', student='iron',
                  filing='oak', street_lamp='gas', road='cobbles', cars=('car1920', 'car1920', 'cart'), poster='poster_1920s',
                  curtain='fab_green', rug='rug_red', floor_lamp='old', kitchen='old', painting='painting1'),
    '1940s': dict(wall='wallpaper_floral', floor='wood_floor', trim='mid_wood', wood='mid_wood', wainscot=False, cornice=True, light='shade',
                  win=dict(w=1.4, sill=0.9, top=2.6, cols=2, rows=3, frame='cream_paint'), door='panel', door_wood='mid_wood',
                  desk='pedestal_metal', desk_chair='wood', chair='wood', chair_col='mid_wood', seat='old', fab='fab_brown', phone='rotary_black',
                  typewriter=True, radio=True, tv=None, lamp='metal', fire=True, stove='enamel', fridge='round', bed='wood', student='iron',
                  filing='metal', street_lamp='electric', road='asphalt', cars=('car1940', 'truck1940', 'car1940'), poster='poster_1940s',
                  curtain='fab_cream', rug='rug_blue', floor_lamp='old', kitchen='mid', painting='painting2'),
    '1960s': dict(wall='wallpaper_geo', floor='lino', trim='teak', wood='teak', wainscot=False, cornice=False, light='flush',
                  win=dict(w=2.0, sill=1.0, top=2.45, cols=2, rows=1, frame='steel'), door='flush', door_wood='teak',
                  desk='teak', desk_chair='office', chair='shell', chair_col='fab_orange', seat='mid', fab='fab_orange', phone='rotary_color',
                  typewriter=True, radio=False, tv='crt', lamp='mushroom', fire=False, stove='enamel', fridge='round', bed='wood',
                  student='modern', filing='steel', street_lamp='cobra', road='asphalt', cars=('car1960', 'car1960', 'car1960'),
                  poster='poster_1960s', curtain='fab_orange', rug='rug_orange', floor_lamp='mid', kitchen='mid', painting='painting3'),
    'modern': dict(wall='plaster_white', floor='laminate', trim='white_wood', wood='oak', wainscot=False, cornice=False, light='panel',
                   win=dict(w=2.4, sill=0.7, top=2.5, cols=1, rows=1, frame='frame_dark'), door='flush', door_wood='white_wood',
                   desk='white', desk_chair='office', chair='shell', chair_col='white', seat='modern', fab='fab_grey', phone='smartphone',
                   typewriter=False, radio=False, tv='flat', lamp='led', fire=False, stove='modern', fridge='modern', bed='wood',
                   student='modern', filing='steel', street_lamp='led', road='asphalt', cars=('car_modern', 'car_modern', 'car_modern'),
                   poster='poster_modern', curtain=None, rug='rug_grey', floor_lamp='modern', kitchen='modern', painting='painting1'),
}
ERA_ALIASES = {'1700s': '1800s', '1900s': '1920s', '1910s': '1920s', '1930s': '1920s', '1950s': '1960s', '1970s': '1960s',
               '1980s': '1960s', '1990s': 'modern', '2000s': 'modern', '2010s': 'modern', '2020s': 'modern'}

STYLES = {   # streets: road and sidewalk widths, building widths and fronts, lamps and trees every so many metres
    'paris': dict(road_w=9.0, walk=4.0, bw=(9.0, 12.5), lamps=14.0, trees=9.0, fronts=('render', 'render_sand', 'render_grey'), shop=0.85),
    'london': dict(road_w=8.0, walk=3.0, bw=(5.2, 6.4), lamps=13.0, trees=0.0, fronts=('brick_dark', 'brick'), shop=0.45),
    'main': dict(road_w=11.0, walk=3.6, bw=(7.0, 10.5), lamps=15.0, trees=0.0, fronts=('brick', 'brick_dark', 'planks_cream'), shop=1.0),
    'modern': dict(road_w=10.0, walk=4.0, bw=(12.0, 18.0), lamps=16.0, trees=12.0, fronts=('concrete', 'render_white'), shop=0.8),
}


def era_of(era):
    e = ERA_ALIASES.get(era, era)
    if e not in ERAS:
        raise ValueError(f'unknown era {era!r}: use one of {sorted(ERAS)} or {sorted(ERA_ALIASES)}')
    return e


def _mats():
    T, P = K.pbr, K.paint

    def fab(n, c):
        return lambda: P('kit_' + n, c, rough=0.9, bump=0.3, bump_scale=300)

    def car(n, c):
        return lambda: P('kit_' + n, c, rough=0.22, coat=0.9, var=0.01)

    def plaster(n, c):
        return lambda: T('kit_' + n, 'painted_plaster_wall', tile=3.0, tint=c, tint_amt=0.85)

    def wp(n):
        return lambda: T('kit_' + n, n, tile=1.0, normal=0.0)

    def rug(n, c):
        return lambda: P('kit_' + n, c, rough=1.0, bump=0.6, bump_scale=400, var=0.08)

    def awn(n, c):
        return lambda: P('kit_' + n, c, rough=0.85, bump=0.2, bump_scale=200)

    return {
        'old_planks': lambda: T('kit_old_planks', 'dark_wooden_planks', tile=1.8, coat=0.08),
        'parquet': lambda: T('kit_parquet', 'herringbone_parquet', tile=1.4, coat=0.1),
        'wood_floor': lambda: T('kit_wood_floor', 'wood_floor', tile=2.0, coat=0.12),
        'lino': lambda: T('kit_lino', 'floor_tiles_06', tile=2.0, coat=0.2),
        'laminate': lambda: T('kit_laminate', 'laminate_floor', tile=2.2, coat=0.15),
        'wallpaper_damask': wp('wallpaper_damask'), 'wallpaper_stripe': wp('wallpaper_stripe'),
        'wallpaper_floral': wp('wallpaper_floral'), 'wallpaper_geo': wp('wallpaper_geo'),
        'plaster_cream': plaster('plaster_cream', (0.95, 0.9, 0.8)), 'plaster_green': plaster('plaster_green', (0.7, 0.8, 0.66)),
        'plaster_teal': plaster('plaster_teal', (0.56, 0.76, 0.76)), 'plaster_white': plaster('plaster_white', (0.95, 0.95, 0.94)),
        'plaster_blue': plaster('plaster_blue', (0.7, 0.8, 0.9)),
        'ceiling': lambda: P('kit_ceiling', (0.92, 0.91, 0.88), rough=0.9, bump=0.2, bump_scale=200),
        'dark_wood': lambda: T('kit_dark_wood', 'oak_wood_planks', tile=1.4, bright=0.5, sat=0.9, coat=0.3),
        'mid_wood': lambda: T('kit_mid_wood', 'oak_wood_planks', tile=1.4, bright=0.78, coat=0.25),
        'teak': lambda: T('kit_teak', 'oak_wood_planks', tile=1.4, tint=(0.78, 0.45, 0.22), tint_amt=0.5, coat=0.3),
        'oak': lambda: T('kit_oak', 'oak_wood_planks', tile=1.6, coat=0.2),
        'white_wood': lambda: P('kit_white_wood', (0.9, 0.89, 0.85), rough=0.4, coat=0.2),
        'cream_paint': lambda: P('kit_cream_paint', (0.9, 0.86, 0.74), rough=0.4, coat=0.2),
        'frame_dark': lambda: P('kit_frame_dark', (0.12, 0.13, 0.14), rough=0.4, metal=0.5),
        'iron': lambda: P('kit_iron', (0.06, 0.06, 0.065), rough=0.45, metal=0.6),
        'brass': lambda: P('kit_brass', (0.82, 0.62, 0.3), rough=0.25, metal=1.0),
        'chrome': lambda: P('kit_chrome', (0.9, 0.9, 0.92), rough=0.08, metal=1.0),
        'steel': lambda: P('kit_steel', (0.55, 0.57, 0.6), rough=0.35, metal=0.8),
        'green_metal': lambda: P('kit_green_metal', (0.32, 0.4, 0.34), rough=0.45, metal=0.3),
        'black': lambda: P('kit_black', (0.05, 0.05, 0.055), rough=0.35, coat=0.4),
        'white': lambda: P('kit_white', (0.9, 0.9, 0.88), rough=0.45),
        'enamel': lambda: P('kit_enamel', (0.93, 0.89, 0.78), rough=0.25, coat=0.6),
        'paper': lambda: P('kit_paper', (0.95, 0.94, 0.9), rough=0.8),
        'glass': lambda: K.glass('kit_glass'),
        'glass_dark': lambda: P('kit_glass_dark', (0.07, 0.09, 0.11), rough=0.05, coat=1.0, var=0.0),
        'glass_prop': lambda: P('kit_glass_prop', (0.62, 0.72, 0.78), rough=0.04, coat=1.0, var=0.0),
        'mirror': lambda: P('kit_mirror', (0.8, 0.84, 0.86), rough=0.04, metal=1.0, var=0.0),
        'screen': lambda: P('kit_screen', (0.03, 0.035, 0.04), rough=0.15, coat=0.6),
        'wax': lambda: P('kit_wax', (0.95, 0.92, 0.82), rough=0.6, var=0.0),
        'flame': lambda: P('kit_flame', (1.0, 0.72, 0.3), emit=8.0, var=0.0),
        'bulb': lambda: P('kit_bulb', (1.0, 0.9, 0.7), emit=6.0, var=0.0),
        'shade_glow': lambda: P('kit_shade_glow', (1.0, 0.93, 0.8), rough=0.5, emit=2.2, var=0.0),
        'panel_glow': lambda: P('kit_panel_glow', (0.95, 0.97, 1.0), emit=4.0, var=0.0),
        'lamp_green': lambda: P('kit_lamp_green', (0.08, 0.42, 0.2), rough=0.15, coat=0.8, emit=0.4, var=0.0),
        'street_glow': lambda: K.glow_mat('kit_street_glow', (1.0, 0.86, 0.6), glow=12.0),
        'win_lit': lambda: K.glow_mat('kit_win_lit', (0.36, 0.31, 0.26), glow=2.0, rough=0.8, glow_col=(1.0, 0.74, 0.44)),
        'win_dark': lambda: P('kit_win_dark', (0.1, 0.11, 0.13), rough=0.8, var=0.0),
        'fab_red': fab('fab_red', (0.55, 0.1, 0.12)), 'fab_green': fab('fab_green', (0.16, 0.36, 0.24)),
        'fab_brown': fab('fab_brown', (0.42, 0.26, 0.16)), 'fab_blue': fab('fab_blue', (0.18, 0.28, 0.5)),
        'fab_orange': fab('fab_orange', (0.86, 0.46, 0.14)), 'fab_grey': fab('fab_grey', (0.42, 0.43, 0.46)),
        'fab_mustard': fab('fab_mustard', (0.82, 0.62, 0.18)), 'fab_teal': fab('fab_teal', (0.14, 0.48, 0.5)),
        'fab_cream': fab('fab_cream', (0.9, 0.85, 0.72)), 'pillow': fab('pillow', (0.95, 0.95, 0.93)),
        'rug_red': rug('rug_red', (0.56, 0.16, 0.14)), 'rug_blue': rug('rug_blue', (0.18, 0.24, 0.44)),
        'rug_orange': rug('rug_orange', (0.8, 0.46, 0.16)), 'rug_grey': rug('rug_grey', (0.5, 0.5, 0.52)),
        'brick': lambda: T('kit_brick', 'large_red_bricks', tile=1.8, sat=1.05),
        'brick_dark': lambda: T('kit_brick_dark', 'brick_4', tile=2.2, bright=0.85),
        'sandstone': lambda: T('kit_sandstone', 'large_sandstone_blocks', tile=2.4, sat=0.95),
        'render': plaster('render', (0.93, 0.88, 0.76)), 'render_sand': plaster('render_sand', (0.94, 0.84, 0.66)),
        'render_grey': plaster('render_grey', (0.84, 0.84, 0.82)), 'render_white': plaster('render_white', (0.93, 0.93, 0.9)),
        'planks_cream': lambda: T('kit_planks_cream', 'brown_planks_05', tile=2.0, tint=(0.9, 0.86, 0.72), tint_amt=0.85),
        'stone': lambda: P('kit_stone', (0.86, 0.8, 0.66), rough=0.85, bump=0.35, bump_scale=60, var=0.05),
        'concrete': lambda: T('kit_concrete', 'concrete_pavement', tile=2.0, bright=1.1),
        'cobbles': lambda: T('kit_cobbles', 'cobblestone_floor_08', tile=2.2),
        'asphalt': lambda: T('kit_asphalt', 'clean_asphalt', tile=4.0, bright=0.9),
        'pavement': lambda: T('kit_pavement', 'concrete_pavement', tile=3.0),
        'grass': lambda: T('kit_grass', 'leafy_grass', tile=3.5, tint=(0.22, 0.44, 0.12), tint_amt=0.8, rough=1.0),
        'dirt': lambda: T('kit_dirt', 'dirt', tile=2.5),
        'roof_tiles': lambda: T('kit_roof_tiles', 'clay_roof_tiles', tile=2.0),
        'slate': lambda: P('kit_slate', (0.24, 0.26, 0.3), rough=0.7, bump=0.4, bump_scale=30),
        'zinc': lambda: P('kit_zinc', (0.42, 0.46, 0.5), rough=0.5, metal=0.4),
        'planks': lambda: T('kit_planks', 'brown_planks_05', tile=2.0),
        'barn_red': lambda: T('kit_barn_red', 'brown_planks_05', tile=2.0, tint=(0.62, 0.14, 0.1), tint_amt=0.8),
        'canvas': lambda: P('kit_canvas', (0.6, 0.56, 0.42), rough=0.95, bump=0.3, bump_scale=120),
        'olive': lambda: P('kit_olive', (0.29, 0.33, 0.2), rough=0.6, var=0.06),
        'sandbag': lambda: P('kit_sandbag', (0.66, 0.58, 0.42), rough=0.95, bump=0.5, bump_scale=60),
        'wheat': lambda: P('kit_wheat', (0.86, 0.68, 0.3), rough=0.9, var=0.15, var_scale=4, bump=0.6, bump_scale=30),
        'hay': lambda: P('kit_hay', (0.84, 0.7, 0.36), rough=0.95, bump=0.8, bump_scale=40, var=0.1),
        'hill': lambda: P('kit_hill', (0.3, 0.5, 0.2), rough=1.0, var=0.12, var_scale=0.05),
        'leaves': lambda: P('kit_leaves', (0.18, 0.42, 0.12), rough=0.75, var=0.25, var_scale=1.5, bump=0.8, bump_scale=10, sheen=0.4),
        'leaves2': lambda: P('kit_leaves2', (0.26, 0.5, 0.14), rough=0.75, var=0.25, var_scale=1.5, bump=0.8, bump_scale=10, sheen=0.4),
        'bark': lambda: T('kit_bark', 'oak_wood_planks', tile=0.8, bright=0.5, sat=0.7, rot=90),
        'water': lambda: P('kit_water', (0.3, 0.5, 0.62), rough=0.04, coat=1.0, var=0.0),
        'rubber': lambda: P('kit_rubber', (0.05, 0.05, 0.05), rough=0.7),
        'car_black': car('car_black', (0.04, 0.04, 0.05)), 'car_maroon': car('car_maroon', (0.36, 0.06, 0.07)),
        'car_green': car('car_green', (0.1, 0.26, 0.16)), 'car_navy': car('car_navy', (0.08, 0.12, 0.28)),
        'car_cream': car('car_cream', (0.9, 0.85, 0.7)), 'car_red': car('car_red', (0.7, 0.08, 0.07)),
        'car_teal': car('car_teal', (0.2, 0.6, 0.6)), 'car_pink': car('car_pink', (0.92, 0.6, 0.62)),
        'car_white': car('car_white', (0.92, 0.92, 0.9)), 'car_silver': car('car_silver', (0.6, 0.62, 0.64)),
        'car_blue': car('car_blue', (0.12, 0.3, 0.62)),
        'awning_red': awn('awning_red', (0.66, 0.14, 0.12)), 'awning_green': awn('awning_green', (0.12, 0.36, 0.22)),
        'awning_blue': awn('awning_blue', (0.14, 0.24, 0.5)), 'awning_cream': awn('awning_cream', (0.9, 0.84, 0.66)),
        'booth_red': lambda: P('kit_booth_red', (0.72, 0.08, 0.07), rough=0.3, coat=0.6),
        'column_green': lambda: P('kit_column_green', (0.13, 0.3, 0.22), rough=0.45, coat=0.3),
        'door_red': lambda: P('kit_door_red', (0.5, 0.08, 0.07), rough=0.35, coat=0.5),
        'door_blue': lambda: P('kit_door_blue', (0.1, 0.18, 0.36), rough=0.35, coat=0.5),
        'door_black': lambda: P('kit_door_black', (0.05, 0.05, 0.06), rough=0.3, coat=0.6),
        'door_green': lambda: P('kit_door_green', (0.1, 0.28, 0.18), rough=0.35, coat=0.5),
    }


# ================================================================= geometry helpers
def seg(a, b):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    return L, u, math.degrees(math.atan2(u[1], u[0]))


def on_wall(a, u, nrm, s, z, o=0.0):
    """The point s along the wall line from a, at height z, o out along the wall's normal nrm."""
    return (a[0] + u[0] * s + nrm[0] * o, a[1] + u[1] * s + nrm[1] * o, z)


def wall(p, a, b, z0, z1, th, mat, holes=(), prop=None):
    """A straight wall from a to b (place coordinates) between heights z0 and z1, th thick, with rectangular holes
    (s0, s1, h0, h1): s along the wall from a, h heights. Solid pieces between the holes' edges (like the school's)."""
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
                spans += [(run[0], run[1], q0, q1) for (q0, q1) in run[2]]
            run = [s0, s1, pieces]
    if run is not None:
        spans += [(run[0], run[1], q0, q1) for (q0, q1) in run[2]]
    for (s0, s1, zz0, zz1) in spans:
        if s1 - s0 < 1e-3 or zz1 - zz0 < 1e-3:
            continue
        sm = (s0 + s1) / 2
        p.box((a[0] + u[0] * sm, a[1] + u[1] * sm, (zz0 + zz1) / 2), (s1 - s0, th, zz1 - zz0), mat, rot=rot, prop=prop)


def window(p, a, b, nrm, s0, s1, z0, z1, th, cols, rows, frame, glass, og=0.0, back=None, sill=None, lintel=None):
    """Glass and a framed grid of panes in the hole s0..s1, z0..z1 of the wall a..b (th thick, nrm its outer side), the
    glass og out from the wall's centre line; a stone sill and lintel outside (materials, or None); a room card behind
    it (a material, or None) for buildings seen from outside."""
    L, u, rot = seg(a, b)
    w, h = s1 - s0, z1 - z0
    sm = (s0 + s1) / 2
    p.box(on_wall(a, u, nrm, sm, z0 + h / 2, og), (w - 0.02, 0.012, h - 0.02), glass, rot=rot)
    f = 0.06
    for z in (z0 + 0.004 + f / 2, z1 - 0.004 - f / 2):
        p.box(on_wall(a, u, nrm, sm, z, og), (w - 0.008, 0.08, f), frame, rot=rot)
    for s in (s0 + 0.004 + f / 2, s1 - 0.004 - f / 2):
        p.box(on_wall(a, u, nrm, s, z0 + h / 2, og), (f, 0.08, h - 0.008), frame, rot=rot)
    for i in range(1, cols):
        p.box(on_wall(a, u, nrm, s0 + w * i / cols, z0 + h / 2, og), (0.03, 0.055, h - 0.09), frame, rot=rot)
    for j in range(1, rows):
        p.box(on_wall(a, u, nrm, sm, z0 + h * j / rows, og), (w - 0.09, 0.055, 0.03), frame, rot=rot)
    if sill is not None:
        p.box(on_wall(a, u, nrm, sm, z0 - 0.04, th / 2 + 0.04), (w + 0.2, 0.16, 0.1), sill, rot=rot)
    if lintel is not None:
        p.box(on_wall(a, u, nrm, sm, z1 + 0.14, th / 2 + 0.02), (w + 0.26, 0.1, 0.3), lintel, rot=rot)
    if back is not None:
        p.card(on_wall(a, u, nrm, sm, z0 + h / 2, -th / 2 - 0.3), (nrm[0], nrm[1], 0), w + 0.4, h + 0.4, back)


def face_to(x, y, tx, ty):
    """The turn (degrees) that makes a prop built facing +y face the point (tx, ty)."""
    return math.degrees(math.atan2(ty - y, tx - x)) - 90.0


# ================================================================= a place
class Place:
    """One place: its collection, its geometry (P, inked) and flat ground (G, not inked), lights, marks and cameras.
    Its coordinates are local: x, y around its centre, z from its floor (level, for a room upstairs)."""

    def __init__(self, kit, name, kind, era, level=0.0):
        self.kit, self.name, self.kind, self.era, self.E = kit, name, kind, era, ERAS[era]
        self.ox, self.oz = SPACING * len(kit.places), level
        kit.places[name] = dict(kind=kind, era=era, origin=[self.ox, 0.0, level], inside=kind == 'room')
        self.coll = K.collection(name)
        self.P, self.G = K.Prop(name), K.Prop(name + '_ground')

    def w(self, x, y, z=0.0):
        return (self.ox + x, y, self.oz + z)

    def box(self, c, s, mat, rot=0.0, taper=None, prop=None):
        (prop or self.P).box(self.w(*c), s, mat, rot, taper)

    def ground(self, c, s, mat):   # flat ground at world height (whatever the place's level), not inked
        self.G.box((self.ox + c[0], c[1], c[2]), s, mat)

    def cyl(self, c, r, h, mat, axis='z', n=20, r2=None):
        self.P.cyl(self.w(*c), r, h, mat, axis, n, r2)

    def beam(self, a, b, wd, ht, mat):
        self.P.beam(self.w(*a), self.w(*b), wd, ht, mat)

    def card(self, c, nrm, wd, ht, mat):
        self.P.card(self.w(*c), nrm, wd, ht, mat)

    def put(self, me, x, y, z=0.0, rot=0.0, scale=(1, 1, 1)):
        return K.place(me, self.coll, self.w(x, y, z), rot, scale=scale)

    def point(self, nm, x, y, z, col=(1.0, 0.85, 0.65), base=None, street=None, radius=0.08):
        lt = K.point_light(self.coll, f'{self.name}_{nm}', self.w(x, y, z), 0.0, col, radius=radius)
        if base is not None:
            lt['base'] = base
            lt.data.energy = base * 2.0
        if street is not None:
            lt['street'] = street
            lt.data.use_shadow = False   # a street full of lamps would overflow EEVEE's shadow memory at night
        return lt

    def area(self, nm, x, y, z, size, col=(1.0, 0.95, 0.88), base=1.0, size_y=None, shadow=False):
        lt = K.area_light(self.coll, f'{self.name}_{nm}', self.w(x, y, z), base * 2.0, size, col, size_y=size_y, shadow=shadow)
        lt['base'] = base
        return lt

    def mark(self, nm, x, y, z=0.0, facing=0.0, sit=False):
        self.kit.marks.setdefault(self.name, {})[nm] = dict(at=[round(v, 3) for v in self.w(x, y, z)], facing=round(facing, 1), sit=sit)

    def cam(self, nm, pos, tgt, lens=24):
        self.kit.cams.setdefault(self.name, {})[nm] = dict(pos=[round(v, 3) for v in self.w(*pos)], tgt=[round(v, 3) for v in self.w(*tgt)],
                                                           lens=lens)

    def finish(self):
        self.P.build(self.coll, bevel=0.008)
        g = K.collection(self.name + '_ground', parent=self.kit.nl)
        self.G.build(g, bevel=0.0)


class Frame:
    """A room's furniture frame: v runs from the door's wall toward the wall opposite it (the back), u to the right when
    facing the back. U and V are the half-width and half-depth in that frame. It keeps track of the windows, the door
    and the furniture along each wall (back, front, left, right), so pieces only go where they fit."""
    TURN = {'S': 0.0, 'N': 180.0, 'W': -90.0, 'E': 90.0}

    def __init__(self, kit, p, w, d, h, door_side):
        self.kit, self.p, self.h = kit, p, h
        self.rot = self.TURN[door_side]
        r = math.radians(self.rot)
        self.c, self.s = round(math.cos(r), 9), round(math.sin(r), 9)
        self.U, self.V = (w / 2, d / 2) if door_side in 'NS' else (d / 2, w / 2)
        self.used = {'back': [], 'front': [], 'left': [], 'right': []}

    def xy(self, u, v):
        return (u * self.c - v * self.s, u * self.s + v * self.c)

    def uv(self, x, y):
        return (x * self.c + y * self.s, -x * self.s + y * self.c)

    def wall_of(self, side):
        nx, ny = {'N': (0, 1), 'S': (0, -1), 'E': (1, 0), 'W': (-1, 0)}[side]
        nu, nv = self.uv(nx, ny)
        return 'back' if nv > 0.5 else 'front' if nv < -0.5 else 'right' if nu > 0.5 else 'left'

    def along(self, wall, u, v):
        return u if wall in ('back', 'front') else v

    def note(self, side, x, y, half, kind):
        wl = self.wall_of(side)
        u, v = self.uv(x, y)
        a = self.along(wl, u, v)
        self.used[wl].append((a - half, a + half, kind))

    def free(self, wall, c, half, tall=True, over=False):
        lim = self.U if wall in ('back', 'front') else self.V
        if abs(c) + half > lim + 1e-6:
            return False
        for (a, b, kind) in self.used[wall]:
            if over and kind == 'furniture':
                continue
            if (kind != 'window' or tall) and a - 0.08 < c + half and b + 0.08 > c - half:
                return False
        return True

    def at_wall(self, wall, c):
        return {'back': (c, self.V, 180.0), 'front': (c, -self.V, 0.0), 'left': (-self.U, c, -90.0), 'right': (self.U, c, 90.0)}[wall]

    def inward(self, wall):
        return {'back': (0, -1), 'front': (0, 1), 'left': (1, 0), 'right': (-1, 0)}[wall]

    def hug(self, me, walls, cands, half, tall=True, z=0.0):
        """Puts a wall piece (built with its back at y=0, facing +y) against the first wall and spot where it fits.
        Returns (wall, c) or None."""
        for wl in walls:
            for c in cands:
                if self.free(wl, c, half, tall):
                    u, v, r = self.at_wall(wl, c)
                    self.put(me, u, v, z, r)
                    self.used[wl].append((c - half, c + half, 'furniture'))
                    return wl, c
        return None

    def off(self, wall, c, d, z=0.0):
        """The frame point d metres into the room from spot c on a wall."""
        u, v, _ = self.at_wall(wall, c)
        iu, iv = self.inward(wall)
        return (u + iu * d, v + iv * d, z)

    def put(self, me, u, v, z=0.0, rot=0.0, scale=(1, 1, 1)):
        x, y = self.xy(u, v)
        return self.p.put(me, x, y, z, self.rot + rot, scale)

    def box(self, u, v, z, su, sv, sz, mat):
        x, y = self.xy(u, v)
        self.p.box((x, y, z), (su, sv, sz), mat, rot=self.rot)

    def card_on(self, wall, c, z, wd, ht, mat, frame=None, tall=True, over=False):
        if not self.free(wall, c, wd / 2, tall, over):
            return False
        u, v, _ = self.at_wall(wall, c)
        iu, iv = self.inward(wall)
        nx, ny = self.xy(iu, iv)
        if frame is not None:
            x, y = self.xy(u + iu * 0.01, v + iv * 0.01)
            self.p.box((x, y, z), (wd + 0.08, 0.02, ht + 0.08), frame, rot=self.rot + {'back': 0, 'front': 0, 'left': 90, 'right': 90}[wall])
        x, y = self.xy(u + iu * 0.024, v + iv * 0.024)
        self.p.card((x, y, z), (nx, ny, 0), wd, ht, mat)
        return True

    def point(self, nm, u, v, z, **kw):
        x, y = self.xy(u, v)
        return self.p.point(nm, x, y, z, **kw)

    def mark(self, nm, u, v, z=0.0, facing=0.0, sit=False):
        x, y = self.xy(u, v)
        self.p.mark(nm, x, y, z, self.rot + facing, sit)

    def cam(self, nm, pos, tgt, lens=24):
        a, b = self.xy(pos[0], pos[1]), self.xy(tgt[0], tgt[1])
        self.p.cam(nm, (a[0], a[1], pos[2]), (b[0], b[1], tgt[2]), lens)


# ================================================================= the kit
class Kit:
    def __init__(self, seed=7, art=ART):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        K.setup_render(self.scene)
        K.sky(self.scene, os.path.join(K.TEX, 'kloofendal_48d_partly_cloudy_puresky_2k.hdr'), strength=0.75, rot=140)
        K.use_ink()
        self.art_dir, self.rng = art, random.Random(seed)
        self.marks, self.cams, self.places = {}, {}, {}
        self.nl = K.no_lines(self.scene)
        K.sun(self.nl, 'sun', (-0.5, 0.72, -0.42), energy=8.5)
        self._table, self._mats, self._props, self._art = _mats(), {}, {}, {}

    def m(self, key):
        if key not in self._mats:
            self._mats[key] = self._table[key]()
        return self._mats[key]

    def art(self, name, emit=0.0, rough=0.55, alpha=False):
        key = (name, emit, alpha)
        if key not in self._art:
            p = os.path.join(self.art_dir, name + '.png')
            if not os.path.exists(p):
                p = os.path.join(SHARED_ART, name + '.png')
            self._art[key] = K.image_mat('kit_' + name + ('_glow' if emit else ''), p, rough=rough, emit=emit, alpha=alpha)
        return self._art[key]

    def prop(self, kind, *args):
        key = (kind,) + tuple(args)
        if key not in self._props:
            self._props[key] = getattr(self, '_p_' + kind)(*args)
        return self._props[key]

    def save(self, path):
        for name, info in self.places.items():   # every room camera must stand inside its room, clear of the walls
            if info['kind'] != 'room':
                continue
            w, d, h = info['size']
            ox, _, oz = info['origin']
            for cn, c in self.cams.get(name, {}).items():
                x, y, z = c['pos'][0] - ox, c['pos'][1], c['pos'][2] - oz
                if abs(x) > w / 2 - 0.3 or abs(y) > d / 2 - 0.3 or not 0.3 < z < h - 0.2:
                    print(f'CAMERA OUTSIDE: {name}/{cn} at {x:.2f}, {y:.2f}, {z:.2f} (room {w} x {d} x {h})')
        K.time_of_day(self.scene, 'morning')
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path))
        info = dict(places=self.places, marks=self.marks, cams=self.cams)
        json.dump(info, open(os.path.splitext(os.path.abspath(path))[0] + '_marks.json', 'w'), indent=1)
        print('saved', path, 'places', len(self.places), 'objects', len(bpy.data.objects))

    # ------------------------------------------------------------- small shared pieces
    def _p_ball(self, mat):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0)
        ob = bpy.context.object
        r = random.Random(3)
        if mat in ('leaves', 'leaves2'):
            for v in ob.data.vertices:
                v.co *= 1 + r.uniform(-0.08, 0.08)
        ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
        ob.data.materials.append(self.m(mat))
        me = ob.data
        bpy.data.objects.remove(ob)
        return me

    def _p_trunk(self, h):
        P = K.Prop('trunk')
        P.cyl((0, 0, h * 0.25), 0.18 * h / 7, h * 0.5, self.m('bark'), n=12, r2=0.12 * h / 7)
        r = random.Random(1)
        for i in range(4):
            a = r.uniform(0, 6.28)
            P.cyl((math.cos(a) * 0.4, math.sin(a) * 0.4, h * 0.52), 0.06, 1.2, self.m('bark'), n=8, r2=0.03)
        return P.mesh(bevel=0.01)

    def tree(self, p, x, y, h=7.0, seed=0, poplar=False):
        r = random.Random(seed)
        p.put(self.prop('trunk', 7.0), x, y, 0.0, r.uniform(0, 360), scale=(h / 7.0,) * 3)
        n = 5 if poplar else 7
        for i in range(n):
            if poplar:
                z = h * (0.45 + 0.1 * i)
                s = h * (0.13 - 0.012 * i)
                p.put(self.prop('ball', 'leaves2' if i % 2 else 'leaves'), x + r.uniform(-0.2, 0.2), y + r.uniform(-0.2, 0.2), z, 0,
                      scale=(s, s, s * 1.5))
            else:
                a, rr = r.uniform(0, 6.28), r.uniform(0.0, 1.3) * h / 7
                z = h * 0.62 + r.uniform(-0.6, 1.2)
                s = r.uniform(1.3, 2.0) * (h / 6.5)
                p.put(self.prop('ball', 'leaves2' if i % 2 else 'leaves'), x + math.cos(a) * rr, y + math.sin(a) * rr, z, r.uniform(0, 360),
                      scale=(s, s, s * 0.85))

    # ------------------------------------------------------------- furniture (free-standing ones are centred; wall pieces
    # have their back at y=0; everything faces +y)
    def _p_desk(self, style):
        """A desk; whoever sits at it is on its -y side, facing +y."""
        m = self.m
        P = K.Prop(f'desk_{style}')
        if style == 'writing':
            wd = m('dark_wood')
            P.box((0, 0, 0.745), (1.3, 0.66, 0.04), wd)
            P.box((0, 0.02, 0.655), (1.16, 0.56, 0.14), wd)
            for (x, y) in ((-0.6, -0.28), (0.6, -0.28), (-0.6, 0.28), (0.6, 0.28)):
                P.cyl((x, y, 0.3175), 0.032, 0.635, wd, n=10, r2=0.022)
            P.box((0, 0.25, 0.885), (1.22, 0.14, 0.24), wd)
            P.box((0, -0.302, 0.655), (0.36, 0.012, 0.03), m('brass'))
        elif style in ('pedestal', 'pedestal_metal'):
            wd = m('dark_wood') if style == 'pedestal' else m('green_metal')
            P.box((0, 0, 0.745), (1.6, 0.8, 0.05), wd)
            for x in (-0.57, 0.57):
                P.box((x, 0.0, 0.36), (0.42, 0.72, 0.72), wd)
                for k in range(3):
                    z = 0.15 + k * 0.22
                    P.box((x, -0.364, z + 0.06), (0.36, 0.012, 0.18), wd)
                    P.box((x, -0.372, z + 0.1), (0.12, 0.012, 0.02), m('brass'))
            P.box((0, 0.34, 0.45), (0.72, 0.03, 0.55), wd)
        elif style == 'teak':
            wd = m('teak')
            P.box((0, 0, 0.74), (1.5, 0.72, 0.035), wd)
            P.box((0.5, 0.0, 0.6), (0.42, 0.66, 0.24), wd)
            for (x, y) in ((-0.68, -0.3), (-0.68, 0.3), (0.68, -0.3), (0.68, 0.3)):
                P.beam((x * 0.94, y * 0.9, 0.72), (x, y, 0.0), 0.035, 0.035, wd)
        else:
            P.box((0, 0, 0.745), (1.6, 0.8, 0.03), m('white'))
            for x in (-0.76, 0.76):
                for y in (-0.34, 0.34):
                    P.box((x, y, 0.365), (0.04, 0.04, 0.73), m('steel'))
                P.box((x, 0, 0.7), (0.04, 0.7, 0.04), m('steel'))
        return P.mesh(bevel=0.006)

    def _p_chair(self, style, col):
        """A chair; its sitter faces +y (the back is at -y)."""
        m = self.m
        P = K.Prop(f'chair_{style}_{col}')
        if style == 'wood':
            wd = m(col)
            P.box((0, 0, 0.455), (0.44, 0.42, 0.05), wd)
            for (x, y) in ((-0.19, 0.18), (0.19, 0.18), (-0.19, -0.18), (0.19, -0.18)):
                P.box((x, y, 0.215), (0.04, 0.04, 0.43), wd)
            for x in (-0.19, 0.19):
                P.box((x, -0.19, 0.72), (0.045, 0.04, 0.5), wd)
            P.box((0, -0.19, 0.94), (0.44, 0.045, 0.08), wd)
            for x in (-0.09, 0.0, 0.09):
                P.box((x, -0.19, 0.7), (0.025, 0.025, 0.4), wd)
        elif style == 'office':
            fab = m('fab_grey') if col != 'fab_orange' else m('fab_orange')
            P.box((0, 0.02, 0.47), (0.46, 0.44, 0.07), fab)
            P.box((0, -0.21, 0.78), (0.42, 0.06, 0.5), fab)
            P.box((0, -0.19, 0.55), (0.06, 0.04, 0.2), m('iron'))
            P.cyl((0, 0, 0.27), 0.03, 0.34, m('steel'), n=10)
            for i in range(5):
                a = i * 2 * math.pi / 5
                P.beam((0, 0, 0.1), (0.28 * math.cos(a), 0.28 * math.sin(a), 0.05), 0.04, 0.03, m('iron'))
                P.cyl((0.28 * math.cos(a), 0.28 * math.sin(a), 0.03), 0.025, 0.05, m('black'), n=8)
        elif style == 'shell':
            sh = m(col) if col in ('white', 'fab_orange', 'fab_teal') else m('fab_orange')
            P.box((0, 0.02, 0.45), (0.46, 0.44, 0.05), sh)
            P.beam((0, -0.2, 0.47), (0, -0.25, 0.85), 0.46, 0.05, sh)
            for (x, y) in ((-0.18, 0.16), (0.18, 0.16), (-0.18, -0.16), (0.18, -0.16)):
                P.beam((x * 0.8, y * 0.8, 0.43), (x, y, 0.0), 0.02, 0.02, m('steel'))
        else:   # school: a steel tube frame, a wooden seat and back
            P.box((0, 0, 0.44), (0.4, 0.38, 0.03), m('oak'))
            P.box((0, -0.18, 0.72), (0.4, 0.03, 0.2), m('oak'))
            for (x, y) in ((-0.17, 0.16), (0.17, 0.16), (-0.17, -0.16), (0.17, -0.16)):
                P.box((x, y, 0.21), (0.025, 0.025, 0.42), m('steel'))
            for x in (-0.17, 0.17):
                P.box((x, -0.17, 0.6), (0.025, 0.025, 0.36), m('steel'))
        return P.mesh(bevel=0.005)

    def _p_armchair(self, style, fab):
        """An armchair against nothing; its sitter faces +y."""
        m = self.m
        P = K.Prop(f'armchair_{style}_{fab}')
        f = m(fab)
        if style == 'modern':
            P.box((0, 0.0, 0.22), (0.86, 0.82, 0.3), f)
            P.box((0, 0.04, 0.42), (0.6, 0.7, 0.1), f)
            P.box((0, -0.34, 0.6), (0.86, 0.14, 0.5), f)
            for x in (-0.37, 0.37):
                P.box((x, 0.0, 0.5), (0.12, 0.82, 0.26), f)
            for (x, y) in ((-0.36, 0.34), (0.36, 0.34), (-0.36, -0.34), (0.36, -0.34)):
                P.box((x, y, 0.035), (0.05, 0.05, 0.07), m('black'))
        else:
            leg = m('dark_wood') if style == 'old' else m('teak')
            lift = 0.12 if style == 'old' else 0.2
            P.box((0, 0.02, lift + 0.15), (0.86, 0.8, 0.3), f)
            P.box((0, 0.06, lift + 0.34), (0.6, 0.66, 0.1), f)
            P.box((0, -0.32, lift + 0.55), (0.86, 0.16, 0.75 if style == 'old' else 0.5), f)
            for x in (-0.36, 0.36):
                P.box((x, 0.02, lift + 0.42), (0.14, 0.8, 0.26 if style == 'old' else 0.18), f)
            for (x, y) in ((-0.36, 0.34), (0.36, 0.34), (-0.36, -0.34), (0.36, -0.34)):
                P.cyl((x, y, lift / 2), 0.03, lift, leg, n=8, r2=0.02)
        return P.mesh(bevel=0.03)

    def _p_sofa(self, style, fab):
        """A three-seat sofa, its back against a wall (back at y=0), facing +y."""
        m = self.m
        P = K.Prop(f'sofa_{style}_{fab}')
        f = m(fab)
        lift = 0.07 if style == 'modern' else (0.12 if style == 'old' else 0.2)
        P.box((0, 0.46, lift + 0.15), (2.0, 0.76, 0.3), f)
        for i in range(3):
            P.box((-0.6 + 0.6 * i, 0.5, lift + 0.35), (0.58, 0.64, 0.1), f)
        P.box((0, 0.1, lift + 0.5), (2.0, 0.2, 0.7 if style != 'mid' else 0.5), f)
        for x in (-0.94, 0.94):
            P.box((x, 0.46, lift + 0.4), (0.14, 0.76, 0.24), f)
        leg = m('black') if style == 'modern' else (m('dark_wood') if style == 'old' else m('teak'))
        for (x, y) in ((-0.92, 0.8), (0.92, 0.8), (-0.92, 0.12), (0.92, 0.12)):
            P.cyl((x, y, lift / 2), 0.03, lift, leg, n=8, r2=0.02)
        return P.mesh(bevel=0.03)

    def _p_table(self, kind, wood):
        m = self.m
        P = K.Prop(f'table_{kind}_{wood}')
        wd = m(wood)
        if kind == 'side':
            P.cyl((0, 0, 0.6), 0.28, 0.03, wd, n=24)
            P.cyl((0, 0, 0.3), 0.035, 0.58, wd, n=10)
            P.cyl((0, 0, 0.02), 0.2, 0.04, wd, n=20)
            return P.mesh(bevel=0.005)
        lx, ly, h = {'dining': (1.6, 0.9, 0.76), 'coffee': (1.1, 0.6, 0.42), 'kitchen': (1.2, 0.8, 0.76), 'field': (1.6, 0.8, 0.74)}[kind]
        P.box((0, 0, h - 0.02), (lx, ly, 0.04), wd)
        for (x, y) in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            P.box((x * (lx / 2 - 0.07), y * (ly / 2 - 0.07), (h - 0.04) / 2), (0.05, 0.05, h - 0.04), wd)
        if kind != 'coffee':
            P.box((0, 0, h - 0.1), (lx - 0.18, ly - 0.18, 0.08), wd)
        return P.mesh(bevel=0.006)

    def _p_bookcase(self, wood, seed=0):
        """A bookcase 1 m wide, 2 m tall, 0.35 m deep, back at y=0, full of painted spines."""
        m = self.m
        P = K.Prop(f'bookcase_{wood}')
        wd = m(wood)
        P.box((0, 0.015, 1.0), (1.0, 0.03, 2.0), wd)
        for x in (-0.48, 0.48):
            P.box((x, 0.175, 1.0), (0.04, 0.35, 2.0), wd)
        P.box((0, 0.18, 1.98), (1.04, 0.37, 0.04), wd)
        r = random.Random(seed)
        for k in range(5):
            z = 0.06 + k * 0.38
            P.box((0, 0.175, z), (0.92, 0.33, 0.03), wd)
            P.card((0, 0.24, z + 0.17), (0, 1, 0), 0.9, 0.32, self.art(f'spines{r.randrange(4)}'))
        return P.mesh(bevel=0.005)

    def _p_filing(self, style):
        m = self.m
        P = K.Prop(f'filing_{style}')
        c = {'oak': m('mid_wood'), 'metal': m('green_metal'), 'steel': m('steel')}[style]
        P.box((0, 0.33, 0.66), (0.5, 0.65, 1.32), c)
        for k in range(4):
            z = 0.18 + k * 0.32
            P.box((0, 0.66, z), (0.44, 0.012, 0.28), c)
            P.box((0, 0.67, z + 0.06), (0.14, 0.02, 0.025), m('brass') if style == 'oak' else m('chrome'))
        return P.mesh(bevel=0.005)

    def _p_coatrack(self):
        m = self.m
        P = K.Prop('coatrack')
        P.cyl((0, 0, 0.9), 0.025, 1.8, m('dark_wood'), n=10)
        for i in range(4):
            a = i * math.pi / 2
            P.beam((0, 0, 0.1), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.0), 0.03, 0.03, m('dark_wood'))
            P.beam((0, 0, 1.62), (0.18 * math.cos(a + 0.4), 0.18 * math.sin(a + 0.4), 1.72), 0.025, 0.025, m('brass'))
        P.cyl((0.12, 0.08, 1.45), 0.13, 0.5, m('fab_brown'), n=12, r2=0.18)    # a coat hanging on it
        P.cyl((-0.1, -0.1, 1.83), 0.14, 0.04, m('black'), n=16)                  # and a hat
        P.cyl((-0.1, -0.1, 1.9), 0.09, 0.12, m('black'), n=16)
        return P.mesh(bevel=0.004)

    def _p_wardrobe(self, wood):
        m = self.m
        P = K.Prop(f'wardrobe_{wood}')
        wd = m(wood)
        P.box((0, 0.3, 1.0), (1.0, 0.6, 2.0), wd)
        P.box((0, 0.3, 2.04), (1.08, 0.66, 0.08), wd)
        for x in (-0.25, 0.25):
            P.box((x, 0.605, 1.05), (0.46, 0.012, 1.75), wd)
            P.box((x * 0.25, 0.62, 1.1), (0.02, 0.025, 0.2), m('brass'))
        return P.mesh(bevel=0.006)

    def _p_dresser(self, wood):
        m = self.m
        P = K.Prop(f'dresser_{wood}')
        wd = m(wood)
        P.box((0, 0.25, 0.42), (1.1, 0.5, 0.84), wd)
        for k in range(3):
            z = 0.16 + k * 0.25
            P.box((0, 0.505, z + 0.04), (1.0, 0.012, 0.2), wd)
            for x in (-0.25, 0.25):
                P.box((x, 0.515, z + 0.06), (0.1, 0.02, 0.02), m('brass'))
        P.box((0, 0.04, 1.3), (0.8, 0.04, 0.9), wd)
        P.box((0, 0.065, 1.3), (0.7, 0.012, 0.8), m('mirror'))
        return P.mesh(bevel=0.005)

    def _p_sideboard(self, wood):
        m = self.m
        P = K.Prop(f'sideboard_{wood}')
        wd = m(wood)
        P.box((0, 0.23, 0.42), (1.4, 0.46, 0.7), wd)
        P.box((0, 0.23, 0.8), (1.46, 0.5, 0.04), wd)
        for x in (-0.35, 0.35):
            P.box((x, 0.465, 0.42), (0.64, 0.012, 0.6), wd)
            P.box((x * 0.2, 0.475, 0.5), (0.02, 0.02, 0.14), m('brass'))
        for (x, y) in ((-0.65, 0.05), (0.65, 0.05), (-0.65, 0.42), (0.65, 0.42)):
            P.box((x, y, 0.035), (0.05, 0.05, 0.07), wd)
        return P.mesh(bevel=0.005)

    def _p_bed(self, style, fab):
        """A double bed, its head against a wall (y=0), reaching 2.1 m into the room."""
        m = self.m
        P = K.Prop(f'bed_{style}_{fab}')
        W = 1.45
        frame = m('iron') if style == 'iron' else m('mid_wood')
        P.box((0, 1.05, 0.25), (W, 2.0, 0.2), frame)
        P.box((0, 1.05, 0.46), (W - 0.06, 1.96, 0.22), m('pillow'))
        P.box((0, 1.3, 0.6), (W + 0.04, 1.5, 0.08), m(fab))
        for x in (-0.36, 0.36):
            P.box((x, 0.3, 0.64), (0.6, 0.36, 0.14), m('pillow'))
        if style == 'iron':
            for (y, hgt) in ((0.04, 1.25), (2.06, 0.95)):
                for x in (-W / 2, W / 2):
                    P.cyl((x, y, hgt / 2), 0.03, hgt, frame, n=10)
                    P.cyl((x, y, hgt + 0.03), 0.045, 0.06, m('brass'), n=10)
                P.box((0, y, hgt - 0.04), (W, 0.03, 0.04), frame)
                P.box((0, y, 0.42), (W, 0.03, 0.04), frame)
                for k in range(1, 8):
                    P.cyl((-W / 2 + W * k / 8, y, (hgt + 0.42) / 2), 0.012, hgt - 0.46, frame, n=6)
        else:
            P.box((0, 0.03, 0.55), (W + 0.1, 0.06, 1.1), frame)
            P.box((0, 2.07, 0.3), (W + 0.06, 0.05, 0.6), frame)
        return P.mesh(bevel=0.008)

    def _p_nightstand(self, wood):
        m = self.m
        P = K.Prop(f'nightstand_{wood}')
        P.box((0, 0.2, 0.28), (0.45, 0.4, 0.56), m(wood))
        P.box((0, 0.405, 0.42), (0.38, 0.012, 0.14), m(wood))
        P.cyl((0, 0.42, 0.42), 0.015, 0.03, m('brass'), axis='y', n=8)
        return P.mesh(bevel=0.005)

    def _p_fireplace(self, style):
        """A fireplace against a wall (back at y=0): a surround, a mantel shelf, a black firebox with logs and a fire."""
        m = self.m
        P = K.Prop(f'fireplace_{style}')
        s = {'stone': m('stone'), 'wood': m('dark_wood'), 'brick': m('brick')}[style]
        for x in (-0.6, 0.6):
            P.box((x, 0.17, 0.55), (0.4, 0.34, 1.1), s)
        P.box((0, 0.17, 1.0), (0.8, 0.34, 0.2), s)
        P.box((0, 0.2, 1.15), (1.75, 0.42, 0.08), s)
        P.box((0, 0.1, 0.45), (0.82, 0.2, 0.9), m('black'))
        P.box((0, 0.55, 0.03), (1.6, 0.5, 0.06), m('stone'))
        for (x, rot) in ((-0.12, 10), (0.12, -10)):
            P.cyl((x, 0.28, 0.13), 0.06, 0.55, m('dark_wood'), axis='x', n=8)
        P.cyl((0, 0.28, 0.26), 0.08, 0.2, m('flame'), n=8, r2=0.01)
        P.cyl((-0.14, 0.3, 0.23), 0.05, 0.14, m('flame'), n=8, r2=0.01)
        return P.mesh(bevel=0.01)

    def _p_tv(self, style):
        m = self.m
        P = K.Prop(f'tv_{style}')
        if style == 'crt':   # a wooden console with a curved screen
            P.box((0, 0.24, 0.5), (1.0, 0.46, 0.62), m('teak'))
            for (x, y) in ((-0.42, 0.06), (0.42, 0.06), (-0.42, 0.42), (0.42, 0.42)):
                P.beam((x * 0.9, y, 0.2), (x, y + 0.03, 0.0), 0.03, 0.03, m('teak'))
            P.box((-0.12, 0.475, 0.52), (0.56, 0.02, 0.44), m('screen'))
            for z in (0.62, 0.48):
                P.cyl((0.32, 0.485, z), 0.035, 0.03, m('brass'), axis='y', n=12)
            P.box((0.32, 0.474, 0.32), (0.22, 0.012, 0.12), m('fab_cream'))
        else:   # a flat TV on a low cabinet
            P.box((0, 0.22, 0.25), (1.7, 0.44, 0.5), m('white'))
            P.box((0, 0.2, 0.9), (1.3, 0.05, 0.75), m('black'))
            P.box((0, 0.227, 0.9), (1.24, 0.004, 0.69), m('screen'))
            P.box((0, 0.2, 0.55), (0.3, 0.2, 0.04), m('black'))
        return P.mesh(bevel=0.005)

    def _p_radio(self):
        m = self.m
        P = K.Prop('radio')
        P.box((0, 0, 0.15), (0.42, 0.22, 0.3), m('dark_wood'))
        P.cyl((0, 0, 0.3), 0.21, 0.22, m('dark_wood'), axis='y', n=24)
        P.box((0, 0.112, 0.2), (0.3, 0.008, 0.2), m('fab_cream'))
        for x in (-0.12, 0.12):
            P.cyl((x, 0.12, 0.06), 0.025, 0.02, m('brass'), axis='y', n=10)
        return P.mesh(bevel=0.004)

    def _p_stove(self, style):
        """A stove against a wall (back at y=0)."""
        m = self.m
        P = K.Prop(f'stove_{style}')
        if style == 'range':   # cast iron, with its pipe up to the ceiling
            P.box((0, 0.3, 0.42), (1.0, 0.6, 0.84), m('black'))
            P.box((0, 0.3, 0.86), (1.08, 0.66, 0.04), m('iron'))
            for x in (-0.25, 0.25):
                P.box((x, 0.605, 0.42), (0.38, 0.012, 0.4), m('iron'))
                P.box((x, 0.62, 0.55), (0.16, 0.02, 0.02), m('chrome'))
            P.box((0, 0.64, 0.75), (1.04, 0.02, 0.02), m('chrome'))
            P.cyl((0.3, 0.15, 1.9), 0.08, 2.1, m('black'), n=12)
        elif style == 'enamel':
            P.box((0, 0.32, 0.46), (0.8, 0.64, 0.92), m('enamel'))
            P.box((0, 0.645, 0.38), (0.6, 0.012, 0.42), m('enamel'))
            P.box((0, 0.66, 0.56), (0.4, 0.02, 0.025), m('chrome'))
            for (x, y) in ((-0.2, 0.2), (0.2, 0.2), (-0.2, 0.46), (0.2, 0.46)):
                P.cyl((x, y, 0.93), 0.09, 0.02, m('black'), n=16)
            P.box((0, 0.05, 1.1), (0.8, 0.1, 0.35), m('enamel'))
            for x in (-0.24, -0.08, 0.08, 0.24):
                P.cyl((x, 0.66, 0.78), 0.025, 0.03, m('black'), axis='y', n=10)
        else:
            P.box((0, 0.3, 0.45), (0.6, 0.6, 0.9), m('steel'))
            P.box((0, 0.3, 0.905), (0.62, 0.62, 0.012), m('black'))
            P.box((0, 0.605, 0.4), (0.52, 0.012, 0.5), m('glass_dark'))
            P.box((0, 0.62, 0.7), (0.4, 0.02, 0.025), m('steel'))
        return P.mesh(bevel=0.006)

    def _p_fridge(self, style):
        """A fridge (or an icebox) against a wall (back at y=0)."""
        m = self.m
        P = K.Prop(f'fridge_{style}')
        if style == 'icebox':
            P.box((0, 0.28, 0.7), (0.8, 0.56, 1.4), m('oak'))
            for z in (0.4, 1.05):
                P.box((0, 0.565, z), (0.7, 0.012, 0.5), m('oak'))
                P.box((0.27, 0.58, z), (0.03, 0.03, 0.12), m('brass'))
        elif style == 'round':
            P.box((0, 0.35, 0.8), (0.76, 0.7, 1.6), m('enamel'))
            P.box((0.3, 0.72, 1.05), (0.04, 0.05, 0.25), m('chrome'))
        else:
            P.box((0, 0.35, 0.92), (0.8, 0.7, 1.84), m('steel'))
            P.box((0, 0.705, 1.25), (0.78, 0.006, 0.012), m('black'))
            for z in (0.7, 1.45):
                P.box((0.32, 0.73, z), (0.03, 0.04, 0.4), m('chrome'))
        return P.mesh(bevel=0.05 if style == 'round' else 0.006)

    def _p_counter(self, length, style):
        """A kitchen counter with cupboards and a sink in the middle, against a wall (back at y=0)."""
        m = self.m
        P = K.Prop(f'counter_{length:.1f}_{style}')
        body = {'old': m('mid_wood'), 'mid': m('enamel'), 'modern': m('white')}[style]
        top = {'old': m('stone'), 'mid': m('teak'), 'modern': m('black')}[style]
        P.box((0, 0.29, 0.44), (length, 0.58, 0.88), body)
        P.box((0, 0.31, 0.9), (length + 0.02, 0.62, 0.04), top)
        n = max(2, int(length / 0.6))
        for i in range(n):
            x = -length / 2 + length * (i + 0.5) / n
            P.box((x, 0.585, 0.45), (length / n - 0.03, 0.012, 0.7), body)
            P.box((x + (length / n) * 0.3, 0.6, 0.65), (0.02, 0.02, 0.12), m('chrome'))
        P.box((0, 0.3, 0.87), (0.6, 0.42, 0.08), m('steel'))
        P.box((0, 0.3, 0.84), (0.54, 0.36, 0.06), m('black'))
        P.beam((0, 0.06, 0.92), (0, 0.06, 1.2), 0.03, 0.03, m('chrome'))
        P.beam((0, 0.06, 1.2), (0, 0.22, 1.16), 0.025, 0.025, m('chrome'))
        return P.mesh(bevel=0.005)

    def _p_student(self, style):
        """A pupil's desk with its seat; the pupil faces +y."""
        m = self.m
        P = K.Prop(f'student_{style}')
        if style == 'bench':   # an old double desk: a sloping top on a frame, the bench joined to it
            for x in (-0.55, 0.55):
                P.box((x, 0.0, 0.36), (0.06, 0.9, 0.06), m('dark_wood'))
                P.box((x, 0.2, 0.36), (0.06, 0.06, 0.72), m('dark_wood'))
                P.box((x, -0.3, 0.21), (0.06, 0.06, 0.42), m('dark_wood'))
            P.beam((-0.6, 0.06, 0.72), (0.6, 0.06, 0.72), 0.1, 0.03, m('dark_wood'))
            P.box((0, 0.22, 0.73), (1.25, 0.42, 0.035), m('dark_wood'))
            P.box((0, -0.3, 0.43), (1.2, 0.3, 0.04), m('dark_wood'))
            P.box((0, -0.43, 0.68), (1.2, 0.04, 0.3), m('dark_wood'))
        elif style == 'iron':
            P.box((0, 0.22, 0.73), (0.62, 0.45, 0.035), m('oak'))
            P.box((0, -0.3, 0.43), (0.42, 0.34, 0.035), m('oak'))
            P.box((0, -0.45, 0.68), (0.42, 0.03, 0.22), m('oak'))
            for x in (-0.28, 0.28):
                P.beam((x, 0.3, 0.71), (x, -0.4, 0.0), 0.04, 0.03, m('iron'))
                P.beam((x, -0.4, 0.72), (x, 0.3, 0.0), 0.04, 0.03, m('iron'))
        else:
            P.box((0, 0.22, 0.73), (0.7, 0.5, 0.03), m('oak'))
            for (x, y) in ((-0.32, 0.0), (0.32, 0.0), (-0.32, 0.44), (0.32, 0.44)):
                P.box((x, y, 0.36), (0.03, 0.03, 0.72), m('steel'))
            P.box((0, -0.3, 0.44), (0.42, 0.4, 0.03), m('fab_blue'))
            P.box((0, -0.48, 0.66), (0.42, 0.03, 0.3), m('fab_blue'))
            for (x, y) in ((-0.18, -0.14), (0.18, -0.14), (-0.18, -0.46), (0.18, -0.46)):
                P.box((x, y, 0.21), (0.025, 0.025, 0.42), m('steel'))
        return P.mesh(bevel=0.005)

    # ------------------------------------------------------------- lamps and lights
    def _p_lamp(self, style):
        """A table or desk lamp (its light is added where it stands); it faces +y."""
        m = self.m
        P = K.Prop(f'lamp_{style}')
        if style == 'candle':
            P.cyl((0, 0, 0.01), 0.07, 0.02, m('brass'), n=16)
            P.cyl((0, 0, 0.1), 0.015, 0.18, m('brass'), n=8)
            P.cyl((0, 0, 0.2), 0.035, 0.03, m('brass'), n=12)
            P.cyl((0, 0, 0.3), 0.018, 0.18, m('wax'), n=10)
            P.cyl((0, 0, 0.41), 0.008, 0.04, m('flame'), n=8, r2=0.001)
        elif style == 'oil':
            P.cyl((0, 0, 0.08), 0.08, 0.16, m('brass'), n=16, r2=0.05)
            P.cyl((0, 0, 0.27), 0.04, 0.22, m('glass_prop'), n=12)
            P.cyl((0, 0, 0.22), 0.01, 0.03, m('flame'), n=8, r2=0.001)
        elif style == 'bankers':
            P.cyl((0, 0, 0.015), 0.09, 0.03, m('brass'), n=16)
            P.cyl((0, 0, 0.18), 0.012, 0.34, m('brass'), n=8)
            P.cyl((0, 0.04, 0.36), 0.075, 0.34, m('lamp_green'), axis='x', n=16)
        elif style == 'metal':
            P.cyl((0, 0, 0.015), 0.08, 0.03, m('green_metal'), n=16)
            P.beam((0, 0, 0.03), (0, 0.02, 0.32), 0.02, 0.02, m('green_metal'))
            P.beam((0, 0.02, 0.32), (0, 0.18, 0.4), 0.02, 0.02, m('green_metal'))
            P.cyl((0, 0.22, 0.36), 0.12, 0.14, m('green_metal'), n=16, r2=0.04)
        elif style == 'mushroom':
            P.cyl((0, 0, 0.12), 0.06, 0.24, m('white'), n=16, r2=0.04)
            P.cyl((0, 0, 0.3), 0.18, 0.12, m('shade_glow'), n=20, r2=0.06)
        elif style == 'led':
            P.box((0, 0, 0.01), (0.16, 0.16, 0.02), m('black'))
            P.beam((0, 0, 0.02), (0, -0.02, 0.4), 0.02, 0.02, m('black'))
            P.beam((0, -0.02, 0.4), (0, 0.2, 0.42), 0.02, 0.02, m('black'))
            P.box((0, 0.24, 0.41), (0.1, 0.18, 0.02), m('panel_glow'))
        else:   # a table lamp with a fabric shade
            P.cyl((0, 0, 0.12), 0.08, 0.24, m('enamel'), n=16, r2=0.05)
            P.cyl((0, 0, 0.36), 0.16, 0.22, m('shade_glow'), n=20, r2=0.11)
        return P.mesh(bevel=0.003)

    LAMP_HEAD = {'candle': 0.42, 'oil': 0.3, 'bankers': 0.32, 'metal': 0.3, 'mushroom': 0.26, 'led': 0.36, 'table': 0.36}

    def _p_floor_lamp(self, style):
        m = self.m
        P = K.Prop(f'floor_lamp_{style}')
        if style == 'modern':
            P.cyl((0, 0, 0.01), 0.16, 0.02, m('black'), n=16)
            P.cyl((0, 0, 0.8), 0.015, 1.6, m('black'), n=8)
            P.cyl((0, 0, 1.62), 0.14, 0.06, m('panel_glow'), n=20)
        else:
            P.cyl((0, 0, 0.02), 0.17, 0.04, m('brass') if style == 'old' else m('teak'), n=16)
            P.cyl((0, 0, 0.75), 0.018, 1.45, m('brass') if style == 'old' else m('teak'), n=8)
            P.cyl((0, 0, 1.55), 0.24, 0.32, m('shade_glow'), n=20, r2=0.16)
        return P.mesh(bevel=0.003)

    def _p_pendant(self, style, drop):
        """A ceiling light hanging `drop` metres; built from the ceiling point down."""
        m = self.m
        P = K.Prop(f'pendant_{style}')
        if style == 'candle':   # an iron ring of candles
            P.cyl((0, 0, -drop / 2), 0.012, drop, m('iron'), n=6)
            for i in range(8):
                a0, a1 = i * math.pi / 4, (i + 1) * math.pi / 4
                P.beam((0.38 * math.cos(a0), 0.38 * math.sin(a0), -drop), (0.38 * math.cos(a1), 0.38 * math.sin(a1), -drop), 0.03, 0.03, m('iron'))
            for i in range(6):
                a = i * math.pi / 3
                x, y = 0.38 * math.cos(a), 0.38 * math.sin(a)
                P.beam((0, 0, -drop + 0.35), (x, y, -drop), 0.012, 0.012, m('iron'))
                P.cyl((x, y, -drop + 0.1), 0.018, 0.16, m('wax'), n=8)
                P.cyl((x, y, -drop + 0.2), 0.008, 0.04, m('flame'), n=8, r2=0.001)
        elif style == 'globe':
            P.cyl((0, 0, -0.03), 0.07, 0.06, m('brass'), n=12)
            P.cyl((0, 0, -drop / 2), 0.006, drop, m('black'), n=6)
            P.cyl((0, 0, -drop - 0.02), 0.06, 0.06, m('brass'), n=12)
        elif style == 'shade':
            P.cyl((0, 0, -drop / 2), 0.006, drop, m('black'), n=6)
            P.cyl((0, 0, -drop - 0.08), 0.06, 0.16, m('green_metal'), n=16, r2=0.24)
            P.cyl((0, 0, -drop - 0.12), 0.05, 0.08, m('bulb'), n=10)
        elif style == 'flush':
            P.cyl((0, 0, -0.06), 0.3, 0.12, m('shade_glow'), n=24, r2=0.22)
        else:
            P.box((0, 0, -0.02), (1.2, 0.6, 0.04), m('white'))
            P.box((0, 0, -0.045), (1.12, 0.52, 0.012), m('panel_glow'))
        return P.mesh(bevel=0.003)

    # ------------------------------------------------------------- desk things
    def _p_phone(self, style):
        m = self.m
        P = K.Prop(f'phone_{style}')
        if style == 'candlestick':
            P.cyl((0, 0, 0.02), 0.06, 0.04, m('black'), n=16)
            P.cyl((0, 0, 0.17), 0.015, 0.28, m('black'), n=8)
            P.cyl((0, 0.03, 0.31), 0.03, 0.06, m('black'), axis='y', n=12, r2=0.045)
            P.cyl((0.07, 0.0, 0.2), 0.02, 0.12, m('black'), n=10)
        elif style in ('rotary_black', 'rotary_color'):
            c = m('black') if style == 'rotary_black' else m('car_teal')
            P.box((0, 0, 0.05), (0.2, 0.22, 0.1), c, taper=(0.7, 0.7))
            P.beam((-0.1, 0, 0.12), (0.1, 0, 0.12), 0.05, 0.04, c)
            for x in (-0.1, 0.1):
                P.cyl((x, 0, 0.11), 0.03, 0.06, c, n=10)
            P.cyl((0, 0.08, 0.07), 0.05, 0.01, m('white'), axis='y', n=16)
        else:
            P.box((0, 0, 0.004), (0.075, 0.15, 0.008), m('black'))
            P.box((0, 0, 0.0085), (0.068, 0.14, 0.002), m('screen'))
        return P.mesh(bevel=0.003)

    def _p_typewriter(self):
        m = self.m
        P = K.Prop('typewriter')
        P.box((0, 0, 0.06), (0.42, 0.32, 0.12), m('black'), taper=(0.95, 0.8))
        P.cyl((0, 0.1, 0.16), 0.03, 0.44, m('black'), axis='x', n=12)
        P.card((0, 0.12, 0.27), (0, -0.3, 1), 0.2, 0.22, m('paper'))
        P.beam((-0.18, -0.12, 0.12), (0.18, -0.12, 0.12), 0.08, 0.03, m('steel'))
        P.beam((0.24, 0.1, 0.17), (0.3, 0.04, 0.2), 0.012, 0.012, m('chrome'))
        return P.mesh(bevel=0.004)

    def _p_papers(self):
        m = self.m
        P = K.Prop('papers')
        r = random.Random(4)
        for k in range(6):
            P.box((r.uniform(-0.02, 0.02), r.uniform(-0.02, 0.02), 0.004 + k * 0.005), (0.21, 0.29, 0.004), m('paper'), rot=r.uniform(-8, 8))
        return P.mesh()

    def _p_books(self):
        m = self.m
        P = K.Prop('books')
        r = random.Random(5)
        cols = ('fab_red', 'fab_blue', 'fab_green', 'fab_brown', 'fab_mustard')
        z = 0.0
        for k in range(4):
            t = r.uniform(0.03, 0.06)
            P.box((0, 0, z + t / 2), (r.uniform(0.22, 0.3), r.uniform(0.15, 0.2), t), m(cols[k % 5]), rot=r.uniform(-12, 12))
            z += t
        return P.mesh(bevel=0.003)

    def _p_inkwell(self):
        m = self.m
        P = K.Prop('inkwell')
        P.cyl((0, 0, 0.03), 0.035, 0.06, m('glass_dark'), n=12)
        P.beam((0.0, 0.0, 0.05), (0.06, -0.08, 0.25), 0.01, 0.004, m('paper'))
        return P.mesh()

    def _p_laptop(self):
        m = self.m
        P = K.Prop('laptop')
        P.box((0, 0, 0.01), (0.34, 0.24, 0.02), m('steel'))
        P.beam((0, 0.12, 0.02), (0, 0.15, 0.24), 0.34, 0.012, m('steel'))
        return P.mesh(bevel=0.003)

    def _p_plant(self):
        m = self.m
        P = K.Prop('plant')
        P.cyl((0, 0, 0.2), 0.18, 0.4, m('white'), n=16, r2=0.15)
        P.cyl((0, 0, 0.39), 0.16, 0.02, m('dirt'), n=16)
        return P.mesh(bevel=0.004)

    def plant(self, p_or_f, u, v, z=0.0):
        p_or_f.put(self.prop('plant'), u, v, z)
        for i, (dx, dy, dz, s) in enumerate(((0, 0, 0.75, 0.32), (0.1, 0.05, 0.6, 0.24), (-0.1, -0.05, 0.62, 0.22))):
            p_or_f.put(self.prop('ball', 'leaves2' if i % 2 else 'leaves'), u + dx, v + dy, z + dz, 0, scale=(s, s, s * 1.3))

    # ------------------------------------------------------------- outdoors
    def _p_street_lamp(self, style):
        """A street lamp; its arm (if any) points +x."""
        m = self.m
        P = K.Prop(f'street_lamp_{style}')
        if style == 'gas':
            P.cyl((0, 0, 0.25), 0.2, 0.5, m('iron'), n=16, r2=0.13)
            P.cyl((0, 0, 1.9), 0.075, 2.8, m('iron'), n=12, r2=0.055)
            P.box((0, 0, 3.25), (0.55, 0.05, 0.05), m('iron'))
            P.box((0, 0, 3.6), (0.32, 0.32, 0.5), m('street_glow'))
            for (dx, dy) in ((-0.17, -0.17), (0.17, -0.17), (0.17, 0.17), (-0.17, 0.17)):
                P.box((dx, dy, 3.6), (0.035, 0.035, 0.54), m('iron'))
            P.box((0, 0, 3.94), (0.46, 0.46, 0.2), m('iron'), taper=(0.2, 0.2))
        elif style == 'electric':
            P.cyl((0, 0, 0.2), 0.16, 0.4, m('iron'), n=12, r2=0.12)
            P.cyl((0, 0, 2.3), 0.08, 3.9, m('iron'), n=12, r2=0.06)
            P.beam((0, 0, 4.1), (0.95, 0, 4.4), 0.05, 0.05, m('iron'))
            P.cyl((1.0, 0, 4.3), 0.28, 0.18, m('iron'), n=16, r2=0.08)
            P.cyl((1.0, 0, 4.2), 0.2, 0.03, m('street_glow'), n=16)
        elif style == 'cobra':
            P.cyl((0, 0, 3.75), 0.11, 7.5, m('steel'), n=12, r2=0.07)
            P.beam((0, 0, 7.3), (1.8, 0, 7.7), 0.08, 0.08, m('steel'))
            P.box((2.05, 0, 7.68), (0.7, 0.32, 0.14), m('steel'), taper=(0.7, 0.8))
            P.box((2.05, 0, 7.6), (0.5, 0.22, 0.02), m('street_glow'))
        else:
            P.cyl((0, 0, 3.25), 0.075, 6.5, m('frame_dark'), n=12, r2=0.06)
            P.box((0.3, 0, 6.5), (0.75, 0.24, 0.08), m('frame_dark'))
            P.box((0.38, 0, 6.455), (0.55, 0.18, 0.012), m('street_glow'))
        return P.mesh(bevel=0.005)

    STREET_HEAD = {'gas': (0.0, 3.6), 'electric': (1.0, 4.15), 'cobra': (2.05, 7.5), 'led': (0.38, 6.35)}

    def _wheel(self, P, x, y, r, w, style):
        m = self.m
        P.cyl((x, y, r), r, w, m('rubber'), axis='y', n=24)
        side = 1 if y > 0 else -1
        if style == 'spoke':
            P.cyl((x, y + side * 0.005, r), r * 0.78, w + 0.01, m('dark_wood'), axis='y', n=24)
            for k in range(10):
                a = k * math.pi / 5
                P.beam((x, y + side * (w / 2 + 0.01), r), (x + r * 0.74 * math.cos(a), y + side * (w / 2 + 0.01), r + r * 0.74 * math.sin(a)),
                       0.025, 0.012, m('car_black'))
            P.cyl((x, y + side * 0.01, r), r * 0.18, w + 0.04, m('brass'), axis='y', n=12)
        elif style == 'white':
            P.cyl((x, y + side * 0.005, r), r * 0.72, w + 0.01, m('white'), axis='y', n=24)
            P.cyl((x, y + side * 0.01, r), r * 0.48, w + 0.02, m('chrome'), axis='y', n=20)
        else:
            P.cyl((x, y + side * 0.008, r), r * 0.6, w + 0.016, m('steel' if style == 'alloy' else 'olive'), axis='y', n=20)

    def _p_car(self, style, paint):
        """A car (or a cart, or an army truck) parked facing +x."""
        m = self.m
        P = K.Prop(f'{style}_{paint}')
        c = m(paint)
        if style == 'cart':
            wd = m('planks')
            P.box((0, 0, 0.85), (2.0, 1.2, 0.1), wd)
            for y in (-0.6, 0.6):
                P.box((0, y, 1.08), (2.0, 0.06, 0.38), wd)
            P.box((-1.0, 0, 1.08), (0.06, 1.2, 0.38), wd)
            for y in (-0.72, 0.72):
                self._wheel(P, -0.2, y, 0.62, 0.08, 'spoke')
            for y in (-0.42, 0.42):
                P.beam((0.9, y, 0.85), (2.9, y * 1.1, 0.65), 0.07, 0.07, wd)
            for (x, y) in ((-0.5, 0.2), (0.1, -0.25), (0.5, 0.3)):
                P.cyl((x, y, 1.12), 0.2, 0.45, m('canvas'), n=12, r2=0.16)
        elif style == 'car1920':
            P.box((0, 0, 0.52), (3.7, 1.45, 0.22), c)
            P.box((1.2, 0, 0.88), (1.15, 0.85, 0.56), c)
            P.box((1.8, 0, 0.86), (0.07, 0.78, 0.66), m('chrome'))
            P.box((-0.4, 0, 1.18), (1.75, 1.42, 1.0), c)
            P.box((-0.45, 0, 1.72), (1.95, 1.5, 0.07), m('car_black'))
            P.box((0.5, 0, 1.38), (0.03, 1.3, 0.5), m('glass_prop'))
            for y in (-0.715, 0.715):
                P.box((-0.4, y, 1.38), (1.3, 0.012, 0.42), m('glass_prop'))
                P.box((0.1, y * 1.05, 0.4), (1.7, 0.24, 0.04), m('car_black'))
                for x in (1.4, -1.35):
                    P.beam((x + 0.55, y * 0.98, 0.42), (x, y * 0.98, 0.82), 0.26, 0.04, c)
                    P.beam((x, y * 0.98, 0.82), (x - 0.5, y * 0.98, 0.5), 0.26, 0.04, c)
                    self._wheel(P, x, y, 0.38, 0.12, 'spoke')
                P.cyl((1.75, y * 0.65, 1.05), 0.1, 0.14, m('chrome'), axis='x', n=16)
            P.cyl((-1.45, 0, 0.95), 0.36, 0.12, m('rubber'), axis='x', n=24)
        elif style == 'car1940':
            P.box((0, 0, 0.7), (4.5, 1.72, 0.62), c)
            P.box((1.05, 0, 1.08), (1.6, 1.25, 0.22), c, taper=(0.8, 0.92))
            P.box((-0.55, 0, 1.3), (2.0, 1.55, 0.62), m('glass_dark'), taper=(0.78, 0.86))
            P.box((-0.55, 0, 1.63), (1.5, 1.32, 0.04), c)
            for y in (-0.8, 0.8):
                for x in (1.4, -1.35):
                    P.box((x, y, 0.72), (1.05, 0.28, 0.5), c)
                    self._wheel(P, x, y * 1.02, 0.34, 0.2, 'white')
                P.cyl((1.85, y * 0.72, 0.9), 0.1, 0.1, m('chrome'), axis='x', n=16)
            P.box((2.28, 0, 0.75), (0.08, 0.7, 0.3), m('chrome'))
            for x in (2.3, -2.3):
                P.box((x, 0, 0.52), (0.1, 1.76, 0.12), m('chrome'))
        elif style == 'truck1940':
            o = m('olive')
            P.box((2.4, 0, 1.2), (1.3, 1.4, 0.75), o)
            P.box((3.06, 0, 1.15), (0.04, 1.0, 0.6), m('iron'))
            P.box((1.25, 0, 1.6), (1.1, 2.0, 1.3), o)
            P.box((1.82, 0, 1.95), (0.03, 1.8, 0.5), m('glass_prop'))
            P.box((-1.5, 0, 1.15), (3.8, 2.2, 0.15), o)
            for y in (-1.07, 1.07):
                P.box((-1.5, y, 1.5), (3.8, 0.06, 0.6), o)
            P.box((-3.37, 0, 1.5), (0.06, 2.2, 0.6), o)
            P.cyl((-1.5, 0, 2.0), 1.08, 3.7, m('canvas'), axis='x', n=24)
            for y in (-0.95, 0.95):
                for x in (2.4, -0.7, -2.1):
                    self._wheel(P, x, y, 0.48, 0.28, 'olive')
                P.box((2.4, y * 1.05, 1.0), (1.2, 0.3, 0.1), o)
            for y in (-0.5, 0.5):
                P.cyl((3.06, y, 1.3), 0.1, 0.08, m('chrome'), axis='x', n=12)
        elif style == 'car1960':
            P.box((0, 0, 0.64), (5.0, 1.95, 0.56), c)
            P.box((-0.3, 0, 1.12), (2.3, 1.68, 0.5), m('glass_dark'), taper=(0.78, 0.9))
            P.box((-0.35, 0, 1.39), (1.75, 1.5, 0.05), m('car_white'))
            for y in (-0.82, 0.82):
                P.box((-2.25, y, 0.98), (0.55, 0.12, 0.3), c, taper=(0.3, 1.0))
                P.box((0, y * 1.2, 0.7), (4.6, 0.02, 0.04), m('chrome'))
                for x in (1.55, -1.5):
                    self._wheel(P, x, y * 0.98, 0.34, 0.22, 'white')
                for dy in (-0.12, 0.12):
                    P.cyl((2.48, y * 0.75 + dy, 0.72), 0.07, 0.06, m('chrome'), axis='x', n=12)
            for x in (2.52, -2.52):
                P.box((x, 0, 0.45), (0.12, 2.0, 0.14), m('chrome'))
        else:   # a modern hatchback
            P.box((0, 0, 0.62), (4.2, 1.8, 0.6), c)
            P.box((-0.25, 0, 1.17), (2.6, 1.62, 0.55), m('glass_dark'), taper=(0.74, 0.86))
            P.box((-0.3, 0, 1.45), (1.9, 1.38, 0.04), c)
            for y in (-0.82, 0.82):
                for x in (1.35, -1.35):
                    self._wheel(P, x, y * 1.01, 0.33, 0.22, 'alloy')
                P.box((2.08, y * 0.7, 0.8), (0.06, 0.32, 0.1), m('white'))
                P.box((-2.08, y * 0.7, 0.85), (0.06, 0.3, 0.1), m('car_red'))
        return P.mesh(bevel=0.04 if style in ('car1940', 'car_modern') else 0.015)

    def _p_bench(self):
        m = self.m
        P = K.Prop('bench')
        for y in (-0.14, 0.0, 0.14):
            P.box((0, y, 0.45), (1.8, 0.11, 0.04), m('oak'))
        for z in (0.62, 0.78):
            P.box((0, -0.24, z), (1.8, 0.035, 0.11), m('oak'))
        for x in (-0.8, 0.8):
            P.box((x, 0.15, 0.22), (0.05, 0.05, 0.44), m('iron'))
            P.box((x, -0.22, 0.43), (0.05, 0.05, 0.86), m('iron'))
            P.box((x, -0.03, 0.42), (0.05, 0.42, 0.04), m('iron'))
            P.box((x, -0.01, 0.66), (0.05, 0.46, 0.04), m('iron'))
        return P.mesh(bevel=0.008)

    def _p_phone_booth(self):
        m = self.m
        P = K.Prop('phone_booth')
        red = m('booth_red')
        for (x, y) in ((-0.47, -0.47), (0.47, -0.47), (0.47, 0.47), (-0.47, 0.47)):
            P.box((x, y, 1.25), (0.1, 0.1, 2.5), red)
        P.box((0, 0, 0.05), (1.04, 1.04, 0.1), red)
        P.box((0, 0, 2.45), (1.04, 1.04, 0.2), red)
        P.box((0, 0, 2.68), (1.1, 1.1, 0.26), red, taper=(0.75, 0.75))
        for (nx, ny) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            P.box((nx * 0.47, ny * 0.47, 1.25), (0.94 if nx == 0 else 0.02, 0.94 if ny == 0 else 0.02, 2.2), m('glass_prop'))
            for k in range(1, 6):
                P.box((nx * 0.48, ny * 0.48, 0.15 + k * 0.36), (0.94 if nx == 0 else 0.03, 0.94 if ny == 0 else 0.03, 0.03), red)
        P.box((0, -0.53, 2.42), (0.6, 0.02, 0.12), m('white'))
        return P.mesh(bevel=0.008)

    def _p_postbox(self):
        m = self.m
        P = K.Prop('postbox')
        P.cyl((0, 0, 0.7), 0.25, 1.4, m('booth_red'), n=24)
        P.cyl((0, 0, 1.46), 0.29, 0.12, m('booth_red'), n=24)
        P.cyl((0, 0, 1.56), 0.27, 0.1, m('booth_red'), n=24, r2=0.12)
        P.box((0, -0.25, 1.2), (0.22, 0.03, 0.04), m('black'))
        return P.mesh(bevel=0.006)

    def _p_column(self):
        """A Paris advertising column: green, posters all round, a little dome."""
        m = self.m
        P = K.Prop('ad_column')
        P.cyl((0, 0, 0.15), 0.68, 0.3, m('column_green'), n=32)
        P.cyl((0, 0, 1.75), 0.6, 2.9, m('column_green'), n=32)
        P.cyl((0, 0, 3.25), 0.72, 0.15, m('column_green'), n=32)
        P.cyl((0, 0, 3.55), 0.66, 0.5, m('column_green'), n=32, r2=0.18)
        P.cyl((0, 0, 3.95), 0.06, 0.3, m('column_green'), n=8)
        for i in range(6):
            a = i * math.pi / 3
            P.card((0.612 * math.cos(a), 0.612 * math.sin(a), 1.85), (math.cos(a), math.sin(a), 0), 0.58, 0.8,
                   self.art(['poster_1920s', 'poster_1800s', 'poster_1940s'][i % 3]))
        return P.mesh(bevel=0.005)

    def _p_cafe_table(self):
        m = self.m
        P = K.Prop('cafe_table')
        P.cyl((0, 0, 0.74), 0.34, 0.03, m('stone'), n=24)
        P.cyl((0, 0, 0.37), 0.025, 0.72, m('iron'), n=8)
        P.cyl((0, 0, 0.02), 0.2, 0.04, m('iron'), n=16)
        for s in (-1, 1):
            y = s * 0.55
            P.cyl((0, y, 0.45), 0.2, 0.03, m('planks'), n=16)
            for k in range(3):
                a = k * 2 * math.pi / 3
                P.beam((0.15 * math.cos(a), y + 0.15 * math.sin(a), 0.44), (0.2 * math.cos(a), y + 0.2 * math.sin(a), 0.0), 0.02, 0.02, m('iron'))
            P.beam((-0.15, y + s * 0.15, 0.45), (-0.12, y + s * 0.2, 0.82), 0.02, 0.02, m('iron'))
            P.beam((0.15, y + s * 0.15, 0.45), (0.12, y + s * 0.2, 0.82), 0.02, 0.02, m('iron'))
            P.box((0, y + s * 0.2, 0.82), (0.3, 0.03, 0.06), m('planks'))
        return P.mesh(bevel=0.004)

    def _p_hydrant(self):
        m = self.m
        P = K.Prop('hydrant')
        P.cyl((0, 0, 0.35), 0.13, 0.7, m('car_red'), n=16)
        P.cyl((0, 0, 0.75), 0.15, 0.1, m('car_red'), n=16, r2=0.08)
        P.cyl((0, 0, 0.5), 0.05, 0.42, m('car_red'), axis='x', n=10)
        return P.mesh(bevel=0.005)

    def _p_tent(self):
        """An army ridge tent: canvas over a ridge running along y, a dark door flap at +y, poles and guy ropes."""
        m = self.m
        P = K.Prop('tent')
        P.box((0, 0, 1.0), (2.6, 3.6, 2.0), m('canvas'), taper=(0.02, 1.0))
        P.box((0, 1.805, 0.62), (0.9, 0.012, 1.2), m('olive'), taper=(0.1, 1.0))
        for y in (-1.85, 1.85):
            P.cyl((0, y, 1.1), 0.03, 2.2, m('dark_wood'), n=8)
            for x in (-1.5, 1.5):
                P.beam((0, y, 2.1), (x * 1.2, y * 1.25, 0.0), 0.012, 0.012, m('canvas'))
        return P.mesh(bevel=0.01)

    def _p_sandbags(self):
        """Three courses of sandbags, 3 m long."""
        m = self.m
        P = K.Prop('sandbags')
        for k in range(3):
            off = 0.0 if k % 2 == 0 else 0.3
            x = -1.5 + off
            while x < 1.5 - 0.29:
                P.box((x + 0.3, 0, 0.1 + k * 0.19), (0.58, 0.36, 0.2), m('sandbag'))
                x += 0.6
        return P.mesh(bevel=0.05)

    def _p_crate(self):
        m = self.m
        P = K.Prop('crate')
        P.box((0, 0, 0.3), (0.8, 0.6, 0.6), m('planks'))
        for x in (-0.38, 0.38):
            P.box((x, 0, 0.3), (0.06, 0.62, 0.62), m('dark_wood'))
        return P.mesh(bevel=0.01)

    def _p_barrel(self):
        m = self.m
        P = K.Prop('barrel')
        P.cyl((0, 0, 0.45), 0.3, 0.9, m('dark_wood'), n=20)
        for z in (0.12, 0.78):
            P.cyl((0, 0, z), 0.31, 0.05, m('iron'), n=20)
        return P.mesh(bevel=0.005)

    def _p_haystack(self):
        m = self.m
        P = K.Prop('haystack')
        P.cyl((0, 0, 0.8), 1.6, 1.6, m('hay'), n=24, r2=1.4)
        P.cyl((0, 0, 2.1), 1.4, 1.0, m('hay'), n=24, r2=0.3)
        return P.mesh(bevel=0.05)

    def _p_flagpole(self):
        m = self.m
        P = K.Prop('flagpole')
        P.cyl((0, 0, 0.1), 0.25, 0.2, m('stone'), n=16)
        P.cyl((0, 0, 3.6), 0.05, 7.0, m('white'), n=10, r2=0.035)
        return P.mesh(bevel=0.004)

    # ================================================================= ROOMS
    def room(self, name, era='1920s', size=(7.0, 5.5, 3.2), windows=None, door=('S', 0.0), dress='office', walls=None, floor=None,
             level=0.0, view=True):
        """A room w x d x h metres: windows {side: count} on its N/S/E/W walls (default: two at the back), a door
        (side, offset from the middle of that wall), the era's walls, floor, skirting, dado and cornice, curtains,
        lights, and the furniture for its use (dress: office, living, bedroom, kitchen, classroom, or None). Its windows
        look out on a street of its era (view). level lifts it upstairs (a third-floor office: level=6.4)."""
        e = era_of(era)
        E = ERAS[e]
        p = Place(self, name, 'room', e, level)
        w, d, h = size
        self.places[name]['size'] = [w, d, h]
        F = Frame(self, p, w, d, h, door[0])
        if windows is None:   # a classroom's windows are along one side; other rooms look out at the back
            back = {'S': 'N', 'N': 'S', 'W': 'E', 'E': 'W'}[door[0]]
            left = {'S': 'W', 'N': 'E', 'W': 'N', 'E': 'S'}[door[0]]
            windows = {left: 3} if dress == 'classroom' else {back: 2 if (w if back in 'NS' else d) > 5 else 1}
        m = self.m
        if walls is None and dress in ('classroom', 'kitchen') and e in ('1800s', '1920s'):   # painted walls, not wallpaper
            walls = 'plaster_green' if dress == 'classroom' else 'plaster_cream'
        wmat, fmat, trim = m(walls or E['wall']), m(floor or E['floor']), m(E['trim'])
        W = E['win']
        top, sill = min(W['top'], h - 0.3), W['sill']
        lines = {'N': ((-w / 2 - WALL, d / 2 + WALL / 2), (w / 2 + WALL, d / 2 + WALL / 2), (0, 1), -w / 2 - WALL, w),
                 'S': ((-w / 2 - WALL, -d / 2 - WALL / 2), (w / 2 + WALL, -d / 2 - WALL / 2), (0, -1), -w / 2 - WALL, w),
                 'E': ((w / 2 + WALL / 2, -d / 2), (w / 2 + WALL / 2, d / 2), (1, 0), -d / 2, d),
                 'W': ((-w / 2 - WALL / 2, -d / 2), (-w / 2 - WALL / 2, d / 2), (-1, 0), -d / 2, d)}
        opens = {}
        for side, n in windows.items():
            span = lines[side][4]
            ww = min(W['w'], span / n - 0.6)
            for i in range(n):
                c = -span / 2 + span * (i + 0.5) / n
                opens.setdefault(side, []).append((c - ww / 2, c + ww / 2))
                x, y = (c, lines[side][0][1] - lines[side][2][1] * WALL / 2) if side in 'NS' else (lines[side][0][0] - lines[side][2][0] * WALL / 2, c)
                F.note(side, x, y, ww / 2, 'window')
        ds, doff = door
        dx, dy = (doff, -lines[ds][2][1] * WALL / 2 + lines[ds][0][1]) if ds in 'NS' else (lines[ds][0][0] - lines[ds][2][0] * WALL / 2, doff)
        F.note(ds, dx, dy, 0.6, 'door')
        curtain = E['curtain']
        for side, (a, b, nrm, st, span) in lines.items():
            hs = [(c0 - st, c1 - st, sill, top) for (c0, c1) in opens.get(side, ())]
            wall(p, a, b, 0.0, h, WALL, wmat, hs)
            L, u, rot = seg(a, b)
            for (c0, c1) in opens.get(side, ()):
                s0, s1 = c0 - st, c1 - st
                window(p, a, b, nrm, s0, s1, sill, top, WALL, W['cols'], W['rows'], m(W['frame']), m('glass'))
                sm = (s0 + s1) / 2
                p.box(on_wall(a, u, nrm, sm, sill - 0.02, -WALL / 2 - 0.05), (s1 - s0 + 0.14, 0.12, 0.04), trim, rot=rot)
                if curtain:
                    ct = min(top + 0.3, h - 0.06)
                    for cs in (s0 - 0.2, s1 + 0.2):
                        p.box(on_wall(a, u, nrm, cs, (sill - 0.25 + ct) / 2, -WALL / 2 - 0.07), (0.42, 0.06, ct - sill + 0.25), m(curtain), rot=rot)
                    p.box(on_wall(a, u, nrm, sm, ct + 0.02, -WALL / 2 - 0.05), (s1 - s0 + 1.1, 0.03, 0.03), m('brass'), rot=rot)
            # the wall's finish inside: skirting, a wainscot with its dado rail, a cornice (not across the door)
            for (t, z0, z1, mat) in ((0.035 if E['wainscot'] else 0.02, 0.0, 0.12, trim),) + \
                    (((0.02, 0.0, sill - 0.06, trim), (0.04, sill - 0.09, sill - 0.05, trim)) if E['wainscot'] else ()) + \
                    (((0.07, h - 0.09, h, m('white_wood')),) if E['cornice'] else ()):
                ia, ib, inn = {'N': ((-w / 2, d / 2), (w / 2, d / 2), (0, -1)), 'S': ((-w / 2, -d / 2), (w / 2, -d / 2), (0, 1)),
                               'E': ((w / 2, -d / 2 + t), (w / 2, d / 2 - t), (-1, 0)), 'W': ((-w / 2, -d / 2 + t), (-w / 2, d / 2 - t), (1, 0))}[side]
                st2 = ia[0] if side in 'NS' else ia[1]
                cut = [(doff - 0.6 - st2, doff + 0.6 - st2, -1.0, 9.0)] if side == ds and z1 < 2.5 else []
                a2 = (ia[0] + inn[0] * t / 2, ia[1] + inn[1] * t / 2)
                b2 = (ib[0] + inn[0] * t / 2, ib[1] + inn[1] * t / 2)
                wall(p, a2, b2, z0, z1, t, mat, cut)
        p.box((0, 0, -0.05), (w + 2 * WALL, d + 2 * WALL, 0.1), fmat)
        p.box((0, 0, h + 0.05), (w + 2 * WALL, d + 2 * WALL, 0.1), m('ceiling'))
        # the door: a closed leaf on the wall's inside, an architrave, a knob
        a, b, nrm, st, span = lines[ds]
        L, u, rot = seg(a, b)
        s = doff - st
        o = -WALL / 2
        dw = m(E['door_wood'])
        p.box(on_wall(a, u, nrm, s, 1.05, o - 0.0225), (0.92, 0.045, 2.1), dw, rot=rot)
        for (ss, zz, sw, sz) in ((s - 0.5, 1.09, 0.08, 2.18), (s + 0.5, 1.09, 0.08, 2.18), (s, 2.14, 1.08, 0.08)):
            p.box(on_wall(a, u, nrm, ss, zz, o - 0.0125), (sw, 0.025, sz), trim, rot=rot)
        if E['door'] == 'panel':
            for (pz, ph) in ((0.55, 0.7), (1.5, 0.95)):
                for px in (-0.2, 0.2):
                    p.box(on_wall(a, u, nrm, s + px, pz, o - 0.05), (0.3, 0.012, ph), dw, rot=rot)
        kx = on_wall(a, u, nrm, s + 0.36, 1.0, o - 0.07)
        p.cyl(kx, 0.03, 0.05, m('brass'), axis='y' if ds in 'NS' else 'x', n=12)
        # lights: the era's ceiling light(s) and a soft fill
        area_m2 = w * d
        kind = E['light']
        n = 2 if w * d > 30 else 1
        for i in range(n):
            x = 0.0 if n == 1 else (-w / 4 if w >= d else 0.0) * (1 if i == 0 else -1)
            y = 0.0 if n == 1 or w >= d else -d / 4 * (1 if i == 0 else -1)
            if kind == 'candle':
                p.put(self.prop('pendant', 'candle', 0.9), x, y, h)
                p.point(f'chandelier{i}', x, y, h - 0.75, col=(1.0, 0.68, 0.38), base=1.0 * area_m2 / n, radius=0.35)
            elif kind == 'bulb':
                p.put(self.prop('pendant', 'globe', 0.8), x, y, h)
                p.put(self.prop('ball', 'shade_glow'), x, y, h - 0.96, scale=(0.14, 0.14, 0.14))
                p.point(f'globe{i}', x, y, h - 0.98, col=(1.0, 0.86, 0.62), base=1.6 * area_m2 / n, radius=0.14)
            elif kind == 'shade':
                p.put(self.prop('pendant', 'shade', 0.75), x, y, h)
                p.point(f'shade{i}', x, y, h - 0.95, col=(1.0, 0.88, 0.7), base=1.8 * area_m2 / n, radius=0.1)
            elif kind == 'flush':
                p.put(self.prop('pendant', 'flush', 0.0), x, y, h)
                p.area(f'flush{i}', x, y, h - 0.15, 0.6, col=(1.0, 0.93, 0.82), base=2.0 * area_m2 / n)
            else:
                p.put(self.prop('pendant', 'panel', 0.0), x, y, h)
                p.area(f'panel{i}', x, y, h - 0.08, 1.1, col=(0.95, 0.97, 1.0), base=2.2 * area_m2 / n, size_y=0.55)
        p.area('fill', 0.0, 0.0, h - 0.25, max(w, d) * 0.6, base=(0.6 if kind == 'candle' else 1.0) * area_m2)
        if dress:
            getattr(self, '_dress_' + dress)(F, E, e)
        # where to stand: by the door, in the middle; a wide shot from the door's corner
        u0, v0 = F.uv(dx, dy)
        iu, iv = (0, 1)
        F.mark('door', u0 + iu * 0.75, -F.V + 0.75, 0.0, 0)
        F.mark('middle', 0.0, 0.0, 0.0, 0)
        F.cam('wide', (0.72 * F.U, -F.V + 0.6, min(2.3, h - 0.5)), (-0.25 * F.U, F.V - 1.2, 1.0), 18)
        if view:
            self._view(p, w, d, e)
        p.finish()
        return p

    def _view(self, p, w, d, e):
        """What the windows look out on: across a street on every side, a row of buildings of the era with lit and dark
        windows, the street, lamps; the ground (not inked)."""
        r = random.Random(len(self.places) * 7 + 1)
        E = ERAS[e]
        fronts = {'1800s': ('render', 'render_sand', 'brick_dark'), '1920s': ('render', 'brick', 'render_grey'), '1940s': ('brick', 'brick_dark', 'render'),
                  '1960s': ('brick', 'concrete', 'render_white'), 'modern': ('concrete', 'render_white', 'brick')}[e]
        p.ground((0, 0, -0.07), (240.0, 240.0, 0.1), self.m('pavement'))
        for side in 'NSEW':
            nx, ny = {'N': (0, 1), 'S': (0, -1), 'E': (1, 0), 'W': (-1, 0)}[side]
            half_along = (w if side in 'NS' else d) / 2 + 16
            dist = (d / 2 if side in 'NS' else w / 2) + 15.0
            p.ground((nx * (dist - 7.0), ny * (dist - 7.0), -0.045), ((2 * half_along) if side in 'NS' else 8.0,
                                                                         8.0 if side in 'NS' else (2 * half_along), 0.06),
                     self.m('cobbles' if E['road'] == 'cobbles' else 'asphalt'))
            x = -half_along
            while x < half_along:
                bw = r.uniform(7.0, 11.0)
                bh = r.uniform(9.0, 15.0)
                cx = x + bw / 2
                bx, by = (cx, ny * (dist + 5.0)) if side in 'NS' else (nx * (dist + 5.0), cx)
                fm = self.m(r.choice(fronts))
                p.box((bx, by, bh / 2), (bw - 0.1, 10.0, bh) if side in 'NS' else (10.0, bw - 0.1, bh), fm)
                fx, fy = (cx, ny * dist) if side in 'NS' else (nx * dist, cx)
                cols = max(2, int(bw / 2.4))
                for k in range(int((bh - 1.5) / 3.2)):
                    for j in range(cols):
                        a = -bw / 2 + bw * (j + 0.5) / cols
                        z = 1.4 + k * 3.2 + 0.9
                        px, py = (fx + a, fy - ny * 0.03) if side in 'NS' else (fx - nx * 0.03, fy + a)
                        p.card((px, py, z), (-nx, -ny, 0), 1.1, 1.7, self.m('win_lit' if r.random() < 0.45 else 'win_dark'))
                p.box((fx if side in 'NS' else fx - nx * 0.1, fy - ny * 0.1 if side in 'NS' else fy, bh + 0.15),
                      (bw - 0.1, 0.5, 0.3) if side in 'NS' else (0.5, bw - 0.1, 0.3), self.m('stone'))
                x += bw

    # ------------------------------------------------------------- room dressings
    def _desk_things(self, F, E, e, u, v, rot):
        """The era's lamp, phone, typewriter (or inkwell, or laptop) and papers on a desk centred at (u, v), its
        sitter on the +v side when rot is 180."""
        top = 0.77
        far = -1 if rot == 180 else 1   # the desk's side away from whoever sits at it
        F.put(self.prop('lamp', E['lamp']), u - 0.55, v + far * 0.2, top, rot)
        F.point(f'desk_lamp_{u:+.1f}_{v:+.1f}', u - 0.55, v + far * 0.1, top + self.LAMP_HEAD[E['lamp']] - 0.05, col=(1.0, 0.8, 0.52), base=5.0,
                radius=0.05)
        if E['phone']:
            F.put(self.prop('phone', E['phone']), u + 0.58, v + far * 0.12, top, rot + 20)
        if E['typewriter']:
            F.put(self.prop('typewriter'), u + 0.06, v + far * 0.02, top, rot)
        elif e == '1800s':
            F.put(self.prop('inkwell'), u + 0.35, v + far * 0.1, top, rot)
        else:
            F.put(self.prop('laptop'), u + 0.06, v, top, rot)
        F.put(self.prop('papers'), u - 0.22, v - far * 0.12, top, rot - 8)

    def _wall_clock(self, F, wall, c, z):
        u, v, _ = F.at_wall(wall, c)
        iu, iv = F.inward(wall)
        x, y = F.xy(u + iu * 0.02, v + iv * 0.02)
        nx, ny = F.xy(iu, iv)
        axis = 'y' if abs(ny) > 0.5 else 'x'
        F.p.cyl((x, y, z), 0.24, 0.04, self.m('dark_wood'), axis=axis, n=32)
        x2, y2 = F.xy(u + iu * 0.043, v + iv * 0.043)
        F.p.card((x2, y2, z), (nx, ny, 0), 0.4, 0.4, self.art('clock_face', rough=0.3))

    def _dress_office(self, F, E, e):
        U, V, h = F.U, F.V, F.h
        m = self.m
        if E['rug']:
            F.box(0, V - 1.9, 0.006, min(2 * U - 1.4, 3.2), min(2 * V - 1.6, 2.6), 0.012, m(E['rug']))
        F.put(self.prop('desk', E['desk']), 0, V - 1.35, 0, 180)
        F.put(self.prop('chair', E['desk_chair'], E['chair_col']), 0, V - 0.62, 0, 180)
        for su in (-0.5, 0.5):
            F.put(self.prop('chair', E['chair'], E['chair_col']), su, V - 2.3, 0, 0)
        self._desk_things(F, E, e, 0, V - 1.35, 180)
        for k, c in enumerate((V - 1.0, V - 2.05, V - 3.1)):
            F.hug(self.prop('bookcase', E['wood'], k % 2), ['left'], [c], 0.5)
        if E['filing']:
            F.hug(self.prop('filing', E['filing']), ['right'], [V - 0.6, V - 1.4, 0.0], 0.26)
        if e != 'modern':
            u, v, _ = F.off('front', U - 0.45, 0.45)
            F.put(self.prop('coatrack'), u, v, 0, 0)
        F.card_on('right', V - 2.4, 1.6, 1.4, 0.9, self.art('wall_map'), frame=m('dark_wood'))
        if h >= 3.0:
            F.card_on('left', V - 1.55, 2.6, 0.5, 0.68, self.art(E['poster']), tall=False, over=True)
        self._wall_clock(F, 'front', -U * 0.5, h - 0.55)
        if e in ('1960s', 'modern'):
            self.plant(F, U - 0.45, -V + 1.3)
        F.mark('desk', 0, V - 0.62, 0, 180, sit=True)
        for i, su in enumerate((-0.5, 0.5)):
            F.mark(f'visitor{i + 1}', su, V - 2.3, 0, 0, sit=True)
        F.cam('desk', (-0.6, V - 3.8, 1.5), (0.0, V - 0.9, 1.15), 24)
        F.cam('reverse', (U - 0.95, V - 0.95, 1.65), (-0.4 * U, -V + 0.3, 1.2), 22)

    def _dress_living(self, F, E, e):
        U, V, h = F.U, F.V, F.h
        m = self.m
        F.box(-0.3, 0, 0.006, 2.8, 2.2, 0.012, m(E['rug']))
        hearth = None
        if E['fire']:
            hearth = F.hug(self.prop('fireplace', {'1800s': 'stone', '1920s': 'wood', '1940s': 'brick'}.get(e, 'brick')), ['right', 'back'], [0.0], 0.9)
            if hearth:
                u, v, _ = F.off(hearth[0], hearth[1], 0.22, 0)
                for dc in (-0.6, 0.6):
                    uu, vv, _ = F.off(hearth[0], hearth[1] + dc, 0.2, 0)
                    F.put(self.prop('lamp', 'candle'), uu, vv, 1.19, 0)
                F.point('fire', *F.off(hearth[0], hearth[1], 0.45, 0)[:2], 0.35, col=(1.0, 0.55, 0.25), base=12.0, radius=0.2)
                F.card_on(hearth[0], hearth[1], 1.95, 0.8, 0.6, self.art(E['painting']), frame=m('brass'), tall=False, over=True)
        elif E['tv']:
            hearth = F.hug(self.prop('tv', E['tv']), ['right', 'back'], [0.0], 0.85)
        sofa = F.hug(self.prop('sofa', E['seat'], E['fab']), ['left', 'front'], [0.0, 0.5, -0.5], 1.05)
        F.put(self.prop('table', 'coffee', E['wood']), -U + 1.55, 0, 0, 90)
        for k, sv in enumerate((1, -1)):
            au, av = U - 1.45, sv * (min(V, 2.6) - 0.95)
            F.put(self.prop('armchair', E['seat'], E['fab']), au, av, 0, face_to(au, av, -0.6, 0))
            F.mark(f'armchair{k + 1}', au, av, 0, face_to(au, av, -0.6, 0), sit=True)
        F.put(self.prop('table', 'side', E['wood']), -U + 0.35, 1.4, 0, 0)
        F.put(self.prop('lamp', 'table'), -U + 0.35, 1.4, 0.615, 0)
        F.point('table_lamp', -U + 0.35, 1.4, 0.95, col=(1.0, 0.84, 0.6), base=8.0, radius=0.12)
        if E['floor_lamp']:
            F.put(self.prop('floor_lamp', E['floor_lamp']), -U + 0.45, -1.45, 0, 0)
            F.point('floor_lamp', -U + 0.45, -1.45, 1.5, col=(1.0, 0.84, 0.6), base=10.0, radius=0.15)
        side = F.hug(self.prop('sideboard', E['wood']), ['back', 'front'], [-U + 1.0, U - 1.0, 0.0], 0.75, tall=False)
        if side and E['radio']:
            u, v, _ = F.off(side[0], side[1], 0.23, 0)
            F.put(self.prop('radio'), u, v, 0.82, {'back': 180, 'front': 0}[side[0]])
        F.hug(self.prop('bookcase', E['wood'], 1), ['back', 'front', 'right'], [U - 1.0, -U + 1.0, U - 2.2], 0.5)
        if sofa:
            F.card_on(sofa[0], sofa[1], 1.75, 1.0, 0.75, self.art('painting1'), frame=m('dark_wood'), tall=False, over=True)
            for k, dc in enumerate((-0.55, 0.55)):
                u, v, _ = F.off(sofa[0], sofa[1] + dc, 0.5, 0)
                F.mark(f'sofa{k + 1}', u, v, 0, {'left': -90, 'front': 0}[sofa[0]], sit=True)
        if e in ('1960s', 'modern'):
            self.plant(F, U - 0.45, -V + 0.6)
        F.cam('sofa', (U - 1.1, 1.9, 1.45), (-U + 0.6, -0.2, 0.9), 24)
        F.cam('hearth', (-U + 1.9, -1.9, 1.45), (U, 0.2, 1.1), 24)

    def _dress_bedroom(self, F, E, e):
        U, V, h = F.U, F.V, F.h
        m = self.m
        bed = None   # the bed's head against the first wall with room for it and a nightstand each side
        for wl in ('back', 'left', 'right'):
            for c in (0.0, 0.6, -0.6):
                if bed is None and F.free(wl, c, 1.35):
                    bed = F.hug(self.prop('bed', E['bed'], E['fab']), [wl], [c], 0.75)
        if bed:
            wl, c = bed
            for dc in (-1.08, 1.08):
                if F.free(wl, c + dc, 0.24, tall=False):
                    u, v, r = F.at_wall(wl, c + dc)
                    F.put(self.prop('nightstand', E['wood']), u, v, 0, r)
                    lu, lv, _ = F.off(wl, c + dc, 0.2, 0)
                    F.put(self.prop('lamp', 'table'), lu, lv, 0.56, r)
                    F.point(f'bedside{dc:+.0f}', lu, lv, 0.9, col=(1.0, 0.84, 0.6), base=5.0, radius=0.1)
            u, v, _ = F.off(wl, c, 2.6, 0)
            F.box(u, v, 0.006, 1.8, 1.2, 0.012, m(E['rug']))
            bu, bv, _ = F.off(wl, c + 0.5, 1.3, 0)
            F.mark('bed', bu, bv, 0.12, 0, sit=True)
            F.card_on(wl, c, 1.75, 0.9, 0.65, self.art(E['painting']), frame=m('brass'), tall=False, over=True)
            cu, cv, _ = F.off(wl, c - 1.6, 2.3, 0)
            F.cam('bed', (cu, cv, 1.5), F.off(wl, c, 0.6, 0.7), 24)
        F.hug(self.prop('wardrobe', E['wood']), ['left', 'right', 'front'], [0.0, -0.8, 0.8, V - 1.2], 0.55)
        dr = F.hug(self.prop('dresser', E['wood']), ['right', 'left', 'front'], [0.6, -0.6, 0.0], 0.6)
        if dr:
            u, v, _ = F.off(dr[0], dr[1], 0.9, 0)
            F.mark('dresser', u, v, 0, 0)

    def _dress_kitchen(self, F, E, e):
        U, V, h = F.U, F.V, F.h
        m = self.m
        L = round(min(2 * U - 1.6, 3.6), 1)
        cnt = F.hug(self.prop('counter', L, E['kitchen']), ['back', 'left', 'right'], [0.0], L / 2, tall=False)
        if cnt:
            u, v, _ = F.off(cnt[0], cnt[1], 0.75, 0)
            F.mark('sink', u, v, 0, 0)
        st = F.hug(self.prop('stove', E['stove']), ['right', 'left', 'front'], [V - 1.2, 0.0, -0.8], 0.5, tall=E['stove'] == 'range')
        if st:
            u, v, _ = F.off(st[0], st[1], 0.95, 0)
            F.mark('stove', u, v, 0, 0)
        if E['fridge']:
            F.hug(self.prop('fridge', E['fridge']), ['left', 'right', 'front'], [V - 0.8, 0.0, -0.8, U - 0.6], 0.42)
        tv = -0.35
        F.put(self.prop('table', 'kitchen', E['wood']), 0, tv, 0, 0)
        chair = E['chair'] if E['chair'] != 'office' else 'shell'
        for k, (cu, cv, r) in enumerate(((0, tv + 0.7, 180), (0, tv - 0.7, 0), (-0.85, tv, -90), (0.85, tv, 90))):
            F.put(self.prop('chair', chair, E['chair_col']), cu, cv, 0, r)
            F.mark(f'table{k + 1}', cu, cv, 0, r, sit=True)
        F.put(self.prop('books'), 0.25, tv, 0.76, 15)
        if F.free('left', -0.4, 0.65, tall=True):   # a shelf of jars
            u, v, _ = F.at_wall('left', -0.4)
            F.box(u + 0.13, v, 1.62, 0.26, 1.2, 0.03, m(E['wood']))
            for k in range(5):
                F.put(self.prop('jar', k % 3), u + 0.13, v - 0.45 + k * 0.22, 1.635, 0)
        self._wall_clock(F, 'front', U * 0.5, h - 0.6)
        F.cam('table', (U - 0.7, -V + 0.6, 1.55), (-0.3, tv + 0.4, 0.8), 22)

    def _p_jar(self, k):
        m = self.m
        P = K.Prop(f'jar{k}')
        col = ('fab_red', 'fab_mustard', 'fab_green')[k]
        P.cyl((0, 0, 0.09), 0.06, 0.18, m('glass_dark') if k == 2 else m('enamel'), n=12)
        P.cyl((0, 0, 0.19), 0.062, 0.03, m(col), n=12)
        return P.mesh(bevel=0.003)

    def _dress_classroom(self, F, E, e):
        U, V, h = F.U, F.V, F.h
        m = self.m
        bw = min(3.6, 2 * U - 1.6)
        u, v, _ = F.at_wall('back', 0.0)
        F.box(u, v - 0.03, 1.55, bw + 0.12, 0.05, 1.32, m('dark_wood'))
        x, y = F.xy(u, v - 0.058)
        nx, ny = F.xy(0, -1)
        F.p.card((x, y, 1.55), (nx, ny, 0), bw, 1.2, self.art('chalkboard', rough=0.3))
        F.box(u, v - 0.09, 0.93, bw, 0.08, 0.03, m('dark_wood'))
        F.used['back'].append((-bw / 2, bw / 2, 'furniture'))
        self._wall_clock(F, 'back', 0.0 if h < 3.3 else bw / 2 + 0.6, h - 0.45)
        F.put(self.prop('desk', E['desk']), U * 0.5, V - 1.4, 0, 180)
        F.put(self.prop('chair', E['desk_chair'], E['chair_col']), U * 0.5, V - 0.68, 0, 180)
        F.put(self.prop('books'), U * 0.5 - 0.4, V - 1.4, 0.77, 10)
        F.put(self.prop('ball', 'fab_blue'), U * 0.5 + 0.45, V - 1.4, 0.92, scale=(0.15, 0.15, 0.15))   # a globe
        if e == '1800s':
            F.put(self.prop('lamp', 'candle'), U * 0.5 + 0.1, V - 1.6, 0.77, 180)
        F.mark('teacher', -0.9, V - 0.9, 0, 180)
        F.mark('teacher_desk', U * 0.5, V - 0.68, 0, 180, sit=True)
        pitch = 1.75 if E['student'] == 'bench' else 1.2
        rows = []
        vv = V - 2.6
        while vv > -V + 0.95:
            rows.append(vv)
            vv -= 1.05
        cols = []
        uu = -U + 0.95
        while uu <= U - 0.95:
            cols.append(uu)
            uu += pitch
        off = (U - 0.95 - cols[-1]) / 2 if cols else 0.0
        for r_, rv in enumerate(rows):
            for c_, cu in enumerate(cols):
                F.put(self.prop('student', E['student']), cu + off, rv, 0, 0)
                F.mark(f'desk_{r_}_{c_}', cu + off, rv - 0.3, 0, 0, sit=True)
        F.card_on('right', 0.0, 1.6, 1.4, 0.9, self.art('wall_map'), frame=m('dark_wood'))
        F.card_on('left', -V + 1.2, 1.7, 0.5, 0.68, self.art(E['poster']))
        F.cam('front', (-U + 0.8, V - 0.75, 2.0), (0.4 * U, -V, 0.85), 22)
        F.cam('back', (-0.5, -V + 0.6, 1.8), (0.2, V, 1.5), 22)

    # ================================================================= STREETS
    def street(self, name, era='1920s', style='paris', length=60.0, seed=1):
        """A street of one era and city style (paris, london, main, modern): a road between sidewalks, a row of
        buildings on each side (shops at street level with awnings and signs, windows lit or dark), street lamps, trees,
        parked cars of the era, and the street furniture of its city."""
        e = era_of(era)
        E = ERAS[e]
        S = STYLES[style]
        p = Place(self, name, 'street', e)
        r = random.Random(seed)
        m = self.m
        road, walk = S['road_w'], S['walk']
        yb = road / 2 + walk
        Lx = length / 2 + 14
        p.ground((0, 0, -0.07), (400.0, 400.0, 0.1), m('pavement'))
        p.ground((0, 0, -0.03), (2 * Lx + 30, road, 0.06), m('cobbles' if E['road'] == 'cobbles' else 'asphalt'))
        for s in (-1, 1):
            p.box((0, s * (road / 2 + walk / 2), 0.075), (2 * Lx + 30, walk, 0.15), m('pavement'))
        if E['road'] == 'asphalt':
            x = -Lx
            while x < Lx:
                p.ground((x, 0, 0.003), (2.4, 0.12, 0.012), m('white'))
                x += 5.0
        signs = [f'sign_{style}_{k}' for k in range(6)]
        r.shuffle(signs)
        for s in (-1, 1):   # s = -1: the south row, facing +y; s = 1: the north row, facing -y
            widths = []
            while sum(widths) < 2 * Lx + 1.0:
                widths.append(r.uniform(*S['bw']))
            k = (2 * Lx + 1.0) / sum(widths)
            x = -Lx - 0.5
            for i, bw in enumerate(widths):
                self._building(p, x, bw * k, s * yb, -s, style, e, r, signs[(i * 2 + (s > 0)) % 6])
                x += bw * k
        for s in (-1, 1):   # close the street's ends with a building across each
            fx = s * (Lx + 0.5)
            p.box((fx + s * 6.0, 0, 9.0), (12.0, 2 * yb + 24, 18.0), m(S['fronts'][0]))
            for k in range(4):
                for j in range(6):
                    p.card((fx - s * 0.02, -yb + 1.5 + j * (2 * yb - 3) / 5, 1.8 + k * 3.3), (-s, 0, 0), 1.1, 1.7,
                           m('win_lit' if r.random() < 0.4 else 'win_dark'))
        # lamps along both kerbs, arms over the road
        lstyle = E['street_lamp']
        hx, hz = self.STREET_HEAD[lstyle]
        k = 0
        x = -length / 2 + 3.0
        while x < length / 2:
            for s in (-1, 1):
                xx = x + (S['lamps'] / 2 if s > 0 else 0.0)
                if xx > length / 2:
                    continue
                y = s * (road / 2 + 0.45)
                p.put(self.prop('street_lamp', lstyle), xx, y, 0.15, 90.0 if s < 0 else -90.0)
                ly = y - s * hx
                p.point(f'lamp{k}', xx, ly, 0.15 + hz - 0.05, col=(1.0, 0.82, 0.55), street=220.0, radius=0.15)
                k += 1
            x += S['lamps']
        if S['trees']:
            x = -length / 2 + 5.0
            i = 0
            while x < length / 2:
                for s in (-1, 1):
                    self.tree(p, x + (S['trees'] / 2 if s > 0 else 0), s * (road / 2 + 1.5), 6.5 if style == 'paris' else 5.5, seed=i * 2 + (s > 0))
                    i += 1
                x += S['trees']
        # parked cars along the kerbs
        cars = E['cars']
        paints = ['car_black', 'car_maroon', 'car_green', 'car_navy', 'car_cream'] if e in ('1800s', '1920s', '1940s') else \
                 (['car_teal', 'car_pink', 'car_red', 'car_white', 'car_blue'] if e == '1960s' else ['car_silver', 'car_white', 'car_blue', 'car_red', 'car_black'])
        for i, (cx, s) in enumerate(((-length / 2 + 9, -1), (-4.0, 1), (7.5, -1), (length / 2 - 12, 1))):
            st = cars[i % len(cars)]
            p.put(self.prop('car', st, paints[i % len(paints)]), cx, s * (road / 2 - 1.25), 0.0, 180.0 if s > 0 else 0.0)
        # the city's own street furniture
        if style == 'paris':
            p.put(self.prop('column'), 12.0, -(road / 2 + 1.9), 0.15)
            for k2, cx in enumerate((6.0, 8.2)):
                p.put(self.prop('cafe_table'), cx, -(road / 2 + walk - 1.0), 0.15, 0)
                p.mark(f'cafe{k2 + 1}', cx, -(road / 2 + walk - 1.0) + 0.55, 0.15, 180, sit=True)
        elif style == 'london':
            p.put(self.prop('phone_booth'), -6.0, -(road / 2 + 1.2), 0.15, 0)
            p.put(self.prop('postbox'), 3.0, road / 2 + 0.9, 0.15, 180)
        elif style == 'main':
            p.put(self.prop('hydrant'), -2.0, -(road / 2 + 0.6), 0.15)
            p.put(self.prop('bench'), 9.0, road / 2 + walk - 0.8, 0.15, 180)
        else:
            for cx in (-8.0, 12.0):
                p.put(self.prop('bench'), cx, -(road / 2 + walk - 0.9), 0.15, 0)
        p.card((-length / 2 + 0.6, -(yb - 0.02), 3.3), (0, 1, 0), 0.9, 0.24, self.art(f'street_{style}'))
        # marks and cameras
        for i, x in enumerate((-12.0, 0.0, 12.0)):
            p.mark(f'walk_s{i + 1}', x, -(road / 2 + walk / 2), 0.15, 0)
            p.mark(f'walk_n{i + 1}', x, road / 2 + walk / 2, 0.15, 180)
        p.mark('road', 0.0, 0.0, 0.0, 90)
        ew = walk / 2
        p.cam('along', (-length / 2 + 9.5, -(road / 2 + walk - 1.0), 1.65), (length / 2, -(road / 2 - 1.0), 2.6), 22)   # by the shop fronts
        p.cam('road', (-length / 2 + 4, 0.0, 1.7), (length / 2, 0.0, 3.0), 24)
        p.cam('across', (-3.0, -(road / 2 + ew), 1.6), (2.0, yb + 2.0, 4.5), 20)
        p.cam('high', (-length / 2 + 2, 0.5, 6.5), (length / 2 - 10, 0.0, 1.0), 22)
        p.finish()
        return p

    def _building(self, p, x0, bw, yf, facing, style, e, r, sign):
        """One building of a street row: its front from x0 to x0+bw on the line y=yf, facing +y (facing=1) or -y."""
        m = self.m
        S = STYLES[style]
        fm = m(r.choice(S['fronts']))
        n, h0, hs, wsz, sill_off, cols, rows, frame, lint = {
            'paris': (r.choice((4, 5)), 4.2, 3.1, (1.15, 2.1), 0.45, 2, 3, 'white_wood', None),
            'london': (3, 3.2, 3.0, (1.0, 1.75), 0.85, 2, 2, 'white_wood', 'stone'),
            'main': (r.choice((2, 2, 3)), 4.4, 3.4, (1.0, 1.8), 0.9, 2, 2, 'cream_paint', 'stone'),
            'modern': (r.randint(4, 7), 4.6, 3.3, (0.0, 1.7), 0.9, 3, 1, 'frame_dark', None)}[style]
        H = h0 + (n - 1) * hs
        T = 0.3
        Y = (lambda v: yf + facing * v)
        a, b = (x0, Y(-T / 2)), (x0 + bw, Y(-T / 2))
        nrm = (0, facing)
        bays = max(2, int(round(bw / {'paris': 2.7, 'london': 2.4, 'main': 2.6, 'modern': 3.2}[style])))
        holes, wins = [], []
        shop = r.random() < S['shop']
        if shop:
            sx0, sx1 = 0.45, bw - 1.75
            holes += [(sx0, sx1, 0.45, h0 - 1.15), (bw - 1.5, bw - 0.4, 0.0, min(2.8, h0 - 0.9))]
        else:
            dbay = r.randrange(bays)
            for i in range(bays):
                c = bw * (i + 0.5) / bays
                if i == dbay:
                    holes.append((c - 0.55, c + 0.55, 0.0, min(2.7, h0 - 0.6)))
                elif style != 'modern':
                    wins.append((c - wsz[0] / 2, c + wsz[0] / 2, sill_off if style != 'paris' else 0.9, (sill_off if style != 'paris' else 0.9) + wsz[1]))
        for k in range(1, n):
            z0 = h0 + (k - 1) * hs + sill_off
            if style == 'modern':
                wins.append((0.6, bw - 0.6, z0, z0 + wsz[1]))
            else:
                for i in range(bays):
                    c = bw * (i + 0.5) / bays
                    wins.append((c - wsz[0] / 2, c + wsz[0] / 2, z0, z0 + wsz[1]))
        holes += wins
        wall(p, a, b, 0.0, H, T, fm, holes)
        for s0, s1, z0, z1 in wins:
            window(p, a, b, nrm, s0, s1, z0, z1, T, cols if style != 'modern' else max(2, int((s1 - s0) / 1.6)), rows, m(frame), m('glass'), og=0.05,
                   back=m('win_lit' if r.random() < 0.5 else 'win_dark'), sill=m('stone') if style != 'modern' else None,
                   lintel=m(lint) if lint else None)
            if style == 'paris' and z0 > h0:   # a little iron balcony rail on every upper window
                L, u, rot = seg(a, b)
                sm = (s0 + s1) / 2
                p.box(on_wall(a, u, nrm, sm, z0 - 0.02, T / 2 + 0.2), (s1 - s0 + 0.3, 0.4, 0.05), m('stone'), rot=rot)
                p.box(on_wall(a, u, nrm, sm, z0 + 0.85, T / 2 + 0.38), (s1 - s0 + 0.3, 0.03, 0.04), m('iron'), rot=rot)
                for k in range(int((s1 - s0 + 0.3) / 0.12) + 1):
                    p.box(on_wall(a, u, nrm, s0 - 0.15 + k * 0.12, z0 + 0.43, T / 2 + 0.38), (0.015, 0.015, 0.82), m('iron'), rot=rot)
        L, u, rot = seg(a, b)
        if shop:   # the shop: a big window with mullions, a glass door, an awning, the sign board
            window(p, a, b, nrm, sx0, sx1, 0.45, h0 - 1.15, T, max(2, int((sx1 - sx0) / 1.2)), 1, m('door_green' if style == 'paris' else 'door_black'
                                                                                                 if style == 'london' else 'cream_paint'),
                   m('glass'), og=0.05, back=m('win_lit'))
            dz = min(2.8, h0 - 0.9)
            p.box(on_wall(a, u, nrm, bw - 0.95, dz / 2, 0.02), (1.06, 0.05, dz - 0.02), m('glass'), rot=rot)
            for (ss, zz, sw, sz) in ((bw - 1.45, dz / 2, 0.08, dz), (bw - 0.45, dz / 2, 0.08, dz), (bw - 0.95, dz - 0.05, 1.1, 0.1),
                                     (bw - 0.95, 0.15, 1.1, 0.3)):
                p.box(on_wall(a, u, nrm, ss, zz, 0.03), (sw, 0.06, sz), m('door_black'), rot=rot)
            p.card(on_wall(a, u, nrm, bw - 0.95, dz / 2, -T - 0.2), (0, facing, 0), 1.3, dz + 0.2, m('win_lit'))
            aw = m({'paris': 'awning_red', 'london': 'awning_green', 'main': 'awning_blue', 'modern': 'awning_cream'}[style] if r.random() < 0.6 else
                   r.choice(('awning_red', 'awning_green', 'awning_blue', 'awning_cream')))
            if style != 'modern':
                p.beam(on_wall(a, u, nrm, (sx0 + sx1) / 2 - (sx1 - sx0 + 0.3) / 2, h0 - 0.75, T / 2),
                       on_wall(a, u, nrm, (sx0 + sx1) / 2 - (sx1 - sx0 + 0.3) / 2, h0 - 1.35, T / 2 + 1.4), 0.04, 0.04, m('iron'))
                p.beam(on_wall(a, u, nrm, (sx0 + sx1) / 2 + (sx1 - sx0 + 0.3) / 2, h0 - 0.75, T / 2),
                       on_wall(a, u, nrm, (sx0 + sx1) / 2 + (sx1 - sx0 + 0.3) / 2, h0 - 1.35, T / 2 + 1.4), 0.04, 0.04, m('iron'))
                P0 = on_wall(a, u, nrm, (sx0 + sx1) / 2, h0 - 0.72, T / 2 + 0.03)
                P1 = on_wall(a, u, nrm, (sx0 + sx1) / 2, h0 - 1.32, T / 2 + 1.45)
                p.beam(P0, P1, sx1 - sx0 + 0.36, 0.04, aw)
                p.box(on_wall(a, u, nrm, (sx0 + sx1) / 2, h0 - 1.42, T / 2 + 1.45), (sx1 - sx0 + 0.36, 0.03, 0.22), aw, rot=rot)
            sz_ = 0.5 if style != 'main' else 0.7
            p.box(on_wall(a, u, nrm, (sx0 + sx1) / 2, h0 - 0.38, T / 2 + 0.03), (min(sx1 - sx0, 4.0) + 0.1, 0.06, sz_ + 0.06), m('door_black'), rot=rot)
            p.card(on_wall(a, u, nrm, (sx0 + sx1) / 2, h0 - 0.38, T / 2 + 0.065), (0, facing, 0), min(sx1 - sx0, 4.0), sz_, self.art(sign, rough=0.4))
        else:
            dbay_c = [((s0 + s1) / 2, z1) for (s0, s1, z0, z1) in holes if z0 == 0.0]
            for (c, dz) in dbay_c[:1]:
                dc = m(r.choice(('door_red', 'door_blue', 'door_black', 'door_green')))
                p.box(on_wall(a, u, nrm, c, dz / 2, 0.0), (1.06, 0.06, dz - 0.01), dc, rot=rot)
                for (pz, ph) in ((dz * 0.28, dz * 0.36), (dz * 0.72, dz * 0.38)):
                    for px in (-0.24, 0.24):
                        p.box(on_wall(a, u, nrm, c + px, pz, 0.04), (0.36, 0.02, ph), dc, rot=rot)
                p.cyl(on_wall(a, u, nrm, c + 0.38, 1.05, 0.06), 0.03, 0.05, m('brass'), axis='y', n=10)
                if style == 'london':   # steps up to the door, and its railings
                    for k in range(2):
                        top = 0.15 + 0.17 * (k + 1)
                        dep = 0.9 - 0.3 * k
                        p.box(on_wall(a, u, nrm, c, top / 2, T / 2 + dep / 2), (1.6, dep, top), m('stone'), rot=rot)
        # bands, cornice, roof
        L, u, rot = seg(a, b)
        if style != 'modern':
            for k in range(1, n):
                z = h0 + (k - 1) * hs
                p.box(on_wall(a, u, nrm, bw / 2, z - 0.05, T / 2 + 0.03), (bw, 0.12, 0.16), m('stone'), rot=rot)
        p.box(on_wall(a, u, nrm, bw / 2, H - 0.2, T / 2 + 0.12), (bw, 0.32, 0.4), m('stone') if style != 'modern' else fm, rot=rot)
        D = 10.0
        p.box(((x0 + x0 + bw) / 2, Y(-0.9 - (D - 0.9) / 2), H / 2), (bw - 0.02, D - 0.9, H), fm)
        for xe in (x0 + 0.15, x0 + bw - 0.15):
            p.box((xe, Y(-0.6), H / 2), (0.3, 0.6, H), fm)
        cx = x0 + bw / 2
        if style == 'paris':   # a mansard of slate with a dormer over every bay
            p.box((cx, Y(-D / 2), H + 1.6), (bw - 0.02, D, 3.2), m('slate'), taper=(1.0, 0.55))
            for i in range(bays):
                c = x0 + bw * (i + 0.5) / bays
                p.box((c, Y(-0.95), H + 1.2), (1.0, 0.9, 1.5), fm)
                p.box((c, Y(-0.95), H + 2.15), (1.2, 1.0, 0.5), m('slate'), taper=(0.04, 1.0))
                p.box((c, Y(-0.49), H + 1.15), (0.7, 0.03, 1.0), m('white_wood'))
                p.card((c, Y(-0.47), H + 1.15), (0, facing, 0), 0.58, 0.88, m('win_lit' if r.random() < 0.4 else 'win_dark'))
            p.box((x0 + 0.7, Y(-D * 0.45), H + 3.6), (0.8, 1.6, 1.6), fm)
        else:
            p.box((cx, Y(-(D + 0.3) / 2), H + 0.12), (bw - 0.02, D - 0.3, 0.24), m('slate') if style == 'london' else m('concrete'))
            ph = {'london': 0.8, 'main': 1.0, 'modern': 0.6}[style]
            p.box((cx, Y(-0.15), H + ph / 2), (bw, T, ph), fm)
            p.box((cx, Y(-0.12), H + ph + 0.05), (bw + 0.02, T + 0.12, 0.1), m('stone') if style != 'modern' else m('steel'))
            if style == 'london':
                for xe in (x0 + 0.2, x0 + bw - 0.2):
                    p.box((xe, Y(-D * 0.4), H + 1.4), (0.5, 1.4, 1.6), fm)
                    for k in range(3):
                        p.cyl((xe, Y(-D * 0.4) - 0.4 + k * 0.4, H + 2.35), 0.1, 0.3, m('roof_tiles'), n=10)

    # ================================================================= COUNTRYSIDE
    def country(self, name, era='1930s', crop='wheat', farm=True, camp=False, seed=3):
        """Open country: a dirt road along x, a wheat field (or grass) behind a fence, poplars and trees, hills; a farm
        (farmhouse, barn, haystacks, a cart or a truck) and/or an army camp (tents, sandbags, crates, a flagpole, trucks)."""
        e = era_of(era)
        E = ERAS[e]
        p = Place(self, name, 'country', e)
        r = random.Random(seed)
        m = self.m
        p.ground((0, 0, -0.07), (900.0, 900.0, 0.1), m('grass'))
        p.ground((0, 0, -0.035), (320.0, 4.5, 0.06), m('dirt'))
        hills = K.collection(f'{name}_hills', parent=self.nl)
        for i in range(9):   # hills all round, far off (not inked)
            a = i * 2 * math.pi / 9 + r.uniform(-0.15, 0.15)
            dd = r.uniform(170, 300)
            s = r.uniform(50, 90)
            K.place(self.prop('ball', 'hill'), hills, (p.ox + dd * math.cos(a), dd * math.sin(a), -s * 0.4), 0, scale=(s, s * 0.8, s * 0.42))
        if crop == 'wheat':
            wc = self.art('wheat_card', alpha=True, rough=0.8)
            y = 4.3
            while y < 34.0:
                x = -36.0
                while x < 36.0:
                    p.G.card((p.ox + x + 1.5, y, 0.5), (0, 1, 0), 3.0, 1.0, wc)
                    x += 2.9
                y += 0.55
            x = -36.0
            while x < 36.0:
                y = 4.3
                while y < 34.0:
                    p.G.card((p.ox + x, y + 1.5, 0.5), (1, 0, 0), 3.0, 1.0, wc)
                    y += 2.9
                x += 0.75
            p.ground((0.0, 19.0, -0.01), (72.0, 30.0, 0.04), m('dirt'))
        x = -45.0
        while x <= 45.0:   # a fence between the road and the field
            p.box((x, 2.8, 0.55), (0.12, 0.12, 1.2), m('planks'))
            if x < 45.0:
                for z in (0.55, 0.95):
                    p.box((x + 1.25, 2.8, z), (2.5, 0.05, 0.12), m('planks'))
            x += 2.5
        x = -42.0
        i = 0
        while x < 42.0:
            self.tree(p, x, -4.0, r.uniform(10.0, 13.0), seed=i, poplar=True)
            x += 9.0
            i += 1
        for (tx, ty) in ((-34, -12), (-8, -14), (30, 12), (-36, 30)):
            self.tree(p, tx, ty, r.uniform(6.5, 8.5), seed=40 + i)
            i += 1
        if farm:
            self._farmhouse(p, -22.0, -18.0, e, r)
            self._barn(p, -5.0, -27.0)
            for (hx, hy) in ((8.0, -20.0), (11.5, -23.5)):
                p.put(self.prop('haystack'), hx, hy, 0)
            st = 'cart' if e == '1800s' else ('truck1940' if e == '1940s' else 'car1920')
            p.put(self.prop('car', st, 'car_black'), 3.0, -19.0, 0, 200)
            p.point('porch_lamp', -22.0, -14.35, 2.45, col=(1.0, 0.75, 0.45), street=25.0, radius=0.1)
            p.mark('porch', -22.0, -13.2, 0.3, 0)
            p.mark('barn', -5.0, -21.6, 0.0, 0)
            p.cam('farm', (-12.0, -4.0, 1.7), (-22.0, -18.0, 3.2), 24)
        if camp:
            cx0 = 18.0
            for row, ty in enumerate((-14.0, -20.0)):
                for k in range(4):
                    p.put(self.prop('tent'), cx0 + k * 4.2, ty, 0, 0)
                    p.mark(f'tent{row}_{k}', cx0 + k * 4.2, ty + 2.4, 0, 0)
            for (sx, sy, rot) in ((cx0 - 3.0, -26.0, 0), (cx0 + 0.0, -26.0, 0), (cx0 + 3.0, -26.0, 0), (cx0 - 4.5, -24.0, 90)):
                p.put(self.prop('sandbags'), sx, sy, 0, rot)
            for (bx, by) in ((cx0 + 15.5, -16.0), (cx0 + 15.5, -17.0), (cx0 + 16.4, -16.4)):
                p.put(self.prop('crate'), bx, by, 0, r.uniform(-10, 10))
            p.put(self.prop('crate'), cx0 + 15.9, -16.4, 0.6, 15)
            for (bx, by) in ((cx0 + 14.2, -19.0), (cx0 + 14.9, -19.2), (cx0 + 14.5, -19.8)):
                p.put(self.prop('barrel'), bx, by, 0)
            p.put(self.prop('flagpole'), cx0 + 6.3, -24.5, 0)
            p.put(self.prop('table', 'field', 'mid_wood'), cx0 + 6.3, -9.0, 0, 0)
            p.card((cx0 + 6.3, -9.0, 0.745), (0, 0, 1), 1.2, 0.7, self.art('wall_map'))
            for (cu, cv, rot) in ((cx0 + 6.3, -8.35, 180), (cx0 + 6.3, -9.65, 0)):
                p.put(self.prop('chair', 'wood', 'mid_wood'), cu, cv, 0, rot)
                p.mark(f'map_table{1 if rot else 2}', cu, cv, 0, rot, sit=True)
            truck = 'cart' if e == '1800s' else ('truck1940' if e in ('1940s', '1960s', 'modern') else 'car1920')
            for k, tx in enumerate((cx0 + 22.0, cx0 + 27.0)):
                p.put(self.prop('car', truck, 'car_green'), tx, -12.0 - k * 4.5, 0, 90)
            p.mark('camp', cx0 + 6.3, -12.0, 0, 0)
            p.cam('camp', (cx0 - 6.0, -6.0, 1.8), (cx0 + 10.0, -20.0, 1.4), 22)
        p.mark('road_w', -10.0, 0.0, 0, -90)
        p.mark('road_e', 10.0, 0.0, 0, 90)
        p.mark('field', -5.0, 9.0, 0, 180)
        p.cam('road', (-30.0, -0.6, 1.6), (30.0, 1.0, 2.2), 24)
        p.cam('field', (-6.0, 6.2, 1.35), (6.0, 30.0, 2.0) if not farm else (-22.0, -18.0, 3.0), 22)
        p.cam('wide', (-38.0, 22.0, 12.0) if farm else (4.0, 6.0, 9.0), (-12.0, -18.0, 0.0) if farm else (27.0, -18.0, 0.0), 22)
        p.finish()
        return p

    def _farmhouse(self, p, cx, cy, e, r):
        """A two-storey farmhouse facing +y: white walls, windows lit or dark, a tiled roof, a chimney, a porch."""
        m = self.m
        w, d, hh = 10.0, 7.0, 6.0
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
        T = 0.3
        front = [(2.0, 3.2, 0.9, 2.4), (6.8, 8.0, 0.9, 2.4), (1.4, 2.6, 3.9, 5.2), (4.4, 5.6, 3.9, 5.2), (7.4, 8.6, 3.9, 5.2)]
        door = (4.5, 5.5, 0.0, 2.2)
        a, b = (x0, y1 - T / 2), (x1, y1 - T / 2)
        wall(p, a, b, 0, hh, T, m('render_white'), front + [door])
        for (s0, s1, z0, z1) in front:
            window(p, a, b, (0, 1), s0, s1, z0, z1, T, 2, 2, m('white_wood'), m('glass'), og=0.05,
                   back=m('win_lit' if r.random() < 0.5 else 'win_dark'), sill=m('stone'))
        L, u, rot = seg(a, b)
        p.box(on_wall(a, u, (0, 1), 5.0, 1.1, 0.02), (0.98, 0.05, 2.18), m('door_green'), rot=rot)
        p.card(on_wall(a, u, (0, 1), 5.0, 1.1, -T - 0.2), (0, 1, 0), 1.4, 2.4, m('win_lit'))
        for (aa, bb) in (((x0, y0 + T / 2), (x1, y0 + T / 2)),):
            wall(p, aa, bb, 0, hh, T, m('render_white'))
        for xx in (x0 + T / 2, x1 - T / 2):
            wall(p, (xx, y0 + T), (xx, y1 - T), 0, hh, T, m('render_white'), [(2.4, 3.4, 3.9, 5.0)])
            window(p, (xx, y0 + T), (xx, y1 - T), (-1 if xx < cx else 1, 0), 2.4, 3.4, 3.9, 5.0, T, 2, 2, m('white_wood'), m('glass'),
                   back=m('win_dark'), sill=m('stone'))
        p.box((cx, cy, hh + 1.5), (w + 0.8, d + 0.8, 3.0), m('roof_tiles'), taper=(1.0, 0.04))
        p.box((cx, cy, hh - 0.05), (w, d, 0.1), m('render_white'))
        p.box((x0 + 1.2, cy, hh + 2.2), (0.8, 0.8, 3.0), m('brick'))
        p.box((cx, y1 + 0.9, 2.75), (3.2, 1.9, 0.12), m('roof_tiles'))
        for px in (cx - 1.45, cx + 1.45):
            p.box((px, y1 + 1.7, 1.35), (0.12, 0.12, 2.7), m('white_wood'))
        p.box((cx, y1 + 0.9, 0.1), (3.2, 1.9, 0.2), m('stone'))

    def _barn(self, p, cx, cy):
        m = self.m
        w, d, hh = 12.0, 8.0, 4.5
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
        T = 0.25
        a, b = (x0, y1 - T / 2), (x1, y1 - T / 2)
        wall(p, a, b, 0, hh, T, m('barn_red'), [(4.0, 8.0, 0.0, 3.6)])
        L, u, rot = seg(a, b)
        for s in (5.0, 7.0):
            p.box(on_wall(a, u, (0, 1), s, 1.8, 0.0), (1.98, 0.06, 3.58), m('barn_red'), rot=rot)
            p.beam(on_wall(a, u, (0, 1), s - 0.95, 0.1, 0.04), on_wall(a, u, (0, 1), s + 0.95, 3.5, 0.04), 0.12, 0.04, m('white'))
            p.beam(on_wall(a, u, (0, 1), s - 0.95, 3.5, 0.04), on_wall(a, u, (0, 1), s + 0.95, 0.1, 0.04), 0.12, 0.04, m('white'))
        wall(p, (x0, y0 + T / 2), (x1, y0 + T / 2), 0, hh, T, m('barn_red'))
        for xx in (x0 + T / 2, x1 - T / 2):
            wall(p, (xx, y0 + T), (xx, y1 - T), 0, hh, T, m('barn_red'))
        p.box((cx, cy, hh + 1.75), (w + 0.6, d + 0.6, 3.5), m('zinc'), taper=(1.0, 0.04))
        p.box((cx, cy, hh - 0.05), (w, d, 0.1), m('barn_red'))
        p.box((cx, y1 + 0.02, hh + 0.9), (1.4, 0.06, 1.2), m('dark_wood'))
