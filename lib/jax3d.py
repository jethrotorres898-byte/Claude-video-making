"""Jax in 3D, in five looks (the redesign options of 2026-11-26). One figure built from smooth shapes (head, side-swept
hair, hoodie with hood, drawstrings and pocket, sleeves, hands, jeans, sneakers), with its own proportions, face and
materials per look:

  toon      3D cartoon: about 3.5 heads tall, big glossy eyes, cel shading from a fixed key light, ink outline
  clay      stop-motion puppet: chunky, 3 heads tall, bead eyes, soft clay with fine bumps, lit by the room
  faceless  true-crime reconstruction: real proportions (7 heads), no face, matte, lit by the room
  noir      2D comic noir: real proportions, hard black-and-white shading and ink; only the hoodie keeps its green
  flat      2D cartoon: big head, flat colours and a thick outline, no shading at all
  fit       2D that fits the world: drawn flat (even colour, a bold outline, bean eyes), but the scene's own lights
            colour it (blue at night, amber by a lamp, gold at sunset), with a small cel shadow on the side away
            from the light, a rim where a light catches its edge, and real shadows. Renders in the scene's own pass.

    import jax3d
    parts = jax3d.build('toon', coll, at=(x, y, 0), facing=deg, key=(lx, ly, lz))

The figure stands with its feet at `at` and faces `facing` degrees (0 = towards -y, 90 = towards +x). `key` is the
world direction the key light comes from: the toon, noir and flat looks shade from it (they glow, so the room's lights
don't touch them); the clay and faceless looks are lit by the scene. Returns every object made (the root first).
Geometry is built in the figure's own space: metres, feet at the origin, front towards -y, his right towards -x.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector, noise


def lin(h):
    """A hex sRGB colour as the linear RGB Blender's materials take."""
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


JAX = dict(skin='#f3d5bb', lid='#e9c3a6', hair='#5b3720', hoodie='#3f8a4f', rib='#33743f', pocket='#3a8049', jeans='#33507f',
           jeans_dark='#2a4268', shoe='#f2f0ea', sole='#d6d0c6', accent='#3f8a4f', iris='#5b3a24', pupil='#16100c',
           brow='#3b2416', mouth='#6a2a2a', string='#f2f0ea', white='#fbfaf6', mannequin='#bdb6ac', pack='#3d4352', strap='#2c303b', stick='#2a1e18', glove='#f7f5ef')

# proportions in metres; arm/leg radii run shoulder/hip -> elbow/knee -> wrist/ankle
LOOKS = {
    'toon': dict(shoe_h=0.075, foot=(0.21, 0.095), leg=0.50, torso=0.37, neck=0.035, neck_r=0.045, head_r=0.19,
                 head=(1.0, 0.96, 1.02), jaw=0.22, hem=(0.152, 0.112), chest=(0.165, 0.118), shoulder_x=0.145,
                 arm=(0.20, 0.185), arm_r=(0.05, 0.044, 0.04), hip_x=0.073, leg_r=(0.068, 0.058, 0.052), hand=0.12,
                 fingers=3, face='toon', ears=True, outline=0.0065, shade='cel', hair_r=1.0, hood_r=0.032),
    'clay': dict(shoe_h=0.085, foot=(0.22, 0.11), leg=0.36, torso=0.35, neck=0.02, neck_r=0.052, head_r=0.215,
                 head=(1.0, 0.95, 0.98), jaw=0.12, hem=(0.168, 0.128), chest=(0.178, 0.134), shoulder_x=0.158,
                 arm=(0.18, 0.165), arm_r=(0.06, 0.055, 0.051), hip_x=0.08, leg_r=(0.08, 0.072, 0.066), hand=0.13,
                 fingers=3, face='clay', ears=True, outline=0.0, shade='clay', hair_r=1.18, hood_r=0.04),
    'faceless': dict(shoe_h=0.055, foot=(0.25, 0.095), leg=0.80, torso=0.50, neck=0.075, neck_r=0.041, head_r=0.112,
                     head=(0.86, 0.95, 1.1), jaw=0.32, hem=(0.15, 0.098), chest=(0.175, 0.108), shoulder_x=0.166,
                     arm=(0.29, 0.265), arm_r=(0.041, 0.036, 0.031), hip_x=0.084, leg_r=(0.074, 0.055, 0.045),
                     hand=0.17, fingers=4, face=None, ears=False, outline=0.0, shade='matte', hair_r=0.92, hood_r=0.022),
    'noir': dict(shoe_h=0.055, foot=(0.25, 0.095), leg=0.80, torso=0.50, neck=0.075, neck_r=0.041, head_r=0.112,
                 head=(0.88, 0.96, 1.1), jaw=0.3, hem=(0.15, 0.098), chest=(0.175, 0.108), shoulder_x=0.166,
                 arm=(0.29, 0.265), arm_r=(0.041, 0.036, 0.031), hip_x=0.084, leg_r=(0.074, 0.055, 0.045), hand=0.17,
                 fingers=4, face='real', ears=True, outline=0.0052, shade='noir', hair_r=0.95, hood_r=0.022),
    'fit': dict(shoe_h=0.07, foot=(0.2, 0.092), leg=0.45, torso=0.35, neck=0.025, neck_r=0.042, head_r=0.19,
                head=(1.0, 0.95, 0.98), jaw=0.16, hem=(0.142, 0.106), chest=(0.152, 0.11), shoulder_x=0.134,
                arm=(0.18, 0.165), arm_r=(0.042, 0.039, 0.037), hip_x=0.068, leg_r=(0.058, 0.054, 0.05), hand=0.11,
                fingers=3, face='flat', ears=True, outline=0.0062, shade='fit', hair_r=1.05, hood_r=0.03),
    'flat': dict(shoe_h=0.07, foot=(0.2, 0.09), leg=0.40, torso=0.33, neck=0.02, neck_r=0.04, head_r=0.205,
                 head=(1.0, 0.94, 0.98), jaw=0.16, hem=(0.138, 0.104), chest=(0.148, 0.108), shoulder_x=0.13,
                 arm=(0.17, 0.155), arm_r=(0.043, 0.04, 0.038), hip_x=0.066, leg_r=(0.058, 0.054, 0.05), hand=0.11,
                 fingers=3, face='flat', ears=True, outline=0.011, shade='flat', hair_r=1.05, hood_r=0.03),
}


def _variant(**kw):
    d = dict(LOOKS['fit'])
    d.update(kw)
    return d


# The ten 2D designs that fit the world (the user, 2026-11-26: "i mean design not characters"). 'fit' is one of them;
# the rest change its shapes, face, outline or shading:
#   round    a big round head, a bean body, thin dark stick limbs and ball hands
#   chibi    a giant head on a tiny body, big eyes
#   lanky    tall and thin, a small head, big shoes
#   anime    big eyes with irises and glints, a pointed chin
#   blocky   a rounded-square head and a boxy body
#   paper    a white paper border inside the outline, like a cut-out sticker
#   ink      a thick, brushy outline and hatching in the shadows
#   soft     no outline, pastel colours, gentle shading
#   minimal  dot eyes, no brows, the simplest face
LOOKS.update({
    'round': _variant(head_r=0.215, leg=0.36, torso=0.36, stick=0.0115, bean=True, ears=False, outline=0.006,
                      hem=(0.15, 0.115), chest=(0.158, 0.118)),
    'chibi': _variant(head_r=0.245, shoe_h=0.062, foot=(0.16, 0.085), leg=0.2, torso=0.22, neck=0.0, neck_r=0.04,
                      hem=(0.132, 0.1), chest=(0.138, 0.104), shoulder_x=0.118, arm=(0.1, 0.09),
                      arm_r=(0.04, 0.037, 0.035), hip_x=0.058, leg_r=(0.054, 0.052, 0.05), hand=0.075,
                      face='toon', eye_scale=1.28, eye_v=-0.06, outline=0.007),
    'lanky': _variant(head_r=0.15, shoe_h=0.075, foot=(0.28, 0.095), leg=0.74, torso=0.48, neck=0.075, neck_r=0.032,
                      hem=(0.128, 0.09), chest=(0.148, 0.098), shoulder_x=0.132, arm=(0.285, 0.265),
                      arm_r=(0.033, 0.03, 0.028), hip_x=0.064, leg_r=(0.044, 0.041, 0.039), hand=0.11),
    'anime': _variant(face='toon', eye_scale=1.38, eye_v=-0.09, head=(0.95, 0.95, 1.0), jaw=0.34, outline=0.0048),
    'blocky': _variant(square=3.6, sq=3.2, face='dot', outline=0.0068, ears=False, limb_segs=6),
    'paper': _variant(outline=0.011, paper=True),
    'ink': _variant(outline=0.0085, wobble=0.7, hatch=True),
    'soft': _variant(outline=0.0, pastel=0.16, fitx=dict(shade=0.0, flatness=0.42, rim=0.35, gain=1.45)),
    'minimal': _variant(face='dot', brows=False, ears=False, outline=0.0052, head_r=0.2),
})
DESIGNS = ['round', 'fit', 'chibi', 'lanky', 'anime', 'blocky', 'paper', 'ink', 'soft', 'minimal']

