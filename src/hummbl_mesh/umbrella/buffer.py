"""Message buffer for delay-tolerant operation.

When the bus bridge is unreachable (Tailscale partition, internet down),
the umbrella buffers messages locally and flushes them when connectivity
returns. On flush, messages are sorted by priority then origin_ts, and
stale messages (older than stale_threshold_hours) are dropped.

Buffer storage is a JSONL file (one Message per line) for crash safety
and easy inspection.
"""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

from hummbl_mesh.umbrella.message import Message, MessagePriority

logger = logging.getLogger(__name__)


@dataclass
class BufferStats:
    """Buffer statistics for health reporting."""

    total: int = 0
    pending: int = 0
    flushed: int = 0
    dropped_stale: int = 0
    dropped_overflow: int = 0
    oldest_age_hours: float = 0.0


class MessageBuffer:
    """Persistent message buffer for delay-tolerant bus forwarding.

    Messages are stored in a JSONL file. On flush, messages are sorted by
    priority (urgent first) then origin_ts (oldest first), and forwarded
    to the bus bridge. Stale messages are dropped.
    """

    def __init__(
        self,
        path: str | Path,
        max_size: int = 10000,
        stale_threshold_hours: float = 24.0,
    ) -> None:
        self._path = Path(path)
        self._max_size = max_size
        self._stale_threshold_s = stale_threshold_hours * 3600
        self._stats = BufferStats()
        self._ensure_file()

    def _ensure_file(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._path.touch(mode=0o600)

    def push(self, msg: Message) -> bool:
        """Add a message to the buffer. Returns False if buffer is full."""
        count = self._count()
        if count >= self._max_size:
            # Drop the oldest ROUTINE message to make room
            dropped = self._drop_oldest_routine()
            if not dropped:
                self._stats.dropped_overflow += 1
                logger.warning("buffer full (size=%d), dropping message", count)
                return False
            self._stats.dropped_overflow += 1

        with open(self._path, "a") as f:
            f.write(msg.to_json() + "\n")
        f.close()
        self._stats.total += 1
        self._stats.pending += 1
        return True

    def flush(self) -> list[Message]:
        """Return all pending messages, sorted by priority then origin_ts.

        Stale messages are dropped (not returned, not kept in buffer).
        The buffer file is truncated after flush.
        """
        messages = list(self._iter_pending())
        now = time.time()

        # Partition into fresh and stale
        fresh: list[Message] = []
        for msg in messages:
            age_s = now - msg.origin_ts
            if age_s > self._stale_threshold_s:
                self._stats.dropped_stale += 1
                logger.info("dropping stale message from %s (age=%.1fh)",
                            msg.sender, age_s / 3600)
                continue
            fresh.append(msg)

        # Sort: urgent first, then oldest first within same priority
        fresh.sort(key=lambda m: (-m.priority, m.origin_ts))

        # Update oldest age stat
        if fresh:
            self._stats.oldest_age_hours = (now - fresh[0].origin_ts) / 3600
        else:
            self._stats.oldest_age_hours = 0.0

        # Truncate the buffer file
        self._path.write_text("")
        self._stats.pending = 0
        self._stats.flushed += len(fresh)
        return fresh

    def peek(self) -> Iterator[Message]:
        """Iterate over pending messages without removing them."""
        yield from self._iter_pending()

    def pending_count(self) -> int:
        """Number of messages waiting in the buffer."""
        return self._count()

    @property
    def stats(self) -> BufferStats:
        return self._stats

    def _iter_pending(self) -> Iterator[Message]:
        """Yield all messages from the buffer file."""
        if not self._path.exists() or self._path.stat().st_size == 0:
            return
        with open(self._path) as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield Message.from_json(line)
                except (json.JSONDecodeError, KeyError) as e:
                    logger.warning("corrupt buffer entry: %s", e)
                    continue

    def _count(self) -> int:
        """Count lines in the buffer file."""
        if not self._path.exists() or self._path.stat().st_size == 0:
            return 0
        count = 0
        with open(self._path) as f:
            for line in f:
                if line.strip():
                    count += 1
        return count

    def _drop_oldest_routine(self) -> bool:
        """Remove the oldest ROUTINE message from the buffer. Returns True if dropped."""
        messages = list(self._iter_pending())
        routine_msgs = [m for m in messages if m.priority == MessagePriority.ROUTINE]
        if not routine_msgs:
            return False
        routine_msgs.sort(key=lambda m: m.origin_ts)
        oldest = routine_msgs[0]
        remaining = [m for m in messages if m is not oldest]
        with open(self._path, "w") as f:
            for m in remaining:
                f.write(m.to_json() + "\n")
        return True
