# Jax test v2: the methods from four Claude video repos applied to Jax (see LEARNED.md and STORYBOARD.md).
# Picture only; sound.py reads the same cues.json, so every visual hit has its sound. Every frame is a pure
# function of t, and nothing jitters: the only motion is eased camera moves, springs and slow idles.
# Run: python v2.py <parts_dir> <marker_font.ttf> <out.mp4> [--stills t1,t2,... <out_dir>]
import json
import math
import random
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).parent
args = sys.argv[1:]
parts_dir, font_path, out_path = args[:3]
stills = None
if "--stills" in args:
    i = args.index("--stills")
    stills, still_dir = [float(x) for x in args[i + 1].split(",")], Path(args[i + 2])
sys.argv = [sys.argv[0], parts_dir, tempfile.gettempdir(), font_path]
sys.path.insert(0, str(HERE))
import flipbook as fb  # noqa: E402

C = json.loads((HERE / "cues.json").read_text())
W, H, FPS, SS = fb.W, fb.H, C["fps"], fb.SS
INK = np.array(fb.INK[::-1], np.float32) / 255
FX, FY = 610.0, 760.0  # the camera always zooms about this world point, so it never jumps
FEET = (W / 2 + 70, 1668.0)
PLATE_SCALE, BODY_SCALE = 1.25, 0.7


def clamp(x, a=0.0, b=1.0):
    return min(max(x, a), b)


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    return 1 - (1 - clamp(x)) ** 3


def ease_in(x):
    return clamp(x) ** 3


def kf(x, keys):
    """Piecewise smoothstep through (x, value) keys."""
    if x <= keys[0][0]:
        return keys[0][1]
    for (x0, v0), (x1, v1) in zip(keys, keys[1:]):
        if x <= x1:
            return v0 + (v1 - v0) * smooth((x - x0) / (x1 - x0))
    return keys[-1][1]


def premult(img):
    a = img.astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    return a


def place(dst, src, sx, sy, rot, ax, ay, dx, dy, alpha=1.0):
    """Composites premultiplied BGRA src so its point (ax, ay) lands on (dx, dy), at exact sub-pixel positions."""
    if sx <= 0.01 or sy <= 0.01 or alpha <= 0.003:
        return
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    a, b, d, e = c * sx, -s * sy, s * sx, c * sy
    M = np.float32([[a, b, dx - a * ax - b * ay], [d, e, dy - d * ax - e * ay]])
    layer = np.clip(cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=(0, 0, 0, 0)), 0, 1) * alpha
    dst *= 1 - layer[..., 3:]
    dst += layer[..., :3]


def to_screen(x, y, z):
    return (x - FX) * z + FX, (y - FY) * z + FY


def rgba_from_pil(im):
    return premult(cv2.cvtColor(np.asarray(im), cv2.COLOR_RGBA2BGRA))


# ---- Fixed art, prepared once
plate = fb.background(0, (1, 0, 0)).resize((int(W * PLATE_SCALE), int(H * PLATE_SCALE)), Image.LANCZOS)
plate = cv2.cvtColor(np.asarray(plate), cv2.COLOR_RGB2BGR).astype(np.float32) / 255
plate = cv2.GaussianBlur(plate * cv2.resize(fb.WASH, (plate.shape[1], plate.shape[0]))[..., None], (0, 0), 1.0)

body = fb.JAX.copy()
body[: fb.NECK - 2] = 0
body = body[: np.nonzero(body[..., 3].max(axis=1) > 40)[0].max() + 1]
BH0, BW0 = body.shape[:2]
BODY = premult(cv2.resize(body, (int(BW0 * BODY_SCALE), int(BH0 * BODY_SCALE)), interpolation=cv2.INTER_AREA))
BH, BW = BODY.shape[:2]
NECK_IN_BODY = fb.NECK * BODY_SCALE
neutral = fb.JAX[: fb.NECK + 6]
HEADS = {"neutral": premult(cv2.resize(neutral, (int(BW0 * BODY_SCALE), int(neutral.shape[0] * BODY_SCALE)), interpolation=cv2.INTER_AREA))}
HEADS.update({k: premult(fb.HEADS[k]) for k in ("smug", "furious")})
# A vertical motion-blurred copy of each head, used for the two smear frames that hide a face swap
SMEAR = {k: cv2.filter2D(v, -1, np.ones((31, 1), np.float32) / 31) for k, v in HEADS.items()}
FIT = dict(fb.HEAD_FIT)
yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
BUMP = sum(np.exp(-((xx - (sx - 75) * 3 * BODY_SCALE) ** 2 + (yy - (sy - 146) * 3 * BODY_SCALE) ** 2) / (2 * 92.0 ** 2)) for sx, sy in [(118, 437), (362, 415)])
_rng = np.random.default_rng(1)
GRAIN = (1 + 0.025 * cv2.GaussianBlur(_rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8))[..., None]