# Ten more, in different art styles (the user, 2026-11-26: "make 10 more and do different style"):
#   hose    1930s rubber-hose cartoon: pie-cut eyes, white gloves, bendy noodle limbs, big shoes
#   noir2   comic noir: lit by the scene but inked to black and white; only the hoodie keeps its green
#   neon    a dark body with a glowing neon outline and eyes
#   story   storybook: watercolour-like fills and a brown, brushy outline
#   retro   1950s flat graphic style: wide shoulders, a narrow waist, stick limbs, dot eyes, no outline
#   vinyl   a glossy collectible toy: big head, shiny highlights
#   crayon  a crayon drawing: streaky colour with paper showing through, a rough outline
#   shadow  a black silhouette with glowing eyes and a rim of light round its edges
#   pop     pop art: bold colours, halftone dots in the shadows, a thick outline
#   pencil  a notebook doodle: pencil-grey lines, paper-pale colours, hatching in the shadows
LOOKS.update({
    'hose': _variant(head_r=0.205, leg=0.38, torso=0.34, stick=0.017, bean=True, noodle=0.045, gloves=True, hand_ball=1.55,
                     foot=(0.27, 0.11), shoe_h=0.09, face='pie', brows=False, ears=False, outline=0.0075,
                     colors=dict(shoe='#2a211c', sole='#1a1512', accent='#2a211c'), sat=0.75),
    'noir2': _variant(noir=0.36, outline=0.0075, fitx=dict(shade=0.0, rim=0.6)),
    'neon': _variant(dark_fill=0.12, ink_col=(0.15, 2.6, 3.2), outline=0.0055, glow_eyes=(0.6, 2.8, 3.2),
                     fitx=dict(gain=1.3, rim=1.2)),
    'story': _variant(grain=0.22, ink_col=(0.22, 0.12, 0.07), wobble=0.5, outline=0.0055, fitx=dict(shade=0.15, flatness=0.6)),
    'retro': _variant(stick=0.012, hem=(0.085, 0.078), chest=(0.205, 0.112), shoulder_x=0.18, sq=2.6, face='dot', outline=0.0, ears=False,
                      sat=0.8, fitx=dict(shade=0.0, flatness=1.0, rim=0.25)),
    'vinyl': _variant(head_r=0.23, leg=0.34, torso=0.3, gloss=0.55, outline=0.008, fitx=dict(flatness=0.55, shade=0.15)),
    'crayon': _variant(streak=True, grain=0.12, ink_col=(0.08, 0.08, 0.13), wobble=1.0, outline=0.008),
    'shadow': _variant(dark_fill=0.05, glow_eyes=(3.0, 3.0, 2.6), outline=0.0, rim_all=True,
                       fitx=dict(rim=3.0, gain=1.0, floor=0.0)),
    'pop': _variant(sat=1.35, dots=True, outline=0.011, fitx=dict(shade=0.3)),
    'pencil': _variant(paper_fill=0.42, hatch=True, ink_col=(0.28, 0.28, 0.3), wobble=0.9, outline=0.0045,
                       fitx=dict(shade=0.15)),
})
DESIGNS2 = ['hose', 'noir2', 'neon', 'story', 'retro', 'vinyl', 'crayon', 'shadow', 'pop', 'pencil']


# ------------------------------------------------------------------ materials
def _new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m, nt


def _scaled(c, k):
    return tuple(max(0.0, min(1.0, x * k)) for x in c)


def mat_cel(name, base, key, shadow=0.6, cool=(0.92, 0.95, 1.08), hi=1.1, rim=0.22, step=0.47):
    """A glowing cel material: two tones (and a small highlight) from the angle to a fixed key light, plus a rim of
    light on the lit side's silhouette. It ignores the room's lights, so the figure stays bright and clean."""
    m, nt = _new_mat(name)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    dot = nt.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = key
    nt.links.new(geo.outputs['Normal'], dot.inputs[0])
    mad = nt.nodes.new('ShaderNodeMath')
    mad.operation = 'MULTIPLY_ADD'
    mad.inputs[1].default_value, mad.inputs[2].default_value = 0.5, 0.5
    nt.links.new(dot.outputs['Value'], mad.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    cr = ramp.color_ramp
    cr.interpolation = 'CONSTANT'
    sh = tuple(max(0.0, min(1.0, base[i] * shadow * cool[i])) for i in range(3))
    cr.elements[0].position, cr.elements[0].color = 0.0, (*sh, 1)
    cr.elements[1].position, cr.elements[1].color = step, (*base, 1)
    if hi:
        e = cr.elements.new(0.93)
        e.color = (*_scaled(base, hi), 1)
    nt.links.new(mad.outputs[0], ramp.inputs['Fac'])
    col = ramp.outputs['Color']
    if rim:
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = 0.5
        gt = nt.nodes.new('ShaderNodeMath')
        gt.operation = 'GREATER_THAN'
        gt.inputs[1].default_value = 0.74
        nt.links.new(lw.outputs['Facing'], gt.inputs[0])
        lit = nt.nodes.new('ShaderNodeMath')
        lit.operation = 'GREATER_THAN'
        lit.inputs[1].default_value = 0.55
        nt.links.new(mad.outputs[0], lit.inputs[0])
        both = nt.nodes.new('ShaderNodeMath')
        both.operation = 'MULTIPLY'
        nt.links.new(gt.outputs[0], both.inputs[0])
        nt.links.new(lit.outputs[0], both.inputs[1])
        sc = nt.nodes.new('ShaderNodeVectorMath')
        sc.operation = 'SCALE'
        sc.inputs[0].default_value = (rim, rim * 0.97, rim * 0.92)
        nt.links.new(both.outputs[0], sc.inputs['Scale'])
        add = nt.nodes.new('ShaderNodeVectorMath')
        add.operation = 'ADD'
        nt.links.new(col, add.inputs[0])
        nt.links.new(sc.outputs['Vector'], add.inputs[1])
        col = add.outputs['Vector']
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(col, em.inputs['Color'])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    m['glows'] = True
    return m


def mat_fit(name, base, gain=1.55, floor=0.06, shade=0.22, rim=0.55, flatness=0.78, stripe=None, period=0.055,
            hatch=False, noir=None, keep=False, grain=0.0, streak=False, dots=False, gloss=0.0, rim_all=False):
    """Flat but lit by the scene: the diffuse light is gathered with a normal turned mostly towards the camera, so it
    lands evenly, like on a drawing, but in the colour and strength of the scene's lights where he stands (cast
    shadows included). The side turned away from the light gets a small cel shadow, and edges a light grazes from
    behind take that light as a rim. It glows the result, so nothing else shades it."""
    m, nt = _new_mat(name)
    geo = nt.nodes.new('ShaderNodeNewGeometry')

    def vmath(op, a=None, b=None, scale=None):
        n = nt.nodes.new('ShaderNodeVectorMath')
        n.operation = op
        if a is not None:
            nt.links.new(a, n.inputs[0])
        if b is not None:
            nt.links.new(b, n.inputs[1])
        if scale is not None:
            if isinstance(scale, float):
                n.inputs['Scale'].default_value = scale
            else:
                nt.links.new(scale, n.inputs['Scale'])
        return n

    def math(op, a, b=None, c=None):
        n = nt.nodes.new('ShaderNodeMath')
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                nt.links.new(v, n.inputs[i])
        return n

    flatn = vmath('NORMALIZE', vmath('ADD', vmath('SCALE', geo.outputs['Normal'], scale=1 - flatness).outputs['Vector'],
                                     vmath('SCALE', geo.outputs['Incoming'], scale=flatness).outputs['Vector']).outputs['Vector'])
    dF = nt.nodes.new('ShaderNodeBsdfDiffuse')
    dF.inputs['Color'].default_value = (1, 1, 1, 1)
    nt.links.new(flatn.outputs['Vector'], dF.inputs['Normal'])
    rgbF = nt.nodes.new('ShaderNodeShaderToRGB')
    nt.links.new(dF.outputs[0], rgbF.inputs[0])
    dT = nt.nodes.new('ShaderNodeBsdfDiffuse')
    dT.inputs['Color'].default_value = (1, 1, 1, 1)
    rgbT = nt.nodes.new('ShaderNodeShaderToRGB')
    nt.links.new(dT.outputs[0], rgbT.inputs[0])
    bwF = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(rgbF.outputs['Color'], bwF.inputs[0])
    bwT = nt.nodes.new('ShaderNodeRGBToBW')
    nt.links.new(rgbT.outputs['Color'], bwT.inputs[0])
    ratio = math('DIVIDE', bwT.outputs[0], math('MAXIMUM', bwF.outputs[0], 1e-4).outputs[0])
    away = math('LESS_THAN', ratio.outputs[0], 0.55)
    k = math('MULTIPLY', math('MULTIPLY_ADD', away.outputs[0], -shade, 1.0).outputs[0], gain)
    bc = nt.nodes.new('ShaderNodeRGB')
    bc.outputs[0].default_value = (*base, 1)
    basec = bc.outputs[0]
    if stripe is not None:   # horizontal bands of a second colour, `period` metres apart (a striped tee)
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs[0])
        band = math('GREATER_THAN', math('FRACT', math('DIVIDE', sep.outputs['Z'], period).outputs[0]).outputs[0], 0.5)
        b2 = nt.nodes.new('ShaderNodeRGB')
        b2.outputs[0].default_value = (*stripe, 1)
        diff = vmath('SUBTRACT', b2.outputs[0], bc.outputs[0])
        basec = vmath('ADD', bc.outputs[0], vmath('SCALE', diff.outputs['Vector'], scale=band.outputs[0]).outputs['Vector']).outputs['Vector']
    lit = vmath('SCALE', vmath('MULTIPLY', basec, rgbF.outputs['Color']).outputs['Vector'], scale=k.outputs[0])
    lit = vmath('ADD', lit.outputs['Vector'], vmath('SCALE', basec, scale=floor).outputs['Vector'])
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.45
    edge = math('GREATER_THAN', lw.outputs['Facing'], 0.62)
    behind = math('GREATER_THAN', ratio.outputs[0], 1.35)
    rmask = edge.outputs[0] if rim_all else math('MULTIPLY', edge.outputs[0], behind.outputs[0]).outputs[0]
    rimc = vmath('SCALE', rgbT.outputs['Color'], scale=math('MULTIPLY', rmask, rim).outputs[0])
    col = vmath('ADD', lit.outputs['Vector'], rimc.outputs['Vector'])
    tco = nt.nodes.new('ShaderNodeTexCoord')
    sepo = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tco.outputs['Object'], sepo.inputs[0])
    if grain:   # watercolour: the colour pools a little lighter and darker across the surface
        for sc_, amp in ((22.0, grain), (5.0, grain * 0.6)):
            nz = nt.nodes.new('ShaderNodeTexNoise')
            nz.inputs['Scale'].default_value = sc_
            nz.inputs['Detail'].default_value = 4.0
            nt.links.new(tco.outputs['Object'], nz.inputs['Vector'])
            f = math('MULTIPLY_ADD', nz.outputs['Fac'], 2 * amp, 1 - amp)
            col = vmath('SCALE', col.outputs['Vector'], scale=f.outputs[0])
    if streak:   # crayon: streaks of paper showing through the colour
        wv = nt.nodes.new('ShaderNodeTexWave')
        wv.wave_type, wv.bands_direction = 'BANDS', 'DIAGONAL'
        wv.inputs['Scale'].default_value = 60.0
        wv.inputs['Distortion'].default_value = 8.0
        wv.inputs['Detail'].default_value = 3.0
        nt.links.new(tco.outputs['Object'], wv.inputs['Vector'])
        gap = math('MULTIPLY', math('LESS_THAN', wv.outputs['Fac'], 0.3).outputs[0], 0.6)
        paper = nt.nodes.new('ShaderNodeRGB')
        paper.outputs[0].default_value = (0.86, 0.83, 0.76, 1)
        toward = vmath('SUBTRACT', paper.outputs[0], col.outputs['Vector'])
        col = vmath('ADD', col.outputs['Vector'], vmath('SCALE', toward.outputs['Vector'], scale=gap.outputs[0]).outputs['Vector'])
    if dots:   # pop art: halftone dots across the shadow side
        s1 = math('SINE', math('MULTIPLY', sepo.outputs['X'], 260.0).outputs[0])
        s2 = math('SINE', math('MULTIPLY', sepo.outputs['Z'], 260.0).outputs[0])
        dot = math('GREATER_THAN', math('MULTIPLY', s1.outputs[0], s2.outputs[0]).outputs[0], 0.25)
        dk = math('MULTIPLY_ADD', math('MULTIPLY', dot.outputs[0], away.outputs[0]).outputs[0], -0.62, 1.0)
        col = vmath('SCALE', col.outputs['Vector'], scale=dk.outputs[0])
    if gloss:   # a vinyl toy's shine: hard white highlights where the scene's lights reflect
        gl = nt.nodes.new('ShaderNodeBsdfGlossy')
        gl.inputs['Roughness'].default_value = 0.22
        glc = nt.nodes.new('ShaderNodeShaderToRGB')
        nt.links.new(gl.outputs[0], glc.inputs[0])
        glb = nt.nodes.new('ShaderNodeRGBToBW')
        nt.links.new(glc.outputs['Color'], glb.inputs[0])
        spec = math('MULTIPLY', math('GREATER_THAN', glb.outputs[0], 0.35).outputs[0], gloss)
        wh = nt.nodes.new('ShaderNodeRGB')
        wh.outputs[0].default_value = (1, 1, 1, 1)
        col = vmath('ADD', col.outputs['Vector'], vmath('SCALE', wh.outputs[0], scale=spec.outputs[0]).outputs['Vector'])
    if noir is not None:   # inked to two tones: black and paper white, or (keep) the colour's own dark and light
        bw = nt.nodes.new('ShaderNodeRGBToBW')
        nt.links.new(col.outputs['Vector'], bw.inputs[0])
        lit_ = math('GREATER_THAN', bw.outputs[0], noir)
        lo = nt.nodes.new('ShaderNodeRGB')
        hi = nt.nodes.new('ShaderNodeRGB')
        lo.outputs[0].default_value = (*(_scaled(base, 0.32) if keep else (0.015, 0.015, 0.015)), 1)
        hi.outputs[0].default_value = (*(_scaled(base, 1.05) if keep else (0.88, 0.87, 0.84)), 1)
        span_ = vmath('SUBTRACT', hi.outputs[0], lo.outputs[0])
        col = vmath('ADD', lo.outputs[0], vmath('SCALE', span_.outputs['Vector'], scale=lit_.outputs[0]).outputs['Vector'])
    if hatch:   # ink hatching across the shadow side: diagonal lines 1.2 cm apart
        tc = nt.nodes.new('ShaderNodeTexCoord')
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(tc.outputs['Object'], sep.inputs[0])
        diag = math('MULTIPLY_ADD', sep.outputs['X'], 0.7, sep.outputs['Z'])
        line = math('LESS_THAN', math('FRACT', math('DIVIDE', diag.outputs[0], 0.012).outputs[0]).outputs[0], 0.38)
        darken = math('MULTIPLY_ADD', math('MULTIPLY', line.outputs[0], away.outputs[0]).outputs[0], -0.7, 1.0)
        col = vmath('SCALE', col.outputs['Vector'], scale=darken.outputs[0])
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(col.outputs['Vector'], em.inputs['Color'])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    m['lit_by_scene'] = True
    return m


