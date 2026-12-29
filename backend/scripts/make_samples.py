"""Draws the three demo drone photos in data/samples/ (procedural pictures, NOT real photographs or the team dataset).
   python scripts/make_samples.py"""
import pathlib
import cv2
import numpy as np

OUT = pathlib.Path(__file__).resolve().parent.parent.parent / "data" / "samples"
SOIL = np.array([150, 105, 70], np.float32)


def field(seed, patches=(), zones=(), w=1448, h=1086):
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), np.float32) + SOIL
    img += cv2.GaussianBlur(rng.normal(0, 14, (h, w, 3)).astype(np.float32), (0, 0), 6)       # soil texture
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xw = xx + 6 * np.sin(yy / 90.0 + seed)                                                         # slightly wavy rows
    rows = (xw % 26) < 15
    base = np.array([60, 150, 55], np.float32) + rng.normal(0, 8, (1, 1, 3))
    crop = np.zeros_like(img) + base
    for (x0, y0, x1, y1, colour) in zones:                                                         # stressed / dying areas
        crop[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = colour
    img[rows] = crop[rows]
    for (cx, cy, r) in patches:                                                                    # bare patches
        m = (xx - cx * w) ** 2 + (yy - cy * h) ** 2 < (r * h) ** 2
        img[m] = SOIL + rng.normal(0, 8, (int(m.sum()), 3))
    img += rng.normal(0, 5, img.shape)
    return np.clip(cv2.GaussianBlur(img, (3, 3), 0), 0, 255).astype(np.uint8)


SAMPLES = {
    "sample_field_1_bald_patches.jpg": field(1, patches=[(.30, .68, .16), (.72, .30, .09)]),
    "sample_field_2_stress_zones.jpg": field(2, patches=[(.22, .75, .10)],
                                              zones=[(.5, 0, 1, .5, (135, 165, 60)), (.5, .5, 1, 1, (130, 125, 60))]),
    "sample_field_3_healthy.jpg": field(3),
}
if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, img in SAMPLES.items():
        cv2.imwrite(str(OUT / name), cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
        print("wrote", OUT / name)
