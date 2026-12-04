import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import UserRow
from app.schemas import LoginRequest, UserResponse


def test_user_uniqueness_role_constraint_and_safe_profile(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'users.db'}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        user = UserRow(username="operator", hashed_password="not-a-real-hash", role="viewer")
        session.add(user)
        session.commit()
        profile = UserResponse.model_validate(user).model_dump()
        assert profile["username"] == "operator"
        assert "hashed_password" not in profile
        assert user.is_active is True
        assert user.created_at is not None
        session.add(UserRow(username="operator", hashed_password="other", role="admin"))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
        session.add(UserRow(username="other", hashed_password="other", role="superuser"))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
    engine.dispose()


def test_login_schema_redacts_password_representation():
    request = LoginRequest(username="operator", password="private-value")
    assert "private-value" not in repr(request)