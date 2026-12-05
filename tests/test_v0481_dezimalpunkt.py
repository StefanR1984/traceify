"""OCR-Entflecken nach Auflösung: Dezimalpunkte grober Scans bleiben erhalten."""
from traceify.core.ocr import despeckle_area


def test_fleckflaeche_skaliert_mit_dpi():
    mm = 25.4
    assert despeckle_area(3, 300 / mm) == 3          # Plots: wie bisher
    assert despeckle_area(3, 600 / mm) == 3          # nie größer als die Einstellung
    assert despeckle_area(3, 200 / mm) == 1
    assert despeckle_area(3, 150 / mm) == 0          # 1–2-px-Punkt bleibt
    assert despeckle_area(3, 0) == 3                 # Auflösung unbekannt
