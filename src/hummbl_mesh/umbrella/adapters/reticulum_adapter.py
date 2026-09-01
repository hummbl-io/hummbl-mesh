"""Reticulum transport adapter — stub.

Optional dependency: pip install rns>=0.9.0
Reticulum abstracts over LoRa, Serial, TCP, UDP, RNode, and AX.25 KISS.
Not yet implemented — placeholder for future Reticulum support.
"""

from __future__ import annotations

import logging
from typing import Any

from hummbl_mesh.umbrella.message import Message
from hummbl_mesh.umbrella.transport import TransportAdapter, TransportCapability

logger = logging.getLogger(__name__)


class ReticulumAdapter(TransportAdapter):
    """Reticulum transport adapter — stub for future implementation."""

    def __init__(self, **kwargs: Any) -> None:
        self._connected = False

    def name(self) -> str:
        return "reticulum"

    def capability(self) -> TransportCapability:
        return TransportCapability(
            name="reticulum",
            bandwidth_bps=0,       # depends on underlying interface
            latency_ms=0,
            mtu_bytes=500,         # Reticulum default
            is_bidirectional=True,
            is_stream=False,
            is_rf=False,           # depends on interface — set per-config
            requires_license=False,
            duty_cycle_pct=100.0,
        )

    def start(self) -> None:
        raise NotImplementedError("Reticulum adapter not yet implemented")

    def stop(self) -> None:
        self._connected = False

    def receive(self, timeout: float = 0.0) -> Message | None:
        return None

    def send(self, msg: Message) -> bool:
        return False

    def is_connected(self) -> bool:
        return self._connected


def create_adapter(**kwargs: Any) -> ReticulumAdapter:
    return ReticulumAdapter(**kwargs)
