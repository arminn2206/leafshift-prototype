"""GrabCut leaf segmentation for the LeafShift prototype.

Copy this file into your Space root unchanged. The margin default (5)
was checked by Emin on 200 train photos. Do not tune anything here and
do not add a margin slider to the screen.

Pipeline: resize to 256 by 256, GrabCut with a centered rectangle inset
by the margin, keep definite + probable foreground, 5x5 elliptical
close then open, largest connected piece only, fill holes, leaf on
black. Mask under 5% or over 95%, an error, or an empty result is a
failure: the plain resized photo comes back with fallback=True.
"""

import cv2
import numpy as np
from PIL import Image


def grabcut_segment(pil_rgb, margin_pct=5):
    """Return (masked_pil_or_fallback, fallback_bool, mask_area_frac)."""
    pil256 = pil_rgb.resize((256, 256), Image.BILINEAR)
    img = cv2.cvtColor(np.asarray(pil256), cv2.COLOR_RGB2BGR)
    h, w = img.shape[:2]
    mx, my = int(w * margin_pct / 100), int(h * margin_pct / 100)
    mask = np.zeros((h, w), np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    cv2.setRNGSeed(0)  # GrabCut GMM init uses the global RNG; seed so every call is reproducible
    try:
        cv2.grabCut(img, mask, (mx, my, w - 2 * mx, h - 2 * my), bgd, fgd, 5, cv2.GC_INIT_WITH_RECT)
    except cv2.error:
        return pil256, True, 0.0
    m = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, kernel), cv2.MORPH_OPEN, kernel)
    n, lab, stats, _ = cv2.connectedComponentsWithStats((m > 0).astype(np.uint8), 8)
    if n <= 1:
        return pil256, True, 0.0
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    m = np.where(lab == largest, 255, 0).astype(np.uint8)
    nb, lab_b = cv2.connectedComponents((m == 0).astype(np.uint8), 4)
    border = set(np.unique(lab_b[0, :])) | set(np.unique(lab_b[-1, :])) | set(np.unique(lab_b[:, 0])) | set(np.unique(lab_b[:, -1]))
    holes = [c for c in range(1, nb) if c not in border]
    if holes:
        m[np.isin(lab_b, holes)] = 255
    frac = float((m > 0).mean())
    if frac < 0.05 or frac > 0.95:
        return pil256, True, frac
    arr = np.asarray(pil256).copy()
    arr[m == 0] = 0
    return Image.fromarray(arr), False, frac
