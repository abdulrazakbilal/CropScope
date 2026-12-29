# Datasets

## 1. Gap detection: the team's synthetic dataset (307 images)

- 5 crops (rice, cotton, groundnut, maize, sugarcane) x 3 soils x 4 South Indian states, flown at 6 to 9 m, with large bald
  patches and short in-row gaps. Generated with an AI image tool from `data/gap_dataset/prompts.csv`.
- Files are named `{id}_{split}.png`. Ids 1 to 150 come from Gap Dataset-1 and 151 to 307 from Gap Dataset-2. Every 5th id is
  test: **246 train, 61 test**. `manifest.csv` lists every file with its crop, soil, region and gap type.
- **Where it lives:** `data/gap_dataset/images/` (committed to git, so a clone has them). Copy both folders into it, then run `scripts\check_dataset.py`.
- Ids 301 to 307 have no prompt row (Dataset-2 had 157 images), which is fine.

**Say in the review:** the images are AI-generated and not real drone photographs, built as a structured proof of concept
(controlled variety of crop, soil, light and gap type). Planned next step: check the models on 15 to 20 real field photos.

### Getting accuracy numbers for the gap model

1. Pick the test images (ids ending in `_test`). Make a black and white copy of each: white where the ground is bare, black elsewhere
   (any paint tool; 15 to 20 images is enough for a review). Save into `data/gap_dataset/masks/` with the **same file name**.
2. From `backend`: `.venv\Scripts\python.exe scripts\run_dataset.py`
3. It prints precision, recall, F1 and IoU (pixel level) and writes `outputs\metrics.csv` per image.

Without masks it still writes `outputs\results.csv` (gap % and health per image) and overlay pictures to show the guide.

## 2. Crop health (VARI)

VARI needs no training data. To check the thresholds, label a few points by eye (healthy, stressed, dying) and run
`scripts\validate_vari.py` (see README).

## 3. Leaf disease (growing plants): ready-made model, public datasets for testing

The app uses a pre-trained model, so you do not train anything. For test photos and for the report's "datasets" section:

| Dataset | What it is | Link |
|---|---|---|
| PlantVillage (Kaggle "New Plant Diseases Dataset") | 38 classes, lab-style leaf photos, includes maize | https://www.kaggle.com/datasets/vipoooool/new-plant-diseases-dataset |
| PlantDoc | leaf photos taken in real fields, 13 crops | https://github.com/pratikkayal/PlantDoc-Dataset |
| Leaf-images (Hugging Face) | 44 classes including wheat nitrogen deficiency | https://huggingface.co/datasets/yusuf802/leaf-images |
| Cotton leaf disease dataset (Data in Brief, 2024) | 2137 images, 8 classes | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11424787/ |
| SugarcaneLD-BD | 638 field images, 4 sugarcane diseases | https://arxiv.org/html/2508.17107v1 |

Download a few photos of maize, rice or wheat leaves, keep them in `data/leaf_photos/`, and upload them in the web page.
Check the licence of each dataset before redistributing it.

The model itself, `wambugu71/crop_leaf_diseases_vit`, is on Hugging Face (MIT licence). Its authors do not state in the card what share of
its training photos were taken in fields, so test it on a few real photos before the review and tell the guide the result.

## Leaf dataset (kept in the project)
`data\leaf_dataset\<class name>\*.jpg`. Ships with 70 PlantDoc photos (maize gray leaf spot, leaf blight, rust; potato early and late blight). Wheat is not bundled. The web page's **Choose from the leaf dataset** button lists these folders by class.
