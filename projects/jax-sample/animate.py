# Jax smooth animation test at 30 fps. Nothing shakes: the street is one drawing moved by an eased camera, and
# Jax is the creator's own cutout art moved with sub-pixel placement and soft springs.
# Run: python animate.py <parts_dir> <scratch_dir> <marker_font.ttf> <out.mp4>
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

out_path = sys.argv.pop(4)
sys.path.insert(0, str(Path(__file__).parent))
import flipbook as fb  # noqa: E402

W, H, FPS = fb.W, fb.H, 30
BEATS = [("hook", 0.0, 2.5), ("day1", 2.5, 4.5), ("day2", 4.5, 7.5)]
PLATE_SCALE, BODY_SCALE = 1.25, 0.7
CAM = {"hook": ((1.03, 1.05), (0, -8)), "day1": ((1.09, 1.12), (-10, -12)), "day2": ((1.17, 1.21), (0, 4))}


def premult(img):
    a = img.astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    return a


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def place(dst, src, sx, sy, rot, ax, ay, dx, dy):
    """Composites premultiplied BGRA src so its point (ax, ay) lands on (dx, dy), at exact sub-pixel positions."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    a, b, d, e = c * sx, -s * sy, s * sx, c * sy
    M = np.float32([[a, b, dx - a * ax - b * ay], [d, e, dy - d * ax - e * ay]])
    layer = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=(0, 0, 0, 0))
    layer = np.clip(layer, 0, 1)
    dst *= 1 - layer[..., 3:]
    dst += layer[..., :3]


# ---- Fixed art
plate = fb.background(0, (1, 0, 0))
plate = plate.resize((int(W * PLATE_SCALE), int(H * PLATE_SCALE)), Image.LANCZOS)
plate = cv2.cvtColor(np.asarray(plate), cv2.COLOR_RGB2BGR).astype(np.float32) / 255
wash = cv2.resize(fb.WASH, (plate.shape[1], plate.shape[0]))[..., None]
plate = cv2.GaussianBlur(plate * wash, (0, 0), 1.0)

jax = fb.JAX
body = jax.copy()
body[: fb.NECK - 2] = 0
rows = np.nonzero(body[..., 3].max(axis=1) > 40)[0]
body = body[: rows.max() + 1]
BH0, BW0 = body.shape[:2]
BODY = premult(cv2.resize(body, (int(BW0 * BODY_SCALE), int(BH0 * BODY_SCALE)), interpolation=cv2.INTER_AREA))
NEUTRAL = jax[: fb.NECK + 6]
NEUTRAL = premult(cv2.resize(NEUTRAL, (int(BW0 * BODY_SCALE), int(NEUTRAL.shape[0] * BODY_SCALE)), interpolation=cv2.INTER_AREA))
HEADS = {k: premult(fb.HEADS[k]) for k in ("smug", "furious")}
FIT = fb.HEAD_FIT
BH, BW = BODY.shape[:2]
NECK_IN_BODY = fb.NECK * BODY_SCALE
yy, xx = np.mgrid[0:BH, 0:BW].astype(np.float32)
BUMP = sum(np.exp(-((xx - (sx - 75) * 3 * BODY_SCALE) ** 2 + (yy - (sy - 146) * 3 * BODY_SCALE) ** 2) / (2 * 92.0 ** 2)) for sx, sy in [(118, 437), (362, 415)])
_rng = np.random.default_rng(1)
GRAIN = (1 + 0.03 * cv2.GaussianBlur(_rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8))[..., None]

CAPTIONS = {
    "hook": [("WHAT IF", 150, 118), ("you could read minds?", 70, 250)],
    "day1": [("DAY 1:", 116, 1330), ("easy money.", 92, 1450)],
    "day2": [("DAY 2:", 116, 1240), ("you hear what your", 68, 1355), ("friends really think", 68, 1435), ("of you.", 68, 1515)],
}


def caption_layer(lines):
    SS = fb.SS
    page = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    from PIL import ImageDraw

    d = ImageDraw.Draw(page)
    for text, size, y in lines:
        d.text((W / 2 * SS, y * SS), text.upper(), font=fb.font(size * SS), fill=(255, 250, 238, 255), anchor="mm", stroke_width=10 * SS, stroke_fill=fb.INK)
    arr = cv2.cvtColor(np.asarray(page.resize((W, H), Image.LANCZOS)), cv2.COLOR_RGBA2BGRA)
    return premult(arr), sum(y for _, _, y in lines) / len(lines)


CAPS = {k: caption_layer(v) for k, v in CAPTIONS.items()}


def bills_layer(t, cam, front):
    page = Image.new("RGBA", (W * fb.SS, H * fb.SS), (0, 0, 0, 0))
    p = fb.Pen(page, 1, cam)
    p.wobble = 0
    fb.bills(p, 0, {"t": t * 12}, front)
    arr = cv2.cvtColor(np.asarray(page.resize((W, H), Image.BILINEAR)), cv2.COLOR_RGBA2BGRA)
    return premult(arr)


def camera(t, name, start, end):
    (z0, z1), (p0, p1) = CAM[name]
    f = (t - start) / (end - start)
    z, px = z0 + (z1 - z0) * f, p0 + (p1 - p0) * f
    idx = [b[0] for b in BEATS].index(name)
    if idx:
        # Eased move from the previous beat's final framing
        (pz0, pz1), (pp0, pp1) = CAM[BEATS[idx - 1][0]]
        k = smooth((t - start) / 0.45)
        z, px = pz1 + (z - pz1) * k, pp1 + (px - pp1) * k
    return z, px


def render(n):
    t = n / FPS
    name, start, end = next(b for b in BEATS if b[1] <= t < b[2])
    tau = t - start
    z, px = camera(t, name, start, end)

    # Street
    k = z / PLATE_SCALE
    M = np.float32([[k, 0, W / 2 * (1 - z) + px], [0, k, 1000 * (1 - z)]])
    im = cv2.warpAffine(plate, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if name == "day2":
        tint = np.array([62, 72, 214], np.float32) / 255
        red = 0.7 * smooth(tau / 0.6)
        im = im * (1 - red) + im * tint * red
    if name == "day1":
        place(im, bills_layer(t, (z, px, 0), False), 1, 1, 0, 0, 0, 0, 0)

    feet_x, feet_y = W / 2 + 70 * z + px, 1000 + 668 * z

    # Acting: soft springs on each face change, slow sways and breathing, never any jitter
    decay = math.exp(-5.5 * tau)
    spring = decay * math.cos(15 * tau)
    jump = -48 * decay * math.sin(7.5 * tau) ** 2
    sx, sy = 1.0, 1.0
    if name == "hook":
        lift = 34 * math.sin(tau / 2.5 * math.tau) ** 2
        rot = 3.2 * math.sin(tau / 2.5 * math.tau)
        sy = 1 + 0.012 * math.sin(tau * 2.6)
        jump = 0.0
    elif name == "day1":
        lift = 26 + 9 * math.sin(tau * 2.2)
        rot = -4.5 + 2.2 * math.sin(tau * 1.9)
        sx, sy = 1 + 0.2 * spring, (1 - 0.24 * spring) * (1 + 0.01 * math.sin(tau * 3))
    else:
        lift = -28 * smooth(tau / 0.4)
        rot = 1.6 * math.sin(tau * 1.3)
        huff = 0.022 * math.sin(tau * 4.4)
        sx, sy = (1 + 0.2 * spring) * (1 + huff), (1 - 0.24 * spring) * (1 - huff * 0.6)

    # Contact shadow
    shadow = np.zeros((H, W), np.float32)
    cv2.ellipse(shadow, (int(feet_x * 8), int((feet_y - 8 * z) * 8)), (int(240 * z * 8), int(26 * z * 8)), 0, 0, 360, 1.0, -1, cv2.LINE_AA, 3)
    shadow = cv2.GaussianBlur(shadow, (0, 0), 9)[..., None] * 0.55
    im = im * (1 - shadow) + np.array([58, 30, 30], np.float32) / 255 * shadow

    # Body, with the hands bent up and down by a soft warp
    bk = z / (BODY_SCALE / fb.BODY_SCALE)
    b_img = cv2.remap(BODY, xx, yy + BUMP * lift * 1.25, cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    place(im, b_img, bk, bk, 0, BW / 2, BH, feet_x, feet_y + jump)
    neck_y = feet_y + jump - (BH - NECK_IN_BODY) * bk

    # Head
    if name == "hook":
        hh, hw = NEUTRAL.shape[:2]
        place(im, NEUTRAL, bk, bk * sy, rot, hw / 2, hh, feet_x, neck_y + 8 * z)
    else:
        key = "smug" if name == "day1" else "furious"
        head = HEADS[key]
        hh, hw = head.shape[:2]
        f = (610 if key == "smug" else 740) * z / hw
        place(im, head, f * sx, f * sy, rot, FIT[key][2] * hw, FIT[key][1] * hh, feet_x, neck_y + 26 * z)

    if name == "day1":
        place(im, bills_layer(t, (z, px, 0), True), 1, 1, 0, 0, 0, 0, 0)

    # Caption pops in on a soft spring and then holds perfectly still
    cap, cy = CAPS[name]
    s = 1 + 0.16 * math.exp(-8 * tau) * math.cos(14 * tau) if tau < 0.8 else 1.0
    place(im, cap, s, s, 0, W / 2, cy, W / 2, cy)
    im = np.clip(im * GRAIN, 0, 1)
    return (im * 255 + 0.5).astype(np.uint8)


total = int(BEATS[-1][2] * FPS)
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_path], stdin=subprocess.PIPE)
for n in range(total):
    enc.stdin.write(render(n).tobytes())
    if n % 30 == 0:
        print("frame", n, "of", total, flush=True)
enc.stdin.close()
enc.wait()
print("encoded", enc.returncode, flush=True)
