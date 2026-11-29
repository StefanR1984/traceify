"""Komponenten: KI-Zustand je Server, ODA File Converter nachinstallieren."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from traceify import installer
from traceify.ai import OpenAICompatClient
from traceify.export import dwg

VLLM = {"ki_server": "openai", "openai_url": "http://127.0.0.1:9/v1"}


def test_status_zeigt_vllm_statt_ollama(monkeypatch):
    monkeypatch.setattr(OpenAICompatClient, "model_names", lambda self: ["Beispiel-Modell"])
    monkeypatch.setattr(OpenAICompatClient, "version", lambda self: "vLLM 1.2.3")
    st = installer._ai_status(VLLM)
    assert st["KI-Modelle"] == "Beispiel-Modell" and "vLLM 1.2.3" in st["KI-Server"]
    assert not any("Ollama" in k for k in st)


def test_status_vllm_nicht_erreichbar():
    assert installer._ai_status(VLLM) == {"KI-Server": None, "KI-Modelle": None}


@pytest.fixture
def einrichtung(monkeypatch):
    """setup() ohne Nebenwirkungen; sammelt, was es installieren würde."""
    rufe = []
    monkeypatch.setattr(installer, "ensure_tesseract", lambda auto: None)
    monkeypatch.setattr(installer, "save_config", lambda cfg: None)
    monkeypatch.setattr(installer, "ensure_oda", lambda: rufe.append("oda"))
    monkeypatch.setattr(installer, "ensure_ollama", lambda *a: rufe.append("ollama"))
    return rufe


@pytest.mark.parametrize("cfg, auto, erwartet", [
    (VLLM, True, ["oda"]), ({}, True, ["oda", "ollama"]), ({}, None, ["ollama"])])
def test_setup_installiert_passend(monkeypatch, einrichtung, cfg, auto, erwartet):
    monkeypatch.setattr(installer, "load_config", lambda: dict(cfg))
    installer.setup(auto=auto, python_env=False)
    assert einrichtung == erwartet


def test_oda_falsche_pruefsumme_wird_nicht_ausgefuehrt(monkeypatch):
    def laden(url, dest, label=""):
        with open(dest, "wb") as f:
            f.write(b"falsch")
    meldungen, befehle = [], []
    monkeypatch.setattr(dwg, "find_oda", lambda: None)
    monkeypatch.setattr(installer, "IS_WIN", True)
    monkeypatch.setattr(installer, "winget", lambda *a, **k: False)
    monkeypatch.setattr(installer, "download", laden)
    monkeypatch.setattr(installer, "run", lambda *a, **k: befehle.append(a))
    monkeypatch.setattr(installer, "LOG", meldungen.append)
    installer.ensure_oda()
    assert not befehle and any("Prüfsumme" in m for m in meldungen)


def test_dialog_blendet_ollama_bei_vllm_aus(monkeypatch):
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from traceify.gui import components_dialog as cd
    for cfg, weg in ((VLLM, True), ({}, False)):
        monkeypatch.setattr(cd.config, "load", lambda c=cfg: dict(c))
        monkeypatch.setattr(cd.ComponentsDialog, "check", lambda self: None)
        dlg = cd.ComponentsDialog()
        assert dlg.with_ai.isHidden() is weg and dlg.model.isHidden() is weg
        dlg._show_state({"KI-Server": "<img src=x>"})
        assert "<img" not in dlg.state.text()
    app.processEvents()


def test_programme_mit_festem_pfad(monkeypatch, tmp_path):
    befehle = []
    monkeypatch.setattr(installer, "run", lambda cmd, **k: befehle.append(cmd) or 0)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert not installer.winget("X") and not befehle
    exe = tmp_path / "Microsoft" / "WindowsApps" / "winget.exe"
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")
    assert installer.winget("X") and befehle[0][0] == str(exe)
