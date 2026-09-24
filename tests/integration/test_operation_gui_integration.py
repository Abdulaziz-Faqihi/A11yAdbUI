"""Integration test proving operation events update MainWindow status bar."""

import os

import pytest
from PySide6.QtWidgets import QApplication

from a11yadbui.application.managers.operation_manager import OperationManager
from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.presentation.windows.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Fixture providing headless QApplication."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        return QApplication(["--platform", "offscreen"])
    assert isinstance(app, QApplication)
    return app


def test_operation_status_bar_integration(qapp: QApplication) -> None:
    """Verify operation lifecycle updates status bar via EventBus and Qt signal bridge."""
    event_bus = EventBus()
    state = ApplicationState()
    manager = OperationManager(event_bus=event_bus, state=state)

    window = MainWindow(operation_manager=manager, event_bus=event_bus)
    assert window.status_bar.currentMessage() == "Ready"

    # 1. Operation started
    op = manager.create_operation(
        type="install_apk", cancellable=True, message="Installing test.apk"
    )
    manager.start_operation(op)
    assert "Installing test.apk" in window.status_bar.currentMessage()

    # 2. Progress update
    manager.update_progress(op.id, progress=45, message="Streaming APK")
    assert "Streaming APK 45%" in window.status_bar.currentMessage()

    # 3. Indeterminate progress update
    manager.update_progress(op.id, progress=None, message="Verifying signature")
    assert "Verifying signature" in window.status_bar.currentMessage()

    # 4. Completed
    manager.complete_operation(op.id)
    assert "Operation completed successfully." in window.status_bar.currentMessage()

    # 5. Failed operation
    op_fail = manager.create_operation(type="uninstall")
    manager.start_operation(op_fail)
    manager.fail_operation(op_fail.id, error="Package not found")
    assert "Operation failed: Package not found" in window.status_bar.currentMessage()

    # 6. Cancelled operation
    op_cancel = manager.create_operation(type="screen_record", cancellable=True)
    manager.start_operation(op_cancel)
    manager.request_cancellation(op_cancel.id)
    manager.cancel_operation(op_cancel.id)
    assert "Operation cancelled." in window.status_bar.currentMessage()
