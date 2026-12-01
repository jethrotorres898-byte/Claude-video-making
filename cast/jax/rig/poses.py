# A library of key poses for the Jax rig, written in sheet units (absolute points are converted to offsets from
# the hip centre). Each pose is (rig parameters, head). Blend between them to animate (see blend()).
import numpy as np

import rig


def rel(p):
    return np.array(p, float) - rig.HIP


EVEN = {"arm_l": rig.ARM_EVEN, "arm_r": rig.ARM_EVEN}


DOWN = {**EVEN, "wrist_l": rel((200, 552)), "wrist_r": rel((280, 552)), "grip_l": "relaxed", "grip_r": "relaxed"}
POSES = {
    "shrug": ({}, "head_neutral"),
    "idle": (DOWN, "head_neutral"),
    "hands_up": ({**EVEN, "wrist_l": rel((150, 238)), "wrist_r": rel((330, 238)), "grip_l": "flat", "grip_r": "flat", "squash": 1.05}, "head_excited"),
    "wave": ({**DOWN, "wrist_r": rel((352, 268)), "grip_r": "flat", "hand_r": 0, "head_tilt": -6}, "head_excited"),
    "point": ({**DOWN, "wrist_r": rel((432, 392)), "grip_r": "point", "lean": 4, "head_tilt": 5}, "head_determined"),
    "fists_down": ({**EVEN, "wrist_l": rel((186, 540)), "wrist_r": rel((296, 540)), "grip_l": "fist", "grip_r": "fist", "squash": 0.94, "ankle_l": rel((168, 750)), "ankle_r": rel((306, 750))}, "head_furious"),
    "sad_slump": ({**DOWN, "lean": 7, "squash": 0.95, "head_tilt": 12, "head_shift": (5, 6)}, "head_sad"),
    "shocked_jump": ({**EVEN, "root": rig.HIP + (0, -70), "squash": 1.08, "wrist_l": rel((128, 300)), "wrist_r": rel((352, 300)), "grip_l": "flat", "grip_r": "flat", "ankle_l": rel((178, 712)), "ankle_r": rel((300, 712))}, "head_shocked"),
    "laugh_back": ({**EVEN, "lean": -10, "wrist_l": rel((196, 470)), "wrist_r": rel((300, 470)), "grip_l": "fist", "grip_r": "fist", "hand_l": 150, "hand_r": -150, "head_tilt": -10}, "head_joy_tears"),
    "hands_on_hips": ({**EVEN, "wrist_l": rel((200, 512)), "wrist_r": rel((292, 512)), "hand_l": 150, "hand_r": -150, "grip_l": "fist", "grip_r": "fist", "lean": -3}, "head_smug"),
    "thumbs_up": ({**DOWN, "wrist_r": rel((330, 400)), "grip_r": "thumb", "hand_r": -90, "head_tilt": 6}, "head_grinning"),
    "dizzy": ({**EVEN, "lean": -8, "head_tilt": 16, "wrist_l": rel((160, 520)), "wrist_r": rel((322, 500)), "grip_l": "relaxed", "grip_r": "relaxed"}, "head_dizzy"),
}


def _arc(va, vb, t, side):
    """Hands travel on an arc around the shoulder (angle and reach blended), never in a straight line."""
    sh = rig.SHOULDER[side] - rig.HIP
    da, db = np.asarray(va, float) - sh, np.asarray(vb, float) - sh
    aa, ab = np.arctan2(da[1], da[0]), np.arctan2(db[1], db[0])
    d = (ab - aa + np.pi) % (2 * np.pi) - np.pi
    ang = aa + d * t
    r = np.linalg.norm(da) * (1 - t) + np.linalg.norm(db) * t
    return sh + r * np.array([np.cos(ang), np.sin(ang)])


def blend(a, b, t):
    """Blend two pose dicts; switch-like fields (grips, bend choices) flip at the midpoint."""
    out = dict(rig.NEUTRAL)
    for k in out:
        va, vb = a.get(k, rig.NEUTRAL[k]), b.get(k, rig.NEUTRAL[k])
        if isinstance(va, str) or isinstance(vb, str):
            out[k] = va if t < 0.5 else vb
        elif k in ("wrist_l", "wrist_r"):
            out[k] = _arc(va, vb, t, k[-1])
        else:
            out[k] = np.asarray(va, float) * (1 - t) + np.asarray(vb, float) * t
    return out
