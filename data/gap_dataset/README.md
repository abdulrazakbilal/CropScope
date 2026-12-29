# Gap dataset

**Put your images in `images/`** (this folder): all 307 files named like `1_train.png` ... `307_test.png`, from both
"Gap Dataset-1" (ids 1-150) and "Gap Dataset-2" (ids 151-307). They must already be renamed with `rename_images.py`.

```
data/gap_dataset/
  images/          <- 307 PNG files go here (only .gitkeep is here when you download the project)
  masks/           <- optional: black and white pictures, same file name, white = bare ground (for accuracy numbers)
  manifest.csv     307 rows: id, split, file, crop, soil, region, gap_type, severity_mode, altitude_m, original_filename
  prompts.csv      the 300 prompts used to generate the images
  prompts_tool.html  the copy-paste prompt page
  rename_images.py   renames generated images to {id}_{split}.png
```

Split rule: every 5th id is `test`, the rest `train` (246 train, 61 test).

Check that it is complete, from the `backend` folder:  `python scripts\check_dataset.py`
Run the pipeline over the test images:                 `python scripts\run_dataset.py`
The images are not stored in git (too large). Keep them in your shared Google Drive.
