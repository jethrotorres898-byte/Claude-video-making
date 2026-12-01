# Blender scene for the watercolor sample frame: a real 3D bog with a boardwalk, plus the character as a flat card.
# Run: blender --background --python scene.py -- <card.png> <out_dir>
# Writes three renders for post.py: beauty.png, normal.png and data.png (depth, character mask, ink weight).
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

card_path, out_dir = sys.argv[sys.argv.index("--") + 1:]
out = Path(out_dir)
random.seed(11)
scene = bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def walk_x(y):
    return -0.6 + 1.6 * math.sin(y * 0.2 - 0.05) + 0.018 * max(y, 0) ** 1.5


def ground_z(x, y):
    z = 0.07 * math.sin(x * 1.3 + y * 0.7) + 0.05 * math.sin(x * 0.5 - y * 1.1)
    if y > 34:
        ridge = 7 + 4 * math.sin(x * 0.09 + 1.2) + 2 * math.sin(x * 0.23)
        z += ridge * min((y - 34) / 26, 1) ** 2
    return z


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

    def box(self, center, size, rot, col):
        cx, cy, cz = center
        sx, sy, sz = (s / 2 for s in size)
        cr, sr = math.cos(rot), math.sin(rot)
        p = []
        for dx, dy, dz in [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]:
            x, y = dx * sx, dy * sy
            p.append((cx + x * cr - y * sr, cy + x * sr + y * cr, cz + dz * sz))
        for q in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
            self.face([p[k] for k in q], col)

    def build(self, material):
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


