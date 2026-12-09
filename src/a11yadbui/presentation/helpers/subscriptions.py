"""Track EventBus subscriptions made by a view so they can be removed on teardown."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from a11yadbui.core.events.event import Event
from a11yadbui.core.events.event_bus import EventBus


class EventSubscriptions:
    """Records subscriptions on an optional EventBus and removes them all at once."""

    def __init__(self, event_bus: EventBus | None) -> None:
        self._event_bus = event_bus
        self._handlers: list[tuple[type[Event], Callable[[Any], None]]] = []

    def subscribe(self, event_type: type[Event], handler: Callable[[Any], None]) -> None:
        """Subscribe ``handler`` and remember it for ``unsubscribe_all``."""
        if self._event_bus is None:
            return
        self._event_bus.subscribe(event_type, handler)
        self._handlers.append((event_type, handler))

    def unsubscribe_all(self) -> None:
        """Remove every subscription registered through this object."""
        if self._event_bus is not None:
            for event_type, handler in self._handlers:
                self._event_bus.unsubscribe(event_type, handler)
        self._handlers.clear()
