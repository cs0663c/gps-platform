from datetime import datetime

from pydantic import BaseModel, Field


class TrackPoint(BaseModel):
    latitude: float
    longitude: float
    speed: float = 0
    direction: int = 0
    altitude: float = 0
    acc_status: bool = False
    battery_level: int = 0
    timestamp: datetime


class TrackQueryParams(BaseModel):
    device_id: str
    start_time: datetime
    end_time: datetime


class TrackResponse(BaseModel):
    device_id: str
    points: list[TrackPoint]
    total_count: int
