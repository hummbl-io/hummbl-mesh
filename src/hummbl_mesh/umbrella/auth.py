"""Authentication manager for the transport umbrella.

Every message through the umbrella carries an HMAC-SHA256 proof keyed by a
per-node pre-shared secret. Transport-layer identity (LoRa node ID, BLE MAC)
is never trusted as agent identity.

The AuthManager:
  1. Verifies incoming messages from edge nodes
  2. Signs outgoing messages from the relay
  3. Maintains a revocation list (nodes that have been compromised)
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from hummbl_mesh.umbrella.config import UmbrellaConfig
from hummbl_mesh.umbrella.message import Message


@dataclass
class RevocationEntry:
    """A revoked node — messages from this node are rejected."""

    node_id: str
    revoked_at: float
    reason: str = ""
    revoked_by: str = ""           # bus 'from' identity of the revoking agent


class AuthManager:
    """Manages message authentication and node revocation for the umbrella."""

    def __init__(self, config: UmbrellaConfig) -> None:
        self._config = config
        self._revoked: dict[str, RevocationEntry] = {}
        self._own_key = bytes.fromhex(getattr(config, "_own_key", "") or "")

    def verify_message(self, msg: Message) -> tuple[bool, str]:
        """Verify an incoming message.

        Returns (ok, reason). If not ok, reason explains why.
        """
        # Check revocation first
        if msg.node_id in self._revoked:
            entry = self._revoked[msg.node_id]
            return False, f"node revoked at {entry.revoked_at}: {entry.reason}"

        # Relay messages: verify the original sender's signature
        if msg.is_relayed:
            # The relay forwarded this — we verify the original signature
            # The relay adds its own signature on top (double-signing)
            # For now, we verify the original signature only.
            # TODO: implement relay signature chain verification
            pass

        # Get the shared key for this node
        key = self._config.get_node_key(msg.node_id)
        if not key:
            return False, f"unknown node: {msg.node_id}"

        # Verify HMAC
        if not msg.verify(key):
            return False, "HMAC signature verification failed"

        return True, "ok"

    def sign_message(self, msg: Message) -> None:
        """Sign a message with the relay's own key (for messages originating here)."""
        if not self._own_key:
            raise RuntimeError("relay has no own key configured")
        msg.node_id = self._config.node_id
        msg.sign(self._own_key)

    def revoke_node(self, node_id: str, reason: str = "", revoked_by: str = "") -> None:
        """Revoke a node. Future messages from this node will be rejected."""
        self._revoked[node_id] = RevocationEntry(
            node_id=node_id,
            revoked_at=time.time(),
            reason=reason,
            revoked_by=revoked_by,
        )

    def is_revoked(self, node_id: str) -> bool:
        return node_id in self._revoked

    def unrevoke_node(self, node_id: str) -> None:
        """Remove a node from the revocation list."""
        self._revoked.pop(node_id, None)

    def load_revocations(self, path: str | Path) -> int:
        """Load revocation list from a JSON file. Returns count loaded."""
        path = Path(path)
        if not path.exists():
            return 0
        with open(path) as f:
            data = json.load(f)
        for entry_data in data.get("revocations", []):
            entry = RevocationEntry(
                node_id=entry_data["node_id"],
                revoked_at=entry_data.get("revoked_at", 0.0),
                reason=entry_data.get("reason", ""),
                revoked_by=entry_data.get("revoked_by", ""),
            )
            self._revoked[entry.node_id] = entry
        return len(self._revoked)

    def save_revocations(self, path: str | Path) -> None:
        """Save revocation list to a JSON file."""
        path = Path(path)
        data = {
            "revocations": [
                {
                    "node_id": e.node_id,
                    "revoked_at": e.revoked_at,
                    "reason": e.reason,
                    "revoked_by": e.revoked_by,
                }
                for e in self._revoked.values()
            ]
        }
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
