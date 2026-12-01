"""The ten new characters (lib/cast3d.py) side by side on a plain floor, lit by a warm key, a cool fill and a rim:
for checking their shapes and faces quickly, before they go into the school.
Usage: blender --background --factory-startup --python cast_lineup.py -- <out.png> [scale] [names] [view: front|close]"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import cast3d  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
scale = float(args[1]) if len(args) > 1 else 0.5
names = args[2].split(',') if len(args) > 2 and args[2] not in ('', 'all') else cast3d.ORDER
view = args[3] if len(args) > 3 else 'front'
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'AgX'
try:
    sc.view_settings.look = 'AgX - Punchy'
except TypeError:
    pass
sc.render.resolution_x, sc.render.resolution_y = (2400, 900) if view == 'front' else (2400, 520)
sc.render.resolution_percentage = int(scale * 100)
sc.eevee.taa_render_samples = 16
w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.42, 0.5, 0.66, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.55
sc.world = w
bpy.ops.mesh.primitive_plane_add(size=60)
fl = bpy.context.object
fm = bpy.data.materials.new('floor')
fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.5, 0.46, 0.4, 1)
fl.data.materials.append(fm)
for nm, typ, energy, col, loc, size in (('key', 'AREA', 900, (1.0, 0.86, 0.7), (-4, -6, 5), 4.0),
                                        ('rim', 'AREA', 500, (0.6, 0.75, 1.0), (3, 5, 4), 3.0)):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, typ))
    sc.collection.objects.link(L)
    L.data.energy, L.data.color, L.data.size = energy, col, size
    L.location = loc
    L.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
n = len(names)
gap = 0.82
for i, k in enumerate(names):
    cast3d.build(k, sc.collection, at=((i - (n - 1) / 2) * gap, 0, 0), facing=-10)
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
if view == 'close':
    cam.location, tgt, cd.lens = (0, -9.0, 1.45), (0, 0, 1.3), 50
else:
    cam.location, tgt, cd.lens = (0, -10.5, 1.2), (0, 0, 0.88), 42
cam.rotation_euler = (Vector(tgt) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('done', len(bpy.data.objects), 'objects')
