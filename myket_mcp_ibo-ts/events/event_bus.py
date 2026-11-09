"""
Myket MCP Event Bus
===================
Publishes and subscribes to events across tools, agents, and external orchestrators.
"""
from typing import Callable, Dict, List, Any
import logging

logger = logging.getLogger("MyketEventBus")


class EventBus:
    def __init__(self):
        self._subscribers: Dict[str, List[Callable[[Dict[str, Any]], None]]] = {}

    def subscribe(self, event_type: str, handler: Callable[[Dict[str, Any]], None]) -> None:
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)

    def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        logger.info(f"Publishing event: {event_type}")
        handlers = self._subscribers.get(event_type, [])
        for handler in handlers:
            try:
                handler(data)
            except Exception as e:
                logger.error(f"Error handling event {event_type}: {e}")


global_event_bus = EventBus()

