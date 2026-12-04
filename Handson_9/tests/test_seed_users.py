import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import UserRow
from app.security import verify_password
from scripts.seed_users import seed_users


def test_seed_is_repeatable_and_preserves_existing_users(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'seed.db'}")
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        session.add(UserRow(username="other", hashed_password="learner-hash", role="viewer"))
        session.commit()
        assert seed_users(session, "test-admin-password", "test-viewer-password") == (2, 0)
        admin = session.scalar(select(UserRow).where(UserRow.username == "demo_admin"))
        viewer = session.scalar(select(UserRow).where(UserRow.username == "demo_viewer"))
        original_hash = admin.hashed_password
        assert admin.role == "admin" and viewer.role == "viewer"
        assert verify_password("test-admin-password", admin.hashed_password)
        assert seed_users(session, "changed-admin-password", "changed-viewer-password") == (0, 2)
        assert admin.hashed_password == original_hash
        assert session.scalar(select(UserRow).where(UserRow.username == "other")).hashed_password == "learner-hash"
        assert len(session.scalars(select(UserRow)).all()) == 3
    engine.dispose()


@pytest.mark.parametrize("passwords", [("", "other-valid-password"), ("same-password", "same-password"), ("replace-with-a-placeholder", "another-valid-password"), ("a" * 1025, "another-valid-password")])
def test_seed_rejects_missing_weak_equal_or_placeholder_passwords(tmp_path, passwords):
    engine = create_engine(f"sqlite:///{tmp_path / 'invalid-seed.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        with pytest.raises(ValueError):
            seed_users(session, *passwords)
        assert session.scalars(select(UserRow)).all() == []
    engine.dispose()