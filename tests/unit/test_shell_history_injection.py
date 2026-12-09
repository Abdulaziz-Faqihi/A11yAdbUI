"""ShellTab and MainWindow accept an injected CommandHistory."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QApplication

from a11yadbui.application.services.command_history import CommandHistory
from a11yadbui.presentation.tabs.shell_tab import ShellTab
from a11yadbui.presentation.windows.main_window import MainWindow


def test_shell_tab_defaults_to_in_memory_history(qapp: QApplication) -> None:
    tab = ShellTab()
    assert tab.history.persistence_file is None


def test_shell_tab_uses_injected_history(qapp: QApplication, tmp_path: Path) -> None:
    history = CommandHistory(persistence_file=tmp_path / "h.json")
    tab = ShellTab(command_history=history)
    assert tab.history is history
    assert tab.input_edit.history is history


def test_main_window_passes_history_to_shell_tab(qapp: QApplication) -> None:
    history = CommandHistory()
    window = MainWindow(command_history=history)
    assert window.shell_tab.history is history
