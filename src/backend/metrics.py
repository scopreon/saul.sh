from prometheus_client import Gauge


WEBSOCKET_CONNECTIONS = Gauge(
    "site_websocket_connections",
    "Currently open websocket connections",
    ["endpoint"],
)
