"""Ten original characters for Zaxschool and Zaxfacts (the user, 2026-11-26: "make 10 new character"), in jax3d's
'fit' look. Each is drawn flat (even colour, a bold outline, a simple bean-eyed face), but the 3D world they stand in
lights them: its coloured light, a small cel shadow, a rim where a light behind catches an edge, and real shadows.

Every character is a short recipe in CAST: a body (kid or adult, taller, wider), skin, a hair style, a hat, a top,
bottoms, shoes, face extras (glasses, a mustache, stubble, freckles, lashes), props, and a default expression.

    import cast3d
    made = cast3d.build('maya', coll, at=(x, y, 0), facing=deg)
    made = cast3d.build('brock', coll, at=..., style='retro')   # the look the user picked on 2026-11-26

style='retro' is jax3d's design 15 ("i like this one. only the style tho"): flat colour, no outline, dot eyes, thin
dark stick limbs and ball hands. Each character keeps their own body shape (`shape` in the recipe: a bully is wide,
a big kid round, a nerd skinny), as the user asked. RETRO lists the ten made for it.

Geometry is in the figure's own space, as in jax3d: metres, feet at the origin, front towards -y, his right
towards -x. `facing` is in degrees (0 = towards -y). Returns every object made (the root first).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import jax3d as J
from jax3d import ellipsoid, hull, lin, loft, tube

BODIES = {
    'kid': dict(shoe_h=0.07, foot=(0.2, 0.092), leg=0.45, torso=0.35, neck=0.025, neck_r=0.042, head_r=0.19,
                hem=(0.142, 0.106), chest=(0.152, 0.11), shoulder_x=0.134, arm=(0.18, 0.165),
                arm_r=(0.042, 0.039, 0.037), hip_x=0.068, leg_r=(0.058, 0.054, 0.05), hand=0.11, outline=0.0062),
    'adult': dict(shoe_h=0.075, foot=(0.235, 0.1), leg=0.64, torso=0.46, neck=0.04, neck_r=0.046, head_r=0.195,
                  hem=(0.162, 0.115), chest=(0.178, 0.122), shoulder_x=0.158, arm=(0.245, 0.225),
                  arm_r=(0.047, 0.043, 0.039), hip_x=0.077, leg_r=(0.066, 0.059, 0.053), hand=0.125, outline=0.0066),
}

CAST = {
    'maya': dict(name='Maya', role='student', body='kid', tall=1.02, skin='#7b4a2f', brow='#1c1410', mouth='#4e2020',
                 hair=dict(style='puff', color='#1c1512', band='#f2c230'),
                 face=dict(glasses='round', frame='#2a2320', lashes=True), expr='smile',
                 top=dict(kind='cardigan', color='#e2a72e', inner='#f6f3ec'), bottom=dict(kind='jeans', color='#3c5a8a'),
                 shoes=dict(kind='sneaker', color='#f4f1ea', accent='#e2a72e'), props=['backpack']),
    'leo': dict(name='Leo', role='student', body='kid', tall=0.95, skin='#f4d0b4', brow='#b4561f', mouth='#7a2e2e',
                hair=dict(style='short', color='#cf6a2a'), hat=dict(kind='cap', color='#c8312b'),
                face=dict(freckles='#c98a5e'), expr='grin',
                top=dict(kind='tee', color='#f3f0ea', stripe='#c8312b'), bottom=dict(kind='shorts', color='#b3a072'),
                shoes=dict(kind='sneaker', color='#c8312b', accent='#f3f0ea'), socks='#f3f0ea'),
    'priya': dict(name='Priya', role='student', body='kid', tall=1.05, skin='#b5794f', brow='#17110e', mouth='#6e3434',
                  hair=dict(style='ponytail', color='#17110e', band='#2fa59c'), face=dict(lashes=True), expr='neutral',
                  top=dict(kind='hoodie', color='#9a86c8'), bottom=dict(kind='leggings', color='#26262c'),
                  shoes=dict(kind='sneaker', color='#f4f1ea', accent='#9a86c8')),
    'kenji': dict(name='Kenji', role='student', body='kid', tall=1.07, wide=0.92, skin='#ecc7a2', brow='#15110f',
                  mouth='#6a2c2c', hair=dict(style='quiff', color='#15110f'),
                  face=dict(glasses='square', frame='#1c1c22'), expr='serious',
                  top=dict(kind='shirt', color='#f5f5f2', tie='#24355e'), bottom=dict(kind='slacks', color='#5b606c'),
                  shoes=dict(kind='dress', color='#1d1a19')),
    'hale': dict(name='Mr. Hale', role='teacher', body='adult', tall=1.06, wide=0.9, skin='#f1cfb3', brow='#8f8f8f',
                 mouth='#7a3a3a', hair=dict(style='bald', color='#a3a3a3'),
                 face=dict(glasses='round', frame='#3a2b22', mustache='#9a9a9a'), expr='neutral',
                 top=dict(kind='vest', color='#8b5b3b', inner='#c2d6ea', tie='#7a2633'),
                 bottom=dict(kind='slacks', color='#a48c6a'), shoes=dict(kind='dress', color='#5a3a25')),
    'rita': dict(name='Coach Rita', role='coach', body='adult', tall=0.96, skin='#dba57d', brow='#a07a3a', mouth='#8a3a3a',
                 hair=dict(style='bob', color='#e3c46f'), face=dict(lashes=True), expr='smile',
                 top=dict(kind='track', color='#c9302c', trim='#f4f1ea'), bottom=dict(kind='sweats', color='#25304f', trim='#f4f1ea'),
                 shoes=dict(kind='sneaker', color='#f4f1ea', accent='#c9302c'), props=['whistle']),
    'moore': dict(name='Principal Moore', role='principal', body='adult', tall=0.92, wide=1.12, skin='#5e3b2a',
                  brow='#cfcfcf', mouth='#4a2222', hair=dict(style='bun', color='#c9c9c9'),
                  face=dict(glasses='square', frame='#4a2a5a', lashes=True), expr='stern',
                  top=dict(kind='blazer', color='#6c3f90', inner='#f5f2ee'),
                  bottom=dict(kind='skirt', color='#3c3c46', tights='#4a2e22'), shoes=dict(kind='dress', color='#2a2026'),
                  props=['pearls']),
    'earl': dict(name='Earl', role='janitor', body='adult', tall=0.98, wide=1.15, skin='#e1b48e', brow='#7d7d7d',
                 mouth='#6a3030', hair=dict(style='short', color='#8a8a8a'), hat=dict(kind='beanie', color='#5f6f80'),
                 face=dict(stubble='#8d7e70'), expr='tired',
                 top=dict(kind='coveralls', color='#6e849b', patch='#f4f1ea'), bottom=dict(kind='coveralls', color='#6e849b'),
                 shoes=dict(kind='boot', color='#3a2c22')),
    'banks': dict(name='Officer Banks', role='police', body='adult', tall=1.1, wide=1.12, skin='#6f4630', brow='#151110',
                  mouth='#4a2020', hair=dict(style='buzz', color='#151110'),
                  hat=dict(kind='police', color='#1d2b49', badge='#e0b340'), expr='serious',
                  top=dict(kind='police', color='#2a3d66', badge='#e0b340'), bottom=dict(kind='slacks', color='#1d2b49'),
                  shoes=dict(kind='boot', color='#141414')),
    'vance': dict(name='Detective Vance', role='detective', body='adult', tall=1.04, skin='#efcdb2', brow='#1b1513',
                  mouth='#6a2c2c', hair=dict(style='short', color='#1b1513'),
                  hat=dict(kind='fedora', color='#5f5e5c', band='#1b1b1b'), face=dict(stubble='#cfae94'), expr='suspicious',
                  top=dict(kind='trench', color='#b6975f', inner='#f2efe9', tie='#3a2a2a'),
                  bottom=dict(kind='slacks', color='#3d3a3a'), shoes=dict(kind='dress', color='#4a3020')),
}
ORDER = ['maya', 'leo', 'priya', 'kenji', 'hale', 'rita', 'moore', 'earl', 'banks', 'vance']

CAST.update({
    'jax': dict(name='Jax', role='the host', body='kid', skin='#f4d6be', brow='#3b2416', mouth='#6a2a2a',
                hair=dict(style='swept', color='#5b3720'), expr='neutral',
                top=dict(kind='hoodie', color='#3f8a4f'), bottom=dict(kind='jeans', color='#33507f'),
                shoes=dict(kind='sneaker', color='#f2f0ea', accent='#3f8a4f'), props=['backpack'],
                shape=dict(chest=(0.95, 0.98), pill=True, build='normal')),
    'brock': dict(name='Brock', role='the bully', body='kid', tall=1.12, skin='#e8b48f', brow='#2a1a10', mouth='#6a2a2a',
                  hair=dict(style='buzz', color='#3a2414'), expr='angry',
                  top=dict(kind='varsity', color='#a3262b', trim='#f1ece0'), bottom=dict(kind='jeans', color='#2c3e5e'),
                  shoes=dict(kind='sneaker', color='#f2f0ea', accent='#a3262b'),
                  shape=dict(chest=(2.0, 1.3), hem=(1.0, 1.0), shoulders=1.55, head=0.86, torso=1.18, build='wide')),
    'benny': dict(name='Benny', role='the big kid', body='kid', tall=0.95, skin='#f2c9a6', brow='#6a4020', mouth='#7a2e2e',
                  hair=dict(style='short', color='#8a5a2a'), hat=dict(kind='cap', color='#e0882a'), expr='smile',
                  top=dict(kind='tee', color='#f3f0ea', stripe='#3f7fc8'), bottom=dict(kind='shorts', color='#5a6b4a'),
                  shoes=dict(kind='sneaker', color='#3f7fc8', accent='#f3f0ea'),
                  shape=dict(chest=(1.5, 1.3), hem=(1.35, 1.3), belly=1.45, leg=0.85, shoulders=1.15, build='round')),
})
for _k, _s in (('maya', dict(chest=(1.12, 0.98), hem=(1.25, 0.98), waist=0.64, shoulders=0.88, build='normal')),
               ('priya', dict(chest=(1.08, 0.94), hem=(1.2, 0.95), waist=0.6, shoulders=0.86, torso=1.04, build='slim')),
               ('kenji', dict(chest=(0.8, 0.86), pill=True, torso=1.1, leg=1.08, build='skinny')),
               ('hale', dict(chest=(0.76, 0.84), pill=True, build='tall and thin')),
               ('moore', dict(chest=(1.3, 1.15), hem=(1.45, 1.2), waist=0.84, shoulders=0.95, build='round')),
               ('banks', dict(chest=(1.6, 1.1), hem=(0.95, 0.9), shoulders=1.3, build='broad')),
               ('earl', dict(chest=(1.35, 1.15), hem=(1.2, 1.1), belly=1.2, hunch=0.03, build='chunky'))):
    CAST[_k]['shape'] = _s
RETRO = ['jax', 'brock', 'benny', 'maya', 'priya', 'kenji', 'hale', 'moore', 'banks', 'earl']

# brows (inner, middle, outer heights) and mouth (points across the face) for each expression
EXPR = {
    'neutral': dict(brow=(0.28, 0.31, 0.25), mouth=[(-0.13, -0.43), (0.0, -0.45), (0.13, -0.43)]),
    'smile': dict(brow=(0.3, 0.34, 0.28), mouth=[(-0.17, -0.39), (-0.08, -0.45), (0.08, -0.45), (0.17, -0.39)]),
    'grin': dict(brow=(0.32, 0.36, 0.29), mouth=[(-0.22, -0.35), (-0.1, -0.46), (0.1, -0.46), (0.22, -0.35)], wide=1.5),
    'serious': dict(brow=(0.24, 0.28, 0.27), mouth=[(-0.12, -0.44), (0.12, -0.44)]),
    'stern': dict(brow=(0.21, 0.27, 0.28), mouth=[(-0.13, -0.42), (0.0, -0.44), (0.13, -0.42)]),
    'tired': dict(brow=(0.27, 0.27, 0.2), mouth=[(-0.12, -0.45), (0.12, -0.44)], beans=0.62),
    'angry': dict(brow=(0.16, 0.25, 0.32), mouth=[(-0.15, -0.46), (0.0, -0.43), (0.15, -0.47)]),
    'suspicious': dict(brow=(0.22, 0.27, 0.27), brow_l=(0.33, 0.38, 0.3),
                       mouth=[(-0.14, -0.45), (0.02, -0.44), (0.15, -0.4)]),
}


def _sph(theta, phi):
    return J._sph(theta, phi)


class Fig:
    """The figure being built: its proportions, materials (one per colour), and the objects made so far."""

    def __init__(self, key, S, coll, at, facing, tag, style=None):
        self.S, self.coll, self.tag = S, coll, tag
        B = dict(BODIES[S.get('body', 'kid')])
        tall, wide = S.get('tall', 1.0), S.get('wide', 1.0)
        B['leg'] *= tall
        B['torso'] *= tall ** 0.8
        B['hem'] = (B['hem'][0] * wide, B['hem'][1] * wide)
        B['chest'] = (B['chest'][0] * wide, B['chest'][1] * wide)
        B['shoulder_x'] *= wide
        B['hip_x'] *= wide ** 0.7
        B['leg_r'] = tuple(x * wide ** 0.7 for x in B['leg_r'])
        B['arm_r'] = tuple(x * wide ** 0.6 for x in B['arm_r'])
        B['fingers'] = 3
        sp = S.get('shape', {})
        ch, he = sp.get('chest', (1.0, 1.0)), sp.get('hem', (1.0, 1.0))
        B['chest'] = (B['chest'][0] * ch[0], B['chest'][1] * ch[1])
        B['hem'] = (B['hem'][0] * he[0], B['hem'][1] * he[1])
        B['shoulder_x'] *= sp.get('shoulders', 1.0) * (ch[0] ** 0.5 if style == 'retro' else 1.0)
        B['head_r'] *= sp.get('head', 1.0)
        B['torso'] *= sp.get('torso', 1.0)
        B['leg'] *= sp.get('leg', 1.0)
        B['belly'] = sp.get('belly', 1.0)
        B['waist'] = sp.get('waist')
        B['pill'] = sp.get('pill', False)
        B['hunch'] = sp.get('hunch', 0.0)
        self.style = style
        if style == 'retro':
            B['outline'] = 0.0
        self.B = B
        self.mats = {}
        self.ink = J.mat_ink(f'{tag}_ink', (0.03, 0.022, 0.02))
        self.root = bpy.data.objects.new(tag, None)
        coll.objects.link(self.root)
        self.root.location = at
        self.root.rotation_euler = (0, 0, math.radians(facing))
        self.made = [self.root]
        self.n = 0
        self.bone = 'body'   # the bone the parts being made now belong to (lib/rig3d.py rigs by it)
        self.joints = {}

    def m(self, hexcol, stripe=None, flat=False):
        k = (hexcol, stripe, flat)
        if k not in self.mats:
            nm = f'{self.tag}_m{len(self.mats)}'
            c, c2, fit = lin(hexcol), (lin(stripe) if stripe else None), J.FIT
            if self.style == 'retro':   # design 15: muted colour, flat light
                mute = lambda q: tuple(max(0.0, min(1.0, sum(q) / 3 + (x - sum(q) / 3) * 0.8)) for x in q)   # noqa: E731
                c, c2 = mute(c), (mute(c2) if c2 else None)
                fit = dict(J.FIT, shade=0.0, flatness=1.0, rim=0.25)
            self.mats[k] = J.mat_flat(nm, c) if flat else J.mat_fit(nm, c, stripe=c2, **fit)
        return self.mats[k]

    def name(self, part):
        self.n += 1
        return f'{self.tag}_{part}{self.n}'

    def add(self, ob, ink=True):
        ob['bone'] = self.bone
        self.made.append(ob)
        if ink and self.B['outline']:
            self.made.append(hull(ob, self.B['outline'], self.ink, self.coll))
        return ob

    # shortcuts that build into this figure
    def tube(self, part, pts, radii, col, ink=True, parent=None, **kw):
        return self.add(tube(self.name(part), pts, radii, col if not isinstance(col, str) else self.m(col), self.coll,
                             parent or self.root, **kw), ink)

    def ell(self, part, c, r3, col, ink=True, parent=None, **kw):
        return self.add(ellipsoid(self.name(part), c, r3, col if not isinstance(col, str) else self.m(col), self.coll,
                                  parent or self.root, **kw), ink)

    def loft(self, part, rings, col, ink=True, parent=None, **kw):
        return self.add(loft(self.name(part), rings, col if not isinstance(col, str) else self.m(col), self.coll,
                             parent or self.root, **kw), ink)


def _dark(hexcol, k=0.8):
    h = hexcol.lstrip('#')
    c = [min(255, int(int(h[i:i + 2], 16) * k)) for i in (0, 2, 4)]
    return '#%02x%02x%02x' % tuple(c)


def build(key, coll, at=(0.0, 0.0, 0.0), facing=0.0, gaze=0.0, expr=None, tag=None, style=None):
    S = CAST[key] if isinstance(key, str) else key
    F = Fig(key, S, coll, at, facing, tag or f'cast_{key}', style)
    B = F.B
    sh = B['shoe_h']
    hip = sh + B['leg']
    sho = hip + B['torso']
    nk = sho + B['neck']
    r = B['head_r']
    hc = Vector((0.0, -B['hunch'], nk + r * 0.74 - B['hunch'] * 0.5))
    _legs(F, S, sh, hip)
    _torso(F, S, hip, sho)
    _arms(F, S, sho)
    F.tube('neck', [Vector((0, 0.006, sho - 0.03)), Vector((0, 0.004, hc.z - r * 0.4))], [B['neck_r'], B['neck_r'] * 0.96],
           S['skin'], ink=False, segs=16, caps=(False, False))
    F.joints.update(hip=Vector((0, 0, hip)), sho=Vector((0, 0, sho)), neck=Vector((0, 0, nk)), head=Vector(hc),
                    top=Vector((0, 0, hc.z + r)))
    _head(F, S, hc, gaze, expr or S.get('expr', 'neutral'))
    F.bone = 'body'
    for p in S.get('props', []):
        _prop(F, S, p, hip, sho)
    F.root['joints'] = {k: list(v) for k, v in F.joints.items()}
    F.root['headpivot'] = F.tag + '_headpivot'
    return F.made


# ------------------------------------------------------------------ legs, bottoms and shoes
STICK = '#2a1e18'


def _legs(F, S, sh, hip):
    B = F.B
    bt = S['bottom']
    kind, col = bt['kind'], bt['color']
    if F.style == 'retro':   # thin dark sticks from under the body to the shoes (a skirt keeps its shape)
        hx, hy = B['hem']
        top = hip + 0.04
        if kind == 'skirt':
            knee = sh + B['leg'] * 0.48
            F.loft('skirt', [(knee, hx * 1.3, hy * 1.25, 0, 0), (knee + 0.02, hx * 1.29, hy * 1.24, 0, 0),
                             (hip - 0.02, hx * 1.06, hy * 1.04, 0, 0), (hip + 0.05, hx * 0.98, hy * 0.97, 0, 0)], col, sq=2.6)
            top = knee + 0.04
        for s in (-1, 1):
            side = '.L' if s > 0 else '.R'
            Hj = Vector((s * min(B['hip_x'] * 0.9, hx * 0.55), 0.0, top))
            A = Vector((s * (B['hip_x'] + 0.014), 0.012, sh + 0.03))
            K = Hj.lerp(A, 0.5) + Vector((0, -0.01, 0))
            F.joints.update({f'hip{side}': Hj, f'knee{side}': K, f'ankle{side}': A})
            F.bone = f'thigh{side}'
            F.tube('leg', [Hj + Vector((0, 0, 0.03)), K], [0.012] * 2, STICK, segs=8)
            F.bone = f'shin{side}'
            F.tube('leg', [K, A], [0.012] * 2, STICK, segs=8)
            F.bone = f'foot{side}'
            _shoe(F, S, s, A, sh)
        F.bone = 'body'
        return
    hx, hy = B['hem']
    lr = B['leg_r']
    if kind != 'skirt':
        F.loft('hips', [(hip - 0.1, hx * 0.9, hy * 0.9, 0, 0), (hip - 0.05, hx * 0.95, hy * 0.95, 0, 0),
                        (hip + 0.03, hx * 0.97, hy * 0.97, 0, 0), (hip + 0.06, hx * 0.9, hy * 0.9, 0, 0)], col)
    for s in (-1, 1):
        Hj = Vector((s * B['hip_x'], 0.0, hip - 0.02))
        A = Vector((s * (B['hip_x'] + 0.014), 0.012, sh + 0.025))
        K = Hj.lerp(A, 0.5) + Vector((0, -0.014, 0))
        if kind == 'shorts':
            Ks = Hj.lerp(K, 0.82)
            F.tube('shorts', [Hj + Vector((0, 0, 0.05)), Hj, Ks], [lr[0] * 1.1, lr[0] * 1.16, lr[1] * 1.22], col,
                   caps=(True, True))
            F.tube('shin', [Ks + Vector((0, 0, 0.03)), K, A], [lr[1] * 0.66, lr[1] * 0.66, lr[2] * 0.6], S['skin'], caps=(False, False))
            if S.get('socks'):
                F.tube('sock', [A + Vector((0, 0, 0.07)), A - Vector((0, 0, 0.005))], [lr[2] * 0.66, lr[2] * 0.68], S['socks'],
                       ink=False, n=4, caps=(False, False))
        elif kind == 'skirt':
            pass
        else:
            k = {'leggings': 0.84, 'sweats': 1.08}.get(kind, 1.0)
            F.tube('leg', [Hj + Vector((0, 0, 0.05)), Hj, K, A], [lr[0] * 0.96 * k, lr[0] * k, lr[1] * k, lr[2] * k * (0.92 if kind == 'sweats' else 1.0)],
                   col, caps=(True, False))
            if kind == 'jeans':
                F.tube('cuff', [A + Vector((0, 0, 0.03)), A - Vector((0, 0, 0.005))], [lr[2] * 1.06, lr[2] * 1.12], _dark(col, 0.82),
                       n=4, caps=(False, False))
            if kind == 'sweats' and bt.get('trim'):
                o = Vector((s * lr[0] * 1.02, 0, 0))
                F.tube('legstripe', [Hj + o, K + Vector((s * lr[1] * 1.04, 0, 0)), A + Vector((s * lr[2] * 1.0, 0, 0.03))],
                       [0.0065, 0.0065, 0.006], bt['trim'], ink=False, segs=8, flat=0.5, side=(s, 0, 0))
        _shoe(F, S, s, A, sh)
    if kind == 'skirt':
        knee = sh + B['leg'] * 0.48
        F.loft('skirt', [(knee, hx * 1.3, hy * 1.25, 0, 0), (knee + 0.02, hx * 1.29, hy * 1.24, 0, 0),
                         (hip - 0.02, hx * 1.06, hy * 1.04, 0, 0), (hip + 0.05, hx * 0.98, hy * 0.97, 0, 0)], col)
        for s in (-1, 1):
            Hj = Vector((s * B['hip_x'], 0.0, knee + 0.06))
            A = Vector((s * (B['hip_x'] + 0.014), 0.012, sh + 0.025))
            F.tube('calf', [Hj, A], [lr[1] * 0.7, lr[2] * 0.62], bt.get('tights', S['skin']), caps=(False, False))


def _shoe(F, S, s, A, sh):
    B = F.B
    sk = S['shoes']
    kind, col = sk['kind'], sk['color']
    fl, fw = B['foot']
    rot = Matrix.Rotation(math.radians(s * 8), 3, 'Z')
    base = Vector((A.x, A.y - 0.02 * fl, 0.0))
    hk = 0.8 if kind == 'dress' else 1.0
    up = [(0.3 * fl, fw * 0.36, sh * 0.42 * hk, 0, sh * 0.52 * hk), (0.24 * fl, fw * 0.46, sh * 0.52 * hk, 0, sh * 0.54 * hk),
          (0.05 * fl, fw * 0.5, sh * 0.56 * hk, 0, sh * 0.55 * hk), (-0.3 * fl, fw * 0.52, sh * 0.44 * hk, 0, sh * 0.44 * hk),
          (-0.56 * fl, fw * 0.45, sh * 0.34 * hk, 0, sh * 0.37 * hk), (-0.67 * fl, fw * 0.26, sh * 0.22 * hk, 0, sh * 0.33 * hk)]
    sole = [(0.31 * fl, fw * 0.4, sh * 0.14, 0, sh * 0.13), (0.22 * fl, fw * 0.5, sh * 0.15, 0, sh * 0.13),
            (-0.3 * fl, fw * 0.55, sh * 0.15, 0, sh * 0.13), (-0.6 * fl, fw * 0.47, sh * 0.15, 0, sh * 0.14),
            (-0.7 * fl, fw * 0.28, sh * 0.13, 0, sh * 0.15)]
    solecol = {'sneaker': '#d9d4cb', 'dress': _dark(col, 0.6), 'boot': '#2a2420'}[kind]
    for nm, rings, c in (('shoe', up, col), ('sole', sole, solecol)):
        ob = loft(F.name(nm), rings, F.m(c), F.coll, F.root, axis='y')
        for v in ob.data.vertices:
            v.co = base + rot @ v.co
        F.add(ob)
    if kind == 'sneaker' and sk.get('accent'):
        stripe = [base + rot @ Vector((s * fw * 0.5, y * fl, sh * z)) for y, z in ((0.22, 0.42), (0.0, 0.5), (-0.28, 0.38))]
        F.tube('stripe', stripe, [0.006, 0.008, 0.005], sk['accent'], ink=False, flat=0.5, side=(s, 0, 0))
    if kind == 'boot':
        lr = B['leg_r']
        F.tube('shaft', [A + Vector((0, 0, 0.11)), A - Vector((0, 0, 0.03))], [lr[2] * 1.08, lr[2] * 1.12], col, n=4,
               caps=(False, False))


# ------------------------------------------------------------------ the top
def _torso(F, S, hip, sho):
    B = F.B
    tp = S['top']
    kind, col = tp['kind'], tp['color']
    hx, hy = B['hem']
    cx, cy = B['chest']
    T = B['torso']
    nr = B['neck_r']
    body = col
    low = hip - 0.04
    rings = [(low, hx * 0.98, hy * 0.98, 0, 0), (low + 0.02, hx, hy, 0, 0),
             (hip + T * 0.3, (hx + cx) / 2, (hy + cy) / 2, 0, 0), (hip + T * 0.62, cx, cy, 0, 0),
             (sho - T * 0.12, cx * 0.99, cy * 0.96, 0, 0.004), (sho - T * 0.03, cx * 0.95, cy * 0.88, 0, 0.007),
             (sho + 0.004, cx * 0.7, cy * 0.68, 0, 0.01), (sho + 0.014, nr * 1.3, nr * 1.25, 0, 0.01)]
    if B.get('pill'):   # a normal person: a pill, straight-sided with round ends, from below the hips to the neck
        zb, zt = hip - 0.07, sho + 0.03
        rc = min(cx, (zt - zb) / 2) * 0.85
        rings = []
        for k in (0.06, 0.35, 0.62, 0.85, 1.0):   # the round bottom
            a = math.radians(90 * k)
            rings.append((zb + rc * (1 - math.cos(a)), cx * math.sin(a), cy * math.sin(a), 0, 0))
        for k in (1.0, 0.85, 0.62, 0.35):   # the round top, up to the neck
            a = math.radians(90 * k)
            rings.append((zt - rc * (1 - math.cos(a)), max(nr * 1.3, cx * math.sin(a)), max(nr * 1.25, cy * math.sin(a)), 0, 0.005))
        rings.append((zt, nr * 1.3, nr * 1.25, 0, 0.01))
        hx, hy = cx, cy   # the hem band and the pocket follow the pill's width
    if B.get('waist'):   # a womanly shape: the hips wide at the hem, a narrow waist, the chest and shoulders narrower
        wx, wy = cx * B['waist'], cy * (0.5 + 0.5 * B['waist'])
        rings = [(low, hx * 0.98, hy * 0.98, 0, 0), (low + 0.02, hx, hy, 0, 0), (hip + T * 0.16, hx * 0.95, hy * 0.96, 0, 0),
                 (hip + T * 0.42, wx, wy, 0, 0), (hip + T * 0.7, cx * 0.92, cy * 0.95, 0, 0),
                 (sho - T * 0.1, cx * 0.9, cy * 0.9, 0, 0.004), (sho - T * 0.03, cx * 0.86, cy * 0.85, 0, 0.007),
                 (sho + 0.004, cx * 0.65, cy * 0.66, 0, 0.01), (sho + 0.014, nr * 1.3, nr * 1.25, 0, 0.01)]
    if kind == 'trench':   # a long coat, down past the knees
        knee = B['shoe_h'] + B['leg'] * 0.42
        rings = [(knee, hx * 1.36, hy * 1.32, 0, 0), (knee + 0.03, hx * 1.35, hy * 1.31, 0, 0),
                 (hip - 0.06, hx * 1.14, hy * 1.13, 0, 0), (hip + 0.06, hx * 1.03, hy * 1.03, 0, 0)] + rings[3:]
    elif kind == 'blazer':
        rings[0] = (hip - 0.09, hx * 1.04, hy * 1.03, 0, 0)
        rings[1] = (hip - 0.07, hx * 1.05, hy * 1.04, 0, 0)
    if B.get('belly', 1.0) != 1.0:   # a round belly: the middle of the body pushed out
        mid, wid = hip + T * 0.36, T * 0.32
        rings = [(z, ra * (1 + (B['belly'] - 1) * math.exp(-((z - mid) / wid) ** 2)),
                  rb * (1 + (B['belly'] - 1) * 1.1 * math.exp(-((z - mid) / wid) ** 2)), ca, cb) for (z, ra, rb, ca, cb) in rings[:-2]] + rings[-2:]
    top_ob = F.loft('top', rings, F.m(body, stripe=tp.get('stripe')) if tp.get('stripe') else body,
                    sq=2.6 if F.style == 'retro' else 2.0)
    if kind == 'varsity':   # a letterman jacket: trim at the collar and the hem, a letter on the chest
        ring = [Vector((math.cos(math.radians(a)) * nr * 1.45, math.sin(math.radians(a)) * nr * 1.35 + 0.008, sho + 0.016))
                for a in range(0, 361, 30)]
        F.tube('collar', ring, [0.016] * len(ring), tp['trim'], caps=(False, False), segs=8)
        F.loft('hem', [(hip - 0.052, hx, hy, 0, 0), (hip - 0.04, hx * 1.02, hy * 1.02, 0, 0),
                       (hip - 0.012, hx * 1.025, hy * 1.025, 0, 0), (hip - 0.002, hx, hy, 0, 0)], tp['trim'], ink=False,
               sq=2.6 if F.style == 'retro' else 2.0)
        F.ell('letter', (cx * 0.42, -cy * 1.0, sho - T * 0.26), (cx * 0.2, 0.016, T * 0.14), tp['trim'], ink=False)
        F.tube('zip', [Vector((0, -cy * 0.82, sho + 0.01)), Vector((0, -(cy * 1.0 + 0.004), sho - T * 0.4)),
                       Vector((0, -(hy * 1.0 + 0.004), hip - 0.02))], [0.005] * 3, _dark(col, 0.6), ink=False, segs=8)
    if kind == 'hoodie':
        F.loft('rib', [(hip - 0.052, hx, hy, 0, 0), (hip - 0.04, hx * 1.02, hy * 1.02, 0, 0),
                       (hip - 0.012, hx * 1.025, hy * 1.025, 0, 0), (hip - 0.002, hx, hy, 0, 0)], _dark(col, 0.86), ink=False)
        F.ell('pocket', (0, -(hy + (cy - hy) * 0.25) * 0.97, hip + T * 0.2), (hx * 0.6, 0.016, T * 0.15), _dark(col, 0.93), ink=False)
        hr = 0.03
        arc = []
        for a in range(-55, 236, 20):
            t = math.radians(a)
            back = max(0.0, math.sin(t))
            arc.append(Vector((math.cos(t) * (nr * 1.25 + hr * 1.3), math.sin(t) * (nr * 1.1 + hr * 1.3) + 0.01, sho + 0.006 + 0.035 * back)))
        F.tube('hood', arc, [hr * 0.7] + [hr] * (len(arc) - 2) + [hr * 0.7], col, flat=0.75, side=(0, 0, 1))
        for i, s in enumerate((-1, 1)):
            pts = [Vector((s * nr * 0.8, -cy * 0.72, sho + 0.004)), Vector((s * nr * 0.9, -(cy * 0.99 + 0.006), sho - T * 0.14)),
                   Vector((s * nr * (1.0 + 0.15 * i), -(cy * 1.0 + 0.01), sho - T * (0.27 + 0.03 * i)))]
            F.tube('string', pts, [0.0055, 0.0055, 0.0065], '#f2f0ea', ink=False, segs=8)
    if kind in ('tee', 'cardigan'):
        neck_col = tp.get('inner', _dark(col, 0.85)) if kind == 'cardigan' else _dark(tp.get('stripe') or col, 0.9)
        ring = [Vector((math.cos(math.radians(a)) * nr * 1.32, math.sin(math.radians(a)) * nr * 1.22 + 0.008, sho + 0.01))
                for a in range(0, 361, 30)]
        F.tube('collar', ring, [0.011] * len(ring), neck_col, ink=False, caps=(False, False), segs=8)
    if kind == 'cardigan':
        F.ell('tee', (0, -cy * 0.965, (sho + hip) / 2 + 0.01), (cx * 0.27, 0.022, T * 0.47), tp['inner'], ink=False)
        for i in range(3):
            F.ell('button', (cx * 0.29, -cy * 1.0 - 0.004, hip + T * (0.25 + 0.2 * i)), (0.009, 0.006, 0.009), _dark(col, 0.6), ink=False)
    if kind in ('shirt', 'vest', 'blazer', 'police', 'trench'):
        inner = tp.get('inner', col) if kind in ('vest', 'blazer', 'trench') else col
        if kind in ('vest', 'blazer', 'trench'):   # the shirt showing in the V of the vest, blazer or coat
            _vee(F, top_ob, B, sho, inner, depth=0.36 if kind == 'vest' else 0.44)
        for s in (-1, 1):   # the shirt collar's points
            F.ell('collar', (s * nr * 0.75, -cy * 0.7, sho + 0.006), (nr * 0.75, 0.012, nr * 0.55), inner if kind != 'police' else col,
                  ink=True, axes=(Vector((1, 0, 0)), Vector((0, -1, 0.35)).normalized(), Vector((0, 0.35, 1)).normalized()))
        if tp.get('tie'):
            top = Vector((0, -cy * 0.8, sho - 0.004))
            bot = Vector((0, -(cy * 1.0 + 0.012), sho - T * (0.42 if kind in ('vest', 'blazer', 'trench') else 0.56)))
            F.tube('tie', [top, top.lerp(bot, 0.5) + Vector((0, -0.01, 0)), bot], [0.014, 0.022, 0.03], tp['tie'], flat=0.32,
                   side=(0, -1, 0), segs=10)
            F.ell('knot', top + Vector((0, -0.008, -0.006)), (0.018, 0.012, 0.016), _dark(tp['tie'], 0.85), ink=False)
        if kind == 'shirt' or kind == 'police':   # tucked in, with a belt
            F.tube('belt', [Vector((math.cos(math.radians(a)) * hx * 1.03, math.sin(math.radians(a)) * hy * 1.03, hip - 0.03))
                            for a in range(0, 361, 20)], [0.016] * 19, '#1e1a18', ink=False, caps=(False, False), segs=8, flat=0.6,
                   side=(0, 0, 1))
            F.ell('buckle', (0, -hy * 1.05, hip - 0.03), (0.022, 0.008, 0.016), '#c9c4b8', ink=False)
        if kind == 'shirt':
            for i in range(3):
                F.ell('button', (0, -cy * 1.0 - 0.005, hip + T * (0.2 + 0.2 * i)), (0.006, 0.004, 0.006), '#d8d6d0', ink=False)
        if kind == 'blazer':
            for s in (-1, 1):   # lapels along the V
                F.ell('lapel', (s * cx * 0.3, -cy * 0.97, sho - T * 0.15), (cx * 0.12, 0.02, T * 0.22), _dark(col, 0.86), ink=True,
                      axes=(Matrix.Rotation(math.radians(s * 16), 3, 'Y') @ Vector((1, 0, 0)), Vector((0, -1, 0)),
                            Matrix.Rotation(math.radians(s * 16), 3, 'Y') @ Vector((0, 0, 1))))
            for i in range(2):
                F.ell('button', (0, -cy * 1.0 - 0.006, hip + T * (0.2 + 0.16 * i)), (0.01, 0.006, 0.01), '#2a1c30', ink=False)
        if kind == 'police':
            for s in (-1, 1):
                F.ell('pocket', (s * cx * 0.45, -cy * 0.98, sho - T * 0.3), (cx * 0.22, 0.016, T * 0.12), _dark(col, 0.9), ink=False)
                F.ell('flap', (s * cx * 0.45, -cy * 1.0, sho - T * 0.2), (cx * 0.23, 0.014, T * 0.035), _dark(col, 0.75), ink=False)
            F.ell('badge', (cx * 0.45, -cy * 1.03, sho - T * 0.12), (0.022, 0.008, 0.026), tp['badge'], ink=True)
        if kind == 'trench':
            F.tube('belt', [Vector((math.cos(math.radians(a)) * hx * 1.07, math.sin(math.radians(a)) * hy * 1.07, hip + 0.05))
                            for a in range(0, 361, 20)], [0.02] * 19, _dark(col, 0.78), ink=False, caps=(False, False), segs=8,
                   flat=0.5, side=(0, 0, 1))
            F.ell('buckle', (0, -hy * 1.1, hip + 0.05), (0.03, 0.01, 0.024), _dark(col, 0.6), ink=False)
            for s in (-1, 1):
                F.ell('lapel', (s * cx * 0.36, -cy * 0.99, sho - T * 0.12), (cx * 0.16, 0.022, T * 0.24), _dark(col, 0.9), ink=True,
                      axes=(Matrix.Rotation(math.radians(s * 20), 3, 'Y') @ Vector((1, 0, 0)), Vector((0, -1, 0)),
                            Matrix.Rotation(math.radians(s * 20), 3, 'Y') @ Vector((0, 0, 1))))
                for i in range(2):
                    F.ell('button', (s * cx * 0.3, -cy * 1.02 - 0.004, hip + T * (0.22 + 0.2 * i)), (0.011, 0.007, 0.011),
                          _dark(col, 0.5), ink=False)
    if kind == 'track':
        ring = [Vector((math.cos(math.radians(a)) * nr * 1.45, math.sin(math.radians(a)) * nr * 1.35 + 0.008, sho + 0.02))
                for a in range(0, 361, 30)]
        F.tube('collar', ring, [0.018] * len(ring), col, caps=(False, False), segs=8)
        F.tube('zip', [Vector((0, -cy * 0.8, sho + 0.01)), Vector((0, -(cy * 1.0 + 0.004), sho - T * 0.4)),
                       Vector((0, -(hy * 1.0 + 0.004), hip - 0.02))], [0.006, 0.006, 0.006], tp['trim'], ink=False, segs=8)
        F.loft('hem', [(hip - 0.052, hx, hy, 0, 0), (hip - 0.04, hx * 1.02, hy * 1.02, 0, 0),
                       (hip - 0.012, hx * 1.025, hy * 1.025, 0, 0), (hip - 0.002, hx, hy, 0, 0)], _dark(col, 0.86), ink=False)
    if kind == 'coveralls':
        F.tube('zip', [Vector((0, -cy * 0.8, sho + 0.004)), Vector((0, -(cy * 1.0 + 0.004), sho - T * 0.4)),
                       Vector((0, -(hy * 1.0 + 0.004), hip - 0.04))], [0.005, 0.005, 0.005], _dark(col, 0.7), ink=False, segs=8)
        F.ell('patch', (cx * 0.45, -cy * 0.99, sho - T * 0.22), (cx * 0.2, 0.012, T * 0.07), tp.get('patch', '#f4f1ea'), ink=True)
        F.ell('pocket', (-cx * 0.45, -cy * 0.98, sho - T * 0.26), (cx * 0.2, 0.014, T * 0.1), _dark(col, 0.88), ink=False)
        for s in (-1, 1):
            F.ell('collar', (s * nr * 0.8, -cy * 0.7, sho + 0.006), (nr * 0.8, 0.012, nr * 0.55), col, ink=True,
                  axes=(Vector((1, 0, 0)), Vector((0, -1, 0.35)).normalized(), Vector((0, 0.35, 1)).normalized()))


def _vee(F, top_ob, B, sho, col, depth=0.4, width=0.36):
    """The shirt showing in a V-neck: a thin triangle laid on the chest (found by casting rays at the top's surface),
    from the collar down to a point."""
    cx, cy = B['chest']
    T = B['torso']
    bpy.context.view_layer.update()
    tree = BVHTree.FromObject(top_ob, bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    rows, cols = 10, 8
    grid = []
    for i in range(rows + 1):
        f = i / rows
        z = sho + 0.004 - f * T * depth
        half = max(1e-4, cx * width * (1 - f) ** 0.9)
        row = []
        for j in range(cols + 1):
            x = -half + 2 * half * j / cols
            hit = tree.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
            y = (hit[0].y if hit[0] is not None else -cy) - 0.0035
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for i in range(rows):
        for j in range(cols):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    if bm.faces[0].normal.y > 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(F.name('vee'))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(F.m(col))
    ob = bpy.data.objects.new(me.name, me)
    F.coll.objects.link(ob)
    ob.parent = F.root
    F.made.append(ob)
    return ob


def _front_y(B, hip, sho, z, kind):
    cx, cy = B['chest']
    hx, hy = B['hem']
    t = max(0.0, min(1.0, (z - hip) / max(1e-3, sho - hip)))
    return hy + (cy - hy) * min(1.0, t / 0.62)


# ------------------------------------------------------------------ arms and hands
def _arms(F, S, sho):
    B = F.B
    tp = S['top']
    kind = tp['kind']
    if F.style == 'retro':   # thin dark stick arms and round ball hands
        for s in (-1, 1):
            S0 = Vector((s * (B['shoulder_x'] - 0.05), 0.006, sho - 0.04))
            Sh = Vector((s * B['shoulder_x'], 0.006, sho - 0.07))
            E = Sh + Vector((s * 0.035, 0.016, -B['arm'][0]))
            W = E + Vector((s * 0.004, -0.055, -B['arm'][1] * 0.985))
            d = (W - E).normalized()
            side = '.L' if s > 0 else '.R'
            F.joints.update({f'shoulder{side}': Sh, f'elbow{side}': E, f'wrist{side}': W})
            F.bone = f'upperarm{side}'
            F.tube('arm', [S0, Sh, E], [0.012] * 3, STICK, segs=8)
            F.bone = f'forearm{side}'
            F.tube('arm', [E, W], [0.012] * 2, STICK, segs=8)
            F.bone = f'hand{side}'
            F.ell('hand', W + d * 0.022, (0.03, 0.03, 0.032), S['skin'], segs=16, rings=10)
        F.bone = 'body'
        return
    sleeve = tp.get('inner') if kind == 'vest' else tp['color']
    ar = B['arm_r']
    for s in (-1, 1):
        S0 = Vector((s * (B['shoulder_x'] - 0.06), 0.006, sho - ar[0] * 0.55))
        Sh = Vector((s * B['shoulder_x'], 0.006, sho - ar[0] * 1.2))
        E = Sh + Vector((s * 0.03, 0.016, -B['arm'][0]))
        W = E + Vector((s * 0.004, -0.055, -B['arm'][1] * 0.985))
        d = (W - E).normalized()
        if kind == 'tee':   # short sleeves, bare arms
            mid = Sh.lerp(E, 0.45)
            F.tube('sleeve', [S0, Sh, mid], [ar[0] * 0.8, ar[0] * 1.12, ar[0] * 1.14], F.m(tp['color'], stripe=tp.get('stripe'))
                   if tp.get('stripe') else tp['color'], caps=(True, True))
            F.tube('arm', [Sh.lerp(E, 0.3), E, W], [ar[1] * 0.74, ar[1] * 0.72, ar[2] * 0.7], S['skin'], caps=(False, True))
        else:
            F.tube('sleeve', [S0, Sh, E, W], [ar[0] * 0.75, ar[0], ar[1], ar[2]], sleeve, caps=(True, False))
            cuff = {'hoodie': _dark(sleeve, 0.86), 'track': _dark(sleeve, 0.86), 'shirt': '#e9e7e2'}.get(kind, sleeve)
            F.tube('cuff', [W - d * 0.026, W + d * 0.004], [ar[2] * 1.07, ar[2] * 1.07], cuff, n=4, caps=(False, True))
            if kind == 'track':
                o = lambda p, k: p + Vector((s * ar[k] * 1.02, 0, 0))   # noqa: E731
                F.tube('armstripe', [o(Sh, 0), o(E, 1), o(W - d * 0.03, 2)], [0.006, 0.006, 0.006], tp['trim'], ink=False, segs=8,
                       flat=0.5, side=(s, 0, 0))
            if kind == 'police':
                F.ell('patch', Sh + Vector((s * ar[0] * 0.95, -0.005, -0.06)), (0.008, 0.026, 0.032), '#c9a640', ink=False)
        J.add_hand(F.add, F.tag + f'_h{s}', dict(hand=B['hand'], fingers=3), {'skin': F.m(S['skin'])}, F.coll, F.root, W, d, s)


# ------------------------------------------------------------------ the head
def _head(F, S, hc, gaze, expr):
    B = F.B
    r = B['head_r']
    sx, sy, sz = S.get('head', (1.0, 0.95, 0.98))
    jaw = S.get('jaw', 0.16)
    skin = S['skin']
    F.bone = 'head'
    hp = bpy.data.objects.new(F.tag + '_headpivot', None)
    F.coll.objects.link(hp)
    hp.parent = F.root
    F.made.append(hp)

    def surf(u, v, out=0.0):
        k = 1 - jaw * (-v) ** 1.6 if v < 0 else 1.0
        rc = math.sqrt(max(1e-6, 1 - v * v))
        ax, ay = rc * k * sx, rc * k * sy
        x = max(-ax * 0.999, min(ax * 0.999, u * sx))
        y = -ay * math.sqrt(max(0.0, 1 - (x / ax) ** 2))
        z = v * sz
        n = Vector((x / (k * k * sx * sx), y / (k * k * sy * sy), z / (sz * sz))).normalized()
        return hc + Vector((x, y, z)) * r + n * (out * r), n

    def axes_at(n):
        X = Vector((0, 0, 1)).cross(n).normalized()
        return (X, n, n.cross(X).normalized())

    F.ell('head', hc, (r * sx, r * sy, r * sz), skin, parent=hp, segs=48, rings=24,
          deform=lambda p: J._deform(p, r, sx, sy, sz, jaw))
    hs = S['hair']['style']
    retro = F.style == 'retro'
    if hs not in ('bob',) and not retro:
        for s in (-1, 1):
            c = hc + Vector((s * r * sx * 0.97, 0.03 * r, -0.1 * r))
            F.ell('ear', c, (0.17 * r, 0.1 * r, 0.24 * r), skin, parent=hp, segs=16, rings=10,
                  axes=(Vector((0, -1, 0)), Vector((s, 0.15, 0)).normalized(), Vector((0, 0, 1))))
    E = EXPR[expr]
    fc = S.get('face', {})
    bk = E.get('beans', 1.0)
    for s in (-1, 1):
        u, v = s * 0.3, -0.04
        c, n = surf(u + gaze * 0.05, v, -0.004)
        ax = axes_at(n)
        if retro:   # two plain dots
            F.ell('dot', c, (0.055 * r, 0.018 * r, 0.062 * r * max(0.7, bk)), '#16100c', ink=False, parent=hp, axes=ax, segs=16, rings=8)
        else:
            F.ell('bean', c, (0.08 * r, 0.02 * r, 0.13 * r * bk), '#16100c', ink=False, parent=hp, axes=ax, segs=20, rings=10)
            g, _ = surf(u + gaze * 0.05 + 0.028, v + 0.05 * bk, 0.016)
            F.ell('glint', g, (0.026 * r, 0.008 * r, 0.03 * r), F.m('#f6f4ee', flat=True), ink=False, parent=hp, axes=ax, segs=10, rings=6)
        bi, bm, bo = (E['brow_l'] if (s == 1 and 'brow_l' in E) else E['brow'])
        pts = [surf(u_, v_, 0.016)[0] for (u_, v_) in ((s * 0.13, bi), (s * 0.29, bm), (s * 0.44, bo))]
        bw_ = 0.6 if retro else 1.0
        F.tube('brow', pts, [0.05 * r * bw_, 0.056 * r * bw_, 0.04 * r * bw_], S.get('brow', '#2a1c14'), ink=False, parent=hp, segs=10,
               flat=0.35, side=tuple(n))
        if fc.get('lashes'):
            if retro:   # a small flick at the outer corner of the dot
                a, _ = surf(s * 0.335, v + 0.04, 0.012)
                b2, _ = surf(s * 0.4, v + 0.085, 0.012)
                F.tube('lash', [a, b2], [0.014 * r, 0.006 * r], '#16100c', ink=False, parent=hp, segs=8)
            else:
                a, _ = surf(s * 0.37, v + 0.09 * bk, 0.012)
                b2, _ = surf(s * 0.45, v + 0.14 * bk, 0.012)
                F.tube('lash', [a, b2], [0.016 * r, 0.008 * r], '#16100c', ink=False, parent=hp, segs=8)
        if fc.get('freckles'):
            for (du, dv) in ((0.1, -0.16), (0.18, -0.12), (0.14, -0.24)):
                p, nn = surf(s * (0.3 + du), dv - 0.02, 0.006)
                F.ell('freckle', p, (0.02 * r, 0.006 * r, 0.02 * r), fc['freckles'], ink=False, parent=hp, axes=axes_at(nn), segs=8, rings=4)
        if fc.get('glasses'):
            gc, gn = surf(u, v, 0.07)
            X, Y, Z = axes_at(gn)
            if fc['glasses'] == 'round':
                ring = [gc + X * (0.15 * r * math.cos(t)) + Z * (0.15 * r * math.sin(t)) for t in
                        [2 * math.pi * i / 16 for i in range(17)]]
            else:
                ring = []
                for i in range(17):
                    t = 2 * math.pi * i / 16
                    cx_, cz_ = math.cos(t), math.sin(t)
                    k = 1.0 / max(abs(cx_), abs(cz_)) ** 0.55
                    ring.append(gc + X * (0.17 * r * cx_ * k * 0.92) + Z * (0.13 * r * cz_ * k * 0.92))
            F.tube('frame', ring, [0.018 * r] * len(ring), fc.get('frame', '#222222'), ink=False, parent=hp, caps=(False, False), segs=8)
            ear_side, _ = surf(s * 0.95, 0.0, 0.07)
            F.tube('temple', [gc + X * (s * 0.15 * r), ear_side], [0.016 * r, 0.016 * r], fc.get('frame', '#222222'), ink=False,
                   parent=hp, segs=8)
    if fc.get('glasses'):
        a, _ = surf(-0.15, -0.02, 0.075)
        b2, _ = surf(0.15, -0.02, 0.075)
        mid, _ = surf(0.0, 0.03, 0.08)
        F.tube('bridge', [a, mid, b2], [0.016 * r] * 3, fc.get('frame', '#222222'), ink=False, parent=hp, segs=8)
    mw = E.get('wide', 1.0)
    mouth_out = 0.03 if fc.get('stubble') else 0.012
    pts = [surf(u_, v_, mouth_out)[0] for (u_, v_) in E['mouth']]
    F.tube('mouth', pts, [0.024 * r * mw * (0.8 if retro else 1.0)] * len(pts), S.get('mouth', '#6a2a2a'), ink=False, parent=hp,
           segs=10, flat=0.4, side=(0, -1, 0))
    if fc.get('mustache'):
        pts = [surf(u_, v_, 0.035)[0] for (u_, v_) in ((-0.32, -0.34), (-0.16, -0.26), (0.0, -0.25), (0.16, -0.26), (0.32, -0.34))]
        F.tube('mustache', pts, [0.05 * r, 0.075 * r, 0.08 * r, 0.075 * r, 0.05 * r], fc['mustache'], ink=True, parent=hp, segs=12,
               flat=0.6, side=(0, -1, 0))
    if fc.get('stubble'):
        _stubble(F, hc, r, sx, sy, sz, jaw, fc['stubble'], hp)
    _hair(F, S, hc, r, sx, sy, sz, jaw, hp)
    if S.get('hat'):
        _hat(F, S, hc, r, sx, sy, sz, jaw, hp)


def _pt(hc, r, sx, sy, sz, jaw, theta, phi, out):
    d = _sph(theta, phi)
    if d.z < 0:
        q = 1 - jaw * (-d.z) ** 1.6
        d = Vector((d.x * q, d.y * q, d.z))
    return hc + Vector((d.x * sx, d.y * sy, d.z * sz)) * (r * out)


def _interp(table, theta):
    for (a0, z0), (a1, z1) in zip(table, table[1:]):
        if a0 <= theta <= a1:
            return z0 + (z1 - z0) * (theta - a0) / (a1 - a0)
    return table[-1][1]


def shell(F, part, hc, r, sx, sy, sz, jaw, lo, hi, col, parent, out=1.04, puff=0.0, flare=0.0, thick=0.04,
          cols=160, rows=22, ink=True):
    """A smooth layer over the head between two height curves lo(theta) and hi(theta) (-1..1, None = the chin or
    the crown), `out` head radii from the centre (fuller towards the top with puff, flaring out at its lower edge
    with flare). Built as a grid, so both edges follow their curves exactly."""
    bm = bmesh.new()
    grid = []
    for i in range(rows + 1):
        row = []
        f = i / rows
        for j in range(cols):
            th = -180 + 360 * j / cols
            z0 = -0.985 if lo is None else lo(th)
            z1 = 0.985 if hi is None else hi(th)
            if z1 < z0:
                z1 = z0
            p0, p1 = math.degrees(math.asin(max(-0.99, min(0.99, z0)))), math.degrees(math.asin(max(-0.99, min(0.99, z1))))
            g = 1 - (1 - f) ** 1.25 if hi is None else f
            ph = p0 + (p1 - p0) * g
            rad = out + puff * max(0.0, math.sin(math.radians(ph))) ** 1.5 + flare * max(0.0, 1 - (ph - p0) / 25.0)
            row.append(bm.verts.new(_pt(hc, r, sx, sy, sz, jaw, th, ph, rad)))
        grid.append(row)
    for i in range(rows):
        for j in range(cols):
            q = (j + 1) % cols
            bm.faces.new((grid[i][j], grid[i][q], grid[i + 1][q], grid[i + 1][j]))
    if hi is None:
        pole = bm.verts.new(hc + Vector((0, 0, sz)) * (r * (out + puff)))
        for j in range(cols):
            bm.faces.new((grid[rows][j], grid[rows][(j + 1) % cols], pole))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    f0 = bm.faces[len(bm.faces) // 2]
    if f0.normal.dot(f0.calc_center_median() - hc) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(F.name(part))
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(F.m(col) if isinstance(col, str) else col)
    ob = bpy.data.objects.new(me.name, me)
    F.coll.objects.link(ob)
    ob.parent = parent
    if thick:
        sol = ob.modifiers.new('thick', 'SOLIDIFY')
        sol.thickness, sol.offset = thick * r, 1.0
    return F.add(ob, ink)


def _stubble(F, hc, r, sx, sy, sz, jaw, col, hp):
    # the jaw and upper lip, up to the cheekbones; open round the back of the neck
    edge = lambda th: _interp([(-180, -0.98), (-120, -0.98), (-100, -0.3), (-80, -0.12), (-55, -0.2), (-25, -0.24),
                               (0, -0.22), (25, -0.24), (55, -0.2), (80, -0.12), (100, -0.3), (120, -0.98), (180, -0.98)], th)  # noqa: E731
    shell(F, 'stubble', hc, r, sx, sy, sz, jaw, None, edge, col, hp, out=1.006, thick=0.0, ink=False, rows=16)


def _hair(F, S, hc, r, sx, sy, sz, jaw, hp):
    H = S['hair']
    st, col = H['style'], H['color']
    pt = lambda th, ph, out: _pt(hc, r, sx, sy, sz, jaw, th, ph, out)   # noqa: E731
    hatted = bool(S.get('hat'))
    SHORT = [(-180, -0.45), (-120, -0.2), (-95, 0.08), (-60, 0.45), (-25, 0.56), (0, 0.58), (25, 0.56), (60, 0.45),
             (95, 0.08), (120, -0.2), (180, -0.45)]
    SLEEK = [(-180, -0.5), (-120, -0.25), (-95, 0.0), (-60, 0.5), (-25, 0.62), (0, 0.64), (25, 0.62), (60, 0.5),
             (95, 0.0), (120, -0.25), (180, -0.5)]
    if st == 'swept':   # Jax's hair: jax3d's cap with the swept fringe
        P = dict(head_r=r, head=(sx, sy, sz), jaw=jaw, hair_r=1.05, face='flat', shade='fit')
        J.build_hair(F.add, F.tag, P, {'hair': F.m(col)}, F.coll, hp, hc)
        return
    if st in ('short', 'quiff'):
        shell(F, 'hair', hc, r, sx, sy, sz, jaw, lambda th: _interp(SHORT, th), None, col, hp, out=1.035,
              puff=0.0 if hatted else 0.05)
    elif st == 'buzz':
        shell(F, 'hair', hc, r, sx, sy, sz, jaw, lambda th: _interp(SHORT, th), None, col, hp, out=1.014, thick=0.012)
    elif st in ('ponytail', 'bun', 'puff'):
        shell(F, 'hair', hc, r, sx, sy, sz, jaw, lambda th: _interp(SLEEK, th), None, col, hp, out=1.03, puff=0.02)
    elif st == 'bob':
        BOB = [(-180, -0.52), (-100, -0.52), (-82, -0.38), (-62, 0.2), (-40, 0.34), (-10, 0.38), (10, 0.38), (40, 0.34),
               (62, 0.2), (82, -0.38), (100, -0.52), (180, -0.52)]
        shell(F, 'hair', hc, r, sx, sy, sz, jaw, lambda th: _interp(BOB, th), None, col, hp, out=1.06, puff=0.08, flare=0.1)
    elif st == 'bald':   # a band of hair round the back, ear to ear
        lo = lambda th: -0.38   # noqa: E731
        hi = lambda th: -0.38 + 0.6 * max(0.0, min(1.0, (abs(th) - 70) / 30.0))   # noqa: E731
        shell(F, 'hair', hc, r, sx, sy, sz, jaw, lo, hi, col, hp, out=1.03, thick=0.05)
    if st == 'quiff':   # a wave of hair rising over the forehead
        F.tube('quiff', [pt(10, 66, 1.03), pt(2, 58, 1.28), pt(-6, 50, 1.5), pt(-16, 42, 1.44)],
               [0.3 * r, 0.36 * r, 0.28 * r, 0.08 * r], col, parent=hp, segs=14, flat=0.62, side=tuple(_sph(-5, 60)))
        F.tube('quiff', [pt(40, 62, 1.03), pt(25, 52, 1.16), pt(10, 46, 1.24)], [0.18 * r, 0.2 * r, 0.05 * r], col, ink=False,
               parent=hp, segs=12, flat=0.6, side=tuple(_sph(25, 55)))
    if st == 'ponytail':
        base = pt(180, 52, 1.0)
        out = Vector((0, 1, 0))
        side = Vector((1, 0, 0))   # swings out past her left ear, so it shows from the front
        pts = [base, base + out * 0.12 * r + Vector((0, 0, 0.08 * r)), base + out * 0.2 * r + side * 0.62 * r - Vector((0, 0, 0.12 * r)),
               base + out * 0.12 * r + side * 1.12 * r - Vector((0, 0, 0.62 * r)), base + side * 1.2 * r - Vector((0, 0, 1.08 * r))]
        F.tube('tail', pts, [0.19 * r, 0.23 * r, 0.24 * r, 0.17 * r, 0.03 * r], col, parent=hp, segs=14)
        ring = [base + out * 0.12 * r + Vector((0.09 * r * math.cos(t), 0.0, 0.09 * r * math.sin(t) + 0.04 * r))
                for t in [2 * math.pi * i / 12 for i in range(13)]]
        F.tube('scrunchie', ring, [0.06 * r] * len(ring), H.get('band', '#2fa59c'), parent=hp, caps=(False, False), segs=8)
    if st == 'bun':
        F.ell('bun', pt(180, 48, 1.22), (0.36 * r, 0.3 * r, 0.33 * r), col, parent=hp, segs=24, rings=12)
    if st == 'puff':
        puff = ellipsoid(F.name('puff'), hc + Vector((0, 0.18 * r, 1.08 * r)), (0.92 * r, 0.86 * r, 0.78 * r), F.m(col), F.coll, hp,
                         segs=36, rings=18)
        tex = bpy.data.textures.get('puff_lumps') or bpy.data.textures.new('puff_lumps', 'CLOUDS')
        tex.noise_scale = 0.06
        md = puff.modifiers.new('fluff', 'DISPLACE')
        md.texture, md.strength, md.mid_level = tex, 0.05 * r, 0.5
        F.add(puff)   # its outline follows the fluffed shape
        band = [pt(th, ph, 1.07) for th, ph in ((-100, 10), (-60, 30), (-25, 37), (0, 39), (25, 37), (60, 30), (100, 10),
                                                (140, -5), (180, -10), (220, -5), (260, 10))]
        F.tube('band', band, [0.05 * r] * len(band), H.get('band', '#f2c230'), parent=hp, segs=8, flat=0.5, side=(0, 0, 1))


def _hat(F, S, hc, r, sx, sy, sz, jaw, hp):
    Hh = S['hat']
    kind, col = Hh['kind'], Hh['color']
    pt = lambda th, ph, out: _pt(hc, r, sx, sy, sz, jaw, th, ph, out)   # noqa: E731
    if kind in ('cap', 'cap_back'):
        CAP = [(-180, 0.12), (-90, 0.22), (0, 0.44), (90, 0.22), (180, 0.12)]
        shell(F, 'cap', hc, r, sx, sy, sz, jaw, lambda th: _interp(CAP, th), None, col, hp, out=1.08, puff=0.03, thick=0.03)
        F.ell('button', hc + Vector((0, 0, sz * r * 1.12)), (0.06 * r, 0.06 * r, 0.03 * r), col, parent=hp, segs=12, rings=6)
        back = kind == 'cap_back'
        th = 180 if back else 0
        c = pt(th, 22 if back else 26, 1.08)
        dirn = _sph(th, -12)
        X = Vector((1, 0, 0))
        Y = Vector((dirn.x, dirn.y, dirn.z)).normalized()
        Z = X.cross(Y).normalized() if not back else Y.cross(X).normalized()
        F.ell('brim', c + Y * 0.42 * r, (0.5 * r, 0.52 * r, 0.05 * r), _dark(col, 0.9), parent=hp, axes=(X, Y, Z), segs=24, rings=8)
    elif kind == 'beanie':
        BEA = [(-180, 0.0), (-90, 0.18), (0, 0.42), (90, 0.18), (180, 0.0)]
        shell(F, 'beanie', hc, r, sx, sy, sz, jaw, lambda th: _interp(BEA, th), None, col, hp, out=1.1, puff=0.16, thick=0.04)
        cuff = [pt(th, math.degrees(math.asin(_interp(BEA, th))) + 4, 1.13) for th in range(-180, 181, 20)]
        F.tube('cuff', cuff, [0.075 * r] * len(cuff), _dark(col, 0.86), parent=hp, caps=(False, False), segs=10, flat=0.55,
               side=(0, 0, 1))
    elif kind == 'police':
        zb = hc.z + 0.42 * r
        rings = [(zb, r * 1.04 * sx, r * 1.04 * sy, 0, 0), (zb + 0.18 * r, r * 1.06 * sx, r * 1.06 * sy, 0, -0.02 * r),
                 (zb + 0.62 * r, r * 1.2, r * 1.24, 0, -0.08 * r), (zb + 0.7 * r, r * 1.14, r * 1.18, 0, -0.08 * r),
                 (zb + 0.72 * r, r * 0.6, r * 0.64, 0, -0.08 * r)]
        F.loft('crown', rings, col, parent=hp)
        band = [Vector((math.cos(math.radians(a)) * r * 1.07 * sx, math.sin(math.radians(a)) * r * 1.07 * sy, zb + 0.08 * r))
                for a in range(0, 361, 20)]
        F.tube('band', band, [0.07 * r] * len(band), '#121212', ink=False, parent=hp, caps=(False, False), segs=8, flat=0.6,
               side=(0, 0, 1))
        F.ell('visor', hc + Vector((0, -1.12 * r, 0.4 * r)), (0.6 * r, 0.42 * r, 0.05 * r), '#121212', parent=hp,
              axes=(Vector((1, 0, 0)), Vector((0, -1, -0.25)).normalized(), Vector((0, -0.25, 1)).normalized()))
        F.ell('badge', hc + Vector((0, -1.18 * r, 0.82 * r)), (0.13 * r, 0.04 * r, 0.15 * r), Hh.get('badge', '#e0b340'), parent=hp,
              segs=16, rings=8)
    elif kind == 'fedora':
        zb = hc.z + 0.4 * r
        rings = [(zb, r * 1.05 * sx, r * 1.05 * sy, 0, 0), (zb + 0.35 * r, r * 1.0, r * 1.02, 0, 0),
                 (zb + 0.7 * r, r * 0.88, r * 0.94, 0, 0.02 * r), (zb + 0.78 * r, r * 0.6, r * 0.7, 0, 0.02 * r),
                 (zb + 0.72 * r, r * 0.25, r * 0.4, 0, 0.03 * r)]
        F.loft('crown', rings, col, parent=hp)
        band = [Vector((math.cos(math.radians(a)) * r * 1.06 * sx, math.sin(math.radians(a)) * r * 1.06 * sy, zb + 0.1 * r))
                for a in range(0, 361, 20)]
        F.tube('band', band, [0.07 * r] * len(band), Hh.get('band', '#1b1b1b'), ink=False, parent=hp, caps=(False, False), segs=8,
               flat=0.6, side=(0, 0, 1))
        brim = ellipsoid(F.name('brim'), Vector((hc.x, hc.y, zb)), (1.8 * r, 1.7 * r, 0.05 * r), F.m(_dark(col, 0.92)), F.coll, hp,
                         segs=40, rings=10)
        for v in brim.data.vertices:   # the front dips, the sides turn up a little
            fy = max(0.0, -(v.co.y - hc.y) / (1.7 * r))
            fx = abs(v.co.x - hc.x) / (1.8 * r)
            v.co.z += -0.22 * r * fy * fy + 0.1 * r * fx * fx
        F.add(brim)


# ------------------------------------------------------------------ props
def _prop(F, S, p, hip, sho):
    B = F.B
    cx, cy = B['chest']
    T = B['torso']
    nr = B['neck_r']
    if p == 'backpack':
        rxp, ryp, php = cx * 0.8, cy * 0.5, T * 0.8
        yc, z0 = cy * 0.88 + ryp, sho - T * 0.9
        F.loft('pack', [(z0, rxp * 0.84, ryp * 0.7, 0, yc), (z0 + 0.025, rxp * 0.97, ryp * 0.96, 0, yc),
                        (z0 + php * 0.5, rxp, ryp, 0, yc + ryp * 0.05), (z0 + php - 0.035, rxp * 0.94, ryp * 0.9, 0, yc),
                        (z0 + php, rxp * 0.66, ryp * 0.55, 0, yc - ryp * 0.1)], '#3d4352')
        sw = max(0.012, cx * 0.11)
        for s in (-1, 1):
            pts = [Vector((s * cx * 0.42, cy * 0.92, sho - T * 0.14)), Vector((s * cx * 0.5, cy * 0.3, sho + 0.018)),
                   Vector((s * cx * 0.56, -cy * 0.72, sho - 0.012)), Vector((s * cx * 0.6, -(cy * 1.0 + 0.009), sho - T * 0.34)),
                   Vector((s * cx * 0.78, -(cy * 0.97 + 0.008), sho - T * 0.62)), Vector((s * cx * 0.98, -cy * 0.42, sho - T * 0.8))]
            F.tube('strap', pts, [sw] * len(pts), '#2c303b', segs=10, flat=0.3, side=(0, 0, 1))
    elif p == 'whistle':
        pts = [Vector((-nr * 1.3, 0.012, sho + 0.012)), Vector((-nr * 1.1, -cy * 0.7, sho - 0.01)),
               Vector((-nr * 0.4, -(cy * 1.0 + 0.008), sho - T * 0.26)), Vector((0, -(cy * 1.0 + 0.01), sho - T * 0.31)),
               Vector((nr * 0.4, -(cy * 1.0 + 0.008), sho - T * 0.26)), Vector((nr * 1.1, -cy * 0.7, sho - 0.01)),
               Vector((nr * 1.3, 0.012, sho + 0.012))]
        F.tube('lanyard', pts, [0.005] * len(pts), '#151515', ink=False, segs=6)
        F.ell('whistle', (0.0, -(cy * 1.0 + 0.024), sho - T * 0.34), (0.03, 0.02, 0.017), '#cfd2d6', segs=16, rings=8)
    elif p == 'pearls':
        for i in range(15):
            t = math.radians(-160 + 140 * i / 14 - 10)
            a = math.radians(200 + i * (140 / 14))
            x = math.cos(a) * nr * 1.55
            y = math.sin(a) * nr * 1.4 - 0.004
            z = sho + 0.012 - 0.035 * max(0.0, -math.sin(a)) ** 2
            F.ell('pearl', (x, y, z), (0.011, 0.011, 0.011), '#f3efe6', ink=False, segs=10, rings=6)
