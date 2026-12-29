"""Save the leaf disease model next to the app so it also works without internet (do this the day before the review).
   python scripts/download_leaf_model.py                 -> wambugu71/crop_leaf_diseases_vit
   python scripts/download_leaf_model.py <other repo id> -> any Hugging Face image-classification model
Files go to backend/models/leaf_vit/ (several pieces under 100 MB). Delete that folder to go back to downloading from the internet."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import config as C

repo = sys.argv[1] if len(sys.argv) > 1 else C.LEAF_MODEL_ID
from huggingface_hub import snapshot_download
print("Downloading", repo, "...")
tmp = C.LEAF_LOCAL.parent / "leaf_vit_download"
snapshot_download(repo_id=repo, local_dir=tmp)
# keep only what the app needs, in pieces under 100 MB so the folder can also be committed to GitHub
from shard_leaf_model import shard
shard(tmp, C.LEAF_LOCAL)
import shutil
shutil.rmtree(tmp, ignore_errors=True)
from app.leaf import LeafClassifier
clf = LeafClassifier(C.LEAF_LOCAL)
print(f"OK. The model knows {len(clf.labels)} classes:")
for l in clf.labels:
    print("  -", l)
