# Review guide: demo script and likely questions

## Before you walk in (10 minutes early)

- [ ] Double-click `start_cropscope.bat`, wait for the green dot, keep the black window open.
- [ ] Do one full dry run: pick 1 gap image, **Mark field**, pick 1 clear leaf photo, analyse, download the PDF in English and in Telugu.
- [ ] Have the PDFs from that dry run saved on the desktop in case the laptop misbehaves.
- [ ] Charge the laptop; close other heavy programs (analysis uses the CPU).
- [ ] Know the limits (below). Quote only numbers you produced yourself.

## 5-minute demo

1. Open http://127.0.0.1:8001 (start it 10 minutes early; the first start is slow). Green dot = ready.
2. One sentence: "Drone photo in, replanting map, plant health map and a PDF report out."
3. Add your best real or generated gap image(s) (use **Choose from the gap dataset**). Mark the field on one photo to show how roads and
   bunds are ignored.
4. Add 2 leaf photos (maize or rice) and press **Analyse**.
5. Press **తెలుగు** to show the page and the report in Telugu (and Hindi): "farmers read their own language". Press English again.
6. Show the **gap map** (numbered orange patches, priority table), then the **health map** (red = dying, green = healthy) with the
   slider, then the **leaf diagnosis** card, then download the **PDF**.
7. Open the notebook with the training and test results (the gap model) and `outputs\metrics.csv` if you made masks.

## What is ours and what is not (be exact)

- Gap detection: Abu Bakar's trained U-Net (same model in both team projects). Our code does the cleaning, measuring, priorities, maps.
- Crop health: our VARI pipeline (no training), grid scoring and attention zones.
- Leaf disease: a pre-trained public model (`wambugu71/crop_leaf_diseases_vit`). We integrated it and wrote the advice notes.
- Backend, frontend, PDF report and tests are our own for this project.

## Likely questions

**Why a U-Net and not YOLOv8 as in the abstract?** Say what your team actually did. The U-Net marks bare ground as an area, which is what
replanting needs and what this dataset's masks describe. YOLOv8 counting of single seedlings (2 to 6 missing plants in a row) is the next step.

**Why is the dataset AI-generated?** No suitable public early-stage dataset for Indian crops; we needed controlled variety first.
It is a proof of concept; real-photo validation is the next phase.

**How is health computed?** VARI = (G - R) / (G + R - B) per pixel on the surviving crop (field minus gaps), 75th percentile per
32 px cell, thresholds 0.15 and 0.05, score = 100 x (healthy + 0.5 x stressed) / cells.

**How accurate is it?** Quote only numbers you produced: gap pixel precision/recall/F1/IoU from `run_dataset.py` on your masked test
images, and VARI accuracy from `validate_vari.py`. Do not quote the leaf model's published accuracy as ours.

**Limits?** Large patches only; synthetic training data; VARI shows colour, not cause; leaf model covers maize, rice, wheat, potato.

**Will farmers understand it?** The page, the plain-words summary, the disease advice and the PDF are in English, Telugu and Hindi, with
traffic-light colours. The wording still needs a check by native speakers, and a field trial with farmers is future work.

**Future work:** real field photos, YOLOv8 seedling counts and plant-stand maps, more crops for the leaf model, orthomosaic tiling.
