"""A painted emu for the painted-stickman videos (projects/emu-war), animated the same way as lib/cast.py's people.

The shaggy body and the neck-with-head (one sprite per face, plus blinks) are painted once with lib/handpaint.py.
Every frame the body bobs and tilts, the neck swings from its base on the chest, and the long legs (the ankle bends
backward, three toes in front) are drawn fresh in ink, so standing, running and pecking stay smooth. Sizes come from
E, the body's length: an emu stands about 2.4 E tall from its feet to the top of its head. The faces are RicksClips
style cartoon eyes on a side-on head: "neutral", "smug", "shock", "angry", "happy" and "munch" (beak open).
"""
import math

import numpy as np

import cast
import handpaint as hp
import paintman as pm

INK = np.asarray(pm.INK, np.float32)
FEATHER, FEATHER_D, FEATHER_L = hp.rgb('#5e4b39'), hp.rgb('#2c241d'), hp.rgb('#98805f')
SKIN, SKIN_D, SKIN_L = hp.rgb('#93a8be'), hp.rgb('#5f7389'), hp.rgb('#c8d6e4')
BEAK, BEAK_D = hp.rgb('#585560'), hp.rgb('#2e2c34')
LEG = np.asarray(hp.rgb('#77706a'), np.float32)
FACES = ("neutral", "smug", "shock", "angry", "happy", "munch")
OPEN_EYES = {"neutral", "smug", "shock", "angry", "munch"}


def _shaggy(cx, cy, rx, ry, rot, E, seed):
    """A feathery outline: an ellipse whose lower half breaks into hanging tufts."""
    rng = np.random.default_rng(seed)
    pts = []
    n = 72
    for k in range(n):
        a = 2 * math.pi * k / n
        r = 1.0
        if math.sin(a) > -0.15:   # the lower half and the rump hang in ragged tufts
            r += (0.07 if k % 2 == 0 else -0.03) + rng.uniform(-0.02, 0.02)
        x, y = rx * r * math.cos(a), ry * r * math.sin(a) + (0.06 * E * max(0.0, math.sin(a)) * (k % 2 == 0))
        c, s = math.cos(rot), math.sin(rot)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return np.array(pts)


