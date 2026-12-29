import json
import pytest
from fastapi.testclient import TestClient
from conftest import SoilDetector, FakeLeaf, to_png, make_field, make_leaf
from app.main import app


@pytest.fixture()
def client():
    app.state.detector = SoilDetector()
    app.state.leaf, app.state.leaf_error = FakeLeaf([.9, .02, .02, .03, .03]), ""
    with TestClient(app) as c:
        yield c


def up(png, name="f.png"):
    return ("images", (name, png, "image/png"))


def test_status(client):
    assert client.get("/api/status").json()["gap_model_loaded"] is True


def test_full_flow(client, field_png):
    r = client.post("/api/analyze", files=[up(field_png)], data={"field_name": "Plot A"})
    assert r.status_code == 200, r.text
    j = r.json()
    img = j["images"][0]
    assert img["gaps"]["n_patches"] >= 1 and img["health"]["score"] is not None
    for url in img["urls"].values():
        assert client.get(url).headers["content-type"] == "image/png"
    pdf = client.get(j["report_url"])
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


def test_two_images_with_boundaries(client, field_png):
    poly = [[0, 0], [0.5, 0], [0.5, 0.5], [0, 0.5]]
    r = client.post("/api/analyze", files=[up(field_png, "a.png"), up(field_png, "b.png")],
                    data={"boundaries": json.dumps([poly, None])})
    j = r.json()
    assert r.status_code == 200 and len(j["images"]) == 2
    assert j["images"][0]["gaps"]["n_patches"] == 0 and j["images"][1]["gaps"]["n_patches"] >= 1


def test_single_endpoints(client, field_png):
    f = {"image": ("f.png", field_png, "image/png")}
    assert client.post("/api/gaps", files=f).json()["n_patches"] >= 1
    assert "score" in client.post("/api/health", files=f, data={"boundary": "[[0,0],[1,0],[1,1],[0,1]]"}).json()


@pytest.mark.parametrize("files,data", [
    ([], {}),
    ([("images", ("x.txt", b"hello", "text/plain"))], {}),
    ([("images", ("f.png", to_png(make_field(200, 150)), "image/png"))], {"boundaries": "not json"}),
    ([("images", ("f.png", to_png(make_field(200, 150)), "image/png"))], {"boundaries": "[[[0,0],[9,9],[1,1]]]"}),
    ([("images", ("f.png", to_png(make_field(200, 150)), "image/png"))], {"boundaries": "[null, null]"}),
])
def test_bad_requests_are_400_or_422(client, files, data):
    assert client.post("/api/analyze", files=files or None, data=data).status_code in (400, 422)


def test_too_many_images(client):
    p = to_png(make_field(100, 80))
    assert client.post("/api/analyze", files=[up(p, f"{i}.png") for i in range(7)]).status_code == 400


def test_unknown_result_404(client):
    assert client.get("/api/results/nope/report.pdf").status_code == 404
    assert client.get("/api/results/nope/0/gaps.png").status_code == 404


def lf(png=None, name="l.png"):
    return ("leaf_images", (name, png or to_png(make_leaf()), "image/png"))


def test_status_reports_leaf_model(client):
    j = client.get("/api/status").json()
    assert j["leaf_model_loaded"] is True and j["max_leaves"] == 6


