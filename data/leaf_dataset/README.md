# Leaf dataset (for the disease check)

Real field photos of maize and potato leaves, taken from the **PlantDoc** dataset (cropped version):
Singh, Jain, Jain, Kayal, Kumawat, Batra. "PlantDoc: A Dataset for Visual Plant Disease Detection", CoDS-COMAD 2020.
Source: https://github.com/pratikkayal/PlantDoc-Dataset  Licence: Creative Commons Attribution 4.0 (credit the authors when you use it).
Only 5 classes the leaf model knows are included, a few images each, **resized to at most 1024 px** to keep the project small.

```
data/leaf_dataset/
  Corn_Gray_leaf_spot/   Corn_leaf_blight/   Corn_rust_leaf/   Potato_leaf_early_blight/   Potato_leaf_late_blight/
```

Add more: any folder of images under `data/leaf_dataset/<class name>/` shows up in the web page's leaf picker.
To download more (full PlantDoc classes, and rice leaves) run from `backend`:  `python scripts\download_leaf_dataset.py`
