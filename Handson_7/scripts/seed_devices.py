import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.db.models import DeviceRow
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


DEMO_DEVICES = (
    DeviceCreate(name="Cisco-Core-Router-01", device_type="router", ip_address="192.168.60.11", status="online"),
    DeviceCreate(name="Branch-Router-02", device_type="router", ip_address="192.168.60.12", status="offline"),
    DeviceCreate(name="Office-Router-03", device_type="router", ip_address="192.168.60.13", status="online"),
    DeviceCreate(name="Edge-Router-04", device_type="router", ip_address="192.168.60.14", status="online"),
    DeviceCreate(name="Lab-Router-05", device_type="router", ip_address="192.168.60.15", status="offline"),
    DeviceCreate(name="Cisco-Edge-Switch-01", device_type="switch", ip_address="10.20.60.21", status="online"),
    DeviceCreate(name="Floor-Switch-02", device_type="switch", ip_address="10.20.60.22", status="online"),
    DeviceCreate(name="Branch-Switch-03", device_type="switch", ip_address="10.20.60.23", status="offline"),
    DeviceCreate(name="Lab-Switch-04", device_type="switch", ip_address="10.20.60.24", status="online"),
    DeviceCreate(name="Access-Switch-05", device_type="switch", ip_address="10.20.60.25", status="online"),
    DeviceCreate(name="App-Server-01", device_type="server", ip_address="172.16.60.31", status="online"),
    DeviceCreate(name="Database-Server-02", device_type="server", ip_address="172.16.60.32", status="online"),
    DeviceCreate(name="Backup-Server-03", device_type="server", ip_address="172.16.60.33", status="offline"),
    DeviceCreate(name="File-Server-04", device_type="server", ip_address="172.16.60.34", status="online"),
    DeviceCreate(name="Monitoring-Server-05", device_type="server", ip_address="172.16.60.35", status="online"),
)


def seed_devices(session: Session) -> tuple[int, int]:
    repository = SQLAlchemyDeviceRepository(session)
    inserted = 0
    skipped = 0

    for device in DEMO_DEVICES:
        existing = session.scalar(
            select(DeviceRow.device_id)
            .where(
                or_(
                    DeviceRow.name == device.name,
                    DeviceRow.ip_address == device.ip_address,
                )
            )
            .limit(1)
        )
        if existing is not None:
            skipped += 1
            continue

        repository.add_device(device)
        inserted += 1

    session.commit()
    return inserted, skipped


def main() -> None:
    with SessionLocal() as session:
        inserted, skipped = seed_devices(session)
    print(f"Inserted {inserted} demo devices; skipped {skipped} existing records.")


if __name__ == "__main__":
    main()