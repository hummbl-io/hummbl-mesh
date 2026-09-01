"""Transport adapter interface and plugin registry.

Each transport (Meshtastic, BLE, AX.25, Reticulum, overlay) implements the
TransportAdapter ABC. Adapters are loaded as plugins via importlib when their
optional dependency is available.

The TransportRegistry maps transport names to adapter classes and handles
plugin discovery.
"""

from __future__ import annotations

import importlib
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator

from hummbl_mesh.umbrella.message import Message

logger = logging.getLogger(__name__)


@dataclass
class TransportCapability:
    """Describes what a transport can do — used for routing decisions."""

    name: str                         # "meshtastic", "ble", "ax25", etc.
    bandwidth_bps: int = 0            # estimated throughput (0 = unknown)
    latency_ms: float = 0.0           # estimated one-way latency
    mtu_bytes: int = 0                # max payload per message
    is_bidirectional: bool = True     # can we receive as well as send?
    is_stream: bool = False           # is this a stream transport (TCP) vs packet (LoRa)?
    is_rf: bool = False               # does this use RF (interceptable)?
    requires_license: bool = False    # does operation require a license (ham radio)?
    duty_cycle_pct: float = 100.0     # max duty cycle (LoRa: ~1% in EU)


class TransportAdapter(ABC):
    """Abstract base class for transport adapters.

    Adapters receive messages from edge nodes and yield them to the umbrella
    daemon. They also handle sending (for ACKs, revocations, etc.) but the
    primary flow is inbound: edge node → adapter → umbrella → bus.

    The adapter does NOT authenticate messages — that's the AuthManager's job.
    The adapter just moves bytes.
    """

    @abstractmethod
    def name(self) -> str:
        """Transport name (e.g., 'meshtastic', 'ble')."""

    @abstractmethod
    def capability(self) -> TransportCapability:
        """Return this transport's capability descriptor."""

    @abstractmethod
    def start(self) -> None:
        """Start the transport — open serial ports, connect to devices, etc."""

    @abstractmethod
    def stop(self) -> None:
        """Stop the transport — close connections, release resources."""

    @abstractmethod
    def receive(self, timeout: float = 0.0) -> Message | None:
        """Try to receive a message. Returns None if nothing available.

        If timeout > 0, block up to that many seconds.
        If timeout == 0, return immediately (non-blocking).
        """

    @abstractmethod
    def send(self, msg: Message) -> bool:
        """Send a message via this transport. Returns True on success."""

    @abstractmethod
    def is_connected(self) -> bool:
        """Is the transport connected and ready to send/receive?"""

    def discover_peers(self) -> list[str]:
        """Discover available peers on this transport. Override if supported."""
        return []


class TransportRegistry:
    """Registry of available transport adapters.

    Adapters are registered by name. The registry handles plugin loading
    via importlib — if a transport's optional dependency is not installed,
    it's marked as unavailable but doesn't crash.
    """

    # Built-in adapter modules: name → module path
    _BUILTIN_ADAPTORS: dict[str, str] = {
        "meshtastic": "hummbl_mesh.umbrella.adapters.meshtastic_adapter",
        "ble": "hummbl_mesh.umbrella.adapters.ble_adapter",
        "ax25": "hummbl_mesh.umbrella.adapters.ax25_adapter",
        "reticulum": "hummbl_mesh.umbrella.adapters.reticulum_adapter",
        "overlay": "hummbl_mesh.umbrella.adapters.overlay_adapter",
        "usb": "hummbl_mesh.umbrella.adapters.usb_adapter",
    }

    def __init__(self) -> None:
        self._adapters: dict[str, TransportAdapter] = {}
        self._available: dict[str, bool] = {}
        self._factories: dict[str, Callable[..., TransportAdapter]] = {}

    def register(self, name: str, factory: Callable[..., TransportAdapter]) -> None:
        """Register a transport adapter factory."""
        self._factories[name] = factory

    def load(self, name: str, **kwargs: Any) -> TransportAdapter | None:
        """Load and instantiate a transport adapter by name.

        Returns None if the adapter's dependency is not available.
        """
        if name in self._adapters:
            return self._adapters[name]

        # Try registered factory first
        if name in self._factories:
            try:
                adapter = self._factories[name](**kwargs)
                self._adapters[name] = adapter
                self._available[name] = True
                return adapter
            except Exception as e:
                logger.warning("failed to load transport %s: %s", name, e)
                self._available[name] = False
                return None

        # Try builtin adapter module
        module_path = self._BUILTIN_ADAPTORS.get(name)
        if not module_path:
            logger.warning("unknown transport: %s", name)
            self._available[name] = False
            return None

        try:
            module = importlib.import_module(module_path)
            factory = getattr(module, "create_adapter")
            adapter = factory(**kwargs)
            self._adapters[name] = adapter
            self._available[name] = True
            return adapter
        except ImportError as e:
            logger.info("transport %s not available (missing dependency): %s", name, e)
            self._available[name] = False
            return None
        except Exception as e:
            logger.warning("failed to load transport %s: %s", name, e)
            self._available[name] = False
            return None

    def is_available(self, name: str) -> bool:
        return self._available.get(name, False)

    def loaded_adapters(self) -> Iterator[tuple[str, TransportAdapter]]:
        for name, adapter in self._adapters.items():
            yield name, adapter

    def unload(self, name: str) -> None:
        adapter = self._adapters.pop(name, None)
        if adapter:
            try:
                adapter.stop()
            except Exception as e:
                logger.warning("error stopping transport %s: %s", name, e)
        self._available.pop(name, None)
