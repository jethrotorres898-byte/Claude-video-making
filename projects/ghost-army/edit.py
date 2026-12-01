"""America fooled the Germans with tanks full of air: the Zaxfacts true story of the Ghost Army (1944-1945, 1996,
2022), rendered frame by frame (1080x1920, 30 fps) with Zaxfacts' warm old-film finish.

Every frame is composited from the painted sets and props (art.py: the Normandy countryside by day and by night, the
unit's camp, the war-room map, the countryside from a spotter plane, a radio tent above a German bunker, a veteran's
living room, the Capitol) and the painted cast (lib/cast.py with lib/paintman.py: GIs in M1 helmets, a German soldier
in a plain helmet, two Frenchmen in a beret and a flat cap, the veteran), posed for that instant: a German spotting a
tank that wobbles like a balloon when a GI pokes it, the unit lined up (with paintbrushes), the real army slipping away
on the map while a fake one appears, tanks, trucks and a plane pumped up at night, the decoys from the air, a tank on
a scale (93 lb), a loudspeaker half-track blasting sounds heard 15 miles away, fake radio messages, the two Frenchmen
on bicycles watching four GIs lift a tank, twenty FOOLED stamps, the veteran keeping quiet for fifty years, the gold
medal in 2022 and the share call to action. Shots and captions follow the narration's word timings (words.json from
voice.py, via cues.py).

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
import paintman as pm  # noqa: E402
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
NUNITO, ANTON = (os.path.join(FONTS, f) for f in ('Nunito-Black.ttf', 'Anton-Regular.ttf'))
INK = cast.INK
GI = dict(hat="m1", hat_col="#5f6142", outfit="field", top_col="#77704a", belt="#a8996a", buckle="#b8a060")
GI_BARE = dict(hat="hair", hat_col="#4a3426", outfit="field", top_col="#77704a", belt="#a8996a", buckle="#b8a060")
GERMAN = dict(hat="stahl", hat_col="#5b6058", outfit="field", top_col="#626a5e", collar="#3f4a40", belt="#1f1c1c", buckle="#8c8c88", pockets=4)
GERMAN_BARE = dict(hat="hair", hat_col="#6a5236", outfit="field", top_col="#626a5e", collar="#3f4a40", belt="#1f1c1c", buckle="#8c8c88",
                   pockets=4)
FRENCH1 = dict(hat="beret", hat_col="#262a3a", outfit="work", top_col="#7d8fa8", mustache="brush")
FRENCH2 = dict(hat="flatcap", hat_col="#6e5d45", outfit="vest", top_col="#8a5a3a", tie="#e8e0cc")
VET = dict(hat="hair", hat_col="#dcd8d0", outfit="vest", top_col="#5a6a8a", tie="#7a2a2a", specs=True)
# From art.py
HORIZON, FIELD_GROUND, ROAD_Y = 1180, 1800, 1990
CAMP_GROUND = 1820
MAP_BOX = (90, 330, 1206, 1990)
FAKE_FIELD = (380, 1000, 940, 1480)
SPLIT, TENT_TABLE, BUNKER_TABLE = 1152, 840, 1990
HOME_FLOOR, HOME_SEAT = 2020, 1640
FRAME_AT, CAL_AT = np.array((950.0, 660.0)), np.array((560.0, 720.0))
CAP_GROUND = 2010
TANK_GROUND = 452
NIGHT_TINT = (0.62, 0.68, 0.88)
YELLOW, WHITE, SEPIA_BG = (255, 214, 72), (255, 255, 255), (92, 64, 40)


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


FIELD, NIGHT, CAMP, MAP, AERIAL, RADIO, HOME, CAPITOL = (load16(n + '_bg.png') for n in ('field', 'night', 'camp', 'map', 'aerial', 'radio', 'home',
                                                                                         'capitol'))
HEDGE_FG, RADIO_FG, HOME_FG = load16('hedge_fg.png', True), load16('radio_fg.png', True), load16('home_fg.png', True)
SH, SW = FIELD.shape[:2]
PROP = {n: load16(n + '.png', True) for n in ('tank', 'tank_sag', 'tank_flat', 'tank_top', 'truck', 'plane', 'halftrack', 'compressor', 'radio',
                                              'scale', 'bike', 'binoculars', 'easel', 'palette', 'medal', 'calendar', 'frame', 'folder',
                                              'topsecret')}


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


def scene_point(p, v):
    """Output point -> stage point for camera(F, *v) (no rotation)."""
    cx, cy, z = v
    s = z * OUT_W / SW
    hw, hh = OUT_W / 2 / s, OUT_H / 2 / s
    cx = min(max(cx, hw), SW - hw)
    cy = min(max(cy, hh), SH - hh)
    return np.array(((p[0] - OUT_W / 2) / s + cx, (p[1] - OUT_H / 2) / s + cy))


def tank(F, name, x, ground, s, sx=1.0, sy=1.0, tint=None, opacity=1.0, ang=0.0):
    """A side-on tank prop with the middle of its tracks' bottom at (x, ground)."""
    prop(F, name, (x, ground), s, ang, anchor=(940, 2 * TANK_GROUND), sx=sx, sy=sy, tint=tint, opacity=opacity)


GHOST_TOP = PROP['tank_top'].copy()
GHOST_TOP[..., :3] = GHOST_TOP[..., 3:] * 0.9 + PROP['tank_top'][..., :3] * 0.2


def ghost_top(F, pos, scale, ang, opacity):
    """A fake army's token: a pale, ghostly tank."""
    if scale > 0.02:
        cast.put(F, GHOST_TOP, cast.affine((GHOST_TOP.shape[1] / 2, GHOST_TOP.shape[0] / 2), pos, ang, 0.5 * scale), opacity=opacity)


def wobble(t, t0, amp=0.08, freq=3.0, decay=0.55):
    """The rubbery squash and stretch of a poked decoy: (sx, sy)."""
    if t < t0:
        return 1.0, 1.0
    d = t - t0
    w = amp * math.exp(-d / decay) * math.sin(2 * math.pi * freq * d)
    return 1 + w, 1 - w


def inflate(F, x, ground, s, k, tint=None):
    """The tank decoy being pumped up: flat (k=0), sagging (0.5), full with a little overshoot (1)."""
    if k <= 0:
        tank(F, 'tank_flat', x, ground, s, tint=tint)
    elif k < 0.5:
        u = k / 0.5
        tank(F, 'tank_flat', x, ground, s, tint=tint, opacity=1 - u)
        tank(F, 'tank_sag', x, ground, s, tint=tint, opacity=u)
    elif k < 1:
        u = (k - 0.5) / 0.5
        tank(F, 'tank_sag', x, ground, s, tint=tint, opacity=1 - u)
        tank(F, 'tank', x, ground, s, sy=0.92 + 0.08 * back(u, 2.5), tint=tint, opacity=u)
    else:
        tank(F, 'tank', x, ground, s, tint=tint)


def pop_up(F, name, x, ground, s, k, anchor, tint=None):
    """A decoy blown up from flat: grows upward from the ground with an overshoot."""
    if k <= 0:
        prop(F, name, (x, ground), s, 0, anchor=anchor, sy=0.08, tint=tint)
        return
    prop(F, name, (x, ground), s, 0, anchor=anchor, sx=1.0 + 0.04 * math.sin(math.pi * min(k, 1)), sy=0.08 + 0.92 * back(k, 2.2), tint=tint)


