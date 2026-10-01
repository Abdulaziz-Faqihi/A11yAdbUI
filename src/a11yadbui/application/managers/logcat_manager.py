"""LogcatManager coordinating real-time logcat streaming, parsing, and filtering."""

import logging
import re
import threading
import time
from collections.abc import Callable
from pathlib import Path

from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.application.services.logcat_buffer import LogcatBuffer
from a11yadbui.application.services.operation_worker import OperationTaskContext, OperationWorker
from a11yadbui.core.commands.adb_command import AdbCommand
from a11yadbui.core.enums.device_state import DeviceState
from a11yadbui.core.enums.log_level import LogLevel
from a11yadbui.core.events.event import DeviceDisconnectedEvent
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.interfaces.adb import AdbClient
from a11yadbui.core.models.device import Device
from a11yadbui.core.models.log_entry import LogEntry
from a11yadbui.core.operations.operation_result import OperationError, OperationResult
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.localization import _

logger = logging.getLogger(__name__)

# Threadtime format: MM-DD HH:MM:SS.mmm PID TID L TAG: Message
THREADTIME_REGEX = re.compile(
    r"^(?P<date>\d{2}-\d{2})\s+"
    r"(?P<time>\d{2}:\d{2}:\d{2}\.\d{3})\s+"
    r"(?P<pid>\d+)\s+"
    r"(?P<tid>\d+)\s+"
    r"(?P<level>[VDIWEFAS])\s+"
    r"(?P<tag>[^:]*?):\s*"
    r"(?P<message>.*)$"
)

# Time format: MM-DD HH:MM:SS.mmm L/TAG( PID): Message
TIME_REGEX = re.compile(
    r"^(?P<date>\d{2}-\d{2})\s+"
    r"(?P<time>\d{2}:\d{2}:\d{2}\.\d{3})\s+"
    r"(?P<level>[VDIWEFAS])/(?P<tag>[^(]*?)\(\s*(?P<pid>\d+)\):\s*"
    r"(?P<message>.*)$"
)


