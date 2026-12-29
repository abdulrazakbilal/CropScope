"""Check that the gap dataset folder is complete.   python scripts/check_dataset.py [dataset_folder]
Default folder: data/gap_dataset  (images go in its images/ subfolder; optional masks in masks/)."""
import csv, pathlib, sys
from PIL import Image

root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent.parent / "data" / "gap_dataset"
images = root / "images"
rows = list(csv.DictReader(open(root / "manifest.csv", encoding="utf-8")))
want = {r["file"]: r for r in rows}
have = {p.name for p in images.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg")}
missing, extra = sorted(set(want) - have), sorted(have - set(want))
bad = []
for n in sorted(have & set(want)):
    try:
        with Image.open(images / n) as im:
            im.verify()
    except Exception:
        bad.append(n)
ok = len(have & set(want)) - len(bad)
tr = sum(1 for n in have & set(want) if want[n]["split"] == "train")
te = sum(1 for n in have & set(want) if want[n]["split"] == "test")
masks = len(list((root / "masks").glob("*.png"))) if (root / "masks").exists() else 0
print(f"Folder: {images}")
print(f"Expected {len(want)} images ({sum(r['split'] == 'train' for r in rows)} train, {sum(r['split'] == 'test' for r in rows)} test)")
print(f"Found    {ok} good images ({tr} train, {te} test), {masks} mask files")
for label, items in (("MISSING", missing), ("NOT IN MANIFEST", extra), ("UNREADABLE", bad)):
    if items:
        print(f"{label} ({len(items)}):", ", ".join(items[:12]) + (" ..." if len(items) > 12 else ""))
print("DATASET COMPLETE" if not (missing or bad) else "DATASET INCOMPLETE: see the lists above")
