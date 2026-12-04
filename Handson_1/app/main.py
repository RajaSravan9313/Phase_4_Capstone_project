from fastapi import FastAPI

from app.routes.devices import alerts_router, router as devices_router

app = FastAPI(title="Device API", version="1.0.0")
app.include_router(devices_router)
app.include_router(alerts_router)


@app.get("/health", response_model=dict[str, str], tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}