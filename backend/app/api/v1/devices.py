from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.device import DeviceCreate, DeviceUpdate, DeviceOut, DeviceStatusOut
from app.services.device_service import (
    get_devices,
    create_device,
    update_device,
    delete_device,
    get_device_status,
)
from app.utils.redis_pubsub import get_redis

router = APIRouter(prefix="/devices")


@router.get("")
async def list_devices(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    devices, total = await get_devices(
        db, current_user.id, current_user.role, page, page_size, search, status
    )
    return {
        "items": devices,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("", response_model=DeviceOut, status_code=status.HTTP_201_CREATED)
async def add_device(
    data: DeviceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await create_device(db, data)


@router.put("/{device_id}", response_model=DeviceOut)
async def edit_device(
    device_id: str,
    data: DeviceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await update_device(db, device_id, data)


@router.delete("/{device_id}")
async def remove_device(
    device_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await delete_device(db, device_id)
    return {"message": "Device deleted successfully"}


@router.get("/{imei}/status", response_model=DeviceStatusOut)
async def device_status(
    imei: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    redis_client = await get_redis()
    return await get_device_status(db, imei, redis_client)
