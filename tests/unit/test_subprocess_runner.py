"""Tests for SubprocessProcessRunner."""

import sys
from pathlib import Path

from a11yadbui.infrastructure.processes.subprocess_runner import SubprocessProcessRunner


def test_subprocess_runner_successful_execution() -> None:
    """Verify executing a valid command captures stdout and exit code 0."""
    runner = SubprocessProcessRunner()
    result = runner.run(sys.executable, ["-c", "print('hello from subprocess')"])

    assert result.exit_code == 0
    assert result.success is True
    assert result.stdout.strip() == "hello from subprocess"
    assert result.stderr == ""


def test_subprocess_runner_nonzero_exit() -> None:
    """Verify executing a failing command captures stderr and non-zero exit code."""
    runner = SubprocessProcessRunner()
    result = runner.run(
        sys.executable,
        ["-c", "import sys; sys.stderr.write('fatal error\\n'); sys.exit(2)"],
    )

    assert result.exit_code == 2
    assert result.success is False
    assert "fatal error" in result.stderr


def test_subprocess_runner_timeout_and_termination() -> None:
    """Verify commands exceeding timeout are terminated gracefully."""
    runner = SubprocessProcessRunner()
    result = runner.run(
        sys.executable,
        ["-c", "import time; time.sleep(5)"],
        timeout=0.2,
    )

    assert result.exit_code == -1
    assert result.success is False
    assert "timed out" in result.stderr.lower()


def test_subprocess_runner_nonexistent_executable() -> None:
    """Verify attempting to run a nonexistent executable returns error ProcessResult."""
    runner = SubprocessProcessRunner()
    result = runner.run(Path("/nonexistent/binary/that/does/not/exist"), [])

    assert result.exit_code == -1
    assert result.success is False
    assert "failed to start process" in result.stderr.lower()
