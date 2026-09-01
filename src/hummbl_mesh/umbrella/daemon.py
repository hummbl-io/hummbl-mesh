"""Umbrella relay daemon — the main event loop.

Receives messages from transport adapters, authenticates them, and forwards
to the bus bridge. Buffers when the bridge is down. Flushes on reconnect.

Usage:
    hummbl-umbrella --config ~/.config/hummbl/umbrella.toml
    python -m hummbl_mesh.umbrella.daemon --config path/to/config.toml
"""

from __future__ import annotations

import argparse
import logging
import signal
import sys
import time
from pathlib import Path
from typing import Any

from hummbl_mesh.umbrella.auth import AuthManager
from hummbl_mesh.umbrella.buffer import MessageBuffer
from hummbl_mesh.umbrella.bus_forwarder import BusForwarder
from hummbl_mesh.umbrella.config import UmbrellaConfig
from hummbl_mesh.umbrella.message import Message
from hummbl_mesh.umbrella.transport import TransportRegistry

logger = logging.getLogger("hummbl-umbrella")


class UmbrellaDaemon:
    """Main relay daemon — orchestrates transports, auth, buffer, and bus forwarding."""

    def __init__(self, config: UmbrellaConfig) -> None:
        self._config = config
        self._registry = TransportRegistry()
        self._auth = AuthManager(config)
        self._buffer = MessageBuffer(
            path=Path.home() / ".local/state/hummbl-umbrella/buffer.jsonl",
            max_size=config.buffer.max_size,
            stale_threshold_hours=config.buffer.stale_threshold_hours,
        )
        self._forwarder = BusForwarder(config.bridge, self._buffer)
        self._running = False
        self._last_flush = 0.0
        self._last_health_check = 0.0
        self._stats = {
            "received": 0,
            "auth_ok": 0,
            "auth_fail": 0,
            "sent": 0,
            "buffered": 0,
            "dropped": 0,
        }

    def start(self) -> None:
        """Start all configured transports and begin the event loop."""
        logger.info("starting umbrella relay: %s (node_id=%s)",
                     self._config.node_name, self._config.node_id)

        # Load transports
        for transport_name in self._config.active_transports:
            adapter = self._registry.load(transport_name)
            if adapter:
                try:
                    adapter.start()
                    cap = adapter.capability()
                    logger.info("transport %s started: bw=%d bps, mtu=%d, rf=%s",
                                transport_name, cap.bandwidth_bps,
                                cap.mtu_bytes, cap.is_rf)
                except Exception as e:
                    logger.error("failed to start transport %s: %s", transport_name, e)
            else:
                logger.warning("transport %s not available — skipping", transport_name)

        self._running = True
        logger.info("umbrelay relay started with %d transports",
                     sum(1 for _ in self._registry.loaded_adapters()))

    def stop(self) -> None:
        """Stop all transports and shut down."""
        logger.info("stopping umbrella relay")
        self._running = False
        for name, adapter in self._registry.loaded_adapters():
            try:
                adapter.stop()
                logger.info("transport %s stopped", name)
            except Exception as e:
                logger.warning("error stopping transport %s: %s", name, e)

    def run(self) -> None:
        """Main event loop — receive, authenticate, forward."""
        self.start()

        try:
            while self._running:
                self._loop_once()
        except KeyboardInterrupt:
            logger.info("interrupted by user")
        finally:
            self.stop()

    def _loop_once(self) -> None:
        """One iteration of the event loop."""
        # 1. Receive from all transports
        for name, adapter in self._registry.loaded_adapters():
            if not adapter.is_connected():
                continue
            try:
                msg = adapter.receive(timeout=0.1)
                if msg:
                    self._handle_message(msg, name)
            except Exception as e:
                logger.warning("error receiving from %s: %s", name, e)

        # 2. Periodic buffer flush
        now = time.time()
        if now - self._last_flush > self._config.buffer.flush_interval:
            self._last_flush = now
            if self._buffer.pending_count() > 0:
                self._try_flush()

        # 3. Periodic bridge health check
        if now - self._last_health_check > 60.0:
            self._last_health_check = now
            was_available = self._forwarder.bridge_available
            is_available = self._forwarder.check_bridge_health()
            if is_available and not was_available:
                logger.info("bridge back online — flushing buffer")
                self._try_flush()
            elif not is_available and was_available:
                logger.warning("bridge went down — buffering mode")

    def _handle_message(self, msg: Message, transport_name: str) -> None:
        """Authenticate and forward a received message."""
        self._stats["received"] += 1
        logger.debug("recv from %s: sender=%s type=%s size=%d",
                      transport_name, msg.sender, msg.msg_type, len(msg))

        # Authenticate
        ok, reason = self._auth.verify_message(msg)
        if not ok:
            self._stats["auth_fail"] += 1
            logger.warning("auth failed from %s: %s (sender=%s)",
                           msg.node_id, reason, msg.sender)
            return
        self._stats["auth_ok"] += 1

        # Forward to bus
        ok, detail = self._forwarder.send(msg)
        if ok:
            if detail == "buffered":
                self._stats["buffered"] += 1
                logger.info("buffered message from %s (bridge down)", msg.sender)
            else:
                self._stats["sent"] += 1
                logger.debug("sent message from %s to bus", msg.sender)
        else:
            self._stats["dropped"] += 1
            logger.error("failed to send/buffer message from %s: %s",
                         msg.sender, detail)

    def _try_flush(self) -> None:
        """Attempt to flush the buffer to the bus bridge."""
        sent, dropped = self._forwarder.flush_buffer()
        if sent > 0:
            logger.info("flushed %d buffered messages to bus", sent)
        if dropped > 0:
            logger.warning("flush: %d messages re-buffered or dropped", dropped)

    @property
    def stats(self) -> dict[str, Any]:
        s = dict(self._stats)
        s["pending"] = self._buffer.pending_count()
        s["bridge_available"] = self._forwarder.bridge_available
        s["transports"] = {
            name: {
                "connected": adapter.is_connected(),
                "capability": {
                    "bandwidth_bps": adapter.capability().bandwidth_bps,
                    "mtu_bytes": adapter.capability().mtu_bytes,
                    "is_rf": adapter.capability().is_rf,
                },
            }
            for name, adapter in self._registry.loaded_adapters()
        }
        return s


def main() -> int:
    """CLI entry point — hummbl-umbrella --config <path>"""
    parser = argparse.ArgumentParser(
        prog="hummbl-umbrella",
        description="Transport-agnostic relay daemon for decentralized comms.",
    )
    parser.add_argument(
        "--config", "-c",
        default=str(Path.home() / ".config/hummbl/umbrella.toml"),
        help="path to umbrella config file (default: ~/.config/hummbl/umbrella.toml)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="enable debug logging",
    )
    parser.add_argument(
        "--stats", "-s",
        action="store_true",
        help="print stats and exit (does not start the daemon)",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    config_path = Path(args.config)
    if not config_path.exists():
        logger.error("config file not found: %s", config_path)
        return 1

    try:
        config = UmbrellaConfig.from_toml(config_path)
    except Exception as e:
        logger.error("failed to load config: %s", e)
        return 1

    daemon = UmbrellaDaemon(config)

    # Handle signals
    def shutdown(signum: int, frame: Any) -> None:
        logger.info("received signal %d — shutting down", signum)
        daemon.stop()
        sys.exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    daemon.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
