import json
import redis.asyncio as aioredis
from app.core.config import get_settings

settings = get_settings()
_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
    return _redis


async def publish_location(imei: str, data: dict) -> None:
    r = await get_redis()
    channel = f"realtime:{imei}"
    await r.publish("realtime:all", json.dumps({"imei": imei, **data}))
    await r.publish(channel, json.dumps(data))


async def update_device_cache(imei: str, data: dict) -> None:
    r = await get_redis()
    await r.hset(f"device:status:{imei}", mapping=data)
    await r.expire(f"device:status:{imei}", 300)


async def set_device_online(imei: str) -> None:
    r = await get_redis()
    await r.hset(f"device:status:{imei}", "status", "online")
    await r.expire(f"device:status:{imei}", 300)


async def set_device_offline(imei: str) -> None:
    r = await get_redis()
    await r.hset(f"device:status:{imei}", "status", "offline")


async def subscribe_channel(channel: str):
    r = await get_redis()
    pubsub = r.pubsub()
    await pubsub.subscribe(channel)
    return pubsub
