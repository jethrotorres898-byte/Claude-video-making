"""The extra kid in every class photo: Zaxschool's first scary story, rendered frame by frame (1080x1920, 30 fps).

A made-up story, and it says so on screen. Jax's class has 24 kids, but this year's class photo has 25: a pale kid in an
old-fashioned sweater vest, right behind Jax. Every frame is composited from the painted sets (Jax's classroom and
chalkboard from projects/all-nighter, the hallway and the picture frame from art.py), the class photos (photos.py) and
the painted cast (lib/cast.py), posed for that instant: the class counted kid by kid, a push into the back row, the
photo blinking, the class and the teacher shrugging, the hallway of old class photos under a stuttering light, red
marker circles, his face in three photos at once, the three photos side by side, the kid gone from this year's photo,
the tap on the shoulder and the share call to action, with him back in the photo, tilting his head. The photos and the extra kid are drawn straight into the output
frame from their full-size paintings (with half-size copies for small views), so close-ups stay sharp. Shots and
captions follow the narration's word timings (words.json from voice.py, via cues.py). Each frame gets handpaint's grade
and a cold, dim horror grade, then the captions and on-screen graphics.

Usage: python edit.py out.mp4 [--workers 3]
       python edit.py prefix --stills 1.0,3.5        (PNG stills)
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
import cast  # noqa: E402
from livepic import FPS, OUT_H, OUT_W, TextSprite, back, camera, ease, ease_out, keys, ramp, to_u8  # noqa: E402
from cues import CUTS, END, FLICKER_LEVELS, FLICKERS, START, T, VANISH, WALK, WORDS, norm  # noqa: E402
from photos import GHOST, GIRL, JAX  # noqa: E402

P = lambda *a: os.path.join(HERE, *a)  # noqa: E731
FONTS = os.path.join(ROOT, 'assets', 'fonts')
NUNITO, ANTON, MARKER, OSWALD, CHALK_FONT = (os.path.join(FONTS, f) for f in ('Nunito-Black.ttf', 'Anton-Regular.ttf', 'PermanentMarker.ttf',
                                                                             'Oswald-Bold.ttf', 'PatrickHand.ttf'))
INK = cast.INK
PROF = dict(hat=None, specs=True, mustache="brush", outfit="suit", top_col="#3a3a42", tie="#7a1f2b")   # from projects/late-genius
D, D_BIG = 380, 560
# From projects/all-nighter/art.py: the classroom's desks; from art.py: the hallway floor
DESK_Y = 1470
JAX_HEAD, GIRL_HEAD = np.array((392.0, 1030.0)), np.array((930.0, 1030.0))
HALL_FLOOR = 2150
RED = (0.86, 0.09, 0.08)
PAPER = np.array((0.95, 0.93, 0.88), np.float32)


# =============== pictures ===============
def load16(name, alpha=False):
    im = cv2.imread(P('art', name), cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    if alpha:
        im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
        im[..., :3] *= im[..., 3:]
        return im
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def over(F, rgba):
    F *= 1 - rgba[..., 3:]
    F += rgba[..., :3]
    return F


class Pic:
    """A picture kept as 16-bit premultiplied RGBA plus half-size copies, drawn through any affine (picture px -> target
    px): the copy closest to the drawn size is used, so big pictures shrink without shimmer and close-ups stay sharp."""

    def __init__(self, path=None, img=None, levels=6, drop=0):
        if img is None:
            im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
            if im.shape[2] == 3:
                im = cv2.cvtColor(im, cv2.COLOR_BGR2RGBA)
                im[..., 3] = 65535
            else:
                im = cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)
                a = im[..., 3:].astype(np.float32) / 65535
                im[..., :3] = (im[..., :3].astype(np.float32) * a + 0.5).astype(np.uint16)
        else:
            im = (np.clip(img, 0, 1) * 65535 + 0.5).astype(np.uint16)
        self.w, self.h = im.shape[1], im.shape[0]
        self.lv = [im]
        while len(self.lv) < levels and min(self.lv[-1].shape[:2]) > 96:
            p = self.lv[-1]
            self.lv.append(cv2.resize(p, (p.shape[1] // 2, p.shape[0] // 2), interpolation=cv2.INTER_AREA))
        self.drop = drop            # the biggest copies left out (a picture that is only ever shown small)
        self.lv = self.lv[drop:]

    def draw(self, O, M, opacity=1.0, blur=0.0, tint=None):
        M = np.asarray(M, np.float64)
        s = math.sqrt(abs(np.linalg.det(M[:, :2])))
        L = int(min(len(self.lv) - 1, max(0, math.floor(math.log2(1 / max(s, 1e-6)) + 0.15) - self.drop)))
        src = self.lv[L]
        Ml = M.copy()
        Ml[:, 0] *= self.w / src.shape[1]
        Ml[:, 1] *= self.h / src.shape[0]
        h, w = src.shape[:2]
        corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float64) @ Ml.T
        pad = int(3 * blur) + 2
        X0, Y0 = np.floor(corners.min(axis=0)).astype(int) - pad
        X1, Y1 = np.ceil(corners.max(axis=0)).astype(int) + pad
        X0, Y0, X1, Y1 = max(X0, 0), max(Y0, 0), min(X1, O.shape[1]), min(Y1, O.shape[0])
        if X1 <= X0 or Y1 <= Y0 or opacity <= 0.003:
            return
        Ml[:, 2] -= (X0, Y0)
        out = cv2.warpAffine(src, Ml, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        out = out.astype(np.float32) * (opacity / 65535)
        if blur > 0.3:
            out = cv2.GaussianBlur(out, (0, 0), blur)
        rgb, a = out[..., :3], out[..., 3:]
        if tint is not None:
            rgb = rgb * np.asarray(tint, np.float32)
        roi = O[Y0:Y1, X0:X1]
        roi *= 1 - a
        roi += rgb


def chain(*Ms):
    """Composes 2x3 affines: chain(A, B) applies B first, then A."""
    out = np.asarray(Ms[-1], np.float64)
    for M in reversed(Ms[:-1]):
        M = np.asarray(M, np.float64)
        out = np.hstack((M[:, :2] @ out[:, :2], (M[:, :2] @ out[:, 2] + M[:, 2])[:, None]))
    return out


def apply(M, p):
    M = np.asarray(M, np.float64)
    return M[:, :2] @ np.asarray(p, np.float64) + M[:, 2]


def scale_of(M):
    return math.sqrt(abs(np.linalg.det(np.asarray(M, np.float64)[:, :2])))


def shift(dx, dy):
    return np.array([[1.0, 0, dx], [0, 1.0, dy]])


def _render_frame(t):
    """The pool's entry point: frame() is looked up when a worker calls it, so the parent never needs it."""
    return frame(t)


