"""Rigs and animates the retro cast (lib/cast3d.py, style='retro'): a small armature (pelvis, body, head, two-piece
arms and legs, hands, feet) with every part of the figure parented, rigidly, to its bone. The parts stay exactly the
cast's shapes; the bones bend the stick limbs at the elbows and knees.

    import rig3d
    R = rig3d.Rig('jax', coll)                 # built at the origin; R.ob is the armature object, the figure's root
    R.place(frame, (x, y), facing)             # keyframes where he stands and which way he faces (degrees)
    end = R.walk(frame, [(x0, y0), (x1, y1)], speed=1.1)    # walks the path, legs and arms in step; returns the end frame
    R.run(...), R.idle(f0, f1), R.look(frame, yaw, pitch), R.point(f0, f1, side='R'), R.talk(spans), R.blink(frames)

Frames are at 30 fps. Angles are degrees: on the limbs, positive swings forward; on the body, positive leans forward;
a positive head yaw turns him to his left. The pose is keyed bone by bone, so actions can be layered in order.
"""
import math

import bpy
from mathutils import Matrix, Vector

import cast3d

FPS = 30
BONES = [  # name, parent, from joint, to joint (or an offset from it)
    ('pelvis', None, 'hip', ('hip', (0, 0, 0.06))),
    ('body', 'pelvis', ('hip', (0, 0, -0.04)), 'sho'),
    ('head', 'body', 'neck', 'top'),
    ('upperarm.L', 'body', 'shoulder.L', 'elbow.L'), ('forearm.L', 'upperarm.L', 'elbow.L', 'wrist.L'),
    ('hand.L', 'forearm.L', 'wrist.L', ('wrist.L', (0, -0.01, -0.05))),
    ('upperarm.R', 'body', 'shoulder.R', 'elbow.R'), ('forearm.R', 'upperarm.R', 'elbow.R', 'wrist.R'),
    ('hand.R', 'forearm.R', 'wrist.R', ('wrist.R', (0, -0.01, -0.05))),
    ('thigh.L', 'pelvis', 'hip.L', 'knee.L'), ('shin.L', 'thigh.L', 'knee.L', 'ankle.L'),
    ('foot.L', 'shin.L', 'ankle.L', ('ankle.L', (0, -0.09, 0))),
    ('thigh.R', 'pelvis', 'hip.R', 'knee.R'), ('shin.R', 'thigh.R', 'knee.R', 'ankle.R'),
    ('foot.R', 'shin.R', 'ankle.R', ('ankle.R', (0, -0.09, 0))),
]


