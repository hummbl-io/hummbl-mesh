"""AX.25 packet radio transport adapter — stub.

Optional dependency: pip install pyserial>=3.5 (for KISS TNC interface)
Requires: Ham radio license for transmission.
Not yet implemented — placeholder for future AX.25/APRS support.
"""

from __future__ import annotations

import logging
from typing import Any

from hummbl_mesh.umbrella.message import Message
from hummbl_mesh.umbrella.transport import TransportAdapter, TransportCapability

logger = logging.getLogger(__name__)


class AX25Adapter(TransportAdapter):
    """AX.25 packet radio adapter — stub for future implementation."""

    def __init__(self, **kwargs: Any) -> None:
        self._connected = False

    def name(self) -> str:
        return "ax25"

    def capability(self) -> TransportCapability:
        return TransportCapability(
            name="ax25",
            bandwidth_bps=1200,    # 1200 baud typical VHF packet
            latency_ms=500,
            mtu_bytes=256,         # AX.25 max packet
            is_bidirectional=True,
            is_stream=False,
            is_rf=True,
            requires_license=True,  # Ham radio license required
            duty_cycle_pct=100.0,
        )

    def start(self) -> None:
        raise NotImplementedError("AX.25 adapter not yet implemented")

    def stop(self) -> None:
        self._connected = False

    def receive(self, timeout: float = 0.0) -> Message | None:
        return None

    def send(self, msg: Message) -> bool:
        return False

    def is_connected(self) -> bool:
        return self._connected


def create_adapter(**kwargs: Any) -> AX25Adapter:
    return AX25Adapter(**kwargs)
