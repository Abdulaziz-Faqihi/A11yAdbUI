"""Enum representing screen recording states."""

from enum import Enum

from a11yadbui.localization import _


class RecordingState(str, Enum):
    """Lifecycle state of screen recording."""

    NOT_RECORDING = "not_recording"
    RECORDING = "recording"
    STOPPING = "stopping"
    TRANSFERRING = "transferring"
    COMPLETED = "completed"
    FAILED = "failed"

    @property
    def label(self) -> str:
        """Human-readable accessible label."""
        labels = {
            RecordingState.NOT_RECORDING: _("Not Recording"),
            RecordingState.RECORDING: _("Recording"),
            RecordingState.STOPPING: _("Stopping"),
            RecordingState.TRANSFERRING: _("Transferring"),
            RecordingState.COMPLETED: _("Completed"),
            RecordingState.FAILED: _("Failed"),
        }
        return labels.get(self, self.value)
