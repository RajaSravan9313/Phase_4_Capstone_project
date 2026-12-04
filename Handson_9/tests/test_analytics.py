from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.auth import get_current_user
from app.db.database import Base, get_session
from app.db.models import AlertRow, UserRow
from app.main import app


@pytest.fixture
def analytics_client(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'analytics-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(main_module, "engine", test_engine)

    def override_get_session() -> Generator[Session, None, None]:
        session = factory()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_current_user] = lambda: UserRow(username="test", hashed_password="unused", role="admin")
    try:
        with TestClient(app) as client:
            yield client, factory
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def register_device(
    client: TestClient,
    name: str,
    device_type: str,
    status: str,
) -> UUID:
    response = client.post(
        "/devices",
        json={"name": name, "device_type": device_type, "status": status},
    )
    assert response.status_code == 201
    return UUID(response.json()["id"])


def test_analytics_groups_devices_joins_alerts_and_selects_latest(
    analytics_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, factory = analytics_client
    router_id = register_device(client, "Core Router", "router", "online")
    switch_id = register_device(client, "Branch Switch", "switch", "offline")
    register_device(client, "App Server", "server", "online")

    with factory() as session:
        session.add_all(
            [
                AlertRow(
                    device_id=str(router_id),
                    message=f"DEMO router alert {index}",
                    timestamp=datetime(2026, 1, index, tzinfo=timezone.utc),
                )
                for index in range(1, 4)
            ]
            + [
                AlertRow(
                    device_id=str(switch_id),
                    message="DEMO switch alert",
                    timestamp=datetime(2026, 1, 2, tzinfo=timezone.utc),
                )
            ]
        )
        session.commit()

    response = client.get("/analytics/devices", headers={"X-Request-ID": "analytics-check"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "analytics-check"
    analytics = response.json()
    assert analytics["total_devices"] == 3
    assert analytics["online_devices"] == 2
    assert analytics["offline_devices"] == 1
    assert analytics["devices_needing_attention"] == 2
    assert analytics["devices_by_type"] == [
        {"device_type": "router", "total_devices": 1, "online_count": 1, "offline_count": 0},
        {"device_type": "server", "total_devices": 1, "online_count": 1, "offline_count": 0},
        {"device_type": "switch", "total_devices": 1, "online_count": 0, "offline_count": 1},
    ]
    assert analytics["total_alerts"] == 4
    assert analytics["alerts_on_offline_devices"] == 1

    alert_counts = {row["device_id"]: row["alert_count"] for row in analytics["alerts_per_device"]}
    assert alert_counts == {
        str(router_id): 3,
        str(switch_id): 1,
        next(row["device_id"] for row in analytics["alerts_per_device"] if row["device_name"] == "App Server"): 0,
    }
    assert len(analytics["repeated_alert_devices"]) == 1
    assert analytics["repeated_alert_devices"][0]["device_id"] == str(router_id)
    assert analytics["repeated_alert_devices"][0]["alert_count"] == 3
    assert [row["device_id"] for row in analytics["latest_alerts"]] == [
        str(router_id),
        str(switch_id),
    ]
    assert analytics["latest_alerts"][0]["message"] == "DEMO router alert 3"


def test_analytics_empty_database_returns_zeroes_and_empty_lists(
    analytics_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, _ = analytics_client

    response = client.get("/analytics/devices")

    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 0,
        "online_devices": 0,
        "offline_devices": 0,
        "devices_needing_attention": 0,
        "devices_by_type": [],
        "total_alerts": 0,
        "alerts_on_offline_devices": 0,
        "alerts_per_device": [],
        "repeated_alert_devices": [],
        "latest_alerts": [],
    }