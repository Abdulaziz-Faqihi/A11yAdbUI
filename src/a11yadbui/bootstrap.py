"""Application bootstrap and composition root."""

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.command_manager import CommandManager
from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.logcat_manager import LogcatManager
from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.managers.package_manager import PackageManager
from a11yadbui.application.managers.screen_manager import ScreenManager
from a11yadbui.application.managers.settings_manager import SettingsManager
from a11yadbui.application.services.device_monitor import DeviceMonitor
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbClient, ProcessRunner
from a11yadbui.core.interfaces.adb_resolver import AdbResolver
from a11yadbui.core.interfaces.settings_repository import SettingsRepository
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.infrastructure.adb.adb_client import StandardAdbClient
from a11yadbui.infrastructure.adb.adb_resolver import DefaultAdbResolver
from a11yadbui.infrastructure.adb.subprocess_transport import SubprocessAdbTransport
from a11yadbui.infrastructure.processes.subprocess_runner import SubprocessProcessRunner
from a11yadbui.infrastructure.settings.json_settings_repository import JsonSettingsRepository
from a11yadbui.presentation.windows.main_window import MainWindow


@dataclass
class AppContext:
    """Holds references to the application core infrastructure and UI."""

    state: ApplicationState
    event_bus: EventBus
    device_manager: DeviceManager
    device_monitor: DeviceMonitor
    operation_manager: OperationManager
    package_manager: PackageManager
    screen_manager: ScreenManager
    command_manager: CommandManager
    logcat_manager: LogcatManager
    settings_manager: SettingsManager
    adb_client: AdbClient
    main_window: MainWindow
    qapp: QApplication


def create_app(
    args: Sequence[str] | None = None,
    adb_client: AdbClient | None = None,
    process_runner: ProcessRunner | None = None,
    adb_resolver: AdbResolver | None = None,
    settings_repository: SettingsRepository | None = None,
) -> AppContext:
    """Create and assemble the application components (Composition Root)."""
    # 1. Initialize Core
    state = ApplicationState()
    event_bus = EventBus()

    # 2. Initialize Infrastructure
    if process_runner is None:
        process_runner = SubprocessProcessRunner()
    if adb_resolver is None:
        bundled_dirs = [Path(sys.executable).parent]
        repo_root = Path(__file__).resolve().parent.parent.parent
        if repo_root not in bundled_dirs and repo_root.is_dir():
            bundled_dirs.append(repo_root)
        adb_resolver = DefaultAdbResolver(bundled_search_dirs=bundled_dirs)
    if settings_repository is None:
        settings_repository = JsonSettingsRepository()

    if adb_client is None:
        transport = SubprocessAdbTransport(process_runner, adb_resolver)
        adb_client = StandardAdbClient(transport)

    # 3. Initialize Application Managers & Services
    settings_manager = SettingsManager(
        repository=settings_repository,
        adb_resolver=adb_resolver,
        process_runner=process_runner,
        event_bus=event_bus,
        state=state,
    )
    device_manager = DeviceManager(
        adb_client=adb_client,
        event_bus=event_bus,
        state=state,
    )
    device_monitor = DeviceMonitor(device_manager=device_manager)
    operation_manager = OperationManager(
        event_bus=event_bus,
        state=state,
    )
    package_manager = PackageManager(
        adb_client=adb_client,
        operation_manager=operation_manager,
        event_bus=event_bus,
        state=state,
    )
    screen_manager = ScreenManager(
        adb_client=adb_client,
        operation_manager=operation_manager,
        event_bus=event_bus,
        state=state,
    )
    command_manager = CommandManager(
        adb_client=adb_client,
        operation_manager=operation_manager,
        event_bus=event_bus,
        state=state,
    )
    logcat_manager = LogcatManager(
        adb_client=adb_client,
        operation_manager=operation_manager,
        event_bus=event_bus,
        state=state,
    )

    # 4. Initialize Qt Application
    app = QApplication.instance()
    if app is None:
        qapp = QApplication(list(args) if args is not None else sys.argv)
    elif isinstance(app, QApplication):
        qapp = app
    else:
        raise RuntimeError("Incompatible QCoreApplication instance is already running.")
    qapp.setApplicationName("A11yAdbUI")

    # 5. Initialize Presentation
    main_window = MainWindow(
        device_manager=device_manager,
        operation_manager=operation_manager,
        package_manager=package_manager,
        screen_manager=screen_manager,
        command_manager=command_manager,
        logcat_manager=logcat_manager,
        settings_manager=settings_manager,
        event_bus=event_bus,
    )

    return AppContext(
        state=state,
        event_bus=event_bus,
        device_manager=device_manager,
        device_monitor=device_monitor,
        operation_manager=operation_manager,
        package_manager=package_manager,
        screen_manager=screen_manager,
        command_manager=command_manager,
        logcat_manager=logcat_manager,
        settings_manager=settings_manager,
        adb_client=adb_client,
        main_window=main_window,
        qapp=qapp,
    )


def bootstrap(args: Sequence[str] | None = None) -> int:
    """Bootstrap and start the graphical application."""
    context = create_app(args)
    context.device_monitor.start()
    context.qapp.aboutToQuit.connect(context.device_monitor.stop)
    context.main_window.show()
    return int(context.qapp.exec())
