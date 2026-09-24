"""Enum representing screen recording states."""

from enum import Enum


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
            RecordingState.NOT_RECORDING: "Not Recording",
            RecordingState.RECORDING: "Recording",
            RecordingState.STOPPING: "Stopping",
            RecordingState.TRANSFERRING: "Transferring",
            RecordingState.COMPLETED: "Completed",
            RecordingState.FAILED: "Failed",
        }
        return labels.get(self, self.value)
