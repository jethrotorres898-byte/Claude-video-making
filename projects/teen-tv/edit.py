"""A 14-year-old invented electronic TV while plowing a field: the Zaxschool true story of Philo Farnsworth, rendered
frame by frame (1080x1920, 30 fps).

As in projects/late-genius, the true story is a lightly film-toned flashback and Jax closes it in full colour in his
own classroom. Every frame is composited from the painted sets and props (art.py: the farm in 1921 from the side and
from above, a blueprint, Philo's 1927 lab, the RCA skyscraper, a courtroom; the chalkboard and Jax's classroom from
projects/all-nighter) and the painted cast (lib/cast.py with lib/paintman.py), posed for that instant: Philo walking
behind the plough and the horse (its legs, the plough and the traces drawn fresh each frame), the field ploughed row
by row from above, a picture sent line by line to a TV, the drawing on the blackboard, the first straight line and the
dollar sign on the 1927 screen, RCA's $100,000, the court case, the teacher bursting in with the sketch, the verdict and
the share call to action. Shots and captions follow the narration's word timings (words.json from voice.py, via
cues.py).

Usage: python edit.py out.mp4 [--workers 3]
       python edit.py prefix --stills 1.0,3.5        (PNG stills)
"""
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
from livepic import FPS, OUT_H, OUT_W, TextSprite, back, camera, ease, ease_out, keys, ramp, sparkle, to_u8  # noqa: E402
from cues import CUTS, END, START, T, WORDS, norm  # noqa: E402


def _render_frame(t):
    """The pool's entry point: frame() is looked up when a worker calls it, so the parent never needs it."""
    return frame(t)


if __name__ == '__main__' and '--stills' not in sys.argv:
    # The parent process only feeds ffmpeg: every worker loads the pictures and the cast for itself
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

P = lambda *a: os.path.join(HERE, *a)  # noqa: E731
FONTS = os.path.join(ROOT, 'assets', 'fonts')
NUNITO, ANTON, MARKER, CHALK_FONT = (os.path.join(FONTS, f) for f in ('Nunito-Black.ttf', 'Anton-Regular.ttf', 'PermanentMarker.ttf', 'PatrickHand.ttf'))
INK = cast.INK
PHILO = dict(hat="hair", hat_col="#3a2a20", outfit="work", top_col="#7a94b8")
PHILO21 = dict(hat="hair", hat_col="#3a2a20", outfit="vest", top_col="#5a5048", tie="#2a3a5a")
TEACHER = dict(hat="hair", hat_col="#6a5a4a", outfit="suit", top_col="#4a4a52", tie="#7a2a2a", specs=True, mustache="pencil")
TEACHER_OLD = dict(hat="hair", hat_col="#c8c4bc", outfit="suit", top_col="#4a4a52", tie="#7a2a2a", specs=True, mustache="pencil")
INV1 = dict(hat="bowler", hat_col="#2a2a2e", outfit="suit", top_col="#3a3a42")
INV2 = dict(hat="fedora", hat_col="#5a4a3a", outfit="suit", top_col="#4a4038")
BOSS = dict(hat="fedora", hat_col="#2a2a30", outfit="suit", top_col="#2a2a34", tie="#8a1a1a")
LAWYER = dict(hat=None, outfit="suit", top_col="#30303a", specs=True)
JUDGE = dict(hat=None, outfit="suit", top_col="#1a1a1e", tie="#1a1a1e", specs=True, mustache="brush")
JAX = dict(hat="hair", top_col="#3f6b45")
D = 380
# From art.py (and projects/all-nighter/art.py for the board and the classroom)
FIELD_GROUND = 1800
FT_X0, FT_X1, FT_Y0, FT_ROW = 140, 1156, 420, 120
LAB_BENCH, CITY_FLOOR = 1520, 2150
JUDGE_DESK, COURT_RAIL, COURT_FLOOR = 1080, 1700, 2150
DOORS = (40, 760, 300, 1420)
BENCH_BOX = (350, JUDGE_DESK - 26, 946, 1420)
BX0, BY0, BX1, BY1 = 128, 452, 1168, 1268
BOARD_FLOOR = 2150
JAX_HEAD, DESK_Y = np.array((392.0, 1030.0)), 1470
HORSE_LEGS = {'fl': (470, 330), 'fr': (440, 335), 'bl': (200, 330), 'br': (230, 335)}
HORSE_LEG, HORSE_COLLAR = 190, (455, 245)
SCREEN = (210, 190, 118)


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


FIELD, FIELDTOP, BLUEPRINT, LAB, CITY, COURT, BOARD, ROOM = (load16(n + '.png') for n in ('field_bg', 'fieldtop_bg', 'blueprint_bg', 'lab_bg', 'city_bg',
                                                                                          'court_bg', 'board_bg', 'classroom_bg'))
LAB_FG, COURT_FG, ROOM_FG = load16('lab_fg.png', True), load16('court_fg.png', True), load16('classroom_fg.png', True)
SH, SW = FIELD.shape[:2]
PROP = {n: load16(n + '.png', True) for n in ('horse', 'receiver', 'tvcamera', 'sketch', 'money_bag', 'gavel', 'notebook')}


def prop(F, name, pos, scale=1.0, ang=0.0, anchor=None, opacity=1.0, tint=None, sx=1.0, sy=1.0):
    """Places a prop (saved at 2x) with its anchor (in the prop's 2x pixels, default its centre) at pos."""
    if abs(scale * sx) < 0.02 or abs(scale * sy) < 0.02 or opacity <= 0.01:
        return
    spr = PROP[name]
    a = (spr.shape[1] / 2, spr.shape[0] / 2) if anchor is None else anchor
    cast.put(F, spr, cast.affine(a, pos, ang, 0.5 * scale * sx, 0.5 * scale * sy), opacity=opacity, tint=tint)


def view_point(p, v):
    """Stage point -> output point for camera(F, *v) (no rotation)."""
    cx, cy, z = v
    s = z * OUT_W / SW
    hw, hh = OUT_W / 2 / s, OUT_H / 2 / s
    cx = min(max(cx, hw), SW - hw)
    cy = min(max(cy, hh), SH - hh)
    return np.array(((p[0] - cx) * s + OUT_W / 2, (p[1] - cy) * s + OUT_H / 2))


