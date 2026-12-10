"""Zweite, vergrößerte Seitenlesung: nur übereinstimmender, plausibler Text wird ergänzt."""
import numpy as np

from traceify.core import second_read as SR
from traceify.core.model import Text
from traceify.core.ocr import OcrSettings


def test_formen():
    assert all(map(SR.looks_like_plan_text, ("2.40", "88⁵", "24", "0201-02-04017 Flur", "04017", "2.18 Flur", "Hausmeister")))
    assert not any(map(SR.looks_like_plan_text, ("2", "NON", "40,", "25 1.01", "185", "Kas$e", "+30", "88°")))


def test_nur_gleiche_lesung_an_gleicher_stelle():
    a = [(10, 10, 40, 12, "2.40", 90), (200, 10, 20, 12, "24", 90), (300, 10, 40, 12, "1.01", 90)]
    b = [(11, 10, 40, 12, "2.40", 80), (200, 10, 20, 12, "21", 90), (300, 60, 40, 12, "1.01", 90)]
    assert [i[4] for i in SR.agreed(a, b)] == ["2.40"]


def test_vorhandene_texte_bleiben_ausser_verlaengerung():
    texts, boxes = [Text("201-02", (10, 22), 10)], [(10, 10, 40, 12)]
    assert not SR.add(texts, boxes, Text("24", (12, 22), 10), (12, 10, 20, 12))
    assert SR.add(texts, boxes, Text("0201-02", (4, 22), 10), (4, 10, 46, 12))
    assert [t.text for t in texts] == ["0201-02"] and boxes == [(4, 10, 46, 12)]
    assert SR.add(texts, boxes, Text("2.40", (200, 22), 10), (200, 10, 30, 12)) and len(texts) == 2


def test_koordinaten_waagrecht_und_senkrecht():
    src = np.full((200, 300), 255, np.uint8)

    def run(im):
        z = max(im.shape) / 300
        if im.shape[1] > im.shape[0]:
            return [(100 * z, 50 * z, 40 * z, 12 * z, "2.40", 90)]
        return [(30 * z, 80 * z, 40 * z, 12 * z, "1.01", 90)]          # im gedrehten Bild
    texts, boxes = [], []
    assert SR.read(src, OcrSettings(), texts, boxes, run) == 2
    assert boxes == [(100, 50, 40, 12), (80, 130, 12, 40)]
    assert texts[0].position == (100, 62) and texts[1].position == (92, 170) and texts[1].angle == 90


def test_verlorener_punkt_wird_ergaenzt_aber_nie_umgekehrt():
    texts, boxes = [Text("410", (10, 22), 10)], [(10, 10, 30, 12)]
    assert SR.add(texts, boxes, Text("4.10", (10, 22), 10), (10, 10, 30, 12)) and texts[0].text == "4.10"
    assert not SR.add(texts, boxes, Text("10", (10, 22), 10), (10, 10, 30, 12))
    texts, boxes = [Text("1⁵", (10, 22), 10)], [(10, 10, 20, 12)]
    assert not SR.add(texts, boxes, Text("15", (10, 22), 10), (10, 10, 20, 12))


def test_fehllesung_weicht_richtige_bleibt():
    from traceify.core.lexicon import Lexicon
    lex, box = Lexicon(), (10, 10, 40, 12)
    for old in ("113°", "1135", "23%", "283°"):
        texts, boxes = [Text(old, (10, 22), 10)], [box]
        assert SR.add(texts, boxes, Text("1.13⁵", (10, 22), 10), box, lex) and [t.text for t in texts] == ["1.13⁵"]
    for old in ("2.40", "14⁷⁵", "0.27 Druckerpool", "Flur", "seht", "WC", "150", "0203-01-"):
        texts, boxes = [Text(old, (10, 22), 10)], [box]
        assert not SR.add(texts, boxes, Text("1.13⁵", (10, 22), 10), box, lex), old


def test_vorab_gestartet_gleiches_ergebnis():
    """0.48.3: start() liest im Hintergrund, read(pending=…) übernimmt danach wie ohne Vorstart."""
    import threading
    src = np.full((200, 300), 255, np.uint8)
    frei = threading.Event()

    def run(im):
        frei.wait(5)                     # Lesung läuft, während der Aufrufer weiterarbeitet
        z = max(im.shape) / 300
        return [(100 * z, 50 * z, 40 * z, 12 * z, "2.40", 90)]
    s = OcrSettings(vertical_text=False)
    pending = SR.start(src, s, run)
    texts, boxes = [], []                # Texte entstehen erst nach dem Start
    frei.set()
    assert SR.read(src, s, texts, boxes, lex=(), pending=pending) == 1
    assert boxes == [(100, 50, 40, 12)] and texts[0].text == "2.40"
    assert SR.start(np.zeros((7000, 7000), np.uint8), s, run) is None     # zu groß


def test_eine_ziffer_anders_weicht_der_doppelt_bestaetigten_lesung():
    # 0.48.12: beide Vergrößerungen lesen gleich, die erste Lesung hat genau eine andere Ziffer
    from traceify.core.lexicon import Lexicon
    lex, box = Lexicon(), (10, 10, 40, 12)
    for old, new in (("1.43⁵", "1.13⁵"), ("1.91", "1.01"), ("9201-01-04004 Büro", "0201-01-04004 Büro")):
        texts, boxes = [Text(old, (10, 22), 10)], [box]
        assert SR.add(texts, boxes, Text(new, (10, 22), 10), box, lex) and texts[0].text == new
    # Buchstaben, Länge oder zwei Ziffern anders: bleibt
    for old, new in (("Waschr.", "Wascht."), ("14⁷⁵", "14"), ("2.41", "2.17")):
        texts, boxes = [Text(old, (10, 22), 10)], [box]
        assert not SR.add(texts, boxes, Text(new, (10, 22), 10), box, lex), old
    assert SR.one_digit_off("1.25", "1.26") and not SR.one_digit_off("1.25", "1.25") and not SR.one_digit_off("Flut", "Flur")
    assert not SR.one_digit_off("1.01", "1.91") and not SR.one_digit_off("6.50", "8.50")
