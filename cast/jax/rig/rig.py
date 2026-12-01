# Jax as a code rig: a skeleton (hips, bean torso, neck, head, two-bone arms and legs) that draws him in any pose.
# The head, hair, hands and feet are vector shapes traced from the creator's sheet (trace.py -> parts.json); the torso,
# neck and limbs are drawn from parameters. Units are sheet pixels of jax_sheet_1.jpg ("s.u."); the neutral pose
# reproduces the sheet's shrug exactly, and every other pose is the same parts moved.
import json
import math
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).parent
import sys as _sys
_sys.path.insert(0, str(HERE))
import face  # noqa: E402
PARTS = json.loads((HERE / "parts.json").read_text())
INK = (20, 24, 30)  # BGR of the sheet's ink
WHITE = (244, 251, 253)
HAIR = (28, 46, 70)
HAIR_DARK = (20, 30, 46)
HAIR_LIGHT = (46, 70, 98)
# Feet: rounded wedges, ankle-local, measured on the sheet (toe out to each side)
FOOT = {"l": [(1, -6), (-8, 6), (-30, 20), (-50, 28), (-53, 32), (-46, 34), (-20, 32), (2, 30), (8, 24), (7, 8)],
        "r": [(-1, -6), (-7, 8), (-8, 20), (-5, 25), (14, 27), (48, 26), (60, 24), (58, 19), (36, 10), (10, 0)]}
LINE = 4.6  # outline weight of the torso
ARM_W, LEG_W = 6.2, 7.2  # arms and legs are single bold ink strokes

# Neutral skeleton, measured on the sheet
HIP = np.array([240.0, 547.0])
TORSO = [(238, 371), (257, 374), (266, 386), (272, 420), (281, 460), (283, 500), (279, 532), (266, 547), (244, 551), (224, 548), (213, 535), (210, 500), (210, 440), (212, 395), (219, 377)]
NECK_BASE = np.array([238.0, 369.0])
HEAD_PIVOT = np.array([247.0, 361.0])
SHOULDER = {"l": np.array([214.0, 383.0]), "r": np.array([264.0, 385.0])}
ELBOW = {"l": np.array([186.0, 485.0]), "r": np.array([305.0, 470.0])}
WRIST = {"l": np.array([153.0, 432.0]), "r": np.array([333.0, 424.0])}
HIPJ = {"l": np.array([219.0, 544.0]), "r": np.array([262.0, 546.0])}
ANKLE = {"l": np.array([152.0, 748.0]), "r": np.array([257.0, 748.0])}
# The shrug foreshortens the forearms (lengths as drawn); other poses use even proportions so arms bend like arms
ARM_DRAWN = {k: (float(np.linalg.norm(ELBOW[k] - SHOULDER[k])), float(np.linalg.norm(WRIST[k] - ELBOW[k]))) for k in "lr"}
ARM_EVEN = (94.0, 82.0)
HAND_LINE = 4.2
# Cartoon hands: three fat fingers and a thumb, one clean outline around the whole hand (every shape is inked a
# line-width larger, then all filled white on top), plus a few short lines where fingers meet. Hand-local units:
# +x runs out along the forearm from the wrist, thumb on -y. Shapes: ("blob", cx, cy, rx, ry) or ("cap", points, r).
_FIST = [("blob", 13, 0, 13, 12.5)]
HANDS = {
    # Hanging: a mitten with the fingers together, the thumb tucked forward
    "relaxed": {"shapes": [("blob", 12, 0, 12, 11), ("cap", [(18, 1), (31, 2)], 9.5), ("cap", [(9, -9), (17, -15)], 4.6)],
                "lines": [[(29, -2.6), (38.4, -3.0)], [(29, 4.0), (37.6, 4.6)]]},
    # Open and spread, for waving and throwing hands up
    "flat": {"shapes": [("blob", 12, 0, 12, 11.5), ("cap", [(18, -6), (37, -11)], 4.4), ("cap", [(20, 0), (40, 0)], 4.6), ("cap", [(18, 6), (36, 11)], 4.4), ("cap", [(8, -9), (16, -20)], 4.6)],
             "lines": []},
    "fist": {"shapes": _FIST + [("cap", [(10, -10.5), (20, -7)], 4.4)],
             "lines": [[(18.8, -0.8), (22.8, -1.1)], [(18.4, 5.0), (22.2, 5.4)]]},
    "point": {"shapes": _FIST + [("cap", [(20, -5.5), (42, -7)], 4.3), ("cap", [(10, -10.5), (19, -8)], 4.4)],
              "lines": [[(18.4, 3.2), (22.2, 3.6)]]},
    "thumb": {"shapes": _FIST + [("cap", [(10, -10), (10.5, -29)], 4.8)],
              "lines": [[(18.8, -3), (22.8, -3.2)], [(18.8, 2.5), (22.8, 2.7)], [(18, 7.6), (21.6, 7.9)]]},
}
LEG = {k: float(np.linalg.norm(ANKLE[k] - HIPJ[k])) / 2 for k in "lr"}
FOREARM0 = {k: math.atan2(*(WRIST[k] - ELBOW[k])[::-1]) for k in "lr"}
SHIN0 = {k: math.atan2(*(ANKLE[k] - HIPJ[k])[::-1]) for k in "lr"}


