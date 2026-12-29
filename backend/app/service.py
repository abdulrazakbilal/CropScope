"""Ties detection, VARI health and the report together; keeps finished analyses in memory."""
import datetime
import io
import threading
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

from . import config as C
from .common import field_mask, png, to_work_size
from .gap import detect_gaps, gap_overlay
from .leaf import diagnose
from .vari import analyse_health, health_overlay


class UserError(ValueError):
    """Problem with the user's input (becomes HTTP 400)."""


@dataclass
class ImageResult:
    name: str
    gaps: dict
    health: dict
    pngs: dict = field(repr=False)
    gap_mask: object = field(default=None, repr=False)   # only kept when keep_mask=True (scripts)


def grade(score):
    return None if score is None else "Good" if score >= 70 else "Fair" if score >= 40 else "Poor"


def read_rgb(name, data):
    try:
        return np.array(Image.open(io.BytesIO(data)).convert("RGB"))
    except Exception:
        raise UserError(f"'{name}' is not a readable image.")


def check_polygon(poly, label):
    if poly is None:
        return None
    ok = isinstance(poly, list) and len(poly) >= 3 and all(
        isinstance(p, (list, tuple)) and len(p) == 2 and all(isinstance(c, (int, float)) and 0 <= c <= 1 for c in p)
        for p in poly)
    if not ok:
        raise UserError(f"{label}: the field boundary needs at least 3 corners inside the image.")
    return poly


def analyse_image(name, data, poly, detector, keep_mask=False) -> ImageResult:
    work = to_work_size(read_rgb(name, data))
    poly = check_polygon(poly, name)
    fm = field_mask(poly, C.WORK_W, C.WORK_H)
    try:
        gap = detect_gaps(work, fm, detector)
    except ValueError as e:
        raise UserError(f"{name}: {e}")
    hl = analyse_health(work, fm, gap["mask"])
    gaps_pub = {"gap_pct_of_field": gap["gap_pct"], "n_patches": len(gap["patches"]), "patches": gap["patches"]}
    hl_pub = {"score": hl["score"], "grade": grade(hl["score"]), "mean_vari": hl["mean_vari"],
              "counts": hl["counts"], "pct": hl["pct"], "zones": hl["zones"],
              "thresholds": {"healthy_min": C.HEALTHY_MIN, "stressed_min": C.STRESSED_MIN}}
    pngs = {"original": png(work), "gaps": png(gap_overlay(work, gap, poly)),
            "health": png(health_overlay(work, hl, gap, poly))}
    return ImageResult(name, gaps_pub, hl_pub, pngs, gap["mask"] if keep_mask else None)


@dataclass
class LeafItem:
    info: dict
    thumb: bytes = field(repr=False)


def analyse_leaf(name, data, classifier) -> LeafItem:
    from .common import png as to_png
    import cv2
    rgb = read_rgb(name, data)
    info = diagnose(name, Image.fromarray(rgb), classifier)
    k = 360 / max(rgb.shape[:2])
    thumb = to_png(cv2.resize(rgb, None, fx=min(k, 1), fy=min(k, 1), interpolation=cv2.INTER_AREA))
    return LeafItem(info, thumb)


@dataclass
class Analysis:
    id: str
    field_name: str
    created: datetime.datetime
    images: list
    pdf: bytes = b""
    pdfs: dict = field(default_factory=dict)      # language -> PDF, built on first request
    leaves: list = field(default_factory=list)


class Store:
    def __init__(self, keep=C.KEEP_REPORTS):
        self._d, self._keep, self._lock = OrderedDict(), keep, threading.Lock()

    def add(self, a):
        with self._lock:
            self._d[a.id] = a
            while len(self._d) > self._keep:
                self._d.popitem(last=False)

    def get(self, id_):
        with self._lock:
            return self._d.get(id_)


def run_analysis(files, polys, field_name, detector, store, leaves=(), classifier=None):
    """files: [(name, bytes)] drone images, polys: [poly|None] same length, leaves: [(name, bytes)] leaf close-ups."""
    from .report import build_pdf
    if not files and not leaves:
        raise UserError("Add at least one drone photo or one leaf photo.")
    if leaves and classifier is None:
        raise UserError("The leaf disease model is not available. See the README, 'Leaf disease model'.")
    images = [analyse_image(n, d, p, detector) for (n, d), p in zip(files, polys)]
    leaf_items = [analyse_leaf(n, d, classifier) for n, d in leaves]
    a = Analysis(uuid.uuid4().hex[:12], field_name.strip(), datetime.datetime.now(), images, leaves=leaf_items)
    a.pdf = build_pdf(a, "en")
    a.pdfs["en"] = a.pdf
    store.add(a)
    return a


def pdf_for(a, lang):
    from .i18n import norm
    from .report import build_pdf
    lang = norm(lang)
    if lang not in a.pdfs:
        a.pdfs[lang] = build_pdf(a, lang)
    return a.pdfs[lang]


def public_json(a: Analysis):
    from . import i18n
    base = f"/api/results/{a.id}"
    return {"id": a.id, "field_name": a.field_name, "generated_at": a.created.isoformat(timespec="seconds"),
            "report_url": f"{base}/report.pdf",
            "images": [{"name": r.name, "gaps": r.gaps, "health": r.health, "summary": i18n.all_languages(lambda l, r=r: i18n.summary(r, l)),
                        "urls": {k: f"{base}/{i}/{k}.png" for k in ("original", "gaps", "health")}}
                       for i, r in enumerate(a.images)],
            "leaves": [{**l.info, "thumb_url": f"{base}/leaf/{i}.png",
                        "text": i18n.all_languages(lambda g, l=l: i18n.leaf_texts(l.info, g))} for i, l in enumerate(a.leaves)]}