class Rig:
    def __init__(self, key, coll, name=None, expr=None):
        name = name or f'rig_{key}'
        made = cast3d.build(key, coll, at=(0, 0, 0), facing=0.0, style='retro', tag=name, expr=expr)
        root = made[0]
        J = {k: Vector(v) for k, v in root['joints'].items()}
        self.key, self.name, self.J = key, name, J
        self.z = 0.0   # the floor he stands on
        data = bpy.data.armatures.new(name + '_arm')
        ob = bpy.data.objects.new(name + '_arm', data)
        coll.objects.link(ob)
        ob.show_in_front = True
        self.ob = ob
        vl = bpy.context.view_layer
        prev = vl.objects.active
        for o in bpy.context.selected_objects:
            o.select_set(False)
        vl.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')

        def pt(spec):
            if isinstance(spec, tuple):
                return J[spec[0]] + Vector(spec[1])
            return J[spec]

        for bname, parent, a, b in BONES:
            eb = data.edit_bones.new(bname)
            eb.head, eb.tail = pt(a), pt(b)
            if (eb.tail - eb.head).length < 1e-3:
                eb.tail = eb.head + Vector((0, 0, 0.05))
            if bname.startswith('foot'):
                eb.align_roll(Vector((0, 0, 1)))
            else:
                eb.align_roll(Vector((0, -1, 0)))
            if parent:
                eb.parent = data.edit_bones[parent]
        bpy.ops.object.mode_set(mode='OBJECT')
        ob.select_set(False)
        vl.objects.active = prev
        for pb in ob.pose.bones:
            pb.rotation_mode = 'XYZ'
        vl.update()
        # parent every part to its bone, keeping it exactly where it is
        hp = bpy.data.objects.get(root['headpivot'])
        parts = [o for o in made[1:] if o.parent is root] + ([hp] if hp else [])
        for o in parts:
            bone = 'head' if o is hp else o.get('bone', 'body')
            world = o.matrix_world.copy()
            o.parent = ob
            o.parent_type = 'BONE'
            o.parent_bone = bone
            vl.update()
            o.matrix_world = world
        bpy.data.objects.remove(root)
        self.objects = [ob] + [o for o in made[1:] if o.name in bpy.data.objects]
        self.mouth = [o for o in self.objects if '_mouth' in o.name]
        self.eyes = [o for o in self.objects if '_dot' in o.name]
        for e in self.eyes:   # each dot's origin at its own centre, so a blink squashes it in place
            c = sum((v.co for v in e.data.vertices), Vector()) / len(e.data.vertices)
            for v in e.data.vertices:
                v.co -= c
            e.data.update()
            e.matrix_basis = e.matrix_basis @ Matrix.Translation(c)
        self._open_mouth(hp)

    # ---------------------------------------------------------------- keys
    def _key_bone(self, frame, bone, rx=0.0, ry=0.0, rz=0.0, loc=None):
        pb = self.ob.pose.bones[bone]
        pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        pb.keyframe_insert('rotation_euler', frame=frame)
        if loc is not None:
            pb.location = loc
            pb.keyframe_insert('location', frame=frame)

    def place(self, frame, xy, facing, z=None):
        if z is not None:
            self.z = z
        self.ob.location = (xy[0], xy[1], self.z)
        self.ob.rotation_euler = (0, 0, math.radians(facing))
        self.ob.keyframe_insert('location', frame=frame)
        self.ob.keyframe_insert('rotation_euler', frame=frame)

    def rest(self, frame, arms=6.0):
        """The plain standing pose: arms hanging a little out from the body."""
        for b in ('pelvis', 'body', 'head', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R',
                  'forearm.L', 'forearm.R', 'hand.L', 'hand.R'):
            self._key_bone(frame, b, loc=(0, 0, 0) if b == 'pelvis' else None)
        self._key_bone(frame, 'upperarm.L', rz=-arms)
        self._key_bone(frame, 'upperarm.R', rz=arms)

    # ---------------------------------------------------------------- actions
    def _travel(self, f0, path, speed, stride, gait):
        pts = [Vector((p[0], p[1], 0)) for p in path]
        segs = [(a, b, (b - a).length) for a, b in zip(pts, pts[1:])]
        total = sum(s[2] for s in segs)
        frames = max(2, int(round(total / speed * FPS)))
        heading = None
        for i in range(frames + 1):
            d = total * i / frames
            for a, b, L in segs:
                if d <= L or (a, b, L) == segs[-1]:
                    p = a.lerp(b, min(1.0, d / max(L, 1e-6)))
                    dirv = (b - a).normalized()
                    break
                d -= L
            face = math.degrees(math.atan2(dirv.x, -dirv.y))
            if heading is not None:   # turn smoothly at corners
                diff = (face - heading + 180) % 360 - 180
                face = heading + max(-12, min(12, diff))
            heading = face
            ph = 2 * math.pi * (total * i / frames) / stride
            self.place(f0 + i, (p.x, p.y), face)
            gait(f0 + i, ph)
        return f0 + frames

    def _walk_pose(self, f, ph, A=24, B=34, C=22, D=0.018, lean=3):
        s, c = math.sin(ph), math.cos(ph)
        for side, k in (('L', 1), ('R', -1)):
            th = A * s * k
            knee = -B * max(0.0, c * k)
            self._key_bone(f, f'thigh.{side}', rx=th)
            self._key_bone(f, f'shin.{side}', rx=knee)
            self._key_bone(f, f'foot.{side}', rx=-(th + knee) * 0.7)
            self._key_bone(f, f'upperarm.{side}', rx=-C * s * k, rz=-6 * k)
            self._key_bone(f, f'forearm.{side}', rx=12 + 8 * abs(s))
        self._key_bone(f, 'pelvis', loc=(0, D * (0.5 + 0.5 * math.cos(2 * ph)), 0))
        self._key_bone(f, 'body', rx=lean, ry=3 * s)

    def walk(self, f0, path, speed=1.1, stride=0.95):
        return self._travel(f0, path, speed, stride, lambda f, ph: self._walk_pose(f, ph))

    def run(self, f0, path, speed=3.2, stride=1.7):
        return self._travel(f0, path, speed, stride,
                            lambda f, ph: (self._walk_pose(f, ph, A=40, B=70, C=45, D=0.035, lean=12),
                                           self._key_bone(f, 'forearm.L', rx=75), self._key_bone(f, 'forearm.R', rx=75)))

    def idle(self, f0, f1, arms=6.0, phase=0.0, skip=()):
        """Standing: a slow breath in the body and the arms, and a little weight shift. `skip`: frame ranges where
        the arms are busy (pointing, hands up), left to those actions."""
        for f in range(f0, f1 + 1, 6):
            t = (f - f0) / FPS + phase
            busy = any(a - 2 <= f <= b + 2 for a, b in skip)
            self._key_bone(f, 'body', rx=1.5 * math.sin(2 * math.pi * t / 3.4), ry=1.2 * math.sin(2 * math.pi * t / 5.1))
            if not busy:
                self._key_bone(f, 'upperarm.L', rx=2 * math.sin(2 * math.pi * t / 3.4), rz=-arms)
                self._key_bone(f, 'upperarm.R', rx=2 * math.sin(2 * math.pi * t / 3.4 + 0.5), rz=arms)
            for b in ('thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R') + (() if busy else ('forearm.L', 'forearm.R')):
                self._key_bone(f, b, rx=4 if b.startswith('forearm') else 0)
            self._key_bone(f, 'pelvis', loc=(0, 0.004 * math.sin(2 * math.pi * t / 3.4), 0))

    def look(self, frame, yaw=0.0, pitch=0.0, hold=None):
        """Turns the head: yaw to his left (degrees), pitch down; held until `hold` if given."""
        self._key_bone(frame, 'head', rx=pitch, ry=yaw)
        if hold:
            self._key_bone(hold, 'head', rx=pitch, ry=yaw)

    def point(self, f0, f1, side='R', up=78, out=8):
        """Raises an arm and points ahead from f0 to f1 (easing in and out over 6 frames)."""
        k = -1 if side == 'R' else 1
        for f, a in ((f0, 0.0), (f0 + 6, 1.0), (f1 - 6, 1.0), (f1, 0.0)):
            self._key_bone(f, f'upperarm.{side}', rx=up * a, rz=(-out * k) * a + 6 * k * (1 - a) * -1)
            self._key_bone(f, f'forearm.{side}', rx=4 * a + 4)

    def hands_up(self, f0, f1):
        """Both arms raised out to the sides and up, hands above the shoulders (a positive rz swings the left arm out,
        a negative one the right)."""
        for f, a in ((f0, 0.0), (f0 + 5, 1.0), (f1 - 5, 1.0), (f1, 0.0)):
            for side, k in (('L', 1), ('R', -1)):
                self._key_bone(f, f'upperarm.{side}', rx=12 * a, rz=k * (156 * a - 6))
                self._key_bone(f, f'forearm.{side}', rx=18 * a + 4)

    # ---------------------------------------------------------------- face
    def _open_mouth(self, hp):
        """A dark open mouth beside the closed one; talk() shows it on the open syllables."""
        self.open = None
        if not self.mouth or hp is None:
            return
        m = self.mouth[0]
        bpy.context.view_layer.update()
        corners = [m.matrix_world @ Vector(c) for c in m.bound_box]
        c = sum(corners, Vector()) / 8
        size = max((a - b).length for a in corners for b in corners)
        me = bpy.data.meshes.new(self.name + '_openmouth')
        import bmesh
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * size * 0.32, v.co.y * size * 0.08, v.co.z * size * 0.2))
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(m.data.materials[0])
        o = bpy.data.objects.new(me.name, me)
        for col in m.users_collection:
            col.objects.link(o)
        o.matrix_world = Matrix.Translation(c + Vector((0, -0.004, -0.004)))
        world = o.matrix_world.copy()
        o.parent = hp
        bpy.context.view_layer.update()
        o.matrix_world = world
        o.hide_render = True
        o.keyframe_insert('hide_render', frame=0)
        self.open = o
        self.objects.append(o)

    def talk(self, spans, offset=0.0):
        """spans: [(start s, end s)] of the words he says; the mouth opens on each word's middle."""
        if not self.open:
            return
        for s, e in spans:
            f0, f1 = int(round((s + offset) * FPS)), int(round((e + offset) * FPS))
            if f1 - f0 < 2:
                continue
            for f, show in ((f0, True), (max(f0 + 1, (f0 + f1) // 2 + 1), False), (f1, False)):
                self.open.hide_render = not show
                self.open.keyframe_insert('hide_render', frame=f)
                for m in self.mouth:
                    m.hide_render = show
                    m.keyframe_insert('hide_render', frame=f)

    def blink(self, frames):
        for f in frames:
            for e in self.eyes:
                for ff, sz in ((f - 1, 1.0), (f, 0.12), (f + 2, 0.12), (f + 3, 1.0)):
                    e.scale = (1.0, 1.0, sz)
                    e.keyframe_insert('scale', frame=ff)
