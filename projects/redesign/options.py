"""The five Jax redesigns (lib/jax3d.py) standing in the 3D school's ground-floor hallway at night: a wide shot and
a close-up of each, through the same cameras, for the user to compare.

The glowing looks (toon, noir, flat) render in two passes, like the 2D cast (projects/school3d/sample2d.py): the
school with the figure invisible but casting its shadow, then the figure alone in plain sRGB colours with everything
else a holdout, laid over the first. The clay and faceless looks are lit by the hallway and render in one pass.

Usage: blender --background projects/school3d/school.blend --python projects/redesign/options.py --
         <out_dir> [scale] [looks] [shots: wide,close] [samples]
Writes <out>/<look>_<shot>.png (and _bg / _cast for the two-pass looks, which post.py needs for the noir grade).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import jax3d  # noqa: E402
import kit3d as K  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
scale = float(args[1]) if len(args) > 1 else 0.6
LOOKS = args[2].split(',') if len(args) > 2 and args[2] not in ('', 'all') else ['toon', 'clay', 'faceless', 'noir', 'flat']
SHOTS = args[3].split(',') if len(args) > 3 and args[3] else ['wide', 'close']
samples = int(args[4]) if len(args) > 4 else 24
os.makedirs(out, exist_ok=True)

SPOT = Vector((5.2, 10.45, 0.0))          # where he stands in the hallway
CAM = Vector((7.55, 9.75, 1.12))          # the wide camera, looking down the hall past him
CAM_TGT = Vector((1.0, 10.75, 0.92))
LENS = 32

sc = bpy.context.scene
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
K.show_areas(sc, 'hallway')
for ob in bpy.data.objects:
    if ob.type == 'LIGHT':
        ob.hide_render = False
K.time_of_day(sc, 'night', inside=True)
for ob in bpy.data.objects:   # late at night: the hallway lights half down
    if ob.type == 'LIGHT' and 'base' in ob:
        ob.data.energy *= float(os.environ.get('FILL', '0.4'))
sc.eevee.taa_render_samples = samples
sc.render.use_freestyle = os.environ.get('BG_LINES', '1') != '0'
nl = K.no_lines(sc)
jc = bpy.data.collections.new('Jax3D')
nl.children.link(jc)


def pixels(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)


def save_pixels(a, path):
    h, w = a.shape[:2]
    im = bpy.data.images.new('composite', w, h, alpha=False)
    im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()
    bpy.data.images.remove(im)


def render(path):
    sc.render.filepath = path
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = 'PNG', 'RGB'
    bpy.ops.render.render(write_still=True)


def render_cast(path, figure):
    """The figure alone, in plain sRGB colours on a transparent background, everything else a holdout."""
    vs, r = sc.view_settings, sc.render
    keep = (vs.view_transform, vs.look, vs.exposure, vs.gamma, r.use_freestyle, r.film_transparent)
    vs.view_transform, vs.look, vs.exposure, vs.gamma = 'Standard', 'None', 0.0, 1.0
    r.use_freestyle, r.film_transparent = False, True
    changed = []
    for ob in sc.objects:
        if ob in figure:
            ob.visible_camera = True
        elif ob.type == 'LIGHT' or ob.name.endswith('_glass'):
            if not ob.hide_render:
                ob.hide_render = True
                changed.append((ob, 'hide_render'))
        elif not ob.is_holdout:
            ob.is_holdout = True
            changed.append((ob, 'is_holdout'))
    r.filepath = path
    r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGBA'
    bpy.ops.render.render(write_still=True)
    for ob, attr in changed:
        setattr(ob, attr, False)
    vs.view_transform, vs.look, vs.exposure, vs.gamma = keep[:4]
    r.use_freestyle, r.film_transparent = keep[4:]


def aim(pos, tgt, lens, fstop=None, focus=None):
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.05, 1500
    cd.dof.use_dof = fstop is not None
    if fstop:
        cd.dof.aperture_fstop, cd.dof.focus_distance = fstop, focus


# the key light the glowing looks shade from: from the camera's upper left
fwd = (CAM_TGT - CAM).normalized()
right = fwd.cross(Vector((0, 0, 1))).normalized()
key = (-fwd * 0.55 - right * 0.55 + Vector((0, 0, 0.62))).normalized()
d = CAM - SPOT
facing = math.degrees(math.atan2(d.x, -d.y)) - 18   # a three-quarter turn towards the camera
# a soft light from the camera's upper left, so the room-lit looks (clay, faceless) show their faces at night
kl = bpy.data.objects.new('jax_key', bpy.data.lights.new('jax_key', 'AREA'))
sc.collection.objects.link(kl)
kl.data.energy, kl.data.size, kl.data.color = float(os.environ.get('KEY', '45')), 1.2, (1.0, 0.93, 0.85)
kl.location = Vector((CAM.x - 0.6, 9.5, 2.1))   # up by the ceiling on the camera's left, inside the hall (y 9.3..11.5)
kl.rotation_euler = (SPOT + Vector((0, 0, 1.0)) - kl.location).to_track_quat('-Z', 'Y').to_euler()
# and a cool rim from behind him, to lift his outline off the dark hallway (RIM=0 turns it off)
rl = bpy.data.objects.new('jax_rim', bpy.data.lights.new('jax_rim', 'AREA'))
sc.collection.objects.link(rl)
rl.data.energy, rl.data.size, rl.data.color = float(os.environ.get('RIM', '0')), 0.8, (0.7, 0.8, 1.0)
rl.location = Vector((SPOT.x - 1.6, 11.0, 2.2))   # behind him, further down the hall
rl.rotation_euler = (SPOT + Vector((0, 0, 1.0)) - rl.location).to_track_quat('-Z', 'Y').to_euler()
for look in LOOKS:
    for ob in list(jc.objects):
        bpy.data.objects.remove(ob)
    figure = jax3d.build(look, jc, at=tuple(SPOT), facing=facing, key=tuple(key), gaze=-0.55, head_turn=10)
    figure = [ob for ob in figure]
    P = jax3d.LOOKS[look]
    glow = P['shade'] in ('cel', 'flat', 'noir')
    head_z = P['shoe_h'] + P['leg'] + P['torso'] + P['neck'] + P['head_r'] * 0.8
    for shot in SHOTS:
        if shot == 'wide':
            sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
            aim(CAM, CAM_TGT, LENS)
        else:
            sc.render.resolution_x, sc.render.resolution_y = 1080, 1080
            head = SPOT + Vector((0, 0, head_z))
            dirc = (CAM - head)
            dirc.z = 0
            dirc.normalize()
            dist = P['head_r'] * 7.5
            pos = head + dirc * dist + Vector((0, 0, P['head_r'] * 0.15))
            aim(pos, head - Vector((0, 0, P['head_r'] * 0.9)), 50, fstop=2.0, focus=dist)
        sc.render.resolution_percentage = int(scale * 100)
        final = os.path.join(out, f'{look}_{shot}.png')
        if not glow:
            render(final)
        else:
            for ob in figure:
                ob.visible_camera = False
            bg, cast = final[:-4] + '_bg.png', final[:-4] + '_cast.png'
            render(bg)
            render_cast(cast, set(figure))
            b, f = pixels(bg), pixels(cast)
            a = f[..., 3:4]
            save_pixels(np.dstack((f[..., :3] * a + b[..., :3] * (1 - a), np.ones(a.shape, np.float32))), final)
            for ob in figure:
                ob.visible_camera = True
        print('rendered', look, shot, flush=True)
print('done')
