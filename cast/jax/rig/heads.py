# Cuts the creator's own head drawings out of the sheets, unchanged, for the code body to wear.
# Each head: the paper is removed with a soft edge (and the paper tint is taken back out of edge pixels so no pale
# fringe shows), the shoulder stubs under the chin are trimmed, and the art is enlarged 4x with light denoising and
# sharpening. Every head is scaled so its face matches the neutral one and pivots at the chin.
# Run: python heads.py <cast/jax dir> <out dir (heads/)>
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import trace_heads  # noqa: E402

UP = 4
PAPER = np.array([244, 232, 207], np.float32)  # RGB
NEUTRAL = ("jax_sheet_1.jpg", (105, 136, 364, 370), (247.0, 361.0), 72.5)


def cutout(img, box, cx, chin, r, neutral=False):
    x0, y0, x1, y1 = box
    crop = img[y0:y1, x0:x1]
    big = cv2.resize(crop, None, fx=UP, fy=UP, interpolation=cv2.INTER_LANCZOS4)
    big = cv2.bilateralFilter(big, 7, 24, 5)
    f = big.astype(np.float32)
    dist = np.linalg.norm(f - PAPER, axis=2)
    h, w = dist.shape
    # Paper reachable from the crop's edge is background; enclosed paper-coloured areas stay part of the drawing
    seed = (dist < 26).astype(np.uint8)
    pad = np.pad(seed, 1, constant_values=1)
    flood = np.zeros((h + 4, w + 4), np.uint8)
    cv2.floodFill(pad, flood, (0, 0), 2)
    bg = (pad[1:-1, 1:-1] == 2)
    zone = cv2.dilate(bg.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    soft = np.clip((dist - 16) / 34, 0, 1)
    alpha = np.where(zone, soft, 1.0).astype(np.float32)
    alpha[bg] = np.minimum(alpha[bg], soft[bg])
    # Keep only the head: drop anything not connected to it (labels, sparkles from neighbouring drawings)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((alpha > 0.5).astype(np.uint8), connectivity=8)
    if n > 1:
        main = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        keep = cv2.dilate((lab == main).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
        alpha *= keep
    # Trim the shoulder stubs: under the face, keep only what lies inside the round chin outline; side hair stays
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    sx, sy = xx / UP + x0, yy / UP + y0
    if neutral:
        fcx, fcy, keep_r = 248.0, 292.0, 74.5
    else:
        fcx, fcy, keep_r = cx, chin - (r - 3.0), r + 2.2
    # Stubs only sit right under the chin, so the trim stays narrow and never touches the side hair
    band = np.clip((0.62 * r - np.abs(sx - cx)) / 5, 0, 1)
    lower = sy > fcy + 0.7 * r
    outside = np.clip((np.hypot(sx - fcx, sy - fcy) - keep_r) / 1.2, 0, 1)
    alpha *= 1 - band * outside * lower
    # Take the paper tint back out of soft edge pixels
    a = alpha[..., None]
    fg = np.where(a > 0.02, (f - (1 - a) * PAPER) / np.maximum(a, 0.02), f)
    fg = np.clip(fg, 0, 255)
    # Light sharpening so the enlarged ink reads crisp
    blur = cv2.GaussianBlur(fg, (0, 0), 1.6)
    fg = np.clip(fg + 0.55 * (fg - blur), 0, 255)
    rgba = np.dstack((fg, alpha * 255)).astype(np.uint8)
    ys, xs = np.nonzero(alpha > 0.02)
    by0, by1, bx0, bx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = rgba[by0:by1, bx0:bx1]
    pivot_px = ((cx - x0) * UP - bx0, (chin + 2.5 - y0) * UP - by0)
    return rgba, pivot_px


def main():
    sheet_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    meta = {}
    sheet, box, pivot, r = NEUTRAL
    img = cv2.cvtColor(cv2.imread(str(sheet_dir / sheet)), cv2.COLOR_BGR2RGB)
    rgba, pv = cutout(img, box, pivot[0], pivot[1] - 2.5, r, neutral=True)
    cv2.imwrite(str(out / "neutral.png"), cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
    meta["neutral"] = {"pivot": [float(pv[0]), float(pv[1])], "scale": 1.0 / UP}
    for sheet, boxes in trace_heads.BOXES.items():
        img = cv2.cvtColor(cv2.imread(str(sheet_dir / sheet)), cv2.COLOR_BGR2RGB)
        for name, box in boxes.items():
            if name == "enraged":
                continue
            cx, chin, rr = trace_heads.face_geometry(img, box)
            rgba, pv = cutout(img, box, cx, chin, rr)
            cv2.imwrite(str(out / f"{name}.png"), cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA))
            meta[name] = {"pivot": [float(pv[0]), float(pv[1])], "scale": trace_heads.R_NEUTRAL / rr / UP}
            print(name, rgba.shape[:2])
    (out / "heads.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
