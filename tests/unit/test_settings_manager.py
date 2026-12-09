"""Unit tests for SettingsManager and device reboot functionality."""

from pathlib import Path

from a11yadbui.application.managers.device_manager import DeviceManager
from a11yadbui.application.managers.settings_manager import SettingsManager
from a11yadbui.core.enums.settings_enums import AdbProviderType, RebootMode, ThemeMode
from a11yadbui.core.events.event import SettingsChangedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbResult
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.settings import AppSettings
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.infrastructure.settings.json_settings_repository import JsonSettingsRepository
from tests.mocks.fake_adb import FakeAdbClient, FakeAdbResolver, FakeProcessRunner


def test_settings_manager_load_and_sync(tmp_path: Path) -> None:
    """SettingsManager loads existing configuration, updates state, and configures resolver."""
    config_file = tmp_path / "settings.json"
    dummy_exe = tmp_path / "adb.exe"
    dummy_exe.touch()

    repo = JsonSettingsRepository(file_path=config_file)
    initial = AppSettings(
        adb_provider=AdbProviderType.CUSTOM,
        custom_adb_path=str(dummy_exe),
        language="ar",
        theme=ThemeMode.DARK,
    )
    repo.save(initial)

    resolver = FakeAdbResolver()
    runner = FakeProcessRunner()
    bus = EventBus()
    state = ApplicationState()

    manager = SettingsManager(
        repository=repo,
        adb_resolver=resolver,
        process_runner=runner,
        event_bus=bus,
        state=state,
    )

    loaded = manager.get_settings()
    assert loaded == initial
    assert state.settings["language"] == "ar"
    assert state.settings["theme"] == "dark"
    assert resolver.resolve_adb_path() == dummy_exe


def test_settings_manager_save_and_events(tmp_path: Path) -> None:
    """Saving settings updates repository, cache, state, resolver, and emits event."""
    config_file = tmp_path / "settings.json"
    repo = JsonSettingsRepository(file_path=config_file)
    resolver = FakeAdbResolver()
    runner = FakeProcessRunner()
    bus = EventBus()
    state = ApplicationState()

    events_received: list[SettingsChangedEvent] = []
    bus.subscribe(SettingsChangedEvent, events_received.append)

    manager = SettingsManager(
        repository=repo,
        adb_resolver=resolver,
        process_runner=runner,
        event_bus=bus,
        state=state,
    )

    new_settings = AppSettings(
        adb_provider=AdbProviderType.CUSTOM,
        custom_adb_path="C:\\test\\adb.exe",
        language="en",
        theme=ThemeMode.LIGHT,
        default_save_folder="D:\\Captures",
        confirm_destructive_actions=False,
        logcat_buffer_size=50000,
    )
    manager.save_settings(new_settings)

    assert manager.get_settings() == new_settings
    assert state.settings["confirm_destructive_actions"] is False
    assert state.settings["logcat_buffer_size"] == 50000
    assert resolver.custom_path == Path("C:\\test\\adb.exe")

    assert len(events_received) == 1
    assert events_received[0].key == "all"
    assert events_received[0].value == new_settings

    # Switch back to SYSTEM provider
    system_settings = AppSettings(adb_provider=AdbProviderType.SYSTEM)
    manager.save_settings(system_settings)
    assert resolver.custom_path is None


def test_settings_manager_reset_to_defaults(tmp_path: Path) -> None:
    """Reset to defaults clears custom configurations and reverts to AppSettings defaults."""
    config_file = tmp_path / "settings.json"
    repo = JsonSettingsRepository(file_path=config_file)
    resolver = FakeAdbResolver()
    runner = FakeProcessRunner()
    bus = EventBus()
    state = ApplicationState()

    manager = SettingsManager(
        repository=repo,
        adb_resolver=resolver,
        process_runner=runner,
        event_bus=bus,
        state=state,
    )

    custom = AppSettings(language="ar", theme=ThemeMode.DARK, logcat_buffer_size=12345)
    manager.save_settings(custom)
    assert manager.get_settings().language == "ar"

    reset = manager.reset_to_defaults()
    assert reset == AppSettings()
    assert manager.get_settings() == AppSettings()
    assert state.settings["logcat_buffer_size"] == 10000


