from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ParsedLocation:
    """Normalized location data from any protocol parser."""

    imei: str
    latitude: float
    longitude: float
    speed: float = 0.0
    direction: int = 0
    altitude: float = 0.0
    acc_status: bool = False
    battery_level: int = 0
    signal_strength: int = 0
    mileage: float = 0.0
    alarm_flag: int = 0
    status_flag: int = 0
    timestamp: Optional[str] = None
    raw_hex: str = ""
    extra: dict = field(default_factory=dict)


class BaseProtocolParser(ABC):
    """
    Abstract protocol parser interface.
    Implement this to add support for new device protocols.
    """

    protocol_type: str = "unknown"

    @abstractmethod
    async def parse(self, raw_data: bytes, imei: Optional[str] = None) -> Optional[ParsedLocation]:
        """Parse raw binary data into a ParsedLocation. Returns None if data is incomplete/invalid."""

    @abstractmethod
    async def build_response(self, result: ParsedLocation) -> Optional[bytes]:
        """Build an acknowledgment/response to send back to the device."""

    async def identify(self, raw_data: bytes) -> bool:
        """Check whether this parser can handle the given data. Default: always True."""
        return True
