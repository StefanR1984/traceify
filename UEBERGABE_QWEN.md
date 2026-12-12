# Übergabe Traceify – für ein lokales Modell (Qwen 35B), Stand 12.12.2026

Kurzfassung zum Weiterarbeiten. Die ausführliche Fassung mit allen Messwerten und verworfenen Versuchen steht in
`.claude/CLAUDE.md` (722 Zeilen). Lies dort nur den Abschnitt, der zu deiner Aufgabe passt (Suche nach dem
Modulnamen, z. B. `bands`, `dimensions`, `second_read`).

## 1. Was ist Traceify
Windows-Desktop-App (Python 3.12, PySide6, AGPL-3.0, Repo `StefanR1984/traceify`). Sie macht aus Raster-/PDF-Bauplänen
DXF/DWG/SVG/G-Code: Vektorisieren, Texterkennung (Tesseract), Maßketten, Schraffur, Kies, Wandbänder.
Stand: **Version 0.48.13**, main = Commit `904734f`, Release v0.48.13 veröffentlicht, Arbeitsbaum sauber.

## 2. Regeln (vom Nutzer, verbindlich)
- Deutsch schreiben, den Nutzer duzen. Auch Code-Kommentare, UI-Texte, CHANGELOG und Commit-Nachrichten auf Deutsch.
- **Keine Tags, Releases oder sonstigen Veröffentlichungen ohne ausdrückliches Okay** des Nutzers.
- Keine ZIPs liefern, der Stand liegt auf GitHub. Nicht gewünscht: signierte EXE, winget, englische Übersetzung.
- Die E-Mail-Adresse des Nutzers nirgends verwenden. Git-Autor und -Committer:
  `StefanR1984 <StefanR1984@users.noreply.github.com>`
- Echte Scans und Testdaten (`Testdaten Traceify/`) **nie** ins Repo committen (Datenschutz).
- Alte GitHub-Actions-Läufe nur mit Okay löschen.

## 3. Umgebung und Befehle (Git Bash unter Windows)
```bash
cd "/d/KI Modelle/Claude/Traceify"
PY=.venv/Scripts/python
export PATH="/d/Programme/Tesseract:$PATH" PYTHONIOENCODING=utf-8   # ohne das misst alles ohne OCR
QT_QPA_PLATFORM=offscreen $PY -W ignore -m pytest -q     # 425 Tests, alle grün
$PY -m pyflakes traceify tests                           # muss leer bleiben
$PY -m traceify                                          # GUI;  $PY -m traceify --selbsttest
```
Commit (nur die eigenen Dateien angeben):
```bash
M=StefanR1984@users.noreply.github.com
GIT_AUTHOR_NAME=StefanR1984 GIT_AUTHOR_EMAIL=$M GIT_COMMITTER_NAME=StefanR1984 GIT_COMMITTER_EMAIL=$M \
  git commit -m "Kurzbeschreibung (0.48.14)" -- traceify/... tests/... CHANGELOG.md traceify/__init__.py
git push
```
Windows-Probe-Build nach jedem Funktions-Commit (dauert ca. 6–9 min, enthält einen EXE-Selbsttest):
```bash
gh workflow run release.yml --ref main
gh run list --workflow release.yml -L 1      # id holen
gh run watch <id> --exit-status
```
Reine Doku-Commits (CLAUDE.md, Übergabe) bekommen `[skip ci]` in die Nachricht. Ein Release-Tag darf nie auf
einem solchen Commit liegen.

Release (nur nach Okay): `git -c tag.gpgSign=false tag --no-sign v0.48.14 <sha-des-Funktions-Commits>`, dann
`git push origin refs/tags/v0.48.14`. Der Workflow baut dabei Setup-EXE, Portable-ZIP und SHA256SUMS.

## 4. Ablauf pro Änderung
1. Kernlogik als reine, testbare Funktion in `traceify/core/` (oder `export/`).
2. Test in `tests/` anlegen, Dateiname `test_v0XYZ_<thema>.py`. Bei GUI-Änderungen zusätzlich ein Offscreen-Test
   mit `QTest`, Vorbild `tests/test_gui.py`.
