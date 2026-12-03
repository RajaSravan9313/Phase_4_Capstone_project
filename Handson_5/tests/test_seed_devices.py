from collections.abc import Generator
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow
from scripts.seed_devices import DEMO_DEVICES, seed_devices


@pytest.fixture
def session(tmp_path: Path) -> Generator[Session, None, None]:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'seed-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as test_session:
        yield test_session
    engine.dispose()


def test_seed_is_idempotent_and_preserves_unrelated_devices(session: Session) -> None:
    original = DeviceRow(
        device_id=str(uuid4()),
        name="Original Device",
        device_type="sensor",
        ip_address="192.0.2.10",
        status="online",
    )
    session.add(original)
    session.commit()

    assert seed_devices(session) == (15, 0)
    assert seed_devices(session) == (0, 15)

    devices = session.scalars(select(DeviceRow).order_by(DeviceRow.name)).all()
    assert len(devices) == 16
    preserved = session.get(DeviceRow, original.device_id)
    assert preserved is not None
    assert preserved.name == "Original Device"
    assert preserved.ip_address == "192.0.2.10"
    seeded = {device.name: device for device in devices if device.name != original.name}
    assert len(seeded) == len(DEMO_DEVICES)
    assert seeded["Cisco-Core-Router-01"].ip_address == "192.168.60.11"
    assert seeded["Branch-Router-02"].status == "offline"