# Motion test for the Jax rig: every frame is drawn from the skeleton, nothing is an image.
# Idle breathing and a blink, a crouch and a shocked jump, a wave, smug hands on hips, a furious stomp, back to the shrug.
# Run: python motion_test.py <out.mp4> [--stills t1,t2,... <dir>]
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import poses  # noqa: E402
import rig  # noqa: E402

W, H, FPS, K = 1080, 1920, 30, 2.2
P = poses.POSES
CROUCH = {**P["idle"][0], "root": rig.HIP + (0, 34), "squash": 0.88, "ankle_l": poses.rel((160, 748)), "ankle_r": poses.rel((318, 748)), "head_shift": (0, 6)}
LAND = {**P["shocked_jump"][0], "root": rig.HIP + (0, 30), "squash": 0.86, "ankle_l": poses.rel((165, 748)), "ankle_r": poses.rel((316, 748))}
WAVE_A = {**P["wave"][0], "wrist_r": poses.rel((384, 266)), "hand_r": 14}
WAVE_B = {**P["wave"][0], "wrist_r": poses.rel((350, 270)), "hand_r": -14}
STOMP = {**P["fists_down"][0], "root": rig.HIP + (0, 22), "squash": 0.86}

# (time, pose, head): the pose holds until the next key, blended over BLEND seconds with easing
KEYS = [
    (0.0, P["idle"][0], "head_neutral"),
    (1.15, CROUCH, "head_neutral"),
    (1.55, P["shocked_jump"][0], "head_shocked"),
    (2.15, LAND, "head_shocked"),
    (2.45, P["idle"][0], "head_shocked"),
    (2.85, WAVE_A, "head_excited"),
    (3.1, WAVE_B, "head_excited"),
    (3.35, WAVE_A, "head_excited"),
    (3.6, WAVE_B, "head_excited"),
    (3.95, P["hands_on_hips"][0], "head_smug"),
    (4.95, STOMP, "head_furious"),
    (5.25, P["fists_down"][0], "head_furious"),
    (6.15, P["shrug"][0], "head_neutral"),
]
END = 7.4
BLEND = {1.15: 0.35, 1.55: 0.16, 2.15: 0.1, 2.45: 0.3, 3.1: 0.22, 3.35: 0.22, 3.6: 0.22, 4.95: 0.14, 5.25: 0.3}


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def back_out(x, s=1.4):
    """Eases in and overshoots slightly before settling, for things that are thrown into place (arms, hands)."""
    x = min(max(x, 0.0), 1.0) - 1
    return 1 + x * x * ((s + 1) * x + s)


def pose_at(t, curve=ease):
    t = max(t, 0.0)
    i = max(j for j, k in enumerate(KEYS) if k[0] <= t)
    t0, pose, head = KEYS[i]
    if i == 0:
        return poses.blend(pose, pose, 0.0), head, t - t0
    prev = KEYS[i - 1][1]
    b = BLEND.get(t0, 0.28)
    return poses.blend(prev, pose, curve((t - t0) / b)), head, t - t0


def frame_pose(t):
    """Overlapping action: the body leads, the head trails by 2 frames and the arms by 3, so nothing moves in lockstep."""
    body, head, since = pose_at(t)
    late_arms, _, _ = pose_at(t - 3 / FPS, back_out)
    late_head, _, _ = pose_at(t - 2 / FPS)
    for k in ("wrist_l", "wrist_r", "hand_l", "hand_r", "grip_l", "grip_r", "arm_l", "arm_r"):
        body[k] = late_arms[k]
    for k in ("head_tilt", "head_shift"):
        body[k] = late_head[k]
    # Breathing and a slow sway, always on
    body["squash"] = float(body["squash"]) * (1 + 0.012 * math.sin(t * 2.4))
    body["head_tilt"] = float(body["head_tilt"]) + 1.6 * math.sin(t * 1.3)
    # Hair lags the head's movement: follow the change in tilt and height
    nxt, _, _ = pose_at(t - 1 / FPS)
    body["hair_swing"] = float(np.clip((float(body["head_tilt"]) - float(nxt["head_tilt"])) * -2.5 - (float(np.asarray(body["root"])[1]) - float(np.asarray(nxt["root"])[1])) * 0.25, -9, 9))
    # Each face change is acted: squash down on the old face, swap, then stretch and settle
    keys_with_new_face = [k[0] for j, k in enumerate(KEYS) if j and k[2] != KEYS[j - 1][2]]
    for tc in keys_with_new_face:
        if tc - 0.12 <= t < tc:
            body["head_squash"] = 1 - 0.14 * ease((t - (tc - 0.12)) / 0.12)
        elif tc <= t < tc + 0.6:
            a = t - tc
            body["head_squash"] = 1 + 0.16 * math.exp(-7 * a) * math.cos(16 * a)
    # Blinks on the neutral face
    for tb in (0.8, 6.9):
        if tb <= t < tb + 0.16:
            body["blink"] = math.sin(math.pi * (t - tb) / 0.16)
    return body, head


def render(t):
    pose, head = frame_pose(t)
    origin = (rig.HIP[0] - (W / 2) / K, rig.HIP[1] - 1180 / K)
    cv = rig.Canvas(W, H, K, origin)
    rig.draw(cv, pose, head)
    img = cv.result().astype(np.float32)
    bg = np.empty((H, W, 3), np.float32)
    bg[:] = (207, 232, 244)
    bg *= GRAIN
    # Contact shadow that shrinks as he leaves the ground
    lift = max(0.0, rig.HIP[1] - float(np.asarray(pose["root"])[1]))
    sh = np.zeros((H, W), np.float32)
    feet_y = int(1180 + (750 - rig.HIP[1]) * K)
    cv2.ellipse(sh, (W // 2 + 30, feet_y), (int(230 * (1 - lift / 300)), int(26 * (1 - lift / 300))), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    sh = cv2.GaussianBlur(sh, (0, 0), 10)[..., None] * 0.3
    bg = bg * (1 - sh) + np.array([90, 110, 130], np.float32) * sh
    a = img[..., 3:] / 255
    return np.clip(bg * (1 - a) + img[..., :3] * a, 0, 255).astype(np.uint8)


GRAIN = (1 + 0.02 * cv2.GaussianBlur(np.random.default_rng(2).normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.8))[..., None]

if __name__ == "__main__":
    out = sys.argv[1]
    if "--stills" in sys.argv:
        i = sys.argv.index("--stills")
        d = Path(sys.argv[i + 2])
        d.mkdir(parents=True, exist_ok=True)
        for t in [float(x) for x in sys.argv[i + 1].split(",")]:
            cv2.imwrite(str(d / f"m_{t:05.2f}.png"), render(t))
        sys.exit(0)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = int(END * FPS)
    for f in range(n):
        enc.stdin.write(render(f / FPS).tobytes())
        if f % 30 == 0:
            print("frame", f, "of", n, flush=True)
    enc.stdin.close()
    print("encoded", enc.wait(), flush=True)
