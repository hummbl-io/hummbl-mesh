"""Tests for the auth manager."""

import tempfile
import time
from pathlib import Path

from hummbl_mesh.umbrella.auth import AuthManager
from hummbl_mesh.umbrella.config import NodeConfig, UmbrellaConfig
from hummbl_mesh.umbrella.message import Message


class TestAuthManager:
    def _make_config(self) -> UmbrellaConfig:
        config = UmbrellaConfig()
        config.node_id = "relay-node-id"
        # Add a known node with a known key
        key_hex = "ab" * 32  # 32-byte key as hex
        config.nodes["test-node-01"] = NodeConfig(
            node_id="test-node-01",
            name="test-node",
            shared_key=key_hex,
        )
        # Set relay's own key
        object.__setattr__(config, "_own_key", "cd" * 32)
        return config

    def test_verify_valid_message(self) -> None:
        config = self._make_config()
        auth = AuthManager(config)
        key = bytes.fromhex("ab" * 32)
        msg = Message(sender="devin", msg_type="STATUS", body="hello", node_id="test-node-01")
        msg.sign(key)
        ok, reason = auth.verify_message(msg)
        assert ok, f"expected ok, got: {reason}"

    def test_verify_invalid_signature(self) -> None:
        config = self._make_config()
        auth = AuthManager(config)
        msg = Message(sender="devin", msg_type="STATUS", body="hello", node_id="test-node-01")
        msg.sign(b"wrong key" * 4)
        ok, reason = auth.verify_message(msg)
        assert not ok
        assert "HMAC" in reason

    def test_verify_unknown_node(self) -> None:
        config = self._make_config()
        auth = AuthManager(config)
        msg = Message(sender="devin", msg_type="STATUS", body="hello", node_id="unknown-node")
        msg.sign(b"key" * 11)
        ok, reason = auth.verify_message(msg)
        assert not ok
        assert "unknown node" in reason

    def test_revoke_node(self) -> None:
        config = self._make_config()
        auth = AuthManager(config)
        auth.revoke_node("test-node-01", reason="compromised", revoked_by="reuben")
        assert auth.is_revoked("test-node-01")

        key = bytes.fromhex("ab" * 32)
        msg = Message(sender="devin", msg_type="STATUS", body="hello", node_id="test-node-01")
        msg.sign(key)
        ok, reason = auth.verify_message(msg)
        assert not ok
        assert "revoked" in reason

    def test_unrevoke_node(self) -> None:
        config = self._make_config()
        auth = AuthManager(config)
        auth.revoke_node("test-node-01", reason="test")
        auth.unrevoke_node("test-node-01")
        assert not auth.is_revoked("test-node-01")

    def test_sign_message_as_relay(self) -> None:
        config = self._make_config()
        auth = AuthManager(config)
        msg = Message(sender="umbrella", msg_type="SITREP", body="relay status")
        auth.sign_message(msg)
        assert msg.node_id == config.node_id
        assert msg.signature

    def test_revocation_persistence(self, tmp_path: Path) -> None:
        config = self._make_config()
        auth = AuthManager(config)
        auth.revoke_node("test-node-01", reason="persisted", revoked_by="reuben")

        path = tmp_path / "revocations.json"
        auth.save_revocations(path)

        auth2 = AuthManager(config)
        count = auth2.load_revocations(path)
        assert count == 1
        assert auth2.is_revoked("test-node-01")