def test_test_adb_path_validation(tmp_path: Path) -> None:
    """Test adb executable validation for empty, nonexistent, valid, and failing executables."""
    repo = JsonSettingsRepository(file_path=tmp_path / "settings.json")
    resolver = FakeAdbResolver()
    runner = FakeProcessRunner(
        default_stdout="Android Debug Bridge version 1.0.41\nInstalled as /bin/adb",
        default_exit_code=0,
    )
    bus = EventBus()
    state = ApplicationState()

    manager = SettingsManager(
        repository=repo,
        adb_resolver=resolver,
        process_runner=runner,
        event_bus=bus,
        state=state,
    )

    # 1. Empty path
    valid, msg = manager.test_adb_path("   ")
    assert valid is False
    assert "cannot be empty" in msg

    # 2. Nonexistent file
    valid, msg = manager.test_adb_path(str(tmp_path / "nonexistent_adb.exe"))
    assert valid is False
    assert "does not exist" in msg

    # 3. Valid file
    valid_file = tmp_path / "real_adb.exe"
    valid_file.touch()

    valid, msg = manager.test_adb_path(str(valid_file))
    assert valid is True
    assert "Android Debug Bridge version 1.0.41" in msg

    # 4. Executable returns error
    runner.default_exit_code = 1
    runner.default_stdout = ""
    valid, msg = manager.test_adb_path(str(valid_file))
    assert valid is False


def test_device_manager_reboot_modes() -> None:
    """DeviceManager correctly issues adb reboot commands for each mode."""
    adb = FakeAdbClient()
    bus = EventBus()
    state = ApplicationState(
        devices=[Device(serial="device1", model="Pixel", state="connected")]  # type: ignore[arg-type]
    )

    dev_mgr = DeviceManager(adb_client=adb, event_bus=bus, state=state)

    # 1. SYSTEM reboot
    res_sys = dev_mgr.reboot_device("device1", RebootMode.SYSTEM)
    assert res_sys.success is True
    assert adb.executed_commands[-1].command == "reboot"
    assert adb.executed_commands[-1].arguments == []
    assert adb.executed_commands[-1].target_device == "device1"

    # 2. RECOVERY reboot
    res_rec = dev_mgr.reboot_device("device1", RebootMode.RECOVERY)
    assert res_rec.success is True
    assert adb.executed_commands[-1].command == "reboot"
    assert adb.executed_commands[-1].arguments == ["recovery"]

    # 3. BOOTLOADER reboot
    res_bl = dev_mgr.reboot_device("device1", RebootMode.BOOTLOADER)
    assert res_bl.success is True
    assert adb.executed_commands[-1].command == "reboot"
    assert adb.executed_commands[-1].arguments == ["bootloader"]

    # 4. Failure handling
    adb.responses["reboot"] = AdbResult(
        exit_code=1,
        stdout="",
        stderr="error: device unauthorized",
    )
    res_err = dev_mgr.reboot_device("device1", RebootMode.SYSTEM)
    assert res_err.success is False
    assert "Failed to reboot device device1 to System" in res_err.error_message


def test_bootstrap_language_reconciliation_preserves_all_settings(tmp_path: Path) -> None:
    """Correcting an unknown saved language must not reset unrelated settings."""
    from a11yadbui.bootstrap import create_app
    from a11yadbui.core.enums.settings_enums import LoggingLevel, ThemeMode
    from a11yadbui.core.models.settings import AppSettings
    from a11yadbui.infrastructure.settings.json_settings_repository import JsonSettingsRepository
    from tests.mocks.fake_adb import FakeAdbClient

    repo = JsonSettingsRepository(tmp_path / "settings.json")
    repo.save(
        AppSettings(
            language="xx-unknown",
            theme=ThemeMode.DARK,
            confirm_destructive_actions=False,
            logcat_buffer_capacity=4321,
            logging_level=LoggingLevel.WARNING,
            check_for_updates_on_startup=False,
        )
    )
    history_file = tmp_path / "command_history.json"
    context = create_app(
        args=[],
        adb_client=FakeAdbClient(),
        settings_repository=repo,
        command_history_file=history_file,
    )
    try:
        # The Shell tab receives the persistent history created by the composition root.
        assert context.main_window.shell_tab.history.persistence_file == history_file
        saved = repo.load()
        assert saved.language != "xx-unknown"
        assert saved.theme == ThemeMode.DARK
        assert saved.confirm_destructive_actions is False
        assert saved.logcat_buffer_capacity == 4321
        assert saved.logging_level == LoggingLevel.WARNING
        assert saved.check_for_updates_on_startup is False
    finally:
        context.shutdown()
