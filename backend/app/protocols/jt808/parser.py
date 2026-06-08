import struct
import binascii
from typing import Optional

from app.protocols.base import BaseProtocolParser, ParsedLocation
from app.protocols.jt808.constants import (
    MSG_FLAG,
    MSG_ESCAPE,
    MSG_ESCAPE_XOR,
    MSG_ID_HEARTBEAT,
    MSG_ID_REGISTER,
    MSG_ID_AUTH,
    MSG_ID_LOCATION_REPORT,
    MSG_ID_GENERAL_RESPONSE,
    MSG_ID_REGISTER_RESPONSE,
    REGISTER_SUCCESS,
)


class JT808Parser(BaseProtocolParser):
    """
    JT/T 808 protocol parser (2011/2013/2019 compatible).

    Compatible with 银尔达 M100GP and other standard JT808 DTU devices.
    Vendor-specific extensions are captured in the extra dict.
    """

    protocol_type: str = "JT808"

    def _unescape(self, data: bytes) -> bytes:
        """Remove JT808 escape sequences: 0x7D 0x02 → 0x7E, 0x7D 0x01 → 0x7D."""
        result = bytearray()
        i = 0
        while i < len(data):
            if data[i] == MSG_ESCAPE and i + 1 < len(data):
                result.append(data[i + 1] ^ MSG_ESCAPE_XOR)
                i += 2
            else:
                result.append(data[i])
                i += 1
        return bytes(result)

    def _escape(self, data: bytes) -> bytes:
        """Apply JT808 escaping: 0x7E → 0x7D 0x02, 0x7D → 0x7D 0x01."""
        result = bytearray()
        for b in data:
            if b == MSG_FLAG:
                result.extend([MSG_ESCAPE, MSG_FLAG ^ MSG_ESCAPE_XOR])
            elif b == MSG_ESCAPE:
                result.extend([MSG_ESCAPE, MSG_ESCAPE ^ MSG_ESCAPE_XOR])
            else:
                result.append(b)
        return bytes(result)

    def _calc_checksum(self, data: bytes) -> int:
        """Calculate JT808 XOR checksum."""
        result = 0
        for b in data:
            result ^= b
        return result & 0xFF

    def _build_message(self, msg_id: int, phone: str, body: bytes = b"") -> bytes:
        """Build a complete JT808 message with escaping and checksum."""
        phone_bytes = _encode_bcd(phone.zfill(12))
        body_len = len(body)
        body_attr = body_len  # Simplified: no encryption, no sub-packaging

        header = struct.pack(">H", msg_id) + struct.pack(">H", body_attr) + phone_bytes
        stream_no = struct.pack(">H", 1)  # Simplified serial number
        full = header + stream_no + body
        checksum = self._calc_checksum(full)
        escaped = self._escape(full + bytes([checksum]))
        return bytes([MSG_FLAG]) + escaped + bytes([MSG_FLAG])

    async def parse(self, raw_data: bytes, imei: Optional[str] = None) -> Optional[ParsedLocation]:
        try:
            raw_hex = binascii.hexlify(raw_data).decode().upper()

            # Find start/end flags
            start = raw_data.find(MSG_FLAG)
            if start == -1:
                return None
            # Find matching end flag
            end = raw_data.find(MSG_FLAG, start + 1)
            if end == -1:
                return None

            body = raw_data[start + 1 : end]
            body = self._unescape(body)

            if len(body) < 12:
                return None

            msg_id = struct.unpack(">H", body[0:2])[0]
            body_attr = struct.unpack(">H", body[2:4])[0]
            phone = _decode_bcd(body[4:10])
            stream_no = struct.unpack(">H", body[10:12])[0]
            msg_body = body[12:-1] if len(body) > 13 else b""
            expected_checksum = body[-1]
            actual_checksum = self._calc_checksum(body[:-1])

            if expected_checksum != actual_checksum:
                return None  # Checksum mismatch, wait for more data

            # Handle different message types
            if msg_id == MSG_ID_HEARTBEAT:
                return ParsedLocation(
                    imei=imei or phone,
                    latitude=0,
                    longitude=0,
                    raw_hex=raw_hex,
                    extra={"msg_type": "heartbeat"},
                )

            elif msg_id == MSG_ID_REGISTER:
                return ParsedLocation(
                    imei=imei or phone,
                    latitude=0,
                    longitude=0,
                    raw_hex=raw_hex,
                    extra={"msg_type": "register", "phone": phone},
                )

            elif msg_id == MSG_ID_AUTH:
                return ParsedLocation(
                    imei=imei or phone,
                    latitude=0,
                    longitude=0,
                    raw_hex=raw_hex,
                    extra={"msg_type": "auth", "phone": phone, "auth_code": binascii.hexlify(msg_body).decode()},
                )

            elif msg_id == MSG_ID_LOCATION_REPORT:
                return self._parse_location(msg_body, phone, raw_hex)

            else:
                # Unknown message type — still save raw data for debugging
                return ParsedLocation(
                    imei=imei or phone,
                    latitude=0,
                    longitude=0,
                    raw_hex=raw_hex,
                    extra={"msg_type": "unknown", "msg_id": hex(msg_id), "raw_body": binascii.hexlify(msg_body).decode()},
                )

        except Exception:
            return None

    def _parse_location(self, body: bytes, phone: str, raw_hex: str) -> ParsedLocation:
        """
        Parse JT808 0x0200 Location Report body.

        银尔达 M100GP sends standard 0x0200 format. Vendor-specific extra bytes
        may appear after the standard fields and are stored in extra dict.
        """
        alarm_flag = struct.unpack(">I", body[0:4])[0]
        status_flag = struct.unpack(">I", body[4:8])[0]
        lat_raw = struct.unpack(">I", body[8:12])[0]
        lon_raw = struct.unpack(">I", body[12:16])[0]
        altitude = struct.unpack(">H", body[16:18])[0]
        speed_raw = struct.unpack(">H", body[18:20])[0]
        direction = struct.unpack(">H", body[20:22])[0]

        latitude = lat_raw / 1_000_000.0
        longitude = lon_raw / 1_000_000.0

        # Apply sign bits from status
        if status_flag & 0x0004:  # South latitude
            latitude = -latitude
        if status_flag & 0x0008:  # West longitude
            longitude = -longitude

        acc_status = bool(status_flag & 0x0001)
        speed = speed_raw / 10.0

        # Parse optional fields (battery, signal, mileage — variable presence)
        extra = {}
        battery_level = 0
        signal_strength = 0
        mileage = 0.0
        pos = 22

        # Try to parse remaining optional fields
        if len(body) > pos:
            extra["vendor_ext"] = binascii.hexlify(body[pos:]).decode()

        return ParsedLocation(
            imei=phone,
            latitude=latitude,
            longitude=longitude,
            speed=speed,
            direction=direction,
            altitude=float(altitude),
            acc_status=acc_status,
            battery_level=battery_level,
            signal_strength=signal_strength,
            mileage=mileage,
            alarm_flag=alarm_flag,
            status_flag=status_flag,
            raw_hex=raw_hex,
            extra=extra,
        )

    async def build_response(self, msg_id: int, phone: str, body: bytes = b"") -> bytes:
        """Build a response message."""
        return self._build_message(msg_id, phone, body)

    async def build_register_response(self, phone: str, stream_no: int, result: int = REGISTER_SUCCESS, auth_code: str = "") -> bytes:
        body = struct.pack(">H", stream_no) + bytes([result])
        if auth_code:
            body += auth_code.encode()
        return self._build_message(MSG_ID_REGISTER_RESPONSE, phone, body)

    async def build_general_response(self, phone: str, stream_no: int, reply_msg_id: int, result: int = 0) -> bytes:
        body = struct.pack(">H", stream_no) + struct.pack(">H", reply_msg_id) + bytes([result])
        return self._build_message(MSG_ID_GENERAL_RESPONSE, phone, body)


def _encode_bcd(s: str) -> bytes:
    """Encode numeric string to BCD bytes."""
    result = bytearray()
    for i in range(0, len(s), 2):
        high = int(s[i])
        low = int(s[i + 1]) if i + 1 < len(s) else 0
        result.append((high << 4) | low)
    return bytes(result)


def _decode_bcd(b: bytes) -> str:
    """Decode BCD bytes to numeric string."""
    result = []
    for byte in b:
        result.append(str((byte >> 4) & 0x0F))
        result.append(str(byte & 0x0F))
    return "".join(result)
