"""Jax drawn flat, in ten 2D styles (the user, 2026-11-26: "try to make more but just 2d not 3d"), and stood into a
3D shot the way RicksClips' flat cast is: the drawing takes the scene's light colour, gets a rim where the light
catches its edge, and casts a shadow on the ground.

    import flat2d
    card, foot, top = flat2d.draw('clean')          # RGBA uint8, the feet point and the top of the hair (pixels)
    out = flat2d.place(bg, card, foot, top, spot)     # bg float RGB; spot from projects/redesign/bg2d.py's json

Shapes are in head units (1 = the classic head's diameter), y up, origin between the feet, drawn with toon2d's
supersampled Canvas. Every style draws the same Jax (brown side-swept hair, green hoodie, backpack straps, jeans,
white sneakers, his right hand on a strap); a style changes proportions, face, limbs, line and fill.
"""
import math

import cv2
import numpy as np

from toon2d import Canvas, capsule, ellipse_pts, hexc, spline

COL = dict(skin='#f4d6be', hair='#5e3a22', hair_hi='#86593a', hoodie='#3f8a4f', hoodie_dk='#2f6c3d', pocket='#377a46',
           jeans='#33507f', jeans_dk='#283f66', shoe='#f3f1ec', shoe_dk='#d5d0c7', stripe='#3f8a4f', strap='#2d313c',
           string='#f3f1ec', ink='#231915', eye='#1a120d', white='#fbfaf6', mouth='#6e2b2b', blush='#ef8f80',
           iris='#6b4425', glove='#fbfaf6', stick='#231915')

STYLES = {
    'clean': dict(name='CLEAN CARTOON', note='bold line, soft shadow side', R=0.5, leg=0.95, torso=1.08, bw=0.45,
                  face='bean', blush=True, line=0.034, cel=0.8, height_m=1.32),
    'stick': dict(name='ROUND STICK', note='big round head, stick limbs', R=0.58, leg=0.82, torso=0.98, bw=0.44,
                  face='bean', bean=True, limbs='stick', line=0.03, height_m=1.3),
    'chibi': dict(name='CHIBI', note='giant head, sparkly eyes', R=0.8, leg=0.36, torso=0.66, bw=0.4, face='big',
                  blush=True, line=0.038, cel=0.82, arm_r=0.075, leg_r=0.1, height_m=1.08),
    'anime': dict(name='ANIME', note='tall, big eyes, sharp shading', R=0.43, leg=1.5, torso=1.24, bw=0.37,
                  face='anime', line=0.02, line_tint=True, cel=0.68, hair_hi=True, arm_r=0.07, leg_r=0.095,
                  height_m=1.55),
    'hose': dict(name='RUBBER HOSE', note='1930s: pie eyes, gloves', R=0.54, leg=0.8, torso=0.96, bw=0.43, face='pie',
                 bean=True, limbs='noodle', gloves=True, big_shoes=True, line=0.034, vintage=True, height_m=1.3),
    'comic': dict(name='COMIC INK', note='heavy ink, hatching, dots', R=0.5, leg=0.95, torso=1.08, bw=0.45,
                  face='bean', line=0.05, wobble=0.006, cel=0.75, hatch=True, dots=True, sat=1.2, height_m=1.32),
    'cutout': dict(name='PAPER CUTOUT', note='cut paper, drop shadows', R=0.52, leg=0.9, torso=1.04, bw=0.46,
                   face='dot', line=0.0, wobble=0.008, paper=True, height_m=1.3),
    'marker': dict(name='MARKER DOODLE', note='wobbly double lines', R=0.52, leg=0.92, torso=1.04, bw=0.45,
                   face='bean', line=0.022, wobble=0.012, double=True, streaks=True, height_m=1.3),
    'geo': dict(name='GEOMETRIC FLAT', note='simple shapes, no lines', R=0.5, leg=0.95, torso=1.06, bw=0.47,
                face='dot', line=0.0, geo=True, cel=0.86, height_m=1.32),
    'water': dict(name='WATERCOLOUR', note='soft painted edges', R=0.5, leg=0.95, torso=1.08, bw=0.45, face='bean',
                  blush=True, line=0.012, line_col='#6a4a32', wobble=0.005, water=True, height_m=1.32),
}
ORDER = ['clean', 'stick', 'chibi', 'anime', 'hose', 'comic', 'cutout', 'marker', 'geo', 'water']