3. Bei neuen Funktionen GUI, README (Tabelle „Funktionen“, „Bedienung“), Kurzanleitung (`MainWindow.show_help`) anpassen.
   Neue Schalter brauchen einen Tooltip in `gui/tips.py`.
4. `CHANGELOG.md` oben ergänzen, im Stil der bisherigen Einträge: was, warum, gemessene Zahlen.
5. Version in `traceify/__init__.py` erhöhen: Patch für Verbesserungen, Minor für neue Funktionen.
6. pyflakes und alle Tests grün, **Messung (Abschnitt 5) ohne Rückschritt**, committen, pushen, Probe-Build.
7. Befund als Absatz unter „Offene Ideen“ in `.claude/CLAUDE.md` eintragen, auch verworfene Versuche mit Zahlen.

## 5. Messen – das Wichtigste
Jede Änderung an Erkennung oder Vektorisierung wird vorher und nachher gemessen. Keine Änderung ohne Messung.
```bash
# Echte Allplan-Plots (17, A3, 300 dpi) gegen Original-DXF, ca. 6–10 min:
$PY -W ignore tools/wahrheit.py "Testdaten Traceify/dxf neu/dxf neu" --scans "Testdaten Traceify/PDF" --jobs 3 --json echt.json
# Simulierte Scans (18 Pläne, 150 dpi), ca. 15 min:
$PY -W ignore tools/wahrheit.py "Testdaten Traceify/dxf neu/dxf neu" --jobs 3 --json sim.json
# 16 echte Scans (keine Wahrheit; Abdeckung, Objekte, offene Enden, Splitter, Ortho):
$PY -W ignore tools/pruefstand.py "Testdaten Traceify" --json scans.json
```
Messdateien in einen Ordner außerhalb des Repos legen. Zuerst eine Basis auf dem unveränderten Stand messen, dann mit
der Änderung, und Plan für Plan vergleichen.

Kennzahlen: **Treffer** (Originalgeometrie getroffen), **Genauigkeit** (Traceify-Linien auf Original), **Texte
richtig / Wörter falsch**, Objekte, Bögen, Ortho, Splitter, offene Enden.

**Basis 0.48.13:**

| Messung | Objekte | Bögen | Texte richtig | falsch |
|---|---|---|---|---|
| Echte Plots | 31582 | 1073 | 2202 | 231 |
| Simulation | 61541 | 2257 | 1609 | 696 |

Die 16 Scans sind ebenfalls gemessen. Für sie gibt es keine Wahrheit, also zählt nur „nicht schlechter“.

Regeln aus Erfahrung:
- Entscheidungen zur Schrift an den **echten Plots** treffen. Die Simulation dient nur als Gegenprobe: Ihre Schrift
  ähnelt Allplan nicht.
- Kleine Gewinne auf einem Plan, die woanders etwas kosten, sind meist Rauschen. Netto zählt.
- Zeiten schwanken bis ±20 % (auch ×2 unter Last). Nur Minima abwechselnder Läufe vergleichen.
- Ein Virenscanner sperrt manchmal Tesseract-Temp-Dateien (WinError 32), `ocr._setup` fängt das ab.
- Windows Update startet nachts neu und bricht lange Läufe ab. Lange Läufe im Hintergrund mit Log-Datei starten.

## 6. Aufbau (wichtigste Module)
- `core/pipeline.py`: `ConvertSettings`, `convert` / `convert_source`. Hier ist die Reihenfolge aller Schritte festgelegt.
- `core/model.py`: Line, Arc, Circle, Polyline, Text, Insert, `Drawing`. Koordinaten in Bildpixeln mit y nach unten,
  `scale` = mm/px.
