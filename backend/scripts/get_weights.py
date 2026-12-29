"""Put the gap-model weights (unet_r34_best.pt) into backend/models/.
   python scripts/get_weights.py                      -> looks for Abu Bakar's cropgap_backend.zip in Downloads and D:\\Projects
   python scripts/get_weights.py "<path to cropgap_backend.zip or to unet_r34_best.pt>"
Reads only the one file out of the zip (no need to unzip 430 MB)."""
import pathlib, shutil, sys, zipfile

DEST = pathlib.Path(__file__).resolve().parent.parent / "models"


def find_candidates():
    roots = [pathlib.Path.home() / "Downloads", pathlib.Path.home() / "Desktop", pathlib.Path("D:/Projects"),
             pathlib.Path("D:/"), DEST.parent.parent.parent]
    seen = []
    for r in roots:
        if not r.exists():
            continue
        for pat in ("cropgap_backend.zip", "*/cropgap_backend.zip", "*/*/cropgap_backend.zip", "unet_r34_best.pt", "*/unet_r34_best.pt"):
            try:
                seen += [p for p in r.glob(pat) if p.resolve() != (DEST / "unet_r34_best.pt").resolve()]
            except OSError:
                pass
    return seen


def extract(source):
    DEST.mkdir(exist_ok=True)
    out = DEST / "unet_r34_best.pt"
    source = pathlib.Path(source)
    if source.suffix == ".pt":
        shutil.copyfile(source, out)
    else:
        with zipfile.ZipFile(source) as z:
            hits = [n for n in z.namelist() if n.endswith("unet_r34_best.pt") and ".venv" not in n]
            if not hits:
                raise FileNotFoundError("unet_r34_best.pt was not found inside that zip.")
            with z.open(hits[0]) as src, open(out, "wb") as dst:
                shutil.copyfileobj(src, dst)
    return out


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    if len(sys.argv) == 2:
        src = sys.argv[1]
    else:
        found = find_candidates()
        if not found:
            sys.exit("Could not find Abu Bakar's cropgap_backend.zip automatically.\n"
                     "Copy unet_r34_best.pt into backend\\models\\ yourself, or run:\n"
                     '  python scripts\\get_weights.py "C:\\path\\to\\cropgap_backend.zip"')
        src = found[0]
        print("Found", src)
    res = extract(src)
    print("Done:", res, f"({res.stat().st_size / 1e6:.1f} MB)")