def painted_material():
    """Vertex colour with pigment mottling, so surfaces read as painted rather than flat."""
    m = bpy.data.materials.new("painted")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    bsdf = n["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 1
    col = n.new("ShaderNodeVertexColor")
    col.layer_name = "Col"
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.5
    noise.inputs["Detail"].default_value = 6
    ramp = n.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.3
    ramp.inputs["From Max"].default_value = 0.7
    ramp.inputs["To Min"].default_value = 0.78
    ramp.inputs["To Max"].default_value = 1.18
    mix = n.new("ShaderNodeVectorMath")
    mix.operation = "SCALE"
    l.new(noise.outputs["Fac"], ramp.inputs["Value"])
    l.new(col.outputs["Color"], mix.inputs[0])
    l.new(ramp.outputs["Result"], mix.inputs["Scale"])
    l.new(mix.outputs["Vector"], bsdf.inputs["Base Color"])
    return m


def vary(col, k=0.1):
    d = random.uniform(-k, k)
    return tuple(max(0, c * (1 + d + random.uniform(-k / 3, k / 3))) for c in col)


paint = painted_material()

# Ground, with hills at the back
g = Builder("ground", ink=0, smooth=True)
xs = [-46 + i * 0.5 for i in range(185)]
ys = [-7 + j * 0.5 for j in range(170)]
row = len(xs)
for y in ys:
    for x in xs:
        wet = 0.5 + 0.5 * math.sin(x * 0.8 + math.sin(y * 0.6) * 2)
        base = (0.36, 0.42, 0.13) if wet > 0.55 else (0.55, 0.47, 0.19)
        if y > 34:
            base = (0.22, 0.42, 0.33)
        g.v.append((x, y, ground_z(x, y)))
        g.c.append(vary(base, 0.08))
for j in range(len(ys) - 1):
    for i in range(row - 1):
        a = j * row + i
        g.f.append((a, a + 1, a + row + 1, a + row))
g.build(paint)

# Boardwalk: uneven planks on two stringers
w = Builder("boardwalk")
length_under = 1.2
y = -5.0
while y < 40:
    x = walk_x(y)
    rot = -math.atan2(walk_x(y + 0.1) - x, 0.1) * 0.9
    tone = random.choice([(0.62, 0.4, 0.21), (0.7, 0.49, 0.27), (0.54, 0.35, 0.2), (0.74, 0.55, 0.33)])
    w.box((x, y, 0.15), (length_under, 0.27, 0.03), rot, (0.13, 0.09, 0.08))
    length = 1.32 + random.uniform(-0.09, 0.09)
    w.box((x + random.uniform(-0.04, 0.04), y, 0.2 + random.uniform(-0.012, 0.012)), (length, 0.215, 0.05), rot + random.uniform(-0.03, 0.03), vary(tone, 0.08))
    if int(y * 4) % 3 == 0:
        for side in (-0.5, 0.5):
            w.box((x + side * math.cos(rot), y + side * math.sin(rot), 0.09), (0.09, 0.3, 0.2), rot, (0.28, 0.21, 0.16))
    y += 0.25
w.build(paint)


def conifer(b, x, y, h, col):
    z0 = ground_z(x, y)
    b.box((x, y, z0 + h * 0.2), (h * 0.035, h * 0.035, h * 0.4), 0, (0.3, 0.2, 0.15))
    tiers, sides = 10, 12
    for t in range(tiers):
        f = t / tiers
        z = z0 + h * (0.14 + 0.72 * f)
        r = h * 0.145 * (1 - f * 0.9) * random.uniform(0.88, 1.12)
        top = z + h * 0.16
        tone = vary(col, 0.07)
        ring = [(x + r * math.cos(k / sides * math.tau + t), y + r * math.sin(k / sides * math.tau + t), z - random.uniform(0, h * 0.02)) for k in range(sides)]
        for k in range(sides):
            b.face([ring[k], ring[(k + 1) % sides], (x, y, top)], vary(tone, 0.02))


# Forest belts
t = Builder("trees")
for _ in range(190):
    y = random.uniform(13, 36)
    x = random.uniform(-30, 30)
    if abs(x - walk_x(y)) < 3.5:
        continue
    conifer(t, x, y, random.uniform(5.5, 10.5), random.choice([(0.08, 0.3, 0.22), (0.12, 0.36, 0.24), (0.06, 0.26, 0.27)]))
for x, y, h in [(-5.0, 12.5, 10.5), (4.6, 11, 9.5), (-7.2, 16, 12), (7.4, 15, 11)]:
    conifer(t, x, y, h, (0.1, 0.34, 0.23))
t.build(paint)

# Tall grass and reeds: closer tufts are bigger, the boardwalk stays clear
grass = Builder("grass", ink=0)


def tuft(b, x, y, h, col, blades=7):
    z = ground_z(x, y) - 0.02
    for _ in range(blades):
        ang = random.uniform(0, math.tau)
        lean = random.uniform(0.15, 0.55) * h
        wid = h * 0.028
        ox, oy = x + random.uniform(-0.08, 0.08), y + random.uniform(-0.08, 0.08)
        tip = (ox + math.cos(ang) * lean, oy + math.sin(ang) * lean, z + h * random.uniform(0.7, 1.05))
        mid = (ox + math.cos(ang) * lean * 0.3, oy + math.sin(ang) * lean * 0.3, z + h * 0.55)
        nx, ny = -math.sin(ang) * wid, math.cos(ang) * wid
        tone = vary(col, 0.14)
        b.face([(ox - nx, oy - ny, z), (ox + nx, oy + ny, z), (mid[0] + nx * 0.7, mid[1] + ny * 0.7, mid[2]), (mid[0] - nx * 0.7, mid[1] - ny * 0.7, mid[2])], tone)
        b.face([(mid[0] - nx * 0.7, mid[1] - ny * 0.7, mid[2]), (mid[0] + nx * 0.7, mid[1] + ny * 0.7, mid[2]), tip], tuple(c * 1.25 for c in tone))


for _ in range(7000):
    y = -4.5 + 40 * random.random() ** 1.7
    x = walk_x(y) + random.choice((-1, 1)) * (0.8 + random.expovariate(0.16))
    if abs(x) < 34 and math.hypot(x - 0.42, y + 2.05) > 0.95:
        col = random.choice([(0.72, 0.56, 0.2), (0.62, 0.48, 0.17), (0.42, 0.5, 0.15), (0.3, 0.42, 0.13)])
        tuft(grass, x, y, random.uniform(0.2, 0.5), col, 5)
grass.build(paint)


# Moss mounds around the plant
moss = Builder("moss", ink=0, smooth=True)


def mound(b, x, y, r, col):
    rings, sides = 5, 10
    base = len(b.v)
    z0 = ground_z(x, y)
    for i in range(rings):
        a = i / (rings - 1) * math.pi / 2
        for k in range(sides):
            th = k / sides * math.tau
            rr = r * math.cos(a) * (1 + 0.12 * math.sin(th * 3 + x * 9))
            b.v.append((x + rr * math.cos(th), y + rr * math.sin(th), z0 + r * 0.55 * math.sin(a)))
            b.c.append(vary(col, 0.14))
    for i in range(rings - 1):
        for k in range(sides):
            n = (k + 1) % sides
            b.f.append((base + i * sides + k, base + i * sides + n, base + (i + 1) * sides + n, base + (i + 1) * sides + k))


PX, PY = 0.42, -2.05
for _ in range(34):
    mound(moss, PX + random.uniform(-1.2, 1.0), PY + random.uniform(-0.9, 1.1), random.uniform(0.1, 0.27), random.choice([(0.26, 0.42, 0.1), (0.36, 0.48, 0.12), (0.18, 0.36, 0.12)]))
moss.build(paint)


# Venus flytrap: stalks with two curved lobes, red inside, and teeth along the rims
plant = Builder("flytrap")


def lobe(b, base, ax, up, side, size, gap):
    u_n, v_n = 7, 5
    pts = {}
    for i in range(u_n):
        for j in range(v_n):
            u, v = i / (u_n - 1), j / (v_n - 1)
            along = size * (u - 0.5) * 1.5
            prof = math.sin(u * math.pi) ** 0.6
            out = size * 0.68 * v * prof
            lift = gap * v + size * 0.34 * math.sin(v * math.pi * 0.72) * prof
            pts[i, j] = base + ax * along + side * out + up * lift
    for i in range(u_n - 1):
        for j in range(v_n - 1):
            f = (i + 0.5) / (u_n - 1)
            edge = j >= v_n - 2
            col = (0.62, 0.1, 0.09) if j <= 2 else (0.74, 0.3, 0.12)
            if edge:
                col = (0.5, 0.56, 0.14)
            plant.face([pts[i, j], pts[i + 1, j], pts[i + 1, j + 1], pts[i, j + 1]], vary(col, 0.08 + 0.03 * f))
    # Teeth
    for i in range(u_n * 2 - 1):
        s = i / 2
        i0 = int(s)
        i1 = min(i0 + 1, u_n - 1)
        p = pts[i0, v_n - 1].lerp(pts[i1, v_n - 1], s - i0)
        d = (side * 0.7 + up * 0.75).normalized()
        wd = ax * size * 0.022
        plant.face([p - wd, p + wd, p + d * size * 0.26], (0.56, 0.62, 0.17))


def trap(base_xy, angle, length, size, tilt):
    bx, by = base_xy
    z0 = ground_z(bx, by)
    dirv = Vector((math.cos(angle), math.sin(angle), 0))
    n = Vector((-dirv.y, dirv.x, 0))
    h = Vector((bx, by, z0))
    prev = None
    wd = 0.005 + size * 0.018
    for i in range(9):
        f = i / 8
        c = h + dirv * length * f + Vector((0, 0, length * (1.1 * f - 0.28 * f * f) * tilt))
        pair = (c - n * wd * (0.7 + f * 1.6), c + n * wd * (0.7 + f * 1.6))
        if prev:
            plant.face([prev[0], prev[1], pair[1], pair[0]], vary((0.42, 0.6, 0.15), 0.1))
        prev = pair
    tip = c
    ax = (dirv + Vector((0, 0, 0.42))).normalized()
    up = Vector((0, 0, 1)) - ax * ax.z
    up.normalize()
    center = tip + ax * size * 0.7
    lobe(plant, center, ax, up, n, size, size * 0.1)
    lobe(plant, center, ax, up, -n, size, size * 0.1)


for ang, ln, sz, tl in [(0.3, 0.44, 0.16, 0.8), (1.25, 0.56, 0.19, 1.0), (2.2, 0.3, 0.15, 0.7), (-0.5, 0.33, 0.13, 0.5), (3.3, 0.37, 0.14, 0.55), (4.5, 0.26, 0.12, 0.5), (0.8, 0.26, 0.1, 1.2)]:
    trap((PX, PY), ang, ln, sz, tl)
plant.build(paint)

# Character card, standing on the boardwalk and facing the camera
cam_pos = Vector((0.12, -4.0, 1.02))
cam_tgt = Vector((-0.04, 2.0, 0.92))
img = bpy.data.images.load(card_path)
img.alpha_mode = "STRAIGHT"
CARD_H = 2.15
aspect = img.size[0] / img.size[1]
cy = 0.25
cx = walk_x(cy) + 0.02
wd = CARD_H * aspect
fw = (cam_tgt - cam_pos).normalized()
right = Vector((fw.y, -fw.x, 0)).normalized()
base = Vector((cx, cy, 0.225))
vs = [base - right * wd / 2, base + right * wd / 2, base + right * wd / 2 + Vector((0, 0, CARD_H)), base - right * wd / 2 + Vector((0, 0, CARD_H))]
mesh = bpy.data.meshes.new("card")
mesh.from_pydata([tuple(v) for v in vs], [], [(0, 1, 2, 3)])
uv = mesh.uv_layers.new(name="UV")
for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
    uv.data[i].uv = co
card = bpy.data.objects.new("card", mesh)
scene.collection.objects.link(card)
card["ink"] = 0.0

cm = bpy.data.materials.new("card")
cm.use_nodes = True
n, l = cm.node_tree.nodes, cm.node_tree.links
n.clear()
tex = n.new("ShaderNodeTexImage")
tex.image = img
diff = n.new("ShaderNodeBsdfDiffuse")
emi = n.new("ShaderNodeEmission")
emi.inputs["Strength"].default_value = 0.84
add = n.new("ShaderNodeAddShader")
trans = n.new("ShaderNodeBsdfTransparent")
mix = n.new("ShaderNodeMixShader")
res = n.new("ShaderNodeOutputMaterial")
dim = n.new("ShaderNodeVectorMath")
dim.operation = "SCALE"
dim.inputs["Scale"].default_value = 0.3
l.new(tex.outputs["Color"], dim.inputs[0])
l.new(dim.outputs["Vector"], diff.inputs["Color"])
l.new(tex.outputs["Color"], emi.inputs["Color"])
l.new(diff.outputs[0], add.inputs[0])
l.new(emi.outputs[0], add.inputs[1])
l.new(tex.outputs["Alpha"], mix.inputs[0])
l.new(trans.outputs[0], mix.inputs[1])
l.new(add.outputs[0], mix.inputs[2])
l.new(mix.outputs[0], res.inputs["Surface"])
mesh.materials.append(cm)

# Camera
cd = bpy.data.cameras.new("cam")
cd.lens = 31
cam = bpy.data.objects.new("cam", cd)
scene.collection.objects.link(cam)
cam.location = cam_pos
cam.rotation_euler = (cam_tgt - cam_pos).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam

# Light: low warm sun, lavender fill from the world
sd = bpy.data.lights.new("sun", "SUN")
sd.energy = 3.0
sd.color = (1.0, 0.82, 0.58)
sd.angle = math.radians(5)
sun = bpy.data.objects.new("sun", sd)
scene.collection.objects.link(sun)
sun.rotation_euler = Vector((0.75, 0.42, -0.5)).to_track_quat("-Z", "Y").to_euler() if False else Vector((-0.55, 0.72, 0.5)).to_track_quat("Z", "Y").to_euler()
world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.62, 0.62, 0.85, 1)
bg.inputs[1].default_value = 0.95

