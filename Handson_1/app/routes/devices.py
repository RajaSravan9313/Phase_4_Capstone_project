from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, status

from app.events import DeviceEvent
from app.models import Device, DeviceCreate, DeviceStatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError, DeviceService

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
    try:
        return device_service.register(registered_device)
    except DeviceAlreadyExistsError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.get(
    "/{device_id}",
    response_model=Device,
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
def get_device(device_id: UUID) -> Device:
    try:
        return device_service.get(device_id)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@router.patch(
    "/{device_id}/status",
    response_model=Device,
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
def update_device_status(device_id: UUID, update: DeviceStatusUpdate) -> Device:
    try:
        return device_service.update_status(device_id, update.status)
    except DeviceNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error


@alerts_router.get("/alerts", response_model=list[DeviceEvent], tags=["alerts"])
def list_alerts() -> list[DeviceEvent]:
    return repository.list_alerts()