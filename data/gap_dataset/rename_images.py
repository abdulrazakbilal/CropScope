"""
Batch-renames a folder of generated images into {id}_{split}.png,
matching the 'id' and 'split' columns in gap_detection_synthetic_prompts.csv.

Assumes images were generated/saved in the same order as the prompt list
(oldest file = lowest id). Sorts by last-modified time as the order signal.

Usage:
    python rename_images.py "D:\Final Project\Gap Dataset-1" 1
    python rename_images.py "D:\Final Project\Gap Dataset-2" 151

The second argument is the STARTING id for that folder:
  - Gap Dataset-1 (prompts 1-150)   -> start id = 1
  - Gap Dataset-2 (prompts 151-300) -> start id = 151

IMPORTANT: if a folder has MORE files than its prompt range (e.g. Dataset-2
has 157 instead of 150), that's fine — ids will simply run past 300 (e.g.
151 to 307). Those extra ids won't have matching prompt text in the CSV
(which only defines ids 1-300), but the split (train/test) is still
computed consistently via the same every-5th-is-test rule, so the overall
train/test ratio stays the same. No need to delete anything.

A log file (_rename_log.csv) is written into the same folder afterward so
you can double check which original file became which numbered file.
"""

import sys
import csv
from pathlib import Path


def rename_folder(folder_path: str, start_id: int):
    folder = Path(folder_path)
    if not folder.is_dir():
        print(f"Not a folder: {folder}")
        sys.exit(1)

    exts = {".png", ".jpg", ".jpeg"}
    files = [f for f in folder.iterdir() if f.suffix.lower() in exts]

    if not files:
        print("No image files found in that folder.")
        sys.exit(1)

    # Sort by last-modified time -> best available proxy for generation order
    files.sort(key=lambda f: f.stat().st_mtime)

    print(f"Found {len(files)} images. Renaming starting at id {start_id}...")

    log_rows = []
    # Rename in two passes to avoid collisions if any target name already exists
    temp_names = []
    for i, f in enumerate(files):
        this_id = start_id + i
        tmp_path = folder / f"__tmp_{i}{f.suffix.lower()}"
        f.rename(tmp_path)
        temp_names.append((tmp_path, this_id, f.name))

    for tmp_path, this_id, original_name in temp_names:
        split = "test" if this_id % 5 == 0 else "train"
        new_name = f"{this_id}_{split}{tmp_path.suffix.lower()}"
        new_path = folder / new_name
        tmp_path.rename(new_path)
        log_rows.append((original_name, new_name, this_id, split))

    log_path = folder / "_rename_log.csv"
    with open(log_path, "w", newline="", encoding="utf-8") as lf:
        w = csv.writer(lf)
        w.writerow(["original_filename", "new_filename", "id", "split"])
        w.writerows(log_rows)

    print(f"Done. Renamed {len(files)} files.")
    print(f"IDs used: {start_id} to {start_id + len(files) - 1}")
    print(f"Log written to: {log_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print('Usage: python rename_images.py "<folder_path>" <start_id>')
        sys.exit(1)
    rename_folder(sys.argv[1], int(sys.argv[2]))
