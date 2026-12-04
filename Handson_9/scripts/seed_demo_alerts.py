import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import case, delete, func, select
from sqlalchemy.orm import Session

from app.db.database import SessionLocal, engine
from app.db.models import AlertRow, DeviceRow


DEMO_ALERT_MESSAGES = tuple(f"H7 DEMO | repeated alert {index}" for index in range(1, 5))
DEMO_PREFIX = "H7 DEMO |"


def backup_database(database_path: Path) -> Path:
    if not database_path.is_file():
        raise FileNotFoundError(f"SQLite database not found: {database_path}")
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup_path = database_path.with_name(f"{database_path.name}-before-h7-alerts-{timestamp}.backup")
    with sqlite3.connect(database_path) as source, sqlite3.connect(backup_path) as target:
        source.backup(target)
    return backup_path


def _select_demo_device_id(session: Session) -> str:
    has_alerts = select(AlertRow.id).where(AlertRow.device_id == DeviceRow.device_id).exists()
    device_id = session.scalar(
        select(DeviceRow.device_id)
        .where(~has_alerts)
        .order_by(case((DeviceRow.status == "offline", 0), else_=1), DeviceRow.name)
        .limit(1)
    )
    if device_id is not None:
        return device_id

    least_alerted = session.execute(
        select(DeviceRow.device_id, func.count(AlertRow.id).label("alert_count"))
        .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
        .group_by(DeviceRow.device_id)
        .order_by("alert_count", DeviceRow.name)
        .limit(1)
    ).first()
    if least_alerted is None:
        raise RuntimeError("Cannot seed demo alerts: register at least one device first.")
    return least_alerted.device_id


def seed_demo_alerts(session: Session) -> tuple[int, list[int]]:
    existing_rows = session.scalars(
        select(AlertRow).where(AlertRow.message.in_(DEMO_ALERT_MESSAGES))
    ).all()
    if len({row.message for row in existing_rows}) != len(existing_rows):
        raise RuntimeError("Duplicate H7 demo alert markers already exist; refusing to add more.")

    target_ids = {row.device_id for row in existing_rows}
    if len(target_ids) > 1:
        raise RuntimeError("H7 demo alerts reference multiple devices; refusing to change them.")
    target_device_id = next(iter(target_ids), None) or _select_demo_device_id(session)
    if session.get(DeviceRow, target_device_id) is None:
        raise RuntimeError("The device linked to existing H7 demo alerts no longer exists.")

    rows_by_message = {row.message: row for row in existing_rows}
    base_time = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    inserted_ids: list[int] = []
    for index, message in enumerate(DEMO_ALERT_MESSAGES):
        if message in rows_by_message:
            inserted_ids.append(rows_by_message[message].id)
            continue
        alert = AlertRow(
            device_id=target_device_id,
            message=message,
            timestamp=base_time + timedelta(minutes=index),
        )
        session.add(alert)
        session.flush()
        inserted_ids.append(alert.id)

    session.commit()
    return len(DEMO_ALERT_MESSAGES) - len(existing_rows), inserted_ids


def cleanup_demo_alerts(session: Session) -> int:
    result = session.execute(
        delete(AlertRow).where(AlertRow.message.like(f"{DEMO_PREFIX}%"))
    )
    session.commit()
    return result.rowcount or 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or remove only Hands-on 7 demo alerts.")
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="remove only alerts whose message starts with 'H7 DEMO |'",
    )
    args = parser.parse_args()
    database_path = Path(engine.url.database or "netpulse.db")
    backup_path = backup_database(database_path)
    with SessionLocal() as session:
        if args.cleanup:
            removed = cleanup_demo_alerts(session)
            print(f"Removed {removed} H7 demo alerts; preserved all other records.")
        else:
            inserted, alert_ids = seed_demo_alerts(session)
            print(f"Inserted {inserted} H7 demo alerts; IDs: {alert_ids}")
    print(f"Database backup: {backup_path}")


if __name__ == "__main__":
    main()