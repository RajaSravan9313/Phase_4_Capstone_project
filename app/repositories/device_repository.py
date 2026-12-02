from copy import deepcopy
from uuid import UUID, uuid4

from app.models import Device, DeviceCreate
from app.repositories.contracts import DeviceRepository


class InMemoryDeviceRepository(DeviceRepository):
    def __init__(self) -> None:
        self._devices: dict[UUID, Device] = {}
        self._alerts: list[object] = []

    def add_device(self, device: Device | DeviceCreate) -> Device:
        if isinstance(device, Device):
            saved_device = device.model_copy(deep=True)
        else:
            saved_device = Device(id=uuid4(), **device.model_dump())

        self._devices[saved_device.id] = deepcopy(saved_device)
        return deepcopy(saved_device)

    def list_devices(self) -> list[Device]:
        return deepcopy(list(self._devices.values()))

    def get_device(self, device_id: UUID) -> Device | None:
        device = self._devices.get(device_id)
        return deepcopy(device) if device is not None else None

    def update_status(self, device_id: UUID, status: str) -> Device | None:
        return self.update_device(device_id, {"status": status})

    def update_device(self, device_id: UUID, changes: dict[str, object]) -> Device | None:
        device = self._devices.get(device_id)
        if device is None:
            return None

        updated_device = Device.model_validate({**device.model_dump(), **changes})
        self._devices[device_id] = deepcopy(updated_device)
        return deepcopy(updated_device)

    def delete_device(self, device_id: UUID) -> Device | None:
        device = self._devices.pop(device_id, None)
        return deepcopy(device) if device is not None else None

    def save_alert(self, alert: object) -> object:
        saved_alert = deepcopy(alert)
        self._alerts.append(saved_alert)
        return deepcopy(saved_alert)

    def list_alerts(self) -> list[object]:
        return deepcopy(self._alerts)