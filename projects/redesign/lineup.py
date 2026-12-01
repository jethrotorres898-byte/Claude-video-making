"""A quick look at the five Jax redesigns side by side on a plain floor (no school): for checking shapes and faces.
Usage: blender --background --factory-startup --python lineup.py -- <out.png> [scale] [looks] [cam: front|close|side]"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import jax3d  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
scale = float(args[1]) if len(args) > 1 else 0.5
looks = args[2].split(',') if len(args) > 2 and args[2] else ['toon', 'clay', 'faceless', 'noir', 'flat']
view = args[3] if len(args) > 3 else 'front'

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
sc = bpy.context.scene
try:
    sc.render.engine = 'BLENDER_EEVEE'
except TypeError:
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
sc.render.resolution_percentage = int(scale * 100)
sc.eevee.taa_render_samples = 16
w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.32, 0.34, 0.38, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
sc.world = w
bpy.ops.mesh.primitive_plane_add(size=40)
fl = bpy.context.object
fm = bpy.data.materials.new('floor')
fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.42, 0.4, 0.37, 1)
fl.data.materials.append(fm)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sc.collection.objects.link(sun)
sun.data.energy = 3.0
sun.rotation_euler = Vector((0.45, 0.6, -0.66)).to_track_quat('-Z', 'Y').to_euler()
area = bpy.data.objects.new('key', bpy.data.lights.new('key', 'AREA'))
sc.collection.objects.link(area)
area.data.energy, area.data.size = 600, 3.0
area.location = (-3, -5, 4)
area.rotation_euler = (Vector((0, 0, 1)) - area.location).to_track_quat('-Z', 'Y').to_euler()
coll = sc.collection
n = len(looks)
gap = 0.95
for i, lk in enumerate(looks):
    x = (i - (n - 1) / 2) * gap
    jax3d.build(lk, coll, at=(x, 0, 0), facing=-12 if view != 'side' else 70, gaze=-0.5)
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
span = n * gap   # back the camera off until the whole line fits
if view == 'close':
    cd.lens = 50
    dist = max(3.2, span / (2 * math.tan(math.atan(18 / 50))) * 1.08)
    cam.location, tgt = (0, -dist, 1.15), (0, 0, 1.05)
else:
    cd.lens = 42
    dist = max(6.5, span / (2 * math.tan(math.atan(18 / 42))) * 1.08)
    cam.location, tgt = (0, -dist, 1.0), (0, 0, 0.75)
cam.rotation_euler = (Vector(tgt) - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('done', len(bpy.data.objects), 'objects')
