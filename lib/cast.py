"""Animated cast for the painted-stickman videos.

Each character's body and heads are painted once with lib/paintman.py (one head sprite per expression, plus blink
versions), then posed every frame: the body sprite sways about the hips, the head rides on the neck with its own
tilt, and the stick arms, hands and legs are drawn fresh in ink with two-bone IK, so motion is smooth (no
re-painting, no line boil). Held props are sprites pinned to a hand.

Everything works in "stage" pixels: the painted set's own resolution. Frames are float RGB in 0..1 and stay
ungraded until `grade` gives the finished frame the same S-curve, saturation and gamma as handpaint.finish.
"""
import math

import cv2
import numpy as np

import handpaint as hp
import paintman as pm

INK = np.asarray(pm.INK, np.float32)
OPEN_EYES = {"neutral", "focused", "wired", "tired", "shock", "blank", "panic", "smug", "derp", "sly", "pout", "grumpy", "whistle", "stare"}


# ---------- painting sprites ----------
def render(w, h, draw, light=(0.55, -0.83), seed=7, brush=0.4):
    """Paints with `draw(L)` on a w x h handpaint canvas; returns premultiplied RGBA (h, w, 4) float32 at 1x."""
    cv = hp.Canvas(int(w), int(h), seed=seed, light=light)
    L = cv.layer(brush=brush)
    draw(L)
    rgb = cv2.resize(L.rgb, (int(w), int(h)), interpolation=cv2.INTER_AREA)
    a = cv2.resize(L.a, (int(w), int(h)), interpolation=cv2.INTER_AREA)
    return np.dstack((rgb, a)).astype(np.float32)


