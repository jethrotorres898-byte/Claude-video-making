"""The ten new characters (lib/cast3d.py) in the 3D school, lit by it: a group shot on the front path at sunset, and
a portrait of each in the ground-floor hallway after hours (one warm lamp, blue night behind). One pass each, through
the school's own film look, with ink lines on the world and contact shadows under their feet.

Usage: blender --background projects/school3d/school.blend --python projects/redesign/cast_school.py --
         <out_dir> [scale] [shots: group,portraits or names] [samples]
"""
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
scale = float(args[1]) if len(args) > 1 else 0.6
what = args[2].split(',') if len(args) > 2 and args[2] else ['group', 'portraits']
samples = int(args[3]) if len(args) > 3 else 24
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
sc.eevee.taa_render_samples = samples
sc.render.use_freestyle = os.environ.get('BG_LINES', '1') != '0'
nl = K.no_lines(sc)
cc = bpy.data.collections.new('Cast3D')
nl.children.link(cc)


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


def clear():
    for ob in list(cc.objects):
        bpy.data.objects.remove(ob)
    for ob in extra:
        bpy.data.objects.remove(ob)
    extra.clear()


def light_scene(area, when, inside, fill=1.0, ceiling=1.0, exposure=0.0, lamps=(), aim=Vector()):
    K.show_areas(sc, area, extra=('Trees',) if area == 'exterior' else ())
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT':
            ob.hide_render = False
    K.time_of_day(sc, when, inside=inside)
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT' and 'base' in ob:
            ob.data.energy *= fill
    for m in bpy.data.materials:
        if (m.get('ceiling_glow') or m.name == 'light') and m.node_tree and 'Principled BSDF' in m.node_tree.nodes:
            m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value *= ceiling
    sc.view_settings.exposure += exposure
    for i, L in enumerate(lamps):
        lo = bpy.data.objects.new(f'lamp{i}', bpy.data.lights.new(f'lamp{i}', 'AREA'))
        sc.collection.objects.link(lo)
        lo.data.energy, lo.data.color, lo.data.size = L['energy'], L['color'], L['size']
        lo.location = L['pos']
        lo.rotation_euler = (aim - lo.location).to_track_quat('-Z', 'Y').to_euler()
        extra.append(lo)


def stand(key, spot, facing, gaze=0.0):
    made = cast3d.build(key, cc, at=tuple(spot), facing=facing, gaze=gaze)
    B = dict(cast3d.BODIES[cast3d.CAST[key]['body']])
    tall = (B['shoe_h'] + B['leg'] * cast3d.CAST[key].get('tall', 1.0) + B['torso'] + B['neck'] + 2 * B['head_r'])
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(spot.x, spot.y, spot.z + 0.01))
    sh = bpy.context.object
    sh.scale = (0.55 * tall / 1.3, 0.38 * tall / 1.3, 1)
    sh.rotation_euler = (0, 0, math.radians(facing))
    sh.data.materials.append(CONTACT)
    for c in sh.users_collection:
        c.objects.unlink(sh)
    cc.objects.link(sh)
    return made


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


if 'group' in what:   # everyone on the front path at sunset: the adults behind, the students in front
    clear()
    jax3d.FIT.update(gain=1.55, floor=0.06, shade=0.22, rim=0.55, flatness=0.78)
    light_scene('exterior', 'sunset', False)
    cpos = Vector((0.0, -13.6, 1.55))
    back = ['hale', 'moore', 'rita', 'earl', 'banks', 'vance']
    front = ['maya', 'leo', 'priya', 'kenji']
    for i, k in enumerate(back):
        spot = Vector(((i - 2.5) * 1.0, -6.3 + 0.12 * abs(i - 2.5), 0.0))
        stand(k, spot, facing_to(spot, cpos, -6 * (i - 2.5)))
    for i, k in enumerate(front):
        spot = Vector(((i - 1.5) * 1.05, -7.7 + 0.1 * abs(i - 1.5), 0.0))
        stand(k, spot, facing_to(spot, cpos, -8 * (i - 1.5)))
    shoot(os.path.join(out, 'group_sunset.png'), cpos, (0.0, -6.5, 1.0), 34, (1920, 1080), fstop=4.0,
          focus=(Vector((0, -7.0, 1.0)) - cpos).length)

names = [w for w in what if w in cast3d.CAST] or (cast3d.ORDER if 'portraits' in what else [])
if names:   # one by one in the hallway after hours
    jax3d.FIT.update(gain=1.2, floor=0.06, shade=0.35, rim=0.9, flatness=0.5)
    spot = Vector((5.2, 10.45, 0.0))
    wide_cam = Vector((7.55, 9.75, 1.12))
    clear()
    light_scene('hallway', 'night', True, fill=0.03, ceiling=0.04, exposure=-0.1, aim=spot + Vector((0, 0, 0.9)),
                lamps=[dict(pos=(6.6, 9.55, 2.25), energy=190, color=(1.0, 0.62, 0.3), size=0.5),
                       dict(pos=(3.4, 11.1, 2.3), energy=110, color=(0.4, 0.58, 1.0), size=0.8)])
    for k in names:
        for ob in list(cc.objects):
            bpy.data.objects.remove(ob)
        stand(k, spot, facing_to(spot, wide_cam, -18))
        S = cast3d.CAST[k]
        B = dict(cast3d.BODIES[S['body']])
        r = B['head_r']
        hz = B['shoe_h'] + B['leg'] * S.get('tall', 1.0) + B['torso'] * S.get('tall', 1.0) ** 0.8 + B['neck'] + r * 0.74
        head = spot + Vector((0, 0, hz))
        dirc = wide_cam - head
        dirc.z = 0
        dirc.normalize()
        dist = r * 9.0
        pos = head + dirc * dist + Vector((0, 0, r * 0.1))
        shoot(os.path.join(out, f'portrait_{k}.png'), pos, head - Vector((0, 0, r * 1.2)), 50, (1080, 1080), fstop=2.0, focus=dist)
print('done')
