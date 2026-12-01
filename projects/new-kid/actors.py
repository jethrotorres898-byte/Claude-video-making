"""Renders the actors of every shot in shots.json that lives in this .blend: the retro cast (lib/cast3d.py, rigged by
lib/rig3d.py), animated as the shot's actions say, lit by the shot's own lights, through the same camera as its
background (bg.py), on a transparent film. Everything else in the set is a holdout, so nearer furniture still hides
them. Writes <out>/<shot>/####.png (RGBA, one per frame of the shot, plus a few for the dissolve) and
<out>/<shot>/feet.json (where each actor's feet are in the frame, for the soft contact shadows the edit draws).
Usage: blender --background <blend> --python actors.py -- <out_dir> [shots] [scale] [samples]"""
import json
import os
import random
import re
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stage  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import cast_new  # noqa: E402,F401  (this video's people, added to cast3d)
import jax3d  # noqa: E402
import kit3d as K  # noqa: E402
import rig3d  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
out = args[0]
only = set(args[1].split(',')) if len(args) > 1 and args[1] not in ('', 'all') else None
scale = float(args[2]) if len(args) > 2 else 1.0
samples = int(args[3]) if len(args) > 3 else 12
FPS = stage.FPS
WJ = json.load(open(os.path.join(HERE, 'words.json')))
sc = bpy.context.scene
sc.render.fps = FPS
blend = stage.blend_name()
nl = K.no_lines(sc) if 'near' in sc else None
jax3d.FIT.update(gain=1.55, floor=0.06, shade=0.22, rim=0.55, flatness=0.78)


def collection():
    cc = bpy.data.collections.get('Cast3D')
    if cc is None:
        cc = bpy.data.collections.new('Cast3D')
        (nl.children if nl else sc.collection.children).link(cc)
    for ob in list(cc.objects):
        bpy.data.objects.remove(ob)
    for a in list(bpy.data.actions):
        if a.users == 0:
            bpy.data.actions.remove(a)
    return cc


def animate(s, cc):
    t0 = s['t0']

    def F(t):
        return int(round((t - t0) * FPS))

    rigs = []
    rng = random.Random(len(s['name']))
    for i, a in enumerate(s['actors']):
        R = rig3d.Rig(a['who'], cc, name=f"{s['name'][:10]}_{i}", expr=a.get('expr'))
        R.place(0, a['at'][:2], a['facing'], z=a['at'][2])
        R.rest(0)
        busy = [(F(x[1]), F(x[2])) for x in a['acts'] if x[0] in ('point', 'hands_up')]
        yaw, pitch = 0.0, 0.0
        R.look(0, 0, 0)
        for act in a['acts']:
            kind = act[0]
            if kind in ('walk', 'run'):
                end = (R.walk if kind == 'walk' else R.run)(max(0, F(act[1])), act[2], speed=act[3])
                R.rest(end + 4)
            elif kind == 'idle':
                R.idle(max(0, F(act[1])), F(act[2]), skip=busy, phase=rng.random() * 3)
            elif kind == 'look':
                f = max(0, F(act[1]))
                R.look(max(0, f - 8), yaw, pitch)
                yaw, pitch = act[2], act[3]
                R.look(f, yaw, pitch)
            elif kind == 'point':
                R.point(F(act[1]), F(act[2]), side=act[3] if len(act) > 3 else 'R')
            elif kind == 'hands_up':
                R.hands_up(F(act[1]), F(act[2]))
            elif kind == 'talk':
                spans = [(w['s'] - t0, w['e'] - t0) for w in WJ['words'] if act[1] - 0.05 <= w['s'] <= act[2]]
                R.talk(spans)
        n = F(s['t1']) + 8
        R.blink([f for f in range(rng.randint(15, 50), n, rng.randint(75, 110))])
        rigs.append(R)
    return rigs


for name, s in stage.SHOTS.items():
    if s['blend'] != blend or (only and name not in only) or not s['actors']:
        continue
    cc = collection()
    cam = stage.setup(sc, s, scale)
    rigs = animate(s, cc)
    mine = {o for R in rigs for o in R.objects}
    changed = []
    keep = set(s.get('occluders', []))   # set pieces that must hide the actors (a holdout); the rest is left out
    for ob in sc.objects:   # only the actors and the shot's lights render: the set is the background's job
        if ob in mine or ob.type in ('LIGHT', 'CAMERA'):
            continue
        if ob.name in keep:
            if not ob.is_holdout:
                ob.is_holdout = True
                changed.append((ob, 'is_holdout', False))
        elif not ob.hide_render:
            ob.hide_render = True
            changed.append((ob, 'hide_render', False))
    sc.eevee.taa_render_samples = samples
    sc.render.use_freestyle = False
    sc.render.film_transparent = True
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = 'PNG', 'RGBA'
    n = int(round((s['t1'] - s['t0']) * FPS)) + 6
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    W = sc.render.resolution_x * sc.render.resolution_percentage / 100
    H = sc.render.resolution_y * sc.render.resolution_percentage / 100
    feet = []
    for f in range(n):
        sc.frame_set(f)
        row = []
        for R in rigs:
            p = R.ob.matrix_world.translation
            v = world_to_camera_view(sc, cam, p)
            row.append([round(v.x * W, 1), round((1 - v.y) * H, 1), round(v.z, 3)])
        feet.append(row)
    json.dump(dict(size=[W, H], feet=feet), open(os.path.join(d, 'feet.json'), 'w'))
    if os.environ.get('MID') == '1':   # a preview: just the shot's middle frame
        sc.frame_set(n // 2)
        sc.render.filepath = os.path.join(d, 'mid.png')
        bpy.ops.render.render(write_still=True)
    else:
        sc.frame_start, sc.frame_end = 0, n - 1
        sc.render.filepath = os.path.join(d, '')
        bpy.ops.render.render(animation=True)
    for ob, attr, val in changed:
        setattr(ob, attr, val)
    print('rendered', name, n, 'frames', flush=True)
print('done')
