"""Two high school girls proved the impossible: the Zaxschool true story of Calcea Johnson and Ne'Kiya Jackson, in the
3D look (1080x1920, 30 fps). Blender renders the 3D world for every frame (world.py, along the camera in shots.py);
this script finishes each render after Ricks Clips' look (ink lines on the 3D edges, depth of field, a saturated
grade) and draws our painted cast into it through the same camera: each character stands at a point in the 3D set,
is scaled by its distance, gets a soft contact shadow on the floor, is hidden wherever the set is nearer (desks, the
podium, seat backs) and blurred like the set at that distance. Then the labels, bubbles, stamps and captions.

Usage: python edit.py out.mp4 --renders <dir> [--workers 3] [--range first end]
       python edit.py prefix --stills 1.0,3.5 --renders <dir>     (PNG stills; their frames must be rendered)
With --range it writes just frames first..end-1 (a piece to join with ffmpeg's concat), waiting for any frame Blender
hasn't rendered yet, so it can follow a render that is still running.
"""
import json
import math
import os
import pickle
import subprocess
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'lib'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
from cues import END, FPS, START, T, WORDS, norm, shot_at  # noqa: E402
from shots import FLIGHT, THROWS  # noqa: E402

RENDERS = sys.argv[sys.argv.index('--renders') + 1] if '--renders' in sys.argv else os.path.join(HERE, 'renders')


def _render_frame(i):
    import time
    p = os.path.join(RENDERS, 'data', f'{i:05d}.png')
    while not (os.path.exists(p) and time.time() - os.path.getmtime(p) > 2.0):   # not rendered (or still being written)
        time.sleep(1.0)
    return frame(i)


if __name__ == '__main__' and '--stills' not in sys.argv:
    from livepic import OUT_H, OUT_W   # noqa: E402
    out = sys.argv[1]
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 3
    n = int(round(END * FPS))
    first, end = (int(sys.argv[sys.argv.index('--range') + 1]), int(sys.argv[sys.argv.index('--range') + 2])) if '--range' in sys.argv else (0, n)
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OUT_W}x{OUT_H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', out], stdin=subprocess.PIPE)
    with Pool(workers) as pool:
        for i, fr in enumerate(pool.imap(_render_frame, range(first, end), chunksize=2)):
            ff.stdin.write(fr.tobytes())
            if i % 60 == 0:
                print(f'frame {first + i} ({i}/{end - first})', flush=True)
    ff.stdin.close()
    ff.wait()
    print('wrote', out, f'(frames {first}..{end - 1})')
    sys.exit(0)

import cast  # noqa: E402
from livepic import OUT_H, OUT_W, TextSprite, back, ease, ease_out, ramp, sparkle, to_u8  # noqa: E402

FONTS = os.path.join(ROOT, 'assets', 'fonts')
NUNITO, ANTON = (os.path.join(FONTS, f) for f in ('Nunito-Black.ttf', 'Anton-Regular.ttf'))
YELLOW, WHITE = (255, 214, 72), (255, 255, 255)
TRACK = json.load(open(os.path.join(HERE, 'track.json')))
H, W = OUT_H, OUT_W
FAR = 400.0
INK = np.array([0.07, 0.055, 0.05], np.float32)

# =============== the cast ===============
UNIFORM = dict(outfit="dress", top_col="#2b3a66", collar="#f6f3ec", length=1.15)
CALCEA = dict(hat="hair:puff", hat_col="#1c120d", skin="#8a5638", **UNIFORM)
NEKIYA = dict(hat="hair:long", hat_col="#1a120e", skin="#704428", **UNIFORM)
TEACHER = dict(hat="hair:long", hat_col="#3a2216", outfit="dress", top_col="#3f7f86", collar="#f0e6d8", length=1.3, specs=True, skin="#9a6444")
STUDENTS = [dict(hat="hair:puff", hat_col="#3a2416", skin="#5e3a22", **UNIFORM), dict(hat="hair:long", hat_col="#4a2c1a", skin="#9b6a48", **UNIFORM),
            dict(hat="hair:long", hat_col="#120c0a", skin="#4a2c1a", **UNIFORM)]
JAX = dict(hat="hair", top_col="#3f6b45")
D = 300
SPECS = {'calcea': (D, CALCEA, ['fresh', 'focused', 'starry', 'shock', 'smug'], 0.45),
         'nekiya': (D, NEKIYA, ['fresh', 'focused', 'starry', 'shock', 'smug'], -0.45),
         'nekiya_r': (D, NEKIYA, ['focused', 'shock'], 0.45),     # Ne'Kiya turned the other way (facing the teacher)
         'teacher': (D, TEACHER, ['fresh', 'smug', 'focused'], -0.45),
         'jax': (D, JAX, ['blank', 'fresh', 'shock'], 0.45)}
for k, lk in enumerate(STUDENTS):
    SPECS[f'student{k}'] = (D, lk, ['focused', 'fresh'], 0.35 if k % 2 == 0 else -0.35)


def build_cast():
    """Paints each cast member once and keeps it in art/cast/<name>.pkl (repainted only when its spec changes)."""
    os.makedirs(os.path.join(HERE, 'art', 'cast'), exist_ok=True)
    c = {}
    for name, spec in SPECS.items():
        path, key = os.path.join(HERE, 'art', 'cast', name + '.pkl'), repr(spec)
        if os.path.exists(path):
            with open(path, 'rb') as f:
                k, obj = pickle.load(f)
            if k == key:
                c[name] = obj
                continue
        obj = cast.Character(spec[0], spec[1], spec[2], turn=spec[3])
        with open(path, 'wb') as f:
            pickle.dump((key, obj), f)
        c[name] = obj
    return c


CAST = build_cast()
NTH = np.array(cast.Character.NECK_TO_HEAD)
HEIGHT = {'calcea': 1.62, 'nekiya': 1.64, 'teacher': 1.7, 'jax': 1.48, 'student0': 1.6, 'student1': 1.6, 'student2': 1.6}


def d_m(name):
    """A character's head size in metres (the figure is about 3.6 heads tall)."""
    return HEIGHT.get(name.split('_')[0], 1.65) / 3.6


def breath(t, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.3 + phase)


def blinking(t, times):
    return any(0 <= t - b < 0.11 for b in times)


# =============== camera ===============
class Cam:
    def __init__(self, fr):
        self.P = np.array(fr['pos'], float)
        f = np.array(fr['tgt'], float) - self.P
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, (0.0, 0.0, 1.0))
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.fpx = fr['lens'] / 36.0 * H
        self.focus = fr['focus']

    def project(self, X):
        d = np.asarray(X, float) - self.P
        zc = float(d @ self.f)
        if zc < 0.05:
            return None
        return np.array((W / 2 + self.fpx * float(d @ self.r) / zc, H / 2 - self.fpx * float(d @ self.u) / zc)), zc

    def coc(self, z):
        """Blur radius (px) for something at distance z, matching finish()'s depth of field."""
        fo = self.focus
        c = (z - fo) / (fo * 2.6) if z > fo else (fo - z) / (fo * 1.8)
        return 6.0 * min(1.0, max(0.0, c))