# =============== cast ===============
SPECS = {
    'philo': (D, PHILO, ['focused', 'fresh', 'starry'], 0.5),
    'philo21': (400, PHILO21, ['fresh', 'grumpy', 'shock', 'smug', 'focused'], -0.35),
    'teacher': (400, TEACHER, ['starry', 'focused'], -0.4),
    'teacher_old': (400, TEACHER_OLD, ['fresh', 'smug'], 0.35),
    'inv1': (380, INV1, ['starry'], 0.4),
    'inv2': (380, INV2, ['starry'], -0.4),
    'boss': (420, BOSS, ['smug', 'pout'], 0.4),
    'lawyer': (400, LAWYER, ['grumpy', 'pout'], 0.4),
    'judge': (380, JUDGE, ['focused', 'smug'], 0.05),
    'jax': (D, JAX, ['fresh', 'focused'], 0.55),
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
    return np.asarray(head, float) - NTH * d + (0, d)


def breath(t, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.3 + phase)


def blinking(t, times):
    return any(0 <= t - b < 0.11 for b in times)


def standing_legs(base, d, floor, spread=0.1):
    b = np.asarray(base, float)
    ank = floor - 0.07 * d
    return {'l': (b + (-spread * d, 0), b + (-0.13 * d, 0.78 * d), (b[0] - 0.13 * d, ank)),
            'r': (b + (spread * d, 0), b + (0.13 * d, 0.78 * d), (b[0] + 0.13 * d, ank))}


def walking_legs(base, d, floor, phase, stride=0.26, dirn=1, lift=0.1):
    b = np.asarray(base, float)
    legs = {}
    for side, off in (('l', 0.0), ('r', math.pi)):
        s = math.sin(phase + off)
        up = max(0.0, math.cos(phase + off)) * lift * d
        ankle = (b[0] + dirn * stride * d * s, floor - 0.07 * d - up)
        knee = (b[0] + dirn * (0.5 * stride * d * s + 0.07 * d), b[1] + 0.74 * d - 0.6 * up)
        legs[side] = (b + ((-0.05 if side == 'l' else 0.05) * d, 0), knee, ankle)
    return legs


def hanging(neck, d, sway=0.0):
    return {'l': dict(to=neck + (-0.4 * d + sway, 0.95 * d), bend=(-1, 0.2), hand="fist"),
            'r': dict(to=neck + (0.4 * d - sway, 0.95 * d), bend=(1, 0.2), hand="fist", side=-1)}


def stand(name, x, floor, t, face, arms=None, phase=0.0, **kw):
    ch = CAST[name]
    d = ch.D
    base = np.array((x, floor - 1.55 * d))
    neck = ch.place(base)
    pose = dict(base=base, breath=breath(t, phase), face=face, legs=standing_legs(base, d, floor), toe=ch.s,
                arms=arms(neck, d) if callable(arms) else (arms or hanging(neck, d)))
    pose.update(kw)
    return pose


def head_of(name, pose):
    ch = CAST[name]
    return ch.place(pose['base'], pose.get('lean', 0.0)) + NTH * ch.D


def thick_line(F, pts, width, color, edge=5):
    """A line with an ink outline (wood, rope)."""
    ink = cast.Ink()
    ink.line(pts, width + edge)
    ink.draw(F)
    ink.line(pts, width)
    ink.draw(F, color=color)


# =============== the plough team ===============
def horse(F, rear_x, ground, t, s=1.5, walking=True):
    """The plough horse facing right with its rear at rear_x and its hooves on `ground`; walking legs. Returns the
    stage point of its collar."""
    ox, oy = rear_x - 110 * s, ground - (330 + HORSE_LEG) * s

    def at(p):
        return np.array((ox + p[0] * s, oy + p[1] * s))
    phase = 2 * math.pi * 1.1 * t
    legs = {}
    for name, off in (('fl', 0.0), ('br', 0.0), ('fr', math.pi), ('bl', math.pi)):
        root = at(HORSE_LEGS[name])
        sw = math.sin(phase + off) if walking else 0.0
        lift = max(0.0, math.cos(phase + off)) * 0.14 * HORSE_LEG * s if walking else 0.0
        hoof = root + (0.3 * HORSE_LEG * s * sw, HORSE_LEG * s - lift)
        knee = root + (0.12 * HORSE_LEG * s * sw + (8 if name[0] == 'f' else -10) * s, 0.5 * HORSE_LEG * s - 0.5 * lift)
        legs[name] = (root, knee, hoof)

    def draw_legs(names):
        ink = cast.Ink()
        for name in names:
            r, k, h = legs[name]
            ink.line([r, k, h], 15 * s)
            ink.poly([h + (-14 * s, 0), h + (14 * s, 0), h + (12 * s, 12 * s), h + (-12 * s, 12 * s)])
        ink.draw(F)
    draw_legs(('fr', 'br'))
    cast.put(F, PROP['horse'], cast.affine((0, 0), (ox, oy), 0.0, 0.5 * s))
    draw_legs(('fl', 'bl'))
    return at(HORSE_COLLAR)


def team(F, t, x, ground, face='focused', walking=True, tilt=0.0, blink_at=()):
    """Philo walking behind the plough (handles in his hands), the traces running forward to the horse."""
    ch = CAST['philo']
    d = ch.D
    phase = 2 * math.pi * 1.0 * t
    base = np.array((x, ground - 1.55 * d - (0.015 * d * abs(math.sin(phase)) if walking else 0.0)))
    neck = ch.place(base, 5)
    hands = [neck + (0.4 * d, 0.8 * d), neck + (0.5 * d, 0.74 * d)]
    # The plough: handles from his hands down to the body near the ground, the beam forward to the hitch, the blade
    h = (hands[0] + hands[1]) / 2
    body = np.array((h[0] + 0.6 * d, ground - 0.2 * d))
    hitch = np.array((h[0] + 1.1 * d, ground - 0.28 * d))
    collar = horse(F, hitch[0] + 0.55 * d, ground, t, walking=walking)
    for hp_ in hands:
        thick_line(F, [hp_, body + (0, -0.04 * d)], 11, (0.55, 0.4, 0.22))
    thick_line(F, [collar, hitch], 6, (0.42, 0.3, 0.18), edge=4)   # the trace
    thick_line(F, [body + (-0.1 * d, 0), hitch], 13, (0.55, 0.4, 0.22))
    blade = np.array([body + (0.05 * d, 0.02 * d), body + (0.3 * d, 0.02 * d), body + (0.36 * d, 0.2 * d), body + (0.02 * d, 0.22 * d)])
    ink = cast.Ink()
    ink.poly(blade)
    ink.draw(F)
    cv2.fillConvexPoly(F, np.round(blade + [(4, 3), (-4, 3), (-5, -3), (4, -3)]).astype(np.int32), (0.45, 0.45, 0.5), cv2.LINE_AA)
    arms = {'l': dict(to=hands[0], bend=(0.2, 1), hand="fist", side=1, front=True),
            'r': dict(to=hands[1], bend=(0.3, 1), hand="fist", side=-1, front=True)}
    legs = walking_legs(base, d, ground, phase) if walking else standing_legs(base, d, ground)
    ch.draw(F, dict(base=base, breath=breath(t), face=face, legs=legs, arms=arms, lean=5, tilt=tilt, toe=1, blink=blinking(t, blink_at)))
    return neck + NTH * d


# =============== on-screen graphics ===============
YELLOW, WHITE, SEPIA_BG = (255, 214, 72), (255, 255, 255), (92, 64, 40)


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


def thought_bubble(size=420):
    """A cloud-shaped thought bubble (its inside is empty, for a picture)."""
    im = Image.new('RGBA', (size + 40, size + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = (size + 40) / 2
    for k in range(10):
        a = 2 * math.pi * k / 10
        x, y = c + 0.36 * size * math.cos(a), c + 0.3 * size * math.sin(a)
        d.ellipse((x - 0.17 * size, y - 0.17 * size, x + 0.17 * size, y + 0.17 * size), fill=(30, 22, 17, 255))
    for k in range(10):
        a = 2 * math.pi * k / 10
        x, y = c + 0.36 * size * math.cos(a), c + 0.3 * size * math.sin(a)
        d.ellipse((x - 0.17 * size + 7, y - 0.17 * size + 7, x + 0.17 * size - 7, y + 0.17 * size - 7), fill=(255, 255, 255, 255))
    d.ellipse((c - 0.38 * size, c - 0.32 * size, c + 0.38 * size, c + 0.32 * size), fill=(255, 255, 255, 255))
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


def stamp(text, size=130, color=(200, 36, 30)):
    f = ImageFont.truetype(ANTON, size)
    bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + 90, bb[3] - bb[1] + 70
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, w - 8, h - 8), radius=18, outline=color + (255,), width=12)
    d.text((w / 2, h / 2), text, font=f, fill=color + (255,), anchor="mm")
    a = np.asarray(im).astype(np.float32) / 255
    worn = cv2.GaussianBlur(np.random.default_rng(4).random(a.shape[:2]).astype(np.float32), (0, 0), 1.5)
    a[..., 3] *= np.clip(0.6 + 1.4 * worn, 0, 1)
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def spark(F, pts, t, **kw):
    sparkle(F, [(int(round(x)), int(round(y))) for x, y in pts], t, **kw)


UI = {
    'age': TextSprite("14 YEARS OLD", ANTON, 120, fill=YELLOW, stroke_w=10),
    'place': TextSprite.pill("IDAHO, USA  •  1921", NUNITO, 46, bg=SEPIA_BG),
    'name': TextSprite("PHILO FARNSWORTH", ANTON, 88, fill=WHITE, stroke_w=9),
    'y1922': TextSprite.pill("1922", NUNITO, 52, bg=SEPIA_BG),
    'y1927': TextSprite.pill("1927", NUNITO, 52, bg=SEPIA_BG),
    'money': TextSprite("$100,000", ANTON, 130, fill=(120, 220, 110), stroke_w=10),
    'no': speech("No.", 100, tail=1),
    'first': speech("WE INVENTED IT FIRST!", 58, tail=-1),
    'wins': stamp("PHILO WINS!"),
    'thought': thought_bubble(),
    'share': share_bubble(),
}


# =============== chalk (as in projects/all-nighter) ===============
CHALK = (0.95, 0.96, 0.92)
_rng = np.random.default_rng(12)


def chalk_lines(polys, w, h, width, color=CHALK):
    m = np.zeros((h, w), np.uint8)
    for p in polys:
        cv2.polylines(m, [np.round(np.asarray(p) * 8).astype(np.int32).reshape(-1, 1, 2)], False, 255, int(width), cv2.LINE_AA, 3)
    a = m.astype(np.float32) / 255
    grain = _rng.random(a.shape).astype(np.float32)
    a *= np.clip(0.55 + 0.65 * cv2.GaussianBlur(grain, (0, 0), 0.8) * 1.6 - 0.3, 0, 1) * 0.92
    a = cv2.GaussianBlur(a, (0, 0), 0.6)
    return np.dstack((a[..., None] * np.asarray(color, np.float32), a)).astype(np.float32)


def ellipse_pts(cx, cy, rx, ry, n=40):
    th = np.linspace(0, 2 * math.pi, n)
    return np.stack((cx + rx * np.cos(th), cy + ry * np.sin(th)), 1)


def rrect_pts(x0, y0, x1, y1, r, n=10):
    pts = []
    for (cx, cy, a0) in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for a in np.linspace(a0, a0 + 90, n):
            pts.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
    pts.append(pts[0])
    return np.array(pts)


# The diagram Philo draws on the board (board coordinates): the camera tube, its lens, the coils, arrows in and out
DIAGRAM = [rrect_pts(560, 640, 1010, 860, 90), ellipse_pts(560, 750, 42, 110), np.array([(420, 750), (500, 750)]),
           np.array([(482, 732), (502, 750), (482, 768)])] + [ellipse_pts(700 + 60 * k, 750, 20, 130) for k in range(5)] + \
          [np.array([(1010, 750), (1110, 750)]), np.array([(1090, 732), (1110, 750), (1090, 768)])]
DIAGRAM_SPR = [chalk_lines([p - (380, 580)], 780, 360, 9) for p in DIAGRAM]


# =============== shots ===============
def shot_hook(t):
    F = FIELD.copy()
    x = 170 + 30 * t
    head = team(F, t, x, FIELD_GROUND, face='starry' if t >= T['electronic'] - 0.1 else 'focused', blink_at=(1.2,))
    k = back(ramp(t, T['electronic'] - 0.2, T['electronic'] + 0.2))
    if k > 0:   # the idea: a TV in a thought bubble
        bc = head + (360, -300)
        put_rgba(F, UI['thought'], bc, 1.05 * k)
        prop(F, 'receiver', bc + (0, -6), 0.62 * k, -4)
        spark(F, [bc + (-150, -130), bc + (170, -110), bc + (0, -190)], t, size=26, k=0.9 * k, seed=2)
    v = keys(t, [(0.0, (648.0, 1300.0, 1.0)), (START['field'], (648.0, 1300.0, 1.02))])

    def ui(O):
        UI['age'].draw(O, 540, 230, scale=back(ramp(t, T['fourteen'] - 0.05, T['fourteen'] + 0.25)) * (1 - ramp(t, T['electronic'] - 0.4, T['electronic'] - 0.15)))
    return camera(F, *v), [ui], True


def shot_field(t):
    t0 = START['field']
    F = FIELD.copy()
    x = 170 + 30 * t
    head = team(F, t, x, FIELD_GROUND, face='focused', blink_at=(t0 + 1.4,))
    v = keys(t, [(t0, (x + 300.0, 1250.0, 1.22)), (START['rows'], (x + 330.0, 1240.0, 1.28))])

    def ui(O):
        UI['place'].draw(O, 740, 250, scale=back(ramp(t, T['y1921'] - 0.1, T['y1921'] + 0.2)))
        if t >= T['philo1'] - 0.1:
            UI['name'].draw(O, 740, 380, scale=0.8 * back(ramp(t, T['philo1'] - 0.1, T['philo1'] + 0.2)))
    return camera(F, *v), [ui], True


def rows_path(u):
    """The plough's path from above, back and forth across the field: u in rows (0, 1, 2...)."""
    k = int(u)
    f = u - k
    y = FT_Y0 + FT_ROW * k
    x = FT_X0 + (FT_X1 - FT_X0) * (f if k % 2 == 0 else 1 - f)
    return np.array((x, y)), (1 if k % 2 == 0 else -1)


def shot_rows(t):
    t0 = START['rows']
    F = FIELDTOP.copy()
    u = (t - t0) * 2.2   # rows done
    ink = cast.Ink()
    rows = int(u)
    for k in range(rows + 1):   # the ploughed strips
        y = FT_Y0 + FT_ROW * k
        if k < rows:
            xa, xb = FT_X0, FT_X1
        else:
            p, _ = rows_path(u)
            xa, xb = (FT_X0, p[0]) if k % 2 == 0 else (p[0], FT_X1)
        cv2.rectangle(F, (int(xa), int(y - 46)), (int(xb), int(y + 46)), (0.42, 0.3, 0.18), -1, cv2.LINE_AA)
        for dy in (-26, 0, 26):
            cv2.line(F, (int(xa), int(y + dy)), (int(xb), int(y + dy)), (0.3, 0.2, 0.12), 5, cv2.LINE_AA)
        if 0 < k <= rows:   # the turn at the end of the row
            xe = FT_X1 if k % 2 == 1 else FT_X0
            ink.line([(xe, y - FT_ROW + 20), (xe + (30 if k % 2 == 1 else -30), y - FT_ROW / 2), (xe, y - 20)], 6)
    ink.draw(F, color=(0.95, 0.9, 0.7), opacity=0.8)
    # The team from above: the horse ahead, then the plough and Philo
    p, dirn = rows_path(u)
    hx = p[0] + dirn * 190
    cv2.ellipse(F, (int(hx), int(p[1])), (90, 40), 0, 0, 360, (0.45, 0.3, 0.18), -1, cv2.LINE_AA)
    cv2.ellipse(F, (int(hx + dirn * 110), int(p[1])), (40, 22), 0, 0, 360, (0.45, 0.3, 0.18), -1, cv2.LINE_AA)
    cv2.line(F, (int(hx - dirn * 60), int(p[1])), (int(hx + dirn * 80), int(p[1])), (0.22, 0.14, 0.08), 8, cv2.LINE_AA)
    cv2.line(F, (int(p[0]), int(p[1])), (int(hx - dirn * 80), int(p[1])), (0.2, 0.14, 0.1), 4, cv2.LINE_AA)
    cv2.ellipse(F, (int(p[0] - dirn * 40), int(p[1])), (34, 46), 0, 0, 360, (0.48, 0.58, 0.72), -1, cv2.LINE_AA)
    cv2.circle(F, (int(p[0] - dirn * 40), int(p[1])), 26, (0.23, 0.16, 0.12), -1, cv2.LINE_AA)
    glow = ramp(t, T['row1b_e'] - 0.3, START['idea'])   # the rows light up like a TV's lines
    if glow > 0:
        g = np.zeros_like(F)
        for k in range(rows + 1):
            y = FT_Y0 + FT_ROW * k
            cv2.line(g, (FT_X0, int(y)), (FT_X1, int(y)), (0.5, 0.8, 0.6), 24, cv2.LINE_AA)
        F += cv2.GaussianBlur(g, (0, 0), 10) * glow
    v = (648.0, 900.0 + 40 * ramp(t, t0, START['idea']), 1.3)
    return camera(F, *v), [], True


FACE_PIC = CAST['philo'].heads['fresh']


def shot_idea(t):
    t0 = START['idea']
    F = BLUEPRINT.copy()
    pic_c, pic_r = np.array((420.0, 760.0)), 210
    # The picture: Philo's face in a frame
    cv2.rectangle(F, (int(pic_c[0] - pic_r), int(pic_c[1] - pic_r)), (int(pic_c[0] + pic_r), int(pic_c[1] + pic_r)), (0.92, 0.94, 0.96), -1, cv2.LINE_AA)
    cast.put(F, FACE_PIC, cast.affine(CAST['philo'].head_anchor, pic_c + (0, 30), 0.0, 0.95))
    ink = cast.Ink()
    ink.line(rrect_pts(pic_c[0] - pic_r, pic_c[1] - pic_r, pic_c[0] + pic_r, pic_c[1] + pic_r, 4), 10)
    ink.draw(F)
    # The scan: a bright bar running down the picture, line by line
    n_lines = 9
    scan = ramp(t, T['picture'], T['line2b'] + 0.4)
    k_line = min(n_lines - 1, int(scan * n_lines))
    if 0 < scan < 1:
        y = pic_c[1] - pic_r + (k_line + 0.5) * 2 * pic_r / n_lines
        g = np.zeros_like(F)
        cv2.line(g, (int(pic_c[0] - pic_r), int(y)), (int(pic_c[0] + pic_r), int(y)), (0.6, 1.0, 0.8), 16, cv2.LINE_AA)
        F += cv2.GaussianBlur(g, (0, 0), 5)
    # The wire, crackling with electricity at the end, down to the TV
    tv_c = np.array((860.0, 1330.0))
    wire = [pic_c + (pic_r, 0), (760, 760), (760, 1010), tv_c + (0, -300)]
    ink.line(wire, 8)
    ink.draw(F, color=(0.95, 0.85, 0.4))
    if t >= T['electricity'] - 0.1:
        rng = np.random.default_rng(int(t * FPS))
        zig = [np.asarray(wire[0], float)]
        for k in range(14):
            q = np.asarray(wire[min(3, 1 + k // 5)], float)
            zig.append(zig[-1] + (q - zig[-1]) * 0.3 + rng.uniform(-18, 18, 2))
        g = np.zeros_like(F)
        cv2.polylines(g, [np.round(np.array(zig)).astype(np.int32)], False, (0.7, 0.85, 1.0), 6, cv2.LINE_AA)
        F += cv2.GaussianBlur(g, (0, 0), 3) * 1.5
    prop(F, 'receiver', tv_c, 1.45)
    # The TV builds the same picture, line by line
    sc = 1.45 * 0.5
    scr_c = tv_c + (np.array(SCREEN[:2]) * 2 - np.array((420, 420))) * sc
    r = SCREEN[2] * 2 * sc * 0.92
    if scan > 0:
        pic = np.zeros_like(F)
        cast.put(pic, FACE_PIC, cast.affine(CAST['philo'].head_anchor, scr_c + (0, 18), 0.0, r / 230))
        m = np.zeros(F.shape[:2], np.float32)
        cv2.circle(m, (int(scr_c[0]), int(scr_c[1])), int(r), 1.0, -1, cv2.LINE_AA)
        rows_done = (scan * n_lines) / n_lines
        yy = np.arange(F.shape[0])[:, None]
        m *= (yy < scr_c[1] - r + 2 * r * rows_done).astype(np.float32)
        lines_m = (np.sin((yy - scr_c[1]) / (2 * r / n_lines) * 2 * math.pi) > -0.6).astype(np.float32)
        m = m * (0.55 + 0.45 * lines_m)
        tint = pic * np.array((0.6, 1.0, 0.75), np.float32) + 0.05
        F[:] = F * (1 - m[..., None] * 0.85) + tint * m[..., None] * 0.85
    v = keys(t, [(t0, (648.0, 1100.0, 1.05)), (START['board'], (660.0, 1140.0, 1.1))])

    def ui(O):
        if T['line2'] - 0.1 <= t < T['electricity']:
            k = back(ramp(t, T['line2'] - 0.1, T['line2'] + 0.15))
            p = view_point(pic_c + (0, -pic_r - 70), v)
            TextSprite("LINE BY LINE", ANTON, 90, fill=YELLOW, stroke_w=9).draw(O, p[0] + 60, p[1], scale=k)
    return camera(F, *v), [ui], True


def shot_board(t):
    t0 = START['board']
    F = BOARD.copy()
    # The diagram appears stroke by stroke as he draws
    u = ramp(t, T['drew'] - 0.1, T['teacher3'] + 0.1) * len(DIAGRAM_SPR)
    for k, spr in enumerate(DIAGRAM_SPR):
        a = min(1.0, max(0.0, u - k))
        if a > 0:
            cast.put(F, spr, cast.affine((0, 0), (380, 580)), opacity=a)
    philo = CAST['philo']
    d = philo.D
    pp = stand('philo', 330, BOARD_FLOOR, t, 'fresh', None, 0.0, tilt=-6)
    neck = philo.place(pp['base'])
    tip = DIAGRAM[min(len(DIAGRAM) - 1, int(u))][-1] if u < len(DIAGRAM) else np.array((1110.0, 750.0))
    reach = neck + np.clip(tip - neck, -1.0 * d, 1.0 * d) * 0.9
    pp['arms'] = {'l': hanging(neck, d)['l'], 'r': dict(to=reach, bend=(0.4, -1), hand="hold", ang=-0.6, side=-1, front=True)}
    philo.draw(F, pp)
    amazed = t >= T['teacher3'] - 0.15
    tp = stand('teacher', 1010, BOARD_FLOOR, t, 'starry' if amazed else 'focused', None, 1.0, tilt=-6 if amazed else 0,
               pop=0.07 * (1 - ease_out(ramp(t, T['teacher3'] - 0.15, T['teacher3'] + 0.2))) * amazed)
    CAST['teacher'].draw(F, tp)
    if amazed:
        spark(F, [head_of('teacher', tp) + (-200, -160), head_of('teacher', tp) + (120, -230)], t, size=26, k=0.9, seed=4)
    v = keys(t, [(t0, (680.0, 1180.0, 1.08)), (START['built'], (680.0, 1160.0, 1.14))])

    def ui(O):
        UI['y1922'].draw(O, 540, 330, scale=back(ramp(t, t0 + 0.05, t0 + 0.3)))
    return camera(F, *v), [ui], True


def screen_content(F, c, r, t):
    """What the 1927 receiver shows: static, then a straight line, then a dollar sign (glowing green)."""
    if t < T['first4'] - 0.1:
        return
    g = np.zeros((int(2 * r), int(2 * r), 3), np.float32)
    if t < T['straight'] - 0.15:   # static while it warms up
        n = np.random.default_rng(int(t * FPS)).random((int(2 * r) // 4 + 1, int(2 * r) // 4 + 1)).astype(np.float32)
        g[:] = cv2.resize(n, (int(2 * r), int(2 * r)), interpolation=cv2.INTER_NEAREST)[..., None] * 0.5
    elif t < T['then4'] + 0.6:
        cv2.line(g, (int(0.18 * r), int(r)), (int(1.82 * r), int(r)), (1, 1, 1), max(4, int(r * 0.09)), cv2.LINE_AA)
    else:
        im = Image.new('L', (int(2 * r), int(2 * r)), 0)
        ImageDraw.Draw(im).text((r, r), "$", font=ImageFont.truetype(ANTON, int(1.5 * r)), fill=255, anchor="mm")
        g[:] = (np.asarray(im).astype(np.float32) / 255)[..., None]
    g = cv2.GaussianBlur(g, (0, 0), 1.0) + cv2.GaussianBlur(g, (0, 0), r * 0.08) * 0.8
    g = g * np.array((0.55, 1.0, 0.7), np.float32)
    m = np.zeros(g.shape[:2], np.float32)
    cv2.circle(m, (int(r), int(r)), int(r), 1.0, -1, cv2.LINE_AA)
    x0, y0 = int(c[0] - r), int(c[1] - r)
    roi = F[y0:y0 + g.shape[0], x0:x0 + g.shape[1]]
    roi += (g * m[..., None])[:roi.shape[0], :roi.shape[1]]


def shot_built(t):
    t0 = START['built']
    F = LAB.copy()
    ph = CAST['philo21']
    d = ph.D
    head = np.array((880.0, 1060.0))
    base = base_from_head(head, d)
    neck = ph.place(base)
    pose = dict(base=base, breath=breath(t), face='fresh' if t < T['first4'] else 'smug', tilt=-5,
                arms={'l': dict(to=np.array((620.0, LAB_BENCH + 20)), bend=(-0.5, 1), hand="flat", ang=math.radians(-160), side=1),
                      'r': dict(to=neck + (0.2 * d, 0.78 * d), bend=(0.45, 1), hand="flat", ang=math.radians(-20), side=-1)})
    ph.draw(F, pose, phase='back')
    over(F, LAB_FG)
    tv_c = np.array((400.0, LAB_BENCH - 0.5 * 420 * 1.1 * 0.5 * 2 / 2 * 1.0 + 10))
    prop(F, 'receiver', tv_c, 1.1)
    prop(F, 'tvcamera', (1110.0, LAB_BENCH - 120), 0.9, sx=-1)
    ph.draw(F, dict(pose, desk_y=LAB_BENCH + 8), phase='front')
    sc = 1.1 * 0.5
    scr_c = tv_c + (np.array(SCREEN[:2]) * 2 - np.array((420, 420))) * sc
    screen_content(F, scr_c, SCREEN[2] * 2 * sc * 0.95, t)
    if t >= T['built'] - 0.1:
        spark(F, [tv_c + (-260, -260), tv_c + (240, -250)], t, size=26, k=0.9 * ramp(t, T['built'] - 0.1, T['built'] + 0.3) *
              (1 - ramp(t, T['first4'] - 0.3, T['first4'])), seed=6)
    if t >= T['investors'] - 0.3:   # the investors pop up, eyes like stars
        k = ease_out(ramp(t, T['investors'] - 0.3, T['investors'] + 0.1))
        for name, dx in (('inv1', -330), ('inv2', 330)):
            ch = CAST[name]
            cast.put(F, ch.heads['starry'], cast.affine(ch.head_anchor, scr_c + (dx, 260 - 200 * k), -10 if dx < 0 else 10, 0.75))
    v = keys(t, [(t0, (640.0, 1250.0, 1.08)), (T['first4'] - 0.1, (640.0, 1250.0, 1.1)), (T['tv4'] + 0.3, (tuple(scr_c + (0, 40)) + (2.3,))),
                 (T['investors'] - 0.2, (tuple(scr_c + (0, 40)) + (2.4,))), (START['rca'], (tuple(scr_c + (0, 70)) + (1.9,)))])

    def ui(O):
        UI['y1927'].draw(O, 540, 230, scale=back(ramp(t, T['six'] - 0.05, T['six'] + 0.25)) * (1 - ramp(t, T['first4'] - 0.3, T['first4'])))
    return camera(F, *v), [ui], True


def shot_rca(t):
    t0 = START['rca']
    F = CITY.copy()
    offered = t >= T['offered'] - 0.1
    boss = CAST['boss']
    db = boss.D
    bag_c = np.array((640.0, CITY_FLOOR - 1.55 * db - db + 0.55 * db))
    bp = stand('boss', 360, CITY_FLOOR, t, 'smug', None, 0.0, tilt=4)
    if offered:
        neck = boss.place(bp['base'])
        k = ease_out(ramp(t, T['offered'] - 0.1, T['offered'] + 0.3))
        bag_c = neck + (0.62 * db * k + 0.2 * db, 0.5 * db)
        bp['arms'] = {'l': hanging(neck, db)['l'], 'r': dict(to=bag_c + (-0.2 * db, 0.1 * db), bend=(0.6, 1), hand="hold", ang=0.0, side=-1, front=True)}
    no = t >= T['no'] - 0.1
    if t >= T['no'] + 0.4:
        bp['face'] = 'pout'

    def crossed(neck, d):
        return {'l': dict(to=neck + (0.2 * d, 0.5 * d), bend=(-1, 0.6), hand="fist", side=1, front=True),
                'r': dict(to=neck + (-0.2 * d, 0.42 * d), bend=(1, 0.6), hand="fist", side=-1, front=True)}
    pp = stand('philo21', 960, CITY_FLOOR, t, 'grumpy' if no else 'focused', crossed if no else None, 1.0, tilt=8 if no else 0)
    boss.draw(F, bp)
    if offered:
        prop(F, 'money_bag', bag_c, 1.0 * (1 + 0.15 * (1 - ease_out(ramp(t, T['money'] - 0.05, T['money'] + 0.3)))))
    CAST['philo21'].draw(F, pp)
    v = keys(t, [(t0, (648.0, 520.0, 1.6)), (T['rca5'] + 0.1, (648.0, 560.0, 1.5)), (T['offered'] - 0.3, (660.0, 1500.0, 1.12)),
                 (START['court'], (660.0, 1520.0, 1.18))])

    def ui(O):
        if offered:
            p = view_point(bag_c + (60, 250), v)
            UI['money'].draw(O, p[0], p[1], scale=back(ramp(t, T['money'] - 0.05, T['money'] + 0.25)), rot=-5)
        if no:
            p = view_point(head_of('philo21', pp) + (-80, -330), v)
            put_rgba(O, UI['no'], p, scale=back(ramp(t, T['no'] - 0.1, T['no'] + 0.15)), ang=5)
    return camera(F, *v), [ui], True


def judge_at(F, t, face='focused', gavel_hit=None):
    """The judge at the bench (drawn, then the bench painted back over his body), gavel in hand."""
    j = CAST['judge']
    d = j.D
    head = np.array((648.0, JUDGE_DESK - 0.38 * d))
    base = base_from_head(head, d)
    neck = j.place(base)
    up = 0.0 if gavel_hit is None else max(0.0, 1 - abs((t - gavel_hit) / 0.18)) if t < gavel_hit else 0.0
    hand = neck + (0.55 * d, 0.45 * d - 0.35 * d * up)
    pose = dict(base=base, face=face, breath=breath(t),
                arms={'l': dict(to=neck + (-0.4 * d, 0.7 * d), bend=(-1, 0.5), hand="fist"),
                      'r': dict(to=hand, bend=(1, 0.6), hand="hold", ang=math.radians(-60 - 30 * up), side=-1, front=True)})
    j.draw(F, pose)
    x0, y0, x1, y1 = BENCH_BOX
    F[y0:y1, x0:x1] = COURT[y0:y1, x0:x1]
    prop(F, 'gavel', hand + (-10, -24), 0.8, -40 * up, anchor=(180, 120))
    return head


def shot_court(t):
    t0 = START['court']
    F = COURT.copy()
    judge_at(F, t, gavel_hit=T['court'] + 0.05)
    law = stand('lawyer', 290, COURT_FLOOR, t, 'grumpy', None, 0.0, tilt=-4)
    neck = CAST['lawyer'].place(law['base'])
    if t >= T['claiming'] - 0.2:
        law['arms'] = {'l': hanging(neck, 400)['l'], 'r': dict(to=neck + (0.95 * 400, -0.05 * 400), bend=(0.2, -1), hand="point", ang=-0.05, side=-1,
                                                               front=True)}
    CAST['lawyer'].draw(F, law)
    pp = stand('philo21', 1010, COURT_FLOOR, t, 'shock' if t >= T['claiming'] else 'focused', None, 1.0, tilt=-6)
    CAST['philo21'].draw(F, pp)
    over(F, COURT_FG)
    v = keys(t, [(t0, (648.0, 1250.0, 1.05)), (START['rescue'], (660.0, 1300.0, 1.12))])

    def ui(O):
        if t >= T['claiming'] - 0.1:
            p = view_point(head_of('lawyer', law) + (150, -330), v)
            p[0] = max(p[0], UI['first'].shape[1] / 2 + 34)
            put_rgba(O, UI['first'], p, scale=back(ramp(t, T['claiming'] - 0.1, T['claiming'] + 0.15)), ang=-4)
    return camera(F, *v), [ui], True


_DOOR_GLOW = []


def door_glow():
    """A soft glow around the courtroom doors (made once)."""
    if not _DOOR_GLOW:
        yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
        x0, y0, x1, y1 = DOORS
        g = np.exp(-(((xx - (x0 + x1) / 2) / 330) ** 2 + ((yy - (y0 + y1) / 2) / 520) ** 2) / 2)
        _DOOR_GLOW.append(g[..., None])
    return _DOOR_GLOW[0]


def shot_rescue(t):
    t0 = START['rescue']
    F = COURT.copy()
    open_k = ease_out(ramp(t, T['but7'] - 0.1, T['but7'] + 0.25))
    if open_k > 0:   # the doors burst open: daylight in the doorway
        x0, y0, x1, y1 = DOORS
        g = F[y0:y1, x0:x1]
        g[:] = g * (1 - open_k) + np.array((1.0, 0.97, 0.88), np.float32) * open_k
    judge_at(F, t, face='focused')
    bump = ease(ramp(t, T['but7'] - 0.05, T['but7'] + 0.35))   # the burst knocks the lawyer out of the way
    law = stand('lawyer', 290 - 660 * bump, COURT_FLOOR, t, 'pout' if bump > 0.05 else 'grumpy', None, 0.0, tilt=-14 * bump)
    if 0 < bump < 1:
        law['legs'] = walking_legs(law['base'], 400, COURT_FLOOR, 2 * math.pi * 2.4 * t, dirn=-1)
    walk = ease(ramp(t, T['but7'] + 0.1, T['rescue'] + 0.2))
    tx = 170 + 140 * walk
    tch = CAST['teacher_old']
    dt = tch.D
    tb = np.array((tx, COURT_FLOOR - 1.55 * dt - 30 * (1 - walk)))
    tneck = tch.place(tb)
    up = ease_out(ramp(t, T['rescue'] - 0.2, T['sketch']))
    hand = tneck + (0.3 * dt + 0.42 * dt * up, 0.62 * dt - 0.22 * dt * up)   # presents it below the judge
    sk_s = 0.5 + 0.12 * up
    sk = hand + (0.42 * 600 * sk_s, -0.08 * 440 * sk_s)
    tpose = dict(base=tb, breath=breath(t), face='fresh', tilt=-4, legs=walking_legs(tb, dt, COURT_FLOOR, 2 * math.pi * 1.2 * t) if walk < 1
                 else standing_legs(tb, dt, COURT_FLOOR), toe=1,
                 arms={'l': hanging(tneck, dt)['l'], 'r': dict(to=hand, bend=(0.6, 1), hand="hold", ang=-0.3, side=-1, front=True)})
    pp = stand('philo21', 1010, COURT_FLOOR, t, 'fresh' if t >= T['sketch'] else 'shock', None, 1.0, tilt=-6)
    shown = t >= T['but7'] + 0.08   # he steps out of the burst of light
    if shown:
        tch.draw(F, tpose)
    if bump < 1:
        CAST['lawyer'].draw(F, law)
    CAST['philo21'].draw(F, pp)
    over(F, COURT_FG)
    if shown:
        prop(F, 'sketch', sk, sk_s, -4 + 4 * up)
    flash = ramp(t, T['but7'] - 0.1, T['but7'] + 0.08) * (1 - ease(ramp(t, T['but7'] + 0.25, T['but7'] + 0.85)))
    if flash > 0:   # daylight bursts in through the doors
        F += (np.array((1.0, 0.98, 0.92), np.float32) - F) * (door_glow() * (0.97 * flash))
    v = keys(t, [(t0, (520.0, 1300.0, 1.1)), (T['sketch'] - 0.2, (560.0, 1220.0, 1.15)), (T['sketch'] + 0.3, tuple(sk + (-54, -15)) + (2.0,)),
                 (START['won'], tuple(sk + (-54, -15)) + (2.1,))])
    return camera(F, *v), [], True


def shot_won(t):
    t0 = START['won']
    F = COURT.copy()
    judge_at(F, t, face='smug' if t >= T['won'] + 0.2 else 'focused', gavel_hit=T['won'])
    law = stand('lawyer', 330, COURT_FLOOR, t, 'pout', None, 0.0, tilt=10)
    CAST['lawyer'].draw(F, law)
    cheer = t >= T['won'] + 0.05

    def arms_up(neck, d):
        w = 0.1 * d * math.sin(2 * math.pi * 3 * t)
        return {'l': dict(to=neck + (-0.5 * d, -0.55 * d + w), bend=(-1, 0.3), hand="fist", ang=-2.0, side=1, front=True),
                'r': dict(to=neck + (0.5 * d, -0.55 * d - w), bend=(1, 0.3), hand="fist", ang=-1.1, side=-1, front=True)}
    pp = stand('philo21', 980, COURT_FLOOR, t, 'fresh' if cheer else 'focused', arms_up if cheer else None, 1.0, tilt=6 if cheer else 0,
               pop=0.06 * (1 - ease_out(ramp(t, T['won'], T['won'] + 0.3))) * cheer)
    CAST['philo21'].draw(F, pp)
    if t >= T['rca8'] - 0.1:   # RCA pays up: money raining down on Philo
        ph = head_of('philo21', pp)
        for k in range(10):
            u = ((t - T['rca8']) * 0.9 + k * 0.1) % 1.0
            if t - T['rca8'] < u / 0.9:
                continue
            p = ph + (-300 + 66 * k, -700 + 1100 * u)
            prop(F, 'money_bag', p, 0.4, 20 * math.sin(2 * math.pi * u + k), opacity=min(1.0, 4 * (1 - u)))
    over(F, COURT_FG)
    if cheer:
        spark(F, [head_of('philo21', pp) + (-220, -200), head_of('philo21', pp) + (200, -240)], t, size=30, k=0.9, seed=8)
    v = keys(t, [(t0, (648.0, 1280.0, 1.06)), (START['cta'], (700.0, 1340.0, 1.14))])

    def ui(O):
        if t >= T['won'] - 0.02:
            k = ramp(t, T['won'] - 0.02, T['won'] + 0.08)
            put_rgba(O, UI['wins'], (540, 360), scale=1.0 + 0.5 * (1 - ease_out(ramp(t, T['won'] - 0.02, T['won'] + 0.15))), ang=-8, opacity=k)
    return camera(F, *v), [ui], True


def desk_arms(head, d):
    neck = np.asarray(head) - NTH * d
    return {'l': dict(to=neck + (-0.2 * d, 0.78 * d), bend=(-0.45, 1), hand="flat", ang=math.radians(-160), side=1),
            'r': dict(to=neck + (0.2 * d, 0.78 * d), bend=(0.45, 1), hand="flat", ang=math.radians(-20), side=-1)}


def shot_cta(t):
    t0 = START['cta']
    F = ROOM.copy()
    jax = CAST['jax']
    d = jax.D
    note_c = np.array((470.0, DESK_Y - 8))
    write = 0.03 * d * math.sin(2 * math.pi * 2.5 * t)
    arms = desk_arms(JAX_HEAD, d)
    pen = note_c + (60 + 40 * math.sin(2 * math.pi * 0.9 * t), -30 + write)
    arms['r'] = dict(to=pen + (10, 30), bend=(0.4, 1), hand="hold", ang=math.radians(-60), side=-1, front=True)
    pose = dict(base=base_from_head(JAX_HEAD, d), breath=breath(t), face='fresh', arms=arms, tilt=10, nod=0.04, blink=blinking(t, [t0 + 1.8]))
    jax.draw(F, pose, phase='back')
    over(F, ROOM_FG)
    prop(F, 'notebook', note_c, 0.75, -4)
    jax.draw(F, dict(pose, desk_y=DESK_Y + 8), phase='front')
    thick_line(F, [pen, pen + (40, -90)], 9, (0.95, 0.78, 0.25), edge=5)   # his pencil
    bc = JAX_HEAD + (400, -250)   # dreaming of TV
    put_rgba(F, UI['thought'], bc, 0.62)
    prop(F, 'receiver', bc + (0, -4), 0.37, 4)
    v = keys(t, [(t0, (600.0, 1150.0, 1.18)), (END, (600.0, 1120.0, 1.26))])

    def ui(O):
        if t >= T['send'] - 0.05:
            b = back(ramp(t, T['send'] - 0.05, T['send'] + 0.25))
            put_rgba(O, UI['share'], (560, 296 + 10 * math.sin(2 * math.pi * 1.1 * t)), 1.3 * b, -3)
    return camera(F, *v), [ui], False


SHOTS = {'hook': shot_hook, 'field': shot_field, 'rows': shot_rows, 'idea': shot_idea, 'board': shot_board, 'built': shot_built, 'rca': shot_rca,
         'court': shot_court, 'rescue': shot_rescue, 'won': shot_won, 'cta': shot_cta}


# =============== captions ===============
HOT = {'14yearold', 'electronic', 'tv', 'plowing', '1921', 'philo', 'farnsworth', 'row', 'picture', 'line', 'electricity', 'blackboard', 'chemistry',
       'teacher', 'built', 'straight', 'dollar', 'rca', '100000', 'no', 'court', 'first', 'rescue', 'sketch', '1922', 'won', 'pay', 'send', 'friend',
       'drawing'}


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
        disp = disp.replace('...', '').rstrip('.,:?')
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
            if i not in _cap_sprites:
                if len(_cap_sprites) > 6:
                    _cap_sprites.clear()
                _cap_sprites[i] = TextSprite(c['text'], NUNITO, 96, fill=YELLOW if c['hot'] else WHITE, stroke_w=8, max_w=960)
            _cap_sprites[i].draw(O, OUT_W / 2, 1344, scale=0.84 + 0.16 * back(ramp(t, c['s'], c['s'] + 0.1)))
            break


# =============== the flashback's film tone (lighter than Zaxfacts') ===============
_yy, _xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
_r2 = ((_xx - OUT_W / 2) / (OUT_W * 0.62)) ** 2 + ((_yy - OUT_H / 2) / (OUT_H * 0.62)) ** 2
VIGNETTE = (1 - 0.18 * np.clip(_r2, 0, 1.6) ** 1.5)[..., None].astype(np.float32)
del _yy, _xx, _r2
_grng = np.random.default_rng(5)
GRAIN = [cv2.GaussianBlur(_grng.standard_normal((OUT_H, OUT_W)).astype(np.float32), (0, 0), 0.8)[..., None] for _ in range(6)]
SEPIA = np.array([1.06, 0.97, 0.8], np.float32)
WARM = np.array([1.03, 1.0, 0.95], np.float32)


def film(O, t):
    lum = (O * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    O = (O * 0.78 + lum * SEPIA * 0.22) * WARM * VIGNETTE
    O += GRAIN[int(t * FPS) % len(GRAIN)] * 0.011
    return np.clip(O, 0, 1)


# =============== frames ===============
def frame(t):
    name = max((c for c in CUTS if c[1] <= t), key=lambda c: c[1])[0]
    O, ui, old = SHOTS[name](t)
    O = cast.grade(O)
    if old:
        O = film(O, t)
    for f in ui:
        f(O)
    captions(O, t)
    return to_u8(O)


if __name__ == '__main__':   # stills (the full render is handled near the top)
    out = sys.argv[1]
    for t in [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')]:
        Image.fromarray(frame(t)).save(f'{out}_t{t:05.2f}.png')
