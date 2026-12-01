"""Building blocks for the 3D look (Ricks Clips' method: flat characters in a real 3D world), for Blender scripts run
with `blender --background --python ...`. A world is built from vertex-coloured meshes with a painted material
(mottling, brush streaks, optional leaf or tuft clumps) and painted image cards (boards, posters, signs). Each frame
is rendered twice by EEVEE: the lit picture, then a data pass (red: distance from the camera / FAR, green: ink
weight) that the compositor uses for ink lines, depth of field, and hiding characters behind things. The data pass
comes out sRGB-encoded; the compositor linearizes it. See projects/style3d and projects/teen-proof.
"""
import math
import random

import bpy
from mathutils import Vector

FAR = 400.0


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def vary(col, k=0.1, rng=random):
    d = rng.uniform(-k, k)
    return tuple(max(0.0, min(1.0, c * (1 + d + rng.uniform(-k / 3, k / 3)))) for c in col)


class Builder:
    """One mesh with per-vertex colours; flat faces give the ink pass clean creases."""

    def __init__(self, name, ink=1.0, smooth=False):
        self.name, self.ink, self.smooth = name, ink, smooth
        self.v, self.f, self.c = [], [], []

    def face(self, pts, col):
        i = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.c += [col] * len(pts)
        self.f.append(tuple(range(i, i + len(pts))))

    def quad(self, a, b, c, d, col):
        self.face([a, b, c, d], col)

    def prism(self, profile, y0, y1, col, side_col=None, offset=(0, 0, 0)):
        """An X-Z profile polygon extruded along Y from y0 to y1 (then moved by offset)."""
        ox, oy, oz = offset
        n = len(profile)
        a = [(x + ox, y0 + oy, z + oz) for x, z in profile]
        b = [(x + ox, y1 + oy, z + oz) for x, z in profile]
        self.face(a[::-1], side_col or col)
        self.face(b, side_col or col)
        for i in range(n):
            j = (i + 1) % n
            self.face([a[i], a[j], b[j], b[i]], col)

    def box(self, c, s, col, rot=0.0, top=None):
        """A box centred at c with size s, turned by rot about Z; `top` colours the top face."""
        cx, cy, cz = c
        sx, sy, sz = (v / 2 for v in s)
        cr, sr = math.cos(rot), math.sin(rot)
        p = []
        for dx, dy, dz in [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]:
            x, y = dx * sx, dy * sy
            p.append((cx + x * cr - y * sr, cy + x * sr + y * cr, cz + dz * sz))
        for k, q in enumerate([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]):
            self.face([p[i] for i in q], top if (k == 1 and top) else col)

    def cylinder(self, c, r, h, col, axis="z", n=24, r_top=None, caps=True):
        """A capped cylinder (or frustum) along an axis, centred at c."""
        r_top = r if r_top is None else r_top
        cx, cy, cz = c

        def P(a, t, rr):
            u, v, w = rr * math.cos(a), rr * math.sin(a), (t - 0.5) * h
            if axis == "z":
                return (cx + u, cy + v, cz + w)
            if axis == "y":
                return (cx + u, cy + w, cz + v)
            return (cx + w, cy + u, cz + v)

        angs = [2 * math.pi * k / n for k in range(n)]
        bot = [P(a, 0, r) for a in angs]
        top = [P(a, 1, r_top) for a in angs]
        if caps:
            self.face(bot[::-1], col)
            self.face(top, col)
        for k in range(n):
            j = (k + 1) % n
            self.face([bot[k], bot[j], top[j], top[k]], col)

    def blob(self, c, r, col, sub=2, jitter=0.12, rng=random, shade=True):
        """A lumpy ellipsoid (icosphere): bushes, tree crowns, crumpled paper."""
        t = (1 + 5 ** 0.5) / 2
        verts = [Vector(v).normalized() for v in [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
                                                   (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]]
        faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4),
                 (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        for _ in range(sub):
            cache, nf = {}, []

            def mid(i, j):
                key = (min(i, j), max(i, j))
                if key not in cache:
                    verts.append(((verts[i] + verts[j]) / 2).normalized())
                    cache[key] = len(verts) - 1
                return cache[key]
            for a, b, cc in faces:
                ab, bc, ca = mid(a, b), mid(b, cc), mid(cc, a)
                nf += [(a, ab, ca), (b, bc, ab), (cc, ca, bc), (ab, bc, ca)]
            faces = nf
        rx, ry, rz = r
        bumps = [(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 1))).normalized(), rng.uniform(0.6, 1.0)) for _ in range(5)]
        i0 = len(self.v)
        for v in verts:
            k = 1 + jitter * sum(w * max(0.0, v.dot(d)) ** 3 for d, w in bumps) - jitter * 0.5
            self.v.append((c[0] + v.x * rx * k, c[1] + v.y * ry * k, c[2] + v.z * rz * k))
            s = 0.8 + 0.3 * (v.z + 1) / 2 if shade else 1.0
            self.c.append(tuple(min(1.0, ch * s) for ch in col))
        self.f += [(i0 + a, i0 + b, i0 + cc) for a, b, cc in faces]

    def build(self, material, scene=None):
        scene = scene or bpy.context.scene
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v, [], self.f)
        attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        for i, col in enumerate(self.c):
            attr.data[i].color = (*col, 1)
        if self.smooth:
            mesh.shade_smooth()
        ob = bpy.data.objects.new(self.name, mesh)
        scene.collection.objects.link(ob)
        ob["ink"] = self.ink
        ob.data.materials.append(material)
        return ob


