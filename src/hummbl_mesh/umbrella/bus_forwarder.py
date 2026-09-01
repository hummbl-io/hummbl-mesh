"""Bus bridge forwarder — sends authenticated messages to the canonical bus.

Uses stdlib urllib for HTTP POST to the bus bridge on hummbl-vps.
When the bridge is unreachable, messages go to the MessageBuffer for
delay-tolerant delivery.
"""

from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.request
from typing import Any

from hummbl_mesh.umbrella.buffer import MessageBuffer
from hummbl_mesh.umbrella.config import BridgeConfig
from hummbl_mesh.umbrella.message import Message

logger = logging.getLogger(__name__)


class BusForwarder:
    """Forwards authenticated messages to the bus bridge via HTTP POST.

    If the bridge is unreachable, messages are buffered for later delivery.
    On successful flush, buffered messages are sent in priority order.
    """

    def __init__(
        self,
        bridge_config: BridgeConfig,
        buffer: MessageBuffer,
    ) -> None:
        self._config = bridge_config
        self._buffer = buffer
        self._bridge_available = True  # optimistic; will be set False on first failure

    def send(self, msg: Message) -> tuple[bool, str]:
        """Send a message to the bus bridge.

        Returns (ok, detail). If the bridge is down, the message is buffered
        and (True, "buffered") is returned. If buffering also fails,
        (False, reason) is returned.
        """
        if not self._bridge_available:
            return self._buffer_message(msg)

        ok, detail = self._post_to_bridge(msg)
        if ok:
            return True, "sent"

        # Bridge failed — buffer the message
        logger.warning("bridge unavailable: %s — buffering message", detail)
        self._bridge_available = False
        return self._buffer_message(msg)

    def flush_buffer(self) -> tuple[int, int]:
        """Flush all buffered messages to the bridge.

        Returns (sent_count, dropped_count).
        """
        messages = self._buffer.flush()
        if not messages:
            return 0, 0

        sent = 0
        dropped = 0
        bridge_ok = True

        for msg in messages:
            if not bridge_ok:
                # Bridge went down mid-flush — re-buffer the rest
                self._buffer.push(msg)
                continue
            ok, detail = self._post_to_bridge(msg)
            if ok:
                sent += 1
            else:
                logger.warning("flush: bridge failed on message from %s: %s",
                               msg.sender, detail)
                bridge_ok = False
                self._bridge_available = False
                self._buffer.push(msg)
                # Count remaining as dropped (they're re-buffered, but we report)
                dropped += 1

        if bridge_ok:
            self._bridge_available = True

        return sent, dropped

    def check_bridge_health(self) -> bool:
        """Probe the bus bridge /health endpoint. Returns True if available."""
        health_url = self._config.url.rstrip("/bus") + "/health"
        try:
            req = urllib.request.Request(health_url, method="GET")
            with urllib.request.urlopen(req, timeout=self._config.timeout) as resp:
                data = json.loads(resp.read())
                if data.get("status") == "up":
                    self._bridge_available = True
                    return True
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as e:
            logger.debug("bridge health check failed: %s", e)
            self._bridge_available = False
        return False

    @property
    def bridge_available(self) -> bool:
        return self._bridge_available

    @property
    def pending_count(self) -> int:
        return self._buffer.pending_count()

    def _post_to_bridge(self, msg: Message) -> tuple[bool, str]:
        """POST a single message to the bus bridge."""
        payload = msg.to_bus_json()
        # Add request_id for dedup
        payload["request_id"] = f"umbrella-{msg.node_id}-{int(msg.origin_ts * 1000)}"

        body = json.dumps(payload).encode()
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._config.token}",
        }

        for attempt in range(self._config.max_retries):
            try:
                req = urllib.request.Request(
                    self._config.url, data=body, headers=headers, method="POST"
                )
                with urllib.request.urlopen(req, timeout=self._config.timeout) as resp:
                    resp_data = json.loads(resp.read())
                    if resp_data.get("status") == "ok":
                        return True, "ok"
                    return False, f"bridge returned: {resp_data}"
            except urllib.error.HTTPError as e:
                if e.code == 409:
                    # Duplicate request_id — already accepted
                    return True, "duplicate"
                if e.code == 401:
                    return False, f"auth failed: {e}"
                if attempt < self._config.max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return False, f"HTTP {e.code}: {e}"
            except (urllib.error.URLError, OSError) as e:
                if attempt < self._config.max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return False, f"connection failed: {e}"

        return False, "exhausted retries"

    def _buffer_message(self, msg: Message) -> tuple[bool, str]:
        """Buffer a message for later delivery."""
        if self._buffer.push(msg):
            return True, "buffered"
        return False, "buffer full"
