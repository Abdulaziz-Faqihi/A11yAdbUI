"""Integration tests for AppsTab GUI interaction and accessibility."""

import os
import time
from unittest.mock import patch

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.managers.package_manager import PackageManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbResult
from a11yadbui.core.models.device import Device
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.presentation.tabs.apps_tab import AppsTab
from tests.mocks.fake_adb import FakeAdbClient


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Fixture providing headless QApplication."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        return QApplication(["--platform", "offscreen"])
    assert isinstance(app, QApplication)
    return app


def _spin_events(timeout_seconds: float = 0.5) -> None:
    """Process Qt event loop events until timeout."""
    start = time.time()
    while time.time() - start < timeout_seconds:
        QCoreApplication.processEvents()
        time.sleep(0.01)


def test_apps_tab_no_device_state(qapp: QApplication) -> None:
    """Verify AppsTab displays disabled actions and warning when no active device exists."""
    event_bus = EventBus()
    state = ApplicationState()
    client = FakeAdbClient(devices=[])
    dev_mgr = DeviceManager(adb_client=client, event_bus=event_bus, state=state)
    op_mgr = OperationManager(event_bus=event_bus, state=state)
    pkg_mgr = PackageManager(
        adb_client=client,
        operation_manager=op_mgr,
        event_bus=event_bus,
        state=state,
    )

    tab = AppsTab(
        package_manager=pkg_mgr,
        device_manager=dev_mgr,
        operation_manager=op_mgr,
        event_bus=event_bus,
    )

    assert "No connected Android device selected" in tab.status_label.text()
    assert tab.table.rowCount() == 0
    assert tab.install_btn.isEnabled() is False
    assert tab.refresh_btn.isEnabled() is False
    assert tab.launch_btn.isEnabled() is False
    assert tab.uninstall_btn.isEnabled() is False


def test_apps_tab_device_connected_and_table_population(qapp: QApplication) -> None:
    """Verify AppsTab populates table from ADB output and handles search/selection."""
    stdout_f = (
        "package:/system/priv-app/Settings/Settings.apk=com.android.settings\n"
        "package:/data/app/com.example.calculator/base.apk=com.example.calculator\n"
        "package:/data/app/com.example.disabledapp/base.apk=com.example.disabledapp\n"
    )
    stdout_d = "package:com.example.disabledapp\n"
    responses = {
        "pm list packages -f -u": AdbResult(exit_code=0, stdout=stdout_f, stderr=""),
        "pm list packages -d": AdbResult(exit_code=0, stdout=stdout_d, stderr=""),
    }
    client = FakeAdbClient(responses=responses)
    event_bus = EventBus()
    state = ApplicationState()
    dev_mgr = DeviceManager(adb_client=client, event_bus=event_bus, state=state)
    op_mgr = OperationManager(event_bus=event_bus, state=state)
    pkg_mgr = PackageManager(
        adb_client=client,
        operation_manager=op_mgr,
        event_bus=event_bus,
        state=state,
    )

    # Pre-select active device
    device = Device(serial="emulator-5554", state=DeviceState.CONNECTED)
    state.devices = [device]
    state.current_device = device

    tab = AppsTab(
        package_manager=pkg_mgr,
        device_manager=dev_mgr,
        operation_manager=op_mgr,
        event_bus=event_bus,
    )

    # Allow background worker to populate UI
    _spin_events(timeout_seconds=0.3)

    assert tab.table.rowCount() == 3
    assert "Showing 3 of 3 application(s)" in tab.status_label.text()

    # Test search filter
    tab.search_input.setText("calculator")
    _spin_events(0.05)
    item = tab.table.item(0, 0)
    assert item is not None
    assert item.text() == "com.example.calculator"

    # Clear search filter
    tab.search_input.setText("")
    _spin_events(0.05)
    assert tab.table.rowCount() == 3

    # Test type filter (index 1 is User Applications)
    tab.type_combo.setCurrentIndex(1)
    _spin_events(0.05)
    assert tab.table.rowCount() == 2

    # Reset type filter (index 0 is All)
    tab.type_combo.setCurrentIndex(0)
    _spin_events(0.05)
    assert tab.table.rowCount() == 3

    # Test selection enabling actions
    tab.table.selectRow(0)  # Settings (System, Enabled)
    _spin_events(0.05)
    assert tab.launch_btn.isEnabled() is True
    assert tab.toggle_enable_btn.isEnabled() is True
    assert tab.toggle_enable_btn.text() == "D&isable"

    # Select row 1 (calculator, enabled)
    tab.table.selectRow(1)
    _spin_events(0.05)
    assert tab.toggle_enable_btn.isEnabled() is True
    assert tab.toggle_enable_btn.text() == "D&isable"

    # Select disabled app (row 2 is disabledapp)
    tab.table.selectRow(2)
    _spin_events(0.05)
    assert tab.toggle_enable_btn.isEnabled() is True
    assert tab.toggle_enable_btn.text() == "E&nable"


