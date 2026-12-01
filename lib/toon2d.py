"""The 2D cast, version 2 (after Ricks Clips: flat characters standing in a real 3D world). Round heads, a bean body
in real clothes, thin ink stick limbs, about 3.5 heads tall; the new look adds light-and-shadow shading from the
scene's key light, clean ink outlines, clothing details (hoodie pocket, drawstrings, ribbed hems, collars, buttons,
belts), chunky shoes, small hands that point and wave, hair with highlights, and big expressive brows and eyes.

    from toon2d import Toon, JAX
    img, foot = Toon(JAX).render(pose=dict(arm_l='wave'), face=dict(mouth='grin'), D=260)
    # img: RGBA uint8 (straight alpha); foot: (x, y) pixel of the point between the feet

Everything is drawn in head units (D = head diameter), y up, origin between the feet, then supersampled and shrunk
for smooth edges. Pure numpy + OpenCV.
"""
import math

import cv2
import numpy as np

INK = np.array((36, 26, 25), np.float32) / 255
WHITE = np.array((252, 250, 246), np.float32) / 255
MOUTH_IN = np.array((110, 30, 34), np.float32) / 255
TONGUE = np.array((226, 110, 112), np.float32) / 255


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


# ---------------------------------------------------------------- looks
JAX = dict(skin='#fbf6ee', hair='#6b4226', hair_style='swept', top='hoodie', top_col='#3f8a4f', pants='#2f4a78', shoes='#f4f2ee',
           shoe_accent='#3f8a4f', iris=None)
MAYA = dict(skin='#8a5a3c', hair='#1d1410', hair_style='bun', top='cardigan', top_col='#2a9d9a', shirt='#f3efe6', pants='#2b2f55',
            skirt=True, shoes='#3a2a26', shoe_accent='#f3efe6', lashes=True)
TEACHER = dict(skin='#f2d2b8', hair='#7a4a2a', hair_style='bob', top='shirt', top_col='#5f8fb0', pants='#3b3a44', shoes='#4a3426',
               shoe_accent='#4a3426', glasses=True, lashes=True, adult=True, belt='#2b211c')
KID1 = dict(skin='#c99068', hair='#1a1210', hair_style='short', top='hoodie', top_col='#b8322e', pants='#2a2a30', shoes='#2a2a30',
            shoe_accent='#f4f2ee')
KID2 = dict(skin='#fbe2cc', hair='#b8742e', hair_style='ponytail', top='sweater', top_col='#e0a52a', pants='#33406e', skirt=True,
            shoes='#f4f2ee', shoe_accent='#e0a52a', lashes=True)


# ---------------------------------------------------------------- geometry helpers
def spline(pts, closed=True, n=12):
    """Catmull-Rom through points -> dense polyline."""
    P = [np.asarray(p, np.float64) for p in pts]
    if closed:
        P = P[-1:] + P + P[:2]
    else:
        P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-2])
    return np.array(out)


def ellipse_pts(cx, cy, rx, ry, n=64, a0=0.0, a1=2 * math.pi, rot=0.0):
    t = np.linspace(a0, a1, n)
    x, y = rx * np.cos(t), ry * np.sin(t)
    c, s = math.cos(rot), math.sin(rot)
    return np.stack((cx + x * c - y * s, cy + x * s + y * c), 1)


def capsule(a, b, r, n=16):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d) + 1e-9
    ang = math.atan2(d[1], d[0])
    p1 = ellipse_pts(b[0], b[1], r, r, n, ang - math.pi / 2, ang + math.pi / 2)
    p2 = ellipse_pts(a[0], a[1], r, r, n, ang + math.pi / 2, ang + 3 * math.pi / 2)
    return np.vstack((p1, p2))