def test_drone_and_leaf_together(client, field_png):
    r = client.post("/api/analyze", files=[up(field_png), lf(), lf(name="m.png")], data={"field_name": "P"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert len(j["images"]) == 1 and len(j["leaves"]) == 2
    leaf = j["leaves"][0]
    assert leaf["status"] == "diseased" and "Common rust" in leaf["diagnosis"] and leaf["advice"]["treatment"]
    assert client.get(leaf["thumb_url"]).headers["content-type"] == "image/png"
    assert client.get(j["report_url"]).content[:4] == b"%PDF"


def test_leaf_only(client):
    r = client.post("/api/analyze", files=[lf()])
    assert r.status_code == 200 and r.json()["images"] == []
    assert client.get(r.json()["report_url"]).content[:4] == b"%PDF"


def test_leaf_model_missing_gives_clear_error(client):
    app.state.leaf = None
    r = client.post("/api/analyze", files=[lf()])
    assert r.status_code == 400 and "leaf disease model" in r.json()["detail"]


def test_too_many_leaves(client):
    assert client.post("/api/analyze", files=[lf(name=f"{i}.png") for i in range(7)]).status_code == 400


def test_leaf_thumb_404(client):
    assert client.get("/api/results/nope/leaf/0.png").status_code == 404


def test_web_page_and_samples_are_served(client, tmp_path):
    from app import config as C
    r = client.get("/")
    assert r.status_code == 200      # built page when backend/static exists, otherwise a JSON hint
    if C.SAMPLES_DIR.exists():
        idx = client.get("/samples/index.json").json()
        assert idx["drone"] and client.get("/samples/" + idx["drone"][0]["file"]).status_code == 200


def test_api_still_wins_over_static(client):
    assert client.get("/api/status").json()["status"] == "ok"


def test_dataset_listing_and_files(client, tmp_path, monkeypatch):
    from app import datasets as D
    gap, leaf = tmp_path / "gap_dataset", tmp_path / "leaf_dataset"
    (gap / "images").mkdir(parents=True); (leaf / "Corn_leaf_blight").mkdir(parents=True)
    (gap / "images" / "12_test.png").write_bytes(to_png(make_field(300, 200)))
    (gap / "images" / "3_train.png").write_bytes(to_png(make_field(300, 200)))
    (gap / "manifest.csv").write_text("id,split,file,crop,gap_type\n12,test,12_test.png,rice paddy,scattered\n3,train,3_train.png,maize,mixed\n")
    (leaf / "Corn_leaf_blight" / "a.jpg").write_bytes(to_png(make_leaf()))
    monkeypatch.setattr(D, "GAP_DIR", gap / "images"); monkeypatch.setattr(D, "MANIFEST", gap / "manifest.csv")
    monkeypatch.setattr(D, "LEAF_DIR", leaf); monkeypatch.setattr(D, "THUMBS", tmp_path / "thumbs")
    j = client.get("/api/datasets").json()
    assert j["gap"]["source"] == "dataset" and [i["file"] for i in j["gap"]["items"]] == ["3_train.png", "12_test.png"]
    assert j["gap"]["items"][1]["group"] == "test" and "rice paddy" in j["gap"]["items"][1]["label"]
    assert j["leaf"]["items"][0]["group"] == "Corn leaf blight"
    t = client.get("/api/datasets/gap/thumb", params={"name": "12_test.png"})
    assert t.status_code == 200 and t.headers["content-type"] == "image/jpeg"
    assert client.get("/api/datasets/leaf/file", params={"name": "Corn_leaf_blight/a.jpg"}).status_code == 200
    # the picked file can be analysed like an upload
    r = client.post("/api/analyze", files=[("images", ("12_test.png", client.get("/api/datasets/gap/file", params={"name": "12_test.png"}).content, "image/png"))])
    assert r.status_code == 200


def test_dataset_paths_cannot_escape(client):
    assert client.get("/api/datasets/gap/file", params={"name": "../../backend/app/main.py"}).status_code == 404
    assert client.get("/api/datasets/leaf/file", params={"name": "/etc/passwd"}).status_code == 404
    assert client.get("/api/datasets/other/file", params={"name": "x"}).status_code == 404


def test_dataset_demo_fallback_when_gap_folder_empty(client, tmp_path, monkeypatch):
    from app import datasets as D
    monkeypatch.setattr(D, "GAP_DIR", tmp_path / "none")
    j = client.get("/api/datasets").json()["gap"]
    assert j["source"] in ("demo", "empty")


def test_dataset_corrupt_image_and_demo_file(client, tmp_path, monkeypatch):
    from app import datasets as D
    img = tmp_path / "images"; img.mkdir()
    (img / "1_train.png").write_bytes(b"not an image")
    monkeypatch.setattr(D, "GAP_DIR", img); monkeypatch.setattr(D, "THUMBS", tmp_path / "t")
    assert client.get("/api/datasets/gap/thumb", params={"name": "1_train.png"}).status_code == 422
    assert client.get("/api/datasets/gap/file", params={"name": "demo/x.jpg"}).status_code == 404   # demo files only when no real images
    monkeypatch.setattr(D, "GAP_DIR", tmp_path / "empty")
    demo = client.get("/api/datasets").json()["gap"]["items"]
    if demo:
        assert client.get("/api/datasets/gap/file", params={"name": demo[0]["file"]}).status_code == 200
    assert client.get("/api/datasets/gap/file", params={"name": "..\\x.png"}).status_code == 404