def _c(name, S):
    c = hexc(COL[name])
    if S.get('vintage'):   # faded and warm, like old film colour
        g = c.mean()
        c = g + (c - g) * 0.55
        c = c * np.array((1.0, 0.94, 0.82), np.float32) + np.array((0.04, 0.03, 0.0), np.float32)
    if S.get('sat'):
        g = c.mean()
        c = np.clip(g + (c - g) * S['sat'], 0, 1)
    return np.clip(c, 0, 1).astype(np.float32)


def _taper(pts, r0, r1, n=10):
    """A tapered tube's outline round a polyline (radius r0 at the start, r1 at the end), with round ends."""
    P = spline(pts, closed=False, n=n)
    k = len(P)
    left, right = [], []
    for i in range(k):
        a, b = P[max(0, i - 1)], P[min(k - 1, i + 1)]
        d = b - a
        d = d / (np.linalg.norm(d) + 1e-9)
        nrm = np.array((-d[1], d[0]))
        r = r0 + (r1 - r0) * i / (k - 1)
        left.append(P[i] + nrm * r)
        right.append(P[i] - nrm * r)
    d = P[-1] - P[-2]
    a_end = math.atan2(d[1], d[0])
    cap_end = ellipse_pts(P[-1][0], P[-1][1], r1, r1, 12, a_end + math.pi / 2, a_end - math.pi / 2)
    d0 = P[1] - P[0]
    a0 = math.atan2(d0[1], d0[0])
    cap0 = ellipse_pts(P[0][0], P[0][1], r0, r0, 12, a0 - math.pi / 2, a0 - 3 * math.pi / 2)
    return np.vstack((left, cap_end, right[::-1], cap0))


