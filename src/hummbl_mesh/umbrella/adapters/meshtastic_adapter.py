"""Meshtastic transport adapter.

Wraps the `meshtastic` Python library to receive messages from Meshtastic
LoRa nodes. The adapter connects to a Meshtastic device via serial or TCP
and receives text messages, which it parses into umbrella Message objects.

Optional dependency: pip install meshtastic>=2.3.0

The Meshtastic app on Android/iOS exposes a TCP interface on port 4403
when "Enable TCP Interface" is turned on in settings. This lets the umbrella
daemon on Delta connect to a phone's Meshtastic node over Tailscale without
any USB hardware.
"""

from __future__ import annotations

import json
import logging
import time
from queue import Empty, Queue
from typing import Any

from hummbl_mesh.umbrella.message import Message
from hummbl_mesh.umbrella.transport import TransportAdapter, TransportCapability

logger = logging.getLogger(__name__)

# Meshtastic text message port number for our app
# Using a custom port to avoid colliding with the default Meshtastic chat
UMBRELLA_PORT_NUM = 264  # high port, unlikely to collide


class MeshtasticAdapter(TransportAdapter):
    """Transport adapter for Meshtastic LoRa nodes.

    Connects via TCP (for phone-based nodes) or serial (for USB-connected nodes).
    Receives text messages on a custom port and parses them as JSON-encoded
    umbrella Messages.
    """

    def __init__(
        self,
        host: str = "",
        port: int = 4403,
        serial_device: str = "",
        receive_port: int = UMBRELLA_PORT_NUM,
    ) -> None:
        self._host = host
        self._port = port
        self._serial_device = serial_device
        self._receive_port = receive_port
        self._interface: Any = None
        self._connected = False
        self._rx_queue: Queue[Message] = Queue()
        self._on_receive: Any = None

    def name(self) -> str:
        return "meshtastic"

    def capability(self) -> TransportCapability:
        return TransportCapability(
            name="meshtastic",
            bandwidth_bps=34,         # ~250 bytes per 60s duty cycle ≈ 34 bps
            latency_ms=2000,          # 2s typical LoRa propagation
            mtu_bytes=237,            # Meshtastic max payload
            is_bidirectional=True,
            is_stream=False,
            is_rf=True,
            requires_license=False,   # LoRa uses ISM bands, no license needed
            duty_cycle_pct=1.0,       # 1% duty cycle in most regions
        )

    def start(self) -> None:
        """Connect to the Meshtastic node."""
        try:
            import meshtastic.serial_interface
            import meshtastic.tcp_interface
            from meshtastic import portnums_pb2
        except ImportError as e:
            raise ImportError(
                "meshtastic package not installed. Install with: pip install meshtastic"
            ) from e

        if self._host:
            # TCP connection (phone over Tailscale)
            logger.info("connecting to Meshtastic node at %s:%d", self._host, self._port)
            self._interface = meshtastic.tcp_interface.TCPInterface(
                self._host, portNum=self._port
            )
        elif self._serial_device:
            # Serial connection (USB LoRa dongle)
            logger.info("connecting to Meshtastic node at %s", self._serial_device)
            self._interface = meshtastic.serial_interface.SerialInterface(
                self._serial_device
            )
        else:
            # Auto-detect first available serial device
            logger.info("auto-detecting Meshtastic serial device")
            self._interface = meshtastic.serial_interface.SerialInterface()

        # Subscribe to receive messages on our port
        self._interface._onReceive = self._on_meshtastic_receive
        self._connected = True
        logger.info("Meshtastic adapter connected")

    def stop(self) -> None:
        """Disconnect from the Meshtastic node."""
        if self._interface:
            try:
                self._interface.close()
            except Exception as e:
                logger.warning("error closing Meshtastic interface: %s", e)
            self._interface = None
        self._connected = False

    def receive(self, timeout: float = 0.0) -> Message | None:
        """Try to receive a message from the queue."""
        try:
            return self._rx_queue.get(block=(timeout > 0), timeout=timeout if timeout > 0 else 0.001)
        except Empty:
            return None

    def send(self, msg: Message) -> bool:
        """Send a message via Meshtastic.

        Note: Meshtastic MTU is 237 bytes. Messages larger than this will fail.
        The umbrella should use Meshtastic only for small, urgent messages.
        """
        if not self._connected or not self._interface:
            return False

        payload = msg.to_json().encode()
        if len(payload) > self.capability().mtu_bytes:
            logger.warning("message too large for Meshtastic (%d > %d bytes)",
                          len(payload), self.capability().mtu_bytes)
            return False

        try:
            # Broadcast to all nodes — Meshtastic doesn't have direct addressing
            # in the same way as DemosMesh. The recipient filters on content.
            self._interface.sendText(
                payload.decode(),
                portNum=UMBRELLA_PORT_NUM,
            )
            return True
        except Exception as e:
            logger.warning("Meshtastic send failed: %s", e)
            return False

    def is_connected(self) -> bool:
        return self._connected and self._interface is not None

    def discover_peers(self) -> list[str]:
        """Return list of known Meshtastic node IDs."""
        if not self._connected or not self._interface:
            return []
        try:
            nodes = self._interface.nodes
            return [str(n) for n in nodes.keys()]
        except Exception:
            return []

    def _on_meshtastic_receive(self, packet: Any) -> None:
        """Callback when a Meshtastic packet arrives."""
        try:
            # Extract text payload
            decoded = packet.get("decoded", {})
            port_num = decoded.get("portnum", "")
            if port_num != str(UMBRELLA_PORT_NUM):
                return  # Not our port

            text = decoded.get("text", "")
            if not text:
                return

            # Parse as umbrella Message JSON
            msg = Message.from_json(text)

            # Fill in node_id from Meshtastic sender if not set
            if not msg.node_id:
                from_id = packet.get("from", 0)
                msg.node_id = f"!{from_id:08x}"

            self._rx_queue.put(msg)
            logger.debug("received Meshtastic message from %s", msg.node_id)

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning("failed to parse Meshtastic message: %s", e)


def create_adapter(**kwargs: Any) -> MeshtasticAdapter:
    """Factory function for the TransportRegistry."""
    return MeshtasticAdapter(**kwargs)
