import numpy as np
import pytest
from conftest import SoilDetector, make_field
from app import config as C, service as S, vari
from app.common import field_mask, to_work_size
from app.gap import detect_gaps


def test_vari_formula_and_safe_division():
    px = np.array([[[50, 150, 50], [128, 128, 128], [0, 0, 0]]], np.uint8)
    v = vari.vari_map(np.repeat(px, 10, axis=0).repeat(10, axis=1))
    assert v[5, 5] == pytest.approx((150 - 50) / (150 + 50 - 50), abs=0.05)   # green pixel
    assert abs(v[5, 15]) < 0.5 and v[5, 25] == 0                              # grey / black do not blow up


def test_gap_detection_finds_the_patch():
    work = to_work_size(make_field())
    g = detect_gaps(work, field_mask(None, C.WORK_W, C.WORK_H), SoilDetector())
    assert g["patches"] and g["patches"][0]["location"] in {"bottom-left", "bottom", "left"}
    assert 2 < g["gap_pct"] < 30


def test_health_classes_follow_the_colour_zones():
    work = to_work_size(make_field())
    fm = field_mask(None, C.WORK_W, C.WORK_H)
    g = detect_gaps(work, fm, SoilDetector())
    h = vari.analyse_health(work, fm, g["mask"])
    cls = h["cells"]; gh, gw = cls.shape
    left, tr, br = cls[: gh // 2, 2: gw // 2 - 2], cls[2: gh // 2 - 2, gw // 2 + 2:], cls[gh // 2 + 2: -2, gw // 2 + 2:]
    assert (left == vari.HEALTHY).mean() > 0.8
    assert (tr == vari.STRESSED).mean() > 0.6
    assert (br == vari.DYING).mean() > 0.6
    assert 0 < h["score"] < 100 and h["zones"]


def test_gap_cells_are_not_scored():
    work = to_work_size(make_field())
    fm = field_mask(None, C.WORK_W, C.WORK_H)
    g = detect_gaps(work, fm, SoilDetector())
    h = vari.analyse_health(work, fm, g["mask"])
    gh, gw = h["cells"].shape
    assert h["cells"][int(gh * .75), int(gw * .25)] == vari.NONE


def test_field_polygon_limits_analysis():
    work = to_work_size(make_field())
    poly = [[0.0, 0.0], [0.5, 0.0], [0.5, 0.5], [0.0, 0.5]]      # healthy quadrant only
    fm = field_mask(poly, C.WORK_W, C.WORK_H)
    g = detect_gaps(work, fm, SoilDetector())
    h = vari.analyse_health(work, fm, g["mask"])
    assert g["patches"] == [] and h["pct"]["healthy"] > 80


def test_tiny_field_rejected():
    work = to_work_size(make_field())
    with pytest.raises(ValueError):
        detect_gaps(work, field_mask([[0.1, 0.1], [0.2, 0.1], [0.2, 0.2]], C.WORK_W, C.WORK_H), SoilDetector())


def test_analyse_image_outputs(field_png):
    r = S.analyse_image("f.png", field_png, None, SoilDetector())
    assert set(r.pngs) == {"original", "gaps", "health"} and all(v[:4] == b"\x89PNG" for v in r.pngs.values())
    assert r.health["grade"] in {"Good", "Fair", "Poor"}


def test_bad_inputs():
    with pytest.raises(S.UserError):
        S.analyse_image("x.txt", b"hello", None, SoilDetector())
    with pytest.raises(S.UserError):
        S.check_polygon([[0, 0], [2, 2], [3, 3]], "x")


def test_pdf_builds(field_png):
    a = S.run_analysis([("f.png", field_png)] * 2, [None, None], "Plot A", SoilDetector(), S.Store())
    assert a.pdf[:4] == b"%PDF" and len(a.pdf) > 20000


def test_store_keeps_only_latest():
    s = S.Store(keep=2)
    for i in "abc":
        s.add(S.Analysis(i, "", None, []))
    assert s.get("a") is None and s.get("c") is not None


def test_validate_script(tmp_path):
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
    import validate_vari
    from conftest import to_png
    (tmp_path / "f.png").write_bytes(to_png(make_field()))
    rows = [{"image": "f.png", "x": .2, "y": .2, "label": "healthy"}, {"image": "f.png", "x": .8, "y": .2, "label": "stressed"},
            {"image": "f.png", "x": .8, "y": .8, "label": "dying"}]
    conf = validate_vari.evaluate(tmp_path, rows)
    assert np.trace(conf) == 3
