"""Painted-cartoon engine for the style in projects/plant-fact/STYLE.md.

Everything is drawn as vector shapes at SS times the output size and downsampled at the end. Each painted shape gets a
flat base colour with painted mottling, a ragged shade crescent on the side away from the key light, a broken
dry-brush rim on the lit edge, and an ink outline whose weight varies a little like a real pen. Work happens only
inside each shape's bounding box, so scenes with hundreds of shapes stay fast. Layers composite in order (with
optional depth blur or additive light), then a finishing pass adds the painted texture, grain, glow and grade.

Coordinates are output pixels (for example 1080x1920); the light direction points from a shape toward the light.
"""
import math

import cv2
import numpy as np

SS = 2


# ---------- colour ----------
def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def mix(a, b, t):
    return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t


def darker(c, k=0.7, cool=0.08):
    """Painted shade: darker and a little cooler."""
    c = np.asarray(c, np.float32) * k
    return np.clip(c * np.array([1 - cool, 1 - cool * 0.3, 1 + cool * 0.6], np.float32), 0, 1)


def lighter(c, k=0.35, warm="#ffe7b0"):
    """Painted light: toward the warm key light colour."""
    return np.clip(mix(c, rgb(warm), k) * 1.04, 0, 1)


# ---------- geometry ----------
def ellipse(cx, cy, rx, ry, n=64, a0=0.0, a1=2 * math.pi, rot=0.0):
    t = np.linspace(a0, a1, n, endpoint=abs(a1 - a0) < 2 * math.pi - 1e-6)
    x, y = rx * np.cos(t), ry * np.sin(t)
    c, s = math.cos(rot), math.sin(rot)
    return np.stack((cx + x * c - y * s, cy + x * s + y * c), 1)


def catmull(pts, closed=True, n=8):
    p = [np.asarray(q, np.float64) for q in pts]
    p = [p[-1]] + p + [p[0], p[1]] if closed else [p[0]] + p + [p[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-2])
    return np.array(out)


def quad(p0, p1, p2, n=24):
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = (np.asarray(q, np.float64) for q in (p0, p1, p2))
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2


def rrect(x0, y0, x1, y1, r, n=6):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
        for t in np.linspace(a0, a0 + math.pi / 2, n):
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return np.array(pts)


def rot(pts, ang, about=(0.0, 0.0)):
    c, s = math.cos(ang), math.sin(ang)
    v = np.asarray(pts, np.float64) - about
    return np.stack((v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c), 1) + about


def union_outline(polys, res=2.0, smooth=1.0):
    """The outer outline of several overlapping shapes merged into one (clouds, bushes, crowns), as a clean polygon."""
    allp = np.vstack([np.asarray(p, np.float64) for p in polys])
    x0, y0 = allp.min(axis=0) - 4
    x1, y1 = allp.max(axis=0) + 4
    w, h = int((x1 - x0) * res) + 1, int((y1 - y0) * res) + 1
    m = np.zeros((h, w), np.uint8)
    for p in polys:
        q = np.round((np.asarray(p, np.float64) - (x0, y0)) * res * 16).astype(np.int32).reshape(-1, 1, 2)
        cv2.fillPoly(m, [q], 255, cv2.LINE_AA, 4)
    if smooth > 0:
        m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), smooth * res) > 127).astype(np.uint8) * 255
    found, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(found, key=cv2.contourArea)
    c = cv2.approxPolyDP(c, 0.5 * res, True)[:, 0, :].astype(np.float64)
    return c / res + (x0, y0)


def resample(pts, step, closed=False):
    pts = np.asarray(pts, np.float64)
    if closed:
        pts = np.vstack((pts, pts[:1]))
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    if d[-1] < 1e-6:
        return pts
    t = np.linspace(0, d[-1], max(2, int(d[-1] / step) + 1))
    return np.stack((np.interp(t, d, pts[:, 0]), np.interp(t, d, pts[:, 1])), 1)