class Canvas:
    """Premultiplied RGBA float canvas in pixels; shapes come in head units (D), y up, origin at the feet."""

    def __init__(self, D, w_units=3.2, h_units=4.3, ss=2):
        self.ss = ss
        self.D = D * ss
        self.W, self.H = int(w_units * self.D), int(h_units * self.D)
        self.ox, self.oy = self.W / 2, self.H - 0.35 * self.D
        self.img = np.zeros((self.H, self.W, 4), np.float32)

    def px(self, pts):
        pts = np.asarray(pts, np.float64)
        return np.stack((self.ox + pts[:, 0] * self.D, self.oy - pts[:, 1] * self.D), 1)

    def mask(self, pts):
        m = np.zeros((self.H, self.W), np.uint8)
        cv2.fillPoly(m, [np.round(self.px(pts) * 8).astype(np.int32)], 255, cv2.LINE_AA, shift=3)
        return m.astype(np.float32) / 255

    def stroke_mask(self, pts, w, closed=False):
        m = np.zeros((self.H, self.W), np.uint8)
        t = max(1, int(round(w * self.D)))
        cv2.polylines(m, [np.round(self.px(pts) * 8).astype(np.int32)], closed, 255, t, cv2.LINE_AA, shift=3)
        for p in (pts[0], pts[-1]) if not closed else ():
            q = self.px([p])[0]
            cv2.circle(m, (int(round(q[0] * 8)), int(round(q[1] * 8))), int(t * 4), 255, -1, cv2.LINE_AA, shift=3)
        return m.astype(np.float32) / 255

    def put(self, m, col, alpha=1.0):
        a = (m * alpha)[..., None]
        self.img[..., :3] = self.img[..., :3] * (1 - a) + col * a
        self.img[..., 3:] = self.img[..., 3:] * (1 - a) + a

    def shift(self, m, dx, dy):
        M = np.float32([[1, 0, dx * self.D], [0, 1, -dy * self.D]])
        return cv2.warpAffine(m, M, (self.W, self.H), flags=cv2.INTER_LINEAR, borderValue=0)

    def blur(self, m, s):
        return cv2.GaussianBlur(m, (0, 0), max(0.1, s * self.D)) if s > 0 else m

    def finish(self):
        """Shrink to the output size; straight-alpha uint8 RGBA."""
        h, w = self.H // self.ss, self.W // self.ss
        im = cv2.resize(self.img, (w, h), interpolation=cv2.INTER_AREA)
        a = np.clip(im[..., 3:], 0, 1)
        rgb = np.where(a > 1e-4, im[..., :3] / np.maximum(a, 1e-4), 0)
        out = np.dstack((np.clip(rgb, 0, 1), a))
        return (out * 255 + 0.5).astype(np.uint8), (self.ox / self.ss, self.oy / self.ss)


