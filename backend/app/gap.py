"""Bald-spot (gap) detection. The U-Net (ResNet34) is the team's shared gap model; post-processing is CropScope's own."""
import cv2
import numpy as np
from scipy import ndimage as ndi
from . import config as C
from .common import location_name

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


class UNetDetector:
    """Loads the trained U-Net once; predict() maps a MODEL_H x MODEL_W RGB uint8 image to a bool gap mask."""

    def __init__(self, weights=C.GAP_WEIGHTS):
        if not weights.exists():
            raise FileNotFoundError(
                f"Gap model weights not found: {weights}\n"
                "Run: python scripts/get_weights.py <path to cropgap_backend.zip>  (or copy unet_r34_best.pt into backend/models/).")
        import torch
        import segmentation_models_pytorch as smp
        self.torch = torch
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        net = smp.Unet("resnet34", encoder_weights=None, in_channels=3, classes=1)
        net.load_state_dict(torch.load(weights, map_location="cpu"))
        self.net = net.to(self.dev).eval()

    def predict(self, img_rgb):
        t = self.torch
        x = (img_rgb.astype(np.float32) / 255 - MEAN) / STD
        x = t.from_numpy(x.transpose(2, 0, 1).copy())[None].to(self.dev)
        with t.no_grad():
            return t.sigmoid(self.net(x))[0, 0].cpu().numpy() > 0.5


def detect_gaps(work_rgb, field, detector):
    """work_rgb: WORK-size image, field: bool mask at WORK size.
    Returns dict(mask=bool WORK-size, patches=[...], gap_pct=float, field_px=int)."""
    small = cv2.resize(work_rgb, (C.MODEL_W, C.MODEL_H), interpolation=cv2.INTER_AREA)
    fs = cv2.resize(field.astype(np.uint8), (C.MODEL_W, C.MODEL_H), interpolation=cv2.INTER_NEAREST).astype(bool)
    fa = int(fs.sum())
    if fa < 0.05 * C.MODEL_W * C.MODEL_H:
        raise ValueError("The marked field is too small. Mark the real corners of the field.")
    m = (detector.predict(small) & fs).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    lab, n = ndi.label(m.astype(bool) & fs)
    keep = np.zeros(m.shape, bool)
    patches = []
    for i in range(1, n + 1):
        comp = lab == i
        area = int(comp.sum())
        if area < C.MIN_PATCH_FRAC * fa:
            continue
        keep |= comp
        ys, xs = np.nonzero(comp)
        pct = 100 * area / fa
        patches.append({
            "area_pct": round(pct, 2),
            "cx": round(float(xs.mean() / C.MODEL_W), 4), "cy": round(float(ys.mean() / C.MODEL_H), 4),
            "bbox": [round(float(xs.min() / C.MODEL_W), 4), round(float(ys.min() / C.MODEL_H), 4),
                     round(float((xs.max() + 1) / C.MODEL_W), 4), round(float((ys.max() + 1) / C.MODEL_H), 4)],
            "priority": "High" if pct >= C.PRIORITY_HIGH else "Medium" if pct >= C.PRIORITY_MED else "Low",
        })
    patches.sort(key=lambda p: -p["area_pct"])
    for k, p in enumerate(patches, 1):
        p["no"], p["location"] = k, location_name(p["cx"], p["cy"])
    full = cv2.resize(keep.astype(np.uint8), (C.WORK_W, C.WORK_H), interpolation=cv2.INTER_NEAREST).astype(bool)
    return {"mask": full & field, "patches": patches,
            "gap_pct": round(100 * int(keep.sum()) / fa, 2), "field_px": int(field.sum())}


def gap_overlay(work_rgb, gap, poly):
    """Orange shading + outline + numbers on the gaps."""
    from .common import draw_outline
    out = work_rgb.copy()
    m = gap["mask"]
    out[m] = (0.45 * out[m] + 0.55 * np.array([255, 110, 30])).astype(np.uint8)
    cnts, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(out, cnts, -1, (255, 255, 255), 2)
    draw_outline(out, poly)
    for p in gap["patches"]:
        pos = (int(p["cx"] * C.WORK_W) - 10, int(p["cy"] * C.WORK_H) + 10)
        cv2.putText(out, str(p["no"]), pos, cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 0), 6)
        cv2.putText(out, str(p["no"]), pos, cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 2)
    return out
