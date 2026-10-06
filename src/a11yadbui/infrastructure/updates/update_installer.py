"""Launches update installer and terminates current application instance."""

import logging
import os
import subprocess
import sys

from PySide6.QtWidgets import QApplication

logger = logging.getLogger(__name__)


def launch_update_file(file_path: str) -> None:
    """Launch the downloaded update installer and request graceful application termination."""
    logger.info("Executing update package: %s", file_path)

    try:
        # Windows Inno Setup installer executable
        if file_path.lower().endswith(".exe"):
            args = [
                file_path,
                "/VERYSILENT",
                "/SUPPRESSMSGBOXES",
                "/CLOSEAPPLICATIONS",
                "/RESTARTAPPLICATIONS",
            ]
            subprocess.Popen(args)
            logger.info("Installer launched with silent arguments.")
        else:
            # Archives (ZIP / TAR / DMG) - reveal in file manager
            folder = os.path.dirname(file_path)
            if sys.platform == "win32":
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])

        # Quit Qt application instance
        qapp = QApplication.instance()
        if qapp is not None:
            qapp.quit()

    except Exception as e:
        logger.error("Failed to execute update installer: %s", e)