def put(F, rgba, M, opacity=1.0, tint=None):
    """Composites a premultiplied RGBA sprite onto F through the 2x3 affine M (sprite px -> F px)."""
    h, w = rgba.shape[:2]
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float64) @ np.asarray(M, np.float64).T
    x0, y0 = np.floor(corners.min(axis=0)).astype(int) - 2
    x1, y1 = np.ceil(corners.max(axis=0)).astype(int) + 2
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, F.shape[1]), min(y1, F.shape[0])
    if X1 <= X0 or Y1 <= Y0:
        return
    Mr = np.asarray(M, np.float64).copy()
    Mr[:, 2] -= (X0, Y0)
    out = cv2.warpAffine(rgba, Mr, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    rgb, a = out[..., :3], out[..., 3:] * opacity
    if tint is not None:
        rgb = rgb * np.asarray(tint, np.float32)
    if opacity != 1.0:
        rgb = rgb * opacity
    roi = F[Y0:Y1, X0:X1]
    roi *= 1 - a
    roi += rgb


def affine(anchor, pos, ang=0.0, sx=1.0, sy=None):
    """Matrix placing sprite point `anchor` at `pos`, rotated by ang degrees (clockwise) and scaled."""
    sy = sx if sy is None else sy
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    A = np.array([[c * sx, -s * sy], [s * sx, c * sy]])
    t = np.asarray(pos, np.float64) - A @ np.asarray(anchor, np.float64)
    return np.hstack((A, t[:, None]))


class Ink:
    """Collects ink strokes and shapes in F pixels, rasterizes them anti-aliased at 2x and lays them down at once."""

    def __init__(self):
        self.ops = []

    def line(self, pts, width):
        self.ops.append(("line", np.asarray(pts, np.float64), float(width)))

    def poly(self, pts):
        self.ops.append(("poly", np.asarray(pts, np.float64), 0.0))

    def draw(self, F, color=INK, opacity=1.0, below=None, keep=False):
        """Lays the collected ink onto F; `below` keeps only what lies below that y (e.g. arms resting on a desk
        that was composited after them); `keep` holds on to the strokes for another pass."""
        if not self.ops:
            return
        ops = self.ops
        allp = np.vstack([p for _, p, _ in self.ops])
        pad = max(w for _, _, w in self.ops) + 4
        x0, y0 = int(max(0, allp[:, 0].min() - pad)), int(max(0, allp[:, 1].min() - pad))
        x1, y1 = int(min(F.shape[1], allp[:, 0].max() + pad + 1)), int(min(F.shape[0], allp[:, 1].max() + pad + 1))
        if x1 <= x0 or y1 <= y0:
            return
        S = 2
        m = np.zeros(((y1 - y0) * S, (x1 - x0) * S), np.uint8)
        for kind, p, w in self.ops:
            q = np.round((p - (x0, y0)) * S * 8).astype(np.int32).reshape(-1, 1, 2)
            if kind == "poly":
                cv2.fillPoly(m, [q], 255, cv2.LINE_AA, 3)
            else:
                cv2.polylines(m, [q], False, 255, max(1, int(round(w * S))), cv2.LINE_AA, 3)
        a = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255 * opacity
        if below is not None:
            a *= np.clip((np.arange(y0, y1)[:, None, None] - below) / 2.0 + 0.5, 0, 1)
        roi = F[y0:y1, x0:x1]
        roi *= 1 - a
        roi += np.asarray(color, np.float32) * a
        self.ops = ops if keep else []


def hand(ink, wrist, ang, D, kind="open", side=1, scale=0.85):
    """The paintman hand shapes, drawn into an Ink pad. ang: radians along the forearm; side flips the thumb."""
    k = D * scale
    c, s = math.cos(ang), math.sin(ang)

    def tf(x, y):
        return (wrist[0] + (x * c - y * s * side) * k, wrist[1] + (x * s + y * c * side) * k)

    def cap(p, q, r):
        ink.line([tf(*p), tf(*q)], 2 * r * k)

    def oval(cx, cy, rx, ry):
        ink.poly([tf(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 28, endpoint=False)])

    cap((0.0, 0.0), (0.06, 0.0), pm.LIMB_W / 2 / scale)
    if kind == "open":
        oval(0.09, 0.0, 0.085, 0.075)
        for a, ln in ((-0.55, 0.12), (-0.18, 0.15), (0.16, 0.15), (0.5, 0.12)):
            cap((0.15, 0.0), (0.15 + ln * math.cos(a), ln * math.sin(a)), 0.026)
        cap((0.06, -0.06), (0.12, -0.15), 0.028)
    elif kind == "fist":
        oval(0.1, 0.0, 0.095, 0.082)
        for y in (-0.05, 0.0, 0.05):
            cap((0.17, y), (0.19, y), 0.03)
        cap((0.07, -0.07), (0.15, -0.06), 0.028)
    elif kind == "hold":
        oval(0.09, 0.0, 0.085, 0.075)
        for i, y in enumerate((-0.06, -0.02, 0.02, 0.06)):
            cap((0.12, y), (0.21 - 0.012 * abs(i - 1.5), y + 0.004), 0.025)
        cap((0.05, -0.07), (0.15, -0.105), 0.027)
    elif kind == "point":
        oval(0.1, 0.0, 0.09, 0.078)
        cap((0.16, -0.03), (0.33, -0.05), 0.027)
        for y in (0.0, 0.04):
            cap((0.16, y), (0.19, y + 0.01), 0.028)
        cap((0.06, -0.07), (0.13, -0.11), 0.027)
    elif kind == "flat":  # resting flat on a desk, fingers forward
        oval(0.11, 0.0, 0.11, 0.06)
        for y in (-0.045, -0.015, 0.015, 0.045):
            cap((0.18, y), (0.27, y * 1.15), 0.022)
        cap((0.05, -0.05), (0.13, -0.11), 0.024)


# ---------- characters ----------
class Character:
    """A painted cast member: body sprite + one head sprite per face, posed per frame.

    look: {"hat": "hair"/"beanie"/"fedora"/"bowler"/"kepi"/"m1"/"stahl"/"beret"/"flatcap"/None, "hat_col", "hair_col", "top_col",
           "outfit": "hoodie"/"labcoat"/"suit"/"tunic"/"prison"/"vest"/"dress" (with "collar", "sash", "length")/"field" (with
           "collar", "belt", "buckle", "pockets"), "tie",
           "stripes", "apron", "specs", "mustache", "tint",
           "skin" (replaces the cream skin colour)}
    blinks: also paint closed-eye versions of the open-eyed faces (off for background extras that never blink)
    view: "front" (the face, turned by `turn`) or "back" (seen from behind: the back of the head and the outfit's back;
          arms that reach in front of the body are hidden behind it)
    """

    UPPER, LOWER = 0.5, 0.46            # arm bones, in D
    SHOULDER = (0.33, 0.13)             # from the neck, in D
    NECK_TO_HEAD = (0.017, -0.467)      # head centre from the neck, in D

    def __init__(self, D, look, faces, turn=0.55, light=(0.55, -0.83), seed=7, blinks=True, view="front"):
        self.D, self.look, self.turn, self.view = D, look, turn, view
        self.s = 1 if turn >= 0 else -1
        top = look.get("top_col", "#3f6b45")
        tw, th = int(1.2 * D), int({"labcoat": 1.7, "dress": 1.75}.get(look.get("outfit"), 1.42) * D)
        T = (tw / 2, 0.2 * D)
        outfit = look.get("outfit")

        def body(L):
            if view == "back" and outfit == "dress":
                pm.dress(L, T, D, top, collar=look.get("collar", "#f6f3ec"), sash=look.get("sash"), length=look.get("length", 1.32), back=True)
                return
            if view == "back" and outfit in (None, "hoodie"):
                pm.hoodie(L, T, D, top, turn)
                pm.hood_back(L, T, D, top)
                return
            if view == "back" and outfit in ("suit", "tunic", "work", "prison", "field", "vest"):   # the outfit's back
                pm.garment_back(L, T, D, outfit, top)
                if look.get("apron"):
                    pm.apron_back(L, T, D, look.get("apron_col", "#c9a46e"))
                return
            if outfit == "labcoat":
                pm.labcoat(L, T, D)
            elif outfit == "suit":
                pm.suit(L, T, D, top, tie=look.get("tie", "#a8322c"), stripes=look.get("stripes", False))
            elif outfit == "tunic":
                pm.tunic(L, T, D, top)
            elif outfit == "prison":
                pm.prison_shirt(L, T, D, top)
            elif outfit == "work":
                pm.prison_shirt(L, T, D, top, patch=False)
            elif outfit == "field":
                pm.field_jacket(L, T, D, top, collar=look.get("collar"), belt=look.get("belt", "#a8996a"), buckle=look.get("buckle", "#b8a060"),
                                pockets=look.get("pockets", 2))
            elif outfit == "vest":
                pm.sweater_vest(L, T, D, top, tie=look.get("tie", "#c9a24e"))
            elif outfit == "dress":
                pm.dress(L, T, D, top, collar=look.get("collar", "#f6f3ec"), sash=look.get("sash"), apron=look.get("apron"),
                         length=look.get("length", 1.32))
            else:
                pm.hood(L, T, D, top, turn)
                pm.hoodie(L, T, D, top, turn)
                pm.drawstrings(L, T, D)
            if look.get("apron") and outfit != "dress":   # a work apron over any outfit (a dress has its own pinafore)
                pm.apron(L, T, D, look.get("apron_col", "#c9a46e"))

        self.body = render(tw, th, body, light, seed)
        self.body_anchor = np.array(T)
        self.hip = np.array((0.0, 1.0 * D))   # the sway pivot, from the neck
        R = D / 2
        tall = look.get("hat") in pm.HATS   # brims and crowns need a bigger canvas
        puff = look.get("hat") == "hair:puff"   # and so does a puff of hair on top
        hw, hh = (int(3.2 * R), int(3.3 * R)) if tall else (int(3.0 * R), int(3.8 * R)) if puff else (int(2.8 * R), int(3.0 * R))
        self.head_anchor = np.array((hw / 2, (1.9 if tall else 2.4 if puff else 1.6) * R))
        self.heads = {}
        names = list(faces) + ([f + "_blink" for f in faces if f in OPEN_EYES] if blinks else [])
        if view == "back":   # no face to see: one back of the head serves every expression
            back = render(hw, hh, lambda L: pm.head_back(L, self.head_anchor, D, look.get("hat"), look.get("hat_col", "#3a3036"), look.get("tint"),
                                                         hair_col=look.get("hair_col"), skin=look.get("skin")), light, seed)
            names = []
            for f in list(faces) + [f + "_blink" for f in faces]:
                self.heads[f] = back
        for f in names:
            self.heads[f] = render(hw, hh, lambda L, f=f: pm.head(L, self.head_anchor, D, turn, f, look.get("hat"),
                                                                 look.get("hat_col", "#3a3036"), look.get("tint"),
                                                                 specs=look.get("specs", False), mustache=look.get("mustache"),
                                                                 hair_col=look.get("hair_col"), skin=look.get("skin")), light, seed)

    def shoulders(self, neck, lean):
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        out = []
        for side in (-1, 1):
            v = np.array((side * self.SHOULDER[0], self.SHOULDER[1])) * self.D
            out.append(np.asarray(neck) + (c * v[0] - s * v[1], s * v[0] + c * v[1]))
        return out  # left, right (screen)

    def place(self, base, lean=0.0):
        """The neck point for a body whose hips sit at `base`, leaning by `lean` degrees."""
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        v = -self.hip
        return np.asarray(base, np.float64) + (c * v[0] - s * v[1], s * v[0] + c * v[1])

    def draw(self, F, pose, tint=None, phase="all"):
        """Poses and composites the character. Scenes with a desk in front draw every character's "back" phase,
        lay the desk layer over them once, then draw every "front" phase with pose["desk_y"] set to the desk's top
        edge: the arms (behind the body) are redrawn below that line so forearms rest on the desk.

        pose keys:
          base: hip point (stage px); lean: body tilt (deg); breath: 0..1 chest rise; sx: horizontal squash
          face: head sprite name; blink: bool; tilt: head tilt (deg); nod: head drop (D); pop: head scale bump
          arms: {"l"/"r": dict(to=wrist target, bend=(dx, dy), hand=kind, ang=radians or None, side=+-1, front=bool)}
          legs: {"l"/"r": (hip, knee, ankle)} in stage px, drawn behind everything
          props: [dict(sprite=rgba, anchor=(x, y), at="l"/"r" or (x, y), ang=deg, scale=1, off=(x, y) in D, follow)]
          hide_body: skip the body sprite; desk_y: see above"""
        D = self.D
        lean = pose.get("lean", 0.0)
        neck = self.place(pose["base"], lean)
        breath = pose.get("breath", 0.0)
        ink_back, ink_front = Ink(), Ink()
        toe = pose.get("toe", self.s)
        for side, (hp_, kn, an) in pose.get("legs", {}).items():
            ink_back.line(hp.catmull([hp_, kn, an], closed=False, n=8), pm.LIMB_W * D)
            a = np.asarray(an, float)  # the paintman shoe, in ink
            ink_back.poly(hp.catmull([(a[0] - toe * 0.05 * D, a[1] - 0.04 * D), (a[0] + toe * 0.1 * D, a[1] - 0.02 * D),
                                      (a[0] + toe * 0.2 * D, a[1] + 0.03 * D), (a[0] + toe * 0.19 * D, a[1] + 0.07 * D),
                                      (a[0] - toe * 0.06 * D, a[1] + 0.07 * D)], n=6))
        sh = dict(zip(("l", "r"), self.shoulders(neck, lean)))
        hands = {}
        for side, arm in pose.get("arms", {}).items():
            s0 = sh[side] + (0, -breath * 0.012 * D)
            el, wr = pm.ik(s0, arm["to"], self.UPPER * D, self.LOWER * D, arm.get("bend", (0, 1)))
            pts = hp.catmull([s0, el, wr], closed=False, n=8)
            hidden = self.view == "back" and arm.get("front")   # seen from behind, an arm reaching forward is behind the body
            (ink_front if arm.get("front") and not hidden else ink_back).line(pts, pm.LIMB_W * D)
            ang = arm.get("ang")
            if ang is None:
                d = wr - el
                ang = math.atan2(d[1], d[0])
            hands[side] = (wr, ang, arm.get("hand", "fist"), arm.get("side", 1), arm.get("hand_scale", 0.85), hidden)
            if hidden:
                hand(ink_back, wr, ang, D, arm.get("hand", "fist"), arm.get("side", 1), arm.get("hand_scale", 0.85))
        c, s = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        v = np.array(self.NECK_TO_HEAD) * D + (0, pose.get("nod", 0.0) * D)
        hpos = neck + (c * v[0] - s * v[1], s * v[0] + c * v[1]) + (0, -breath * 0.012 * D)
        info = {"neck": neck, "head": hpos, "hands": {sd: h[0] for sd, h in hands.items()}}
        if phase in ("all", "back"):
            ink_back.draw(F, keep=True)
            if not pose.get("hide_body"):
                body_pos = neck + (0, -breath * 0.01 * D)
                put(F, self.body, affine(self.body_anchor, body_pos, lean, pose.get("sx", 1.0), 1.0 + 0.012 * breath), tint=tint)
            face = pose.get("face", "neutral")
            if pose.get("blink") and face + "_blink" in self.heads:
                face = face + "_blink"
            head = self.heads.get(face)
            if head is None:
                head = next(iter(self.heads.values()))
            put(F, head, affine(self.head_anchor, hpos, lean + pose.get("tilt", 0.0), 1.0 + pose.get("pop", 0.0)), tint=tint)
        if phase == "back":
            return info
        if phase == "front" and pose.get("desk_y") is not None:
            ink_back.draw(F, below=pose["desk_y"])
        ink_front.draw(F)
        for pr in pose.get("props", []):
            at, ang = pr["at"], pr.get("ang", 0.0)
            if isinstance(at, str):
                # Pinned to a hand: `off` (in D, along the hand) moves it into the palm; `follow` turns it with the hand
                wr, ha = hands[at][0], hands[at][1]
                ox, oy = np.asarray(pr.get("off", (0.12, 0.0))) * D
                pos = wr + (math.cos(ha) * ox - math.sin(ha) * oy, math.sin(ha) * ox + math.cos(ha) * oy)
                if pr.get("follow"):
                    ang += math.degrees(ha)
            else:
                pos = at
            put(F, pr["sprite"], affine(pr.get("anchor", (0, 0)), pos, ang, pr.get("scale", 1.0)), tint=tint)
        for wr, ang, kind, side, sc, hidden in hands.values():
            if not hidden:
                hand(ink_front, wr, ang, D, kind, side, sc)
        ink_front.draw(F)
        return info


# ---------- finishing ----------
def grade(F, sat=1.18, gamma=1.18):
    """handpaint.finish's colour grade (gentle S-curve, saturation, gamma) for a composited frame."""
    out = np.clip(F, 0, 1)
    out = out * out * (3 - 2 * out) * 0.25 + out * 0.75
    if sat != 1.0:
        lum = (out * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
        out = np.clip(lum + (out - lum) * sat, 0, 1)
    if gamma != 1.0:
        out = out ** gamma
    return out
