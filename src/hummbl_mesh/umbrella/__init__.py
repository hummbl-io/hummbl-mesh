"""hummbl_mesh.umbrella — Transport-agnostic relay daemon for decentralized comms.

The umbrella sits between radio/overlay transports and the coordination bus.
It receives signed messages from edge nodes via any transport, authenticates
them, and forwards to the bus bridge via HTTP when available, buffering when not.

Core is stdlib-only. Transport adapters are plugins loaded via importlib when
their dependency is available.
"""

from hummbl_mesh.umbrella.message import Message, MessagePriority, PeerClass
from hummbl_mesh.umbrella.config import UmbrellaConfig, NodeConfig
from hummbl_mesh.umbrella.auth import AuthManager
from hummbl_mesh.umbrella.buffer import MessageBuffer
from hummbl_mesh.umbrella.bus_forwarder import BusForwarder
from hummbl_mesh.umbrella.transport import TransportAdapter, TransportRegistry

__all__ = [
    "Message",
    "MessagePriority",
    "PeerClass",
    "UmbrellaConfig",
    "NodeConfig",
    "AuthManager",
    "MessageBuffer",
    "BusForwarder",
    "TransportAdapter",
    "TransportRegistry",
]
