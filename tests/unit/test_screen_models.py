"""Unit tests for screen domain models and enums."""

from pathlib import Path

from a11yadbui.core.enums.recording_state import RecordingState
from a11yadbui.core.models.screen_models import RecordingResult, ScreenshotResult


def test_recording_state_labels() -> None:
    assert RecordingState.NOT_RECORDING.label == "Not Recording"
    assert RecordingState.RECORDING.label == "Recording"
    assert RecordingState.STOPPING.label == "Stopping"
    assert RecordingState.TRANSFERRING.label == "Transferring"
    assert RecordingState.COMPLETED.label == "Completed"
    assert RecordingState.FAILED.label == "Failed"


def test_screenshot_result_properties() -> None:
    fake_png = b"\x89PNG\r\n\x1a\n12345678"
    result = ScreenshotResult(data=fake_png, format="png")
    assert result.size_bytes == len(fake_png)
    assert result.format == "png"
    assert result.width is None
    assert result.height is None


def test_recording_result_fields() -> None:
    path = Path("/local/recording.mp4")
    res = RecordingResult(
        local_path=path,
        device_path="/sdcard/temp.mp4",
        duration_seconds=12.5,
        size_bytes=1048576,
        success=True,
        cleanup_succeeded=True,
        message="Recording saved.",
    )
    assert res.local_path == path
    assert res.device_path == "/sdcard/temp.mp4"
    assert res.duration_seconds == 12.5
    assert res.size_bytes == 1048576
    assert res.success is True
    assert res.cleanup_succeeded is True
    assert res.message == "Recording saved."
