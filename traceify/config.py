"""Zentrale Konfiguration (config.json im Programmordner, vom Installer geschrieben)."""
from __future__ import annotations

import json

from .installer import CONFIG_PATH, update_json  # Benutzerordner (auch für die EXE)

DEFAULTS = {
    "tesseract_cmd": None,
    "tessdata_dir": None,
    "ki": None,                      # "ja" / "nein"
    "ollama_url": "http://127.0.0.1:11434",
    "ollama_model": "gemma3:4b",
    "ollama_timeout": 300,
    "ki_server": "ollama",           # "ollama" oder "openai" (vLLM, LM Studio, llama.cpp …)
    "openai_url": "http://127.0.0.1:8000/v1",
    "openai_key": "",
    "openai_model": "",
}


def load() -> dict:
    cfg = dict(DEFAULTS)
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    return cfg


def save(updates: dict) -> dict:
    try:
        return update_json(CONFIG_PATH, updates, DEFAULTS)
    except OSError:
        return {**load(), **updates}
