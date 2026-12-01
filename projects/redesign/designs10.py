"""The ten 2D designs for Jax that fit the 3D world (lib/jax3d.py DESIGNS), each standing on the school's front path
at sunset, lit by it: a full-length shot and a close-up of each, through the same light and camera angle, for the
user to compare. One pass each, through the school's own film look, with ink lines on the world.

Usage: blender --background projects/school3d/school.blend --python projects/redesign/designs10.py --
         <out_dir> [scale] [designs] [samples]
Writes <out>/<design>_full.png and <design>_close.png.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import jax3d  # noqa: E402
import kit3d as K  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
scale = float(args[1]) if len(args) > 1 else 0.5
designs = args[2].split(',') if len(args) > 2 and args[2] not in ('', 'all') else jax3d.DESIGNS
samples = int(args[3]) if len(args) > 3 else 20
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
sc.eevee.taa_render_samples = samples
sc.render.use_freestyle = os.environ.get('BG_LINES', '1') != '0'
nl = K.no_lines(sc)
jc = bpy.data.collections.new('Jax3D')
nl.children.link(jc)
K.show_areas(sc, 'exterior', extra=('Trees',))
for ob in bpy.data.objects:
    if ob.type == 'LIGHT':
        ob.hide_render = False
K.time_of_day(sc, 'sunset', inside=False)

m = bpy.data.materials.new('contact')
m.use_nodes = True
nt = m.node_tree
b = nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.02, 0.02, 0.03, 1)
tc = nt.nodes.new('ShaderNodeTexCoord')
gr = nt.nodes.new('ShaderNodeTexGradient')
gr.gradient_type = 'SPHERICAL'
mp = nt.nodes.new('ShaderNodeMapping')
mp.inputs['Location'].default_value = (-0.5, -0.5, 0)
mp.inputs['Scale'].default_value = (2, 2, 2)
nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
nt.links.new(mp.outputs['Vector'], gr.inputs['Vector'])
mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs['To Max'].default_value = 0.5
nt.links.new(gr.outputs['Fac'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], b.inputs['Alpha'])
m.surface_render_method = 'BLENDED'
CONTACT = m

SPOT = Vector((1.4, -7.4, 0.0))
DIR = Vector((0.54, -0.84, 0.0)).normalized()   # from him towards the camera


def shoot(path, pos, tgt, lens, res, fstop=None, focus=None):
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.05, 1500
    cd.dof.use_dof = fstop is not None
    if fstop:
        cd.dof.aperture_fstop, cd.dof.focus_distance = fstop, focus
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = int(scale * 100)
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = 'PNG', 'RGB'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('rendered', os.path.basename(path), flush=True)


for d in designs:
    for ob in list(jc.objects):
        bpy.data.objects.remove(ob)
    P = jax3d.LOOKS[d]
    jax3d.FIT.update(gain=1.55, floor=0.06, shade=0.22, rim=0.55, flatness=0.78)
    facing = math.degrees(math.atan2(DIR.x, -DIR.y)) - 18
    jax3d.build(d, jc, at=tuple(SPOT), facing=facing, gaze=-0.4, head_turn=8)
    r = P['head_r']
    head_z = P['shoe_h'] + P['leg'] + P['torso'] + P['neck'] + r * 0.74
    tall = head_z + r * 1.25
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(SPOT.x, SPOT.y, 0.01))
    sh = bpy.context.object
    sh.scale = (0.62 * max(1.0, tall) / 1.3, 0.42 * max(1.0, tall) / 1.3, 1)
    sh.rotation_euler = (0, 0, math.radians(facing))
    sh.data.materials.append(CONTACT)
    for c in sh.users_collection:
        c.objects.unlink(sh)
    jc.objects.link(sh)
    # full length: he fills about 70% of the frame's height
    lens = 30
    dist = tall / (0.7 * 2 * math.tan(math.atan(18 / lens)))
    pos = SPOT + DIR * dist + Vector((0, 0, tall * 0.55))
    shoot(os.path.join(out, f'{d}_full.png'), pos, SPOT + Vector((0, 0, tall * 0.48)), lens, (1080, 1920), fstop=2.8,
          focus=(pos - (SPOT + Vector((0, 0, tall * 0.5)))).length)
    # close-up: head and shoulders
    head = SPOT + Vector((0, 0, head_z))
    dist = r * 8.0
    pos = head + DIR * dist + Vector((0, 0, r * 0.1))
    shoot(os.path.join(out, f'{d}_close.png'), pos, head - Vector((0, 0, r * 0.95)), 50, (1080, 1080), fstop=2.0, focus=dist)
print('done')
