"""Overlay network transport adapter — for Yggdrasil, Briar, Scuttlebutt.

These are software-only overlay networks that run over existing internet.
No RF hardware needed. Useful for censorship-resistant comms when internet
is available but specific services are blocked.

Not yet implemented — placeholder.
"""

from __future__ import annotations

import logging
from typing import Any

from hummbl_mesh.umbrella.message import Message
from hummbl_mesh.umbrella.transport import TransportAdapter, TransportCapability

logger = logging.getLogger(__name__)


class OverlayAdapter(TransportAdapter):
    """Overlay network adapter — stub for future implementation."""

    def __init__(self, overlay_type: str = "yggdrasil", **kwargs: Any) -> None:
        self._overlay_type = overlay_type
        self._connected = False

    def name(self) -> str:
        return f"overlay-{self._overlay_type}"

    def capability(self) -> TransportCapability:
        return TransportCapability(
            name=self.name(),
            bandwidth_bps=1_000_000,  # depends on underlying internet
            latency_ms=50,
            mtu_bytes=65535,
            is_bidirectional=True,
            is_stream=True,
            is_rf=False,
            requires_license=False,
            duty_cycle_pct=100.0,
        )

    def start(self) -> None:
        raise NotImplementedError(f"overlay adapter ({self._overlay_type}) not yet implemented")

    def stop(self) -> None:
        self._connected = False

    def receive(self, timeout: float = 0.0) -> Message | None:
        return None

    def send(self, msg: Message) -> bool:
        return False

    def is_connected(self) -> bool:
        return self._connected


def create_adapter(**kwargs: Any) -> OverlayAdapter:
    return OverlayAdapter(**kwargs)
