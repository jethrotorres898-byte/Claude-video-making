"""A dead man fooled Hitler (Operation Mincemeat, 1943): the Zaxfacts true-story short, rendered frame by frame
(1080x1920, 30 fps).

Every frame is composited from the painted sets and props (art.py) and the painted cast (lib/cast.py with
lib/paintman.py: two British intelligence officers in fedoras, Hitler with his toothbrush mustache and no insignia,
the fictitious Major Martin, a Spanish fisherman, a Spanish official and a German agent), posed for that instant: a
body adrift on the night sea, a FOOLED stamp, arrows across a 1943 map of the Mediterranean, a lightbulb and the
operation's folder, a portrait that flips into a fake identity card, his "pocket litter", a chained briefcase and the
secret letter, a submarine, a fisherman's rowboat, a camera flash, tanks rolling to Greece, 38 days instead of 90,
and his real name carved on his grave. Shots, actions and captions follow the narration's word timings (words.json
from voice.py, via cues.py). Each finished frame gets handpaint's grade and the channel's warm old-film finish, then
the captions and on-screen graphics go on top.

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
from art import MAP_H, MAP_W, OFFICE_DESK, SEA_HORIZON, WAR_TABLE, font, lonlat  # noqa: E402
from livepic import FPS, OUT_H, OUT_W, TextSprite, back, camera, ease, ease_in, ease_out, keys, ramp, sparkle, to_u8  # noqa: E402
from cues import CUTS, END, START, T, WORDS, norm  # noqa: E402

P = lambda *a: os.path.join(HERE, *a)  # noqa: E731
NUNITO = os.path.join(ROOT, 'assets', 'fonts', 'Nunito-Black.ttf')
ANTON = os.path.join(ROOT, 'assets', 'fonts', 'Anton-Regular.ttf')
SERIF_B, TYPE_F = font('georgiab.ttf'), font('courbd.ttf')
INK = cast.INK
D, D_S = 380, 240
NTH = np.array(cast.Character.NECK_TO_HEAD)
SPY1 = dict(hat="fedora", hat_col="#4a4650", outfit="suit", top_col="#9a8a68", tie="#5a2a2a")
SPY2 = dict(hat="fedora", hat_col="#3a3a40", outfit="suit", top_col="#5e6470", tie="#2a3a5a", mustache="brush")
HITLER = dict(hat="hair", hat_col="#1e1a18", outfit="tunic", top_col="#6e6c58", mustache="toothbrush")
MARTIN = dict(hat="hair", hat_col="#3a2a22", outfit="tunic", top_col="#7a7050")
GLYN = dict(hat="hair", hat_col="#3a2a22", outfit="work", top_col="#4e4e56")
FISHER = dict(hat="beanie", hat_col="#2a3a5a", outfit="work", top_col="#5a7a9a", mustache="brush")
OFFICIAL = dict(hat="hair", hat_col="#141414", outfit="suit", top_col="#3a3a48", tie="#8a2a2a", mustache="pencil")
AGENT = dict(hat="fedora", hat_col="#2a2a2e", outfit="suit", top_col="#3e3e44", tie="#2a2a2e", specs=True)
PAM = dict(hat="hair:long", hat_col="#3a2a20", top_col="#7a5a8a")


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


OFFICE, OFFICE_FG = load16('office_bg.png'), load16('office_fg.png', True)
WAR, WAR_FG = load16('warroom_bg.png'), load16('warroom_fg.png', True)
SEA, COAST, CEMETERY = load16('sea_bg.png'), load16('coast_bg.png'), load16('cemetery_bg.png')
PROP = {n: load16(n + '.png', True) for n in ('map', 'submarine', 'tank', 'id_card', 'portrait', 'photo', 'love_letter', 'receipt',
                                             'secret_letter', 'briefcase', 'headstone', 'lightbulb', 'camera', 'rowboat', 'folder',
                                             'topsecret', 'envelope')}
SH, SW = OFFICE.shape[:2]
OFFICE_SOFT = cv2.GaussianBlur(over(OFFICE.copy(), OFFICE_FG), (0, 0), 14) * 0.7
# The Spanish office: the same room in warm lamplight
OFFICE_WARM = OFFICE * np.array([1.12, 0.96, 0.78], np.float32)
OFFICE_FG_WARM = OFFICE_FG * np.array([1.1, 0.97, 0.82, 1.0], np.float32)


def prop(F, name, pos, scale=1.0, ang=0.0, anchor=None, opacity=1.0, tint=None, sx=1.0, sy=1.0):
    """Places a prop (saved at 2x) with its anchor (in the prop's 2x pixels, default its centre) at pos."""
    if abs(scale * sx) < 0.02 or abs(scale * sy) < 0.02 or opacity <= 0.01:
        return
    spr = PROP[name]
    a = (spr.shape[1] / 2, spr.shape[0] / 2) if anchor is None else anchor
    cast.put(F, spr, cast.affine(a, pos, ang, 0.5 * scale * sx, 0.5 * scale * sy), opacity=opacity, tint=tint)


# =============== cast ===============
SPECS = {
    'spy1': (D, SPY1, ['sly', 'smug', 'focused', 'fresh'], 0.5),
    'spy2': (D, SPY2, ['smug', 'focused', 'fresh'], -0.5),
    'hitler': (D, HITLER, ['sly', 'starry', 'smug'], 0.45),
    'martin': (D, MARTIN, ['neutral'], 0.3),
    'martin_s': (D_S, MARTIN, ['sleep'], 0.0),
    'glyn': (D, GLYN, ['tired'], 0.2),
    'fisher': (D, FISHER, ['shock', 'neutral'], -0.45),
    'official': (D, OFFICIAL, ['sly', 'focused'], 0.45),
    'agent': (D, AGENT, ['smug'], -0.45),
    'pam': (300, PAM, ['shy'], 0.2),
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


def base_from_head(head, d):
    return np.asarray(head, float) - NTH * d + (0, d)


def breath(t, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / 3.3 + phase)


def blinking(t, times):
    return any(0 <= t - b < 0.11 for b in times)


def hanging_arms(ch, base, lean=0.0, sway=0.0, kind="fist"):
    neck = ch.place(base, lean)
    d = ch.D
    return {'l': dict(to=neck + (-0.4 * d + sway, 0.95 * d), bend=(-1, 0.2), hand=kind),
            'r': dict(to=neck + (0.4 * d - sway, 0.95 * d), bend=(1, 0.2), hand=kind, side=-1)}


def hip_hand(neck, d, side='l'):
    k = -1 if side == 'l' else 1
    return dict(to=neck + (k * 0.3 * d, 0.82 * d), bend=(k, -0.4), hand="fist", ang=math.pi / 2 - k * 1.2, side=-k)


def chin_hand(head, d, s=1):
    return dict(to=np.asarray(head) + (s * 0.12 * d, 0.5 * d), bend=(s * 0.6, 1), hand="fist", ang=math.radians(-90), side=-s, front=True)


def spark(F, pts, t, **kw):
    sparkle(F, [(int(round(x)), int(round(y))) for x, y in pts], t, **kw)


def to_out(p, view):
    cx, cy, z = view
    s = z * OUT_W / SW
    hw, hh = OUT_W / 2 / s, OUT_H / 2 / s
    cx = min(max(cx, hw), SW - hw)
    cy = min(max(cy, hh), SH - hh)
    return np.array(((p[0] - cx) * s + OUT_W / 2, (p[1] - cy) * s + OUT_H / 2))


def view(t, t0, ks, punch=0.04):
    cx, cy, z = keys(t, ks)
    z *= 1 + punch * (1 - ease_out(ramp(t, t0, t0 + 0.35)))
    return cx, cy, z


def burst(F, c, t, t0, r0=60, r1=150, n=8, width=7, color=INK, ang0=0.2):
    u = ramp(t, t0, t0 + 0.22)
    if u <= 0 or u >= 1:
        return
    ink = cast.Ink()
    for k in range(n):
        a = ang0 + 2 * math.pi * k / n
        ra, rb = r0 + (r1 - r0) * u, r0 + (r1 - r0) * min(1.0, u + 0.35)
        ink.line([(c[0] + ra * math.cos(a), c[1] + ra * math.sin(a)), (c[0] + rb * math.cos(a), c[1] + rb * math.sin(a))], width * (1 - 0.6 * u))
    ink.draw(F, color=color)


PUFF = np.zeros((96, 96, 4), np.float32)
cv2.circle(PUFF, (48, 48), 34, (1, 1, 1, 1), -1, cv2.LINE_AA)
PUFF = cv2.GaussianBlur(PUFF, (0, 0), 8)


def puff(F, c, r, color, opacity):
    if opacity <= 0.01:
        return
    cast.put(F, PUFF * np.array([*color, 1.0], np.float32), cast.affine((48, 48), c, 0.0, r / 34.0), opacity=opacity)


def floating(F, t, hip, ch='martin_s', bob_ph=0.0, water=(0.12, 0.2, 0.36), case=True):
    """Major Martin lying on the water, head to the left, eyes closed, rising and falling with the swell, with his
    briefcase chained at his side."""
    m = CAST[ch]
    d = m.D
    hip = np.asarray(hip, float) + (0, 6 * math.sin(2 * math.pi * 0.35 * t + bob_ph))
    tilt = 2 * math.sin(2 * math.pi * 0.35 * t + bob_ph + 1)
    neck = m.place(hip, -90 + tilt)
    legs = {'l': (hip, hip + (0.75 * d, -0.06 * d), hip + (1.45 * d, -0.08 * d)), 'r': (hip, hip + (0.75 * d, 0.06 * d), hip + (1.45 * d, 0.08 * d))}
    arms = {'l': dict(to=neck + (0.95 * d, -0.35 * d), bend=(0.2, -1), hand="flat"), 'r': dict(to=neck + (0.95 * d, 0.35 * d), bend=(0.2, 1), hand="flat")}
    if case:   # the briefcase floats just beyond him, on its chain
        cp = hip + (0.25 * d, 0.42 * d)
        prop(F, 'briefcase', cp, 0.42 * d / 200, -6 + 3 * math.sin(2 * math.pi * 0.35 * t))
        ink = cast.Ink()
        for k in range(5):
            p = hip + (0.05 * d + 0.04 * d * k, 0.12 * d + 0.05 * d * k)
            ink.line(np.array([(p[0] + 7 * math.cos(a), p[1] + 5 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 14)]), 4)
        ink.draw(F, color=(0.62, 0.62, 0.66))
    m.draw(F, {'base': hip, 'lean': -90 + tilt, 'face': 'sleep', 'legs': legs, 'arms': arms, 'toe': 1})
    # The water lapping over him: a translucent band and a few bright wave lines along the waterline
    y = hip[1] + 0.05 * d
    x0, x1 = neck[0] - 0.75 * d, hip[0] + 1.6 * d
    band = np.zeros_like(F[..., :1])
    cv2.rectangle(band, (int(x0), int(y)), (int(x1), int(y + 0.5 * d)), 1.0, -1)
    band = cv2.GaussianBlur(band, (0, 0), 6)[..., None] if band.ndim == 2 else cv2.GaussianBlur(band, (0, 0), 6)
    if band.ndim == 2:
        band = band[..., None]
    F[:] = F * (1 - 0.55 * band) + np.asarray(water, np.float32) * 0.55 * band
    ink = cast.Ink()
    for k in range(4):
        xx = x0 + (x1 - x0) * (k + 0.5) / 4 + 20 * math.sin(2 * math.pi * 0.5 * t + k)
        ink.line(cv2.approxPolyDP(np.array([(xx - 60 + j * 10, y + 4 * math.sin(j * 0.8 + t * 3)) for j in range(13)], np.float32), 0.5, False)
                 .reshape(-1, 2), 4)
    ink.draw(F, color=(0.86, 0.9, 0.95), opacity=0.7)


# =============== the map (output space) ===============
MAP_C, MAP_S = np.array((540.0, 900.0)), 0.84
DESK_BG = np.empty((OUT_H, OUT_W, 3), np.float32)
_yy, _xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
DESK_BG[:] = np.array([0.24, 0.16, 0.1], np.float32)
DESK_BG *= (0.85 + 0.15 * np.sin(_yy / 37 + np.sin(_xx / 190) * 2))[..., None] * (1 - 0.35 * np.clip(np.hypot(_xx - 540, _yy - 900) / 1200, 0, 1))[..., None]


def map_pt(lon, lat, c=MAP_C, s=MAP_S):
    px, py = lonlat(lon, lat)
    w, h = MAP_W + 80, MAP_H + 80
    return np.array((c[0] + (40 + px - w / 2) * s, c[1] + (40 + py - h / 2) * s))


def map_frame(t, z=1.0):
    O = DESK_BG.copy()
    prop(O, 'map', MAP_C, MAP_S * z)
    return O


def arrow(O, pts, u, width=26, color=(0.2, 0.36, 0.78), head=60):
    """A thick ink-edged arrow along pts (output px), drawn on up to fraction u of its length."""
    if u <= 0:
        return
    pts = np.asarray(pts, float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    target = u * seg.sum()
    out, acc = [pts[0]], 0.0
    for p, q, ln in zip(pts[:-1], pts[1:], seg):
        if acc + ln <= target:
            out.append(q)
            acc += ln
        else:
            out.append(p + (q - p) * (target - acc) / max(ln, 1e-6))
            break
    out = np.array(out)
    d = out[-1] - out[-2] if len(out) > 1 else np.array((1.0, 0.0))
    d = d / (np.linalg.norm(d) + 1e-6)
    n = np.array((-d[1], d[0]))
    tip = out[-1] + d * head * 0.5
    tri = np.array([tip, out[-1] - d * head * 0.5 + n * head * 0.6, out[-1] - d * head * 0.5 - n * head * 0.6])
    ink = cast.Ink()
    ink.line(out, width + 12)
    ink.poly(tri + (tri - tri.mean(axis=0)) * 0.18)
    ink.draw(O, color=INK)
    ink.line(out, width)
    ink.poly(tri)
    ink.draw(O, color=color)


# =============== on-screen graphics (drawn after the grade) ===============
YELLOW, RED, WHITE, CREAM = (255, 214, 72), (255, 98, 80), (255, 255, 255), (246, 236, 210)


def pill(text, bg, fg=WHITE, size=54):
    return TextSprite.pill(text, NUNITO, size, bg=bg, fg=fg)


def rgba_img(im):
    a = np.asarray(im).astype(np.float32) / 255
    return np.dstack((a[..., :3] * a[..., 3:], a[..., 3:]))


def put_rgba(O, rgba, pos, scale=1.0, ang=0.0, opacity=1.0):
    if abs(scale) < 0.02 or opacity <= 0:
        return
    h, w = rgba.shape[:2]
    cast.put(O, rgba, cast.affine((w / 2, h / 2), pos, ang, scale), opacity=opacity)


def stamp_sprite(text, size=140, color=(200, 34, 32)):
    """A red rubber-stamp word in a double frame on a pale backing, so it reads over the picture."""
    f = ImageFont.truetype(ANTON, size)
    tw = int(f.getlength(text))
    w, h = tw + 120, size + 110
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    red = (*color, 255)
    d.rounded_rectangle((6, 6, w - 6, h - 6), radius=14, fill=(246, 236, 210, 215), outline=red, width=12)
    d.rounded_rectangle((24, 24, w - 24, h - 24), radius=8, outline=red, width=4)
    d.text((w / 2, h / 2 + 4), text, font=f, fill=red, anchor="mm")
    return rgba_img(im)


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


def map_label(text, size=34):
    return TextSprite(text, SERIF_B, size, fill=(44, 34, 26), stroke=(236, 224, 196), stroke_w=4, shadow=0.0)


UI = {
    'title': TextSprite("1943", SERIF_B, 120, fill=CREAM, stroke=(40, 30, 24), stroke_w=7),
    'fooled': stamp_sprite("FOOLED"), 'fake': stamp_sprite("FAKE", 120), 'obvious': stamp_sprite("OBVIOUS!", 110),
    'brit': pill("BRITISH INTELLIGENCE", (46, 72, 130)), 'homeless': pill("A HOMELESS MAN, LONDON", (70, 66, 62)),
    'martin': pill("MAJOR WILLIAM MARTIN", (120, 96, 50)), 'fiancee': pill("FAKE FIANCÉE \"PAM\"", (178, 60, 90), size=50),
    'greece': pill("= GREECE", (178, 40, 40), size=58), 'spain': pill("SPAIN", (178, 40, 40)), 'officials': pill("SPANISH OFFICIALS", (150, 90, 30)),
    'german': pill("GERMAN AGENT", (62, 62, 72)), 'panzer': pill("1st PANZER DIVISION", (62, 62, 72), size=50),
    'allies': map_label("ALLIES", 38), 'sicily': map_label("SICILY"), 'greece_lbl': map_label("GREECE"), 'sardinia': map_label("SARDINIA", 28),
    'spain_lbl': map_label("SPAIN", 30), 'france': map_label("FRANCE", 30),
    'days38': TextSprite("38 DAYS", ANTON, 150, fill=YELLOW, stroke_w=10), 'not90': TextSprite("not 90", ANTON, 90, fill=WHITE, stroke_w=8),
    'know': pill("KNOW SOMEONE WHO LOVES HISTORY?", (229, 57, 53), size=46), 'share': share_bubble(),
}


# =============== cards with the cast inside (built once per process) ===============
SEPIA_T = np.array([1.05, 0.9, 0.68], np.float32)


def sepia(img):
    lum = (img * np.array([0.3, 0.59, 0.11], np.float32)).sum(axis=2, keepdims=True)
    return lum * SEPIA_T


def portrait_card():
    """Glyndwr Michael's portrait: head and shoulders in an old photograph."""
    spr = PROP['portrait'].copy()
    x0, y0, x1, y1 = 60, 60, 940, 1120   # the picture area at 2x
    pic = spr[y0:y1, x0:x1, :3].copy()
    ch = CAST['glyn']
    head = np.array(((x1 - x0) / 2, 400.0))
    ch.draw(pic, {'base': base_from_head(head, D), 'face': 'tired', 'arms': hanging_arms(ch, base_from_head(head, D))})
    spr[y0:y1, x0:x1, :3] = sepia(pic) * 0.95
    return spr


def id_card():
    """The naval identity card with Major Martin's face in the photo window."""
    spr = PROP['id_card'].copy()
    x0, y0, x1, y1 = 72, 192, 392, 592
    pic = spr[y0:y1, x0:x1, :3].copy()
    m = CAST['martin']
    cast.put(pic, m.heads['neutral'], cast.affine(m.head_anchor, ((x1 - x0) / 2, (y1 - y0) / 2 + 30), 0, 0.68))
    spr[y0:y1, x0:x1, :3] = sepia(pic)
    return spr


def pam_photo():
    spr = PROP['photo'].copy()
    x0, y0, x1, y1 = 40, 40, 560, 640
    pic = spr[y0:y1, x0:x1, :3].copy()
    ch = CAST['pam']
    head = np.array(((x1 - x0) / 2, 250.0))
    ch.draw(pic, {'base': base_from_head(head, 300), 'face': 'shy', 'arms': hanging_arms(ch, base_from_head(head, 300))})
    spr[y0:y1, x0:x1, :3] = sepia(pic)
    return spr


PROP['portrait_glyn'], PROP['id_martin'], PROP['photo_pam'] = portrait_card(), id_card(), pam_photo()


# =============== shots ===============
def shot_hook_sea(t):
    t0 = START['hook_sea']
    F = SEA.copy()
    floating(F, t, (720, 1500), water=(0.08, 0.13, 0.26))
    v = view(t, t0, [(t0, (600.0, 1350.0, 1.2)), (START['hook_hitler'], (600.0, 1400.0, 1.32))], punch=0.0)

    def ui(O):
        k = ramp(t, 0.05, 0.35)
        UI['title'].draw(O, 540, 260, scale=0.92 + 0.08 * ease_out(ramp(t, 0.05, 0.4)), opacity=k)
    return camera(F, *v), [ui]


HITLER_HEAD = np.array((560.0, 1030.0))


def hitler_pose(t, face, letter_up=1.0, point=0.0, blink_at=()):
    ch = CAST['hitler']
    base = base_from_head(HITLER_HEAD, D)
    neck = ch.place(base)
    hl = neck + (-0.18 * D, (0.62 - 0.12 * letter_up) * D)
    hr = neck + (0.24 * D, (0.58 - 0.12 * letter_up) * D)
    arms = {'l': dict(to=hl, bend=(-0.6, 1), hand="hold", ang=math.radians(-20), side=1, front=True),
            'r': dict(to=hr, bend=(0.6, 1), hand="hold", ang=math.radians(200), side=-1, front=True)}
    if point > 0:
        arms['r'] = dict(to=hr + (np.array((0.75 * D, -0.6 * D)) - (hr - neck)) * point, bend=(1, 0.3), hand="point", side=-1)
    mid = (hl + hr) / 2 + (0, -0.1 * D)
    props = [dict(sprite=PROP['secret_letter'], at=tuple(mid), anchor=(560, 740), scale=0.5 * 0.42, ang=-4)] if point < 0.5 else []
    return ch, {'base': base, 'breath': breath(t), 'face': face, 'blink': blinking(t, blink_at), 'tilt': 3 * math.sin(2 * math.pi * 0.4 * t),
                'arms': arms, 'props': props}


def shot_hook_hitler(t):
    t0 = START['hook_hitler']
    F = WAR.copy()
    ch, pose = hitler_pose(t, 'sly')
    ch.draw(F, pose, phase='back')
    over(F, WAR_FG)
    ch.draw(F, dict(pose, desk_y=WAR_TABLE), phase='front')
    v = view(t, t0, [(t0, (600.0, 1150.0, 1.32)), (START['obvious'], (600.0, 1130.0, 1.38))])

    def ui(O):
        if t >= T['hitler0'] - 0.02:
            k = ease_in(ramp(t, T['hitler0'] - 0.08, T['hitler0'] + 0.02))
            put_rgba(O, UI['fooled'], (560, 560), scale=1.7 - 0.7 * k, ang=-10, opacity=min(1.0, 0.2 + k))
    return camera(F, *v), [ui]


def shot_obvious(t):
    t0 = START['obvious']
    O = map_frame(t)
    tunis, sic = map_pt(10.2, 35.2), map_pt(14.0, 37.5)
    UI_k = ramp(t, t0, t0 + 0.4)
    arrow(O, [tunis, (tunis + sic) / 2 + (-40, -30), sic + (0, 26)], ease(ramp(t, T['invade1'] - 0.1, T['sicily1'] + 0.3)))
    if t >= T['obvious'] - 0.05:
        k = back(ramp(t, T['obvious'] - 0.05, T['obvious'] + 0.25))
        ink = cast.Ink()
        for r, w in ((90, 10), (60, 10), (30, 10)):
            ink.line(np.array([(sic[0] + r * k * math.cos(a), sic[1] + r * k * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 48)]), w)
        ink.draw(O, color=(0.85, 0.14, 0.12))

    def ui(O):
        UI['sicily'].draw(O, *(map_pt(14.0, 38.9)), opacity=UI_k)
        UI['greece_lbl'].draw(O, *(map_pt(22.0, 41.6)), opacity=UI_k)
        UI['sardinia'].draw(O, *(map_pt(9.0, 41.9)), opacity=UI_k)
        UI['spain_lbl'].draw(O, *(map_pt(-2.5, 40.0)), opacity=UI_k)
        if t >= T['allies1'] - 0.05:
            UI['allies'].draw(O, *(map_pt(7.5, 33.2)), scale=back(ramp(t, T['allies1'] - 0.05, T['allies1'] + 0.2)))
        if t >= T['obvious'] + 0.05:
            put_rgba(O, UI['obvious'], (540, 400), scale=back(ramp(t, T['obvious'] + 0.05, T['obvious'] + 0.3)), ang=-6)
    return O, [ui]


SPY1_HEAD, SPY2_HEAD = np.array((380.0, 1010.0)), np.array((900.0, 1010.0))


def spies(F, t, f1, f2, a1=None, a2=None, kw1=None, kw2=None, fg=None):
    s1, s2 = CAST['spy1'], CAST['spy2']
    p1 = {'base': base_from_head(SPY1_HEAD, D), 'breath': breath(t), 'face': f1, 'arms': a1 or hanging_arms(s1, base_from_head(SPY1_HEAD, D)),
          'tilt': 2 * math.sin(2 * math.pi * 0.4 * t)}
    p2 = {'base': base_from_head(SPY2_HEAD, D), 'breath': breath(t, 1.4), 'face': f2, 'arms': a2 or hanging_arms(s2, base_from_head(SPY2_HEAD, D)),
          'tilt': 2 * math.sin(2 * math.pi * 0.45 * t + 1)}
    p1.update(kw1 or {})
    p2.update(kw2 or {})
    for ch, p in ((s1, p1), (s2, p2)):
        ch.draw(F, p, phase='back')
    over(F, OFFICE_FG if fg is None else fg)
    for ch, p in ((s1, p1), (s2, p2)):
        ch.draw(F, dict(p, desk_y=OFFICE_DESK), phase='front')


def shot_plan(t):
    t0, ti = START['plan'], T['crazy2'] - 0.05
    F = OFFICE.copy()
    idea = t >= ti
    n2 = SPY2_HEAD - NTH * D
    a2 = {'l': chin_hand(SPY2_HEAD, D, -1), 'r': hip_hand(n2, D, 'r')}
    spies(F, t, 'fresh' if idea else 'focused', 'smug' if t >= T['operation'] else 'focused', a2=a2,
          kw1={'pop': 0.07 * (1 - ease_out(ramp(t, ti, ti + 0.3))) * idea, 'blink': blinking(t, [t0 + 0.6])},
          kw2={'tilt': 6, 'blink': blinking(t, [t0 + 1.3])})
    if idea:
        k = back(ramp(t, ti, ti + 0.3))
        prop(F, 'lightbulb', SPY1_HEAD + (0, -330), 1.1 * k)
        spark(F, [SPY1_HEAD + (-130, -380), SPY1_HEAD + (140, -300)], t, size=26, k=0.9 * ramp(t, ti, ti + 0.3), seed=3)
    if t >= T['operation'] - 0.1:
        u = ease_out(ramp(t, T['operation'] - 0.1, T['operation'] + 0.15))
        prop(F, 'folder', (648, 1700 + 700 * (1 - u)), 1.25, -3)
        if t >= T['mincemeat']:
            k = ease_in(ramp(t, T['mincemeat'] - 0.04, T['mincemeat'] + 0.04))
            prop(F, 'topsecret', (660, 1620), 0.9 * (1.5 - 0.5 * k), -10, opacity=min(1.0, 0.3 + k))
    v = view(t, t0, [(t0, (648.0, 1250.0, 1.08)), (T['operation'] - 0.2, (648.0, 1300.0, 1.12)), (START['body'], (648.0, 1340.0, 1.16))])

    def ui(O):
        if t >= T['british'] - 0.05:
            UI['brit'].draw(O, 540, 230, scale=back(ramp(t, T['british'] - 0.05, T['british'] + 0.2)), opacity=1 - ramp(t, T['crazy2'], T['crazy2'] + 0.3))
    return camera(F, *v), [ui]


def shot_body(t):
    t0, tf = START['body'], T['turned'] - 0.02
    O = camera(OFFICE_SOFT, 648, 1200, 1.2)
    c = np.array((540.0, 900.0))
    flip = ramp(t, tf, tf + 0.36)
    if flip < 0.5:
        sx = 1 - ease_in(flip * 2)
        sc = 1.15 * (0.94 + 0.06 * ease_out(ramp(t, t0, t0 + 0.4)))
        prop(O, 'portrait_glyn', c, sc, -2, sx=max(sx, 0.03))
    else:
        sx = ease_out((flip - 0.5) * 2)
        prop(O, 'id_martin', c, 1.55, 2, sx=max(sx, 0.03))
        if t >= T['fake3'] - 0.03:
            k = ease_in(ramp(t, T['fake3'] - 0.08, T['fake3'] + 0.02))
            put_rgba(O, UI['fake'], (720, 1130), scale=1.5 - 0.5 * k, ang=-14, opacity=min(1.0, 0.2 + k))

    def ui(O):
        if T['homeless'] - 0.05 <= t < tf:
            UI['homeless'].draw(O, 540, 330, scale=back(ramp(t, T['homeless'] - 0.05, T['homeless'] + 0.2)))
        if t >= T['major3'] - 0.05:
            UI['martin'].draw(O, 540, 330, scale=back(ramp(t, T['major3'] - 0.05, T['major3'] + 0.2)))
    return O, [ui]


def shot_litter(t):
    t0 = START['litter']
    O = camera(OFFICE_SOFT, 648, 1200, 1.2)

    def slide(tk, end, rot, sc, name, frm=(0, 900)):
        if t < tk - 0.2:
            return
        u = ease_out(ramp(t, tk - 0.2, tk + 0.12))
        p = np.asarray(end, float) + np.asarray(frm, float) * (1 - u)
        prop(O, name, p, sc, rot + 20 * (1 - u))
    slide(T['fiancee'], (340, 760), -6, 1.25, 'photo_pam', frm=(-700, 200))
    slide(T['love4'], (760, 640), 8, 1.05, 'love_letter', frm=(700, -200))
    slide(T['love4'] + 0.18, (800, 820), -4, 1.05, 'love_letter', frm=(700, 100))
    slide(T['receipt'], (560, 1240), 3, 1.1, 'receipt', frm=(0, 900))
    if t >= T['ring']:
        spark(O, [(560, 1180), (640, 1290), (470, 1300)], t, size=34, k=0.9 * ramp(t, T['ring'], T['ring'] + 0.2), seed=7)

    def ui(O):
        if t >= T['fiancee']:
            UI['fiancee'].draw(O, 340, 450, scale=back(ramp(t, T['fiancee'], T['fiancee'] + 0.2)))
    return O, [ui]


def shot_brief(t):
    t0 = START['brief']
    O = camera(OFFICE_SOFT, 648, 1200, 1.2)
    bc = np.array((560.0, 1280.0))
    prop(O, 'briefcase', bc, 1.5 * (0.95 + 0.05 * ease_out(ramp(t, t0, t0 + 0.4))))
    # The chain, link by link, from the briefcase's ring off to his belt at the left
    u = ease(ramp(t, T['chained'] - 0.1, T['briefcase'] + 0.3))
    if u > 0:
        hook = bc + (np.array((60.0, 110.0)) * 2 - (460, 360)) * 0.75
        pts = [hook + (-k * 36, 18 * math.sin(k * 0.45)) for k in range(int(14 * u) + 1)]
        ink = cast.Ink()
        for k, p in enumerate(pts):
            if k % 2 == 0:
                ink.line(np.array([(p[0] + 15 * math.cos(a), p[1] + 9 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18)]), 6)
            else:
                ink.line(np.array([(p[0] + 6 * math.cos(a), p[1] + 13 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18)]), 6)
        ink.draw(O, color=(0.62, 0.62, 0.66))
    # The secret letter rises out of the case
    if t >= T['secret5'] - 0.15:
        k = ease_out(ramp(t, T['secret5'] - 0.15, T['secret5'] + 0.3))
        lp = np.array((560.0, 1150.0 - 520 * k))
        prop(O, 'secret_letter', lp, 1.15, -3 + 3 * k)
        if t >= T['letters5'] + 0.05:
            kk = ease_in(ramp(t, T['letters5'], T['letters5'] + 0.08))
            prop(O, 'topsecret', lp + (40, -280), 0.95 * (1.5 - 0.5 * kk), -12, opacity=min(1.0, 0.3 + kk))
        if t >= T['greece5'] - 0.1:
            ring = ease_out(ramp(t, T['greece5'] - 0.1, T['greece5'] + 0.3))
            ink = cast.Ink()
            for cy in (lp[1] - 10, lp[1] + 160):
                pts = [(lp[0] + 240 * math.cos(a), cy + 70 * math.sin(a)) for a in np.linspace(-math.pi / 2, -math.pi / 2 + 2 * math.pi * ring, 50)]
                ink.line(np.array(pts), 9)
            ink.draw(O, color=(0.85, 0.14, 0.12))

    def ui(O):
        if t >= T['greece5'] + 0.05:
            UI['greece'].draw(O, 820, 1700, scale=back(ramp(t, T['greece5'] + 0.05, T['greece5'] + 0.3)), rot=-6)
    return O, [ui]


SUB_X, SUB_Y = 560.0, SEA_HORIZON + 330


def shot_sub(t):
    t0, td = START['sub'], T['dropped'] + 0.1
    F = SEA.copy()
    rise = ease_out(ramp(t, t0 - 0.2, t0 + 0.6)) * (1 - ease_in(ramp(t, T['where'] - 0.6, T['where'] + 0.2)))
    sp = np.array((SUB_X, SUB_Y + 120 * (1 - rise)))
    prop(F, 'submarine', sp, 0.9, 0.0, anchor=(1000, 380))
    # The body slides off the deck into the sea (in front of the hull)
    if t >= td:
        u = ramp(t, td, td + 0.55)
        bp = sp + (-120 - 300 * u, -62 + 150 * u * u)
        if u < 1:   # a small moonlit figure in khaki, sliding head first off the casing
            ang = math.radians(-8 - 25 * u)
            c, s = math.cos(ang), math.sin(ang)
            body = np.array([(bp[0] + c * x - s * y, bp[1] + s * x + c * y) for x, y in ((-50, -12), (60, -12), (60, 12), (-50, 12))])
            ink = cast.Ink()
            ink.poly(body)
            ink.draw(F, color=(0.42, 0.4, 0.3))
            head = bp + (c * -66, s * -66)
            cv2.circle(F, (int(head[0]), int(head[1])), 15, (0.86, 0.8, 0.66), -1, cv2.LINE_AA)
            ink.line(np.vstack((body, body[:1])), 4)
            ink.draw(F, color=INK)
        else:
            dl = t - td - 0.5
            for k in range(6):
                a = math.pi * (0.1 + 0.16 * k)
                puff(F, bp + (math.cos(a) * 60 * min(1, dl / 0.3) * (1 if k % 2 else -1), -30 * math.sin(a) * min(1, dl / 0.3)), 18 + 30 * dl,
                     (0.8, 0.85, 0.92), 0.7 * (1 - ramp(t, td + 0.6, td + 1.2)))
    # The sea closing over the hull below the waterline
    band = np.zeros(F.shape[:2], np.float32)
    cv2.rectangle(band, (0, int(SUB_Y + 4)), (SW, SH), 1.0, -1)
    band = cv2.GaussianBlur(band, (0, 0), 5)[..., None]
    F[:] = F * (1 - 0.6 * band) + SEA * 0.6 * band
    v = view(t, t0, [(t0, (600.0, 1350.0, 1.15)), (START['fisher'], (640.0, 1300.0, 1.2))])

    def ui(O):
        if t >= T['spain6'] - 0.05:
            UI['spain'].draw(O, 760, 470, scale=back(ramp(t, T['spain6'] - 0.05, T['spain6'] + 0.2)))
    return camera(F, *v), [ui]


def shot_fisher(t):
    t0, tf = START['fisher'], T['found'] - 0.05
    F = COAST.copy()
    floating(F, t, (1130, 1600), water=(0.36, 0.55, 0.6))
    # The fisherman in his rowboat, coming in from the left
    x = 150 + 120 * ease_out(ramp(t, t0, t0 + 1.0))
    by = 1500 + 6 * math.sin(2 * math.pi * 0.5 * t)
    fi = CAST['fisher']
    head = np.array((x + 90, by - 470))
    shock = t >= tf
    base = base_from_head(head, D)
    neck = fi.place(base)
    arms = {'l': dict(to=neck + (-0.5 * D, (0.4 if shock else 0.75) * D), bend=(-1, 0.3), hand="open" if shock else "fist"),
            'r': dict(to=neck + (0.55 * D, (-0.3 if shock else 0.7) * D), bend=(1, 0.3), hand="open" if shock else "fist", side=-1)}
    fi.draw(F, {'base': base, 'face': 'shock' if shock else 'neutral', 'breath': breath(t), 'arms': arms, 'tilt': -4 if shock else 2,
                'pop': 0.08 * (1 - ease_out(ramp(t, tf, tf + 0.3))) * shock})
    prop(F, 'rowboat', (x, by), 1.05, 2 * math.sin(2 * math.pi * 0.5 * t), anchor=(700, 340))
    if shock:
        burst(F, head, t, tf, r0=230, r1=320, n=9, width=7)
    v = view(t, t0, [(t0, (648.0, 1320.0, 1.04)), (START['copy'], (660.0, 1310.0, 1.08))])
    return camera(F, *v), []


OFFICIAL_HEAD, AGENT_HEAD = np.array((700.0, 1010.0)), np.array((1080.0, 1000.0))


def shot_copy(t):
    t0, tc, tp = START['copy'], T['copied'] - 0.02, T['passed'] - 0.1
    F = OFFICE_WARM.copy()
    of, ag = CAST['official'], CAST['agent']
    no = OFFICIAL_HEAD - NTH * D
    camera_up = ease_out(ramp(t, t0, t0 + 0.4)) * (1 - ease(ramp(t, tp - 0.3, tp)))
    hand_l = no + (-0.1 * D, (0.6 - 0.25 * camera_up) * D)
    hand_r = no + (0.3 * D, (0.6 - 0.25 * camera_up) * D)
    give = ease_out(ramp(t, tp, tp + 0.35))
    ao = {'l': dict(to=hand_l, bend=(-0.6, 1), hand="hold", ang=0.0, side=1, front=True),
          'r': dict(to=hand_r if give == 0 else no + (0.35 * D + 0.45 * D * give, 0.55 * D), bend=(0.6, 1), hand="hold", ang=math.pi, side=-1, front=True)}
    props_o = []
    if camera_up > 0.05:
        props_o.append(dict(sprite=PROP['camera'], at=tuple((hand_l + hand_r) / 2 + (0, -0.2 * D)), anchor=(360, 300), scale=0.5 * 0.75))
    if give > 0:
        props_o.append(dict(sprite=PROP['envelope'], at='r', off=(0.12, 0.0), anchor=(440, 260), scale=0.5 * 0.45))
    po = {'base': base_from_head(OFFICIAL_HEAD, D), 'breath': breath(t), 'face': 'sly' if t < tp else 'focused', 'blink': blinking(t, [t0 + 1.8]),
          'tilt': 2 * math.sin(2 * math.pi * 0.4 * t), 'arms': ao, 'props': props_o}
    na = AGENT_HEAD - NTH * D
    pa = {'base': base_from_head(AGENT_HEAD, D), 'breath': breath(t, 1), 'face': 'smug', 'tilt': -3 + 2 * math.sin(2 * math.pi * 0.4 * t),
          'arms': {'l': dict(to=na + (-0.35 * D - 0.25 * D * give, 0.55 * D), bend=(-1, 0.5), hand="hold" if give > 0.5 else "open", side=1, front=True),
                   'r': hip_hand(na, D, 'r')}}
    for ch, p in ((ag, pa), (of, po)):
        ch.draw(F, p, phase='back')
    over(F, OFFICE_FG_WARM)
    prop(F, 'secret_letter', (700, OFFICE_DESK - 30), 0.5, 80, anchor=(560, 740))
    for ch, p in ((ag, pa), (of, po)):
        ch.draw(F, dict(p, desk_y=OFFICE_DESK), phase='front')
    v = view(t, t0, [(t0, (820.0, 1200.0, 1.3)), (START['hitler'], (860.0, 1180.0, 1.36))])

    def ui(O):
        if T['spanish'] - 0.05 <= t < tp:
            UI['officials'].draw(O, 540, 250, scale=back(ramp(t, T['spanish'] - 0.05, T['spanish'] + 0.2)))
        if t >= tp + 0.1:
            UI['german'].draw(O, 540, 250, scale=back(ramp(t, tp + 0.1, tp + 0.3)))
        if tc <= t < tc + 0.25:   # the flash
            k = 1 - ramp(t, tc, tc + 0.25)
            O[:] = O * (1 - 0.85 * k) + 0.85 * k
    return camera(F, *v), [ui]


def shot_hitler(t):
    t0 = START['hitler']
    F = WAR.copy()
    believe = t >= T['fell'] - 0.05
    ch, pose = hitler_pose(t, 'starry' if believe else 'sly', blink_at=[t0 + 0.4])
    pose['pop'] = 0.08 * (1 - ease_out(ramp(t, T['fell'], T['fell'] + 0.3))) * believe
    ch.draw(F, pose, phase='back')
    over(F, WAR_FG)
    ch.draw(F, dict(pose, desk_y=WAR_TABLE), phase='front')
    if believe:
        spark(F, [HITLER_HEAD + (-230, -150), HITLER_HEAD + (230, -120), HITLER_HEAD + (200, 140)], t, size=30, k=0.9 * ramp(t, T['fell'], T['fell'] + 0.3),
              seed=4)
    v = view(t, t0, [(t0, (600.0, 1150.0, 1.32)), (START['tanks'], (600.0, 1130.0, 1.4))])
    return camera(F, *v), []


TANK_PATH = [(4.5, 45.3), (9.0, 45.2), (13.5, 45.6), (16.5, 44.0), (19.5, 42.3), (22.6, 40.7)]


def shot_tanks(t):
    t0 = START['tanks']
    O = map_frame(t)
    pts = np.array([map_pt(*p) for p in TANK_PATH])
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate(([0.0], np.cumsum(seg)))
    u = ease(ramp(t, T['moved'] - 0.2, T['greece8'] + 0.3))
    arrow(O, pts, u, width=18, color=(0.55, 0.55, 0.58), head=46)
    for k in range(3):
        uk = max(0.0, u - 0.08 * k)
        d = uk * cum[-1]
        i = min(int(np.searchsorted(cum, d)) - 1, len(seg) - 1)
        i = max(i, 0)
        p = pts[i] + (pts[i + 1] - pts[i]) * ((d - cum[i]) / max(seg[i], 1e-6))
        if uk > 0:
            prop(O, 'tank', p + (0, -50 + 4 * math.sin(2 * math.pi * 3 * t + k)), 0.62, 0.0)

    def ui(O):
        UI['france'].draw(O, *(map_pt(2.0, 44.6)))
        UI['greece_lbl'].draw(O, *(map_pt(22.0, 41.6)))
        if t >= T['tank'] - 0.05:
            UI['panzer'].draw(O, 540, 330, scale=back(ramp(t, T['tank'] - 0.05, T['tank'] + 0.2)))
    return O, [ui]


def shot_sicily(t):
    t0 = START['sicily']
    O = map_frame(t)
    sic = map_pt(14.0, 37.5)
    for k, (lon, lat) in enumerate(((10.4, 35.0), (12.8, 34.2), (15.5, 34.6))):
        tk = T['invaded'] - 0.1 + 0.12 * k
        a = map_pt(lon, lat)
        arrow(O, [a, (a + sic) / 2, sic + (np.array((lon - 13, lat - 35)) * 6)], ease(ramp(t, tk, tk + 0.5)), width=20, head=50)
    if t >= T['sicily9'] + 0.3:
        k = ease_out(ramp(t, T['sicily9'] + 0.3, T['sicily9'] + 0.6))
        glow_c = np.zeros_like(O[..., :1])
        cv2.circle(glow_c, (int(sic[0]), int(sic[1])), 70, 1.0, -1)
        glow_c = cv2.GaussianBlur(glow_c, (0, 0), 20)
        if glow_c.ndim == 2:
            glow_c = glow_c[..., None]
        O[:] = O * (1 - 0.4 * k * glow_c) + np.array([0.3, 0.5, 0.95], np.float32) * 0.4 * k * glow_c

    def ui(O):
        UI['sicily'].draw(O, *(map_pt(14.0, 38.9)))
        # (the caption already says "38 DAYS" big and yellow, so only the expected 90 goes on screen, struck out)
        if t >= T['ninety'] - 0.05:
            k = back(ramp(t, T['ninety'] - 0.05, T['ninety'] + 0.2))
            UI['not90'].draw(O, 540, 1530, scale=k)
            if t >= T['ninety'] + 0.15:
                ink = cast.Ink()
                w = ease_out(ramp(t, T['ninety'] + 0.15, T['ninety'] + 0.35))
                ink.line([(400, 1570), (400 + 280 * w, 1490)], 14)
                ink.draw(O, color=(0.9, 0.18, 0.16))
    return O, [ui]


ENGRAVE = "GLYNDWR MICHAEL\nSERVED AS\nMAJOR WILLIAM MARTIN, RM"
_eng_font = ImageFont.truetype(SERIF_B, 60)


def engraving(n):
    """The first n letters of the added inscription, carved dark grey (for the headstone at 2x)."""
    txt = ENGRAVE[:n]
    im = Image.new('RGBA', (1060, 320), (0, 0, 0, 0))
    ImageDraw.Draw(im).multiline_text((530, 10), txt, font=_eng_font, fill=(96, 90, 80, 255), anchor="ma", align="center", spacing=14)
    return rgba_img(im)


ENGRAVINGS = {}


def shot_grave(t):
    t0, te = START['grave'], T['real'] - 0.1
    F = CEMETERY.copy()
    hs = np.array((648.0, 1880.0))
    spr = PROP['headstone'].copy()
    if t >= te:
        n = int(round(len(ENGRAVE) * ramp(t, te, T['michael_e'] - 0.1)))
        if n not in ENGRAVINGS:
            ENGRAVINGS[n] = engraving(n)
        rgb_view = spr[..., :3]   # carve into the stone's colour; the stone stays opaque there
        cast.put(rgb_view, ENGRAVINGS[n], cast.affine((530, 0), (600, 1000), 0.0, 1.0))
    cast.put(F, spr, cast.affine((600, 1840), hs, 0.0, 0.5 * 1.15))
    # A few flowers at its foot
    for k, (dx, col) in enumerate(((-120, (0.85, 0.2, 0.25)), (-80, (0.95, 0.85, 0.3)), (100, (0.85, 0.2, 0.25)), (140, (0.95, 0.95, 0.95)))):
        ink = cast.Ink()
        ink.line([hs + (dx, 0), hs + (dx + 10, -120 - 10 * k)], 5)
        ink.draw(F, color=(0.25, 0.45, 0.22))
        c = hs + (dx + 10, -130 - 10 * k)
        cv2.circle(F, (int(c[0]), int(c[1])), 16, col, -1, cv2.LINE_AA)
    v = view(t, t0, [(t0, (648.0, 1300.0, 1.04)), (te, (648.0, 1420.0, 1.25)), (START['cta'], (648.0, 1470.0, 1.36))], punch=0.0)
    return camera(F, *v), []


def shot_cta(t):
    t0 = START['cta']
    F = OFFICE.copy()
    n1, n2 = SPY1_HEAD - NTH * D, SPY2_HEAD - NTH * D
    a1 = {'l': hip_hand(n1, D, 'l'), 'r': dict(to=n1 + (0.8 * D, -0.4 * D + 10 * math.sin(2 * math.pi * 1.2 * t)), bend=(1, 0.4), hand="point", side=-1)}
    a2 = {'l': dict(to=n2 + (-0.6 * D, -0.6 * D), bend=(-1, 0.4), hand="open", ang=math.radians(-100 + 15 * math.sin(2 * math.pi * 2 * t)), side=1),
          'r': hip_hand(n2, D, 'r')}
    spies(F, t, 'smug', 'fresh', a1, a2, kw1={'blink': blinking(t, [t0 + 1.0])}, kw2={'blink': False})
    v = view(t, t0, [(t0, (648.0, 1250.0, 1.1)), (END, (648.0, 1220.0, 1.16))])

    def ui(O):
        UI['know'].draw(O, 540, 230, scale=back(ramp(t, T['know'] - 0.05, T['know'] + 0.25)))
        if t >= T['send'] - 0.05:
            put_rgba(O, UI['share'], (540, 430 + 10 * math.sin(2 * math.pi * 1.1 * t)), 1.3 * back(ramp(t, T['send'] - 0.05, T['send'] + 0.25)), -3)
    return camera(F, *v), [ui]


SHOTS = {'hook_sea': shot_hook_sea, 'hook_hitler': shot_hook_hitler, 'obvious': shot_obvious, 'plan': shot_plan, 'body': shot_body,
         'litter': shot_litter, 'brief': shot_brief, 'sub': shot_sub, 'fisher': shot_fisher, 'copy': shot_copy, 'hitler': shot_hitler,
         'tanks': shot_tanks, 'sicily': shot_sicily, 'grave': shot_grave, 'cta': shot_cta}


# =============== captions ===============
MERGE = {('thirtyeight', 'days'): "38 DAYS", ('ninety',): "90"}
HOT = {'1943', 'dead', 'hitler', 'sicily', 'obvious', 'mincemeat', 'homeless', 'poison', 'fake', 'martin', 'fiancée', 'ring', 'briefcase',
       'secret', 'greece', 'submarine', 'spain', 'fisherman', 'copied', 'germans', 'fell', 'tank', '38 DAYS', '90', 'buried', 'glyndwr', 'michael',
       'send'}


def build_captions():
    caps, i = [], 0
    while i < len(WORDS):
        for key, text in MERGE.items():
            if tuple(norm(w['w']) for w in WORDS[i:i + len(key)]) == key:
                grp, disp = WORDS[i:i + len(key)], text
                break
        else:
            w = WORDS[i]
            grp, disp = [w], w['w']
            if i + 1 < len(WORDS):
                v = WORDS[i + 1]
                short = len(norm(w['w'])) + len(norm(v['w'])) <= 8
                if short and w['w'][-1].isalnum() and v['line'] == w['line'] and norm(w['w']) not in HOT and norm(v['w']) not in HOT:
                    grp, disp = [w, v], w['w'] + ' ' + v['w']
        disp = disp.replace('...', '').rstrip('.,:')
        caps.append({'text': disp, 's': grp[0]['s'] - 0.03, 'e': grp[-1]['e'], 'hot': any(norm(g['w']) in HOT for g in grp) or disp in HOT})
        i += len(grp)
    for a, b in zip(caps, caps[1:]):
        a['end'] = b['s'] if b['s'] - a['e'] < 0.6 else a['e'] + 0.25
    caps[-1]['end'] = caps[-1]['e'] + 0.8
    for c in caps:
        c['spr'] = TextSprite(c['text'], NUNITO, 96, fill=YELLOW if c['hot'] else WHITE, stroke_w=8, max_w=960)
    return caps


CAPS = build_captions()


def captions(O, t):
    for c in CAPS:
        if c['s'] <= t < c['end']:
            c['spr'].draw(O, OUT_W / 2, 1344, scale=0.84 + 0.16 * back(ramp(t, c['s'], c['s'] + 0.1)))
            break


# =============== the old-film finish ===============
_r2 = ((_xx - OUT_W / 2) / (OUT_W * 0.62)) ** 2 + ((_yy - OUT_H / 2) / (OUT_H * 0.62)) ** 2
VIGNETTE = (1 - 0.2 * np.clip(_r2, 0, 1.6) ** 1.5)[..., None].astype(np.float32)
_grng = np.random.default_rng(5)
GRAIN = [cv2.GaussianBlur(_grng.standard_normal((OUT_H, OUT_W)).astype(np.float32), (0, 0), 0.8)[..., None] for _ in range(6)]
SEPIA = np.array([1.06, 0.97, 0.8], np.float32)
WARM = np.array([1.03, 1.0, 0.95], np.float32)


def film(O, t):
    """A warm 1940s look: a little sepia, a soft vignette and fine moving grain (no gate weave or flicker)."""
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
    captions(O, t)
    return to_u8(O)


if __name__ == '__main__':
    out = sys.argv[1]
    if '--stills' in sys.argv:
        for t in [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')]:
            Image.fromarray(frame(t)).save(f'{out}_t{t:05.2f}.png')
        sys.exit(0)
    workers = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 3
    n = int(END * FPS)
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OUT_W}x{OUT_H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', out], stdin=subprocess.PIPE)
    with Pool(workers) as pool:
        for i, fr in enumerate(pool.imap(frame, [i / FPS for i in range(n)], chunksize=2)):
            ff.stdin.write(fr.tobytes())
            if i % 60 == 0:
                print(f'frame {i}/{n}', flush=True)
    ff.stdin.close()
    ff.wait()
    print('wrote', out, f'({n} frames, {END:.2f}s)')