class LogcatManager:
    """Coordinates asynchronous Android Logcat streaming, ring buffering, and filtering."""

    def __init__(
        self,
        adb_client: AdbClient,
        operation_manager: OperationManager,
        event_bus: EventBus,
        state: ApplicationState,
        buffer_capacity: int = 5000,
    ) -> None:
        self.adb_client = adb_client
        self.operation_manager = operation_manager
        self.event_bus = event_bus
        self.state = state

        self._buffer = LogcatBuffer(max_entries=buffer_capacity)
        self._lock = threading.RLock()
        self._active_operation_id: str | None = None
        self._active_worker: OperationWorker | None = None
        self._current_serial: str | None = None

        # Subscribe to device disconnect to cleanly terminate logcat streams
        self.event_bus.subscribe(DeviceDisconnectedEvent, self._on_device_disconnected)

    @property
    def buffer(self) -> LogcatBuffer:
        """The underlying bounded ring buffer."""
        return self._buffer

    @property
    def is_streaming(self) -> bool:
        """Check whether logcat is actively streaming."""
        with self._lock:
            return self._active_operation_id is not None and (
                self._active_worker is not None and self._active_worker.is_alive
            )

    @property
    def current_serial(self) -> str | None:
        """Return the device serial currently being monitored."""
        with self._lock:
            return self._current_serial

    def parse_log_line(self, raw_line: str) -> LogEntry:
        """Parse raw logcat stdout line into structured LogEntry model.

        Supports standard 'threadtime' format, 'time' format, and falls back to
        preserving raw messages (e.g. multi-line stack traces or system logs).
        """
        line = raw_line.rstrip("\r\n")

        # 1. Try standard Android 'threadtime' format
        match = THREADTIME_REGEX.match(line)
        if match:
            date_part = match.group("date")
            time_part = match.group("time")
            timestamp = f"{date_part} {time_part}"
            pid = int(match.group("pid"))
            tid = int(match.group("tid"))
            level = LogLevel.from_letter(match.group("level"))
            tag = match.group("tag").strip()
            message = match.group("message")
            return LogEntry(
                timestamp=timestamp,
                level=level,
                tag=tag,
                pid=pid,
                tid=tid,
                message=message,
                raw_line=line,
            )

        # 2. Try standard Android 'time' format
        match_time = TIME_REGEX.match(line)
        if match_time:
            date_part = match_time.group("date")
            time_part = match_time.group("time")
            timestamp = f"{date_part} {time_part}"
            level = LogLevel.from_letter(match_time.group("level"))
            tag = match_time.group("tag").strip()
            pid = int(match_time.group("pid"))
            message = match_time.group("message")
            return LogEntry(
                timestamp=timestamp,
                level=level,
                tag=tag,
                pid=pid,
                tid=None,
                message=message,
                raw_line=line,
            )

        # 3. Fallback for unformatted lines or continuation traces
        return LogEntry(
            timestamp="",
            level=LogLevel.UNKNOWN,
            tag="",
            pid=None,
            tid=None,
            message=line.strip(),
            raw_line=line,
        )

    def _get_device(self, serial: str) -> Device | None:
        """Find device by serial in application state."""
        if self.state.current_device and self.state.current_device.serial == serial:
            return self.state.current_device
        for d in self.state.devices:
            if d.serial == serial:
                return d
        return None

    def start_logcat(
        self,
        serial: str,
        on_batch_callback: Callable[[list[LogEntry]], None] | None = None,
    ) -> OperationResult:
        """Start streaming Android logcat in a background worker thread."""
        logger.info("Logcat streaming requested for device: %s", serial)
        device = self._get_device(serial)
        if device is None or device.state != DeviceState.CONNECTED:
            logger.warning(
                "Cannot start logcat for device %s: invalid state (%s)",
                serial,
                getattr(device, "state", "None"),
            )
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Cannot start logcat: device is not connected or ready."),
                    technical_details=f"Device {serial} state: {getattr(device, 'state', 'None')}",
                ),
            )

        with self._lock:
            if self.is_streaming:
                if self._current_serial == serial:
                    return OperationResult(success=True, data=self._active_operation_id)
                # Stop streaming from previous device first
                self.stop_logcat()

            op = self.operation_manager.create_operation(
                type="logcat_stream",
                cancellable=True,
                message=_("Streaming logcat for device {serial}").format(serial=serial),
                exclusive=False,
            )
            self._active_operation_id = op.id
            self._current_serial = serial

        def _streaming_task(context: OperationTaskContext) -> None:
            logger.debug("Logcat streaming background task started for device: %s", serial)
            cmd = AdbCommand(command="logcat", arguments=["-v", "threadtime"])
            batch: list[LogEntry] = []
            last_batch_time = time.time()

            try:
                for line in self.adb_client.stream_command(
                    cmd,
                    target_device=serial,
                    cancellation_token=context.cancellation_token,
                ):
                    if context.is_cancelled:
                        break

                    entry = self.parse_log_line(line)
                    self._buffer.append(entry)
                    batch.append(entry)

                    now = time.time()
                    if len(batch) >= 100 or (now - last_batch_time >= 0.25 and batch):
                        if on_batch_callback:
                            try:
                                on_batch_callback(list(batch))
                            except Exception:
                                pass
                        batch.clear()
                        last_batch_time = now
            finally:
                if batch and on_batch_callback:
                    try:
                        on_batch_callback(list(batch))
                    except Exception:
                        pass
                logger.debug("Logcat streaming background task terminated for device: %s", serial)
                with self._lock:
                    if self._active_operation_id == op.id:
                        self._active_operation_id = None
                        self._active_worker = None
                        self._current_serial = None

        worker = OperationWorker(
            operation=op,
            task=_streaming_task,
            operation_manager=self.operation_manager,
        )

        with self._lock:
            self._active_worker = worker

        worker.run_async()
        return OperationResult(success=True, data=op.id)

    def stop_logcat(self, serial: str | None = None, timeout: float = 2.0) -> OperationResult:
        """Stop active logcat streaming by cancelling its operation and joining worker."""
        logger.info(
            "Logcat streaming stop requested (serial=%s, current=%s)", serial, self._current_serial
        )
        worker_to_join: OperationWorker | None = None
        with self._lock:
            if serial and self._current_serial != serial:
                return OperationResult(success=True)

            op_id = self._active_operation_id
            worker_to_join = self._active_worker
            if op_id:
                self.operation_manager.request_cancellation(op_id)
            self._active_operation_id = None
            self._active_worker = None
            self._current_serial = None

        if worker_to_join is not None:
            try:
                worker_to_join.join(timeout=timeout)
            except Exception:
                pass

        return OperationResult(success=True)

    def shutdown(self, timeout: float = 2.0) -> None:
        """Gracefully terminate logcat streaming and worker thread."""
        logger.debug("LogcatManager shutting down")
        self.stop_logcat(timeout=timeout)

    def clear_device_buffer(self, serial: str) -> OperationResult:
        """Clear the device-side ring buffer using 'adb logcat -c'."""
        logger.info("Clearing device logcat buffer for device: %s", serial)
        cmd = AdbCommand(command="logcat", arguments=["-c"])
        res = self.adb_client.execute_command(cmd, target_device=serial)
        if not res.success:
            logger.error(
                "Failed to clear device logcat buffer for %s: %s", serial, res.stderr or res.stdout
            )
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Failed to clear device logcat buffer."),
                    technical_details=res.stderr or res.stdout,
                ),
            )
        return OperationResult(success=True)

    def clear_local_buffer(self) -> None:
        """Clear in-memory local logcat buffer."""
        logger.debug("Clearing in-memory logcat buffer")
        self._buffer.clear()

    def get_all_entries(self) -> list[LogEntry]:
        """Return all entries stored in the local buffer."""
        return self._buffer.get_all()

    def filter_entries(
        self,
        min_level: LogLevel | None = None,
        tag: str | None = None,
        pid: int | None = None,
        search_text: str | None = None,
    ) -> list[LogEntry]:
        """Return filtered entries from the local buffer."""
        return self._buffer.filter(
            min_level=min_level,
            tag=tag,
            pid=pid,
            search_text=search_text,
        )

    def export_logs(
        self,
        target_path: Path | str,
        entries: list[LogEntry] | None = None,
    ) -> OperationResult:
        """Export logs to text file destination using UTF-8 encoding."""
        path = Path(target_path)
        logger.info("Exporting logcat entries to: %s", path)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            export_list = entries if entries is not None else self._buffer.get_all()
            with path.open("w", encoding="utf-8") as f:
                for entry in export_list:
                    f.write(entry.formatted() + "\n")
            logger.info("Exported %d logcat entries to %s", len(export_list), path)
            return OperationResult(success=True, data=str(path))
        except OSError as e:
            logger.error("Failed to export logcat entries to %s: %s", path, e, exc_info=True)
            return OperationResult(
                success=False,
                error=OperationError(
                    message=_("Failed to export logs: {error}").format(error=e),
                    technical_details=str(e),
                ),
            )

    def _on_device_disconnected(self, event: DeviceDisconnectedEvent) -> None:
        """Handle device disconnect event by stopping any active logcat stream."""
        with self._lock:
            if self._current_serial == event.serial:
                self.stop_logcat(serial=event.serial)
