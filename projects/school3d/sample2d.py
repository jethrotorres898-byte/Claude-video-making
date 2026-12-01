"""Stands the 2D cast (pictures from cards2d.py or cards_old.py) in the 3D school and renders the sample shots. Each
character is a card that turns to face the camera, casts a real shadow, gets a soft contact shadow at the feet, and is
hidden behind nearer furniture naturally.

The cast stays flat and bright, exactly as painted (CAST=flat, the default): every shot renders twice, the school with
the characters invisible but casting their shadows, then the characters alone in plain colours (no film look, no
exposure, no lights) with everything else as a holdout, so nearer furniture still hides them; the second is laid over
the first. CAST=lit renders the cards in one pass, lit by the room instead.
Usage: blender --background school.blend --python sample2d.py -- <cards_dir> <out_dir> [samples]"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
cdir, out = args[0], args[1]
samples = int(args[2]) if len(args) > 2 else 32
os.makedirs(out, exist_ok=True)
info = json.load(open(os.path.join(cdir, os.environ.get('CARDS', 'cards.json'))))
sc = bpy.context.scene
sc.eevee.taa_render_samples = samples
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = int(float(os.environ.get('SCALE', '1')) * 100)   # SCALE=0.5 for quick checks
cd = bpy.data.cameras.new('cam')
cam = bpy.data.objects.new('cam', cd)
sc.collection.objects.link(cam)
sc.camera = cam
cast_coll = bpy.data.collections.new('Cast2D')
sc.collection.children.link(cast_coll)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'lib'))
import kit3d as K  # noqa: E402
if not sc.render.use_freestyle:
    K.outlines(sc)
K.exclude_from_lines(sc, cast_coll)


def card_material(name, path, flat=True):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(path, check_existing=False)
    t.extension = 'CLIP'
    t.interpolation = 'Cubic'
    if flat:   # pure emission of the painted colours: in the plain-colour cast pass, exactly the picture
        b.inputs['Base Color'].default_value = (0, 0, 0, 1)
        b.inputs['Emission Strength'].default_value = 1.0
    else:
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        b.inputs['Emission Strength'].default_value = 0.85
    nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 1.0
    b.inputs['Specular IOR Level'].default_value = 0.0
    try:
        m.surface_render_method = 'DITHERED'
    except AttributeError:
        m.blend_method = 'HASHED'
    if hasattr(m, 'use_transparent_shadow'):
        m.use_transparent_shadow = True
    return m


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
    mr.inputs['To Max'].default_value = 0.42
    nt.links.new(gr.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], b.inputs['Alpha'])
    try:
        m.surface_render_method = 'BLENDED'
    except AttributeError:
        m.blend_method = 'BLEND'
    return m


CONTACT = contact_material()
FLOOR_Z = list(sc.get('floors', [0.0]))   # the school's floor heights (saved by build_school.py)
# lunch on the cafeteria table: trays, a pizza slice, an apple, a milk carton
food = K.collection('Food')
FP = K.Prop('lunch')
for x in (-29.12, -28.48):
    y = 17.32
    FP.box((x, y, 0.775), (0.42, 0.3, 0.02), K.paint('trayc', (0.15, 0.4, 0.7), rough=0.35))
    FP.box((x - 0.06, y + 0.02, 0.795), (0.18, 0.14, 0.015), K.paint('pizza', (0.93, 0.68, 0.25), rough=0.6, bump=0.6, bump_scale=60),
           taper=(0.2, 1.0))
    FP.box((x - 0.06, y + 0.02, 0.8), (0.16, 0.12, 0.012), K.paint('sauce', (0.8, 0.2, 0.1), rough=0.5), taper=(0.2, 1.0))
    FP.cyl((x + 0.12, y + 0.06, 0.81), 0.035, 0.05, K.paint('applec', (0.75, 0.08, 0.06), rough=0.35, coat=0.5), n=16)
    FP.box((x + 0.12, y - 0.08, 0.83), (0.06, 0.06, 0.1), K.paint('milk', (0.95, 0.95, 0.95), rough=0.5), taper=(1.0, 0.4))
FP.build(food, bevel=0.004)


def lights_on():
    """Every light of the areas on show: show_areas() hides the rest of the school, and its lights with it."""
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT':
            ob.hide_render = False


def pixels(path):
    """An image file's pixels as stored (sRGB values 0..1, straight alpha), rows from the bottom."""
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


