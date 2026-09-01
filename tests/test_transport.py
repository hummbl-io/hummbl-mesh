"""Tests for the transport registry and adapter loading."""

from hummbl_mesh.umbrella.transport import TransportRegistry, TransportAdapter, TransportCapability
from hummbl_mesh.umbrella.message import Message


class DummyAdapter(TransportAdapter):
    """Test adapter that always works."""

    def __init__(self, **kwargs) -> None:
        self._connected = False
        self._messages: list[Message] = []

    def name(self) -> str:
        return "dummy"

    def capability(self) -> TransportCapability:
        return TransportCapability(name="dummy", bandwidth_bps=1000, mtu_bytes=100)

    def start(self) -> None:
        self._connected = True

    def stop(self) -> None:
        self._connected = False

    def receive(self, timeout: float = 0.0) -> Message | None:
        if self._messages:
            return self._messages.pop(0)
        return None

    def send(self, msg: Message) -> bool:
        return True

    def is_connected(self) -> bool:
        return self._connected


class TestTransportRegistry:
    def test_register_and_load(self) -> None:
        registry = TransportRegistry()
        registry.register("dummy", DummyAdapter)
        adapter = registry.load("dummy")
        assert adapter is not None
        assert adapter.name() == "dummy"
        assert registry.is_available("dummy")

    def test_load_unknown_transport(self) -> None:
        registry = TransportRegistry()
        adapter = registry.load("nonexistent")
        assert adapter is None
        assert not registry.is_available("nonexistent")

    def test_load_builtin_not_installed(self) -> None:
        """Loading a builtin adapter without its dependency should return None."""
        registry = TransportRegistry()
        # meshtastic adapter requires the meshtastic package
        # If it's not installed, this should return None gracefully
        adapter = registry.load("meshtastic")
        # Either it loads (if meshtastic is installed) or it doesn't
        # Either way, no crash
        assert adapter is None or adapter.name() == "meshtastic"

    def test_unload(self) -> None:
        registry = TransportRegistry()
        registry.register("dummy", DummyAdapter)
        adapter = registry.load("dummy")
        assert adapter is not None
        adapter.start()
        registry.unload("dummy")
        assert not registry.is_available("dummy")

    def test_loaded_adapters_iterator(self) -> None:
        registry = TransportRegistry()
        registry.register("dummy", DummyAdapter)
        registry.load("dummy")
        adapters = list(registry.loaded_adapters())
        assert len(adapters) == 1
        assert adapters[0][0] == "dummy"


class TestTransportCapability:
    def test_defaults(self) -> None:
        cap = TransportCapability(name="test")
        assert cap.bandwidth_bps == 0
        assert cap.is_bidirectional is True
        assert cap.is_rf is False
        assert cap.requires_license is False
