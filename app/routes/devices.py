from uuid import UUID, uuid4

from fastapi import APIRouter, status

from app.events import DeviceEvent
from app.models import Device, DeviceCreate, DeviceProbeResult, DeviceStatusUpdate, DeviceSummary
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])
alerts_router = APIRouter()
repository = InMemoryDeviceRepository()
device_service = DeviceService(repository)


@router.get("", response_model=list[Device])
def list_devices() -> list[Device]:
    return device_service.list()


@router.post(
    "",
    response_model=Device,
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_409_CONFLICT: {"description": "Device ID already exists"}},
)
def create_device(device: DeviceCreate) -> Device:
    registered_device = Device(id=uuid4(), **device.model_dump())
    return device_service.register(registered_device)


@router.get("/summary", response_model=DeviceSummary)
def get_device_summary() -> DeviceSummary:
    return device_service.get_device_summary()


@router.get("/{device_id}/probe", response_model=DeviceProbeResult)
async def probe_device(device_id: UUID) -> DeviceProbeResult:
    device = device_service.get(device_id)
    return await simulate_device_probe(str(device.id))


@router.get(
    "/{device_id}",
    response_model=Device,
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
def get_device(device_id: UUID) -> Device:
    return device_service.get(device_id)


@router.patch(
    "/{device_id}/status",
    response_model=Device,
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
def update_device_status(device_id: UUID, update: DeviceStatusUpdate) -> Device:
    return device_service.update_status(device_id, update.status)


@alerts_router.get("/alerts", response_model=list[DeviceEvent], tags=["alerts"])
def list_alerts() -> list[DeviceEvent]:
    return repository.list_alerts()