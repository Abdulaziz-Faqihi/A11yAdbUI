"""Unit tests for JSON settings repository."""

from pathlib import Path

from a11yadbui.core.enums.settings_enums import AdbProviderType, ThemeMode
from a11yadbui.core.models.settings import AppSettings
from a11yadbui.infrastructure.settings.json_settings_repository import JsonSettingsRepository


def test_load_from_non_existent_file(tmp_path: Path) -> None:
    """Loading from a non-existent file returns default AppSettings."""
    config_file = tmp_path / "does_not_exist" / "settings.json"
    repo = JsonSettingsRepository(file_path=config_file)
    settings = repo.load()
    assert settings == AppSettings()


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    """Saving and loading settings preserves all customized values."""
    config_file = tmp_path / "deep" / "subdir" / "settings.json"
    repo = JsonSettingsRepository(file_path=config_file)

    custom = AppSettings(
        adb_provider=AdbProviderType.CUSTOM,
        custom_adb_path="/usr/local/bin/adb",
        language="ar",
        theme=ThemeMode.DARK,
        default_save_folder="/tmp/saved",
        confirm_destructive_actions=False,
        logcat_buffer_size=25000,
    )

    repo.save(custom)
    assert config_file.is_file()

    loaded = repo.load()
    assert loaded == custom


def test_load_corrupted_json_recovers_to_defaults(tmp_path: Path) -> None:
    """Corrupted or invalid JSON data safely recovers to defaults without crashing."""
    config_file = tmp_path / "corrupted.json"
    config_file.write_text("{ this is not valid json !!! }", encoding="utf-8")

    repo = JsonSettingsRepository(file_path=config_file)
    settings = repo.load()
    assert settings == AppSettings()


def test_load_non_dict_json_recovers_to_defaults(tmp_path: Path) -> None:
    """JSON that contains a list or scalar instead of a dict recovers to defaults."""
    config_file = tmp_path / "list_settings.json"
    config_file.write_text('["item1", "item2"]', encoding="utf-8")

    repo = JsonSettingsRepository(file_path=config_file)
    settings = repo.load()
    assert settings == AppSettings()


def test_atomic_save_leaves_no_temp_files(tmp_path: Path) -> None:
    """Saving cleans up temporary files after atomic rename."""
    config_file = tmp_path / "settings.json"
    repo = JsonSettingsRepository(file_path=config_file)
    repo.save(AppSettings())

    # Only settings.json should be present in tmp_path
    files = list(tmp_path.iterdir())
    assert len(files) == 1
    assert files[0].name == "settings.json"
