import uuid
from datetime import datetime, timezone

from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, func, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from geoalchemy2 import Geography

from app.models.base import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    imei: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(128), default="")
    protocol_type: Mapped[str] = mapped_column(String(32), default="JT808")
    status: Mapped[str] = mapped_column(String(16), default="offline")
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user = relationship("User", lazy="joined")


class DeviceLocation(Base):
    __tablename__ = "device_locations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    device_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    location: Mapped[Geography] = mapped_column(
        Geography(geometry_type="POINT", srid=4326), nullable=False
    )
    speed: Mapped[float] = mapped_column(Float, default=0)
    direction: Mapped[int] = mapped_column(Integer, default=0)
    altitude: Mapped[float] = mapped_column(Float, default=0)
    acc_status: Mapped[bool] = mapped_column(Boolean, default=False)
    battery_level: Mapped[int] = mapped_column(Integer, default=0)
    signal_strength: Mapped[int] = mapped_column(Integer, default=0)
    mileage: Mapped[float] = mapped_column(Float, default=0)
    alarm_flag: Mapped[int] = mapped_column(Integer, default=0)
    status_flag: Mapped[int] = mapped_column(Integer, default=0)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True, server_default=func.now()
    )
    raw_data: Mapped[dict] = mapped_column(JSONB, default={})
