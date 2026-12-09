"""Launches update installer and terminates current application instance."""

import logging
import os
import subprocess
import sys

from PySide6.QtWidgets import QApplication

logger = logging.getLogger(__name__)

# The installer wizard stays visible so the user sees exactly what is being
# installed (and Windows shows the publisher/UAC prompt). Only the options that
# close and restart the running application are passed.
INSTALLER_ARGUMENTS = ("/CLOSEAPPLICATIONS", "/RESTARTAPPLICATIONS")


def build_installer_command(file_path: str) -> list[str]:
    """Return the argument list used to start a downloaded Windows installer."""
    return [file_path, *INSTALLER_ARGUMENTS]


def launch_update_file(file_path: str) -> bool:
    """Launch the downloaded update.

    Installers (.exe) replace the running application, so the application quits
    after a successful launch. For archives the containing folder is revealed and
    the application keeps running, because the user still has to extract them.

    Returns:
        True if the installer/file manager was started, False otherwise. On failure
        the application keeps running so the user is not left without it.
    """
    logger.info("Executing update package: %s", file_path)

    try:
        if file_path.lower().endswith(".exe"):
            subprocess.Popen(build_installer_command(file_path))
            logger.info("Installer launched.")
        else:
            # Archives (ZIP / TAR / DMG / DEB) - reveal in file manager
            folder = os.path.dirname(file_path)
            if sys.platform == "win32":
                os.startfile(folder)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
    except Exception as e:
        logger.error("Failed to execute update installer: %s", e, exc_info=True)
        return False

    if file_path.lower().endswith(".exe"):
        qapp = QApplication.instance()
        if qapp is not None:
            qapp.quit()
    return True