class Toon:
    LINE = 0.045       # outline width (head widths)
    LIMB = 0.062       # stick limbs

    def __init__(self, look):
        self.look = dict(look)
        L = self.look
        self.skin = hexc(L.get('skin', '#fbf6ee'))
        self.hairc = hexc(L.get('hair', '#5b3a22'))
        self.top = hexc(L.get('top_col', '#3f8a4f'))
        self.pants = hexc(L.get('pants', '#2f4a78'))
        self.shoe_col = hexc(L.get('shoes', '#f4f2ee'))
        self.accent = hexc(L.get('shoe_accent', '#3f8a4f'))
        self.adult = L.get('adult', False)

    # ------------------------------------------------ shading
    def shade(self, C, m, col, light, depth=0.11, soft=0.02, rim=True, ao=None):
        """Fill a part, then a cool shadow on the side away from the light and a warm rim on the lit side."""
        C.put(m, col)
        lx, ly = light
        lit = C.shift(m, -lx * depth, -ly * depth)       # the part, moved away from the light
        sh = np.clip(m - C.shift(m, lx * depth, ly * depth), 0, 1)
        sh = C.blur(sh, soft) * m
        dark = col * np.array((0.66, 0.68, 0.8), np.float32)
        C.put(sh, dark, 0.85)
        if rim:
            rm = np.clip(m - C.shift(m, -lx * depth * 0.45, -ly * depth * 0.45), 0, 1)
            rm = C.blur(rm, soft * 0.6) * m
            C.put(rm, np.clip(col * 1.18 + np.array((0.06, 0.05, 0.02), np.float32), 0, 1), 0.55)
        if ao is not None:
            C.put(ao * m, col * np.array((0.6, 0.6, 0.7), np.float32), 0.6)
        del lit

    def outline(self, C, pts, w=None, closed=True, col=INK):
        C.put(C.stroke_mask(pts, w or self.LINE, closed), col)

    def fabric(self, C, m, col, scale=0.012, amount=0.05, seed=1):
        """A faint knit/weave texture inside cloth."""
        rng = np.random.default_rng(seed)
        n = rng.standard_normal((C.H // 3 + 1, C.W // 3 + 1)).astype(np.float32)
        n = cv2.resize(n, (C.W, C.H), interpolation=cv2.INTER_LINEAR)
        n = cv2.GaussianBlur(n, (0, 0), 1.0)
        C.put(m * np.clip(n * amount, 0, 1), col * 0.7)
        C.put(m * np.clip(-n * amount, 0, 1), np.clip(col * 1.25, 0, 1))

    # ------------------------------------------------ parts
    def body_shape(self):
        L = self.look
        top = L.get('top', 'hoodie')
        if top == 'dress':
            return spline([(-0.33, 2.5), (0.33, 2.5), (0.46, 2.2), (0.56, 1.35), (0.62, 1.05), (0, 1.0), (-0.62, 1.05), (-0.56, 1.35), (-0.46, 2.2)])
        w_sh = 0.44 if top in ('hoodie', 'cardigan', 'sweater') else 0.41
        w_hip = 0.48 if top == 'hoodie' else 0.45
        bot = 1.2 if top != 'shirt' else 1.16
        return spline([(-w_sh * 0.62, 2.55), (0.0, 2.58), (w_sh * 0.62, 2.55), (w_sh * 0.95, 2.42), (w_sh + 0.01, 2.12), (w_hip, 1.6),
                       (w_hip * 0.97, bot + 0.1), (w_hip * 0.72, bot), (0.0, bot - 0.02), (-w_hip * 0.72, bot), (-w_hip * 0.97, bot + 0.1),
                       (-w_hip, 1.6), (-w_sh - 0.01, 2.12), (-w_sh * 0.95, 2.42)])

    def draw_body(self, C, light, turn):
        L = self.look
        top = L.get('top', 'hoodie')
        shape = self.body_shape()
        m = C.mask(shape)
        if L.get('skirt') or top == 'dress':
            sk = spline([(-0.43, 1.42), (0.43, 1.42), (0.5, 1.1), (0.58, 0.9), (0.0, 0.86), (-0.58, 0.9), (-0.5, 1.1)])
            skm = C.mask(sk)
            self.shade(C, skm, self.pants, light)
            for x in (-0.3, -0.1, 0.1, 0.3):   # pleats
                C.put(C.stroke_mask(np.array([(x * 0.95, 1.36), (x * 1.3, 0.9)]), 0.018) * skm, self.pants * 0.7)
            self.outline(C, sk)
        elif top == 'shirt':   # trousers showing under the tucked shirt, with a belt
            tr = spline([(-0.45, 1.42), (0.45, 1.42), (0.46, 1.12), (0.0, 1.08), (-0.46, 1.12)])
            trm = C.mask(tr)
            self.shade(C, trm, self.pants, light)
            self.outline(C, tr)
        ao = C.blur(C.mask(ellipse_pts(0.06 * turn, 2.62, 0.42, 0.16)), 0.06)
        self.shade(C, m, self.top, light, ao=ao)
        self.fabric(C, m, self.top, seed=3)
        col = self.top
        if top == 'hoodie':
            # the hood lying around the neck (the head covers its middle), the kangaroo pocket, the ribbed hem, drawstrings
            hood = spline([(-0.4, 2.5), (-0.36, 2.66), (0.0, 2.72), (0.36, 2.66), (0.4, 2.5), (0.2, 2.42), (0.0, 2.44), (-0.2, 2.42)], n=10)
            hdm = C.mask(hood)
            self.shade(C, hdm, col * 0.92, light, depth=0.05)
            C.put(C.stroke_mask(spline([(-0.3, 2.47), (0.0, 2.5), (0.3, 2.47)], closed=False), 0.022) * hdm, col * 0.6)
            self.outline(C, hood, 0.035)
            pk = spline([(-0.27, 1.82), (0.27, 1.82), (0.33, 1.42), (-0.33, 1.42)], n=8)
            pm = C.mask(pk)
            C.put(np.clip(pm - C.shift(pm, 0, -0.025), 0, 1), col * 0.72)
            self.outline(C, pk, 0.028)
            for sx in (-1, 1):
                C.put(C.stroke_mask(np.array([(sx * 0.27, 1.82), (sx * 0.33, 1.42)]), 0.03), col * 0.62)
            hem = spline([(-0.47, 1.33), (0.47, 1.33), (0.465, 1.24), (0.0, 1.19), (-0.465, 1.24)], n=8)
            hm = C.mask(hem) * m
            C.put(hm, col * 0.88)
            for x in np.arange(-0.44, 0.45, 0.045):
                C.put(C.stroke_mask(np.array([(x, 1.32), (x, 1.2)]), 0.012) * hm, col * 0.68)
            C.put(C.stroke_mask(np.array([(-0.47, 1.33), (0.47, 1.33)]), 0.022) * m, col * 0.6)
            for sx in (-1, 1):
                pts = np.array([(sx * 0.07, 2.48), (sx * 0.085, 2.3), (sx * 0.08, 2.12)])
                C.put(C.stroke_mask(spline(pts, closed=False), 0.03), WHITE * 0.95)
                C.put(C.stroke_mask(spline(pts, closed=False), 0.03) - C.stroke_mask(spline(pts, closed=False), 0.016), INK, 0.5)
                C.put(C.mask(ellipse_pts(sx * 0.08, 2.1, 0.025, 0.035)), WHITE)
                self.outline(C, ellipse_pts(sx * 0.08, 2.1, 0.025, 0.035), 0.012)
        elif top == 'shirt':
            C.put(C.stroke_mask(np.array([(0.0, 2.46), (0.0, 1.2)]), 0.02), col * 0.62)
            for y in (2.3, 2.0, 1.7, 1.42):
                C.put(C.mask(ellipse_pts(0.035, y, 0.022, 0.022)), WHITE)
                self.outline(C, ellipse_pts(0.035, y, 0.022, 0.022), 0.01)
            pk = np.array([(0.16, 2.2), (0.32, 2.2), (0.31, 2.0), (0.17, 2.0), (0.16, 2.2)])
            self.outline(C, pk, 0.02, closed=False, col=col * 0.55)
            for sx in (-1, 1):   # the collar
                cl = np.array([(0.0, 2.5), (sx * 0.2, 2.56), (sx * 0.2, 2.36), (sx * 0.04, 2.3)])
                cm = C.mask(spline(cl, n=6))
                C.put(cm, np.clip(col * 1.22, 0, 1))
                self.outline(C, spline(cl, n=6), 0.025)
            C.put(C.mask(np.array([(-0.46, 1.36), (0.46, 1.36), (0.46, 1.27), (-0.46, 1.27)])), hexc(self.look.get('belt', '#2b211c')))
            C.put(C.mask(np.array([(-0.06, 1.38), (0.06, 1.38), (0.06, 1.25), (-0.06, 1.25)])), hexc('#c9a24e'))
        elif top in ('cardigan', 'sweater'):
            if top == 'cardigan':
                # an open cardigan over a light shirt: the V shows the shirt, a button line
                v = np.array([(-0.2, 2.55), (0.2, 2.55), (0.04, 1.7), (-0.04, 1.7)])
                vm = C.mask(spline(v, n=6))
                self.shade(C, vm, hexc(self.look.get('shirt', '#f3efe6')), light, rim=False)
                self.outline(C, spline(v, n=6), 0.025)
                for y in (1.62, 1.45, 1.3):
                    C.put(C.mask(ellipse_pts(0.0, y, 0.022, 0.022)), np.clip(col * 1.4, 0, 1))
                    self.outline(C, ellipse_pts(0.0, y, 0.022, 0.022), 0.01)
                C.put(C.stroke_mask(np.array([(0.0, 1.7), (0.0, 1.2)]), 0.018), col * 0.62)
            else:
                nb = ellipse_pts(0.0, 2.52, 0.2, 0.09, 48, math.pi, 2 * math.pi)
                C.put(C.stroke_mask(nb, 0.05), col * 0.82)
                for y in (2.05, 1.95):   # two stripes across the chest
                    st = spline([(-0.44, y), (0.0, y - 0.015), (0.44, y)], closed=False)
                    C.put(C.stroke_mask(st, 0.045) * m, np.clip(col * 1.35, 0, 1))
            hem = spline([(-0.45, 1.3), (0.45, 1.3), (0.45, 1.23), (0.0, 1.19), (-0.45, 1.23)], n=8)
            hm = C.mask(hem) * m
            C.put(hm, col * 0.85)
            for x in np.arange(-0.42, 0.43, 0.045):
                C.put(C.stroke_mask(np.array([(x, 1.29), (x, 1.2)]), 0.012) * hm, col * 0.65)
        self.outline(C, shape)

    def draw_head(self, C, light, turn, tilt, face):
        L = self.look
        R = 0.5
        hc = np.array((0.0, 3.03))
        hp = ellipse_pts(hc[0], hc[1], R, R * 0.98, 96)
        if tilt:
            hp = _rot(hp, hc, tilt)
        hm = C.mask(hp)
        if L.get('hair_style') in ('long', 'bob', 'ponytail'):
            self.hair_back(C, hc, R, light, turn)
        self.shade(C, hm, self.skin, light, depth=0.09, soft=0.03)
        # ears
        for sx in (-1, 1):
            ex = hc[0] + sx * R * 0.98 - turn * 0.05
            em = C.mask(ellipse_pts(ex, hc[1] - 0.04, 0.07, 0.1))
            C.put(np.clip(em - hm, 0, 1), self.skin * 0.9)
            self.outline(C, ellipse_pts(ex, hc[1] - 0.04, 0.07, 0.1, 48, (-0.5 if sx > 0 else math.pi - 1.5) * 1.0,
                                        (1.6 if sx > 0 else math.pi + 0.5)), 0.03, closed=False)
        self.outline(C, hp)
        fc = hc + np.array((turn * 0.14 * R, -0.02))
        self.draw_face(C, fc, R, face, turn)
        self.hair_front(C, hc, R, light, turn, hm)
        if L.get('glasses'):
            for sx in (-1, 1):
                g = ellipse_pts(fc[0] + sx * 0.14, fc[1] + 0.03, 0.12, 0.1, 48)
                C.put(C.mask(g), np.array((0.85, 0.92, 0.95), np.float32), 0.25)
                self.outline(C, g, 0.03)
            self.outline(C, spline([(fc[0] - 0.03, fc[1] + 0.05), (fc[0], fc[1] + 0.07), (fc[0] + 0.03, fc[1] + 0.05)], closed=False), 0.025,
                         closed=False)

    def hair_back(self, C, hc, R, light, turn):
        st = self.look.get('hair_style')
        if st == 'bob':
            pts = spline([(-1.12 * R, 0.1 * R), (-1.08 * R, -0.55 * R), (-0.8 * R, -0.75 * R), (0.8 * R, -0.75 * R), (1.08 * R, -0.55 * R),
                          (1.12 * R, 0.1 * R), (0, 1.1 * R)])
        elif st == 'long':
            pts = spline([(-1.1 * R, 0.1 * R), (-1.05 * R, -1.5 * R), (1.05 * R, -1.5 * R), (1.1 * R, 0.1 * R), (0, 1.1 * R)])
        else:   # ponytail
            pts = spline([(0.55 * R, 0.6 * R), (1.2 * R, 0.45 * R), (1.35 * R, -0.3 * R), (1.15 * R, -0.95 * R), (0.95 * R, -0.4 * R), (0.7 * R, 0.2 * R)])
        pts = pts + hc
        m = C.mask(pts)
        self.shade(C, m, self.hairc, light, depth=0.07)
        self.outline(C, pts)

    def hair_front(self, C, hc, R, light, turn, hm):
        st = self.look.get('hair_style', 'swept')
        hcol = self.hairc
        if st == 'bald':
            return
        if st == 'swept':
            # a cap over the top, the fringe sweeping across the forehead to one side in three soft locks
            pts = [(-1.0, 0.05), (-1.04, 0.45), (-0.8, 0.86), (-0.3, 1.07), (0.25, 1.08), (0.72, 0.9), (1.0, 0.5), (1.03, 0.12), (0.86, 0.22),
                   (0.72, 0.42), (0.5, 0.36), (0.38, 0.5), (0.1, 0.4), (-0.05, 0.52), (-0.35, 0.42), (-0.55, 0.52), (-0.8, 0.3)]
        elif st == 'short':
            pts = [(-1.0, 0.18), (-0.98, 0.55), (-0.7, 0.92), (0.0, 1.06), (0.7, 0.92), (0.98, 0.55), (1.0, 0.18), (0.8, 0.5), (0.4, 0.62),
                   (0.0, 0.6), (-0.4, 0.62), (-0.8, 0.5)]
        elif st in ('bun', 'ponytail'):
            pts = [(-1.0, 0.12), (-0.98, 0.55), (-0.66, 0.94), (0.0, 1.06), (0.66, 0.94), (0.98, 0.55), (1.0, 0.12), (0.85, 0.4), (0.5, 0.62),
                   (0.06, 0.66), (0.0, 0.58), (-0.06, 0.66), (-0.5, 0.62), (-0.85, 0.4)]
        else:   # bob: rounded bangs
            pts = [(-1.08, 0.1), (-1.02, 0.6), (-0.66, 0.98), (0.0, 1.1), (0.66, 0.98), (1.02, 0.6), (1.08, 0.1), (0.85, 0.32), (0.55, 0.36),
                   (0.2, 0.33), (-0.2, 0.33), (-0.55, 0.36), (-0.85, 0.32)]
        P = spline([(hc[0] + x * R, hc[1] + y * R) for x, y in pts], n=10)
        m = C.mask(P)
        if st == 'bun':
            bun = ellipse_pts(hc[0], hc[1] + 1.12 * R, 0.36 * R, 0.3 * R, 64)
            bm = C.mask(bun)
            self.shade(C, bm, hcol, light, depth=0.06)
            for k in range(5):   # coils
                C.put(C.stroke_mask(ellipse_pts(hc[0], hc[1] + 1.12 * R, (0.08 + 0.05 * k) * R, (0.06 + 0.045 * k) * R, 40, 0.3, 2.6), 0.014) * bm,
                      hcol * 0.6)
            self.outline(C, bun)
            C.put(C.mask(np.array([(hc[0] - 0.16 * R, hc[1] + 0.86 * R), (hc[0] + 0.16 * R, hc[1] + 0.86 * R), (hc[0] + 0.14 * R, hc[1] + 0.95 * R),
                                   (hc[0] - 0.14 * R, hc[1] + 0.95 * R)])), hexc('#d6455a'))
        self.shade(C, m, hcol, light, depth=0.06)
        # strands and a highlight band
        for k, (a0, a1) in enumerate(((-0.75, 0.05), (-0.35, 0.45), (0.05, 0.75))):
            st_pts = spline([(hc[0] + (a0 + 0.1) * R, hc[1] + 0.98 * R), (hc[0] + (a0 + a1) / 2 * R, hc[1] + 0.82 * R), (hc[0] + a1 * R, hc[1] + 0.55 * R)],
                            closed=False)
            C.put(C.stroke_mask(st_pts, 0.016) * m, hcol * 0.62)
        hl = spline([(hc[0] - 0.62 * R, hc[1] + 0.78 * R), (hc[0] - 0.2 * R, hc[1] + 0.95 * R), (hc[0] + 0.25 * R, hc[1] + 0.93 * R)], closed=False)
        C.put(C.blur(C.stroke_mask(hl, 0.05), 0.012) * m, np.clip(hcol * 1.7 + 0.08, 0, 1), 0.55)
        self.outline(C, P)

    def draw_face(self, C, fc, R, face, turn):
        eyes = face.get('eyes', 'dot')
        brow_raise, brow_mood = face.get('brows', (0.0, 0.0))
        look = face.get('look', (0.0, 0.0))
        ex = 0.2
        ey = fc[1] + 0.03
        # eyes
        for sx in (-1, 1):
            c = np.array((fc[0] + sx * ex, ey))
            if eyes == 'dot':
                C.put(C.mask(ellipse_pts(c[0] + look[0] * 0.02, c[1] + look[1] * 0.02, 0.048, 0.07)), INK)
                C.put(C.mask(ellipse_pts(c[0] - 0.012, c[1] + 0.025, 0.013, 0.013)), WHITE, 0.9)
            elif eyes == 'wide':
                C.put(C.mask(ellipse_pts(c[0], c[1] + 0.01, 0.1, 0.12)), WHITE)
                self.outline(C, ellipse_pts(c[0], c[1] + 0.01, 0.1, 0.12), 0.024)
                C.put(C.mask(ellipse_pts(c[0] + look[0] * 0.035, c[1] + look[1] * 0.035, 0.028, 0.032)), INK)
            elif eyes == 'happy':
                arc = ellipse_pts(c[0], c[1] - 0.03, 0.065, 0.06, 24, 0.15, math.pi - 0.15)
                C.put(C.stroke_mask(arc, 0.032), INK)
            elif eyes == 'closed':
                arc = ellipse_pts(c[0], c[1] + 0.03, 0.065, 0.03, 24, math.pi + 0.2, 2 * math.pi - 0.2)
                C.put(C.stroke_mask(arc, 0.03), INK)
            elif eyes == 'half':
                C.put(C.mask(ellipse_pts(c[0], c[1] - 0.01, 0.05, 0.05)), INK)
                C.put(C.stroke_mask(np.array([(c[0] - 0.075, c[1] + 0.025), (c[0] + 0.075, c[1] + 0.025)]), 0.03), INK)
            if self.look.get('lashes') and eyes in ('dot', 'wide', 'half'):
                ox = sx * (0.06 if eyes != 'wide' else 0.1)
                C.put(C.stroke_mask(np.array([(c[0] + ox, c[1] + 0.04), (c[0] + ox + sx * 0.035, c[1] + 0.065)]), 0.018), INK)
            # brows: thick, tapered; mood > 0 sad (inner ends up), < 0 angry (inner ends down)
            by = ey + 0.17 + brow_raise * 0.06
            inner, outer = c[0] - sx * 0.07, c[0] + sx * 0.08
            ang = brow_mood * 0.07
            bp = spline([(inner, by + ang), ((inner + outer) / 2, by + 0.02 + ang * 0.3), (outer, by - ang * 0.6)], closed=False, n=8)
            for k, w in enumerate((0.05, 0.042)):
                C.put(C.stroke_mask(bp, w), INK)
        # mouth
        self.draw_mouth(C, fc + np.array((0.0, -0.19)), face.get('mouth', 'smile'))
        if face.get('blush'):
            for sx in (-1, 1):
                C.put(C.blur(C.mask(ellipse_pts(fc[0] + sx * 0.3, fc[1] - 0.1, 0.07, 0.04)), 0.02), hexc('#ff8a8a'), 0.45)
        if face.get('sweat'):
            d = spline([(fc[0] + 0.42, fc[1] + 0.32), (fc[0] + 0.46, fc[1] + 0.2), (fc[0] + 0.42, fc[1] + 0.15), (fc[0] + 0.38, fc[1] + 0.2)], n=8)
            C.put(C.mask(d), hexc('#8fd3f5'))
            self.outline(C, d, 0.015)

    def draw_mouth(self, C, c, kind):
        x, y = c
        if kind in ('smile', 'flat', 'frown', 'smirk'):
            pts = {'smile': [(-0.12, 0.03), (0.0, -0.035), (0.12, 0.03)], 'flat': [(-0.08, 0.0), (0.08, 0.0)],
                   'frown': [(-0.1, -0.03), (0.0, 0.02), (0.1, -0.03)], 'smirk': [(-0.08, 0.0), (0.04, -0.01), (0.12, 0.05)]}[kind]
            C.put(C.stroke_mask(spline([(x + a, y + b) for a, b in pts], closed=False, n=10), 0.036), INK)
            return
        shapes = {
            'grin': ([(-0.16, 0.04), (0.0, 0.02), (0.16, 0.04)], [(0.16, 0.04), (0.08, -0.1), (0.0, -0.13), (-0.08, -0.1), (-0.16, 0.04)], 0.05, 0.5),
            'open': ([(-0.08, 0.02), (0.0, 0.035), (0.08, 0.02)], [(0.08, 0.02), (0.0, -0.08), (-0.08, 0.02)], 0.02, 0.5),
            'shock': ([(-0.07, 0.04), (0.0, 0.08), (0.07, 0.04)], [(0.07, 0.04), (0.06, -0.08), (0.0, -0.13), (-0.06, -0.08), (-0.07, 0.04)], 0.0, 0.6),
            'yell': ([(-0.15, 0.06), (0.0, 0.08), (0.15, 0.06)], [(0.15, 0.06), (0.1, -0.12), (0.0, -0.16), (-0.1, -0.12), (-0.15, 0.06)], 0.04, 0.6),
            'teeth': ([(-0.15, 0.03), (0.0, 0.03), (0.15, 0.03)], [(0.15, 0.03), (0.0, -0.06), (-0.15, 0.03)], 1.0, 0.0),
            'oh': ([(-0.04, 0.0), (0.0, 0.03), (0.04, 0.0)], [(0.04, 0.0), (0.0, -0.05), (-0.04, 0.0)], 0.0, 0.0),
        }
        top, bot, teeth, tongue = shapes.get(kind, shapes['open'])
        P = spline([(x + a, y + b) for a, b in top] + [(x + a, y + b) for a, b in bot[1:-1]], n=8)
        m = C.mask(P)
        C.put(m, MOUTH_IN)
        if tongue:
            C.put(C.mask(ellipse_pts(x, y + min(b for _, b in bot) + 0.02, 0.08, 0.05)) * m, TONGUE)
        if teeth:
            band = np.array([(x - 0.3, y + 0.2), (x + 0.3, y + 0.2), (x + 0.3, y + 0.03 - 0.05 * teeth), (x - 0.3, y + 0.03 - 0.05 * teeth)])
            C.put(C.mask(band) * m, WHITE)
            if kind == 'teeth':
                for k in range(-3, 4):
                    C.put(C.stroke_mask(np.array([(x + k * 0.04, y + 0.03), (x + k * 0.04, y - 0.06)]), 0.01) * m, INK, 0.6)
        self.outline(C, P, 0.032)

    def hand(self, C, wrist, direction, kind, light, side):
        d = np.asarray(direction, float)
        d = d / (np.linalg.norm(d) + 1e-9)
        n = np.array((-d[1], d[0])) * side
        col = self.skin
        c = np.asarray(wrist) + d * 0.075
        parts = [ellipse_pts(c[0], c[1], 0.085, 0.085, 40)]
        if kind == 'open':
            for k, a in enumerate((-0.6, -0.2, 0.2, 0.6)):
                v = d * math.cos(a) + n * math.sin(a) * 0.9
                parts.append(capsule(c + v * 0.05, c + v * 0.15, 0.028))
            parts.append(capsule(c + n * 0.05, c + n * 0.13 - d * 0.03, 0.03))
        elif kind == 'point':
            parts.append(capsule(c + d * 0.04, c + d * 0.17, 0.026))
            parts.append(capsule(c + n * 0.05, c + n * 0.1 + d * 0.03, 0.028))
        elif kind == 'thumb':
            parts.append(capsule(c + n * 0.03, c + n * 0.06 + np.array((0, 0.12)), 0.03))
        else:   # relaxed / fist: a mitten with a thumb
            parts.append(capsule(c + n * 0.04, c + n * 0.09 + d * 0.04, 0.03))
        m = np.zeros((C.H, C.W), np.float32)
        for p in parts:
            m = np.maximum(m, C.mask(p))
        self.shade(C, m, col, light, depth=0.03, rim=False)
        cnt, _ = cv2.findContours((m > 0.5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for cc in cnt:
            q = cc[:, 0, :].astype(np.float64)
            pts = np.stack(((q[:, 0] - C.ox) / C.D, (C.oy - q[:, 1]) / C.D), 1)
            self.outline(C, pts, 0.03)

    def shoe(self, C, ankle, toe_dir, light):
        x, y = ankle
        s = toe_dir
        sh = spline([(x - s * 0.1, y + 0.07), (x + s * 0.05, y + 0.1), (x + s * 0.24, y + 0.05), (x + s * 0.3, y - 0.02), (x + s * 0.27, y - 0.07),
                     (x - s * 0.14, y - 0.07), (x - s * 0.16, y + 0.0)], n=10)
        m = C.mask(sh)
        self.shade(C, m, self.shoe_col, light, depth=0.03)
        sole = np.array([(x - s * 0.17, y - 0.035), (x + s * 0.3, y - 0.035), (x + s * 0.3, y - 0.08), (x - s * 0.17, y - 0.08)])
        C.put(C.mask(sole) * m, WHITE if self.shoe_col.mean() < 0.6 else hexc('#d9d4cc'))
        C.put(C.stroke_mask(spline([(x - s * 0.08, y + 0.0), (x + s * 0.08, y + 0.02), (x + s * 0.2, y - 0.01)], closed=False), 0.03) * m, self.accent)
        for k in range(3):
            C.put(C.stroke_mask(np.array([(x + s * (0.0 + k * 0.05), y + 0.075 - k * 0.012), (x + s * (0.03 + k * 0.05), y + 0.05 - k * 0.012)]),
                                0.014), WHITE if self.shoe_col.mean() < 0.6 else INK, 0.8)
        self.outline(C, sh, 0.035)

    def limb(self, C, pts):
        C.put(C.stroke_mask(spline(pts, closed=False, n=8), self.LIMB), INK)

    # ------------------------------------------------ the whole character
    def render(self, pose=None, face=None, D=240, light=(-0.6, 0.75), ss=2):
        pose = pose or {}
        face = face or {}
        turn = pose.get('turn', 0.25)
        C = Canvas(D, ss=ss)
        lx, ly = light
        ln = math.hypot(lx, ly)
        light = (lx / ln, ly / ln)
        sit = pose.get('legs') == 'sit'
        dz = -0.42 if sit else 0.0      # sitting lowers the body

        def lift(p):
            return (p[0], p[1] + dz)
        sh_l, sh_r = (-0.4, 2.36 + dz), (0.4, 2.36 + dz)
        hip_l, hip_r = (-0.19, 1.3 + dz), (0.19, 1.3 + dz)
        arms = {'l': _arm(pose.get('arm_l', 'down'), -1), 'r': _arm(pose.get('arm_r', 'down'), 1)}
        legs = _legs(pose.get('legs', 'stand'), turn)
        # back limbs first (arms marked 'back'), then the body
        for side, (sh, (el, wr, front, hk)) in (('l', (sh_l, arms['l'])), ('r', (sh_r, arms['r']))):
            if not front:
                self.limb(C, [sh, (sh[0] + el[0], sh[1] + el[1]), (sh[0] + wr[0], sh[1] + wr[1])])
        for (hip, (kn, an, toe)) in ((hip_l, legs[0]), (hip_r, legs[1])):
            k = (hip[0] + kn[0], hip[1] + kn[1])
            a = (hip[0] + an[0], an[1] if not sit else hip[1] + an[1])
            self.limb(C, [hip, k, a])
            self.shoe(C, a, toe, light)
        # body (shifted for sitting)
        if dz:
            C2 = Canvas(D, ss=ss)
            C2.ox, C2.oy = C.ox, C.oy - dz * C.D
            self.draw_body(C2, light, turn)
            a = C2.img[..., 3:]
            C.img = C.img * (1 - a) + C2.img
        else:
            self.draw_body(C, light, turn)
        # front arms and hands
        for side, (sh, (el, wr, front, hk)) in (('l', (sh_l, arms['l'])), ('r', (sh_r, arms['r']))):
            if front:
                self.limb(C, [sh, (sh[0] + el[0], sh[1] + el[1]), (sh[0] + wr[0], sh[1] + wr[1])])
            w = np.array((sh[0] + wr[0], sh[1] + wr[1]))
            e = np.array((sh[0] + el[0], sh[1] + el[1]))
            kind = pose.get('hand_' + side, hk)
            self.hand(C, w, w - e, kind, light, -1 if side == 'l' else 1)
        # the head (moved down when sitting)
        if dz:
            C2 = Canvas(D, ss=ss)
            C2.ox, C2.oy = C.ox, C.oy - dz * C.D
            self.draw_head(C2, light, turn, pose.get('tilt', 0.0), face)
            a = C2.img[..., 3:]
            C.img = C.img * (1 - a) + C2.img
        else:
            self.draw_head(C, light, turn, pose.get('tilt', 0.0), face)
        return C.finish()


def _rot(pts, c, deg):
    a = math.radians(deg)
    R = np.array(((math.cos(a), -math.sin(a)), (math.sin(a), math.cos(a))))
    return (np.asarray(pts) - c) @ R.T + c


# arm presets: (elbow offset, wrist offset) from the shoulder, in head units, for the character's left arm (side -1:
# screen left); the right arm mirrors. front: drawn over the body. The last value is the default hand.
ARMS = {
    'down': ((-0.08, -0.45), (-0.12, -0.9), False, 'relaxed'),
    'hip': ((-0.3, -0.32), (-0.1, -0.68), False, 'fist'),
    'wave': ((-0.42, -0.05), (-0.5, 0.42), False, 'open'),
    'up': ((-0.1, 0.45), (-0.12, 0.92), False, 'open'),
    'point': ((-0.42, -0.08), (-0.86, 0.0), False, 'point'),
    'point_up': ((-0.4, 0.1), (-0.55, 0.52), False, 'point'),
    'shrug': ((-0.38, -0.3), (-0.62, -0.02), False, 'open'),
    'hold': ((-0.2, -0.4), (0.1, -0.52), True, 'fist'),
    'think': ((-0.15, -0.42), (0.12, 0.08), True, 'fist'),
    'cross': ((0.05, -0.42), (0.52, -0.3), True, 'fist'),
    'swing_f': ((-0.02, -0.45), (0.1, -0.86), True, 'relaxed'),
    'swing_b': ((-0.14, -0.43), (-0.3, -0.83), False, 'relaxed'),
    'desk': ((-0.12, -0.38), (0.12, -0.55), True, 'relaxed'),
}


def _arm(spec, side):
    if isinstance(spec, str):
        el, wr, front, hk = ARMS[spec]
    else:
        el, wr, front, hk = spec
    m = -side   # presets are written for the screen-left arm
    return (el[0] * m, el[1]), (wr[0] * m, wr[1]), front, hk


def _legs(spec, turn):
    s = 1 if turn >= 0 else -1
    if spec == 'walk':
        return [((-0.08, -0.6), (-0.22, 0.08), s), ((0.12, -0.58), (0.28, 0.1), s)]
    if spec == 'run':
        return [((0.25, -0.45), (0.05, 0.3), s), ((-0.2, -0.55), (-0.45, 0.25), s)]
    if spec == 'sit':
        return [((s * 0.42, 0.0), (s * 0.4, -0.55), s), ((s * 0.42, -0.02), (s * 0.42, -0.57), s)]
    return [((-0.01, -0.62), (-0.03, 0.08), -1 if turn < 0.1 and turn > -0.1 else s), ((0.01, -0.62), (0.03, 0.08), 1 if -0.1 < turn < 0.1 else s)]
