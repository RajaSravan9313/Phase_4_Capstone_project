from collections.abc import Generator

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.models import DeviceAnalytics
from app.repositories.analytics_repository import AnalyticsRepository

router = APIRouter(prefix="/analytics", tags=["analytics"])


def get_analytics_repository(
    session: Session = Depends(get_session, scope="function"),
) -> Generator[AnalyticsRepository, None, None]:
    yield AnalyticsRepository(session)


@router.get("/devices", response_model=DeviceAnalytics)
def get_device_analytics(
    repository: AnalyticsRepository = Depends(get_analytics_repository, scope="function"),
) -> DeviceAnalytics:
    return repository.get_device_analytics()