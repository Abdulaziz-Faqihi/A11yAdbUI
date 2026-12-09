"""User-facing strings must go through the translation catalog."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.localization import get_translator
from a11yadbui.presentation.tabs.about_tab import AboutTab
from a11yadbui.presentation.tabs.devices_tab import DevicesTab
from tests.mocks.fake_adb import FakeAdbClient

FAKE_PO = """msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"

msgid "Version: {version}"
msgstr "الإصدار: {version}"

msgid "ADB Provider: {provider}"
msgstr "مزود ADB: {provider}"

msgid "{count} device detected. No active device selected."
msgid_plural "{count} devices detected. No active device selected."
msgstr[0] "لا توجد أجهزة."
msgstr[1] "جهاز واحد."
msgstr[2] "جهازان."
msgstr[3] "{count} أجهزة."
msgstr[4] "{count} جهازًا."
msgstr[5] "{count} جهاز."
"""


def _activate(tmp_path: Path) -> None:
    (tmp_path / "ar").mkdir()
    (tmp_path / "ar" / "a11yadbui.po").write_text(FAKE_PO, encoding="utf-8")
    get_translator().set_language("ar", languages_dir=tmp_path)


def test_about_information_lines_are_translated(qapp: QApplication, tmp_path: Path) -> None:
    _activate(tmp_path)
    tab = AboutTab()
    assert "الإصدار:" in tab.app_info_edit.toPlainText()
    assert "مزود ADB:" in tab.adb_info_edit.toPlainText()


def test_device_count_uses_plural_forms(qapp: QApplication, tmp_path: Path) -> None:
    _activate(tmp_path)
    devs = [
        Device(serial="A", state=DeviceState.CONNECTED),
        Device(serial="B", state=DeviceState.CONNECTED),
    ]
    bus = EventBus()
    manager = DeviceManager(
        adb_client=FakeAdbClient(devices=devs), event_bus=bus, state=ApplicationState(devices=devs)
    )
    tab = DevicesTab(device_manager=manager, event_bus=bus)
    tab._update_status(None)
    assert tab.status_label.text() == "جهازان."


def test_unknown_connection_type_is_translatable() -> None:
    assert DevicesTab._format_connection_type("bluetooth") == "Other (bluetooth)"
