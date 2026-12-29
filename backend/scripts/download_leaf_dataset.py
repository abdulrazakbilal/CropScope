"""Download more leaf photos into data/leaf_dataset/ (needs internet).
   python scripts/download_leaf_dataset.py            -> PlantDoc corn/potato extras + 12 rice leaves per class
   python scripts/download_leaf_dataset.py --no-rice
PlantDoc (CC BY 4.0, real field photos): https://github.com/pratikkayal/PlantDoc-Dataset
Rice: Hugging Face dataset Project-AgML/rice_leaf_disease_classification (read through the public datasets-server API).
Check each dataset's licence before redistributing the photos."""
import json, pathlib, sys, urllib.parse, urllib.request

DEST = pathlib.Path(__file__).resolve().parent.parent.parent / "data" / "leaf_dataset"
PLANTDOC = "https://api.github.com/repos/pratikkayal/PlantDoc-Dataset/contents/"
PLANTDOC_CLASSES = ["Corn Gray leaf spot", "Corn leaf blight", "Corn rust leaf", "Potato leaf early blight", "Potato leaf late blight"]
RICE = "Project-AgML/rice_leaf_disease_classification"


def get(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": "cropscope"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if binary else json.loads(data)


def plantdoc(per_class=30):
    for c in PLANTDOC_CLASSES:
        out = DEST / c.replace(" ", "_"); out.mkdir(parents=True, exist_ok=True)
        listing = get(PLANTDOC + "train/" + urllib.parse.quote(c))
        n = 0
        for item in listing:
            if n >= per_class:
                break
            target = out / ("plantdoc_train_" + item["name"])
            if not target.exists():
                target.write_bytes(get(item["download_url"], binary=True))
                n += 1
        print(f"  {c}: {len(list(out.glob('*')))} files")


def rice(per_class=12):
    base = "https://datasets-server.huggingface.co/rows?dataset=" + urllib.parse.quote(RICE) + "&config=default&split=train"
    first = get(base + "&offset=0&length=1")
    names = first["features"][1]["type"]["names"]
    total = first["num_rows_total"]
    step = max(total // 6, 1)
    for k in range(0, total, step):
        rows = get(f"{base}&offset={k}&length={per_class}")["rows"]
        for r in rows:
            label = names[r["row"]["label"]].lstrip("0123456789").strip("_ ")
            out = DEST / ("Rice_" + label); out.mkdir(parents=True, exist_ok=True)
            target = out / f"rice_{r['row_idx']:05d}.jpg"
            if not target.exists():
                target.write_bytes(get(r["row"]["image"]["src"], binary=True))
        print(f"  rice rows from {k}")


if __name__ == "__main__":
    try:
        print("PlantDoc (maize, potato)..."); plantdoc()
        if "--no-rice" not in sys.argv:
            print("Rice leaves..."); rice()
    except Exception as e:
        sys.exit(f"Download failed: {e}\nCheck your internet connection and run again. What is already downloaded stays.")
    print("Done. Restart nothing: the picker in the web page lists the new photos on the next page load.")
