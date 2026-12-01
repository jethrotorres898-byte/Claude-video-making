"""Renders the still background of every shot in shots.json that lives in this .blend (the school, or the period
sets): through the shot's camera, at its time of day, with ink outlines, a little larger than the frame (`over`) so
the edit can push the camera in without losing sharpness. Also renders the shot's depth (distance along the camera's
axis, 16-bit grey: 1 = 100 m), so the edit can stand the cast in the set and hide them behind nearer things.
Writes <out>/<shot>.png and <out>/<shot>_z.png.
Usage: blender --background <school.blend | sets.blend> --python bg.py -- shots.json <out_dir> [shot,shot,...] [scale] [samples]"""
import json
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import kit3d as K  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
shots = json.load(open(args[0]))
out = args[1]
only = set(args[2].split(',')) if len(args) > 2 and args[2] not in ('', 'all') else None
scale = float(args[3]) if len(args) > 3 else 1.0
samples = int(args[4]) if len(args) > 4 else 32
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
blend = os.path.splitext(os.path.basename(bpy.data.filepath))[0]   # 'school' or 'sets'
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam

depth_mat = bpy.data.materials.new('depth')   # emits the distance along the camera's axis, /100
depth_mat.use_nodes = True
nt = depth_mat.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
cdat = nt.nodes.new('ShaderNodeCameraData')
mul = nt.nodes.new('ShaderNodeMath')
mul.operation = 'MULTIPLY'
mul.inputs[1].default_value = 0.01
em = nt.nodes.new('ShaderNodeEmission')
outn = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(cdat.outputs['View Z Depth'], mul.inputs[0])
nt.links.new(mul.outputs[0], em.inputs['Color'])
nt.links.new(em.outputs[0], outn.inputs['Surface'])
far_world = bpy.data.worlds.new('far')
far_world.use_nodes = True
far_world.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1)
far_world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0

for name, s in shots.items():
    if s['blend'] != blend or (only and name not in only):
        continue
    c = s['cam']
    cam.location = c['pos']
    cam.rotation_euler = (Vector(c['tgt']) - Vector(c['pos'])).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = c['lens']
    cd.clip_start, cd.clip_end = 0.05, 1500
    over = s.get('over', 1.2)
    sc.render.resolution_x, sc.render.resolution_y = round(1080 * over), round(1920 * over)
    sc.render.resolution_percentage = int(scale * 100)
    # what's on show: an area of the school (and what it sees), or one of the period sets
    if 'near' in sc:   # a set with its own visibility map (the school, the university): show what the area sees
        K.show_areas(sc, s['area'], extra=('Trees',) if s['area'] == 'exterior' else ())
    else:   # the period sets: just the one set
        for col in sc.collection.children:
            col.hide_render = col.name != s['area'] and col.name not in ('NoLines',)
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT':
            ob.hide_render = False
    K.time_of_day(sc, s.get('time', 'morning'), inside=s.get('inside', True))
    sc.view_settings.exposure += s.get('exposure', 0.0)
    for ob in bpy.data.objects:   # a shot can turn a room's soft fill light ('fill' x) and its lamps and candles ('lamps' x) up or down
        if ob.type == 'LIGHT' and 'base' in ob:
            ob.data.energy *= s.get('fill', 1.0)
        elif ob.type == 'LIGHT' and 'street' in ob:
            ob.data.energy *= s.get('lamps', 1.0)
    # 1: the picture, with depth of field and ink lines
    cd.dof.use_dof = 'fstop' in c
    if cd.dof.use_dof:
        cd.dof.aperture_fstop = c['fstop']
        cd.dof.focus_distance = c['focus']
    sc.eevee.taa_render_samples = samples
    sc.render.use_freestyle = os.environ.get('BG_LINES', '1') != '0'   # BG_LINES=0: a quick preview without ink lines
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode, sc.render.image_settings.color_depth = 'PNG', 'RGB', '8'
    sc.render.filepath = os.path.join(out, name + '.png')
    bpy.ops.render.render(write_still=True)
    # 2: its depth: every surface emits its distance, no lines, no blur, the raw value
    vs = sc.view_settings
    keep = (vs.view_transform, vs.look, vs.exposure, sc.world)
    vs.view_transform, vs.look, vs.exposure = 'Raw', 'None', 0.0
    sc.world = far_world
    vl = sc.view_layers[0]
    vl.material_override = depth_mat
    cd.dof.use_dof = False
    sc.render.use_freestyle = False
    sc.eevee.taa_render_samples = 1
    sc.render.image_settings.color_mode, sc.render.image_settings.color_depth = 'BW', '16'
    sc.render.filepath = os.path.join(out, name + '_z.png')
    bpy.ops.render.render(write_still=True)
    vl.material_override = None
    vs.view_transform, vs.look, vs.exposure, sc.world = keep[0], keep[1], keep[2], keep[3]
    print('rendered', name, flush=True)
print('done')
