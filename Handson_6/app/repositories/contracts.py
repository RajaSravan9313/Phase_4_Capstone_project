from typing import Protocol
from uuid import UUID

from app.models import Device, DeviceCreate


class DeviceRepository(Protocol):
    def add_device(self, device: Device | DeviceCreate) -> Device: ...

    def list_devices(
        self,
        status: str | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Device]: ...

    def get_device(self, device_id: UUID) -> Device | None: ...

    def update_status(self, device_id: UUID, status: str) -> Device | None: ...

    def update_device(self, device_id: UUID, changes: dict[str, object]) -> Device | None: ...

    def delete_device(self, device_id: UUID) -> Device | None: ...

    def save_alert(self, alert: object) -> object: ...

    def list_alerts(self) -> list[object]: ...