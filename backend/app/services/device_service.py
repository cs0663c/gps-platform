from typing import Optional

from sqlalchemy import select, func, delete
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.device import Device, DeviceLocation
from app.schemas.device import DeviceCreate, DeviceUpdate, DeviceOut, DeviceStatusOut


async def get_devices(
    db: AsyncSession,
    user_id: str,
    role: str,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    status_filter: Optional[str] = None,
) -> tuple[list[DeviceOut], int]:
    query = select(Device)
    count_query = select(func.count(Device.id))

    if role != "admin":
        query = query.where(Device.user_id == user_id)
        count_query = count_query.where(Device.user_id == user_id)

    if search:
        search_filter = Device.imei.ilike(f"%{search}%") | Device.name.ilike(f"%{search}%")
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)

    if status_filter:
        query = query.where(Device.status == status_filter)
        count_query = count_query.where(Device.status == status_filter)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    results = await db.execute(
        query.order_by(Device.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    devices = results.scalars().all()

    return [DeviceOut.model_validate(d) for d in devices], total


async def create_device(db: AsyncSession, data: DeviceCreate) -> DeviceOut:
    existing = await db.execute(select(Device).where(Device.imei == data.imei))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Device with IMEI '{data.imei}' already exists",
        )

    device = Device(
        imei=data.imei,
        user_id=data.user_id,
        name=data.name or data.imei,
        protocol_type=data.protocol_type,
    )
    db.add(device)
    await db.flush()
    await db.refresh(device)
    return DeviceOut.model_validate(device)


async def update_device(db: AsyncSession, device_id: str, data: DeviceUpdate) -> DeviceOut:
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")

    if data.name is not None:
        device.name = data.name
    if data.protocol_type is not None:
        device.protocol_type = data.protocol_type

    await db.flush()
    await db.refresh(device)
    return DeviceOut.model_validate(device)


async def delete_device(db: AsyncSession, device_id: str) -> None:
    result = await db.execute(select(Device).where(Device.id == device_id))
    device = result.scalar_one_or_none()
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    await db.delete(device)


async def get_device_status(db: AsyncSession, imei: str, redis_client=None) -> DeviceStatusOut:
    result = await db.execute(select(Device).where(Device.imei == imei))
    device = result.scalar_one_or_none()
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")

    status_data = DeviceStatusOut(
        imei=device.imei,
        status=device.status,
        last_seen_at=device.last_seen_at,
    )

    if redis_client:
        cached = await redis_client.hgetall(f"device:status:{imei}")
        if cached:
            status_data.latitude = float(cached.get(b"lat", 0)) or None
            status_data.longitude = float(cached.get(b"lng", 0)) or None
            status_data.speed = float(cached.get(b"speed", 0)) or None
            status_data.direction = int(cached.get(b"direction", 0)) or None
            status_data.battery_level = int(cached.get(b"battery", 0)) or None
            status_data.acc_status = cached.get(b"acc", b"0") == b"1"

    return status_data
