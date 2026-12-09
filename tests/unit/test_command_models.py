"""Unit tests for command domain models and CommandHistory."""

from pathlib import Path

from a11yadbui.application.services.command_history import CommandHistory
from a11yadbui.core.enums.command_mode import CommandMode
from a11yadbui.core.models.command_models import CommandExecutionResult


def test_command_mode_labels() -> None:
    assert CommandMode.ADB_CONSOLE.label == "ADB Command Console"
    assert CommandMode.ANDROID_SHELL.label == "Android Shell"


def test_command_execution_result_properties() -> None:
    res_success = CommandExecutionResult(
        command="devices",
        mode=CommandMode.ADB_CONSOLE,
        exit_code=0,
        stdout="List of devices attached",
        stderr="",
        execution_time_seconds=0.05,
    )
    assert res_success.success is True
    assert res_success.has_output is True

    res_fail = CommandExecutionResult(
        command="install bad.apk",
        mode=CommandMode.ADB_CONSOLE,
        exit_code=1,
        stdout="",
        stderr="Failure [INSTALL_FAILED_INVALID_APK]",
        execution_time_seconds=0.10,
    )
    assert res_fail.success is False
    assert res_fail.has_output is True

    res_cancelled = CommandExecutionResult(
        command="logcat",
        mode=CommandMode.ADB_CONSOLE,
        exit_code=-1,
        stdout="",
        stderr="",
        is_cancelled=True,
    )
    assert res_cancelled.success is False
    assert res_cancelled.has_output is False


def test_command_history_add_and_navigation(tmp_path: Path) -> None:
    history_file = tmp_path / "history.json"
    history = CommandHistory(persistence_file=history_file, max_entries=5)

    # Empty adds are ignored
    history.add("")
    history.add("   ")
    assert len(history.get_history()) == 0

    # Add commands
    history.add("devices")
    history.add("version")
    history.add("version")  # Consecutive duplicate ignored
    history.add("shell pm list packages")

    assert history.get_history() == ["devices", "version", "shell pm list packages"]

    # Test navigating up (previous)
    assert history.previous("current draft") == "shell pm list packages"
    assert history.previous() == "version"
    assert history.previous() == "devices"
    assert history.previous() == "devices"  # Stays at top

    # Test navigating down (next)
    assert history.next() == "version"
    assert history.next() == "shell pm list packages"
    assert history.next() == "current draft"  # Returns back to draft
    assert history.next() is None


def test_command_history_persistence(tmp_path: Path) -> None:
    history_file = tmp_path / "saved_history.json"
    h1 = CommandHistory(persistence_file=history_file, max_entries=3)
    h1.add("cmd1")
    h1.add("cmd2")
    h1.add("cmd3")
    h1.add("cmd4")  # Exceeds max_entries, oldest (cmd1) evicted

    assert history_file.exists()

    h2 = CommandHistory(persistence_file=history_file, max_entries=3)
    assert h2.get_history() == ["cmd2", "cmd3", "cmd4"]

    h2.clear()
    assert len(h2.get_history()) == 0

    h3 = CommandHistory(persistence_file=history_file, max_entries=3)
    assert len(h3.get_history()) == 0


def test_command_history_never_stores_pair_commands(tmp_path: Path) -> None:
    """Pairing commands carry secrets and must not be kept or persisted."""
    history_file = tmp_path / "history.json"
    history = CommandHistory(persistence_file=history_file)
    history.add("adb pair 192.168.1.5:37000 482913")
    history.add("devices")

    assert history.get_history() == ["devices"]
    assert "482913" not in history_file.read_text(encoding="utf-8")


def test_command_history_drops_pair_commands_from_existing_file(tmp_path: Path) -> None:
    """Secrets saved by older versions are discarded on load."""
    history_file = tmp_path / "history.json"
    history_file.write_text('["devices", "pair 10.0.0.2:37000 123456"]', encoding="utf-8")
    history = CommandHistory(persistence_file=history_file)
    assert history.get_history() == ["devices"]
