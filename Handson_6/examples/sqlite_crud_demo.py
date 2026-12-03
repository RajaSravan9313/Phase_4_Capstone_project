from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory() as temporary_directory:
        database_path = Path(temporary_directory) / "crud-demo.db"
        engine = create_engine(f"sqlite:///{database_path}")
        Base.metadata.create_all(bind=engine)

        with Session(engine) as session:
            device = DeviceRow(
                device_id="CRUD-DEMO-001",
                name="Demo Router",
                device_type="router",
                ip_address=None,
                status="online",
            )
            session.add(device)
            session.commit()
            print(f"Create: added {device.device_id}")

            found = session.scalar(select(DeviceRow).where(DeviceRow.device_id == device.device_id))
            print(f"Read: found {found.name if found else 'no device'}")

            if found is not None:
                found.status = "offline"
                session.commit()
                print(f"Update: status is now {found.status}")

                session.delete(found)
                session.commit()
                print(f"Delete: removed {device.device_id} from the temporary database")

        engine.dispose()


if __name__ == "__main__":
    main()