def _body(L, C, E, seed=1):
    cx, cy = C
    poly = _shaggy(cx, cy, 0.62 * E, 0.42 * E, math.radians(-8), E, seed)
    hp.paint(L, poly, FEATHER, FEATHER_D, FEATHER_L, shade_amt=0.22, light_amt=0.08, tex=0.05, form=0.25, brush=0.6,
             brush_radial=(cx + 0.45 * E, cy - 0.35 * E), brush_size=0.2 * E)
    rng = np.random.default_rng(seed + 7)
    import cv2  # noqa: E402  (local: only needed for the clip mask)
    clip = np.zeros((L.cv.H, L.cv.W), np.float32)
    cv2.fillPoly(clip, [np.round(poly * hp.SS * 16).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 4)
    for _ in range(70):   # long hair-like feathers falling back and down from the shoulders
        x, y = cx + rng.uniform(-0.5, 0.45) * E, cy + rng.uniform(-0.35, 0.25) * E
        ln = rng.uniform(0.12, 0.26) * E
        bend = rng.uniform(-0.6, -0.2)
        p = [(x, y), (x - 0.25 * ln, y + 0.5 * ln), (x - 0.45 * ln + bend * 0.1 * E, y + ln)]
        hp.stroke(L, hp.quad(*p, 10), rng.uniform(0.01, 0.018) * E, FEATHER_D if rng.random() < 0.6 else FEATHER_L, taper=0.45,
                  opacity=rng.uniform(0.5, 0.85), clip=clip)
    hp.stroke(L, poly, 0.04 * E, pm.INK, closed=True, var=0.06)


def _neck_head(L, B, E, face):
    """The neck rising from its base B (on the chest) to the head, with the beak pointing right."""
    bx, by = B
    path = [(bx, by), (bx + 0.03 * E, by - 0.36 * E), (bx + 0.15 * E, by - 0.64 * E), (bx + 0.13 * E, by - 0.86 * E)]
    neck = pm.tube(path, 0.24 * E, 0.11 * E, cap0=False, cap1=True)
    hp.paint(L, neck, SKIN, SKIN_D, SKIN_L, shade_amt=0.18, light_amt=0.08, tex=0.03, form=0.2, brush=0.25)
    import cv2  # noqa: E402
    clip = np.zeros((L.cv.H, L.cv.W), np.float32)
    cv2.fillPoly(clip, [np.round(neck * hp.SS * 16).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 4)
    # The lower neck is feathered: its top edge breaks into a ragged fringe of dark tufts over the blue skin
    top = [(bx + 0.25 * E - k * 0.045 * E, by - 0.3 * E - (0.07 * E if k % 2 else 0.0) + 0.012 * E * k) for k in range(11)]
    low = np.array([(bx - 0.25 * E, by + 0.1 * E), (bx + 0.3 * E, by + 0.1 * E)] + top)
    hp.paint(L, low, FEATHER, FEATHER_D, shade_amt=0.15, tex=0.04, brush=0.5, brush_dir=math.pi / 2, clip=clip)
    rng = np.random.default_rng(3)
    for _ in range(26):   # wispy dark feathers on the neck
        t = rng.uniform(0.1, 0.85)
        p = np.array(hp.catmull(path, closed=False, n=10)[int(t * 29)])
        dx = rng.uniform(-0.06, 0.06) * E
        hp.stroke(L, [p + (dx, 0), p + (dx - 0.05 * E, 0.07 * E)], 0.012 * E, FEATHER_D, taper=0.4, opacity=0.7, clip=clip)
    hp.stroke(L, neck, 0.035 * E, pm.INK, closed=True, var=0.05)
    hx, hy = bx + 0.17 * E, by - 0.93 * E
    head = hp.ellipse(hx, hy, 0.15 * E, 0.12 * E, 40)
    hp.paint(L, head, SKIN, SKIN_D, SKIN_L, shade_amt=0.15, light_amt=0.1, tex=0.02, form=0.2, brush=0.0)
    crown = np.vstack((hp.ellipse(hx - 0.02 * E, hy - 0.02 * E, 0.14 * E, 0.1 * E, 24, math.pi * 1.05, math.pi * 1.95),
                       [(hx + 0.1 * E, hy - 0.04 * E), (hx - 0.12 * E, hy + 0.0 * E)]))
    hp.paint(L, crown, FEATHER_D, light=FEATHER, light_amt=0.15, tex=0.03, brush=0.4, brush_dir=0.2)
    # The beak: broad and flat, slightly open for munching or shock
    gape = {"munch": 0.05, "shock": 0.04}.get(face, 0.0) * E
    bx0, by0 = hx + 0.1 * E, hy + 0.01 * E
    upper = np.array([(bx0, by0 - 0.045 * E), (bx0 + 0.2 * E, by0 - 0.005 * E), (bx0 + 0.21 * E, by0 + 0.02 * E), (bx0, by0 + 0.02 * E)])
    lower = np.array([(bx0, by0 + 0.02 * E), (bx0 + 0.19 * E, by0 + 0.03 * E + gape), (bx0 + 0.17 * E, by0 + 0.06 * E + gape),
                      (bx0, by0 + 0.06 * E)])
    if gape:
        hp.paint(L, np.array([(bx0, by0 + 0.02 * E), (bx0 + 0.18 * E, by0 + 0.02 * E), (bx0 + 0.18 * E, by0 + 0.03 * E + gape),
                              (bx0, by0 + 0.05 * E)]), hp.rgb('#5b2727'), tex=0.0, brush=0.0)
    hp.paint(L, lower, BEAK, BEAK_D, shade_amt=0.15, tex=0.0, brush=0.0, ink=pm.INK, ink_w=0.018 * E)
    hp.paint(L, upper, BEAK, BEAK_D, hp.rgb('#8a8794'), shade_amt=0.1, light_amt=0.2, tex=0.0, brush=0.0, ink=pm.INK, ink_w=0.02 * E)
    if face == "smug":   # a little satisfied curl at the corner of the beak
        hp.stroke(L, hp.quad((bx0 + 0.005 * E, by0 + 0.035 * E), (bx0 - 0.02 * E, by0 + 0.03 * E), (bx0 - 0.03 * E, by0 + 0.0 * E)),
                  0.016 * E, pm.INK)
    hp.stroke(L, head, 0.035 * E, pm.INK, closed=True, var=0.05)
    # The eye (big and cartoony) and the brow
    ex, ey = hx + 0.03 * E, hy - 0.01 * E
    blink = face.endswith("_blink")
    f = face[:-6] if blink else face
    sclera = hp.rgb('#fbf8f2')
    if f == "happy" or blink:
        hp.stroke(L, hp.quad((ex - 0.045 * E, ey + 0.01 * E), (ex, ey - (0.03 if f == "happy" else -0.01) * E), (ex + 0.045 * E, ey + 0.01 * E), 12),
                  0.018 * E, pm.INK)
    elif f == "shock":
        hp.paint(L, hp.ellipse(ex, ey, 0.065 * E, 0.065 * E, 24), sclera, tex=0.0, form=0.0, brush=0.0, ink=pm.INK, ink_w=0.014 * E)
        hp.paint(L, hp.ellipse(ex + 0.01 * E, ey, 0.016 * E, 0.016 * E, 12), pm.INK, tex=0.0, form=0.0, brush=0.0)
    elif f == "smug":   # half-closed: only the lower half of the eye shows under a heavy lid line
        half = np.vstack((hp.ellipse(ex, ey, 0.052 * E, 0.05 * E, 20, 0.0, math.pi), [(ex - 0.052 * E, ey)]))
        hp.paint(L, half, sclera, tex=0.0, form=0.0, brush=0.0)
        hp.paint(L, hp.ellipse(ex + 0.016 * E, ey + 0.022 * E, 0.02 * E, 0.02 * E, 12), pm.INK, tex=0.0, form=0.0, brush=0.0)
        hp.stroke(L, half, 0.012 * E, pm.INK, closed=True)
        hp.stroke(L, [(ex - 0.064 * E, ey - 0.004 * E), (ex + 0.064 * E, ey + 0.004 * E)], 0.022 * E, pm.INK)
    else:   # neutral, angry, munch: a dot eye with a glint
        hp.paint(L, hp.ellipse(ex, ey, 0.05 * E, 0.05 * E, 24), sclera, tex=0.0, form=0.0, brush=0.0, ink=pm.INK, ink_w=0.012 * E)
        hp.paint(L, hp.ellipse(ex + 0.012 * E, ey + 0.004 * E, 0.026 * E, 0.03 * E, 16), pm.INK, tex=0.0, form=0.0, brush=0.0)
        hp.paint(L, hp.ellipse(ex + 0.004 * E, ey - 0.01 * E, 0.008 * E, 0.008 * E, 8), sclera, tex=0.0, form=0.0, brush=0.0)
    if f == "angry":
        hp.stroke(L, [(ex - 0.06 * E, ey - 0.09 * E), (ex + 0.06 * E, ey - 0.05 * E)], 0.02 * E, pm.INK)
    elif f in ("shock", "smug"):
        hp.stroke(L, hp.quad((ex - 0.06 * E, ey - 0.09 * E), (ex, ey - 0.12 * E), (ex + 0.06 * E, ey - 0.09 * E), 10), 0.018 * E, pm.INK)


class Emu:
    """A painted emu, posed per frame. E is the body length in stage pixels."""

    def __init__(self, E, faces=FACES, seed=1, light=(0.55, -0.83)):
        self.E = E
        bw, bh = int(1.5 * E), int(1.25 * E)
        self.body_anchor = np.array((0.75 * E, 0.62 * E))
        self.body = cast.render(bw, bh, lambda L: _body(L, self.body_anchor, E, seed), light, seed)
        nw, nh = int(0.9 * E), int(1.25 * E)
        self.neck_anchor = np.array((0.3 * E, 1.15 * E))
        self.heads = {}
        for f in list(faces) + [f + "_blink" for f in faces if f in OPEN_EYES]:
            self.heads[f] = render_neck(nw, nh, self.neck_anchor, E, f, light, seed)

    def draw(self, F, pose, tint=None):
        """pose keys: hip (where the legs meet the body, stage px), s (+1 facing right, -1 left), ground (y of the
        feet), tilt (body, deg; + leans forward), neck (deg; + swings the head forward and down), face, blink,
        bob (px), run (leg phase in radians, or None to stand), stride (in E), scale. Returns the neck's base, the
        body's centre, the head's centre and the neck's angle (deg), for hats and effects."""
        E = self.E
        s = pose.get("s", 1)
        sc = pose.get("scale", 1.0)
        hip = np.asarray(pose["hip"], float) + (0, pose.get("bob", 0.0))
        ground = pose.get("ground", hip[1] + 0.92 * E * sc)
        tilt = pose.get("tilt", 0.0) * s
        ink = cast.Ink()
        run = pose.get("run")
        for k, off in enumerate((0.0, math.pi)):
            if run is None:
                foot = hip + (s * (0.06 if k == 0 else -0.08) * E * sc, 0)
                foot[1] = ground
                lift = 0.0
            else:
                sw = math.sin(run + off)
                lift = max(0.0, math.cos(run + off)) * 0.22 * E * sc
                foot = np.array((hip[0] + s * pose.get("stride", 0.45) * E * sc * sw, ground - lift))
            top = hip + (s * (0.04 if k == 0 else -0.04) * E * sc, -0.02 * E * sc)
            ankle = (top + foot) / 2 + (-s * 0.16 * E * sc, 0.04 * E * sc)
            col = LEG if k == 0 else LEG * 0.82
            for w, c in ((0.085, INK), (0.055, col)):
                ink.line(hp.catmull([top, ankle, foot], closed=False, n=6), w * E * sc)
                ink.draw(F, color=c, keep=False)
            for a in (-0.35, 0.0, 0.35):   # three toes forward
                d = np.array((s * math.cos(a), math.sin(a) * 0.4)) * 0.16 * E * sc
                ink.line([foot, foot + d], 0.04 * E * sc)
            ink.line([foot, foot + (-s * 0.05 * E * sc, 0.0)], 0.035 * E * sc)
            ink.draw(F, color=INK)
        body_c = hip + (0, -0.28 * E * sc)
        c, sn = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        v = np.array((s * 0.36 * E * sc, -0.14 * E * sc))   # the neck grows out from behind the chest feathers
        base = body_c + (c * v[0] - sn * v[1], sn * v[0] + c * v[1])
        face = pose.get("face", "neutral")
        if pose.get("blink") and face + "_blink" in self.heads:
            face = face + "_blink"
        spr = self.heads.get(face, self.heads["neutral"])
        ang = tilt + s * pose.get("neck", 0.0)
        M = cast.affine(self.neck_anchor, base, ang, s * sc, sc)
        cast.put(F, spr, M, tint=tint)
        cast.put(F, self.body, cast.affine(self.body_anchor, body_c, tilt, s * sc, sc), tint=tint)
        head = M @ np.array((self.neck_anchor[0] + 0.17 * E, self.neck_anchor[1] - 0.93 * E, 1.0))
        return {"base": base, "body": body_c, "head": head, "ang": ang}


def render_neck(w, h, anchor, E, face, light, seed):
    return cast.render(w, h, lambda L: _neck_head(L, anchor, E, face), light, seed)
