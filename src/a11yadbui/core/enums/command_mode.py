"""Command mode enumeration for ADB Console and Android Shell."""

from enum import Enum

from a11yadbui.localization import _


class CommandMode(str, Enum):
    """Execution mode for command console."""

    ADB_CONSOLE = "adb_console"
    ANDROID_SHELL = "android_shell"

    @property
    def label(self) -> str:
        """Human-readable accessible label."""
        labels = {
            CommandMode.ADB_CONSOLE: _("ADB Command Console"),
            CommandMode.ANDROID_SHELL: _("Android Shell"),
        }
        return labels.get(self, self.value)