if __name__ == '__main__' and '--stills' not in sys.argv:
    # The parent process only feeds ffmpeg: every worker loads the pictures and the cast for itself, so the parent
    # stops here instead of holding a copy of everything it never uses
    out = sys.argv[1]
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 3
    n = int(END * FPS)
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OUT_W}x{OUT_H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', out], stdin=subprocess.PIPE)
    with Pool(workers) as pool:
        for i, fr in enumerate(pool.imap(_render_frame, [i / FPS for i in range(n)], chunksize=2)):
            ff.stdin.write(fr.tobytes())
            if i % 60 == 0:
                print(f'frame {i}/{n}', flush=True)
    ff.stdin.close()
    ff.wait()
    print('wrote', out, f'({n} frames, {END:.2f}s)')
    sys.exit(0)

ROOM, ROOM_FG, BOARD = load16('classroom_bg.png'), load16('classroom_fg.png', True), load16('board_bg.png')
SH, SW = ROOM.shape[:2]


def view(cx, cy, z):
    """Stage -> output affine for a camera at (cx, cy) with zoom z, kept inside the stage (as livepic.camera)."""
    s = z * OUT_W / SW
    hw, hh = OUT_W / 2 / s, OUT_H / 2 / s
    cx = min(max(cx, hw), SW - hw) if SW > 2 * hw else SW / 2
    cy = min(max(cy, hh), SH - hh) if SH > 2 * hh else SH / 2
    return np.array([[s, 0, OUT_W / 2 - s * cx], [0, s, OUT_H / 2 - s * cy]])


# The class photos (photos.py)
META = {int(k): v for k, v in json.load(open(P('art', 'photos.json'))).items()}
PH26_BACK, PH26_FRONT = Pic(P('art', 'photo_2026_back.png')), Pic(P('art', 'photo_2026_front.png'))
PH26 = Pic(P('art', 'photo_2026.png'), drop=2)   # only ever held in a hand
PH_W, PH_H = META[2026]['size']
D26 = META[2026]['D']
G26 = META[2026]['ghost']
G_HEAD, J_HEAD = np.array(G26['head']), np.array(META[2026]['jax']['head'])
KIDS = np.array(META[2026]['kids'])
OLD = {y: Pic(P('art', f'photo_{y}.png')) for y in (2020, 2015, 2010, 2000, 1985)}
PATCH = {(y, k): Pic(P('art', f'patch_{y}_{k}.png')) for y in (2020, 2010, 1985) for k in ('open', 'blink')}
# The frames on the hallway wall (art.py's FRAMES): photo, centre, tilt; the frame sprite is twice its 600 x 480 design
FRAME = Pic(P('art', 'frame.png'))
FRAMES = {2020: ((250, 760), -1.5), 2015: ((650, 760), 0.8), 2010: ((1050, 760), 1.2), 2000: ((450, 1180), -0.6), 1985: ((850, 1180), 2.0)}
FRAME_SCALE = 0.3                  # 360 stage px wide on the wall
OPENING = (80, 80, 1120, 800)      # the frame's opening, in sprite px
PLATE = (600, 870)                 # the brass plate's centre


def soft_rect(w=200, h=140, m=40, sigma=12):
    a = np.zeros((h + 2 * m, w + 2 * m), np.float32)
    a[m:m + h, m:m + w] = 1
    a = cv2.GaussianBlur(a, (0, 0), sigma)
    return Pic(img=np.dstack((np.zeros(a.shape + (3,), np.float32), a[..., None]))), (w, h, m)


SHADOW, SHADOW_DIM = soft_rect()


def shadow(O, M, w, h, off=(10, 18), opacity=0.55):
    """A soft drop shadow under a w x h picture drawn through M."""
    sw, sh, m = SHADOW_DIM
    SHADOW.draw(O, chain(shift(*off), M, np.array([[w / sw, 0, -m * w / sw], [0, h / sh, -m * h / sh]])), opacity=opacity)


def text_rgba(text, font, size, fill, pad=8):
    f = ImageFont.truetype(font, size)
    bb = f.getbbox(text)
    im = Image.new('RGBA', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), text, font=f, fill=fill)
    a = np.asarray(im).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


PLATES = {y: Pic(img=text_rgba(str(y), OSWALD, 52, (46, 30, 14, 235))) for y in FRAMES}


def frame_M(year):
    (x, y), ang = FRAMES[year]
    return cast.affine((600, 480), (x, y), ang, FRAME_SCALE)


def photo_M(year):
    """Photo px -> stage px for the photo in its frame on the wall."""
    w, h = META[year]['size']
    x0, y0, x1, y1 = OPENING
    return chain(frame_M(year), cast.affine((0, 0), (x0, y0), 0.0, (x1 - x0) / w, (y1 - y0) / h))


def draw_frames(O, V):
    """The framed photos on the hallway wall, through V (stage -> target)."""
    for y in FRAMES:
        fm = chain(V, frame_M(y))
        shadow(O, fm, 1200, 960, off=(10 * scale_of(V), 16 * scale_of(V)), opacity=0.5)
        OLD[y].draw(O, chain(V, photo_M(y)))
        FRAME.draw(O, fm)
        p = PLATES[y]
        p.draw(O, chain(fm, cast.affine((p.w / 2, p.h / 2), PLATE, 0.0, 1.0)))


HALL_BG = Pic(P('art', 'hallway_bg.png'))
HALL = load16('hallway_bg.png')
draw_frames(HALL, np.array([[1.0, 0, 0], [0, 1.0, 0]]))
# Dark, blurred backgrounds for the photo shots: the classroom and the hallway
ROOM_DARK = (cv2.GaussianBlur(camera(over(ROOM.copy(), ROOM_FG), 648, 1152, 1.0), (0, 0), 16) * 0.36).astype(np.float32)
HALL_DARK = (cv2.GaussianBlur(camera(HALL, 648, 1000, 1.15), (0, 0), 14) * 0.3).astype(np.float32)


def light(t):
    """The hallway's fluorescent tube: steady, but it stutters (cues.FLICKERS): dim and bright frames in turn."""
    for t0, d in FLICKERS:
        if t0 <= t < t0 + d:
            return FLICKER_LEVELS[int((t - t0) * FPS) % len(FLICKER_LEVELS)]
    return 1.0


# =============== cast ===============
SPECS = {
    'jax': (D, JAX, ['neutral', 'focused', 'shock'], 0.55),
    'girl': (D, GIRL, ['pout', 'neutral'], -0.45),
    'prof': (D, PROF, ['pout'], -0.3),
    'jax_big': (D_BIG, JAX, ['focused', 'shock'], 0.3),
    'ghost_big': (D_BIG, GHOST, ['stare'], -0.3),
    'ghost_hi': (600, GHOST, ['stare'], 0.08),      # in this year's photo, at twice the photo's resolution
    'ghost_ph': (300, GHOST, ['stare'], 0.08),      # the same, at the photo's resolution (tilting his head at the end)
}


def build_cast():
    """Paints each cast member once and keeps it in art/cast/<name>.pkl (repainted only when its spec changes)."""
    os.makedirs(P('art', 'cast'), exist_ok=True)
    c = {}
    for name, spec in SPECS.items():
        path, key = P('art', 'cast', name + '.pkl'), repr(spec)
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


def base_from_head(head, d):
    """The hip point for a character whose head centre should sit at `head`."""
    return np.asarray(head, float) - NTH * d + (0, d)


def breath(t, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.3 + phase)


def blinking(t, times):
    return any(0 <= t - b < 0.11 for b in times)


def rgba_of(draw, h, w):
    """Draws onto black and onto white and recovers premultiplied RGBA (everything is composited 'over')."""
    k, wt = np.zeros((h, w, 3), np.float32), np.ones((h, w, 3), np.float32)
    draw(k)
    draw(wt)
    return np.dstack((k, np.clip(1 - (wt - k).mean(axis=2, keepdims=True), 0, 1)))


