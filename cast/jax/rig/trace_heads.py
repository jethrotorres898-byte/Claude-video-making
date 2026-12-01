# Traces every expression head on the creator's sheets into rig heads (added to parts.json).
# Each head is found inside a rough box: its face is the largest white area, the chin is the face's lowest point,
# and anything below the chin (shoulder stubs, labels) is dropped. Heads are scaled so every face has the same
# radius as the neutral one, and pivot at the chin, so they swap onto the body cleanly.
# Run: python trace_heads.py <cast/jax dir> <parts.json> [preview.png]
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import trace  # noqa: E402

BOXES = {
    "jax_sheet_1.jpg": {
        "smug": (382, 78, 522, 224), "smirking": (526, 78, 664, 224), "joy_tears": (664, 70, 806, 226), "furious": (810, 60, 965, 226),
        "overwhelmed": (526, 256, 670, 398), "smirk_wink": (820, 256, 964, 398),
        "in_love": (384, 426, 524, 566), "sleepy": (546, 420, 680, 566), "skeptical": (852, 426, 990, 566),
    },
    "jax_sheet_2.jpg": {
        "excited": (372, 76, 506, 226), "confused": (664, 76, 798, 226), "angry": (806, 76, 944, 226),
        "sad": (382, 252, 516, 398), "shocked": (524, 252, 660, 398), "disgusted": (666, 252, 804, 398), "determined": (810, 252, 948, 398),
        "exhausted": (386, 424, 524, 568), "dizzy": (546, 424, 684, 568), "panicked": (852, 424, 990, 568),
    },
    "jax_sheet_4.jpg": {
        "nervous": (282, 112, 428, 268), "grinning": (428, 112, 568, 268), "sick": (568, 112, 700, 272),
        "enraged": (282, 335, 434, 505), "crying": (556, 360, 694, 520), "shout": (700, 372, 838, 515),
        "depressed": (432, 590, 566, 742), "shocked_tears": (566, 590, 704, 742), "suspicious": (710, 590, 850, 742),
    },
}
R_NEUTRAL = 72.5


def face_geometry(sheet_img, box):
    crop = sheet_img[box[1] : box[3], box[0] : box[2]].astype(np.float32)
    lum = crop.mean(axis=2)
    # The face: anything light that isn't paper, so red, green and grey faces count too
    paper = np.array([244, 232, 207], np.float32)
    white = (lum > 95) & (np.linalg.norm(crop - paper, axis=2) > 22) & ~(((crop[..., 0] - crop[..., 2]) >= 22) & (lum < 95))
    n, labels, stats, cents = cv2.connectedComponentsWithStats(white.astype(np.uint8), connectivity=4)
    k = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    ys, xs = np.nonzero(labels == k)
    chin = ys.max() + box[1]
    cx = xs.mean() + box[0]
    widths = [np.ptp(xs[ys == y]) for y in np.unique(ys) if (ys == y).sum() > 3]
    r = max(widths) / 2 + 3.0
    return float(cx), float(chin), float(r)


def main():
    sheet_dir, parts_path = Path(sys.argv[1]), Path(sys.argv[2])
    parts = json.loads(parts_path.read_text())
    previews = []
    for sheet, boxes in BOXES.items():
        img = cv2.cvtColor(cv2.imread(str(sheet_dir / sheet)), cv2.COLOR_BGR2RGB)
        for name, box in boxes.items():
            cx, chin, r = face_geometry(img, box)
            pivot = (cx, chin + 2.5)
            cut = [(box[0], chin + 4.0, box[2], box[3])]
            spec = (sheet, box, pivot, cut, True)
            p = trace.trace(sheet_dir, "head_" + name, spec, colors=4)
            p["scale"] = R_NEUTRAL / r
            parts["head_" + name] = p
            print(name, "r", round(r, 1), "scale", round(p["scale"], 3), [(l["kind"], len(l["polys"])) for l in p["layers"]])
            previews.append((name, img[box[1] : box[3], box[0] : box[2]]))
    parts_path.write_text(json.dumps(parts))
    if len(sys.argv) > 3:
        tiles = [cv2.copyMakeBorder(cv2.resize(c, (150, 160)), 0, 20, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for _, c in previews]
        for t, (name, _) in zip(tiles, previews):
            cv2.putText(t, name, (4, 175), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
        rows = [np.hstack(tiles[i : i + 7] + [np.full_like(tiles[0], 255)] * (7 - len(tiles[i : i + 7]))) for i in range(0, len(tiles), 7)]
        cv2.imwrite(sys.argv[3], cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR))


if __name__ == "__main__":
    main()
