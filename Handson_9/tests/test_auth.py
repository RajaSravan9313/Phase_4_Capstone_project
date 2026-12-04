from collections.abc import Generator
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

import app.main as main_module
from app.config import JWT_ALGORITHM, JWT_SECRET_KEY
from app.db.database import Base, get_session
from app.db.models import UserRow
from app.main import app
from app.security import create_access_token, hash_password, verify_password


@pytest.fixture
def auth_client(tmp_path, monkeypatch) -> Generator[tuple[TestClient, sessionmaker], None, None]:
    engine = create_engine(f"sqlite:///{tmp_path / 'auth.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(main_module, "engine", engine)
    with factory() as session:
        session.add_all([
            UserRow(username="test-admin", hashed_password=hash_password("admin-test-password"), role="admin"),
            UserRow(username="test-viewer", hashed_password=hash_password("viewer-test-password"), role="viewer"),
        ])
        session.commit()

    def override_session():
        with factory() as session:
            try:
                yield session
                session.commit()
            except BaseException:
                session.rollback()
                raise

    app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            yield client, factory
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def login(client: TestClient, username: str, password: str) -> str:
    response = client.post("/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    return response.json()["access_token"]


def authorization(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_login_profile_and_invalid_credentials(auth_client):
    client, _ = auth_client
    token = login(client, "test-admin", "admin-test-password")
    profile = client.get("/auth/me", headers=authorization(token))
    assert profile.status_code == 200
    assert profile.json()["role"] == "admin"
    assert "hashed_password" not in profile.json()
    assert "password" not in str(profile.json())
    for username, password in [("test-admin", "wrong"), ("missing", "wrong")]:
        response = client.post("/auth/login", json={"username": username, "password": password})
        assert response.status_code == 401
        assert response.headers["WWW-Authenticate"] == "Bearer"
        assert response.json()["detail"] == "Invalid authentication credentials"


@pytest.mark.parametrize("path", ["/devices", "/devices/summary", "/alerts", "/analytics/devices", "/auth/me"])
def test_protected_reads_require_authentication(auth_client, path):
    client, _ = auth_client
    response = client.get(path)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_public_health_and_docs(auth_client):
    client, _ = auth_client
    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 200


def test_invalid_expired_tampered_and_incomplete_tokens(auth_client):
    client, _ = auth_client
    now = datetime.now(timezone.utc)
    claims = {"sub": "1", "iat": now - timedelta(minutes=2), "exp": now - timedelta(minutes=1)}
    expired = jwt.encode(claims, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    missing_claim = jwt.encode({"sub": "1", "exp": now + timedelta(minutes=5)}, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    huge_subject = jwt.encode({"sub": "9" * 100, "iat": now, "exp": now + timedelta(minutes=5)}, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    wrong_algorithm = jwt.encode({"sub": "1", "iat": now, "exp": now + timedelta(minutes=5)}, JWT_SECRET_KEY, algorithm="HS384")
    for token in ("invalid", create_access_token(1) + "x", expired, missing_claim, huge_subject, wrong_algorithm):
        assert client.get("/devices", headers=authorization(token)).status_code == 401


def test_inactive_deleted_users_and_live_role_changes(auth_client):
    client, factory = auth_client
    token = login(client, "test-admin", "admin-test-password")
    with factory() as session:
        user = session.query(UserRow).filter_by(username="test-admin").one()
        user.role = "viewer"
        session.commit()
    payload = {"name": "router", "device_type": "router", "status": "online"}
    assert client.post("/devices", json=payload, headers=authorization(token)).status_code == 403
    with factory() as session:
        user = session.query(UserRow).filter_by(username="test-admin").one()
        user.is_active = False
        session.commit()
    assert client.get("/devices", headers=authorization(token)).status_code == 401
    assert client.post("/auth/login", json={"username": "test-admin", "password": "admin-test-password"}).status_code == 401
    with factory() as session:
        session.delete(session.query(UserRow).filter_by(username="test-admin").one())
        session.commit()
    assert client.get("/devices", headers=authorization(token)).status_code == 401


def test_admin_writes_viewer_reads_and_read_only_probe(auth_client):
    client, _ = auth_client
    admin = authorization(login(client, "test-admin", "admin-test-password"))
    viewer = authorization(login(client, "test-viewer", "viewer-test-password"))
    payload = {"name": "Core Router", "device_type": "router", "status": "online", "ip_address": "10.0.0.1"}
    assert client.post("/devices", json=payload).status_code == 401
    assert client.post("/devices", json=payload, headers=viewer).status_code == 403
    created = client.post("/devices", json=payload, headers=admin)
    assert created.status_code == 201
    device_id = created.json()["id"]
    for path in ("/devices", "/devices/summary", "/alerts", "/analytics/devices", f"/devices/{device_id}", f"/devices/{device_id}/probe"):
        assert client.get(path, headers=viewer).status_code == 200
    assert client.patch(f"/devices/{device_id}/status", json={"status": "offline"}, headers=viewer).status_code == 403
    assert client.get("/alerts", headers=viewer).json() == []
    assert client.patch(f"/devices/{device_id}/status", json={"status": "offline"}, headers=admin).status_code == 200
    assert len(client.get("/alerts", headers=viewer).json()) == 1


def test_validation_redaction_security_headers_and_cors(auth_client):
    client, _ = auth_client
    sensitive = "secret-that-must-not-appear"
    invalid = client.post("/auth/login", json={"username": "", "password": sensitive})
    assert invalid.status_code == 422
    assert sensitive not in invalid.text
    admin = authorization(login(client, "test-admin", "admin-test-password"))
    for payload in (
        {"name": "router", "device_type": "router", "status": "bad"},
        {"name": "router", "device_type": "router", "ip_address": "not-an-ip"},
    ):
        assert client.post("/devices", json=payload, headers=admin).status_code == 422
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        preflight = client.options("/devices", headers={"Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type"})
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == origin
    disallowed = client.options("/devices", headers={"Origin": "https://example.invalid", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in disallowed.headers
    assert not verify_password("anything", "not-a-valid-argon2-hash")


def test_search_treats_sql_syntax_as_data(auth_client):
    client, _ = auth_client
    admin = authorization(login(client, "test-admin", "admin-test-password"))
    client.post("/devices", json={"name": "Core Router", "device_type": "router"}, headers=admin)
    response = client.get("/devices", params={"search": "' OR 1=1 --"}, headers=admin)
    assert response.status_code == 200
    assert response.json() == []