"""Run the pipeline over the gap dataset (or any folder) and save a results table, overlays and, if you have
ground-truth masks, accuracy numbers.

  python scripts/run_dataset.py                        # test split of data/gap_dataset, results in outputs/
  python scripts/run_dataset.py --split all --limit 20
  python scripts/run_dataset.py --folder "D:\\some\\photos" --split all

Masks (optional): masks/<same file name>.png, white = gap, black = field. Without them you still get gap % and health per image.
Writes outputs/results.csv, outputs/overlays/*.png and, with masks, outputs/metrics.csv and a summary on screen."""
import argparse, csv, pathlib, sys
import cv2
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import config as C, service as S
from app.gap import UNetDetector

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent / "data" / "gap_dataset"


def pixel_metrics(pred, gt):
    tp, fp, fn = int((pred & gt).sum()), int((pred & ~gt).sum()), int((~pred & gt).sum())
    if tp + fp + fn == 0:
        return dict(precision=1.0, recall=1.0, f1=1.0, iou=1.0)
    p, r = tp / max(tp + fp, 1), tp / max(tp + fn, 1)
    return dict(precision=p, recall=r, f1=2 * p * r / max(p + r, 1e-9), iou=tp / (tp + fp + fn))


def main(argv=None, detector=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default=str(ROOT))
    ap.add_argument("--split", choices=["test", "train", "all"], default="test")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default="outputs")
    a = ap.parse_args(argv)
    folder = pathlib.Path(a.folder)
    imgdir = folder / "images" if (folder / "images").exists() else folder
    maskdir = folder / "masks"
    manifest = {}
    if (folder / "manifest.csv").exists():
        manifest = {r["file"]: r for r in csv.DictReader(open(folder / "manifest.csv", encoding="utf-8"))}
    files = sorted(p for p in imgdir.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
    if a.split != "all":
        files = [p for p in files if p.stem.endswith("_" + a.split)]
    if a.limit:
        files = files[:a.limit]
    if not files:
        sys.exit(f"No images found in {imgdir} for split '{a.split}'. Check the folder with scripts/check_dataset.py.")
    out = pathlib.Path(a.out); (out / "overlays").mkdir(parents=True, exist_ok=True)
    det = detector or UNetDetector()
    rows, mrows = [], []
    for k, p in enumerate(files, 1):
        r = S.analyse_image(p.name, p.read_bytes(), None, det, keep_mask=True)
        m = manifest.get(p.name, {})
        rows.append({"file": p.name, "crop": m.get("crop", ""), "gap_type": m.get("gap_type", ""),
                     "gap_pct": r.gaps["gap_pct_of_field"], "n_patches": r.gaps["n_patches"],
                     "health_score": r.health["score"], "health_grade": r.health["grade"]})
        for kind in ("gaps", "health"):
            (out / "overlays" / f"{p.stem}_{kind}.png").write_bytes(r.pngs[kind])
        mp = maskdir / (p.stem + ".png")
        if mp.exists():
            gt = cv2.resize(cv2.imread(str(mp), 0), (C.WORK_W, C.WORK_H), interpolation=cv2.INTER_NEAREST) > 127
            met = pixel_metrics(r.gap_mask, gt)
            mrows.append({"file": p.name, "gt_gap_pct": round(100 * gt.mean(), 2), **{k_: round(v, 4) for k_, v in met.items()}})
        print(f"[{k}/{len(files)}] {p.name}: {r.gaps['gap_pct_of_field']}% bare, health {r.health['score']}")
    for name, data in (("results.csv", rows), ("metrics.csv", mrows)):
        if data:
            with open(out / name, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
    print(f"\nSaved {out / 'results.csv'} and {len(rows) * 2} overlay pictures in {out / 'overlays'}")
    if mrows:
        mean = {k: np.mean([m[k] for m in mrows]) for k in ("precision", "recall", "f1", "iou")}
        print(f"Accuracy on {len(mrows)} images with masks (pixel level): " + ", ".join(f"{k} {v:.3f}" for k, v in mean.items()))
    else:
        print("No masks found, so no accuracy numbers. Put black/white mask pictures in masks/ to get precision, recall, F1 and IoU.")
    return rows, mrows


if __name__ == "__main__":
    main()
