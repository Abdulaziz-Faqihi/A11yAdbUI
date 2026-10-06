"""Asynchronous update downloader with progress reporting and SHA-256 verification."""

import hashlib
import logging
import os
import tempfile
import urllib.request

from PySide6.QtCore import QThread, Signal

from a11yadbui.localization import _

logger = logging.getLogger(__name__)


class UpdateDownloader(QThread):
    """Downloads update binary payload asynchronously, verifying file integrity."""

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
        self.expected_hash = expected_hash.strip().lower()

        filename = download_url.split("/")[-1].split("?")[0]
        if not filename:
            filename = f"A11yAdbUI_v{target_version}.exe"
        self.download_path = os.path.join(tempfile.gettempdir(), f"a11yadbui_update_{filename}")
        self._is_cancelled = False

    def cancel(self) -> None:
        """Request download cancellation."""
        self._is_cancelled = True

    def run(self) -> None:
        try:
            logger.info(
                "Starting update download from: %s -> %s", self.download_url, self.download_path
            )
            req = urllib.request.Request(
                self.download_url,
                headers={"User-Agent": "A11yAdbUI-Desktop"},
            )

            sha256 = hashlib.sha256()

            with urllib.request.urlopen(req, timeout=15) as resp:
                total_size = int(resp.headers.get("content-length", 0))
                downloaded_size = 0
                chunk_size = 16384

                with open(self.download_path, "wb") as f:
                    while True:
                        if self._is_cancelled:
                            break

                        chunk = resp.read(chunk_size)
                        if not chunk:
                            break

                        f.write(chunk)
                        sha256.update(chunk)
                        downloaded_size += len(chunk)

                        if total_size > 0:
                            progress = int((downloaded_size / total_size) * 100)
                            self.progress_updated.emit(progress)

            if self._is_cancelled:
                logger.info("Update download was cancelled by user.")
                try:
                    if os.path.isfile(self.download_path):
                        os.remove(self.download_path)
                except OSError:
                    pass
                return

            # Integrity verification
            if self.expected_hash:
                actual_hash = sha256.hexdigest().lower()
                clean_expected = self.expected_hash.replace("sha256:", "").strip()
                if clean_expected and actual_hash != clean_expected:
                    logger.error(
                        "Update SHA-256 mismatch! Expected: %s, Got: %s",
                        clean_expected,
                        actual_hash,
                    )
                    try:
                        os.remove(self.download_path)
                    except OSError:
                        pass
                    self.error_occurred.emit(
                        _(
                            "Downloaded update failed security integrity check (SHA-256 mismatch). "
                            "Download cancelled."
                        )
                    )
                    return

            logger.info("Download completed and verified: %s", self.download_path)
            self.download_complete.emit(self.download_path)

        except Exception as e:
            logger.warning("Update download failed: %s", e)
            self.error_occurred.emit(_("Failed to download update: {error}").format(error=str(e)))
