"""Zweite Seitenlesung: das Schriftbild 1,5- und 2-fach vergrößert noch einmal lesen.

Kleine Schrift und Maße übersieht Tesseract in Originalgröße oft, findet sie aber vergrößert. Einzeln
bringt jede Vergrößerung viel Unsinn – übernommen wird nur, was beide Male an derselben Stelle gleich
gelesen wurde und wie Plantext aussieht, und nur auf freier Fläche oder als Ergänzung einer
Lesung („201-02-04017 Flur“ → „0201-02-04017 Flur“, „410“ → „4.10“). Andere vorhandene Texte bleiben unangetastet.
"""
from __future__ import annotations

import math
import re
from typing import List

import numpy as np

from .model import Text

SCALES = (1.5, 2.0)
# shortcut: nur bis A3/300 dpi (17 MP) und etwas darüber – größere Bilder wären mit 4-facher Pixelzahl zu langsam;
# ausweiten, falls kleine Schrift auf A1/A0-Plots fehlt (dann in Kacheln lesen)
MAX_PIXELS = 36e6

_FORMS = [re.compile(p) for p in (
    r"\d{1,2}\.\d\d⁵?",                                          # 2.40, 2.83⁵
    r"[1-9]\d⁵?",                                                # 24, 88⁵
    r"\d{2,4}(-\d{2,5}){1,3}( [A-ZÄÖÜ][\w.\-]+( \w+)?)?",        # 0201-02-04017 Flur
    r"0\d{4}",                                                   # 04017
    r"\d\.\d\d[a-c]? [A-ZÄÖÜ][\w.\-/ ]+",                        # 2.18 Flur
    r"[A-ZÄÖÜ][a-zäöüß]{4,}[-.]?",                               # Hausmeister
)]


def looks_like_plan_text(s: str) -> bool:
    return any(p.fullmatch(s) for p in _FORMS)


def _core(s: str) -> str:
    return re.sub(r"[ .\-]", "", s)


def agreed(first, second):
    """Lesungen, die in beiden Listen an derselben Stelle gleich vorkommen (Box der ersten)."""
    out = []
    for x, y, w, h, t, sc in first:
        if looks_like_plan_text(t) and any(
                t == t2 and math.dist((x + w / 2, y + h / 2), (x2 + w2 / 2, y2 + h2 / 2)) < h
                for x2, y2, w2, h2, t2, _ in second):
            out.append((x, y, w, h, t, sc))
    return sorted(out, key=lambda i: -i[5])


def _inside(p, b, pad=4) -> bool:
    return b[0] - pad <= p[0] <= b[0] + b[2] + pad and b[1] - pad <= p[1] <= b[1] + b[3] + pad


def add(texts: List[Text], boxes: list, new: Text, box) -> bool:
    """Text übernehmen: frei → anhängen, verlängert vorhandene Lesungen → ersetzen, sonst verwerfen."""
    near = [i for i, b in enumerate(boxes)
            if _inside((box[0] + box[2] / 2, box[1] + box[3] / 2), b)
            or _inside((b[0] + b[2] / 2, b[1] + b[3] / 2), box, 0)]
    n = _core(new.text)
    for i in near:
        old = texts[i].text
        if not _core(old) or _core(old) not in n or len(old) >= len(new.text):
            return False
    for i in reversed(near):
        del texts[i], boxes[i]
    texts.append(new)
    boxes.append(box)
    return True


def read(src: np.ndarray, s, texts: List[Text], boxes: list, run=None) -> int:
    """Schriftbild src (schwarz auf weiß, wie `recognize` es liest) nachlesen; Texte und Boxen in
    Pixeln von src, Listen werden ergänzt. Gibt die Zahl der Übernahmen zurück."""
    import cv2
    from concurrent.futures import ThreadPoolExecutor
    from .ocr import _run
    if src.size > MAX_PIXELS or len(texts) != len(boxes):
        return 0
    run = run or (lambda im: _run(im, s))
    H, W = src.shape
    ks = [0, 1] if s.vertical_text else [0]

    def one(job):
        k, z = job
        im = cv2.resize(src, (int(W * z), int(H * z)), interpolation=cv2.INTER_CUBIC)
        return [(x / z, y / z, w / z, h / z, t, sc)
                for x, y, w, h, t, sc in run(np.ascontiguousarray(np.rot90(im, -k)))]

    jobs = [(k, z) for k in ks for z in SCALES]
    with ThreadPoolExecutor(max_workers=len(jobs)) as ex:
        found = dict(zip(jobs, ex.map(one, jobs)))
    n = 0
    for k in ks:
        for x, y, w, h, t, _ in agreed(found[k, SCALES[0]], found[k, SCALES[1]]):
            if k == 0:
                box, pos, ang = (x, y, w, h), (x, y + h), 0.0
            else:                                        # von unten nach oben, Grundlinie rechts
                box, pos, ang = (y, H - (x + w), h, w), (y + h, H - x), 90.0
            box = tuple(int(round(v)) for v in box)
            n += add(texts, boxes, Text(t, pos, h * 0.8, ang), box)
    return n
