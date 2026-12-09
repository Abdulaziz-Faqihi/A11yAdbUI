"""Tests verifying that GUI components can be imported and instantiated headlessly."""

import os
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication

from a11yadbui.bootstrap import create_app
from a11yadbui.infrastructure.settings.json_settings_repository import JsonSettingsRepository
from a11yadbui.presentation.tabs.about_tab import AboutTab
from a11yadbui.presentation.tabs.apps_tab import AppsTab
from a11yadbui.presentation.tabs.devices_tab import DevicesTab
from a11yadbui.presentation.tabs.logcat_tab import LogcatTab
from a11yadbui.presentation.tabs.screen_tab import ScreenTab
from a11yadbui.presentation.tabs.settings_tab import SettingsTab
from a11yadbui.presentation.tabs.shell_tab import ShellTab
from a11yadbui.presentation.windows.main_window import MainWindow
from tests.mocks.fake_adb import FakeAdbClient


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Fixture providing a QApplication instance in offscreen mode for test execution."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        return QApplication(["--platform", "offscreen"])
    assert isinstance(app, QApplication)
    return app


def test_main_window_structure(qapp: QApplication) -> None:
    """Verify MainWindow initializes with 7 accessible tabs and a status bar."""
    window = MainWindow()
    try:
        assert window.windowTitle() == "A11yAdbUI"
        assert window.tabs.count() == 7

        # Verify tabs exist and have expected types
        tab_widgets = [window.tabs.widget(i) for i in range(window.tabs.count())]
        assert any(isinstance(w, DevicesTab) for w in tab_widgets)
        assert any(isinstance(w, AppsTab) for w in tab_widgets)
        assert any(isinstance(w, ShellTab) for w in tab_widgets)
        assert any(isinstance(w, LogcatTab) for w in tab_widgets)
        assert any(isinstance(w, ScreenTab) for w in tab_widgets)
        assert any(isinstance(w, SettingsTab) for w in tab_widgets)
        assert any(isinstance(w, AboutTab) for w in tab_widgets)

        # Verify accessibility metadata
        assert window.accessibleName() == "A11yAdbUI Main Window"
        assert window.tabs.accessibleName() == "Application Sections"

        # Verify status bar
        assert window.status_bar is not None
        assert window.status_bar.currentMessage() == "Ready"
    finally:
        window.close()
        window.dispose()


def test_create_app_bootstrap(qapp: QApplication, tmp_path: Path) -> None:
    """Verify composition root initializes ApplicationState, EventBus, and MainWindow."""
    repo = JsonSettingsRepository(file_path=tmp_path / "settings.json")
    context = create_app(
        ["--platform", "offscreen"],
        adb_client=FakeAdbClient(),
        settings_repository=repo,
        command_history_file=tmp_path / "command_history.json",
    )
    try:
        assert context.state is not None
        assert context.event_bus is not None
        assert context.main_window is not None
        assert context.qapp is not None
    finally:
        context.main_window.close()
        context.shutdown()
