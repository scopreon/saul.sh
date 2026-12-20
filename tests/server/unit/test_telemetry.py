import json
import logging

import pytest
from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from src.backend.main import app
from src.backend.metrics import normalise_page


client = TestClient(app)


def _sample(name: str, page: str) -> float:
    return REGISTRY.get_sample_value(name, {"page": page}) or 0.0


def _post(**event: object) -> int:
    return client.post("/api/telemetry", content=json.dumps(event)).status_code


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("/", "/"),
        ("/cv", "/cv"),
        ("/cv/", "/cv"),
        ("/tfl?x=1", "/tfl"),
        ("/projects#top", "/projects"),
        ("/wp-admin", "other"),
        ("", "other"),
    ],
)
def test_normalise_page(raw: str, expected: str) -> None:
    assert normalise_page(raw) == expected


def test_view_increments_page_views() -> None:
    before = _sample("site_page_views_total", "/projects")
    assert _post(event="view", page="/projects/", session="abc") == 204
    assert _sample("site_page_views_total", "/projects") == before + 1


def test_time_adds_visible_seconds() -> None:
    before = _sample("site_page_visible_seconds_total", "/cv")
    assert _post(event="time", page="/cv", session="abc", seconds=12.5) == 204
    assert _sample("site_page_visible_seconds_total", "/cv") == before + 12.5


def test_unknown_page_is_counted_as_other() -> None:
    before = _sample("site_page_views_total", "other")
    assert _post(event="view", page="/../../etc/passwd", session="abc") == 204
    assert _sample("site_page_views_total", "other") == before + 1


def test_event_is_logged_as_json(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO, logger="telemetry"):
        _post(event="view", page="/tfl", session="s1", referrer="https://x.com")
    logged = json.loads(caplog.records[-1].getMessage())
    assert logged["event"] == "view"
    assert logged["page"] == "/tfl"
    assert logged["session"] == "s1"
    assert logged["referrer"] == "https://x.com"
    assert logged["ip"] == "testclient"


@pytest.mark.parametrize(
    "body",
    [
        "not json",
        json.dumps({"event": "click", "page": "/", "session": "a"}),
        json.dumps({"event": "time", "page": "/", "session": "a", "seconds": -1}),
        json.dumps({"event": "time", "page": "/", "session": "a", "seconds": 1e9}),
        json.dumps({"event": "view", "page": "/", "session": "a" * 100}),
        json.dumps({"event": "view", "page": "/"}),
    ],
)
def test_rejects_invalid_events(body: str) -> None:
    assert client.post("/api/telemetry", content=body).status_code == 400


def test_rejects_oversized_body() -> None:
    assert client.post("/api/telemetry", content="x" * 5000).status_code == 413
