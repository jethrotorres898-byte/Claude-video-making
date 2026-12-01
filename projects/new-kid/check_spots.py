"""Checks that nobody stands inside furniture: for every actor and bystander in shots.json whose shot lives in this
.blend, at their spot and every 25 cm along each walk and run, it looks straight down at the spot and at a ring
around it (about a body's width) and reports anything solid there. Feet must be on bare floor.
Usage: blender --background <school.blend | university.blend | sets.blend> --python check_spots.py"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stage  # noqa: E402

sc = bpy.context.scene
blend = stage.blend_name()
RING = 0.2   # metres from the centre of the feet: the body's half-width


def height_at(dg, x, y, zf):
    """The top of whatever is at (x, y), measured from the floor height zf (0 = bare floor), and what it is."""
    hit, loc, _, _, ob, _ = sc.ray_cast(dg, Vector((x, y, zf + 2.3)), Vector((0, 0, -1)), distance=2.4)
    return (loc.z - zf, ob.name) if hit else (0.0, '')


def spots(s):
    for a in s['actors'] + s.get('extras', []):
        x, y, z = a['at']
        yield a['who'], (x, y), z
        for act in a.get('acts', []):
            if act[0] in ('walk', 'run'):
                for p, q in zip(act[2], act[2][1:]):
                    n = max(1, int(math.dist(p, q) / 0.25))
                    for i in range(n + 1):
                        yield a['who'], (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n), z


problems = 0
for name, s in stage.SHOTS.items():
    if s['blend'] != blend:
        continue
    stage.setup(sc, s, 0.25)
    # what the shot hides (a chair taken away) must not count: out of the viewport too, for the ray casts
    gone = [x for x in (bpy.data.objects.get(n) or bpy.data.collections.get(n) for n in s.get('hide', [])) if x]
    for x in gone:
        x.hide_viewport = True
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bad_here = 0
    for who, (x, y), zf in spots(s):
        centre, cname = height_at(dg, x, y, zf)
        ring = [height_at(dg, x + RING * math.cos(2 * math.pi * k / 12), y + RING * math.sin(2 * math.pi * k / 12), zf) for k in range(12)]
        worst = max(ring, key=lambda r: r[0])
        if centre > 0.06 or worst[0] > 0.12:
            bad_here += 1
            if bad_here <= 6:
                print(f'BAD  {name:13s} {who:12s} ({x:7.2f}, {y:7.2f})  under the feet {centre:.2f} m ({cname}), '
                      f'tallest around {worst[0]:.2f} m ({worst[1]})')
    for x in gone:
        x.hide_viewport = False
    problems += bad_here
    print(f'{"ok  " if not bad_here else "BAD "} {name}: {bad_here} bad spots', flush=True)
print('PROBLEMS', problems)
