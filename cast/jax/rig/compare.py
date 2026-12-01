# Renders the rig's neutral pose in the sheet's own coordinates and puts it beside, and over, the original drawing.
# Run: python compare.py <cast/jax dir> <out.png>
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import rig  # noqa: E402

sheet_dir, out = Path(sys.argv[1]), sys.argv[2]
X0, Y0, X1, Y1, K = 75, 135, 405, 810, 3
ref = cv2.imread(str(sheet_dir / "jax_sheet_1.jpg"))[Y0:Y1, X0:X1]
ref = cv2.resize(ref, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
h, w = ref.shape[:2]
cv = rig.draw(rig.Canvas(w, h, K, (X0, Y0)))
img = cv.result()
paper = np.full((h, w, 3), (207, 232, 244), np.uint8)
al = img[..., 3:].astype(np.float32) / 255
mine = (paper * (1 - al) + img[..., :3] * al).astype(np.uint8)
over = cv2.addWeighted(ref, 0.5, mine, 0.5, 0)
gap = np.full((h, 12, 3), 60, np.uint8)
cv2.imwrite(out, np.hstack((ref, gap, mine, gap, over)))