def make_word(text, size, fill):
    """Variety-show lettering: drop shadow, thick ink outline, white stroke, then the fill colour."""
    f = fb.font(size * SS)
    l, t, r, b = f.getbbox(text)
    pad = 34 * SS
    w, h = r - l + 2 * pad, b - t + 2 * pad
    org = (pad - l, pad - t)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((org[0] + 5 * SS, org[1] + 8 * SS), text, font=f, fill=fb.INK + (140,), stroke_width=14 * SS, stroke_fill=fb.INK + (140,))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3 * SS)))
    d = ImageDraw.Draw(im)
    d.text(org, text, font=f, fill=fb.INK, stroke_width=14 * SS, stroke_fill=fb.INK)
    d.text(org, text, font=f, fill=(255, 255, 255), stroke_width=8 * SS, stroke_fill=(255, 255, 255))
    d.text(org, text, font=f, fill=tuple(fill))
    im = im.resize((w // SS, h // SS), Image.LANCZOS)
    return rgba_from_pil(im), (r - l) / SS


CAPS = []
for line in C["captions"]:
    sprites = [make_word(text, line["size"], line["fill"]) for text, _ in line["words"]]
    gap = line["size"] * 0.3
    total = sum(adv for _, adv in sprites) + gap * (len(sprites) - 1)
    x = W / 2 - total / 2
    for j, ((text, t0), (spr, adv)) in enumerate(zip(line["words"], sprites)):
        CAPS.append({"shot": line["shot"], "t0": t0, "spr": spr, "x": x + adv / 2, "y": line["y"], "rot": (2.2 if j % 2 else -2.0) * (1 if len(CAPS) % 2 else -1)})
        x += adv + gap
QMARK = make_word("?", 190, (255, 214, 74))[0]


def sparkle_sprite():
    s = 180 * SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s / 2
    star = [(c + math.cos(k / 8 * math.tau - math.pi / 2) * (c * 0.9 if k % 2 == 0 else c * 0.22), c + math.sin(k / 8 * math.tau - math.pi / 2) * (c * 0.9 if k % 2 == 0 else c * 0.22)) for k in range(8)]
    d.polygon(star, fill=(255, 222, 92, 255))
    d.line(star + [star[0]], fill=fb.INK + (255,), width=6 * SS, joint="curve")
    d.ellipse((c - 9 * SS, c - 9 * SS, c + 9 * SS, c + 9 * SS), fill=(255, 250, 230, 255))
    return rgba_from_pil(im.resize((s // SS, s // SS), Image.LANCZOS))


def puff_sprite():
    s = 240 * SS
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    blobs = [(0.5, 0.6, 0.26), (0.32, 0.52, 0.19), (0.68, 0.5, 0.2), (0.5, 0.36, 0.2), (0.36, 0.7, 0.16), (0.64, 0.7, 0.17)]
    for bx, by, br in blobs:
        r = (br + 0.025) * s
        d.ellipse((bx * s - r, by * s - r, bx * s + r, by * s + r), fill=fb.INK + (255,))
    for bx, by, br in blobs:
        r = br * s
        d.ellipse((bx * s - r, by * s - r, bx * s + r, by * s + r), fill=(236, 236, 242, 255))
    for bx, by, br in blobs[:3]:
        r = br * s * 0.5
        d.ellipse((bx * s - r, (by + 0.08) * s - r, bx * s + r, (by + 0.08) * s + r), fill=(206, 208, 220, 255))
    return rgba_from_pil(im.resize((s // SS, s // SS), Image.LANCZOS))


SPARKLE, PUFF = sparkle_sprite(), puff_sprite()

rng = random.Random(9)
BILLS = [{"x0": 760.0 if i == 0 else rng.uniform(40, 1040), "speed": rng.uniform(420, 640), "amp": rng.uniform(18, 46), "ph": rng.uniform(0, 6.3), "spin": rng.uniform(1.6, 3.2) * rng.choice((-1, 1))} for i in range(42)]


def bills_layer(t, front):
    if not (C["money"][0] <= t < C["money"][1]):
        return None
    page = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    p = fb.Pen(page, 1, (1, 0, 0))
    p.wobble = 0
    drew = False
    for i, b in enumerate(BILLS):
        age = t - (C["cash"] + 0.055 * i)
        if age < 0 or ((i % 3 == 0 and abs(b["x0"] - FX) > 330) != front):
            continue
        y = -70 + age * b["speed"]
        if y > H + 90:
            continue
        x = b["x0"] + b["amp"] * math.sin(age * 2.2 + b["ph"])
        a = age * b["spin"] + b["ph"]
        cw, sw, flip = math.cos(a), math.sin(a), 0.45 + 0.55 * abs(math.cos(age * 2.6 + i))
        pts = [(x + (u * 46 * cw - v * 25 * flip * sw), y + (u * 46 * sw + v * 25 * flip * cw)) for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
        p.fill(pts, (146, 198, 122, 255))
        p.line(pts + [pts[0]], 2.8, wob=0)
        p.disc(x, y, 10, (206, 232, 176, 255), 1.7, ry=10 * flip)
        drew = True
    if not drew:
        return None
    return rgba_from_pil(page.resize((W, H), Image.BILINEAR))


def shot_at(t):
    return next(name for name, (a, b) in C["shots"].items() if a <= t < b) if t < C["duration"] else "day2"


def face_at(t):
    """Acted face changes: squash-down anticipation on the old face, two smear frames, then a settling bounce."""
    faces, ant = C["faces"], C["anticipation"]
    idx = max(i for i, (ft, _) in enumerate(faces) if ft <= t)
    name, since = faces[idx][1], t - faces[idx][0]
    st = {"name": name, "sx": 1.0, "sy": 1.0, "dip": 0.0, "smear": False, "since": since, "idx": idx}
    if idx + 1 < len(faces) and t > faces[idx + 1][0] - ant:
        k = smooth((t - (faces[idx + 1][0] - ant)) / ant)
        st.update(sx=1 + 0.1 * k, sy=1 - 0.16 * k, dip=16 * k)
    if idx > 0:
        if since < 2 / FPS:
            st.update(sx=0.84, sy=1.3, smear=True)
        else:
            tau = since - 2 / FPS
            e = math.exp(-6 * tau) * math.cos(13 * tau)
            st["sx"] *= 1 - 0.12 * e
            st["sy"] *= 1 + 0.16 * e
    return st


def camera_z(t):
    w0, w1 = C["whip"]
    cut = C["shots"]["day1"][0]
    if t < w0:
        return 1.0 + 0.06 * smooth(t / w0)
    if t < cut:
        return 1.06 + 0.7 * ease_in((t - w0) / (cut - w0))
    if t < w1:
        return 1.5 - 0.38 * ease_out((t - cut) / (w1 - cut))
    if t < C["shots"]["day2"][0]:
        return 1.12 + 0.03 * smooth((t - w1) / (C["shots"]["day2"][0] - w1))
    return 1.22 + 0.08 * smooth((t - C["shots"]["day2"][0]) / 5.5)


def render(t):
    shot = shot_at(t)
    z = camera_z(t)
    face = face_at(t)
    k = z / PLATE_SCALE
    M = np.float32([[k, 0, FX - FX * z], [0, k, FY - FY * z]])
    im = cv2.warpAffine(plate, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if t >= C["red"][0]:
        red = 0.7 * smooth((t - C["red"][0]) / (C["red"][1] - C["red"][0]))
        im = im * (1 - red) + im * (np.array([62, 72, 214], np.float32) / 255) * red
    back = bills_layer(t, False)
    if back is not None:
        place(im, back, 1, 1, 0, 0, 0, 0, 0)

    fsx, fsy = to_screen(*FEET, z)
    # Body acting: the hands, the little hop when a face lands, and the huffs
    tau = face["since"]
    jump = 0.0
    if face["idx"] > 0:
        jump = -(38 if face["name"] == "smug" else 26) * math.exp(-6 * tau) * math.sin(7 * tau) ** 2
    if shot == "hook":
        p = (t - C["shrug"][0]) / (C["shrug"][1] - C["shrug"][0])
        lift = 3 * math.sin(t * 2.1) + (42 * math.sin(2 * math.pi * p) ** 2 if 0 <= p <= 1 else 0)
        rot = 2.5 * math.sin(1.6 * t)
    elif shot == "day1":
        lift = 24 * smooth((t - 3.5) / 0.3) + 6 * math.sin(2.2 * (t - 3.5))
        rot = -4 * smooth((t - 3.5) / 0.3) + 2 * math.sin(1.9 * (t - 3.5))
    else:
        lift = 24 * (1 - smooth((t - 7.15) / 0.3)) - 28 * smooth((t - 7.15) / 0.3)
        rot = -4 * (1 - smooth((t - 7.15) / 0.3)) + 1.2 * math.sin(1.3 * (t - 7.0))
    huff = sum(math.exp(-7 * (t - h)) for h in C["huffs"] if 0 <= t - h < 0.9)

    shadow = np.zeros((H, W), np.float32)
    cv2.ellipse(shadow, (int(fsx * 8), int((fsy - 8 * z) * 8)), (int(240 * z * 8), int(26 * z * 8)), 0, 0, 360, 1.0, -1, cv2.LINE_AA, 3)
    shadow = cv2.GaussianBlur(shadow, (0, 0), 9)[..., None] * 0.55
    im = im * (1 - shadow) + np.array([58, 30, 30], np.float32) / 255 * shadow

    bk = z * fb.BODY_SCALE / BODY_SCALE
    b_img = cv2.remap(BODY, xx, yy + BUMP * lift * 1.25, cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    place(im, b_img, bk, bk * (1 - 0.012 * huff), 0, BW / 2, BH, fsx, fsy + jump * z)
    neck_y = fsy + (jump - 0.012 * huff * BH * bk / z) * z - (BH - NECK_IN_BODY) * bk

    # Head
    name = face["name"]
    src = (SMEAR if face["smear"] else HEADS)[name]
    hh, hw = src.shape[:2]
    sx, sy = face["sx"] * (1 + 0.04 * huff), face["sy"] * (1 + 0.05 * huff)
    if name == "neutral":
        f, ax, ay, dy = bk, hw / 2, hh, 8 * z
        hcx, hcy, hr = fsx, neck_y + dy + face["dip"] * z - 151 * bk * sy, 126 * bk
    else:
        f = (610 if name == "smug" else 740) * z / hw
        ax, ay, dy = FIT[name][2] * hw, FIT[name][1] * hh, 26 * z
        hr = FIT[name][3] * hw * f
        hcx, hcy = fsx, neck_y + dy + face["dip"] * z - hr * sy
    place(im, src, f * sx, f * sy, rot, ax, ay, fsx, neck_y + dy + face["dip"] * z)

    # Painted reactions
    if shot == "hook" and t >= C["question"]:
        a = t - C["question"]
        s = kf(a * FPS, [(0, 0), (4, 1.15), (8, 1.0)]) * (1 - smooth((t - 2.75) / 0.2))
        place(im, QMARK, s, s, 8 + 4 * math.sin(a * 2.4), QMARK.shape[1] / 2, QMARK.shape[0] / 2, hcx + 1.15 * hr, hcy - 1.05 * hr + 6 * math.sin(a * 2.4))
    if shot == "day1" and t >= C["sparkle"]:
        a = t - C["sparkle"]
        s = kf(a * FPS, [(0, 0), (4, 1.2), (8, 1.0)]) * (0.92 + 0.08 * math.sin(a * 3.1))
        place(im, SPARKLE, s * 0.8, s * 0.8, a * 25, SPARKLE.shape[1] / 2, SPARKLE.shape[0] / 2, hcx + 0.95 * hr, hcy + 0.25 * hr)
    for h in C["huffs"]:
        a = t - h
        if 0 <= a < 1.5:
            for side in (-1, 1):
                s = (0.45 + 0.75 * ease_out(a / 1.5)) * z
                px = hcx + side * (0.85 * hr + 120 * ease_out(a / 1.5))
                py = hcy - 0.75 * hr - 260 * ease_out(a / 1.5)
                place(im, PUFF, s, s, side * 10 * a, PUFF.shape[1] / 2, PUFF.shape[0] / 2, px, py, 1 - smooth((a - 1.0) / 0.5))

    front = bills_layer(t, True)
    if front is not None:
        place(im, front, 1, 1, 0, 0, 0, 0, 0)

    # Whip punch-in: radial blur and speed lines peaking on the cut
    w0, w1 = C["whip"]
    if w0 <= t < w1:
        amt = math.sin(math.pi * (t - w0) / (w1 - w0))
        acc = im.copy()
        for n in range(1, 5):
            sc = 1 + 0.03 * amt * n
            Mz = np.float32([[sc, 0, hcx * (1 - sc)], [0, sc, hcy * (1 - sc)]])
            acc += cv2.warpAffine(im, Mz, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        im = acc / 5
        lines = np.zeros((H, W), np.float32)
        r = random.Random(3)
        for _ in range(34):
            ang = r.uniform(0, math.tau)
            r0 = r.uniform(420, 620) - 120 * amt
            r1 = r0 + r.uniform(160, 420) * amt
            p0 = (int((hcx + math.cos(ang) * r0) * 8), int((hcy + math.sin(ang) * r0) * 8))
            p1 = (int((hcx + math.cos(ang) * r1) * 8), int((hcy + math.sin(ang) * r1) * 8))
            cv2.line(lines, p0, p1, 1.0, r.randint(3, 7), cv2.LINE_AA, 3)
        lines = (lines * 0.85 * amt)[..., None]
        im = im * (1 - lines) + INK * lines

    # Captions pop word by word and then hold still
    for cap in CAPS:
        if cap["shot"] != shot or t < cap["t0"]:
            continue
        s = kf((t - cap["t0"]) * FPS, [(0, 0), (4, 1.15), (8, 1.0)])
        spr = cap["spr"]
        place(im, spr, s, s, cap["rot"], spr.shape[1] / 2, spr.shape[0] / 2, cap["x"], cap["y"])

    if t >= C["flash"]:
        fl = 0.85 * math.exp(-(t - C["flash"]) * 12)
        im = im * (1 - fl) + np.array([235, 240, 255], np.float32) / 255 * fl

    # Iris in and out, aimed at Jax's face
    r_iris = None
    if t < C["iris_in"][1]:
        r_iris = 30 + 1500 * ease_out((t - C["iris_in"][0]) / (C["iris_in"][1] - C["iris_in"][0]))
    elif t >= C["iris_out"][0]:
        r_iris = 1500 * (1 - ease_in((t - C["iris_out"][0]) / (C["iris_out"][1] - C["iris_out"][0])))
    if r_iris is not None:
        mask = np.zeros((H, W), np.float32)
        cv2.circle(mask, (int(hcx * 8), int(hcy * 8)), int(max(r_iris, 0) * 8), 1.0, -1, cv2.LINE_AA, 3)
        mask = cv2.GaussianBlur(mask, (0, 0), 1.2)[..., None]
        im = im * mask + INK * (1 - mask)
    return (np.clip(im * GRAIN, 0, 1) * 255 + 0.5).astype(np.uint8)


if stills:
    still_dir.mkdir(parents=True, exist_ok=True)
    for t in stills:
        cv2.imwrite(str(still_dir / f"v2_{t:05.2f}.png"), render(t))
        print("still", t, flush=True)
    sys.exit(0)

total = int(round(C["duration"] * FPS))
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-pix_fmt", "yuv420p", out_path], stdin=subprocess.PIPE)
for n in range(total):
    enc.stdin.write(render(n / FPS).tobytes())
    if n % 30 == 0:
        print("frame", n, "of", total, flush=True)
enc.stdin.close()
print("encoded", enc.wait(), flush=True)