def _wobble(pts, amt, seed):
    if not amt:
        return pts
    rng = np.random.default_rng(seed)
    n = len(pts)
    k = max(4, n // 6)
    ctrl = rng.normal(0, amt, (k + 1, 2))
    t = np.linspace(0, k, n)
    i = np.minimum(t.astype(int), k - 1)
    f = (t - i)[:, None]
    return pts + ctrl[i] * (1 - f) + ctrl[i + 1] * f


def figure(S):
    """Jax's parts for a style, back to front: (kind, name, points, colour key, extra)."""
    R, leg, T, bw = S['R'], S['leg'], S['torso'], S['bw']
    sh = 0.17 if not S.get('big_shoes') else 0.22
    hip = sh + leg
    sho = hip + T
    hc = np.array((0.0, sho + 0.04 + R * 0.86))
    ar = S.get('arm_r', 0.085)
    lr = S.get('leg_r', 0.115)
    limbs = S.get('limbs', 'sleeve')
    parts = []
    geo = S.get('geo')
    # legs and shoes
    for s in (-1, 1):
        H = np.array((s * bw * 0.42, hip + 0.06))
        A = np.array((s * bw * 0.46, sh + 0.02))
        K = (H + A) / 2 + np.array((s * (0.05 if limbs == 'noodle' else 0.0), 0))
        if limbs in ('stick', 'noodle'):
            parts.append(('line', f'leg{s}', spline([H, K + np.array((s * 0.03, 0)), A], closed=False, n=10), 'stick',
                          0.045 if limbs == 'noodle' else 0.032))
        elif geo:
            parts.append(('fill', f'leg{s}', np.array([H + (-lr, 0), H + (lr, 0), A + (lr * 0.9, 0), A + (-lr * 0.9, 0)]), 'jeans', None))
        else:
            parts.append(('fill', f'leg{s}', _taper([H, K, A], lr, lr * 0.9), 'jeans', None))
            parts.append(('fill', f'cuff{s}', capsule(A + (-lr * 0.75, 0.04), A + (lr * 0.75, 0.04), 0.035), 'jeans_dk', None))
        x = A[0] + s * 0.07
        w = 0.21 if not S.get('big_shoes') else 0.3
        shoe = spline([(x - s * 0.13, 0.0), (x + s * w, 0.0), (x + s * (w + 0.04), sh * 0.45), (x + s * w * 0.6, sh * 1.0),
                       (x - s * 0.04, sh * 1.12), (x - s * 0.15, sh * 0.8)], closed=True, n=8)
        parts.append(('fill', f'shoe{s}', shoe, 'shoe' if not S.get('big_shoes') else 'ink', None))
        if not S.get('big_shoes') and not geo:
            parts.append(('line', f'stripe{s}', np.array([(x - s * 0.06, sh * 0.5), (x + s * 0.12, sh * 0.55)]), 'stripe', 0.03))
    # the hood behind the neck, then the body
    parts.append(('fill', 'hood', ellipse_pts(0, sho + 0.05, 0.27, 0.11, 40), 'hoodie_dk', None))
    if S.get('bean'):
        body = spline([(-0.18, sho + 0.08), (0.18, sho + 0.08), (bw * 0.95, sho - 0.08), (bw * 1.06, sho - T * 0.4),
                       (bw * 0.92, hip + 0.02), (bw * 0.45, hip - 0.14), (0, hip - 0.17), (-bw * 0.45, hip - 0.14),
                       (-bw * 0.92, hip + 0.02), (-bw * 1.06, sho - T * 0.4), (-bw * 0.95, sho - 0.08)], closed=True, n=10)
    elif geo:   # a plain trapezoid
        body = np.array([(-bw * 1.05, sho), (bw * 1.05, sho), (bw * 0.82, hip - 0.08), (-bw * 0.82, hip - 0.08)])
    else:
        body = spline([(-0.2, sho + 0.08), (0.2, sho + 0.08), (bw * 0.98, sho - 0.07), (bw * 1.04, sho - T * 0.36),
                       (bw * 0.97, hip + 0.05), (bw * 0.92, hip - 0.08), (-bw * 0.92, hip - 0.08), (-bw * 0.97, hip + 0.05),
                       (-bw * 1.04, sho - T * 0.36), (-bw * 0.98, sho - 0.07)], closed=True, n=10)
    parts.append(('fill', 'body', body, 'hoodie', 'body'))
    if not S.get('bean') and not geo:
        parts.append(('fill', 'rib', np.array([(-bw * 0.93, hip - 0.08), (bw * 0.93, hip - 0.08), (bw * 0.95, hip + 0.0),
                                               (-bw * 0.95, hip + 0.0)]), 'hoodie_dk', 'noline'))
    if not geo:
        px, py = 0.0, hip + T * 0.24
        pocket = spline([(px - bw * 0.55, py - T * 0.1), (px + bw * 0.55, py - T * 0.1), (px + bw * 0.45, py + T * 0.1),
                         (px - bw * 0.45, py + T * 0.1)], closed=True, n=6)
        parts.append(('fill', 'pocket', pocket, 'pocket', 'thin'))
        for s in (-1, 1):
            parts.append(('line', f'string{s}', np.array([(s * 0.07, sho + 0.03), (s * 0.085, sho - T * 0.28)]), 'string', 0.026))
    # backpack straps
    for s in (-1, 1):
        parts.append(('line', f'strap{s}', spline([(s * bw * 0.5, sho + 0.06), (s * bw * 0.56, sho - T * 0.3),
                                                   (s * bw * 0.66, sho - T * 0.72)], closed=False, n=8), 'strap', 0.08))
    # arms: his left hangs, his right holds the strap at his chest
    for s in (1, -1):
        Sh = np.array((s * bw * 0.9, sho - 0.1))
        if s == 1:
            E = np.array((bw * 1.1 + (0.06 if limbs == 'noodle' else 0), sho - T * 0.46))
            W = np.array((bw * 1.03, sho - T * 0.84))
        else:
            E = np.array((-bw * 1.2 - (0.06 if limbs == 'noodle' else 0), sho - T * 0.52))
            W = np.array((-bw * 0.62, sho - T * 0.36))
        if limbs in ('stick', 'noodle'):
            parts.append(('line', f'arm{s}', spline([Sh, E, W], closed=False, n=10), 'stick', 0.045 if limbs == 'noodle' else 0.032))
            hr = 0.1 if S.get('gloves') else 0.062
            parts.append(('fill', f'hand{s}', ellipse_pts(W[0], W[1] - hr * 0.5, hr, hr * 1.05, 32), 'glove' if S.get('gloves') else 'skin', None))
        else:
            parts.append(('fill', f'arm{s}', _taper([Sh, E, W], ar, ar * 0.9) if not geo else capsule(Sh, W, ar), 'hoodie', None))
            d = W - E
            d = d / (np.linalg.norm(d) + 1e-9)
            hcen = W + d * 0.07
            if not geo:
                parts.append(('fill', f'cuff_a{s}', capsule(W - d * 0.02 + np.array((-d[1], d[0])) * ar * 0.9,
                                                            W - d * 0.02 - np.array((-d[1], d[0])) * ar * 0.9, 0.03), 'hoodie_dk', None))
            parts.append(('fill', f'hand{s}', ellipse_pts(hcen[0], hcen[1], 0.075, 0.09, 32, rot=math.atan2(d[1], d[0]) + math.pi / 2), 'skin', None))
            if not geo:
                th = hcen + np.array((-s * 0.06, 0.01))
                parts.append(('fill', f'thumb{s}', ellipse_pts(th[0], th[1], 0.03, 0.05, 20, rot=-s * 0.6), 'skin', None))
    # neck, ears, head, hair, face
    parts.append(('fill', 'neck', np.array([(-0.08, sho + 0.02), (0.08, sho + 0.02), (0.08, hc[1] - R * 0.7), (-0.08, hc[1] - R * 0.7)]), 'skin', 'noline'))
    if S.get('face') not in ('dot',) and not geo:
        for s in (-1, 1):
            parts.append(('fill', f'ear{s}', ellipse_pts(hc[0] + s * R * 0.97, hc[1] - R * 0.08, R * 0.15, R * 0.21, 24), 'skin', None))
    if geo:
        head = ellipse_pts(hc[0], hc[1], R, R, 64)
    elif S.get('face') == 'anime':   # a pointed chin
        t = np.linspace(0, 2 * math.pi, 72)
        x, y = np.cos(t), np.sin(t)
        y = np.where(y < 0, y * (1.0 + 0.12 * (1 - np.abs(x))), y)
        x = np.where(y < 0, x * (1 - 0.18 * np.clip(-y, 0, None) ** 1.5), x)
        head = np.stack((hc[0] + x * R * 0.95, hc[1] + y * R), 1)
    else:
        head = ellipse_pts(hc[0], hc[1], R, R * 0.97, 72)
    parts.append(('fill', 'head', head, 'skin', 'head'))
    hair = [(1.06, -0.06), (0.98, 0.42), (0.72, 0.84), (0.3, 1.06), (-0.18, 1.08), (-0.64, 0.9), (-0.98, 0.5),
            (-1.07, -0.02), (-0.92, 0.14), (-0.78, 0.38), (-0.66, 0.24), (-0.46, 0.5), (-0.36, 0.36), (-0.12, 0.6),
            (-0.02, 0.5), (0.24, 0.72), (0.5, 0.62), (0.78, 0.5), (0.98, 0.26)]
    if geo:   # a simple cap of hair with a straight diagonal fringe
        hair = [(1.04, 0.0), (0.9, 0.6), (0.4, 1.02), (-0.3, 1.04), (-0.86, 0.66), (-1.05, 0.05), (-0.7, 0.36), (0.9, 0.58)]
        hp = np.array([hc + np.array(p) * R for p in hair])
    else:
        hp = spline([hc + np.array(p) * R for p in hair], closed=True, n=6)
    parts.append(('fill', 'hair', hp, 'hair', 'hair'))
    if S.get('hair_hi'):
        hi = spline([hc + np.array(p) * R for p in ((0.1, 0.95), (0.55, 0.84), (0.8, 0.6), (0.6, 0.66), (0.25, 0.82))], closed=True, n=6)
        parts.append(('fill', 'hair_hi', hi, 'hair_hi', 'noline'))
    parts += _face(S, hc, R)
    return parts, (hc[1] + R * 1.1)


def _face(S, hc, R):
    f = S['face']
    out = []
    E = lambda x, y: hc + np.array((x, y)) * R   # noqa: E731
    if f == 'bean':
        for s in (-1, 1):
            c = E(s * 0.33, 0.0)
            out.append(('fill', f'eye{s}', ellipse_pts(c[0], c[1], R * 0.12, R * 0.2, 32), 'eye', 'noline'))
            g = c + np.array((R * 0.04, R * 0.08))
            out.append(('fill', f'glint{s}', ellipse_pts(g[0], g[1], R * 0.045, R * 0.05, 16), 'white', 'noline'))
    elif f in ('big', 'anime'):
        k = 1.0 if f == 'big' else 0.8
        for s in (-1, 1):
            c = E(s * 0.38, -0.06 if f == 'big' else 0.0)
            out.append(('fill', f'sclera{s}', ellipse_pts(c[0], c[1], R * 0.25 * k, R * 0.31 * k, 40), 'white', 'thin'))
            ic = c + np.array((-R * 0.03, -R * 0.04))
            out.append(('fill', f'iris{s}', ellipse_pts(ic[0], ic[1], R * 0.17 * k, R * 0.24 * k, 32), 'iris', 'noline'))
            out.append(('fill', f'pupil{s}', ellipse_pts(ic[0], ic[1], R * 0.09 * k, R * 0.13 * k, 24), 'eye', 'noline'))
            for (gx, gy, gr) in ((0.06, 0.1, 0.07), (-0.07, -0.1, 0.035)):
                g = ic + np.array((gx, gy)) * R * k
                out.append(('fill', f'glint{s}{gx}', ellipse_pts(g[0], g[1], R * gr * k, R * gr * k, 16), 'white', 'noline'))
            lash = [c + np.array((x, y)) * R * k for x, y in ((-0.27, 0.12), (-0.12, 0.3), (0.1, 0.32), (0.27, 0.16))]
            out.append(('line', f'lash{s}', spline(lash, closed=False, n=6), 'eye', 0.06 * R * k))
    elif f == 'dot':
        for s in (-1, 1):
            c = E(s * 0.3, 0.0)
            out.append(('fill', f'eye{s}', ellipse_pts(c[0], c[1], R * 0.075, R * 0.08, 24), 'eye', 'noline'))
    elif f == 'pie':
        for s in (-1, 1):
            c = E(s * 0.26, 0.02)
            out.append(('fill', f'eye{s}', ellipse_pts(c[0], c[1], R * 0.12, R * 0.25, 32), 'eye', 'noline'))
            wedge = np.array([c + np.array((s * 0.0, 0.06)) * R, c + np.array((s * 0.1, 0.2)) * R, c + np.array((s * 0.02, 0.22)) * R])
            out.append(('fill', f'cut{s}', wedge, 'white', 'noline'))
    # brows, worried: the inner ends lifted
    if f != 'pie':
        for s in (-1, 1):
            b = [E(s * 0.14, 0.38), E(s * 0.33, 0.42), E(s * 0.52, 0.33)] if f != 'big' else [E(s * 0.16, 0.42), E(s * 0.38, 0.46), E(s * 0.58, 0.38)]
            out.append(('line', f'brow{s}', spline(b, closed=False, n=6), 'hair', 0.075 * R))
    if f == 'pie':
        m = [E(-0.3, -0.3), E(-0.12, -0.46), E(0.12, -0.46), E(0.3, -0.3)]
    else:
        m = [E(-0.14, -0.46), E(0.0, -0.5), E(0.15, -0.45)]
    out.append(('line', 'mouth', spline(m, closed=False, n=6), 'mouth', 0.055 * R))
    if S.get('blush'):
        for s in (-1, 1):
            c = E(s * 0.55, -0.3)
            out.append(('fill', f'blush{s}', ellipse_pts(c[0], c[1], R * 0.14, R * 0.08, 24), 'blush', 'blush'))
    return out


def _shadow_mask(C, m, light, depth):
    """The part of a shape turned away from the light: the shape minus itself shifted towards the light."""
    lx, ly = light
    sh = C.shift(m, lx * depth, ly * depth)
    return np.clip(m - sh, 0, 1)


def _pattern(C, kind, period):
    H, W = C.H, C.W
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    p = period * C.D
    if kind == 'hatch':
        return (((x + y) % p) < p * 0.35).astype(np.float32)
    if kind == 'dots':
        u = (x * 0.7071 + y * 0.7071) / p
        v = (-x * 0.7071 + y * 0.7071) / p
        d = np.hypot(u - np.floor(u) - 0.5, v - np.floor(v) - 0.5)
        return np.clip((0.3 - d) * p * 0.5 + 0.5, 0, 1)
    if kind == 'streaks':
        rng = np.random.default_rng(5)
        noise = cv2.resize(rng.random((max(2, H // 40), max(2, W // 6))).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        return np.clip(0.5 + 0.5 * np.sin((x * 0.8 + y * 0.6) / (p * 0.25) + noise * 6.0), 0, 1)
    if kind == 'grain':
        rng = np.random.default_rng(9)
        n1 = cv2.resize(rng.random((H // 24 + 2, W // 24 + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        n2 = cv2.resize(rng.random((H // 6 + 2, W // 6 + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
        return np.clip(0.6 * n1 + 0.4 * n2, 0, 1)
    raise ValueError(kind)


def draw(style, D=300, ss=3, light=(-0.55, 0.65)):
    """Draws Jax in a style. Returns (RGBA uint8, feet point (x, y) px, top of the hair y px)."""
    S = STYLES[style]
    C = Canvas(D, w_units=2.7, h_units=5.4 if style == 'anime' else 4.0, ss=ss)
    parts, top = figure(S)
    lw = S.get('line', 0.03)
    ink = _c('ink', S) if not S.get('line_col') else hexc(S['line_col'])
    pats = {}

    def pat(kind, period):
        k = (kind, period)
        if k not in pats:
            pats[k] = _pattern(C, kind, period)
        return pats[k]

    for i, (kind, name, pts, ck, extra) in enumerate(parts):
        col = _c(ck, S)
        pts = np.asarray(pts, np.float64)
        if S.get('wobble') and kind == 'fill':
            pts = _wobble(pts, S['wobble'], i)
        if kind == 'line':
            w = extra
            m = C.stroke_mask(pts, w, closed=False)
            if S.get('double'):
                m = np.maximum(m, C.stroke_mask(_wobble(pts, S['wobble'] * 0.8, i + 50), w * 0.8, closed=False))
            C.put(m, col)
            continue
        m = C.mask(pts)
        if S.get('paper'):   # cut paper: a soft drop shadow under each piece, then the paper with a little grain
            C.put(C.blur(C.shift(m, 0.025, -0.03), 0.012), np.array((0.05, 0.04, 0.04), np.float32), 0.45)
        if S.get('water') and extra not in ('noline',):
            m = C.blur(m, 0.006)
        C.put(m, col)
        if extra == 'blush':
            continue
        if S.get('cel') and extra not in ('noline', 'thin') and ck not in ('eye', 'white', 'iris'):
            shm = _shadow_mask(C, m, light, 0.09 if extra != 'head' else 0.11)
            shm = C.blur(shm, 0.004)
            shade = col * S['cel'] * np.array((0.92, 0.95, 1.08), np.float32)
            C.put(shm, np.clip(shade, 0, 1))
            if S.get('hatch'):
                C.put(shm * pat('hatch', 0.05), ink, 0.75)
        if S.get('dots') and extra in ('body', 'head') :
            dm = m * (1 - _shadow_mask(C, m, (-light[0], -light[1]), 0.25)) * 0 + _shadow_mask(C, m, light, 0.2)
            C.put(dm * pat('dots', 0.045), np.clip(col * 0.55, 0, 1), 0.8)
        if S.get('streaks'):
            C.put(m * pat('streaks', 0.12), np.clip(col * 0.82, 0, 1), 0.5)
            C.put(m * (1 - pat('streaks', 0.12)) * 0.25, np.array((1, 1, 1), np.float32), 0.35)
        if S.get('paper'):
            C.put(m * pat('grain', 0.1), np.clip(col * 0.9, 0, 1), 0.35)
        if S.get('water'):   # the pigment pools darker at the edges and blooms unevenly inside
            edge = np.clip(m - cv2.erode(m, np.ones((5, 5), np.uint8), iterations=max(1, int(C.D * 0.006))), 0, 1)
            C.put(C.blur(edge, 0.004), np.clip(col * 0.72, 0, 1), 0.7)
            C.put(m * pat('grain', 0.1), np.clip(col * 0.85, 0, 1), 0.4)
        if lw and extra not in ('noline',):
            w = lw * (0.5 if extra == 'thin' else 1.0)
            line_col = np.clip(col * 0.42, 0, 1) if S.get('line_tint') else ink
            cl = pts if not S.get('wobble') else _wobble(pts, S['wobble'] * 0.6, i + 99)
            lm = C.stroke_mask(np.vstack((cl, cl[:1])), w, closed=True)
            if S.get('double'):
                lm = np.maximum(lm, C.stroke_mask(np.vstack((_wobble(pts, S['wobble'], i + 7),) * 1), w * 0.7, closed=True))
            if S.get('wobble') and style == 'comic':   # a brush line, thicker and thinner along its length
                lm = np.maximum(lm, C.stroke_mask(np.vstack((cl, cl[:1])), w * 1.4, closed=True) * pat('grain', 0.2))
            C.put(lm, line_col)
    img, foot = C.finish()
    top_px = foot[1] - top * D
    return img, foot, top_px


def place(bg, card, foot, top, spot, height_m, tint=0.45, rim=0.9, shadow=0.5):
    """Stands a drawn card in a background picture (float RGB 0..1): scaled so it is height_m tall at the spot,
    tinted by the scene's light, with a rim of that light on the side it comes from, a cast shadow along the
    ground and a soft contact shadow under the feet. spot: one camera's entry from bg2d.json, plus 'sun_color'."""
    H, W = bg.shape[:2]
    out = bg.copy()
    rgba = card.astype(np.float32) / 255
    fig_h = foot[1] - top
    k = height_m * spot['metre_px'] / fig_h
    nw, nh = max(1, int(round(rgba.shape[1] * k))), max(1, int(round(rgba.shape[0] * k)))
    rgba = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    fx, fy = foot[0] * k, foot[1] * k
    ox, oy = int(round(spot['foot'][0] - fx)), int(round(spot['foot'][1] - fy))
    layer = np.zeros((H, W, 4), np.float32)
    x0, y0 = max(0, ox), max(0, oy)
    x1, y1 = min(W, ox + nw), min(H, oy + nh)
    if x1 <= x0 or y1 <= y0:
        return out
    layer[y0:y1, x0:x1] = rgba[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    a = layer[..., 3]
    sun = np.array(spot.get('sun_color', (1.0, 0.8, 0.6)), np.float32)
    sun = sun / max(1e-3, sun.max())
    # the cast shadow: the silhouette laid along the ground, away from the sun
    up = np.array(spot['up'], np.float32) * height_m
    sv = np.array(spot['shadow'], np.float32) * (height_m / math.tan(math.radians(max(8.0, spot.get('sun_elev', 20.0)))))
    f = np.array(spot['foot'], np.float32)
    src = np.float32([f, f + up, f + np.array((60.0, 0.0), np.float32)])
    dst = np.float32([f, f + sv * 0.6, f + np.array((60.0, 0.0), np.float32)])
    Mx = cv2.getAffineTransform(src, dst)
    cast = cv2.warpAffine(a, Mx, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    cast = cv2.GaussianBlur(cast, (0, 0), max(1.0, spot['metre_px'] * 0.012))
    contact = np.zeros((H, W), np.float32)
    cv2.ellipse(contact, (int(f[0]), int(f[1])), (int(spot['metre_px'] * 0.28), int(spot['metre_px'] * 0.07)), 0, 0, 360, 1.0, -1)
    contact = cv2.GaussianBlur(contact, (0, 0), spot['metre_px'] * 0.05)
    shade_col = np.array((0.42, 0.36, 0.62), np.float32)   # cool, purple-blue shadows at sunset
    sh = np.clip(cast * shadow + contact * 0.45, 0, 0.8)[..., None] * (1 - a[..., None])
    out = out * (1 - sh) + out * shade_col * sh
    # the drawing, tinted by the light where it stands
    rgb = layer[..., :3] * ((1 - tint) + tint * sun)
    # a rim of light on the side the light comes from
    gx = cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=5)
    gy = cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=5)
    L = -np.array(spot['shadow'], np.float32)
    L = L / (np.linalg.norm(L) + 1e-6)
    facing = np.clip(-(gx * L[0] + gy * L[1]) / (np.hypot(gx, gy) + 1e-6), 0, 1)
    band = np.clip(a - cv2.erode(a, np.ones((3, 3), np.uint8), iterations=max(1, int(spot['metre_px'] * 0.006))), 0, 1)
    rgb = rgb + (band * facing * rim)[..., None] * sun * 0.6
    out = out * (1 - a[..., None]) + np.clip(rgb, 0, 1) * a[..., None]
    return out
