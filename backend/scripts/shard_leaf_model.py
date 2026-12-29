"""Make the leaf model small enough to keep in GitHub.

GitHub refuses files over 100 MB and the leaf model is one 340 MB file. This script re-saves it as several ~90 MB pieces
(transformers loads them together, nothing else changes) into backend/models/leaf_vit/, so the model can be committed like any other file.

   python scripts/shard_leaf_model.py              -> converts the folder backend/models/leaf_vit you already have
Your old folder is kept as backend/models/leaf_vit_old (delete it when you are happy). download_leaf_model.py does this automatically."""
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import config as C


def shard(src, dst, size="90MB"):
    """Load the model in `src` and save a clean sharded copy in `dst`. Returns the list of files written."""
    from transformers import AutoImageProcessor, AutoModelForImageClassification
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    model = AutoModelForImageClassification.from_pretrained(str(src))
    try:
        proc = AutoImageProcessor.from_pretrained(str(src))
    except Exception:
        proc = None
    if dst.exists():
        shutil.rmtree(dst)
    model.save_pretrained(str(dst), max_shard_size=size, safe_serialization=True)
    if proc is not None:
        proc.save_pretrained(str(dst))
    return sorted(p.name for p in dst.iterdir())


def main(argv=None):
    models = C.LEAF_LOCAL.parent
    if not C.LEAF_LOCAL.exists():
        print("There is no backend/models/leaf_vit folder yet. Run scripts/download_leaf_model.py first.")
        return 1
    tmp, old = models / "leaf_vit_sharded", models / "leaf_vit_old"
    files = shard(C.LEAF_LOCAL, tmp)
    big = [p.name for p in tmp.iterdir() if p.stat().st_size > 95 * 10 ** 6]
    if big:
        print("Some pieces are still above 95 MB:", big)
        return 1
    if old.exists():
        shutil.rmtree(old)
    C.LEAF_LOCAL.rename(old)
    tmp.rename(C.LEAF_LOCAL)
    from app.leaf import LeafClassifier
    n = len(LeafClassifier(C.LEAF_LOCAL).labels)
    print(f"Done. {len(files)} files, the model still knows {n} classes. The old folder is now models/leaf_vit_old (you can delete it).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
