"""Unit tests for LogLevel and LogEntry domain models."""

from a11yadbui.core.enums.log_level import LogLevel
from a11yadbui.core.models.log_entry import LogEntry


def test_log_level_properties() -> None:
    """Verify LogLevel attributes, letters, priorities, and labels."""
    assert LogLevel.VERBOSE.letter == "V"
    assert LogLevel.VERBOSE.priority == 2
    assert LogLevel.VERBOSE.label == "Verbose"

    assert LogLevel.DEBUG.letter == "D"
    assert LogLevel.DEBUG.priority == 3

    assert LogLevel.INFO.letter == "I"
    assert LogLevel.INFO.priority == 4

    assert LogLevel.WARNING.letter == "W"
    assert LogLevel.WARNING.priority == 5

    assert LogLevel.ERROR.letter == "E"
    assert LogLevel.ERROR.priority == 6

    assert LogLevel.FATAL.letter == "F"
    assert LogLevel.FATAL.priority == 7

    assert LogLevel.UNKNOWN.letter == "?"
    assert LogLevel.UNKNOWN.priority == 0


def test_log_level_from_letter() -> None:
    """Verify resolving LogLevel from Android logcat single-letter representation."""
    assert LogLevel.from_letter("v") == LogLevel.VERBOSE
    assert LogLevel.from_letter("V") == LogLevel.VERBOSE
    assert LogLevel.from_letter("d") == LogLevel.DEBUG
    assert LogLevel.from_letter("i") == LogLevel.INFO
    assert LogLevel.from_letter("w") == LogLevel.WARNING
    assert LogLevel.from_letter("e") == LogLevel.ERROR
    assert LogLevel.from_letter("f") == LogLevel.FATAL
    assert LogLevel.from_letter("a") == LogLevel.FATAL  # Android Assert
    assert LogLevel.from_letter("s") == LogLevel.UNKNOWN  # Silent / unknown
    assert LogLevel.from_letter("?") == LogLevel.UNKNOWN
    assert LogLevel.from_letter("") == LogLevel.UNKNOWN
    assert LogLevel.from_letter("X") == LogLevel.UNKNOWN


def test_log_entry_formatted() -> None:
    """Verify LogEntry textual formatting exposes severity, tag, PID, and message."""
    entry = LogEntry(
        timestamp="09-25 00:54:12.345",
        level=LogLevel.ERROR,
        tag="ActivityManager",
        pid=1234,
        tid=5678,
        message="Process com.example crashed with signal 11",
        raw_line=(
            "09-25 00:54:12.345  1234  5678 E ActivityManager: "
            "Process com.example crashed with signal 11"
        ),
    )

    formatted = entry.formatted()
    assert "[ERROR]" in formatted
    assert "[ActivityManager]" in formatted
    assert "PID: 1234" in formatted
    assert "TID: 5678" in formatted
    assert "09-25 00:54:12.345" in formatted
    assert "Process com.example crashed with signal 11" in formatted


def test_log_entry_formatted_without_timestamp_or_pid() -> None:
    """Verify LogEntry formatting handles fallback or unformatted system traces."""
    entry = LogEntry(
        timestamp="",
        level=LogLevel.UNKNOWN,
        tag="",
        pid=None,
        tid=None,
        message="--------- beginning of system",
        raw_line="--------- beginning of system",
    )

    formatted = entry.formatted()
    assert "[UNKNOWN]" in formatted
    assert ": --------- beginning of system" in formatted
