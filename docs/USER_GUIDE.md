# CropScope: complete guide (Windows)

Follow the steps in order. Every command goes in **Command Prompt** (press Start, type `cmd`, Enter).

## 0. What you need once

- **Python 3.10 to 3.13** (check: `python --version`). During install tick "Add Python to PATH".
- Internet for the first run (PyTorch and the leaf model are downloaded once).
- Node.js is **not** needed unless you want to change the web page.

## 1. Put the project in D:\Projects

1. Unzip `CropScope_final.zip` so you have `D:\Projects\CropScope\` with `backend`, `frontend`, `data`, `docs` inside.
2. **Gap model weights.** The project needs `unet_r34_best.pt` (98 MB, Abu Bakar's trained gap model) in `backend\models\`.
   You do not have to do anything if `cropgap_backend.zip` is still in your Downloads folder: the start file finds it and takes the one
   file it needs out of it. If it cannot find it, copy `unet_r34_best.pt` into `D:\Projects\CropScope\backend\models\` yourself,
   or run `python scripts\get_weights.py "C:\path\to\cropgap_backend.zip"` from the `backend` folder.

## 2. Start it (one double-click)

Double-click **`start_cropscope.bat`** in `D:\Projects\CropScope`. It
- creates a private Python environment and installs everything (first time only, 10 to 20 minutes, needs internet),
- finds the gap model weights (step 1.2),
- saves the leaf disease model next to the app so it works offline afterwards,
- starts the server and opens **http://127.0.0.1:8001** in your browser.

Keep the black window open while you use the app. The status dot in the top right should be green ("Analysis server ready").
To stop: close the black window. Next time: double-click again.

## 3. Try it in one minute

1. In step 1 press **Choose from the gap dataset**, tick 2 or 3 pictures and press **Add**. In step 2 press **Choose from the leaf dataset** and tick a leaf photo or two.
2. Press **Analyse and build report**.
3. Look at the **Gap map** and **Health map** (drag the slider to compare with the original), then press **Download PDF report**.

The gap dataset is the 307 generated images in `data\gap_dataset\images` (the batch file copies them there from `D:\Final Project\Gap Dataset-1` and `-2` if it finds them). The leaf dataset is in `data\leaf_dataset` (real PlantDoc maize and potato leaf photos). If a folder is empty the picker says so and shows where to copy the files. Your own photos can always be uploaded instead.

## 4. Use your own photos

- **Drone photos:** step 1, up to 6. If a photo shows roads, bunds or other plots, press **Mark field** and click around the planted
  area (at least 3 corners) so only the field is counted. Without marking, the whole picture is analysed.
- **Leaf close-ups:** step 2, up to 6, for growing plants (not seedlings). One leaf per photo, daylight, plain background.
  The model knows maize, rice, wheat and potato. Photos of other crops come back "uncertain".
- **Field name** is printed on the report. Photos only drone, only leaf, or both all work.

## 5. Where the datasets go

| What | Where | How |
|---|---|---|
| Gap dataset (307 synthetic images) | `D:\Projects\CropScope\data\gap_dataset\images\` | Copy both folders' PNGs there: `copy "D:\Final Project\Gap Dataset-1\*.png" D:\Projects\CropScope\data\gap_dataset\images\` and the same for Gap Dataset-2 |
| Optional gap masks (for accuracy) | `data\gap_dataset\masks\` | black and white PNG, same file name, white = bare ground |
| Your leaf test photos | `data\leaf_photos\` | upload them through the web page |

Check the gap dataset (from `backend`): `.venv\Scripts\python.exe scripts\check_dataset.py` (it says DATASET COMPLETE or lists what is missing).
Run the pipeline on the test images: `.venv\Scripts\python.exe scripts\run_dataset.py`. Results go to `backend\outputs\`
(`results.csv`, overlay pictures, and `metrics.csv` with precision, recall, F1 and IoU when masks exist).
More: `docs/DATASETS.md`.

## 6. Run the tests

```
cd D:\Projects\CropScope\backend
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest tests          # 43 tests
```
Frontend tests (needs Node 22.22.3 or newer): `cd ..\frontend`, `npm install`, `npm test -- --watch=false` (10 tests).

## 7. Change the web page (optional, needs Node)

`cd frontend`, `npm install`, `npm start` opens a live version at http://localhost:4300 (it talks to the backend on 8001).
To publish your changes into the backend: `npm run build`, then replace the folder `backend\static` with `frontend\dist\frontend\browser`.

## 8. Share it

- **GitHub (everything included):** a clone must run with nothing else to download, so the repo holds the gap weights (98 MB), the 307 images
  and the leaf model. GitHub refuses single files over 100 MB and the leaf model is one 340 MB file, so first split it (once, on the laptop
  that already ran the app): open a terminal in `CropScope\backend` and run `.venv\Scripts\python.exe scripts\shard_leaf_model.py`.
  It rewrites `models\leaf_vit` as four pieces of about 90 MB (the old copy stays as `models\leaf_vit_old`; delete it afterwards).
  Then, in the `CropScope` folder: `git init`, `git add .`, `git commit -m "CropScope final"`, create an empty repo on github.com,
  and run the `git remote add origin ...` and `git push -u origin main` lines it shows. The push is about 0.5 GB: allow some minutes.
  GitHub warns about files over 50 MB; ignore it. Anyone who clones the repo only double-clicks `start_cropscope.bat`.
- **Another laptop:** copy the whole `CropScope` folder (without the `backend\.venv` folder) and double-click `start_cropscope.bat`.
- Analyses are kept in memory (last 20) and disappear when the server restarts. There is no login, so do not put it on the open
  internet with private photos.

## 9. Problems

| Message or symptom | Fix |
|---|---|
| `Gap model weights not found` or "models\unet_r34_best.pt is missing" | Step 1.2 |
| Status dot red, "Server not reachable" | Backend window is closed or crashed: start it again |
| "The leaf disease model is not available" | Needs internet once, or run `scripts\download_leaf_model.py`. Check `http://127.0.0.1:8001/api/status` for `leaf_model_error` |
| The black window closes at once or shows an error | Run it from Command Prompt (`cd D:\Projects\CropScope`, `start_cropscope.bat`) and read the message |
| Port 8001 already in use | Close the other window, or start with `--port 8002` and open that address |
| `pip install` fails on torch | Update pip: `python -m pip install --upgrade pip`, try again. Python 3.14 may lack PyTorch builds: use 3.12 |
| Gap map marks roads or bunds | Use **Mark field** |
| Health map all red or all green | Different lighting changes VARI. Adjust `CROPSCOPE_HEALTHY_MIN` / `CROPSCOPE_STRESSED_MIN` (README) using `scripts\validate_vari.py` |


## Language: English, Telugu, Hindi
Use the three buttons at the top right of the page (English / తెలుగు / हिन्दी). The whole page, the plain-words summary, the disease advice and the PDF report follow the chosen language, and the choice is remembered. The PDF is made in the language selected when you press **Download PDF report**.

The words live in one file, `backend/app/strings.json` (every text has `en`, `te` and `hi`). To fix a word or add a language, edit that file and restart. Please have a Telugu speaker read the final text once.
