# Traces parts of the creator's Jax sheets into clean vector shapes for the code rig (rig.py).
# Each part becomes layers of polygons (fill, hair, ink) in sheet units, relative to the part's pivot joint,
# so the rig can rotate, scale and bend them and draw them at any size.
# Run: python trace.py <cast/jax dir> <out parts.json>
import json
import sys
from pathlib import Path

import cv2
import numpy as np

U = 4  # tracing works on a 4x upscale, so edges come out smooth rather than pixel-stepped

# name: (sheet, crop box, pivot, cut boxes to remove (sheet coords), has hair)
PARTS = {
    # The neutral head, pivoting at the chin where the neck joins
    "head_neutral": ("jax_sheet_1.jpg", (105, 138, 362, 368), (247, 361), [(238, 363.5, 262, 368)], True),
    # Open palm-up hands from the shrug, pivoting at the wrist
    "hand_open_l": ("jax_sheet_1.jpg", (82, 398, 160, 466), (153, 432), [(150, 445, 160, 466)], False),
    "hand_open_r": ("jax_sheet_1.jpg", (324, 384, 400, 440), (333, 424), [(324, 432, 332, 440)], False),
    # Feet, pivoting at the ankle
    "foot_l": ("jax_sheet_1.jpg", (96, 736, 166, 792), (152, 748), [], False),
    "foot_r": ("jax_sheet_1.jpg", (246, 736, 322, 790), (257, 748), [], False),
}


def masks(crop):
    c = crop.astype(np.float32)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    lum = c.mean(axis=2)
    # Ink is a neutral near-black; the hair is about as dark but clearly brown, so tell them apart by hue
    ink = ((lum < 50) & ((r - b) < 22)) | (lum < 26)
    hair = ((r - b) >= 22) & (lum < 95) & (g < 115) & ~ink
    white = (lum > 236) & (b > 232)
    return ink, hair, white


def smooth_mask(m, sigma=1.3):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), sigma) > 0.5


def contours(m, box, pivot, min_area):
    found, hier = cv2.findContours(m.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    polys = []
    for c in found:
        if abs(cv2.contourArea(c)) < min_area:
            continue
        c = cv2.approxPolyDP(c, 0.7, True)[:, 0, :].astype(np.float32)
        pts = np.stack(((c[:, 0] + 0.5) / U + box[0] - pivot[0], (c[:, 1] + 0.5) / U + box[1] - pivot[1]), 1)
        polys.append(np.round(pts, 2).tolist())
    return polys


def trace(sheet_dir, name, spec, colors=0):
    sheet, box, pivot, cuts, has_hair = spec
    img = cv2.cvtColor(cv2.imread(str(sheet_dir / sheet)), cv2.COLOR_BGR2RGB)
    crop = img[box[1] : box[3], box[0] : box[2]]
    crop = cv2.resize(crop, None, fx=U, fy=U, interpolation=cv2.INTER_LANCZOS4)
    if colors:
        # Expression heads are traced by colour, so smooth away the sheet's compression noise first (edges are kept)
        crop = cv2.bilateralFilter(crop, 9, 40, 7)
    ink, hair, white = masks(crop)
    if not has_hair:
        hair[:] = False
    keep = np.ones(ink.shape, bool)
    for x0, y0, x1, y1 in cuts:
        keep[max(0, int((y0 - box[1]) * U)) : max(0, int((y1 - box[1]) * U)), max(0, int((x0 - box[0]) * U)) : max(0, int((x1 - box[0]) * U))] = False
    # Anti-aliased edges sit between the classes, so close small gaps before finding the main drawing
    fg = (ink | hair | white) & keep
    bridged = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool) & keep
    # Keep only the drawing connected to the biggest piece (drops lettering and stray ground)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(bridged.astype(np.uint8), connectivity=8)
    main = labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    # The silhouette with everything it encloses (eyes, mouth, paper gaps) filled; padding lets the flood go around
    pad = np.pad(~main, 2, constant_values=True).astype(np.uint8)
    cv2.floodFill(pad, None, (0, 0), 2)
    sil = (pad != 2)[2:-2, 2:-2]
    region = sil.copy()
    # Paper caught between hair spikes must stay paper, or it shows as a pale rim
    paperish = np.linalg.norm(crop.astype(np.float32) - np.array([244, 232, 207], np.float32), axis=2) < 30
    sil = sil & ~paperish
    region = region & ~paperish
    shrink = 7 if colors else 5
    sil = smooth_mask(cv2.erode(sil.astype(np.uint8), np.ones((shrink, shrink), np.uint8)).astype(bool), 1.6)
    hair_m = smooth_mask(hair & region, 1.2) if has_hair else None
    ink_m = smooth_mask(ink & region & keep, 1.0)
    layers = [{"kind": "fill", "polys": contours(sil, box, pivot, 30)}]
    if colors:
        lum = crop.astype(np.float32).mean(axis=2)
        # Hair: one clean shape in this head's own hair colour (red when furious), flecks inside it closed up
        hair_c = cv2.morphologyEx((hair & region).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8)).astype(bool) & region & ~ink
        # The face and everything else (tints, tears, blush, shading): a few colour groups
        body = region & ~ink & ~hair_c
        px = crop[body].astype(np.float32)
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
        _, lab, centers = cv2.kmeans(px, colors, None, crit, 3, cv2.KMEANS_PP_CENTERS)
        full = np.full(body.shape, -1, np.int32)
        full[body] = lab[:, 0]
        for k in np.argsort([-(lab == k).sum() for k in range(colors)]):
            if (lab == k).sum() < 0.01 * len(lab):
                continue
            m = smooth_mask(cv2.morphologyEx((full == k).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool), 1.4)
            polys = contours(m, box, pivot, 160)
            if polys:
                layers.append({"kind": "color", "rgb": [int(v) for v in centers[k]], "polys": polys})
        if hair_c.any():
            hp = hair & region
            layers.append({"kind": "color", "rgb": [int(v) for v in np.median(crop[hp], axis=0)], "polys": contours(smooth_mask(hair_c, 1.3), box, pivot, 60)})
            dark = hp & (lum < np.percentile(lum[hp], 28))
            if dark.any():
                layers.append({"kind": "color", "rgb": [int(v) for v in np.median(crop[dark], axis=0)], "polys": contours(smooth_mask(dark, 0.9), box, pivot, 25)})
        layers.append({"kind": "ink", "polys": contours(ink_m, box, pivot, 12)})
        return {"pivot": pivot, "layers": layers}
    if has_hair:
        layers.append({"kind": "hair", "polys": contours(hair_m, box, pivot, 40)})
        # The darker strands painted into the hair
        lum = crop.astype(np.float32).mean(axis=2)
        dark = smooth_mask(hair & region & (lum < 37), 0.9)
        light = smooth_mask(hair & region & (lum > 64), 0.9)
        layers.append({"kind": "hair_dark", "polys": contours(dark, box, pivot, 10)})
        layers.append({"kind": "hair_light", "polys": contours(light, box, pivot, 8)})
    layers.append({"kind": "ink", "polys": contours(ink_m, box, pivot, 12)})
    return {"pivot": pivot, "layers": layers}


if __name__ == "__main__":
    sheet_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
    parts = {name: trace(sheet_dir, name, spec) for name, spec in PARTS.items()}
    out.write_text(json.dumps(parts))
    for name, p in parts.items():
        print(name, [(l["kind"], len(l["polys"]), sum(len(q) for q in l["polys"])) for l in p["layers"]])
