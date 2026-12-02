import asyncio
from uuid import UUID, uuid4

import pytest

import app.events as events_module
import app.services.device_service as device_service_module
from app.events import DeviceEvent
from app.models import Device
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.probe import simulate_device_probe
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def service_context(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[InMemoryDeviceRepository, DeviceService]:
    repository = InMemoryDeviceRepository()
    service = DeviceService(repository)

    def record_alert(repository: InMemoryDeviceRepository, device_id: UUID) -> None:
        repository.save_alert({"device_id": str(device_id)})

    monkeypatch.setattr(device_service_module, "create_offline_alert", record_alert)
    return repository, service


def make_device(
    status: str = "online",
    device_id: UUID | None = None,
    device_type: str = "temperature_sensor",
) -> Device:
    return Device(
        id=device_id or uuid4(),
        name="Temperature Sensor 01",
        device_type=device_type,
        status=status,
    )


def test_register_device(service_context: tuple[InMemoryDeviceRepository, DeviceService]) -> None:
    repository, service = service_context
    device = make_device()

    registered_device = service.register(device)

    assert registered_device == device
    assert service.list() == [device]
    assert service.get(device.id) == device
    assert repository.get_device(device.id) == device


def test_register_duplicate_id_raises_device_already_exists(
    service_context: tuple[InMemoryDeviceRepository, DeviceService],
) -> None:
    _, service = service_context
    device = make_device()
    service.register(device)

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device(device_id=device.id))


def test_missing_device_raises_device_not_found(
    service_context: tuple[InMemoryDeviceRepository, DeviceService],
) -> None:
    _, service = service_context
    missing_id = uuid4()

    with pytest.raises(DeviceNotFoundError):
        service.get(missing_id)
    with pytest.raises(DeviceNotFoundError):
        service.update_status(missing_id, "offline")


def test_initial_offline_registration_does_not_create_alert(
    service_context: tuple[InMemoryDeviceRepository, DeviceService],
) -> None:
    repository, service = service_context

    service.register(make_device(status="offline"))

    assert repository.list_alerts() == []


def test_online_to_offline_transition_creates_one_alert(
    service_context: tuple[InMemoryDeviceRepository, DeviceService],
) -> None:
    repository, service = service_context
    device = service.register(make_device(status="online"))

    updated_device = service.update_status(device.id, "offline")

    assert updated_device.status == "offline"
    assert repository.list_alerts() == [{"device_id": str(device.id)}]


def test_repeated_offline_update_keeps_one_alert(
    service_context: tuple[InMemoryDeviceRepository, DeviceService],
) -> None:
    repository, service = service_context
    device = service.register(make_device(status="online"))

    service.update_status(device.id, "offline")
    service.update_status(device.id, "offline")

    assert repository.list_alerts() == [{"device_id": str(device.id)}]


def test_real_alert_hook_saves_exactly_one_alert_after_repeated_offline_updates(
    service_context: tuple[InMemoryDeviceRepository, DeviceService],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository, service = service_context
    monkeypatch.setattr(device_service_module, "create_offline_alert", events_module.create_offline_alert)
    device = service.register(make_device(status="online"))

    service.update_status(device.id, "offline")
    service.update_status(device.id, "offline")

    alerts = repository.list_alerts()
    assert len(alerts) == 1
    assert isinstance(alerts[0], DeviceEvent)
    assert alerts[0].event_type == "device.offline"
    assert alerts[0].device_id == device.id


def test_empty_device_summary(service_context: tuple[InMemoryDeviceRepository, DeviceService]) -> None:
    _, service = service_context

    summary = service.get_device_summary()

    assert summary.model_dump() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_populated_device_summary_counts_and_sorts_unique_types(
    service_context: tuple[InMemoryDeviceRepository, DeviceService],
) -> None:
    _, service = service_context
    service.register(make_device(device_type="switch"))
    service.register(make_device(status="offline", device_type="router"))
    service.register(make_device(device_type="router"))

    summary = service.get_device_summary()

    assert summary.model_dump() == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }


def test_simulated_device_probe_returns_deterministic_result() -> None:
    result = asyncio.run(simulate_device_probe("RTR-101"))

    assert result == {"device_id": "RTR-101", "reachable": True, "simulated": True}