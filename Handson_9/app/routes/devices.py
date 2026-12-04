from uuid import UUID, uuid4
from collections.abc import Generator
from ipaddress import ip_address

from fastapi import APIRouter, Depends, HTTPException, Query, status
import structlog
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.auth import require_admin
from app.events import DeviceEvent
from app.models import Device, DeviceCreate, DeviceProbeResult, DeviceStatusUpdate, DeviceSummary
from app.repositories.contracts import DeviceRepository
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter(prefix="/devices", tags=["devices"])
alerts_router = APIRouter()
logger = structlog.get_logger("netpulse.device.routes")
DEFAULT_PAGE_SIZE = 20


def get_device_service(
    session: Session = Depends(get_session, scope="function"),
) -> Generator[DeviceService, None, None]:
    yield DeviceService(SQLAlchemyDeviceRepository(session))


def get_device_repository(
    session: Session = Depends(get_session, scope="function"),
) -> Generator[DeviceRepository, None, None]:
    yield SQLAlchemyDeviceRepository(session)


@router.get("", response_model=list[Device])
def list_devices(
    status: str | None = None,
    device_type: str | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int | None = Query(default=None, ge=0),
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> list[Device]:
    effective_limit = limit
    if effective_limit is None and offset is not None:
        effective_limit = DEFAULT_PAGE_SIZE
    return device_service.list(
        status=status,
        device_type=device_type,
        search=search,
        limit=effective_limit,
        offset=offset or 0,
    )


@router.post(
    "",
    response_model=Device,
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_409_CONFLICT: {"description": "Device ID already exists"}},
    dependencies=[Depends(require_admin)],
)
def create_device(
    device: DeviceCreate,
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> Device:
    if device.status not in {"online", "offline"}:
        raise HTTPException(status_code=422, detail="Status must be online or offline")
    if device.ip_address is not None:
        try:
            ip_address(device.ip_address)
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid IP address") from None
    registered_device = Device(id=uuid4(), **device.model_dump())
    logger.info("device_registration_requested", device_id=str(registered_device.id))
    return device_service.register(registered_device)


@router.get("/summary", response_model=DeviceSummary)
def get_device_summary(
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceSummary:
    return device_service.get_device_summary()


@router.get("/{device_id}/probe", response_model=DeviceProbeResult)
async def probe_device(
    device_id: UUID,
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> DeviceProbeResult:
    device = device_service.get(device_id)
    return await simulate_device_probe(str(device.id))


@router.get(
    "/{device_id}",
    response_model=Device,
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
)
def get_device(
    device_id: UUID,
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> Device:
    return device_service.get(device_id)


@router.patch(
    "/{device_id}/status",
    response_model=Device,
    responses={status.HTTP_404_NOT_FOUND: {"description": "Device not found"}},
    dependencies=[Depends(require_admin)],
)
def update_device_status(
    device_id: UUID,
    update: DeviceStatusUpdate,
    device_service: DeviceService = Depends(get_device_service, scope="function"),
) -> Device:
    if update.status not in {"online", "offline"}:
        raise HTTPException(status_code=422, detail="Status must be online or offline")
    return device_service.update_status(device_id, update.status)


@alerts_router.get("/alerts", response_model=list[DeviceEvent], tags=["alerts"])
def list_alerts(
    repository: DeviceRepository = Depends(get_device_repository, scope="function"),
) -> list[DeviceEvent]:
    return repository.list_alerts()