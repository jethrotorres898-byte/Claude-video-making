"""The ten characters in the style the user picked (design 15, 'retro': flat colour, no outline, dot eyes, stick
limbs), each with their own body shape, standing on the school's front path at sunset: a group shot and a full-length
shot of each. Usage: blender --background projects/school3d/school.blend --python projects/redesign/retro_cast.py --
<out_dir> [scale] [names] [samples]"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import cast3d  # noqa: E402
import jax3d  # noqa: E402
import kit3d as K  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
scale = float(args[1]) if len(args) > 1 else 0.45
names = args[2].split(',') if len(args) > 2 and args[2] not in ('', 'all') else cast3d.RETRO
samples = int(args[3]) if len(args) > 3 else 16
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
sc.eevee.taa_render_samples = samples
sc.render.use_freestyle = os.environ.get('BG_LINES', '0') != '0'
nl = K.no_lines(sc)
cc = bpy.data.collections.new('Cast3D')
nl.children.link(cc)
K.show_areas(sc, 'exterior', extra=('Trees',))
for ob in bpy.data.objects:
    if ob.type == 'LIGHT':
        ob.hide_render = False
K.time_of_day(sc, 'sunset', inside=False)
jax3d.FIT.update(gain=1.55, floor=0.06, shade=0.22, rim=0.55, flatness=0.78)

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


def stand(key, spot, facing):
    made = cast3d.build(key, cc, at=tuple(spot), facing=facing, style='retro')
    bpy.context.view_layer.update()
    top = max((ob.matrix_world @ Vector(c)).z for ob in made if ob.type == 'MESH' for c in ob.bound_box)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(spot.x, spot.y, spot.z + 0.01))
    sh = bpy.context.object
    sh.scale = (0.6 * top / 1.3, 0.4 * top / 1.3, 1)
    sh.rotation_euler = (0, 0, math.radians(facing))
    sh.data.materials.append(m)
    for c in sh.users_collection:
        c.objects.unlink(sh)
    cc.objects.link(sh)
    return top - spot.z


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


def facing_to(spot, campos, turn=0.0):
    d = Vector(campos) - spot
    return math.degrees(math.atan2(d.x, -d.y)) + turn


if os.environ.get('GROUP', '1') == '1':   # everyone together: the grown-ups and the big ones behind
    cpos = Vector((0.0, -13.2, 1.5))
    # the six students in front; the four grown-ups behind, in the gaps between them
    front = [k for k in ('brock', 'jax', 'maya', 'benny', 'priya', 'kenji') if k in names]
    back = [k for k in ('hale', 'moore', 'banks', 'earl') if k in names]
    for i, k in enumerate(front):
        x = (i - (len(front) - 1) / 2) * 0.95
        spot = Vector((x, -7.6 + 0.06 * abs(x), 0.0))
        stand(k, spot, facing_to(spot, cpos, -5 * x))
    for i, k in enumerate(back):
        x = (-1.9, -0.95, 0.95, 1.9)[i] if len(back) == 4 else (i - (len(back) - 1) / 2) * 1.0
        spot = Vector((x, -6.4 + 0.06 * abs(x), 0.0))
        stand(k, spot, facing_to(spot, cpos, -5 * x))
    shoot(os.path.join(out, 'retro_group.png'), cpos, (0.0, -6.6, 0.95), 34, (1920, 1080), fstop=4.0,
          focus=(Vector((0, -7.0, 0.9)) - cpos).length)

SPOT = Vector((1.4, -7.4, 0.0))
DIR = Vector((0.54, -0.84, 0.0)).normalized()
for k in (names if os.environ.get('INDIV', '1') == '1' else []):
    for ob in list(cc.objects):
        bpy.data.objects.remove(ob)
    tall = stand(k, SPOT, math.degrees(math.atan2(DIR.x, -DIR.y)) - 18)
    lens = 30
    dist = max(1.32, tall) / (0.7 * 2 * math.tan(math.atan(18 / lens)))
    pos = SPOT + DIR * dist + Vector((0, 0, max(1.32, tall) * 0.55))
    shoot(os.path.join(out, f'retro_{k}.png'), pos, SPOT + Vector((0, 0, tall * 0.5)), lens, (1080, 1920), fstop=2.8,
          focus=(pos - (SPOT + Vector((0, 0, tall * 0.5)))).length)
print('done')
