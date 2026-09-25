"""Logcat tab providing real-time accessible Android system logs viewing and filtering."""

from collections import deque
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.logcat_manager import LogcatManager
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.log_level import LogLevel
from a11yadbui.core.events.event import CurrentDeviceChangedEvent, DeviceDisconnectedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.log_entry import LogEntry
from a11yadbui.presentation.accessibility import apply_accessible_descriptions
from a11yadbui.presentation.widgets import AccessibleTextEditReadOnly


class LogcatSignalBridge(QObject):
    """Bridges asynchronous LogcatManager callbacks safely to the Qt main thread."""

    entries_received = Signal(list)
    device_changed = Signal(object)
    status_updated = Signal(str)


class LogcatTab(QWidget):
    """Accessible Logcat viewer providing streaming, bounded buffering, and filtering."""

    def __init__(
        self,
        logcat_manager: LogcatManager | None = None,
        device_manager: DeviceManager | None = None,
        event_bus: EventBus | None = None,
        enable_detailed_descriptions: bool | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.logcat_manager = logcat_manager
        self.device_manager = device_manager
        self.event_bus = event_bus
        self._enable_detailed_descriptions = (
            enable_detailed_descriptions if enable_detailed_descriptions is not None else True
        )

        self.setAccessibleName("Logcat Tab")

        self._incoming_queue: deque[LogEntry] = deque()
        self._is_repopulating = False

        self._signal_bridge = LogcatSignalBridge()
        self._signal_bridge.entries_received.connect(self._on_entries_received)
        self._signal_bridge.device_changed.connect(self._on_device_changed)
        self._signal_bridge.status_updated.connect(self._set_status)

        # Batch UI flush timer (250ms) to ensure high-performance rendering under log flood
        self._flush_timer = QTimer(self)
        self._flush_timer.setInterval(250)
        self._flush_timer.timeout.connect(self._flush_incoming_queue)

        self._build_ui()
        if self.event_bus is not None:
            self._subscribe_events()
        if self.logcat_manager is not None:
            self._update_device_banner(self.logcat_manager.state.current_device)
        else:
            self._update_device_banner(None)

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(8)

        # 1. Device Info Banner
        self.device_banner = QLabel("Device: None", self)
        self.device_banner.setAccessibleName("Current target device")
        main_layout.addWidget(self.device_banner)

        # 2. Controls & Actions Group
        controls_group = QGroupBox("Logcat Controls", self)
        controls_layout = QHBoxLayout(controls_group)
        controls_layout.setSpacing(8)

        self.start_btn = QPushButton("&Start Logcat", self)
        self.start_btn.setAccessibleName("Start Logcat streaming")
        self.start_btn.clicked.connect(self._on_start_clicked)
        controls_layout.addWidget(self.start_btn)

        self.stop_btn = QPushButton("S&top Logcat", self)
        self.stop_btn.setAccessibleName("Stop Logcat streaming")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._on_stop_clicked)
        controls_layout.addWidget(self.stop_btn)

        self.clear_btn = QPushButton("&Clear Logs", self)
        self.clear_btn.setAccessibleName("Clear log output")
        self.clear_btn.clicked.connect(self._on_clear_clicked)
        controls_layout.addWidget(self.clear_btn)

        self.export_btn = QPushButton("&Export Logs...", self)
        self.export_btn.setAccessibleName("Export log entries to file")
        self.export_btn.clicked.connect(self._on_export_clicked)
        controls_layout.addWidget(self.export_btn)

        self.autoscroll_cb = QCheckBox("&Auto-scroll", self)
        self.autoscroll_cb.setAccessibleName("Auto-scroll output")
        self.autoscroll_cb.setChecked(True)
        controls_layout.addWidget(self.autoscroll_cb)

        controls_layout.addStretch()
        main_layout.addWidget(controls_group)

        # 3. Filtering Group
        filter_group = QGroupBox("Filter Logs", self)
        filter_layout = QHBoxLayout(filter_group)
        filter_layout.setSpacing(8)

        # Minimum Log Level
        level_label = QLabel("&Level:", self)
        self.level_combo = QComboBox(self)
        level_label.setBuddy(self.level_combo)
        self.level_combo.setAccessibleName("Minimum log level filter")
        self.level_combo.addItem("All (Verbose)", LogLevel.VERBOSE)
        self.level_combo.addItem("Debug", LogLevel.DEBUG)
        self.level_combo.addItem("Info", LogLevel.INFO)
        self.level_combo.addItem("Warning", LogLevel.WARNING)
        self.level_combo.addItem("Error", LogLevel.ERROR)
        self.level_combo.addItem("Fatal", LogLevel.FATAL)
        self.level_combo.currentIndexChanged.connect(self._on_filter_changed)
        filter_layout.addWidget(level_label)
        filter_layout.addWidget(self.level_combo)

        # Tag Filter
        tag_label = QLabel("Ta&g:", self)
        self.tag_edit = QLineEdit(self)
        tag_label.setBuddy(self.tag_edit)
        self.tag_edit.setAccessibleName("Tag filter")
        self.tag_edit.setPlaceholderText("Filter tag...")
        self.tag_edit.textChanged.connect(self._on_filter_changed)
        filter_layout.addWidget(tag_label)
        filter_layout.addWidget(self.tag_edit)

        # PID Filter
        pid_label = QLabel("&PID:", self)
        self.pid_edit = QLineEdit(self)
        pid_label.setBuddy(self.pid_edit)
        self.pid_edit.setAccessibleName("Process ID filter")
        self.pid_edit.setPlaceholderText("Filter PID...")
        self.pid_edit.textChanged.connect(self._on_filter_changed)
        filter_layout.addWidget(pid_label)
        filter_layout.addWidget(self.pid_edit)

        # Text Search
        search_label = QLabel("Sea&rch:", self)
        self.search_edit = QLineEdit(self)
        search_label.setBuddy(self.search_edit)
        self.search_edit.setAccessibleName("Message search filter")
        self.search_edit.setPlaceholderText("Search messages...")
        self.search_edit.textChanged.connect(self._on_filter_changed)
        filter_layout.addWidget(search_label)
        filter_layout.addWidget(self.search_edit)

        main_layout.addWidget(filter_group)

        # 4. Log Display Console
        log_label = QLabel("Log &Output:", self)
        self.log_edit = AccessibleTextEditReadOnly(self)
        log_label.setBuddy(self.log_edit)
        self.log_edit.set_accessible_name("Logcat output console")
        # Bound visible console lines to 1000 to maintain high screen reader responsiveness,
        # while the backend LogcatManager buffer retains the full user-configured history.
        self.log_edit.setMaximumBlockCount(1000)
        main_layout.addWidget(log_label)
        main_layout.addWidget(self.log_edit, stretch=1)

        # 5. Status Announcement Line
        self.status_label = QLabel("Status: Idle.", self)
        self.status_label.setAccessibleName("Logcat status")
        main_layout.addWidget(self.status_label)

        self.apply_detailed_descriptions(self._enable_detailed_descriptions)

    def apply_detailed_descriptions(self, enabled: bool) -> None:
        """Apply or clear detailed accessible descriptions for LogcatTab controls."""
        self._enable_detailed_descriptions = enabled
        descriptions = {
            self: "View, stream, filter, and export real-time Android device logs.",
            self.start_btn: "Begin streaming logcat output from the active device.",
            self.stop_btn: "Stop the active logcat streaming operation.",
            self.clear_btn: "Clear displayed logs and reset the in-memory buffer.",
            self.export_btn: "Save currently filtered logs to a text file.",
            self.autoscroll_cb: "When checked, automatically scroll to the latest log line.",
            self.level_combo: "Show only log messages at or above this severity level.",
            self.tag_edit: "Filter logs matching component tag substring.",
            self.pid_edit: "Filter logs by exact process ID number.",
            self.search_edit: "Search log message body for text substring.",
            self.log_edit: (
                "Displays incoming device logcat entries. Use arrow keys to review lines."
            ),
        }
        apply_accessible_descriptions(descriptions, enabled=enabled)

    def _subscribe_events(self) -> None:
        if self.event_bus is None:
            return
        self.event_bus.subscribe(
            CurrentDeviceChangedEvent,
            lambda e: self._signal_bridge.device_changed.emit(e.device),
        )
        self.event_bus.subscribe(
            DeviceDisconnectedEvent,
            lambda e: self._signal_bridge.status_updated.emit(
                f"Device {e.serial} disconnected. Logcat stopped."
            ),
        )

    def _update_device_banner(self, device: Device | None) -> None:
        if device is None or device.state != DeviceState.CONNECTED:
            self.device_banner.setText("Device: No connected device selected.")
            self.start_btn.setEnabled(False)
            if self.logcat_manager and self.logcat_manager.is_streaming:
                self._on_stop_clicked()
        else:
            self.device_banner.setText(f"Device: {device.serial} ({device.model or 'Android'})")
            if self.logcat_manager and not self.logcat_manager.is_streaming:
                self.start_btn.setEnabled(True)

    def _on_device_changed(self, device: Device | None) -> None:
        self._update_device_banner(device)

    def _set_status(self, message: str) -> None:
        self.status_label.setText(f"Status: {message}")

    def _on_start_clicked(self) -> None:
        if self.logcat_manager is None:
            self._set_status("Cannot start logcat: manager not initialized.")
            return

        device = self.logcat_manager.state.current_device
        if device is None or device.state != DeviceState.CONNECTED:
            self._set_status("Cannot start logcat: no device connected.")
            return

        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self._set_status(f"Starting logcat on {device.serial}...")
        self._flush_timer.start()

        def _on_batch(batch: list[LogEntry]) -> None:
            self._signal_bridge.entries_received.emit(batch)

        res = self.logcat_manager.start_logcat(
            serial=device.serial,
            on_batch_callback=_on_batch,
        )
        if res.success:
            self._set_status(f"Streaming logcat from {device.serial}.")
        else:
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self._flush_timer.stop()
            err_msg = res.error.message if res.error else "Unknown error"
            self._set_status(f"Failed to start logcat: {err_msg}")

    def _on_stop_clicked(self) -> None:
        if self.logcat_manager:
            self.logcat_manager.stop_logcat()
        self._flush_timer.stop()
        self._flush_incoming_queue()
        self.stop_btn.setEnabled(False)
        current = self.logcat_manager.state.current_device if self.logcat_manager else None
        if current and current.state == DeviceState.CONNECTED:
            self.start_btn.setEnabled(True)
        self._set_status("Logcat streaming stopped.")

    def _on_clear_clicked(self) -> None:
        if self.logcat_manager:
            self.logcat_manager.clear_local_buffer()
        self._incoming_queue.clear()
        self.log_edit.clear()
        self._set_status("Local log output cleared.")

    def _on_export_clicked(self) -> None:
        if not self.logcat_manager:
            self._set_status("Cannot export logs: manager not initialized.")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"logcat_{timestamp}.txt"
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Logcat Logs",
            default_name,
            "Text Files (*.txt);;All Files (*)",
        )
        if not file_path:
            return

        filtered = self._get_current_filtered_entries()
        res = self.logcat_manager.export_logs(file_path, entries=filtered)
        if res.success:
            self._set_status(f"Exported {len(filtered)} log entries to {Path(file_path).name}.")
        else:
            err_msg = res.error.message if res.error else "Export failed."
            self._set_status(f"Export error: {err_msg}")

    def _on_filter_changed(self) -> None:
        """Filter settings modified: refresh the displayed entries from the buffer."""
        self._repopulate_view()

    def _get_current_filtered_entries(self) -> list[LogEntry]:
        if not self.logcat_manager:
            return []

        selected_level: LogLevel = self.level_combo.currentData()
        tag = self.tag_edit.text().strip() or None
        pid_text = self.pid_edit.text().strip()
        pid = int(pid_text) if pid_text.isdigit() else None
        search_text = self.search_edit.text().strip() or None

        return self.logcat_manager.filter_entries(
            min_level=selected_level,
            tag=tag,
            pid=pid,
            search_text=search_text,
        )

    def _scroll_to_bottom(self) -> None:
        """Scroll log view to bottom without moving text caret, avoiding AT event floods."""
        scrollbar = self.log_edit.verticalScrollBar()
        if scrollbar is not None:
            scrollbar.setValue(scrollbar.maximum())

    def _repopulate_view(self) -> None:
        self._is_repopulating = True
        entries = self._get_current_filtered_entries()
        lines = [entry.formatted() for entry in entries]
        self.log_edit.setPlainText("\n".join(lines))
        if self.autoscroll_cb.isChecked():
            self._scroll_to_bottom()
        self._is_repopulating = False

    def _on_entries_received(self, batch: list[LogEntry]) -> None:
        """Enqueue newly streamed entries thread-safely with bounded queue size."""
        self._incoming_queue.extend(batch)
        while len(self._incoming_queue) > 2000:
            self._incoming_queue.popleft()

    def _matches_active_filter(self, entry: LogEntry) -> bool:
        selected_level: LogLevel = self.level_combo.currentData()
        if selected_level.priority > 0 and entry.level.priority < selected_level.priority:
            return False

        tag_query = self.tag_edit.text().strip().lower()
        if tag_query and tag_query not in entry.tag.lower():
            return False

        pid_text = self.pid_edit.text().strip()
        if pid_text.isdigit() and entry.pid != int(pid_text):
            return False

        search_query = self.search_edit.text().strip().lower()
        if search_query:
            if (
                search_query not in entry.message.lower()
                and search_query not in entry.tag.lower()
                and search_query not in entry.raw_line.lower()
            ):
                return False

        return True

    def _flush_incoming_queue(self) -> None:
        """Batch append queued entries to QPlainTextEdit without freezing UI or accessibility."""
        if not self._incoming_queue or self._is_repopulating:
            return

        to_append: list[str] = []
        while self._incoming_queue:
            entry = self._incoming_queue.popleft()
            if self._matches_active_filter(entry):
                to_append.append(entry.formatted())

        if to_append:
            self.log_edit.setUpdatesEnabled(False)
            try:
                self.log_edit.appendPlainText("\n".join(to_append))
            finally:
                self.log_edit.setUpdatesEnabled(True)

            if self.autoscroll_cb.isChecked():
                self._scroll_to_bottom()
