import re

import pytest

from app import i18n, shaped
from app import service as S
from fastapi.testclient import TestClient
from conftest import FakeLeaf, SoilDetector, make_field, to_png
from app.main import app


@pytest.fixture()
def client():
    app.state.detector = SoilDetector()
    app.state.leaf, app.state.leaf_error = FakeLeaf([.9, .02, .02, .03, .03]), ""
    with TestClient(app) as c:
        yield c


def test_every_text_exists_in_all_three_languages_with_the_same_placeholders():
    for key, v in i18n.STRINGS.items():
        assert set(v) == {"en", "te", "hi"}, key
        for lang in ("te", "hi"):
            if isinstance(v["en"], list):
                assert len(v[lang]) == len(v["en"]), key
                continue
            assert v[lang].strip(), key
            assert sorted(re.findall(r"\{(\w+)\}", v["en"])) == sorted(re.findall(r"\{(\w+)\}", v[lang])), (key, lang)


def test_every_guide_and_enum_key_the_code_needs_exists():
    from app.knowledge import GUIDE
    for (crop, d) in GUIDE:
        for f in ("name", "kind", "description", "treatment", "prevention"):
            assert f"guide.{crop}.{d}.{f}" in i18n.STRINGS
    for loc in ("top", "bottom", "left", "right", "centre", "top-left", "top-right", "bottom-left", "bottom-right"):
        assert f"loc.{loc}" in i18n.STRINGS
    for k in ("prio.High", "cls.dying", "cls.stressed", "grade.Good", "sev.Moderate", "badge.invalid"):
        assert k in i18n.STRINGS


def test_fonts_are_bundled():
    assert shaped.available()


@pytest.mark.parametrize("lang", ["te", "hi"])
def test_pdf_in_telugu_and_hindi(lang):
    a = S.run_analysis([("f.png", to_png(make_field()))], [None], "Plot A", SoilDetector(), S.Store())
    pdf = S.pdf_for(a, lang)
    assert pdf[:4] == b"%PDF" and len(pdf) > 50000 and pdf != a.pdf
    assert S.pdf_for(a, lang) is pdf                       # cached
    assert S.pdf_for(a, "xx") == a.pdf                     # unknown language: English


def test_leaf_texts_follow_the_language():
    info = {"status": "diseased", "diagnosis": "Maize Common rust", "crop_key": "maize", "severity": "Low", "advice_key": "maize.common rust",
            "top3": [{"name": "Maize Common rust", "crop_key": "maize", "healthy": False, "invalid": False, "guide_key": "maize.common rust"}]}
    assert i18n.leaf_texts(info, "en")["diagnosis"] == "Maize Common rust"
    assert i18n.leaf_texts(info, "te")["diagnosis"].startswith("మొక్కజొన్న")
    assert i18n.leaf_texts(info, "hi")["advice"]["treatment"][0]


def test_api_strings_report_lang_and_summaries(client, field_png):
    s = client.get("/api/strings")
    assert s.status_code == 200 and s.json()["hero.t1"]["te"]
    r = client.post("/api/analyze", files=[("images", ("f.png", field_png, "image/png"))], data={"boundaries": "[null]", "field_name": ""})
    body = r.json()
    assert set(body["images"][0]["summary"]) == {"en", "te", "hi"} and "%" in body["images"][0]["summary"]["te"]
    te = client.get(body["report_url"], params={"lang": "te"})
    en = client.get(body["report_url"])
    assert te.status_code == 200 and te.content[:4] == b"%PDF" and te.content != en.content
