"""All tunable settings in one place."""
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
GAP_WEIGHTS = Path(os.environ.get("CROPSCOPE_GAP_WEIGHTS", BASE / "models" / "unet_r34_best.pt"))

# Gap model (U-Net, ResNet34 encoder) was trained at this size.
MODEL_W, MODEL_H = 512, 384
# Everything the user sees (overlays, health grid) is produced at this size.
WORK_W, WORK_H = 1024, 768

MIN_PATCH_FRAC = 0.001      # gap patches smaller than 0.1 % of the field are ignored
PRIORITY_HIGH, PRIORITY_MED = 5.0, 1.0   # % of field: >=5 High, >=1 Medium, else Low

# VARI health grid and thresholds (VARI = (G - R) / (G + R - B))
CELL = 32                    # grid cell size in px at WORK size -> 32 x 24 cells
MIN_CROP_FRAC = 0.5          # a cell needs >= 50 % surviving-crop pixels to be scored
CANOPY_PERCENTILE = 75       # canopy VARI of a cell = this percentile of its pixels (ignores soil between rows)
HEALTHY_MIN = float(os.environ.get("CROPSCOPE_HEALTHY_MIN", 0.15))
STRESSED_MIN = float(os.environ.get("CROPSCOPE_STRESSED_MIN", 0.05))   # below this = dying

# Leaf disease model: Vision Transformer (ViT-tiny) from Hugging Face, covers maize, rice, wheat and potato.
LEAF_MODEL_ID = os.environ.get("CROPSCOPE_LEAF_MODEL", "wambugu71/crop_leaf_diseases_vit")
LEAF_LOCAL = BASE / "models" / "leaf_vit"        # used first if present (works offline)
LEAF_LOW_CONF = 0.60                             # below this the diagnosis is marked uncertain
MAX_LEAVES = 6

MAX_IMAGES = 6
MAX_FILE_MB = 25
ALLOWED_ORIGINS = ["http://localhost:4300", "http://127.0.0.1:4300"] + [
    o.strip() for o in os.environ.get("CROPSCOPE_ORIGINS", "").split(",") if o.strip()]
STATIC_DIR = Path(os.environ.get("CROPSCOPE_STATIC", BASE / "static"))        # built web page, served at /
SAMPLES_DIR = Path(os.environ.get("CROPSCOPE_SAMPLES", BASE.parent / "data" / "samples"))
DATA_DIR = Path(os.environ.get("CROPSCOPE_DATA", BASE.parent / "data"))
KEEP_REPORTS = 20            # finished analyses kept in memory
