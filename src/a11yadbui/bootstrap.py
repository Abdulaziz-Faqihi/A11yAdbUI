"""Application bootstrap and composition root."""

import sys
from dataclasses import dataclass
from typing import Sequence

from PySide6.QtWidgets import QApplication

from a11yadbui.core.events.event_bus import EventBus
from a11yadbui.core.state.application_state import ApplicationState
from a11yadbui.presentation.windows.main_window import MainWindow


@dataclass
class AppContext:
    """Holds references to the application core infrastructure and UI."""

    state: ApplicationState
    event_bus: EventBus
    main_window: MainWindow
    qapp: QApplication


def create_app(args: Sequence[str] | None = None) -> AppContext:
    """Create and assemble the application components (Composition Root)."""
    # 1. Initialize Core
    state = ApplicationState()
    event_bus = EventBus()

    # 2. Initialize Qt Application
    app = QApplication.instance()
    if app is None:
        qapp = QApplication(list(args) if args is not None else sys.argv)
    elif isinstance(app, QApplication):
        qapp = app
    else:
        raise RuntimeError("Incompatible QCoreApplication instance is already running.")
    qapp.setApplicationName("A11yAdbUI")

    # 3. Initialize Presentation
    main_window = MainWindow()

    return AppContext(
        state=state,
        event_bus=event_bus,
        main_window=main_window,
        qapp=qapp,
    )


def bootstrap(args: Sequence[str] | None = None) -> int:
    """Bootstrap and start the graphical application."""
    context = create_app(args)
    context.main_window.show()
    return int(context.qapp.exec())
