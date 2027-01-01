from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from src.backend import main, tfl


client = TestClient(main.app)

ARRIVALS = "/ws/arrivals/edgware/northern/inbound"


@pytest.fixture(autouse=True)
def fresh(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(main, "UPDATE_INTERVAL", 0)
    yield
    for f in (tfl.get_id, tfl.get_arrivals, tfl.get_line_status):
        f.clear_cache()


def _fake_tfl(monkeypatch: pytest.MonkeyPatch, *responses: httpx.Response) -> None:
    """Answer TfL requests with `responses`, in order."""
    queue = iter(responses)

    async def get(path: str, _params: dict[str, str] | None = None) -> httpx.Response:
        resp = next(queue)
        resp.request = httpx.Request("GET", tfl.TFL_ENDPOINT + path)
        return resp.raise_for_status()

    monkeypatch.setattr(tfl, "_get", get)


def _station(*ids: str) -> httpx.Response:
    return httpx.Response(200, json={"matches": [{"id": i} for i in ids]})


def test_arrival_without_destination(monkeypatch: pytest.MonkeyPatch) -> None:
    arrivals = httpx.Response(200, json=[{"timeToStation": 60}])
    _fake_tfl(monkeypatch, _station("X"), arrivals)
    with client.websocket_connect(ARRIVALS) as ws:
        assert ws.receive_json() == {
            "time": 60,
            "destination": "Check front of train",
            "via": "",
        }


def test_connection_survives_tfl_error(monkeypatch: pytest.MonkeyPatch) -> None:
    status = [{"lineStatuses": [{"statusSeverityDescription": "Good Service"}]}]
    _fake_tfl(monkeypatch, httpx.Response(500), httpx.Response(200, json=status))
    with client.websocket_connect("/ws/status/northern") as ws:
        assert ws.receive_json()["status"] == "Good Service"


def test_unknown_station_closes_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_tfl(monkeypatch, _station())
    with client.websocket_connect(ARRIVALS) as ws:
        with pytest.raises(WebSocketDisconnect) as e:
            ws.receive_text()
    assert e.value.reason == "Unknown station"


def test_unknown_line_is_refused() -> None:
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/status/nope?x=1"):
            pass
