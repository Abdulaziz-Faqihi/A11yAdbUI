"""Background device monitoring service."""

import logging
import threading
from collections.abc import Callable

from a11yadbui.application.managers.device_manager import DeviceManager

logger = logging.getLogger(__name__)


class DeviceMonitor:
    """Monitors device connections asynchronously at regular intervals."""

    def __init__(
        self,
        device_manager: DeviceManager,
        interval_seconds: float = 2.0,
        error_callback: Callable[[Exception], None] | None = None,
    ) -> None:
        self.device_manager = device_manager
        self.interval_seconds = interval_seconds
        self.error_callback = error_callback
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def is_running(self) -> bool:
        """Return whether monitoring is active."""
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        """Start the background monitoring thread."""
        if self.is_running:
            return

        logger.info("Starting background DeviceMonitor (interval=%.1fs)", self.interval_seconds)
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="A11yAdbUI-DeviceMonitor",
        )
        self._thread.start()

    def stop(self, timeout: float = 2.0) -> None:
        """Signal the monitoring thread to stop and wait for it to finish."""
        logger.info("Stopping background DeviceMonitor")
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
            self._thread = None
        logger.debug("Background DeviceMonitor stopped")

    def _monitor_loop(self) -> None:
        """Periodic loop executing device refresh."""
        while not self._stop_event.is_set():
            try:
                self.device_manager.refresh_devices()
            except Exception as e:
                logger.error("Error during periodic device refresh: %s", e, exc_info=True)
                if self.error_callback is not None:
                    self.error_callback(e)

            # Wait for next interval or stop event
            self._stop_event.wait(timeout=self.interval_seconds)
