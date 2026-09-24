"""ADB command structure."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AdbCommand:
    """Represents a structured ADB command without relying on shell parsing."""

    command: str
    arguments: list[str] = field(default_factory=list)
    target_device: str | None = None
