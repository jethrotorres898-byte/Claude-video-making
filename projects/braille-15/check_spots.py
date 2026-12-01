"""Checks that no character stands inside furniture. For every cast spot (from `edit.py --spots`) that belongs to
this .blend, it looks straight down at the spot and at a ring around it (about a body's width) and reports anything
solid there: a standing character's spot must be bare floor, a seated character's must be a seat (and nothing
taller around it).
Usage: blender --background <school.blend | sets.blend> --python check_spots.py -- spots.json"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

spots = json.load(open(sys.argv[sys.argv.index('--') + 1]))
blend = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()


def height_at(x, y, zf):
    """The top of whatever is at (x, y), measured from the floor height zf (0 = bare floor)."""
    hit, loc, _, _, ob, _ = sc.ray_cast(dg, Vector((x, y, zf + 2.3)), Vector((0, 0, -1)), distance=2.4)
    return (loc.z - zf, ob.name) if hit else (0.0, '')


problems = 0
for s in spots:
    if s['blend'] != blend:
        continue
    x, y, zf = s['at']
    centre, cname = height_at(x, y, zf)
    ring = []
    for k in range(10):
        a = 2 * math.pi * k / 10
        ring.append(height_at(x + 0.17 * math.cos(a), y + 0.17 * math.sin(a), zf))
    worst = max(ring, key=lambda r: r[0])
    if s['legs'] == 'sit':
        bad = not (0.3 <= centre <= 0.6) or worst[0] > 0.62
        why = f'seat height {centre:.2f} m, tallest around {worst[0]:.2f} m'
    else:
        bad = centre > 0.06 or worst[0] > 0.3
        why = f'under the feet {centre:.2f} m ({cname}), tallest around {worst[0]:.2f} m ({worst[1]})'
    if bad:
        problems += 1
    print('BAD ' if bad else 'ok  ', s['shot'], s['name'], [round(v, 2) for v in s['at']], s['legs'], '-', why)
print('PROBLEMS', problems)
