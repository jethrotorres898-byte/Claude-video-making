"""Sets up a shot's stage in Blender, the same way for its background (bg.py) and its actors (actors.py): which part
of the school, the university or this video's sets is on show, the time of day, the room's lights (fill, the ceiling
panels' glow, extra lamps), the exposure, and the camera (with its depth of field), framed a little larger than the
video (`over`) so the edit can push in.

The story runs from 1985 to 1993, so the laptops built into the school's teacher desks and the university's dorm are
taken out, and so is the university's "Zaxford" branding, since it stands in for Princeton (in memory only; the
.blend files are never saved). A shot can also hide collections or single objects (`hide`) and add small props of
its own (`props`: a typewriter)."""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'lib'))
import kit3d as K  # noqa: E402

SHOTS = json.load(open(os.path.join(HERE, 'shots.json')))
FPS = 30
_extra = []    # objects this module added for the last shot (lamps, props)
_hidden = []   # objects it hid for the last shot
# (mesh name prefix, material): the faces to take out
ANACHRONISMS = [('teacher_desk', 'dark'), ('dorm', 'laptop'),
                # and the university's "Zaxford" pennant, banners and gate sign (here it stands in for Princeton)
                ('dorm', 'pennant_zaxford'), ('MainHall_trim', 'banner_zaxford'), ('Lecture_trim', 'banner_zaxford'),
                ('gate', 'sign_zaxford')]
_stripped = set()


def camera(sc):
    cam = sc.camera
    if cam is None or cam.name != 'shotcam':
        cd = bpy.data.cameras.new('shotcam')
        cam = bpy.data.objects.new('shotcam', cd)
        sc.collection.objects.link(cam)
        sc.camera = cam
    return cam


def strip_anachronisms():
    """Deletes the laptop faces from the meshes that have them built in (once per session)."""
    for me in bpy.data.meshes:
        for prefix, mat in ANACHRONISMS:
            if not me.name.startswith(prefix) or (me.name, mat) in _stripped:
                continue
            idx = [i for i, m in enumerate(me.materials) if m is not None and m.name == mat]
            _stripped.add((me.name, mat))
            if not idx:
                continue
            bm = bmesh.new()
            bm.from_mesh(me)
            gone = [f for f in bm.faces if f.material_index in idx]
            bmesh.ops.delete(bm, geom=gone, context='FACES')
            bm.to_mesh(me)
            bm.free()
            me.update()
            print('stage: took', len(gone), f'{mat} faces out of', me.name, flush=True)


def typewriter(sc, at, rot=0.0):
    """A 1980s typewriter (about 45 cm wide) standing at `at`, its keys towards +y turned by rot degrees, a sheet in it."""
    body = K.paint('tw_body', (0.13, 0.14, 0.15), rough=0.45, coat=0.3)
    keys = K.paint('tw_keys', (0.82, 0.8, 0.74), rough=0.5)
    roll = K.paint('tw_roll', (0.04, 0.04, 0.045), rough=0.6)
    paper = K.paint('tw_paper', (0.95, 0.94, 0.9), rough=0.8, var=0.02)
    P = K.Prop('typewriter')
    P.box((0, 0.02, 0.05), (0.44, 0.34, 0.1), body, taper=(0.96, 0.9))
    P.box((0, 0.13, 0.115), (0.36, 0.12, 0.03), keys)                      # the keys
    P.box((0, -0.08, 0.13), (0.42, 0.12, 0.08), body)                     # the carriage
    P.cyl((0, -0.08, 0.18), 0.03, 0.46, roll, axis='x', n=16)             # the platen
    P.box((0, -0.1, 0.3), (0.215, 0.004, 0.25), paper)                    # the sheet
    ob = P.build(sc.collection, loc=at, rot=rot, bevel=0.004)
    _extra.append(ob)
    return ob


def setup(sc, s, scale=1.0):
    """Shows the shot's area, lights it, and aims the camera. Returns the camera."""
    for ob in _extra:
        if ob.name in bpy.data.objects:
            bpy.data.objects.remove(ob)
    _extra.clear()
    for ob in _hidden:
        if ob.name in bpy.data.objects:
            ob.hide_render = False
    _hidden.clear()
    strip_anachronisms()
    if 'near' in sc:   # the school or the university: the area and what it sees
        K.show_areas(sc, s['area'], extra=('Trees',) if s['area'] == 'exterior' else ())
    else:              # this video's sets: just the one set (and the sun)
        for col in sc.collection.children:
            col.hide_render = col.name not in (s['area'], 'NoLines', 'Sun', 'Cast3D') and not (
                s['area'] == 'Museum' and col.name == 'MuseumGems')
        nl = bpy.data.collections.get('NoLines')
        for col in (nl.children if nl else ()):   # a set's own ground (no ink) shows only with it
            if col.name.endswith('Ground'):
                col.hide_render = col.name != s['area'] + 'Ground'
    for name in s.get('hide', []):
        col = bpy.data.collections.get(name)
        if col:
            col.hide_render = True
        ob = bpy.data.objects.get(name)
        if ob and not ob.hide_render:
            ob.hide_render = True
            _hidden.append(ob)
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT' and not ob.name.startswith('shotlamp'):
            ob.hide_render = False
    K.time_of_day(sc, s.get('time', 'morning'), inside=s.get('inside', True))
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT' and 'base' in ob:
            ob.data.energy *= s.get('fill', 1.0)
    for m in bpy.data.materials:   # the ceiling and its light panels' own glow
        if (m.get('ceiling_glow') or m.name == 'light') and m.node_tree and 'Principled BSDF' in m.node_tree.nodes:
            m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value *= s.get('ceiling', 1.0)
    sc.view_settings.exposure += s.get('exposure', 0.0)
    c = s['cam']
    aim = Vector(c['tgt'])
    for i, L in enumerate(s.get('lamps', [])):
        lo = bpy.data.objects.new(f'shotlamp{i}', bpy.data.lights.new(f'shotlamp{i}', 'AREA'))
        sc.collection.objects.link(lo)
        lo.data.energy, lo.data.color, lo.data.size = L['energy'], L['color'], L['size']
        lo.location = L['pos']
        lo.rotation_euler = (aim - lo.location).to_track_quat('-Z', 'Y').to_euler()
        _extra.append(lo)
    for pr in s.get('props', []):
        if pr['kind'] == 'typewriter':
            typewriter(sc, pr['at'], pr.get('rot', 0.0))
    cam = camera(sc)
    cam.location = c['pos']
    cam.rotation_euler = (Vector(c['tgt']) - Vector(c['pos'])).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = c['lens']
    cam.data.clip_start, cam.data.clip_end = 0.05, 1500
    cam.data.dof.use_dof = 'fstop' in c
    if 'fstop' in c:
        cam.data.dof.aperture_fstop, cam.data.dof.focus_distance = c['fstop'], c['focus']
    over = s.get('over', 1.2)
    sc.render.resolution_x, sc.render.resolution_y = round(1080 * over), round(1920 * over)
    sc.render.resolution_percentage = int(scale * 100)
    return cam


def blend_name():
    return os.path.splitext(os.path.basename(bpy.data.filepath))[0]


def blend_path(blend):
    root = os.path.abspath(os.path.join(HERE, '..', '..'))
    return {'school': os.path.join(root, 'projects', 'school3d', 'school.blend'),
            'university': os.path.join(root, 'projects', 'university3d', 'university.blend'),
            'sets': os.path.join(HERE, 'sets.blend')}[blend]
