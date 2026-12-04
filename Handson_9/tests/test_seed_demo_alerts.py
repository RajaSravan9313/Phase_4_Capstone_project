from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base
from app.db.models import AlertRow, DeviceRow
from scripts.seed_demo_alerts import backup_database, cleanup_demo_alerts, seed_demo_alerts


def test_backups_created_in_quick_succession_are_distinct(tmp_path: Path) -> None:
    database_path = tmp_path / "netpulse.db"
    with sqlite3.connect(database_path) as connection:
        connection.execute("CREATE TABLE example (value INTEGER)")
        connection.execute("INSERT INTO example VALUES (1)")

    first_backup = backup_database(database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute("UPDATE example SET value = 2")
    second_backup = backup_database(database_path)

    assert first_backup != second_backup
    with sqlite3.connect(first_backup) as connection:
        assert connection.execute("SELECT value FROM example").fetchone() == (1,)
    with sqlite3.connect(second_backup) as connection:
        assert connection.execute("SELECT value FROM example").fetchone() == (2,)


def test_demo_alert_seed_is_repeatable_and_cleanup_preserves_existing_alerts(
    tmp_path: Path,
) -> None:
    test_engine = create_engine(f"sqlite:///{tmp_path / 'demo-alerts.db'}")
    Base.metadata.create_all(bind=test_engine)
    factory: sessionmaker[Session] = sessionmaker(bind=test_engine, expire_on_commit=False)
    with factory() as session:
        session.add_all(
            [
                DeviceRow(
                    device_id="offline-device",
                    name="Offline Demo Router",
                    device_type="router",
                    ip_address=None,
                    status="offline",
                ),
                DeviceRow(
                    device_id="existing-alert-device",
                    name="Existing Alert Router",
                    device_type="router",
                    ip_address=None,
                    status="offline",
                ),
            ]
        )
        session.add(
            AlertRow(
                device_id="existing-alert-device",
                message="device.offline",
                timestamp=datetime(2026, 1, 1, tzinfo=timezone.utc),
            )
        )
        session.commit()

        first_inserted, first_ids = seed_demo_alerts(session)
        second_inserted, second_ids = seed_demo_alerts(session)

        assert first_inserted == 4
        assert second_inserted == 0
        assert second_ids == first_ids
        assert len(session.scalars(select(AlertRow)).all()) == 5
        assert cleanup_demo_alerts(session) == 4
        remaining = session.scalars(select(AlertRow)).all()
        assert len(remaining) == 1
        assert remaining[0].message == "device.offline"
        assert session.scalar(select(DeviceRow).where(DeviceRow.device_id == "offline-device")) is not None

    test_engine.dispose()