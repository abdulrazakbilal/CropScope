import numpy as np
import pytest
from PIL import Image
from conftest import FakeLeaf, make_leaf
from app import leaf as L
from app.knowledge import lookup


@pytest.mark.parametrize("label,crop,disease,healthy,invalid", [
    ("Corn___Common_rust", "maize", "common rust", False, False),
    ("Rice Leaf Blast", "rice", "leaf blast", False, False),
    ("Wheat Healthy", "wheat", "", True, False),
    ("Invalid", None, "invalid", False, True),
])
def test_parse_label(label, crop, disease, healthy, invalid):
    d = L.parse_label(label)
    assert (d["crop"], d["disease"], d["healthy"], d["invalid"]) == (crop, disease, healthy, invalid)


def test_guide_lookup_handles_naming_variants():
    assert lookup("maize", "common rust")["name"] == "Common rust"
    assert lookup("maize", "grey leaf spot")["name"] == "Gray leaf spot"
    assert lookup("maize", "northern leaf blight")["name"].startswith("Leaf blight")
    assert lookup("wheat", "stripe rust")["name"].startswith("Yellow")
    assert lookup("rice", "something new") is None


def pil():
    return Image.fromarray(make_leaf())


def test_diagnose_statuses():
    d = L.diagnose("a.png", pil(), FakeLeaf([.9, .02, .02, .03, .03]))
    assert d["status"] == "diseased" and d["crop"] == "Maize" and d["advice"]["prevention"]
    assert L.diagnose("a.png", pil(), FakeLeaf([.02, .9, .02, .03, .03]))["status"] == "healthy"
    assert L.diagnose("a.png", pil(), FakeLeaf([.02, .02, .9, .03, .03]))["status"] == "invalid"
    u = L.diagnose("a.png", pil(), FakeLeaf([.35, .25, .1, .2, .1]))
    assert u["status"] == "uncertain" and u["advice"] is None


def test_damage_estimate():
    lesion, clean = L.leaf_damage(make_leaf()), L.leaf_damage(make_leaf(lesion=False))
    assert 4 < lesion < 40 and clean < 2
    assert L.leaf_damage(np.full((100, 100, 3), 240, np.uint8)) is None     # no leaf visible


def test_real_vit_loads_and_predicts(tmp_path):
    """Builds a small random ViT image classifier in the Hugging Face format and loads it through LeafClassifier,
    so the loading, preprocessing fallback and label handling are tested with the real library."""
    transformers = pytest.importorskip("transformers")
    from conftest import LABELS
    cfg = transformers.ViTConfig(hidden_size=64, num_hidden_layers=2, num_attention_heads=2, intermediate_size=128,
                                 image_size=224, patch_size=16, num_labels=len(LABELS),
                                 id2label=dict(enumerate(LABELS)), label2id={l: i for i, l in enumerate(LABELS)})
    transformers.ViTForImageClassification(cfg).save_pretrained(tmp_path)
    clf = L.LeafClassifier(source=tmp_path)
    labels, p = clf.predict(pil())
    assert labels == LABELS and p.shape == (5,) and abs(p.sum() - 1) < 1e-4
    assert L.diagnose("a.png", pil(), clf)["status"] in {"healthy", "diseased", "uncertain", "invalid"}


def test_real_unet_weights_roundtrip(tmp_path):
    """Saves a U-Net in the exact shape the team's weights use, then loads it through UNetDetector."""
    torch = pytest.importorskip("torch")
    smp = pytest.importorskip("segmentation_models_pytorch")
    from app.gap import UNetDetector
    path = tmp_path / "w.pt"
    torch.save(smp.Unet("resnet34", encoder_weights=None, in_channels=3, classes=1).state_dict(), path)
    det = UNetDetector(path)
    m = det.predict(np.random.randint(0, 255, (384, 512, 3), np.uint8))
    assert m.shape == (384, 512) and m.dtype == bool


def test_missing_unet_weights_message(tmp_path):
    from app.gap import UNetDetector
    with pytest.raises(FileNotFoundError, match="get_weights"):
        UNetDetector(tmp_path / "nope.pt")
