# Renders a model sheet of the code rig: every traced expression head on the code body, plus a set of poses.
# Run: python sheet.py <out_expressions.png> <out_poses.png>
import math
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import rig  # noqa: E402
import poses  # noqa: E402

PAPER = np.array([207, 232, 244], np.uint8)


def tile(pose, head, w=300, h=420, k=0.62, label=""):
    cv = rig.Canvas(w, h, k, (rig.HIP[0] - w / 2 / k, rig.HIP[1] - 300 / k))
    rig.draw(cv, pose, head)
    img = cv.result()
    al = img[..., 3:].astype(np.float32) / 255
    out = (np.full((h, w, 3), PAPER) * (1 - al) + img[..., :3] * al).astype(np.uint8)
    cv2.putText(out, label, (8, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 40, 40), 1, cv2.LINE_AA)
    return out


def grid(tiles, cols):
    rows = []
    for i in range(0, len(tiles), cols):
        row = tiles[i : i + cols]
        row += [np.full_like(tiles[0], 255)] * (cols - len(row))
        rows.append(np.hstack(row))
    return np.vstack(rows)


heads = [k for k in rig.PARTS if k.startswith("head_")]
def face_tile(head, w=230, h=250, k=0.95):
    cv = rig.Canvas(w, h, k, (rig.HEAD_PIVOT[0] - w / 2 / k, rig.HEAD_PIVOT[1] - 215 / k))
    rig.draw(cv, {}, head)
    img = cv.result()
    al = img[..., 3:].astype(np.float32) / 255
    out = (np.full((h, w, 3), PAPER) * (1 - al) + img[..., :3] * al).astype(np.uint8)
    cv2.putText(out, head[5:], (8, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (40, 40, 40), 1, cv2.LINE_AA)
    return out


import face  # noqa: E402

faces = [face_tile("head_" + e) for e in rig.HEAD_ART]
cv2.imwrite(sys.argv[1], grid(faces, 8))
pose_tiles = [tile(p, h, label=name) for name, (p, h) in poses.POSES.items()]
cv2.imwrite(sys.argv[2], grid(pose_tiles, 6))
