"""A headless UI smoke test; the real microphone is intentionally not exercised in CI."""

from __future__ import annotations

import importlib
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_main_window_constructs_and_closes():
    pytest.importorskip("PySide6")
    QApplication = importlib.import_module("PySide6.QtWidgets").QApplication
    SikaWindow = importlib.import_module("sika.app").SikaWindow

    application = QApplication.instance() or QApplication([])
    window = SikaWindow()

    assert application is not None
    assert window.windowTitle() == "SIKA — Voice Desktop Assistant"
    assert window.minimumWidth() == 900
    assert window.orb.state == "idle"
    window._set_status("Listening… speak now")
    assert window.orb.state == "listening"
    assert window.skills.dispatch("run arbitrary shell text").handled is False

    window.close()
    application.processEvents()
