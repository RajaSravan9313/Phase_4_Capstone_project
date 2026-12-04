from collections.abc import Generator
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.db.database as database_module
from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from app.models import Device
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def session_factory(tmp_path: Path) -> Generator[sessionmaker[Session], None, None]:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test-netpulse.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    engine.dispose()


def make_device(status: str = "online", device_type: str = "router") -> Device:
    return Device(
        id=uuid4(),
        name="Branch Router",
        device_type=device_type,
        status=status,
    )


def test_crud_summary_and_online_to_offline_alert(session_factory: sessionmaker[Session]) -> None:
    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repository)
        router = service.register(make_device())
        service.register(make_device(device_type="switch"))
        session.commit()

        assert service.get(router.id) == router
        assert service.get_device_summary().model_dump() == {
            "total_devices": 2,
            "online_count": 2,
            "offline_count": 0,
            "device_types": ["router", "switch"],
        }

        service.update_status(router.id, "offline")
        service.update_status(router.id, "offline")
        session.commit()

        alerts = repository.list_alerts()
        assert len(alerts) == 1
        assert alerts[0].event_type == "device.offline"
        assert alerts[0].device_id == router.id
        assert service.get_device_summary().offline_count == 1


def test_duplicate_and_missing_device_errors(session_factory: sessionmaker[Session]) -> None:
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        device = make_device()
        service.register(device)

        with pytest.raises(DeviceAlreadyExistsError):
            service.register(device)
        with pytest.raises(DeviceNotFoundError):
            service.get(uuid4())


def test_device_and_alerts_persist_across_sessions(session_factory: sessionmaker[Session]) -> None:
    device = make_device()
    with session_factory() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(device)
        service.update_status(device.id, "offline")
        session.commit()

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        persisted = repository.get_device(device.id)

        assert persisted is not None
        assert persisted.status == "offline"
        alerts = repository.list_alerts()
        assert len(alerts) == 1
        assert alerts[0].device_id == device.id


def test_failed_unit_of_work_rolls_back_status_and_alert(
    session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(database_module, "SessionLocal", session_factory)
    device = make_device()
    with session_factory() as session:
        DeviceService(SQLAlchemyDeviceRepository(session)).register(device)
        session.commit()

    unit_of_work = database_module.get_session()
    session = next(unit_of_work)
    DeviceService(SQLAlchemyDeviceRepository(session)).update_status(device.id, "offline")

    with pytest.raises(RuntimeError, match="injected failure"):
        unit_of_work.throw(RuntimeError("injected failure"))

    with session_factory() as verification_session:
        persisted_device = verification_session.get(DeviceRow, str(device.id))
        persisted_alerts = verification_session.query(AlertRow).all()

        assert persisted_device is not None
        assert persisted_device.status == "online"
        assert persisted_alerts == []


def test_repository_delete_is_available_without_api_endpoint(
    session_factory: sessionmaker[Session],
) -> None:
    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        device = repository.add_device(make_device())
        session.commit()

        assert repository.delete_device(device.id) == device
        session.commit()
        assert repository.get_device(device.id) is None