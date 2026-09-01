"""Tests for the message buffer."""

import tempfile
import time
from pathlib import Path

from hummbl_mesh.umbrella.buffer import MessageBuffer
from hummbl_mesh.umbrella.message import Message, MessagePriority


class TestMessageBuffer:
    def test_push_and_flush(self, tmp_path: Path) -> None:
        buf = MessageBuffer(tmp_path / "buffer.jsonl", max_size=100, stale_threshold_hours=24.0)
        msg = Message(sender="devin", msg_type="STATUS", body="test message")
        assert buf.push(msg)
        assert buf.pending_count() == 1

        flushed = buf.flush()
        assert len(flushed) == 1
        assert flushed[0].sender == "devin"
        assert buf.pending_count() == 0

    def test_priority_sorting(self, tmp_path: Path) -> None:
        buf = MessageBuffer(tmp_path / "buffer.jsonl")
        # Push routine first, then urgent
        routine = Message(sender="devin", msg_type="STATUS", body="routine")
        urgent = Message(sender="devin", msg_type="BLOCKED", body="urgent!")
        buf.push(routine)
        buf.push(urgent)

        flushed = buf.flush()
        # Urgent should come first despite being pushed second
        assert flushed[0].msg_type == "BLOCKED"
        assert flushed[1].msg_type == "STATUS"

    def test_stale_dropped(self, tmp_path: Path) -> None:
        buf = MessageBuffer(tmp_path / "buffer.jsonl", stale_threshold_hours=0.001)  # ~3.6s
        msg = Message(sender="devin", msg_type="STATUS", body="old message")
        msg.origin_ts = time.time() - 100  # 100s ago — way past threshold
        buf.push(msg)

        flushed = buf.flush()
        assert len(flushed) == 0  # stale message dropped

    def test_max_size(self, tmp_path: Path) -> None:
        buf = MessageBuffer(tmp_path / "buffer.jsonl", max_size=3)
        for i in range(3):
            buf.push(Message(sender="devin", msg_type="STATUS", body=f"msg {i}"))
        assert buf.pending_count() == 3

        # 4th push should drop oldest routine and succeed
        assert buf.push(Message(sender="devin", msg_type="STATUS", body="msg 4"))
        assert buf.pending_count() == 3

    def test_persistence(self, tmp_path: Path) -> None:
        """Buffer survives re-creation (simulates daemon restart)."""
        path = tmp_path / "buffer.jsonl"
        buf1 = MessageBuffer(path)
        buf1.push(Message(sender="devin", msg_type="STATUS", body="persisted"))
        del buf1

        buf2 = MessageBuffer(path)
        assert buf2.pending_count() == 1
        flushed = buf2.flush()
        assert flushed[0].body == "persisted"

    def test_empty_flush(self, tmp_path: Path) -> None:
        buf = MessageBuffer(tmp_path / "buffer.jsonl")
        flushed = buf.flush()
        assert flushed == []

    def test_peek(self, tmp_path: Path) -> None:
        buf = MessageBuffer(tmp_path / "buffer.jsonl")
        buf.push(Message(sender="devin", msg_type="STATUS", body="peek test"))
        msgs = list(buf.peek())
        assert len(msgs) == 1
        assert msgs[0].body == "peek test"
        # Peek doesn't remove
        assert buf.pending_count() == 1
