"""The painted-cartoon stickman (projects/plant-fact/STYLE.md), drawn with lib/handpaint.py.

One shared body: a cream head with a bold warm-ink outline, RicksClips-style faces with many exaggerated
expressions (FACES), natural hair or a hat, limbs as single ink strokes, solid ink hands, and clothes painted with
shade, rim light and visible brush strokes. Sizes come from the head diameter D: head outline 5.6% of D, eye
strokes 3.3%, mouth outline 4.4%, clothes outline 4%, limbs 6.5%. lib/cast.py animates these as sprites.

A pose is a dict of points in output pixels (see `example_pose`); `draw` paints the whole figure back to front and
calls `props` hooks so held objects sit between the arm and the fingers.
"""
import math

import numpy as np

import handpaint as hp

INK = hp.rgb("#241a19")
CREAM = hp.rgb("#f3e2cf")
MOUTH = hp.rgb("#5b2727")
TONGUE = hp.rgb("#e07a6e")
TEETH = hp.rgb("#fbf3e8")


def ik(a, target, l1, l2, out_dir):
    """Two-bone IK; the middle joint bends toward `out_dir` (a vector)."""
    a, target = np.asarray(a, float), np.asarray(target, float)
    d = target - a
    dist = float(np.linalg.norm(d))
    dc = min(max(dist, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    end = a + d / max(dist, 1e-6) * dc
    ca = (l1 * l1 + dc * dc - l2 * l2) / (2 * l1 * dc)
    base = math.atan2(d[1], d[0])
    best = None
    for s in (1, -1):
        ang = base + s * math.acos(min(max(ca, -1), 1))
        mid = a + l1 * np.array([math.cos(ang), math.sin(ang)])
        score = float(np.dot(mid - (a + end) / 2, out_dir))
        if best is None or score > best[0]:
            best = (score, mid)
    return best[1], end


def tube(path, w0, w1, cap0=True, cap1=False):
    """Outline polygon of a tube along a path whose width goes from w0 to w1."""
    p = hp.catmull(path, closed=False, n=10) if len(path) > 2 else hp.resample(path, 4)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    n = np.stack((-t[:, 1], t[:, 0]), 1)
    w = np.linspace(w0, w1, len(p))[:, None] / 2
    left, right = p + n * w, p - n * w
    out = [left]
    if cap1:
        c, r = p[-1], w[-1, 0]
        a0 = math.atan2(n[-1, 1], n[-1, 0])
        out.append(np.array([(c[0] + r * math.cos(a0 - k), c[1] + r * math.sin(a0 - k)) for k in np.linspace(0, math.pi, 10)]))
    out.append(right[::-1])
    if cap0:
        c, r = p[0], w[0, 0]
        a0 = math.atan2(-n[0, 1], -n[0, 0])
        out.append(np.array([(c[0] + r * math.cos(a0 - k), c[1] + r * math.sin(a0 - k)) for k in np.linspace(0, math.pi, 10)]))
    return np.vstack(out)


# ---------- head ----------
# Line weights measured on the creator's reference heads (projects/plant-fact/STYLE.md), as fractions of the head
# diameter D: head outline 5.6%, eye arcs 3.3%, mouth outline 4.4%. Face placement follows RicksClips: the face stays
# close to the middle of the head and only slides a little toward the side he faces (about 0.14 R at turn 0.55).
# Limbs are plain stick lines.
HEAD_W, EYE_W, MOUTH_W = 0.056, 0.033, 0.044
CLOTH_W, LIMB_W = 0.04, 0.065


def head(L, H, D, turn=0.0, face="laugh", hat=None, hat_col="#3a3036", tint=None, tilt=0.0, specs=False, mustache=None,
         hair_col=None, skin=None):
    """A head at H. face: "laugh"/"smile"/"content" or any of FACES (add "_blink" to close open eyes);
    hat: None (bald), "cap", "beanie", "hair" or "hair:<style>", or a 1920s hat ("fedora", "bowler", "kepi") worn over
    a little hair at the back of the head (hair_col); specs: glasses; mustache: None, "pencil" or "brush"; skin: a
    colour that replaces the usual cream skin (e.g. a ghost's pallor)"""
    R = D / 2
    cx, cy = H
    tint = hp.rgb("#ffd59a") if tint is None else hp.rgb(tint) if isinstance(tint, str) else tint
    cream = hp.rgb(skin) if isinstance(skin, str) else skin if skin is not None else hp.mix(CREAM, tint, 0.1)
    circle = hp.ellipse(cx, cy, R, R, 140)
    shade = hp.mix(hp.darker(cream, 0.88, 0.0), hp.rgb("#d2bab4"), 0.35)
    hp.paint(L, circle, cream, shade, hp.lighter(cream, 0.3), shade_amt=0.09, light_amt=0.03, tex=0.015, rag=0.5, form=0.05, brush=0.0)
    s = 1 if turn >= 0 else -1
    if hat in HATS:
        _hat_head(L, cx, cy, R, s, turn, face, hat, hat_col, hair_col, specs, mustache, circle)
        return
    edge = None
    if hat == "cap":
        # Where the cap meets the face: a little lower at the back of the head, rising in a gentle curve to above the
        # brow on the face side, so the eyes sit well clear of it
        p1 = np.array((cx - s * 1.0 * R, cy + 0.02 * R))
        p2 = np.array((cx + s * 0.97 * R, cy - 0.5 * R))
        edge = hp.quad(p1, (cx - s * 0.15 * R, cy - 0.62 * R), p2, 48)
        # Soft lilac-grey shadow the cap throws on the face, clipped to the head
        lo = edge + (0, 0.13 * R)
        clip = np.zeros((L.cv.H, L.cv.W), np.float32)
        import cv2  # noqa: E402  (local: only needed for this clip mask)
        cv2.fillPoly(clip, [np.round(circle * hp.SS * 16).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 4)
        sh = np.vstack((edge, lo[::-1]))
        hp.paint(L, sh, hp.rgb("#cdb5ba"), tex=0.0, opacity=0.75, clip=clip, brush=0.0)
    face_features(L, cx, cy, R, turn, face, hat)
    if mustache:
        paint_mustache(L, cx, cy, R, turn, mustache)
    if specs:
        glasses(L, cx, cy, R, turn, hat)
    hp.stroke(L, circle, HEAD_W * D, INK, closed=True, var=0.05)
    if hat == "cap":
        cap_shape(L, cx, cy, R, s, edge, hp.rgb(hat_col) if isinstance(hat_col, str) else hat_col)
    elif hat == "beanie":
        beanie(L, cx, cy, R, s, hat_col)
    elif hat and hat.startswith("hair"):
        # "hair" or "hair:<style>" (a key of HAIRSTYLES)
        hair(L, cx, cy, R, s, None if hat_col == "#3a3036" else hat_col, hat.split(":")[1] if ":" in hat else "swept")
    spec = FACES.get(face[:-6] if face.endswith("_blink") else face, {})
    if "sweat" in spec.get("extras", ()):
        sweat_drop(L, cx, cy, R, s)


def head_back(L, H, D, hat=None, hat_col="#3a3036", tint=None, hair_col=None, skin=None):
    """The back of a head at H, seen from behind: no face, the hair covering it. The hair's back is its front style's
    outline made symmetric (the side that covers the back of the head, mirrored), closed by a curved hairline at the
    nape (long hair falls past it to the shoulders), painted with strokes that fan out from the crown."""
    if hat in HATS:   # a hat seen from behind: the hat, and the hair below it (no face)
        return head(L, H, D, 0.0, "back", hat, hat_col, tint, hair_col=hair_col, skin=skin)
    R = D / 2
    cx, cy = H
    tint = hp.rgb("#ffd59a") if tint is None else hp.rgb(tint) if isinstance(tint, str) else tint
    cream = hp.rgb(skin) if isinstance(skin, str) else skin if skin is not None else hp.mix(CREAM, tint, 0.1)
    circle = hp.ellipse(cx, cy, R, R, 140)
    shade = hp.mix(hp.darker(cream, 0.88, 0.0), hp.rgb("#d2bab4"), 0.35)
    hp.paint(L, circle, cream, shade, hp.lighter(cream, 0.3), shade_amt=0.09, light_amt=0.03, tex=0.015, rag=0.5, form=0.05, brush=0.0)
    hp.stroke(L, circle, HEAD_W * D, INK, closed=True, var=0.05)
    if not (hat and hat.startswith("hair")):
        return
    style = hat.split(":")[1] if ":" in hat else "swept"
    st = HAIRSTYLES[style]
    pal = dict(HAIR)
    col = None if hat_col == "#3a3036" else hat_col
    if hair_col is not None:
        col = hair_col
    if col is not None:
        base = hp.rgb(col) if isinstance(col, str) else col
        pal.update(base=base, shade=hp.darker(base, 0.58, 0.1), light=hp.lighter(base, 0.3), strand=hp.darker(base, 0.48))
    ang = [a for a, _ in st["outer"]]
    rad = [r for _, r in st["outer"]]
    # where the hair ends behind: long hair at its ends; short hair covers the back of the skull down to the nape
    a0 = ang[0] if style == "long" else min(ang[0], 135.0)
    left = np.arange(a0, 270.001, 2.0)
    pts = [(math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r) for a, r in zip(left, np.interp(left, ang, rad))]
    pts = pts + [(-x, y) for (x, y) in reversed(pts[:-1])]   # the same on the other side
    ex, ey = pts[-1]
    if style == "long":   # straight ends, a little wavy
        bottom = [(ex * f, ey + 0.04 * math.sin(f * 9)) for f in np.linspace(1, -1, 13)[1:-1]]
    else:                 # the hairline at the nape, curving down a little in the middle
        bottom = [tuple(p) for p in hp.quad((ex, ey), (0.0, ey + 0.24), (-ex, ey), 16)[1:-1]]
    shape = np.array([(cx + x * R, cy + y * R) for (x, y) in pts + bottom])
    crown = np.array((cx, cy - 0.72 * R))

    def flow(X, Y):   # strokes fan out from the crown and fall down the back of the head
        return np.arctan2(np.asarray(Y) - crown[1] + 0.35 * R, np.asarray(X) - crown[0])

    hp.paint(L, shape, pal["base"], pal["shade"], pal["light"], shade_amt=0.12, light_amt=0.09, tex=0.03, form=0.14, brush=0.5,
             brush_size=0.24 * R, brush_flow=flow)
    import cv2  # noqa: E402  (local: only needed for this mask)
    inside = np.zeros((L.cv.H, L.cv.W), np.float32)
    cv2.fillPoly(inside, [np.round(shape * hp.SS * 16).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 4)
    k = 2 * int(0.6 * HEAD_W * D * hp.SS) + 1
    inside = cv2.erode(inside, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    for dx, bend, ln in ((-0.55, -0.25, 0.95), (-0.22, -0.1, 1.05), (0.15, 0.08, 1.05), (0.5, 0.25, 0.95)):   # strands from the crown
        end = (cx + dx * R, cy + (ey - 0.12 if style != "long" else ey - 0.25) * R * ln)
        c = hp.quad(crown + (dx * 0.15 * R, 0.1 * R), (cx + (dx + bend) * R, cy - 0.3 * R), end, 24)
        hp.stroke(L, c[int(0.12 * len(c)):int(0.9 * len(c))], 0.016 * D, pal["strand"], taper=0.4, opacity=0.6, clip=inside)
    hp.stroke(L, shape, HEAD_W * D, INK, closed=True, var=0.05)


def face_features(L, cx, cy, R, turn, face, hat=None):
    if face not in ("laugh", "smile", "content"):
        return expression(L, cx, cy, R, turn, face, hat)
    D = 2 * R
    s = 1 if turn >= 0 else -1
    shift = 0.25 * turn  # how far the face slides toward the side he faces (0.14 R at turn 0.55), as in RicksClips
    ew = EYE_W * D
    # With hair the face sits at the middle of the head, as in RicksClips; under a cap it sits a little higher
    lift = 0.1 if hat == "cap" else -0.02
    if face in ("laugh", "smile", "content"):
        # Closed happy eyes: small, thin upward arcs about 0.56 R apart; the far eye is slightly narrower
        for near, ex, ey in ((True, shift - s * 0.28, -lift), (False, shift + s * 0.28, -lift - 0.02)):
            k = 1.0 if near else 0.9
            w, h = 0.29 * R * k, 0.13 * R
            x, y = cx + ex * R, cy + ey * R
            hp.stroke(L, hp.quad((x - w / 2, y + h / 2), (x, y - h * 1.1), (x + w / 2, y + h / 2), 24), ew, INK, var=0.06)
    mx, my = cx + (shift + s * 0.03) * R, cy + (0.27 - lift) * R
    if face == "laugh":
        mw, dep = 0.6 * R, 0.44 * R
        tl = (mx - mw / 2, my + s * 0.02 * R)
        tr = (mx + mw / 2, my - s * 0.02 * R)
        top = hp.quad(tl, (mx, my + 0.03 * R), tr, 16)
        bottom = hp.catmull([tr, (mx + 0.4 * mw, my + 0.6 * dep), (mx - 0.02 * mw, my + dep), (mx - 0.4 * mw, my + 0.66 * dep), tl], closed=False, n=8)
        mouth = np.vstack((top, bottom[1:-1]))
        hp.paint(L, mouth, MOUTH, tex=0.02, brush=0.0)
        tongue = hp.ellipse(mx + 0.04 * mw, my + 0.74 * dep, 0.25 * mw, 0.2 * dep, 40)
        hp.paint(L, tongue, TONGUE, hp.darker(TONGUE, 0.84), shade_amt=0.15, tex=0.02, brush=0.0)
        teeth = np.vstack((hp.quad(tl, (mx, my + 0.03 * R), tr, 16), hp.quad((tr[0] - 0.06 * mw, tr[1] + 0.09 * R), (mx, my + 0.13 * R), (tl[0] + 0.06 * mw, tl[1] + 0.09 * R), 16)))
        hp.paint(L, teeth, TEETH, tex=0.0, brush=0.0)
        hp.stroke(L, mouth, MOUTH_W * D, INK, closed=True, var=0.05)
    elif face in ("smile", "content"):
        hp.stroke(L, hp.quad((mx - 0.22 * R, my + 0.08 * R), (mx, my + 0.26 * R), (mx + 0.22 * R, my + 0.06 * R)), EYE_W * 1.2 * D, INK, var=0.06)


# ---------- expressions ----------
# Exaggerated faces are the humour (the creator's note on Jax). Built from RicksClips-style parts, sized from R and
# drawn with the measured weights: eyes (dots, big round eyes, droopy half-lids, closed arcs), brows, mouths and
# extras (eye bags, sweat drop, tears). Any face can blink: open eyes become closed lines and the mouth stays.
SCLERA = hp.rgb("#fbf8f2")
FACES = {
    "neutral": {"eyes": ("dot", {}), "mouth": ("smile_small", {})},
    "focused": {"eyes": ("dot", {}), "mouth": ("flat", {"w": 0.18}), "brows": "flat"},
    "wired": {"eyes": ("round", {"r": 0.22, "pupil": 0.045, "veins": True}), "mouth": ("grin", {"dy": 0.07}), "brows": "raised",
              "extras": ("bags",)},
    "derp": {"eyes": ("derp", {}), "mouth": ("derp", {})},
    "tired": {"eyes": ("lid", {"r": 0.16, "open": 0.5, "droop": 0.2, "look": (0.0, 0.5)}), "mouth": ("flat", {"w": 0.17, "tilt": -0.03}),
              "extras": ("bags",)},
    "shock": {"eyes": ("round", {"r": 0.19, "pupil": 0.05}), "mouth": ("o", {}), "brows": "raised"},
    "blank": {"eyes": ("dot", {"k": 0.75}), "mouth": ("flat", {"w": 0.16}), "extras": ("bags", "sweat")},
    "panic": {"eyes": ("round", {"r": 0.17, "pupil": 0.06, "look": (0.0, 0.3)}), "mouth": ("wavy", {}),
              "brows": "worried", "extras": ("sweat",)},
    "sleep": {"eyes": ("closed", {}), "mouth": ("sleep", {})},
    "smug": {"eyes": ("lid", {"open": 0.5, "droop": -0.1, "look": (0.6, 0.25)}), "mouth": ("smirk", {}), "brows": "smug"},
    "cry": {"eyes": ("squeeze", {}), "mouth": ("wail", {}), "brows": "worried", "extras": ("tears",)},
    "fresh": {"eyes": ("arc", {}), "mouth": ("grin_open", {}), "brows": "raised"},
    # The con man and his marks (projects/eiffel-con)
    "sly": {"eyes": ("lid", {"open": 0.5, "droop": -0.1, "look": (0.6, 0.25)}), "mouth": ("grin", {"dy": 0.04}), "brows": "smug"},
    "wink": {"eyes": ("dot", {}), "wink": True, "mouth": ("smirk", {}), "brows": "smug"},
    "starry": {"eyes": ("star", {}), "mouth": ("grin_open", {}), "brows": "raised"},
    "blush": {"eyes": ("squeeze", {}), "mouth": ("wavy", {}), "brows": "worried", "extras": ("blush", "sweat")},
    "pout": {"eyes": ("round", {"r": 0.17, "pupil": 0.075, "look": (0.0, -0.45)}), "mouth": ("frown", {}), "brows": "worried"},
    "grumpy": {"eyes": ("lid", {"r": 0.15, "open": 0.42, "droop": 0.05, "look": (0.3, 0.4)}), "mouth": ("frown", {}), "brows": "angry"},
    "whistle": {"eyes": ("dot", {}), "mouth": ("o", {}), "brows": "angry"},
    "back": {},  # the back of the head: no features
    # Love stories (projects/love-focus)
    "smitten": {"eyes": ("heart", {}), "mouth": ("grin_open", {}), "brows": "raised", "extras": ("blush",)},
    "shy": {"eyes": ("arc", {}), "mouth": ("smile_small", {}), "brows": "raised", "extras": ("blush",)},
    # Scary stories (projects/extra-kid): wide, unblinking dot eyes with dark rings under them and a tiny smile
    "stare": {"eyes": ("dot", {"k": 1.2}), "mouth": ("smile_small", {}), "extras": ("bags",)},
    # A blind character (projects/braille-15): gentle closed eyes, calm, concentrating, sad or beaming
    "calm": {"eyes": ("closed", {}), "mouth": ("smile_small", {})},
    "concentrate": {"eyes": ("closed", {}), "mouth": ("flat", {"w": 0.16}), "brows": "flat"},
    "sad_closed": {"eyes": ("closed", {}), "mouth": ("frown", {}), "brows": "worried"},
    "beam": {"eyes": ("closed", {}), "mouth": ("grin_open", {}), "brows": "raised"},
}


def _clip_half(poly, p0, n):
    """Keep the part of a convex polygon on the side of the line through p0 that the normal n points to."""
    out = []
    d = (poly - p0) @ n
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        if d[i] >= 0:
            out.append(poly[i])
        if (d[i] >= 0) != (d[j] >= 0):
            u = d[i] / (d[i] - d[j])
            out.append(poly[i] + u * (poly[j] - poly[i]))
    return np.array(out)


def expression(L, cx, cy, R, turn, face, hat=None):
    """Paints one of FACES (name, or name + "_blink") onto a head at (cx, cy) with radius R."""
    blink = face.endswith("_blink")
    spec = FACES[face[:-6] if blink else face]
    if "eyes" not in spec:
        return
    D = 2 * R
    s = 1 if turn >= 0 else -1
    shift = 0.25 * turn
    lift = 0.1 if hat == "cap" else -0.02
    ew = EYE_W * D

    def P(x, y):
        return np.array((cx + x * R, cy + y * R))

    def blob(pts, col, **kw):
        hp.paint(L, np.asarray(pts), col, tex=0.0, form=0.0, brush=0.0, **kw)

    eyes = [(True, shift - s * 0.28, -lift), (False, shift + s * 0.28, -lift - 0.02)]
    kind, ep = spec["eyes"]
    if blink and kind in ("dot", "round", "lid", "derp"):
        kind, ep = "closed", {"flat": True}
    # ---- brows (drawn first so big eyes can overlap them a little) ----
    brows = spec.get("brows")
    if brows:
        for near, ex, ey in eyes:
            outer = -s if near else s
            bx, by = ex, ey - (0.3 if brows == "raised" else 0.24)
            half = 0.13 if near else 0.11
            if brows == "worried":
                a, b = (bx - outer * half, by - 0.07), (bx + outer * half, by + 0.03)  # inner end up
            elif brows == "flat":
                a, b = (bx - outer * half, by), (bx + outer * half, by)
            elif brows == "smug":
                a, b = ((bx - outer * half, by - 0.02), (bx + outer * half, by + 0.03)) if near else \
                       ((bx - outer * half, by - 0.06), (bx + outer * half, by - 0.1))
            elif brows == "angry":
                a, b = (bx - outer * half, by + 0.05), (bx + outer * half, by - 0.05)  # inner end down
            else:  # raised: high arches
                a, b = (bx - outer * half, by + 0.02), (bx + outer * half, by + 0.02)
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - (0.05 if brows in ("raised", "smug") else 0.0))
            hp.stroke(L, hp.quad(P(*a), P(*mid), P(*b), 16), ew * 1.1, INK, var=0.05, taper=0.15)
    # ---- eyes ----
    for near, ex, ey in eyes:
        k = 1.0 if near else 0.9
        outer = -s if near else s
        c = P(ex, ey)
        if near and spec.get("wink"):  # the near eye shut in a happy arc, the other one open
            w, h = 0.29 * R, 0.13 * R
            hp.stroke(L, hp.quad((c[0] - w / 2, c[1] + h / 2), (c[0], c[1] - h * 1.1), (c[0] + w / 2, c[1] + h / 2), 24), ew, INK, var=0.06)
            continue
        if kind == "star":
            # Starry-eyed: a fat golden star in place of each eye, with a white glint
            rr = ep.get("r", 0.21) * R
            pts = [(c[0] + (rr if j % 2 == 0 else 0.48 * rr) * math.cos(-math.pi / 2 + j * math.pi / 5 + 0.12) * k,
                    c[1] + (rr if j % 2 == 0 else 0.48 * rr) * math.sin(-math.pi / 2 + j * math.pi / 5 + 0.12)) for j in range(10)]
            star = hp.catmull(pts, n=4)
            gold = hp.rgb("#ffd23f")
            hp.paint(L, star, gold, hp.rgb("#e89b1c"), hp.rgb("#fff3b0"), shade_amt=0.16, light_amt=0.12, tex=0.0, form=0.1, brush=0.0)
            hp.stroke(L, star, ew * 0.8, INK, closed=True, var=0.04)
            blob(hp.ellipse(c[0] - 0.05 * R * k, c[1] - 0.05 * R, 0.035 * R, 0.035 * R, 12), SCLERA)
        elif kind == "heart":
            # Love-struck: a fat red heart in place of each eye, with a white glint
            rr = ep.get("r", 0.2) * R
            u = np.linspace(0, 2 * math.pi, 72, endpoint=False)
            hx = 16 * np.sin(u) ** 3
            hy = -(13 * np.cos(u) - 5 * np.cos(2 * u) - 2 * np.cos(3 * u) - np.cos(4 * u)) + 2.5
            heart = np.stack((c[0] + hx / 16 * rr * k, c[1] + hy / 16 * rr), 1)
            red = hp.rgb("#e2354b")
            hp.paint(L, heart, red, hp.rgb("#a8182e"), hp.rgb("#ff8c99"), shade_amt=0.16, light_amt=0.14, tex=0.0, form=0.1, brush=0.0)
            hp.stroke(L, heart, ew * 0.8, INK, closed=True, var=0.04)
            blob(hp.ellipse(c[0] - 0.08 * R * k, c[1] - 0.08 * R, 0.04 * R, 0.035 * R, 12), SCLERA)
        elif kind == "arc":
            w, h = 0.29 * R * k, 0.13 * R
            hp.stroke(L, hp.quad((c[0] - w / 2, c[1] + h / 2), (c[0], c[1] - h * 1.1), (c[0] + w / 2, c[1] + h / 2), 24), ew, INK, var=0.06)
        elif kind == "dot":
            kk = ep.get("k", 1.0)
            blob(hp.ellipse(c[0], c[1], 0.07 * R * k * kk, 0.095 * R * kk, 32), INK)
        elif kind == "round" or kind == "derp":
            if kind == "derp":
                r, pr = (0.18, 0.06) if near else (0.13, 0.05)
                look = (s * 0.55, 0.35) if near else (s * 0.6, -0.45)
            else:
                r, pr, look = ep.get("r", 0.18), ep.get("pupil", 0.06), ep.get("look", (0.0, 0.0))
                look = (s * look[0], look[1])
            rr = r * R
            blob(hp.ellipse(c[0], c[1], rr * k, rr, 48), SCLERA)
            if ep.get("veins"):
                for j, a in enumerate((0.6, 2.3, 3.6, 5.1)):
                    p0 = c + rr * 0.95 * np.array((math.cos(a) * k, math.sin(a)))
                    p1 = c + rr * 0.55 * np.array((math.cos(a + 0.25) * k, math.sin(a + 0.25)))
                    hp.stroke(L, hp.quad(p0, (p0 + p1) / 2 + (0, 0.02 * R), p1, 8), 0.009 * D, hp.rgb("#d0473f"), taper=0.4, opacity=0.8)
            pc = c + (rr - pr * R * 1.3) * np.array((look[0] * k, look[1]))
            blob(hp.ellipse(pc[0], pc[1], pr * R * k, pr * R, 24), INK)
            blob(hp.ellipse(pc[0] + 0.3 * pr * R, pc[1] - 0.35 * pr * R, 0.3 * pr * R, 0.3 * pr * R, 12), SCLERA)
            hp.stroke(L, hp.ellipse(c[0], c[1], rr * k, rr, 48), ew * 0.85, INK, closed=True, var=0.04)
        elif kind == "lid":
            r, opn, droop = ep.get("r", 0.15) * R, ep.get("open", 0.45), ep.get("droop", 0.1)
            look = ep.get("look", (0.0, 0.3))
            circ = hp.ellipse(c[0], c[1], r * k, r, 48)
            # The lid line: lower on the outer side when droopy (tired), higher there when sly (smug)
            ly = c[1] + r * (1 - 2 * opn)
            p0 = np.array((c[0], ly))
            tilt = -droop * outer  # droop > 0 sinks the outer end
            n = np.array((tilt, 1.0)) / math.hypot(tilt, 1.0)
            vis = _clip_half(circ, p0, n)
            blob(vis, SCLERA)
            pc = c + np.array((s * look[0] * 0.45 * r * k, r * 0.35 + look[1] * 0.2 * r))
            pupil = _clip_half(hp.ellipse(pc[0], pc[1], 0.42 * r * k, 0.42 * r, 24), p0, n)
            if len(pupil) > 2:
                blob(pupil, INK)
            hp.stroke(L, vis, ew * 0.8, INK, closed=True, var=0.04)
            t = np.array((n[1], -n[0]))
            hp.stroke(L, [p0 - t * r * k * 1.12, p0 + t * r * k * 1.12], ew * 1.15, INK, var=0.04)
        elif kind == "closed":
            w = 0.26 * R * k
            if ep.get("flat"):  # a blink: a short, nearly straight lid line
                pts = hp.quad((c[0] - w / 2, c[1]), (c[0], c[1] + 0.03 * R), (c[0] + w / 2, c[1]), 12)
            else:  # asleep: soft downward curves
                pts = hp.quad((c[0] - w / 2, c[1] - 0.03 * R), (c[0], c[1] + 0.09 * R), (c[0] + w / 2, c[1] - 0.03 * R), 16)
            hp.stroke(L, pts, ew, INK, var=0.05)
        elif kind == "squeeze":
            # Screwed shut while crying: a tight arch with a little crease at the outer corner
            w, h = 0.26 * R * k, 0.12 * R
            hp.stroke(L, hp.quad((c[0] - w / 2, c[1] + h / 2), (c[0], c[1] - h), (c[0] + w / 2, c[1] + h / 2), 16), ew, INK)
            o = c + np.array((outer * w * 0.62, 0.0))
            hp.stroke(L, [o + (0, -0.05 * R), o + (outer * 0.06 * R, -0.09 * R)], ew * 0.7, INK, taper=0.3)
    # ---- extras under the mouth layer ----
    extras = spec.get("extras", ())
    if "bags" in extras:
        for near, ex, ey in eyes:
            k = 1.0 if near else 0.9
            c = P(ex, ey)
            for j, (dy, w, op) in enumerate(((0.2, 0.24, 0.8), (0.29, 0.17, 0.5))):
                pts = hp.quad((c[0] - w * R * k / 2, c[1] + dy * R), (c[0], c[1] + (dy + 0.07) * R), (c[0] + w * R * k / 2, c[1] + dy * R), 14)
                hp.stroke(L, pts, 0.02 * D, hp.rgb("#7e6a96"), taper=0.35, opacity=op)
    if "blush" in extras:
        # Red cheeks: a soft pink oval under each eye with three little hatch lines
        for near, ex, ey in eyes:
            k = 1.0 if near else 0.85
            c = P(ex + (-s if near else s) * 0.04, ey + 0.25)
            hp.paint(L, hp.ellipse(c[0], c[1], 0.16 * R * k, 0.08 * R, 30), hp.rgb("#f2797a"), tex=0.0, form=0.0, brush=0.0, opacity=0.62)
            for j in (-1, 0, 1):
                hp.stroke(L, [c + (j * 0.065 * R * k - 0.02 * R, 0.03 * R), c + (j * 0.065 * R * k + 0.02 * R, -0.03 * R)], 0.012 * D,
                          hp.rgb("#c9454a"), opacity=0.75)
    # ---- mouth ----
    mk, mp = spec["mouth"]
    m = P(shift + s * 0.03, 0.27 - lift)
    mw = MOUTH_W * D
    if mk == "smile_small":
        hp.stroke(L, hp.quad(m + (-0.16 * R, 0.05 * R), m + (0, 0.17 * R), m + (0.16 * R, 0.04 * R), 16), ew * 1.1, INK, var=0.05)
    elif mk == "flat":
        w, tl = mp.get("w", 0.2) * R, mp.get("tilt", 0.0) * R
        hp.stroke(L, [m + (-w, 0.08 * R - s * tl), m + (w, 0.08 * R + s * tl)], ew * 1.1, INK)
    elif mk == "o":
        o = hp.ellipse(m[0], m[1] + 0.1 * R, 0.1 * R, 0.13 * R, 32)
        blob(o, MOUTH)
        blob(hp.ellipse(m[0], m[1] + 0.18 * R, 0.065 * R, 0.04 * R, 16), TONGUE)
        hp.stroke(L, o, mw * 0.85, INK, closed=True)
    elif mk == "frown":
        hp.stroke(L, hp.quad(m + (-0.17 * R, 0.15 * R), m + (0, 0.03 * R), m + (0.17 * R, 0.14 * R), 16), ew * 1.1, INK, var=0.05)
    elif mk == "wavy":
        xs = np.linspace(-0.2, 0.2, 30)
        pts = np.stack((m[0] + xs * R, m[1] + 0.08 * R + 0.035 * R * np.sin(xs / 0.2 * 2.5 * math.pi)), 1)
        hp.stroke(L, pts, ew * 1.05, INK)
    elif mk == "smirk":
        a, b = m + (-s * 0.17 * R, 0.08 * R), m + (s * 0.2 * R, 0.0)
        hp.stroke(L, hp.quad(a, m + (s * 0.04 * R, 0.15 * R), b, 18), ew * 1.1, INK)
        hp.stroke(L, [b + (-s * 0.03 * R, -0.04 * R), b + (s * 0.01 * R, 0.02 * R)], ew * 0.8, INK, taper=0.3)
    elif mk == "grin":
        # A wide, clenched toothy grin: a big D of white teeth with the line between the rows and the gaps between
        # teeth, sized so the ink never swallows the teeth
        m = m + (0, mp.get("dy", 0.0) * R)
        w, h = 0.32 * R, 0.26 * R
        top = hp.quad(m + (-w, -0.02 * R), m + (0, 0.03 * R), m + (w, -0.02 * R), 18)
        bot = hp.catmull([m + (w, -0.02 * R), m + (0.8 * w, 0.6 * h), m + (0, h), m + (-0.8 * w, 0.6 * h), m + (-w, -0.02 * R)], closed=False, n=8)
        shape = np.vstack((top, bot[1:-1]))
        blob(shape, TEETH)
        hp.stroke(L, hp.quad(m + (-w * 0.92, 0.1 * R), m + (0, 0.15 * R), m + (w * 0.92, 0.1 * R), 16), 0.012 * D, INK)
        for f in (-0.55, -0.2, 0.15, 0.5):
            x = m[0] + f * w
            hp.stroke(L, [(x, m[1] + 0.01 * R), (x, m[1] + 0.16 * R + (1 - f * f) * 0.06 * R)], 0.009 * D, INK)
        hp.stroke(L, shape, mw * 0.8, INK, closed=True)
    elif mk == "grin_open":
        w, h = 0.27 * R, 0.16 * R
        top = hp.quad(m + (-w, -0.01 * R), m + (0, 0.04 * R), m + (w, -0.01 * R), 18)
        bot = hp.quad(m + (w, -0.01 * R), m + (0, 2.3 * h), m + (-w, -0.01 * R), 18)
        shape = np.vstack((top, bot[1:-1]))
        blob(shape, MOUTH)
        hp.paint(L, np.vstack((top, (top + (0, 0.05 * R))[::-1])), TEETH, tex=0, form=0, brush=0.0)
        blob(hp.ellipse(m[0], m[1] + 1.6 * h, 0.13 * R, 0.06 * R, 20), TONGUE)
        hp.stroke(L, shape, mw * 0.9, INK, closed=True)
    elif mk == "derp":
        a, b = m + (-0.2 * R, 0.02 * R), m + (0.2 * R, -0.03 * R)
        shape = np.vstack((hp.quad(a, m + (0, 0.05 * R), b, 14), hp.quad(b, m + (0.02 * R, 0.32 * R), a, 14)[1:-1]))
        blob(shape, MOUTH)
        tongue = hp.catmull([m + (s * 0.02 * R, 0.12 * R), m + (s * 0.16 * R, 0.16 * R), m + (s * 0.2 * R, 0.33 * R),
                             m + (s * 0.1 * R, 0.37 * R), m + (s * 0.0 * R, 0.24 * R)], n=6)
        hp.paint(L, tongue, TONGUE, hp.darker(TONGUE, 0.82), shade_amt=0.15, tex=0, form=0, brush=0.0)
        hp.stroke(L, shape, mw * 0.85, INK, closed=True)
        hp.stroke(L, tongue, mw * 0.6, INK, closed=True)
    elif mk == "sleep":
        o = hp.ellipse(m[0] + s * 0.03 * R, m[1] + 0.1 * R, 0.07 * R, 0.055 * R, 24)
        blob(o, MOUTH)
        hp.stroke(L, o, mw * 0.75, INK, closed=True)
    elif mk == "wail":
        w = 0.25 * R
        shape = hp.catmull([m + (-w, 0.02 * R), m + (-w * 0.3, -0.03 * R), m + (w * 0.3, -0.03 * R), m + (w, 0.02 * R),
                            m + (w * 0.8, 0.34 * R), m + (0, 0.4 * R), m + (-w * 0.8, 0.34 * R)], n=8)
        blob(shape, MOUTH)
        blob(hp.ellipse(m[0], m[1] + 0.31 * R, 0.15 * R, 0.07 * R, 20), TONGUE)
        hp.paint(L, np.vstack((hp.quad(m + (-w * 0.8, 0.02 * R), m + (0, -0.02 * R), m + (w * 0.8, 0.02 * R), 12),
                               hp.quad(m + (w * 0.7, 0.07 * R), m + (0, 0.04 * R), m + (-w * 0.7, 0.07 * R), 12))), TEETH,
                 tex=0, form=0, brush=0.0)
        hp.stroke(L, shape, mw * 0.9, INK, closed=True)
    # ---- extras over the face (the sweat drop goes on in head(), after the hair) ----
    if "tears" in extras:
        for near, ex, ey in eyes:
            outer = -s if near else s
            top = P(ex + outer * 0.06, ey + 0.08)
            stream = hp.catmull([top + (-0.05 * R, 0), top + (0.05 * R, 0), top + (outer * 0.05 * R + 0.06 * R, 0.45 * R),
                                 top + (outer * 0.1 * R + 0.07 * R, 0.85 * R), top + (outer * 0.1 * R - 0.07 * R, 0.85 * R),
                                 top + (outer * 0.05 * R - 0.06 * R, 0.45 * R)], n=6)
            hp.paint(L, stream, hp.rgb("#8ccdf2"), hp.rgb("#5aa7dc"), hp.rgb("#e6f7ff"), shade_amt=0.2, light_amt=0.2,
                     tex=0, form=0, brush=0.0, opacity=0.92, ink=hp.rgb("#3a6d96"), ink_w=0.012 * D)


def sweat_drop(L, cx, cy, R, s):
    """The cartoon sweat drop at the temple on the side he faces; painted last so hair and hats never cover it."""
    D = 2 * R
    sc = np.array((cx + s * 0.74 * R, cy - 0.3 * R))
    drop = hp.catmull([sc + (0, -0.14 * R), sc + (0.075 * R, 0.0), sc + (0.055 * R, 0.075 * R), sc + (0, 0.095 * R),
                       sc + (-0.055 * R, 0.075 * R), sc + (-0.075 * R, 0.0)], n=8)
    hp.paint(L, drop, hp.rgb("#9fd3f5"), hp.rgb("#5c9fd6"), hp.rgb("#e8f6ff"), shade_amt=0.25, light_amt=0.15, tex=0, form=0,
             brush=0.0, ink=hp.rgb("#2c4a66"), ink_w=0.018 * D)
    hp.stroke(L, [sc + (-0.02 * R, 0.0), sc + (-0.025 * R, 0.04 * R)], 0.016 * D, hp.rgb("#ffffff"), opacity=0.8)


# ---------- accessories ----------
def beanie(L, cx, cy, R, s, col):
    """A knit beanie pulled down to the brow, with a folded, ribbed cuff (the friend in the creator's park picture)."""
    col = hp.rgb(col) if isinstance(col, str) else col
    D = 2 * R

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    # The cuff's lower edge runs from below the ear at the back up to the brow on the face side
    lo = [P(-1.04, 0.02), P(-0.4, -0.3), P(0.3, -0.42), P(1.03, -0.3)]
    hi = [P(1.08, -0.62), P(0.3, -0.76), P(-0.45, -0.66), P(-1.1, -0.3)]
    dome = [P(1.08, -0.62), P(0.95, -1.0), P(0.5, -1.26), P(-0.05, -1.32), P(-0.6, -1.22), P(-1.0, -0.92), P(-1.12, -0.55), P(-1.1, -0.3)]
    dome_poly = np.vstack((hp.catmull(dome, closed=False, n=10), hp.catmull(hi[::-1], closed=False, n=10)[::-1][1:-1]))
    cuff_poly = np.vstack((hp.catmull(hi, closed=False, n=10), hp.catmull(lo, closed=False, n=10)))
    # A soft shadow the cuff throws on the forehead
    import cv2  # noqa: E402  (local: only needed for this clip mask)
    clip = np.zeros((L.cv.H, L.cv.W), np.float32)
    ring = hp.ellipse(cx, cy, R * (1 - HEAD_W), R * (1 - HEAD_W), 140)
    cv2.fillPoly(clip, [np.round(ring * hp.SS * 16).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 4)
    hp.paint(L, cuff_poly - L.cv.light * 0.1 * R, hp.rgb("#cdb5ba"), opacity=0.55, clip=clip, tex=0.0, form=0.0, brush=0.0)
    # The knit dome, with brush strokes running up the ribs toward the crown
    hp.paint(L, dome_poly, col, hp.darker(col, 0.6, 0.1), hp.lighter(col, 0.3), shade_amt=0.14, light_amt=0.08, tex=0.04, form=0.14,
             brush=0.45, brush_radial=P(0.0, -0.4), brush_size=0.22 * R)
    for f in np.linspace(-0.85, 0.85, 7):
        a = P(f * 1.02, -0.66 - 0.1 * (1 - f * f))
        b = P(f * 0.55, -1.2 + 0.08 * abs(f))
        hp.stroke(L, hp.quad(a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 0.04 * R), b, 14), 0.014 * D, hp.darker(col, 0.62), taper=0.3, opacity=0.7)
    hp.stroke(L, dome_poly, HEAD_W * D, INK, closed=True, var=0.05)
    # The folded cuff, a little darker, with vertical ribs
    cc = hp.darker(col, 0.86, 0.05)
    hp.paint(L, cuff_poly, cc, hp.darker(col, 0.58, 0.12), hp.lighter(col, 0.25), shade_amt=0.16, light_amt=0.08, tex=0.04, form=0.1,
             brush=0.3, brush_dir=math.pi / 2, brush_size=0.1 * R)
    for f in np.linspace(0.04, 0.96, 15):
        a = hp.catmull(hi, closed=False, n=10)
        b = hp.catmull(lo, closed=False, n=10)
        pa, pb = a[int(f * (len(a) - 1))], b[int((1 - f) * (len(b) - 1))]
        hp.stroke(L, [pa + (pb - pa) * 0.12, pb + (pa - pb) * 0.12], 0.013 * D, hp.darker(col, 0.55), opacity=0.75)
    hp.stroke(L, cuff_poly, HEAD_W * D, INK, closed=True, var=0.05)


def glasses(L, cx, cy, R, turn, hat=None):
    """Thin round glasses (3% of D) over the eyes, with a bridge and the near temple arm back to the head's edge."""
    D = 2 * R
    s = 1 if turn >= 0 else -1
    shift = 0.25 * turn
    lift = 0.1 if hat == "cap" else -0.02
    rim = hp.rgb("#2b2730")
    cs = []
    for near, ex, ey in ((True, shift - s * 0.28, -lift), (False, shift + s * 0.28, -lift - 0.02)):
        k = 1.0 if near else 0.88
        c = np.array((cx + ex * R, cy + ey * R))
        ring = hp.ellipse(c[0], c[1], 0.19 * R * k, 0.17 * R, 48)
        hp.paint(L, ring, hp.rgb("#dfeefa"), tex=0.0, form=0.0, brush=0.0, opacity=0.18)
        hp.stroke(L, [c + (-0.08 * R * k, -0.1 * R), c + (0.02 * R * k, 0.04 * R)], 0.016 * D, hp.rgb("#ffffff"), opacity=0.55, taper=0.4)
        hp.stroke(L, ring, 0.03 * D, rim, closed=True, var=0.03)
        cs.append((c, k))
    (c1, k1), (c2, k2) = cs
    a = c1 + (s * 0.19 * R * k1, -0.02 * R)
    b = c2 + (-s * 0.19 * R * k2, -0.02 * R)
    hp.stroke(L, hp.quad(a, (a + b) / 2 + (0, -0.04 * R), b, 10), 0.026 * D, rim)
    t0 = c1 + (-s * 0.19 * R * k1, -0.02 * R)
    hp.stroke(L, [t0, (cx - s * 0.97 * R, cy - 0.06 * R)], 0.026 * D, rim)


# ---------- 1920s hats and mustaches (projects/eiffel-con) ----------
# Hats sit on the head with the brim across the brow at about 0.5 R above the head's centre, so the RicksClips face
# stays clear of it; a little slicked hair shows at the back of the head under the hat, and the brim throws a soft
# shadow on the forehead. Shapes are in head-local units of R, +x toward the side he faces, y down.
HATS = ("fedora", "bowler", "kepi", "slouch", "bush", "m1", "stahl", "beret", "flatcap")


def _arc(cx, cy, R, s, x0, y0, rx, ry, a0, a1, n=40, tilt=0.0, curl=0.0):
    """An ellipse arc in head-local units (angles in radians, y down); `tilt` lowers the front, `curl` lifts both
    ends (a curled brim)."""
    t = np.linspace(a0, a1, n)
    x = x0 + rx * np.cos(t)
    y = y0 + ry * np.sin(t) + tilt * rx * np.cos(t) - curl * np.abs(np.cos(t)) ** 3
    return np.stack((cx + s * x * R, cy + y * R), 1)


def fedora(L, cx, cy, R, s, col, band="#1d1a1f"):
    """A felt fedora: a wide brim that dips a little at the front, a creased crown and a ribbon band with a bow."""
    col = hp.rgb(col) if isinstance(col, str) else col
    band = hp.rgb(band) if isinstance(band, str) else band
    D = 2 * R
    lw = HEAD_W * D

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    brim = _arc(cx, cy, R, s, 0.06, -0.5, 1.42, 0.17, 0, 2 * math.pi, 72, tilt=0.035)[:-1]
    hp.paint(L, brim, hp.darker(col, 0.86, 0.04), hp.darker(col, 0.55, 0.1), hp.lighter(col, 0.3), shade_amt=0.14, light_amt=0.1,
             tex=0.04, form=0.12, brush=0.35, brush_dir=0.0)
    hp.stroke(L, brim, lw, INK, closed=True, var=0.05)
    base = _arc(cx, cy, R, s, 0.04, -0.53, 0.9, 0.11, math.pi, 0, 30)
    top = hp.catmull([P(0.94, -0.53), P(0.88, -1.0), P(0.8, -1.36), P(0.42, -1.52), P(0.06, -1.42), P(-0.36, -1.53), P(-0.78, -1.4),
                      P(-0.84, -1.0), P(-0.86, -0.53)], closed=False, n=8)
    crown = np.vstack((base, top[1:-1]))
    hp.paint(L, crown, col, hp.darker(col, 0.58, 0.1), hp.lighter(col, 0.32), shade_amt=0.16, light_amt=0.08, tex=0.04, form=0.14,
             brush=0.4, brush_dir=math.pi / 2)
    # The crease running down the crown toward the front, and a soft pinch at the front
    hp.stroke(L, hp.quad(P(0.06, -1.42), P(0.22, -1.24), P(0.34, -1.02), 14), 0.022 * D, hp.darker(col, 0.5), taper=0.4, opacity=0.85)
    hp.stroke(L, hp.quad(P(0.62, -1.4), P(0.7, -1.2), P(0.66, -1.0), 12), 0.016 * D, hp.darker(col, 0.55), taper=0.4, opacity=0.6)
    hp.stroke(L, crown, lw, INK, closed=True, var=0.05)
    lo = _arc(cx, cy, R, s, 0.04, -0.55, 0.9, 0.11, math.pi, 0, 30)
    hi = _arc(cx, cy, R, s, 0.04, -0.76, 0.87, 0.1, 0, math.pi, 30)
    ribbon = np.vstack((lo, hi))
    hp.paint(L, ribbon, band, hp.darker(band, 0.6), hp.lighter(band, 0.25), shade_amt=0.12, light_amt=0.1, tex=0.02, brush=0.0)
    hp.stroke(L, ribbon, lw * 0.7, INK, closed=True, var=0.04)
    bow = hp.catmull([P(-0.6, -0.76), P(-0.8, -0.82), P(-0.86, -0.58), P(-0.62, -0.6)], n=6)
    hp.paint(L, bow, band, tex=0.0, form=0.0, brush=0.0)
    hp.stroke(L, bow, lw * 0.6, INK, closed=True)
    # A glint along the lit edge of the brim
    hp.stroke(L, _arc(cx, cy, R, s, 0.06, -0.52, 1.36, 0.15, -2.2, -0.6, 20, tilt=0.035), 0.02 * D, hp.lighter(col, 0.5), taper=0.45,
              opacity=0.55)


def bowler(L, cx, cy, R, s, col, band="#151214"):
    """A bowler (derby) hat: a round, shiny dome and a narrow brim curled up at the sides."""
    col = hp.rgb(col) if isinstance(col, str) else col
    band = hp.rgb(band) if isinstance(band, str) else band
    D = 2 * R
    lw = HEAD_W * D

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    brim = _arc(cx, cy, R, s, 0.05, -0.52, 1.14, 0.13, 0, 2 * math.pi, 72, tilt=0.03, curl=0.1)[:-1]
    hp.paint(L, brim, hp.darker(col, 0.9), hp.darker(col, 0.55, 0.1), hp.lighter(col, 0.35), shade_amt=0.14, light_amt=0.12, tex=0.03,
             form=0.12, brush=0.25, brush_dir=0.0)
    hp.stroke(L, brim, lw, INK, closed=True, var=0.05)
    base = _arc(cx, cy, R, s, 0.04, -0.55, 0.86, 0.1, math.pi, 0, 30)
    dome = _arc(cx, cy, R, s, 0.04, -0.57, 0.86, 0.94, 0, -math.pi, 48)
    crown = np.vstack((base, dome[1:-1]))
    hp.paint(L, crown, col, hp.darker(col, 0.55, 0.1), hp.lighter(col, 0.4), shade_amt=0.18, light_amt=0.1, tex=0.03, form=0.2,
             brush=0.3, brush_radial=P(0.04, -0.57))
    # The shine on the dome, toward the light
    hp.stroke(L, hp.quad(P(0.2, -1.36), P(0.58, -1.26), P(0.74, -0.96), 16), 0.05 * D, hp.lighter(col, 0.65), taper=0.45, opacity=0.55)
    hp.stroke(L, crown, lw, INK, closed=True, var=0.05)
    lo = _arc(cx, cy, R, s, 0.04, -0.57, 0.86, 0.1, math.pi, 0, 30)
    hi = _arc(cx, cy, R, s, 0.04, -0.71, 0.85, 0.1, 0, math.pi, 30)
    ribbon = np.vstack((lo, hi))
    hp.paint(L, ribbon, band, tex=0.0, form=0.1, brush=0.0)
    hp.stroke(L, ribbon, lw * 0.6, INK, closed=True, var=0.04)


def kepi(L, cx, cy, R, s, col, band="#17171c"):
    """A French policeman's kepi: a stiff cylinder with a flat top sloping to the front, a dark band, a black visor
    and a silver badge."""
    col = hp.rgb(col) if isinstance(col, str) else col
    band = hp.rgb(band) if isinstance(band, str) else band
    D = 2 * R
    lw = HEAD_W * D

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    base = _arc(cx, cy, R, s, 0.03, -0.5, 0.92, 0.11, math.pi, 0, 30)
    far = _arc(cx, cy, R, s, 0.06, -1.3, 0.8, 0.16, 0, -math.pi, 30, tilt=0.1)
    body = np.vstack((base, far))
    hp.paint(L, body, col, hp.darker(col, 0.6, 0.1), hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.08, tex=0.04, form=0.14,
             brush=0.3, brush_dir=math.pi / 2)
    topo = _arc(cx, cy, R, s, 0.06, -1.3, 0.8, 0.16, 0, 2 * math.pi, 48, tilt=0.1)[:-1]
    hp.paint(L, topo, hp.lighter(col, 0.12), hp.darker(col, 0.7), shade_amt=0.1, tex=0.03, brush=0.0)
    hp.stroke(L, topo, 0.016 * D, hp.rgb("#c23b30"), closed=True, opacity=0.9)
    hp.stroke(L, body, lw, INK, closed=True, var=0.05)
    lo = _arc(cx, cy, R, s, 0.03, -0.52, 0.92, 0.11, math.pi, 0, 30)
    hi = _arc(cx, cy, R, s, 0.03, -0.76, 0.9, 0.11, 0, math.pi, 30)
    ribbon = np.vstack((lo, hi))
    hp.paint(L, ribbon, band, hp.darker(band, 0.6), hp.lighter(band, 0.25), shade_amt=0.1, tex=0.02, brush=0.0)
    hp.stroke(L, ribbon, lw * 0.7, INK, closed=True)
    visor = hp.catmull([P(0.12, -0.5), P(0.66, -0.46), P(1.22, -0.34), P(1.2, -0.27), P(0.68, -0.35), P(0.16, -0.4)], n=6)
    hp.paint(L, visor, hp.rgb("#1b1b20"), light=hp.rgb("#5a5d68"), light_amt=0.2, tex=0.0, form=0.1, brush=0.0)
    hp.stroke(L, visor, lw * 0.8, INK, closed=True)
    bx, by = P(0.5, -1.0)
    hp.paint(L, hp.ellipse(bx, by, 0.09 * R, 0.12 * R, 20), hp.rgb("#e8e6df"), hp.rgb("#9a9a9a"), shade_amt=0.2, tex=0.0, brush=0.0,
             ink=INK, ink_w=0.016 * D)


def slouch(L, cx, cy, R, s, col, band="#7a6440", flap=True):
    """The Australian Army slouch hat: a wide felt brim with the back side turned up against the crown and pinned with
    the Rising Sun badge, a dented crown and a pleated puggaree band. With flap=False it is a plain bush hat."""
    col = hp.rgb(col) if isinstance(col, str) else col
    band = hp.rgb(band) if isinstance(band, str) else band
    D = 2 * R
    lw = HEAD_W * D

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    if flap:   # the brim's back half folded up against the crown
        brim = np.vstack((_arc(cx, cy, R, s, 0.06, -0.5, 1.5, 0.18, -0.5 * math.pi, 0.5 * math.pi, 40, tilt=0.03),
                          [P(-0.52, -0.4), P(-0.62, -0.5)]))
        up = hp.catmull([P(-0.6, -0.48), P(-0.98, -0.5), P(-1.12, -0.9), P(-0.98, -1.34), P(-0.62, -1.3)], closed=False, n=8)
        flap_poly = np.vstack((up, [P(-0.56, -0.6)]))
    else:
        brim = _arc(cx, cy, R, s, 0.06, -0.5, 1.5, 0.18, 0, 2 * math.pi, 72, tilt=0.03)[:-1]
    hp.paint(L, brim, hp.darker(col, 0.86, 0.04), hp.darker(col, 0.55, 0.1), hp.lighter(col, 0.3), shade_amt=0.14, light_amt=0.1,
             tex=0.04, form=0.12, brush=0.35, brush_dir=0.0)
    hp.stroke(L, brim, lw, INK, closed=True, var=0.05)
    base = _arc(cx, cy, R, s, 0.04, -0.53, 0.86, 0.11, math.pi, 0, 30)
    top = hp.catmull([P(0.9, -0.53), P(0.86, -1.0), P(0.66, -1.36), P(0.24, -1.46), P(0.02, -1.36), P(-0.3, -1.47), P(-0.7, -1.34),
                      P(-0.84, -1.0), P(-0.82, -0.53)], closed=False, n=8)
    crown = np.vstack((base, top[1:-1]))
    hp.paint(L, crown, col, hp.darker(col, 0.58, 0.1), hp.lighter(col, 0.32), shade_amt=0.16, light_amt=0.08, tex=0.04, form=0.14,
             brush=0.4, brush_dir=math.pi / 2)
    hp.stroke(L, hp.quad(P(0.02, -1.36), P(0.04, -1.16), P(0.12, -0.98), 12), 0.022 * D, hp.darker(col, 0.5), taper=0.4, opacity=0.85)
    hp.stroke(L, crown, lw, INK, closed=True, var=0.05)
    lo = _arc(cx, cy, R, s, 0.04, -0.55, 0.86, 0.11, math.pi, 0, 30)
    hi = _arc(cx, cy, R, s, 0.04, -0.8, 0.84, 0.1, 0, math.pi, 30)
    ribbon = np.vstack((lo, hi))
    hp.paint(L, ribbon, band, hp.darker(band, 0.6), hp.lighter(band, 0.25), shade_amt=0.12, tex=0.02, brush=0.0)
    for f in (0.35, 0.6):
        hp.stroke(L, _arc(cx, cy, R, s, 0.04, -0.55 - 0.25 * f, 0.85, 0.105, math.pi, 0, 30), 0.012 * D, hp.darker(band, 0.55), opacity=0.8)
    hp.stroke(L, ribbon, lw * 0.6, INK, closed=True, var=0.04)
    if flap:
        hp.paint(L, flap_poly, col, hp.darker(col, 0.6), hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.08, tex=0.04, brush=0.35,
                 brush_dir=math.pi / 2)
        hp.stroke(L, flap_poly, lw, INK, closed=True, var=0.05)
        bx, by = P(-0.86, -0.92)
        gold = hp.rgb("#d9b04a")
        hp.paint(L, hp.ellipse(bx, by, 0.12 * R, 0.07 * R, 16, math.pi, 2 * math.pi), gold, hp.darker(gold, 0.6), shade_amt=0.2, tex=0.0,
                 brush=0.0, ink=INK, ink_w=0.012 * D)
        for a in np.linspace(math.pi * 1.08, math.pi * 1.92, 7):
            hp.stroke(L, [(bx + 0.12 * R * math.cos(a), by + 0.07 * R * math.sin(a)), (bx + 0.2 * R * math.cos(a), by + 0.15 * R * math.sin(a))],
                      0.012 * D, gold)


def bush(L, cx, cy, R, s, col, band="#3a2a1e"):
    slouch(L, cx, cy, R, s, col, band, flap=False)


# ---------- WWII and 1940s headwear (projects/ghost-army) ----------
def m1_helmet(L, cx, cy, R, s, col, band=None):
    """The US Army's M1 steel helmet: a round dome pulled low over the brow, a narrow rim all round and a dull, sandy
    olive-drab finish."""
    col = hp.rgb(col) if isinstance(col, str) else col
    D = 2 * R
    lw = HEAD_W * D

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    rim = _arc(cx, cy, R, s, 0.04, -0.42, 1.2, 0.15, 0, 2 * math.pi, 72, tilt=0.03)[:-1]
    hp.paint(L, rim, hp.darker(col, 0.8), hp.darker(col, 0.5, 0.1), hp.lighter(col, 0.25), shade_amt=0.14, light_amt=0.08, tex=0.06,
             form=0.1, brush=0.3, brush_dir=0.0)
    hp.stroke(L, rim, lw, INK, closed=True, var=0.05)
    base = _arc(cx, cy, R, s, 0.04, -0.46, 1.1, 0.12, math.pi, 0, 30, tilt=0.03)
    dome = _arc(cx, cy, R, s, 0.04, -0.48, 1.1, 0.86, 0, -math.pi, 48)
    shell = np.vstack((base, dome[1:-1]))
    hp.paint(L, shell, col, hp.darker(col, 0.55, 0.1), hp.lighter(col, 0.35), shade_amt=0.2, light_amt=0.1, tex=0.09, form=0.22, brush=0.3,
             brush_radial=P(0.04, -0.48))
    hp.stroke(L, hp.quad(P(0.16, -1.22), P(0.6, -1.14), P(0.86, -0.84), 16), 0.05 * D, hp.lighter(col, 0.45), taper=0.45, opacity=0.4)
    hp.stroke(L, shell, lw, INK, closed=True, var=0.05)


def stahlhelm(L, cx, cy, R, s, col, band=None):
    """A plain German WWII steel helmet (no decals or insignia): a deep dome with a short visor over the brow and the
    skirt flaring out over the ears and the back of the neck."""
    col = hp.rgb(col) if isinstance(col, str) else col
    D = 2 * R
    lw = HEAD_W * D

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    shell = hp.catmull([P(1.14, -0.36), P(1.02, -0.6), P(0.82, -1.02), P(0.36, -1.3), P(-0.2, -1.34), P(-0.7, -1.18), P(-1.02, -0.84),
                        P(-1.12, -0.46), P(-1.3, -0.06), P(-1.04, -0.02), P(-0.82, -0.2), P(-0.5, -0.34), P(0.2, -0.42), P(0.82, -0.42)], n=8)
    hp.paint(L, shell, col, hp.darker(col, 0.55, 0.1), hp.lighter(col, 0.32), shade_amt=0.2, light_amt=0.1, tex=0.07, form=0.2, brush=0.3,
             brush_radial=P(0.0, -0.6))
    # The flared edge of the skirt and the brow, a little lighter where the steel turns
    hp.stroke(L, hp.catmull([P(-1.26, -0.08), P(-1.02, -0.08), P(-0.8, -0.26), P(-0.5, -0.4), P(0.2, -0.47), P(0.84, -0.46), P(1.1, -0.4)],
                            closed=False, n=8), 0.02 * D, hp.lighter(col, 0.25), opacity=0.6, taper=0.3)
    hp.stroke(L, hp.quad(P(0.1, -1.24), P(0.56, -1.12), P(0.84, -0.8), 16), 0.045 * D, hp.lighter(col, 0.45), taper=0.45, opacity=0.4)
    hp.paint(L, hp.ellipse(*P(-0.62, -0.66), 0.05 * R, 0.05 * R, 16), hp.darker(col, 0.7), tex=0.0, brush=0.0, ink=INK, ink_w=0.01 * D)
    hp.stroke(L, shell, lw, INK, closed=True, var=0.05)


def beret(L, cx, cy, R, s, col, band=None):
    """A soft wool beret pulled down toward the back, with the little stalk on top."""
    col = hp.rgb(col) if isinstance(col, str) else col
    D = 2 * R
    lw = HEAD_W * D

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    cap = hp.catmull([P(0.9, -0.62), P(0.98, -0.88), P(0.66, -1.18), P(0.02, -1.32), P(-0.62, -1.28), P(-1.1, -1.08), P(-1.26, -0.86),
                      P(-1.04, -0.7), P(-0.66, -0.64), P(0.0, -0.6)], n=8)
    hp.paint(L, cap, col, hp.darker(col, 0.55, 0.1), hp.lighter(col, 0.3), shade_amt=0.18, light_amt=0.08, tex=0.06, form=0.18, brush=0.4,
             brush_radial=P(0.0, -1.0))
    hp.stroke(L, hp.catmull([P(0.88, -0.68), P(0.2, -0.68), P(-0.6, -0.72), P(-1.0, -0.78)], closed=False, n=8), 0.018 * D,
              hp.darker(col, 0.5), opacity=0.7, taper=0.3)
    hp.stroke(L, cap, lw, INK, closed=True, var=0.05)
    hp.stroke(L, [P(0.02, -1.31), P(0.06, -1.44)], 0.04 * D, INK, taper=0.2)


def flatcap(L, cx, cy, R, s, col, band=None):
    """A tweed flat cap: a soft crown sloping forward over a short, stiff brim."""
    col = hp.rgb(col) if isinstance(col, str) else col
    D = 2 * R
    lw = HEAD_W * D

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    brim = hp.catmull([P(0.62, -0.58), P(1.1, -0.66), P(1.38, -0.52), P(1.2, -0.42), P(0.76, -0.46)], n=6)
    hp.paint(L, brim, hp.darker(col, 0.8), hp.darker(col, 0.5, 0.1), shade_amt=0.12, tex=0.04, brush=0.2, brush_dir=0.0)
    hp.stroke(L, brim, lw, INK, closed=True, var=0.05)
    crown = hp.catmull([P(-0.98, -0.5), P(-1.02, -0.86), P(-0.62, -1.18), P(0.1, -1.27), P(0.72, -1.1), P(1.12, -0.74), P(1.0, -0.58),
                        P(0.3, -0.56)], n=8)
    hp.paint(L, crown, col, hp.darker(col, 0.58, 0.1), hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.08, tex=0.1, form=0.14, brush=0.45,
             brush_dir=0.2)
    hp.stroke(L, hp.quad(P(-0.5, -1.14), P(0.3, -1.0), P(0.98, -0.66), 14), 0.016 * D, hp.darker(col, 0.55), opacity=0.6, taper=0.3)
    hp.stroke(L, crown, lw, INK, closed=True, var=0.05)


def paint_mustache(L, cx, cy, R, turn, style="pencil", col="#2a1d17"):
    """A mustache above the mouth: "pencil" (two thin, upturned strokes), "brush" (a bushy one), "toothbrush" (a
    short square block under the nose, as in 1940s caricatures) or "walrus" (a big one drooping over the mouth, as
    Arthur Conan Doyle wore it)."""
    D = 2 * R
    s = 1 if turn >= 0 else -1
    col = hp.rgb(col) if isinstance(col, str) else col
    c = np.array((cx + (0.25 * turn + s * 0.03) * R, cy + 0.25 * R))
    if style == "toothbrush":
        c = c + (0, -0.03 * R)
        block = hp.rrect(c[0] - 0.1 * R, c[1] - 0.055 * R, c[0] + 0.1 * R, c[1] + 0.055 * R, 0.025 * R)
        hp.paint(L, block, col, light=hp.lighter(col, 0.3), light_amt=0.08, tex=0.02, brush=0.4, brush_dir=math.pi / 2)
        for k in np.linspace(-0.07, 0.07, 5):
            hp.stroke(L, [c + (k * R, -0.045 * R), c + (k * R, 0.045 * R)], 0.012 * D, hp.lighter(col, 0.25), opacity=0.5)
        hp.stroke(L, block, 0.018 * D, INK, closed=True)
        return
    if style == "walrus":
        c = c + (0, -0.02 * R)
        shape = hp.catmull([c + (-0.4 * R, 0.2 * R), c + (-0.33 * R, -0.02 * R), c + (-0.14 * R, -0.09 * R), c + (0, -0.05 * R),
                            c + (0.14 * R, -0.09 * R), c + (0.33 * R, -0.02 * R), c + (0.4 * R, 0.2 * R), c + (0.27 * R, 0.15 * R),
                            c + (0.12 * R, 0.12 * R), c + (0, 0.08 * R), c + (-0.12 * R, 0.12 * R), c + (-0.27 * R, 0.15 * R)], n=6)
        hp.paint(L, shape, col, hp.darker(col, 0.7), hp.lighter(col, 0.3), shade_amt=0.12, light_amt=0.1, tex=0.03, brush=0.5,
                 brush_dir=math.pi / 2)
        for k in np.linspace(-0.3, 0.3, 7):   # combed strands, drooping outward
            p0 = c + (k * 0.5 * R, -0.04 * R)
            hp.stroke(L, hp.quad(p0, p0 + (k * 0.3 * R, 0.08 * R), p0 + (k * 0.55 * R, 0.17 * R - abs(k) * 0.05 * R), 10), 0.012 * D,
                      hp.lighter(col, 0.3), opacity=0.55, taper=0.4)
        hp.stroke(L, shape, 0.02 * D, INK, closed=True)
        return
    if style == "pencil":
        for side in (-1, 1):
            k = 1.0 if side == -s else 0.86   # the far half is a little shorter
            pts = hp.quad(c + (side * 0.02 * R, 0.0), c + (side * 0.16 * R * k, 0.03 * R), c + (side * 0.27 * R * k, -0.022 * R), 18)
            hp.stroke(L, pts, 0.05 * D, col, taper=0.42)
    else:
        shape = hp.catmull([c + (-0.3 * R, 0.06 * R), c + (-0.2 * R, -0.06 * R), c + (0, -0.03 * R), c + (0.2 * R, -0.06 * R),
                            c + (0.3 * R, 0.06 * R), c + (0.12 * R, 0.08 * R), c + (0, 0.04 * R), c + (-0.12 * R, 0.08 * R)], n=6)
        hp.paint(L, shape, col, light=hp.lighter(col, 0.3), light_amt=0.1, tex=0.02, brush=0.3, brush_dir=0.0)
        hp.stroke(L, shape, 0.02 * D, INK, closed=True)


def _hat_head(L, cx, cy, R, s, turn, face, hat, hat_col, hair_col, specs, mustache_style, circle):
    """The rest of a head that wears one of HATS: hair at the back, brim shadow, face, mustache, glasses, outline, hat."""
    import cv2  # noqa: E402  (local: only needed for the clip mask)
    D = 2 * R
    back_view = face.startswith("back")

    def P(x, y):
        return (cx + s * x * R, cy + y * R)

    clip = np.zeros((L.cv.H, L.cv.W), np.float32)
    cv2.fillPoly(clip, [np.round(circle * hp.SS * 16).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 4)
    hc = hp.rgb(hair_col or "#2b211c")
    if back_view:  # seen from behind: hair covers the head below the hat, down to a hairline at the nape
        hair_shape = hp.catmull([P(-1.1, -0.6), P(-1.08, 0.2), P(-0.8, 0.74), P(0.0, 0.9), P(0.8, 0.74), P(1.08, 0.2), P(1.1, -0.6)], n=8)
    else:  # slicked hair at the back of the head, down to about the ear
        hair_shape = hp.catmull([P(-1.12, -0.62), P(-1.08, 0.02), P(-0.88, 0.24), P(-0.64, 0.06), P(-0.58, -0.28), P(-0.48, -0.62)], n=8)
    hp.paint(L, hair_shape, hc, hp.darker(hc, 0.6), hp.lighter(hc, 0.3), shade_amt=0.1, light_amt=0.06, tex=0.03, clip=clip, brush=0.45,
             brush_dir=math.pi / 2)
    for f in np.linspace(0.2, 0.8, 3):
        if back_view:
            a, b = P(-0.8 + 1.6 * f, -0.45), P(-0.6 + 1.2 * f, 0.4)
        else:
            a, b = P(-1.0 + 0.3 * f, -0.4), P(-0.95 + 0.2 * f, 0.05)
        hp.stroke(L, [a, b], 0.014 * D, hp.lighter(hc, 0.35), opacity=0.5, taper=0.4, clip=clip)
    # The brim's soft shadow across the forehead (just a thin one under a beret's or a flat cap's edge)
    sy, sh_h, sh_op = {"beret": (-0.68, 0.06, 0.45), "flatcap": (-0.52, 0.08, 0.5)}.get(hat, (-0.5, 0.12, 0.7))
    brim_lo = _arc(cx, cy, R, s, 0.05, sy, 1.3, 0.16, math.pi, 0, 30, tilt=0.035)
    sh = np.vstack((brim_lo, (brim_lo + (0, sh_h * R))[::-1]))
    hp.paint(L, sh, hp.darker(hc, 0.55) if back_view else hp.rgb("#cdb5ba"), tex=0.0, form=0.0, opacity=sh_op, clip=clip, brush=0.0)
    if not back_view:
        face_features(L, cx, cy, R, turn, face, hat)
        if mustache_style:
            paint_mustache(L, cx, cy, R, turn, mustache_style)
        if specs:
            glasses(L, cx, cy, R, turn, hat)
    hp.stroke(L, circle, HEAD_W * D, INK, closed=True, var=0.05)
    {"fedora": fedora, "bowler": bowler, "kepi": kepi, "slouch": slouch, "bush": bush, "m1": m1_helmet, "stahl": stahlhelm, "beret": beret,
     "flatcap": flatcap}[hat](L, cx, cy, R, s, hat_col)
    spec = FACES.get(face[:-6] if face.endswith("_blink") else face, {})
    if "sweat" in spec.get("extras", ()):
        sweat_drop(L, cx, cy, R, s)


# ---------- 1920s clothes (projects/eiffel-con) ----------
def _body_clip(L, poly):
    import cv2  # noqa: E402
    clip = np.zeros((L.cv.H, L.cv.W), np.float32)
    cv2.fillPoly(clip, [np.round(np.asarray(poly) * hp.SS * 16).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 4)
    return clip


def _jacket(x, y, D, hem=1.04):
    return hp.catmull([(x - 0.2 * D, y - 0.02 * D), (x - 0.39 * D, y + 0.05 * D), (x - 0.43 * D, y + 0.3 * D), (x - 0.41 * D, y + 0.75 * D),
                       (x - 0.39 * D, y + hem * D), (x, y + (hem + 0.03) * D), (x + 0.39 * D, y + hem * D), (x + 0.41 * D, y + 0.75 * D),
                       (x + 0.43 * D, y + 0.3 * D), (x + 0.39 * D, y + 0.05 * D), (x + 0.2 * D, y - 0.02 * D)], n=8)


def suit(L, T, D, col="#2f3440", shirt="#f1ece0", tie="#a8322c", stripes=False, square="#f4efe4"):
    """A 1920s single-breasted suit jacket: notched lapels over a white shirt and tie, two buttons, a pocket square
    and flapped pockets; `stripes` adds faint pinstripes."""
    col, shirt, tie = (hp.rgb(c) if isinstance(c, str) else c for c in (col, shirt, tie))
    x, y = T
    body = _jacket(x, y, D)
    shade = hp.darker(col, 0.62, 0.12)
    hp.paint(L, body, col, shade, hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.06, tex=0.05, brush=0.4, brush_dir=math.pi / 2)
    if stripes:
        clip = _body_clip(L, body)
        for xx in np.arange(x - 0.46 * D, x + 0.46 * D, 0.056 * D):
            hp.stroke(L, [(xx, y - 0.06 * D), (xx + 0.012 * D, y + 1.1 * D)], 0.008 * D, hp.lighter(col, 0.45), opacity=0.32, clip=clip)
    # Shirt in the V, its collar points and the tie
    vee = np.array([(x - 0.16 * D, y - 0.01 * D), (x + 0.16 * D, y - 0.01 * D), (x + 0.025 * D, y + 0.47 * D), (x - 0.025 * D, y + 0.47 * D)])
    hp.paint(L, vee, shirt, hp.darker(shirt, 0.82), shade_amt=0.12, tex=0.02, brush=0.15)
    tie_poly = np.array([(x - 0.03 * D, y + 0.07 * D), (x + 0.03 * D, y + 0.07 * D), (x + 0.048 * D, y + 0.4 * D), (x, y + 0.46 * D),
                         (x - 0.048 * D, y + 0.4 * D)])
    hp.paint(L, tie_poly, tie, hp.darker(tie, 0.68), hp.lighter(tie, 0.3), shade_amt=0.15, light_amt=0.08, tex=0.02, brush=0.0,
             ink=INK, ink_w=0.016 * D)
    knot = hp.rrect(x - 0.042 * D, y + 0.02 * D, x + 0.042 * D, y + 0.085 * D, 0.015 * D)
    hp.paint(L, knot, hp.darker(tie, 0.9), tex=0.0, brush=0.0, ink=INK, ink_w=0.016 * D)
    for side in (-1, 1):
        cp = np.array([(x + side * 0.15 * D, y - 0.02 * D), (x + side * 0.035 * D, y + 0.05 * D), (x + side * 0.12 * D, y + 0.1 * D)])
        hp.paint(L, cp, shirt, tex=0.0, brush=0.0, ink=INK, ink_w=0.014 * D)
    # Notched lapels down to the top button
    for side in (-1, 1):
        lapel = np.array([(x + side * 0.155 * D, y - 0.005 * D), (x + side * 0.3 * D, y + 0.05 * D), (x + side * 0.25 * D, y + 0.19 * D),
                          (x + side * 0.2 * D, y + 0.18 * D), (x + side * 0.03 * D, y + 0.48 * D)])
        hp.paint(L, lapel, hp.darker(col, 0.86), shade, shade_amt=0.12, tex=0.03, brush=0.2, ink=INK, ink_w=CLOTH_W * 0.75 * D)
    # The front edges: closed down to the lower button, then cut away to the hem
    hp.stroke(L, [(x, y + 0.48 * D), (x, y + 0.8 * D)], 0.016 * D, hp.darker(col, 0.45))
    for side in (-1, 1):
        hp.stroke(L, hp.quad((x, y + 0.8 * D), (x + side * 0.03 * D, y + 0.95 * D), (x + side * 0.1 * D, y + 1.05 * D)), 0.016 * D,
                  hp.darker(col, 0.45))
    for by in (0.56, 0.74):
        hp.paint(L, hp.ellipse(x, y + by * D, 0.024 * D, 0.024 * D, 16), hp.darker(col, 0.5), tex=0.0, brush=0.0, ink=INK, ink_w=0.01 * D)
    # Breast pocket with its square, and the flapped hip pockets
    px, py = x + 0.25 * D, y + 0.3 * D
    if square:
        sq = hp.rgb(square) if isinstance(square, str) else square
        hp.paint(L, np.array([(px - 0.07 * D, py), (px - 0.045 * D, py - 0.06 * D), (px - 0.01 * D, py - 0.02 * D), (px + 0.03 * D, py - 0.07 * D),
                              (px + 0.07 * D, py)]), sq, tex=0.0, brush=0.0, ink=INK, ink_w=0.012 * D)
    hp.stroke(L, [(px - 0.08 * D, py), (px + 0.08 * D, py - 0.006 * D)], 0.018 * D, hp.darker(col, 0.45))
    for side in (-1, 1):
        fx = x + side * 0.24 * D
        hp.paint(L, hp.rrect(fx - 0.1 * D, y + 0.78 * D, fx + 0.1 * D, y + 0.84 * D, 0.012 * D), hp.darker(col, 0.88), shade, shade_amt=0.1,
                 tex=0.02, brush=0.0, ink=hp.darker(col, 0.4), ink_w=0.012 * D)
    hp.stroke(L, body, CLOTH_W * D, INK, closed=True, var=0.05)
    return y + 1.04 * D


def sweater_vest(L, T, D, col="#34508a", shirt="#f1ece0", tie="#c9a24e"):
    """A 1930s student look: a knitted V-neck sweater vest over a white shirt and tie, with ribbed armholes and hem."""
    col, shirt, tie = (hp.rgb(c) if isinstance(c, str) else c for c in (col, shirt, tie))
    x, y = T
    body = _jacket(x, y, D, hem=1.0)
    hp.paint(L, body, shirt, hp.darker(shirt, 0.8), hp.lighter(shirt, 0.2), shade_amt=0.14, light_amt=0.05, tex=0.03, brush=0.3,
             brush_dir=math.pi / 2)
    tie_poly = np.array([(x - 0.03 * D, y + 0.07 * D), (x + 0.03 * D, y + 0.07 * D), (x + 0.045 * D, y + 0.5 * D), (x, y + 0.56 * D),
                         (x - 0.045 * D, y + 0.5 * D)])
    hp.paint(L, tie_poly, tie, hp.darker(tie, 0.68), hp.lighter(tie, 0.3), shade_amt=0.15, light_amt=0.08, tex=0.02, brush=0.0,
             ink=INK, ink_w=0.016 * D)
    hp.paint(L, hp.rrect(x - 0.042 * D, y + 0.02 * D, x + 0.042 * D, y + 0.085 * D, 0.015 * D), hp.darker(tie, 0.9), tex=0.0, brush=0.0,
             ink=INK, ink_w=0.016 * D)
    for side in (-1, 1):
        cp = np.array([(x + side * 0.15 * D, y - 0.02 * D), (x + side * 0.035 * D, y + 0.05 * D), (x + side * 0.13 * D, y + 0.11 * D)])
        hp.paint(L, cp, shirt, tex=0.0, brush=0.0, ink=INK, ink_w=0.014 * D)
    # The vest: V-neck down to mid-chest, armholes cut in from the shoulders, ending in a ribbed band at the hip
    vest = hp.catmull([(x - 0.15 * D, y + 0.01 * D), (x - 0.02 * D, y + 0.42 * D), (x + 0.02 * D, y + 0.42 * D), (x + 0.15 * D, y + 0.01 * D),
                       (x + 0.27 * D, y + 0.04 * D), (x + 0.3 * D, y + 0.2 * D), (x + 0.4 * D, y + 0.36 * D), (x + 0.4 * D, y + 0.96 * D),
                       (x, y + 1.0 * D), (x - 0.4 * D, y + 0.96 * D), (x - 0.4 * D, y + 0.36 * D), (x - 0.3 * D, y + 0.2 * D),
                       (x - 0.27 * D, y + 0.04 * D)], n=6)
    shade = hp.darker(col, 0.62, 0.12)
    hp.paint(L, vest, col, shade, hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.06, tex=0.05, brush=0.45, brush_dir=math.pi / 2)
    clip = _body_clip(L, vest)
    for xx in np.arange(x - 0.42 * D, x + 0.42 * D, 0.045 * D):   # knit ribs
        hp.stroke(L, [(xx, y), (xx, y + 1.0 * D)], 0.01 * D, hp.darker(col, 0.72), opacity=0.45, clip=clip)
    band = np.array([(x - 0.41 * D, y + 0.86 * D), (x + 0.41 * D, y + 0.86 * D), (x + 0.4 * D, y + 0.96 * D), (x, y + 1.0 * D),
                     (x - 0.4 * D, y + 0.96 * D)])
    hp.paint(L, band, hp.darker(col, 0.85), shade, shade_amt=0.12, tex=0.02, brush=0.0, clip=clip)
    for xx in np.arange(x - 0.39 * D, x + 0.4 * D, 0.03 * D):
        hp.stroke(L, [(xx, y + 0.87 * D), (xx, y + 0.99 * D)], 0.008 * D, hp.darker(col, 0.55), opacity=0.7, clip=clip)
    hp.stroke(L, hp.catmull([(x - 0.15 * D, y + 0.01 * D), (x, y + 0.43 * D), (x + 0.15 * D, y + 0.01 * D)], closed=False, n=8), 0.035 * D,
              hp.darker(col, 0.8))
    hp.stroke(L, vest, CLOTH_W * D, INK, closed=True, var=0.05)
    hp.stroke(L, body, CLOTH_W * D, INK, closed=True, var=0.05)
    return y + 1.0 * D


def dress(L, T, D, col="#e8e2d4", collar="#f6f3ec", sash=None, apron=None, length=1.32, back=False):
    """A 1910s dress for a girl or a woman (projects/cottingley): a fitted bodice with a wide round collar, little puffed
    shoulders, a skirt flaring to below the knee (length in D from the neck), an optional sash at the waist and an
    optional pinafore apron over the front. back=True draws it from behind: no buttons or apron, a seam down the
    back, and the collar as one rounded band across the shoulders."""
    col, collar = (hp.rgb(c) if isinstance(c, str) else c for c in (col, collar))
    x, y = T
    ln = length
    body = hp.catmull([(x - 0.18 * D, y - 0.02 * D), (x - 0.32 * D, y + 0.06 * D), (x - 0.36 * D, y + 0.3 * D), (x - 0.31 * D, y + 0.62 * D),
                       (x - 0.42 * D, y + 0.95 * D), (x - 0.53 * D, y + ln * D), (x, y + (ln + 0.04) * D), (x + 0.53 * D, y + ln * D),
                       (x + 0.42 * D, y + 0.95 * D), (x + 0.31 * D, y + 0.62 * D), (x + 0.36 * D, y + 0.3 * D), (x + 0.32 * D, y + 0.06 * D),
                       (x + 0.18 * D, y - 0.02 * D)], n=8)
    shade = hp.darker(col, 0.72, 0.1)
    hp.paint(L, body, col, shade, hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.06, tex=0.05, brush=0.4, brush_dir=math.pi / 2)
    clip = _body_clip(L, body)
    for f in (-0.34, -0.14, 0.06, 0.26):   # the skirt's folds
        hp.stroke(L, hp.quad((x + f * 0.55 * D, y + 0.7 * D), (x + f * 0.8 * D, y + 1.0 * D), (x + f * 1.05 * D, y + (ln - 0.02) * D), 12),
                  0.016 * D, hp.darker(col, 0.62), opacity=0.55, taper=0.3, clip=clip)
    hp.stroke(L, hp.quad((x - 0.5 * D, y + (ln - 0.08) * D), (x, y + (ln - 0.04) * D), (x + 0.5 * D, y + (ln - 0.08) * D)), 0.014 * D,
              hp.darker(col, 0.6), opacity=0.6, clip=clip)
    if sash:
        sc = hp.rgb(sash) if isinstance(sash, str) else sash
        band = np.array([(x - 0.33 * D, y + 0.56 * D), (x + 0.33 * D, y + 0.56 * D), (x + 0.32 * D, y + 0.66 * D), (x - 0.32 * D, y + 0.66 * D)])
        hp.paint(L, band, sc, hp.darker(sc, 0.7), hp.lighter(sc, 0.3), shade_amt=0.15, tex=0.02, brush=0.0, clip=clip)
        bow = hp.catmull([(x + 0.18 * D, y + 0.61 * D), (x + 0.3 * D, y + 0.55 * D), (x + 0.32 * D, y + 0.68 * D)], n=6)
        hp.paint(L, bow, sc, hp.darker(sc, 0.7), tex=0.02, brush=0.0, ink=INK, ink_w=0.012 * D)
    else:
        hp.stroke(L, hp.quad((x - 0.32 * D, y + 0.62 * D), (x, y + 0.64 * D), (x + 0.32 * D, y + 0.62 * D)), 0.014 * D, hp.darker(col, 0.6),
                  opacity=0.7, clip=clip)
    if back:   # the seam down the back of the bodice
        hp.stroke(L, [(x, y + 0.16 * D), (x, y + 0.6 * D)], 0.012 * D, hp.darker(col, 0.6), opacity=0.7, clip=clip)
    else:
        for by in (0.2, 0.33, 0.46):   # buttons down the bodice
            hp.paint(L, hp.ellipse(x, y + by * D, 0.017 * D, 0.017 * D, 12), hp.darker(col, 0.55), tex=0.0, brush=0.0)
    if apron and not back:
        ac = hp.rgb(apron) if isinstance(apron, str) else apron
        pin = hp.catmull([(x - 0.17 * D, y + 0.22 * D), (x + 0.17 * D, y + 0.22 * D), (x + 0.19 * D, y + 0.6 * D), (x + 0.33 * D, y + 0.68 * D),
                          (x + 0.36 * D, y + (ln - 0.12) * D), (x, y + (ln - 0.09) * D), (x - 0.36 * D, y + (ln - 0.12) * D),
                          (x - 0.33 * D, y + 0.68 * D), (x - 0.19 * D, y + 0.6 * D)], n=6)
        hp.paint(L, pin, ac, hp.darker(ac, 0.75, 0.1), hp.lighter(ac, 0.3), shade_amt=0.12, light_amt=0.05, tex=0.05, ink=INK,
                 ink_w=CLOTH_W * 0.8 * D)
        for side in (-1, 1):
            hp.stroke(L, hp.quad((x + side * 0.15 * D, y + 0.23 * D), (x + side * 0.17 * D, y + 0.1 * D), (x + side * 0.22 * D, y + 0.02 * D)),
                      0.03 * D, hp.darker(ac, 0.8))
    for side in (-1, 1):   # the puffed shoulders, where the arms come out
        puff = hp.ellipse(x + side * 0.32 * D, y + 0.12 * D, 0.11 * D, 0.09 * D, 30)
        hp.paint(L, puff, col, shade, hp.lighter(col, 0.3), shade_amt=0.2, light_amt=0.06, tex=0.03, brush=0.0, ink=INK, ink_w=CLOTH_W * 0.8 * D)
    if back:   # the collar from behind: one rounded band across the shoulders
        band = hp.catmull([(x - 0.29 * D, y + 0.07 * D), (x - 0.16 * D, y - 0.02 * D), (x + 0.16 * D, y - 0.02 * D), (x + 0.29 * D, y + 0.07 * D),
                           (x + 0.2 * D, y + 0.19 * D), (x, y + 0.22 * D), (x - 0.2 * D, y + 0.19 * D)], n=8)
        hp.paint(L, band, collar, hp.darker(collar, 0.85), shade_amt=0.12, tex=0.02, brush=0.0, ink=INK, ink_w=0.016 * D)
    for side in ((-1, 1) if not back else ()):   # the wide round collar
        lobe = hp.catmull([(x, y + 0.03 * D), (x + side * 0.16 * D, y - 0.02 * D), (x + side * 0.29 * D, y + 0.07 * D),
                           (x + side * 0.24 * D, y + 0.2 * D), (x + side * 0.05 * D, y + 0.17 * D)], n=8)
        hp.paint(L, lobe, collar, hp.darker(collar, 0.85), shade_amt=0.12, tex=0.02, brush=0.0, ink=INK, ink_w=0.016 * D)
    hp.stroke(L, body, CLOTH_W * D, INK, closed=True, var=0.05)
    return y + ln * D


def tunic(L, T, D, col="#2a3352", buttons="#d9b04a"):
    """A policeman's tunic: a high collar, two rows of brass buttons, chest pockets and a belt."""
    col, buttons = (hp.rgb(c) if isinstance(c, str) else c for c in (col, buttons))
    x, y = T
    body = _jacket(x, y, D)
    shade = hp.darker(col, 0.62, 0.12)
    hp.paint(L, body, col, shade, hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.06, tex=0.05, brush=0.4, brush_dir=math.pi / 2,
             ink=INK, ink_w=CLOTH_W * D)
    hp.paint(L, hp.rrect(x - 0.17 * D, y - 0.05 * D, x + 0.17 * D, y + 0.07 * D, 0.03 * D), hp.darker(col, 0.85), shade, shade_amt=0.12,
             tex=0.02, brush=0.0, ink=INK, ink_w=CLOTH_W * 0.8 * D)
    for side in (-1, 1):
        hp.paint(L, hp.rrect(x + side * 0.13 * D - 0.025 * D, y - 0.03 * D, x + side * 0.13 * D + 0.025 * D, y + 0.05 * D, 0.01 * D),
                 hp.rgb("#c23b30"), tex=0.0, brush=0.0)
        hp.paint(L, hp.rrect(x + side * 0.23 * D - 0.08 * D, y + 0.2 * D, x + side * 0.23 * D + 0.08 * D, y + 0.27 * D, 0.012 * D),
                 hp.darker(col, 0.86), shade, shade_amt=0.1, tex=0.02, brush=0.0, ink=hp.darker(col, 0.4), ink_w=0.012 * D)
        for by in (0.17, 0.33, 0.49):
            hp.paint(L, hp.ellipse(x + side * 0.075 * D, y + by * D, 0.022 * D, 0.022 * D, 16), buttons, hp.darker(buttons, 0.6),
                     hp.lighter(buttons, 0.5), shade_amt=0.25, light_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=0.01 * D)
    belt = np.array([(x - 0.42 * D, y + 0.6 * D), (x + 0.42 * D, y + 0.6 * D), (x + 0.42 * D, y + 0.68 * D), (x - 0.42 * D, y + 0.68 * D)])
    hp.paint(L, belt, hp.rgb("#1d1a1c"), light=hp.rgb("#4a4448"), light_amt=0.15, tex=0.0, brush=0.0, clip=_body_clip(L, body))
    hp.paint(L, hp.rrect(x - 0.05 * D, y + 0.585 * D, x + 0.05 * D, y + 0.695 * D, 0.01 * D), buttons, hp.darker(buttons, 0.6),
             shade_amt=0.2, tex=0.0, brush=0.0, ink=INK, ink_w=0.012 * D)
    hp.stroke(L, [(x, y + 0.07 * D), (x, y + 1.06 * D)], 0.014 * D, hp.darker(col, 0.45))
    hp.stroke(L, body, CLOTH_W * D, INK, closed=True, var=0.05)
    return y + 1.04 * D


def field_jacket(L, T, D, col="#6f6a45", collar=None, belt="#a8996a", buckle="#b8a060", pockets=2):
    """A WWII field jacket or tunic: a pointed collar open at the throat, a buttoned front, flapped chest pockets (and
    flapped lower pockets with pockets=4) and a belt at the waist. No badges or insignia."""
    col, belt, buckle = (hp.rgb(c) if isinstance(c, str) else c for c in (col, belt, buckle))
    collar = hp.darker(col, 0.8) if collar is None else (hp.rgb(collar) if isinstance(collar, str) else collar)
    x, y = T
    body = _jacket(x, y, D)
    shade = hp.darker(col, 0.62, 0.12)
    hp.paint(L, body, col, shade, hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.06, tex=0.07, brush=0.4, brush_dir=math.pi / 2)
    clip = _body_clip(L, body)
    # The shirt showing at the open throat, then the collar's two points
    hp.paint(L, np.array([(x - 0.12 * D, y - 0.01 * D), (x + 0.12 * D, y - 0.01 * D), (x, y + 0.17 * D)]), hp.darker(col, 0.7), tex=0.0,
             brush=0.0)
    for side in (-1, 1):
        pt = np.array([(x + side * 0.2 * D, y - 0.03 * D), (x + side * 0.03 * D, y + 0.0 * D), (x + side * 0.02 * D, y + 0.17 * D),
                       (x + side * 0.14 * D, y + 0.2 * D), (x + side * 0.28 * D, y + 0.06 * D)])
        hp.paint(L, pt, collar, hp.darker(collar, 0.65), shade_amt=0.12, tex=0.04, brush=0.2, ink=INK, ink_w=CLOTH_W * 0.75 * D)
    # The buttoned front
    hp.stroke(L, [(x, y + 0.17 * D), (x, y + 1.04 * D)], 0.016 * D, hp.darker(col, 0.45))
    for by in (0.3, 0.46, 0.8, 0.94):
        hp.paint(L, hp.ellipse(x + 0.02 * D, y + by * D, 0.022 * D, 0.022 * D, 16), hp.darker(col, 0.6), tex=0.0, brush=0.0, ink=INK,
                 ink_w=0.01 * D)
    # Flapped pockets
    rows = [(0.3, 0.17, 0.15)] + ([(0.74, 0.2, 0.2)] if pockets >= 4 else [])
    for py, pw, ph in rows:
        for side in (-1, 1):
            px = x + side * 0.23 * D
            hp.paint(L, hp.rrect(px - pw / 2 * D, y + py * D, px + pw / 2 * D, y + (py + ph) * D, 0.015 * D), hp.darker(col, 0.92), shade,
                     shade_amt=0.1, tex=0.03, brush=0.0, ink=hp.darker(col, 0.4), ink_w=0.012 * D, clip=clip)
            flap = np.array([(px - pw / 2 * D, y + (py - 0.01) * D), (px + pw / 2 * D, y + (py - 0.01) * D), (px + pw / 2 * D, y + (py + 0.05) * D),
                             (px, y + (py + 0.075) * D), (px - pw / 2 * D, y + (py + 0.05) * D)])
            hp.paint(L, flap, hp.darker(col, 0.86), shade, shade_amt=0.1, tex=0.03, brush=0.0, ink=INK, ink_w=0.012 * D, clip=clip)
            hp.paint(L, hp.ellipse(px, y + (py + 0.045) * D, 0.016 * D, 0.016 * D, 12), hp.darker(col, 0.6), tex=0.0, brush=0.0)
    # The belt and its plain buckle
    hp.paint(L, np.array([(x - 0.44 * D, y + 0.6 * D), (x + 0.44 * D, y + 0.6 * D), (x + 0.44 * D, y + 0.68 * D), (x - 0.44 * D, y + 0.68 * D)]),
             belt, hp.darker(belt, 0.6), shade_amt=0.12, tex=0.04, brush=0.0, clip=clip)
    hp.paint(L, hp.rrect(x - 0.055 * D, y + 0.585 * D, x + 0.055 * D, y + 0.695 * D, 0.012 * D), buckle, hp.darker(buckle, 0.6),
             hp.lighter(buckle, 0.4), shade_amt=0.2, light_amt=0.15, tex=0.0, brush=0.0, ink=INK, ink_w=0.012 * D)
    hp.stroke(L, body, CLOTH_W * D, INK, closed=True, var=0.05)
    return y + 1.04 * D


def prison_shirt(L, T, D, col="#8a97ab", patch=True):
    """A plain work shirt: pointed collar, button placket and a chest pocket; `patch` adds a prison number patch."""
    col = hp.rgb(col) if isinstance(col, str) else col
    x, y = T
    body = _jacket(x, y, D, hem=1.0)
    shade = hp.darker(col, 0.66, 0.1)
    hp.paint(L, body, col, shade, hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.06, tex=0.05, brush=0.4, brush_dir=math.pi / 2,
             ink=INK, ink_w=CLOTH_W * D)
    for side in (-1, 1):
        cp = np.array([(x + side * 0.02 * D, y + 0.02 * D), (x + side * 0.19 * D, y - 0.03 * D), (x + side * 0.15 * D, y + 0.14 * D)])
        hp.paint(L, cp, hp.lighter(col, 0.15), shade, shade_amt=0.1, tex=0.0, brush=0.0, ink=INK, ink_w=0.016 * D)
    hp.stroke(L, [(x, y + 0.06 * D), (x, y + 1.02 * D)], 0.016 * D, hp.darker(col, 0.5))
    for by in (0.2, 0.4, 0.6, 0.8):
        hp.paint(L, hp.ellipse(x + 0.025 * D, y + by * D, 0.016 * D, 0.016 * D, 12), hp.rgb("#e8e4da"), tex=0.0, brush=0.0, ink=INK,
                 ink_w=0.008 * D)
    hp.paint(L, hp.rrect(x + 0.12 * D, y + 0.22 * D, x + 0.3 * D, y + 0.38 * D, 0.012 * D), hp.darker(col, 0.92), shade, shade_amt=0.1,
             tex=0.02, brush=0.0, ink=hp.darker(col, 0.45), ink_w=0.012 * D)
    if patch:
        tag = hp.rrect(x - 0.32 * D, y + 0.24 * D, x - 0.1 * D, y + 0.34 * D, 0.01 * D)
        hp.paint(L, tag, hp.rgb("#f1ede2"), tex=0.0, brush=0.0, ink=INK, ink_w=0.01 * D)
        for k in range(4):
            hp.stroke(L, [(x - 0.29 * D + k * 0.045 * D, y + 0.27 * D), (x - 0.26 * D + k * 0.045 * D, y + 0.31 * D)], 0.012 * D, INK)
    return y + 1.0 * D


def labcoat(L, T, D, col="#eef0f3", shirt="#9cc2e6", tie="#3c4f78"):
    """A scientist's white coat over a pale blue shirt and tie: longer than a hoodie, open in a V at the neck."""
    col, shirt, tie = (hp.rgb(c) for c in (col, shirt, tie))
    x, y = T
    body = hp.catmull([(x - 0.2 * D, y - 0.02 * D), (x - 0.36 * D, y + 0.06 * D), (x - 0.41 * D, y + 0.32 * D), (x - 0.42 * D, y + 0.8 * D),
                       (x - 0.45 * D, y + 1.28 * D), (x, y + 1.3 * D), (x + 0.45 * D, y + 1.28 * D), (x + 0.42 * D, y + 0.8 * D),
                       (x + 0.41 * D, y + 0.32 * D), (x + 0.36 * D, y + 0.06 * D), (x + 0.2 * D, y - 0.02 * D)], n=8)
    shade = hp.mix(hp.darker(col, 0.78, 0.0), hp.rgb("#9aa6b8"), 0.4)
    hp.paint(L, body, col, shade, hp.rgb("#ffffff"), shade_amt=0.16, light_amt=0.05, tex=0.04, ink=INK, ink_w=CLOTH_W * D)
    vee = np.array([(x - 0.15 * D, y + 0.0 * D), (x + 0.15 * D, y + 0.0 * D), (x + 0.02 * D, y + 0.5 * D), (x - 0.02 * D, y + 0.5 * D)])
    hp.paint(L, vee, shirt, hp.darker(shirt, 0.75), shade_amt=0.12, tex=0.03, brush=0.2)
    tie_poly = np.array([(x - 0.035 * D, y + 0.05 * D), (x + 0.035 * D, y + 0.05 * D), (x + 0.05 * D, y + 0.4 * D), (x, y + 0.47 * D),
                         (x - 0.05 * D, y + 0.4 * D)])
    hp.paint(L, tie_poly, tie, hp.darker(tie, 0.7), shade_amt=0.15, tex=0.02, brush=0.0, ink=INK, ink_w=0.016 * D)
    for side in (-1, 1):
        lapel = np.array([(x + side * 0.15 * D, y - 0.01 * D), (x + side * 0.27 * D, y + 0.04 * D), (x + side * 0.12 * D, y + 0.3 * D),
                          (x + side * 0.03 * D, y + 0.52 * D)])
        hp.paint(L, lapel, hp.darker(col, 0.93), shade, shade_amt=0.12, tex=0.03, ink=INK, ink_w=CLOTH_W * 0.8 * D)
        pk = hp.rrect(x + side * 0.12 * D - 0.1 * D, y + 0.82 * D, x + side * 0.12 * D + 0.1 * D, y + 1.0 * D, 0.02 * D)
        hp.paint(L, pk, hp.darker(col, 0.95), shade, shade_amt=0.1, tex=0.02, ink=hp.darker(col, 0.55), ink_w=0.014 * D)
    hp.stroke(L, [(x, y + 0.52 * D), (x, y + 1.29 * D)], 0.016 * D, hp.darker(col, 0.6))
    # A pen in the breast pocket
    px = x - 0.24 * D
    hp.stroke(L, [(px, y + 0.3 * D), (px, y + 0.42 * D)], 0.03 * D, hp.rgb("#2f6fb3"))
    hp.stroke(L, hp.quad((x - 0.32 * D, y + 0.4 * D), (x - 0.24 * D, y + 0.42 * D), (x - 0.16 * D, y + 0.4 * D)), 0.016 * D, hp.darker(col, 0.55))
    return y + 1.28 * D


# ---------- hair ----------
# Natural cartoon hair, as in RicksClips (the creator rejected spiky "sea urchin" hair): one smooth shape that hugs
# the skull with a little volume on top, falling from a parting near the back of the crown. The fringe sweeps across
# the forehead toward the side he faces and ends in a soft point at the temple, and the hair covers the back of the
# head down to ear level. What makes it ours: visible brush strokes that follow the way the hair falls, a few thin
# strand lines and a broken highlight on the side facing the light.
HAIR = {"base": hp.rgb("#563620"), "shade": hp.rgb("#311d11"), "light": hp.rgb("#86583a"), "strand": hp.rgb("#2a180d"),
        "shine": hp.rgb("#b27d4f")}

# Styles, in head-local units of R from the head's centre, +x toward the side he faces, y down:
#  "outer"    the hair's outer edge as (angle in degrees, radius), from the nape over the top to the fringe tip
#  "hairline" points from the fringe tip back across the forehead and down the side of the head to the nape;
#             points flagged 1 are soft lock tips, the rest of the line is smoothed
#  "flow"     the way the hair falls, as curves (root at the parting, bend, end); the brush strokes follow them
#  "strands"  thin lines between locks, as curves from near the parting toward the hairline
HAIRSTYLES = {
    # Side-swept: soft volume at the front of the crown and a fringe that sweeps across the forehead in one smooth
    # S-curve toward the side he faces, ending in a soft point at the temple
    "swept": {
        "outer": [(165, 1.0), (185, 1.06), (210, 1.12), (235, 1.17), (260, 1.21), (285, 1.25), (300, 1.25),
                  (315, 1.2), (330, 1.12), (342, 1.04), (350, 0.96)],
        "hairline": [(0.84, -0.26), (0.68, -0.34), (0.5, -0.4), (0.3, -0.45), (0.1, -0.5), (-0.1, -0.57),
                     (-0.3, -0.63), (-0.5, -0.62), (-0.64, -0.48), (-0.73, -0.24), (-0.8, 0.0), (-0.88, 0.18)],
        "flow": [((-0.34, -1.06), (0.5, -1.3), (0.95, -0.2)),
                 ((-0.38, -1.0), (0.3, -1.0), (0.5, -0.4)),
                 ((-0.42, -0.96), (-0.02, -0.82), (0.14, -0.5)),
                 ((-0.44, -0.94), (-0.5, -0.78), (-0.62, -0.5)),
                 ((-0.34, -1.08), (-0.85, -1.18), (-1.04, -0.45)),
                 ((-0.42, -1.0), (-0.98, -0.86), (-0.95, 0.2)),
                 ((-0.3, -1.1), (0.3, -1.42), (1.05, -0.72))],
        "strands": [((-0.3, -1.04), (0.38, -1.08), (0.62, -0.42)),
                    ((-0.36, -0.98), (0.05, -0.9), (0.22, -0.52)),
                    ((-0.28, -1.1), (0.25, -1.3), (0.85, -0.86)),
                    ((-0.36, -1.06), (-0.8, -1.12), (-0.98, -0.5)),
                    ((-0.46, -0.98), (-0.9, -0.8), (-0.9, 0.05))],
    },
    # Long: straight hair to the shoulders, a soft fringe of bangs above the brows, a lock framing the face on the side
    # she faces, and the rest falling down behind
    "long": {
        "outer": [(118, 1.36), (132, 1.38), (148, 1.34), (165, 1.26), (190, 1.2), (220, 1.17), (250, 1.17), (270, 1.19),
                  (290, 1.19), (315, 1.15), (340, 1.12), (360, 1.12), (380, 1.15), (400, 1.21), (413, 1.27)],
        "hairline": [(0.64, 0.92, 1), (0.63, 0.55), (0.66, 0.15), (0.7, -0.18), (0.62, -0.33, 1), (0.48, -0.38), (0.32, -0.41),
                     (0.16, -0.44), (0.0, -0.45), (-0.16, -0.45), (-0.32, -0.43), (-0.48, -0.39), (-0.6, -0.3, 1), (-0.7, -0.08),
                     (-0.73, 0.25), (-0.69, 0.6), (-0.63, 0.92), (-0.6, 1.1)],
        "flow": [((0.15, -1.15), (0.85, -0.9), (1.0, 0.7)),
                 ((0.1, -1.1), (0.45, -0.8), (0.45, -0.4)),
                 ((0.02, -1.1), (-0.05, -0.8), (-0.12, -0.45)),
                 ((-0.05, -1.12), (-0.45, -0.88), (-0.52, -0.38)),
                 ((0.0, -1.18), (-0.95, -1.0), (-1.18, 0.25)),
                 ((-0.2, -1.15), (-1.25, -0.55), (-1.12, 1.35)),
                 ((-0.4, -1.0), (-0.95, 0.0), (-0.8, 1.4))],
        "strands": [((0.12, -1.08), (0.7, -0.85), (0.86, 0.45)),
                    ((0.05, -1.06), (0.25, -0.75), (0.22, -0.46)),
                    ((-0.05, -1.08), (-0.3, -0.78), (-0.34, -0.44)),
                    ((-0.12, -1.12), (-1.0, -0.8), (-1.14, 0.6)),
                    ((-0.3, -1.05), (-0.95, -0.2), (-0.92, 1.2))],
    },
}


def _puff_style():
    """Natural hair pulled back into a big round puff at the top of the head, its edge a ring of small curls."""
    outer = []
    cx, cy, rho = -0.12, -1.38, 0.66   # the puff: a round bun just behind the top of the head
    for a in range(150, 361, 4):
        th = math.radians(a)
        dx, dy = math.cos(th), math.sin(th)
        cd = cx * dx + cy * dy
        disc = cd * cd - (cx * cx + cy * cy) + rho * rho
        r = max(1.07, cd + math.sqrt(disc)) if disc >= 0 else 1.07
        curl = 0.06 if r > 1.2 else 0.025   # a ring of small curls along the edge
        outer.append((a, r + (curl if (a // 4) % 2 == 0 else -curl * 0.4)))
    flow = [((0.75, -0.45), (0.45, -0.85), (0.05, -1.2)), ((0.3, -0.6), (0.05, -0.95), (-0.2, -1.25)),
            ((-0.25, -0.62), (-0.35, -0.95), (-0.4, -1.3)), ((-0.7, -0.35), (-0.8, -0.75), (-0.6, -1.15)),
            ((-0.15, -1.55), (0.35, -1.75), (0.3, -1.45)), ((-0.55, -1.5), (-0.2, -1.95), (0.15, -1.85))]
    strands = [((0.6, -0.55), (0.3, -0.85), (0.0, -1.12)), ((-0.2, -0.65), (-0.3, -0.9), (-0.32, -1.15)),
               ((-0.35, -1.45), (-0.05, -1.75), (0.25, -1.62)), ((-0.6, -1.25), (-0.5, -1.6), (-0.2, -1.7))]
    return {"outer": outer,
            "hairline": [(0.92, -0.32), (0.72, -0.46), (0.5, -0.55), (0.25, -0.6), (0.0, -0.62), (-0.25, -0.6), (-0.5, -0.52),
                         (-0.68, -0.36), (-0.78, -0.12), (-0.86, 0.1), (-0.92, 0.24)],
            "flow": flow, "strands": strands}


HAIRSTYLES["puff"] = _puff_style()


def _hair_outline(st):
    """The hair shape in head-local units: the outer edge, then the hairline back to the nape. The ends of the outer
    edge (the fringe tip and the nape) and the flagged hairline points stay as soft corners."""
    ang = np.radians(np.arange(st["outer"][0][0], st["outer"][-1][0] + 1e-6, 2.0))
    rad = np.interp(np.degrees(ang), [a for a, _ in st["outer"]], [r for _, r in st["outer"]])
    outer = np.stack((rad * np.cos(ang), rad * np.sin(ang)), 1)
    pts = [tuple(outer[-1]) + (1,)] + [tuple(p) for p in st["hairline"]] + [tuple(outer[0]) + (1,)]
    corners = [i for i, p in enumerate(pts) if len(p) == 3]
    line = []
    for a, b in zip(corners, corners[1:]):
        seg = [p[:2] for p in pts[a:b + 1]]
        line.append(hp.catmull(seg, closed=False, n=8)[:-1] if len(seg) > 2 else np.array(seg[:-1], float))
    return np.vstack([outer[:-1]] + line)


def hair(L, cx, cy, R, s, col=None, style="swept"):
    """Paints the hair over a head at (cx, cy) with radius R, facing side s (+1 right, -1 left)."""
    st = HAIRSTYLES[style]
    pal = dict(HAIR)
    if col is not None:
        base = hp.rgb(col) if isinstance(col, str) else col
        pal.update(base=base, shade=hp.darker(base, 0.58, 0.1), light=hp.lighter(base, 0.3),
                   strand=hp.darker(base, 0.48), shine=hp.lighter(base, 0.5))
    D = 2 * R

    def S(p):  # head-local points to the screen
        p = np.asarray(p, np.float64).reshape(-1, 2)
        return np.stack((cx + s * p[:, 0] * R, cy + p[:, 1] * R), 1)

    shape = S(_hair_outline(st))
    scr = [S(hp.quad(*c, 32)) for c in st["flow"]]
    allp = np.vstack(scr)
    tang = np.vstack([np.gradient(c, axis=0) for c in scr])
    flow_ang = np.arctan2(tang[:, 1], tang[:, 0])

    def flow(X, Y):  # the stroke angle at each point: the direction of the nearest flow curve
        d2 = (np.asarray(X)[:, None] - allp[None, :, 0]) ** 2 + (np.asarray(Y)[:, None] - allp[None, :, 1]) ** 2
        return flow_ang[np.argmin(d2, axis=1)]

    # The soft shadow the hair throws on the face, away from the light, kept inside the head's outline
    import cv2  # noqa: E402  (local: only needed for these masks)
    clip = np.zeros((L.cv.H, L.cv.W), np.float32)
    ring = hp.ellipse(cx, cy, R * (1 - HEAD_W), R * (1 - HEAD_W), 140)
    cv2.fillPoly(clip, [np.round(ring * hp.SS * 16).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 4)
    hp.paint(L, shape - L.cv.light * 0.1 * R, hp.rgb("#cdb5ba"), opacity=0.55, clip=clip, tex=0.0, form=0.0, brush=0.0)
    # The hair itself, with brush strokes that follow the flow
    hp.paint(L, shape, pal["base"], pal["shade"], pal["light"], shade_amt=0.12, light_amt=0.09, tex=0.03, form=0.14,
             brush=0.5, brush_size=0.24 * R, brush_flow=flow)
    # Highlights and strand lines stay inside the hair, clear of its outline
    inside = np.zeros((L.cv.H, L.cv.W), np.float32)
    cv2.fillPoly(inside, [np.round(shape * hp.SS * 16).astype(np.int32).reshape(-1, 1, 2)], 1.0, cv2.LINE_AA, 4)
    k = 2 * int(0.6 * HEAD_W * D * hp.SS) + 1
    inside = cv2.erode(inside, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    # A broken highlight band just inside the outline, across the side of the hair facing the light: short strokes
    # laid along the flow, a little uneven in length and strength, with a few gaps
    ld = L.cv.light
    th0 = math.atan2(ld[1], ld[0])
    oa = np.radians([a for a, _ in st["outer"]])
    orad = [r for _, r in st["outer"]]
    rng = np.random.default_rng(7)
    for th in np.arange(th0 - 0.95, th0 + 0.8, 0.14):
        loc = math.atan2(math.sin(th), s * math.cos(th)) % (2 * math.pi)  # the same direction in head-local terms
        if not oa[0] <= loc <= oa[-1] or rng.random() < 0.25:
            continue
        rb = float(np.interp(loc, oa, orad)) - rng.uniform(0.17, 0.26)
        p = np.array((cx + rb * R * math.cos(th), cy + rb * R * math.sin(th)))
        phi = float(flow(p[:1], p[1:])[0])
        half = 0.5 * rng.uniform(0.14, 0.28) * R * np.array((math.cos(phi), math.sin(phi)))
        hp.stroke(L, [p - half, p + half], rng.uniform(0.032, 0.045) * D, pal["shine"], taper=0.5,
                  opacity=float(rng.uniform(0.26, 0.44)), clip=inside)
    # Thin strand lines between the locks, fading out at both ends
    for c in (S(hp.quad(*c, 32)) for c in st["strands"]):
        hp.stroke(L, c[int(0.16 * len(c)):int(0.88 * len(c))], 0.016 * D, pal["strand"], taper=0.4, opacity=0.6, clip=inside)
    hp.stroke(L, shape, HEAD_W * D, INK, closed=True, var=0.05)


def cap_shape(L, cx, cy, R, s, edge, col):
    p1, p2 = edge[0], edge[-1]
    # A tall, puffy crown (it rises about half a head above the skull, as measured on the reference caps), running
    # from the face-side end of the edge up over the top and down the back of the head
    crown_pts = [(0.97, -0.5), (1.03, -0.84), (0.76, -1.2), (0.2, -1.42), (-0.42, -1.38), (-0.95, -1.06), (-1.2, -0.6), (-1.16, -0.25), (-1.0, 0.02)]
    arc = hp.catmull([(cx + s * x * R, cy + y * R) for x, y in crown_pts], closed=False, n=10)
    crown = np.vstack((edge, arc[1:-1]))
    lw = HEAD_W * 2 * R
    hp.paint(L, crown, col, hp.darker(col, 0.6, 0.1), hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.06, tex=0.04)
    # Panel seams and the button on top
    top = np.array((cx + s * 0.05 * R, cy - 1.42 * R))
    for u in (0.3, 0.72):
        end = edge[int(u * (len(edge) - 1))]
        hp.stroke(L, hp.quad(top, (top + end) / 2 + (s * 0.12 * R, -0.08 * R), end, 20), 0.022 * 2 * R, hp.darker(col, 0.5), var=0.1)
    hp.stroke(L, crown, lw, INK, closed=True, var=0.05)
    hp.paint(L, hp.ellipse(top[0], top[1] + 0.02 * R, 0.09 * R, 0.055 * R, 20), col, ink=INK, ink_w=0.03 * 2 * R)
    # The brim: continues the cap edge out past the face side and curves back over the crown
    q = edge[int(0.55 * (len(edge) - 1))]
    tip = np.array((cx + s * 1.48 * R, cy - 0.74 * R))
    lower = np.vstack((edge[int(0.55 * (len(edge) - 1)):], hp.quad(p2, p2 + (s * 0.3 * R, -0.04 * R), tip, 10)[1:]))
    upper = hp.catmull([tip, (cx + s * 1.42 * R, cy - 0.92 * R), (cx + s * 1.05 * R, cy - 1.0 * R), (cx + s * 0.5 * R, cy - 0.8 * R), q], closed=False, n=8)
    brim = np.vstack((lower, upper[1:-1]))
    hp.paint(L, brim, hp.mix(col, hp.rgb("#000000"), 0.1), hp.darker(col, 0.55), hp.lighter(col, 0.3), shade_amt=0.1, light_amt=0.14, tex=0.04)
    hp.stroke(L, brim, lw, INK, closed=True, var=0.05)


# ---------- hands ----------
def hand(L, wrist, ang, D, kind="open", side=1, scale=0.85):
    """Solid ink hand at the wrist pointing along `ang` (radians). side=+1/-1 puts the thumb on the left/right."""
    k = D * scale
    c, s = math.cos(ang), math.sin(ang)

    def tf(x, y):
        return (wrist[0] + (x * c - y * s * side) * k, wrist[1] + (x * s + y * c * side) * k)

    def cap(p, q, r):
        hp.stroke(L, [tf(*p), tf(*q)], 2 * r * k, INK, var=0.04)

    palm = np.array([tf(0.09 + 0.085 * math.cos(t), 0.075 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 30, endpoint=False)])
    cap((0.0, 0.0), (0.06, 0.0), LIMB_W / 2 / scale)
    if kind == "open":
        hp.paint(L, palm, INK, tex=0.02)
        for (a, ln) in ((-0.55, 0.12), (-0.18, 0.15), (0.16, 0.15), (0.5, 0.12)):
            cap((0.15, 0.0), (0.15 + ln * math.cos(a), ln * math.sin(a)), 0.026)
        cap((0.06, -0.06), (0.12, -0.15), 0.028)
    elif kind == "fist":
        hp.paint(L, np.array([tf(0.1 + 0.095 * math.cos(t), 0.082 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 30, endpoint=False)]), INK, tex=0.02)
        for y in (-0.05, -0.0, 0.05):
            cap((0.17, y), (0.19, y), 0.03)
        cap((0.07, -0.07), (0.15, -0.06), 0.028)
    elif kind == "hold":
        # Gripping an object from the side: fingers stacked across its front, thumb over the top
        hp.paint(L, palm, INK, tex=0.02)
        for i, y in enumerate((-0.06, -0.02, 0.02, 0.06)):
            cap((0.12, y), (0.21 - 0.012 * abs(i - 1.5), y + 0.004), 0.025)
        cap((0.05, -0.07), (0.15, -0.105), 0.027)
    elif kind == "under":
        # Holding something up from below like a tray: a flat palm pressed under its base, the fingertips curling up
        # its far side and the thumb up its near side
        flat = np.array([tf(0.13 + 0.13 * math.cos(t), -0.01 + 0.035 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 34, endpoint=False)])
        hp.paint(L, flat, INK, tex=0.02)
        for i, x in enumerate((0.2, 0.235, 0.27)):
            cap((x, -0.02), (x + 0.02, -0.075 + 0.01 * i), 0.02)
        cap((0.03, -0.02), (0.05, -0.12), 0.022)


# ---------- clothes ----------
def hoodie(L, T, D, col, turn=0.0, apron=None):
    """Hoodie body: T = top centre (neck), hangs ~1 D. Returns the hem y."""
    col = hp.rgb(col) if isinstance(col, str) else col
    x, y = T
    body = hp.catmull([(x - 0.2 * D, y - 0.02 * D), (x - 0.35 * D, y + 0.06 * D), (x - 0.4 * D, y + 0.3 * D), (x - 0.39 * D, y + 0.75 * D),
                       (x - 0.37 * D, y + 1.0 * D), (x, y + 1.03 * D), (x + 0.37 * D, y + 1.0 * D), (x + 0.39 * D, y + 0.75 * D),
                       (x + 0.4 * D, y + 0.3 * D), (x + 0.35 * D, y + 0.06 * D), (x + 0.2 * D, y - 0.02 * D)], n=8)
    hp.paint(L, body, col, hp.darker(col, 0.66, 0.12), hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.05, tex=0.06, ink=INK, ink_w=CLOTH_W * D)
    # Ribbed hem band
    hem = hp.quad((x - 0.37 * D, y + 0.92 * D), (x, y + 0.96 * D), (x + 0.37 * D, y + 0.92 * D))
    hp.stroke(L, hem, 0.022 * D, hp.darker(col, 0.5), var=0.1)
    for f in (-0.3, -0.15, 0.0, 0.15, 0.3):
        hp.stroke(L, [(x + f * D, y + 0.94 * D), (x + f * D * 1.01, y + 1.0 * D)], 0.012 * D, hp.darker(col, 0.55))
    # Folds at the waist
    hp.stroke(L, hp.quad((x - 0.32 * D, y + 0.62 * D), (x - 0.25 * D, y + 0.7 * D), (x - 0.27 * D, y + 0.82 * D)), 0.02 * D, hp.darker(col, 0.5), taper=0.4)
    hp.stroke(L, hp.quad((x + 0.3 * D, y + 0.55 * D), (x + 0.24 * D, y + 0.66 * D), (x + 0.27 * D, y + 0.78 * D)), 0.02 * D, hp.darker(col, 0.5), taper=0.4)
    return y + 1.0 * D


def hood(L, T, D, col, turn=0.0):
    """The bunched hood behind the head (drawn before the head)."""
    col = hp.rgb(col) if isinstance(col, str) else col
    x, y = T
    s = 1 if turn >= 0 else -1
    # The hood lies flat behind the neck: only a low bunched collar shows under the head, inside the shoulder line
    lump = hp.ellipse(x - s * 0.06 * D, y - 0.01 * D, 0.26 * D, 0.1 * D, 50)
    hp.paint(L, lump, hp.darker(col, 0.82), hp.darker(col, 0.6, 0.15), shade_amt=0.25, tex=0.05, ink=INK, ink_w=CLOTH_W * 0.9 * D)
    collar = hp.ellipse(x, y + 0.03 * D, 0.27 * D, 0.09 * D, 50)
    hp.paint(L, collar, col, hp.darker(col, 0.62, 0.12), hp.lighter(col, 0.3), shade_amt=0.2, tex=0.06, ink=INK, ink_w=CLOTH_W * D)


def hood_back(L, T, D, col):
    """The hood seen from behind (drawn over the hoodie's back): a soft pouch hanging between the shoulder blades,
    with the dark opening at the neck."""
    col = hp.rgb(col) if isinstance(col, str) else col
    x, y = T
    pouch = hp.catmull([(x - 0.25 * D, y - 0.02 * D), (x - 0.28 * D, y + 0.14 * D), (x - 0.17 * D, y + 0.34 * D), (x, y + 0.4 * D),
                        (x + 0.17 * D, y + 0.34 * D), (x + 0.28 * D, y + 0.14 * D), (x + 0.25 * D, y - 0.02 * D)], n=8)
    hp.paint(L, pouch, hp.darker(col, 0.88), hp.darker(col, 0.62, 0.15), hp.lighter(col, 0.2), shade_amt=0.24, light_amt=0.04, tex=0.05,
             ink=INK, ink_w=CLOTH_W * 0.9 * D)
    hp.paint(L, hp.ellipse(x, y + 0.02 * D, 0.19 * D, 0.06 * D, 40), hp.darker(col, 0.45), tex=0.02, brush=0.0)


def drawstrings(L, T, D, col="#efe6d6"):
    x, y = T
    for dx, ln in ((-0.07, 0.3), (0.07, 0.26)):
        p0 = (x + dx * D, y + 0.08 * D)
        p1 = (x + dx * D * 1.25, y + (0.08 + ln) * D)
        hp.stroke(L, hp.quad(p0, (p0[0] + dx * 0.4 * D, (p0[1] + p1[1]) / 2), p1), 0.018 * D, hp.rgb(col), var=0.05)
        hp.stroke(L, [p1, (p1[0], p1[1] + 0.04 * D)], 0.027 * D, hp.rgb("#c9c2b4"))


def apron(L, T, D, col="#c9a46e", strap="#8a6a44"):
    col = hp.rgb(col)
    x, y = T
    bib = hp.catmull([(x - 0.18 * D, y + 0.2 * D), (x + 0.18 * D, y + 0.2 * D), (x + 0.2 * D, y + 0.5 * D), (x + 0.33 * D, y + 0.58 * D),
                      (x + 0.34 * D, y + 1.18 * D), (x, y + 1.21 * D), (x - 0.34 * D, y + 1.18 * D), (x - 0.33 * D, y + 0.58 * D),
                      (x - 0.2 * D, y + 0.5 * D)], n=6)
    sc = hp.rgb(strap)
    for side in (-1, 1):
        hp.stroke(L, hp.quad((x + side * 0.16 * D, y + 0.21 * D), (x + side * 0.16 * D, y + 0.08 * D), (x + side * 0.1 * D, y + 0.0 * D)), 0.03 * D, sc)
    hp.paint(L, bib, col, hp.darker(col, 0.72, 0.1), hp.lighter(col, 0.35), shade_amt=0.12, light_amt=0.05, tex=0.07, ink=INK, ink_w=CLOTH_W * 0.9 * D)
    # Waist tie and the stitched front pocket
    hp.stroke(L, hp.quad((x - 0.34 * D, y + 0.6 * D), (x, y + 0.62 * D), (x + 0.34 * D, y + 0.6 * D)), 0.03 * D, hp.darker(col, 0.7))
    pocket = hp.rrect(x - 0.2 * D, y + 0.72 * D, x + 0.2 * D, y + 0.98 * D, 0.03 * D)
    hp.paint(L, pocket, hp.darker(col, 0.92), hp.darker(col, 0.75), shade_amt=0.12, tex=0.06, ink=hp.darker(col, 0.45), ink_w=0.016 * D)
    stitch = hp.resample(hp.rrect(x - 0.18 * D, y + 0.74 * D, x + 0.18 * D, y + 0.96 * D, 0.02 * D), 0.025 * D, closed=True)
    for i in range(0, len(stitch) - 1, 2):
        hp.stroke(L, [stitch[i], stitch[i + 1]], 0.009 * D, hp.darker(col, 0.5))
    hp.stroke(L, [(x, y + 0.72 * D), (x, y + 0.98 * D)], 0.012 * D, hp.darker(col, 0.5))


def garment_back(L, T, D, outfit, col):
    """A jacket, tunic or shirt seen from behind (a cast member's back view): the front's cut with only what shows
    at the back: the collar at the neck, a seam down the middle (a jacket's vent at the hem), a tunic's belt, a shirt's
    yoke. No buttons, pockets, lapels or tie."""
    col = hp.rgb(col) if isinstance(col, str) else col
    x, y = T
    shirt = outfit in ("work", "prison", "vest")
    hem = 1.0 if shirt else 1.04
    body = _jacket(x, y, D, hem=hem)
    shade = hp.darker(col, 0.62, 0.12)
    seam = hp.darker(col, 0.45)
    hp.paint(L, body, col, shade, hp.lighter(col, 0.3), shade_amt=0.16, light_amt=0.06, tex=0.05, brush=0.4, brush_dir=math.pi / 2,
             ink=INK, ink_w=CLOTH_W * D)
    clip = _body_clip(L, body)
    if shirt:   # a yoke across the shoulders and a box pleat below it
        hp.stroke(L, hp.quad((x - 0.42 * D, y + 0.2 * D), (x, y + 0.26 * D), (x + 0.42 * D, y + 0.2 * D)), 0.016 * D, seam, clip=clip)
        for dx in (-0.05, 0.05):
            hp.stroke(L, [(x + dx * D, y + 0.24 * D), (x + dx * D, y + 0.42 * D)], 0.012 * D, seam, opacity=0.7, taper=0.5, clip=clip)
    elif outfit == "tunic":
        belt = np.array([(x - 0.42 * D, y + 0.6 * D), (x + 0.42 * D, y + 0.6 * D), (x + 0.42 * D, y + 0.68 * D), (x - 0.42 * D, y + 0.68 * D)])
        hp.paint(L, belt, hp.rgb("#1d1a1c"), light=hp.rgb("#4a4448"), light_amt=0.15, tex=0.0, brush=0.0, clip=clip)
        hp.stroke(L, [(x, y + 0.08 * D), (x, y + 0.6 * D)], 0.014 * D, seam)
        hp.stroke(L, [(x, y + 0.68 * D), (x, y + hem * D)], 0.014 * D, seam)
    else:       # a jacket: the centre seam, opening into a vent at the hem
        hp.stroke(L, [(x, y + 0.08 * D), (x, y + 0.8 * D)], 0.014 * D, seam)
        hp.stroke(L, [(x + 0.012 * D, y + 0.8 * D), (x + 0.012 * D, y + (hem + 0.02) * D)], 0.014 * D, seam)
        hp.stroke(L, [(x - 0.014 * D, y + 0.8 * D), (x + 0.012 * D, y + 0.84 * D)], 0.012 * D, seam)
    # the collar from behind: one band across the back of the neck
    band = hp.rrect(x - 0.19 * D, y - 0.05 * D, x + 0.19 * D, y + (0.07 if outfit == "tunic" else 0.05) * D, 0.03 * D)
    ccol = hp.lighter(col, 0.15) if shirt else hp.darker(col, 0.85)
    hp.paint(L, band, ccol, shade, shade_amt=0.12, tex=0.02, brush=0.0, ink=INK, ink_w=CLOTH_W * 0.8 * D)
    hp.stroke(L, body, CLOTH_W * D, INK, closed=True, var=0.05)
    return y + hem * D


def apron_back(L, T, D, col="#c9a46e"):
    """A work apron seen from behind: only its waist tie shows, knotted in a bow at the back (the bib is in front)."""
    col = hp.rgb(col) if isinstance(col, str) else col
    x, y = T
    tie = hp.darker(col, 0.78)
    hp.stroke(L, hp.quad((x - 0.43 * D, y + 0.6 * D), (x, y + 0.635 * D), (x + 0.43 * D, y + 0.6 * D)), 0.04 * D, tie)
    for side in (-1, 1):
        tail = hp.quad((x + side * 0.02 * D, y + 0.64 * D), (x + side * 0.06 * D, y + 0.72 * D), (x + side * 0.05 * D, y + 0.82 * D))
        hp.stroke(L, tail, 0.034 * D, tie, taper=0.3)
        loop = hp.catmull([(x + side * 0.02 * D, y + 0.615 * D), (x + side * 0.09 * D, y + 0.55 * D), (x + side * 0.16 * D, y + 0.57 * D),
                           (x + side * 0.15 * D, y + 0.66 * D), (x + side * 0.07 * D, y + 0.67 * D)], n=6)
        hp.paint(L, loop, tie, hp.darker(tie, 0.7), shade_amt=0.15, tex=0.04, brush=0.0, ink=INK, ink_w=0.012 * D)
    hp.paint(L, hp.ellipse(x, y + 0.625 * D, 0.035 * D, 0.03 * D, 16), hp.darker(tie, 0.9), tex=0.0, brush=0.0, ink=INK, ink_w=0.012 * D)


def sleeve(L, shoulder, elbow, wrist, D, col):
    col = hp.rgb(col) if isinstance(col, str) else col
    path = [shoulder, elbow, wrist]
    poly = tube(path, 0.2 * D, 0.16 * D, cap0=True, cap1=False)
    hp.paint(L, poly, col, hp.darker(col, 0.66, 0.12), hp.lighter(col, 0.3), shade_amt=0.12, light_amt=0.05, tex=0.06, ink=INK, ink_w=CLOTH_W * D)
    # Cuff and two elbow folds
    w = np.asarray(wrist, float)
    e = np.asarray(elbow, float)
    d = (w - e) / max(np.linalg.norm(w - e), 1e-6)
    n = np.array([-d[1], d[0]])
    c0 = w - d * 0.07 * D
    hp.stroke(L, [c0 + n * 0.075 * D, c0 - n * 0.075 * D], 0.016 * D, hp.darker(col, 0.5))
    for k in (-0.04, 0.03):
        p = e + d * k * D
        hp.stroke(L, hp.quad(p + n * 0.065 * D, p + d * 0.03 * D, p - n * 0.02 * D), 0.014 * D, hp.darker(col, 0.5), taper=0.4)


def leg(L, hip, knee, ankle, D, toe_dir=1):
    hp.stroke(L, hp.catmull([hip, knee, ankle], closed=False, n=10), LIMB_W * D, INK, var=0.04)
    a = np.asarray(ankle, float)
    shoe = hp.catmull([(a[0] - toe_dir * 0.05 * D, a[1] - 0.04 * D), (a[0] + toe_dir * 0.1 * D, a[1] - 0.02 * D), (a[0] + toe_dir * 0.2 * D, a[1] + 0.03 * D),
                       (a[0] + toe_dir * 0.19 * D, a[1] + 0.07 * D), (a[0] - toe_dir * 0.06 * D, a[1] + 0.07 * D)], n=6)
    sc = hp.rgb("#2e2420")
    hp.paint(L, shoe, sc, light=hp.rgb("#6a5446"), light_amt=0.1, tex=0.03, ink=INK, ink_w=0.03 * D)


def draw(L, P, look, props=None):
    """Paints the whole figure. P: pose dict; look: outfit dict; props: {"before_hands": fn(L)} hooks."""
    D = P["D"]
    props = props or {}
    top_col = look.get("top_col", "#3f6b45")
    turn = P.get("turn", 0.0)
    for side, toe in (("l", -1), ("r", 1)):
        hip, knee, ankle = P["leg_" + side]
        leg(L, hip, knee, ankle, D, toe)
    # Arms are plain stick lines, drawn behind the body so they come out from under its sides; an arm that crosses
    # in front of the body can ask for "front". `look["sleeves"]` brings back painted sleeves if a costume needs them.
    front = P.get("arms_in_front", ())

    def arm(side):
        sh, el, wr = P["arm_" + side]
        if look.get("sleeves"):
            sleeve(L, sh, el, wr, D, top_col)
        else:
            hp.stroke(L, hp.catmull([sh, el, wr], closed=False, n=10), LIMB_W * D, INK, var=0.04)

    for side in ("l", "r"):
        if side not in front:
            arm(side)
    hood(L, P["T"], D, top_col, turn)
    hoodie(L, P["T"], D, top_col, turn)
    drawstrings(L, P["T"], D)
    if look.get("apron"):
        apron(L, P["T"], D, look.get("apron_col", "#c9a46e"))
    head(L, P["H"], D, turn, P.get("face", "laugh"), look.get("hat"), look.get("hat_col", "#3a3036"), P.get("tint"))
    for side in front:
        arm(side)
    if "before_hands" in props:
        props["before_hands"](L)
    for side in ("l", "r"):
        kind, ang, flip = P["hand_" + side]
        sh, el, wr = P["arm_" + side]
        hand(L, wr, ang, D, kind, flip)
