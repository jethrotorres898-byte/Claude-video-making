"""The building kit for the 3D school (Blender; run inside `blender --background --python ...`): real-scale boxes and
cylinders with rounded (bevelled) edges, materials made from Poly Haven's photo-scanned textures (projects/school3d/tex,
mapped in metres so a brick is brick-sized everywhere) or simple painted colours, glass, lights and the sky.

A Prop collects many parts (each with its own material) into one mesh; props that repeat (desks, lockers, books) are
built once and placed as linked copies, so a school full of furniture stays light.
"""
import json
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TEX = os.path.join(ROOT, 'projects', 'school3d', 'tex')
ART = os.path.join(ROOT, 'projects', 'school3d', 'art')
_MATS = {}


# ---------------------------------------------------------------- materials
def _img(path, non_color=False):
    im = bpy.data.images.load(path, check_existing=True)
    if non_color:
        im.colorspace_settings.name = 'Non-Color'
    return im


def pbr(name, tex, tile=1.0, tint=None, tint_amt=0.0, sat=1.0, bright=1.0, rough=1.0, normal=1.0, metal=0.0, coat=0.0, rough_add=0.0,
        rot=0.0):
    """A material from a Poly Haven texture: colour (optionally pulled toward a tint), normal map, roughness map.
    tile is the size of one texture repeat in metres (UVs are in metres)."""
    key = ('pbr', name)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    uv = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1 / tile)
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot))
    nt.links.new(uv.outputs['UV'], mp.inputs['Vector'])

    def tex_node(kind, non_color):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = _img(os.path.join(TEX, f'{tex}_{kind}.jpg'), non_color)
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    d = tex_node('diff', False)
    hsv = nt.nodes.new('ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = sat
    hsv.inputs['Value'].default_value = bright
    nt.links.new(d.outputs['Color'], hsv.inputs['Color'])
    col = hsv.outputs['Color']
    if tint is not None and tint_amt > 0:
        # keep the texture's light and dark (its pattern) but take the tint's colour
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = tint_amt
        bw = nt.nodes.new('ShaderNodeRGBToBW')
        nt.links.new(col, bw.inputs['Color'])
        lift = nt.nodes.new('ShaderNodeMath')
        lift.operation = 'MULTIPLY_ADD'
        lift.inputs[1].default_value = 1.6
        lift.inputs[2].default_value = 0.25
        nt.links.new(bw.outputs['Val'], lift.inputs[0])
        tinted = nt.nodes.new('ShaderNodeVectorMath')
        tinted.operation = 'SCALE'
        tinted.inputs[0].default_value = tint
        nt.links.new(lift.outputs['Value'], tinted.inputs['Scale'])
        m2 = nt.nodes.new('ShaderNodeMix')
        m2.data_type = 'RGBA'
        m2.inputs['Factor'].default_value = tint_amt
        nt.links.new(col, m2.inputs['A'])
        nt.links.new(tinted.outputs['Vector'], m2.inputs['B'])
        col = m2.outputs['Result']
        nt.nodes.remove(mix)
    nt.links.new(col, b.inputs['Base Color'])
    r = tex_node('rough', True)
    rm = nt.nodes.new('ShaderNodeMath')
    rm.operation = 'MULTIPLY_ADD'
    rm.inputs[1].default_value = rough
    rm.inputs[2].default_value = rough_add
    rm.use_clamp = True
    nt.links.new(r.outputs['Color'], rm.inputs[0])
    nt.links.new(rm.outputs['Value'], b.inputs['Roughness'])
    n = tex_node('nor', True)
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = normal
    nt.links.new(n.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metal
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.1
    _MATS[key] = m
    return m


def paint(name, col, rough=0.5, metal=0.0, var=0.04, var_scale=3.0, coat=0.0, bump=0.0, bump_scale=60.0, emit=0.0, sheen=0.0):
    """A plain painted / plastic / metal surface with a little variation, so it doesn't look computer-flat."""
    key = ('paint', name)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.05
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
    if var > 0:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = var_scale
        nz.inputs['Detail'].default_value = 4.0
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = 1 - var
        mr.inputs['To Max'].default_value = 1 + var
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
        sc = nt.nodes.new('ShaderNodeVectorMath')
        sc.operation = 'SCALE'
        sc.inputs[0].default_value = col
        nt.links.new(mr.outputs['Result'], sc.inputs['Scale'])
        nt.links.new(sc.outputs['Vector'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*col, 1)
    if bump > 0:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = bump_scale
        nz.inputs['Detail'].default_value = 8.0
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.002
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if emit > 0:
        b.inputs['Emission Color'].default_value = (*col, 1)
        b.inputs['Emission Strength'].default_value = emit
    _MATS[key] = m
    return m


def _pick_ramp(nt, colors):
    """A colour ramp that gives each object one of `colors` (from Object Info > Random). Returns (ramp, object info)."""
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    el = ramp.color_ramp.elements
    n = len(colors)
    el[0].position, el[0].color = 0.0, (*colors[0], 1)
    el[1].position, el[1].color = 1.0 / n if n > 1 else 1.0, (*colors[min(1, n - 1)], 1)
    for i in range(2, n):
        e = el.new(i / n)
        e.color = (*colors[i], 1)
    nt.links.new(oi.outputs['Random'], ramp.inputs['Fac'])
    return ramp, oi


def random_color(name, colors, rough=0.6, sat_jitter=0.0, coat=0.0):
    """Each object gets one of `colors` at random (Object Info > Random): books on a shelf, chairs, lockers, cars."""
    key = ('rand', name)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.05
    ramp, _ = _pick_ramp(nt, colors)
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    _MATS[key] = m
    return m


def glow_mat(name, col, glow=6.0, rough=0.4, glow_col=None):
    """A street lamp, a shop window or a lit sign: it lights up after dark (in glow_col, or its own colour).
    time_of_day() sets the glow (glow = full strength, at night)."""
    key = ('glow', name)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Emission Color'].default_value = (*(glow_col or col), 1)
    b.inputs['Emission Strength'].default_value = 0.0
    m['glow'] = glow
    _MATS[key] = m
    return m


def facade_mat(name, img, glow_img, colors, tile=3.0, glow_col=(1.0, 0.68, 0.38), lit=0.55, glow=2.5, rough=0.75):
    """The walls of the town's houses and buildings: a painted window bay (img, repeated every `tile` metres; its alpha
    marks the bare wall, which takes one of `colors` per building) whose windows light up after dark: glow_img marks the
    glass, and about `lit` of the windows (picked at random, per window and per building) have a lamp on inside.
    time_of_day() sets how bright they glow."""
    key = ('facade', name)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1 / tile)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector'])
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = _img(img)
    t.image.alpha_mode = 'CHANNEL_PACKED'
    nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    g = nt.nodes.new('ShaderNodeTexImage')
    g.image = _img(glow_img, True)
    nt.links.new(mp.outputs['Vector'], g.inputs['Vector'])
    ramp, oi = _pick_ramp(nt, colors)
    wall_col = nt.nodes.new('ShaderNodeVectorMath')
    wall_col.operation = 'MULTIPLY'
    nt.links.new(t.outputs['Color'], wall_col.inputs[0])
    nt.links.new(ramp.outputs['Color'], wall_col.inputs[1])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(t.outputs['Alpha'], mix.inputs['Factor'])
    nt.links.new(t.outputs['Color'], mix.inputs['A'])
    nt.links.new(wall_col.outputs['Vector'], mix.inputs['B'])
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    # which windows are lit: one random number per window bay (the floor of the tiled UVs) and per building
    fl = nt.nodes.new('ShaderNodeVectorMath')
    fl.operation = 'FLOOR'
    nt.links.new(mp.outputs['Vector'], fl.inputs[0])
    off = nt.nodes.new('ShaderNodeVectorMath')
    off.operation = 'ADD'
    nt.links.new(fl.outputs['Vector'], off.inputs[0])
    nt.links.new(oi.outputs['Location'], off.inputs[1])
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '3D'
    nt.links.new(off.outputs['Vector'], wn.inputs['Vector'])
    on = nt.nodes.new('ShaderNodeMath')
    on.operation = 'GREATER_THAN'
    on.inputs[1].default_value = 1 - lit
    nt.links.new(wn.outputs['Value'], on.inputs[0])
    em = nt.nodes.new('ShaderNodeMath')
    em.operation = 'MULTIPLY'
    nt.links.new(g.outputs['Color'], em.inputs[0])
    nt.links.new(on.outputs['Value'], em.inputs[1])
    ec = nt.nodes.new('ShaderNodeVectorMath')
    ec.operation = 'SCALE'
    ec.inputs[0].default_value = glow_col
    nt.links.new(em.outputs['Value'], ec.inputs['Scale'])
    nt.links.new(ec.outputs['Vector'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 0.0
    m['glow'] = glow
    _MATS[key] = m
    return m


def glass(name='glass', tint=(0.78, 0.86, 0.9), rough=0.02):
    key = ('glass', name)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*tint, 1)
    b.inputs['Roughness'].default_value = rough
    # cheap clear glass: mostly see-through with a faint reflection (refracting glass made renders six times slower)
    b.inputs['Alpha'].default_value = 0.14
    b.inputs['Coat Weight'].default_value = 0.8
    b.inputs['Coat Roughness'].default_value = 0.03
    try:
        m.surface_render_method = 'BLENDED'
    except AttributeError:
        pass
    m.use_backface_culling = False
    m['no_shadow'] = True
    _MATS[key] = m
    return m


def image_mat(name, path, rough=0.6, emit=0.0, alpha=False, coat=0.0):
    """A printed picture (poster, sign, board writing) on a card, mapped 0..1 across the card's UVs."""
    key = ('img', name)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = _img(path)
    t.extension = 'CLIP' if alpha else 'EXTEND'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if coat:
        b.inputs['Coat Weight'].default_value = coat
    if emit:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit
    if alpha:
        nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        try:
            m.surface_render_method = 'DITHERED'
        except AttributeError:
            m.blend_method = 'HASHED'
    _MATS[key] = m
    return m


# ---------------------------------------------------------------- geometry
class Prop:
    """Collects parts into one mesh: boxes, cylinders, cards; each part has its own material. UVs are in metres
    (box-projected from the part's own faces), so textured materials keep real-world scale."""

    def __init__(self, name, glass_part=False):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.mats = []
        self.card_faces = set()
        self.glass_part = glass_part
        self._glass = None      # glass goes into its own object that casts no shadow, so sunlight comes through windows

    def _route(self, mat):
        if not self.glass_part and mat is not None and mat.get('no_shadow'):
            if self._glass is None:
                self._glass = Prop(self.name + '_glass', glass_part=True)
            return self._glass
        return None

    def _mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _uv_box(self, faces, card=None):
        for f in faces:
            if card is not None:
                continue
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for lp in f.loops:
                p = lp.vert.co
                if ax == 0:
                    u, v = (p.y if n.x > 0 else -p.y), p.z
                elif ax == 1:
                    u, v = (-p.x if n.y > 0 else p.x), p.z
                else:
                    u, v = p.x, (p.y if n.z > 0 else -p.y)
                lp[self.uv].uv = (u, v)

    def box(self, c, s, mat, rot=0.0, taper=None):
        """A box centred at c with size s, turned by rot degrees about z. taper=(sx, sy) shrinks the top."""
        g = self._route(mat)
        if g is not None:
            return g.box(c, s, mat, rot, taper)
        bm = self.bm
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        R = Matrix.Rotation(math.radians(rot), 3, 'Z')
        corners = []
        for z in (-hz, hz):
            tx, ty = (taper if (taper and z > 0) else (1, 1))
            for (x, y) in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
                corners.append(bm.verts.new(Vector(c) + R @ Vector((x * tx, y * ty, z))))
        b0, t0 = corners[:4], corners[4:]
        quads = [(b0[3], b0[2], b0[1], b0[0]), tuple(t0)]
        for i in range(4):
            quads.append((b0[i], b0[(i + 1) % 4], t0[(i + 1) % 4], t0[i]))
        mi = self._mi(mat)
        faces = []
        for q in quads:
            f = bm.faces.new(q)
            f.material_index = mi
            faces.append(f)
        bm.normal_update()
        self._uv_box(faces)
        return faces

    def cyl(self, c, r, h, mat, axis='z', n=20, r2=None, caps=True):
        """A cylinder (or a cone with r2) centred at c."""
        g = self._route(mat)
        if g is not None:
            return g.cyl(c, r, h, mat, axis, n, r2, caps)
        bm = self.bm
        r2 = r if r2 is None else r2
        ax = {'x': Matrix.Rotation(math.radians(90), 3, 'Y'), 'y': Matrix.Rotation(math.radians(-90), 3, 'X'), 'z': Matrix.Identity(3)}[axis]
        lo, hi = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            lo.append(bm.verts.new(Vector(c) + ax @ Vector((r * math.cos(a), r * math.sin(a), -h / 2))))
            hi.append(bm.verts.new(Vector(c) + ax @ Vector((r2 * math.cos(a), r2 * math.sin(a), h / 2))))
        mi = self._mi(mat)
        faces = []
        for i in range(n):
            f = bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
            f.material_index = mi
            f.smooth = True
            faces.append(f)
        if caps:
            for ring, rev in ((lo, True), (hi, False)):
                f = bm.faces.new(list(reversed(ring)) if rev else ring)
                f.material_index = mi
                faces.append(f)
        bm.normal_update()
        self._uv_box(faces)
        return faces

    def beam(self, a, b, w, h, mat):
        """A box running from point a to point b (a sloped handrail or stringer), w wide and h tall across it."""
        g = self._route(mat)
        if g is not None:
            return g.beam(a, b, w, h, mat)
        a, b = Vector(a), Vector(b)
        d = b - a
        ex = d.normalized()
        ey = Vector((0, 0, 1)).cross(ex)
        ey = ey.normalized() if ey.length > 1e-6 else Vector((0, 1, 0))
        ez = ex.cross(ey).normalized()
        bm = self.bm
        vs = []
        for t in (0.0, d.length):
            for (sy, sz) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                vs.append(bm.verts.new(a + ex * t + ey * (sy * w / 2) + ez * (sz * h / 2)))
        s0, s1 = vs[:4], vs[4:]
        quads = [tuple(reversed(s0)), tuple(s1)] + [(s0[i], s0[(i + 1) % 4], s1[(i + 1) % 4], s1[i]) for i in range(4)]
        mi = self._mi(mat)
        faces = []
        for q in quads:
            f = bm.faces.new(q)
            f.material_index = mi
            faces.append(f)
        bm.normal_update()
        self._uv_box(faces)
        return faces

    def card(self, c, normal, w, h, mat, up=(0, 0, 1)):
        """A flat rectangle facing `normal`, UV 0..1 across it (for posters and signs)."""
        bm = self.bm
        nrm = Vector(normal).normalized()
        upv = Vector(up)
        if abs(nrm.dot(upv)) > 0.99:
            upv = Vector((0, 1, 0))
        right = upv.cross(nrm).normalized()
        upv = nrm.cross(right).normalized()
        c = Vector(c)
        pts = [c - right * w / 2 - upv * h / 2, c + right * w / 2 - upv * h / 2, c + right * w / 2 + upv * h / 2, c - right * w / 2 + upv * h / 2]
        vs = [bm.verts.new(p) for p in pts]
        f = bm.faces.new(vs)
        f.material_index = self._mi(mat)
        for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            lp[self.uv].uv = uv
        bm.normal_update()
        return f

    def mesh(self, bevel=0.0, segments=2, angle=40, ink=None):
        """Finishes the mesh data (with bevelled edges baked in), for placing one or many copies. With ink (a
        material, see INK), every bevel becomes a narrow dark band: the ink lines of the 3D world, part of the geometry,
        so they never flicker."""
        ink = ink if ink is not None else DEFAULT_INK[0]
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for mt in self.mats:
            me.materials.append(mt)
        if ink is not None and bevel > 0:
            me.materials.append(ink)
        if bevel > 0:
            tmp = bpy.data.objects.new('_tmp', me)
            bpy.context.scene.collection.objects.link(tmp)
            bv = tmp.modifiers.new('bevel', 'BEVEL')
            bv.width = bevel
            bv.segments = 1 if ink is not None else segments
            if ink is not None:
                bv.material = len(me.materials) - 1
            bv.limit_method = 'ANGLE'
            bv.angle_limit = math.radians(angle)
            bv.harden_normals = True
            bv.miter_outer = 'MITER_ARC'
            dg = bpy.context.evaluated_depsgraph_get()
            me2 = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
            me2.name = self.name
            bpy.data.objects.remove(tmp)
            bpy.data.meshes.remove(me)
            me = me2
        return me

    def build(self, coll, loc=(0, 0, 0), rot=0.0, bevel=0.0, segments=2, ink=None):
        me = self.mesh(bevel, segments, ink=ink)
        ob = place(me, coll, loc, rot, self.name)
        if self._glass is not None:
            g = self._glass.build(coll, loc, rot, bevel=0.0)
            g.visible_shadow = False
        return ob


DEFAULT_INK = [None]


def ink_material(col=(0.055, 0.042, 0.038)):
    """The ink of the outlines: dark brown-black, matte. Call use_ink() to give every bevelled Prop ink edges."""
    m = paint('ink', col, rough=0.9, var=0.0)
    return m


def use_ink(on=True, col=(0.055, 0.042, 0.038)):
    DEFAULT_INK[0] = ink_material(col) if on else None
    return DEFAULT_INK[0]


def place(me, coll, loc=(0, 0, 0), rot=0.0, name=None, scale=(1, 1, 1)):
    ob = bpy.data.objects.new(name or me.name, me)
    ob.location = loc
    ob.rotation_euler = (0, 0, math.radians(rot))
    ob.scale = scale
    coll.objects.link(ob)
    return ob


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


# ---------------------------------------------------------------- lights, sky, text
def area_light(coll, name, loc, energy, size, col=(1, 1, 1), size_y=None, aim=None, shadow=True):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy, ld.color = energy, col
    if size_y:
        ld.shape = 'RECTANGLE'
        ld.size, ld.size_y = size, size_y
    else:
        ld.size = size
    ld.use_shadow = shadow
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = loc
    if aim is not None:
        d = Vector(aim) - Vector(loc)
        ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def point_light(coll, name, loc, energy, col=(1, 1, 1), radius=0.1):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy, ld.color, ld.shadow_soft_size = energy, col, radius
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.location = loc
    return ob


def sun(coll, name, direction, energy=4.0, col=(1.0, 0.96, 0.9), angle=1.5):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy, ld.color, ld.angle = energy, col, math.radians(angle)
    ob = bpy.data.objects.new(name, ld)
    coll.objects.link(ob)
    ob.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()
    return ob


def sky(scene, hdr, strength=1.0, rot=0.0, haze=0.0, clamp=4.0):
    """The sky from a photographed sky (hdr). Its sun is clipped off (clamp), so the sun lamp is the only sun and every
    shadow falls one way; time_of_day() tints it and blends in a sunrise, sunset or night gradient."""
    w = bpy.data.worlds.new('sky')
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot))
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(hdr, check_existing=True)
    nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    cut = nt.nodes.new('ShaderNodeVectorMath')
    cut.operation = 'MINIMUM'
    cut.inputs[1].default_value = (clamp, clamp, clamp)
    nt.links.new(env.outputs['Color'], cut.inputs[0])
    tint = nt.nodes.new('ShaderNodeRGB')
    tint.name = 'tint'
    tint.outputs[0].default_value = (1, 1, 1, 1)
    mul = nt.nodes.new('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(cut.outputs['Vector'], mul.inputs[0])
    nt.links.new(tint.outputs[0], mul.inputs[1])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    grad = nt.nodes.new('ShaderNodeValToRGB')
    grad.name = 'grad'
    nt.links.new(sep.outputs['Z'], grad.inputs['Fac'])
    gmix = nt.nodes.new('ShaderNodeMix')
    gmix.name = 'gmix'
    gmix.data_type = 'RGBA'
    gmix.inputs['Factor'].default_value = 0.0
    nt.links.new(mul.outputs['Vector'], gmix.inputs['A'])
    nt.links.new(grad.outputs['Color'], gmix.inputs['B'])
    bg = nt.nodes['Background']
    bg.inputs['Strength'].default_value = strength
    nt.links.new(gmix.outputs['Result'], bg.inputs['Color'])
    if haze > 0:
        vol = nt.nodes.new('ShaderNodeVolumePrincipled')
        vol.inputs['Density'].default_value = haze
        vol.inputs['Anisotropy'].default_value = 0.65
        vol.inputs['Color'].default_value = (1.0, 0.97, 0.92, 1)
        nt.links.new(vol.outputs['Volume'], nt.nodes['World Output'].inputs['Volume'])
    return w


def text3d(coll, name, body, loc, size, mat, depth=0.05, rot=(90, 0, 0), font=None, align='CENTER', bevel=0.004):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = depth / 2
    cu.bevel_depth = bevel
    cu.align_x = align
    cu.align_y = 'CENTER'
    if font:
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat)
    ob.location = loc
    ob.rotation_euler = tuple(math.radians(a) for a in rot)
    coll.objects.link(ob)
    return ob


def setup_render(scene, w=1080, h=1920, samples=32, look='AgX - Punchy', exposure=0.0, ink_lines=3.0):
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.eevee.taa_render_samples = samples
    for a, v in (('use_raytracing', True), ('use_shadows', True), ('use_gtao', True), ('fast_gi_method', 'GLOBAL_ILLUMINATION')):
        if hasattr(scene.eevee, a):
            try:
                setattr(scene.eevee, a, v)
            except (TypeError, ValueError):
                pass
    for a, v in (('volumetric_start', 0.1), ('volumetric_end', 90.0), ('volumetric_tile_size', '8'), ('volumetric_samples', 32),
                 ('volumetric_sample_distribution', 0.85), ('use_volumetric_shadows', True), ('volumetric_shadow_samples', 8),
                 ('volumetric_ray_depth', 16)):
        if hasattr(scene.eevee, a):
            try:
                setattr(scene.eevee, a, v)
            except (TypeError, ValueError):
                pass
    rt = getattr(scene.eevee, 'ray_tracing_options', None)
    if rt is not None:
        for a, v in (('resolution_scale', '2'), ('use_denoise', True), ('screen_trace_quality', 0.25)):
            if hasattr(rt, a):
                try:
                    setattr(rt, a, v)
                except (TypeError, ValueError):
                    pass
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = look
    except TypeError:
        pass
    scene.view_settings.exposure = exposure
    scene.render.film_transparent = False
    if ink_lines:
        outlines(scene, ink_lines)


def outlines(scene, width=3.0, col=(0.055, 0.042, 0.038), crease=100):
    """Ink lines over the 3D world with Blender's Freestyle: silhouettes, borders, sharp creases and outer contours,
    a fixed width in pixels. Lines are traced from the geometry every frame, so they stay steady (no flicker).
    Returns the line set; exclude_from_lines() keeps 2D character cards out of it."""
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = 'ABSOLUTE'
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.use_culling = True
    fs.crease_angle = math.radians(crease)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('ink')
    ls.select_by_visibility = True
    ls.select_by_edge_types = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_external_contour = True
    st = ls.linestyle or bpy.data.linestyles.new('ink')
    ls.linestyle = st
    st.color = col
    st.thickness = width
    st.chaining = 'PLAIN'
    if not len(st.thickness_modifiers):   # lines thin out with distance and vanish before the horizon
        tm = st.thickness_modifiers.new(name='far', type='DISTANCE_FROM_CAMERA')
        tm.range_min, tm.range_max = 25.0, 140.0
        tm.value_min, tm.value_max = 1.0, 0.0
        tm.blend = 'MULTIPLY'
        am = st.alpha_modifiers.new(name='far', type='DISTANCE_FROM_CAMERA')
        am.range_min, am.range_max = 40.0, 140.0
        am.blend = 'MULTIPLY'
        am.invert = True
    return ls


NEAR = {   # what each area of the school can see (through doors and windows); everything else is hidden for its shots
    'exterior': {'Exterior', 'Building', 'lobby', 'office', 'class103', 'class104'},
    'hallway': {'hallway', 'lobby', 'Building', 'Exterior'},
    'lobby': {'lobby', 'hallway', 'office', 'Building', 'Exterior'},
}
ALWAYS = {'Streets'}   # the town's streets and street lamps show from everywhere
TOWN_SEEN = {   # the parts of the town each area sees through its windows and doors (the front rooms: TownS, the street)
    'exterior': ('TownS', 'TownN', 'TownE', 'TownW'),
    'hallway': ('TownS', 'TownE', 'TownW'),
    'class101': ('TownS', 'TownW'), 'class105': ('TownS', 'TownE'),
    'cafeteria': ('TownN', 'TownW'), 'library': ('TownN',), 'lab': ('TownN',), 'gym': ('TownN', 'TownE'),
    'restroom_g': ('TownN',), 'restroom_b': ('TownN',),
}


def show_areas(scene, area, extra=()):
    """Shows only this area of the school (and what it can see): Freestyle traces every object in the camera's view,
    even behind walls, so hiding the rest of the building, and the parts of the town it can't see, keeps the lines
    fast. A school file can carry its own maps (scene['near'], scene['town_seen'], set by build_school.py); otherwise
    NEAR and TOWN_SEEN are used. Returns the visible collection names."""
    near = json.loads(scene['near']) if 'near' in scene else NEAR
    seen = json.loads(scene['town_seen']) if 'town_seen' in scene else TOWN_SEEN
    # an area missing from the map keeps its hallway, the outside and every piece of the brick shell ('shell')
    default = {area, 'hallway', 'Building', 'Exterior'} | set(json.loads(scene['shell']) if 'shell' in scene else ())
    keep = set(near.get(area, default)) | set(extra) | ALWAYS | set(seen.get(area, ('TownS',)))
    for c in scene.collection.children:
        if c.name in ('Cast2D', 'Food', 'NoLines'):
            continue
        c.hide_render = c.name not in keep
    # Inside, the grounds and the streets get no ink. Seen through a window they don't need it, and their big pieces
    # (the ground runs 800 m out on every side, the roads past the town) pass behind an indoor camera, where Freestyle
    # projects their edges into stray lines on the walls. Their own collections still render them; being in NoLines
    # only keeps them out of the line set.
    nl = no_lines(scene)
    for name in ('Exterior', 'Streets'):
        col = bpy.data.collections.get(name)
        if col is None:
            continue
        indoor = area != 'exterior' and name in keep
        for ob in col.all_objects:
            linked = nl.objects.get(ob.name) is not None
            if indoor and not linked:
                nl.objects.link(ob)
            elif not indoor and linked:
                nl.objects.unlink(ob)
    return keep


def no_lines(scene):
    """The collection whose objects get no ink lines (far town, hills; the 2D cast's cards), and the line set that skips it."""
    nl = bpy.data.collections.get('NoLines')
    if nl is None:
        nl = bpy.data.collections.new('NoLines')
        scene.collection.children.link(nl)
    ls = scene.view_layers[0].freestyle_settings.linesets[0]
    ls.select_by_collection = True
    ls.collection = nl
    ls.collection_negation = 'EXCLUSIVE'
    return nl


def exclude_from_lines(scene, coll):
    """No ink lines from the objects in coll (the 2D cast's cards, their contact shadows): it moves under NoLines."""
    nl = no_lines(scene)
    if coll is nl:
        return
    if coll.name not in nl.children:
        nl.children.link(coll)
    if coll.name in scene.collection.children:
        scene.collection.children.unlink(coll)


# ---------------------------------------------------------------- time of day
# sun = the direction its light travels (+x is east, +y north: the school's front faces the street, to the south).
# inside scales the school's ceiling lights (each keeps its design energy as 'base'); glow and street turn on the town's
# windows and street lamps; inside_exposure opens the camera a little for shots inside, as a real camera would.
TIMES = {
    'morning': dict(sun=(-0.5, 0.72, -0.42), sun_col=(1.0, 0.8, 0.6), sun_energy=8.5, sun_angle=1.2,
                    sky=0.95, tint=(1.0, 0.96, 0.92), grad=0.12, stops=[(0.0, (1.0, 0.8, 0.62)), (0.35, (0.55, 0.7, 1.0))],
                    inside=2.0, ceiling=0.5, glow=0.0, street=0.0, exposure=0.0, inside_exposure=0.35),
    'noon': dict(sun=(-0.2, 0.35, -0.92), sun_col=(1.0, 0.97, 0.92), sun_energy=8.0, sun_angle=1.0,
                 sky=1.1, tint=(1.0, 1.0, 1.0), grad=0.0, stops=[(0.0, (1.0, 1.0, 1.0)), (1.0, (1.0, 1.0, 1.0))],
                 inside=1.8, ceiling=0.5, glow=0.0, street=0.0, exposure=-0.2, inside_exposure=0.4),
    'sunset': dict(sun=(0.6, 0.72, -0.3), sun_col=(1.0, 0.52, 0.24), sun_energy=7.0, sun_angle=2.0,
                   sky=0.6, tint=(1.0, 0.75, 0.6), grad=0.5,
                   stops=[(0.0, (1.0, 0.48, 0.22)), (0.1, (0.95, 0.56, 0.45)), (0.45, (0.33, 0.4, 0.72))],
                   inside=2.2, ceiling=0.55, glow=0.2, street=0.25, exposure=0.3, inside_exposure=0.3),
    'night': dict(sun=(0.3, 0.6, -0.74), sun_col=(0.6, 0.7, 1.0), sun_energy=0.3, sun_angle=0.8,
                  sky=0.35, tint=(0.25, 0.35, 0.8), grad=0.85,
                  stops=[(0.0, (0.12, 0.16, 0.32)), (0.25, (0.04, 0.06, 0.16)), (0.7, (0.015, 0.02, 0.06))],
                  inside=2.6, ceiling=0.75, glow=1.0, street=1.0, exposure=0.8, inside_exposure=-0.45),
}


def _set_ramp(node, stops):
    el = node.color_ramp.elements
    while len(el) > 1:
        el.remove(el[-1])
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    for p, c in stops[1:]:
        e = el.new(p)
        e.color = (*c, 1)


def time_of_day(scene, when='morning', inside=False):
    """Lights the whole world for a time of day (see TIMES): the sun (or the moon) and its colour, the sky, the school's
    lights, the town's windows and street lamps after dark, and the exposure (opened a little for shots inside)."""
    t = TIMES[when]
    for ob in scene.objects:
        if ob.type != 'LIGHT':
            continue
        if ob.data.type == 'SUN':
            ob.rotation_euler = Vector(t['sun']).to_track_quat('-Z', 'Y').to_euler()
            ob.data.energy, ob.data.color, ob.data.angle = t['sun_energy'], t['sun_col'], math.radians(t['sun_angle'])
        elif 'base' in ob:
            ob.data.energy = ob['base'] * t['inside']
        elif 'street' in ob:
            ob.data.energy = ob['street'] * t['street']
    if scene.world is not None and 'tint' in scene.world.node_tree.nodes:
        nt = scene.world.node_tree
        nt.nodes['Background'].inputs['Strength'].default_value = t['sky']
        nt.nodes['tint'].outputs[0].default_value = (*t['tint'], 1)
        nt.nodes['gmix'].inputs['Factor'].default_value = t['grad']
        _set_ramp(nt.nodes['grad'], t['stops'])
    for m in bpy.data.materials:
        if m.node_tree is None or 'Principled BSDF' not in m.node_tree.nodes:
            continue
        b = m.node_tree.nodes['Principled BSDF']
        if 'glow' in m:
            b.inputs['Emission Strength'].default_value = m['glow'] * t['glow']
        elif m.get('ceiling_glow'):
            b.inputs['Emission Strength'].default_value = t['ceiling']
    scene.view_settings.exposure = t['exposure'] + (t['inside_exposure'] if inside else 0.0)
    scene['time_of_day'] = when
    return t
