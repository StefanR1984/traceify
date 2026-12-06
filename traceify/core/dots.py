"""Punktmuster (Kies, Splitt, Beton) als kleine Kreise.

Im Scan sind die Punkte winzige Kleckse oder Ringe (Ø ~0,3 mm). Das Entflecken löscht sie, das
Skelett eines Kleckses ist ein Punkt, und in Allplan-Plots sind sie zudem hellgrau und fallen
schon durch die Otsu-Schwelle. Deshalb ein eigener Schritt auf dem Graubild: kompakte, frei
stehende Kleckse, die in einer Fläche dicht beieinander liegen. Rauschen und Schriftpunkte
liegen verstreut, Strichpunkt-Linien in einer Reihe – beides fällt über Dichte und Fläche raus.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Sequence, Tuple

import math

import cv2
import numpy as np

from .model import LAYER_GRAVEL, Circle

MAX_MM = 0.9          # größter Klecks (Breite/Höhe)
RADIUS_MM = 3.0       # Nachbarschaft für die Dichte
MIN_NEIGHBOURS = 6    # so viele Kleckse im Umkreis
SPREAD_MM = 0.5       # Nachbarn müssen flächig liegen (kleinere Streuung quer = Reihe)
MIN_GROUP = 30        # Mindestgröße eines Punktfelds
FREE_MM = 0.25        # so weit um den Klecks keine andere Tinte (Schrift, Linien)
MAX_REGULAR = 0.35    # Anteil Punkte mit Nachbarn genau gegenüber in gleichem Abstand: gepunktete Linien
GROW_STEP = 3.0       # Randpunkte: so viele typische Nachbarabstände bis zu erkannten Punkten
GROW_SIZE = 1.5       # Fläche höchstens so viel kleiner/größer als die erkannten (5–95 %)
GROW_ROUNDS = 6


PAPER_MM = 10.0       # Fenster für die Papierhelligkeit (Median über die Blockwerte)
PAPER_Q = 50          # Perzentil je Block
PAPER_LIFT = 40       # Papier höchstens so viel dunkler als die hellste Stelle (sonst Fläche, bleibt)


def flatten_paper(g: np.ndarray, px_per_mm: float) -> np.ndarray:
    """Ungleich helles Papier (vergilbt, zur Ecke dunkler) auf die hellste Papierstelle anheben.

    Die Kleckssuche legt ihre Schwelle nahe ans Papier (hellgraue Ringe) – auf dunklerem Papier
    fielen sonst Rauschkörner darunter, und kein Punkt stand mehr frei. Nur wo der Median
    höchstens `PAPER_LIFT` unter der hellsten Stelle liegt: dunklere Flächen bleiben, wie sie sind."""
    H, W = g.shape
    s = max(1, int(round(px_per_mm)))                    # Blöcke von etwa 1 mm
    h, w = H // s, W // s
    if min(h, w) < 3:
        return g
    # PAPER_Q je Block, danach Median über PAPER_MM: Kiesfelder bleiben (Lift nur bis PAPER_LIFT)
    small = np.percentile(g[:h * s, :w * s].reshape(h, s, w, s), PAPER_Q, axis=(1, 3)).astype(np.uint8)
    k = min(int(round(PAPER_MM * px_per_mm / s)) | 1, (min(h, w) - 1) | 1)
    if k < 3:
        return g
    bg = cv2.medianBlur(small, k).astype(np.int16)
    up = int(bg.max()) - bg
    lift = np.where(up <= PAPER_LIFT, up, 0).astype(np.float32)
    lift = cv2.resize(lift, (W, H), interpolation=cv2.INTER_LINEAR)
    return np.clip(g + lift, 0, 255).astype(np.uint8)


def find_dots(gray: np.ndarray, px_per_mm: float, boxes: Sequence[Tuple[int, int, int, int]] = (),
              invert: bool = False) -> Tuple[List[Circle], np.ndarray]:
    """Punktfelder im Graubild. Gibt (Kreise auf Layer KIES, Maske der Kleckse) zurück."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    g = flatten_paper(255 - gray if invert else gray, px_per_mm)
    otsu, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    paper, dark = float(np.percentile(g, 95)), float(g.min())
    # auch hellgraue Ringe (Allplan-Plot: Otsu 144, Ringe ~150–200); Otsu kann bei wenig Grau
    # zwischen Schwarz und Grau liegen, daher mindestens 70 % des Wegs von Schwarz zum Papier
    th = max((otsu + paper) / 2, dark + 0.7 * (paper - dark))
    bw = (g < th).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(bw, connectivity=8)
    mask = np.zeros(gray.shape, np.uint8)
    if n <= 1:
        return [], mask
    x, y, w, h, a = (st[1:, i] for i in range(5))
    big = np.maximum(w, h)
    area_ok = (big <= MAX_MM * px_per_mm) & (big <= 2 * np.minimum(w, h) + 1) & (a >= 3)
    idx = np.nonzero(area_ok)[0]
    free = int(np.ceil(FREE_MM * px_per_mm))
    H, W = bw.shape
    cand = np.zeros(n, bool)
    cand[idx + 1] = True                                  # Hintergrund 0 zählt als Kandidat
    cand[0] = True
    keep = []
    for i in idx:                                         # frei stehend: daneben nur andere Kleckse
        sl = lab[max(0, y[i] - free):y[i] + h[i] + free, max(0, x[i] - free):x[i] + w[i] + free]
        if cand[sl].all():
            keep.append(i)
    idx = np.array(keep, int)
    if boxes and len(idx):                                # nicht in Textboxen (Satzzeichen, „o“)
        c = cen[1:][idx]
        inside = np.zeros(len(idx), bool)
        for bx, by, bw_, bh in boxes:
            inside |= (c[:, 0] >= bx) & (c[:, 0] < bx + bw_) & (c[:, 1] >= by) & (c[:, 1] < by + bh)
        idx = idx[~inside]
    if len(idx) < MIN_GROUP:
        return [], mask
    C = cen[1:][idx]
    tree = cKDTree(C)
    R = RADIUS_MM * px_per_mm
    ok = np.zeros(len(C), bool)
    for k, nb in enumerate(tree.query_ball_point(C, R)):
        if len(nb) - 1 < MIN_NEIGHBOURS:
            continue
        ev = np.linalg.eigvalsh(np.cov(C[nb].T))          # flächig, nicht in einer Reihe
        ok[k] = np.sqrt(max(ev[0], 0.0)) >= SPREAD_MM * px_per_mm
    P, idx = C[ok], idx[ok]
    if len(P) < MIN_GROUP:
        return [], mask
    pairs = cKDTree(P).query_pairs(R, output_type="ndarray")
    _, grp = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])),
                                             shape=(len(P), len(P))), directed=False)
    sel = np.bincount(grp)[grp] >= MIN_GROUP
    if sel.any():
        # gepunktete Linien (Fliesenraster, Achsen) bilden auch Flächen – dort liegen die beiden
        # nächsten Nachbarn fast immer genau gegenüber und gleich weit weg; Kies liegt zufällig
        reg = regular_share(P)
        share = np.bincount(grp, reg) / np.maximum(1, np.bincount(grp))
        sel &= share[grp] < MAX_REGULAR
    acc, pts = idx[sel], P[sel]
    if len(acc):
        acc, pts = _grow(acc, pts, area_ok, cen[1:], a, boxes, px_per_mm)
    out = []
    for i, p in zip(acc, pts):
        d = (w[i] + h[i]) / 2.0
        # shortcut: Klecks = Kreis + halbe Strichbreite ringsum, Strich ~1 px angenommen
        out.append(Circle((float(p[0]), float(p[1])), max(d / 2 - 0.5, d / 4), LAYER_GRAVEL))
    mask[np.isin(lab, acc + 1)] = 255
    return out, mask


