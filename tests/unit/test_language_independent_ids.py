"""Internal logic must not depend on translated display text."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.recording_state import RecordingState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.localization import get_translator
from a11yadbui.presentation.tabs.devices_tab import DevicesTab
from a11yadbui.presentation.tabs.screen_tab import ScreenTab
from tests.mocks.fake_adb import FakeAdbClient

FAKE_AR_PO = """msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"

msgid "{serial} (Active)"
msgstr "(نشط) {serial}"

msgid "Transferring recording from device..."
msgstr "جارٍ نقل التسجيل من الجهاز..."
"""


def _activate_fake_arabic(tmp_path: Path) -> None:
    (tmp_path / "ar").mkdir()
    (tmp_path / "ar" / "a11yadbui.po").write_text(FAKE_AR_PO, encoding="utf-8")
    get_translator().set_language("ar", languages_dir=tmp_path)


def test_device_selection_uses_serial_data_not_display_text(
    qapp: QApplication, tmp_path: Path
) -> None:
    _activate_fake_arabic(tmp_path)
    devs = [
        Device(serial="SER-1", state=DeviceState.CONNECTED),
        Device(serial="SER-2", state=DeviceState.CONNECTED),
    ]
    bus = EventBus()
    state = ApplicationState(devices=devs, current_device=devs[0])
    manager = DeviceManager(adb_client=FakeAdbClient(devices=devs), event_bus=bus, state=state)
    tab = DevicesTab(device_manager=manager, event_bus=bus)

    item = tab.table.item(0, 0)
    assert item is not None
    assert item.text().startswith("(نشط)")
    assert item.data(Qt.ItemDataRole.UserRole) == "SER-1"

    tab.table.selectRow(1)
    current = manager.get_current_device()
    assert current is not None and current.serial == "SER-2"

    tab.table.selectRow(0)
    current = manager.get_current_device()
    assert current is not None and current.serial == "SER-1"


def test_transfer_phase_detected_in_translated_ui(qapp: QApplication, tmp_path: Path) -> None:
    _activate_fake_arabic(tmp_path)
    tab = ScreenTab()
    tab._recording_state = RecordingState.STOPPING
    tab._active_op_ids.add("op1")

    # The message text is irrelevant: only the language-independent phase id counts.
    tab._on_operation_progress_slot("op1", None, "any translated text", "")
    assert tab._recording_state == RecordingState.STOPPING

    tab._on_operation_progress_slot("op1", None, "جارٍ نقل التسجيل من الجهاز...", "transferring")
    assert tab._recording_state == RecordingState.TRANSFERRING
