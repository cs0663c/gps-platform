import asyncio
import json
import logging
from typing import Optional

from app.core.config import get_settings
from app.core.database import async_session
from app.models.device import Device, DeviceLocation
from app.protocols.mqtt_parser import MQTTParser
from app.utils.redis_pubsub import publish_location, set_device_online, update_device_cache
from app.utils.geo import is_valid_gps, is_zero_coordinate

logger = logging.getLogger(__name__)
settings = get_settings()


class MQTTClientManager:
    """
    MQTT client that connects to an external broker to receive device data.

    Uses a simplified approach: subscribes to a wildcard topic and parses
    incoming messages using the MQTT protocol parser.
    """

    def __init__(self):
        self.host = settings.MQTT_BROKER_HOST
        self.port = settings.MQTT_BROKER_PORT
        self.topic_prefix = settings.MQTT_TOPIC_PREFIX
        self._client = None
        self._parser = MQTTParser()

    async def start(self):
        try:
            import paho.mqtt.client as mqtt

            self._client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            self._client.on_connect = self._on_connect
            self._client.on_message = self._on_message

            self._client.connect_async(self.host, self.port)
            self._client.loop_start()
            logger.info(f"MQTT client connecting to {self.host}:{self.port}")
        except ImportError:
            logger.warning("paho-mqtt not installed, MQTT client disabled")
        except Exception as e:
            logger.warning(f"MQTT client unavailable: {e}")

    async def stop(self):
        if self._client:
            self._client.loop_stop()
            self._client.disconnect()
        logger.info("MQTT client stopped")

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        topic = f"{self.topic_prefix}/#"
        client.subscribe(topic)
        logger.info(f"MQTT subscribed to {topic}")

    def _on_message(self, client, userdata, msg):
        try:
            asyncio.create_task(self._process_message(msg.topic, msg.payload))
        except Exception as e:
            logger.error(f"MQTT message error: {e}")

    async def _process_message(self, topic: str, payload: bytes):
        result = await self._parser.parse(payload)
        if result is None or result.imei == "":
            return

        if not is_valid_gps(result.latitude, result.longitude):
            return
        if is_zero_coordinate(result.latitude, result.longitude):
            return

        await set_device_online(result.imei)
        await update_device_cache(result.imei, {
            "lat": result.latitude,
            "lng": result.longitude,
            "speed": result.speed,
            "direction": result.direction,
            "battery": result.battery_level,
            "acc": "1" if result.acc_status else "0",
            "signal": result.signal_strength,
        })

        await publish_location(result.imei, {
            "lat": result.latitude,
            "lng": result.longitude,
            "speed": result.speed,
            "direction": result.direction,
            "altitude": result.altitude,
            "acc": result.acc_status,
            "battery": result.battery_level,
            "signal": result.signal_strength,
            "mileage": result.mileage,
        })

        await self._save_location(result)

    async def _save_location(self, result):
        async with async_session() as db:
            try:
                q = __import__("sqlalchemy").select(Device).where(Device.imei == result.imei)
                device_result = await db.execute(q)
                device = device_result.scalar_one_or_none()
                if device is None:
                    return

                from geoalchemy2.elements import WKTElement
                from sqlalchemy import update
                from datetime import datetime, timezone

                point = WKTElement(f"POINT({result.longitude} {result.latitude})", srid=4326)

                loc = DeviceLocation(
                    device_id=device.id,
                    location=point,
                    speed=result.speed,
                    direction=result.direction,
                    altitude=result.altitude,
                    acc_status=result.acc_status,
                    battery_level=result.battery_level,
                    signal_strength=result.signal_strength,
                    mileage=result.mileage,
                    alarm_flag=result.alarm_flag,
                    raw_data=result.extra,
                )
                db.add(loc)

                stmt = (
                    update(Device)
                    .where(Device.imei == result.imei)
                    .values(status="online", last_seen_at=datetime.now(timezone.utc))
                )
                await db.execute(stmt)
                await db.commit()
            except Exception as e:
                await db.rollback()
                logger.error(f"MQTT save location error: {e}")


mqtt_client = MQTTClientManager()
