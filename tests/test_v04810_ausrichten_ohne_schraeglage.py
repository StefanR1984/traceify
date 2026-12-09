"""Ohne bestimmbare Schräglage trotzdem an den Blattachsen ausrichten (0.48.10)."""
import math

from traceify.core.model import Line
from traceify.core.straighten import estimate_skew, straighten


def _streuende_linien():
    """Lange Linien mit Winkeln, die über ±4° streuen – keine Spitze mit ≥ 15 % der Länge."""
    ents = []
    for k, deg in enumerate((-4.0, -3.0, -2.0, -1.0, 0.5, 1.5, 2.5, 3.5)):
        a = math.radians(deg)
        y = 100 + 60 * k
        ents.append(Line((100, y), (100 + 400 * math.cos(a), y + 400 * math.sin(a))))
    return ents


def test_ohne_schraeglage_wird_trotzdem_ausgerichtet():
    ents = _streuende_linien()
    assert estimate_skew(ents) is None
    assert straighten(ents, 1000, 1000) is None          # Rückgabe bleibt „nicht bestimmbar“
    flat = ents[4]                                       # 0,5° – innerhalb der Toleranz
    assert abs(flat.p1[1] - flat.p2[1]) < 1e-6
    steep = ents[0]                                      # −4° – bleibt schräg
    assert abs(steep.p1[1] - steep.p2[1]) > 1
