"""Renders the suggested camera views of the school for checking, at any time of day.
Usage: blender --background school.blend --python render_views.py -- <out_dir> area/cam[@time],... [scale] [samples]
time is morning (the default), noon, sunset or night; with @time the file name ends in _<time>.
TREES=1 also shows the school's front trees in shots from inside (they are always in shots outside)."""
import json
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import kit3d as K  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out, views = args[0], args[1].split(',')
scale = float(args[2]) if len(args) > 2 else 0.5
samples = int(args[3]) if len(args) > 3 else 16
os.makedirs(out, exist_ok=True)
info = json.load(open(os.path.join(HERE, 'school_marks.json')))
sc = bpy.context.scene
sc.render.resolution_percentage = int(scale * 100)
sc.eevee.taa_render_samples = samples
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
for v in views:
    spec, _, when = v.partition('@')
    area, name = spec.split('/')
    c = info['cams'][area][name]
    cam.location = c['pos']
    cam.rotation_euler = (Vector(c['tgt']) - Vector(c['pos'])).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = c['lens']
    cd.clip_start, cd.clip_end = 0.1, 1500
    trees = area == 'exterior' or os.environ.get('TREES') == '1'
    K.show_areas(sc, area, extra=('Trees',) if trees else ())
    for ob in bpy.data.objects:   # every light of the areas on show (hidden areas take theirs away)
        if ob.type == 'LIGHT':
            ob.hide_render = False
    K.time_of_day(sc, when or 'morning', inside=area != 'exterior')
    sc.render.filepath = os.path.join(out, f'{area}_{name}' + (f'_{when}' if when else '') + '.png')
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print('rendered', v, round(time.time() - t0, 1), 's')