def mat_flat(name, base):
    m, nt = _new_mat(name)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*base, 1)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    m['glows'] = True
    return m


def mat_lit(name, base, rough=0.5, sss=0.0, bump=0.0, bump_scale=70.0, coat=0.0, spec=0.5):
    """A material lit by the room: clay (sss and a fine bumpy surface) or the faceless figure's matte plastic."""
    m, nt = _new_mat(name)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.6, 0.35, 0.25)
        b.inputs['Subsurface Scale'].default_value = 0.01
    if coat:
        b.inputs['Coat Weight'].default_value = coat
    if bump:
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = bump_scale
        nz.inputs['Detail'].default_value = 6.0
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        vo = nt.nodes.new('ShaderNodeTexVoronoi')
        vo.feature = 'DISTANCE_TO_EDGE'
        vo.inputs['Scale'].default_value = bump_scale * 0.45
        nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.002
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        bp2 = nt.nodes.new('ShaderNodeBump')
        bp2.inputs['Strength'].default_value = bump * 0.6
        bp2.inputs['Distance'].default_value = 0.0015
        nt.links.new(vo.outputs['Distance'], bp2.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], bp2.inputs['Normal'])
        nt.links.new(bp2.outputs['Normal'], b.inputs['Normal'])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(b.outputs[0], out.inputs['Surface'])
    return m


def mat_ink(name, col=(0.018, 0.014, 0.012)):
    """The inverted hull's material: only its far side shows, as an outline around the silhouette."""
    m, nt = _new_mat(name)
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*col, 1)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    m.use_backface_culling = True
    m['glows'] = True
    return m


FIT = dict(gain=1.55, floor=0.06, shade=0.22, rim=0.55, flatness=0.78)   # the fit look's light response; a shot can change it