def char_pic(ch, pose_at):
    """A posed character on its own canvas, as a Pic; pose_at(base) gives the pose for hips at `base` (canvas px).
    Returns the Pic and that hip point."""
    d = ch.D
    base = np.array((1.25 * d, 2.25 * d))
    return Pic(img=rgba_of(lambda F: ch.draw(F, pose_at(base)), int(3.3 * d), int(2.5 * d))), base


GHOST_OPEN = char_pic(CAST['ghost_hi'], lambda b: dict(base=b, face='stare'))
GHOST_SHUT = char_pic(CAST['ghost_hi'], lambda b: dict(base=b, face='stare_blink'))


def ghost_tilted(tilt, shut):
    """The extra kid in this year's photo with his head tilted (degrees), eyes open or shut."""
    return char_pic(CAST['ghost_ph'], lambda b: dict(base=b, face='stare_blink' if shut else 'stare', tilt=tilt))


def draw_photo26(O, M, ghost='open', dof=0.0, tilt=None, ghost_opacity=1.0):
    """This year's photo through M (photo px -> target px): the back layer, the extra kid (unless ghost is None), then
    the rows in front of him and the border. dof blurs everything but him (output px); tilt turns his head."""
    PH26_BACK.draw(O, M, blur=dof)
    if ghost:
        if tilt is not None:
            pic, anchor = ghost_tilted(tilt, ghost == 'blink')
            s = D26 / CAST['ghost_ph'].D
        else:
            pic, anchor = GHOST_SHUT if ghost == 'blink' else GHOST_OPEN
            s = D26 / CAST['ghost_hi'].D
        pic.draw(O, chain(M, cast.affine(anchor, G26['base'], 0.0, s)), opacity=ghost_opacity)
    PH26_FRONT.draw(O, M, blur=dof)


# =============== marks and on-screen graphics ===============
def marker_circle(O, c, rx, ry, u, width=11, color=RED, seed=0, opacity=1.0, dashed=False):
    """A hand-drawn marker loop around c, drawn on up to fraction u (with a little overshoot at the end)."""
    if u <= 0:
        return
    rng = np.random.default_rng(seed)
    n = 90
    th = math.radians(-115 + rng.uniform(-20, 20)) + 2 * math.pi * 1.1 * np.linspace(0, 1, n)
    p1, p2 = rng.uniform(0, 6, 2)
    wob = 1 + 0.045 * np.sin(2 * th + p1) + 0.02 * np.sin(5 * th + p2) + 0.05 * np.linspace(0, 1, n)
    pts = np.stack((c[0] + rx * wob * np.cos(th), c[1] + ry * wob * np.sin(th)), 1)
    m = max(2, int(round(n * min(1.0, u))))
    ink = cast.Ink()
    if dashed:
        for k in range(0, m - 1, 6):
            ink.line(pts[k:min(k + 4, m)], width)
    else:
        ink.line(pts[:m], width)
    ink.draw(O, color=color, opacity=opacity)


