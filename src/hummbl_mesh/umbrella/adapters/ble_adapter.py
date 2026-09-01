"""BLE (Bluetooth Low Energy) transport adapter — stub.

Optional dependency: pip install bleak>=0.21.0
Not yet implemented — placeholder for future BLE mesh support.
"""

from __future__ import annotations

import logging
from typing import Any

from hummbl_mesh.umbrella.message import Message
from hummbl_mesh.umbrella.transport import TransportAdapter, TransportCapability

logger = logging.getLogger(__name__)


class BLEAdapter(TransportAdapter):
    """BLE transport adapter — stub for future implementation."""

    def __init__(self, **kwargs: Any) -> None:
        self._connected = False

    def name(self) -> str:
        return "ble"

    def capability(self) -> TransportCapability:
        return TransportCapability(
            name="ble",
            bandwidth_bps=1000,    # BLE mesh ~1 kbps effective
            latency_ms=100,
            mtu_bytes=20,          # BLE mesh MTU is very small
            is_bidirectional=True,
            is_stream=False,
            is_rf=True,
            requires_license=False,
            duty_cycle_pct=100.0,
        )

    def start(self) -> None:
        raise NotImplementedError("BLE adapter not yet implemented")

    def stop(self) -> None:
        self._connected = False

    def receive(self, timeout: float = 0.0) -> Message | None:
        return None

    def send(self, msg: Message) -> bool:
        return False

    def is_connected(self) -> bool:
        return self._connected


def create_adapter(**kwargs: Any) -> BLEAdapter:
    return BLEAdapter(**kwargs)
