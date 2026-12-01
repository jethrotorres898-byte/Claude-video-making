"""A quick test of lib/rig3d.py on a plain floor: Jax walks, Brock runs past, Priya stands and looks round.
Usage: blender --background --factory-startup --python rig_test.py -- <out_dir> [frames] [scale]"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import jax3d  # noqa: E402
import rig3d  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
frames = int(args[1]) if len(args) > 1 else 90
scale = float(args[2]) if len(args) > 2 else 0.4
os.makedirs(out, exist_ok=True)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'AgX'
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = int(scale * 100)
sc.eevee.taa_render_samples = 6
sc.render.fps = 30
w = bpy.data.worlds.new('w')
w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.45, 0.52, 0.66, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
sc.world = w
bpy.ops.mesh.primitive_plane_add(size=60)
fm = bpy.data.materials.new('floor')
fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.5, 0.46, 0.4, 1)
bpy.context.object.data.materials.append(fm)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sc.collection.objects.link(sun)
sun.data.energy = 3.5
sun.rotation_euler = Vector((0.5, 0.6, -0.62)).to_track_quat('-Z', 'Y').to_euler()
coll = bpy.data.collections.new('Cast')
sc.collection.children.link(coll)
jax3d.FIT.update(gain=1.55, floor=0.06, shade=0.22, rim=0.55, flatness=0.78)

jax = rig3d.Rig('jax', coll)
jax.rest(0)
end = jax.walk(0, [(-1.2, 0.6), (0.4, -0.2), (0.4, -1.4)], speed=1.1)
jax.rest(end + 3)
jax.blink([20, 70])
brock = rig3d.Rig('brock', coll)
brock.rest(0)
brock.run(0, [(2.6, 3.0), (-2.4, 1.6)], speed=3.0)
priya = rig3d.Rig('priya', coll)
priya.place(0, (-1.1, -0.9), 20)
priya.rest(0)
priya.idle(0, frames)
priya.look(0, 0, 0)
priya.look(25, 45, 5)
priya.look(55, -30, 0)
priya.point(40, 80, side='R')
jax.talk([(0.3, 0.6), (0.7, 1.0), (1.1, 1.5), (1.7, 2.1)])

cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = (0.8, -6.0, 1.5)
cam.rotation_euler = (Vector((0, 0.3, 0.75)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cd.lens = 30
sc.frame_start, sc.frame_end = 0, frames
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = os.path.join(out, 'f')
bpy.ops.render.render(animation=True)
print('done')
