"""Settings and device control enumerations."""

from enum import Enum

from a11yadbui.localization import _


class AdbProviderType(str, Enum):
    """Source provider for ADB executable binary."""

    BUNDLED = "bundled"
    CUSTOM = "custom"
    SYSTEM = "bundled"

    @property
    def label(self) -> str:
        if self == AdbProviderType.CUSTOM:
            return _("Custom Executable")
        return _("Bundled / System PATH")


class ThemeMode(str, Enum):
    """UI theme appearance mode."""

    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"
    HIGH_CONTRAST = "high_contrast"

    @property
    def label(self) -> str:
        if self == ThemeMode.LIGHT:
            return _("Light")
        if self == ThemeMode.DARK:
            return _("Dark")
        if self == ThemeMode.HIGH_CONTRAST:
            return _("High Contrast")
        return _("System Default")


class RebootMode(str, Enum):
    """Target destination mode for Android device reboot."""

    SYSTEM = "system"
    RECOVERY = "recovery"
    BOOTLOADER = "bootloader"

    @property
    def label(self) -> str:
        if self == RebootMode.RECOVERY:
            return _("Recovery")
        if self == RebootMode.BOOTLOADER:
            return _("Bootloader / Fastboot")
        return _("System")

    @property
    def adb_args(self) -> list[str]:
        if self == RebootMode.RECOVERY:
            return ["recovery"]
        if self == RebootMode.BOOTLOADER:
            return ["bootloader"]
        return []
