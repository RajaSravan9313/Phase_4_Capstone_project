from datetime import datetime, timezone
from typing import cast
from uuid import UUID, uuid4

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.events import DeviceEvent
from app.models import Device, DeviceCreate
from app.repositories.contracts import DeviceRepository


class SQLAlchemyDeviceRepository(DeviceRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_device(self, device: Device | DeviceCreate) -> Device:
        if isinstance(device, Device):
            device_id = device.id
            name = device.name
            device_type = device.device_type
            status = device.status
            ip_address = device.ip_address
        else:
            device_id = uuid4()
            name = device.name
            device_type = device.device_type
            status = device.status
            ip_address = device.ip_address

        row = DeviceRow(
            device_id=str(device_id),
            name=name,
            device_type=device_type,
            ip_address=ip_address,
            status=status,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_device(row)

    def list_devices(
        self,
        status: str | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Device]:
        statement = select(DeviceRow)
        if status is not None:
            statement = statement.where(DeviceRow.status == status)
        if device_type is not None:
            statement = statement.where(DeviceRow.device_type == device_type)
        if search:
            pattern = f"%{search}%"
            statement = statement.where(
                or_(
                    DeviceRow.name.ilike(pattern),
                    DeviceRow.device_type.ilike(pattern),
                    DeviceRow.ip_address.ilike(pattern),
                )
            )
        statement = statement.order_by(DeviceRow.device_id)
        if offset:
            statement = statement.offset(offset)
        if limit is not None:
            statement = statement.limit(limit)
        rows = self._session.scalars(statement).all()
        return [self._to_device(row) for row in rows]

    def get_device(self, device_id: UUID) -> Device | None:
        row = self._session.get(DeviceRow, str(device_id))
        return self._to_device(row) if row is not None else None

    def update_status(self, device_id: UUID, status: str) -> Device | None:
        return self.update_device(device_id, {"status": status})

    def update_device(self, device_id: UUID, changes: dict[str, object]) -> Device | None:
        row = self._session.get(DeviceRow, str(device_id))
        if row is None:
            return None

        updated_device = Device.model_validate({**self._to_device(row).model_dump(), **changes})
        row.name = updated_device.name
        row.device_type = updated_device.device_type
        row.status = updated_device.status
        row.ip_address = updated_device.ip_address
        self._session.flush()
        return updated_device

    def delete_device(self, device_id: UUID) -> Device | None:
        row = self._session.get(DeviceRow, str(device_id))
        if row is None:
            return None

        device = self._to_device(row)
        self._session.delete(row)
        self._session.flush()
        return device

    def save_alert(self, alert: object) -> object:
        if not isinstance(alert, DeviceEvent):
            raise TypeError("alert must be a DeviceEvent")
        event = cast(DeviceEvent, alert)
        row = AlertRow(
            device_id=str(event.device_id),
            message=event.event_type,
            timestamp=event.occurred_at,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_event(row)

    def list_alerts(self) -> list[object]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        return [self._to_event(row) for row in rows]

    @staticmethod
    def _to_device(row: DeviceRow) -> Device:
        return Device(
            id=UUID(row.device_id),
            name=row.name,
            device_type=row.device_type,
            status=row.status,
            ip_address=row.ip_address,
        )

    @staticmethod
    def _to_event(row: AlertRow) -> DeviceEvent:
        occurred_at = row.timestamp
        if occurred_at.tzinfo is None:
            occurred_at = occurred_at.replace(tzinfo=timezone.utc)
        return DeviceEvent(
            event_type=row.message,
            device_id=UUID(row.device_id),
            occurred_at=occurred_at,
        )