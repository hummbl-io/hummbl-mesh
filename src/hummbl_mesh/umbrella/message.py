"""Message primitives for the transport umbrella.

A Message is the unit that flows through the umbrella:
  edge node → transport adapter → umbrella → bus bridge → canonical bus TSV

Messages carry their own authentication (HMAC-SHA256) so the umbrella never
trusts transport-layer identity. The bus bridge receives a pre-authenticated
message and writes it to the canonical bus.
"""

from __future__ import annotations

import enum
import hashlib
import hmac
import json
import struct
import time
from dataclasses import dataclass, field
from typing import Any


class MessagePriority(enum.IntEnum):
    """Message priority — higher values preempt lower on constrained transports."""

    ROUTINE = 0      # STATUS, SITREP, SKILL_INVOKE
    PRIORITY = 1     # PROPOSAL, MILESTONE, WIP_END
    URGENT = 2       # BLOCKED, ALERT, VETO
    EMERGENCY = 3    # Reserved for disaster/critical safety


class PeerClass(enum.Enum):
    """Peer classification — determines routing and health-check behavior."""

    PERSISTENT = "persistent"       # Always-on, mains-powered (Delta, Anvil, RPi5)
    OPPORTUNISTIC = "opportunistic" # Phone, mobile, battery-powered
    EPHEMERAL = "ephemeral"         # Temporary relay, short-lived


# Bus types that map to each priority
_TYPE_PRIORITY_MAP = {
    "BLOCKED": MessagePriority.URGENT,
    "ALERT": MessagePriority.URGENT,
    "VETO": MessagePriority.URGENT,
    "PROPOSAL": MessagePriority.PRIORITY,
    "MILESTONE": MessagePriority.PRIORITY,
    "WIP_END": MessagePriority.PRIORITY,
    "WIP_START": MessagePriority.PRIORITY,
    "DECISION": MessagePriority.PRIORITY,
    "DIRECTIVE": MessagePriority.PRIORITY,
    "RECEIPT": MessagePriority.PRIORITY,
    "HANDOFF": MessagePriority.PRIORITY,
    "REVIEW": MessagePriority.PRIORITY,
    "APPROVE": MessagePriority.PRIORITY,
    "REJECT": MessagePriority.PRIORITY,
    "COMPLETE": MessagePriority.PRIORITY,
    "TASK_COMPLETE": MessagePriority.PRIORITY,
    "VERIFY": MessagePriority.PRIORITY,
}
_DEFAULT_PRIORITY = MessagePriority.ROUTINE


def priority_for_type(bus_type: str) -> MessagePriority:
    """Map a bus message type to a priority level."""
    return _TYPE_PRIORITY_MAP.get(bus_type.upper(), _DEFAULT_PRIORITY)


@dataclass
class Message:
    """A signed message flowing through the umbrella.

    Fields mirror the bus TSV columns plus umbrella metadata.
    The signature covers all fields except the signature itself.
    """

    sender: str                          # bus 'from' identity (agent name or 'reuben')
    recipient: str = "all"               # bus 'to' field
    msg_type: str = "STATUS"             # bus 'type' field
    body: str = ""                       # bus 'message' field
    origin_ts: float = field(default_factory=time.time)  # when the sender created this
    node_id: str = ""                    # DemosMesh NodeId (hex, 16 chars)
    relayed_by: str = ""                 # NodeId of the relay forwarding this
    partition_id: str = ""               # non-empty if originated during a partition
    signature: str = ""                  # HMAC-SHA256 hex digest

    @property
    def priority(self) -> MessagePriority:
        return priority_for_type(self.msg_type)

    @property
    def is_relayed(self) -> bool:
        return bool(self.relayed_by)

    def signing_payload(self) -> bytes:
        """Canonical bytes covered by the HMAC signature."""
        # Fixed-order field packing — never change order without bumping version
        parts = [
            self.sender.encode(),
            self.recipient.encode(),
            self.msg_type.encode(),
            self.body.encode(),
            struct.pack(">d", self.origin_ts),
            self.node_id.encode(),
            self.relayed_by.encode(),
            self.partition_id.encode(),
        ]
        return b"\x01" + b"\x00".join(parts)  # \x01 = format version

    def sign(self, secret: bytes) -> None:
        """Compute and set the HMAC-SHA256 signature."""
        self.signature = hmac.new(secret, self.signing_payload(), hashlib.sha256).hexdigest()

    def verify(self, secret: bytes) -> bool:
        """Verify the HMAC-SHA256 signature. Returns True if valid."""
        if not self.signature:
            return False
        expected = hmac.new(secret, self.signing_payload(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(self.signature, expected)

    def to_bus_json(self) -> dict[str, Any]:
        """Serialize to the JSON payload expected by the bus bridge POST /bus."""
        msg = self.body
        # Append umbrella metadata to the message body as tags
        tags = []
        if self.relayed_by:
            tags.append(f"relayed_by={self.relayed_by}")
        if self.partition_id:
            tags.append(f"partition_id={self.partition_id}")
        tags.append(f"origin_ts={self.origin_ts:.3f}")
        if tags:
            msg = f"{msg} {' '.join(tags)}" if msg else " ".join(tags)
        return {
            "from": self.sender,
            "to": self.recipient,
            "type": self.msg_type,
            "message": msg,
        }

    def to_json(self) -> str:
        """Full serialization for buffer storage / inter-daemon transfer."""
        return json.dumps({
            "sender": self.sender,
            "recipient": self.recipient,
            "msg_type": self.msg_type,
            "body": self.body,
            "origin_ts": self.origin_ts,
            "node_id": self.node_id,
            "relayed_by": self.relayed_by,
            "partition_id": self.partition_id,
            "signature": self.signature,
        })

    @classmethod
    def from_json(cls, data: str) -> Message:
        obj = json.loads(data)
        return cls(
            sender=obj["sender"],
            recipient=obj.get("recipient", "all"),
            msg_type=obj.get("msg_type", "STATUS"),
            body=obj.get("body", ""),
            origin_ts=obj.get("origin_ts", 0.0),
            node_id=obj.get("node_id", ""),
            relayed_by=obj.get("relayed_by", ""),
            partition_id=obj.get("partition_id", ""),
            signature=obj.get("signature", ""),
        )

    def __len__(self) -> int:
        """Approximate wire size in bytes (for transport capacity checks)."""
        return len(self.to_json())
