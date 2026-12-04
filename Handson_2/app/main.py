from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.routes.devices import alerts_router, router as devices_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

app = FastAPI(title="Device API", version="1.0.0")
app.include_router(devices_router)
app.include_router(alerts_router)


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(request: Request, error: DeviceAlreadyExistsError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request: Request, error: DeviceNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(error)})


@app.get("/health", response_model=dict[str, str], tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}