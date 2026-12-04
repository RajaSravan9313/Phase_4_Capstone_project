from __future__ import annotations

import json
import io
import logging
import re
from collections.abc import Generator
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from structlog.processors import JSONRenderer

import app.main as main_module
from app.auth import get_current_user
from app.db.database import Base, get_session
from app.db.models import UserRow
from app.logging_config import redact_sensitive_fields
from app.main import app
from app.routes.devices import get_device_service


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'request-tracing.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    test_session_factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(main_module, "engine", test_engine)

    def override_get_session() -> Generator[Session, None, None]:
        session = test_session_factory()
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
        with TestClient(app, raise_server_exceptions=False) as test_client:
            application_logger = logging.getLogger("netpulse")
            json_handler = next(
                handler
                for handler in application_logger.handlers
                if getattr(handler, "_netpulse_json_handler", False)
            )
            capture_stream = io.StringIO()
            capture_handler = logging.StreamHandler(capture_stream)
            capture_handler.setFormatter(json_handler.formatter)
            application_logger.addHandler(capture_handler)
            test_client.app.state.log_stream = capture_stream
            try:
                yield test_client
            finally:
                application_logger.removeHandler(capture_handler)
                capture_handler.close()
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def parse_json_logs(output: str) -> list[dict[str, object]]:
    records = []
    for line in output.splitlines():
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict) and "event" in record:
            records.append(record)
    return records


def test_login_does_not_log_credentials(client: TestClient) -> None:
    client.app.state.log_stream.seek(0)
    client.app.state.log_stream.truncate(0)
    response = client.post("/auth/login", json={"username": "missing-test-user", "password": "private-test-password"})
    assert response.status_code == 401
    logs = client.app.state.log_stream.getvalue()
    assert "private-test-password" not in logs
    assert "missing-test-user" not in logs


def test_generated_supplied_and_invalid_request_ids(client: TestClient) -> None:
    generated = client.get("/health")
    supplied = client.get("/health", headers={"X-Request-ID": "lab-trace-101"})
    invalid = client.get("/health", headers={"X-Request-ID": "bad id; token=unsafe"})

    assert re.fullmatch(r"[A-Za-z0-9_-]{1,64}", generated.headers["X-Request-ID"])
    assert supplied.headers["X-Request-ID"] == "lab-trace-101"
    assert re.fullmatch(r"[A-Za-z0-9_-]{1,64}", invalid.headers["X-Request-ID"])
    assert invalid.headers["X-Request-ID"] != "bad id; token=unsafe"
    assert "bad id; token=unsafe" not in client.app.state.log_stream.getvalue()


def test_device_list_filters_search_and_pagination(client: TestClient) -> None:
    for index in range(25):
        if index == 0:
            name, device_type, device_status, ip_address = (
                "Cisco-Core-Router",
                "router",
                "online",
                "192.168.60.11",
            )
        elif index == 1:
            name, device_type, device_status, ip_address = (
                "Branch-Router",
                "router",
                "offline",
                "192.168.60.12",
            )
        else:
            name, device_type, device_status, ip_address = (
                f"Office-Device-{index}",
                "switch" if index % 2 == 0 else "server",
                "online" if index % 2 == 0 else "offline",
                f"10.20.60.{index}",
            )
        response = client.post(
            "/devices",
            json={
                "name": name,
                "device_type": device_type,
                "status": device_status,
                "ip_address": ip_address,
            },
        )
        assert response.status_code == 201

    all_devices = client.get("/devices", headers={"X-Request-ID": "devices-all"})
    assert all_devices.status_code == 200
    assert all_devices.headers["X-Request-ID"] == "devices-all"
    records = all_devices.json()
    assert len(records) == 25
    assert [record["id"] for record in records] == sorted(record["id"] for record in records)
    assert all(record["ip_address"] for record in records)

    offline = client.get("/devices?status=offline").json()
    assert offline and all(record["status"] == "offline" for record in offline)
    routers = client.get("/devices?device_type=router").json()
    assert len(routers) == 2
    assert all(record["device_type"] == "router" for record in routers)
    cisco = client.get("/devices?search=cIsCo").json()
    assert [record["name"] for record in cisco] == ["Cisco-Core-Router"]

    page = client.get("/devices?limit=5&offset=5").json()
    assert [record["id"] for record in page] == [record["id"] for record in records[5:10]]
    offset_only = client.get("/devices?offset=2").json()
    assert len(offset_only) == 20
    assert [record["id"] for record in offset_only] == [record["id"] for record in records[2:22]]


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_device_list_rejects_invalid_pagination(client: TestClient, query: str) -> None:
    response = client.get(f"/devices?{query}", headers={"X-Request-ID": "invalid-page"})

    assert response.status_code == 422
    assert response.headers["X-Request-ID"] == "invalid-page"


