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
    assert settings.screenshot_save_folder == ""
    assert settings.screenshot_save_directory == ""
    assert settings.recording_save_folder == ""
    assert settings.recording_save_directory == ""
    assert settings.confirm_destructive_actions is True
    assert settings.enable_detailed_accessible_descriptions is True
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
        screenshot_save_folder="D:\\A11yCaptures\\Screenshots",
        recording_save_folder="D:\\A11yCaptures\\Recordings",
        confirm_destructive_actions=False,
        enable_detailed_accessible_descriptions=False,
        logcat_buffer_size=50000,
    )
    raw = original.to_dict()
    assert raw["adb_provider"] == "custom"
    assert raw["custom_adb_path"] == "C:\\Android\\platform-tools\\adb.exe"
    assert raw["language"] == "ar"
    assert raw["theme"] == "dark"
    assert raw["default_save_folder"] == "D:\\A11yCaptures"
    assert raw["default_save_directory"] == "D:\\A11yCaptures"
    assert raw["screenshot_save_folder"] == "D:\\A11yCaptures\\Screenshots"
    assert raw["screenshot_save_directory"] == "D:\\A11yCaptures\\Screenshots"
    assert raw["recording_save_folder"] == "D:\\A11yCaptures\\Recordings"
    assert raw["recording_save_directory"] == "D:\\A11yCaptures\\Recordings"
    assert raw["confirm_destructive_actions"] is False
    assert raw["enable_detailed_accessible_descriptions"] is False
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
    assert settings.screenshot_save_folder == ""
    assert settings.recording_save_folder == ""
    assert settings.confirm_destructive_actions is True
    assert settings.logcat_buffer_size == 10000


def test_get_effective_save_directories(tmp_path: Path) -> None:
    """Verify effective save directory fallbacks for screenshot, recording, and general."""
    # When all empty, defaults to Pictures / Videos / Documents
    settings = AppSettings()
    assert settings.get_effective_save_directory() == Path.home() / "Documents" / "A11yAdbUI"
    assert settings.get_effective_screenshot_directory() in (
        Path.home() / "Pictures",
        Path.home(),
    )
    assert settings.get_effective_recording_directory() in (
        Path.home() / "Videos",
        Path.home(),
    )

    # When general default is set, screenshot and recording fall back to it
    general_dir = str(tmp_path / "general_dir")
    settings_with_general = AppSettings(default_save_folder=general_dir)
    assert settings_with_general.get_effective_screenshot_directory() == Path(general_dir)
    assert settings_with_general.get_effective_recording_directory() == Path(general_dir)

    # When dedicated screenshot and recording directories are set
    sc_dir = str(tmp_path / "sc_dir")
    rec_dir = str(tmp_path / "rec_dir")
    settings_dedicated = AppSettings(
        default_save_folder=general_dir,
        screenshot_save_folder=sc_dir,
        recording_save_folder=rec_dir,
    )
    assert settings_dedicated.get_effective_screenshot_directory() == Path(sc_dir)
    assert settings_dedicated.get_effective_recording_directory() == Path(rec_dir)


def test_reboot_mode_enum() -> None:
    """Verify RebootMode enum labels and ADB arguments."""
    assert RebootMode.SYSTEM.label == "System"
    assert RebootMode.SYSTEM.adb_args == []

    assert RebootMode.RECOVERY.label == "Recovery"
    assert RebootMode.RECOVERY.adb_args == ["recovery"]

    assert RebootMode.BOOTLOADER.label == "Bootloader / Fastboot"
    assert RebootMode.BOOTLOADER.adb_args == ["bootloader"]


def test_theme_mode_enum() -> None:
    """Verify ThemeMode enum labels and values."""
    assert ThemeMode.SYSTEM.value == "system"
    assert ThemeMode.SYSTEM.label == "System Default"

    assert ThemeMode.LIGHT.value == "light"
    assert ThemeMode.LIGHT.label == "Light"

    assert ThemeMode.DARK.value == "dark"
    assert ThemeMode.DARK.label == "Dark"

    assert ThemeMode.HIGH_CONTRAST.value == "high_contrast"
    assert ThemeMode.HIGH_CONTRAST.label == "High Contrast"
