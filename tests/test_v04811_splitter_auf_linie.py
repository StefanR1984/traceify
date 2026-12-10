"""Splitter (< 1 mm), die auf einer längeren Linie liegen, fallen weg (0.48.11)."""
import pytest

from traceify.core.cad import drop_duplicates
from traceify.core.model import LAYER_DASHED, LAYER_HATCH, LAYER_THICK, Line

LANG = Line((0, 0), (100, 0))


def _drop(b, a=LANG):
    ents = [b, a]
    return drop_duplicates(ents, 0.6, 1.2, short=12.0, short_tol=1.8), ents


@pytest.mark.parametrize("b", [
    Line((40, 1.5), (48, 1.0)),                                       # 1,5 px daneben, nur Splitter
    Line((40, 1.0), (48, 1.0), layer=LAYER_THICK),
    Line((40, 0.5), (48, 0.5), layer=LAYER_DASHED, linetype="DASHED")])  # Strichrest anderer Art
def test_splitter_auf_linie_faellt_weg(b):
    n, ents = _drop(b)
    assert n == 1 and ents == [LANG]


def test_splitter_auf_strichlinie_faellt_weg():
    strich = Line((0, 0), (100, 0), layer=LAYER_DASHED, linetype="DASHED")
    assert _drop(Line((40, 1.0), (48, 1.0)), strich)[0] == 1


@pytest.mark.parametrize("b", [
    Line((40, 1.5), (60, 1.5)),                    # länger als ein Splitter: nur tol gilt
    Line((40, 2.5), (48, 2.5)),                    # enge Parallele
    Line((40, 0), (44, 8)),                        # Querstück
    Line((96, 0.5), (106, 0.5)),                   # ragt hinaus
    Line((40, 1.0), (48, 1.0), layer=LAYER_HATCH)])
def test_andere_bleiben(b):
    n, ents = _drop(b)
    assert n == 0 and len(ents) == 2
