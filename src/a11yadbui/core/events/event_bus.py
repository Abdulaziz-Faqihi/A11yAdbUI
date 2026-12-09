"""Central Event Bus for application-wide decoupled communication."""

import logging
import threading
from collections import defaultdict
from collections.abc import Callable
from typing import Any, TypeVar

from a11yadbui.core.events.event import Event

logger = logging.getLogger(__name__)

E = TypeVar("E", bound=Event)
EventHandler = Callable[[E], None]


class EventBus:
    """In-memory event bus with type-based routing and zero framework dependencies.

    Handlers run synchronously on the publishing thread, which is often a background
    worker. Presentation code must therefore marshal widget updates to the Qt main
    thread (e.g. via a Signal). Subscription bookkeeping is guarded by a lock so that
    publishing and (un)subscribing from different threads is safe.
    """

    def __init__(self) -> None:
        self._subscribers: dict[type[Event], list[Callable[[Any], None]]] = defaultdict(list)
        self._lock = threading.RLock()

    def subscribe(self, event_type: type[E], handler: EventHandler[E]) -> None:
        """Subscribe a handler to a specific event type."""
        with self._lock:
            handlers = self._subscribers[event_type]
            if handler not in handlers:
                handlers.append(handler)  # type: ignore[arg-type]

    def unsubscribe(self, event_type: type[E], handler: EventHandler[E]) -> None:
        """Unsubscribe a previously registered handler."""
        with self._lock:
            handlers = self._subscribers.get(event_type)
            if handlers and handler in handlers:
                handlers.remove(handler)  # type: ignore[arg-type]

    def publish(self, event: Event) -> None:
        """Publish an event to all subscribers matching its type or supertypes."""
        event_cls = type(event)
        logger.debug("EventBus publishing: %s", event_cls.__name__)
        # Snapshot matching handlers under the lock, then call them without holding it
        # so handlers may (un)subscribe or publish re-entrantly.
        with self._lock:
            matching = [
                handler
                for registered_type, handlers in self._subscribers.items()
                if issubclass(event_cls, registered_type)
                for handler in handlers
            ]
        for handler in matching:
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
