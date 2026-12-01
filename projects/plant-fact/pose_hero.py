# The hero pose: Jax proudly holding the potted Venus flytrap up beside his face, other fist on his hip.
# Laid out at head size 300, then scaled about the head by K so the frame sits a little closer.
import paintman as pm

K = 1.1
ANCHOR = (470.0, 800.0)
DX = -30.0  # the whole figure sits a little left of centre, leaving room for the plant beside his head


def sc(p):
    return (ANCHOR[0] + (p[0] - ANCHOR[0]) * K + DX, ANCHOR[1] + (p[1] - ANCHOR[1]) * K)


D = 300 * K
H = sc((470, 800))
T = sc((465, 940))
SH_L, SH_R = sc((366, 979)), sc((564, 979))
WRIST_R = sc((800, 1027))  # palm flat under the pot, holding it up
WRIST_L = sc((322, 1132))  # fist on the hip
_c, _t, _b = sc((874, 888)), sc((874, 888)), sc((874, 1018))
POT = {"cx": _c[0], "top": _t[1], "bottom": _b[1], "w_top": 152 * K, "w_bot": 112 * K}
FEET = sc((475, 1735))


def pose():
    el_r, wr_r = pm.ik(SH_R, WRIST_R, 0.5 * D, 0.46 * D, (1.0, 1.0))
    el_l, wr_l = pm.ik(SH_L, WRIST_L, 0.5 * D, 0.46 * D, (-1.0, -0.2))
    return {
        "D": D, "H": H, "T": T, "turn": 0.55, "face": "laugh", "tint": "#ffd59a",
        "arm_l": (SH_L, el_l, wr_l), "arm_r": (SH_R, el_r, wr_r),
        "hand_l": ("fist", 1.25, 1), "hand_r": ("under", 0.0, 1),
        "leg_l": (sc((430, 1215)), sc((418, 1470)), sc((398, 1728))),
        "leg_r": (sc((502, 1215)), sc((530, 1470)), sc((548, 1726))),
    }


LOOK = {"hat": "hair", "hat_col": "#3a3036", "top_col": "#3f6b45", "apron": True, "apron_col": "#c9a46e"}
