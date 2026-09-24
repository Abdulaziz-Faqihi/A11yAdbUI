"""Main application window for A11yAdbUI."""

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QMainWindow, QStatusBar, QTabWidget, QWidget

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.core.events.event import CurrentDeviceChangedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.models.device import Device
from a11yadbui.presentation.tabs.apps_tab import AppsTab
from a11yadbui.presentation.tabs.devices_tab import DevicesTab
from a11yadbui.presentation.tabs.logcat_tab import LogcatTab
from a11yadbui.presentation.tabs.screen_tab import ScreenTab
from a11yadbui.presentation.tabs.settings_tab import SettingsTab
from a11yadbui.presentation.tabs.shell_tab import ShellTab


class MainWindowSignalBridge(QObject):
    """Bridge for cross-thread events targeted at MainWindow."""

    current_device_changed = Signal(object)


class MainWindow(QMainWindow):
    """Main desktop window for A11yAdbUI with accessible tab navigation."""

    def __init__(
        self,
        device_manager: DeviceManager | None = None,
        event_bus: EventBus | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.device_manager = device_manager
        self.event_bus = event_bus

        self.setWindowTitle("A11yAdbUI")
        self.resize(900, 600)
        self.setAccessibleName("A11yAdbUI Main Window")
        self.setAccessibleDescription(
            "Main application window containing navigation tabs and device status."
        )

        self._signal_bridge = MainWindowSignalBridge()
        self._signal_bridge.current_device_changed.connect(self._on_current_device_changed)

        # Tab navigation container
        self.tabs = QTabWidget(self)
        self.tabs.setAccessibleName("Application Sections")
        self.tabs.setAccessibleDescription(
            "Use Left and Right arrow keys or Control Tab to switch between application sections."
        )
        self.tabs.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # Initialize tabs
        self.devices_tab = DevicesTab(
            device_manager=self.device_manager,
            event_bus=self.event_bus,
            parent=self,
        )
        self.apps_tab = AppsTab(self)
        self.shell_tab = ShellTab(self)
        self.logcat_tab = LogcatTab(self)
        self.screen_tab = ScreenTab(self)
        self.settings_tab = SettingsTab(self)

        self.tabs.addTab(self.devices_tab, "&Devices")
        self.tabs.addTab(self.apps_tab, "&Apps")
        self.tabs.addTab(self.shell_tab, "&Shell")
        self.tabs.addTab(self.logcat_tab, "&Logcat")
        self.tabs.addTab(self.screen_tab, "S&creen")
        self.tabs.addTab(self.settings_tab, "S&ettings")

        self.setCentralWidget(self.tabs)

        # Status bar
        self.status_bar = QStatusBar(self)
        self.status_bar.setAccessibleName("Status bar")
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        self._subscribe_events()

    def _subscribe_events(self) -> None:
        if self.event_bus is None:
            return

        def handle_current_device(event: CurrentDeviceChangedEvent) -> None:
            self._signal_bridge.current_device_changed.emit(event.device)

        self.event_bus.subscribe(CurrentDeviceChangedEvent, handle_current_device)

    def _on_current_device_changed(self, device: Device | None) -> None:
        if device is None:
            self.status_bar.showMessage("Ready - No active device")
        else:
            self.status_bar.showMessage(
                f"Active Device: {device.serial} [{device.state.name}]"
            )
