"""Check VARI health classes against points you inspected by eye.

Make a CSV  labels.csv  with columns:  image,x,y,label
  image = file name inside the folder, x and y = position 0..1 (left->right, top->bottom),
  label = healthy | stressed | dying
Run:  python scripts/validate_vari.py <folder_with_images> labels.csv
Prints accuracy and a confusion matrix (rows = your label, columns = VARI result)."""
import csv, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import config as C
from app.common import to_work_size
from app.service import read_rgb
from app.vari import CLASS_NAMES, classify, vari_map

NAMES = ["healthy", "stressed", "dying"]


def point_class(vmap, x, y, r=16):
    cx, cy = int(x * C.WORK_W), int(y * C.WORK_H)
    win = vmap[max(cy - r, 0):cy + r, max(cx - r, 0):cx + r]
    return CLASS_NAMES[classify(float(np.percentile(win, C.CANOPY_PERCENTILE)))]


def evaluate(folder, rows):
    cache, conf = {}, np.zeros((3, 3), int)
    for row in rows:
        name = row["image"]
        if name not in cache:
            p = pathlib.Path(folder) / name
            cache[name] = vari_map(to_work_size(read_rgb(name, p.read_bytes())))
        pred = point_class(cache[name], float(row["x"]), float(row["y"]))
        conf[NAMES.index(row["label"].strip().lower()), NAMES.index(pred)] += 1
    return conf


if __name__ == "__main__":
    folder, csv_path = sys.argv[1], sys.argv[2]
    conf = evaluate(folder, list(csv.DictReader(open(csv_path, encoding="utf-8"))))
    print("rows = your label, columns = VARI result  ", NAMES)
    print(conf)
    print(f"accuracy: {np.trace(conf) / max(conf.sum(), 1):.1%} on {conf.sum()} points")
