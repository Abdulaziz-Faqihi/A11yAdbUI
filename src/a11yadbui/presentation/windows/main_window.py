"""Main application window for A11yAdbUI."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMainWindow, QStatusBar, QTabWidget, QWidget

from a11yadbui.presentation.tabs.apps_tab import AppsTab
from a11yadbui.presentation.tabs.devices_tab import DevicesTab
from a11yadbui.presentation.tabs.logcat_tab import LogcatTab
from a11yadbui.presentation.tabs.screen_tab import ScreenTab
from a11yadbui.presentation.tabs.settings_tab import SettingsTab
from a11yadbui.presentation.tabs.shell_tab import ShellTab


class MainWindow(QMainWindow):
    """Main desktop window for A11yAdbUI with accessible tab navigation."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("A11yAdbUI")
        self.resize(900, 600)
        self.setAccessibleName("A11yAdbUI Main Window")
        self.setAccessibleDescription(
            "Main application window containing navigation tabs and device status."
        )

        # Tab navigation container
        self.tabs = QTabWidget(self)
        self.tabs.setAccessibleName("Application Sections")
        self.tabs.setAccessibleDescription(
            "Use Left and Right arrow keys or Control Tab to switch between application sections."
        )
        self.tabs.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # Initialize tabs
        self.devices_tab = DevicesTab(self)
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
