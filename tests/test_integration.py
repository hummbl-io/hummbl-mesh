"""Integration tests for the umbrella full-path: adapter→auth→forwarder→mock bridge.

Exercises the complete message flow from a dummy adapter through auth
verification, bus forwarding, and buffer/reconnect behavior. Uses a
mock HTTP server to simulate the bus bridge — no real network or hardware.
"""

from __future__ import annotations

import http.server
import tempfile
import threading
import time
from pathlib import Path

from hummbl_mesh.umbrella.auth import AuthManager
from hummbl_mesh.umbrella.buffer import MessageBuffer
from hummbl_mesh.umbrella.bus_forwarder import BusForwarder
from hummbl_mesh.umbrella.config import BridgeConfig, NodeConfig, UmbrellaConfig
from hummbl_mesh.umbrella.message import Message


class MockBridgeHandler(http.server.BaseHTTPRequestHandler):
    """HTTP handler that records received POSTs."""

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        MockBridgeHandler.received_posts.append(body)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"ok"}')

    def log_message(self, *args: object) -> None:
        pass


MockBridgeHandler.received_posts: list[bytes] = []


class _MockBridgeServer:
    """Threaded HTTP server simulating the bus bridge."""

    def __init__(self, port: int = 0) -> None:
        MockBridgeHandler.received_posts = []
        self.server = http.server.HTTPServer(("127.0.0.1", port), MockBridgeHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self) -> "_MockBridgeServer":
        self.thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self.server.shutdown()
        self.server.server_close()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/bus"

    @property
    def received(self) -> list[bytes]:
        return MockBridgeHandler.received_posts


def _make_config(bridge_url: str) -> UmbrellaConfig:
    config = UmbrellaConfig()
    config.node_id = "relay-node-id"
    key_hex = "ab" * 32
    config.nodes["test-node-01"] = NodeConfig(
        node_id="test-node-01", name="test-node", shared_key=key_hex,
    )
    object.__setattr__(config, "_own_key", "cd" * 32)
    config.bridge = BridgeConfig(url=bridge_url, token="test-token")
    return config


def _make_message(node_id: str = "test-node-01") -> Message:
    msg = Message(sender="devin", msg_type="STATUS", body="test integration", node_id=node_id)
    key = bytes.fromhex("ab" * 32)
    msg.sign(key)
    return msg


class TestIntegrationAdapterAuthForwarder:
    """Full-path integration: adapter → auth → forwarder → mock bridge."""

    def test_bridge_up_message_flows_through(self) -> None:
        """Case 1: Bridge is up — message flows through, mock bridge receives POST."""
        with _MockBridgeServer() as bridge:
            config = _make_config(bridge.url)
            auth = AuthManager(config)
            forwarder = BusForwarder(config.bridge, MessageBuffer(Path(tempfile.mkdtemp()) / "buffer.jsonl"))

            msg = _make_message()
            ok, reason = auth.verify_message(msg)
            assert ok, f"Message should pass auth: {reason}"

            ok, detail = forwarder.send(msg)
            assert ok, f"Send should succeed: {detail}"
            time.sleep(0.1)

            assert len(bridge.received) == 1, f"Bridge should receive 1 POST, got {len(bridge.received)}"

    def test_bridge_down_message_buffered(self) -> None:
        """Case 2: Bridge is down — message buffered, flush on reconnect."""
        config = _make_config("http://127.0.0.1:1/bus")
        auth = AuthManager(config)
        buf = MessageBuffer(Path(tempfile.mkdtemp()) / "buffer.jsonl")
        forwarder = BusForwarder(config.bridge, buf)

        msg = _make_message()
        ok, _ = auth.verify_message(msg)
        assert ok, "Message should pass auth"

        ok, detail = forwarder.send(msg)
        assert ok, f"Send should buffer: {detail}"

        stats = buf.stats
        assert stats.total > 0, "Message should be buffered when bridge is down"

        with _MockBridgeServer() as bridge:
            forwarder._config.url = bridge.url
            forwarder._bridge_available = True
            sent, dropped = forwarder.flush_buffer()
            time.sleep(0.1)
            assert sent >= 1, f"Buffered message should be flushed, sent={sent}"

    def test_auth_failure_message_rejected(self) -> None:
        """Case 3: Auth failure — message with bad signature is rejected by auth."""
        with _MockBridgeServer() as bridge:
            config = _make_config(bridge.url)
            auth = AuthManager(config)
            forwarder = BusForwarder(config.bridge, MessageBuffer(Path(tempfile.mkdtemp()) / "buffer.jsonl"))

            msg = _make_message()
            wrong_key = bytes.fromhex("ff" * 32)
            msg.sign(wrong_key)

            ok, reason = auth.verify_message(msg)
            assert not ok, "Message with wrong key should fail auth"

            # Integration pattern: only send if auth passes
            if ok:
                forwarder.send(msg)

            time.sleep(0.1)
            assert len(bridge.received) == 0, "Bridge should not receive auth-failed message"

    def test_multiple_messages_all_delivered(self) -> None:
        """Case 4: Multiple messages — all delivered."""
        with _MockBridgeServer() as bridge:
            config = _make_config(bridge.url)
            auth = AuthManager(config)
            forwarder = BusForwarder(config.bridge, MessageBuffer(Path(tempfile.mkdtemp()) / "buffer.jsonl"))

            for i in range(5):
                msg = Message(sender="devin", msg_type="STATUS", body=f"test-{i}", node_id="test-node-01")
                key = bytes.fromhex("ab" * 32)
                msg.sign(key)
                ok, _ = auth.verify_message(msg)
                assert ok, f"Message {i} should pass auth"
                ok, _ = forwarder.send(msg)
                assert ok, f"Message {i} should send"

            time.sleep(0.2)
            assert len(bridge.received) == 5, f"Bridge should receive 5 POSTs, got {len(bridge.received)}"
