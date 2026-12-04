from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import UUID

if TYPE_CHECKING:
    from app.repositories.device_repository import InMemoryDeviceRepository


@dataclass(frozen=True)
class DeviceEvent:
    event_type: str
    device_id: UUID
    occurred_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class EventBus:
    def __init__(self) -> None:
        self._subscribers: list[Callable[[DeviceEvent], None]] = []

    def subscribe(self, subscriber: Callable[[DeviceEvent], None]) -> None:
        self._subscribers.append(subscriber)

    def publish(self, event: DeviceEvent) -> None:
        for subscriber in self._subscribers:
            subscriber(event)


def create_offline_alert(repository: InMemoryDeviceRepository, device_id: UUID) -> None:
    repository.save_alert(DeviceEvent("device.offline", device_id))