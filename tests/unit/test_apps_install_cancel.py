"""Tests for cancelling an APK installation from the Apps tab."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.managers.package_manager import PackageManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.operations.operation_result import OperationResult
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.presentation.tabs.apps_tab import AppsTab
from tests.mocks.fake_adb import FakeAdbClient


def _wait_until(qapp: QApplication, predicate: Any, timeout: float = 3.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        qapp.processEvents()
        if predicate():
            return True
        time.sleep(0.01)
    return False


def test_install_can_be_cancelled_with_accessible_button(
    qapp: QApplication, tmp_path: Path
) -> None:
    dev = Device(serial="S1", state=DeviceState.CONNECTED)
    client = FakeAdbClient(devices=[dev])
    bus = EventBus()
    state = ApplicationState(devices=[dev], current_device=dev)
    op_mgr = OperationManager(event_bus=bus, state=state)
    dev_mgr = DeviceManager(adb_client=client, event_bus=bus, state=state)
    pkg_mgr = PackageManager(
        adb_client=client, operation_manager=op_mgr, event_bus=bus, state=state
    )
    pkg_mgr.list_packages = MagicMock(return_value=[])  # type: ignore[method-assign]
    started = threading.Event()

    def _slow_install(serial: str, apk_path: Path, reinstall: bool, cancellation_token: Any) -> Any:
        started.set()
        while not cancellation_token.is_cancelled:
            time.sleep(0.01)
        return OperationResult(success=False)

    pkg_mgr.install_apk = _slow_install  # type: ignore[method-assign,assignment]
    tab = AppsTab(
        package_manager=pkg_mgr, device_manager=dev_mgr, operation_manager=op_mgr, event_bus=bus
    )
    assert _wait_until(qapp, lambda: not op_mgr.has_active_operation())
    qapp.processEvents()

    assert tab.cancel_install_btn.isEnabled() is False
    assert tab.cancel_install_btn.accessibleName() == "Cancel APK installation"

    apk = tmp_path / "app.apk"
    apk.write_bytes(b"x")
    with patch(
        "a11yadbui.presentation.tabs.apps_tab.QFileDialog.getOpenFileName",
        return_value=(str(apk), ""),
    ):
        tab.install_btn.click()
    assert started.wait(2)
    assert tab.cancel_install_btn.isEnabled() is True

    tab.cancel_install_btn.click()
    assert _wait_until(qapp, lambda: "cancelled" in tab.status_label.text().lower())
    assert tab.cancel_install_btn.isEnabled() is False
    assert tab._install_op_id is None
