"""Bounded in-memory ring buffer for Logcat entries."""

import threading
from collections import deque
from collections.abc import Iterable

from a11yadbui.core.enums.log_level import LogLevel
from a11yadbui.core.models.log_entry import LogEntry


class LogcatBuffer:
    """Thread-safe bounded ring buffer discarding oldest entries upon reaching capacity."""

    def __init__(self, max_entries: int = 5000) -> None:
        if max_entries <= 0:
            raise ValueError(f"max_entries must be positive, got {max_entries}")
        self._max_entries = max_entries
        self._buffer: deque[LogEntry] = deque(maxlen=max_entries)
        self._lock = threading.RLock()

    @property
    def max_entries(self) -> int:
        """Maximum number of entries retained before discarding oldest."""
        return self._max_entries

    def append(self, entry: LogEntry) -> None:
        """Append a single log entry thread-safely."""
        with self._lock:
            self._buffer.append(entry)

    def extend(self, entries: Iterable[LogEntry]) -> None:
        """Append multiple log entries thread-safely."""
        with self._lock:
            self._buffer.extend(entries)

    def clear(self) -> None:
        """Clear all entries from the buffer."""
        with self._lock:
            self._buffer.clear()

    def count(self) -> int:
        """Return the current number of stored entries."""
        with self._lock:
            return len(self._buffer)

    def __len__(self) -> int:
        """Return the current number of stored entries."""
        return self.count()

    def get_all(self) -> list[LogEntry]:
        """Return a snapshot list of all entries currently in the buffer."""
        with self._lock:
            return list(self._buffer)

    def filter(
        self,
        min_level: LogLevel | None = None,
        tag: str | None = None,
        pid: int | None = None,
        search_text: str | None = None,
    ) -> list[LogEntry]:
        """Return entries matching all specified criteria.

        Args:
            min_level: Minimum severity level (inclusive based on priority).
            tag: Case-insensitive substring match against entry tag.
            pid: Exact match against entry PID.
            search_text: Case-insensitive substring match against message or tag.
        """
        tag_lower = tag.strip().lower() if tag and tag.strip() else None
        search_lower = search_text.strip().lower() if search_text and search_text.strip() else None
        min_priority = min_level.priority if min_level is not None else 0

        with self._lock:
            results: list[LogEntry] = []
            for entry in self._buffer:
                # 1. Level check
                if min_priority > 0 and entry.level.priority < min_priority:
                    continue

                # 2. Tag filter
                if tag_lower is not None and tag_lower not in entry.tag.lower():
                    continue

                # 3. PID filter
                if pid is not None and entry.pid != pid:
                    continue

                # 4. Search text filter (matches message, tag, or raw line)
                if search_lower is not None:
                    if (
                        search_lower not in entry.message.lower()
                        and search_lower not in entry.tag.lower()
                        and search_lower not in entry.raw_line.lower()
                    ):
                        continue

                results.append(entry)

            return results