# =============== the finishing pass: ink, depth of field, grade ===============
def load16(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    return im[..., [2, 1, 0, 3]] if im.shape[2] == 4 else np.dstack((im[..., ::-1], np.ones(im.shape[:2], np.float32)))


def blur(img, s):
    return cv2.GaussianBlur(img, (0, 0), s) if s > 0.05 else img


def finish(i, cam):
    beauty = load16(os.path.join(RENDERS, 'beauty', f'{i:05d}.png'))
    data = load16(os.path.join(RENDERS, 'data', f'{i:05d}.png'))
    c = data[..., :3]
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    geo = data[..., 3]
    depth = np.where(geo > 0.5, c[..., 0] / np.maximum(geo, 1e-3) * FAR, FAR).astype(np.float32)
    ink_w = np.clip(c[..., 1] / np.maximum(geo, 1e-3), 0, 1) * geo
    col = beauty[..., :3].copy()
    # Silhouettes: depth jumps, drawn with the ink weight of the nearer surface
    ld = np.log(depth + 1)
    sob = lambda a, dx, dy: cv2.Sobel(a, cv2.CV_32F, dx, dy, ksize=3) / 8  # noqa: E731
    depth_e = np.hypot(sob(ld, 1, 0), sob(ld, 0, 1))
    best_d, near_w = depth.copy(), ink_w.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            dd = np.roll(np.roll(depth, dy, 0), dx, 1)
            ww = np.roll(np.roll(ink_w, dy, 0), dx, 1)
            closer = dd < best_d
            best_d = np.where(closer, dd, best_d)
            near_w = np.where(closer, ww, near_w)
    edge = np.clip((depth_e - 0.012) / 0.025, 0, 1) * near_w
    # Creases (where a surface turns): the inverse depth is flat across a plane, so its curvature marks the folds
    inv = 1.0 / np.maximum(depth, 0.05)
    lap = np.abs(cv2.Laplacian(inv, cv2.CV_32F, ksize=3)) / np.maximum(inv, 1e-4)
    edge = np.maximum(edge, np.clip((lap - 0.035) / 0.06, 0, 1) * ink_w * (geo > 0.5))
    near = np.clip(1 - np.log1p(depth) / np.log1p(25), 0, 1)
    mid = cv2.dilate(edge, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    thick = cv2.dilate(edge, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    ink = np.clip(blur(mid * (1 - near) + thick * near, 0.7) * 1.6, 0, 1) * np.clip(1.05 - np.log1p(depth) / np.log1p(FAR) * 0.5, 0.5, 1)
    img = col * (1 - ink[..., None]) + INK * ink[..., None]
    # A little haze far away (outdoors)
    haze = np.clip((depth - 40) / 320, 0, 0.22)[..., None] * (geo[..., None] > 0.5)
    img = img * (1 - haze) + np.array([0.82, 0.88, 0.92], np.float32) * haze
    # Depth of field around the focus
    fo = cam.focus
    cc = np.where(depth > fo, np.clip((depth - fo) / (fo * 2.6), 0, 1), np.clip((fo - depth) / (fo * 1.8), 0, 1)).astype(np.float32)
    cc = blur(cc, 2)[..., None]
    b1, b2 = blur(img, 2.4), blur(img, 6.0)
    img = img * (1 - np.clip(cc * 2, 0, 1)) + b1 * np.clip(cc * 2, 0, 1)
    img = img * (1 - np.clip(cc * 2 - 1, 0, 1)) + b2 * np.clip(cc * 2 - 1, 0, 1)
    return grade(img), depth


def grade(img):
    """Saturated, warm in the light, cool in the shade, crisp, no pure black."""
    lum = (img * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    img = lum + (img - lum) * 1.16
    img = img * (np.array([1.04, 1.0, 0.94], np.float32) * lum + np.array([0.92, 0.97, 1.08], np.float32) * (1 - lum))
    img = np.clip((img - 0.5) * 1.06 + 0.5, 0, 1)
    img = np.clip(img + 0.3 * (img - blur(img, 1.2)), 0, 1)
    return (0.025 + img * 0.975).astype(np.float32)


# =============== placing the cast in the 3D view ===============
def legs_stand(base, d, floor, spread=0.1):
    return {'l': (base + (-spread * d, 0), base + (-0.13 * d, 0.78 * d), (base[0] - 0.13 * d, floor - 0.07 * d)),
            'r': (base + (spread * d, 0), base + (0.13 * d, 0.78 * d), (base[0] + 0.13 * d, floor - 0.07 * d))}


def legs_seat(base, d, floor, dirn=1):
    legs = {}
    for side, off in (('l', -0.06), ('r', 0.06)):
        knee = base + (dirn * 0.55 * d + off * d, 0.05 * d)
        legs[side] = (base + (off * d, 0), knee, (knee[0] + dirn * 0.04 * d, floor - 0.07 * d))
    return legs


def hanging(neck, d):
    return {'l': dict(to=neck + (-0.4 * d, 0.95 * d), bend=(-1, 0.2), hand="fist"),
            'r': dict(to=neck + (0.4 * d, 0.95 * d), bend=(1, 0.2), hand="fist", side=-1)}


SPR_W, SPR_H = int(3.6 * D), int(5.7 * D)
FEET = np.array((SPR_W / 2, SPR_H - 0.5 * D))


def person(O, depth, cam, name, X, t, face, arms=None, seated=False, tint=(1.0, 1.0, 1.0), shadow=True, props=None, lean=0.0, tilt=0.0,
           props_mid=None, phase=0.0, blink_times=(), pop=0.0, zbias=0.0):
    """Draws a cast member standing (or seated, with X at the hips) at the 3D point X, as seen by cam.
    arms(neck, d, S): the arms dict in sprite pixels; S(world point) maps world points into sprite pixels (for hands
    that hold 3D things). props(F, S, neck, d): extra 2D things drawn over the character; props_mid goes between the
    body and the front arms (a paper held in both hands). zbias (m): set geometry up to this much nearer than X is
    still drawn behind the character (a chair seat under someone seated)."""
    pr = cam.project(X)
    if pr is None or pr[1] < 0.6:
        return None
    sp, zc = pr
    ch = CAST[name]
    k = d_m(name) * cam.fpx / zc / ch.D       # sprite px -> screen px
    if k * ch.D < 6:
        return None
    floor_px = 0.47 / d_m(name) * ch.D        # hips above the floor when seated (in sprite px)
    if seated:
        base = np.array((SPR_W / 2, SPR_H - 0.5 * D - floor_px))
        anchor = base
    else:
        base = FEET - (0, 1.55 * ch.D)
        anchor = FEET
    neck = ch.place(base, lean)

    def S(Xw):   # a world point -> sprite px
        p = cam.project(Xw)
        if p is None:
            return neck
        return (p[0] - sp) / k + anchor

    pose = dict(base=base, breath=breath(t, phase), face=face, lean=lean, tilt=tilt, pop=pop, toe=ch.s,
                legs=(legs_seat(base, ch.D, base[1] + floor_px, ch.s) if seated else legs_stand(base, ch.D, FEET[1])),
                arms=arms(neck, ch.D, S) if arms else hanging(neck, ch.D), blink=blinking(t, blink_times))
    if face + '_blink' not in ch.heads:
        pose['blink'] = False
    outs = []
    for bg in (0.0, 1.0):
        F = np.full((SPR_H, SPR_W, 3), bg, np.float32)
        if props_mid:
            info = ch.draw(F, pose, phase="back")
            props_mid(F, S, neck, ch.D)
            ch.draw(F, pose, phase="front")
        else:
            info = ch.draw(F, pose)
        if props:
            props(F, S, neck, ch.D)
        outs.append(F)
    a = np.clip(1 - (outs[1] - outs[0]).mean(axis=2), 0, 1)
    rgba = np.dstack((outs[0] * np.array(tint, np.float32), a))
    if shadow and not seated:
        contact_shadow(O, cam, X, d_m(name) * 0.62)
    composite(O, depth, rgba, k, sp - k * anchor, zc - zbias, cam.coc(zc))
    return dict(screen=sp, k=k, anchor=anchor, neck=neck, head=(neck + NTH * ch.D - anchor) * k + sp, zc=zc,
                hands={sd: (np.asarray(h) - anchor) * k + sp for sd, h in info['hands'].items()})


def composite(O, depth, rgba, k, offset, zc, sigma):
    """Scales a premultiplied RGBA sprite by k into the frame at offset, hidden where the set is nearer than zc."""
    h, w = rgba.shape[:2]
    x0, y0 = int(math.floor(offset[0])) - 2, int(math.floor(offset[1])) - 2
    x1, y1 = int(math.ceil(offset[0] + w * k)) + 2, int(math.ceil(offset[1] + h * k)) + 2
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if X1 <= X0 or Y1 <= Y0:
        return
    if k < 0.9:   # shrink with area averaging first (no jaggies), then place
        nw, nh = max(1, int(round(w * k))), max(1, int(round(h * k)))
        src = cv2.resize(rgba, (nw, nh), interpolation=cv2.INTER_AREA)
        M = np.array([[1.0, 0, offset[0] - X0], [0, 1.0, offset[1] - Y0]], np.float64)
    else:
        src = rgba
        M = np.array([[k, 0, offset[0] - X0], [0, k, offset[1] - Y0]], np.float64)
    spr = cv2.warpAffine(src, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    if sigma > 0.6:
        spr = cv2.GaussianBlur(spr, (0, 0), sigma)
    vis = (depth[Y0:Y1, X0:X1] >= zc - 0.12).astype(np.float32)
    vis = cv2.GaussianBlur(vis, (0, 0), 0.8)
    a = spr[..., 3:] * vis[..., None]
    reg = O[Y0:Y1, X0:X1]
    reg[:] = reg * (1 - a) + spr[..., :3] * vis[..., None]


def contact_shadow(O, cam, X, r):
    pts = []
    for a in np.linspace(0, 2 * math.pi, 24, endpoint=False):
        p = cam.project((X[0] + r * math.cos(a), X[1] + r * 0.8 * math.sin(a), X[2] + 0.01))
        if p is None:
            return
        pts.append(p[0])
    pts = np.array(pts)
    x0, y0 = np.floor(pts.min(axis=0)).astype(int) - 30
    x1, y1 = np.ceil(pts.max(axis=0)).astype(int) + 30
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if X1 <= X0 or Y1 <= Y0:
        return
    m = np.zeros((Y1 - Y0, X1 - X0), np.float32)
    cv2.fillPoly(m, [np.round((pts - (X0, Y0)) * 8).astype(np.int32)], 1.0, cv2.LINE_AA, 3)
    m = cv2.GaussianBlur(m, (0, 0), max(2.0, (x1 - x0) * 0.08))
    O[Y0:Y1, X0:X1] *= 1 - 0.32 * m[..., None]


SIL_R = 60   # head radius in the silhouette sprites (px)


def silhouettes():
    """Audience members seen from behind: head and shoulders in shade, a little light along the top edge."""
    hairs = [((0.13, 0.09, 0.07), 'short'), ((0.1, 0.07, 0.06), 'puff'), ((0.5, 0.48, 0.46), 'bald'), ((0.32, 0.2, 0.12), 'long'),
             ((0.08, 0.06, 0.05), 'bun'), ((0.55, 0.42, 0.24), 'short'), ((0.12, 0.08, 0.06), 'long'), ((0.42, 0.4, 0.38), 'short')]
    coats = [(0.16, 0.2, 0.36), (0.34, 0.12, 0.14), (0.26, 0.26, 0.28), (0.14, 0.26, 0.2), (0.3, 0.24, 0.18), (0.2, 0.18, 0.3)]
    R = SIL_R
    out = []
    for i, (hair, style) in enumerate(hairs):
        w, h = int(4.2 * R), int(4.4 * R)
        cx, cy = w / 2, 1.5 * R
        layers = []
        for bg in (0.0, 1.0):
            F = np.full((h, w, 3), bg, np.float32)
            coat = coats[i % len(coats)]
            sh = np.array([(cx - 1.75 * R, h), (cx - 1.6 * R, cy + 1.45 * R), (cx - 0.7 * R, cy + 0.95 * R), (cx + 0.7 * R, cy + 0.95 * R),
                           (cx + 1.6 * R, cy + 1.45 * R), (cx + 1.75 * R, h)], np.int32)
            cv2.fillPoly(F, [sh], coat, cv2.LINE_AA)
            cv2.polylines(F, [sh], False, tuple(INK.tolist()), 5, cv2.LINE_AA)
            skin = (0.42, 0.28, 0.2) if i % 3 else (0.6, 0.44, 0.34)
            cv2.rectangle(F, (int(cx - 0.42 * R), int(cy + 0.4 * R)), (int(cx + 0.42 * R), int(cy + 1.1 * R)), skin, -1)
            head = skin if style == 'bald' else hair
            cv2.ellipse(F, (int(cx), int(cy)), (int(0.92 * R), int(R)), 0, 0, 360, head, -1, cv2.LINE_AA)
            if style == 'bald':
                cv2.ellipse(F, (int(cx), int(cy + 0.15 * R)), (int(0.95 * R), int(0.8 * R)), 0, 20, 160, hair, int(0.35 * R), cv2.LINE_AA)
            elif style == 'puff':
                cv2.circle(F, (int(cx), int(cy - 0.25 * R)), int(1.2 * R), hair, -1, cv2.LINE_AA)
            elif style == 'bun':
                cv2.circle(F, (int(cx), int(cy - 0.95 * R)), int(0.45 * R), hair, -1, cv2.LINE_AA)
            elif style == 'long':
                cv2.ellipse(F, (int(cx), int(cy + 0.6 * R)), (int(1.0 * R), int(1.35 * R)), 0, 0, 360, hair, -1, cv2.LINE_AA)
            m = (np.abs(F - bg).sum(axis=2) > 0.02).astype(np.uint8)
            edge = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8)).astype(bool)
            top = np.zeros_like(m, bool)
            top[8:] = m[8:].astype(bool) & ~m[:-8].astype(bool)
            F[top & ~edge] = F[top & ~edge] * 0.45 + np.array((0.95, 0.9, 0.8), np.float32) * 0.3
            F[edge] = INK
            layers.append(F)
        a = np.clip(1 - (layers[1] - layers[0]).mean(axis=2), 0, 1)
        out.append((np.dstack((layers[0], a)), np.array((cx, cy))))
    return out


SILS = silhouettes()


def audience_member(O, depth, cam, X, i):
    """One audience member, head centre at the 3D point X."""
    pr = cam.project(X)
    if pr is None:
        return
    sp, zc = pr
    rgba, anchor = SILS[i % len(SILS)]
    k = 0.1 * cam.fpx / zc / SIL_R
    composite(O, depth, rgba, k, sp - k * anchor, zc, cam.coc(zc))


def glint(O, p, size, a=1.0):
    """A camera flash: a bright four-point star with a soft glow."""
    x, y = int(p[0]), int(p[1])
    R = int(size * 1.6) + 4
    x0, y0, x1, y1 = max(0, x - R), max(0, y - R), min(W, x + R + 1), min(H, y + R + 1)
    if x1 <= x0 or y1 <= y0:
        return
    m = np.zeros((y1 - y0, x1 - x0), np.float32)
    cx, cy = x - x0, y - y0
    cv2.line(m, (int(cx - size * 1.5), cy), (int(cx + size * 1.5), cy), 1.0, 3, cv2.LINE_AA)
    cv2.line(m, (cx, int(cy - size * 1.5)), (cx, int(cy + size * 1.5)), 1.0, 3, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)
    cv2.circle(m, (cx, cy), max(2, int(size * 0.28)), 1.0, -1, cv2.LINE_AA)
    m = np.maximum(m, cv2.GaussianBlur(m, (0, 0), size * 0.35) * 1.4)
    reg = O[y0:y1, x0:x1]
    reg[:] = 1 - (1 - reg) * (1 - np.clip(m * a, 0, 1)[..., None])


# =============== text, bubbles, stamps ===============
def rgba_img(im):
    a = np.asarray(im).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def put_rgba(O, rgba, pos, scale=1.0, ang=0.0, opacity=1.0):
    if abs(scale) < 0.02 or opacity <= 0:
        return
    h, w = rgba.shape[:2]
    cast.put(O, rgba, cast.affine((w / 2, h / 2), pos, ang, scale), opacity=opacity)


def speech(text, size=60, tail=-1):
    f = ImageFont.truetype(NUNITO, size)
    lines = text.split('\n')
    tw = max(int(f.getlength(ln)) for ln in lines)
    lh = int(size * 1.22)
    w, h = tw + 100, lh * len(lines) + 80
    im = Image.new('RGBA', (w, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tx = w * (0.28 if tail < 0 else 0.72)
    d.polygon([(tx - 26, h - 14), (tx + 26, h - 14), (tx - 50 * tail * -1, h + 50)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.rounded_rectangle((8, 8, w - 8, h - 8), radius=44, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=7)
    d.polygon([(tx - 20, h - 18), (tx + 20, h - 18), (tx - 44 * tail * -1, h + 40)], fill=(255, 255, 255, 255))
    for k, ln in enumerate(lines):
        d.text((w / 2, 40 + lh * (k + 0.5)), ln, font=f, fill=(30, 22, 17, 255), anchor="mm")
    return rgba_img(im)


def stamp(text, size=130, color=(200, 36, 30), seed=4):
    f = ImageFont.truetype(ANTON, size)
    bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + 90, bb[3] - bb[1] + 70
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, w - 8, h - 8), radius=18, outline=color + (255,), width=max(6, size // 11))
    d.text((w / 2, h / 2), text, font=f, fill=color + (255,), anchor="mm")
    a = np.asarray(im).astype(np.float32) / 255
    worn = cv2.GaussianBlur(np.random.default_rng(seed).random(a.shape[:2]).astype(np.float32), (0, 0), 1.5)
    a[..., 3] *= np.clip(0.6 + 1.4 * worn, 0, 1)
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def share_bubble():
    img = Image.new('RGBA', (560, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, 550, 150), radius=60, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=6)
    d.polygon([(420, 146), (480, 196), (450, 146)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.ellipse((34, 30, 134, 130), fill=(36, 132, 246, 255))
    d.arc((56, 62, 124, 146), 200, 285, fill=(255, 255, 255, 255), width=11)
    d.polygon([(100, 46), (124, 66), (98, 86)], fill=(255, 255, 255, 255))
    d.text((340, 80), "Send this to them", font=ImageFont.truetype(NUNITO, 44), fill=(30, 22, 17, 255), anchor="mm")
    return rgba_img(img)


def coin(text="$500"):
    im = Image.new('RGBA', (300, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((10, 10, 290, 290), fill=(226, 174, 52, 255), outline=(30, 22, 17, 255), width=10)
    d.ellipse((40, 40, 260, 260), outline=(255, 226, 120, 255), width=8)
    d.text((150, 154), text, font=ImageFont.truetype(ANTON, 96), fill=(30, 22, 17, 255), anchor="mm")
    return rgba_img(im)


def paper_sheet(lines=("a² + b² = c²",), check=True):
    """The proof on a sheet of paper (held up in her hands)."""
    im = Image.new('RGBA', (420, 540), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((6, 6, 414, 534), fill=(250, 248, 240, 255), outline=(30, 22, 17, 255), width=6)
    for k in range(9):
        d.line((40, 80 + 48 * k, 380, 80 + 48 * k), fill=(160, 190, 220, 255), width=3)
    d.polygon([(70, 300), (300, 300), (70, 140)], outline=(40, 60, 140, 255), width=6)
    d.text((210, 380), lines[0], font=ImageFont.truetype(NUNITO, 52), fill=(40, 60, 140, 255), anchor="mm")
    if check:
        d.line([(150, 460), (190, 500), (280, 420)], fill=(30, 150, 70, 255), width=16)
    return rgba_img(im)


def test_paper():
    im = Image.new('RGBA', (420, 540), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((6, 6, 414, 534), fill=(250, 248, 240, 255), outline=(30, 22, 17, 255), width=6)
    d.text((60, 70), "MATH TEST", font=ImageFont.truetype(NUNITO, 40), fill=(30, 22, 17, 255), anchor="lm")
    for k in range(6):
        d.line((50, 150 + 55 * k, 370, 150 + 55 * k), fill=(160, 160, 170, 255), width=3)
    d.text((300, 330), "F", font=ImageFont.truetype(ANTON, 220), fill=(206, 36, 30, 255), anchor="mm")
    d.ellipse((190, 210, 410, 450), outline=(206, 36, 30, 255), width=10)
    return rgba_img(im)


def loop_arrows():
    """Circular reasoning: TRIG and a² + b² = c², each pointing back at the other."""
    im = Image.new('RGBA', (900, 700), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for (box, text) in (((40, 40, 420, 190), "TRIG"), ((420, 470, 880, 640), "a² + b² = c²")):
        d.rounded_rectangle(box, radius=40, fill=(255, 255, 255, 240), outline=(30, 22, 17, 255), width=8)
        d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), text, font=ImageFont.truetype(ANTON, 90), fill=(30, 22, 17, 255), anchor="mm")
    col = (206, 56, 46, 255)
    d.arc((300, 120, 820, 560), 280, 30, fill=col, width=18)
    d.polygon([(780, 430), (840, 420), (800, 480)], fill=col)
    d.arc((80, 160, 600, 600), 100, 210, fill=col, width=18)
    d.polygon([(120, 260), (70, 300), (150, 310)], fill=col)
    return rgba_img(im)


def burst(n=12, size=260, col=(255, 214, 72)):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = size / 2
    pts = []
    for k in range(2 * n):
        r = c * (0.95 if k % 2 == 0 else 0.5)
        a = math.pi * k / n
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=col + (255,), outline=(30, 22, 17, 255))
    return rgba_img(im)


def spark(O, pts, t, **kw):
    pts = [(int(round(x)), int(round(y))) for x, y in pts]
    sparkle(O, [p for p in pts if 60 <= p[0] < W - 60 and 60 <= p[1] < H - 60], t, **kw)


UI = {
    'calcea': TextSprite.pill("CALCEA JOHNSON", NUNITO, 40, bg=(43, 58, 102)),
    'nekiya': TextSprite.pill("NE'KIYA JACKSON", NUNITO, 40, bg=(43, 58, 102)),
    'impossible': stamp("IMPOSSIBLE", 120),
    'coin': coin(),
    'place': TextSprite.pill("NEW ORLEANS  •  2022", NUNITO, 50, bg=(150, 34, 40)),
    'formula': TextSprite("a² + b² = c²", ANTON, 160, fill=WHITE, stroke_w=12),
    'years': TextSprite.pill("2,000+ YEARS OLD", NUNITO, 50, bg=(150, 34, 40)),
    'a2': TextSprite("a²", ANTON, 120, fill=WHITE, stroke_w=10), 'b2': TextSprite("b²", ANTON, 120, fill=WHITE, stroke_w=10),
    'c2': TextSprite("c²", ANTON, 120, fill=WHITE, stroke_w=10),
    'loop': loop_arrows(),
    'q': TextSprite("?", ANTON, 160, fill=YELLOW, stroke_w=11),
    'present': speech("You should present\nthis at a conference!", 50, tail=1),
    'joking': speech("Are you joking?", 60, tail=-1),
    'expect': speech("People might expect\ntoo much out of me...", 50, tail=1),
    'pharmacy': TextSprite.pill("PHARMACY", NUNITO, 46, bg=(40, 120, 90)),
    'engineering': TextSprite.pill("ENGINEERING", NUNITO, 46, bg=(200, 110, 30)),
    'proof': paper_sheet(),
    'test': test_paper(),
    'burst': burst(),
    'shoutout': TextSprite("SHOUTOUT!", ANTON, 130, fill=YELLOW, stroke_w=11),
    'share': share_bubble(),
    'month': {m: TextSprite(m, ANTON, 60, fill=WHITE, stroke=(150, 30, 26), stroke_w=4, shadow=0.0) for m in ("DEC", "JAN", "FEB", "MAR")},
}
_COUNT = {}


def count_sprite(n):
    if n not in _COUNT:
        _COUNT[n] = TextSprite(f"{n} PROOFS" if n > 1 else "1 PROOF", ANTON, 150, fill=YELLOW, stroke_w=12)
    return _COUNT[n]


def bubble_at(O, rgba, head, t, t0, dy=-260, dx=0, scale=1.0, ang=0.0, t1=None):
    if t < t0 or (t1 is not None and t >= t1):
        return
    k = back(ramp(t, t0, t0 + 0.2)) * ((1 - ramp(t, t1 - 0.15, t1)) if t1 is not None else 1)
    put_rgba(O, rgba, (min(max(head[0] + dx, 300), W - 300), max(head[1] + dy, 180)), scale * k, ang)


def label_at(O, spr, p, t, t0, t1=None, scale=1.0, rot=0.0):
    if t < t0 or (t1 is not None and t >= t1):
        return
    k = back(ramp(t, t0, t0 + 0.2)) * (1 - ramp(t, t1 - 0.25, t1) if t1 else 1)
    spr.draw(O, p[0], p[1], scale=scale * k, rot=rot)


# =============== the shots ===============
GIRLS_AT_BOARD = {'calcea': (-0.65, 4.95, 0.0), 'nekiya': (0.65, 4.95, 0.0)}


def girls_board(O, depth, cam, t, faces=('fresh', 'smug'), puzzled=False):
    out = {}
    for (name, X), face in zip(GIRLS_AT_BOARD.items(), faces):
        if name == 'calcea' and puzzled:
            def arms(neck, d, S):   # scratching her head
                a = hanging(neck, d)
                a['r'] = dict(to=neck + (0.42 * d, -0.35 * d), bend=(1, 0.4), hand="point", ang=-1.4, side=-1, front=True)
                return a
        elif name == 'calcea':
            def arms(neck, d, S):   # one finger up
                a = hanging(neck, d)
                a['r'] = dict(to=neck + (0.74 * d, -0.66 * d), bend=(1, 0.35), hand="point", ang=-1.5, side=-1, front=True)
                return a
        elif puzzled:
            def arms(neck, d, S):   # a shrug
                return {'l': dict(to=neck + (-0.78 * d, 0.12 * d), bend=(-1, 0.5), hand="flat", ang=math.radians(-150), side=1, front=True),
                        'r': dict(to=neck + (0.78 * d, 0.12 * d), bend=(1, 0.5), hand="flat", ang=math.radians(-30), side=-1, front=True)}
        else:
            def arms(neck, d, S):   # arms crossed, confident
                return {'l': dict(to=neck + (0.2 * d, 0.5 * d), bend=(-1, 0.6), hand="fist", side=1, front=True),
                        'r': dict(to=neck + (-0.2 * d, 0.42 * d), bend=(1, 0.6), hand="fist", side=-1, front=True)}
        out[name] = person(O, depth, cam, name, X, t, face, arms, blink_times=(1.6, 4.9, 27.4) if name == 'calcea' else (2.7, 27.9))
    return out


def shot_hook(O, depth, cam, t):
    g = girls_board(O, depth, cam, t)
    if t >= T['girls0'] - 0.1:
        ps = {name: g[name]['head'] + (0, -0.85 * g[name]['k'] * D) for name in ('calcea', 'nekiya') if g.get(name)}
        if len(ps) == 2:   # far away the girls stand close together: push the name tags apart so they don't overlap
            a, b = ps['calcea'].copy(), ps['nekiya'].copy()
            need = (UI['calcea'].w + UI['nekiya'].w) / 2 + 18
            if b[0] - a[0] < need:
                mid = (a[0] + b[0]) / 2
                a[0], b[0] = mid - need / 2, mid + need / 2
                shift = max(0.0, 24 + UI['calcea'].w / 2 - a[0]) - max(0.0, b[0] + UI['nekiya'].w / 2 - (W - 24))
                a[0] += shift
                b[0] += shift
            ps = {'calcea': a, 'nekiya': b}
        for name, p in ps.items():
            label_at(O, UI[name], p, t, T['girls0'] - 0.1 + (0.15 if name == 'nekiya' else 0))
    if t >= T['impossible0']:
        k = ramp(t, T['impossible0'], T['impossible0'] + 0.08)
        put_rgba(O, UI['impossible'], (540, 520), 1.5 - 0.5 * k, -10, opacity=k * (1 - ramp(t, T['n500'] - 0.3, T['n500'])))
    if t >= T['n500'] - 0.05:
        put_rgba(O, UI['coin'], (540, 470 + 10 * math.sin(2 * math.pi * 1.2 * t)), back(ramp(t, T['n500'] - 0.05, T['n500'] + 0.25)) * 1.05, 6)
        spark(O, [(400, 380), (690, 400), (540, 300)], t, size=28, k=0.9, seed=3)


SEATS = [((-2.6, 0.0), 'student0'), ((-0.8, 0.0), 'student1'), ((1.0, 0.0), 'student2'), ((-2.6, 1.35), 'student1'), ((-0.8, 1.35), 'calcea'),
         ((1.0, 1.35), 'student0'), ((-2.6, 2.7), 'student2'), ((-0.8, 2.7), 'nekiya'), ((1.0, 2.7), 'student1')]


def shot_contest(O, depth, cam, t):
    for k, ((x, y), name) in enumerate(SEATS):
        def arms(neck, d, S, y=y):   # hands on the desk
            return {'l': dict(to=neck + (-0.25 * d, 0.62 * d), bend=(-0.5, 1), hand="flat", ang=math.radians(-160), side=1, front=True),
                    'r': dict(to=neck + (0.25 * d, 0.62 * d), bend=(0.5, 1), hand="flat", ang=math.radians(-20), side=-1, front=True)}
        face = 'fresh' if t >= T['bonus'] and name in ('calcea', 'nekiya') else 'focused'
        person(O, depth, cam, name, (x, y - 0.42, 0.47), t, face, arms, seated=True, phase=k, blink_times=(START['contest'] + 2 + 0.6 * k,))
    label_at(O, UI['place'], (540, 250), t, T['y2022'] - 0.1)
    if t >= T['bonus']:
        for name in ('calcea', 'nekiya'):
            x, y = dict((n, p) for p, n in SEATS)[name]
            p = cam.project((x, y - 0.42, 1.9))
            if p is not None:
                UI['q'].draw(O, p[0][0], p[0][1], scale=0.6 * back(ramp(t, T['bonus'], T['bonus'] + 0.2)), rot=8)


DIAGRAM = {'a2': (-3.5, -0.3, 6.1), 'b2': (0.0, -0.3, 2.6), 'c2': (1.5, -0.3, 8.1)}
GIRLS_AT_BOOK = {'calcea': (1.35, -4.6, 0.0), 'nekiya': (2.05, -4.9, 0.0)}


def girls_diagram(O, depth, cam, t):
    for name, X in GIRLS_AT_BOOK.items():
        def arms(neck, d, S):
            a = hanging(neck, d)
            a['r'] = dict(to=neck + (0.45 * d, -0.5 * d), bend=(1, 0.3), hand="point", ang=-1.2, side=-1, front=True)
            return a
        person(O, depth, cam, name, X, t, 'starry', arms if name == 'calcea' else None, phase=1.0 if name == 'nekiya' else 0.0)


def shot_theorem(O, depth, cam, t):
    girls_diagram(O, depth, cam, t)
    for key, X in DIAGRAM.items():
        p = cam.project(X)
        if p is not None and t >= T['pythagorean'] - 0.1:
            UI[key].draw(O, p[0][0], p[0][1], scale=back(ramp(t, T['pythagorean'] - 0.1 + 0.1 * list(DIAGRAM).index(key), T['pythagorean'] + 0.3)))
    label_at(O, UI['formula'], (540, 300), t, T['pythagorean'] - 0.1)
    label_at(O, UI['years'], (540, 470), t, T['n2000'] - 0.1)


def shot_impossible(O, depth, cam, t):
    # (no girls here: on the close-up of the book they'd stand right beside the camera, and the wide view leaves them
    # just outside the frame)
    if t >= T['impossible3'] - 0.05:
        p = cam.project((3.6, -3.4, 1.13))
        k = ramp(t, T['impossible3'] - 0.05, T['impossible3'] + 0.05)
        if p is not None:
            put_rgba(O, UI['impossible'], p[0] + (0, -40), (1.4 - 0.4 * k) * 0.9, -12, opacity=k * (1 - ramp(t, T['because'] + 0.4, T['because'] + 0.8)))
    if t >= T['trig3b'] - 0.2:
        k = back(ramp(t, T['trig3b'] - 0.2, T['trig3b'] + 0.15))
        put_rgba(O, UI['loop'], (540, 560), 0.95 * k, 4 * math.sin(2 * math.pi * 0.6 * t))


def shot_didnt(O, depth, cam, t):
    g = girls_board(O, depth, cam, t, faces=('fresh', 'fresh'), puzzled=True)
    if t >= T['know'] - 0.1:
        for name in g:
            if g[name]:
                UI['q'].draw(O, g[name]['head'][0] + 30, g[name]['head'][1] - 0.85 * g[name]['k'] * D,
                             scale=0.8 * back(ramp(t, T['know'] - 0.1 + (0.12 if name == 'nekiya' else 0), T['know'] + 0.2)), rot=10)


# ---------- the bedroom: months of crumpled paper, then the proof ----------
B_TINT = (0.84, 0.76, 0.7)
CHAIR_B = (-0.15, 1.1, 0.48)
BIN_TOP = (0.95, 1.45, 0.4)
CAL_BAND = (1.15, 1.97, 1.765)
MONTHS = ("DEC", "JAN", "FEB", "MAR")


def paper_ball(seed, R=60):
    """A crumpled ball of paper (premultiplied RGBA), centre at (1.3R, 1.3R)."""
    rng = np.random.default_rng(seed)
    w = h = int(2.6 * R)
    c = w / 2
    n = 12
    ang = np.sort(rng.uniform(0, 2 * np.pi, n))
    rad = R * rng.uniform(0.8, 1.08, n)
    pts = np.stack((c + rad * np.cos(ang), c + rad * np.sin(ang)), 1).astype(np.int32)
    creases = [((c + 0.8 * R * math.cos(a0), c + 0.8 * R * math.sin(a0)), (c + 0.25 * R * math.cos(a1), c + 0.25 * R * math.sin(a1)))
               for a0, a1 in rng.uniform(0, 2 * np.pi, (6, 2))]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    shade = 1 - 0.28 * np.clip(((xx - c) * 0.5 + (yy - c)) / (1.2 * R), 0, 1)
    layers = []
    for bg in (0.0, 1.0):
        F = np.full((h, w, 3), bg, np.float32)
        m = np.zeros((h, w), np.float32)
        cv2.fillPoly(m, [pts], 1.0, cv2.LINE_AA)
        F = F * (1 - m[..., None]) + (np.array((0.97, 0.96, 0.92), np.float32) * shade[..., None]) * m[..., None]
        for p0, p1 in creases:
            cv2.line(F, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), (0.6, 0.58, 0.56), 4, cv2.LINE_AA)
        cv2.polylines(F, [pts], True, tuple(INK.tolist()), 6, cv2.LINE_AA)
        layers.append(F)
    a = np.clip(1 - (layers[1] - layers[0]).mean(axis=2), 0, 1)
    return np.dstack((layers[0], a))


BALLS = [paper_ball(s) for s in range(4)]


def ball(O, depth, p, z, cam, i, spin=0.0):
    """A ball of paper 9 cm across at screen point p, depth z."""
    k = 0.09 * cam.fpx / z / 120
    rgba = BALLS[i % len(BALLS)]
    if abs(spin) > 0.01:
        h, w = rgba.shape[:2]
        rgba = cv2.warpAffine(rgba, cv2.getRotationMatrix2D((w / 2, h / 2), spin, 1.0), (w, h))
    composite(O, depth, rgba, k, np.asarray(p) - k * np.array((78.0, 78.0)), z, 0.0)


def throw_state(t):
    """(throw index, u): u runs -1 (wind-up starts) .. 0 (release) .. 1 (follow-through ends); (None, None) between throws."""
    for k, r in enumerate(THROWS):
        if r - 0.24 <= t < r + 0.2:
            return k, ((t - r) / 0.24 if t < r else (t - r) / 0.2)
    return None, None


def lerp_keys(keys, u):
    for (u0, a), (u1, b) in zip(keys, keys[1:]):
        if u <= u1:
            s = ease((u - u0) / max(1e-6, u1 - u0))
            return tuple(x + (y - x) * s for x, y in zip(a, b))
    return keys[-1][1]


RELEASE = (0.88, -0.15)   # where she lets go (in D from the neck): out to the side, never across her face
THROW_KEYS = [(-1.0, (0.16, 0.5)), (-0.7, (0.64, 0.12)), (-0.38, (0.6, -0.74)), (0.0, RELEASE), (1.0, (0.8, 0.3))]


def shot_months(O, depth, cam, t):
    k, u = throw_state(t)
    crumple = 0.04 * math.sin(2 * math.pi * 5 * t)

    def arms(neck, d, S):
        rest = (0.16, 0.5 + crumple)
        if k is None:
            r = rest
        else:
            r = lerp_keys(THROW_KEYS, u)
            if u > 0.6:   # drift back to rest
                r = tuple(a + (b - a) * (u - 0.6) / 0.4 for a, b in zip(r, rest))
        return {'l': dict(to=neck + (-0.06 * d, (0.55 - crumple) * d), bend=(-1, 0.5), hand="fist", side=1, front=True),
                'r': dict(to=neck + (r[0] * d, r[1] * d), bend=(1, 0.4), hand="fist", side=-1, front=True)}
    face = 'focused' if t < T['crumpled'] - 0.2 else 'shock'
    g = person(O, depth, cam, 'calcea', CHAIR_B, t, face, arms, seated=True, tint=B_TINT, blink_times=(29.6, 31.9), zbias=0.25)
    pb = cam.project(BIN_TOP)
    if g and pb is not None:
        if k is not None and u < 0:   # the ball in her hand
            ball(O, depth, g['hands']['r'], g['zc'] - 0.1, cam, k)
        h0 = g['screen'] + g['k'] * (g['neck'] + np.array(RELEASE) * D - g['anchor'])   # where she lets go
        for j, r in enumerate(THROWS):   # balls in flight
            if r <= t < r + FLIGHT:
                s = (t - r) / FLIGHT
                p = h0 + (pb[0] - h0) * s + np.array((0, -0.45 * abs(pb[0][0] - h0[0]) * math.sin(math.pi * s)))
                z = g['zc'] + (pb[1] - g['zc']) * s
                ball(O, depth, p, z - 0.05, cam, j, spin=360 * s)
    # The calendar: the months go by
    pc = cam.project(CAL_BAND)
    if pc is not None:
        mi = min(3, int(4 * ramp(t, START['months'] + 0.2, T['paper'])))
        sp = UI['month'][MONTHS[mi]]
        size = 0.06 * cam.fpx / pc[1]
        flip = mi > 0 and t - (START['months'] + 0.2 + mi * (T['paper'] - START['months'] - 0.2) / 4) < 0.12
        sp.draw(O, pc[0][0], pc[0][1], scale=size / 45 * (0.75 if flip else 1.0))


def shot_didit(O, depth, cam, t):
    up = ease_out(ramp(t, START['didit'] + 0.05, T['did6'] + 0.08))

    def arms(neck, d, S):
        y = (0.55 - 1.75 * up) * d
        return {'l': dict(to=neck + (-0.42 * d, y), bend=(-1, 0.25), hand="fist", side=1, front=True),
                'r': dict(to=neck + (0.42 * d, y), bend=(1, 0.25), hand="fist", side=-1, front=True)}

    def paper(F, S, neck, d):
        cy = (0.82 - 2.35 * up) * d   # the sheet's centre: in front of her chest, then up above her head
        cast.put(F, UI['proof'], cast.affine((210, 270), neck + (0, cy), 0, 0.0021 * d))
    face = 'starry' if t >= T['did6'] else 'focused'
    g = person(O, depth, cam, 'calcea', (-0.15, 0.72, 0.0), t, face, arms, tint=B_TINT, props_mid=paper,
               pop=0.06 * (1 - ramp(t, T['did6'], T['did6'] + 0.3)) * (t >= T['did6']))
    if g and t >= T['did6']:
        h = g['head']
        r = g['k'] * D
        spark(O, [h + (-1.2 * r, -0.4 * r), h + (1.2 * r, -0.5 * r), h + (-0.9 * r, -2.0 * r), h + (0.9 * r, -2.1 * r)], t, size=34, k=0.95, seed=5)


# ---------- the teacher: "Are you joking?" ----------
TEACH = {'teacher': (2.7, 3.7, 0.0), 'nekiya_r': (1.4, 3.8, 0.0), 'calcea': (0.7, 3.95, 0.0)}


def shot_teacher(O, depth, cam, t):
    def tarms(neck, d, S):   # the teacher points at them
        a = hanging(neck, d)
        if t >= T['present'] - 0.3:
            a['l'] = dict(to=neck + (-0.8 * d, 0.05 * d), bend=(-1, 0.3), hand="point", ang=math.pi, side=1, front=True)
        return a
    faces = {'teacher': 'fresh' if t < T['conference'] else 'smug', 'calcea': 'fresh' if t < T['conference'] else 'shock',
             'nekiya_r': 'focused' if t < T['asked'] - 0.1 else 'shock'}
    g = {}
    for name, X in TEACH.items():   # farthest first
        g[name] = person(O, depth, cam, name, X, t, faces[name], tarms if name == 'teacher' else None,
                         phase={'teacher': 0.0, 'nekiya_r': 1.0, 'calcea': 2.0}[name],
                         blink_times={'teacher': (39.0, 41.2), 'calcea': (38.4, 40.1), 'nekiya_r': (39.6,)}[name])
    if g.get('teacher'):
        bubble_at(O, UI['present'], g['teacher']['head'], t, T['present'] - 0.25, dy=-0.95 * g['teacher']['k'] * D - 120, dx=-80,
                  t1=T['asked'] - 0.2)
    if g.get('nekiya_r'):
        bubble_at(O, UI['joking'], g['nekiya_r']['head'], t, T['asked'] + 0.3, dy=-0.9 * g['nekiya_r']['k'] * D - 110, dx=150)


# ---------- the conference ----------
SEATS_C = [(x, 1.0 + 1.15 * r) for r in range(6) for x in [-5.4 + 1.2 * k for k in range(10)] if abs(x) > 0.7]


def shot_blewup(O, depth, cam, t):
    for name, X, face, pts in (('calcea', (2.6, 11.55, 0.6), 'fresh', None), ('nekiya', (1.55, 11.35, 0.6), 'starry', 'screen')):
        def arms(neck, d, S, pts=pts):
            a = hanging(neck, d)
            if pts:
                a['l'] = dict(to=neck + (-0.6 * d, -0.45 * d), bend=(-1, 0.3), hand="point", ang=-2.2, side=1, front=True)
            return a
        person(O, depth, cam, name, X, t, face, arms)
    clap = t >= T['blew'] - 0.1
    for i in sorted(range(len(SEATS_C)), key=lambda i: -SEATS_C[i][1]):   # the audience, back rows first
        x, y = SEATS_C[i]
        bob = 0.025 * math.sin(2 * math.pi * 2.6 * t + i * 1.7) * clap
        audience_member(O, depth, cam, (x, y - 0.02, 1.2 + bob), (i * 5 + i // 8) % len(SILS))
    if clap:   # camera flashes
        rng = np.random.default_rng(1000 + int(t * 15))
        for _ in range(5):
            if rng.random() < 0.6:
                glint(O, (rng.uniform(60, W - 60), rng.uniform(900, 1260)), rng.uniform(24, 44))
        if t >= T['blew']:
            O[:] = O + (1 - O) * 0.3 * max(0.0, 1 - (t - T['blew']) / 0.2)


# ---------- the keys to the city ----------
KEY_HOLD = {'calcea': ((-1.35, 4.65, 0.9), (-0.85, 4.45, 1.8)), 'nekiya': ((0.85, 4.65, 0.9), (0.45, 4.45, 1.9))}
CONFETTI = [(np.random.default_rng(31 + i).uniform(0, W), np.random.default_rng(71 + i).uniform(-900, -20), np.random.default_rng(97 + i).uniform(360, 620),
             np.random.default_rng(13 + i).uniform(0, 6.28), i % 5) for i in range(70)]
CONF_COL = [(0.95, 0.78, 0.25), (0.85, 0.2, 0.18), (0.25, 0.4, 0.8), (0.96, 0.95, 0.9), (0.4, 0.7, 0.4)]


def confetti(O, t, t0):
    dt = t - t0
    for (x, y0, vy, ph, c) in CONFETTI:
        y = y0 + vy * dt
        if 0 < y < H:
            xx = x + 30 * math.sin(ph + 3 * dt)
            a = ph + 4 * dt
            pts = np.array([(xx + 12 * math.cos(a) - 6 * math.sin(a), y + 12 * math.sin(a) + 6 * math.cos(a)),
                            (xx - 12 * math.cos(a) - 6 * math.sin(a), y - 12 * math.sin(a) + 6 * math.cos(a)),
                            (xx - 12 * math.cos(a) + 6 * math.sin(a), y - 12 * math.sin(a) - 6 * math.cos(a)),
                            (xx + 12 * math.cos(a) + 6 * math.sin(a), y + 12 * math.sin(a) - 6 * math.cos(a))], np.int32)
            cv2.fillConvexPoly(O, pts, CONF_COL[c], cv2.LINE_AA)


def shot_keys(O, depth, cam, t):
    for name, (X, hold) in KEY_HOLD.items():
        def arms(neck, d, S, hold=hold):
            h = S(hold)
            return {'l': dict(to=h + (-0.06 * d, 0.02 * d), bend=(-1, 0.4), hand="fist", side=1, front=True),
                    'r': dict(to=h + (0.06 * d, 0.03 * d), bend=(1, 0.4), hand="fist", side=-1, front=True)}
        person(O, depth, cam, name, X, t, 'starry' if t >= T['city'] else 'fresh', arms, phase=name == 'nekiya')
    if t >= T['keys']:
        confetti(O, t, T['keys'])
    if t >= T['shoutout'] - 0.1:
        k = back(ramp(t, T['shoutout'] - 0.1, T['shoutout'] + 0.15))
        put_rgba(O, UI['burst'], (540, 235), 1.6 * k, 20 * t)
        UI['shoutout'].draw(O, 540, 235, scale=0.75 * k, rot=-6)


# ---------- the journal ----------
JOURNAL = (2.95, 4.35, 0.8)
GIRLS_JOURNAL = {'calcea': (2.5, 5.2, 0.0), 'nekiya': (3.42, 5.2, 0.0)}


def shot_journal(O, depth, cam, t):
    for name, X in GIRLS_JOURNAL.items():
        person(O, depth, cam, name, X, t, 'starry' if t >= T['ten'] else 'fresh', phase=name == 'nekiya', blink_times=(50.2, 52.0))
    if t >= T['ten'] - 0.1:
        n = min(10, 1 + int(9 * ramp(t, T['ten'] - 0.1, T['ten'] + 0.5)))
        count_sprite(n).draw(O, 540, 255, scale=back(ramp(t, T['ten'] - 0.1, T['ten'] + 0.1)) * (1 + 0.06 * (n == 10) * math.sin(2 * math.pi * 3 * t)))
        p = cam.project(JOURNAL)
        if p is not None:
            spark(O, [p[0] + (-250, -60), p[0] + (240, -80), p[0] + (-150, 90), p[0] + (170, 100)], t, size=30, k=0.9, seed=11)


# ---------- not going into math ----------
WINDOW_GIRLS = {'calcea': (-3.25, 1.3, 0.0), 'nekiya': (-3.25, 2.5, 0.0)}


def shot_notmath(O, depth, cam, t):
    g = {}
    for name, X in WINDOW_GIRLS.items():
        face = 'smug' if name == 'nekiya' and t >= T['joked'] - 0.2 else 'fresh'
        g[name] = person(O, depth, cam, name, X, t, face, phase=name == 'nekiya', blink_times=(55.5, 57.9))
    for name, key in (('calcea', 'engineering'), ('nekiya', 'pharmacy')):
        if g.get(name):
            label_at(O, UI[key], g[name]['head'] + (0, -0.9 * g[name]['k'] * D), t, T['neither'] + 0.3 + (0.2 if name == 'nekiya' else 0),
                     T['joked'] - 0.1)
    if g.get('nekiya'):
        bubble_at(O, UI['expect'], g['nekiya']['head'], t, T['joked'], dy=-0.9 * g['nekiya']['k'] * D - 130, dx=-40)


# ---------- the call to action ----------
def shot_cta(O, depth, cam, t):
    shown = ease_out(ramp(t, START['cta'] + 0.15, T['friend']))

    def arms(neck, d, S):
        return {'l': dict(to=neck + (-0.3 * d, 0.62 * d), bend=(-0.5, 1), hand="flat", ang=math.radians(-160), side=1, front=True),
                'r': dict(to=neck + ((0.3 + 0.32 * shown) * d, (0.62 - 0.85 * shown) * d), bend=(1, 0.6), hand="fist", side=-1, front=True)}

    def paper(F, S, neck, d):   # the F test, held up beside his face
        cast.put(F, UI['test'], cast.affine((80, 470), neck + ((0.42 + 0.3 * shown) * d, (0.75 - 0.82 * shown) * d), 8 * shown - 4, 0.0019 * d))
    face = 'blank' if t < T['bad'] - 0.15 else 'shock'
    person(O, depth, cam, 'jax', (-0.8, 0.93, 0.47), t, face, arms, seated=True, props_mid=paper, blink_times=(61.0, 63.3), zbias=0.25)
    if t >= T['send'] - 0.05:
        b = back(ramp(t, T['send'] - 0.05, T['send'] + 0.25))
        put_rgba(O, UI['share'], (560, 296 + 10 * math.sin(2 * math.pi * 1.1 * t)), 1.3 * b, -3)


SHOTS = {'hook': shot_hook, 'contest': shot_contest, 'theorem': shot_theorem, 'impossible': shot_impossible, 'didnt': shot_didnt,
         'months': shot_months, 'didit': shot_didit, 'teacher': shot_teacher, 'blewup': shot_blewup, 'keys': shot_keys,
         'journal': shot_journal, 'notmath': shot_notmath, 'cta': shot_cta}

# =============== captions ===============
HOT = {'girls', 'impossible', '500', 'prize', '2022', 'orleans', 'contest', 'bonus', 'pythagorean', 'theorem', '2000', 'new', 'trigonometry',
       'know', 'months', 'trash', 'crumpled', 'paper', 'did', 'teacher', 'conference', 'joking', 'blew', 'keys', 'city', 'shoutout', 'journal',
       'ten', 'proofs', 'neither', 'math', 'expect', 'send', 'friend', 'bad'}


def build_captions():
    caps, i = [], 0
    while i < len(WORDS):
        w = WORDS[i]
        grp, disp = [w], w['w']
        if i + 1 < len(WORDS):
            v = WORDS[i + 1]
            short = len(norm(w['w'])) + len(norm(v['w'])) <= 8
            if short and w['w'][-1].isalnum() and v['line'] == w['line'] and norm(w['w']) not in HOT and norm(v['w']) not in HOT:
                grp, disp = [w, v], w['w'] + ' ' + v['w']
        disp = disp.replace('...', '').replace('"', '').rstrip('.,:?')
        caps.append({'text': disp, 's': grp[0]['s'] - 0.03, 'e': grp[-1]['e'], 'hot': any(norm(g['w']) in HOT for g in grp)})
        i += len(grp)
    for a, b in zip(caps, caps[1:]):
        a['end'] = b['s'] if b['s'] - a['e'] < 0.6 else a['e'] + 0.25
    caps[-1]['end'] = caps[-1]['e'] + 0.8
    return caps


CAPS = build_captions()
_cap = {}


def captions(O, t):
    for i, c in enumerate(CAPS):
        if c['s'] <= t < c['end']:
            if i not in _cap:
                if len(_cap) > 6:
                    _cap.clear()
                _cap[i] = TextSprite(c['text'], NUNITO, 96, fill=YELLOW if c['hot'] else WHITE, stroke_w=8, max_w=960)
            _cap[i].draw(O, W / 2, 1344, scale=0.84 + 0.16 * back(ramp(t, c['s'], c['s'] + 0.1)))
            break


# =============== frames ===============
def frame(i):
    t = i / FPS
    fr = TRACK[i]
    cam = Cam(fr)
    O, depth = finish(i, cam)
    SHOTS[fr['shot']](O, depth, cam, t)
    captions(O, t)
    return to_u8(np.clip(O, 0, 1))


if __name__ == '__main__':   # stills
    out = sys.argv[1]
    for t in [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')]:
        i = int(round(t * FPS))
        Image.fromarray(frame(i)).save(f'{out}_f{i:05d}.png')
        print('still', i)
