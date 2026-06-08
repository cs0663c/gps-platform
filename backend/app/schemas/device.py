from datetime import datetime

from pydantic import BaseModel, Field


class DeviceCreate(BaseModel):
    imei: str = Field(min_length=5, max_length=32)
    user_id: str
    name: str = Field(default="", max_length=128)
    protocol_type: str = Field(default="JT808", max_length=32)


class DeviceUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=128)
    protocol_type: str | None = Field(default=None, max_length=32)


class DeviceOut(BaseModel):
    id: str
    imei: str
    user_id: str
    name: str
    protocol_type: str
    status: str
    last_seen_at: datetime | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class DeviceStatusOut(BaseModel):
    imei: str
    status: str
    last_seen_at: datetime | None = None
    latitude: float | None = None
    longitude: float | None = None
    speed: float | None = None
    direction: int | None = None
    battery_level: int | None = None
    acc_status: bool | None = None


class DeviceListParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    search: str | None = None
    status: str | None = None
