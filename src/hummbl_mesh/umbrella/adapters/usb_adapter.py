"""USB (sneakernet) transport adapter — for air-gapped provisioning.

USB is a high-latency, high-bandwidth, unidirectional transport. It's used
for initial key provisioning and firmware updates to air-gapped nodes.

This adapter watches a directory for JSON files (each containing a Message)
and processes them as they appear. To send via USB, write a JSON file to
a mounted USB drive.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

from hummbl_mesh.umbrella.message import Message
from hummbl_mesh.umbrella.transport import TransportAdapter, TransportCapability

logger = logging.getLogger(__name__)


class USBAdapter(TransportAdapter):
    """USB sneakernet adapter — watches a directory for message files.

    Inbound: JSON files placed in the watch directory are parsed as Messages.
    Outbound: Messages are written as JSON files to an output directory
    (typically a mounted USB drive).
    """

    def __init__(
        self,
        watch_dir: str = "",
        output_dir: str = "",
        poll_interval: float = 5.0,
        **kwargs: Any,
    ) -> None:
        self._watch_dir = Path(watch_dir) if watch_dir else Path.home() / ".local/state/hummbl-umbrella/usb-in"
        self._output_dir = Path(output_dir) if output_dir else Path.home() / ".local/state/hummbl-umbrella/usb-out"
        self._poll_interval = poll_interval
        self._connected = False
        self._last_poll = 0.0
        self._seen_files: set[str] = set()

    def name(self) -> str:
        return "usb"

    def capability(self) -> TransportCapability:
        return TransportCapability(
            name="usb",
            bandwidth_bps=10_000_000,  # USB 2.0 ~10 MB/s practical
            latency_ms=3_600_000,      # 1 hour (human carries the drive)
            mtu_bytes=1_000_000_000,   # effectively unlimited
            is_bidirectional=True,     # but not simultaneously — human-mediated
            is_stream=False,
            is_rf=False,
            requires_license=False,
            duty_cycle_pct=100.0,
        )

    def start(self) -> None:
        self._watch_dir.mkdir(parents=True, exist_ok=True)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._connected = True
        logger.info("USB adapter watching %s, output to %s",
                     self._watch_dir, self._output_dir)

    def stop(self) -> None:
        self._connected = False

    def receive(self, timeout: float = 0.0) -> Message | None:
        """Poll the watch directory for new message files."""
        if not self._connected:
            return None

        now = time.time()
        if now - self._last_poll < self._poll_interval:
            return None
        self._last_poll = now

        for json_file in self._watch_dir.glob("*.json"):
            if str(json_file) in self._seen_files:
                continue
            try:
                with open(json_file) as f:
                    msg = Message.from_json(f.read())
                self._seen_files.add(str(json_file))
                # Archive the file after reading
                archive = self._watch_dir / "processed"
                archive.mkdir(exist_ok=True)
                json_file.rename(archive / json_file.name)
                logger.info("USB: received message from %s", json_file.name)
                return msg
            except (json.JSONDecodeError, KeyError, OSError) as e:
                logger.warning("USB: failed to parse %s: %s", json_file, e)
                self._seen_files.add(str(json_file))

        return None

    def send(self, msg: Message) -> bool:
        """Write a message to the output directory (for USB transfer)."""
        if not self._connected:
            return False
        try:
            filename = f"{int(time.time() * 1000)}-{msg.sender}-{msg.msg_type}.json"
            out_path = self._output_dir / filename
            with open(out_path, "w") as f:
                f.write(msg.to_json())
            logger.info("USB: wrote message to %s", out_path)
            return True
        except OSError as e:
            logger.warning("USB: write failed: %s", e)
            return False

    def is_connected(self) -> bool:
        return self._connected


def create_adapter(**kwargs: Any) -> USBAdapter:
    return USBAdapter(**kwargs)