def catmull(pts, closed=True, n=10):
    p = [np.array(q, float) for q in pts]
    p = [p[-1]] + p + [p[0], p[1]] if closed else [p[0]] + p + [p[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


def rot(v, a, about=(0.0, 0.0)):
    c, s = math.cos(a), math.sin(a)
    v = np.asarray(v, float) - about
    return np.stack((v[..., 0] * c - v[..., 1] * s, v[..., 0] * s + v[..., 1] * c), -1) + about


def ik(a, target, l1, l2, bend):
    """Two-bone IK: returns the middle joint and the reachable end point."""
    d = target - a
    dist = float(np.linalg.norm(d))
    dist_c = min(max(dist, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    end = a + d / max(dist, 1e-6) * dist_c
    cos_a = (l1 * l1 + dist_c * dist_c - l2 * l2) / (2 * l1 * dist_c)
    ang = math.atan2(d[1], d[0]) + bend * math.acos(min(max(cos_a, -1), 1))
    return a + l1 * np.array([math.cos(ang), math.sin(ang)]), end


class Canvas:
    """Supersampled drawing surface: world (s.u.) -> pixels through a scale and an offset."""

    def __init__(self, w, h, scale, origin, ss=2):
        self.ss, self.scale, self.origin = ss, scale * ss, np.asarray(origin, float)
        self.w, self.h = w, h
        self.col = np.zeros((h * ss, w * ss, 3), np.uint8)
        self.alpha = np.zeros((h * ss, w * ss), np.uint8)

    def px(self, pts):
        p = (np.asarray(pts, float) - self.origin) * self.scale
        return np.round(p * 16).astype(np.int32)  # 4 bits of sub-pixel precision

    def polys(self, polys, color):
        pp = [self.px(p).reshape(-1, 1, 2) for p in polys if len(p) >= 3]
        if pp:
            cv2.fillPoly(self.col, pp, color, cv2.LINE_AA, 4)
            cv2.fillPoly(self.alpha, pp, 255, cv2.LINE_AA, 4)

    def disc(self, c, r, color):
        p = self.px(c)
        rr = int(round(r * self.scale * 16))
        cv2.circle(self.col, tuple(int(v) for v in p), rr, color, -1, cv2.LINE_AA, 4)
        cv2.circle(self.alpha, tuple(int(v) for v in p), rr, 255, -1, cv2.LINE_AA, 4)

    def stroke(self, pts, width, color=INK, closed=False):
        """A round-capped, round-joined stroke, drawn as segment quads plus discs."""
        pts = np.asarray(pts, float)
        segs = list(zip(pts, pts[1:])) + ([(pts[-1], pts[0])] if closed else [])
        quads = []
        for a, b in segs:
            d = b - a
            n = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-6) * width / 2
            quads.append(np.array([a + n, b + n, b - n, a - n]))
        self.polys(quads, color)
        step = max(1, len(pts) // 400)
        for p in pts[::step]:
            self.disc(p, width / 2, color)
        self.disc(pts[-1], width / 2, color)

    def image(self, sprite, pivot, at, angle, sx, sy):
        """Composites a premultiplied BGRA sprite so its pivot pixel lands on world point `at`, rotated and scaled
        (sx, sy = world units per sprite pixel), with sub-pixel precision."""
        c, s = math.cos(angle), math.sin(angle)
        A = self.scale * np.array([[c * sx, -s * sy], [s * sx, c * sy]])
        t = (np.asarray(at, float) - self.origin) * self.scale - A @ np.asarray(pivot, float)
        h, w = sprite.shape[:2]
        corners = (A @ np.array([[0, w, w, 0], [0, 0, h, h]], float)).T + t
        x0, y0 = np.floor(corners.min(axis=0)).astype(int) - 2
        x1, y1 = np.ceil(corners.max(axis=0)).astype(int) + 2
        H, W = self.alpha.shape
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x1 <= x0 or y1 <= y0:
            return
        M = np.hstack((A, (t - (x0, y0))[:, None])).astype(np.float32)
        layer = cv2.warpAffine(sprite, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        a = layer[..., 3:]
        roi = self.col[y0:y1, x0:x1].astype(np.float32)
        self.col[y0:y1, x0:x1] = np.clip(roi * (1 - a) + layer[..., :3] * 255, 0, 255).astype(np.uint8)
        ra = self.alpha[y0:y1, x0:x1].astype(np.float32) / 255
        self.alpha[y0:y1, x0:x1] = (np.clip(ra + a[..., 0] * (1 - ra), 0, 1) * 255).astype(np.uint8)

    def result(self):
        """Straight-alpha BGRA at the requested size."""
        col = cv2.resize(self.col, (self.w, self.h), interpolation=cv2.INTER_AREA)
        a = cv2.resize(self.alpha, (self.w, self.h), interpolation=cv2.INTER_AREA)
        return np.dstack((col, a))


def part(cv, name, at, angle=0.0, sx=1.0, sy=1.0, flip=False, warp=None):
    """Draws a traced part with its pivot at `at`, rotated, scaled and optionally bent by `warp(points)`."""
    k = PARTS[name].get("scale", 1.0)
    sx, sy = sx * k, sy * k
    for layer in PARTS[name]["layers"]:
        polys = []
        for p in layer["polys"]:
            q = np.array(p, float)
            if flip:
                q[:, 0] *= -1
            q = q * (sx, sy)
            if warp is not None:
                q = warp(q)
            polys.append(rot(q, angle) + at)
        if layer["kind"] == "color":
            col = tuple(layer["rgb"][::-1])
        else:
            col = {"fill": WHITE, "hair": HAIR, "hair_dark": HAIR_DARK, "hair_light": HAIR_LIGHT, "ink": INK}[layer["kind"]]
        cv.polys(polys, col)


NEUTRAL = {
    "root": HIP.copy(),       # where the hip centre goes
    "lean": 0.0,              # whole upper body, degrees, about the hips
    "squash": 1.0,            # torso height scale (stretch > 1 > squash)
    "head_tilt": 0.0, "head_scale": 1.0, "head_shift": (0.0, 0.0),
    "head_squash": 1.0,       # head height scale about the chin (volume kept)
    "blink": 0.0,             # 0 open .. 1 shut, on heads whose eyes were found
    "hair_swing": 0.0,        # degrees the hair tips lag behind the head
    "wrist_l": WRIST["l"] - HIP, "wrist_r": WRIST["r"] - HIP,       # relative to the hip centre, before lean
    "elbow_l": "out", "elbow_r": "out",                             # "out" / "in" from the body, or a bend sign
    "arm_l": ARM_DRAWN["l"], "arm_r": ARM_DRAWN["r"],               # upper arm and forearm lengths
    "hand_l": 0.0, "hand_r": 0.0,                                   # extra hand rotation, degrees
    "grip_l": "open", "grip_r": "open",                             # open (traced) | relaxed | flat | fist | point | thumb
    "ankle_l": ANKLE["l"] - HIP, "ankle_r": ANKLE["r"] - HIP,
    "knee_l": "out", "knee_r": "out",
    "foot_l": 0.0, "foot_r": 0.0,
}


def joint(a, target, l1, l2, how, side, centre_x):
    """IK with the middle joint pointing out from (or in toward) the body, or a forced bend sign."""
    if how in ("out", "in"):
        cands = [ik(a, target, l1, l2, s) for s in (1, -1)]
        # Prefer the joint that sits away from the body and hangs low, the way arms and knees settle naturally
        away = [(c[0][0] - a[0]) * (-1 if side == "l" else 1) + 1.0 * (c[0][1] - a[1]) for c in cands]
        pick = int(np.argmax(away)) if how == "out" else int(np.argmin(away))
        return cands[pick]
    return ik(a, target, l1, l2, how)


def hand(cv, kind, wrist, ang, thumb):
    """Draws one hand at the wrist, pointing along `ang`; thumb = +1/-1 picks the side the thumb sits on."""
    h = HANDS[kind]

    def tf(pts):
        q = np.array(pts, float)
        q[:, 1] *= thumb
        return rot(q, ang) + wrist

    def shape(s, grow, color):
        if s[0] == "blob":
            _, cx, cy, rx, ry = s
            pts = tf([(cx + (rx + grow) * math.cos(t), cy + (ry + grow) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
            cv.polys([pts], color)
        else:
            cv.stroke(tf(s[1]), 2 * (s[2] + grow), color)

    for s in h["shapes"]:
        shape(s, HAND_LINE / 2, INK)
    for s in h["shapes"]:
        shape(s, 0, WHITE)
    for line in h["lines"]:
        cv.stroke(tf(line), 2.6)


def draw(cv, pose=None, head="head_neutral"):
    p = dict(NEUTRAL)
    p.update(pose or {})
    root = np.asarray(p["root"], float)
    lean = math.radians(p["lean"])
    sq = p["squash"]

    def body(pt):
        """Neutral body point -> posed world point (torso squash about the hips, then lean, then placement)."""
        v = (np.asarray(pt, float) - HIP) * (1 / math.sqrt(sq), sq)
        return rot(v, lean) + root

    # Legs and feet, behind the torso
    for k in "lr":
        hip = root + (HIPJ[k] - HIP) * (1 / math.sqrt(sq), 1)
        target = root + np.asarray(p["ankle_" + k], float)
        knee, ankle = joint(hip, target, LEG[k], LEG[k], p["knee_" + k], k, root[0])
        cv.stroke([hip, knee, ankle], LEG_W)
        shin = math.atan2(*(ankle - knee)[::-1]) if np.linalg.norm(ankle - knee) > 1 else SHIN0[k]
        foot = rot(catmull(FOOT[k], n=8), shin - SHIN0[k] + math.radians(p["foot_" + k])) + ankle
        cv.polys([foot], WHITE)
        cv.stroke(foot, 5.6, closed=True)

    # Torso and neck
    torso = body(catmull(TORSO))
    cv.polys([torso], WHITE)
    cv.stroke(torso, LINE, closed=True)
    neck_top = body(HEAD_PIVOT) + np.asarray(p["head_shift"], float)
    cv.stroke([body(NECK_BASE), neck_top], 4.2)
    # The little curl where the neck meets the chin
    cv.stroke([neck_top + rot(np.array(v), lean) for v in [(1.5, 1.0), (5.0, 2.5), (5.5, 5.5), (2.5, 7.0)]], 2.6)

    # Arms and hands
    for k in "lr":
        sh = body(SHOULDER[k])
        target = body(HIP + np.asarray(p["wrist_" + k], float))
        l1, l2 = p["arm_" + k]
        elbow, wrist = joint(sh, target, float(l1), float(l2), p["elbow_" + k], k, root[0])
        fore = math.atan2(*(wrist - elbow)[::-1])
        cv.stroke([sh, elbow, wrist], ARM_W)
        if p["grip_" + k] == "open":
            part(cv, "hand_open_" + k, wrist, fore - FOREARM0[k] + math.radians(p["hand_" + k]))
        else:
            hand(cv, p["grip_" + k], wrist, fore + math.radians(p["hand_" + k]), 1 if k == "l" else -1)

    # Head: squash/stretch about the chin, hair tips lagging behind any turn, and blinks on the traced eyes
    swing = math.radians(p["hair_swing"])
    hs, hq = p["head_scale"], p["head_squash"]
    blink = p["blink"]
    eyes = EYES.get(head, [])

    def head_warp(q):
        if swing:
            c = np.array([0.0, -75.0])
            v = q - c
            a = swing * np.minimum(1.0, (np.linalg.norm(v, axis=1) / 120.0) ** 2)
            ca, sa = np.cos(a), np.sin(a)
            q = c + np.stack((v[:, 0] * ca - v[:, 1] * sa, v[:, 0] * sa + v[:, 1] * ca), 1)
        if blink > 0 and eyes:
            for (x0, y0, x1, y1, cy) in eyes:
                m = (q[:, 0] >= x0) & (q[:, 0] <= x1) & (q[:, 1] >= y0) & (q[:, 1] <= y1)
                q[m, 1] = cy + (q[m, 1] - cy) * (1 - 0.88 * blink)
        return q

    expr = head[5:] if head.startswith("head_") else head
    if expr in HEAD_ART:
        # The creator's own head drawing (heads.py), worn by the code body
        art = HEAD_ART[expr]
        sprite = art["blink"] if (blink > 0.5 and "blink" in art) else art["img"]
        k = art["scale"]
        cv.image(sprite, art["pivot"], neck_top, lean + math.radians(p["head_tilt"]), k * hs / math.sqrt(hq), k * hs * hq)
    elif expr in face.EXPRS:
        # Clean vector head (face.py); traced heads are only a fallback for expressions not drawn yet
        face.draw_head(cv, neck_top, lean + math.radians(p["head_tilt"]), hs / math.sqrt(hq), hs * hq, expr, blink, swing, p.get("look", (0, 0)))
    else:
        part(cv, head, neck_top, lean + math.radians(p["head_tilt"]), hs / math.sqrt(hq), hs * hq, warp=head_warp if (swing or blink > 0) else None)
    return cv


def _find_eyes():
    """Eye boxes (in head units) for blinking: tall, solid ink ovals inside the face."""
    out = {}
    for name, prt in PARTS.items():
        if not name.startswith("head_"):
            continue
        k = prt.get("scale", 1.0)
        found = []
        for layer in prt["layers"]:
            if layer["kind"] != "ink":
                continue
            for poly in layer["polys"]:
                q = np.array(poly) * k
                w, h = np.ptp(q[:, 0]), np.ptp(q[:, 1])
                area = abs(cv2.contourArea(q.astype(np.float32)))
                c = q.mean(axis=0)
                if 9 < w < 22 and 18 < h < 40 and h > 1.4 * w and area > 0.55 * w * h * 0.785 and -110 < c[1] < -50 and abs(c[0]) < 60:
                    x0, y0 = q.min(axis=0) / k - 1
                    x1, y1 = q.max(axis=0) / k + 1
                    found.append((x0, y0, x1, y1, (y0 + y1) / 2 + 0.15 * (y1 - y0)))
        if len(found) == 2:
            out[name] = found
    return out


EYES = _find_eyes()


def _load_head_art():
    """The creator's head drawings, premultiplied; the neutral head also gets a closed-eye copy for blinks."""
    meta_path = HERE / "heads" / "heads.json"
    if not meta_path.exists():
        return {}
    out = {}
    for name, m in json.loads(meta_path.read_text()).items():
        img = cv2.imread(str(HERE / "heads" / f"{name}.png"), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        pre = img.copy()
        pre[..., :3] *= pre[..., 3:]
        art = {"img": pre, "pivot": m["pivot"], "scale": m["scale"]}
        if name == "neutral" and "head_neutral" in EYES:
            bgr = (img[..., :3] * 255).astype(np.uint8)
            mask = np.zeros(bgr.shape[:2], np.uint8)
            lines = []
            for x0, y0, x1, y1, _ in EYES["head_neutral"]:
                px0, py0 = m["pivot"][0] + x0 / m["scale"], m["pivot"][1] + y0 / m["scale"]
                px1, py1 = m["pivot"][0] + x1 / m["scale"], m["pivot"][1] + y1 / m["scale"]
                cv2.rectangle(mask, (int(px0) - 6, int(py0) - 6), (int(px1) + 6, int(py1) + 6), 255, -1)
                lines.append(((px0 + px1) / 2, (py0 + py1) / 2 + (py1 - py0) * 0.18, (px1 - px0) * 0.75))
            dark = (bgr.mean(axis=2) < 120).astype(np.uint8) * mask
            dark = cv2.dilate(dark, np.ones((7, 7), np.uint8))
            closed = cv2.inpaint(bgr, dark, 6, cv2.INPAINT_TELEA)
            for cx, cy, half in lines:
                pts = np.array([(cx + half * u, cy - half * 0.45 * (1 - u * u)) for u in np.linspace(-1, 1, 24)], np.float32)
                cv2.polylines(closed, [np.round(pts * 16).astype(np.int32)], False, INK, int(3.8 / m["scale"]), cv2.LINE_AA, 4)
            blink = np.dstack((closed.astype(np.float32) / 255, img[..., 3:]))
            blink[..., :3] *= blink[..., 3:]
            art["blink"] = blink
        out[name] = art
    return out


HEAD_ART = _load_head_art()
