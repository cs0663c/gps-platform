import json
import binascii
from typing import Optional

from app.protocols.base import BaseProtocolParser, ParsedLocation


class MQTTParser(BaseProtocolParser):
    """
    Generic MQTT protocol parser.

    Expects JSON payloads with standard GPS fields.
    Handles common MQTT device formats from various manufacturers.
    """

    protocol_type: str = "MQTT"

    async def parse(self, raw_data: bytes, imei: Optional[str] = None) -> Optional[ParsedLocation]:
        try:
            payload = json.loads(raw_data.decode("utf-8", errors="replace"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None

        lat = payload.get("lat") or payload.get("latitude") or 0
        lng = payload.get("lng") or payload.get("longitude") or 0

        return ParsedLocation(
            imei=imei or payload.get("imei", ""),
            latitude=float(lat),
            longitude=float(lng),
            speed=float(payload.get("speed", 0)),
            direction=int(payload.get("direction", 0) or payload.get("course", 0)),
            altitude=float(payload.get("altitude", 0)),
            acc_status=bool(payload.get("acc", False)),
            battery_level=int(payload.get("battery", 0) or payload.get("battery_level", 0)),
            signal_strength=int(payload.get("signal", 0) or payload.get("csq", 0)),
            mileage=float(payload.get("mileage", 0)),
            alarm_flag=int(payload.get("alarm", 0)),
            raw_hex=binascii.hexlify(raw_data).decode().upper(),
            extra={"raw_payload": payload},
        )

    async def build_response(self, result: ParsedLocation) -> Optional[bytes]:
        return json.dumps({"status": "ok"}).encode()