def _create_populated_apps_tab(
    enable_detailed_descriptions: bool | None = None,
) -> tuple[AppsTab, OperationManager]:
    """Helper to create an AppsTab preloaded with test packages."""
    stdout_f = (
        "package:/system/priv-app/Settings/Settings.apk=com.android.settings\n"
        "package:/data/app/com.example.calculator/base.apk=com.example.calculator\n"
        "package:/data/app/com.example.disabledapp/base.apk=com.example.disabledapp\n"
    )
    stdout_d = "package:com.example.disabledapp\n"
    responses = {
        "pm list packages -f -u": AdbResult(exit_code=0, stdout=stdout_f, stderr=""),
        "pm list packages -d": AdbResult(exit_code=0, stdout=stdout_d, stderr=""),
    }
    client = FakeAdbClient(responses=responses)
    event_bus = EventBus()
    state = ApplicationState()
    dev_mgr = DeviceManager(adb_client=client, event_bus=event_bus, state=state)
    op_mgr = OperationManager(event_bus=event_bus, state=state)
    pkg_mgr = PackageManager(
        adb_client=client,
        operation_manager=op_mgr,
        event_bus=event_bus,
        state=state,
    )

    device = Device(serial="emulator-5554", state=DeviceState.CONNECTED)
    state.devices = [device]
    state.current_device = device

    tab = AppsTab(
        package_manager=pkg_mgr,
        device_manager=dev_mgr,
        operation_manager=op_mgr,
        event_bus=event_bus,
        enable_detailed_descriptions=enable_detailed_descriptions,
    )
    _spin_events(0.3)
    return tab, op_mgr


def test_apps_tab_context_menu_actions_and_handlers(qapp: QApplication) -> None:
    """Verify AppsTab context menu contains all application actions and triggers handlers."""
    tab, _ = _create_populated_apps_tab()

    # When no selection exists
    tab.table.clearSelection()
    assert tab.create_context_menu() is None

    # Select enabled user app (calculator, row 1)
    tab.table.selectRow(1)
    _spin_events(0.05)

    menu = tab.create_context_menu()
    assert menu is not None
    assert menu.accessibleName() == "Application Actions"

    action_map = {action.text(): action for action in menu.actions()}
    expected_texts = [
        "Launc&h",
        "&Force Stop",
        "&View Details",
        "Clear Da&ta",
        "D&isable",
        "&Uninstall",
    ]
    for text in expected_texts:
        assert text in action_map
        assert action_map[text].isEnabled() is True

    # Test handler dispatch
    with patch.object(tab, "on_launch_clicked") as mock_fn:
        action_map["Launc&h"].trigger()
        assert mock_fn.called

    with patch.object(tab, "on_force_stop_clicked") as mock_fn:
        action_map["&Force Stop"].trigger()
        assert mock_fn.called

    with patch.object(tab, "on_details_clicked") as mock_fn:
        action_map["&View Details"].trigger()
        assert mock_fn.called

    with patch.object(tab, "on_clear_data_clicked") as mock_fn:
        action_map["Clear Da&ta"].trigger()
        assert mock_fn.called

    with patch.object(tab, "on_toggle_enable_clicked") as mock_fn:
        action_map["D&isable"].trigger()
        assert mock_fn.called

    with patch.object(tab, "on_uninstall_clicked") as mock_fn:
        action_map["&Uninstall"].trigger()
        assert mock_fn.called

    # Select disabled app (row 2)
    tab.table.selectRow(2)
    _spin_events(0.05)
    menu_disabled = tab.create_context_menu()
    assert menu_disabled is not None
    action_map_disabled = {a.text(): a for a in menu_disabled.actions()}
    assert "E&nable" in action_map_disabled
    assert action_map_disabled["E&nable"].isEnabled() is True


def test_apps_tab_right_click_selects_row_and_opens_menu(qapp: QApplication) -> None:
    """Verify that right-clicking a row selects it before opening context menu."""
    tab, _ = _create_populated_apps_tab()

    # Pre-select row 0
    tab.table.selectRow(0)
    _spin_events(0.05)
    assert tab.table.currentRow() == 0

    # Right-click target is row 1
    item1 = tab.table.item(1, 0)
    assert item1 is not None
    pos1 = tab.table.visualItemRect(item1).center()

    with patch.object(tab, "_show_context_menu") as mock_show:
        tab._on_table_context_menu_requested(pos1)
        assert mock_show.called
        # Verify row 1 was selected before menu executed
        assert tab.table.currentRow() == 1
        pkg = tab._get_selected_package()
        assert pkg is not None
        assert pkg.package_name == "com.example.calculator"


def test_apps_tab_menu_key_and_shift_f10_open_menu(qapp: QApplication) -> None:
    """Verify that Key_Menu and Shift+F10 open context menu on the selected row."""
    tab, _ = _create_populated_apps_tab()

    tab.table.selectRow(1)
    _spin_events(0.05)

    with patch.object(tab, "_show_context_menu") as mock_show:
        # 1. Test Key_Menu
        k_menu = QKeyEvent(
            QEvent.Type.KeyPress,
            Qt.Key.Key_Menu,
            Qt.KeyboardModifier.NoModifier,
        )
        tab.table.keyPressEvent(k_menu)
        assert mock_show.called

        mock_show.reset_mock()

        # 2. Test Shift+F10
        k_f10 = QKeyEvent(
            QEvent.Type.KeyPress,
            Qt.Key.Key_F10,
            Qt.KeyboardModifier.ShiftModifier,
        )
        tab.table.keyPressEvent(k_f10)
        assert mock_show.called


def test_apps_tab_context_menu_accessible_descriptions(qapp: QApplication) -> None:
    """Verify context menu accessible description honors enable_detailed_descriptions."""
    # Enabled detailed descriptions
    tab_detailed, _ = _create_populated_apps_tab(enable_detailed_descriptions=True)
    tab_detailed.table.selectRow(1)
    _spin_events(0.05)
    menu_detailed = tab_detailed.create_context_menu()
    assert menu_detailed is not None
    assert len(menu_detailed.accessibleDescription()) > 0

    # Disabled detailed descriptions
    tab_concise, _ = _create_populated_apps_tab(enable_detailed_descriptions=False)
    tab_concise.table.selectRow(1)
    _spin_events(0.05)
    menu_concise = tab_concise.create_context_menu()
    assert menu_concise is not None
    assert menu_concise.accessibleDescription() == ""
