"""Unit tests for LogcatBuffer bounded ring buffer and filtering."""

import pytest

from a11yadbui.application.services.logcat_buffer import LogcatBuffer
from a11yadbui.core.enums.log_level import LogLevel
from a11yadbui.core.models.log_entry import LogEntry


def _make_entry(level: LogLevel, tag: str, pid: int, message: str) -> LogEntry:
    return LogEntry(
        timestamp="09-25 00:00:00.000",
        level=level,
        tag=tag,
        pid=pid,
        tid=100,
        message=message,
        raw_line=f"{tag}: {message}",
    )


def test_logcat_buffer_capacity_and_discard() -> None:
    """Verify that buffer enforces max capacity and discards oldest entries."""
    buffer = LogcatBuffer(max_entries=3)
    assert buffer.max_entries == 3
    assert buffer.count() == 0

    e1 = _make_entry(LogLevel.INFO, "Tag1", 10, "msg1")
    e2 = _make_entry(LogLevel.DEBUG, "Tag2", 20, "msg2")
    e3 = _make_entry(LogLevel.WARNING, "Tag3", 30, "msg3")
    e4 = _make_entry(LogLevel.ERROR, "Tag4", 40, "msg4")

    buffer.append(e1)
    buffer.append(e2)
    buffer.append(e3)
    assert buffer.count() == 3
    assert buffer.get_all() == [e1, e2, e3]

    # Appending 4th entry discards e1
    buffer.append(e4)
    assert buffer.count() == 3
    assert buffer.get_all() == [e2, e3, e4]


def test_logcat_buffer_clear() -> None:
    """Verify buffer clear empties all entries."""
    buffer = LogcatBuffer(max_entries=5)
    buffer.extend(
        [
            _make_entry(LogLevel.INFO, "Tag1", 1, "m1"),
            _make_entry(LogLevel.ERROR, "Tag2", 2, "m2"),
        ]
    )
    assert buffer.count() == 2
    buffer.clear()
    assert buffer.count() == 0
    assert buffer.get_all() == []


def test_logcat_buffer_invalid_capacity() -> None:
    """Verify non-positive capacity raises ValueError."""
    with pytest.raises(ValueError):
        LogcatBuffer(max_entries=0)
    with pytest.raises(ValueError):
        LogcatBuffer(max_entries=-5)


def test_logcat_buffer_filtering() -> None:
    """Verify filtering by level, tag, PID, and search text."""
    buffer = LogcatBuffer(max_entries=10)
    e1 = _make_entry(LogLevel.VERBOSE, "AudioFlinger", 100, "Track started")
    e2 = _make_entry(LogLevel.DEBUG, "WifiService", 200, "Connecting to AP")
    e3 = _make_entry(LogLevel.INFO, "ActivityManager", 100, "Starting activity com.example.main")
    e4 = _make_entry(LogLevel.WARNING, "BatteryStats", 300, "Low battery warning")
    e5 = _make_entry(LogLevel.ERROR, "ActivityManager", 100, "Fatal signal in process")
    e6 = _make_entry(LogLevel.FATAL, "Zygote", 10, "Exit on exception")

    buffer.extend([e1, e2, e3, e4, e5, e6])

    # 1. Level filter (e.g. WARNING and above: WARN, ERROR, FATAL)
    warn_and_above = buffer.filter(min_level=LogLevel.WARNING)
    assert warn_and_above == [e4, e5, e6]

    # 2. Tag filter (case-insensitive substring)
    activity_entries = buffer.filter(tag="activity")
    assert activity_entries == [e3, e5]

    # 3. PID filter
    pid_100_entries = buffer.filter(pid=100)
    assert pid_100_entries == [e1, e3, e5]

    # 4. Search text filter (matches message or tag)
    battery_entries = buffer.filter(search_text="battery")
    assert battery_entries == [e4]

    # 5. Combined filter: ActivityManager + ERROR
    combined = buffer.filter(min_level=LogLevel.ERROR, tag="ActivityManager")
    assert combined == [e5]

    # 6. Combined filter with PID and search
    pid_and_search = buffer.filter(pid=100, search_text="started")
    assert pid_and_search == [e1]
