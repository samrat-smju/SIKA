"""Tests for the always-on-top SIKA floating orb."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_floating_orb_is_always_on_top_and_tracks_state():
    import importlib

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    FloatingOrb = importlib.import_module("sika.orb").FloatingOrb
    app = QApplication.instance() or QApplication([])

    orb = FloatingOrb()
    assert orb.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
    assert orb.state == "idle"

    orb.set_state("listening")
    assert orb.state == "listening"

    orb.close()
    app.processEvents()


def test_floating_orb_click_emits_activation():
    import importlib

    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication

    FloatingOrb = importlib.import_module("sika.orb").FloatingOrb
    app = QApplication.instance() or QApplication([])
    orb = FloatingOrb()
    activations = []
    orb.activated.connect(lambda: activations.append(True))
    orb.show()
    QTest.mouseClick(orb, Qt.MouseButton.LeftButton)
    assert activations == [True]

    orb.close()
    app.processEvents()
