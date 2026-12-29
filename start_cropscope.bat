@echo off
REM Double-click to run CropScope. First run installs everything (10 to 20 minutes, needs internet). Later runs start in seconds.
cd /d "%~dp0backend"
if not exist .venv ( python -m venv .venv )
.venv\Scripts\python.exe -m pip install -q -r requirements.txt
if not exist models\unet_r34_best.pt (
  echo Looking for the gap model weights...
  .venv\Scripts\python.exe scripts\get_weights.py
)
if not exist models\unet_r34_best.pt (
  echo.
  echo The gap model file models\unet_r34_best.pt is missing. Copy it into %~dp0backend\models and run this again.
  pause
  exit /b 1
)
if not exist models\leaf_vit (
  echo Saving the leaf disease model for offline use ^(needs internet once^)...
  .venv\Scripts\python.exe scripts\download_leaf_model.py
)
if not exist ..\data\gap_dataset\images\*.png (
  echo Looking for your gap dataset images...
  .venv\Scripts\python.exe scripts\import_gap_dataset.py
)
echo.
echo CropScope is starting. The browser opens when it is ready. Keep this window open while you use it.
start "" /b .venv\Scripts\python.exe scripts\open_browser.py http://127.0.0.1:8001
.venv\Scripts\python.exe -m uvicorn app.main:app --port 8001
pause
