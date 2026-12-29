import io, os, sys
import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def make_field(w=1448, h=1086, seed=0):
    """Synthetic field: left half healthy green, top-right yellowish (stressed), bottom-right brown-green (dying),
    one bald soil patch in the lower-left. Rows are drawn as darker stripes so there is soil between rows."""
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), np.float32)
    img[:] = (150, 105, 70)                                  # soil
    yy, xx = np.mgrid[0:h, 0:w]
    rows = (xx % 24) < 14                                    # crop rows
    green, yellow, brown = (60, 150, 55), (135, 165, 60), (130, 125, 60)
    img[rows & (xx < w // 2)] = green
    img[rows & (xx >= w // 2) & (yy < h // 2)] = yellow
    img[rows & (xx >= w // 2) & (yy >= h // 2)] = brown
    gap = (xx - w * 0.25) ** 2 + (yy - h * 0.75) ** 2 < (h * 0.14) ** 2
    img[gap] = (150, 105, 70)
    img += rng.normal(0, 4, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)


class SoilDetector:
    """Stand-in for the U-Net: a gap is a large area that is solid soil colour (rows leave soil stripes, so
    only a window that is almost entirely soil counts)."""
    def predict(self, img):
        import cv2
        soil = (np.abs(img.astype(np.int16) - np.array([150, 105, 70])).sum(-1) < 40).astype(np.float32)
        return cv2.blur(soil, (21, 21)) > 0.85


def to_png(arr):
    b = io.BytesIO(); Image.fromarray(arr).save(b, "PNG"); return b.getvalue()


@pytest.fixture(scope="session")
def field_png():
    return to_png(make_field())


LABELS = ["Corn Common Rust", "Corn Healthy", "Invalid", "Rice Leaf Blast", "Wheat Yellow Rust"]


class FakeLeaf:
    """Stand-in for the ViT: returns the probabilities it was given."""
    def __init__(self, probs):
        self.labels, self.p = LABELS, np.array(probs, np.float32)

    def predict(self, pil):
        return self.labels, self.p


def make_leaf(w=300, h=400, lesion=True):
    """Green leaf on a white background with an optional brown lesion."""
    img = np.full((h, w, 3), 245, np.uint8)
    img[40:h - 40, 60:w - 60] = (50, 150, 50)
    if lesion:
        img[150:230, 100:180] = (140, 90, 40)
    return img
