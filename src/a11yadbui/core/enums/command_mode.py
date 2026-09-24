"""Command mode enumeration for ADB Console and Android Shell."""

from enum import Enum


class CommandMode(str, Enum):
    """Execution mode for command console."""

    ADB_CONSOLE = "adb_console"
    ANDROID_SHELL = "android_shell"

    @property
    def label(self) -> str:
        """Human-readable accessible label."""
        labels = {
            CommandMode.ADB_CONSOLE: "ADB Command Console",
            CommandMode.ANDROID_SHELL: "Android Shell",
        }
        return labels.get(self, self.value)
