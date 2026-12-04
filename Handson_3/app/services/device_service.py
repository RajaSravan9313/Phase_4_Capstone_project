from uuid import UUID

from app.events import create_offline_alert
from app.models import Device, DeviceSummary, DeviceUpdate
from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, device: Device) -> Device:
        if self._repository.get_device(device.id) is not None:
            raise DeviceAlreadyExistsError(f"Device {device.id} already exists")
        return self._repository.add_device(device)

    def list(self) -> list[Device]:
        return self._repository.list_devices()

    def get_device_summary(self) -> DeviceSummary:
        devices = self._repository.list_devices()
        status_counts: dict[str, int] = {}
        for device in devices:
            status_counts[device.status] = status_counts.get(device.status, 0) + 1

        device_types = {device.device_type for device in devices}
        return DeviceSummary(
            total_devices=len(devices),
            online_count=status_counts.get("online", 0),
            offline_count=status_counts.get("offline", 0),
            device_types=sorted(device_types),
        )

    def get(self, device_id: UUID) -> Device:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        return device

    def update_status(self, device_id: UUID, status: str) -> Device:
        current_device = self.get(device_id)
        updated_device = self._repository.update_status(device_id, status)
        if updated_device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")

        self._create_offline_alert_on_transition(current_device, updated_device)
        return updated_device

    def update_device(self, device_id: UUID, changes: DeviceUpdate) -> Device:
        current_device = self.get(device_id)
        updates = changes.model_dump(exclude_unset=True)
        if not updates:
            raise ValueError("At least one device field must be provided")

        updated_device = self._repository.update_device(device_id, updates)
        if updated_device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")

        self._create_offline_alert_on_transition(current_device, updated_device)
        return updated_device

    def delete_device(self, device_id: UUID) -> Device | None:
        deleted_device = self._repository.delete_device(device_id)
        if deleted_device is None:
            raise DeviceNotFoundError(f"Device {device_id} not found")
        return deleted_device

    def _create_offline_alert_on_transition(self, before: Device, after: Device) -> None:
        if before.status == "online" and after.status == "offline":
            create_offline_alert(self._repository, after.id)