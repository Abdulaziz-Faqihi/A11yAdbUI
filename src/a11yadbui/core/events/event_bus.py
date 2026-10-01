"""Central Event Bus for application-wide decoupled communication."""

import logging
from collections import defaultdict
from collections.abc import Callable
from typing import Any, TypeVar

from a11yadbui.core.events.event import Event

logger = logging.getLogger(__name__)

E = TypeVar("E", bound=Event)
EventHandler = Callable[[E], None]


class EventBus:
    """In-memory event bus with type-based routing and zero framework dependencies."""

    def __init__(self) -> None:
        self._subscribers: dict[type[Event], list[Callable[[Any], None]]] = defaultdict(list)

    def subscribe(self, event_type: type[E], handler: EventHandler[E]) -> None:
        """Subscribe a handler to a specific event type."""
        handlers = self._subscribers[event_type]
        if handler not in handlers:
            handlers.append(handler)  # type: ignore[arg-type]

    def unsubscribe(self, event_type: type[E], handler: EventHandler[E]) -> None:
        """Unsubscribe a previously registered handler."""
        if event_type in self._subscribers:
            handlers = self._subscribers[event_type]
            if handler in handlers:
                handlers.remove(handler)  # type: ignore[arg-type]

    def publish(self, event: Event) -> None:
        """Publish an event to all subscribers matching its type or supertypes."""
        event_cls = type(event)
        logger.debug("EventBus publishing: %s", event_cls.__name__)
        # Notify subscribers of exact type and base types
        for registered_type, handlers in list(self._subscribers.items()):
            if issubclass(event_cls, registered_type):
                for handler in list(handlers):
                    try:
                        handler(event)
                    except Exception as e:
                        logger.error(
                            "Unhandled exception in EventBus handler '%s' for event '%s': %s",
                            getattr(handler, "__qualname__", str(handler)),
                            event_cls.__name__,
                            e,
                            exc_info=True,
                        )
