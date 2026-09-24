"""LogLevel domain enum representing Android logcat severity levels."""

from enum import Enum


class LogLevel(Enum):
    """Logcat severity level with priority, letter representation, and display label."""

    UNKNOWN = ("?", 0, "Unknown")
    VERBOSE = ("V", 2, "Verbose")
    DEBUG = ("D", 3, "Debug")
    INFO = ("I", 4, "Info")
    WARNING = ("W", 5, "Warning")
    ERROR = ("E", 6, "Error")
    FATAL = ("F", 7, "Fatal")

    def __init__(self, letter: str, priority: int, label: str) -> None:
        self.letter = letter
        self.priority = priority
        self.label = label

    @classmethod
    def from_letter(cls, letter: str) -> "LogLevel":
        """Resolve a LogLevel from Android logcat single-letter representation."""
        char = letter.strip().upper()
        if not char:
            return cls.UNKNOWN

        for level in cls:
            if level.letter == char:
                return level

        # Android ASSERT ('A') maps to FATAL, SILENT ('S') maps to UNKNOWN
        if char == "A":
            return cls.FATAL

        return cls.UNKNOWN


# Convenience alias
LogLevel.WARN = LogLevel.WARNING  # type: ignore[attr-defined]
