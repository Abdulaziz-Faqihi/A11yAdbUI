"""Tests for right-to-left layout support."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from a11yadbui.localization import set_language
from a11yadbui.presentation.helpers.layout_direction import layout_direction_for_language
from a11yadbui.presentation.windows.main_window import MainWindow


def test_direction_for_languages() -> None:
    assert layout_direction_for_language("ar") == Qt.LayoutDirection.RightToLeft
    assert layout_direction_for_language("ar_EG") == Qt.LayoutDirection.RightToLeft
    assert layout_direction_for_language("en") == Qt.LayoutDirection.LeftToRight
    assert layout_direction_for_language("") == Qt.LayoutDirection.LeftToRight


def test_main_window_applies_rtl_for_arabic_and_ltr_for_english(qapp: QApplication) -> None:
    try:
        set_language("ar")
        window = MainWindow()
        assert QApplication.layoutDirection() == Qt.LayoutDirection.RightToLeft
        assert window.layoutDirection() == Qt.LayoutDirection.RightToLeft
        assert window.apps_tab.layoutDirection() == Qt.LayoutDirection.RightToLeft

        set_language("en")
        MainWindow()
        assert QApplication.layoutDirection() == Qt.LayoutDirection.LeftToRight
    finally:
        set_language("en")
        QApplication.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
