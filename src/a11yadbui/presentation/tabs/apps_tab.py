"""Apps tab displaying installed Android applications with accessible actions."""

from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QPoint, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.managers.package_manager import PackageManager
from a11yadbui.application.services.operation_worker import OperationTaskContext, OperationWorker
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event import (
    CurrentDeviceChangedEvent,
    OperationCompletedEvent,
    OperationFailedEvent,
)
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.package_info import PackageInfo
from a11yadbui.core.operations.operation_result import OperationResult
from a11yadbui.presentation.accessibility import apply_accessible_descriptions
from a11yadbui.presentation.dialogs.app_details_dialog import AppDetailsDialog
from a11yadbui.presentation.dialogs.confirmation_dialog import ConfirmationDialog
from a11yadbui.presentation.widgets.accessible_table import AccessibleTableWidget


class AppsSignalBridge(QObject):
    """Bridges background thread operations to Qt UI thread."""

    operation_completed = Signal(str, object)
    operation_failed = Signal(str, str)
    error_occurred = Signal(str, str)


class AppsTab(QWidget):
    """Tab displaying installed Android packages and management actions."""

    def __init__(
        self,
        package_manager: PackageManager | None = None,
        device_manager: DeviceManager | None = None,
        operation_manager: OperationManager | None = None,
        event_bus: EventBus | None = None,
        enable_detailed_descriptions: bool | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.package_manager = package_manager
        self.device_manager = device_manager
        self.operation_manager = operation_manager
        self.event_bus = event_bus
        self._enable_detailed_descriptions = (
            enable_detailed_descriptions if enable_detailed_descriptions is not None else True
        )

        self.setAccessibleName("Applications Tab")

        self._all_packages: list[PackageInfo] = []
        self._displayed_packages: list[PackageInfo] = []
        self._active_op_ids: set[str] = set()
        self._current_worker: OperationWorker | None = None

        self._signal_bridge = AppsSignalBridge()
        self._signal_bridge.operation_completed.connect(self._on_operation_completed_ui)
        self._signal_bridge.operation_failed.connect(self._on_operation_failed_ui)
        self._signal_bridge.error_occurred.connect(self._show_error_dialog)

        self._init_ui()
        self._subscribe_events()
        self._update_device_state()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        # Status summary label
        self.status_label = QLabel("Initializing applications view...", self)
        self.status_label.setAccessibleName("Application list summary")
        layout.addWidget(self.status_label)

        # Filter bar
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(8)

        search_label = QLabel("Search:", self)
        filter_layout.addWidget(search_label)

        self.search_input = QLineEdit(self)
        self.search_input.setPlaceholderText("Filter packages by name or package ID...")
        self.search_input.setAccessibleName("Search applications")
        self.search_input.textChanged.connect(self._apply_filter)
        filter_layout.addWidget(self.search_input)

        type_label = QLabel("Show:", self)
        filter_layout.addWidget(type_label)

        self.type_combo = QComboBox(self)
        self.type_combo.addItems(["All Applications", "User Applications", "System Applications"])
        self.type_combo.setAccessibleName("Filter application type")
        self.type_combo.currentIndexChanged.connect(self._apply_filter)
        filter_layout.addWidget(self.type_combo)

        self.refresh_btn = QPushButton("&Refresh", self)
        self.refresh_btn.setAccessibleName("Refresh applications list")
        self.refresh_btn.clicked.connect(self.refresh_packages)
        filter_layout.addWidget(self.refresh_btn)

        layout.addLayout(filter_layout)

        # Applications Table
        self.table = AccessibleTableWidget(self)
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Application / Package", "Type", "Status", "Version"])
        self.table.set_accessible_name("Installed Android Applications")
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.itemSelectionChanged.connect(self._on_table_selection_changed)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._on_table_context_menu_requested)
        layout.addWidget(self.table)

        # Action Buttons Layout
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(6)

        self.install_btn = QPushButton("&Install APK...", self)
        self.install_btn.setAccessibleName("Install APK")
        self.install_btn.clicked.connect(self.on_install_apk_clicked)
        actions_layout.addWidget(self.install_btn)

        self.launch_btn = QPushButton("&Launch", self)
        self.launch_btn.setAccessibleName("Launch selected application")
        self.launch_btn.clicked.connect(self.on_launch_clicked)
        actions_layout.addWidget(self.launch_btn)

        self.force_stop_btn = QPushButton("&Force Stop", self)
        self.force_stop_btn.setAccessibleName("Force stop selected application")
        self.force_stop_btn.clicked.connect(self.on_force_stop_clicked)
        actions_layout.addWidget(self.force_stop_btn)

        self.details_btn = QPushButton("&View Details", self)
        self.details_btn.setAccessibleName("View application details")
        self.details_btn.clicked.connect(self.on_details_clicked)
        actions_layout.addWidget(self.details_btn)

        self.clear_data_btn = QPushButton("Clear &Data", self)
        self.clear_data_btn.setAccessibleName("Clear application data")
        self.clear_data_btn.clicked.connect(self.on_clear_data_clicked)
        actions_layout.addWidget(self.clear_data_btn)

        self.toggle_enable_btn = QPushButton("&Disable", self)
        self.toggle_enable_btn.setAccessibleName("Enable or disable application")
        self.toggle_enable_btn.clicked.connect(self.on_toggle_enable_clicked)
        actions_layout.addWidget(self.toggle_enable_btn)

        self.uninstall_btn = QPushButton("&Uninstall", self)
        self.uninstall_btn.setAccessibleName("Uninstall application")
        self.uninstall_btn.clicked.connect(self.on_uninstall_clicked)
        actions_layout.addWidget(self.uninstall_btn)

        layout.addLayout(actions_layout)
        self.apply_detailed_descriptions(self._enable_detailed_descriptions)

    def apply_detailed_descriptions(self, enabled: bool) -> None:
        """Apply or clear detailed accessible descriptions for AppsTab controls."""
        self._enable_detailed_descriptions = enabled
        descriptions = {
            self: (
                "Manage installed Android applications, install APKs, uninstall, and view details."
            ),
            self.search_input: "Type text to filter the applications table.",
            self.refresh_btn: "Reload installed packages from active device.",
            self.table: "List of installed applications. Navigate with Up and Down arrow keys.",
            self.install_btn: "Select and install an APK file onto the device.",
            self.launch_btn: "Launch selected application on the active device.",
            self.force_stop_btn: "Force stop selected application processes.",
            self.details_btn: "View application details dialog.",
            self.clear_data_btn: "Destructive action. Deletes application data and cache.",
            self.toggle_enable_btn: "Enable or disable selected application.",
            self.uninstall_btn: "Destructive action. Removes the application from the device.",
        }
        apply_accessible_descriptions(descriptions, enabled=enabled)

    def _subscribe_events(self) -> None:
        if self.event_bus is None:
            return

        def handle_current_device(event: CurrentDeviceChangedEvent) -> None:
            self._update_device_state(event.device)

        def handle_op_completed(event: OperationCompletedEvent) -> None:
            self._signal_bridge.operation_completed.emit(event.operation_id, event.result)

        def handle_op_failed(event: OperationFailedEvent) -> None:
            self._signal_bridge.operation_failed.emit(event.operation_id, event.error)

        self.event_bus.subscribe(CurrentDeviceChangedEvent, handle_current_device)
        self.event_bus.subscribe(OperationCompletedEvent, handle_op_completed)
        self.event_bus.subscribe(OperationFailedEvent, handle_op_failed)

    def _get_active_serial(self) -> str | None:
        if self.device_manager is None:
            return None
        current = self.device_manager.get_current_device()
        if current and current.state == DeviceState.CONNECTED:
            return current.serial
        return None

    def _update_device_state(self, device: Device | None = None) -> None:
        if device is None and self.device_manager:
            device = self.device_manager.get_current_device()

        is_connected = device is not None and device.state == DeviceState.CONNECTED
        self.refresh_btn.setEnabled(is_connected)
        self.install_btn.setEnabled(is_connected)
        self.search_input.setEnabled(is_connected)
        self.type_combo.setEnabled(is_connected)

        if not is_connected or device is None:
            self.table.setRowCount(0)
            self._all_packages = []
            self._displayed_packages = []
            self.status_label.setText(
                "No connected Android device selected. Select an active device in the Devices tab."
            )
            self._update_action_buttons_state(None)
        else:
            self.status_label.setText(f"Active Device: {device.serial}. Ready.")
            self.refresh_packages()

    def refresh_packages(self) -> None:
        """Fetch package list asynchronously via OperationManager and OperationWorker."""
        serial = self._get_active_serial()
        if not serial or not self.package_manager or not self.operation_manager:
            return

        if self.operation_manager.has_active_operation():
            return

        op = self.operation_manager.create_operation(
            type="list_packages",
            cancellable=False,
            message="Discovering installed packages...",
        )
        self._active_op_ids.add(op.id)

        def worker_task(ctx: OperationTaskContext) -> list[PackageInfo]:
            assert self.package_manager is not None
            return self.package_manager.list_packages(serial=serial, filter_type="all")

        worker = OperationWorker(
            operation=op,
            task=worker_task,
            operation_manager=self.operation_manager,
        )
        self._current_worker = worker
        self.status_label.setText("Scanning packages from device...")
        worker.run_async()

    def _on_operation_completed_ui(self, op_id: str, result: Any) -> None:
        if op_id not in self._active_op_ids:
            return
        self._active_op_ids.discard(op_id)

        op = self.operation_manager.get_operation(op_id) if self.operation_manager else None
        if not op:
            return

        if op.type == "list_packages" and isinstance(result, list):
            self._all_packages = result
            self._apply_filter()
        elif isinstance(result, OperationResult):
            if not result.success:
                self._show_error_dialog("Operation Failed", result.error_message)
            else:
                if op.type in {
                    "install_apk",
                    "uninstall_package",
                    "enable_package",
                    "disable_package",
                    "clear_data",
                }:
                    self.refresh_packages()

    def _on_operation_failed_ui(self, op_id: str, error: str) -> None:
        if op_id not in self._active_op_ids:
            return
        self._active_op_ids.discard(op_id)
        self._show_error_dialog("Operation Failed", error)

    def _apply_filter(self) -> None:
        search_query = self.search_input.text().strip().lower()
        filter_index = self.type_combo.currentIndex()  # 0: All, 1: User, 2: System

        filtered: list[PackageInfo] = []
        for pkg in self._all_packages:
            if filter_index == 1 and pkg.is_system_app:
                continue
            if filter_index == 2 and not pkg.is_system_app:
                continue

            if search_query:
                match_name = search_query in pkg.package_name.lower()
                match_label = pkg.label and search_query in pkg.label.lower()
                if not (match_name or match_label):
                    continue

            filtered.append(pkg)

        self._displayed_packages = filtered
        self._populate_table(filtered)

    def _populate_table(self, packages: list[PackageInfo]) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(len(packages))

        for row, pkg in enumerate(packages):
            item_name = QTableWidgetItem(pkg.display_name)
            item_type = QTableWidgetItem(pkg.app_type_label)
            item_status = QTableWidgetItem(pkg.state_label)
            item_version = QTableWidgetItem(pkg.version_name or "—")

            self.table.setItem(row, 0, item_name)
            self.table.setItem(row, 1, item_type)
            self.table.setItem(row, 2, item_status)
            self.table.setItem(row, 3, item_version)

        self.table.blockSignals(False)
        self.status_label.setText(
            f"Showing {len(packages)} of {len(self._all_packages)} application(s)."
        )
        self._on_table_selection_changed()

    def _get_selected_package(self) -> PackageInfo | None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        idx = rows[0].row()
        if 0 <= idx < len(self._displayed_packages):
            return self._displayed_packages[idx]
        return None

    def _on_table_selection_changed(self) -> None:
        selected = self._get_selected_package()
        self._update_action_buttons_state(selected)

    def _update_action_buttons_state(self, package: PackageInfo | None) -> None:
        serial = self._get_active_serial()
        has_device = serial is not None
        has_selection = package is not None and has_device

        self.launch_btn.setEnabled(has_selection)
        self.force_stop_btn.setEnabled(has_selection)
        self.details_btn.setEnabled(has_selection)
        self.clear_data_btn.setEnabled(has_selection)
        self.uninstall_btn.setEnabled(has_selection)

        if has_selection and package:
            self.toggle_enable_btn.setEnabled(True)
            if package.is_enabled:
                self.toggle_enable_btn.setText("&Disable")
                self.toggle_enable_btn.setAccessibleName(
                    f"Disable application {package.display_name}"
                )
            else:
                self.toggle_enable_btn.setText("&Enable")
                self.toggle_enable_btn.setAccessibleName(
                    f"Enable application {package.display_name}"
                )
        else:
            self.toggle_enable_btn.setEnabled(False)
            self.toggle_enable_btn.setText("&Disable")

    def create_context_menu(self) -> QMenu | None:
        """Create and configure the context menu for the currently selected application."""
        pkg = self._get_selected_package()
        if not pkg:
            return None

        menu = QMenu(self)
        menu.setAccessibleName("Application Actions")
        if self._enable_detailed_descriptions:
            menu.setAccessibleDescription("Context menu for managing the selected application.")
        else:
            menu.setAccessibleDescription("")

        launch_act = menu.addAction("&Launch")
        launch_act.setEnabled(self.launch_btn.isEnabled())
        launch_act.triggered.connect(self.on_launch_clicked)

        force_stop_act = menu.addAction("&Force Stop")
        force_stop_act.setEnabled(self.force_stop_btn.isEnabled())
        force_stop_act.triggered.connect(self.on_force_stop_clicked)

        details_act = menu.addAction("&View Details")
        details_act.setEnabled(self.details_btn.isEnabled())
        details_act.triggered.connect(self.on_details_clicked)

        clear_data_act = menu.addAction("Clear &Data")
        clear_data_act.setEnabled(self.clear_data_btn.isEnabled())
        clear_data_act.triggered.connect(self.on_clear_data_clicked)

        toggle_act = menu.addAction(self.toggle_enable_btn.text())
        toggle_act.setEnabled(self.toggle_enable_btn.isEnabled())
        toggle_act.triggered.connect(self.on_toggle_enable_clicked)

        uninstall_act = menu.addAction("&Uninstall")
        uninstall_act.setEnabled(self.uninstall_btn.isEnabled())
        uninstall_act.triggered.connect(self.on_uninstall_clicked)

        return menu

    def _on_table_context_menu_requested(self, pos: QPoint) -> None:
        """Handle context menu invocation via right-click or keyboard."""
        item = self.table.itemAt(pos)
        if item is not None:
            self.table.selectRow(item.row())

        pkg = self._get_selected_package()
        if not pkg:
            return

        menu = self.create_context_menu()
        if not menu:
            return

        if item is not None:
            global_pos = self.table.viewport().mapToGlobal(pos)
        else:
            cur_row = self.table.currentRow()
            cur_item = self.table.item(cur_row, 0)
            if cur_item is not None:
                rect = self.table.visualItemRect(cur_item)
                global_pos = self.table.viewport().mapToGlobal(rect.center())
            else:
                global_pos = self.table.viewport().mapToGlobal(pos)

        self._show_context_menu(menu, global_pos)
        self.table.setFocus()

    def _show_context_menu(self, menu: QMenu, global_pos: QPoint) -> None:
        """Display the context menu at global screen position."""
        menu.exec(global_pos)

    def on_install_apk_clicked(self) -> None:
        """Open file dialog and execute APK installation asynchronously."""
        serial = self._get_active_serial()
        if not serial or not self.package_manager or not self.operation_manager:
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select APK to Install",
            "",
            "Android Package (*.apk);;All Files (*)",
        )
        if not file_path:
            return

        path = Path(file_path)
        op = self.operation_manager.create_operation(
            type="install_apk",
            cancellable=True,
            message=f"Installing {path.name}...",
        )

        def task(ctx: OperationTaskContext) -> OperationResult:
            assert self.package_manager is not None
            return self.package_manager.install_apk(
                serial=serial,
                apk_path=path,
                reinstall=True,
                cancellation_token=ctx.cancellation_token,
            )

        self._run_async_operation(op, task)

    def on_launch_clicked(self) -> None:
        """Launch the selected application."""
        pkg = self._get_selected_package()
        serial = self._get_active_serial()
        if not pkg or not serial or not self.package_manager or not self.operation_manager:
            return

        op = self.operation_manager.create_operation(
            type="launch_package",
            cancellable=False,
            message=f"Launching {pkg.display_name}...",
        )

        def task(ctx: OperationTaskContext) -> OperationResult:
            assert self.package_manager is not None
            return self.package_manager.launch_package(serial=serial, package_name=pkg.package_name)

        self._run_async_operation(op, task)

    def on_force_stop_clicked(self) -> None:
        """Force stop the selected application."""
        pkg = self._get_selected_package()
        serial = self._get_active_serial()
        if not pkg or not serial or not self.package_manager or not self.operation_manager:
            return

        op = self.operation_manager.create_operation(
            type="force_stop",
            cancellable=False,
            message=f"Force stopping {pkg.display_name}...",
        )

        def task(ctx: OperationTaskContext) -> OperationResult:
            assert self.package_manager is not None
            return self.package_manager.force_stop(serial=serial, package_name=pkg.package_name)

        self._run_async_operation(op, task)

    def on_details_clicked(self) -> None:
        """Display details dialog for selected package."""
        pkg = self._get_selected_package()
        serial = self._get_active_serial()
        if not pkg or not serial or not self.package_manager:
            return

        details = self.package_manager.get_package_details(
            serial=serial, package_name=pkg.package_name
        )
        dialog = AppDetailsDialog(package_info=details, parent=self)
        dialog.exec()

    def on_clear_data_clicked(self) -> None:
        """Confirm and clear application data."""
        pkg = self._get_selected_package()
        serial = self._get_active_serial()
        if not pkg or not serial or not self.package_manager or not self.operation_manager:
            return

        msg = (
            f"Are you sure you want to clear all data for '{pkg.display_name}' "
            f"({pkg.package_name})?\n\n"
            "This will permanently delete all databases, cache, preferences, "
            "and account files for this app."
        )
        confirmed = ConfirmationDialog.confirm_action(
            parent=self,
            title=f"Clear Data - {pkg.display_name}",
            message=msg,
            confirm_text="Clear Data",
        )
        if not confirmed:
            return

        op = self.operation_manager.create_operation(
            type="clear_data",
            cancellable=False,
            message=f"Clearing data for {pkg.display_name}...",
        )

        def task(ctx: OperationTaskContext) -> OperationResult:
            assert self.package_manager is not None
            return self.package_manager.clear_data(serial=serial, package_name=pkg.package_name)

        self._run_async_operation(op, task)

    def on_toggle_enable_clicked(self) -> None:
        """Enable or disable the selected application with confirmation if disabling."""
        pkg = self._get_selected_package()
        serial = self._get_active_serial()
        if not pkg or not serial or not self.package_manager or not self.operation_manager:
            return

        if pkg.is_enabled:
            msg = (
                f"Disabling '{pkg.display_name}' ({pkg.package_name}) may cause parts "
                "of the system or other applications that rely on it to behave unexpectedly.\n\n"
                "Are you sure you want to disable this application?"
            )
            confirmed = ConfirmationDialog.confirm_action(
                parent=self,
                title=f"Disable - {pkg.display_name}",
                message=msg,
                confirm_text="Disable",
            )
            if not confirmed:
                return

            op = self.operation_manager.create_operation(
                type="disable_package",
                cancellable=False,
                message=f"Disabling {pkg.display_name}...",
            )

            def task(ctx: OperationTaskContext) -> OperationResult:
                assert self.package_manager is not None
                return self.package_manager.disable_package(
                    serial=serial, package_name=pkg.package_name
                )
        else:
            op = self.operation_manager.create_operation(
                type="enable_package",
                cancellable=False,
                message=f"Enabling {pkg.display_name}...",
            )

            def task(ctx: OperationTaskContext) -> OperationResult:
                assert self.package_manager is not None
                return self.package_manager.enable_package(
                    serial=serial, package_name=pkg.package_name
                )

        self._run_async_operation(op, task)

    def on_uninstall_clicked(self) -> None:
        """Confirm and uninstall the selected application."""
        pkg = self._get_selected_package()
        serial = self._get_active_serial()
        if not pkg or not serial or not self.package_manager or not self.operation_manager:
            return

        app_desc = "system application" if pkg.is_system_app else "user application"
        msg = (
            f"Are you sure you want to uninstall {app_desc} '{pkg.display_name}' "
            f"({pkg.package_name})?\n\n"
            "The application and its associated user data will be removed from this device."
        )
        confirmed = ConfirmationDialog.confirm_action(
            parent=self,
            title=f"Uninstall - {pkg.display_name}",
            message=msg,
            confirm_text="Uninstall",
        )
        if not confirmed:
            return

        op = self.operation_manager.create_operation(
            type="uninstall_package",
            cancellable=False,
            message=f"Uninstalling {pkg.display_name}...",
        )

        def task(ctx: OperationTaskContext) -> OperationResult:
            assert self.package_manager is not None
            return self.package_manager.uninstall_package(
                serial=serial, package_name=pkg.package_name
            )

        self._run_async_operation(op, task)

    def _run_async_operation(
        self,
        operation: Any,
        task: Any,
    ) -> None:
        """Helper to run task in OperationWorker."""
        assert self.operation_manager is not None
        self._active_op_ids.add(operation.id)

        worker = OperationWorker(
            operation=operation,
            task=task,
            operation_manager=self.operation_manager,
        )
        self._current_worker = worker
        worker.run_async()

    def _show_error_dialog(self, title: str, message: str) -> None:
        self.status_label.setText(f"{title}: {message}")
