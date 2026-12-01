"""Renders the still background of every shot in shots.json that lives in this .blend (the school, the university or
this video's sets), with nobody in it but the shot's still bystanders (`extras`: the crowd at the race, drawn in
the cast's style with no ink, just like the actors): through the shot's camera, at its time of day, with ink lines, a
little larger than the frame so the edit can push in. Writes <out>/<shot>.png.
Usage: blender --background <school.blend | university.blend | sets.blend> --python bg.py -- <out_dir> [shots] [scale] [samples]"""
import os
import sys

import bpy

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
samples = int(args[3]) if len(args) > 3 else 32
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
blend = stage.blend_name()
jax3d.FIT.update(gain=1.55, floor=0.06, shade=0.22, rim=0.55, flatness=0.78)   # as in actors.py


def extras(s):
    """The shot's still bystanders, standing where they are told, heads turned (yaw to their left, pitch down)."""
    if not s.get('extras'):
        return []
    cc = bpy.data.collections.get('Extras') or K.collection('Extras', parent=K.no_lines(sc))
    made = []
    for i, a in enumerate(s['extras']):
        R = rig3d.Rig(a['who'], cc, name=f"x{s['name'][:8]}_{i}", expr=a.get('expr'))
        R.place(0, a['at'][:2], a['facing'], z=a['at'][2])
        R.rest(0)
        R.look(0, a.get('yaw', 0.0), a.get('pitch', 0.0))
        made += R.objects
    sc.frame_set(0)
    return made


for name, s in stage.SHOTS.items():
    if s['blend'] != blend or (only and name not in only):
        continue
    stage.setup(sc, s, scale)
    crowd = extras(s)
    sc.eevee.taa_render_samples = samples
    sc.render.use_freestyle = os.environ.get('BG_LINES', '1') != '0'
    sc.render.film_transparent = False
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = 'PNG', 'RGB'
    sc.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)
    for ob in crowd:
        if ob.name in bpy.data.objects:
            bpy.data.objects.remove(ob)
    print('rendered', name, flush=True)
print('done')
