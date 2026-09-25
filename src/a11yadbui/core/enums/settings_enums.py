"""Settings and device control enumerations."""

from enum import Enum


class AdbProviderType(str, Enum):
    """Source provider for ADB executable binary."""

    BUNDLED = "bundled"
    CUSTOM = "custom"
    SYSTEM = "bundled"

    @property
    def label(self) -> str:
        if self == AdbProviderType.CUSTOM:
            return "Custom Executable"
        return "Bundled / System PATH"


class ThemeMode(str, Enum):
    """UI theme appearance mode."""

    SYSTEM = "system"
    LIGHT = "light"
    DARK = "dark"
    HIGH_CONTRAST = "high_contrast"

    @property
    def label(self) -> str:
        if self == ThemeMode.LIGHT:
            return "Light"
        if self == ThemeMode.DARK:
            return "Dark"
        if self == ThemeMode.HIGH_CONTRAST:
            return "High Contrast"
        return "System Default"


class RebootMode(str, Enum):
    """Target destination mode for Android device reboot."""

    SYSTEM = "system"
    RECOVERY = "recovery"
    BOOTLOADER = "bootloader"

    @property
    def label(self) -> str:
        if self == RebootMode.RECOVERY:
            return "Recovery"
        if self == RebootMode.BOOTLOADER:
            return "Bootloader / Fastboot"
        return "System"

    @property
    def adb_args(self) -> list[str]:
        if self == RebootMode.RECOVERY:
            return ["recovery"]
        if self == RebootMode.BOOTLOADER:
            return ["bootloader"]
        return []
