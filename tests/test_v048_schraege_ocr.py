"""Schräg eingelegte Scans: Schräglage vor der OCR schätzen, Bild gerade drehen, Texte zurückrechnen."""
import math

import cv2
import numpy as np
import pytest

import traceify as tf
from traceify.core import ocr
from traceify.core.model import Text
from traceify.core.ocr import tesseract_available
from traceify.core.preprocess import estimate_skew


def _drehen(img, deg):
    """Wie ein schief eingelegtes Blatt: um deg Grad im Uhrzeigersinn (Bild, y nach unten)."""
    h, w = img.shape
    m = cv2.getRotationMatrix2D((w / 2, h / 2), -deg, 1.0)
    return cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=255), m


def _plan(w=1600, h=1100):
    img = np.full((h, w), 255, np.uint8)
    cv2.rectangle(img, (80, 80), (w - 80, h - 80), 0, 3)
    for x in range(300, w - 200, 260):
        cv2.line(img, (x, 120), (x, h - 300), 0, 2)
    for y in range(200, h - 300, 150):
        cv2.line(img, (120, y), (w - 120, y), 0, 2)
    return img


def test_schaetzung_folgt_dem_blatt_nicht_dem_fluegel():
    img = _plan()
    # gedrehter Flügel mit mehr Linienlänge als das übrige Blatt
    wing = np.full_like(img, 255)
    for y in range(150, 1000, 40):
        cv2.line(wing, (200, y), (1400, y), 0, 2)
    wing, _ = _drehen(wing, 8.0)
    sheet, _ = _drehen(np.minimum(img, wing), 1.2)
    bw = np.where(sheet < 128, 255, 0).astype(np.uint8)
    assert abs(estimate_skew(bw, ocr.SKEW_MAX_DEG) - 1.2) < 0.1
    assert abs(estimate_skew(np.where(_plan() < 128, 255, 0).astype(np.uint8), 3.0)) < 0.05


def test_zurueckrechnen():
    m, size = ocr.level_matrix((400, 600), 2.0)
    assert size[0] > 600 and size[1] > 400                      # nichts abgeschnitten
    p = (123.0, 77.0)
    q = m @ np.array([p[0], p[1], 1.0])
    texts, boxes, quads = ocr.unlevel([Text("A", tuple(q), 10)], [(int(q[0]), int(q[1]), 50, 10)], m, 2.0,
                                      (400, 600), pad=0)
    assert math.dist(texts[0].position, p) < 1e-6 and texts[0].angle == -2.0
    assert np.allclose(quads[0][0], p, atol=1.0)
    x, y, w, h = boxes[0]
    assert x <= p[0] + 1 and y <= p[1] + 1 and w > 50 and h > 10   # Box umschließt das schräge Viereck
    out = ocr.erase_boxes(np.full((400, 600), 255, np.uint8), boxes, 2, quads)
    assert out[int(p[1]) + 5, int(p[0]) + 25] == 0 and out[0, 0] == 255


@pytest.mark.skipif(not tesseract_available(), reason="Tesseract nicht installiert")
def test_schraege_schrift_wird_gerade_gelesen():
    img = _plan()
    cv2.putText(img, "GRUNDRISS ERDGESCHOSS", (200, 950), cv2.FONT_HERSHEY_SIMPLEX, 2.0, 0, 5)
    img, m = _drehen(img, 1.5)
    s = tf.ConvertSettings()
    s.ocr.language = "eng"
    res = tf.convert(img, s)
    t = [t for t in res.drawing.by_type(tf.Text) if "GRUNDRISS" in t.text]
    assert t, [t.text for t in res.drawing.by_type(tf.Text)]
    assert abs(((t[0].angle + 180) % 360 - 180) + 1.5) < 0.3     # Textwinkel gegen den Uhrzeigersinn
    soll = m @ np.array([200.0, 950.0, 1.0])
    assert math.dist(t[0].position, soll) < 25
