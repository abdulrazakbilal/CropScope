"""Later-stage plant health: leaf disease recognition with a ready-made Vision Transformer, plus a colour-based
estimate of damaged leaf area. The model is downloaded from Hugging Face (or read from models/leaf_vit)."""
import re

import cv2
import numpy as np
from PIL import Image

from . import config as C
from .knowledge import guide_key, lookup
from .vari import vari_map

CROPS = {"corn": "maize", "maize": "maize", "potato": "potato", "rice": "rice", "wheat": "wheat"}


class LeafClassifier:
    """Loads once. predict(PIL image) -> (labels, probabilities)."""

    def __init__(self, source=None):
        import torch
        from transformers import AutoModelForImageClassification
        src = str(source or (C.LEAF_LOCAL if C.LEAF_LOCAL.exists() else C.LEAF_MODEL_ID))
        self.torch = torch
        self.processor = None
        try:
            from transformers import AutoImageProcessor
            self.processor = AutoImageProcessor.from_pretrained(src)
        except Exception:
            pass                                    # fall back to plain ViT preprocessing below
        self.model = AutoModelForImageClassification.from_pretrained(src).eval()
        cfg = self.model.config
        self.labels = [cfg.id2label[i] for i in range(len(cfg.id2label))]
        self.size = getattr(cfg, "image_size", 224)

    def predict(self, pil):
        t = self.torch
        pil = pil.convert("RGB")
        if self.processor is not None:
            x = self.processor(images=pil, return_tensors="pt")["pixel_values"]
        else:
            a = np.asarray(pil.resize((self.size, self.size), Image.BILINEAR), np.float32) / 255
            x = t.from_numpy(((a - 0.5) / 0.5).transpose(2, 0, 1).copy())[None]
        with t.no_grad():
            p = t.softmax(self.model(pixel_values=x).logits, -1)[0].numpy()
        return self.labels, p


def parse_label(label):
    """'Corn___Common_rust' / 'Rice Leaf Blast' / 'Invalid' -> dict(crop, disease, healthy, invalid, pretty)."""
    words = [w for w in re.split(r"[\s_\-]+", label.lower()) if w]
    crop = next((CROPS[w] for w in words if w in CROPS), None)
    rest = [w for w in words if w not in CROPS and w != "healthy"]
    return {"crop": crop, "disease": " ".join(rest), "healthy": "healthy" in words, "invalid": "invalid" in words,
            "pretty": " ".join(w.capitalize() if w not in ("of",) else w for w in rest)}


def leaf_damage(rgb):
    """Rough share of the visible leaf that is yellow/brown instead of green (None if little leaf is visible).
    Leaf = saturated warm-to-green pixels (grey, white, black and blue backgrounds are ignored)."""
    h = 320 / max(rgb.shape[:2])
    small = cv2.resize(rgb, None, fx=min(h, 1), fy=min(h, 1), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_RGB2HSV)
    leaf = (hsv[..., 1] > 50) & (hsv[..., 2] > 40) & (hsv[..., 0] >= 8) & (hsv[..., 0] <= 95)
    if leaf.mean() < 0.15:
        return None
    bad = leaf & (vari_map(small) < C.STRESSED_MIN)
    return round(100 * float(bad.sum()) / float(leaf.sum()), 1)


def severity(damage):
    return None if damage is None else "Low" if damage < 5 else "Moderate" if damage < 20 else "High"


def nice_name(label):
    d = parse_label(label)
    crop = (d["crop"] or "").capitalize()
    if d["invalid"]:
        return "Not a leaf"
    return f"{crop} healthy".strip() if d["healthy"] else f"{crop} {d['pretty']}".strip()


def diagnose(name, pil, classifier):
    labels, p = classifier.predict(pil)
    order = np.argsort(-p)[:3]
    def entry(i):
        d = parse_label(labels[i])
        return {"name": nice_name(labels[i]), "pct": round(100 * float(p[i]), 1), "crop_key": d["crop"] or "",
                "healthy": d["healthy"], "invalid": d["invalid"],
                "guide_key": None if (d["healthy"] or d["invalid"]) else ".".join(guide_key(d["crop"] or "", d["disease"]) or ()) or None}
    top = [entry(i) for i in order]
    best = parse_label(labels[order[0]])
    conf = float(p[order[0]])
    crop = best["crop"] or ""
    guide = None if (best["healthy"] or best["invalid"]) else lookup(crop, best["disease"])
    if best["invalid"]:
        status, title = "invalid", "Not a clear leaf photo"
    elif conf < C.LEAF_LOW_CONF:
        status, title, guide = "uncertain", f"Unsure (best guess: {top[0]['name']})", None
    elif best["healthy"]:
        status, title = "healthy", f"{crop.capitalize() or 'Leaf'} leaf looks healthy"
    else:
        status, title = "diseased", f"{crop.capitalize()} {guide['name'] if guide else best['pretty']}".strip()
    damage = leaf_damage(np.asarray(pil.convert("RGB")))
    return {"name": name, "status": status, "diagnosis": title, "crop": crop.capitalize(),
            "confidence": round(100 * conf, 1), "top3": top, "damage_pct": damage,
            "severity": severity(damage) if status in ("diseased", "uncertain") else None, "advice": guide,
            "advice_key": top[0]["guide_key"] if guide else None, "crop_key": best["crop"] or ""}