def _grow(acc, pts, pool_ok, cen, area, boxes, px_per_mm):
    """Erkannte Punktfelder um gleich große Kleckse am Rand erweitern. Randpunkte stehen oft nahe an
    der Umrisslinie (nicht „frei“) und haben dann zu wenig freie Nachbarn (Plan7_EG: Estrichfläche
    nur in der Mitte erkannt). Aufgenommen wird, wer einen erkannten und insgesamt ≥ 3 flächig
    verteilte Nachbarn hat – an einer gepunkteten Linie liegen die Nachbarn in einer Reihe, das Feld
    wächst dort höchstens einen Schritt hinein."""
    from scipy.spatial import cKDTree
    pool = np.nonzero(pool_ok)[0]
    pool = pool[~np.isin(pool, acc)]
    lo, hi = np.percentile(area[acc], (5, 95))
    pool = pool[(area[pool] >= lo / GROW_SIZE) & (area[pool] <= hi * GROW_SIZE)]
    if boxes and len(pool):
        c = cen[pool]
        inside = np.zeros(len(pool), bool)
        for bx, by, bw_, bh in boxes:
            inside |= (c[:, 0] >= bx) & (c[:, 0] < bx + bw_) & (c[:, 1] >= by) & (c[:, 1] < by + bh)
        pool = pool[~inside]
    if not len(pool) or len(pts) < 2:
        return acc, pts
    step = GROW_STEP * float(np.median(cKDTree(pts).query(pts, k=2)[0][:, 1]))
    step = min(step, RADIUS_MM * px_per_mm)
    spread = 0.5 * SPREAD_MM * px_per_mm
    for _ in range(GROW_ROUNDS):
        near = cKDTree(pts).query_ball_point(cen[pool], step, return_length=True)
        both = np.concatenate([pts, cen[pool]])
        add = np.zeros(len(pool), bool)
        for k, nb in enumerate(cKDTree(both).query_ball_point(cen[pool], step)):
            if near[k] >= 1 and len(nb) >= 4:            # mit sich selbst: ≥ 3 Nachbarn
                ev = np.linalg.eigvalsh(np.cov(both[nb].T))  # flächig, nicht eine Punktreihe
                add[k] = np.sqrt(max(ev[0], 0.0)) >= spread
        if not add.any():
            break
        acc = np.concatenate([acc, pool[add]])
        pts = np.concatenate([pts, cen[pool[add]]])
        pool = pool[~add]
    return acc, pts