# ---------- noise ----------
class Noise:
    """Value-noise fields at several scales, at canvas resolution, sampled by region."""

    def __init__(self, W, H, seed=7):
        r = np.random.default_rng(seed)
        self.f = {}
        for s in (2, 4, 8, 20, 50, 140):
            g = r.standard_normal((H // s + 4, W // s + 4)).astype(np.float32)
            f = cv2.resize(g, ((W // s + 4) * s, (H // s + 4) * s), interpolation=cv2.INTER_CUBIC)[s:s + H, s:s + W]
            self.f[s] = f / (f.std() + 1e-6)
        # Brush streaks: fine noise smeared along two stroke directions
        base = self.f[2]
        k = 31
        streak = np.zeros_like(base)
        for ang in (0.35, -0.6):
            ker = np.zeros((k, k), np.float32)
            c = k // 2
            cv2.line(ker, (int(c - math.cos(ang) * c), int(c - math.sin(ang) * c)), (int(c + math.cos(ang) * c), int(c + math.sin(ang) * c)), 1.0, 1)
            ker /= ker.sum()
            streak += cv2.filter2D(base, -1, ker)
        self.f["streak"] = streak / (streak.std() + 1e-6)

    def get(self, s, y0, y1, x0, x1):
        return self.f[s][y0:y1, x0:x1]

    def at(self, s, pts):
        """Field values at points (canvas pixels)."""
        f = self.f[s]
        x = np.clip(np.asarray(pts)[:, 0].astype(int), 0, f.shape[1] - 1)
        y = np.clip(np.asarray(pts)[:, 1].astype(int), 0, f.shape[0] - 1)
        return f[y, x]


# ---------- canvas and layers ----------
class Layer:
    def __init__(self, cv, blur=0.0, mode="over", finish_tex=1.0, brush=0.0):
        self.cv, self.blur, self.mode, self.finish_tex, self.brush = cv, blur, mode, finish_tex, brush
        self.rgb = np.zeros((cv.H, cv.W, 3), np.float32)
        self.a = np.zeros((cv.H, cv.W), np.float32)

    def put(self, x0, y0, col, a):
        """Composites straight colour `col` with coverage `a` at canvas position (x0, y0)."""
        h, w = a.shape
        X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, self.cv.W), min(y0 + h, self.cv.H)
        if X1 <= X0 or Y1 <= Y0:
            return
        a = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        col = col[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] if col.ndim == 3 else col
        dst, da = self.rgb[Y0:Y1, X0:X1], self.a[Y0:Y1, X0:X1]
        if self.mode == "add":
            dst += col * a[..., None]
            return
        dst *= 1 - a[..., None]
        dst += col * a[..., None]
        da *= 1 - a
        da += a


class Canvas:
    def __init__(self, w, h, seed=7, light=(-0.55, -0.83)):
        self.w, self.h = w, h
        self.W, self.H = w * SS, h * SS
        self.noise = Noise(self.W, self.H, seed)
        ld = np.asarray(light, np.float64)
        self.light = ld / np.linalg.norm(ld)
        self.layers = []

    def layer(self, blur=0.0, mode="over", finish_tex=1.0, brush=0.0):
        """A new layer; `brush` is the default strength of visible brush strokes for everything painted on it."""
        L = Layer(self, blur, mode, finish_tex, brush)
        self.layers.append(L)
        return L

    def roi(self, polys, pad):
        allp = np.vstack([np.asarray(p, np.float64) for p in polys]) * SS
        x0 = int(math.floor(allp[:, 0].min() - pad))
        y0 = int(math.floor(allp[:, 1].min() - pad))
        x1 = int(math.ceil(allp[:, 0].max() + pad))
        y1 = int(math.ceil(allp[:, 1].max() + pad))
        return max(x0, 0), max(y0, 0), min(x1, self.W), min(y1, self.H)


def _mask(polys, x0, y0, w, h):
    m = np.zeros((h, w), np.uint8)
    pts = [np.round((np.asarray(p, np.float64) * SS - (x0, y0)) * 16).astype(np.int32).reshape(-1, 1, 2) for p in polys if len(p) >= 3]
    if pts:
        cv2.fillPoly(m, pts, 255, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


def _shift(m, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(m, M, (m.shape[1], m.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)


def _as_list(polys):
    if isinstance(polys, np.ndarray) and polys.ndim == 2:
        return [polys]
    return list(polys)


# ---------- brush strokes ----------
def _brush_tone(m, size, angle, seed, radial=None, flow=None, origin=(0, 0)):
    """A field of visible brush strokes over the coverage `m` (canvas pixels): overlapping elongated dabs, each a
    little lighter or darker, laid along `angle`, radiating from `radial`, or following `flow` (a function taking
    arrays of output-pixel x and y and returning stroke angles; `origin` is m's top-left in canvas pixels), with fine
    bristle streaks inside. Returns a signed tone map (roughly -3..3) or None."""
    h, w = m.shape
    ys, xs = np.nonzero(m > 0.25)
    if len(xs) < 8:
        return None
    rng = np.random.default_rng(seed)
    ln0 = size * SS
    wd0 = max(2.0, 0.22 * ln0)
    n = min(int(len(xs) / (ln0 * wd0 * 0.7) * 3.2) + 2, 9000)
    T = np.full((h, w), 128, np.uint8)
    u = np.linspace(0, 1, 9)
    prof = 0.3 + 0.7 * np.sin(np.pi * u) ** 0.5  # a brush mark: full in the middle, tapering at both ends
    picks = rng.integers(0, len(xs), n)
    if flow is not None:
        flow_ang = np.asarray(flow((xs[picks] + origin[0]) / SS, (ys[picks] + origin[1]) / SS), np.float64)
    for j, k in enumerate(picks):
        x, y = float(xs[k]), float(ys[k])
        if flow is not None:
            a = float(flow_ang[j])
        else:
            a = angle if radial is None else math.atan2(y - radial[1], x - radial[0])
        a += rng.normal(0, 0.16)
        ln = ln0 * rng.uniform(0.6, 1.4)
        wd = wd0 * rng.uniform(0.7, 1.3)
        bend = rng.normal(0, 0.06)
        ca, sa = math.cos(a), math.sin(a)
        along = (u - 0.5) * ln
        off = bend * ln * (1 - 4 * (u - 0.5) ** 2)
        cxs, cys = x + ca * along - sa * off, y + sa * along + ca * off
        wv = wd * prof / 2
        left = np.stack((cxs - sa * wv, cys + ca * wv), 1)
        right = np.stack((cxs + sa * wv, cys - ca * wv), 1)[::-1]
        poly = np.round(np.vstack((left, right)) * 16).astype(np.int32).reshape(-1, 1, 2)
        v = int(np.clip(128 + rng.normal(0, 1) * 30, 2, 253))
        cv2.fillPoly(T, [poly], v, cv2.LINE_AA, 4)
    t = (T.astype(np.float32) - 128) / 30
    noise = rng.standard_normal((h, w)).astype(np.float32)
    if radial is None and flow is None:
        k = max(5, int(ln0 * 0.8)) | 1
        ker = np.zeros((k, k), np.float32)
        c = k // 2
        cv2.line(ker, (int(c - math.cos(angle) * c), int(c - math.sin(angle) * c)), (int(c + math.cos(angle) * c), int(c + math.sin(angle) * c)), 1.0, 1)
        br = cv2.filter2D(noise, -1, ker / ker.sum())
    else:
        br = cv2.GaussianBlur(noise, (0, 0), 1.2)
    br /= br.std() + 1e-6
    return 0.8 * t + 0.6 * br


def _axis(m):
    mo = cv2.moments(m, binaryImage=False)
    if mo["m00"] <= 0:
        return 0.0
    return 0.5 * math.atan2(2 * mo["mu11"], mo["mu20"] - mo["mu02"])


def brush_over(L, polys, strength, size, angle=None, seed=0, warm="#fff1d2", cool="#3b4a7a", radial=None):
    """Visible brush strokes painted over what is already on the layer inside `polys` (for gradients filled
    directly, like a sky): lighter strokes lean warm, darker ones lean cool."""
    cv = L.cv
    polys = _as_list(polys)
    x0, y0, x1, y1 = cv.roi(polys, 2)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    m = _mask(polys, x0, y0, x1 - x0, y1 - y0)
    ang = _axis(m) if angle is None else angle
    t = _brush_tone(m, size, ang, seed, None if radial is None else (radial[0] * SS - x0, radial[1] * SS - y0))
    if t is None:
        return
    amt = np.clip(t / 3, -1, 1) * strength * m
    cur = L.rgb[y0:y1, x0:x1]
    up, dn = np.clip(amt, 0, 1)[..., None], np.clip(-amt, 0, 1)[..., None]
    L.rgb[y0:y1, x0:x1] = cur + (rgb(warm) * 0.5 + cur * 0.5 * 1.15 - cur) * up + (cur * 0.84 + rgb(cool) * 0.04 - cur) * dn


# ---------- painting ----------
# The look is clean and smooth, like the creator's references and RicksClips: flat colour with a soft form gradient
# across each shape, a soft-edged shade on the side away from the light and a soft rim of light on the lit edge.
# `tex` only adds a very broad, gentle variation in the paint, never blotches. LINE_JITTER scales every ink line's
# pressure variation, so outlines stay steady.
LINE_JITTER = 0.3


def paint(L, polys, base, shade=None, light=None, *, shade_amt=0.2, light_amt=0.06, tex=0.05, rag=1.0,
          ink=None, ink_w=0.0, ink_var=0.16, light_dir=None, opacity=1.0, streak=0.0, clip=None, form=0.1,
          brush=None, brush_dir=None, brush_size=None, brush_radial=None, brush_flow=None):
    """One painted object. `polys` are closed outlines in output pixels (several = one shape, even-odd holes).
    `brush` (default: the layer's) sets how visible the brush strokes are; they run along `brush_dir` (radians,
    default: the shape's long axis), radiate from `brush_radial` (a point) or follow `brush_flow` (a function of
    output-pixel x and y arrays giving the stroke angle there), `brush_size` px long."""
    cv = L.cv
    polys = _as_list(polys)
    pad = int(ink_w * SS) + 8
    x0, y0, x1, y1 = cv.roi(polys, pad)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    w, h = x1 - x0, y1 - y0
    m = _mask(polys, x0, y0, w, h)
    if clip is not None:
        m *= clip[y0:y1, x0:x1]
    if m.max() <= 0:
        return
    N = cv.noise
    base = np.asarray(base, np.float32)
    col = np.empty((h, w, 3), np.float32)
    col[:] = base
    col *= (1 + tex * 0.35 * N.get(140, y0, y1, x0, x1) + streak * N.get("streak", y0, y1, x0, x1))[..., None]
    size = math.sqrt(max(float(m.sum()), 1.0))
    ld = cv.light if light_dir is None else np.asarray(light_dir, np.float64) / np.linalg.norm(light_dir)
    if form > 0:
        # A smooth gradient across the shape: brighter toward the light, darker away from it
        ys, xs = np.nonzero(m > 0.5)
        if len(xs):
            u = ((np.arange(w)[None, :] - xs.mean()) * ld[0] + (np.arange(h)[:, None] - ys.mean()) * ld[1])
            ext = max(float(np.abs((xs - xs.mean()) * ld[0] + (ys - ys.mean()) * ld[1]).max()), 1.0)
            col *= (1 + form * np.clip(-u / ext, -1, 1))[..., None]
    if shade is not None and shade_amt > 0:
        d = shade_amt * size
        raw = np.clip(m - _shift(m, ld[0] * d, ld[1] * d), 0, 1)
        b = cv2.GaussianBlur(raw, (0, 0), max(1.2, 0.22 * d))
        sm = np.clip((b - 0.3 + rag * 0.03 * N.get(50, y0, y1, x0, x1)) * 2.4, 0, 1) * m
        sc = np.asarray(shade, np.float32)
        col = col * (1 - sm[..., None]) + sc * sm[..., None]
    if light is not None and light_amt > 0:
        d = light_amt * size
        raw = np.clip(m - _shift(m, -ld[0] * d, -ld[1] * d), 0, 1)
        b = cv2.GaussianBlur(raw, (0, 0), max(0.8, 0.2 * d))
        lm = np.clip((b - 0.25) * 2.2, 0, 1) * m * 0.85
        col = col * (1 - lm[..., None]) + np.asarray(light, np.float32) * lm[..., None]
    bstr = L.brush if brush is None else brush
    if bstr > 0 and float(base.mean()) > 0.13:
        area_out = float(m.sum()) / (SS * SS)
        bsize = brush_size if brush_size is not None else float(np.clip(0.24 * math.sqrt(area_out), 6, 70))
        ang = brush_dir if brush_dir is not None else _axis(m)
        rad = None if brush_radial is None else (brush_radial[0] * SS - x0, brush_radial[1] * SS - y0)
        t = _brush_tone(m, bsize, ang, int(x0 * 7 + y0 * 13 + w * 3 + h) % 99991, rad, brush_flow, (x0, y0))
        if t is not None:
            amt = np.clip(t / 3, -1, 1) * bstr
            lc = np.asarray(light if light is not None else lighter(base, 0.3), np.float32)
            sc = np.asarray(shade if shade is not None else darker(base, 0.78), np.float32)
            up, dn = np.clip(amt, 0, 1)[..., None], np.clip(-amt, 0, 1)[..., None]
            col = col + (lc - col) * up + (sc - col) * dn
    L.put(x0, y0, np.clip(col, 0, 1), m * opacity)
    if ink is not None and ink_w > 0:
        for p in polys:
            stroke(L, p, ink_w, ink, closed=True, var=ink_var, opacity=opacity)


def _n1(t, seed):
    return 0.5 * np.sin(t * 1.7 + seed) + 0.3 * np.sin(t * 3.9 + seed * 2.3) + 0.2 * np.sin(t * 0.6 + seed * 0.7)


def stroke(L, pts, width, color, closed=False, var=0.12, taper=0.0, opacity=1.0, seed=None, step=2.0, clip=None):
    """An ink line with gentle pen pressure; `taper` (0..0.5) thins both ends over that fraction of the length.
    `clip` (a canvas-size coverage mask) keeps the line inside a shape."""
    cv = L.cv
    p = resample(pts, step, closed)
    if len(p) < 2:
        return
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    total = max(s[-1], 1e-6)
    if seed is None:
        seed = float((p[0, 0] * 0.13 + p[0, 1] * 0.071) % 6.28)
    wv = width * (1 + var * LINE_JITTER * _n1(s / 40.0, seed))
    if taper > 0:
        u = s / total
        wv = wv * np.clip(np.minimum(u, 1 - u) / taper, 0.25, 1.0) ** 0.6
    pad = int(width * SS * 1.5) + 4
    x0, y0, x1, y1 = cv.roi([p], pad)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    q = np.round((p * SS - (x0, y0)) * 16).astype(np.int64)
    for i in range(len(q) - 1):
        t = max(1, int(round(0.5 * (wv[i] + wv[i + 1]) * SS)))
        cv2.line(m, (int(q[i, 0]), int(q[i, 1])), (int(q[i + 1, 0]), int(q[i + 1, 1])), 255, t, cv2.LINE_AA, 4)
    a = m.astype(np.float32) / 255 * opacity
    if clip is not None:
        a *= clip[y0:y1, x0:x1]
    col = np.empty((y1 - y0, x1 - x0, 3), np.float32)
    col[:] = np.asarray(color, np.float32)
    L.put(x0, y0, np.clip(col, 0, 1), a)


def wobble(cv, pts, amp, scale=50, seed=0):
    """Static hand-drawn irregularity: moves points by a smooth noise field (the same every frame)."""
    p = np.asarray(pts, np.float64)
    q = p * SS + seed * 37.0
    dx = cv.noise.at(scale, q)
    dy = cv.noise.at(scale, q + (911.0, 433.0))
    return p + amp * np.stack((dx, dy), 1)


def soft(L, polys, color, blur, opacity=1.0):
    """A soft painted area (light, shadow, glow): filled, blurred, composited."""
    cv = L.cv
    polys = _as_list(polys)
    pad = int(blur * SS * 3) + 4
    x0, y0, x1, y1 = cv.roi(polys, pad)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return
    m = _mask(polys, x0, y0, x1 - x0, y1 - y0)
    m = cv2.GaussianBlur(m, (0, 0), max(blur * SS, 0.5)) * opacity
    col = np.empty((y1 - y0, x1 - x0, 3), np.float32)
    col[:] = np.asarray(color, np.float32)
    L.put(x0, y0, col, m)


def image(L, img_rgba, x, y, opacity=1.0):
    """Places a straight-alpha float RGBA image (at canvas resolution) with its top-left at output (x, y)."""
    L.put(int(round(x * SS)), int(round(y * SS)), img_rgba[..., :3], img_rgba[..., 3] * opacity)


# ---------- finishing ----------
def finish(cv, bg="#f3e2c8", texture=1.0, grain=1.0, bloom=0.25, out_path=None, grade=True, sat=1.0, gamma=1.0, as_float=False):
    """Composites every layer, adds the finishing texture, grain and bloom, grades (unless grade=False) and returns
    the picture at output size: uint8 RGB, or float RGB in 0..1 with as_float=True (and nothing is written)."""
    out = np.empty((cv.H, cv.W, 3), np.float32)
    out[:] = rgb(bg)
    tw = np.ones((cv.H, cv.W), np.float32)  # how much of the finishing texture each pixel gets
    for L in cv.layers:
        c, a = L.rgb, L.a
        if L.blur > 0:
            s = L.blur * SS
            c = cv2.GaussianBlur(c, (0, 0), s)
            a = cv2.GaussianBlur(a, (0, 0), s)
        if L.mode == "add":
            out += c
        else:
            out = out * (1 - a[..., None]) + c
            tw = tw * (1 - a) + L.finish_tex * a
    N = cv.noise
    # Only a very broad, faint paint variation and a fine film grain: the clean look of the references
    t = 1 + texture * tw * 0.006 * N.f[140]
    out *= t[..., None]
    out += grain * 0.0035 * N.f[2][..., None]
    if bloom > 0:
        lum = out.mean(axis=2)
        hi = np.clip((lum - 0.78) / 0.22, 0, 1)[..., None] * out
        out += bloom * (cv2.GaussianBlur(hi, (0, 0), 18 * SS) + 0.5 * cv2.GaussianBlur(hi, (0, 0), 6 * SS))
    if grade:
        out = np.clip(out, 0, 1)
        out = out * out * (3 - 2 * out) * 0.25 + out * 0.75  # gentle S-curve
        if sat != 1.0:
            lum = (out * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
            out = np.clip(lum + (out - lum) * sat, 0, 1)
        if gamma != 1.0:
            out = out ** gamma
    final = cv2.resize(np.clip(out, 0, 1), (cv.w, cv.h), interpolation=cv2.INTER_AREA)
    if as_float:
        return final
    img = (final * 255 + 0.5).astype(np.uint8)
    if out_path:
        cv2.imwrite(out_path, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    return img
