import asyncio
import logging
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import async_session
from app.models.device import Device, DeviceLocation
from app.protocols.registry import protocol_registry
from app.protocols.base import ParsedLocation
from app.utils.redis_pubsub import publish_location, set_device_online, set_device_offline, update_device_cache
from app.utils.geo import is_valid_gps, is_zero_coordinate

logger = logging.getLogger(__name__)
settings = get_settings()


class TCPServer:
    """Async TCP server that accepts connections from GPS tracking devices."""

    def __init__(self):
        self.host = settings.TCP_SERVER_HOST
        self.port = settings.TCP_SERVER_PORT
        self._server: Optional[asyncio.AbstractServer] = None
        self._connections: dict[str, asyncio.StreamWriter] = {}  # imei → writer

    async def start(self):
        self._server = await asyncio.start_server(
            self._handle_connection, self.host, self.port
        )
        logger.info(f"TCP server listening on {self.host}:{self.port}")

    async def stop(self):
        if self._server:
            self._server.close()
            await self._server.wait_closed()
        for writer in self._connections.values():
            writer.close()
        logger.info("TCP server stopped")

    async def _handle_connection(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        peer = writer.get_extra_info("peername")
        logger.info(f"New connection from {peer}")

        imei: Optional[str] = None
        buffer = bytearray()

        try:
            while True:
                chunk = await reader.read(4096)
                if not chunk:
                    break

                buffer.extend(chunk)

                # Process complete messages from buffer
                while len(buffer) > 0:
                    parser = protocol_registry.get_default()
                    if parser is None:
                        break

                    result = await parser.parse(bytes(buffer))
                    if result is None:
                        # Incomplete message, wait for more data
                        break

                    buffer.clear()

                    imei = result.imei

                    if result.extra and result.extra.get("msg_type") == "heartbeat":
                        await self._handle_heartbeat(result, writer)
                    elif result.extra and result.extra.get("msg_type") == "register":
                        await self._handle_register(result, writer)
                    elif result.extra and result.extra.get("msg_type") == "auth":
                        await self._handle_auth(result)
                    elif result.latitude != 0 or result.longitude != 0:
                        await self._handle_location(result)
                    else:
                        # Unknown message — acknowledge
                        response = await parser.build_response(0x0001, result.imei)
                        if response:
                            writer.write(response)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Connection error for {imei or peer}: {e}")
        finally:
            if imei and imei in self._connections:
                del self._connections[imei]
                await set_device_offline(imei)
                await self._update_device_db(imei, "offline")
            writer.close()
            await writer.wait_closed()
            logger.info(f"Connection closed: {peer}")

    async def _handle_heartbeat(self, result: ParsedLocation, writer: asyncio.StreamWriter):
        parser = protocol_registry.get("JT808")
        if parser:
            response = await parser.build_response(0x8001, result.imei)
            if response:
                writer.write(response)
        await set_device_online(result.imei)
        await self._update_device_db(result.imei, "online")

    async def _handle_register(self, result: ParsedLocation, writer: asyncio.StreamWriter):
        await set_device_online(result.imei)
        await self._update_device_db(result.imei, "online")

    async def _handle_auth(self, result: ParsedLocation):
        await set_device_online(result.imei)
        await self._update_device_db(result.imei, "online")

    async def _handle_location(self, result: ParsedLocation):
        if not is_valid_gps(result.latitude, result.longitude):
            return
        if is_zero_coordinate(result.latitude, result.longitude):
            return

        await set_device_online(result.imei)

        # Cache latest status in Redis
        await update_device_cache(result.imei, {
            "lat": result.latitude,
            "lng": result.longitude,
            "speed": result.speed,
            "direction": result.direction,
            "battery": result.battery_level,
            "acc": "1" if result.acc_status else "0",
            "signal": result.signal_strength,
            "timestamp": result.timestamp or "",
        })

        # Publish to subscribers via Redis pub/sub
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
            "alarm": result.alarm_flag,
            "timestamp": result.timestamp,
        })

        # Persist to database
        await self._save_location(result)
        await self._update_device_db(result.imei, "online")

    async def _save_location(self, result: ParsedLocation):
        async with async_session() as db:
            try:
                q = select(Device).where(Device.imei == result.imei)
                device_result = await db.execute(q)
                device = device_result.scalar_one_or_none()

                if device is None:
                    return

                from geoalchemy2.elements import WKTElement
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
                    status_flag=result.status_flag,
                    raw_data={"hex": result.raw_hex, "extra": result.extra},
                )
                db.add(loc)
                await db.commit()
            except Exception as e:
                await db.rollback()
                logger.error(f"Failed to save location: {e}")

    async def _update_device_db(self, imei: str, status: str):
        async with async_session() as db:
            try:
                from datetime import datetime, timezone
                stmt = (
                    update(Device)
                    .where(Device.imei == imei)
                    .values(status=status, last_seen_at=datetime.now(timezone.utc))
                )
                await db.execute(stmt)
                await db.commit()
            except Exception as e:
                await db.rollback()
                logger.error(f"Failed to update device status: {e}")


tcp_server = TCPServer()
