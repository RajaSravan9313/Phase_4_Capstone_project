from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DeviceCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "Temperature Sensor 01",
                    "device_type": "temperature_sensor",
                    "status": "online",
                }
            ]
        }
    )

    name: str = Field(min_length=1, max_length=100)
    device_type: str = Field(min_length=1, max_length=50)
    status: str = Field(default="online", min_length=1, max_length=30)
    ip_address: str | None = Field(default=None, max_length=45)


class DeviceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    device_type: str | None = Field(default=None, min_length=1, max_length=50)
    status: str | None = Field(default=None, min_length=1, max_length=30)
    ip_address: str | None = Field(default=None, max_length=45)


class DeviceStatusUpdate(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"status": "offline"}]})

    status: str = Field(min_length=1, max_length=30)


class Device(DeviceCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[str]


class DeviceProbeResult(BaseModel):
    device_id: str
    reachable: bool
    simulated: bool