"""Subprocess-based implementation of ProcessRunner."""

import subprocess
import sys
from pathlib import Path

from a11yadbui.core.interfaces.adb import ProcessResult, ProcessRunner


class SubprocessProcessRunner(ProcessRunner):
    """Executes external processes using Python's subprocess module.

    Ensures no shell=True is used, suppresses console popups on Windows,
    and supports timeouts with process termination.
    """

    def run(
        self,
        executable: str | Path,
        args: list[str],
        cwd: Path | None = None,
        timeout: float | None = None,
    ) -> ProcessResult:
        """Run an external process with argument list safely."""
        cmd = [str(executable), *args]
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

        try:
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
            )

        try:
            stdout, stderr = process.communicate(timeout=timeout)
            return ProcessResult(
                exit_code=process.returncode,
                stdout=stdout or "",
                stderr=stderr or "",
            )
        except subprocess.TimeoutExpired:
            process.kill()
            stdout, stderr = process.communicate()
            return ProcessResult(
                exit_code=-1,
                stdout=stdout or "",
                stderr=f"Process timed out after {timeout} seconds. {stderr or ''}".strip(),
            )
