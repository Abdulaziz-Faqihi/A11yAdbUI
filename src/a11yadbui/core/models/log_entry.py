"""LogEntry domain model representing a structured Android logcat record."""

from dataclasses import dataclass

from a11yadbui.core.enums.log_level import LogLevel


@dataclass(frozen=True)
class LogEntry:
    """Immutable Android logcat record with structured attributes and accessible formatting."""

    timestamp: str
    level: LogLevel
    tag: str
    pid: int | None
    tid: int | None
    message: str
    raw_line: str = ""

    def formatted(self) -> str:
        """Formatted representation exposing textual severity, tag, PID, and message.

        Ensures screen readers and text viewers receive clear severity markers rather
        than relying on color cues.
        """
        parts: list[str] = []
        if self.timestamp:
            parts.append(self.timestamp)

        parts.append(f"[{self.level.name}]")

        if self.tag:
            parts.append(f"[{self.tag}]")

        if self.pid is not None and self.tid is not None:
            parts.append(f"(PID: {self.pid}, TID: {self.tid}):")
        elif self.pid is not None:
            parts.append(f"(PID: {self.pid}):")
        else:
            parts.append(":")

        parts.append(self.message)
        return " ".join(parts)
