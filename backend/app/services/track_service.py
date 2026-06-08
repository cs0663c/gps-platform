from datetime import datetime

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from geoalchemy2.functions import ST_AsText

from app.models.device import DeviceLocation
from app.schemas.track import TrackPoint, TrackResponse


async def get_track(
    db: AsyncSession,
    device_id: str,
    start_time: datetime,
    end_time: datetime,
    limit: int = 5000,
) -> TrackResponse:
    query = (
        select(
            DeviceLocation,
            ST_AsText(DeviceLocation.location).label("loc_text"),
        )
        .where(DeviceLocation.device_id == device_id)
        .where(DeviceLocation.timestamp >= start_time)
        .where(DeviceLocation.timestamp <= end_time)
        .order_by(DeviceLocation.timestamp.asc())
        .limit(limit)
    )

    result = await db.execute(query)
    rows = result.all()

    points: list[TrackPoint] = []
    for row, loc_text in rows:
        lon, lat = _parse_point(loc_text)
        points.append(
            TrackPoint(
                latitude=lat,
                longitude=lon,
                speed=float(row.speed or 0),
                direction=int(row.direction or 0),
                altitude=float(row.altitude or 0),
                acc_status=bool(row.acc_status),
                battery_level=int(row.battery_level or 0),
                timestamp=row.timestamp,
            )
        )

    return TrackResponse(device_id=device_id, points=points, total_count=len(points))


def _parse_point(wkt: str) -> tuple[float, float]:
    """Parse 'POINT(116.4 39.9)' → (lon, lat)."""
    try:
        coords = wkt.replace("POINT(", "").replace(")", "")
        lon_str, lat_str = coords.split()
        return float(lon_str), float(lat_str)
    except (ValueError, AttributeError):
        return 0.0, 0.0
