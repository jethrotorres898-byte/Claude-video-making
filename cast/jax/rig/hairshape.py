# Extracts Jax's hair as one clean vector silhouette (plus spike tips for strand lines) from the neutral sheet drawing.
# Only the shape is taken from the pixels; it's simplified into straight-edged spikes, so the hair draws crisp at any size.
# Run: python hairshape.py <cast/jax dir> <out hair.json>
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import trace  # noqa: E402

U = 6
BOX = (105, 138, 362, 368)
PIVOT = np.array([247.0, 361.0])
FACE = np.array([248.0, 292.0])  # face circle centre on the sheet
FACE_R = 71.0


def main():
    sheet_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    img = cv2.cvtColor(cv2.imread(str(sheet_dir / "jax_sheet_1.jpg")), cv2.COLOR_BGR2RGB)
    crop = img[BOX[1] : BOX[3], BOX[0] : BOX[2]]
    crop = cv2.resize(crop, None, fx=U, fy=U, interpolation=cv2.INTER_CUBIC)
    crop = cv2.bilateralFilter(crop, 9, 40, 9)
    ink, hair, white = trace.masks(crop)
    h, w = hair.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    sx, sy = xx / U + BOX[0], yy / U + BOX[1]
    d = np.hypot(sx - FACE[0], sy - FACE[1])
    # The whole head's silhouette (everything the drawing covers, gaps closed and holes filled)
    fg = cv2.morphologyEx((ink | hair | white).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    main = (lab == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    pad = np.pad(1 - main, 2, constant_values=1).astype(np.uint8)
    cv2.floodFill(pad, None, (0, 0), 2)
    sil = pad[2:-2, 2:-2] != 2
    # Hair = the silhouette outside the face circle (minus the bare chin outline), plus the bangs hanging inside it
    near_hair = cv2.dilate(hair.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool)
    ring = ink & (d > FACE_R - 7) & (d < FACE_R + 8) & ~near_hair
    bangs = (d <= FACE_R - 1) & (hair | (ink & cv2.dilate(hair.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)))
    m = ((sil & (d > FACE_R - 1) & ~ring) | bangs).astype(np.uint8)
    # Nothing hangs under the chin: below the face's lower half, only real brown hair counts
    chin = (sy > FACE[1] + 0.45 * FACE_R) & (np.abs(sx - FACE[0]) < 0.75 * FACE_R) & ~hair
    m &= ~chin.astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    m = np.isin(lab, [k for k in range(1, n) if stats[k, cv2.CC_STAT_AREA] > 2500]).astype(np.uint8)
    # Fill pinholes, then smooth so the outline is clean
    pad = np.pad(1 - m, 2, constant_values=1).astype(np.uint8)
    cv2.floodFill(pad, None, (0, 0), 2)
    holes = (pad[2:-2, 2:-2] == 0) & (m == 0)
    small = np.zeros_like(m)
    nh, hl, hs, _ = cv2.connectedComponentsWithStats(holes.astype(np.uint8), connectivity=4)
    for k in range(1, nh):
        if hs[k, cv2.CC_STAT_AREA] < 4000:
            small[hl == k] = 1
    m = np.maximum(m, small)
    m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.9) > 0.5).astype(np.uint8)
    found, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    polys = []
    for c in found:
        if abs(cv2.contourArea(c)) < 600:
            continue
        c = cv2.approxPolyDP(c, 1.4, True)[:, 0, :].astype(np.float32)
        pts = np.stack(((c[:, 0] + 0.5) / U + BOX[0], (c[:, 1] + 0.5) / U + BOX[1]), 1) - PIVOT
        polys.append(np.round(pts, 2).tolist())
    outer = max(polys, key=lambda p: abs(cv2.contourArea(np.array(p, np.float32))))
    # Spike tips: outline points that stick out furthest from the face centre, locally
    o = np.array(outer)
    c = FACE - PIVOT
    r = np.linalg.norm(o - c, axis=1)
    tips = [o[i].tolist() for i in range(len(o)) if r[i] > FACE_R * 1.1 and r[i] >= r[i - 1] and r[i] >= r[(i + 1) % len(o)] and r[i] - min(r[i - 2], r[(i + 2) % len(o)]) > 3]
    json.dump({"hair": polys, "tips": tips, "face": [float(c[0]), float(c[1]), FACE_R]}, open(out, "w"))
    print("hair polys", len(polys), "points", sum(len(p) for p in polys), "tips", len(tips))


if __name__ == "__main__":
    main()