def test_status_trace_is_json_correlated_and_creates_one_alert(
    client: TestClient,
) -> None:
    registration = client.post(
        "/devices",
        headers={"X-Request-ID": "registration-401"},
        json={"name": "Branch Router", "device_type": "router", "status": "online"},
    )
    assert registration.status_code == 201
    device_id = registration.json()["id"]

    client.app.state.log_stream.seek(0)
    client.app.state.log_stream.truncate(0)
    response = client.patch(
        f"/devices/{device_id}/status",
        headers={"X-Request-ID": "lab-trace-401"},
        json={"status": "offline"},
    )
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "lab-trace-401"

    records = [
        record
        for record in parse_json_logs(client.app.state.log_stream.getvalue())
        if record.get("request_id") == "lab-trace-401"
    ]
    event_names = {record.get("event") for record in records}
    assert {"device_status_changed", "offline_alert_created", "request_completed"} <= event_names

    for record in records:
        assert record.get("level") in {"info", "warning", "error"}
        datetime.fromisoformat(str(record["timestamp"]))
    completion = next(record for record in records if record.get("event") == "request_completed")
    assert completion["status_code"] == 200
    assert completion["path"] == "/devices/{device_id}/status"
    assert isinstance(completion["duration_ms"], float)

    repeated = client.patch(
        f"/devices/{device_id}/status",
        headers={"X-Request-ID": "lab-trace-repeat"},
        json={"status": "offline"},
    )
    assert repeated.status_code == 200
    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == device_id
    assert alerts[0]["event_type"] == "device.offline"


def test_not_found_logs_one_warning_and_completes_with_404(
    client: TestClient,
) -> None:
    response = client.get(
        f"/devices/{uuid4()}",
        headers={"X-Request-ID": "lab-trace-301"},
    )

    assert response.status_code == 404
    assert response.headers["X-Request-ID"] == "lab-trace-301"
    records = [
        record
        for record in parse_json_logs(client.app.state.log_stream.getvalue())
        if record.get("request_id") == "lab-trace-301"
    ]
    warnings = [record for record in records if record.get("level") == "warning"]
    assert len(warnings) == 1
    assert warnings[0]["event"] == "device_not_found"
    completion = next(record for record in records if record.get("event") == "request_completed")
    assert completion["status_code"] == 404


def test_unexpected_error_is_safe_correlated_and_completes_with_500(
    client: TestClient,
) -> None:
    def fail_service():
        raise RuntimeError("DEMO-DO-NOT-LOG")

    app.dependency_overrides[get_device_service] = fail_service
    response = client.get("/devices/summary", headers={"X-Request-ID": "lab-trace-500"})

    assert response.status_code == 500
    assert response.headers["X-Request-ID"] == "lab-trace-500"
    assert response.json() == {"detail": "Internal server error"}
    records = [
        record
        for record in parse_json_logs(client.app.state.log_stream.getvalue())
        if record.get("request_id") == "lab-trace-500"
    ]
    failure = next(record for record in records if record.get("event") == "request_failed")
    completion = next(record for record in records if record.get("event") == "request_completed")
    assert failure["level"] == "error"
    assert failure["error_type"] == "RuntimeError"
    assert isinstance(failure["stack_trace"], list)
    assert completion["status_code"] == 500
    assert "DEMO-DO-NOT-LOG" not in client.app.state.log_stream.getvalue()


def test_redaction_masks_sensitive_fields_and_preserves_safe_fields() -> None:
    event_dict = {
        "event": "redaction_demo",
        "token": "DEMO-DO-NOT-USE",
        "API_KEY": "DEMO-API-KEY",
        "device_id": "RTRTEST",
    }

    rendered = JSONRenderer()(
        None,
        "info",
        redact_sensitive_fields(None, "info", event_dict),
    )
    result = json.loads(rendered)

    assert "DEMO-DO-NOT-USE" not in rendered
    assert result["token"] == "***"
    assert result["API_KEY"] == "***"
    assert result["device_id"] == "RTRTEST"