"""Tests for SubprocessProcessRunner cancellation integration."""

import sys
import threading
import time

from a11yadbui.core.operations.cancellation import CancellationToken
from a11yadbui.infrastructure.processes.subprocess_runner import SubprocessProcessRunner


def test_subprocess_cancellation_before_execution() -> None:
    """Verify runner exits immediately without spawning process if token is pre-cancelled."""
    runner = SubprocessProcessRunner()
    token = CancellationToken()
    token.cancel()

    result = runner.run(
        sys.executable,
        ["-c", "import time; time.sleep(10)"],
        cancellation_token=token,
    )

    assert result.exit_code == -1
    assert result.success is False
    assert "cancelled before start" in result.stderr.lower()


def test_subprocess_cancellation_during_execution() -> None:
    """Verify cancelling token while process is running terminates the process promptly."""
    runner = SubprocessProcessRunner()
    token = CancellationToken()

    start_time = time.time()

    # Cancel after 0.2 seconds in a background timer
    timer = threading.Timer(0.2, token.cancel)
    timer.start()

    # Run command that would otherwise take 10 seconds
    result = runner.run(
        sys.executable,
        ["-c", "import time; time.sleep(10)"],
        cancellation_token=token,
    )
    elapsed = time.time() - start_time

    assert elapsed < 2.0  # Terminated promptly rather than waiting 10s
    assert result.exit_code == -1
    assert result.success is False
    assert "cancellation" in result.stderr.lower() or "cancelled" in result.stderr.lower()