def palette(look, key, tag):
    """Every part's material for a look, keyed by part name."""
    C = {k: lin(v) for k, v in JAX.items()}
    parts = ('skin', 'lid', 'hair', 'hoodie', 'rib', 'pocket', 'jeans', 'jeans_dark', 'shoe', 'sole', 'accent', 'iris', 'pupil',
             'brow', 'mouth', 'string', 'white', 'pack', 'strap', 'stick', 'glove')
    M = {}
    shade = LOOKS[look]['shade']
    for p in parts:
        c = C[p]
        n = f'{tag}_{p}'
        if shade == 'cel':
            if p in ('white', 'pupil', 'brow', 'mouth'):
                M[p] = mat_flat(n, c)
            elif p == 'hair':
                M[p] = mat_cel(n, c, key, shadow=0.55, hi=1.35, rim=0.12)
            else:
                M[p] = mat_cel(n, c, key, rim=0.2 if p in ('skin', 'hoodie', 'jeans') else 0.0)
        elif shade == 'flat':
            M[p] = mat_flat(n, c)
        elif shade == 'fit':
            P = LOOKS[look]
            fitx = dict(FIT, **P.get('fitx', {}))
            if P.get('colors') and p in P['colors']:
                c = lin(P['colors'][p])
            if P.get('pastel') and p not in ('pupil', 'brow', 'mouth', 'stick'):
                c = tuple(x + (1 - x) * P['pastel'] for x in c)
            if P.get('sat') and p not in ('white',):
                g = sum(c) / 3
                c = tuple(max(0.0, min(1.0, g + (x - g) * P['sat'])) for x in c)
            if P.get('paper_fill') and p not in ('pupil', 'brow', 'mouth', 'stick'):
                paper = (0.86, 0.83, 0.77)
                c = tuple(pp + (x - pp) * P['paper_fill'] for pp, x in zip(paper, c))
            if P.get('dark_fill') and p not in ('white',):
                c = tuple(x * P['dark_fill'] + d for x, d in zip(c, (0.004, 0.005, 0.012)))
            style = {k: P[k] for k in ('noir', 'grain', 'streak', 'dots', 'gloss', 'rim_all') if k in P}
            if 'noir' in P:
                style['keep'] = p in ('hoodie', 'rib', 'pocket', 'accent')
            if p == 'white':
                M[p] = mat_flat(n, _scaled(c, 0.9))
            elif P.get('glow_eyes') and p == 'pupil':
                M[p] = mat_flat(n, P['glow_eyes'])
            else:
                M[p] = mat_fit(n, c, hatch=P.get('hatch', False), **fitx, **style)
        elif shade == 'noir':
            if p in ('hoodie', 'rib', 'pocket', 'accent'):
                M[p] = mat_cel(n, _scaled(c, 1.05), key, shadow=0.32, hi=0, rim=0.0, step=0.5)
            elif p in ('pupil', 'brow', 'mouth', 'iris'):
                M[p] = mat_flat(n, (0.012, 0.012, 0.012))
            elif p == 'white':
                M[p] = mat_flat(n, (0.92, 0.92, 0.92))
            elif p == 'hair':
                M[p] = mat_cel(n, (0.36, 0.36, 0.36), key, shadow=0.02, hi=2.4, rim=0.0, step=0.55)
            elif p in ('jeans', 'jeans_dark', 'pack', 'strap'):
                M[p] = mat_cel(n, (0.2, 0.2, 0.2), key, shadow=0.05, hi=0, rim=0.0, step=0.5)
            else:   # skin, shoes, strings: white in the light, black in the shadow
                M[p] = mat_cel(n, (0.88, 0.88, 0.88), key, shadow=0.015, hi=0, rim=0.0, step=0.47)
        elif shade == 'clay':
            M[p] = mat_lit(n, c, rough=0.62 if p != 'pupil' else 0.15, sss=0.18 if p in ('skin', 'lid') else 0.06,
                           bump=0.0 if p in ('pupil', 'white') else 0.4, bump_scale=55.0, spec=0.35 if p != 'pupil' else 0.9)
        else:   # matte: the faceless figure
            if p == 'skin':
                c = lin(JAX['mannequin'])
            M[p] = mat_lit(n, c, rough=0.42 if p == 'skin' else 0.7, coat=0.25 if p == 'skin' else 0.0,
                           spec=0.45)
    ink = {'cel': (0.04, 0.025, 0.02), 'flat': (0.045, 0.032, 0.028), 'noir': (0.0, 0.0, 0.0), 'fit': (0.03, 0.022, 0.02)}.get(shade)
    ink = LOOKS[look].get('ink_col', ink)
    if ink:
        M['ink'] = mat_ink(f'{tag}_ink', ink)
    if LOOKS[look].get('paper'):
        M['paper'] = mat_ink(f'{tag}_paper', (0.93, 0.91, 0.86))
    return M


# ------------------------------------------------------------------ geometry
CLAY_LUMPS = {}


def _lumps(ob, strength=0.0035):
    tex = CLAY_LUMPS.get('tex')
    if tex is None or tex.name not in bpy.data.textures:
        tex = bpy.data.textures.new('clay_lumps', 'CLOUDS')
        tex.noise_scale = 0.045
        CLAY_LUMPS['tex'] = tex
    md = ob.modifiers.new('lumps', 'DISPLACE')
    md.texture, md.strength, md.mid_level = tex, strength, 0.5


def _ob(name, me, mat, coll, parent, smooth=True, sub=0):
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = parent
    if sub:
        md = ob.modifiers.new('smooth', 'SUBSURF')
        md.levels, md.render_levels = 1, sub
    return ob


