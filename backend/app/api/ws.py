import json
import logging
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy import select

from app.core.deps import decode_access_token
from app.core.database import async_session
from app.models.user import User
from app.utils.redis_pubsub import get_redis

logger = logging.getLogger(__name__)
router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active: dict[str, list[WebSocket]] = {}  # user_id → [ws]
        self.ws_user_map: dict[WebSocket, str] = {}

    async def connect(self, ws: WebSocket, user_id: str):
        await ws.accept()
        if user_id not in self.active:
            self.active[user_id] = []
        self.active[user_id].append(ws)
        self.ws_user_map[ws] = user_id
        logger.info(f"WebSocket connected: user={user_id}, total_user_conns={len(self.active[user_id])}")

    def disconnect(self, ws: WebSocket):
        user_id = self.ws_user_map.pop(ws, None)
        if user_id and user_id in self.active:
            self.active[user_id].remove(ws)
            if not self.active[user_id]:
                del self.active[user_id]
            logger.info(f"WebSocket disconnected: user={user_id}")

    async def send_to_user(self, user_id: str, data: dict):
        for ws in self.active.get(user_id, []):
            try:
                await ws.send_json(data)
            except Exception:
                pass


manager = ConnectionManager()


async def broadcast_redis_to_ws():
    """Background task: subscribe to Redis pub/sub and forward to WebSocket clients."""
    redis = await get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe("realtime:all")

    async for message in pubsub.listen():
        if message["type"] != "message":
            continue

        try:
            data = json.loads(message["data"])
        except json.JSONDecodeError:
            continue

        imei = data.get("imei", "")

        # Find which users have this device
        async with async_session() as db:
            result = await db.execute(
                select(Device).where(Device.imei == imei)
            )
            device = result.scalar_one_or_none()
            if device is None:
                continue
            user_id = device.user_id

        await manager.send_to_user(user_id, {
            "type": "location_update",
            "data": data,
        })


# Need to import Device here for the query
from app.models.device import Device


@router.websocket("/realtime")
async def websocket_realtime(ws: WebSocket, token: str = Query(...)):
    payload = decode_access_token(token)
    if payload is None:
        await ws.close(code=4001, reason="Invalid token")
        return

    user_id = payload.get("sub")
    if user_id is None:
        await ws.close(code=4001, reason="Invalid token")
        return

    await manager.connect(ws, user_id)

    try:
        while True:
            # Keep connection alive, receive client messages (e.g., ping)
            data = await ws.receive_text()
            if data == "ping":
                await ws.send_text("pong")
    except WebSocketDisconnect:
        manager.disconnect(ws)
