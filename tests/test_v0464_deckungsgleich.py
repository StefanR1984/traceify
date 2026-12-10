"""Deckungsgleiche Linien streichen."""
import pytest

from traceify.core.cad import drop_duplicates
from traceify.core.model import LAYER_DASHED, LAYER_HATCH, LAYER_THICK, Line, Polyline

LANG = Line((0, 0), (200, 100))


def _drop(b, a=LANG):
    ents = [b, a, Polyline([(0, 0), (200, 100)])]
    return drop_duplicates(ents, 0.6, 1.2), ents


@pytest.mark.parametrize("b", [
    Line((20, 10), (60, 30)), Line((60, 30.3), (20, 10.3)), Line((198, 99), (201, 100.5)),
    Line((20, 10), (60, 30), layer=LAYER_THICK), Line((200, 100), (0, 0))])
def test_verdeckte_linie_faellt_weg(b):
    n, ents = _drop(b)
    assert n == 1 and len([e for e in ents if isinstance(e, Line)]) == 1
    assert any(isinstance(e, Polyline) for e in ents)
    assert (LANG.p1, LANG.p2) == ((0, 0), (200, 100))


@pytest.mark.parametrize("b", [
    Line((20, 11), (60, 31)),                              # enge Doppellinie
    Line((20, 10), (60, 34)),                              # läuft weg
    Line((190, 95), (210, 105)),                           # ragt hinaus
    Line((20, 10), (60, 30), layer=LAYER_HATCH),
    Line((20, 10), (60, 30), layer=LAYER_DASHED, linetype="DASHED"),
    Line((20, 10), (60, 30), color=(255, 0, 0))])
def test_andere_linien_bleiben(b):
    n, ents = _drop(b)
    assert n == 0 and len(ents) == 3


def test_durchgezogene_unter_strichlinie_bleibt():
    strich = Line((0, 0), (200, 100), layer=LAYER_DASHED, linetype="DASHED")
    assert _drop(Line((20, 10), (60, 30)), strich)[0] == 0


def test_mehrfach_gleiche_linie_bleibt_einmal():
    ents = [Line((0, 0), (50, 0)) for _ in range(3)]
    assert drop_duplicates(ents, 0.6, 1.2) == 2 and len(ents) == 1


def test_pipeline_ohne_deckungsgleiche(monkeypatch):
    import numpy as np

    from traceify.core import cad, pipeline
    rufe = []
    orig = cad.drop_duplicates
    monkeypatch.setattr(cad, "drop_duplicates", lambda e, t, r, **k: rufe.append((t, r)) or orig(e, t, r, **k))
    img = np.full((200, 300), 255, np.uint8)
    img[100:103, 40:260] = 0
    s = pipeline.ConvertSettings()
    s.ocr.enabled = False
    pipeline.convert(img, s, 25.4 / 300)
    assert rufe == [(pytest.approx(0.05 * 300 / 25.4), pytest.approx(0.1 * 300 / 25.4))]


def test_schraffur_bleibt_unberuehrt():
    ents = [Line((0, 0), (50, 0), layer=LAYER_HATCH) for _ in range(2)]
    assert drop_duplicates(ents, 0.6, 1.2) == 0 and len(ents) == 2