def ellipsoid(name, c, r3, mat, coll, parent, axes=None, segs=32, rings=16, deform=None, sub=0):
    """A smooth ellipsoid: radii r3 along its own axes (columns X, Y, Z, unit vectors in figure space)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0)
    R = Matrix.Identity(3) if axes is None else Matrix((axes[0], axes[1], axes[2])).transposed()
    c = Vector(c)
    for v in bm.verts:
        p = Vector((v.co.x * r3[0], v.co.y * r3[1], v.co.z * r3[2]))
        if deform:
            p = deform(p)
        v.co = c + R @ p
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _ob(name, me, mat, coll, parent, sub=sub)


def _spline(pts, n):
    """n points along a uniform Catmull-Rom spline through pts."""
    pts = [Vector(p) for p in pts]
    if len(pts) == 2:
        return [pts[0].lerp(pts[1], i / (n - 1)) for i in range(n)]
    P = [pts[0] + (pts[0] - pts[1])] + pts + [pts[-1] + (pts[-1] - pts[-2])]
    segs = len(pts) - 1
    out = []
    for i in range(n):
        t = i / (n - 1) * segs
        k = min(int(t), segs - 1)
        u = t - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u))
    return out


def _interp(vals, n):
    segs = len(vals) - 1
    out = []
    for i in range(n):
        t = i / (n - 1) * segs
        k = min(int(t), segs - 1)
        u = t - k
        out.append(vals[k] * (1 - u) + vals[k + 1] * u)
    return out


def tube(name, ctrl, radii, mat, coll, parent, n=None, segs=14, flat=1.0, side=None, caps=(True, True), sub=1):
    """A smooth tube through the control points, its radius running through `radii` (one per point), with round
    ends. flat < 1 squashes its section towards `side` (a figure-space direction), for ribbons like hair locks."""
    n = n or max(8, 7 * (len(ctrl) - 1))
    P = _spline(ctrl, n)
    R = _interp(list(radii), n)
    T = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    hint = Vector(side) if side is not None else (Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0)))
    N = (hint - T[0] * hint.dot(T[0]))
    if N.length < 1e-6:
        N = T[0].orthogonal()
    N.normalize()
    frames = []
    for i in range(n):
        if i:
            N = T[i - 1].rotation_difference(T[i]) @ N
            N = (N - T[i] * N.dot(T[i])).normalized()
        frames.append((N.copy(), T[i].cross(N)))
    bm = bmesh.new()

    def ring(c, f, r):
        Nn, Bn = f
        return [bm.verts.new(c + Nn * (r * flat * math.cos(2 * math.pi * j / segs)) + Bn * (r * math.sin(2 * math.pi * j / segs)))
                for j in range(segs)]

    rings = []
    tips = [None, None]
    if caps[0] and R[0] > 1e-4:
        for s in (0.96, 0.8, 0.5):
            rings.append(ring(P[0] - T[0] * (R[0] * math.sqrt(1 - s * s)), frames[0], R[0] * s))
        tips[0] = bm.verts.new(P[0] - T[0] * R[0])
    for i in range(n):
        rings.append(ring(P[i], frames[i], max(R[i], 1e-4)))
    if caps[1] and R[-1] > 1e-4:
        for s in (0.8, 0.5, 0.2):
            rings.append(ring(P[-1] + T[-1] * (R[-1] * math.sqrt(1 - s * s)), frames[-1], R[-1] * s))
        tips[1] = bm.verts.new(P[-1] + T[-1] * R[-1])
    if caps[0] and tips[0] is not None:
        rings = rings[:3][::-1] + rings[3:]   # cap rings ran outwards; order them from the tip
    for a, b in zip(rings, rings[1:]):
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((a[j], a[k], b[k], b[j]))
    if tips[0] is not None:
        for j in range(segs):
            bm.faces.new((tips[0], rings[0][(j + 1) % segs], rings[0][j]))
    else:
        bm.faces.new(rings[0][::-1])
    if tips[1] is not None:
        for j in range(segs):
            bm.faces.new((rings[-1][j], rings[-1][(j + 1) % segs], tips[1]))
    else:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _ob(name, me, mat, coll, parent, sub=sub)


def loft(name, rings, mat, coll, parent, segs=28, axis='z', sub=2, sq=2.0):
    """A closed smooth shape through elliptical rings (t, ra, rb, ca, cb), bottom to top: along z the ring lies in the
    xy plane at z = t (radii ra along x, rb along y, centre (ca, cb)); along y it lies in the xz plane at y = t."""
    bm = bmesh.new()
    loops = []
    for (t, ra, rb, ca, cb) in rings:
        loop = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            ex = 2.0 / sq   # sq 2: an ellipse; higher: a rounded rectangle
            co = math.copysign(abs(math.cos(a)) ** ex, math.cos(a))
            si = math.copysign(abs(math.sin(a)) ** ex, math.sin(a))
            if axis == 'z':
                loop.append(bm.verts.new((ca + ra * co, cb + rb * si, t)))
            else:
                loop.append(bm.verts.new((ca + ra * co, t, cb + rb * si)))
        loops.append(loop)
    for a, b in zip(loops, loops[1:]):
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((a[j], a[k], b[k], b[j]))
    for loop, end in ((loops[0], 0), (loops[-1], 1)):
        c = sum((v.co for v in loop), Vector()) / len(loop)
        tip = bm.verts.new(c)
        for j in range(segs):
            k = (j + 1) % segs
            bm.faces.new((loop[j], loop[k], tip) if end else (loop[k], loop[j], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return _ob(name, me, mat, coll, parent, sub=sub)


def hull(ob, w, mat, coll, wobble=0.0):
    """An inverted hull: the part, grown by w along its normals and turned inside out, with a backface-culled ink
    material, so only a rim of it shows around the silhouette."""
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = bpy.data.meshes.new_from_object(ev)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    for v in bm.verts:
        k = 1.0 + wobble * noise.noise(v.co * 38.0) if wobble else 1.0   # a brushy line: thicker and thinner
        v.co += v.normal * w * max(0.15, k)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    h = bpy.data.objects.new(ob.name + '_ink', me)
    coll.objects.link(h)
    h.parent = ob.parent
    h.matrix_parent_inverse = ob.matrix_parent_inverse
    h.matrix_basis = ob.matrix_basis
    h.visible_shadow = False
    return h


# ------------------------------------------------------------------ the figure
def _sph(theta, phi):
    """A unit direction: theta round from the front (0 = -y, +90 = his left, +x), phi up from the equator."""
    t, p = math.radians(theta), math.radians(phi)
    return Vector((math.sin(t) * math.cos(p), -math.cos(t) * math.cos(p), math.sin(p)))


def build(look, coll, at=(0.0, 0.0, 0.0), facing=0.0, key=(-0.45, -0.6, 0.66), tag=None, head_turn=0.0, gaze=0.0,
          expr='uneasy', pose='strap', pack=True):
    P = LOOKS[look]
    tag = tag or f'jax_{look}'
    key = tuple(Vector(key).normalized())
    M = palette(look, key, tag)
    root = bpy.data.objects.new(tag, None)
    coll.objects.link(root)
    root.location = at
    root.rotation_euler = (0, 0, math.radians(facing))
    made = [root]
    sh, r = P['shoe_h'], P['head_r']
    hip = sh + P['leg']
    sho = hip + P['torso']
    nk = sho + P['neck']
    hc = Vector((0.0, 0.0, nk + r * (0.8 if P['face'] in ('real', None) else 0.74)))
    T = P['torso']

    def add(ob, ink=True):
        mname = ob.data.materials[0].name if ob.data.materials else ''
        if P['shade'] == 'clay' and not mname.endswith(('_pupil', '_white')):
            _lumps(ob, 0.0035 if max(ob.dimensions) > 0.08 else 0.0012)
        made.append(ob)
        if ink and P['outline'] and 'ink' in M:
            if P.get('paper'):   # a white paper border, with the ink line round it
                made.append(hull(ob, P['outline'], M['paper'], coll))
                made.append(hull(ob, P['outline'] + 0.0035, M['ink'], coll))
            else:
                made.append(hull(ob, P['outline'], M['ink'], coll, wobble=P.get('wobble', 0.0)))
        return ob

    # ---- jeans: hips and legs, with a turned-up hem
    hx, hy = P['hem']
    stick = P.get('stick')
    lsegs = P.get('limb_segs', 14)
    if not stick:
        add(loft(f'{tag}_hips', [(hip - 0.1, hx * 0.9, hy * 0.9, 0, 0), (hip - 0.05, hx * 0.95, hy * 0.95, 0, 0),
                                 (hip + 0.03, hx * 0.97, hy * 0.97, 0, 0), (hip + 0.06, hx * 0.9, hy * 0.9, 0, 0)],
                 M['jeans'], coll, root, sq=P.get('sq', 2.0)))
    lr = P['leg_r']
    for s in (-1, 1):
        Hj = Vector((s * P['hip_x'], 0.0, hip - 0.02))
        A = Vector((s * (P['hip_x'] + 0.014), 0.012, sh + 0.025))
        K = Hj.lerp(A, 0.5) + Vector((s * P.get('noodle', 0.0) * 0.4, -0.014 - P.get('noodle', 0.0), 0))
        if stick:   # a thin dark stick from under the body to the shoe
            add(tube(f'{tag}_leg{s}', [Hj + Vector((0, 0, 0.06)), Hj, K, A + Vector((0, 0, 0.02))], [stick] * 4, M['stick'],
                     coll, root, segs=10))
        else:
            add(tube(f'{tag}_leg{s}', [Hj + Vector((0, 0, 0.05)), Hj, K, A], [lr[0] * 0.96, lr[0], lr[1], lr[2]], M['jeans'],
                     coll, root, caps=(True, False), segs=lsegs))
            add(tube(f'{tag}_cuff{s}', [A + Vector((0, 0, 0.03)), A - Vector((0, 0, 0.005))], [lr[2] * 1.06, lr[2] * 1.12],
                     M['jeans_dark'], coll, root, n=4, caps=(False, False), segs=lsegs))
        # ---- sneakers, toes out a little
        fl, fw = P['foot']
        rot = Matrix.Rotation(math.radians(s * 8), 3, 'Z')
        base = Vector((A.x, A.y - 0.02 * fl, 0.0))
        up = [(0.3 * fl, fw * 0.36, sh * 0.42, 0, sh * 0.52), (0.24 * fl, fw * 0.46, sh * 0.52, 0, sh * 0.54),
              (0.05 * fl, fw * 0.5, sh * 0.56, 0, sh * 0.55), (-0.3 * fl, fw * 0.52, sh * 0.44, 0, sh * 0.44),
              (-0.56 * fl, fw * 0.45, sh * 0.34, 0, sh * 0.37), (-0.67 * fl, fw * 0.26, sh * 0.22, 0, sh * 0.33)]
        sole = [(0.31 * fl, fw * 0.4, sh * 0.14, 0, sh * 0.13), (0.22 * fl, fw * 0.5, sh * 0.15, 0, sh * 0.13),
                (-0.3 * fl, fw * 0.55, sh * 0.15, 0, sh * 0.13), (-0.6 * fl, fw * 0.47, sh * 0.15, 0, sh * 0.14),
                (-0.7 * fl, fw * 0.28, sh * 0.13, 0, sh * 0.15)]
        for nm, rings, mat in (('shoe', up, M['shoe']), ('sole', sole, M['sole'])):
            ob = loft(f'{tag}_{nm}{s}', rings, mat, coll, root, axis='y')
            for v in ob.data.vertices:
                v.co = base + rot @ v.co
            add(ob)
        stripe = [base + rot @ Vector((s * fw * 0.5, y * fl, sh * z)) for y, z in ((0.22, 0.42), (0.0, 0.5), (-0.28, 0.38))]
        add(tube(f'{tag}_stripe{s}', stripe, [0.006, 0.008, 0.005], M['accent'], coll, root, flat=0.5,
                 side=(s, 0, 0)), ink=False)

    # ---- the hoodie: body, ribbed hem, kangaroo pocket, hood and drawstrings
    cx, cy = P['chest']
    nr = P['neck_r']
    bottom = ([(hip - 0.075, hx * 0.42, hy * 0.42, 0, 0), (hip - 0.05, hx * 0.86, hy * 0.86, 0, 0)] if P.get('bean') else
              [(hip - 0.04, hx * 0.98, hy * 0.98, 0, 0), (hip - 0.02, hx, hy, 0, 0)])
    add(loft(f'{tag}_hoodie', bottom + [(hip + T * 0.3, (hx + cx) / 2, (hy + cy) / 2, 0, 0), (hip + T * 0.62, cx, cy, 0, 0),
                                        (sho - T * 0.12, cx * 0.99, cy * 0.96, 0, 0.004), (sho - T * 0.03, cx * 0.95, cy * 0.88, 0, 0.007),
                                        (sho + 0.004, cx * 0.7, cy * 0.68, 0, 0.01), (sho + 0.014, nr * 1.3, nr * 1.25, 0, 0.01)],
             M['hoodie'], coll, root, sq=P.get('sq', 2.0)))
    if not P.get('bean'):
        add(loft(f'{tag}_rib', [(hip - 0.052, hx * 1.0, hy * 1.0, 0, 0), (hip - 0.04, hx * 1.02, hy * 1.02, 0, 0),
                                (hip - 0.012, hx * 1.025, hy * 1.025, 0, 0), (hip - 0.002, hx * 1.0, hy * 1.0, 0, 0)],
                 M['rib'], coll, root, sq=P.get('sq', 2.0)), ink=False)
    add(ellipsoid(f'{tag}_pocket', (0, -(hy + (cy - hy) * 0.25) * 0.97, hip + T * 0.2), (hx * 0.6, 0.016, T * 0.15),
                  M['pocket'], coll, root), ink=False)
    hr = P['hood_r']
    arc = []
    for a in range(-55, 236, 20):
        t = math.radians(a)
        back = max(0.0, math.sin(t))
        arc.append(Vector((math.cos(t) * (nr * 1.25 + hr * 1.3), math.sin(t) * (nr * 1.1 + hr * 1.3) + 0.01, sho + 0.006 + 0.035 * back * (r / 0.19) ** 0.5)))
    add(tube(f'{tag}_hood', arc, [hr * 0.7] + [hr] * (len(arc) - 2) + [hr * 0.7], M['hoodie'], coll, root, flat=0.75,
             side=(0, 0, 1)))
    for i, s in enumerate((-1, 1)):
        pts = [Vector((s * nr * 0.8, -cy * 0.72, sho + 0.004)), Vector((s * nr * 0.9, -(cy * 0.99 + 0.006), sho - T * 0.14)),
               Vector((s * nr * (1.0 + 0.15 * i), -(cy * 1.0 + 0.01), sho - T * (0.27 + 0.03 * i)))]
        add(tube(f'{tag}_string{s}', pts, [0.0055, 0.0055, 0.0065], M['string'], coll, root, segs=8), ink=False)

    # ---- the backpack and its straps
    grip = None
    if pack:
        rxp, ryp, php = cx * 0.8, cy * 0.5, T * 0.8
        yc, z0 = cy * 0.88 + ryp, sho - T * 0.9
        add(loft(f'{tag}_pack', [(z0, rxp * 0.84, ryp * 0.7, 0, yc), (z0 + 0.025, rxp * 0.97, ryp * 0.96, 0, yc),
                                 (z0 + php * 0.5, rxp, ryp, 0, yc + ryp * 0.05), (z0 + php - 0.035, rxp * 0.94, ryp * 0.9, 0, yc),
                                 (z0 + php, rxp * 0.66, ryp * 0.55, 0, yc - ryp * 0.1)], M['pack'], coll, root))
        sw = max(0.012, cx * 0.11)
        for s in (-1, 1):
            pts = [Vector((s * cx * 0.42, cy * 0.92, sho - T * 0.14)), Vector((s * cx * 0.5, cy * 0.3, sho + 0.018)),
                   Vector((s * cx * 0.56, -cy * 0.72, sho - 0.012)), Vector((s * cx * 0.6, -(cy * 1.0 + 0.009), sho - T * 0.34)),
                   Vector((s * cx * 0.78, -(cy * 0.97 + 0.008), sho - T * 0.62)), Vector((s * cx * 0.98, -cy * 0.42, sho - T * 0.8))]
            add(tube(f'{tag}_strap{s}', pts, [sw] * len(pts), M['strap'], coll, root, segs=10, flat=0.3, side=(0, 0, 1)))
            if s == -1:
                grip = Vector((s * cx * 0.6, -(cy * 1.0 + 0.03), sho - T * 0.33))

    # ---- sleeves, cuffs and hands
    ar = P['arm_r']
    for s in (-1, 1):
        S = Vector((s * P['shoulder_x'], 0.006, sho - ar[0] * 1.2))
        if pose == 'strap' and s == -1 and grip is not None:   # his right hand grips the strap at his chest
            E = S + Vector((s * 0.03, 0.04, -P['arm'][0] * 0.92))
            W = E + (grip - E).normalized() * (P['arm'][1] * 0.98)
        else:
            E = S + Vector((s * (0.03 + P.get('noodle', 0.0)), 0.016, -P['arm'][0]))
            W = E + Vector((s * 0.004 - s * P.get('noodle', 0.0) * 0.6, -0.055, -P['arm'][1] * 0.985))
        S0 = Vector((s * (P['shoulder_x'] - 0.06), 0.006, sho - ar[0] * 0.55))
        d = (W - E).normalized()
        if stick:   # a thin dark stick arm and a round ball of a hand
            add(tube(f'{tag}_arm{s}', [S0, S, E, W], [stick] * 4, M['stick'], coll, root, segs=10))
            hb = 0.03 * P.get('hand_ball', 1.0)
            add(ellipsoid(f'{tag}_ball{s}', W + d * hb * 0.75, (hb, hb, hb * 1.06), M['glove'] if P.get('gloves') else M['skin'],
                          coll, root, segs=16, rings=10))
            continue
        add(tube(f'{tag}_arm{s}', [S0, S, E, W], [ar[0] * 0.75, ar[0], ar[1], ar[2]],
                 M['hoodie'], coll, root, caps=(True, False), segs=lsegs))
        add(tube(f'{tag}_sleevecuff{s}', [W - d * 0.026, W + d * 0.004], [ar[2] * 1.07, ar[2] * 1.07], M['rib'], coll, root,
                 n=4, caps=(False, True), segs=lsegs))
        add_hand(add, tag, P, M, coll, root, W + d * 0.0, d, s)

    # ---- neck and head
    add(tube(f'{tag}_neck', [Vector((0, 0.006, sho - 0.03)), Vector((0, 0.004, hc.z - r * 0.4))], [nr, nr * 0.96], M['skin'],
             coll, root, segs=16, caps=(False, False)), ink=False)
    head_parent = bpy.data.objects.new(f'{tag}_headpivot', None)
    coll.objects.link(head_parent)
    head_parent.parent = root
    pivot = Vector((0, 0, nk))
    Rz = Matrix.Rotation(math.radians(head_turn), 4, 'Z')
    head_parent.matrix_basis = Matrix.Translation(pivot) @ Rz @ Matrix.Translation(-pivot)
    made.append(head_parent)
    build_head(add, tag, P, M, coll, head_parent, hc, gaze, expr)
    return made


def add_hand(add, tag, P, M, coll, root, W, d, s):
    """A hand at the wrist W, fingers along d, the palm towards the thigh, the thumb to the front."""
    L = P['hand']
    f = Vector((0, -1, 0))
    f = (f - d * f.dot(d)).normalized()
    X = f.cross(d)
    R = Matrix((X, -f, -d)).transposed()   # local: -z along d (to the fingertips), -y to the front (thumb side)
    inw = -s   # the palm faces the thigh: local x towards the body's middle

    def tr(p):
        return W + R @ Vector(p)

    palm_c = (inw * 0.0, 0.0, -0.24 * L)
    ob = ellipsoid(f'{tag}_palm{s}', tr(palm_c), (0.12 * L, 0.22 * L, 0.25 * L), M['skin'], coll, root,
                   axes=(R @ Vector((1, 0, 0)), R @ Vector((0, 1, 0)), R @ Vector((0, 0, 1))), segs=20, rings=12)
    add(ob)
    n = P['fingers']
    ys = [-0.15, -0.05, 0.05, 0.15] if n == 4 else [-0.13, 0.0, 0.13]
    lens = [0.36, 0.4, 0.37, 0.3] if n == 4 else [0.36, 0.38, 0.32]
    fr = 0.068 * L if n == 4 else 0.08 * L
    for i, (y, ln) in enumerate(zip(ys, lens)):
        y *= L
        a = (0.0, y, -0.4 * L)
        b = (inw * 0.035 * L, y * 1.02, -(0.4 + ln * 0.55) * L)
        c = (inw * 0.11 * L, y * 1.03, -(0.4 + ln * 0.92) * L)
        add(tube(f'{tag}_finger{s}{i}', [tr(a), tr(b), tr(c)], [fr, fr * 0.95, fr * 0.88], M['skin'], coll, root, segs=10))
    t0 = (inw * 0.04 * L, -0.17 * L, -0.14 * L)
    t1 = (inw * 0.09 * L, -0.27 * L, -0.27 * L)
    t2 = (inw * 0.12 * L, -0.29 * L, -0.38 * L)
    add(tube(f'{tag}_thumb{s}', [tr(t0), tr(t1), tr(t2)], [fr * 1.15, fr * 1.05, fr * 0.95], M['skin'], coll, root, segs=10))


def build_head(add, tag, P, M, coll, parent, hc, gaze, expr):
    r = P['head_r']
    sx, sy, sz = P['head']
    jaw = P['jaw']

    def surf(u, v, out=0.0):
        """The head's surface point (and normal) on the face at (u, v): head radii across and up from the centre,
        pushed `out` head radii along the normal."""
        k = 1 - jaw * (-v) ** 1.6 if v < 0 else 1.0
        rc = math.sqrt(max(1e-6, 1 - v * v))
        ax, ay = rc * k * sx, rc * k * sy   # the head's section at this height is an ellipse with these half-axes
        x = max(-ax * 0.999, min(ax * 0.999, u * sx))
        y = -ay * math.sqrt(max(0.0, 1 - (x / ax) ** 2))
        z = v * sz
        n = Vector((x / (k * k * sx * sx), y / (k * k * sy * sy), z / (sz * sz))).normalized()
        f = squarish(Vector((x / sx, y / sy, z / sz)), P['square']) if P.get('square') else 1.0
        return hc + Vector((x, y, z)) * (r * f) + n * (out * r), n

    head = ellipsoid(f'{tag}_head', hc, (r * sx, r * sy, r * sz), M['skin'], coll, parent, segs=64 if P['face'] is None else 48,
                     rings=32 if P['face'] is None else 24, deform=lambda p: _deform(p, r, sx, sy, sz, jaw, P['face'] is None, P.get('square', 0.0)))
    add(head)
    face = P['face']
    up = Vector((0, 0, 1))

    def axes_at(n):
        X = up.cross(n).normalized()
        Z = n.cross(X).normalized()
        return (X, n, Z)

    if P['ears']:
        for s in (-1, 1):
            c = hc + Vector((s * r * sx * 0.97, 0.03 * r, -0.1 * r))
            n = Vector((s, 0.15, 0)).normalized()
            ax = (Vector((0, -1, 0)), n, Vector((0, 0, 1)))
            add(ellipsoid(f'{tag}_ear{s}', c, (0.17 * r, 0.1 * r, 0.24 * r), M['skin'], coll, parent, axes=ax, segs=16,
                          rings=10))
    worried = expr == 'uneasy'
    es = P.get('eye_scale', 1.0)
    if face == 'toon':
        for s in (-1, 1):
            u, v = s * 0.37 * es ** 0.35, P.get('eye_v', -0.03)
            c, n = surf(u, v, -0.05)
            ax = axes_at(n)
            ew, eh = 0.19 * r * es, 0.245 * r * es
            add(ellipsoid(f'{tag}_eye{s}', c, (ew, 0.1 * r, eh), M['white'], coll, parent, axes=ax, segs=24, rings=12))
            ic, _ = surf(u + gaze * 0.07, v - 0.03 * es, 0.045 + 0.02 * (es - 1))
            add(ellipsoid(f'{tag}_iris{s}', ic, (0.115 * r * es, 0.03 * r, 0.14 * r * es), M['iris'], coll, parent, axes=ax, segs=20, rings=10), ink=False)
            pc, _ = surf(u + gaze * 0.075, v - 0.03 * es, 0.06 + 0.025 * (es - 1))
            add(ellipsoid(f'{tag}_pupil{s}', pc, (0.06 * r * es, 0.025 * r, 0.075 * r * es), M['pupil'], coll, parent, axes=ax, segs=16, rings=8), ink=False)
            gc, _ = surf(u + gaze * 0.075 + 0.045 * es, v + 0.04 * es, 0.075 + 0.03 * (es - 1))
            add(ellipsoid(f'{tag}_glint{s}', gc, (0.032 * r * es, 0.015 * r, 0.032 * r * es), M['white'], coll, parent, axes=ax, segs=12, rings=6), ink=False)
            if es > 1.2:   # big eyes get a second, smaller glint low down
                g2, _ = surf(u + gaze * 0.075 - 0.03 * es, v - 0.09 * es, 0.08 + 0.03 * (es - 1))
                add(ellipsoid(f'{tag}_glint2{s}', g2, (0.016 * r * es, 0.01 * r, 0.016 * r * es), M['white'], coll, parent, axes=ax, segs=10, rings=6), ink=False)
            # the upper lash line along the top of the eye (worried: it droops at the outer corner)
            X, Y, Z = ax
            lash = []
            for q in (-1.0, -0.6, -0.2, 0.2, 0.6, 1.0):
                droop = (0.12 if worried else 0.04) * max(0.0, q * s) * eh
                lash.append(c + X * (ew * 1.02 * q) + Z * (eh * 0.97 * math.sqrt(max(0.0, 1 - (q * 0.97) ** 2)) - droop)
                            + Y * (0.07 * r * math.sqrt(max(0.0, 1 - q * q)) + 0.02 * r))
            add(tube(f'{tag}_lash{s}', lash, [0.012 * r, 0.026 * r, 0.032 * r, 0.032 * r, 0.026 * r, 0.014 * r], M['brow'], coll,
                     parent, segs=8, flat=0.55, side=tuple(n)), ink=False)
            # brows: the inner ends lifted (worried)
            bi, bm_, bo = (s * 0.14, 0.36 if worried else 0.3), (s * 0.34, 0.37 if worried else 0.35), (s * 0.53, 0.29)
            pts = [surf(u_, v_, 0.035)[0] for (u_, v_) in (bi, bm_, bo)]
            add(tube(f'{tag}_brow{s}', pts, [0.04 * r, 0.042 * r, 0.028 * r], M['brow'], coll, parent, segs=10, flat=0.6,
                     side=tuple(n)), ink=False)
        nc, nn = surf(0, -0.19, -0.005)
        add(ellipsoid(f'{tag}_nose', nc, (0.085 * r, 0.075 * r, 0.07 * r), M['skin'], coll, parent, axes=axes_at(nn), segs=16, rings=8), ink=False)
        pts = [surf(u_, v_, 0.012)[0] for (u_, v_) in ((-0.15, -0.43), (-0.05, -0.45), (0.06, -0.445), (0.15, -0.46))]
        add(tube(f'{tag}_mouth', pts, [0.02 * r, 0.024 * r, 0.024 * r, 0.02 * r], M['mouth'], coll, parent, segs=10, flat=0.7,
                 side=(0, -1, 0)), ink=False)
    elif face == 'clay':
        for s in (-1, 1):
            u, v = s * 0.33, 0.0
            c, n = surf(u, v, -0.02)
            ax = axes_at(n)
            add(ellipsoid(f'{tag}_bead{s}', c, (0.085 * r, 0.075 * r, 0.095 * r), M['pupil'], coll, parent, axes=ax, segs=20, rings=10))
            gc, _ = surf(u + 0.035 + gaze * 0.02, v + 0.04, 0.05)
            add(ellipsoid(f'{tag}_glint{s}', gc, (0.02 * r, 0.012 * r, 0.02 * r), M['white'], coll, parent, axes=ax, segs=10, rings=6))
            bi, bm_, bo = (s * 0.17, 0.3 if worried else 0.22), (s * 0.32, 0.27), (s * 0.46, 0.2)
            pts = [surf(u_, v_, 0.04)[0] for (u_, v_) in (bi, bm_, bo)]
            add(tube(f'{tag}_brow{s}', pts, [0.045 * r, 0.048 * r, 0.04 * r], M['brow'], coll, parent, segs=12))
        nc, nn = surf(0, -0.15, -0.02)
        add(ellipsoid(f'{tag}_nose', nc, (0.11 * r, 0.1 * r, 0.1 * r), M['skin'], coll, parent, axes=axes_at(nn), segs=20, rings=10))
        pts = [surf(u_, v_, 0.0)[0] for (u_, v_) in ((-0.17, -0.42), (0.0, -0.45), (0.17, -0.43))]
        add(tube(f'{tag}_mouth', pts, [0.028 * r, 0.032 * r, 0.028 * r], M['mouth'], coll, parent, segs=10))
    elif face == 'pie':   # 1930s pie-cut eyes: tall black ovals with a white wedge cut out, and a wide grin
        for s in (-1, 1):
            c, n = surf(s * 0.25 + gaze * 0.04, -0.01, -0.004)
            ax = axes_at(n)
            add(ellipsoid(f'{tag}_pie{s}', c, (0.078 * r, 0.02 * r, 0.16 * r), M['pupil'], coll, parent, axes=ax, segs=20, rings=10), ink=False)
            X, Y, Z = ax
            tilt = Matrix.Rotation(math.radians(s * 32), 3, Y)
            w = c + X * (s * 0.028 * r) + Z * (0.07 * r) + Y * (0.014 * r)
            add(ellipsoid(f'{tag}_cut{s}', w, (0.02 * r, 0.008 * r, 0.052 * r), M['white'], coll, parent, axes=(tilt @ X, Y, tilt @ Z),
                          segs=12, rings=6), ink=False)
        pts = [surf(u_, v_, 0.012)[0] for (u_, v_) in ((-0.24, -0.3), (-0.11, -0.42), (0.11, -0.42), (0.24, -0.3))]
        add(tube(f'{tag}_mouth', pts, [0.026 * r, 0.03 * r, 0.03 * r, 0.026 * r], M['mouth'], coll, parent, segs=10, flat=0.4,
                 side=(0, -1, 0)), ink=False)
    elif face == 'dot':   # the simplest face: two dots and a little mouth
        for s in (-1, 1):
            c, n = surf(s * 0.27 + gaze * 0.04, -0.02, -0.003)
            ax = axes_at(n)
            add(ellipsoid(f'{tag}_dot{s}', c, (0.055 * r, 0.018 * r, 0.06 * r), M['pupil'], coll, parent, axes=ax, segs=16, rings=8), ink=False)
            if P.get('brows', True):
                pts = [surf(u_, v_, 0.015)[0] for (u_, v_) in ((s * 0.17, 0.2 if worried else 0.17), (s * 0.34, 0.18))]
                add(tube(f'{tag}_brow{s}', pts, [0.032 * r, 0.026 * r], M['brow'], coll, parent, segs=8, flat=0.4, side=tuple(n)), ink=False)
        pts = [surf(u_, v_, 0.01)[0] for (u_, v_) in ((-0.08, -0.32), (0.0, -0.335), (0.08, -0.32))]
        add(tube(f'{tag}_mouth', pts, [0.02 * r] * 3, M['mouth'], coll, parent, segs=8, flat=0.4, side=(0, -1, 0)), ink=False)
    elif face == 'flat':
        big = 1.12 if P['shade'] == 'fit' else 1.0
        for s in (-1, 1):
            u, v = s * 0.3, -0.04
            c, n = surf(u + gaze * 0.05, v, -0.004)
            ax = axes_at(n)
            add(ellipsoid(f'{tag}_bean{s}', c, (0.072 * r * big, 0.02 * r, 0.118 * r * big), M['pupil'], coll, parent, axes=ax, segs=20, rings=10), ink=False)
            gc, _ = surf(u + gaze * 0.05 + 0.025, v + 0.05, 0.016)
            add(ellipsoid(f'{tag}_glint{s}', gc, (0.025 * r, 0.008 * r, 0.03 * r), M['white'], coll, parent, axes=ax, segs=10, rings=6), ink=False)
            bi, bm_, bo = (s * 0.13, 0.31 if worried else 0.25), (s * 0.29, 0.3), (s * 0.44, 0.22)
            pts = [surf(u_, v_, 0.015)[0] for (u_, v_) in (bi, bm_, bo)]
            if P.get('brows', True):
                add(tube(f'{tag}_brow{s}', pts, [0.045 * r * big, 0.05 * r * big, 0.034 * r * big], M['brow'], coll, parent, segs=10, flat=0.35,
                         side=tuple(n)), ink=False)
        pts = [surf(u_, v_, 0.008)[0] for (u_, v_) in ((-0.13, -0.42), (-0.04, -0.445), (0.05, -0.44), (0.13, -0.455))]
        add(tube(f'{tag}_mouth', pts, [0.022 * r, 0.026 * r, 0.026 * r, 0.022 * r], M['mouth'], coll, parent, segs=10, flat=0.35,
                 side=(0, -1, 0)), ink=False)
    elif face == 'real':
        for s in (-1, 1):
            u, v = s * 0.37, 0.04
            c, n = surf(u, v, -0.03)
            ax = axes_at(n)
            add(ellipsoid(f'{tag}_eye{s}', c, (0.15 * r, 0.06 * r, 0.075 * r), M['white'], coll, parent, axes=ax, segs=20, rings=10), ink=False)
            ic, _ = surf(u + gaze * 0.05, v, 0.025)
            add(ellipsoid(f'{tag}_iris{s}', ic, (0.065 * r, 0.02 * r, 0.068 * r), M['pupil'], coll, parent, axes=ax, segs=14, rings=8), ink=False)
            lid = [surf(u_, v_, 0.035)[0] for (u_, v_) in ((u - s * 0.15, v + 0.01), (u, v + 0.075), (u + s * 0.16, v + 0.02))]
            add(tube(f'{tag}_lid{s}', lid, [0.012 * r, 0.02 * r, 0.012 * r], M['brow'], coll, parent, segs=8), ink=False)
            bi, bm_, bo = (s * 0.17, 0.27 if worried else 0.22), (s * 0.36, 0.26), (s * 0.55, 0.2)
            pts = [surf(u_, v_, 0.03)[0] for (u_, v_) in (bi, bm_, bo)]
            add(tube(f'{tag}_brow{s}', pts, [0.03 * r, 0.032 * r, 0.02 * r], M['brow'], coll, parent, segs=8, flat=0.6, side=tuple(n)), ink=False)
        nc, nn = surf(0, -0.14, 0.02)
        X, Y, Z = axes_at(nn)
        add(ellipsoid(f'{tag}_nose', nc, (0.085 * r, 0.11 * r, 0.2 * r), M['skin'], coll, parent, axes=(X, Y, Z), segs=16, rings=10))
        pts = [surf(u_, v_, 0.01)[0] for (u_, v_) in ((-0.17, -0.47), (0.0, -0.49), (0.17, -0.475))]
        add(tube(f'{tag}_mouth', pts, [0.016 * r, 0.02 * r, 0.016 * r], M['brow'], coll, parent, segs=8), ink=False)
    build_hair(add, tag, P, M, coll, parent, hc)


def _deform(p, r, sx, sy, sz, jaw, mannequin=False, square=0.0):
    """The head's shape: an ellipsoid (given in metres around the centre) narrowing towards the chin; a mannequin's
    also gets a soft nose and shallow eye hollows, and no other features."""
    vx, vy, vz = p.x / (r * sx), p.y / (r * sy), p.z / (r * sz)
    if square:   # pushed out towards a rounded cube
        f = squarish(Vector((vx, vy, vz)), square)
        p = p * f
        vx, vy, vz = vx * f, vy * f, vz * f
    if vz < 0:
        k = 1 - jaw * (-vz) ** 1.6
        p = Vector((p.x * k, p.y * k, p.z))
    if mannequin and vy < 0:
        front = min(1.0, -vy * 1.6)
        nose = 0.075 * math.exp(-((vx / 0.1) ** 2 + ((vz + 0.1) / 0.17) ** 2)) * (1.0 if vz > -0.3 else 0.0)
        tip = 0.04 * math.exp(-((vx / 0.13) ** 2 + ((vz + 0.24) / 0.07) ** 2))
        holes = -0.035 * math.exp(-(((abs(vx) - 0.36) / 0.15) ** 2 + ((vz - 0.05) / 0.11) ** 2))
        p = Vector((p.x, p.y - (nose + tip + holes) * r * front, p.z))
    return p


def squarish(d, k):
    """How far a rounded cube (superellipsoid of power k) reaches along the direction d, against the unit sphere."""
    d = d.normalized()
    return (abs(d.x) ** k + abs(d.y) ** k + abs(d.z) ** k) ** (-1.0 / k)


def build_hair(add, tag, P, M, coll, parent, hc):
    """Side-swept hair: one smooth mass over the crown and the back, fuller on top, whose front edge is the fringe:
    high on his left (the parting), sweeping down across the forehead to his right temple in a few soft points.
    The toon gets two swoops over it, the clay and the real-proportioned looks a set of sculpted locks."""
    r = P['head_r']
    sx, sy, sz = P['head']
    k = P['hair_r']
    jaw = P['jaw']
    real = P['face'] in ('real', None)
    puff = (0.035 if real else 0.075) * k
    R0 = 1.04

    def taper(d):
        if P.get('square'):
            d = d * squarish(d, P['square'])
        if d.z < 0:
            q = 1 - jaw * (-d.z) ** 1.6
            return Vector((d.x * q, d.y * q, d.z))
        return d

    def rad(ph):
        return R0 + puff * max(0.0, math.sin(math.radians(ph))) ** 1.5

    def at(theta, phi, out=0.0):
        d = taper(_sph(theta, phi))
        return hc + Vector((d.x * sx, d.y * sy, d.z * sz)) * (r * (rad(phi) + out))

    BASE = [(-180, -0.6), (-140, -0.46), (-105, 0.02), (-75, 0.22), (-45, 0.38), (-15, 0.5), (15, 0.58), (40, 0.62),
            (60, 0.42), (100, 0.05), (140, -0.46), (180, -0.6)]
    TIPS = ([(-12, 0.06, 10), (-34, 0.07, 11), (-58, 0.07, 11), (-84, 0.06, 10)] if real else
            [(-14, 0.09, 13), (-40, 0.1, 14), (-66, 0.1, 14), (-92, 0.08, 12)])

    def edge(theta):
        z = BASE[-1][1]
        for (a0, z0), (a1, z1) in zip(BASE, BASE[1:]):
            if a0 <= theta <= a1:
                z = z0 + (z1 - z0) * (theta - a0) / (a1 - a0)
                break
        for (tc, dp, wd) in TIPS:
            x = abs(theta - tc) / wd
            if x < 1:
                z -= dp * (1 - x) ** 1.6
        return z

    cols, rows = 176, 24
    bm = bmesh.new()
    grid = []
    for i in range(rows + 1):
        row = []
        for j in range(cols):
            th = -180 + 360 * j / cols
            pe = math.degrees(math.asin(max(-0.99, min(0.99, edge(th)))))
            ph = pe + (88.5 - pe) * (1 - (1 - i / rows) ** 1.25)
            row.append(bm.verts.new(at(th, ph)))
        grid.append(row)
    pole = bm.verts.new(hc + Vector((0, 0, sz)) * (r * rad(90)))
    for i in range(rows):
        for j in range(cols):
            q = (j + 1) % cols
            bm.faces.new((grid[i][j], grid[i][q], grid[i + 1][q], grid[i + 1][j]))
    for j in range(cols):
        bm.faces.new((grid[rows][j], grid[rows][(j + 1) % cols], pole))
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    f0 = bm.faces[len(bm.faces) // 2]
    if f0.normal.dot(f0.calc_center_median() - hc) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f'{tag}_haircap')
    bm.to_mesh(me)
    bm.free()
    cap = _ob(f'{tag}_haircap', me, M['hair'], coll, parent, sub=0)
    sol = cap.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness, sol.offset = 0.04 * r, 1.0
    add(cap)

    def lock(name, a, b, mid_out, w, tip=0.014, bend=0.0, lift=0.02):
        pa, pb = _sph(*a), _sph(*b)
        pts = []
        for t in (0.0, 0.3, 0.62, 0.86, 1.0):
            d = pa.slerp(pb, t) if pa.angle(pb) > 1e-3 else pa
            out = lift + mid_out * math.sin(math.pi * min(1.0, t * 1.15)) + 0.03 * t * t
            th = math.degrees(math.atan2(d.x, -d.y)) + bend * math.sin(math.pi * t)
            ph = math.degrees(math.asin(max(-1, min(1, d.z))))
            pts.append(at(th, ph, out))
        mid = taper(_sph(*a).slerp(_sph(*b), 0.5))
        add(tube(f'{tag}_{name}', pts, [w * r * k * 0.9, w * r * k, w * 0.85 * r * k, w * 0.45 * r * k, tip * r], M['hair'], coll,
                 parent, segs=12, flat=0.5, side=tuple(Vector((mid.x * sx, mid.y * sy, mid.z * sz)).normalized())),
            ink=False)

    def tip_phi(theta):
        return math.degrees(math.asin(max(-0.99, min(0.99, edge(theta))))) + 3

    if P['shade'] in ('flat', 'fit'):
        return
    if P['shade'] == 'cel':
        for i, (a, tc) in enumerate((((40, 56), -14), ((38, 72), -40))):
            lock(f'swoop{i}', a, (tc, tip_phi(tc)), 0.05, 0.22, bend=-6, lift=0.012)
        return
    for i, (a, tc) in enumerate((((40, 50), TIPS[0][0]), ((40, 62), TIPS[1][0]), ((36, 75), TIPS[2][0]), ((30, 86), TIPS[3][0]))):
        lock(f'top{i}', a, (tc, tip_phi(tc)), 0.06, 0.24, bend=-8)
    for i, (a, b) in enumerate((((46, 58), (78, 20)), ((48, 72), (98, 14)))):
        lock(f'side{i}', a, b, 0.05, 0.2)
    for i, (a, b) in enumerate((((150, 84), (176, -40)), ((115, 80), (148, -28)), ((-120, 80), (-160, -34)),
                                ((80, 84), (126, -6)), ((-150, 82), (-178, -46)))):
        lock(f'back{i}', a, b, 0.05, 0.22)
