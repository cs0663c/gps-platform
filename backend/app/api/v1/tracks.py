from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services.track_service import get_track

router = APIRouter(prefix="/tracks")


@router.get("")
async def query_tracks(
    device_id: str = Query(...),
    start_time: datetime = Query(...),
    end_time: datetime = Query(...),
    limit: int = Query(default=5000, le=10000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_track(db, device_id, start_time, end_time, limit)
