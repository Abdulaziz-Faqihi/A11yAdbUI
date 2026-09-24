"""Command history service with optional persistence."""

import json
from pathlib import Path


class CommandHistory:
    """Manages command history with navigation and optional local file persistence."""

    def __init__(self, persistence_file: Path | None = None, max_entries: int = 100) -> None:
        self.persistence_file = persistence_file
        self.max_entries = max_entries
        self._history: list[str] = []
        self._index: int = -1
        self._temp_input: str = ""

        if self.persistence_file and self.persistence_file.exists():
            self.load()

    def add(self, command: str) -> None:
        """Add a command to history and reset navigation index."""
        cleaned = command.strip()
        if not cleaned:
            return

        # Do not add duplicate of the most recent command
        if self._history and self._history[-1] == cleaned:
            self._index = -1
            self._temp_input = ""
            return

        self._history.append(cleaned)
        if len(self._history) > self.max_entries:
            self._history = self._history[-self.max_entries :]

        self._index = -1
        self._temp_input = ""
        self.save()

    def previous(self, current_input: str = "") -> str | None:
        """Navigate to earlier command in history."""
        if not self._history:
            return None

        if self._index == -1:
            self._temp_input = current_input
            self._index = len(self._history) - 1
            return self._history[self._index]

        if self._index > 0:
            self._index -= 1
            return self._history[self._index]

        return self._history[0]

    def next(self) -> str | None:
        """Navigate to later command in history."""
        if not self._history or self._index == -1:
            return None

        if self._index < len(self._history) - 1:
            self._index += 1
            return self._history[self._index]

        # Reached the end; return the temporary input that was stored before navigating
        self._index = -1
        return self._temp_input

    def clear(self) -> None:
        """Clear all history."""
        self._history.clear()
        self._index = -1
        self._temp_input = ""
        self.save()

    def get_history(self) -> list[str]:
        """Get copy of command history list."""
        return list(self._history)

    def load(self) -> None:
        """Load history from persistence file."""
        if not self.persistence_file or not self.persistence_file.exists():
            return
        try:
            content = self.persistence_file.read_text(encoding="utf-8")
            data = json.loads(content)
            if isinstance(data, list):
                self._history = [str(item) for item in data if str(item).strip()][
                    -self.max_entries :
                ]
        except Exception:
            self._history = []

    def save(self) -> None:
        """Save history to persistence file."""
        if not self.persistence_file:
            return
        try:
            self.persistence_file.parent.mkdir(parents=True, exist_ok=True)
            self.persistence_file.write_text(
                json.dumps(self._history, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass
