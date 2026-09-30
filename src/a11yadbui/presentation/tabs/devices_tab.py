"""Devices tab displaying connected devices with accessible table navigation."""

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event import CurrentDeviceChangedEvent, DeviceListChangedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.localization import _
from a11yadbui.presentation.accessibility import apply_accessible_descriptions
from a11yadbui.presentation.widgets.accessible_table import AccessibleTableWidget


class DeviceSignalBridge(QObject):
    """Bridges Core EventBus events to Qt Signals for thread-safe UI updates."""

    devices_updated = Signal(list)
    current_device_updated = Signal(object)


class DevicesTab(QWidget):
    """Tab displaying connected Android devices with selection and refresh capabilities."""

    def __init__(
        self,
        device_manager: DeviceManager | None = None,
        event_bus: EventBus | None = None,
        enable_detailed_descriptions: bool | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.device_manager = device_manager
        self.event_bus = event_bus
        self._enable_detailed_descriptions = (
            enable_detailed_descriptions if enable_detailed_descriptions is not None else True
        )

        self.setAccessibleName(_("Devices Tab"))

        self._signal_bridge = DeviceSignalBridge()
        self._signal_bridge.devices_updated.connect(self._on_devices_updated_ui)
        self._signal_bridge.current_device_updated.connect(self._on_current_device_updated_ui)

        self._init_ui()
        self._subscribe_events()

        if self.device_manager is not None:
            self._update_table(self.device_manager.get_devices())
            self._update_status(self.device_manager.get_current_device())

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Header controls
        header_layout = QHBoxLayout()
        self.status_label = QLabel(_("No devices detected."), self)
        self.status_label.setAccessibleName(_("Device status summary"))
        header_layout.addWidget(self.status_label)

        header_layout.addStretch()

        self.refresh_btn = QPushButton(_("&Refresh Devices"), self)
        self.refresh_btn.setAccessibleName(_("Refresh Devices"))
        self.refresh_btn.clicked.connect(self.on_refresh_clicked)
        header_layout.addWidget(self.refresh_btn)

        layout.addLayout(header_layout)

        # Devices table
        self.table = AccessibleTableWidget(self)
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels([_("Serial"), _("State"), _("Model"), _("Connection")])
        self.table.set_accessible_name(_("Connected Android Devices"))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)

        layout.addWidget(self.table)
        self.apply_detailed_descriptions(self._enable_detailed_descriptions)

    def apply_detailed_descriptions(self, enabled: bool) -> None:
        """Apply or clear detailed accessible descriptions for DevicesTab controls."""
        self._enable_detailed_descriptions = enabled
        descriptions = {
            self: _(
                "View connected Android devices, refresh connections, and select active device."
            ),
            self.refresh_btn: _("Scan for connected Android devices. Keyboard shortcut: Alt+R."),
            self.table: _(
                "Table of detected Android devices. "
                "Use Up and Down arrow keys to navigate and select."
            ),
        }
        apply_accessible_descriptions(descriptions, enabled=enabled)

    def _subscribe_events(self) -> None:
        if self.event_bus is None:
            return

        def handle_device_list(event: DeviceListChangedEvent) -> None:
            self._signal_bridge.devices_updated.emit(event.devices)

        def handle_current_device(event: CurrentDeviceChangedEvent) -> None:
            self._signal_bridge.current_device_updated.emit(event.device)

        self.event_bus.subscribe(DeviceListChangedEvent, handle_device_list)
        self.event_bus.subscribe(CurrentDeviceChangedEvent, handle_current_device)

    def on_refresh_clicked(self) -> None:
        """Trigger device discovery via DeviceManager."""
        if self.device_manager is None:
            return
        devices = self.device_manager.refresh_devices()
        self._update_table(devices)
        self._update_status(self.device_manager.get_current_device())

    def _on_selection_changed(self) -> None:
        selected_rows = self.table.selectionModel().selectedRows()
        if not selected_rows or self.device_manager is None:
            return
        row = selected_rows[0].row()
        serial_item = self.table.item(row, 0)
        if serial_item:
            serial = serial_item.text().split()[0].strip()
            self.device_manager.select_device(serial)

    def _on_devices_updated_ui(self, devices: list[Device]) -> None:
        self._update_table(devices)
        if self.device_manager is not None:
            self._update_status(self.device_manager.get_current_device())

    def _on_current_device_updated_ui(self, device: Device | None) -> None:
        self._update_status(device)
        self._highlight_current_device(device)

    def _update_table(self, devices: list[Device]) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(len(devices))

        current_dev = self.device_manager.get_current_device() if self.device_manager else None
        current_serial = current_dev.serial if current_dev else None

        active_row = -1
        for row, dev in enumerate(devices):
            is_active = dev.serial == current_serial
            serial_text = (
                _("{serial} (Active)").format(serial=dev.serial) if is_active else dev.serial
            )

            state_text = self._format_state(dev.state)
            model_text = dev.model or _("Unknown Model")
            conn_text = dev.connection_type.capitalize() if dev.connection_type else _("Unknown")

            item_serial = QTableWidgetItem(serial_text)
            item_state = QTableWidgetItem(state_text)
            item_model = QTableWidgetItem(model_text)
            item_conn = QTableWidgetItem(conn_text)

            self.table.setItem(row, 0, item_serial)
            self.table.setItem(row, 1, item_state)
            self.table.setItem(row, 2, item_model)
            self.table.setItem(row, 3, item_conn)

            if is_active:
                active_row = row

        self.table.blockSignals(False)

        if active_row >= 0:
            self.table.selectRow(active_row)

    def _highlight_current_device(self, device: Device | None) -> None:
        if self.device_manager is None:
            return
        devices = self.device_manager.get_devices()
        self._update_table(devices)

    def _update_status(self, current_device: Device | None) -> None:
        if self.device_manager is None:
            self.status_label.setText(_("Device manager unavailable."))
            return

        devices = self.device_manager.get_devices()
        count = len(devices)

        if count == 0:
            self.status_label.setText(_("No Android devices connected."))
        elif current_device is not None:
            state_desc = self._format_state(current_device.state)
            self.status_label.setText(
                _("{count} device(s) detected. Active: {serial} ({state})").format(
                    count=count, serial=current_device.serial, state=state_desc
                )
            )
        else:
            self.status_label.setText(
                _("{count} device(s) detected. No active device selected.").format(count=count)
            )

    @staticmethod
    def _format_state(state: DeviceState) -> str:
        mapping = {
            DeviceState.CONNECTED: _("Connected / Authorized"),
            DeviceState.UNAUTHORIZED: _("Unauthorized (Accept prompt on device)"),
            DeviceState.OFFLINE: _("Device Offline"),
            DeviceState.CONNECTING: _("Connecting..."),
            DeviceState.DISCONNECTED: _("Disconnected"),
            DeviceState.UNKNOWN: _("Unknown State"),
        }
        return mapping.get(state, _("Unknown"))
