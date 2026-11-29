"""Tests dürfen nie die echten Einstellungen des Nutzers lesen oder schreiben."""
import os
import tempfile

# vor dem ersten traceify-Import: installer legt den Pfad beim Laden fest
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="traceify_test_")
