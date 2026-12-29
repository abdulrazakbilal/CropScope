"""Crop health from RGB only, using the Visible Atmospherically Resistant Index.

    VARI = (G - R) / (G + R - B)

Surviving crop = field minus detected gaps. The surviving area is cut into a grid; each cell gets a canopy VARI
(75th percentile of its pixels, so soil between the rows does not drag a healthy cell down) and is classed
healthy / stressed / dying by two thresholds (see config.py)."""
import cv2
import numpy as np
from scipy import ndimage as ndi
from . import config as C
from .common import draw_outline, location_name

HEALTHY, STRESSED, DYING, NONE = 2, 1, 0, -1
CLASS_NAMES = {HEALTHY: "healthy", STRESSED: "stressed", DYING: "dying"}
# VARI value -> colour (red = dying, yellow = stressed, green = healthy)
_STOPS_V = [-0.10, 0.00, 0.05, 0.10, 0.15, 0.25, 0.35]
_STOPS_RGB = np.array([(190, 30, 45), (225, 70, 40), (240, 120, 40), (245, 200, 60), (190, 215, 70),
                       (70, 170, 80), (20, 110, 60)], np.float32)
LEGEND_RANGE = (_STOPS_V[0], _STOPS_V[-1])


def vari_map(rgb_u8):
    """Per-pixel VARI in [-1, 1]; 0 where the denominator is ~0 (grey or very dark pixels)."""
    f = cv2.GaussianBlur(rgb_u8.astype(np.float32) / 255, (5, 5), 0)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    den = g + r - b
    ok = np.abs(den) > 0.02
    v = np.zeros_like(den)
    v[ok] = (g[ok] - r[ok]) / den[ok]
    return np.clip(v, -1, 1)


def colorize(values):
    flat = np.interp(values.ravel(), _STOPS_V, np.arange(len(_STOPS_V)))
    idx = np.clip(flat, 0, len(_STOPS_V) - 1)
    lo = np.floor(idx).astype(int)
    hi = np.minimum(lo + 1, len(_STOPS_V) - 1)
    t = (idx - lo)[:, None]
    return (_STOPS_RGB[lo] * (1 - t) + _STOPS_RGB[hi] * t).reshape(values.shape + (3,)).astype(np.uint8)


def classify(v):
    return HEALTHY if v >= C.HEALTHY_MIN else STRESSED if v >= C.STRESSED_MIN else DYING


def analyse_health(work_rgb, field, gap_mask):
    crop = field & ~gap_mask                      # surviving crop pixels
    v = vari_map(work_rgb)
    gh, gw = C.WORK_H // C.CELL, C.WORK_W // C.CELL
    cell_v = np.full((gh, gw), np.nan, np.float32)
    cls = np.full((gh, gw), NONE, np.int8)
    for j in range(gh):
        for i in range(gw):
            sl = (slice(j * C.CELL, (j + 1) * C.CELL), slice(i * C.CELL, (i + 1) * C.CELL))
            c = crop[sl]
            if c.mean() < C.MIN_CROP_FRAC:
                continue
            cell_v[j, i] = np.percentile(v[sl][c], C.CANOPY_PERCENTILE)
            cls[j, i] = classify(cell_v[j, i])
    scored = cls != NONE
    n = int(scored.sum())
    counts = {CLASS_NAMES[k]: int((cls == k).sum()) for k in CLASS_NAMES}
    pct = {k: round(100 * c / n, 1) if n else 0.0 for k, c in counts.items()}
    score = round(100 * (counts["healthy"] + 0.5 * counts["stressed"]) / n, 1) if n else None
    mean_v = round(float(np.nanmean(cell_v)), 3) if n else None

    zones = []
    for name, k in (("dying", DYING), ("stressed", STRESSED)):
        lab, m = ndi.label(cls == k)
        for q in range(1, m + 1):
            ys, xs = np.nonzero(lab == q)
            if len(ys) < 3:                       # ignore isolated 1-2 cell specks
                continue
            zones.append({"class": name, "area_pct": round(100 * len(ys) / max(n, 1), 1),
                          "cx": round(float((xs.mean() + .5) / gw), 4), "cy": round(float((ys.mean() + .5) / gh), 4),
                          "location": location_name((xs.mean() + .5) / gw, (ys.mean() + .5) / gh)})
    zones.sort(key=lambda z: (z["class"] != "dying", -z["area_pct"]))
    for k, z in enumerate(zones[:10], 1):
        z["no"] = k
    return {"cells": cls, "cell_vari": cell_v, "score": score, "mean_vari": mean_v, "counts": counts, "pct": pct,
            "zones": zones[:10], "crop_px": int(crop.sum()), "crop_mask": crop, "pixel_vari": v}


def health_overlay(work_rgb, health, gap, poly):
    """Smooth colour heat-map over the surviving crop; gaps outlined, rest of the photo left natural."""
    cv = health["cell_vari"]
    filled = np.where(np.isnan(cv), 0, cv)
    w = (~np.isnan(cv)).astype(np.float32)
    # normalised blur so unscored neighbours do not pull colours toward 0
    num = cv2.GaussianBlur(filled * w, (0, 0), 0.8)
    den = cv2.GaussianBlur(w, (0, 0), 0.8)
    smooth = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 0)
    big = cv2.resize(smooth.astype(np.float32), (C.WORK_W, C.WORK_H), interpolation=cv2.INTER_CUBIC)
    mask = cv2.resize(w, (C.WORK_W, C.WORK_H), interpolation=cv2.INTER_LINEAR)
    mask = cv2.GaussianBlur(mask, (0, 0), 6)[..., None] * 0.62
    out = (work_rgb * (1 - mask) + colorize(big) * mask).astype(np.uint8)
    cnts, _ = cv2.findContours(gap["mask"].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out, cnts, -1, (255, 255, 255), 2)
    draw_outline(out, poly)
    for z in health["zones"]:
        if z["class"] == "dying":
            pos = (int(z["cx"] * C.WORK_W) - 8, int(z["cy"] * C.WORK_H) + 8)
            cv2.putText(out, str(z["no"]), pos, cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 5)
            cv2.putText(out, str(z["no"]), pos, cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2)
    return out


def legend_png(w=600, h=36):
    vals = np.linspace(LEGEND_RANGE[0], LEGEND_RANGE[1], w, dtype=np.float32)
    bar = np.repeat(colorize(vals[None, :]), h, axis=0)
    from .common import png
    return png(bar)
