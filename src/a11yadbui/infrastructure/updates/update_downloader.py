"""Asynchronous update downloader with progress reporting and SHA-256 verification."""

import hashlib
import logging
import os
import shutil
import tempfile
import urllib.request
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from a11yadbui.infrastructure.updates.update_security import (
    is_allowed_download_url,
    normalize_sha256,
    safe_download_filename,
)
from a11yadbui.localization import _

logger = logging.getLogger(__name__)

# Progress value emitted when the server does not report the payload size.
PROGRESS_UNKNOWN = -1


class UpdateDownloader(QThread):
    """Downloads update binary payload asynchronously, verifying file integrity.

    Security properties:
    * only HTTPS URLs on allowed GitHub release hosts are accepted (also after redirects);
    * a valid SHA-256 digest is mandatory; the file is discarded on mismatch;
    * the payload is written into a fresh private temporary directory with a
      sanitized file name, so a manifest cannot choose the destination path;
    * partially downloaded or rejected files are always removed.
    """

    progress_updated = Signal(int)
    download_complete = Signal(str)
    error_occurred = Signal(str)

    def __init__(
        self,
        download_url: str,
        target_version: str,
        expected_hash: str = "",
    ) -> None:
        super().__init__()
        self.download_url = download_url
        self.target_version = target_version
        self.expected_hash = normalize_sha256(expected_hash)
        self._file_name = safe_download_filename(download_url, target_version)
        self._download_dir: Path | None = None
        self.download_path: str = ""
        self._is_cancelled = False

    @property
    def is_cancelled(self) -> bool:
        """Return whether cancellation was requested."""
        return self._is_cancelled

    def cancel(self) -> None:
        """Request download cancellation."""
        self._is_cancelled = True

    def _cleanup(self) -> None:
        """Remove the private download directory and anything inside it."""
        if self._download_dir is not None:
            shutil.rmtree(self._download_dir, ignore_errors=True)
            self._download_dir = None

    def run(self) -> None:
        if not is_allowed_download_url(self.download_url):
            logger.error("Refusing update download from untrusted URL: %s", self.download_url)
            self.error_occurred.emit(
                _("The update download address is not trusted. Download cancelled.")
            )
            return
        if self.expected_hash is None:
            logger.error("Refusing update download without a valid SHA-256 digest.")
            self.error_occurred.emit(
                _("The update has no valid integrity checksum. Download cancelled.")
            )
            return

        completed = False
        try:
            # mkdtemp creates a directory readable only by the current user.
            self._download_dir = Path(tempfile.mkdtemp(prefix="a11yadbui_update_"))
            target = self._download_dir / self._file_name
            self.download_path = str(target)
            logger.info("Starting update download from: %s -> %s", self.download_url, target)

            req = urllib.request.Request(
                self.download_url,
                headers={"User-Agent": "A11yAdbUI-Desktop"},
            )
            sha256 = hashlib.sha256()

            with urllib.request.urlopen(req, timeout=15) as resp:
                final_url = resp.geturl()
                if not is_allowed_download_url(final_url):
                    raise ValueError(f"Download redirected to untrusted URL: {final_url}")

                total_size = int(resp.headers.get("content-length", 0) or 0)
                if total_size <= 0:
                    self.progress_updated.emit(PROGRESS_UNKNOWN)
                downloaded_size = 0
                chunk_size = 16384

                # "xb" fails if the file already exists instead of following a planted link.
                with open(target, "xb") as f:
                    while not self._is_cancelled:
                        chunk = resp.read(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        sha256.update(chunk)
                        downloaded_size += len(chunk)
                        if total_size > 0:
                            self.progress_updated.emit(
                                min(100, int((downloaded_size / total_size) * 100))
                            )
                    f.flush()
                    os.fsync(f.fileno())

            if self._is_cancelled:
                logger.info("Update download was cancelled by user.")
                return

            actual_hash = sha256.hexdigest().lower()
            if actual_hash != self.expected_hash:
                logger.error(
                    "Update SHA-256 mismatch! Expected: %s, Got: %s",
                    self.expected_hash,
                    actual_hash,
                )
                self.error_occurred.emit(
                    _(
                        "Downloaded update failed security integrity check (SHA-256 mismatch). "
                        "Download cancelled."
                    )
                )
                return

            completed = True
            logger.info("Download completed and verified: %s", target)
            self.download_complete.emit(str(target))

        except Exception as e:
            logger.warning("Update download failed: %s", e)
            if not self._is_cancelled:
                self.error_occurred.emit(
                    _("Failed to download update: {error}").format(error=str(e))
                )
        finally:
            if not completed:
                self._cleanup()