# Render settings
scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.film_transparent = True
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.cycles.transparent_max_bounces = 8
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "16"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "CUDA"
    if any(dev.use for dev in prefs.devices):
        scene.cycles.device = "GPU"
except Exception as err:
    print("GPU unavailable:", err)
print("Cycles device:", scene.cycles.device)

scene.render.filepath = str(out / "beauty.png")
bpy.ops.render.render(write_still=True)

# Data passes: geometry only, written without any colour transform
beauty_mats = {ob.name: list(ob.data.materials) for ob in scene.objects if ob.type == "MESH"}
scene.view_settings.view_transform = "Raw"
scene.cycles.samples = 2
scene.cycles.use_denoising = False
scene.render.filter_size = 0.01 if False else scene.render.filter_size
scene.cycles.filter_width = 0.6
scene.world = None
sun.hide_render = True


def data_material(kind, ink, is_card):
    m = bpy.data.materials.new(kind)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    em = n.new("ShaderNodeEmission")
    res = n.new("ShaderNodeOutputMaterial")
    if kind == "normal":
        geo = n.new("ShaderNodeNewGeometry")
        sc = n.new("ShaderNodeVectorMath")
        sc.operation = "MULTIPLY_ADD"
        sc.inputs[1].default_value = (0.5, 0.5, 0.5)
        sc.inputs[2].default_value = (0.5, 0.5, 0.5)
        l.new(geo.outputs["True Normal"], sc.inputs[0])
        l.new(sc.outputs[0], em.inputs["Color"])
    else:
        cam_data = n.new("ShaderNodeCameraData")
        div = n.new("ShaderNodeMath")
        div.operation = "DIVIDE"
        div.inputs[1].default_value = 120
        l.new(cam_data.outputs["View Z Depth"], div.inputs[0])
        comb = n.new("ShaderNodeCombineColor")
        l.new(div.outputs[0], comb.inputs[0])
        comb.inputs[1].default_value = 1.0 if is_card else 0.0
        comb.inputs[2].default_value = ink
        l.new(comb.outputs[0], em.inputs["Color"])
    if is_card:
        t = n.new("ShaderNodeTexImage")
        t.image = img
        tr = n.new("ShaderNodeBsdfTransparent")
        mx = n.new("ShaderNodeMixShader")
        l.new(t.outputs["Alpha"], mx.inputs[0])
        l.new(tr.outputs[0], mx.inputs[1])
        l.new(em.outputs[0], mx.inputs[2])
        l.new(mx.outputs[0], res.inputs["Surface"])
    else:
        l.new(em.outputs[0], res.inputs["Surface"])
    return m


for kind in ("normal", "data"):
    for ob in scene.objects:
        if ob.type == "MESH":
            ob.data.materials[0] = data_material(kind, float(ob["ink"]), ob.name == "card")
    scene.render.filepath = str(out / f"{kind}.png")
    bpy.ops.render.render(write_still=True)
