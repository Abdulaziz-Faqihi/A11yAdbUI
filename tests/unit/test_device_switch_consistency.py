"""Tests ensuring Apps and Logcat never present data from a previously active device."""

from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock

from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.logcat_manager import LogcatManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.managers.package_manager import PackageManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.package_info import PackageInfo
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.presentation.tabs.apps_tab import AppsTab
from a11yadbui.presentation.tabs.logcat_tab import LogcatTab
from tests.mocks.fake_adb import FakeAdbClient

DEV_A = Device(serial="AAA", state=DeviceState.CONNECTED, model="A")
DEV_B = Device(serial="BBB", state=DeviceState.CONNECTED, model="B")
PKGS_A = [PackageInfo(package_name="com.device.a", label="Only On A")]
PKGS_B = [PackageInfo(package_name="com.device.b", label="Only On B")]


def _wait_until(qapp: QApplication, predicate: Any, timeout: float = 3.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        qapp.processEvents()
        if predicate():
            return True
        time.sleep(0.01)
    return False


def _build_apps_tab() -> tuple[AppsTab, DeviceManager, OperationManager, PackageManager]:
    devs = [DEV_A, DEV_B]
    client = FakeAdbClient(devices=devs)
    bus = EventBus()
    state = ApplicationState(devices=devs, current_device=DEV_A)
    dev_mgr = DeviceManager(adb_client=client, event_bus=bus, state=state)
    op_mgr = OperationManager(event_bus=bus, state=state)
    pkg_mgr = PackageManager(
        adb_client=client, operation_manager=op_mgr, event_bus=bus, state=state
    )
    pkg_mgr.list_packages = MagicMock(  # type: ignore[method-assign]
        side_effect=lambda serial, filter_type="all": PKGS_A if serial == "AAA" else PKGS_B
    )
    tab = AppsTab(
        package_manager=pkg_mgr, device_manager=dev_mgr, operation_manager=op_mgr, event_bus=bus
    )
    return tab, dev_mgr, op_mgr, pkg_mgr


def test_stale_package_list_is_discarded_after_device_switch(qapp: QApplication) -> None:
    tab, dev_mgr, op_mgr, _ = _build_apps_tab()
    assert _wait_until(qapp, lambda: not op_mgr.has_active_operation())
    qapp.processEvents()
    assert tab._all_packages == PKGS_A

    # Simulate a list operation for device A still in flight when B becomes active.
    op = op_mgr.create_operation(type="list_packages")
    tab._active_op_ids.add(op.id)
    tab._list_op_serials[op.id] = "AAA"
    dev_mgr.select_device("BBB")
    qapp.processEvents()

    tab._on_operation_completed_ui(op.id, PKGS_A)
    assert tab._all_packages != PKGS_A

    assert _wait_until(qapp, lambda: tab._all_packages == PKGS_B)
    assert tab._packages_serial == "BBB"
    assert tab.table.item(0, 0).text() == "Only On B"  # type: ignore[union-attr]


def test_refresh_requested_while_busy_runs_after_operation_finishes(qapp: QApplication) -> None:
    tab, _, op_mgr, pkg_mgr = _build_apps_tab()
    assert _wait_until(qapp, lambda: not op_mgr.has_active_operation())
    qapp.processEvents()
    pkg_mgr.list_packages.reset_mock()  # type: ignore[attr-defined]

    blocker = op_mgr.create_operation(type="shell_command")
    op_mgr.start_operation(blocker)
    tab.refresh_packages()
    assert tab._refresh_pending is True
    pkg_mgr.list_packages.assert_not_called()  # type: ignore[attr-defined]

    op_mgr.complete_operation(blocker.id, result=None)
    qapp.processEvents()
    assert _wait_until(qapp, lambda: pkg_mgr.list_packages.called)  # type: ignore[attr-defined]
    assert tab._refresh_pending is False


def test_switching_device_clears_previous_packages_immediately(qapp: QApplication) -> None:
    tab, dev_mgr, op_mgr, _ = _build_apps_tab()
    assert _wait_until(qapp, lambda: not op_mgr.has_active_operation())
    qapp.processEvents()

    blocker = op_mgr.create_operation(type="shell_command")
    op_mgr.start_operation(blocker)
    dev_mgr.select_device("BBB")
    qapp.processEvents()

    assert tab.table.rowCount() == 0
    assert tab._all_packages == []
    op_mgr.complete_operation(blocker.id, result=None)
    assert _wait_until(qapp, lambda: tab._all_packages == PKGS_B)


def test_logcat_stops_stream_when_active_device_changes(qapp: QApplication) -> None:
    def _endless(
        command: Any, target_device: Any = None, cancellation_token: Any = None
    ) -> Iterator[str]:
        while cancellation_token is not None and not cancellation_token.is_cancelled:
            yield "09-25 00:00:00.000 1 2 I Tag: message\n"
            time.sleep(0.02)

    devs = [DEV_A, DEV_B]
    client = FakeAdbClient(devices=devs)
    client.stream_command = _endless  # type: ignore[assignment,method-assign]
    bus = EventBus()
    state = ApplicationState(devices=devs, current_device=DEV_A)
    op_mgr = OperationManager(event_bus=bus, state=state)
    logcat_mgr = LogcatManager(
        adb_client=client, operation_manager=op_mgr, event_bus=bus, state=state
    )
    dev_mgr = DeviceManager(adb_client=client, event_bus=bus, state=state)
    tab = LogcatTab(logcat_manager=logcat_mgr, device_manager=dev_mgr, event_bus=bus)

    tab.start_btn.click()
    assert logcat_mgr.is_streaming
    assert logcat_mgr.current_serial == "AAA"

    dev_mgr.select_device("BBB")
    qapp.processEvents()

    assert _wait_until(qapp, lambda: not logcat_mgr.is_streaming)
    assert "BBB" in tab.device_banner.text()
    assert "BBB" in tab.status_label.text()
    assert tab.start_btn.isEnabled()
    assert not tab.stop_btn.isEnabled()
