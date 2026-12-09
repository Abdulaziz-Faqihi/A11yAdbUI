"""The confirm_destructive_actions setting controls the Apps confirmation dialogs."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from PySide6.QtWidgets import QApplication

from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.package_info import PackageInfo
from a11yadbui.core.models.settings import AppSettings
from a11yadbui.presentation.dialogs.confirmation_dialog import ConfirmationDialog
from a11yadbui.presentation.tabs.apps_tab import AppsTab


def _tab(confirm: bool) -> tuple[AppsTab, MagicMock]:
    settings_manager = MagicMock()
    settings_manager.get_settings.return_value = AppSettings(confirm_destructive_actions=confirm)
    tab = AppsTab(settings_manager=settings_manager)
    tab.package_manager = MagicMock()
    tab.operation_manager = MagicMock()
    device = Device(serial="S", state=DeviceState.CONNECTED)
    tab._get_active_serial = lambda: device.serial  # type: ignore[method-assign]
    pkg = PackageInfo(package_name="com.example", label="Example")
    tab._get_selected_package = lambda: pkg  # type: ignore[method-assign]
    run = MagicMock()
    tab._run_async_operation = run  # type: ignore[method-assign]
    return tab, run


@pytest.mark.parametrize("action", ["on_uninstall_clicked", "on_clear_data_clicked"])
def test_dialog_skipped_when_confirmations_disabled(qapp: QApplication, action: str) -> None:
    tab, run = _tab(confirm=False)
    with patch.object(ConfirmationDialog, "confirm_action") as dialog:
        getattr(tab, action)()
    dialog.assert_not_called()
    run.assert_called_once()


@pytest.mark.parametrize("action", ["on_uninstall_clicked", "on_clear_data_clicked"])
def test_dialog_shown_when_confirmations_enabled(qapp: QApplication, action: str) -> None:
    tab, run = _tab(confirm=True)
    with patch.object(ConfirmationDialog, "confirm_action", return_value=False) as dialog:
        getattr(tab, action)()
    dialog.assert_called_once()
    run.assert_not_called()
