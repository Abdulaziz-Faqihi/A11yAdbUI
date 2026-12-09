"""ScreenManager application service coordinating screenshot and screen recording operations."""

import logging
import shlex
import tempfile
import uuid
from pathlib import Path

from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.services.operation_worker import OperationTaskContext
from a11yadbui.core.commands.adb_command import AdbCommand
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbClient
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.screen_models import RecordingResult, ScreenshotResult
from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.core.operations.operation_result import OperationError, OperationResult
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.localization import _

logger = logging.getLogger(__name__)

# Device-side scratch directory for temporary captures. Unlike /sdcard (shared
# storage readable by other apps holding storage permissions), /data/local/tmp is
# private to the adb shell user, so screen contents are not exposed to other apps.
DEVICE_TEMP_DIR = "/data/local/tmp"

# Language-independent progress phases reported by screen recording operations.
PHASE_RECORDING = "recording"
PHASE_TRANSFERRING = "transferring"

PNG_HEADER = b"\x89PNG\r\n\x1a\n"


class ScreenManager:
    """Coordinates screen operations including screenshot capturing and screen recording."""

    def __init__(
        self,
        adb_client: AdbClient,
        operation_manager: OperationManager,
        event_bus: EventBus,
        state: ApplicationState,
    ) -> None:
        self.adb_client = adb_client
        self.operation_manager = operation_manager
        self.event_bus = event_bus
        self.state = state
        self._active_recordings: dict[str, str] = {}  # serial -> device_temp_path

    def _get_device(self, serial: str) -> Device | None:
        """Find a device in application state by serial."""
        if self.state.current_device and self.state.current_device.serial == serial:
            return self.state.current_device
        for d in self.state.devices:
            if d.serial == serial:
                return d
        return None

    def take_screenshot(
        self,
        serial: str,
        cancellation_token: CancellationToken | None = None,
    ) -> OperationResult:
        """Capture a screenshot from the target Android device.

        First attempts direct streaming via 'exec-out screencap -p' to avoid intermediate
        files on the device. Falls back to device temp file capture and pull if streaming
        is unsupported or fails.
        """
        logger.info("Taking screenshot from device %s", serial)
        device = self._get_device(serial)
        if device is None or device.state != DeviceState.CONNECTED:
            logger.warning("Cannot take screenshot: device %s is not connected or ready", serial)
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Cannot take screenshot: device is not connected or ready."),
                    technical_details=f"Device {serial} state: {getattr(device, 'state', 'None')}",
                ),
            )

        if cancellation_token and cancellation_token.is_cancelled:
            logger.info("Screenshot capture cancelled before execution for device %s", serial)
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Screenshot capture was cancelled."),
                    is_cancelled=True,
                ),
            )

        # 1. Try direct streaming via exec-out (preferred, no device files)
        logger.debug("Attempting direct screenshot streaming via exec-out screencap -p")
        exec_cmd = AdbCommand(
            command="exec-out",
            arguments=["screencap", "-p"],
            target_device=serial,
        )
        res = self.adb_client.execute_command(
            exec_cmd,
            target_device=serial,
            cancellation_token=cancellation_token,
            binary=True,
        )

        if cancellation_token and cancellation_token.is_cancelled:
            logger.info("Screenshot capture cancelled during streaming for device %s", serial)
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Screenshot capture was cancelled."),
                    is_cancelled=True,
                ),
            )

        if res.success and len(res.stdout_bytes) >= 8 and res.stdout_bytes.startswith(PNG_HEADER):
            logger.info(
                "Screenshot successfully captured via exec-out (%d bytes) from %s",
                len(res.stdout_bytes),
                serial,
            )
            return OperationResult(
                success=True,
                data=ScreenshotResult(data=res.stdout_bytes, format="png"),
            )

        logger.debug("Direct exec-out screenshot failed; falling back to temporary file")
        # 2. Fallback: device-side temporary screencap and pull
        device_temp = f"{DEVICE_TEMP_DIR}/a11y_screen_{uuid.uuid4().hex[:8]}.png"
        cap_cmd = AdbCommand(
            command="shell",
            arguments=["screencap", "-p", device_temp],
            target_device=serial,
        )
        cap_res = self.adb_client.execute_command(
            cap_cmd,
            target_device=serial,
            cancellation_token=cancellation_token,
        )

        if not cap_res.success:
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Failed to capture screenshot on device."),
                    technical_details=cap_res.stderr or cap_res.stdout,
                ),
            )

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            local_temp_path = Path(tmp.name)

        try:
            pull_cmd = AdbCommand(
                command="pull",
                arguments=[device_temp, str(local_temp_path)],
                target_device=serial,
            )
            pull_res = self.adb_client.execute_command(
                pull_cmd,
                target_device=serial,
                cancellation_token=cancellation_token,
            )

            if pull_res.success and local_temp_path.exists() and local_temp_path.stat().st_size > 0:
                data = local_temp_path.read_bytes()
                return OperationResult(
                    success=True,
                    data=ScreenshotResult(data=data, format="png"),
                )

            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Failed to transfer screenshot from device."),
                    technical_details=pull_res.stderr or pull_res.stdout,
                ),
            )
        finally:
            # Always remove the device-side temp file, even on failure or cancellation.
            rm_cmd = AdbCommand(
                command="shell",
                arguments=["rm", "-f", device_temp],
                target_device=serial,
            )
            try:
                self.adb_client.execute_command(rm_cmd, target_device=serial)
            except Exception:
                logger.warning("Could not remove device temp file %s", device_temp, exc_info=True)
            if local_temp_path.exists():
                try:
                    local_temp_path.unlink()
                except OSError:
                    pass

    def save_screenshot(self, data: bytes, target_path: Path | str) -> OperationResult:
        """Save screenshot PNG data to the specified local file destination."""
        path = Path(target_path)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return OperationResult(
                success=True,
                data=str(path),
            )
        except OSError as e:
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Failed to save screenshot to '{filename}': {error}").format(
                        filename=path.name, error=e
                    ),
                    technical_details=str(e),
                ),
            )

    def start_screen_recording(
        self,
        serial: str,
        local_path: Path | str,
        time_limit: int = 180,
        task_context: OperationTaskContext | None = None,
    ) -> OperationResult:
        """Run device screen recording, wait for stop/expiry, transfer to PC, and clean up.

        Args:
            serial: Target device serial.
            local_path: Final local destination path (.mp4).
            time_limit: Recording duration limit in seconds (max 180 for standard Android).
            task_context: Optional operation task context for progress reporting and cancellation.
        """
        device = self._get_device(serial)
        if device is None or device.state != DeviceState.CONNECTED:
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Cannot start recording: device is not connected or ready."),
                    technical_details=f"Device {serial} state: {getattr(device, 'state', 'None')}",
                ),
            )

        dest_path = Path(local_path)
        try:
            dest_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Invalid destination path: {error}").format(error=e),
                    technical_details=str(e),
                ),
            )

        device_temp = f"{DEVICE_TEMP_DIR}/a11y_record_{uuid.uuid4().hex[:8]}.mp4"
        self._active_recordings[serial] = device_temp

        if task_context:
            task_context.report_progress(
                progress=None, message=_("Recording screen..."), phase=PHASE_RECORDING
            )

        rec_cmd = AdbCommand(
            command="shell",
            arguments=["screenrecord", "--time-limit", str(time_limit), device_temp],
            target_device=serial,
        )

        cancellation_token = task_context.cancellation_token if task_context else None

        # Execute screenrecord. This blocks until stopped or time limit is reached.
        rec_res = self.adb_client.execute_command(
            rec_cmd,
            target_device=serial,
            cancellation_token=cancellation_token,
        )

        # Check if device is still connected
        current_device = self._get_device(serial)
        if current_device is None or current_device.state == DeviceState.DISCONNECTED:
            self._active_recordings.pop(serial, None)
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_(
                        "Device disconnected during recording. "
                        "Recording was aborted. Temporary file may remain on device."
                    ),
                    technical_details=f"Device temp path: {device_temp}",
                ),
            )

        if task_context and task_context.is_cancelled:
            # Cancellation requested: clean up device file if possible
            rm_cmd = AdbCommand(
                command="shell",
                arguments=["rm", "-f", device_temp],
                target_device=serial,
            )
            self.adb_client.execute_command(rm_cmd, target_device=serial)
            self._active_recordings.pop(serial, None)
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Screen recording was cancelled."),
                    is_cancelled=True,
                ),
            )

        if task_context:
            task_context.report_progress(
                progress=None,
                message=_("Transferring recording from device..."),
                phase=PHASE_TRANSFERRING,
            )

        # Pull recorded video to local destination
        pull_cmd = AdbCommand(
            command="pull",
            arguments=[device_temp, str(dest_path)],
            target_device=serial,
        )
        pull_res = self.adb_client.execute_command(
            pull_cmd,
            target_device=serial,
        )

        # Clean up temporary device file
        rm_cmd = AdbCommand(
            command="shell",
            arguments=["rm", "-f", device_temp],
            target_device=serial,
        )
        rm_res = self.adb_client.execute_command(rm_cmd, target_device=serial)
        cleanup_succeeded = rm_res.success
        self._active_recordings.pop(serial, None)

        if pull_res.success and dest_path.exists() and dest_path.stat().st_size > 0:
            file_size = dest_path.stat().st_size
            cleanup_note = (
                ""
                if cleanup_succeeded
                else _(" (Note: Temporary file {path} on device could not be removed)").format(
                    path=device_temp
                )
            )
            return OperationResult(
                success=True,
                data=RecordingResult(
                    local_path=dest_path,
                    device_path=device_temp,
                    size_bytes=file_size,
                    cleanup_succeeded=cleanup_succeeded,
                    message=_("Recording saved successfully to '{filename}'.{cleanup_note}").format(
                        filename=dest_path.name, cleanup_note=cleanup_note
                    ),
                ),
            )

        error_details = (
            pull_res.stderr or pull_res.stdout or rec_res.stderr or "Empty file transferred."
        )
        return OperationResult(
            success=False,
            error=OperationError(
                message=_("Failed to transfer screen recording to computer."),
                technical_details=error_details,
            ),
        )

    def stop_screen_recording(self, serial: str) -> None:
        """Send SIGINT to our screenrecord process on the device to finish it cleanly."""
        # 1. Signal only the screenrecord started by this application, identified by
        #    its unique output path, so recordings started by other tools survive.
        device_temp = self._active_recordings.get(serial)
        pattern = f"screenrecord.*{device_temp}" if device_temp else "screenrecord"
        cmd_pkill = AdbCommand(
            command="shell",
            # Quoted: adb shell hands the joined arguments to the device's sh.
            arguments=["pkill", "-2", "-f", shlex.quote(pattern)],
            target_device=serial,
        )
        res = self.adb_client.execute_command(cmd_pkill, target_device=serial)
        if not res.success:
            # 2. Fallback: kill -2 $(pidof screenrecord)
            cmd_kill = AdbCommand(
                command="shell",
                arguments=["kill", "-2", "$(pidof screenrecord)"],
                target_device=serial,
            )
            self.adb_client.execute_command(cmd_kill, target_device=serial)

    def shutdown(self) -> None:
        """Gracefully terminate any active screen recording sessions."""
        for serial in list(self._active_recordings.keys()):
            try:
                self.stop_screen_recording(serial)
            except Exception:
                pass
        self._active_recordings.clear()
