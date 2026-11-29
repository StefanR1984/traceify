"""Einstellungsdatei: keine verlorenen Werte."""
import json
import threading

import pytest

from traceify import config, installer


@pytest.fixture
def datei(tmp_path, monkeypatch):
    p = tmp_path / "config.json"
    monkeypatch.setattr(config, "CONFIG_PATH", str(p))
    monkeypatch.setattr(installer, "CONFIG_PATH", str(p))
    config.save({"ki_server": "openai", "openai_url": "http://gpu:8000/v1"})
    return p


def test_gleichzeitiges_speichern_verliert_nichts(datei):
    def arbeit(n):
        for i in range(25):
            config.save({f"k{n}": i})
    ts = [threading.Thread(target=arbeit, args=(n,)) for n in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    cfg = config.load()
    assert cfg["ki_server"] == "openai" and [cfg[f"k{n}"] for n in range(4)] == [24] * 4
    assert [f.name for f in datei.parent.iterdir()] == ["config.json"]


def test_nicht_lesbar_wird_nicht_ueberschrieben(datei, monkeypatch):
    vorher = datei.read_bytes()

    def gesperrt(*a, **k):
        raise PermissionError("gesperrt")
    with monkeypatch.context() as m:
        m.setattr(installer, "open", gesperrt, raising=False)
        config.save({"ki": "nein"})
    assert datei.read_bytes() == vorher


def test_beschaedigte_datei_bleibt_erhalten(datei):
    datei.write_text('{"ki_server": "open', encoding="utf-8")
    config.save({"ki": "nein"})
    assert (datei.parent / "config.json.defekt").read_text(encoding="utf-8") == '{"ki_server": "open'
    assert json.loads(datei.read_text(encoding="utf-8"))["ki"] == "nein"


def test_einrichtung_schreibt_keine_alten_werte_zurueck(datei, monkeypatch):
    config.save({"ki_server": "ollama"})
    monkeypatch.setattr(installer, "ensure_tesseract", lambda auto: None)
    # während der Installation wählt der Nutzer vLLM
    monkeypatch.setattr(installer, "ensure_oda", lambda: config.save({"ki_server": "openai"}))
    installer.setup(auto=True, with_ai=False, python_env=False)
    assert config.load()["ki_server"] == "openai"