def dashed_path(O, pts, u, width=9, color=RED, dash=34, gap=22, head=True):
    """A dashed marker line through pts, drawn on up to fraction u of its length, with an arrowhead when complete."""
    if u <= 0:
        return
    pts = np.asarray(pts, float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    total = seg.sum()
    cum = np.concatenate(([0], np.cumsum(seg)))

    def at(d):
        i = min(len(seg) - 1, int(np.searchsorted(cum, d, side='right') - 1))
        return pts[i] + (pts[i + 1] - pts[i]) * (d - cum[i]) / max(seg[i], 1e-6)
    ink = cast.Ink()
    end = u * total
    d = 0.0
    while d < end:
        ink.line([at(d), at(min(end, d + dash))], width)
        d += dash + gap
    if head and u >= 1:
        tip, prev = pts[-1], at(total - 30)
        v = (tip - prev) / max(1e-6, np.hypot(*(tip - prev)))
        nrm = np.array((-v[1], v[0]))
        ink.poly([tip + v * 6, tip - v * 40 + nrm * 24, tip - v * 40 - nrm * 24])
    ink.draw(O, color=color)


def ring(O, c, r, u, color=(1.0, 1.0, 1.0)):
    """A counting ring: snaps out around a head and fades."""
    if not 0 <= u < 1:
        return
    ink = cast.Ink()
    rr = r * (0.9 + 0.25 * ease_out(u))
    th = np.linspace(0, 2 * math.pi, 64)
    ink.line(np.stack((c[0] + rr * np.cos(th), c[1] + rr * np.sin(th)), 1), 7)
    ink.draw(O, color=color, opacity=1 - u)


def arrow(O, a, b, width=8, color=(1.0, 1.0, 1.0), bend=0.25, u=1.0):
    """A hand-drawn curved arrow from a to b."""
    if u <= 0:
        return
    a, b = np.asarray(a, float), np.asarray(b, float)
    v = b - a
    mid = (a + b) / 2 + np.array((-v[1], v[0])) * bend
    tt = np.linspace(0, min(1.0, u), 24)[:, None]
    pts = (1 - tt) ** 2 * a + 2 * (1 - tt) * tt * mid + tt ** 2 * b
    ink = cast.Ink()
    ink.line(pts, width)
    if u >= 1:
        d = b - pts[-4]
        d /= max(1e-6, np.hypot(*d))
        n = np.array((-d[1], d[0]))
        ink.line([b - d * 30 + n * 20, b, b - d * 30 - n * 20], width)
    ink.draw(O, color=color)


WHITE, YELLOW, HOT_RED = (255, 255, 255), (255, 214, 72), (255, 82, 70)


def rgba_img(im):
    a = np.asarray(im).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def put_rgba(O, rgba, pos, scale=1.0, ang=0.0, opacity=1.0):
    if abs(scale) < 0.02 or opacity <= 0:
        return
    h, w = rgba.shape[:2]
    cast.put(O, rgba, cast.affine((w / 2, h / 2), pos, ang, scale), opacity=opacity)


def speech(text, size=86, tail=-1):
    """A speech bubble: white, ink outline, tail toward the speaker (tail -1: bottom left, +1: bottom right)."""
    f = ImageFont.truetype(NUNITO, size)
    tw = int(f.getlength(text))
    w, h = tw + 110, size + 120
    im = Image.new('RGBA', (w, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tx = w * (0.28 if tail < 0 else 0.72)
    d.polygon([(tx - 26, h - 14), (tx + 26, h - 14), (tx - 50 * tail * -1, h + 50)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.rounded_rectangle((8, 8, w - 8, h - 8), radius=48, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=7)
    d.polygon([(tx - 20, h - 18), (tx + 20, h - 18), (tx - 44 * tail * -1, h + 40)], fill=(255, 255, 255, 255))
    d.text((w / 2, h / 2), text, font=f, fill=(30, 22, 17, 255), anchor="mm")
    return rgba_img(im)


def share_bubble():
    """The call to action: a share arrow in a blue circle and "Send this to them" (never a tag)."""
    img = Image.new('RGBA', (560, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((10, 10, 550, 150), radius=60, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=6)
    d.polygon([(420, 146), (480, 196), (450, 146)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.ellipse((34, 30, 134, 130), fill=(36, 132, 246, 255))
    d.arc((56, 62, 124, 146), 200, 285, fill=(255, 255, 255, 255), width=11)
    d.polygon([(100, 46), (124, 66), (98, 86)], fill=(255, 255, 255, 255))
    d.text((340, 80), "Send this to them", font=ImageFont.truetype(NUNITO, 44), fill=(30, 22, 17, 255), anchor="mm")
    return rgba_img(img)


def chalk_text(text, size, color=(0.95, 0.96, 0.92)):
    f = ImageFont.truetype(CHALK_FONT, size)
    box = f.getbbox(text)
    w, h = int(box[2] - box[0]) + 16, int(box[3] - box[1]) + 16
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).text((8 - box[0], 8 - box[1]), text, font=f, fill=255)
    a = np.asarray(im).astype(np.float32) / 255
    grain = np.random.default_rng(3).random(a.shape).astype(np.float32)
    a *= np.clip(0.55 + 0.65 * cv2.GaussianBlur(grain, (0, 0), 0.8) * 1.6 - 0.3, 0, 1) * 0.92
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    return np.dstack((a[..., None] * np.asarray(color, np.float32), a)).astype(np.float32)


UI = {
    'scary': TextSprite.pill("A SCARY STORY", NUNITO, 46, bg=(140, 18, 26)),
    'kids': TextSprite("KIDS IN THE PHOTO", NUNITO, 46, fill=WHITE, stroke_w=7),
    'count': {n: TextSprite(str(n), ANTON, 230, fill=WHITE, stroke_w=12) for n in range(1, 25)},
    'count25': TextSprite("25", ANTON, 250, fill=HOT_RED, stroke_w=12),
    'jax': TextSprite("JAX", MARKER, 70, fill=WHITE, stroke_w=7),
    'vest': TextSprite("sweater vest?", MARKER, 62, fill=WHITE, stroke_w=7),
    'smile': TextSprite("tiny smile", MARKER, 62, fill=WHITE, stroke_w=7),
    'years': {y: TextSprite(str(y), ANTON, 76, fill=WHITE, stroke_w=8) for y in (2020, 2010, 1985)},
    'back': TextSprite("BACK ROW", MARKER, 54, fill=WHITE, stroke_w=7),
    'middle': TextSprite("MIDDLE ROW", MARKER, 54, fill=WHITE, stroke_w=7),
    'front': TextSprite("IN FRONT", MARKER, 54, fill=WHITE, stroke_w=7),
    'q': speech("?", 110, tail=1),
    'share': share_bubble(),
}
CHALK_Q = chalk_text("?", 420)


# =============== shots ===============
def photo_view(c, s, at=(OUT_W / 2, OUT_H / 2), ang=0.0):
    """Photo px -> output px with photo point c at `at`, scale s."""
    return cast.affine(c, at, ang, s)


def count_time(i):
    return 0.35 + i * (T['kids0_e'] - 0.5) / 24


def counted(t):
    return sum(1 for i in range(24) if count_time(i) <= t)


def flash(O, t, t0, dur=0.3, k=0.9):
    if t0 <= t < t0 + dur:
        O += k * (1 - (t - t0) / dur)
        np.clip(O, 0, 1, out=O)


def shot_hook(t):
    t1 = START['backrow']
    s = keys(t, [(0.0, 0.335), (t1, 0.365)])
    M = photo_view((PH_W / 2, PH_H / 2), s, (540, 905), -1.6 + 1.0 * ramp(t, 0, t1))
    O = ROOM_DARK.copy()
    shadow(O, M, PH_W, PH_H, opacity=0.7)
    draw_photo26(O, M)

    def ui(O):
        flash(O, t, 0.0, 0.22, 0.6)
        sc = scale_of(M)
        for i, hd in enumerate(KIDS):
            ring(O, apply(M, hd), 0.6 * D26 * sc, (t - count_time(i)) / 0.4)
        g = apply(M, G_HEAD)
        if t >= T['twentyfive'] - 0.08:
            ring(O, g, 0.6 * D26 * sc, (t - T['twentyfive'] + 0.08) / 0.4, color=(1.0, 0.3, 0.25))
            marker_circle(O, g, 0.68 * D26 * sc, 0.72 * D26 * sc, ramp(t, T['twentyfive'] - 0.02, T['twentyfive'] + 0.3), width=9, seed=1)
        UI['scary'].draw(O, 540, 150, scale=back(ramp(t, 0.15, 0.45)))
        n = counted(t)
        if t >= T['twentyfive'] - 0.02:
            UI['count25'].draw(O, 540, 340, scale=1 + 0.3 * (1 - ease_out(ramp(t, T['twentyfive'] - 0.02, T['twentyfive'] + 0.25))))
        elif n:
            pop = 1 + 0.12 * (1 - ease_out(ramp(t, count_time(n - 1), count_time(n - 1) + 0.12)))
            UI['count'][n].draw(O, 540, 340, scale=pop)
        if n:
            UI['kids'].draw(O, 540, 480, opacity=ramp(t, count_time(0), count_time(0) + 0.2))
    return O, [ui]


def spotlight(O, kind, k, M):
    """Dims the photo outside a soft band (the back row) or ellipse (around Jax and him, then just him)."""
    if k <= 0:
        return
    sc = scale_of(M)
    yy, xx = np.ogrid[0:OUT_H, 0:OUT_W]
    if kind == 'band':
        c = apply(M, (PH_W / 2, G_HEAD[1] + 0.12 * D26))
        m = np.exp(-((yy - c[1]) / (0.8 * D26 * sc)) ** 6) * np.ones((1, OUT_W))
    else:
        c = apply(M, kind[0])
        rx, ry = kind[1] * sc, kind[2] * sc
        m = np.exp(-(((xx - c[0]) / rx) ** 2 + ((yy - c[1]) / ry) ** 2) ** 2)
    O *= (1 - 0.6 * k * (1 - m.astype(np.float32)))[..., None]


def shot_backrow(t):
    t0, t1 = START['backrow'], START['close']
    mid = (G_HEAD + J_HEAD) / 2
    c = keys(t, [(t0, (PH_W / 2, 700.0)), (T['behind'] - 0.1, (PH_W / 2, 700.0)), (T['jax1'] + 0.3, tuple(mid)), (T['pale'] + 0.4, tuple(G_HEAD + (0, 80)))])
    s = keys(t, [(t0, 1.0), (T['behind'] - 0.1, 1.08), (T['pale'] + 0.4, 1.32), (t1, 1.42)])
    M = photo_view(c, s, (540, 900))
    O = ROOM_DARK.copy()
    draw_photo26(O, M, dof=2.2 * ramp(t, T['pale'], T['pale'] + 0.6))
    kb = ramp(t, T['back1'] - 0.1, T['back1'] + 0.25)
    kj = ramp(t, T['behind'] - 0.1, T['behind'] + 0.3)
    kp = ramp(t, T['pale'] - 0.1, T['pale'] + 0.3)
    if kp > 0:
        spotlight(O, (G_HEAD + (0, 30), 0.85 * D26, 0.95 * D26), kp, M)
    elif kj > 0:
        spotlight(O, (mid, 0.95 * D26, 1.75 * D26), kj, M)
    else:
        spotlight(O, 'band', kb, M)

    def ui(O):
        sc = scale_of(M)
        if t >= T['jax1'] - 0.1:
            k = back(ramp(t, T['jax1'] - 0.1, T['jax1'] + 0.2)) * (1 - ramp(t, T['pale'] - 0.2, T['pale']))
            if k > 0:
                p = apply(M, J_HEAD + (-0.95 * D26, 0.2 * D26))
                UI['jax'].draw(O, p[0], p[1], scale=k, rot=-6)
                arrow(O, p + (30, -40), apply(M, J_HEAD + (-0.5 * D26, -0.05 * D26)), u=ramp(t, T['jax1'], T['jax1'] + 0.25), bend=-0.3)
        if t >= T['pale'] - 0.05:
            g = apply(M, G_HEAD)
            marker_circle(O, g, 0.66 * D26 * sc, 0.7 * D26 * sc, ramp(t, T['pale'] - 0.05, T['pale'] + 0.35), width=12, seed=2)
    return O, [ui]


def shot_close(t):
    t0, t1 = START['close'], START['nobody']
    tb = T['camera'] + 0.25   # the photo blinks
    c = keys(t, [(t0, tuple(G_HEAD + (0, 0.35 * D26))), (T['sweater2'] + 0.1, tuple(G_HEAD + (0, 0.55 * D26))), (T['tiny'] + 0.1, tuple(G_HEAD + (0, 0.2 * D26))),
                 (T['staring'] + 0.2, tuple(G_HEAD + (0, 0.02 * D26)))])
    s = keys(t, [(t0, 1.55), (T['tiny'], 1.75), (T['staring'], 1.9), (t1, 2.25)])
    M = photo_view(c, s, (540, 860))
    O = ROOM_DARK.copy()
    draw_photo26(O, M, ghost='blink' if tb <= t < tb + 0.13 else 'open', dof=4.0)
    spotlight(O, (G_HEAD + (0, 40), 0.95 * D26, 1.1 * D26), 0.8, M)

    def ui(O):
        if T['sweater2'] - 0.1 <= t < T['tiny'] - 0.1:
            k = back(ramp(t, T['sweater2'] - 0.1, T['sweater2'] + 0.15))
            p = np.array((800.0, 1170.0))
            UI['vest'].draw(O, p[0], p[1], scale=k, rot=-5)
            arrow(O, p + (-110, -45), apply(M, G_HEAD + (0.14 * D26, 0.66 * D26)), u=ramp(t, T['sweater2'], T['sweater2'] + 0.25), bend=0.3)
        if T['tiny'] - 0.1 <= t < T['staring']:
            k = back(ramp(t, T['tiny'] - 0.1, T['tiny'] + 0.15))
            p = np.array((810.0, 1170.0))
            UI['smile'].draw(O, p[0], p[1], scale=k, rot=-4)
            arrow(O, p + (-100, -45), apply(M, G_HEAD + (0.13 * D26, 0.21 * D26)), u=ramp(t, T['tiny'], T['tiny'] + 0.25), bend=0.3)
    return O, [ui]


SHRUG_T = T['nobody3'] + 0.25


def shrug(neck, d, k, s=1):
    """Palms up, elbows out (k: 0 arms down .. 1 full shrug)."""
    rest_l, rest_r = neck + (-0.4 * d, 0.95 * d), neck + (0.4 * d, 0.95 * d)
    up_l, up_r = neck + (-0.66 * d, 0.22 * d), neck + (0.66 * d, 0.22 * d)
    return {'l': dict(to=rest_l + (up_l - rest_l) * k, bend=(-1, 0.6), hand="open" if k > 0.4 else "fist",
                      ang=math.radians(-150) if k > 0.4 else None, side=1, front=k > 0.4),
            'r': dict(to=rest_r + (up_r - rest_r) * k, bend=(1, 0.6), hand="open" if k > 0.4 else "fist",
                      ang=math.radians(-30) if k > 0.4 else None, side=-1, front=k > 0.4)}


def desk_arms(head, d):
    neck = np.asarray(head) - NTH * d
    return {'l': dict(to=neck + (-0.2 * d, 0.78 * d), bend=(-0.45, 1), hand="flat", ang=math.radians(-160), side=1),
            'r': dict(to=neck + (0.2 * d, 0.78 * d), bend=(0.45, 1), hand="flat", ang=math.radians(-20), side=-1)}


def shot_nobody(t):
    t0 = START['nobody']
    F = ROOM.copy()
    jax, girl = CAST['jax'], CAST['girl']
    hold = JAX_HEAD + (90, 330)
    pw = 330
    Mp = photo_view((PH_W / 2, PH_H / 2), pw / PH_W, hold, -7)
    ja = {'l': dict(to=apply(Mp, (0, PH_H * 0.55)) + (6, 0), bend=(-1, 0.6), hand="hold", ang=0.0, side=1),
          'r': dict(to=apply(Mp, (PH_W, PH_H * 0.45)) + (-6, 0), bend=(1, 0.6), hand="hold", ang=math.pi, side=-1)}
    k = ease_out(ramp(t, SHRUG_T, SHRUG_T + 0.25))
    ga = shrug(GIRL_HEAD - NTH * D, D, k) if k > 0 else desk_arms(GIRL_HEAD, D)
    shake = 7 * math.sin(2 * math.pi * 2.6 * (t - SHRUG_T)) * ramp(t, SHRUG_T, SHRUG_T + 0.2) * (1 - ramp(t, SHRUG_T + 1.0, SHRUG_T + 1.3))
    jp = dict(base=base_from_head(JAX_HEAD, D), breath=breath(t), face='focused', arms=ja, tilt=-6, blink=blinking(t, [t0 + 1.2]))
    gp = dict(base=base_from_head(GIRL_HEAD, D), breath=breath(t, 1.3), face='pout' if k > 0.3 else 'neutral', arms=ga, tilt=shake - 4)
    jax.draw(F, jp, phase='back')
    girl.draw(F, gp, phase='back')
    over(F, ROOM_FG)
    shadow(F, Mp, PH_W, PH_H, off=(6, 10), opacity=0.5)
    PH26.draw(F, Mp)
    jax.draw(F, dict(jp, desk_y=DESK_Y + 8), phase='front')
    girl.draw(F, dict(gp, desk_y=DESK_Y + 8), phase='front')
    v = keys(t, [(t0, (660.0, 1180.0, 1.14)), (START['teacher'], (660.0, 1160.0, 1.2))])

    def ui(O):
        if t >= SHRUG_T:
            p = np.array((880.0, 520.0))
            put_rgba(O, UI['q'], p, scale=back(ramp(t, SHRUG_T, SHRUG_T + 0.2)), ang=6)
    return camera(F, *v), [ui]


PROF_X, BOARD_FLOOR = 800.0, 2150.0


def shot_teacher(t):
    t0 = START['teacher']
    F = BOARD.copy()
    if t >= T['teacher'] - 0.1:
        u = ramp(t, T['teacher'] - 0.1, T['teacher'] + 0.2)
        q = CHALK_Q * np.float32(u)
        cast.put(F, q, cast.affine((q.shape[1] / 2, q.shape[0] / 2), (420, 830), -6, 1.0))
    prof = CAST['prof']
    base = np.array((PROF_X, BOARD_FLOOR - 1.55 * D))
    neck = prof.place(base)
    k = ease_out(ramp(t, t0 + 0.1, t0 + 0.4))
    legs = {'l': (base + (-0.1 * D, 0), base + (-0.13 * D, 0.78 * D), (base[0] - 0.13 * D, BOARD_FLOOR - 0.07 * D)),
            'r': (base + (0.1 * D, 0), base + (0.13 * D, 0.78 * D), (base[0] + 0.13 * D, BOARD_FLOOR - 0.07 * D))}
    prof.draw(F, {'base': base, 'breath': breath(t), 'face': 'pout', 'legs': legs, 'toe': -1, 'arms': shrug(neck, D, k),
                  'tilt': -6 * k + 3 * math.sin(2 * math.pi * 0.8 * t), 'pop': 0.04 * (1 - ease_out(ramp(t, t0 + 0.1, t0 + 0.4)))})
    v = keys(t, [(t0, (700.0, 1180.0, 1.1)), (START['hallway'], (700.0, 1160.0, 1.16))])
    return camera(F, *v), []


def walking_legs(base, d, floor, phase, stride=0.3, dirn=1, lift=0.12):
    b = np.asarray(base, float)
    legs = {}
    for side, off in (('l', 0.0), ('r', math.pi)):
        s = math.sin(phase + off)
        up = max(0.0, math.cos(phase + off)) * lift * d
        ankle = (b[0] + dirn * stride * d * s, floor - 0.07 * d - up)
        knee = (b[0] + dirn * (0.5 * stride * d * s + 0.07 * d), b[1] + 0.74 * d - 0.6 * up)
        legs[side] = (b + ((-0.05 if side == 'l' else 0.05) * d, 0), knee, ankle)
    return legs


def standing_legs(base, d, floor, spread=0.1):
    b = np.asarray(base, float)
    ank = floor - 0.07 * d
    return {'l': (b + (-spread * d, 0), b + (-0.13 * d, 0.78 * d), (b[0] - 0.13 * d, ank)),
            'r': (b + (spread * d, 0), b + (0.13 * d, 0.78 * d), (b[0] + 0.13 * d, ank))}


def shot_hallway(t):
    t0 = START['hallway']
    ta, tb, cad = WALK
    F = HALL.copy()
    jax = CAST['jax']
    u = ramp(t, ta, tb)
    x = -220 + (330 + 220) * u
    walking = ta <= t < tb
    phase = 2 * math.pi * cad * (t - ta)
    base = np.array((x, HALL_FLOOR - 1.55 * D - (0.02 * D * abs(math.sin(phase)) if walking else 0)))
    neck = jax.place(base)
    sw = 0.16 * D * math.sin(phase) if walking else 0.0
    arms = {'l': dict(to=neck + (-0.32 * D + sw, 0.95 * D), bend=(-1, 0.2), hand="fist"),
            'r': dict(to=neck + (0.32 * D - sw, 0.95 * D), bend=(1, 0.2), hand="fist", side=-1)}
    legs = walking_legs(base, D, HALL_FLOOR, phase) if walking else standing_legs(base, D, HALL_FLOOR)
    look = ease(ramp(t, tb + 0.1, tb + 0.5))
    jax.draw(F, {'base': base, 'breath': breath(t), 'face': 'neutral' if look < 0.5 else 'focused', 'legs': legs, 'arms': arms,
                 'tilt': -14 * look, 'nod': -0.04 * look, 'blink': blinking(t, [t0 + 0.8])})
    F *= light(t)
    v = keys(t, [(t0, (420.0, 1560.0, 1.3)), (tb, (520.0, 1450.0, 1.22)), (T['photos4'] + 0.2, (648.0, 1000.0, 1.0)), (START['frames'], (648.0, 980.0, 1.02))])
    return camera(F, *v), []


FRAME_C = {y: np.array(FRAMES[y][0], float) + (0, 10) for y in FRAMES}


def frames_cam(t):
    z0, z1 = 2.75, 2.95
    a, b, c = (tuple(FRAME_C[y]) for y in (2020, 2010, 1985))
    return keys(t, [(START['frames'], a + (z0,)), (T['y2010'] - 0.22, a + (z1,)), (T['y2010'] + 0.14, b + (z0,)),
                    (T['y1985'] - 0.2, b + (z1,)), (T['y1985'] + 0.16, c + (z0,)), (START['faces'], c + (3.25,))])


def motion_blur(O, dx, dy):
    n = int(min(90, math.hypot(dx, dy) * 0.8))
    if n < 4:
        return O
    k = np.zeros((n | 1, n | 1), np.float32)
    c = (n | 1) // 2
    v = np.array((dx, dy)) / math.hypot(dx, dy) * c
    cv2.line(k, (int(round(c - v[0])), int(round(c - v[1]))), (int(round(c + v[0])), int(round(c + v[1]))), 1.0, 1, cv2.LINE_AA)
    return cv2.filter2D(O, -1, k / k.sum())


CIRCLE_T = {2020: T['was5a'] - 0.22, 2010: T['was5b'] - 0.25, 1985: T['was5c'] - 0.12}


def shot_frames(t):
    V = view(*frames_cam(t))
    O = np.zeros((OUT_H, OUT_W, 3), np.float32)
    HALL_BG.draw(O, V)
    draw_frames(O, V)
    Vp = view(*frames_cam(t - 1 / FPS))
    d = apply(V, (648, 1000)) - apply(Vp, (648, 1000))
    O = motion_blur(O, *d)
    O *= light(t)

    def ui(O):
        for y, tc in CIRCLE_T.items():
            if t >= tc:
                M = chain(V, photo_M(y))
                g = META[y]['ghost']
                r = g['D'] * scale_of(M)
                marker_circle(O, apply(M, g['head']), 0.7 * r, 0.75 * r, ramp(t, tc, tc + 0.3), width=10, seed=y)
    return O, [ui]


CARD_W, CARD_H, CARD_B = 318, 408, 14
FACE_YEARS = (2020, 2010, 1985)


def card(year, shut):
    """His face cut from that year's photo, on a white card (premultiplied RGBA)."""
    g = META[year]['ghost']
    dg = g['D']
    w, h, b = CARD_W, CARD_H, CARD_B
    s = h / (1.75 * dg)
    M = cast.affine(np.array(g['head']) + (0, 0.4 * dg), (b + w / 2, b + h / 2), 0.0, s)
    C = np.zeros((h + 2 * b, w + 2 * b, 3), np.float32)
    OLD[year].draw(C, M)
    if shut:
        x0, y0 = META[year]['patch'][:2]
        PATCH[(year, 'blink')].draw(C, chain(M, shift(x0, y0)))
    C[:b], C[-b:], C[:, :b], C[:, -b:] = PAPER, PAPER, PAPER, PAPER
    return np.dstack((C, np.ones(C.shape[:2] + (1,), np.float32)))


def shot_faces(t):
    t0 = START['faces']
    O = HALL_DARK.copy()
    shut = T['older'] + 0.02 <= t < T['older'] + 0.16
    grow = 1 + 0.07 * ease(ramp(t, T['never'], START['rows']))
    pos = {}
    for j, y in enumerate(FACE_YEARS):
        tj = T['same6a'] + 0.16 * j - 0.06
        k = back(ramp(t, tj, tj + 0.3))
        if k <= 0:
            continue
        p = np.array((180 + 360 * j, 780.0))
        ang = (-4, 2, -3)[j]
        cd = card(y, shut)
        M = cast.affine((cd.shape[1] / 2, cd.shape[0] / 2), p, ang, k * grow)
        shadow(O, M, cd.shape[1], cd.shape[0], off=(12, 20), opacity=0.6)
        cast.put(O, cd, M)
        pos[y] = (p, k)

    def ui(O):
        for y, (p, k) in pos.items():
            UI['years'][y].draw(O, p[0], p[1] + 290 * grow, scale=k)
    return O, [ui]


ROWS_AT = {2020: ((540.0, 455.0), -3.0), 2010: ((540.0, 975.0), 2.0), 1985: ((540.0, 1495.0), -2.0)}
ROWS_W = 900
ROW_T = {2020: T['every'] - 0.05, 2010: T['standing'] - 0.1, 1985: T['closer'] - 0.1}
ROW_LABEL = {2020: ('back', (235, -70)), 2010: ('middle', (-250, 70)), 1985: ('front', (-250, 60))}   # label offsets, output px


def rows_M(year, t):
    (x, y), ang = ROWS_AT[year]
    j = list(ROWS_AT).index(year)
    k = ease_out(ramp(t, START['rows'] + 0.08 * j, START['rows'] + 0.08 * j + 0.35))
    w, h = META[year]['size']
    return cast.affine((w / 2, h / 2), (x, y + 260 * (1 - k)), ang, ROWS_W / w), k


def shot_rows(t):
    O = HALL_DARK.copy()
    Ms = {}
    for y in ROWS_AT:
        M, k = rows_M(y, t)
        if k <= 0:
            continue
        w, h = META[y]['size']
        shadow(O, M, w, h, off=(12, 20), opacity=0.65 * k)
        OLD[y].draw(O, M, opacity=k)
        Ms[y] = M

    def ui(O):
        cs = []
        for y, M in Ms.items():
            w, h = META[y]['size']
            yp = apply(M, (0.86 * w, 0.24 * h))
            UI['years'][y].draw(O, yp[0], yp[1], scale=0.8, rot=ROWS_AT[y][1])
            g = META[y]['ghost']
            c = apply(M, g['head'])
            cs.append(c)
            if t >= ROW_T[y]:
                r = g['D'] * scale_of(M)
                marker_circle(O, c, 0.72 * r, 0.78 * r, ramp(t, ROW_T[y], ROW_T[y] + 0.3), width=9, seed=y + 1)
                name, off = ROW_LABEL[y]
                lp = c + off
                UI[name].draw(O, lp[0], lp[1], scale=back(ramp(t, ROW_T[y] + 0.1, ROW_T[y] + 0.35)), rot=-4)
        if len(cs) == 3 and t >= ROW_T[2010]:
            dashed_path(O, cs, ramp(t, ROW_T[2010], T['front'] + 0.1))
    return O, [ui]


def holding_arms(ch, Mp, pw_h):
    """Both hands on the sides of a photo drawn through Mp."""
    return {'l': dict(to=apply(Mp, (0, PH_H * 0.55)) + (6, 0), bend=(-1, 0.7), hand="hold", ang=0.0, side=1),
            'r': dict(to=apply(Mp, (PH_W, PH_H * 0.5)) + (-6, 0), bend=(1, 0.7), hand="hold", ang=math.pi, side=-1)}


def shot_look(t):
    t0 = START['look']
    F = HALL.copy()
    jax = CAST['jax_big']
    head = np.array((560.0, 1010.0 + 6 * math.sin(2 * math.pi * 0.4 * t)))
    base = base_from_head(head, D_BIG)
    Mp = photo_view((PH_W / 2, PH_H / 2), 380 / PH_W, head + (60, 640), 8)
    jp = {'base': base, 'breath': breath(t), 'face': 'focused', 'tilt': 9, 'nod': 0.05, 'arms': holding_arms(jax, Mp, None),
          'legs': standing_legs(base, D_BIG, base[1] + 1.55 * D_BIG), 'blink': blinking(t, [t0 + 1.4])}
    jax.draw(F, jp, phase='back')
    shadow(F, Mp, PH_W, PH_H, off=(8, 12), opacity=0.5)
    PH26.draw(F, Mp)
    jax.draw(F, jp, phase='front')
    F *= light(t)
    v = keys(t, [(t0, (600.0, 1300.0, 1.18)), (START['gone'], (600.0, 1330.0, 1.3))])
    return camera(F, *v), []


def shot_gone(t):
    t0 = START['gone']
    c = keys(t, [(t0, tuple((G_HEAD + J_HEAD) / 2)), (VANISH, tuple(G_HEAD + (0, 0.2 * D26)))])
    s = keys(t, [(t0, 1.15), (VANISH, 1.45), (START['tap'], 1.62)])
    M = photo_view(c, s, (540, 860))
    O = ROOM_DARK.copy() * 0.6
    gone = t >= VANISH
    draw_photo26(O, M, ghost=None if gone else 'open', dof=1.2)
    spotlight(O, (G_HEAD + (0, 40), 1.0 * D26, 1.2 * D26), ramp(t, t0 + 0.3, VANISH), M)
    O *= light(t)

    def ui(O):
        if t >= T['gone'] + 0.05:
            g = apply(M, G_HEAD)
            sc = scale_of(M)
            marker_circle(O, g, 0.7 * D26 * sc, 0.75 * D26 * sc, ramp(t, T['gone'] + 0.05, T['gone'] + 0.4), width=10, seed=9, dashed=True)
    return O, [ui]


def pale_hand(F, wr, ang, d, kind="open", side=1, scale=1.0, opacity=1.0, fill=(0.85, 0.9, 0.93), edge=0.028):
    """The extra kid's hand: the usual hand shape, but filled pale with an ink outline, so it shows in the dark."""
    if opacity <= 0:
        return
    pad = int(0.55 * d)
    x0, y0 = int(wr[0]) - pad, int(wr[1]) - pad
    buf = np.zeros((2 * pad, 2 * pad, 3), np.float32)
    ink = cast.Ink()
    cast.hand(ink, (wr[0] - x0, wr[1] - y0), ang, d, kind, side, scale)
    ink.draw(buf, color=(1.0, 1.0, 1.0))
    a = buf[..., :1] * opacity
    k = 2 * int(edge * d) + 1
    o = cv2.dilate(buf[..., 0], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))[..., None] * opacity
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(F.shape[1], x0 + 2 * pad), min(F.shape[0], y0 + 2 * pad)
    if X1 <= X0 or Y1 <= Y0:
        return
    sl = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
    roi = F[Y0:Y1, X0:X1]
    roi[...] = roi * (1 - o[sl]) + INK * o[sl]
    roi[...] = roi * (1 - a[sl]) + np.asarray(fill, np.float32) * a[sl]


def shot_tap(t):
    t0 = START['tap']
    F = HALL * np.float32(0.42)
    jx, gh = CAST['jax_big'], CAST['ghost_big']
    jhead = np.array((470.0, 1150.0))
    ghead = jhead + (0.72 * D_BIG, -0.04 * D_BIG)
    jbase, gbase = base_from_head(jhead, D_BIG), base_from_head(ghead, D_BIG)
    shock = t >= T['tapped'] + 0.14
    # The hand: out of the dark onto the shoulder nearest him, two taps, then it stays
    jneck = jx.place(jbase)
    rest = jneck + (0.27 * D_BIG, 0.06 * D_BIG)
    rise = ease_out(ramp(t, T['someone'] + 0.2, T['tapped'] - 0.05))
    tap = sum(math.sin(math.pi * ramp(t, a, a + 0.14)) for a in (T['tapped'], T['tapped'] + 0.2))
    hand_at = rest + np.array((0.3, -0.22)) * D_BIG * (1 - rise) + (0, -0.08 * D_BIG * tap)
    seen = ease(ramp(t, T['him9'] - 0.05, T['shoulder'] + 0.1))   # his face comes out of the dark
    gpose = {'base': gbase, 'face': 'stare', 'tilt': -6,
             'arms': {'l': dict(to=hand_at, bend=(0.3, 1), hand="open", ang=math.radians(105), side=1)} if rise > 0 else {}}
    if seen > 0:
        gh.draw(F, gpose, tint=(seen, seen, seen * 1.05), phase='back')
        glow = np.zeros_like(F)
        cv2.circle(glow, (int(ghead[0]), int(ghead[1])), int(0.75 * D_BIG), (0.08, 0.1, 0.12), -1, cv2.LINE_AA)
        F += cv2.GaussianBlur(glow, (0, 0), 60) * seen
    Mp = photo_view((PH_W / 2, PH_H / 2), 400 / PH_W, jhead + (40, 660), 4)
    back_of_photo = np.dstack((np.ones((PH_H // 8, PH_W // 8, 3), np.float32) * PAPER * 0.8, np.ones((PH_H // 8, PH_W // 8, 1), np.float32)))
    jp = {'base': jbase, 'breath': breath(t), 'face': 'shock' if shock else 'focused', 'tilt': (0 if shock else 7),
          'nod': 0.0 if shock else 0.04, 'pop': 0.06 * (1 - ease_out(ramp(t, T['tapped'] + 0.14, T['tapped'] + 0.45))) * shock,
          'arms': holding_arms(jx, Mp, None)}
    jx.draw(F, jp, phase='back')
    cast.put(F, back_of_photo, chain(Mp, np.array([[8.0, 0, 0], [0, 8.0, 0]])))
    jx.draw(F, jp, phase='front')
    if rise > 0:
        pale_hand(F, hand_at, math.radians(105), D_BIG, "open", 1, 1.0, opacity=ramp(t, T['someone'] + 0.2, T['someone'] + 0.45))
    F *= light(t) if t < T['shoulder'] + 0.05 else light(t) * (1 - ramp(t, T['shoulder'] + 0.3, T['shoulder_e'] + 0.08))
    v = keys(t, [(t0, (640.0, 1320.0, 1.12)), (T['tapped'], (650.0, 1290.0, 1.2)), (START['black'], (660.0, 1250.0, 1.3))])
    return camera(F, *v), []


def shot_black(t):
    return np.zeros((OUT_H, OUT_W, 3), np.float32), []


def shot_cta(t):
    t0 = START['cta']
    s = keys(t, [(t0, 0.6), (END, 0.68)])
    M = photo_view(G_HEAD + (0, 0.9 * D26), s, (540, 900), 1.0)
    O = ROOM_DARK.copy()
    shadow(O, M, PH_W, PH_H, opacity=0.7)
    tilt = -13 * ease(ramp(t, T['friend'] - 0.2, T['always'] + 0.4))   # a slow, creepy head tilt, then a blink
    draw_photo26(O, M, ghost='blink' if blinking(t, [T['back10'] + 0.05]) else 'open', tilt=tilt, ghost_opacity=ramp(t, t0, t0 + 0.5))

    def ui(O):
        if t >= T['back10'] - 0.1:
            sc = scale_of(M)
            marker_circle(O, apply(M, G_HEAD), 0.75 * D26 * sc, 0.8 * D26 * sc, ramp(t, T['back10'] - 0.1, T['back10'] + 0.3), width=9, seed=4)
        if t >= T['send'] - 0.05:
            b = back(ramp(t, T['send'] - 0.05, T['send'] + 0.25))
            put_rgba(O, UI['share'], (540, 400 + 10 * math.sin(2 * math.pi * 1.1 * t)), 1.3 * b, -3)
    return O, [ui]


SHOTS = {'hook': shot_hook, 'backrow': shot_backrow, 'close': shot_close, 'nobody': shot_nobody, 'teacher': shot_teacher,
         'hallway': shot_hallway, 'frames': shot_frames, 'faces': shot_faces, 'rows': shot_rows, 'look': shot_look, 'gone': shot_gone,
         'tap': shot_tap, 'black': shot_black, 'cta': shot_cta}
# How cold and dim each shot is graded (0: just handpaint's grade, 1: full horror)
GRADE = {'hook': 0.5, 'backrow': 0.65, 'close': 0.85, 'nobody': 0.45, 'teacher': 0.45, 'hallway': 1.0, 'frames': 0.9, 'faces': 1.0,
         'rows': 0.9, 'look': 1.0, 'gone': 0.95, 'tap': 1.0, 'black': 1.0, 'cta': 0.75}


# =============== grade ===============
LUMW = np.array([0.2126, 0.7152, 0.0722], np.float32)
COLD = np.array([0.88, 0.97, 1.08], np.float32)
_yy, _xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
VIG = (1 - 0.55 * np.clip(((_xx - OUT_W / 2) / 780) ** 2 + ((_yy - OUT_H / 2) / 1280) ** 2, 0, 1) ** 1.4)[..., None].astype(np.float32)
_grng = np.random.default_rng(13)
GRAIN = [cv2.GaussianBlur(_grng.standard_normal((OUT_H, OUT_W)).astype(np.float32), (0, 0), 0.8)[..., None] for _ in range(6)]


def horror(O, t, k):
    """Cold and dim: less colour, a blue-green cast, darker edges and fine moving grain."""
    lum = (O * LUMW).sum(axis=2, keepdims=True)
    O = lum + (O - lum) * (1 - 0.38 * k)
    O = O * (1 + (COLD - 1) * k) * (1 - 0.1 * k)
    O = O * (1 - k * (1 - VIG))
    O += GRAIN[int(t * FPS) % len(GRAIN)] * (0.016 * k)
    return np.clip(O, 0, 1)


# =============== captions ===============
HOT = {'24', '25', 'back', 'pale', 'kid', 'nobody', 'sweater', 'smile', 'staring', 'camera', 'teacher', 'hallway', '2020', '2010', '1985',
       'again', 'same', 'older', 'closer', 'front', 'gone', 'tapped', 'shoulder', 'send', 'friend', 'row'}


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
        disp = disp.replace('...', '').rstrip('.,:')
        caps.append({'text': disp, 's': grp[0]['s'] - 0.03, 'e': grp[-1]['e'], 'hot': any(norm(g['w']) in HOT for g in grp)})
        i += len(grp)
    for a, b in zip(caps, caps[1:]):
        a['end'] = b['s'] if b['s'] - a['e'] < 0.6 else a['e'] + 0.25
    caps[-1]['end'] = caps[-1]['e'] + 0.8
    return caps


CAPS = build_captions()
_cap_sprites = {}


def captions(O, t):
    for i, c in enumerate(CAPS):
        if c['s'] <= t < c['end']:
            if i not in _cap_sprites:   # drawn when first needed; only the last few are kept
                if len(_cap_sprites) > 6:
                    _cap_sprites.clear()
                _cap_sprites[i] = TextSprite(c['text'], NUNITO, 96, fill=HOT_RED if c['hot'] else WHITE, stroke_w=8, max_w=960)
            _cap_sprites[i].draw(O, OUT_W / 2, 1344, scale=0.84 + 0.16 * back(ramp(t, c['s'], c['s'] + 0.1)))
            break


# =============== frames ===============
def frame(t):
    name = max((c for c in CUTS if c[1] <= t), key=lambda c: c[1])[0]
    O, ui = SHOTS[name](t)
    O = horror(cast.grade(O), t, GRADE[name])
    for f in ui:
        f(O)
    captions(O, t)
    return to_u8(O)


if __name__ == '__main__':   # stills (the full render is handled near the top)
    out = sys.argv[1]
    for t in [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')]:
        Image.fromarray(frame(t)).save(f'{out}_t{t:05.2f}.png')