def render_cast(path, cards, contacts):
    """The cast alone, exactly as painted: plain sRGB colours (no film look, exposure or lights) on a transparent
    background, with everything else in the shot a holdout, so nearer furniture still hides the characters."""
    vs, r = sc.view_settings, sc.render
    keep = (vs.view_transform, vs.look, vs.exposure, vs.gamma, r.use_freestyle, r.film_transparent, r.image_settings.color_mode)
    vs.view_transform, vs.look, vs.exposure, vs.gamma = 'Standard', 'None', 0.0, 1.0
    r.use_freestyle, r.film_transparent, r.image_settings.color_mode = False, True, 'RGBA'
    changed = []
    for ob in sc.objects:
        if ob in cards:
            ob.visible_camera = True
        elif ob in contacts or ob.type == 'LIGHT' or ob.name.endswith('_glass'):   # see-through things hide nobody
            if not ob.hide_render:
                ob.hide_render = True
                changed.append((ob, 'hide_render'))
        elif not ob.is_holdout:
            ob.is_holdout = True
            changed.append((ob, 'is_holdout'))
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    for ob, attr in changed:
        setattr(ob, attr, False)
    for ob in cards:
        ob.visible_camera = False
    vs.view_transform, vs.look, vs.exposure, vs.gamma = keep[:4]
    r.use_freestyle, r.film_transparent, r.image_settings.color_mode = keep[4:]


# TIME picks the time of day (morning, noon, sunset, night; several, comma-separated, render each); SHOTS picks shots
TIMES = os.environ.get('TIME', 'morning').split(',')
FLAT = os.environ.get('CAST', 'flat') != 'lit'
CARD_GLOW = {'morning': 1.0, 'noon': 1.0, 'sunset': 0.8, 'night': 0.4}   # CAST=lit: how much the cards glow outside
ONLY = set(filter(None, os.environ.get('SHOTS', '').split(',')))
for shot, sd in info.items():
    if ONLY and shot not in ONLY:
        continue
    for ob in list(cast_coll.objects):
        bpy.data.objects.remove(ob)
    (pos, tgt, lens, fstop, focus) = sd['cam']
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    cd.clip_start, cd.clip_end = 0.1, 1500
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cd.dof.focus_distance = focus
    cards, contacts = [], []
    for c in sd['cards']:
        w, h = c['w'], c['h']
        fx, fy = c['foot']
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        pl = bpy.context.object
        # a w x h card standing in the x-z plane (facing -y), with the feet point at the origin; (u, vv) run 0..1 across the
        # image from its bottom-left, and the feet point (fx, fy) is given in image fractions from the top-left
        for v in pl.data.vertices:
            u, vv = v.co.x + 0.5, v.co.y + 0.5
            v.co = Vector(((u - fx) * w, 0.0, (vv - (1 - fy)) * h))
        pl.data.materials.append(card_material(f"{shot}_{c['name']}", c['image'], flat=FLAT))
        x, y, z = c['at']
        pl.location = (x, y, z)
        d = Vector(pos) - Vector((x, y, z))
        pl.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
        for col in pl.users_collection:
            col.objects.unlink(pl)
        cast_coll.objects.link(pl)
        cards.append(pl)
        if z > -0.05:   # a soft contact shadow under the feet (smaller on a stair step, so it fits the tread)
            on_floor = min(abs(z - f) for f in FLOOR_Z) < 0.02
            bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x, y, z + 0.012))
            sh = bpy.context.object
            sh.scale = (0.75 * h / 1.8 * (1 if on_floor else 0.66), 0.4 * h / 1.8 * (1 if on_floor else 0.55), 1)
            sh.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
            sh.data.materials.append(CONTACT)
            for col in sh.users_collection:
                col.objects.unlink(sh)
            cast_coll.objects.link(sh)
            contacts.append(sh)
    primary = sd['areas'][0] if sd['areas'][0] != 'Exterior' else 'exterior'
    K.show_areas(sc, primary, extra=('Trees',) if primary == 'exterior' or os.environ.get('TREES') == '1' else ())
    lights_on()
    for when in TIMES:
        K.time_of_day(sc, when, inside=primary != 'exterior')
        final = os.path.join(out, shot + (f'_{when}' if len(TIMES) > 1 or 'TIME' in os.environ else '') + '.png')
        if not FLAT:
            # lit cards keep their flat 2D look by glowing a little; outside after dark that glow drops
            glow = 0.85 * (CARD_GLOW[when] if primary == 'exterior' else 1.0)
            for ob in cards:
                ob.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = glow
            sc.render.filepath = final
            bpy.ops.render.render(write_still=True)
            print('rendered', shot, when)
            continue
        # 1: the school, the characters invisible but casting their shadows; 2: the characters as painted; 2 over 1
        for ob in cards:
            ob.visible_camera = False
        bg_path, cast_path = final[:-4] + '_bg.png', final[:-4] + '_cast.png'
        sc.render.filepath = bg_path
        bpy.ops.render.render(write_still=True)
        render_cast(cast_path, cards, contacts)
        bg, fg = pixels(bg_path), pixels(cast_path)
        a = fg[..., 3:4]
        save_pixels(np.dstack((fg[..., :3] * a + bg[..., :3] * (1 - a), np.ones(a.shape, np.float32))), final)
        if os.environ.get('KEEP_PASSES') != '1':
            os.remove(bg_path)
            os.remove(cast_path)
        print('rendered', shot, when)
print('done')
