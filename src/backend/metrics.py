from prometheus_client import Counter, Gauge


WEBSOCKET_CONNECTIONS = Gauge(
    "site_websocket_connections",
    "Currently open websocket connections",
    ["endpoint"],
)


# Page telemetry reported by the frontend via /api/telemetry. Only known pages
# become label values (everything else is "other"), so clients can't create
# unbounded numbers of time series.
KNOWN_PAGES = frozenset({"/", "/cv", "/projects", "/tfl"})

PAGE_VIEWS = Counter(
    "site_page_views",
    "Page views reported by the frontend",
    ["page"],
)

PAGE_VISIBLE_SECONDS = Counter(
    "site_page_visible_seconds",
    "Total seconds pages were open in a visible browser tab",
    ["page"],
)


def normalise_page(path: str) -> str:
    path = path.split("?", 1)[0].split("#", 1)[0]
    if len(path) > 1:
        path = path.rstrip("/")
    return path if path in KNOWN_PAGES else "other"
