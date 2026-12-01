"""Jax's 'fit' look (lib/jax3d.py): drawn flat, but lit by the scene he stands in, the way RicksClips' flat cast sits
in its 3D world. Renders the same figure in three lights (a dark hallway with one warm lamp, a classroom in the
morning sun, the school's front path at sunset), plus a close-up in the hallway. One pass each, through the scene's
own film look, so the figure and the world share their light, shadows and grade.

Usage: blender --background projects/school3d/school.blend --python projects/redesign/fit.py --
         <out_dir> [scale] [scenes] [samples]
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
scale = float(args[1]) if len(args) > 1 else 0.6
samples = int(args[3]) if len(args) > 3 else 24
LOOK = os.environ.get('LOOK', 'fit')
os.makedirs(out, exist_ok=True)

# each scene: the area on show, the time of day, where he stands, the camera (pos, target, lens), how bright the
# room's own lights are, and any extra lamps (a warm one for the night hallway, a cool rim from the dark behind him)
SCENES = {
    # after hours: the ceiling lights off (ceiling: their glow, fill: their light), one warm lamp, blue night behind
    'night_hall': dict(area='hallway', time='night', inside=True, spot=(5.2, 10.45, 0.0),
                       cam=((7.55, 9.75, 1.12), (1.0, 10.75, 0.92), 32), fill=0.03, ceiling=0.04, exposure=-0.1,
                       fstop=1.4, fit=dict(gain=1.2, flatness=0.5, shade=0.35, rim=0.9),
                       lamps=[dict(pos=(6.6, 9.55, 2.25), energy=190, color=(1.0, 0.62, 0.3), size=0.5),
                              dict(pos=(3.4, 11.1, 2.3), energy=110, color=(0.4, 0.58, 1.0), size=0.8)]),
    'night_close': dict(area='hallway', time='night', inside=True, spot=(5.2, 10.45, 0.0), close=True, fill=0.03,
                        ceiling=0.04, exposure=-0.1, cam=((7.55, 9.75, 1.12), (1.0, 10.75, 0.92), 32),
                        fit=dict(gain=1.2, flatness=0.5, shade=0.35, rim=0.9),
                        lamps=[dict(pos=(6.6, 9.55, 2.25), energy=190, color=(1.0, 0.62, 0.3), size=0.5),
                               dict(pos=(3.4, 11.1, 2.3), energy=110, color=(0.4, 0.58, 1.0), size=0.8)]),
    'class_morning': dict(area='class104', time='morning', inside=True, spot=(19.9, 3.0, 0.0),
                          cam=((21.3, 2.2, 1.15), (16.5, 5.6, 0.95), 26), fill=1.0, fstop=2.0, lamps=[]),
    'front_sunset': dict(area='exterior', time='sunset', inside=False, spot=(1.4, -7.4, 0.0),
                         cam=((2.75, -9.5, 1.1), (-0.4, -3.2, 1.35), 28), fill=1.0, fstop=2.8, lamps=[]),
}
only = args[2].split(',') if len(args) > 2 and args[2] not in ('', 'all') else list(SCENES)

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


def contact_material():
    m = bpy.data.materials.new('contact')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.02, 0.02, 0.03, 1)
    b.inputs['Roughness'].default_value = 1.0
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
    return m


CONTACT = contact_material()
extra = []
for name in only:
    S = SCENES[name]
    for ob in list(jc.objects):
        bpy.data.objects.remove(ob)
    for ob in extra:
        bpy.data.objects.remove(ob)
    extra = []
    K.show_areas(sc, S['area'], extra=('Trees',) if S['area'] == 'exterior' else ())
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT':
            ob.hide_render = False
    K.time_of_day(sc, S['time'], inside=S['inside'])
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT' and 'base' in ob:
            ob.data.energy *= S['fill']
    for m in bpy.data.materials:   # the ceiling and its light panels' own glow
        if (m.get('ceiling_glow') or m.name == 'light') and m.node_tree and 'Principled BSDF' in m.node_tree.nodes:
            m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value *= S.get('ceiling', 1.0)
    sc.view_settings.exposure += S.get('exposure', 0.0)
    spot = Vector(S['spot'])
    cpos, ctgt, lens = (Vector(S['cam'][0]), Vector(S['cam'][1]), S['cam'][2])
    for i, L in enumerate(S['lamps']):
        lo = bpy.data.objects.new(f'lamp{i}', bpy.data.lights.new(f'lamp{i}', 'AREA'))
        sc.collection.objects.link(lo)
        lo.data.energy, lo.data.color, lo.data.size = L['energy'], L['color'], L['size']
        lo.location = L['pos']
        lo.rotation_euler = (spot + Vector((0, 0, 0.9)) - lo.location).to_track_quat('-Z', 'Y').to_euler()
        extra.append(lo)
    d = cpos - spot
    facing = math.degrees(math.atan2(d.x, -d.y)) - 18
    fwd = (ctgt - cpos).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    key = (-fwd * 0.55 - right * 0.55 + Vector((0, 0, 0.62))).normalized()
    jax3d.FIT.update(dict(gain=1.55, floor=0.06, shade=0.22, rim=0.55, flatness=0.78), **S.get('fit', {}))
    figure = jax3d.build(LOOK, jc, at=tuple(spot), facing=facing, key=tuple(key), gaze=-0.55, head_turn=10)
    P = jax3d.LOOKS[LOOK]
    tall = P['shoe_h'] + P['leg'] + P['torso'] + P['neck'] + P['head_r'] * 2.0
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(spot.x, spot.y, spot.z + 0.01))
    sh = bpy.context.object
    sh.scale = (0.62 * tall / 1.3, 0.42 * tall / 1.3, 1)
    sh.rotation_euler = (0, 0, math.radians(facing))
    sh.data.materials.append(CONTACT)
    for c in sh.users_collection:
        c.objects.unlink(sh)
    jc.objects.link(sh)
    cd.dof.use_dof = False
    if S.get('close'):
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1080
        head = spot + Vector((0, 0, P['shoe_h'] + P['leg'] + P['torso'] + P['neck'] + P['head_r'] * 0.8))
        dirc = cpos - head
        dirc.z = 0
        dirc.normalize()
        dist = P['head_r'] * 7.5
        cam.location = head + dirc * dist + Vector((0, 0, P['head_r'] * 0.15))
        cam.rotation_euler = (head - Vector((0, 0, P['head_r'] * 0.9)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cd.lens = 50
        cd.dof.use_dof = True
        cd.dof.aperture_fstop, cd.dof.focus_distance = 2.0, dist
    else:
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
        cam.location = cpos
        cam.rotation_euler = (ctgt - cpos).to_track_quat('-Z', 'Y').to_euler()
        cd.lens = lens
        if S.get('fstop'):   # the background softly out of focus, so the eye goes to him
            cd.dof.use_dof = True
            cd.dof.aperture_fstop = S['fstop']
            cd.dof.focus_distance = (spot + Vector((0, 0, 0.8)) - cpos).length
    cd.clip_start, cd.clip_end = 0.05, 1500
    sc.render.resolution_percentage = int(scale * 100)
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = 'PNG', 'RGB'
    sc.render.filepath = os.path.join(out, f'{LOOK}_{name}.png')
    bpy.ops.render.render(write_still=True)
    print('rendered', name, flush=True)
print('done')
