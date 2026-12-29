import csv, pathlib, sys
import cv2
import numpy as np
from conftest import SoilDetector, make_field, to_png

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import run_dataset  # noqa: E402


def build_folder(tmp_path):
    img, msk = tmp_path / "images", tmp_path / "masks"
    img.mkdir(); msk.mkdir()
    f = make_field(724, 543)
    for n in ("1_train.png", "5_test.png", "10_test.png"):
        (img / n).write_bytes(to_png(f))
    gt = np.zeros(f.shape[:2], np.uint8)
    yy, xx = np.mgrid[0:f.shape[0], 0:f.shape[1]]
    gt[(xx - f.shape[1] * .25) ** 2 + (yy - f.shape[0] * .75) ** 2 < (f.shape[0] * .14) ** 2] = 255
    cv2.imwrite(str(msk / "5_test.png"), gt)
    with open(tmp_path / "manifest.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "split", "file", "crop", "gap_type"]); w.writeheader()
        for i, (n, s) in enumerate([("1_train.png", "train"), ("5_test.png", "test"), ("10_test.png", "test")]):
            w.writerow(dict(id=i, split=s, file=n, crop="rice", gap_type="scattered"))
    return tmp_path


def test_run_dataset_with_masks(tmp_path):
    folder = build_folder(tmp_path)
    out = tmp_path / "out"
    rows, mrows = run_dataset.main(["--folder", str(folder), "--out", str(out)], detector=SoilDetector())
    assert [r["file"] for r in rows] == ["10_test.png", "5_test.png"]          # test split only
    assert len(mrows) == 1 and mrows[0]["iou"] > 0.6
    assert (out / "results.csv").exists() and (out / "metrics.csv").exists() and len(list((out / "overlays").iterdir())) == 4


def test_check_dataset_reports_missing(tmp_path, capsys, monkeypatch):
    folder = build_folder(tmp_path)
    (folder / "images" / "10_test.png").unlink()
    monkeypatch.setattr(sys, "argv", ["check_dataset.py", str(folder)])
    import runpy
    runpy.run_path(str(pathlib.Path(run_dataset.__file__).parent / "check_dataset.py"), run_name="__main__")
    text = capsys.readouterr().out
    assert "MISSING (1): 10_test.png" in text and "INCOMPLETE" in text


def test_get_weights_extracts_only_the_model(tmp_path, monkeypatch):
    import zipfile
    import get_weights
    z = tmp_path / "cropgap_backend.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("cropgap_backend/models/unet_r34_best.pt", b"real")
        f.writestr("cropgap_backend/.venv/lib/unet_r34_best.pt", b"wrong")
    monkeypatch.setattr(get_weights, "DEST", tmp_path / "models")
    out = get_weights.extract(z)
    assert out.read_bytes() == b"real"
    pt = tmp_path / "x" / "unet_r34_best.pt"; pt.parent.mkdir(); pt.write_bytes(b"direct")
    assert get_weights.extract(pt).read_bytes() == b"direct"


def test_shard_leaf_model_splits_and_still_loads(tmp_path):
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
    from transformers import ViTConfig, ViTForImageClassification
    from shard_leaf_model import shard
    from app.leaf import LeafClassifier
    cfg = ViTConfig(hidden_size=64, num_hidden_layers=2, num_attention_heads=2, intermediate_size=128, image_size=224, patch_size=16,
                    num_labels=3, id2label={0: "Corn___Common_rust", 1: "Corn___healthy", 2: "Invalid"}, label2id={"Corn___Common_rust": 0, "Corn___healthy": 1, "Invalid": 2})
    ViTForImageClassification(cfg).save_pretrained(tmp_path / "src")
    files = shard(tmp_path / "src", tmp_path / "dst", size="100KB")
    assert sum(f.endswith(".safetensors") for f in files) >= 2 and "model.safetensors.index.json" in files
    clf = LeafClassifier(tmp_path / "dst")
    assert clf.labels[0] == "Corn___Common_rust"
