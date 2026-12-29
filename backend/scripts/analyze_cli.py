"""Run the whole pipeline without the web app.   python scripts/analyze_cli.py field1.png field2.png --out report.pdf"""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app import service as S
from app.gap import UNetDetector

ap = argparse.ArgumentParser()
ap.add_argument("images", nargs="+")
ap.add_argument("--out", default="cropscope_report.pdf")
ap.add_argument("--name", default="")
a = ap.parse_args()
files = [(pathlib.Path(p).name, pathlib.Path(p).read_bytes()) for p in a.images]
res = S.run_analysis(files, [None] * len(files), a.name, UNetDetector(), S.Store())
pathlib.Path(a.out).write_bytes(res.pdf)
for r in res.images:
    print(f"{r.name}: {r.gaps['gap_pct_of_field']}% bare in {r.gaps['n_patches']} patch(es); "
          f"health {r.health['score']}/100 ({r.health['grade']})")
print("Report written to", a.out)
