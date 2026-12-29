"""Copy the 307 generated gap images into data/gap_dataset/images/ (they are not stored in git).
   python scripts/import_gap_dataset.py                       -> looks for 'Gap Dataset-1' and 'Gap Dataset-2' folders on D:\\ and in Downloads
   python scripts/import_gap_dataset.py "D:\\Final Project\\Gap Dataset-1" "D:\\Final Project\\Gap Dataset-2"
Only files whose name is in data/gap_dataset/manifest.csv (like 12_train.png) are copied."""
import csv, pathlib, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent / "data" / "gap_dataset"
DEST = ROOT / "images"


def find_folders():
    roots = [pathlib.Path("D:/"), pathlib.Path("D:/Final Project"), pathlib.Path.home() / "Downloads", pathlib.Path.home() / "Desktop",
             pathlib.Path.home() / "Documents"]
    found = []
    for r in roots:
        if r.exists():
            try:
                found += [p for p in list(r.glob("Gap Dataset*")) + list(r.glob("*/Gap Dataset*")) if p.is_dir()]
            except OSError:
                pass
    return sorted(set(found))


def run(folders):
    wanted = {r["file"] for r in csv.DictReader(open(ROOT / "manifest.csv", encoding="utf-8"))}
    DEST.mkdir(parents=True, exist_ok=True)
    copied = 0
    for f in folders:
        for p in pathlib.Path(f).rglob("*"):
            if p.is_file() and p.name in wanted and not (DEST / p.name).exists():
                shutil.copy2(p, DEST / p.name)
                copied += 1
    have = len([p for p in DEST.glob("*") if p.name in wanted])
    return copied, have, len(wanted)


if __name__ == "__main__":
    folders = [pathlib.Path(a) for a in sys.argv[1:]] or find_folders()
    if not folders:
        sys.exit("Could not find the 'Gap Dataset-1' / 'Gap Dataset-2' folders.\nRun again with their paths:\n"
                 '  python scripts\\import_gap_dataset.py "D:\\path\\Gap Dataset-1" "D:\\path\\Gap Dataset-2"')
    print("Looking in:", *folders, sep="\n  ")
    copied, have, total = run(folders)
    print(f"Copied {copied} new images. The dataset folder now has {have} of {total}.")
    if have < total:
        print("Some files are still missing: run scripts\\check_dataset.py to see which.")
