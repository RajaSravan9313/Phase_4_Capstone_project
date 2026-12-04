from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import re
import time
from uuid import uuid4

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog
from structlog.contextvars import bind_contextvars, clear_contextvars

from app.db import models as db_models
from app.db.database import engine
from app.auth import get_current_user
from app.config import CORS_ORIGINS
from app.logging_config import configure_logging
from app.routes.analytics import router as analytics_router
from app.routes.auth import router as auth_router
from app.routes.devices import alerts_router, router as devices_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

logger = structlog.get_logger("netpulse.http")
REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    configure_logging()
    db_models.Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Device API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CORS_ORIGINS),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)
app.include_router(auth_router)
app.include_router(devices_router, dependencies=[Depends(get_current_user)])
app.include_router(alerts_router, dependencies=[Depends(get_current_user)])
app.include_router(analytics_router, dependencies=[Depends(get_current_user)])


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, error: RequestValidationError) -> JSONResponse:
    details = [{key: item[key] for key in ("type", "loc", "msg") if key in item} for item in error.errors()]
    return JSONResponse(status_code=422, content={"detail": details})


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(request: Request, error: DeviceAlreadyExistsError) -> JSONResponse:
    structlog.get_logger("netpulse.errors").warning(
        "device_already_exists",
        error_type=type(error).__name__,
        device_id=str(error.device_id),
    )
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request: Request, error: DeviceNotFoundError) -> JSONResponse:
    structlog.get_logger("netpulse.errors").warning(
        "device_not_found",
        error_type=type(error).__name__,
        device_id=str(error.device_id),
    )
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, error: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", uuid4().hex)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
        headers={
            "X-Request-ID": request_id,
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "strict-origin-when-cross-origin",
        },
    )


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    clear_contextvars()
    supplied_request_id = request.headers.get("X-Request-ID", "")
    request_id = supplied_request_id if REQUEST_ID_PATTERN.fullmatch(supplied_request_id) else uuid4().hex
    request.state.request_id = request_id
    bind_contextvars(request_id=request_id)
    started_at = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception as error:
        logger.exception("request_failed", error_type=type(error).__name__)
        route = request.scope.get("route")
        logger.info(
            "request_completed",
            method=request.method,
            path=getattr(route, "path", request.url.path),
            status_code=500,
            duration_ms=round((time.perf_counter() - started_at) * 1000, 3),
        )
        raise
    else:
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        route = request.scope.get("route")
        logger.info(
            "request_completed",
            method=request.method,
            path=getattr(route, "path", request.url.path),
            status_code=response.status_code,
            duration_ms=round((time.perf_counter() - started_at) * 1000, 3),
        )
        return response
    finally:
        clear_contextvars()


@app.get("/health", response_model=dict[str, str], tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}