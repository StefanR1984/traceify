"""Schmale gerasterte Wände (~1 mm, weniger als 4 Striche breit) als Wandband (0.48.9)."""
import cv2
import numpy as np

from traceify.core import bands

PPM = 300 / 25.4          # px je mm bei 300 dpi


def _bild():
    """Dünne Striche, eine gesprenkelte Wand (3 Strichbreiten, 25 mm lang)
    und ein gleich breiter, aber kompakter Klecks (Möbeldetail)."""
    img = np.full((600, 800), 255, np.uint8)
    for y in range(20, 580, 20):
        cv2.line(img, (450, y), (780, y), 0, 3)
    rng = np.random.default_rng(1)
    wall = np.zeros_like(img, bool)
    wall[100:400, 100:116] = True                    # 16 px × 300 px
    speck = rng.random(img.shape) < 0.12             # Raster: 12 % weiße Sprenkel
    img[wall & ~speck] = 0
    blob = np.zeros_like(img, bool)
    blob[470:505, 100:135] = True                    # 35 × 35 px
    img[blob & ~speck] = 0
    return img


def test_schmale_gerasterte_wand_wird_band():
    band = bands.find_bands(255 - _bild(), PPM)
    assert band[250, 108]                            # lange schmale Wand
    assert not band[487, 117]                        # kompakter Klecks bleibt Linienwerk
    assert not band[200, 600]                        # Striche bleiben Striche


def test_ohne_lockere_stufe_kein_band():
    """Gegenprobe: mit der alten Regel (nur ≥ 4 Strichbreiten) fällt die Wand durch."""
    old = bands.LOOSE_FACTOR
    try:
        bands.LOOSE_FACTOR = bands.STROKE_FACTOR
        assert not bands.find_bands(255 - _bild(), PPM)[250, 105]
    finally:
        bands.LOOSE_FACTOR = old
