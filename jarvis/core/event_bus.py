from typing import Callable, Dict, List

class EventBus:
    _subscribers: Dict[str, List[Callable]] = {}

    @classmethod
    def subscribe(cls, event_type: str, callback: Callable):
        if event_type not in cls._subscribers:
            cls._subscribers[event_type] = []
        cls._subscribers[event_type].append(callback)

    @classmethod
    def publish(cls, event_type: str, data: dict = None):
        if event_type in cls._subscribers:
            for callback in cls._subscribers[event_type]:
                callback(data or {})
