import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.database import Base, SessionLocal, engine
from app.db.models import UserRow
from app.security import hash_password


def validate_passwords(admin_password: str, viewer_password: str) -> None:
    passwords = (admin_password, viewer_password)
    if any(not 12 <= len(password) <= 1024 or password.startswith("replace-") for password in passwords):
        raise ValueError("Set both demo passwords to unique values of 12 to 1024 characters in .env")
    if admin_password == viewer_password:
        raise ValueError("Demo account passwords must be different")


def seed_users(session: Session, admin_password: str, viewer_password: str) -> tuple[int, int]:
    validate_passwords(admin_password, viewer_password)
    created = 0
    for username, role, password in (
        ("demo_admin", "admin", admin_password),
        ("demo_viewer", "viewer", viewer_password),
    ):
        existing = session.scalar(select(UserRow).where(UserRow.username == username))
        if existing is None:
            session.add(UserRow(username=username, hashed_password=hash_password(password), role=role, is_active=True))
            created += 1
    session.commit()
    return created, 2 - created


def main() -> None:
    admin_password = os.getenv("DEMO_ADMIN_PASSWORD", "")
    viewer_password = os.getenv("DEMO_VIEWER_PASSWORD", "")
    try:
        validate_passwords(admin_password, viewer_password)
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as session:
            created, existing = seed_users(session, admin_password, viewer_password)
    except ValueError as error:
        raise SystemExit(str(error)) from None
    print(f"Created: {created}; existing: {existing}")


if __name__ == "__main__":
    main()