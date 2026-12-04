from datetime import datetime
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


class DeviceTypeAnalytics(BaseModel):
    device_type: str
    total_devices: int
    online_count: int
    offline_count: int


class DeviceAlertAnalytics(BaseModel):
    device_id: UUID
    device_name: str
    device_type: str
    status: str
    alert_count: int


class LatestAlertAnalytics(BaseModel):
    id: int
    device_id: UUID
    device_name: str
    message: str
    timestamp: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    devices_needing_attention: int
    devices_by_type: list[DeviceTypeAnalytics]
    total_alerts: int
    alerts_on_offline_devices: int
    alerts_per_device: list[DeviceAlertAnalytics]
    repeated_alert_devices: list[DeviceAlertAnalytics]
    latest_alerts: list[LatestAlertAnalytics]