"""Configuration for the transport umbrella.

Stdlib-only. Config is a TOML file parsed with tomllib (Python 3.11+).
Node keys are loaded from a separate key file (never in the config file).
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class NodeConfig:
    """A known edge node in the fleet."""

    node_id: str               # DemosMesh NodeId (hex, 16 chars)
    name: str                  # human-readable name (e.g., "edge-rpi5-01")
    peer_class: str = "persistent"  # persistent | opportunistic | ephemeral
    transports: list[str] = field(default_factory=list)  # ["meshtastic", "ble", ...]
    shared_key: str = ""       # HMAC shared secret (loaded from key file, not config)

    def __post_init__(self) -> None:
        if self.peer_class not in ("persistent", "opportunistic", "ephemeral"):
            raise ValueError(f"invalid peer_class: {self.peer_class}")


@dataclass
class BridgeConfig:
    """Bus bridge connection details."""

    url: str = "http://hummbl-vps.tail093e19.ts.net:18790/bus"
    token: str = ""            # bus sender token for the umbrella relay
    timeout: float = 10.0      # HTTP timeout in seconds
    max_retries: int = 3


@dataclass
class BufferConfig:
    """Message buffer settings for delay-tolerant operation."""

    max_size: int = 10000              # max buffered messages
    max_age_hours: float = 24.0        # reject messages older than this
    flush_interval: float = 30.0       # seconds between flush attempts
    stale_threshold_hours: float = 24.0  # messages older than this are dropped on flush


@dataclass
class UmbrellaConfig:
    """Top-level umbrella configuration."""

    node_name: str = "delta-umbrella"
    node_id: str = ""                   # this relay's DemosMesh NodeId
    bridge: BridgeConfig = field(default_factory=BridgeConfig)
    buffer: BufferConfig = field(default_factory=BufferConfig)
    nodes: dict[str, NodeConfig] = field(default_factory=dict)  # keyed by node_id
    active_transports: list[str] = field(default_factory=lambda: ["meshtastic"])
    key_file: str = ""                  # path to the key file (TOML with shared keys)
    partition_id: str = ""              # non-empty if we're in a known partition

    @classmethod
    def from_toml(cls, path: str | Path) -> UmbrellaConfig:
        """Load configuration from a TOML file.

        The key file is loaded separately and merged into node configs.
        Keys are never stored in the config file itself.
        """
        path = Path(path)
        with open(path, "rb") as f:
            data = tomllib.load(f)

        bridge_data = data.get("bridge", {})
        bridge = BridgeConfig(
            url=bridge_data.get("url", BridgeConfig.url),
            token=bridge_data.get("token", ""),
            timeout=bridge_data.get("timeout", BridgeConfig.timeout),
            max_retries=bridge_data.get("max_retries", BridgeConfig.max_retries),
        )

        buffer_data = data.get("buffer", {})
        buffer = BufferConfig(
            max_size=buffer_data.get("max_size", BufferConfig.max_size),
            max_age_hours=buffer_data.get("max_age_hours", BufferConfig.max_age_hours),
            flush_interval=buffer_data.get("flush_interval", BufferConfig.flush_interval),
            stale_threshold_hours=buffer_data.get("stale_threshold_hours", BufferConfig.stale_threshold_hours),
        )

        nodes: dict[str, NodeConfig] = {}
        for node_data in data.get("nodes", []):
            nc = NodeConfig(
                node_id=node_data["node_id"],
                name=node_data["name"],
                peer_class=node_data.get("peer_class", "persistent"),
                transports=node_data.get("transports", []),
            )
            nodes[nc.node_id] = nc

        config = cls(
            node_name=data.get("node_name", "delta-umbrella"),
            node_id=data.get("node_id", ""),
            bridge=bridge,
            buffer=buffer,
            nodes=nodes,
            active_transports=data.get("active_transports", ["meshtastic"]),
            key_file=data.get("key_file", ""),
            partition_id=data.get("partition_id", ""),
        )

        # Load keys from the key file if specified
        if config.key_file:
            config._load_keys()

        return config

    def _load_keys(self) -> None:
        """Load shared keys from the key file and merge into node configs.

        Key file format (TOML):
            [keys]
            "<node_id>" = "<hex_secret>"
        """
        key_path = Path(os.path.expanduser(self.key_file))
        if not key_path.exists():
            return
        with open(key_path, "rb") as f:
            key_data = tomllib.load(f)
        keys = key_data.get("keys", {})
        for node_id, key in keys.items():
            if node_id in self.nodes:
                self.nodes[node_id].shared_key = key
            # Also allow the relay's own key
            if node_id == self.node_id:
                self._own_key = key  # type: ignore[attr-defined]

    def get_node_key(self, node_id: str) -> bytes:
        """Get the shared HMAC key for a node. Returns empty bytes if unknown."""
        node = self.nodes.get(node_id)
        if node and node.shared_key:
            return bytes.fromhex(node.shared_key)
        return b""

    def is_known_node(self, node_id: str) -> bool:
        return node_id in self.nodes
