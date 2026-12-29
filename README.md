# CropScope

AI-driven drone image analysis for early crop gap detection and crop health monitoring.
GPREC Kurnool, B.Tech CSE (AI & ML), major project. Guide: Dr. M. Abid Nayeemuddin.

Upload drone photos of a young crop and get (1) a map of bare patches to replant, (2) a VARI health map of the surviving plants.
Add leaf close-ups of growing plants for a disease check. Everything comes in a one-click PDF report.
FastAPI backend, Angular frontend (already built and served by the backend), PyTorch, OpenCV. Runs on a laptop CPU.

**Start here: [docs/USER_GUIDE.md](docs/USER_GUIDE.md)** (Windows, step by step, datasets, tests, sharing).
Datasets: [docs/DATASETS.md](docs/DATASETS.md). Review demo and likely questions: [docs/REVIEW_GUIDE.md](docs/REVIEW_GUIDE.md).


**Languages:** English, Telugu and Hindi (switch at the top right). The PDF report follows the chosen language. All words are in `backend/app/strings.json`.

## Quick start

Double-click **`start_cropscope.bat`**. It installs what is needed, finds the gap model weights in your Downloads folder (Abu Bakar's
`cropgap_backend.zip`), saves the leaf model, and opens http://127.0.0.1:8001. The first run takes 10 to 20 minutes; later runs take seconds.
In step 1 press **Choose from the gap dataset**, tick a few images, then press **Analyse and build report**. You can also upload your own photos.

## What it does

| Step | How |
|---|---|
| Gap detection | U-Net (ResNet34 encoder, `segmentation-models-pytorch`) marks bare ground. Specks are removed, each patch is measured against the field area, located and given a priority (High >= 5 % of field, Medium >= 1 %, else Low). |
| Crop health | **VARI = (G - R) / (G + R - B)** on RGB only. Surviving crop = field minus gaps, cut into a 32 px grid. A cell's canopy VARI is the 75th percentile of its pixels (soil between rows is ignored); healthy >= 0.15, stressed 0.05 to 0.15, dying < 0.05. Score = 100 x (healthy + 0.5 x stressed) / scored cells. Stressed and dying areas become numbered attention zones. |
| Disease check (growing plants) | Leaf close-ups go to a ready-made **Vision Transformer**, `wambugu71/crop_leaf_diseases_vit` (Hugging Face, MIT licence): maize, rice, wheat and potato leaf diseases or healthy. Each result has a confidence, a rough damaged-leaf-area estimate and a short treatment and prevention note. Low confidence and non-leaf photos are flagged, not guessed. |
| Report | Landscape A4 PDF (about 0.5 MB): summary cards, gap and health maps side by side, tables, leaf diagnosis page, method and limits. |
| Field boundary | Optional. Click the field corners so roads, bunds and neighbouring plots are ignored. |

## Folder layout

```
CropScope/
  backend/        FastAPI app: app/ (main, gap, vari, leaf, knowledge, report, service, i18n, shaped, datasets, config, strings.json), assets/fonts/ (Telugu, Hindi, Latin),
                  models/, scripts/, tests/, static/ (built web page)
  frontend/       Angular 22 source of the web page
  data/           gap_dataset/ (put the 307 images in images/), leaf_dataset/ (70 PlantDoc leaf photos by class), samples/ (3 demo fields), leaf_photos/
  docs/           USER_GUIDE.md, DATASETS.md, REVIEW_GUIDE.md
  start_cropscope.bat   <- double-click this to run everything
```

Scripts (in `backend/scripts`): `get_weights.py` (finds Abu Bakar's zip and pulls the gap model out of it), `download_leaf_model.py` (save the leaf model for
offline use, in pieces under 100 MB), `shard_leaf_model.py` (convert an existing leaf model folder the same way), `check_dataset.py`, `run_dataset.py` (batch run + accuracy when masks exist), `analyze_cli.py` (no web page),
`validate_vari.py` (check VARI against points you labelled), `make_samples.py` (redraw the demo pictures).

## API

| Method and path | Purpose |
|---|---|
| `POST /api/analyze` | `images` (0 to 6 drone files), `leaf_images` (0 to 6 leaf files; at least one file in total), `boundaries` (JSON list, one polygon or null per image), `field_name`. Returns results and URLs. |
| `GET /api/results/{id}/{n}/{original\|gaps\|health}.png`, `GET /api/results/{id}/leaf/{n}.png` | Result pictures and leaf thumbnails. |
| `GET /api/results/{id}/report.pdf?lang=en\|te\|hi` | The PDF, in English, Telugu or Hindi. |
| `GET /api/datasets`, `/api/datasets/{gap\|leaf}/file?name=`, `/thumb?name=` | The dataset pictures shown in the picker. |
| `GET /api/strings` | All page and report words in the three languages. |
| `POST /api/gaps`, `POST /api/health` | One image, one analysis only. |
| `GET /api/status` | Server and model check. |

Interactive docs: http://127.0.0.1:8001/docs

Settings (environment variables): `CROPSCOPE_GAP_WEIGHTS`, `CROPSCOPE_LEAF_MODEL`, `CROPSCOPE_HEALTHY_MIN`, `CROPSCOPE_STRESSED_MIN`,
`CROPSCOPE_ORIGINS`, `CROPSCOPE_STATIC`, `CROPSCOPE_SAMPLES`. Any Hugging Face image-classification model can replace the leaf model: labels are read
from it and matched by crop and disease name.

## Tests

Backend 55 tests (`cd backend`, `python -m pytest tests`), frontend 15 tests (`cd frontend`, `npm test -- --watch=false`).
App logic is tested with stand-ins for the two networks; separate tests build a small random U-Net and a small random Hugging Face model
and load them through the real loading code. No test can measure how accurate the trained weights are: use `scripts/run_dataset.py` with masks.

## Limits (say these in the review)

- The gap model finds large bare patches, not 2 to 6 missing plants in a row, and was trained on a small set of synthetic images. It has not
  been validated on real field photographs.
- VARI shows colour, not cause. Yellowing can be drought, nutrients, disease or growth stage; lighting also changes values. Thresholds are
  defaults to confirm against inspected plots.
- The leaf model was trained by its author. Its training photos may be cleaner than field photos; it only knows maize, rice, wheat and potato.
  Confirm with a local agriculture officer before spraying.
- Results are kept in memory (last 20 analyses) and vanish on restart. There is no login: do not expose it publicly with private photos.
