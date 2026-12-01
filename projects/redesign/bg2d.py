"""Backgrounds for the 2D designs (lib/flat2d.py): the school's front path at sunset, through a full-length and a
close-up camera, rendered once (ink lines and all) with nobody in them. Next to each picture it saves where the feet
spot lands in the frame, how many pixels a metre is there, and which way the sun's shadows fall on screen, so
flat2d's compositing can stand a drawn card in the shot, tinted by the light, with its shadow on the ground.

Usage: blender --background projects/school3d/school.blend --python projects/redesign/bg2d.py -- <out_dir> [scale] [samples]
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import kit3d as K  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
scale = float(args[1]) if len(args) > 1 else 1.0
samples = int(args[2]) if len(args) > 2 else 32
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
sc.eevee.taa_render_samples = samples
sc.render.use_freestyle = os.environ.get('BG_LINES', '1') != '0'
K.show_areas(sc, 'exterior', extra=('Trees',))
for ob in bpy.data.objects:
    if ob.type == 'LIGHT':
        ob.hide_render = False
t = K.time_of_day(sc, 'sunset', inside=False)
sun = Vector(t['sun']).normalized()   # the direction the sunlight travels

SPOT = Vector((1.4, -7.4, 0.0))
DIR = Vector((0.54, -0.84, 0.0)).normalized()
TALL = 1.32
info = {'sun_color': list(t['sun_col']), 'spot': list(SPOT)}
for name, res, lens, pos, tgt, fstop in (
        ('full', (1080, 1920), 30, SPOT + DIR * (TALL / (0.7 * 2 * math.tan(math.atan(18 / 30)))) + Vector((0, 0, TALL * 0.55)),
         SPOT + Vector((0, 0, TALL * 0.48)), 2.8),
        ('close', (1080, 1080), 50, SPOT + DIR * 1.55 + Vector((0, 0, 1.12)), SPOT + Vector((0, 0, 0.92)), 2.0)):
    cam.location = pos
    cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.05, 1500
    cd.dof.use_dof = True
    cd.dof.aperture_fstop, cd.dof.focus_distance = fstop, (pos - (SPOT + Vector((0, 0, 0.8)))).length
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = int(scale * 100)
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = 'PNG', 'RGB'
    sc.render.filepath = os.path.join(out, f'bg_{name}.png')
    bpy.context.view_layer.update()
    W, H = round(res[0] * scale), round(res[1] * scale)

    def px(p):
        v = world_to_camera_view(sc, cam, p)
        return [v.x * W, (1 - v.y) * H]

    foot, head = px(SPOT), px(SPOT + Vector((0, 0, 1.0)))
    flat_sun = Vector((sun.x, sun.y, 0)).normalized()
    shadow_end = px(SPOT + flat_sun * 1.0)
    info[name] = dict(size=[W, H], foot=foot, metre_px=math.dist(foot, head), up=[head[0] - foot[0], head[1] - foot[1]],
                      shadow=[shadow_end[0] - foot[0], shadow_end[1] - foot[1]], sun_elev=math.degrees(math.asin(-sun.z)))
    bpy.ops.render.render(write_still=True)
    print('rendered', name, flush=True)
json.dump(info, open(os.path.join(out, 'bg2d.json'), 'w'), indent=1)
print('done')
