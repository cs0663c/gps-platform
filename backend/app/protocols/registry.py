from typing import Dict, Optional

from app.protocols.base import BaseProtocolParser


class ProtocolRegistry:
    """Plugin-style registry for protocol parsers."""

    def __init__(self):
        self._parsers: Dict[str, BaseProtocolParser] = {}
        self._default: Optional[BaseProtocolParser] = None

    def register(self, parser: BaseProtocolParser, default: bool = False):
        self._parsers[parser.protocol_type] = parser
        if default or self._default is None:
            self._default = parser

    def get(self, protocol_type: str) -> Optional[BaseProtocolParser]:
        return self._parsers.get(protocol_type, self._default)

    def get_default(self) -> Optional[BaseProtocolParser]:
        return self._default

    def list_protocols(self) -> list[str]:
        return list(self._parsers.keys())


protocol_registry = ProtocolRegistry()
