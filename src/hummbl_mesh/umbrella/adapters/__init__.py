"""Transport adapter plugins.

Each module exports a `create_adapter(**kwargs) -> TransportAdapter` function.
Adapters are loaded lazily by the TransportRegistry — if the optional
dependency is not installed, the import fails gracefully and the transport
is marked unavailable.
"""
