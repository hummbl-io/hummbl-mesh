"""Tests for the umbrella message primitive."""

import hashlib
import hmac
import json
import time

from hummbl_mesh.umbrella.message import (
    Message,
    MessagePriority,
    PeerClass,
    priority_for_type,
)


class TestMessagePriority:
    def test_urgent_types(self) -> None:
        assert priority_for_type("BLOCKED") == MessagePriority.URGENT
        assert priority_for_type("ALERT") == MessagePriority.URGENT
        assert priority_for_type("VETO") == MessagePriority.URGENT

    def test_priority_types(self) -> None:
        assert priority_for_type("PROPOSAL") == MessagePriority.PRIORITY
        assert priority_for_type("MILESTONE") == MessagePriority.PRIORITY
        assert priority_for_type("DECISION") == MessagePriority.PRIORITY

    def test_routine_types(self) -> None:
        assert priority_for_type("STATUS") == MessagePriority.ROUTINE
        assert priority_for_type("SITREP") == MessagePriority.ROUTINE
        assert priority_for_type("SKILL_INVOKE") == MessagePriority.ROUTINE

    def test_unknown_type_defaults_to_routine(self) -> None:
        assert priority_for_type("UNKNOWN") == MessagePriority.ROUTINE

    def test_case_insensitive(self) -> None:
        assert priority_for_type("blocked") == MessagePriority.URGENT
        assert priority_for_type("Blocked") == MessagePriority.URGENT


class TestMessageSigning:
    def test_sign_and_verify(self) -> None:
        secret = b"a" * 32
        msg = Message(sender="devin", msg_type="STATUS", body="hello world")
        msg.sign(secret)
        assert msg.signature
        assert msg.verify(secret)

    def test_verify_wrong_key(self) -> None:
        secret = b"a" * 32
        wrong = b"b" * 32
        msg = Message(sender="devin", msg_type="STATUS", body="hello")
        msg.sign(secret)
        assert not msg.verify(wrong)

    def test_verify_no_signature(self) -> None:
        msg = Message(sender="devin", msg_type="STATUS", body="hello")
        assert not msg.verify(b"key")

    def test_tamper_detection(self) -> None:
        secret = b"a" * 32
        msg = Message(sender="devin", msg_type="STATUS", body="hello")
        msg.sign(secret)
        msg.body = "tampered"
        assert not msg.verify(secret)

    def test_tamper_sender(self) -> None:
        secret = b"a" * 32
        msg = Message(sender="devin", msg_type="STATUS", body="hello")
        msg.sign(secret)
        msg.sender = "codex"
        assert not msg.verify(secret)

    def test_tamper_type(self) -> None:
        secret = b"a" * 32
        msg = Message(sender="devin", msg_type="STATUS", body="hello")
        msg.sign(secret)
        msg.msg_type = "BLOCKED"
        assert not msg.verify(secret)


class TestMessageSerialization:
    def test_to_json_and_back(self) -> None:
        msg = Message(
            sender="devin",
            recipient="all",
            msg_type="SITREP",
            body="mesh health: all peers up",
            node_id="a1b2c3d4e5f6a7b8",
        )
        msg.sign(b"key" * 8)
        json_str = msg.to_json()
        restored = Message.from_json(json_str)
        assert restored.sender == "devin"
        assert restored.msg_type == "SITREP"
        assert restored.body == "mesh health: all peers up"
        assert restored.node_id == "a1b2c3d4e5f6a7b8"
        assert restored.signature == msg.signature

    def test_to_bus_json(self) -> None:
        msg = Message(
            sender="reuben",
            recipient="all",
            msg_type="STATUS",
            body="operator check-in",
            node_id="a1b2c3d4e5f6a7b8",
            relayed_by="b2c3d4e5f6a7b8c9",
        )
        bus_json = msg.to_bus_json()
        assert bus_json["from"] == "reuben"
        assert bus_json["to"] == "all"
        assert bus_json["type"] == "STATUS"
        assert "relayed_by=b2c3d4e5f6a7b8c9" in bus_json["message"]
        assert "origin_ts=" in bus_json["message"]

    def test_to_bus_json_with_partition(self) -> None:
        msg = Message(
            sender="devin",
            msg_type="SITREP",
            body="partitioned operation",
            partition_id="partition-001",
        )
        bus_json = msg.to_bus_json()
        assert "partition_id=partition-001" in bus_json["message"]


class TestMessageProperties:
    def test_priority_property(self) -> None:
        msg = Message(sender="devin", msg_type="BLOCKED", body="help")
        assert msg.priority == MessagePriority.URGENT

    def test_is_relayed(self) -> None:
        msg = Message(sender="devin", msg_type="STATUS", body="hi")
        assert not msg.is_relayed
        msg.relayed_by = "some-node"
        assert msg.is_relayed

    def test_len(self) -> None:
        msg = Message(sender="devin", msg_type="STATUS", body="hello")
        assert len(msg) > 0
