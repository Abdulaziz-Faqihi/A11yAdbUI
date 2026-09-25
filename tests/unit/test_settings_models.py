"""Unit tests for settings domain models and enums."""

from pathlib import Path

from a11yadbui.core.enums.settings_enums import AdbProviderType, RebootMode, ThemeMode
from a11yadbui.core.models.settings import AppSettings


def test_app_settings_defaults() -> None:
    """Verify default values of AppSettings."""
    settings = AppSettings()
    assert settings.adb_provider == AdbProviderType.BUNDLED
    assert settings.adb_provider == AdbProviderType.SYSTEM
    assert settings.custom_adb_path == ""
    assert settings.language == "en"
    assert settings.theme == ThemeMode.SYSTEM
    assert settings.default_save_folder == ""
    assert settings.default_save_directory == ""
    assert settings.confirm_destructive_actions is True
    assert settings.logcat_buffer_size == 10000
    assert settings.logcat_buffer_capacity == 10000


def test_app_settings_to_from_dict_round_trip() -> None:
    """Verify dictionary serialization and deserialization."""
    original = AppSettings(
        adb_provider=AdbProviderType.CUSTOM,
        custom_adb_path="C:\\Android\\platform-tools\\adb.exe",
        language="ar",
        theme=ThemeMode.DARK,
        default_save_folder="D:\\A11yCaptures",
        confirm_destructive_actions=False,
        logcat_buffer_size=50000,
    )
    raw = original.to_dict()
    assert raw["adb_provider"] == "custom"
    assert raw["custom_adb_path"] == "C:\\Android\\platform-tools\\adb.exe"
    assert raw["language"] == "ar"
    assert raw["theme"] == "dark"
    assert raw["default_save_folder"] == "D:\\A11yCaptures"
    assert raw["default_save_directory"] == "D:\\A11yCaptures"
    assert raw["confirm_destructive_actions"] is False
    assert raw["logcat_buffer_size"] == 50000
    assert raw["logcat_buffer_capacity"] == 50000

    reconstructed = AppSettings.from_dict(raw)
    assert reconstructed == original


def test_app_settings_from_dict_with_invalid_values() -> None:
    """Verify fallback to defaults when dict contains corrupted/invalid enum values."""
    corrupted = {
        "adb_provider": "invalid_provider",
        "custom_adb_path": 12345,  # wrong type
        "language": "fr",  # unsupported language
        "theme": "neon_blue",  # invalid theme
        "confirm_destructive_actions": "not_a_bool",
        "logcat_buffer_size": -500,  # below minimum
    }
    settings = AppSettings.from_dict(corrupted)
    assert settings.adb_provider == AdbProviderType.BUNDLED
    assert settings.custom_adb_path == ""
    assert settings.language == "en"
    assert settings.theme == ThemeMode.SYSTEM
    assert settings.confirm_destructive_actions is True
    assert settings.logcat_buffer_size == 10000


def test_get_effective_save_directory(tmp_path: Path) -> None:
    """Verify effective save directory fallback."""
    # When empty, points to ~/Documents/A11yAdbUI
    settings = AppSettings(default_save_folder="")
    effective = settings.get_effective_save_directory()
    assert effective == Path.home() / "Documents" / "A11yAdbUI"

    # When set to custom folder
    custom_dir = str(tmp_path / "custom_output")
    custom_settings = AppSettings(default_save_folder=custom_dir)
    assert custom_settings.get_effective_save_directory() == Path(custom_dir)


def test_reboot_mode_enum() -> None:
    """Verify RebootMode enum labels and ADB arguments."""
    assert RebootMode.SYSTEM.label == "System"
    assert RebootMode.SYSTEM.adb_args == []

    assert RebootMode.RECOVERY.label == "Recovery"
    assert RebootMode.RECOVERY.adb_args == ["recovery"]

    assert RebootMode.BOOTLOADER.label == "Bootloader / Fastboot"
    assert RebootMode.BOOTLOADER.adb_args == ["bootloader"]
