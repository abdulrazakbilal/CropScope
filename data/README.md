# data/

| Folder | What goes here |
|---|---|
| `gap_dataset/` | The team's 307 synthetic drone images for gap detection (**you copy them in**), plus `manifest.csv`, the prompts and the rename script. See `gap_dataset/README.md`. |
| `samples/` | Three demo field pictures (drawn by `backend/scripts/make_samples.py`, not real photographs). The picker shows them only while `gap_dataset/images` is empty. |
| `leaf_photos/` | Your own leaf close-ups for testing the disease check. Upload them through the web page. |

Full guide: `docs/DATASETS.md`.

| `leaf_dataset/` | 70 real leaf photos from PlantDoc (CC BY 4.0), one folder per disease class (maize and potato). The leaf picker reads this folder. Add more by dropping images into a class folder, or run `backend\scripts\download_leaf_dataset.py` (best effort, needs internet; adds rice). |
