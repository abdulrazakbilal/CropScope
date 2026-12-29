import cv2
import numpy as np
from . import config as C


def location_name(cx, cy):
    """cx, cy in 0..1 -> 'top-left', 'centre', ..."""
    v = "top" if cy < 1 / 3 else "bottom" if cy > 2 / 3 else ""
    h = "left" if cx < 1 / 3 else "right" if cx > 2 / 3 else ""
    return f"{v}-{h}".strip("-") if (v or h) else "centre"


def field_mask(poly, w, h):
    """Boolean mask of the field. poly = list of [x, y] in 0..1, or None for the whole image."""
    if not poly:
        return np.ones((h, w), bool)
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [(np.array(poly, np.float32) * [w, h]).astype(np.int32)], 1)
    return cv2.erode(m, np.ones((5, 5), np.uint8)).astype(bool)


def to_work_size(img_rgb):
    return cv2.resize(img_rgb, (C.WORK_W, C.WORK_H), interpolation=cv2.INTER_AREA)


def png(img_rgb):
    return cv2.imencode(".png", cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR))[1].tobytes()


def draw_outline(img, poly, color=(255, 255, 255)):
    if poly:
        h, w = img.shape[:2]
        cv2.polylines(img, [(np.array(poly) * [w, h]).astype(np.int32)], True, color, 3)
