"""CropScope API: gap detection (U-Net), VARI crop health and the PDF report.

    POST /api/analyze            images[] (drone) + leaf_images[] (close-ups) + boundaries (JSON) + field_name
                                 -> JSON with result image URLs and report URL
    GET  /api/results/{id}/{n}/{original|gaps|health}.png
    GET  /api/results/{id}/report.pdf
    POST /api/gaps               one image -> gap result only
    POST /api/health             one image -> VARI health result only
    GET  /api/status
"""
import base64
import mimetypes
import json
import logging
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import config as C
from . import datasets as D
from . import service as S

# Windows can map .js to text/plain through the registry, which makes browsers refuse the page's scripts
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
log = logging.getLogger("cropscope")
store = S.Store()


@asynccontextmanager
async def lifespan(app):
    if getattr(app.state, "detector", None) is None:
        from .gap import UNetDetector
        app.state.detector = UNetDetector()
        log.info("Gap model loaded")
    if not hasattr(app.state, "leaf"):
        app.state.leaf, app.state.leaf_error = None, ""
        try:
            from .leaf import LeafClassifier
            app.state.leaf = LeafClassifier()
            log.info("Leaf disease model loaded")
        except Exception as e:      # no internet and no local copy: the rest of the app still works
            app.state.leaf_error = str(e)[:300]
            log.warning("Leaf disease model not loaded: %s", e)
    yield


app = FastAPI(title="CropScope API", version="1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=C.ALLOWED_ORIGINS, allow_methods=["*"], allow_headers=["*"])


def _read(files: List[UploadFile]):
    out = []
    for f in files:
        if not f.filename:
            continue
        data = f.file.read(C.MAX_FILE_MB * 1024 * 1024 + 1)
        if len(data) > C.MAX_FILE_MB * 1024 * 1024:
            raise HTTPException(400, f"'{f.filename}' is larger than {C.MAX_FILE_MB} MB.")
        out.append((f.filename, data))
    return out


def _polys(raw: Optional[str], n: int):
    if not raw or not raw.strip():
        return [None] * n
    try:
        polys = json.loads(raw)
    except Exception:
        raise HTTPException(400, "boundaries must be JSON: a list with one polygon (or null) per image.")
    if not isinstance(polys, list) or len(polys) != n:
        raise HTTPException(400, "boundaries must have exactly one entry per image.")
    return [p if p else None for p in polys]


def _guard(fn, *a):
    try:
        return fn(*a)
    except S.UserError as e:
        raise HTTPException(400, str(e))


@app.get("/api/strings")
def strings():
    """All words of the web page and report in English, Telugu and Hindi."""
    from .i18n import STRINGS
    return JSONResponse(STRINGS, headers={"Cache-Control": "max-age=300"})


@app.get("/api/status")
def status():
    return {"status": "ok", "gap_model_loaded": getattr(app.state, "detector", None) is not None,
            "leaf_model_loaded": getattr(app.state, "leaf", None) is not None,
            "leaf_model_error": getattr(app.state, "leaf_error", ""), "max_leaves": C.MAX_LEAVES,
            "thresholds": {"healthy_min": C.HEALTHY_MIN, "stressed_min": C.STRESSED_MIN}, "max_images": C.MAX_IMAGES}


@app.post("/api/analyze")
def analyze(images: List[UploadFile] = File(default=[]), leaf_images: List[UploadFile] = File(default=[]),
            boundaries: Optional[str] = Form(None), field_name: str = Form("")):
    files, leaves = _read(images), _read(leaf_images)
    if not files and not leaves:
        raise HTTPException(400, "Upload at least one drone image or one leaf photo.")
    if len(files) > C.MAX_IMAGES or len(leaves) > C.MAX_LEAVES:
        raise HTTPException(400, f"Upload at most {C.MAX_IMAGES} drone images and {C.MAX_LEAVES} leaf photos at a time.")
    a = _guard(S.run_analysis, files, _polys(boundaries, len(files)), field_name, app.state.detector, store,
               leaves, getattr(app.state, "leaf", None))
    return S.public_json(a)


def _single(image: UploadFile, boundary: Optional[str]):
    files = _read([image])
    if not files:
        raise HTTPException(400, "Upload one drone image.")
    poly = _polys(f"[{boundary}]" if boundary else None, 1)[0]
    return _guard(S.analyse_image, files[0][0], files[0][1], poly, app.state.detector)


@app.post("/api/gaps")
def gaps_only(image: UploadFile = File(...), boundary: Optional[str] = Form(None)):
    r = _single(image, boundary)
    return {"name": r.name, **r.gaps, "overlay_png_base64": base64.b64encode(r.pngs["gaps"]).decode()}


@app.post("/api/health")
def health_only(image: UploadFile = File(...), boundary: Optional[str] = Form(None)):
    r = _single(image, boundary)
    return {"name": r.name, **r.health, "overlay_png_base64": base64.b64encode(r.pngs["health"]).decode()}


def _get(id_):
    a = store.get(id_)
    if a is None:
        raise HTTPException(404, "Result not found. It may have expired; run the analysis again.")
    return a


@app.get("/api/results/{id_}/report.pdf")
def report(id_: str, lang: str = "en"):
    a = _get(id_)
    return Response(S.pdf_for(a, lang), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="cropscope_report_{a.id}.pdf"'})


@app.get("/api/results/{id_}/leaf/{n}.png")
def leaf_thumb(id_: str, n: int):
    a = _get(id_)
    if not 0 <= n < len(a.leaves):
        raise HTTPException(404, "No such leaf photo.")
    return Response(a.leaves[n].thumb, media_type="image/png")


@app.get("/api/results/{id_}/{n}/{kind}.png")
def result_image(id_: str, n: int, kind: str):
    a = _get(id_)
    if kind not in ("original", "gaps", "health") or not 0 <= n < len(a.images):
        raise HTTPException(404, "No such image.")
    return Response(a.images[n].pngs[kind], media_type="image/png")


@app.get("/api/datasets")
def datasets():
    return D.listing()


def _dataset_path(kind: str, name: str):
    if kind not in ("gap", "leaf"):
        raise HTTPException(404, "Unknown dataset.")
    p = D.resolve(kind, name)
    if p is None:
        raise HTTPException(404, "No such file in the dataset.")
    return p


@app.get("/api/datasets/{kind}/file")
def dataset_file(kind: str, name: str):
    return FileResponse(_dataset_path(kind, name))


@app.get("/api/datasets/{kind}/thumb")
def dataset_thumb(kind: str, name: str):
    try:
        data = D.thumbnail(_dataset_path(kind, name))
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(422, "This file is not a readable image.")
    return Response(data, media_type="image/jpeg",
                    headers={"Cache-Control": "max-age=86400"})


# ---- web page and sample photos (last, so the /api routes above win) --------------------------------------------
if C.SAMPLES_DIR.exists():
    app.mount("/samples", StaticFiles(directory=C.SAMPLES_DIR), name="samples")

if C.STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=C.STATIC_DIR, html=True), name="web")
else:
    @app.get("/", include_in_schema=False)
    def home():
        return JSONResponse({"message": "CropScope API is running. The web page is not built here: use the Angular dev server "
                                        "(frontend, npm start) or copy the built page into backend/static. API docs: /docs"})
