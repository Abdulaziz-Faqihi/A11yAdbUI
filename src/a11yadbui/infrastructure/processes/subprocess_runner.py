"""Subprocess-based implementation of ProcessRunner."""

import subprocess
import sys
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from a11yadbui.core.interfaces.adb import ProcessResult, ProcessRunner
from a11yadbui.core.operations.cancellation import CancellationToken


class SubprocessProcessRunner(ProcessRunner):
    """Executes external processes using Python's subprocess module.

    Ensures no shell=True is used, suppresses console popups on Windows,
    tracks running child processes for deterministic cleanup, supports timeouts,
    cooperative cancellation with process termination, and scoped process-tree
    cleanup on Windows.
    """

    def __init__(self) -> None:
        self._active_processes: set[subprocess.Popen[Any]] = set()
        self._lock = threading.Lock()

    @property
    def active_process_count(self) -> int:
        """Return the count of actively running child processes."""
        with self._lock:
            return len(self._active_processes)

    @staticmethod
    def _terminate_process(process: subprocess.Popen[Any], timeout: float = 1.0) -> None:
        """Terminate a process safely, using process-tree termination on Windows if needed."""
        if process.poll() is not None:
            return

        try:
            if sys.platform == "win32":
                # Attempt direct kill first
                try:
                    process.kill()
                except Exception:
                    pass
                # Check if still running; if so, terminate process tree via taskkill /F /T /PID
                try:
                    process.wait(timeout=0.2)
                except (subprocess.TimeoutExpired, Exception):
                    if process.poll() is None:
                        try:
                            subprocess.run(
                                ["taskkill", "/F", "/T", "/PID", str(process.pid)],
                                capture_output=True,
                                creationflags=subprocess.CREATE_NO_WINDOW,
                                timeout=timeout,
                            )
                        except Exception:
                            pass
            else:
                process.kill()

            try:
                process.wait(timeout=timeout)
            except Exception:
                pass
        except Exception:
            pass

    def terminate_all(self, timeout: float = 1.0) -> None:
        """Terminate all currently active processes spawned by this runner."""
        with self._lock:
            active = list(self._active_processes)
        for proc in active:
            self._terminate_process(proc, timeout=timeout)
        with self._lock:
            self._active_processes.clear()

    def close(self) -> None:
        """Terminate all active processes and release runner resources."""
        self.terminate_all()

    def run(
        self,
        executable: str | Path,
        args: list[str],
        cwd: Path | None = None,
        timeout: float | None = None,
        cancellation_token: CancellationToken | None = None,
        binary: bool = False,
    ) -> ProcessResult:
        """Run an external process with argument list safely."""
        if cancellation_token and cancellation_token.is_cancelled:
            return ProcessResult(
                exit_code=-1,
                stdout="",
                stderr="Process execution cancelled before start.",
                stdout_bytes=b"",
            )

        cmd = [str(executable), *args]
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

        process: subprocess.Popen[Any]
        try:
            if binary:
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=False,
                    cwd=str(cwd) if cwd is not None else None,
                    creationflags=creationflags,
                )
            else:
                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    cwd=str(cwd) if cwd is not None else None,
                    creationflags=creationflags,
                )
        except OSError as e:
            return ProcessResult(
                exit_code=-1,
                stdout="",
                stderr=f"Failed to start process '{cmd[0]}': {e}",
                stdout_bytes=b"",
            )

        with self._lock:
            self._active_processes.add(process)

        if cancellation_token:

            def _kill_on_cancel() -> None:
                self._terminate_process(process)

            cancellation_token.add_callback(_kill_on_cancel)

        try:
            raw_stdout, raw_stderr = process.communicate(timeout=timeout)
            if cancellation_token and cancellation_token.is_cancelled:
                if binary:
                    return ProcessResult(
                        exit_code=-1,
                        stdout="",
                        stderr="Process terminated due to cancellation.",
                        stdout_bytes=raw_stdout if isinstance(raw_stdout, bytes) else b"",
                    )
                cancel_err = (
                    raw_stderr.decode("utf-8", errors="replace")
                    if isinstance(raw_stderr, bytes)
                    else str(raw_stderr or "")
                )
                return ProcessResult(
                    exit_code=-1,
                    stdout=str(raw_stdout or ""),
                    stderr=f"Process terminated due to cancellation. {cancel_err}".strip(),
                )

            if binary:
                stdout_b = raw_stdout if isinstance(raw_stdout, bytes) else b""
                stderr_str = (
                    raw_stderr.decode("utf-8", errors="replace")
                    if isinstance(raw_stderr, bytes)
                    else str(raw_stderr or "")
                )
                return ProcessResult(
                    exit_code=process.returncode,
                    stdout="",
                    stderr=stderr_str,
                    stdout_bytes=stdout_b,
                )

            return ProcessResult(
                exit_code=process.returncode,
                stdout=str(raw_stdout or ""),
                stderr=str(raw_stderr or ""),
            )
        except subprocess.TimeoutExpired:
            self._terminate_process(process)
            t_stdout, t_stderr = process.communicate()
            t_stderr_str = (
                t_stderr.decode("utf-8", errors="replace")
                if isinstance(t_stderr, bytes)
                else str(t_stderr or "")
            )
            if binary:
                return ProcessResult(
                    exit_code=-1,
                    stdout="",
                    stderr=f"Process timed out after {timeout} seconds. {t_stderr_str}".strip(),
                    stdout_bytes=t_stdout if isinstance(t_stdout, bytes) else b"",
                )
            return ProcessResult(
                exit_code=-1,
                stdout=str(t_stdout or ""),
                stderr=f"Process timed out after {timeout} seconds. {t_stderr_str}".strip(),
            )
        finally:
            with self._lock:
                self._active_processes.discard(process)

    def stream(
        self,
        executable: str | Path,
        args: list[str],
        cwd: Path | None = None,
        cancellation_token: CancellationToken | None = None,
    ) -> Iterator[str]:
        """Run process and yield stdout lines incrementally."""
        if cancellation_token and cancellation_token.is_cancelled:
            return

        cmd = [str(executable), *args]
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

        process: subprocess.Popen[Any]
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                cwd=str(cwd) if cwd is not None else None,
                creationflags=creationflags,
            )
        except OSError:
            return

        with self._lock:
            self._active_processes.add(process)

        if cancellation_token:

            def _kill_on_cancel() -> None:
                self._terminate_process(process)

            cancellation_token.add_callback(_kill_on_cancel)

        try:
            if process.stdout:
                for line in iter(process.stdout.readline, ""):
                    if cancellation_token and cancellation_token.is_cancelled:
                        break
                    yield line
        finally:
            try:
                self._terminate_process(process, timeout=1.0)
            finally:
                with self._lock:
                    self._active_processes.discard(process)
