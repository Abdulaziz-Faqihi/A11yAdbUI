"""Cancellation token for cooperative and forced operation termination."""

import threading
from collections.abc import Callable


class CancellationToken:
    """Thread-safe token used to signal cancellation across threads and processes."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._is_cancelled = False
        self._callbacks: list[Callable[[], None]] = []

    @property
    def is_cancelled(self) -> bool:
        """Check whether cancellation has been requested."""
        with self._lock:
            return self._is_cancelled

    def cancel(self) -> None:
        """Request cancellation and trigger all registered cancellation handlers."""
        callbacks_to_run: list[Callable[[], None]] = []
        with self._lock:
            if self._is_cancelled:
                return
            self._is_cancelled = True
            callbacks_to_run = list(self._callbacks)
            self._callbacks.clear()

        for callback in callbacks_to_run:
            try:
                callback()
            except Exception:
                # Do not allow callback exceptions to interrupt cancellation loop
                pass

    def add_callback(self, callback: Callable[[], None]) -> None:
        """Register a handler to be invoked when cancellation is requested.

        If the token is already cancelled, the callback runs immediately.
        """
        run_now = False
        with self._lock:
            if self._is_cancelled:
                run_now = True
            else:
                self._callbacks.append(callback)

        if run_now:
            try:
                callback()
            except Exception:
                pass

    def remove_callback(self, callback: Callable[[], None]) -> None:
        """Unregister a handler that is no longer needed (e.g. its process finished)."""
        with self._lock:
            try:
                self._callbacks.remove(callback)
            except ValueError:
                pass