def painted_material(name="painted", streak=0.5, scale=2.2, clumps=0.0, clump_scale=4.0, rough=0.95, spec=0.15):
    """Vertex colour with paint mottling and soft brush streaks (and, with clumps, leaf clumps or grass tufts: darker
    between the cells of two Voronoi patterns), so surfaces read as painted rather than flat."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    bsdf = n["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = spec
    col = n.new("ShaderNodeVertexColor")
    col.layer_name = "Col"
    tc = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 5
    l.new(tc.outputs["Object"], noise.inputs["Vector"])
    mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 6.0)
    streaks = n.new("ShaderNodeTexNoise")
    streaks.inputs["Scale"].default_value = 9.0
    streaks.inputs["Detail"].default_value = 3
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    l.new(mp.outputs["Vector"], streaks.inputs["Vector"])

    def rng_node(src, a, b, lo, hi):
        r = n.new("ShaderNodeMapRange")
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = a, b
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = lo, hi
        l.new(src, r.inputs["Value"])
        return r.outputs["Result"]

    def mul(a, b):
        m_ = n.new("ShaderNodeMath")
        m_.operation = "MULTIPLY"
        l.new(a, m_.inputs[0])
        l.new(b, m_.inputs[1])
        return m_.outputs["Value"]

    f = mul(rng_node(noise.outputs["Fac"], 0.3, 0.7, 0.84, 1.12), rng_node(streaks.outputs["Fac"], 0.35, 0.65, 1 - 0.1 * streak, 1 + 0.1 * streak))
    if clumps > 0:
        for sc, lo, hi in ((clump_scale, 1 + 0.12 * clumps, 1 - 0.38 * clumps), (clump_scale * 3.2, 1 + 0.06 * clumps, 1 - 0.2 * clumps)):
            vor = n.new("ShaderNodeTexVoronoi")
            vor.inputs["Scale"].default_value = sc
            l.new(tc.outputs["Object"], vor.inputs["Vector"])
            f = mul(f, rng_node(vor.outputs["Distance"], 0.0, 0.85, lo, hi))
    sc_ = n.new("ShaderNodeVectorMath")
    sc_.operation = "SCALE"
    l.new(col.outputs["Color"], sc_.inputs[0])
    l.new(f, sc_.inputs["Scale"])
    l.new(sc_.outputs["Vector"], bsdf.inputs["Base Color"])
    return m


def image_material(name, path, emit=0.0, rough=0.9):
    """A painted picture (a board, a poster, a sign) on a mesh with UVs; emit makes it glow (a screen)."""
    img = bpy.data.images.load(path)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    bsdf = n["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = 0.1
    tex = n.new("ShaderNodeTexImage")
    tex.image = img
    l.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emit > 0:
        for key in ("Emission Color", "Emission"):
            if key in bsdf.inputs:
                l.new(tex.outputs["Color"], bsdf.inputs[key])
                break
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def card_plane(name, corners, material, ink=1.0, scene=None):
    """A flat quad (corners counter-clockwise from bottom-left) with UVs 0..1, for an image material."""
    scene = scene or bpy.context.scene
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="UV")
    for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = co
    ob = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(ob)
    ob["ink"] = ink
    mesh.materials.append(material)
    return ob


def wall_card(name, center, normal, w, h, material, ink=1.0, lift=0.012):
    """A picture hung on a wall: centred at center, facing along normal (a horizontal axis vector), w x h metres."""
    nx, ny = normal
    rx, ry = -ny, nx   # the picture's right, seen from the front
    cx, cy, cz = center[0] + nx * lift, center[1] + ny * lift, center[2]
    c = [(cx - rx * w / 2, cy - ry * w / 2, cz - h / 2), (cx + rx * w / 2, cy + ry * w / 2, cz - h / 2),
         (cx + rx * w / 2, cy + ry * w / 2, cz + h / 2), (cx - rx * w / 2, cy - ry * w / 2, cz + h / 2)]
    return card_plane(name, c, material, ink)


def area_light(name, loc, aim, size, energy, color=(1, 1, 1), size_y=None, cutoff=None):
    d = bpy.data.lights.new(name, "AREA")
    d.energy = energy
    d.color = color
    d.shape = "RECTANGLE" if size_y else "SQUARE"
    d.size = size
    if size_y:
        d.size_y = size_y
    if cutoff and hasattr(d, "use_custom_distance"):
        d.use_custom_distance = True
        d.cutoff_distance = cutoff
    ob = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def point_light(name, loc, energy, color=(1, 1, 1), radius=0.1, cutoff=None):
    d = bpy.data.lights.new(name, "POINT")
    d.energy = energy
    d.color = color
    d.shadow_soft_size = radius
    if cutoff and hasattr(d, "use_custom_distance"):
        d.use_custom_distance = True
        d.cutoff_distance = cutoff
    ob = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    return ob


def data_material(ink):
    """The data pass: red = distance along the view axis / FAR, green = ink weight."""
    m = bpy.data.materials.new(f"data_{ink:.2f}")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    em = n.new("ShaderNodeEmission")
    res = n.new("ShaderNodeOutputMaterial")
    cam = n.new("ShaderNodeCameraData")
    div = n.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = FAR
    l.new(cam.outputs["View Z Depth"], div.inputs[0])
    comb = n.new("ShaderNodeCombineColor")
    l.new(div.outputs[0], comb.inputs[0])
    comb.inputs[1].default_value = ink
    comb.inputs[2].default_value = 0.0
    l.new(comb.outputs[0], em.inputs["Color"])
    l.new(em.outputs[0], res.inputs["Surface"])
    return m


def setup_render(scene, w=1080, h=1920, samples=24):
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "16"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = engine
            break
        except TypeError:
            continue
    scene.eevee.taa_render_samples = samples
    for attr, val in (("use_shadows", True), ("use_raytracing", True), ("shadow_ray_count", 2), ("shadow_step_count", 8)):
        if hasattr(scene.eevee, attr):
            setattr(scene.eevee, attr, val)


class Renderer:
    """Renders views of the built world: the lit picture, then the data pass (materials swapped, lights off)."""

    def __init__(self, scene, world, samples=24, data_samples=4):
        self.scene, self.world = scene, world
        self.samples, self.data_samples = samples, data_samples
        self.meshes = [ob for ob in scene.objects if ob.type == "MESH"]
        self.beauty = {ob.name: list(ob.data.materials) for ob in self.meshes}
        mats = {}
        self.data = {}
        for ob in self.meshes:
            ink = round(float(ob.get("ink", 1.0)), 2)
            if ink not in mats:
                mats[ink] = data_material(ink)
            self.data[ob.name] = mats[ink]
        self.lights = [ob for ob in scene.objects if ob.type == "LIGHT"]
        cd = bpy.data.cameras.new("cam")
        self.cam = bpy.data.objects.new("cam", cd)
        scene.collection.objects.link(self.cam)
        scene.camera = self.cam

    def place(self, pos, tgt, lens, roll=0.0):
        self.cam.location = pos
        q = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y")
        e = q.to_euler()
        self.cam.rotation_euler = e
        if roll:
            from mathutils import Matrix
            self.cam.rotation_euler = (q.to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, "Z")).to_euler()
        self.cam.data.lens = lens
        self.cam.data.clip_start, self.cam.data.clip_end = 0.05, 2000

    def render(self, beauty_path, data_path):
        sc = self.scene
        for ob in self.meshes:
            for i, m in enumerate(self.beauty[ob.name]):
                ob.data.materials[i] = m
        sc.world = self.world
        for lt in self.lights:
            lt.hide_render = False
        sc.render.film_transparent = False
        sc.eevee.taa_render_samples = self.samples
        sc.render.filepath = beauty_path
        bpy.ops.render.render(write_still=True)
        sc.world = None
        for lt in self.lights:
            lt.hide_render = True
        sc.render.film_transparent = True
        sc.eevee.taa_render_samples = self.data_samples
        for ob in self.meshes:
            for i in range(len(ob.data.materials)):
                ob.data.materials[i] = self.data[ob.name]
        sc.render.filepath = data_path
        bpy.ops.render.render(write_still=True)
