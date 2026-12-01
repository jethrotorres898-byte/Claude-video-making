"""Renders the cameras of a set built with lib/setkit.py (Zaxfacts' back lot, or a video's own sets) for checking.
Each shot shows only its place (and NoLines: the sun, flat ground), at a time of day.
Usage: blender --background zaxfacts.blend --python render_views.py -- <out_dir> place/cam[@time],... [scale] [samples]
       (views 'all': every camera of every place)"""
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
out = args[0]
scale = float(args[2]) if len(args) > 2 else 0.5
samples = int(args[3]) if len(args) > 3 else 16
os.makedirs(out, exist_ok=True)
info = json.load(open(os.path.splitext(bpy.data.filepath)[0] + '_marks.json'))
views = [f'{pl}/{c}' for pl in info['cams'] for c in info['cams'][pl]] if args[1] == 'all' else args[1].split(',')
sc = bpy.context.scene
sc.render.resolution_percentage = int(scale * 100)
sc.eevee.taa_render_samples = samples
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
for v in views:
    spec, _, when = v.partition('@')
    place, name = spec.split('/')
    c = info['cams'][place][name]
    cam.location = c['pos']
    cam.rotation_euler = (Vector(c['tgt']) - Vector(c['pos'])).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = c['lens']
    cd.clip_start, cd.clip_end = 0.1, 1500
    for col in sc.collection.children:
        col.hide_render = col.name not in (place, 'NoLines')
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT':
            ob.hide_render = False
    K.time_of_day(sc, when or 'morning', inside=info['places'][place]['inside'])
    sc.render.filepath = os.path.join(out, f'{place}_{name}' + (f'_{when}' if when else '') + '.png')
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print('rendered', v, round(time.time() - t0, 1), 's', flush=True)
