"""Lists the project's datasets (gap images, leaf photos) so the web page can offer them in a picker."""
import csv
import io
import json
import os
import threading
from pathlib import Path

from PIL import Image

from . import config as C

EXT = {".png", ".jpg", ".jpeg"}
GAP_DIR = C.DATA_DIR / "gap_dataset" / "images"
MANIFEST = C.DATA_DIR / "gap_dataset" / "manifest.csv"
LEAF_DIR = C.DATA_DIR / "leaf_dataset"
THUMBS = C.DATA_DIR / ".thumbs"


def _images(folder):
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in EXT) if folder.exists() else []


def _natural(name):
    head = name.split("_")[0]
    return (int(head) if head.isdigit() else 10 ** 9, name)


def gap_items():
    """Gap dataset images that are really in the folder, joined with manifest.csv. Falls back to the demo pictures."""
    meta = {}
    if MANIFEST.exists():
        meta = {r["file"]: r for r in csv.DictReader(open(MANIFEST, encoding="utf-8"))}
    files = sorted((p for p in _images(GAP_DIR)), key=lambda p: _natural(p.name))
    if files:
        items = []
        for p in files:
            m = meta.get(p.name, {})
            split = m.get("split") or (p.stem.rsplit("_", 1)[-1] if p.stem.endswith(("_train", "_test")) else "other")
            label = " | ".join(x for x in (f"#{m['id']}" if m.get("id") else p.stem, m.get("crop"), m.get("gap_type")) if x)
            items.append({"file": p.name, "label": label, "group": split, "path": p})
        return "dataset", items
    idx = C.SAMPLES_DIR / "index.json"
    if idx.exists():
        demo = json.loads(idx.read_text(encoding="utf-8")).get("drone", [])
        return "demo", [{"file": "demo/" + d["file"], "label": d["title"], "group": "demo", "path": C.SAMPLES_DIR / d["file"]}
                        for d in demo if (C.SAMPLES_DIR / d["file"]).exists()]
    return "empty", []


def leaf_items():
    items = []
    for p in _images(LEAF_DIR):
        cls = p.parent.name.replace("_", " ")
        items.append({"file": f"{p.parent.name}/{p.name}", "label": f"{cls} ({p.stem})", "group": cls, "path": p})
    return ("dataset" if items else "empty"), items


def listing():
    out = {}
    for kind, fn in (("gap", gap_items), ("leaf", leaf_items)):
        source, items = fn()
        groups = sorted({i["group"] for i in items})
        out[kind] = {"source": source, "count": len(items), "groups": groups,
                     "items": [{k: v for k, v in i.items() if k != "path"} for i in items]}
    out["gap"]["folder"] = str(GAP_DIR)
    out["leaf"]["folder"] = str(LEAF_DIR)
    return out


def resolve(kind, name):
    """Direct lookup (no full listing per request). Only image files inside the dataset folders are served."""
    if not isinstance(name, str) or not name or "\\" in name or ".." in name.split("/") or name.startswith("/"):
        return None
    if kind == "gap":
        if name.startswith("demo/"):
            if gap_items()[0] != "demo":
                return None
            base, rel = C.SAMPLES_DIR, name[5:]
        else:
            base, rel = GAP_DIR, name
    else:
        base, rel = LEAF_DIR, name
    p = base / rel
    try:
        ok = p.is_file() and p.suffix.lower() in EXT and p.resolve().is_relative_to(base.resolve())
    except OSError:
        ok = False
    return p if ok else None


def thumbnail(path: Path, size=280) -> bytes:
    THUMBS.mkdir(parents=True, exist_ok=True)
    key = f"{path.parent.name}_{path.stem}_{int(path.stat().st_mtime)}_{size}.jpg"
    cached = THUMBS / key
    if cached.exists():
        return cached.read_bytes()
    with Image.open(path) as im:
        im = im.convert("RGB")
        im.thumbnail((size, size))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80)
    try:                                   # write to a temp name first so a parallel request never reads half a file
        tmp = cached.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_bytes(buf.getvalue())
        os.replace(tmp, cached)
    except OSError:
        pass
    return buf.getvalue()