- Vektorisieren:

  | Modul | Aufgabe |
  |---|---|
  | `preprocess.py` | Aufbereiten, `estimate_skew` |
  | `vectorize.py` | Skelett, Fit |
  | `bands.py` | Wandbänder |
  | `style.py` | Strichlinien `detect_dashed`, Strichstärken |
  | `cad.py` | Fang, `join_collinear`, `close_gaps`, `drop_duplicates` |
  | `hatch.py` | Schraffur-Flächen |
  | `dots.py` | Kies |
  | `dashes.py` | feine Strich- und Punktlinien |
  | `straighten.py` | Schräglage |

- Schrift:

  | Modul | Aufgabe |
  |---|---|
  | `ocr.py` | Tesseract, `recognize` |
  | `dimensions.py` | Maßzahlen in Maßlinien-Lücken, Sterne `_ticks`, `template_numbers` |
  | `second_read.py` | 1,5- und 2-fach-Nachlesung |
  | `lexicon.py` | Wörterbuch; Zahlen nie ändern |
  | `textlines.py` | schräge Texte |

- Prüfstand: `truth.py` + `tools/wahrheit.py` (gegen Original-DXF), `benchmark.py` + `tools/pruefstand.py` (Scans).
- `export/`: dxf, dwg, svg, gcode. Neue Exporte nutzen `Drawing.export_view()`.
- `gui/main_window.py`, `gui/canvas.py`, `gui/tips.py`. Ändern sich Leisten oder Docks, `UI_STATE_VERSION` erhöhen.
- Packaging: `packaging/traceify.spec`. Neue Module mit dynamischem Import kommen in `hiddenimports`.

## 7. Stolpersteine
- OpenCV 5: `HoughLinesP` immer `.reshape(-1, 4)`.
- PyMuPDF-DPI muss `int` sein.
- Tesseract-Rohtext nie ungeprüft in `int()`/`float()` geben, Randpunkte wie „2.45.“ oder „.“ kommen vor.
- QThread: vor dem Freigeben `w.wait()` aufrufen.
- Morphologie an Bildrändern mit Rand = 0 (`borderValue=0`), sonst gelten Ziffern am Fensterrand als lange Linie.
- Bilddrehen fürs OCR nur mit INTER_NEAREST. Interpolation hellt dünne Striche auf und kostet Texte.

## 8. Offene Hebel (nach Nutzen, Details in CLAUDE.md)
1. **Schrift auf echten Plots.** Fehlstellen ohne PLAN3_UG1: überlappt ~330, klein < 1,2 mm ~290, Linie durch die
   Schrift ~250, frei ~170, schräg ~100, grau ~77. Viele Versuche sind schon verworfen, vorher in CLAUDE.md unter
   „Schrift“ und „Verworfen“ nachlesen.
2. **Geschwindigkeit.** PLAN2_EG ~51 s. `detect_hatch` und `detect_dashed` brauchen je ~6 s und sind noch nicht
   angefasst. Dazu kommen viele 1-s-Posten (`fill_speckle_holes`, `estimate_skew`, `close_gaps`, `trace_skeleton`).
   Bedingung: Ausgabe bitgleich, also gleicher Hash der Entitäten.
3. **Scans:**
   - Splitter-Rest: Möbel, graue Kleinformen, Strichkreise.
   - Plan4-Wände 0,7 mm werden nicht zum Band.
   - Papierscan bei 150 dpi mit Toner: Verluste kaum trennbar.
4. **PLAN3_DG** (drei Parallelen im Abstand 1,7 mm) und **PLAN1_Dach** (Randlinien) im Papierscan.

## 9. Arbeitsweise für dich
- Erst lesen, dann ändern. Vor einer Änderung alle Aufrufer der Funktion suchen (`grep -rn name traceify`).
- Kleine Schritte: eine Idee, ein Test, eine Messung. Bringt sie netto nichts, alles zurücknehmen
  (`git checkout -- <datei>`) und den Versuch mit Zahlen als „Verworfen“ in CLAUDE.md festhalten.
- Lange Läufe (Messung, Build) im Hintergrund mit Log-Datei, nicht im Vordergrund warten.
- Nie `git stash`, `reset --hard` oder `push --force`, ohne den Nutzer zu fragen.
