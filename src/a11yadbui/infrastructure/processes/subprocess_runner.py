"""Subprocess-based implementation of ProcessRunner."""

import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from a11yadbui.core.interfaces.adb import ProcessResult, ProcessRunner
from a11yadbui.core.operations.cancellation import CancellationToken


class SubprocessProcessRunner(ProcessRunner):
    """Executes external processes using Python's subprocess module.

    Ensures no shell=True is used, suppresses console popups on Windows,
    and supports timeouts and cooperative cancellation with process termination.
    """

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

        if cancellation_token:

            def _kill_on_cancel() -> None:
                try:
                    process.kill()
                except Exception:
                    pass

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
            process.kill()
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

        if cancellation_token:

            def _kill_on_cancel() -> None:
                try:
                    process.kill()
                except Exception:
                    pass

            cancellation_token.add_callback(_kill_on_cancel)

        try:
            if process.stdout:
                for line in iter(process.stdout.readline, ""):
                    if cancellation_token and cancellation_token.is_cancelled:
                        break
                    yield line
        finally:
            try:
                process.kill()
            except Exception:
                pass
            try:
                process.wait(timeout=1.0)
            except Exception:
                pass