# =============== cast ===============
SPECS = {
    'gi': (300, GI, ['fresh', 'smug', 'focused', 'shock'], 0.45),
    'gi_s': (210, GI, ['fresh', 'smug', 'focused', 'shock'], 0.45),
    'gi_sl': (210, GI, ['fresh', 'smug', 'focused'], -0.45),
    'gi_f': (220, GI, ['fresh', 'smug', 'focused'], 0.3),
    'gi_b': (150, GI, ['fresh', 'smug', 'focused'], -0.2),
    'gi_xs': (150, GI, ['fresh', 'focused'], -0.3),
    'gi_m': (170, GI, ['smug', 'focused'], -0.45),
    'german': (300, GERMAN, ['focused', 'shock', 'stare'], -0.45),
    'german_xs': (80, GERMAN, ['shock'], -0.45),
    'french1': (190, FRENCH1, ['fresh', 'shock', 'stare'], 0.45),
    'french2': (170, FRENCH2, ['fresh', 'shock', 'stare'], 0.45),
    'radioman': (260, GI_BARE, ['focused', 'sly'], 0.45),
    'listener': (260, GERMAN_BARE, ['focused', 'shock'], -0.45),
    'vet': (320, VET, ['smug', 'fresh', 'starry', 'focused'], 0.4),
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


def seated_legs(base, d, floor, dirn=1):
    b = np.asarray(base, float)
    legs = {}
    for side, off in (('l', -0.06), ('r', 0.06)):
        knee = b + (dirn * 0.6 * d + off * d, 0.05 * d)
        legs[side] = (b + (off * d, 0), knee, (knee[0] + dirn * 0.04 * d, floor - 0.07 * d))
    return legs


def leg_to(hip, ankle, d, fwd):
    """A leg from the hip to the ankle, the knee bending forward (fwd: +1 right, -1 left)."""
    knee, end = pm.ik(hip, ankle, 0.78 * d, 0.7 * d, np.array((fwd, -0.4)))
    return (np.asarray(hip, float), knee, end)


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


def neck_of(name, pose):
    return CAST[name].place(pose['base'], pose.get('lean', 0.0))


def head_of(name, pose):
    ch = CAST[name]
    return ch.place(pose['base'], pose.get('lean', 0.0)) + NTH * ch.D


def thick_line(F, pts, width, color, edge=5):
    """A line with an ink outline (a hose, a brush handle, a needle)."""
    ink = cast.Ink()
    ink.line(pts, width + edge)
    ink.draw(F)
    ink.line(pts, width)
    ink.draw(F, color=color)


def headphones(F, head, d, s, tint=None):
    """Headphones over a head facing `s` (+1 right): the band over the top and the cup on the near ear."""
    R = d / 2
    col = np.array((0.22, 0.22, 0.2)) * (np.array(tint) if tint else 1)
    band = [head + (-0.62 * s * R, -0.15 * R), head + (-0.62 * s * R, -0.78 * R), head + (-0.05 * s * R, -1.12 * R),
            head + (0.55 * s * R, -0.86 * R), head + (0.72 * s * R, -0.4 * R)]
    thick_line(F, cast_curve(band), 0.11 * R, tuple(col), edge=4)
    cup = head + (-0.62 * s * R, 0.02 * R)
    ink = cast.Ink()
    ink.line([cup + (0, -0.2 * R), cup + (0, 0.2 * R)], 0.42 * R)
    ink.draw(F)
    ink.line([cup + (0, -0.2 * R), cup + (0, 0.2 * R)], 0.32 * R)
    ink.draw(F, color=tuple(col * 1.3))


def cast_curve(pts, n=8):
    """A smooth curve through the points (Catmull-Rom)."""
    pts = [np.asarray(p, float) for p in pts]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for u in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    out.append(pts[-1])
    return np.array(out)


# =============== text, bubbles, stamps ===============
def rgba_img(im):
    a = np.asarray(im).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def put_rgba(O, rgba, pos, scale=1.0, ang=0.0, opacity=1.0):
    if abs(scale) < 0.02 or opacity <= 0:
        return
    h, w = rgba.shape[:2]
    cast.put(O, rgba, cast.affine((w / 2, h / 2), pos, ang, scale), opacity=opacity)


def speech(text, size=86, tail=-1):
    """A speech bubble (one or more lines): white, ink outline, tail toward the speaker (-1: bottom left, +1: right)."""
    f = ImageFont.truetype(NUNITO, size)
    lines = text.split('\n')
    tw = max(int(f.getlength(ln)) for ln in lines)
    lh = int(size * 1.22)
    w, h = tw + 110, lh * len(lines) + 96
    im = Image.new('RGBA', (w, h + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tx = w * (0.28 if tail < 0 else 0.72)
    d.polygon([(tx - 26, h - 14), (tx + 26, h - 14), (tx - 50 * tail * -1, h + 50)], fill=(255, 255, 255, 255), outline=(30, 22, 17, 255))
    d.rounded_rectangle((8, 8, w - 8, h - 8), radius=48, fill=(255, 255, 255, 255), outline=(30, 22, 17, 255), width=7)
    d.polygon([(tx - 20, h - 18), (tx + 20, h - 18), (tx - 44 * tail * -1, h + 40)], fill=(255, 255, 255, 255))
    for k, ln in enumerate(lines):
        d.text((w / 2, 48 + lh * (k + 0.5)), ln, font=f, fill=(30, 22, 17, 255), anchor="mm")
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


def spark(F, pts, t, **kw):
    sparkle(F, [(int(round(x)), int(round(y))) for x, y in pts], t, **kw)


UI = {
    'ww2': TextSprite.pill("WORLD WAR 2  •  1944", NUNITO, 50, bg=SEPIA_BG),
    'n1100': TextSprite("1,100 SOLDIERS", ANTON, 120, fill=YELLOW, stroke_w=10),
    'ghost': TextSprite("THE GHOST ARMY", ANTON, 150, fill=(240, 244, 255), stroke=(36, 44, 74), stroke_w=11),
    'real': TextSprite.pill("REAL ARMY", NUNITO, 46, bg=(44, 84, 160)),
    'fake': TextSprite.pill("FAKE ARMY", NUNITO, 46, bg=(120, 120, 130)),
    'n93': TextSprite("93 LB", ANTON, 170, fill=YELLOW, stroke_w=12),
    'n15': TextSprite.pill("15 MILES", NUNITO, 52, bg=SEPIA_BG),
    'rumble': TextSprite("RUMBLE", ANTON, 110, fill=(255, 236, 190), stroke_w=9),
    'clank': TextSprite("CLANK!", ANTON, 100, fill=(255, 236, 190), stroke_w=9),
    'hup': TextSprite("HUP! HUP!", ANTON, 96, fill=(255, 236, 190), stroke_w=9),
    'boing': TextSprite("BOING!", ANTON, 90, fill=(255, 236, 190), stroke_w=8),
    'msg': speech("TANKS ARRIVING\nAT DAWN!", 58, tail=-1),
    'tanksq': speech("TANKS?!", 70, tail=1),
    'strong': speech("The Americans\nare very strong.", 58, tail=1),
    'fooled': stamp("FOOLED!", 70, seed=9),
    'n50': TextSprite("50+ YEARS", ANTON, 130, fill=YELLOW, stroke_w=11),
    'y2022': TextSprite.pill("2022", NUNITO, 56, bg=SEPIA_BG),
    'share': share_bubble(),
    'excl': TextSprite("!", ANTON, 120, fill=(255, 90, 60), stroke_w=9),
}
_COUNT = {}


def count_sprite(n):
    if n not in _COUNT:
        _COUNT[n] = TextSprite(f"{n}+" if n >= 20 else str(n), ANTON, 230, fill=YELLOW, stroke_w=13)
    return _COUNT[n]


# =============== shots ===============
GERMAN_AT = (1110.0, 2120.0)   # behind the hedge


def peeking_german(F, t, face, duck=0.0, binoculars=True):
    """The German soldier behind the hedge, binoculars up (or lowered), ducking down by `duck` (0-1)."""
    g = CAST['german']
    d = g.D
    x, floor = GERMAN_AT
    pose = stand('german', x, floor + 520 * duck, t, face, None, 0.3)
    head = head_of('german', pose)
    neck = neck_of('german', pose)
    if binoculars:
        bpos = head + (-0.4 * d, 0.03 * d)
        pose['arms'] = {'l': dict(to=bpos + (-0.08 * d, 0.16 * d), bend=(-0.3, 1), hand="fist", side=1, front=True),
                        'r': dict(to=bpos + (0.16 * d, 0.2 * d), bend=(0.3, 1), hand="fist", side=-1, front=True)}
    g.draw(F, pose)
    if binoculars:
        prop(F, 'binoculars', head + (-0.4 * d, 0.03 * d), 0.62, -4, sx=-1)
    over(F, HEDGE_FG)
    return head, neck


def poking_gi(F, t, x, floor, poke_at, target, face='smug', name='gi_s'):
    """A GI beside the tank who reaches out and pokes it with a finger at `poke_at`."""
    ch = CAST[name]
    d = ch.D
    pose = stand(name, x, floor, t, face, None, 0.8)
    neck = neck_of(name, pose)
    k = ease(ramp(t, poke_at - 0.25, poke_at)) * (1 - ease(ramp(t, poke_at + 0.35, poke_at + 0.7)))
    if k > 0:
        rest = neck + (0.4 * d, 0.95 * d)
        hand = rest + (np.asarray(target) - rest) * k
        pose['arms'] = {'l': hanging(neck, d)['l'], 'r': dict(to=hand, bend=(0.4, 1), hand="point", ang=-0.1, side=-1, front=True)}
    ch.draw(F, pose)
    return head_of(name, pose)


def shot_hook(t):
    F = FIELD.copy()
    sx, sy = wobble(t, T['full'] + 0.12)
    tank(F, 'tank', 600, 1640, 1.1, sx=sx, sy=sy)
    poking_gi(F, t, 150, 1760, T['full'] + 0.05, (250, 1440), face='smug' if t >= T['air'] else 'focused')
    ducking = ease(ramp(t, T['tanks0'] + 0.35, T['tanks0'] + 0.65))
    face = 'shock' if t >= T['germans'] - 0.05 else 'focused'
    peeking_german(F, t, face, ducking, binoculars=t < T['germans'] - 0.05)
    if T['germans'] - 0.05 <= t < T['tanks0'] + 0.6:   # sweat flying as he stares
        spark(F, [(960, 1080), (1240, 1060)], t, size=22, k=0.8, seed=3)
    v = keys(t, [(0.0, (560.0, 1420.0, 1.15)), (T['germans'] - 0.35, (600.0, 1420.0, 1.15)), (T['germans'], (880.0, 1380.0, 1.3)),
                 (T['tanks0'] + 0.65, (880.0, 1380.0, 1.3)), (T['full'] - 0.25, (520.0, 1430.0, 1.2)), (START['unit'], (500.0, 1440.0, 1.24))])

    def ui(O):
        k = back(ramp(t, T['ww2'] - 0.1, T['ww2'] + 0.15)) * (1 - ramp(t, T['germans'] - 0.4, T['germans'] - 0.1))
        if k > 0:
            UI['ww2'].draw(O, 540, 230, scale=k)
        if t >= T['full'] + 0.1:
            k = back(ramp(t, T['full'] + 0.1, T['full'] + 0.3)) * (1 - ramp(t, T['air_e'], T['air_e'] + 0.25))
            if k > 0:
                p = view_point((330, 1300), v)
                UI['boing'].draw(O, p[0], p[1], scale=k, rot=-8)
    return camera(F, *v), [ui]


def shot_unit(t):
    t0 = START['unit']
    F = CAMP.copy()
    face_b = 'smug' if t >= T['ghost'] else 'focused'
    for i in range(6):   # the back row
        x = 150 + 199 * i
        CAST['gi_b'].draw(F, stand('gi_b', x, 1600, t, face_b, None, 0.5 * i, blink=blinking(t, [t0 + 1.1 + 0.37 * i])))
    # The easel with a tank being painted
    ex, efloor, es = 1140.0, 1960.0, 0.74
    prop(F, 'easel', (ex, efloor), es, anchor=(520, 1980))
    cc = np.array((ex, efloor - 545 * es))
    paint_k = ramp(t, t0, T['artists'] + 0.5)
    tank(F, 'tank', cc[0], cc[1] + 60 * es, 0.25, opacity=min(1.0, 0.35 + paint_k))
    front = [(180.0, 'focused'), (420.0, 'focused'), (660.0, 'focused'), (900.0, 'focused')]
    artists = ease(ramp(t, T['lots'] - 0.1, T['artists'] + 0.1))
    for i, (x, f) in enumerate(front):
        face = 'fresh' if t >= T['artists'] - 0.1 else ('smug' if t >= T['ghost'] else f)
        ch = CAST['gi_f']
        d = ch.D
        pose = stand('gi_f', x, 1960, t, face, None, 0.7 * i, blink=blinking(t, [t0 + 2.3 + 0.5 * i]))
        neck = neck_of('gi_f', pose)
        hand = None
        if artists > 0:   # a paintbrush up, and a palette for the second one
            rest = neck + (0.4 * d, 0.95 * d)
            hand = rest + (neck + (0.48 * d, -0.1 * d) - rest) * artists
            arms = hanging(neck, d)
            arms['r'] = dict(to=hand, bend=(1, 0.3), hand="hold", ang=-1.2, side=-1, front=True)
            if i == 1:
                arms['l'] = dict(to=neck + (-0.36 * d, 0.55 * d), bend=(-1, 0.4), hand="flat", ang=math.radians(-150), side=1, front=True)
            pose['arms'] = arms
        ch.draw(F, pose)
        if hand is not None:
            tip = hand + (0.16 * d, -0.42 * d)
            thick_line(F, [hand + (-0.04 * d, 0.1 * d), tip], 7, (0.62, 0.42, 0.24), edge=4)
            thick_line(F, [tip, tip + (0.03 * d, -0.08 * d)], 11, [(0.42, 0.42, 0.24), (0.95, 0.95, 0.9), (0.55, 0.36, 0.2), (0.36, 0.52, 0.26)][i],
                       edge=4)
            if i == 1:
                prop(F, 'palette', neck + (-0.44 * d, 0.5 * d), 0.5 * artists, -10)
    v = keys(t, [(t0, (648.0, 1500.0, 1.08)), (T['called'], (648.0, 1450.0, 1.0)), (T['lots'] - 0.1, (648.0, 1450.0, 1.0)),
                 (T['artists'] + 0.4, (900.0, 1600.0, 1.28)), (START['job'], (920.0, 1600.0, 1.32))])

    def ui(O):
        if T['secret1'] - 0.05 <= t < T['n1100']:
            k = ramp(t, T['secret1'] - 0.05, T['secret1'] + 0.06)
            put_rgba(O, PROP['topsecret'], (540, 520), 0.5 * (1.5 - 0.5 * k), -8, opacity=k * (1 - ramp(t, T['n1100'] - 0.3, T['n1100'])))
        if T['n1100'] - 0.1 <= t < T['called'] + 0.2:
            k = back(ramp(t, T['n1100'] - 0.1, T['n1100'] + 0.15)) * (1 - ramp(t, T['called'] - 0.1, T['called'] + 0.2))
            UI['n1100'].draw(O, 540, 330, scale=k)
        if T['ghost'] - 0.25 <= t < T['lots'] + 0.1:
            k = ramp(t, T['ghost'] - 0.25, T['ghost'] + 0.35) * (1 - ramp(t, T['lots'] - 0.2, T['lots'] + 0.1))
            UI['ghost'].draw(O, 540 + 10 * math.sin(2 * math.pi * 0.7 * t), 440 + 14 * math.sin(2 * math.pi * 0.45 * t), scale=0.85 + 0.15 * k,
                             opacity=k * (0.82 + 0.18 * math.sin(2 * math.pi * 1.3 * t)), rot=2 * math.sin(2 * math.pi * 0.5 * t))
    return camera(F, *v), [ui]


REAL_TOKENS = [(300, 760), (400, 720), (350, 850), (460, 820), (250, 880)]
FAKE_TOKENS = [(800 + 120 * (i % 3) + 20 * (i // 3), 1320 + 130 * (i // 3)) for i in range(9)]


def shot_job(t):
    t0 = START['job']
    F = MAP.copy()
    away = ease(ramp(t, T['somewhere'] - 0.1, T['wasnt'] + 0.3))
    if away > 0:   # the dashed trail of the real army slipping away north
        trail = cast_curve([(360, 800), (440, 700), (570, 640)])
        n = int(len(trail) * away)
        for k in range(0, n - 1, 3):
            thick_line(F, [trail[k], trail[min(k + 1, n - 1)]], 8, (0.2, 0.32, 0.62), edge=3)
    for i, (x, y) in enumerate(REAL_TOKENS):
        k = back(ramp(t, T['job'] + 0.08 * i, T['job'] + 0.08 * i + 0.25))
        if k > 0:
            p = np.array((x, y), float) + np.array((210.0, -160.0)) * away
            prop(F, 'tank_top', p, 0.17 * k, -8 + 4 * i, tint=(0.75, 0.85, 1.25))
    for i, (x, y) in enumerate(FAKE_TOKENS):
        k = back(ramp(t, T['huge'] - 0.1 + 0.06 * i, T['huge'] + 0.15 + 0.06 * i))
        if k > 0:
            ghost_top(F, (x, y), 0.17 * k, 10 - 3 * i, 0.85)
    if t >= T['enemy2'] - 0.2:   # the enemy, looking at the fake army
        k = back(ramp(t, T['enemy2'] - 0.2, T['enemy2'] + 0.1))
        gh = np.array((1060.0, 1840.0))
        look = ease(ramp(t, T['enemy2'], T['huge'] + 0.4))
        for u in np.linspace(0, look, 12):
            p = gh + (np.array((920.0, 1450.0)) - gh) * u
            cv2.circle(F, (int(p[0]), int(p[1])), 7, (0.95, 0.3, 0.2), -1, cv2.LINE_AA)
        g = CAST['german']
        cast.put(F, g.heads['shock' if t >= T['wasnt'] else 'focused'], cast.affine(g.head_anchor, gh, -10, 0.55 * k))
    v = keys(t, [(t0, (648.0, 1160.0, 1.02)), (START['pump'], (648.0, 1160.0, 1.08))])

    def ui(O):
        if t >= T['job']:
            k = back(ramp(t, T['job'], T['job'] + 0.25))
            p = view_point(np.array((360.0, 640.0)) + np.array((210.0, -160.0)) * away, v)
            UI['real'].draw(O, p[0], p[1], scale=k)
        if t >= T['huge']:
            k = back(ramp(t, T['huge'], T['huge'] + 0.25))
            p = view_point((920, 1210), v)
            UI['fake'].draw(O, p[0], p[1], scale=k)
        if t >= T['wasnt']:
            k = back(ramp(t, T['wasnt'], T['wasnt'] + 0.2))
            p = view_point((1130, 1700), v)
            UI['excl'].draw(O, p[0], p[1], scale=k, rot=8)
    return camera(F, *v), [ui]


def shot_pump(t):
    t0 = START['pump']
    F = NIGHT.copy()
    pop_up(F, 'truck', 300, 1560, 0.72, ramp(t, T['trucks'] - 0.15, T['trucks'] + 0.45), (840, 888), NIGHT_TINT)
    pop_up(F, 'plane', 1060, 1420, 0.6, ramp(t, T['airplanes'] - 0.15, T['airplanes'] + 0.45), (900, 784), NIGHT_TINT)
    prop(F, 'compressor', (130, 1830), 0.85, anchor=(380, 584), tint=NIGHT_TINT)
    hose = cast_curve([(280, 1736), (330, 1800), (400, 1770), (440, 1700)])
    thick_line(F, hose, 12, tuple(np.array((0.18, 0.18, 0.17)) * NIGHT_TINT), edge=4)
    k = ramp(t, T['pumped'] - 0.15, T['tanks3'] + 0.35)
    shake = 4 * math.sin(2 * math.pi * 9 * t) * (0 < k < 1)
    inflate(F, 830 + shake, 1790, 1.0, k, NIGHT_TINT)
    gi = CAST['gi_sl']
    d = gi.D
    face = 'fresh' if t >= T['airplanes'] + 0.2 else ('smug' if t >= T['tanks3'] + 0.4 else 'focused')
    pose = stand('gi_sl', 400, 1860, t, face, None, 0.4, blink=blinking(t, [t0 + 1.0]))
    neck = neck_of('gi_sl', pose)
    pose['arms'] = {'l': dict(to=np.array((250.0, 1660.0 + 6 * math.sin(2 * math.pi * 2 * t))), bend=(-0.5, 1), hand="flat", ang=math.radians(-150),
                              side=1, front=True), 'r': hanging(neck, d)['r']}
    if t >= T['airplanes'] + 0.2:   # thumbs up
        pose['arms']['r'] = dict(to=neck + (0.45 * d, -0.2 * d), bend=(1, 0.3), hand="fist", ang=-1.6, side=-1, front=True)
    gi.draw(F, pose, tint=NIGHT_TINT)
    if 0 < k < 1:   # air hissing in
        spark(F, [(420, 1690), (460, 1640)], t, size=16, k=0.7, seed=5)
    v = keys(t, [(t0, (648.0, 1500.0, 1.1)), (START['sky'], (660.0, 1480.0, 1.15))])
    return camera(F, *v), []


SKY_TANKS = [(480 + 170 * (i % 3), 1130 + 230 * (i // 3)) for i in range(6)]


def shot_sky(t):
    t0 = START['sky']
    F = AERIAL.copy()
    for i, (x, y) in enumerate(SKY_TANKS):
        prop(F, 'tank_top', (x + 16, y + 20), 0.42, -24, tint=(0, 0, 0), opacity=0.35)
        prop(F, 'tank_top', (x, y), 0.42, -24)
    v = keys(t, [(t0, (660.0, 1240.0, 1.05)), (START['scale'], (660.0, 1240.0, 1.28))])

    def ui(O):   # a spotter's viewfinder, and the shutter's flash on "real"
        col = (0.96, 0.96, 0.92)
        for (x, y, dx, dy) in ((90, 260, 1, 1), (990, 260, -1, 1), (90, 1660, 1, -1), (990, 1660, -1, -1)):
            cv2.line(O, (x, y), (x + 90 * dx, y), col, 7, cv2.LINE_AA)
            cv2.line(O, (x, y), (x, y + 90 * dy), col, 7, cv2.LINE_AA)
        cv2.line(O, (510, 960), (570, 960), col, 4, cv2.LINE_AA)
        cv2.line(O, (540, 930), (540, 990), col, 4, cv2.LINE_AA)
        cv2.circle(O, (540, 960), 70, col, 3, cv2.LINE_AA)
        if T['real'] <= t < T['real'] + 0.35:
            O[:] = O + (1 - O) * (0.85 * (1 - ramp(t, T['real'], T['real'] + 0.35)))
    return camera(F, *v), [ui]


SCALE_X, SCALE_GROUND = 560.0, 1900.0
DIAL = np.array((SCALE_X, SCALE_GROUND - 764.0))


def shot_scale(t):
    t0 = START['scale']
    F = CAMP.copy()
    prop(F, 'scale', (SCALE_X, SCALE_GROUND), 1.0, anchor=(760, 1988))
    land = T['tank4'] + 0.12
    drop = ease(ramp(t, t0 + 0.1, land))
    ground = 1380 + (SCALE_GROUND - 114 - 1380) * drop
    sx, sy = wobble(t, land, amp=0.1, freq=3.2, decay=0.4)
    tank(F, 'tank', SCALE_X, ground, 0.6, sx=sx, sy=sy)
    # The needle: 0-300 lb over three quarters of a turn, swinging to 93 when the tank lands
    val = 93 * back(ramp(t, land, land + 0.5), 1.4) + 6 * math.exp(-max(0.0, t - land - 0.5) / 0.3) * math.sin(14 * max(0.0, t - land - 0.5)) * (t > land + 0.5)
    a = math.radians(135 + 270 * val / 300)
    tip = DIAL + 140 * np.array((math.cos(a), math.sin(a)))
    thick_line(F, [DIAL - 20 * np.array((math.cos(a), math.sin(a))), tip], 8, (0.78, 0.14, 0.1), edge=3)
    cv2.circle(F, (int(DIAL[0]), int(DIAL[1])), 14, (0.15, 0.12, 0.1), -1, cv2.LINE_AA)
    gi = CAST['gi']
    d = gi.D
    pose = stand('gi', 980, 1930, t, 'smug' if t >= T['n93'] else 'focused', None, 0.2, blink=blinking(t, [t0 + 0.6]))
    if t >= T['n93']:   # a proud thumbs up
        neck = neck_of('gi', pose)
        pose['arms'] = {'l': dict(to=neck + (-0.5 * d, -0.15 * d), bend=(-1, 0.3), hand="fist", ang=-1.6, side=1, front=True), 'r': hanging(neck, d)['r']}
    gi.draw(F, pose)
    v = keys(t, [(t0, (648.0, 1152.0, 1.0)), (land, (600.0, 1110.0, 1.05)), (T['n93'] - 0.2, (560.0, 1060.0, 1.12)), (START['speakers'], (560.0, 1060.0, 1.16))])

    def ui(O):
        if t >= T['n93'] - 0.05:
            k = back(ramp(t, T['n93'] - 0.05, T['n93'] + 0.2))
            UI['n93'].draw(O, 540, 560, scale=k, rot=-4)
    return camera(F, *v), [ui]


SPEAKER = np.array((520.0 - 470 + 300, 1820.0 - 582 + 124))
FAR_GERMAN = (1130.0, 1176.0)


def shot_speakers(t):
    t0 = START['speakers']
    F = NIGHT.copy()
    g = CAST['german_xs']
    pose = stand('german_xs', FAR_GERMAN[0], FAR_GERMAN[1], t, 'shock', None, 0.0)
    ear = head_of('german_xs', pose) + (0.3 * g.D, 0.0)
    neck = neck_of('german_xs', pose)
    pose['arms'] = {'l': hanging(neck, g.D)['l'], 'r': dict(to=ear + (0.1 * g.D, 0.1 * g.D), bend=(1, 0.3), hand="open", side=-1, front=True)}
    g.draw(F, pose, tint=NIGHT_TINT)
    prop(F, 'halftrack', (520, 1820), 1.0, anchor=(940, 1164), tint=NIGHT_TINT)
    gi = CAST['gi_sl']
    d = gi.D
    covered = t >= T['blasted'] + 0.15
    pose = stand('gi_sl', 900, 1860, t, 'shock' if covered else 'focused', None, 0.6)
    if covered:   # hands over his ears
        hd = head_of('gi_sl', pose)
        pose['arms'] = {'l': dict(to=hd + (-0.5 * d, 0.1 * d), bend=(-1, 0.6), hand="flat", ang=math.radians(-80), side=1, front=True),
                        'r': dict(to=hd + (0.5 * d, 0.1 * d), bend=(1, 0.6), hand="flat", ang=math.radians(-100), side=-1, front=True)}
    gi.draw(F, pose, tint=NIGHT_TINT)
    if t >= T['blasted'] - 0.05:   # sound waves rolling out of the speaker
        m = np.zeros(F.shape[:2], np.float32)
        tk = T['blasted'] - 0.05
        while tk <= t and tk < T['away'] + 0.6:
            r = (t - tk) * 620
            if 20 < r < 1500:
                cv2.ellipse(m, (int(SPEAKER[0]), int(SPEAKER[1])), (int(r), int(r)), 0, -50, 50, max(0.0, 0.85 * (1 - r / 1500)), 12, cv2.LINE_AA)
            tk += 0.3
        m = cv2.GaussianBlur(m, (0, 0), 2.0)[..., None]
        F[:] = F * (1 - m) + np.array((0.86, 0.95, 1.0), np.float32) * m
    if t >= T['n15'] - 0.35:   # the dotted path of the sound to the far-off German
        u_max = ease(ramp(t, T['n15'] - 0.35, T['n15'] + 0.35))
        p0, p2 = SPEAKER + (80, -30), ear + (-10, 0)
        p1 = (p0 + p2) / 2 + (0, -420)
        for u in np.linspace(0, u_max, int(28 * u_max) + 1):
            p = (1 - u) ** 2 * p0 + 2 * u * (1 - u) * p1 + u ** 2 * p2
            cv2.circle(F, (int(p[0]), int(p[1])), 7, (0.98, 0.9, 0.5), -1, cv2.LINE_AA)
    v = keys(t, [(t0, (520.0, 1450.0, 1.25)), (T['hear'] - 0.1, (560.0, 1420.0, 1.2)), (T['n15'], (648.0, 1152.0, 1.0)),
                 (START['radio'], (648.0, 1152.0, 1.0))])

    def ui(O):
        for key, at, pos, rot in (('rumble', T['tanks5'], (760, 1130), -6), ('clank', T['tanks5'] + 0.35, (880, 1290), 7),
                                  ('hup', T['soldiers5'], (820, 1500), -4)):
            if at <= t < at + 1.5:
                k = back(ramp(t, at, at + 0.2)) * (1 - ramp(t, at + 1.2, at + 1.5))
                p = view_point(pos, v)
                UI[key].draw(O, p[0], p[1], scale=k * (1 + 0.04 * math.sin(2 * math.pi * 8 * t)), rot=rot)
        if t >= T['n15']:
            k = back(ramp(t, T['n15'], T['n15'] + 0.25))
            p = view_point((SPEAKER + (80, -30) + np.array(FAR_GERMAN) + (0, -150)) / 2 + (0, -330), v)
            UI['n15'].draw(O, p[0], p[1], scale=k)
    return camera(F, *v), [ui]


RADIO_TOP = np.array((960.0, TENT_TABLE - 128))
RADIO_BOT = np.array((330.0, BUNKER_TABLE - 128))


def radio_waves(F, at, t, t_start, t_end, col=(0.95, 0.92, 0.6)):
    m = np.zeros(F.shape[:2], np.float32)
    tk = t_start
    while tk <= min(t, t_end):
        r = (t - tk) * 260
        if 10 < r < 300:
            cv2.circle(m, (int(at[0]), int(at[1])), int(r), max(0.0, 0.9 * (1 - r / 300)), 6, cv2.LINE_AA)
        tk += 0.28
    m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]
    F[:] = F * (1 - m) + np.array(col, np.float32) * m


def shot_radio(t):
    t0 = START['radio']
    F = RADIO.copy()
    # The radio sets and their whip antennas
    prop(F, 'radio', RADIO_TOP, 0.75)
    prop(F, 'radio', RADIO_BOT, 0.75)
    ant_top, ant_bot = RADIO_TOP + (130, -500), RADIO_BOT + (-120, -420)
    thick_line(F, [RADIO_TOP + (130, -100), ant_top], 5, (0.3, 0.3, 0.28), edge=3)
    thick_line(F, [RADIO_BOT + (-120, -100), ant_bot], 5, (0.3, 0.3, 0.28), edge=3)
    if t >= T['sent'] - 0.1:
        radio_waves(F, ant_top, t, T['sent'] - 0.1, T['overhear'] + 0.8)
        radio_waves(F, ant_bot, t, T['sent'] + 0.3, T['overhear'] + 1.2, col=(0.8, 0.95, 0.85))
    # The radio operator in the tent (top), with headphones and a microphone
    rm = CAST['radioman']
    d = rm.D
    base = np.array((560.0, TENT_TABLE + 0.35 * d))
    neck = rm.place(base)
    head = neck + NTH * d
    mic = head + (0.5 * d, 0.32 * d)
    rpose = dict(base=base, breath=breath(t), face='sly' if t >= T['fake'] - 0.1 else 'focused', toe=1,
                 blink=blinking(t, [t0 + 0.9]),
                 arms={'l': dict(to=mic + (-0.02 * d, 0.1 * d), bend=(-0.2, 1), hand="hold", ang=-1.3, side=1, front=True),
                       'r': dict(to=RADIO_TOP + (-60, 20 + 6 * math.sin(2 * math.pi * 1.5 * t)), bend=(0.3, 1), hand="flat", ang=-0.3, side=-1)})
    # The German listening in the bunker (bottom), writing it down
    ls = CAST['listener']
    dl = ls.D
    lbase = np.array((800.0, BUNKER_TABLE + 0.35 * dl))
    lneck = ls.place(lbase)
    lhead = lneck + NTH * dl
    pen = np.array((640.0 + 30 * math.sin(2 * math.pi * 2.2 * t), BUNKER_TABLE - 10.0))
    lpose = dict(base=lbase, breath=breath(t, 1.0), face='shock' if t >= T['overhear'] else 'focused', toe=-1, blink=blinking(t, [t0 + 1.7]),
                 arms={'l': dict(to=pen, bend=(-0.3, 1), hand="hold", ang=-2.0, side=1, front=True),
                       'r': dict(to=lneck + (0.3 * dl, 0.75 * dl), bend=(0.3, 1), hand="flat", ang=-0.2, side=-1)})
    rm.draw(F, rpose, phase='back')
    ls.draw(F, lpose, phase='back')
    over(F, RADIO_FG)
    cv2.rectangle(F, (560, BUNKER_TABLE - 30), (720, BUNKER_TABLE - 6), (0.95, 0.93, 0.86), -1, cv2.LINE_AA)   # his notepad
    rm.draw(F, dict(rpose, desk_y=TENT_TABLE + 4), phase='front')
    ls.draw(F, dict(lpose, desk_y=BUNKER_TABLE + 4), phase='front')
    headphones(F, head, d, 1)
    headphones(F, lhead, dl, -1)
    thick_line(F, [mic + (0, -16), mic + (0, 16)], 26, (0.16, 0.16, 0.15), edge=4)   # the microphone
    thick_line(F, cast_curve([mic + (0, 20), mic + (60, 180), RADIO_TOP + (-120, 40)]), 4, (0.12, 0.12, 0.12), edge=2)
    thick_line(F, [pen, pen + (24, -60)], 6, (0.85, 0.7, 0.3), edge=3)
    v = keys(t, [(t0, (648.0, 1152.0, 1.0)), (START['bikes'], (648.0, 1152.0, 1.0))])

    def ui(O):
        if t >= T['fake'] - 0.1:
            k = back(ramp(t, T['fake'] - 0.1, T['fake'] + 0.15))
            p = view_point(head + (350, -300), v)
            put_rgba(O, UI['msg'], p, scale=k, ang=-3)
        if t >= T['overhear']:
            k = back(ramp(t, T['overhear'], T['overhear'] + 0.2))
            p = view_point(lhead + (-420, -260), v)
            put_rgba(O, UI['tanksq'], p, scale=k, ang=4)
    return camera(F, *v), [ui]


BIKE_ANCHOR = (260.0, 328.0)          # the bike prop's design point placed at the contact with the road
SADDLE, BB, GRIP = (210.0, 100.0), (250.0, 240.0), (330.0, 72.0)
LIFTERS = [800.0, 935.0, 1070.0, 1205.0]
LIFT_FLOOR = 1890.0


def bike_pt(p, x0, ground, s):
    return np.array((x0 + (p[0] - BIKE_ANCHOR[0]) * s, ground - (BIKE_ANCHOR[1] - p[1]) * s))


def rider(F, name, x0, ground, s, t, face, stopped):
    """A Frenchman on his bicycle (facing right): pedalling while it rolls, feet down once it stops."""
    ch = CAST[name]
    d = ch.D
    hip = bike_pt(SADDLE, x0, ground, s) + (0, -0.03 * d)
    base = hip
    neck = ch.place(base)
    bb = bike_pt(BB, x0, ground, s)
    th = x0 / 30.0
    legs = {}
    for side, sign in (('l', -1), ('r', 1)):
        h = base + (sign * 0.05 * d, 0)
        if stopped:
            ank = np.array((base[0] + sign * 0.16 * d + 0.08 * d, ground - 0.07 * d))
        else:
            ank = bb + sign * 34 * s * np.array((math.cos(th), math.sin(th)))
        legs[side] = leg_to(h, ank, d, 1)
    grip = bike_pt(GRIP, x0, ground, s)
    pose = dict(base=base, breath=breath(t, x0), face=face, legs=legs, toe=1, lean=6,
                arms={'l': dict(to=grip + (-0.06 * d, 0.03 * d), bend=(0.2, 1), hand="fist", side=1),
                      'r': dict(to=grip, bend=(0.3, 1), hand="fist", side=-1, front=True)})
    ch.draw(F, pose)
    prop(F, 'bike', (x0, ground), s, anchor=(520, 656))
    return head_of(name, pose)


def shot_bikes(t):
    t0 = START['bikes']
    F = FIELD.copy()
    # The four GIs and the tank (on the meadow, behind the road)
    lift = ease(ramp(t, T['lift'] - 0.1, T['lift'] + 0.6))
    tk_s = 0.7
    tk_h = (TANK_GROUND - 70) * tk_s
    bottom = 1905 + (LIFT_FLOOR - 3.62 * 150 - 1905) * lift
    for i, x in enumerate(LIFTERS):
        ch = CAST['gi_xs']
        d = ch.D
        pose = stand('gi_xs', x, LIFT_FLOOR, t, 'fresh' if t >= T['lift'] else 'focused', None, 0.6 * i, blink=blinking(t, [t0 + 0.8 + 0.4 * i]))
        neck = neck_of('gi_xs', pose)
        hy = (bottom - tk_h + 24) + ((bottom + 6) - (bottom - tk_h + 24)) * lift
        pose['arms'] = {'l': dict(to=np.array((x - 0.24 * d, hy)), bend=(-1, -0.2), hand="flat", ang=math.radians(-90), side=1, front=True),
                        'r': dict(to=np.array((x + 0.24 * d, hy)), bend=(1, -0.2), hand="flat", ang=math.radians(-90), side=-1, front=True)}
        ch.draw(F, pose)
    tank(F, 'tank', 1000, bottom, tk_s)
    if lift >= 1:
        spark(F, [(760, bottom - 280), (1240, bottom - 300)], t, size=24, k=0.8, seed=12)
    # The fifth GI, who answers the Frenchmen
    gm = CAST['gi_m']
    gpose = stand('gi_m', 650, LIFT_FLOOR, t, 'smug' if t >= T['so7'] else 'focused', None, 1.4)
    if t >= T['told'] - 0.1:   # a casual wave of the hand
        gneck = neck_of('gi_m', gpose)
        gpose['arms'] = {'l': dict(to=gneck + (-0.5 * gm.D, 0.2 * gm.D + 0.05 * gm.D * math.sin(2 * math.pi * 1.5 * t)), bend=(-1, 0.4), hand="open",
                                   ang=-2.6, side=1, front=True), 'r': hanging(gneck, gm.D)['r']}
    gm.draw(F, gpose)
    ghead = head_of('gi_m', gpose)
    # The two Frenchmen ride in and stop
    k = ease_out(ramp(t, t0, T['saw'] - 0.2))
    stopped = t >= T['saw'] - 0.2
    face = 'stare' if t >= T['strong'] + 0.1 else ('shock' if t >= T['saw'] - 0.1 else 'fresh')
    rider(F, 'french2', 560 - 760 * (1 - k), 1972, 0.95, t, face, stopped)
    rider(F, 'french1', 270 - 760 * (1 - k), 2052, 1.05, t, face, stopped)
    v = keys(t, [(t0, (420.0, 1650.0, 1.3)), (T['saw'] - 0.2, (420.0, 1650.0, 1.3)), (T['four'] + 0.25, (980.0, 1560.0, 1.25)),
                 (T['whole'] + 0.4, (980.0, 1560.0, 1.25)), (T['so7'], (700.0, 1600.0, 1.05)), (START['tricks'], (700.0, 1600.0, 1.03))])

    def ui(O):
        if t >= T['americans'] - 0.3:
            kk = back(ramp(t, T['americans'] - 0.3, T['americans'] - 0.05))
            p = view_point(ghead + (-230, -330), v)
            put_rgba(O, UI['strong'], p, scale=kk, ang=-3)
    return camera(F, *v), [ui]


FOOLED_AT = [(int(220 + (i * 397) % 860), int(700 + (i * 613) % 1100)) for i in range(20)]


def shot_tricks(t):
    t0 = START['tricks']
    F = MAP.copy()
    for i, (x, y) in enumerate(FAKE_TOKENS[:6]):
        ghost_top(F, (x - 420, y - 300), 0.15, 10 - 3 * i, 0.6)
    s0, s1 = T['pulled'], T['tricks'] + 0.6
    n = 0 if t < s0 else min(20, 1 + int(19 * (t - s0) / (s1 - s0)))
    crowd = ease_out(ramp(t, T['saving'] - 0.2, T['saving'] + 0.4))
    v = keys(t, [(t0, (648.0, 1160.0, 1.02)), (T['credited'], (648.0, 1160.0, 1.02)), (START['secret'], (648.0, 1180.0, 1.06))])
    if crowd > 0:   # the soldiers who made it home, rising from the bottom of the picture
        g = CAST['gi']
        for i in range(9):
            p = scene_point((70 + 117 * i, 1900 - 330 * crowd + 18 * math.sin(2 * math.pi * 2.2 * t + i)), v)
            cast.put(F, g.heads['fresh'], cast.affine(g.head_anchor, p, -8 + 4 * (i % 4), 0.62 / (v[2] * OUT_W / SW)))
        spark(F, [scene_point(q, v) for q in ((200, 1500), (540, 1440), (880, 1500))], t, size=28, k=0.9 * crowd, seed=21)

    def ui(O):
        for i in range(n):
            at = s0 + (s1 - s0) * i / 19
            k = ramp(t, at, at + 0.08)
            p = view_point(FOOLED_AT[i], v)
            put_rgba(O, UI['fooled'], p, (0.55 + 0.35 * (1 - k)) * (1 - 0.35 * crowd), -12 + (i * 7) % 24, opacity=k * (1 - 0.5 * crowd))
        if n:
            kk = back(ramp(t, s0, s0 + 0.2))
            count_sprite(n).draw(O, 540, 300, scale=kk * (1 + 0.08 * (n == 20) * math.sin(2 * math.pi * 3 * t)))
    return camera(F, *v), [ui]


def shot_secret(t):
    t0 = START['secret']
    F = HOME.copy()
    # The year on the calendar and the young soldier in the frame
    prop(F, 'calendar', CAL_AT, 0.62)
    prop(F, 'frame', FRAME_AT, 0.6)
    g = CAST['gi']
    cast.put(F, g.heads['fresh'], cast.affine(g.head_anchor, FRAME_AT + (0, 20), 0, 0.42), tint=(1.0, 0.86, 0.66))
    vt = CAST['vet']
    d = vt.D
    base = np.array((640.0, HOME_SEAT - 10))
    neck = vt.place(base)
    head = neck + NTH * d
    folder_at = np.array((640.0, 1430.0))
    shh = ease(ramp(t, T['quiet'] - 0.25, T['quiet'] + 0.05))
    arms = {'l': dict(to=folder_at + (-0.42 * d, 0.1 * d), bend=(-1, 0.6), hand="fist", side=1, front=True),
            'r': dict(to=folder_at + (0.42 * d, 0.1 * d), bend=(1, 0.6), hand="fist", side=-1, front=True)}
    if shh > 0:   # a finger to his lips
        rest = folder_at + (0.42 * d, 0.1 * d)
        arms['r'] = dict(to=rest + (head + (0.28 * d, 0.36 * d) - rest) * shh, bend=(1, 0.3), hand="point", ang=-1.45 * shh, side=-1, front=True)
    face = 'focused' if shh > 0.5 else ('smug' if t >= T['secret9'] + 0.3 else 'fresh')
    pose = dict(base=base, breath=breath(t), face=face, legs=seated_legs(base, d, HOME_FLOOR), toe=1, arms=arms, blink=blinking(t, [t0 + 1.3]))
    vt.draw(F, pose, phase='back')
    over(F, HOME_FG)
    prop(F, 'folder', folder_at, 0.45, -4)
    if t >= T['secret9'] - 0.05:
        k = ramp(t, T['secret9'] - 0.05, T['secret9'] + 0.06)
        prop(F, 'topsecret', folder_at + (0, 30), 0.34 * (1.4 - 0.4 * k), -10, opacity=k)
    vt.draw(F, dict(pose, desk_y=None), phase='front')
    v = keys(t, [(t0, (640.0, 1300.0, 1.15)), (START['medal'], (640.0, 1280.0, 1.2))])

    def ui(O):
        yk = ease(ramp(t, T['quiet'], T['years'] + 0.25))
        year = 1945 + int(round(51 * yk))
        p = view_point(CAL_AT + (0, -40), v)
        s = v[2] * OUT_W / SW
        spr = _YEAR.get(year)
        if spr is None:
            spr = _YEAR[year] = TextSprite(str(year), ANTON, 70, fill=(40, 30, 26), stroke=(246, 242, 230), stroke_w=2, shadow=0.0)
        spr.draw(O, p[0], p[1], scale=s * (1 - 0.15 * (0 < yk < 1) * abs(math.sin(2 * math.pi * 6 * t))))
        if t >= T['n50'] - 0.05:
            k = back(ramp(t, T['n50'] - 0.05, T['n50'] + 0.2))
            UI['n50'].draw(O, 540, 170, scale=k)
    return camera(F, *v), [ui]


_YEAR = {}
CONFETTI = [(np.random.default_rng(31 + i).uniform(0, OUT_W), np.random.default_rng(71 + i).uniform(-900, -20),
             np.random.default_rng(97 + i).uniform(360, 620), np.random.default_rng(13 + i).uniform(0, 6.28), i % 5) for i in range(70)]
CONF_COL = [(0.95, 0.78, 0.25), (0.85, 0.2, 0.18), (0.25, 0.4, 0.8), (0.96, 0.95, 0.9), (0.4, 0.7, 0.4)]


def shot_medal(t):
    t0 = START['medal']
    F = CAPITOL.copy()
    vt = CAST['vet']
    d = vt.D
    face = 'starry' if t >= T['medal'] - 0.1 else 'fresh'
    pose = stand('vet', 520, CAP_GROUND, t, face, None, 0.3, blink=blinking(t, [t0 + 1.1]))
    neck = neck_of('vet', pose)
    up = ease(ramp(t, T['awarded'] - 0.1, T['gold'] + 0.1))
    hand = neck + (0.4 * d, 0.95 * d) + (np.array((0.5 * d, -0.62 * d)) - (0.4 * d, 0.95 * d)) * up
    pose['arms'] = {'l': hanging(neck, d)['l'], 'r': dict(to=hand, bend=(1, 0.2), hand="hold", ang=-1.4, side=-1, front=True)}
    vt.draw(F, pose)
    if t >= T['awarded'] - 0.4:   # the medal comes down to him, then he holds it up
        k = ease(ramp(t, T['awarded'] - 0.4, T['gold'] + 0.1))
        target = hand + (0.12 * d, -0.3 * d)
        pos = np.array((target[0], -200.0)) + (target - (target[0], -200.0)) * k
        prop(F, 'medal', pos, 0.46, 8 * math.sin(2 * math.pi * 0.8 * t))
        if t >= T['medal']:
            spark(F, [target + (-150, -120), target + (150, -100), target + (0, -200)], t, size=30, k=0.95, seed=7)
    v = keys(t, [(t0, (600.0, 1300.0, 1.05)), (T['gold'], (580.0, 1200.0, 1.2)), (START['cta'], (580.0, 1190.0, 1.24))])

    def ui(O):
        if t >= T['y2022'] - 0.1:
            k = back(ramp(t, T['y2022'] - 0.1, T['y2022'] + 0.15))
            UI['y2022'].draw(O, 540, 230, scale=k)
        if t >= T['medal']:   # confetti
            dt = t - T['medal']
            for (x, y0, vy, ph, c) in CONFETTI:
                y = y0 + vy * dt
                if 0 < y < OUT_H:
                    xx = x + 30 * math.sin(ph + 3 * dt)
                    a = ph + 4 * dt
                    pts = np.array([(xx + 12 * math.cos(a) - 6 * math.sin(a), y + 12 * math.sin(a) + 6 * math.cos(a)),
                                    (xx - 12 * math.cos(a) - 6 * math.sin(a), y - 12 * math.sin(a) + 6 * math.cos(a)),
                                    (xx - 12 * math.cos(a) + 6 * math.sin(a), y - 12 * math.sin(a) - 6 * math.cos(a)),
                                    (xx + 12 * math.cos(a) + 6 * math.sin(a), y + 12 * math.sin(a) - 6 * math.cos(a))], np.int32)
                    cv2.fillConvexPoly(O, pts, CONF_COL[c], cv2.LINE_AA)
    return camera(F, *v), [ui]


def shot_cta(t):
    t0 = START['cta']
    F = FIELD.copy()
    sx, sy = wobble(t, T['balloon'] + 0.12)
    tank(F, 'tank', 600, 1640, 1.1, sx=sx, sy=sy)
    poking_gi(F, t, 150, 1760, T['balloon'] + 0.05, (250, 1440), face='smug')
    peeking_german(F, t, 'shock', 0.0, binoculars=True)
    spark(F, [(960, 1080), (1240, 1060)], t, size=22, k=0.7, seed=3)
    v = keys(t, [(t0, (700.0, 1360.0, 1.2)), (END, (680.0, 1380.0, 1.25))])

    def ui(O):
        if t >= T['send'] - 0.05:
            b = back(ramp(t, T['send'] - 0.05, T['send'] + 0.25))
            put_rgba(O, UI['share'], (560, 296 + 10 * math.sin(2 * math.pi * 1.1 * t)), 1.3 * b, -3)
        if t >= T['balloon'] + 0.1:
            k = back(ramp(t, T['balloon'] + 0.1, T['balloon'] + 0.3)) * (1 - ramp(t, T['balloon'] + 1.1, T['balloon'] + 1.4))
            if k > 0:
                p = view_point((330, 1300), v)
                UI['boing'].draw(O, p[0], p[1], scale=k, rot=-8)
    return camera(F, *v), [ui]


SHOTS = {'hook': shot_hook, 'unit': shot_unit, 'job': shot_job, 'pump': shot_pump, 'sky': shot_sky, 'scale': shot_scale, 'speakers': shot_speakers,
         'radio': shot_radio, 'bikes': shot_bikes, 'tricks': shot_tricks, 'secret': shot_secret, 'medal': shot_medal, 'cta': shot_cta}


# =============== captions ===============
HOT = {'2', 'america', 'germans', 'tanks', 'air', 'secret', '1100', 'ghost', 'army', 'artists', 'enemy', 'huge', 'night', 'rubber', 'trucks',
       'airplanes', 'sky', 'real', '93', 'pounds', 'speakers', '15', 'miles', 'radio', 'fake', 'frenchmen', 'bikes', 'four', 'lift', 'whole', 'tank',
       'strong', '20', 'tricks', 'thousands', 'lives', 'quiet', '50', 'years', '2022', 'gold', 'medal', 'congress', 'send', 'friend', 'balloon'}
CAPTION_Y = {'radio': 962}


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
_cap_sprites = {}


def captions(O, t, y):
    for i, c in enumerate(CAPS):
        if c['s'] <= t < c['end']:
            if i not in _cap_sprites:
                if len(_cap_sprites) > 6:
                    _cap_sprites.clear()
                _cap_sprites[i] = TextSprite(c['text'], NUNITO, 96, fill=YELLOW if c['hot'] else WHITE, stroke_w=8, max_w=960)
            _cap_sprites[i].draw(O, OUT_W / 2, y, scale=0.84 + 0.16 * back(ramp(t, c['s'], c['s'] + 0.1)))
            break


# =============== the old-film finish (as in projects/cottingley) ===============
_yy, _xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
_r2 = ((_xx - OUT_W / 2) / (OUT_W * 0.62)) ** 2 + ((_yy - OUT_H / 2) / (OUT_H * 0.62)) ** 2
VIGNETTE = (1 - 0.2 * np.clip(_r2, 0, 1.6) ** 1.5)[..., None].astype(np.float32)
del _yy, _xx, _r2
_grng = np.random.default_rng(5)
GRAIN = [cv2.GaussianBlur(_grng.standard_normal((OUT_H, OUT_W)).astype(np.float32), (0, 0), 0.8)[..., None] for _ in range(6)]
SEPIA = np.array([1.06, 0.97, 0.8], np.float32)
WARM = np.array([1.03, 1.0, 0.95], np.float32)


def film(O, t):
    """A warm old-film look: a little sepia, a soft vignette and fine moving grain (no gate weave or flicker)."""
    lum = (O * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    O = (O * 0.8 + lum * SEPIA * 0.2) * WARM * VIGNETTE
    O += GRAIN[int(t * FPS) % len(GRAIN)] * 0.012
    return np.clip(O, 0, 1)


# =============== frames ===============
def frame(t):
    name = max((c for c in CUTS if c[1] <= t), key=lambda c: c[1])[0]
    O, ui = SHOTS[name](t)
    O = film(cast.grade(O), t)
    for f in ui:
        f(O)
    captions(O, t, CAPTION_Y.get(name, 1344))
    return to_u8(O)


if __name__ == '__main__':   # stills (the full render is handled near the top)
    out = sys.argv[1]
    for t in [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')]:
        Image.fromarray(frame(t)).save(f'{out}_t{t:05.2f}.png')