def regular_share(P: np.ndarray) -> np.ndarray:
    """Je Punkt: liegen die beiden nächsten Nachbarn gegenüber (±20°) in fast gleichem Abstand?
    (Messung: Fliesenraster aus Punkten 57 %, Allplan-Kies 8–9 %)"""
    from scipy.spatial import cKDTree
    if len(P) < 3:
        return np.zeros(len(P))
    d, i = cKDTree(P).query(P, 3)
    v1, v2 = P[i[:, 1]] - P, P[i[:, 2]] - P
    cos = (v1 * v2).sum(1) / (np.linalg.norm(v1, axis=1) * np.linalg.norm(v2, axis=1) + 1e-9)
    return ((cos < -0.94) & (d[:, 2] < 1.3 * np.maximum(d[:, 1], 1e-9))).astype(float)


@dataclass
class GravelRegion:
    """Kies-Fläche: Umriss (mit Löchern) und Punktabstand; ersetzt die Kreise in `members`."""
    outline: List[Tuple[float, float]]
    holes: List[List[Tuple[float, float]]] = field(default_factory=list)
    spacing: float = 10.0                    # px, mittlerer Abstand benachbarter Punkte
    radius: float = 1.0                      # px, mittlerer Punktradius
    members: list = field(default_factory=list)


def find_areas(ents: list, min_count: int = MIN_GROUP) -> List[GravelRegion]:
    """Kreise auf Layer KIES zu Flächen zusammenfassen (fürs CAD eine HATCH statt tausender Kreise).

    Umriss = Vereinigung der Punkte, so weit gewachsen, dass Nachbarn verschmelzen (0,75 × 90 %-Wert
    des Nachbarabstands), dann wieder geschrumpft und geglättet – die Fläche endet einen halben
    Punktabstand hinter den äußeren Punkten. Kleine Gruppen (< min_count) und Randpunkte, die beim
    Schrumpfen abreißen, bleiben Kreise."""
    from scipy.spatial import cKDTree
    from shapely.geometry import Point, Polygon
    from shapely.ops import unary_union

    circ = [e for e in ents if isinstance(e, Circle) and e.layer == LAYER_GRAVEL]
    if len(circ) < min_count:
        return []
    C = np.array([c.center for c in circ], float)
    nn = cKDTree(C).query(C, k=2)[0][:, 1]
    sp = float(np.median(nn))
    if sp <= 0:
        return []
    g = 0.75 * float(np.percentile(nn, 90))       # füllt auch Diagonal-Lücken (0,71 Abstände)
    area = unary_union([Point(p).buffer(g, 8) for p in C]).buffer(-g + 0.5 * sp, 8)
    polys = list(getattr(area, "geoms", [area]))
    tree = cKDTree(C)
    out = []
    for poly in polys:
        if poly.is_empty:
            continue
        poly = poly.simplify(0.15 * sp)
        near = poly.buffer(0.3 * sp)                  # Vereinfachen darf Randpunkte streifen
        x0, y0, x1, y1 = poly.bounds
        idx = [i for i in tree.query_ball_point(((x0 + x1) / 2, (y0 + y1) / 2),
                                                math.hypot(x1 - x0, y1 - y0) / 2 + 1)
               if near.covers(Point(C[i]))]
        if len(idx) < min_count:
            continue
        mem = [circ[i] for i in idx]
        # Löcher erst ab 4 × 4 fehlenden Punkten, kleinere Lücken gehören zum Zufallsraster
        out.append(GravelRegion([tuple(map(float, p)) for p in poly.exterior.coords[:-1]],
                                [[tuple(map(float, p)) for p in h.coords[:-1]]
                                 for h in poly.interiors if Polygon(h).area > 16 * sp * sp],
                                sp, float(np.mean([c.radius for c in mem])), mem))
    return out


def _self_check() -> None:
    rng = np.random.default_rng(1)
    img = np.full((400, 600), 255, np.uint8)
    gx, gy = np.meshgrid(np.arange(20, 280, 15), np.arange(20, 380, 15))
    pts = np.column_stack([gx.ravel(), gy.ravel()]) + rng.uniform(-3, 3, (gx.size, 2))  # Feld links
    for px, py in pts:
        cv2.circle(img, (int(px), int(py)), 2, 170, 1)
    for k in range(40):                                   # Punktreihe rechts: keine Fläche
        cv2.circle(img, (420 + 0 * k, 10 + 9 * k), 1, 0, -1)
    circ, _ = find_dots(img, 10.0)
    assert len(circ) > 100 and all(c.center[0] < 300 for c in circ)
    reg = find_areas(circ)
    assert len(reg) == 1 and len(reg[0].members) == len(circ) and 10 <= reg[0].spacing <= 20


if __name__ == "__main__":
    _self_check()
    print("ok")
